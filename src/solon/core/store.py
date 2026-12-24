"""The run store: one directory per run, written atomically, hashed everywhere.

Layout (see ``docs/storage.md``)::

    <runs-dir>/<topic-id>/
      manifest.json  topic.json  events.jsonl  review.jsonl  corrections.jsonl
      ledger/{llm_calls,adapter_calls}.jsonl
      stages/<key>/{input.json, output.json, calls/<call_id>.json, media/..., history/<n>/..}

Everything here is plain file I/O. A stage never touches the layout itself; it goes through
``RunStore`` (directly or via ``stages.base.run_stage``).
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from solon import __version__
from solon.core import integrity
from solon.core.contracts.common import ArtifactRef, Envelope, StageInput
from solon.core.contracts.manifest import (
    AssetPackRef,
    CodeState,
    RunManifest,
    StageRecord,
    compute_totals,
)
from solon.core.hashing import bytes_sha256, content_sha256, file_sha256, to_plain
from solon.core.registry import STAGE_ORDER, require_stage_key

MANIFEST = "manifest.json"
TOPIC = "topic.json"
LOGS: Mapping[str, str] = {
    "events": "events.jsonl",
    "review": "review.jsonl",
    "corrections": "corrections.jsonl",
    "publications": "publications.jsonl",
    "llm_calls": "ledger/llm_calls.jsonl",
    "adapter_calls": "ledger/adapter_calls.jsonl",
    "llm_errors": "ledger/llm_errors.jsonl",
}
HISTORY = "history"
ATTEMPT_MARKER = ".attempt-in-progress"
GIT_TIMEOUT_S = 5


class StoreError(RuntimeError):
    """The run directory is missing, malformed or inconsistent."""


class ReplaySource(StrEnum):
    RECORDED = "recorded"
    CACHE = "cache"
    MOCK = "mock"
    LIVE = "live"
    """Real model calls for the replayed stage only; needs injected handlers and a spend cap."""


class ReplayMiss(LookupError):
    """Replay needed an LLM/adapter call that was never recorded.

    Unrelated to ``solon.core.http.ReplayMiss``, which is about recorded HTTP fixtures.
    """

    def __init__(self, call: Mapping[str, Any]) -> None:
        super().__init__(f"no recorded call for {dict(call)}")
        self.call = dict(call)


def utcnow() -> datetime:
    return datetime.now(UTC)


def current_solon_version(root: Path | None = None) -> str:
    """Package version plus the git short sha, or ``+nogit`` outside a checkout."""
    cmd = ["git", "rev-parse", "--short", "HEAD"]
    if root is not None:
        cmd[1:1] = ["-C", str(root)]
    try:
        out = subprocess.run(  # noqa: S603 - fixed argv, no shell
            cmd, capture_output=True, text=True, timeout=GIT_TIMEOUT_S, check=False
        )
        sha = out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        sha = ""
    return f"{__version__}+g{sha}" if sha else f"{__version__}+nogit"


def code_state(root: Path) -> CodeState | None:
    """The git commit of the checkout holding ``root`` and whether it is clean; None outside git."""
    out: list[str] = []
    for args in (("rev-parse", "HEAD"), ("status", "--porcelain")):
        try:
            done = subprocess.run(  # noqa: S603 - fixed argv, no shell
                ["git", "-C", str(root), *args],  # noqa: S607
                capture_output=True,
                text=True,
                timeout=GIT_TIMEOUT_S,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None
        if done.returncode != 0:
            return None
        out.append(done.stdout.strip())
    return CodeState(commit=out[0], clean=not out[1])


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """Write via a temp file in the same directory, fsync, then ``os.replace``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with tmp.open("wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def dump_json(value: Any) -> bytes:
    """Human-readable, stable JSON for files on disk (hashing uses ``canonical_json``)."""
    text = json.dumps(to_plain(value), indent=2, sort_keys=True, ensure_ascii=False)
    return (text + "\n").encode("utf-8")


def safe_relative(name: str) -> Path:
    path = Path(name)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError(f"unsafe relative path: {name!r}")
    return path


@dataclass(frozen=True)
class Problem:
    """One thing ``verify_run`` found wrong."""

    stage: str
    kind: str
    detail: str

    def __str__(self) -> str:
        return f"{self.stage}: {self.kind}: {self.detail}"


def _attempt_free_key(request: Mapping[str, Any]) -> str:
    """Hash of a request payload without its ``attempt`` number."""
    return content_sha256({k: v for k, v in request.items() if k != "attempt"})


class RecordedCalls:
    """Recorded LLM/adapter calls of one stage, answered by ``(kind, cache_key)``.

    ``attempt`` is not part of the replay lookup. The exact key answers first (as it
    always did). Otherwise the record whose request equals the asked one except for ``attempt``
    answers, oldest attempt first, and each such record answers once, so a retry is never served
    the reply that the earlier attempt already got. The live cache key still includes ``attempt``."""

    def __init__(self, records: Iterable[Mapping[str, Any]]) -> None:
        recorded = list(records)
        self._by_key = {(r["kind"], r["cache_key"]): r for r in recorded}
        loose: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
        for r in sorted(recorded, key=lambda r: (r.get("request") or {}).get("attempt", 0)):
            if isinstance(r.get("request"), Mapping):
                loose.setdefault((r["kind"], _attempt_free_key(r["request"])), []).append(r)
        self._loose = loose
        self._served: set[int] = set()

    def __len__(self) -> int:
        return len(self._by_key)

    def records(self) -> list[Mapping[str, Any]]:
        return list(self._by_key.values())

    def has(self, kind: str, cache_key: str) -> bool:
        return (kind, cache_key) in self._by_key

    def answer(self, kind: str, cache_key: str, request: Mapping[str, Any]) -> Any:
        record = self._by_key.get((kind, cache_key))
        if record is not None:
            self._served.add(id(record))
        else:
            for candidate in self._loose.get((kind, _attempt_free_key(request)), []):
                if id(candidate) not in self._served:
                    record = candidate
                    self._served.add(id(candidate))
                    break
        if record is None:
            raise ReplayMiss({"kind": kind, "cache_key": cache_key, "request": dict(request)})
        return copy.deepcopy(record["response"])


class RunStore:
    """Reads and writes one run directory."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        if not (self.root / MANIFEST).is_file():
            raise StoreError(f"not a run directory (no {MANIFEST}): {self.root}")

    # --- construction -----------------------------------------------------------------

    @classmethod
    def init(
        cls,
        root: Path,
        run_id: str,
        topic: BaseModel | Mapping[str, Any],
        *,
        stage_order: tuple[str, ...] = STAGE_ORDER,
        solon_version: str | None = None,
        config_shas: Mapping[str, str] | None = None,
        asset_pack: AssetPackRef | None = None,
    ) -> RunStore:
        """Create the run directory at ``root``, or open it if it already exists (idempotent)."""
        root = Path(root)
        if (root / MANIFEST).is_file():
            store = cls(root)
            if store.run_id != run_id:
                raise StoreError(f"{root} holds run {store.run_id!r}, not {run_id!r}")
            return store
        manifest = RunManifest(
            run_id=run_id,
            solon_version=solon_version or current_solon_version(),
            config_shas=dict(config_shas or {}),
            asset_pack=asset_pack,
            stage_order=stage_order,
            stages={k: StageRecord(index=i) for i, k in enumerate(stage_order)},
        )
        atomic_write_bytes(root / TOPIC, dump_json(topic))
        atomic_write_bytes(root / MANIFEST, dump_json(manifest))
        return cls(root)

    @classmethod
    def create(
        cls, runs_dir: Path, run_id: str, topic: BaseModel | Mapping[str, Any], **kwargs: Any
    ) -> RunStore:
        return cls.init(Path(runs_dir) / run_id, run_id, topic, **kwargs)

    @classmethod
    def open(cls, runs_dir: Path, run_id: str) -> RunStore:
        return cls(Path(runs_dir) / run_id)

    # --- manifest ---------------------------------------------------------------------

    def manifest(self) -> RunManifest:
        return RunManifest.model_validate_json((self.root / MANIFEST).read_text("utf-8"))

    @property
    def run_id(self) -> str:
        return self.manifest().run_id

    def save_manifest(self, manifest: RunManifest) -> None:
        """Atomically rewrite ``manifest.json`` (totals are recomputed from the records)."""
        totals = compute_totals(manifest.stages).model_copy(update={"spent_usd": self.spent_usd()})
        fixed = manifest.model_copy(update={"totals": totals})
        atomic_write_bytes(self.root / MANIFEST, dump_json(fixed))

    def spent_usd(self) -> float:
        """every model and adapter ledger row, superseded attempts included."""
        total = 0.0
        for log in ("llm_calls", "adapter_calls"):
            total += sum(float(row.get("cost_usd") or 0.0) for row in self.read_log(log))
        return round(total, 6)

    def set_record(self, key: str, record: StageRecord) -> RunManifest:
        manifest = self.manifest().with_stage(key, record)
        self.save_manifest(manifest)
        return manifest

    def record(self, key: str) -> StageRecord:
        return self.manifest().stages[require_stage_key(key, self.manifest().stage_order)]

    def read_topic(self) -> dict[str, Any]:
        return self.read_json(TOPIC)

    # --- paths and JSON ---------------------------------------------------------------

    def stage_dir(self, key: str) -> Path:
        return self.root / "stages" / require_stage_key(key, self.manifest().stage_order)

    def rel(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def read_json(self, rel: str | Path) -> Any:
        return json.loads((self.root / rel).read_text("utf-8"))

    def write_json(self, rel: str | Path, value: Any) -> str:
        """Write JSON atomically; returns its ``content_sha256``."""
        atomic_write_bytes(self.root / rel, dump_json(value))
        return content_sha256(value)

    # --- stage input / output ---------------------------------------------------------

    def write_stage_input(self, key: str, stage_input: StageInput) -> str:
        return self.write_json(self.stage_dir(key) / "input.json", stage_input)

    def write_stage_output(self, key: str, output: Envelope) -> str:
        return self.write_json(self.stage_dir(key) / "output.json", output)

    def read_stage_input(self, key: str) -> dict[str, Any]:
        return self.read_json(self.stage_dir(key) / "input.json")

    def read_stage_output(self, key: str) -> dict[str, Any]:
        return self.read_json(self.stage_dir(key) / "output.json")

    def write_artifact(self, key: str, name: str, data: bytes, media_type: str) -> ArtifactRef:
        path = self.stage_dir(key) / "media" / safe_relative(name)
        atomic_write_bytes(path, data)
        return ArtifactRef(
            path=self.rel(path), sha256=bytes_sha256(data), bytes=len(data), media_type=media_type
        )

    # --- calls ------------------------------------------------------------------------

    def write_call(self, key: str, call_id: str, record: Mapping[str, Any]) -> bool:
        """Persist one call record. Idempotent: an existing file is kept. Returns True if new."""
        path = self.stage_dir(key) / "calls" / f"{call_id}.json"
        if path.exists():
            return False
        atomic_write_bytes(path, dump_json(record))
        return True

    def read_calls(self, key: str) -> list[dict[str, Any]]:
        directory = self.stage_dir(key) / "calls"
        if not directory.is_dir():
            return []
        return [json.loads(p.read_text("utf-8")) for p in sorted(directory.glob("*.json"))]

    def read_calls_all(self, key: str) -> list[dict[str, Any]]:
        """Archived attempts' calls (oldest first by attempt), then the current attempt's."""
        history = self.stage_dir(key) / HISTORY
        attempts = sorted(
            (p for p in history.glob("*/calls") if p.parent.name.isdigit()),
            key=lambda p: int(p.parent.name),
        )
        records: list[dict[str, Any]] = []
        for directory in attempts:
            for path in sorted(directory.glob("*.json")):
                try:
                    records.append(json.loads(path.read_text("utf-8")))
                except ValueError:
                    continue
        return [*records, *self.read_calls(key)]

    def recorded_calls(self, key: str) -> RecordedCalls:
        return RecordedCalls(self.read_calls(key))

    # --- history ----------------------------------------------------------------------

    def archive_stage(self, key: str, attempt: int) -> Path | None:
        """Move the current attempt's files under ``history/<attempt>/``. Append-only.

        Moves input, output, calls and media together, so a superseded attempt keeps every
        file its hashes refer to. Returns None when there was nothing to archive.
        """
        stage_dir = self.stage_dir(key)
        names = ("input.json", "output.json", "calls", "media")
        present = [n for n in names if (stage_dir / n).exists()]
        if not present:
            return None
        target = stage_dir / HISTORY / str(attempt)
        if target.exists():
            raise StoreError(f"history already holds attempt {attempt} of {key}: {target}")
        target.mkdir(parents=True)
        for name in present:
            shutil.move(stage_dir / name, target / name)
        return target

    def restore_stage(self, key: str, attempt: int) -> bool:
        """Move ``history/<attempt>/`` back into the stage dir (the inverse of ``archive_stage``).

        The stage dir must hold no live attempt files. Returns False when there is nothing to move.
        """
        stage_dir = self.stage_dir(key)
        source = stage_dir / HISTORY / str(attempt)
        if not source.is_dir():
            return False
        for child in source.iterdir():
            if (stage_dir / child.name).exists():
                raise StoreError(f"cannot restore attempt {attempt} of {key}: {child.name} exists")
        for child in source.iterdir():
            shutil.move(child, stage_dir / child.name)
        source.rmdir()
        return True

    # --- crash-safe attempts () -----------------------------------------------

    def attempt_marker(self, key: str) -> Path:
        return self.stage_dir(key) / ATTEMPT_MARKER

    def begin_attempt(self, key: str, settled: StageRecord) -> None:
        """Write the marker before the settled files are archived: it names the archived copy and
        keeps the settled record, so a killed attempt can be undone by ``recover_attempt``."""
        marker = self.attempt_marker(key)
        marker.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(
            marker,
            dump_json(
                {
                    "settled_attempt": settled.attempt,
                    "archived": f"{HISTORY}/{settled.attempt}",
                    "record": settled.model_dump(mode="json"),
                }
            ),
        )

    def end_attempt(self, key: str) -> None:
        self.attempt_marker(key).unlink(missing_ok=True)

    def pending_attempt(self, key: str) -> dict[str, Any] | None:
        """The leftover marker of an attempt that never finished or rolled back, or None."""
        marker = self.attempt_marker(key)
        if not marker.is_file():
            return None
        try:
            data = json.loads(marker.read_bytes())
        except ValueError as exc:
            raise StoreError(f"{key}: unreadable {ATTEMPT_MARKER}; fix by hand ({exc})") from exc
        return data if isinstance(data, dict) else None

    def recover_attempt(self, key: str) -> int | None:
        """Undo an interrupted attempt: park its partial files in ``history/``, bring the settled
        files and record back. Returns the restored attempt, None without a marker. Raises
        StoreError (a clear blocker) when the archived copy is gone."""
        data = self.pending_attempt(key)
        if data is None:
            return None
        settled_attempt = int(data["settled_attempt"])
        stage_dir = self.stage_dir(key)
        archived = stage_dir / HISTORY / str(settled_attempt)
        names = ("input.json", "output.json", "calls", "media")
        live = any((stage_dir / n).exists() for n in names)
        if not archived.is_dir():
            if live:  # the kill came before the archive step: the settled files never moved
                self.end_attempt(key)
                self.set_record(key, StageRecord.model_validate(data["record"]))
                return settled_attempt
            raise StoreError(
                f"{key}: an attempt was interrupted and the archived copy {archived} is missing; "
                f"the settled output cannot be restored. Restore it by hand."
            )
        if live:
            hist = stage_dir / HISTORY
            free = max([int(p.name) for p in hist.iterdir() if p.name.isdigit()] or [0]) + 1
            self.archive_stage(key, free)
        self.restore_stage(key, settled_attempt)
        self.set_record(key, StageRecord.model_validate(data["record"]))
        self.log_event("recovered", key, kept_attempt=settled_attempt)
        self.end_attempt(key)
        return settled_attempt

    # --- append-only logs -------------------------------------------------------------

    def append_log(self, log: str, entry: Mapping[str, Any] | BaseModel) -> None:
        """Append one JSON line to a named log (``events``, ``review``, ``llm_calls`` ...)."""
        if log not in LOGS:
            raise KeyError(f"unknown log {log!r}; expected one of {', '.join(LOGS)}")
        path = self.root / LOGS[log]
        path.parent.mkdir(parents=True, exist_ok=True)
        plain = to_plain(entry)
        with integrity.lock():
            heads = integrity.read_heads(self.root)
            started = log in heads or not (path.is_file() and path.stat().st_size > 0)
            if started:  # a log that predates the chain stays plain until `audit seal`
                prev = heads.get(log, {}).get("head", integrity.GENESIS)
                chain = integrity.link(prev, plain)
                plain = {**plain, "chain": chain}
                heads[log] = {"n": heads.get(log, {}).get("n", 0) + 1, "head": chain}
            line = integrity.dump_line(plain)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            if started:
                atomic_write_bytes(self.root / integrity.CHAIN_FILE, dump_json(heads))

    def read_log(self, log: str) -> list[dict[str, Any]]:
        path = self.root / LOGS[log]
        if not path.is_file():
            return []
        entries = [
            json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()
        ]
        return [{k: v for k, v in e.items() if k != "chain"} for e in entries]

    def log_event(self, event: str, stage: str, **fields: Any) -> None:
        self.append_log("events", {"at": utcnow(), "event": event, "stage": stage, **fields})

    # --- audit ------------------------------------------------------------------------

    def verify(self) -> list[Problem]:
        """Recompute every hash against the manifest. An empty list means the run is intact."""
        return verify_run(self)


def _check_file(stage: str, label: str, path: Path, expected: str, problems: list[Problem]) -> None:
    if not path.is_file():
        problems.append(Problem(stage, "missing", f"{label} {path.name} does not exist"))
        return
    actual = _json_or_file_hash(path)
    if actual != expected:
        detail = f"{label}: expected {expected[:12]}, got {actual[:12]}"
        problems.append(Problem(stage, "hash_mismatch", detail))


def _json_or_file_hash(path: Path) -> str:
    if path.suffix != ".json":
        return file_sha256(path)
    try:
        return content_sha256(json.loads(path.read_text("utf-8")))
    except ValueError:
        return "unparseable-json".ljust(64, "0")


def verify_run(store: RunStore) -> list[Problem]:
    """Check input, output, artifacts and call files of every stage that has run."""
    problems: list[Problem] = []
    try:
        manifest = store.manifest()
    except (ValueError, OSError) as exc:
        return [Problem("-", "manifest", f"cannot read {MANIFEST}: {exc}")]
    for key in manifest.stage_order:
        record = manifest.stages[key]
        stage_dir = store.root / "stages" / key
        if record.input_sha256:
            _check_file(key, "input", stage_dir / "input.json", record.input_sha256, problems)
        if record.output_sha256:
            _check_file(key, "output", stage_dir / "output.json", record.output_sha256, problems)
        for artifact in record.artifacts:
            path = store.root / artifact.path
            if not path.is_file():
                problems.append(Problem(key, "missing", f"artifact {artifact.path}"))
            elif file_sha256(path) != artifact.sha256 or path.stat().st_size != artifact.bytes:
                problems.append(Problem(key, "hash_mismatch", f"artifact {artifact.path}"))
        call_ids = [m.call_id for m in record.models] + [a.call_id for a in record.adapters]
        absent = [c for c in call_ids if not (stage_dir / "calls" / f"{c}.json").is_file()]
        problems += [Problem(key, "missing", f"call record {c}") for c in absent]
        if (
            not absent
            and record.calls_sha256
            and integrity.calls_digest(stage_dir) != record.calls_sha256
        ):
            problems.append(
                Problem(key, "hash_mismatch", "call records differ from the sealed digest")
            )
    heads = integrity.read_heads(store.root)
    for log in LOGS:
        try:
            store.read_log(log)
        except ValueError as exc:
            problems.append(Problem("-", "log", f"{LOGS[log]} is not valid JSON lines: {exc}"))
            continue
        problems += [Problem(*i) for i in integrity.check_chain(store.root, log, LOGS[log], heads)]
    problems += [
        Problem(*i)
        for i in integrity.check_links(store.root, manifest.stage_order, manifest.stages)
    ]
    problems += [
        Problem(*i)
        for i in integrity.check_events(store.root, manifest.stage_order, manifest.stages, heads)
    ]
    return problems


def seal_run(store: RunStore) -> int:
    """Migrate a run made before digest each stage's calls and chain every log.

    Refuses (StoreError) a run that does not verify clean, so a seal never blesses damage.
    Returns the number of stages and logs sealed."""
    problems = [p for p in verify_run(store) if not p.detail.startswith("artifact")]
    if problems:
        raise StoreError(f"not sealing {store.root.name}: {problems[0]} (+{len(problems) - 1})")
    manifest = store.manifest()
    done = 0
    for key in manifest.stage_order:
        digest = integrity.calls_digest(store.root / "stages" / key)
        record = manifest.stages[key]
        if digest and record.calls_sha256 != digest:
            manifest = manifest.with_stage(key, record.model_copy(update={"calls_sha256": digest}))
            done += 1
    store.save_manifest(manifest)
    with integrity.lock():
        heads = {**integrity.read_heads(store.root), **integrity.seal_logs(store.root, LOGS)}
        atomic_write_bytes(store.root / integrity.CHAIN_FILE, dump_json(heads))
    return done + len(heads)


NEWS = "news.json"
"""The fact sheet of a question from the news, beside the topic of its run."""


def stored_news(store: RunStore) -> dict[str, Any] | None:
    return store.read_json(NEWS) if (store.root / NEWS).is_file() else None
