"""The stage interface and the one function that runs a stage through the run store.

A stage is a small class: it declares its key, upstream stages, config keys and output
contract, and implements ``run(ctx)``. It never writes files itself. ``run_stage`` builds the
``StageInput``, decides whether the stage can be skipped, archives a superseded attempt, runs
the stage, and persists input, output, artifacts, call records and the manifest entry.
"""

from __future__ import annotations

import base64
import copy
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar, TypeVar

from pydantic import BaseModel

from solon.core import integrity
from solon.core.config import get as config_get
from solon.core.config import thaw
from solon.core.contracts.common import (
    SETTLED_STATUSES,
    ArtifactRef,
    Envelope,
    StageInput,
    StageStatus,
)
from solon.core.contracts.manifest import AdapterRef, LastFailure, ModelRef, PromptRef, StageRecord
from solon.core.hashing import bytes_sha256, content_sha256, file_sha256, to_plain
from solon.core.ids import call_id as make_call_id
from solon.core.store import RecordedCalls, ReplaySource, RunStore, utcnow

Handler = Callable[[Mapping[str, Any]], Any]
"""Answers one LLM or adapter call: request mapping in, JSON-able response out."""

M = TypeVar("M", bound=BaseModel)
CALL_KINDS = ("llm", "adapter")


def _intact_audio(response: Any) -> bool:
    if not isinstance(response, Mapping) or not response.get("audio_b64"):
        return False
    try:
        audio = base64.b64decode(response["audio_b64"], validate=True)
    except ValueError:
        return False
    recorded = response.get("audio_sha256")
    return bool(audio) and (recorded is None or recorded == bytes_sha256(audio))


class StageError(RuntimeError):
    """A stage could not run or produced an invalid output."""


class MissingUpstream(StageError):
    """A required upstream stage has no recorded output."""


