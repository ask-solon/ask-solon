"""``manifest.json``: the index of one run. Only edits this file."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import Field, SerializerFunctionWrapHandler, model_serializer

from solon.core.contracts.common import SCHEMA_VERSION, ArtifactRef, Frozen, StageStatus


class AssetPackRef(Frozen):
    version: str
    sha256: str


class PromptRef(Frozen):
    prompt_id: str
    version: str
    template_sha256: str
    rendered_sha256: str


class ModelRef(Frozen):
    call_id: str
    model_id: str
    provider: str | None = None
    temperature: float | None = None
    seed: int | None = None
    max_tokens: int | None = None
    sample_idx: int | None = None


class AdapterRef(Frozen):
    call_id: str
    adapter: str
    vendor: str
    mode: str
    params: dict[str, Any] = Field(default_factory=dict)


class LastFailure(Frozen):
    """A failed re-run that left the settled attempt in place (). Its files are kept in
    ``history/<attempt>/``; the stage's own record is still the settled one."""

    attempt: int = Field(ge=1)
    input_sha256: str | None = None
    ended_at: datetime | None = None
    error: str | None = None


class StageRecord(Frozen):
    index: int = Field(ge=0)
    status: StageStatus = StageStatus.PENDING
    attempt: int = Field(default=0, ge=0)
    started_at: datetime | None = None
    ended_at: datetime | None = None
    duration_ms: int | None = None
    input_sha256: str | None = None
    output_sha256: str | None = None
    artifacts: tuple[ArtifactRef, ...] = ()
    prompts: tuple[PromptRef, ...] = ()
    models: tuple[ModelRef, ...] = ()
    adapters: tuple[AdapterRef, ...] = ()
    cost_usd: float = 0.0
    error: str | None = None
    calls_sha256: str | None = None
    """Digest of the stage's ``calls/*.json`` (); None on a run made before it."""
    last_failure: LastFailure | None = None
    """a later attempt failed and was rolled back; this record is the settled one."""

    @model_serializer(mode="wrap")
    def _omit_empty_last_failure(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """No ``last_failure: null`` in the file or the hash: a record made before 
        keeps its bytes, and so does every hash taken over it (the S16 manifest digest)."""
        data = handler(self)
        if data.get("last_failure") is None:
            data.pop("last_failure", None)
        return data


class Totals(Frozen):
    cost_usd: float = 0.0
    """Cost of the settled stage attempts only (superseded attempts are not in it)."""
    spent_usd: float | None = None
    """money actually spent, summed from the ledger over every attempt, superseded
    ones included. The spend cap and ``--max-cost`` use this. ``None`` on a run made before it."""
    duration_ms: int = 0
    llm_calls: int = 0
    adapter_calls: int = 0

    @model_serializer(mode="wrap")
    def _omit_unset_spent(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """No ``spent_usd: null`` for a run made before its bytes stay as they were."""
        data = handler(self)
        if data.get("spent_usd") is None:
            data.pop("spent_usd", None)
        return data


class CodeState(Frozen):
    """The code that asked the panel: the git commit the program started on, and whether nothing
    was changed on top of it, when it started and when S3 ended."""

    commit: str
    clean: bool
    attempt: int | None = Field(default=None, exclude_if=lambda v: v is None)
    """The S3 attempt it ran: a resumed run shows which code asked which answers."""
    ended_commit: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """The checkout's commit when S3 ended, only when it was another one."""


class RunManifest(Frozen):
    schema_version: int = SCHEMA_VERSION
    run_id: str
    solon_version: str
    config_shas: dict[str, str] = Field(default_factory=dict)
    asset_pack: AssetPackRef | None = None
    text_mode: Literal["live", "mock"] | None = None
    """fixed when the run first runs; continuations inherit it (``solon.cli.run_mode``).
    ``None`` on a run made before the field existed."""
    flags: tuple[str, ...] = ()
    """Run-level notes, e.g. ``upstream_frozen:<stage>:<config keys>`` (PIPELINE-)."""
    asked_by: tuple[CodeState, ...] = Field(default=(), exclude_if=lambda v: not v)
    """One entry per live attempt of S3, oldest first; empty on a run made before the field."""
    stage_order: tuple[str, ...]
    stages: dict[str, StageRecord]
    totals: Totals = Field(default_factory=Totals)

    def with_stage(self, key: str, record: StageRecord) -> RunManifest:
        """Return a new manifest with ``record`` stored under ``key`` and totals recomputed."""
        if key not in self.stage_order:
            raise KeyError(f"unknown stage {key!r}")
        stages = {**self.stages, key: record}
        return self.model_copy(update={"stages": stages, "totals": compute_totals(stages)})


def compute_totals(stages: dict[str, StageRecord]) -> Totals:
    records = list(stages.values())
    return Totals(
        cost_usd=round(sum(r.cost_usd for r in records), 6),
        duration_ms=sum(r.duration_ms or 0 for r in records),
        llm_calls=sum(len(r.models) for r in records),
        adapter_calls=sum(len(r.adapters) for r in records),
    )
