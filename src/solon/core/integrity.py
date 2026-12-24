"""Tamper evidence for a run directory (): chained logs, call digests, stage links.

* Every line of a log that the run started chaining carries ``chain`` =
  sha256(previous chain + the line without it). ``chain.json`` keeps each log's line count and
  head, so an edited, reordered, appended or deleted line (the tail too) fails ``verify``.
* ``StageRecord.calls_sha256`` digests the stage's ``calls/*.json``, so an edited call reply fails.
* Each stage input names the output sha of every upstream stage; it must equal the manifest's
  today, and a ``failed`` or ``running`` stage must have no settled dependant.

A log or stage that predates this module has no chain or digest and is skipped until
``solon audit seal`` adds them (after a clean ``verify``). None of this stops someone who
recomputes every hash; publishing the manifest's root hash is what closes that."""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from solon.core.hashing import content_sha256

CHAIN_FILE = "chain.json"
GENESIS = "0" * 64
_LOCK = threading.RLock()
Issue = tuple[str, str, str]
"""``(stage, kind, detail)`` of one thing found wrong; the store wraps it in ``Problem``."""


def dump_line(entry: Mapping[str, Any]) -> str:
    return json.dumps(dict(entry), sort_keys=True, ensure_ascii=False, allow_nan=False)


def link(prev: str, entry: Mapping[str, Any]) -> str:
    return hashlib.sha256((prev + dump_line(entry)).encode("utf-8")).hexdigest()


def read_heads(root: Path) -> dict[str, dict[str, Any]]:
    try:
        data = json.loads((root / CHAIN_FILE).read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def lock() -> threading.RLock:
    return _LOCK


def calls_digest(stage_dir: Path) -> str | None:
    """Digest of every ``calls/*.json`` of a stage (file name and parsed content), or None."""
    directory = stage_dir / "calls"
    if not directory.is_dir():
        return None
    parts: dict[str, str] = {}
    for path in sorted(directory.glob("*.json")):
        try:
            parts[path.name] = content_sha256(json.loads(path.read_text("utf-8")))
        except ValueError:
            parts[path.name] = "unparseable"
    return content_sha256(parts) if parts else None


def check_chain(root: Path, name: str, rel: str, heads: Mapping[str, Any]) -> list[Issue]:
    """Problems of one chained log; empty when the log has no chain yet (a legacy run)."""
    head = heads.get(name)
    if head is None:
        return []
    path = root / rel
    lines = path.read_text("utf-8").splitlines() if path.is_file() else []
    lines = [ln for ln in lines if ln.strip()]
    prev = GENESIS
    for number, line in enumerate(lines, 1):
        try:
            entry = json.loads(line)
            claimed = entry.pop("chain")
        except (ValueError, KeyError, AttributeError):
            return [("-", "log_chain", f"{rel} line {number} is not a chained entry")]
        prev = link(prev, entry)
        if claimed != prev:
            return [("-", "log_chain", f"{rel} line {number} was edited, added or reordered")]
    if len(lines) != head.get("n") or prev != head.get("head"):
        return [("-", "log_chain", f"{rel} has {len(lines)} lines, {head.get('n')} were written")]
    return []


def _finish_order(root: Path) -> dict[str, int]:
    """Line number of each stage's last ``finished`` event (a re-run moves it later)."""
    path = root / "events.jsonl"
    last: dict[str, int] = {}
    if not path.is_file():
        return last
    for n, line in enumerate(path.read_text("utf-8").splitlines()):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("event") == "finished":
            last[event.get("stage", "")] = n
    return last


def check_links(root: Path, order: Iterable[str], stages: Mapping[str, Any]) -> list[Issue]:
    """Each stage input's upstream shas match the manifest; no unsound stage has dependants.

    An upstream that legitimately re-ran after its dependant (a later ``finished`` event, e.g.
    ``publish confirm`` re-running S15) leaves the dependant out of date, not corrupt; only an
    output that changed without such a re-run is flagged."""
    issues: list[Issue] = []
    finished = _finish_order(root)
    for key in order:
        record = stages[key]
        path = root / "stages" / key / "input.json"
        if not record.input_sha256 or not path.is_file():
            continue
        try:
            upstream = json.loads(path.read_text("utf-8")).get("upstream") or {}
        except ValueError:
            continue
        for up, sha in upstream.items():
            other = stages.get(up)
            if other is None:
                continue
            reran = finished.get(up, -1) > finished.get(key, -1)
            if (
                record.output_sha256
                and other.output_sha256
                and other.output_sha256 != sha
                and not reran
            ):
                issues.append((key, "stale_upstream", f"{up} output is not the one {key} read"))
            if record.output_sha256 and other.status.value in ("failed", "running", "pending"):
                issues.append(
                    (key, "unsound_upstream", f"{up} is {other.status.value} but {key} settled")
                )
    return issues


def check_events(
    root: Path, order: Iterable[str], stages: Mapping[str, Any], heads: Mapping[str, Any]
) -> list[Issue]:
    """The chained ``events`` log names the output sha each stage last finished with; a manifest
    and output edited together no longer agree with it. Skipped when the log is not chained."""
    path = root / "events.jsonl"
    if "events" not in heads or not path.is_file():
        return []
    finished: dict[str, str | None] = {}
    for line in path.read_text("utf-8").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("event") == "finished":
            finished[event.get("stage", "")] = event.get("output_sha256")
    return [
        (key, "hash_mismatch", "output sha differs from the one the events log recorded")
        for key in order
        if stages[key].output_sha256
        and key in finished
        and finished[key] != stages[key].output_sha256
    ]


def seal_logs(root: Path, logs: Mapping[str, str]) -> dict[str, dict[str, Any]]:
    """Chain every existing line of every log in place and return the heads (a migration)."""
    heads: dict[str, dict[str, Any]] = {}
    for name, rel in logs.items():
        path = root / rel
        if not path.is_file():
            continue
        prev, out = GENESIS, []
        for line in path.read_text("utf-8").splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            entry.pop("chain", None)
            prev = link(prev, entry)
            out.append(dump_line({**entry, "chain": prev}))
        path.write_text("".join(f"{ln}\n" for ln in out), encoding="utf-8")
        heads[name] = {"n": len(out), "head": prev}
    return heads