@dataclass
class StageContext:
    """What a stage sees while it runs. The collectors feed the manifest entry."""

    store: RunStore
    stage: str
    attempt: int
    params: Mapping[str, Any]
    config: Mapping[str, Any]
    upstream: Mapping[str, dict[str, Any]]
    source: ReplaySource | None = None
    recorded: RecordedCalls | None = None
    handlers: Mapping[str, Handler] = field(default_factory=dict)
    artifacts: list[ArtifactRef] = field(default_factory=list)
    prompts: list[PromptRef] = field(default_factory=list)
    models: list[ModelRef] = field(default_factory=list)
    adapters: list[AdapterRef] = field(default_factory=list)
    refusals: list[str] = field(default_factory=list)
    """Cost-guard refusals of this attempt, merged into the stage flags."""
    reused: set[str] = field(default_factory=set)
    """Call ids answered from this stage's own earlier recorded call, with no request made."""

    def upstream_model(self, key: str, model: type[M]) -> M:
        return model.model_validate(self.upstream[key])

    def write_artifact(self, name: str, data: bytes, media_type: str) -> ArtifactRef:
        ref = self.store.write_artifact(self.stage, name, data, media_type)
        self.artifacts.append(ref)
        return ref

    def note_prompt(self, ref: PromptRef) -> None:
        self.prompts.append(ref)

    def earlier_calls(self, cache_key: str) -> Sequence[Mapping[str, Any]]:
        """This stage's recorded calls, oldest attempt first, for a stage that may reuse an
        answer it was already given. A live run reads every attempt. A replay reads the recorded
        calls, and none when they hold ``cache_key`` itself: then it replays as it was asked."""
        if self.source is not ReplaySource.RECORDED:
            return self.store.read_calls_all(self.stage)
        if self.recorded is None or self.recorded.has("llm", cache_key):
            return []
        return sorted(self.recorded.records(), key=lambda r: r["attempt"])

    def reuse(self, record: Mapping[str, Any]) -> None:
        """Take an earlier LLM call of this stage into this attempt. Nothing is sent."""
        cid = str(record["call_id"])
        if self.store.write_call(self.stage, cid, {**record, "attempt": self.attempt}):
            self._note_call("llm", cid, record["meta"])
        self.reused.add(cid)

    def call(
        self,
        kind: str,
        cache_key: str,
        request: Mapping[str, Any],
        meta: Mapping[str, Any],
    ) -> Any:
        """Make one LLM (``llm``) or adapter (``adapter``) call and persist it.

        ``meta`` holds the manifest fields (``model_id`` ... for llm; ``adapter``, ``vendor``,
        ``mode`` ... for adapter). Under replay ``recorded`` the answer comes from the recorded
        calls and a miss raises ``ReplayMiss``; otherwise the handler for ``kind`` answers.
        """
        if kind not in CALL_KINDS:
            raise ValueError(f"unknown call kind {kind!r}; expected one of {CALL_KINDS}")
        cid = make_call_id(self.stage, kind, cache_key)
        if self.source is ReplaySource.RECORDED:
            if self.recorded is None:
                raise StageError("replay source 'recorded' needs recorded calls")
            response = self.recorded.answer(kind, cache_key, request)
        elif (prior := self._prior_media(kind, cache_key, meta)) is not None:
            response = prior
            self.reused.add(cid)
        else:
            handler = self.handlers.get(kind)
            if handler is None:
                raise StageError(f"stage {self.stage} made a {kind} call but no handler is set")
            response = handler(request)
        record = {
            "call_id": cid,
            "kind": kind,
            "stage": self.stage,
            "attempt": self.attempt,
            "cache_key": cache_key,
            "meta": to_plain(meta),
            "request": to_plain(request),
            "response": to_plain(response),
        }
        if self.store.write_call(self.stage, cid, record):
            self._note_call(kind, cid, meta)
        return response

    def _prior_media(self, kind: str, cache_key: str, meta: Mapping[str, Any]) -> Any | None:
        """The response of this stage's own earlier live media call with the same key, if intact.

        Only live adapter calls that return audio are reused (they are the ones that bill); LLM
        calls are never reused here. The current ``calls/`` and every archived attempt are read,
        newest first. A record whose audio is missing, undecodable, empty or off its recorded
        hash is ignored, so the live handler answers instead.
        """
        if kind != "adapter" or meta.get("mode") != "live":
            return None
        for record in reversed(self.store.read_calls_all(self.stage)):
            if record.get("kind") == kind and record.get("cache_key") == cache_key:
                response = record.get("response")
                if _intact_audio(response):
                    return copy.deepcopy(response)
        return None

    def _note_call(self, kind: str, cid: str, meta: Mapping[str, Any]) -> None:
        if kind == "llm":
            self.models.append(ModelRef(call_id=cid, **meta))
        else:
            self.adapters.append(AdapterRef(call_id=cid, **meta))


class Stage(ABC):
    """Base class of every pipeline stage."""

    key: ClassVar[str]
    output_model: ClassVar[type[Envelope]]
    upstream: ClassVar[tuple[str, ...]] = ()
    config_keys: ClassVar[tuple[str, ...]] = ()
    """Dotted config paths (``gates.s4_aggregate``) snapshotted into ``input.json``."""
    deterministic: ClassVar[bool] = False
    """True for stages that must replay identically even under ``mock`` (S4, S5, S10 ...)."""

    @abstractmethod
    def run(self, ctx: StageContext) -> Envelope:
        """Compute the stage output. Persist side files with ``ctx.write_artifact``."""


@dataclass(frozen=True)
class StageOutcome:
    stage: str
    skipped: bool
    status: StageStatus
    attempt: int
    input_sha256: str
    output_sha256: str | None
    output: dict[str, Any] | None


def build_input(
    stage: Stage,
    store: RunStore,
    cfg: Mapping[str, Any],
    params: Mapping[str, Any],
    attempt: int,
) -> StageInput:
    """Collect upstream output hashes from the manifest and snapshot the declared config."""
    manifest = store.manifest()
    upstream: dict[str, str] = {}
    for key in stage.upstream:
        sha = manifest.stages[key].output_sha256
        if not sha:
            raise MissingUpstream(f"{stage.key} needs {key}, which has no recorded output")
        upstream[key] = sha
    try:
        snapshot = {k: thaw(config_get(cfg, k)) for k in stage.config_keys}
    except KeyError as exc:
        raise StageError(f"{stage.key}: config key {exc.args[0]!r} not found") from exc
    return StageInput(
        stage=stage.key,
        upstream=upstream,
        config=snapshot,
        params=dict(to_plain(params)),
        attempt=attempt,
    )


