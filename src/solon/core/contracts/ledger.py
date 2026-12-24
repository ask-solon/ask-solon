"""``ledger/llm_calls.jsonl``: one line per LLM call, append-only. owns this file.

``cost_usd`` is what the call cost *this time*: zero for a cache hit, a mock answer or a replay.
``cost_source`` says where a live cost came from: the provider's ``usage.cost``, an estimate from
the pricing snapshot, or nothing (unknown model). An ``error`` row is a billed reply that the
client rejected: it carries the real cost and is counted in every total."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import Field

from solon.core.contracts.common import SCHEMA_VERSION, Frozen


class CallOrigin(StrEnum):
    LIVE = "live"
    CACHE = "cache"
    MOCK = "mock"
    REPLAY = "replay"
    ERROR = "error"
    """A live call that failed (empty or unusable reply) but was still billed."""


class CostSource(StrEnum):
    USAGE = "usage"
    ESTIMATE = "estimate"
    NONE = "none"


class LlmCallRecord(Frozen):
    schema_version: int = SCHEMA_VERSION
    created_at: datetime
    run_id: str
    stage: str
    attempt: int = Field(ge=0)
    call_id: str
    task: str
    model_id: str
    vendor: str
    provider: str | None = None
    sample_idx: int = Field(default=0, ge=0)
    repair: bool = False
    """True for the single repair call that follows an invalid structured reply."""
    cache_key: str
    origin: CallOrigin
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    cached_tokens: int = Field(default=0, ge=0)
    """Of ``prompt_tokens``, those read from the provider's prompt cache (billed at a discount)."""
    cache_write_tokens: int = Field(default=0, ge=0)
    """Of ``prompt_tokens``, those written to that cache (some providers charge extra for it)."""
    cost_usd: float = Field(default=0.0, ge=0)
    cost_source: CostSource = CostSource.NONE
    latency_ms: int = Field(default=0, ge=0)


SCHEMAS = (LlmCallRecord,)
