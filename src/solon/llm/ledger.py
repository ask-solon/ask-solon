"""The LLM ledger: ``ledger/llm_calls.jsonl`` per run, plus a shared spend meter for caps.

``Ledger`` is a thin view over a run store's append-only log. ``SpendMeter`` is the in-memory
running total a pilot shares across runs so it can stop cleanly at ``--max-cost``.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from datetime import datetime

from solon.core.contracts.ledger import CallOrigin, CostSource, LlmCallRecord
from solon.core.store import RunStore
from solon.llm.snapshot import Snapshot
from solon.llm.types import BilledUsage, BudgetExceeded, CostGuardRefused, LLMRequest, LLMResponse

LOG = "llm_calls"


class Ledger:
    def __init__(self, store: RunStore) -> None:
        self.store = store

    def entries(self) -> list[LlmCallRecord]:
        return [LlmCallRecord.model_validate(e) for e in self.store.read_log(LOG)]

    def record(self, entry: LlmCallRecord) -> None:
        self.store.append_log(LOG, entry)

    def total_cost(self) -> float:
        return round(sum(e.cost_usd for e in self.entries()), 6)

    def stage_cost(self, stage: str, attempt: int | None = None) -> float:
        picked = self._pick(stage, attempt)
        return round(sum(e.cost_usd for e in picked), 6)

    def stage_calls(self, stage: str, attempt: int | None = None) -> int:
        """Calls that went out to the model (live or mock), not cache hits or replays."""
        return sum(
            1 for e in self._pick(stage, attempt) if e.origin in (CallOrigin.LIVE, CallOrigin.MOCK)
        )

    def _pick(self, stage: str, attempt: int | None) -> Sequence[LlmCallRecord]:
        return [
            e
            for e in self.entries()
            if e.stage == stage and (attempt is None or e.attempt == attempt)
        ]


class SpendMeter:
    """Running live spend with an optional cap. Thread-safe; share one across runs."""

    def __init__(
        self, cap_usd: float | None = None, *, other_spend: Callable[[], float] | None = None
    ) -> None:
        self.cap_usd = cap_usd
        self._other = other_spend or (lambda: 0.0)
        """Spend outside this meter (a run's paid adapters), read afresh at every check."""
        self._total = 0.0
        self._held = 0.0
        self._overrun: str | None = None
        self._lock = threading.Lock()

    @property
    def total(self) -> float:
        other = self._other()
        with self._lock:
            return self._total + other

    def add(self, cost_usd: float) -> float:
        with self._lock:
            self._total += cost_usd
            return self._total

    def check(self) -> None:
        """Raise ``BudgetExceeded`` once the total has reached the cap."""
        if self._overrun is not None:
            raise CostGuardRefused(f"no further calls: {self._overrun}")
        if self.cap_usd is not None and self.total >= self.cap_usd:
            raise BudgetExceeded(f"spend cap reached: ${self.total:.4f} of ${self.cap_usd:.4f}")

    def mark_overrun(self, reason: str) -> None:
        """a call billed above its hold (the ceiling failed); stop all calls."""
        with self._lock:
            self._overrun = self._overrun or reason

    @property
    def overrun(self) -> str | None:
        with self._lock:
            return self._overrun

    def reserve(self, worst_usd: float) -> float:
        """hold ``worst_usd`` for a call about to be sent; refuse it if spent + held + this
        would cross the cap. Release the hold with ``release`` once the call has been billed."""
        other = self._other()
        with self._lock:
            spent = self._total + other
            if self.cap_usd is not None and spent + self._held + worst_usd > self.cap_usd:
                raise CostGuardRefused(
                    f"worst case ${worst_usd:.4f} on top of ${spent:.4f} spent and "
                    f"${self._held:.4f} in flight would pass the ${self.cap_usd:.4f} cap"
                )
            self._held += worst_usd
            return worst_usd

    def release(self, held_usd: float) -> None:
        with self._lock:
            self._held = max(0.0, self._held - held_usd)


def estimate(
    snapshot: Snapshot | None,
    model_id: str,
    prompt: int,
    completion: int,
    *,
    cached: int = 0,
    written: int = 0,
) -> float | None:
    """Cost from snapshot pricing, or None when the model is unknown."""
    info = snapshot.get(model_id) if snapshot else None
    if info is None:
        return None
    return round(info.estimate_cost(prompt, completion, cached=cached, written=written), 8)


def make_record(
    *,
    run_id: str,
    stage: str,
    attempt: int,
    call_id: str,
    cache_key: str,
    request: LLMRequest,
    response: LLMResponse,
    origin: CallOrigin,
    created_at: datetime,
) -> LlmCallRecord:
    """Ledger line for one call. Only a live call is charged: cache, mock and replay cost 0."""
    live = origin is CallOrigin.LIVE
    return LlmCallRecord(
        created_at=created_at,
        run_id=run_id,
        stage=stage,
        attempt=attempt,
        call_id=call_id,
        task=request.task,
        model_id=request.model,
        vendor=request.vendor,
        provider=response.provider,
        sample_idx=request.sample_idx,
        repair=request.attempt > 0,
        cache_key=cache_key,
        origin=origin,
        prompt_tokens=response.prompt_tokens,
        completion_tokens=response.completion_tokens,
        cached_tokens=response.cached_tokens,
        cache_write_tokens=response.cache_write_tokens,
        cost_usd=response.cost_usd if live else 0.0,
        cost_source=response.cost_source if live else CostSource.NONE,
        latency_ms=response.latency_ms,
    )


def make_error_record(
    *,
    run_id: str,
    stage: str,
    attempt: int,
    call_id: str,
    cache_key: str,
    request: LLMRequest,
    billed: BilledUsage,
    created_at: datetime,
) -> LlmCallRecord:
    """Ledger line for a billed reply the client rejected: origin ``error``, the real cost."""
    return LlmCallRecord(
        created_at=created_at,
        run_id=run_id,
        stage=stage,
        attempt=attempt,
        call_id=call_id,
        task=request.task,
        model_id=request.model,
        vendor=request.vendor,
        provider=billed.provider,
        sample_idx=request.sample_idx,
        repair=request.attempt > 0,
        cache_key=cache_key,
        origin=CallOrigin.ERROR,
        prompt_tokens=billed.prompt_tokens,
        completion_tokens=billed.completion_tokens,
        cached_tokens=billed.cached_tokens,
        cache_write_tokens=billed.cache_write_tokens,
        cost_usd=billed.cost_usd,
        cost_source=billed.cost_source,
        latency_ms=billed.latency_ms,
    )


def llm_spend(store: RunStore) -> float:
    """Model-call spend of one run from ``llm_calls.jsonl`` alone (no adapter rows)."""
    try:
        return round(sum(float(r.get("cost_usd", 0.0)) for r in store.read_log(LOG)), 8)
    except (OSError, ValueError):
        return 0.0  # a line that is still being written


def adapter_spend(store: RunStore) -> float:
    return round(run_spend(store) - llm_spend(store), 8)


def run_spend(store: RunStore, mock_call_usd: float = 0.0) -> float:
    """Ledger spend of one run, plus ``mock_call_usd`` for every mock model call."""
    total = 0.0
    for log in ("llm_calls", "adapter_calls"):
        try:
            rows = store.read_log(log)
        except (OSError, ValueError):
            continue  # a line that is still being written
        for row in rows:
            total += float(row.get("cost_usd", 0.0))
            if log == "llm_calls" and row.get("origin") == "mock":
                total += mock_call_usd
    return round(total, 8)