def load_upstream(store: RunStore, upstream: Mapping[str, str]) -> dict[str, dict[str, Any]]:
    """Read upstream outputs and check each against the hash recorded in the stage input."""
    loaded: dict[str, dict[str, Any]] = {}
    for key, expected in upstream.items():
        output = store.read_stage_output(key)
        if content_sha256(output) != expected:
            raise StageError(f"upstream {key} output does not match the hash in the stage input")
        loaded[key] = output
    return loaded


def output_verifies(store: RunStore, key: str, record: StageRecord) -> bool:
    """True when output.json and every artifact still match the manifest record."""
    if not record.output_sha256:
        return False
    path = store.stage_dir(key) / "output.json"
    try:
        if not path.is_file() or content_sha256(store.read_json(path)) != record.output_sha256:
            return False
    except ValueError:
        return False
    for ref in record.artifacts:
        file = store.root / ref.path
        if not file.is_file() or file_sha256(file) != ref.sha256:
            return False
    return True


def execute_stage(
    store: RunStore,
    stage: Stage,
    stage_input: StageInput,
    upstream_outputs: Mapping[str, dict[str, Any]],
    *,
    source: ReplaySource | None = None,
    recorded: RecordedCalls | None = None,
    handlers: Mapping[str, Handler] | None = None,
) -> StageOutcome:
    """Run ``stage`` on ``stage_input`` and persist input, output and the manifest entry."""
    key = stage.key
    attempt = stage_input.attempt
    input_sha = store.write_stage_input(key, stage_input)
    started = utcnow()
    clock = time.monotonic()
    base = store.record(key)
    store.set_record(
        key,
        StageRecord(
            index=base.index,
            status=StageStatus.RUNNING,
            attempt=attempt,
            started_at=started,
            input_sha256=input_sha,
        ),
    )
    store.log_event("started", key, attempt=attempt, input_sha256=input_sha)
    ctx = StageContext(
        store=store,
        stage=key,
        attempt=attempt,
        params=stage_input.params,
        config=stage_input.config,
        upstream=upstream_outputs,
        source=source,
        recorded=recorded,
        handlers=handlers or {},
    )
    try:
        output = stage.run(ctx)
        _validate_output(store, stage, output)
        output = _with_refusals(output, ctx.refusals)
    except Exception as exc:
        ended = utcnow()
        store.set_record(
            key,
            StageRecord(
                index=base.index,
                status=StageStatus.FAILED,
                attempt=attempt,
                started_at=started,
                ended_at=ended,
                duration_ms=round((time.monotonic() - clock) * 1000),
                input_sha256=input_sha,
                artifacts=tuple(ctx.artifacts),
                prompts=tuple(ctx.prompts),
                models=tuple(ctx.models),
                adapters=tuple(ctx.adapters),
                error=f"{type(exc).__name__}: {exc}",
                calls_sha256=integrity.calls_digest(store.stage_dir(key)),
            ),
        )
        store.log_event("failed", key, attempt=attempt, error=f"{type(exc).__name__}: {exc}")
        raise
    output_sha = store.write_stage_output(key, output)
    store.set_record(
        key,
        StageRecord(
            index=base.index,
            status=output.status,
            attempt=attempt,
            started_at=started,
            ended_at=utcnow(),
            duration_ms=round((time.monotonic() - clock) * 1000),
            input_sha256=input_sha,
            output_sha256=output_sha,
            artifacts=tuple(ctx.artifacts),
            prompts=tuple(ctx.prompts),
            models=tuple(ctx.models),
            adapters=tuple(ctx.adapters),
            cost_usd=output.cost_usd,
            calls_sha256=integrity.calls_digest(store.stage_dir(key)),
        ),
    )
    store.log_event(
        "finished", key, attempt=attempt, status=output.status.value, output_sha256=output_sha
    )
    return StageOutcome(
        stage=key,
        skipped=False,
        status=output.status,
        attempt=attempt,
        input_sha256=input_sha,
        output_sha256=output_sha,
        output=store.read_stage_output(key),
    )


