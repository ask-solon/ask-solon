"""``LLMService``: one backend behind the run store's ``ctx.call``, the disk cache and the ledger.

A stage makes every LLM call through ``service.call(ctx, request)``:

1. ``ctx.call("llm", cache_key, request, meta)`` persists ``calls/<call_id>.json`` (request and
   response) and records a ``ModelRef`` in the manifest. Under ``replay --source recorded`` the
   answer comes from that file and the service handler is never reached.
2. Otherwise the service handler answers: disk cache first (live backends only), then the spend
   cap, then the backend.
3. One ``LlmCallRecord`` is appended to ``ledger/llm_calls.jsonl``. A live reply that the client
   rejected but the provider billed is added to the meter and gets an ``error`` row.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any

from solon.core import registry
from solon.core.contracts.ledger import CallOrigin, CostSource
from solon.core.contracts.manifest import PromptRef
from solon.core.ids import call_id as make_call_id
from solon.core.stage import Handler, StageContext
from solon.core.store import ReplayMiss, ReplaySource, utcnow
from solon.llm.cache import DiskCache, cache_key
from solon.llm.client import OpenRouterClient
from solon.llm.guard import TokenLimits, worst_case_usd
from solon.llm.ledger import Ledger, SpendMeter, make_error_record, make_record
from solon.llm.mock import MockLLM
from solon.llm.snapshot import Snapshot
from solon.llm.types import (
    BilledUsage,
    BudgetExceeded,
    CallTimedOut,
    CostGuardRefused,
    CostOverrun,
    LLMBackend,
    LLMError,
    LLMRequest,
    LLMResponse,
)


def _this_attempt(ctx: StageContext, record: Mapping[str, Any]) -> bool:
    """A live run reuses only earlier attempts. A replay has the recorded calls of one attempt and
    nothing else, so any of them may answer."""
    return ctx.source is not ReplaySource.RECORDED and record["attempt"] >= ctx.attempt


def given_record(ctx: StageContext, request: LLMRequest) -> Mapping[str, Any] | None:
    """The reply an earlier attempt of this stage was already given by a model (live or from
    the cache) to exactly this question; the first such reply counts, never a later one. A retry
    differs from the first request in attempt, cap and provider, so the match is on what was
    asked, not on the key. A cut or empty reply is no reply."""
    for record in ctx.earlier_calls(cache_key(request)):
        if record.get("kind") != "llm" or _this_attempt(ctx, record):
            continue
        asked, reply = record["request"], record["response"]
        if asked.get("task") != request.task or asked.get("model") != request.model:
            continue
        then = LLMRequest.from_payload(asked)
        if (then.messages, then.seed, then.sample_idx) != (
            request.messages,
            request.seed,
            request.sample_idx,
        ):
            continue
        if (
            reply.get("origin") not in (CallOrigin.LIVE, CallOrigin.CACHE)
            or not str(reply.get("text") or "").strip()
        ):
            continue
        if reply.get("finish_reason") not in ("length", "max_tokens"):
            return record
    return None


class LLMService:
    def __init__(
        self,
        backend: LLMBackend,
        *,
        cache: DiskCache | None = None,
        meter: SpendMeter | None = None,
        snapshot: Snapshot | None = None,
        limits: TokenLimits | None = None,
    ) -> None:
        self.backend = backend
        self.cache = cache
        self.meter = meter or SpendMeter()
        self.snapshot = snapshot
        self.limits = limits or TokenLimits()

    # --- what a stage uses --------------------------------------------------------------------

    def call(
        self, ctx: StageContext, request: LLMRequest, *, prompt: PromptRef | None = None
    ) -> LLMResponse:
        key = cache_key(request)
        if ctx.stage == "s03_panel" and (kept := given_record(ctx, request)) is not None:
            ctx.reuse(kept)  # a resumed panel keeps what it was given, the readings too
            if prompt is not None:
                ctx.note_prompt(prompt)
            return LLMResponse.from_payload(kept["response"])
        meta = {
            "model_id": request.model,
            "provider": request.provider,
            "temperature": request.temperature,
            "seed": request.seed,
            "max_tokens": request.max_tokens,
            "sample_idx": request.sample_idx,
        }
        try:
            raw = ctx.call("llm", key, request.payload(), meta)
        except LLMError as exc:
            if isinstance(exc, OfflineMiss):
                exc = exc.in_stage(ctx.stage)
            if isinstance(exc, CostOverrun):
                ctx.refusals.append(f"cost_overrun:{ctx.stage}")
            if isinstance(exc, CostGuardRefused):
                ctx.refusals.append(f"cost_guard_refused:{ctx.stage}")
            if isinstance(exc, CallTimedOut):
                ctx.refusals.append(f"call_timed_out:{request.task}")
            self._record_billed_failure(ctx, request, key, exc)
            self._record_error(ctx, request, key, exc)
            raise exc
        response = LLMResponse.from_payload(raw)
        if prompt is not None:
            ctx.note_prompt(prompt)
        origin = response.origin if _spends(ctx) else CallOrigin.REPLAY
        Ledger(ctx.store).record(
            make_record(
                run_id=ctx.store.run_id,
                stage=ctx.stage,
                attempt=ctx.attempt,
                call_id=make_call_id(ctx.stage, "llm", key),
                cache_key=key,
                request=request,
                response=response,
                origin=origin,
                created_at=utcnow(),
            )
        )
        return response

    def _record_billed_failure(
        self, ctx: StageContext, request: LLMRequest, key: str, error: LLMError
    ) -> None:
        """A rejected reply that the provider still billed gets a ledger row (origin ``error``)."""
        if error.billed is None or error.billed.cost_usd <= 0 or not _spends(ctx):
            return
        Ledger(ctx.store).record(
            make_error_record(
                run_id=ctx.store.run_id,
                stage=ctx.stage,
                attempt=ctx.attempt,
                call_id=make_call_id(ctx.stage, "llm", key),
                cache_key=key,
                request=request,
                billed=error.billed,
                created_at=utcnow(),
            )
        )

    def _record_error(
        self, ctx: StageContext, request: LLMRequest, key: str, error: LLMError
    ) -> None:
        """Every failed live call, with the provider's scrubbed reply, in ``llm_errors.jsonl``.
        A separate file: the ledger contract (``llm_calls.jsonl``) is unchanged."""
        if self.backend.origin is not CallOrigin.LIVE or not _spends(ctx):
            return
        if isinstance(error, BudgetExceeded):
            return  # nothing was sent
        ctx.store.append_log(
            "llm_errors",
            {
                "created_at": utcnow(),
                "run_id": ctx.store.run_id,
                "stage": ctx.stage,
                "attempt": ctx.attempt,
                "model": request.model,
                "status": error.status,
                "body": error.body or str(error)[:400],
                "request_hash": key,
                "cost_usd": error.cost_usd,  # the ledger's error row carries the same amount
                **_billed_detail(error),
            },
        )

    def completer(
        self, ctx: StageContext, *, prompt: PromptRef | None = None
    ) -> Callable[[LLMRequest], LLMResponse]:
        """``complete`` callable for ``structured_call``."""
        return lambda request: self.call(ctx, request, prompt=prompt)

    @staticmethod
    def cost_for(ctx: StageContext) -> float:
        """Live spend of this stage attempt so far, for the envelope's ``cost_usd``."""
        return Ledger(ctx.store).stage_cost(ctx.stage, ctx.attempt)

    # --- plumbing -----------------------------------------------------------------------------

    def handlers(self) -> dict[str, Handler]:
        """Pass as ``run_stage(..., handlers=service.handlers())``."""
        return {"llm": self.handle}

    def handle(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        request = LLMRequest.from_payload(payload)
        live = self.backend.origin is CallOrigin.LIVE
        key = cache_key(request)
        if live and self.cache is not None:
            hit = self.cache.get(key)
            if hit is not None:
                return _as_cache_hit(hit)
        held = worst = lost = 0.0
        if live:
            self.meter.check()
            sent = self.limits.bound(request)
            worst = worst_case_usd(self.snapshot, sent, self.limits.for_request(sent))
            held = self.meter.reserve(worst)
        else:
            sent = request

        def on_lost(again: bool) -> None:
            """No reply, maybe a bill: the worst case is spent, and sending again needs another."""
            nonlocal held, lost
            self.meter.release(held)
            held = 0.0
            self.meter.add(worst)
            lost += worst
            if again:
                held = self.meter.reserve(worst)

        try:
            if isinstance(self.backend, OpenRouterClient):  # the one backend that sends again
                response = self.backend.complete(sent, on_lost)
            else:
                response = self.backend.complete(sent)
        except CallTimedOut as exc:
            if (
                live
            ):  # unknown whether it was billed: count its worst case, flagged on the ledger row
                exc.billed = BilledUsage(
                    cost_usd=worst + lost, cost_source=CostSource.ESTIMATE, provider=None
                )
                self.meter.add(worst)
            raise
        except LLMError as exc:
            if live:
                self.meter.add(exc.cost_usd)  # a rejected reply is still billed
                exc.billed = _with_lost(exc.billed, lost)
            raise
        finally:
            self.meter.release(held)
        if live:
            self.meter.add(response.cost_usd)
            if held > 0 and response.cost_usd > held * (1 + 1e-9):
                reason = (
                    f"{request.task} on {request.model} billed ${response.cost_usd:.6f} against a "
                    f"${held:.6f} worst case"
                )
                self.meter.mark_overrun(reason)
                raise CostOverrun(
                    reason,
                    billed=BilledUsage(
                        cost_usd=response.cost_usd + lost,
                        cost_source=response.cost_source,
                        prompt_tokens=response.prompt_tokens,
                        completion_tokens=response.completion_tokens,
                        cached_tokens=response.cached_tokens,
                        cache_write_tokens=response.cache_write_tokens,
                        provider=response.provider,
                        latency_ms=response.latency_ms,
                    ),
                )
            if lost:  # one ledger row holds the call and the replies that never came back
                response = response.model_copy(
                    update={
                        "cost_usd": response.cost_usd + lost,
                        "cost_source": CostSource.ESTIMATE,
                    }
                )
            # A cut answer is a failed slot (S3): kept out, so that asking it again asks the model.
            cut = request.task == "s3_answer" and response.finish_reason in ("length", "max_tokens")
            if self.cache is not None and not cut:
                self.cache.put(key, response.payload())
        return response.payload()


def _with_lost(billed: BilledUsage | None, lost: float) -> BilledUsage | None:
    if not lost:
        return billed
    billed = billed or BilledUsage()
    return replace(billed, cost_usd=billed.cost_usd + lost, cost_source=CostSource.ESTIMATE)


def _billed_detail(error: LLMError) -> dict[str, Any]:
    """how an empty or cut reply ended (``finish_reason``) and how much of its tokens went on
    hidden reasoning, so a reasoning model that burned its cap shows up in ``llm_errors.jsonl``."""
    billed = error.billed
    if billed is None or (billed.finish_reason is None and billed.reasoning_tokens is None):
        return {}
    return {
        "finish_reason": billed.finish_reason,
        "reasoning_tokens": billed.reasoning_tokens,
        "completion_tokens": billed.completion_tokens,
    }


def _spends(ctx: StageContext) -> bool:
    """True for a normal run and for ``replay --source live``: the ledger keeps the real origin."""
    return ctx.source is None or ctx.source is ReplaySource.LIVE


def _as_cache_hit(stored: Mapping[str, Any]) -> dict[str, Any]:
    return {
        **stored,
        "origin": CallOrigin.CACHE.value,
        "cost_usd": 0.0,
        "cost_source": CostSource.NONE.value,
    }


class OfflineMiss(LLMError):
    """no ``--live`` on this invocation and the reply is not cached: nothing was sent."""

    def __init__(self, task: str, stage: str | None = None) -> None:
        where = f"stage {stage}: " if stage else ""
        super().__init__(
            f"{where}no cached reply for {task} and this run was not started with --live; "
            "re-run with --live to make the paid call"
        )
        self.task = task

    def in_stage(self, stage: str) -> OfflineMiss:
        return OfflineMiss(self.task, stage)


def offline_handler(cache: DiskCache) -> Handler:
    """A live run continued without ``--live``: answer from the disk cache, never reach a model;
    a miss is an ``OfflineMiss`` that names the stage (added by ``LLMService.call``)."""

    def handle(payload: Mapping[str, Any]) -> dict[str, Any]:
        request = LLMRequest.from_payload(payload)
        hit = cache.get(cache_key(request))
        if hit is None:
            raise OfflineMiss(request.task)
        return _as_cache_hit(hit)

    return handle


def cache_only_handler(cache: DiskCache) -> Handler:
    """Replay ``--source cache``: answer from the disk cache, never from a model."""

    def handle(payload: Mapping[str, Any]) -> dict[str, Any]:
        hit = cache.get(cache_key(LLMRequest.from_payload(payload)))
        if hit is None:
            raise ReplayMiss(payload)
        return _as_cache_hit(hit)

    return handle


def register_replay_handlers(
    *, mock: Callable[[], MockLLM] | None = None, cache: Callable[[], DiskCache] | None = None
) -> None:
    """Supply the ``llm`` handlers for ``solon replay --source mock`` and ``--source cache``."""
    make_mock = mock or MockLLM
    make_cache = cache or DiskCache
    registry.register_handlers("mock", lambda: LLMService(make_mock()).handlers())
    registry.register_handlers("cache", lambda: {"llm": cache_only_handler(make_cache())})