def _with_refusals[O: Envelope](output: O, refusals: list[str]) -> O:
    """Add the cost-guard refusals (once each) to the output's flags."""
    new = [r for r in dict.fromkeys(refusals) if r not in output.flags]
    return output.model_copy(update={"flags": (*output.flags, *new)}) if new else output


def _validate_output(store: RunStore, stage: Stage, output: Envelope) -> None:
    if not isinstance(output, stage.output_model):
        raise StageError(f"{stage.key} returned {type(output).__name__}, not {stage.output_model}")
    if output.stage != stage.key:
        raise StageError(f"{stage.key} returned an envelope for stage {output.stage!r}")
    if output.topic_id != store.run_id:
        raise StageError(f"{stage.key} returned topic {output.topic_id!r}, run is {store.run_id!r}")


def run_stage(
    store: RunStore,
    stage: Stage,
    *,
    cfg: Mapping[str, Any] | None = None,
    params: Mapping[str, Any] | None = None,
    force: bool = False,
    handlers: Mapping[str, Handler] | None = None,
) -> StageOutcome:
    """Run one stage with resume semantics.

    Unchanged input (same ``input_sha256``) with a settled status and a verifying output is
    skipped. Anything else archives the old attempt under ``history/<n>/`` and runs again as
    attempt n+1. ``failed``, ``running`` and ``needs_human`` records always re-run.
    """
    key = stage.key
    cfg = cfg or {}
    params = params or {}
    store.recover_attempt(key)  # a killed attempt left its marker: restore it (logged), 
    record = store.record(key)
    current = build_input(stage, store, cfg, params, max(record.attempt, 1))
    current_sha = content_sha256(current)
    if (
        not force
        and record.status in SETTLED_STATUSES
        and record.input_sha256 == current_sha
        and output_verifies(store, key, record)
    ):
        store.log_event("skipped", key, attempt=record.attempt, input_sha256=current_sha)
        return StageOutcome(
            stage=key,
            skipped=True,
            status=record.status,
            attempt=record.attempt,
            input_sha256=current_sha,
            output_sha256=record.output_sha256,
            output=store.read_stage_output(key),
        )
    attempt = 1
    protected = record.attempt > 0 and record.status in SETTLED_STATUSES
    if protected:
        store.begin_attempt(key, record)
    if record.attempt > 0:
        store.archive_stage(key, record.attempt)
        store.log_event("archived", key, attempt=record.attempt)
        attempt = max(record.attempt, record.last_failure.attempt if record.last_failure else 0) + 1
    stage_input = current.model_copy(update={"attempt": attempt})
    upstream = load_upstream(store, stage_input.upstream)
    try:
        outcome = execute_stage(store, stage, stage_input, upstream, handlers=handlers)
    except BaseException:  # KeyboardInterrupt too: roll back, then re-raise
        if protected:
            _roll_back(store, key, record)
        raise
    if protected and outcome.status is StageStatus.FAILED:
        _roll_back(store, key, record)
    elif protected:
        store.end_attempt(key)
    return outcome


def _roll_back(store: RunStore, key: str, settled: StageRecord) -> None:
    """a failed attempt never replaces a settled one. The failed files go to
    ``history/<n>/`` (kept, shown by ``solon status``); the settled files and record come back."""
    failed = store.record(key)
    store.archive_stage(key, failed.attempt)
    store.restore_stage(key, settled.attempt)
    note = LastFailure(
        attempt=failed.attempt, input_sha256=failed.input_sha256, ended_at=failed.ended_at,
        error=failed.error,
    )  # fmt: skip
    store.set_record(key, settled.model_copy(update={"last_failure": note}))
    store.log_event("rolled_back", key, attempt=failed.attempt, kept_attempt=settled.attempt)
    store.end_attempt(key)
