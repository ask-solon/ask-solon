"""cost guard: a per-task ``max_tokens`` and the worst-case price of one call.

The guard works on the call that is about to be sent, not on the request that was keyed: the
cache key hashes the request as the stage wrote it, so filling in ``max_tokens`` here keeps every
cached answer reachable. Reasoning tokens are billed as output and ``max_tokens`` bounds them, so
``prompt tokens x input price + max_tokens x output price`` is a true ceiling for one call."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from solon.llm.snapshot import Snapshot
from solon.llm.types import LLMRequest

CHARS_PER_TOKEN = 4.0
"""English runs near 4 characters a token. Never used alone: see ``BYTES_PER_TOKEN``."""
BYTES_PER_TOKEN = 3.0
"""a token is at least 3 UTF-8 bytes of the text, so ``bytes / 3`` cannot undercount.
ASCII is 1 byte a character (3 chars a token, as before); CJK is 3 bytes a character and runs near
1 token a character (30k characters = 90k bytes = 30k tokens, where 3 chars a token said 10k)."""
FALLBACK_MAX_TOKENS = 8000


@dataclass(frozen=True)
class TokenLimits:
    """``[llm_guard]`` in gates.toml: the output ceiling of a call, by prompt task."""

    default: int = FALLBACK_MAX_TOKENS
    by_task: Mapping[str, int] = field(default_factory=dict)
    deadline_s: float = 600.0
    """Wall-clock limit of one request, HTTP retries included (``request_deadline_s``)."""
    send_max_price: bool = True
    """send OpenRouter ``provider.max_price`` = the snapshot list price, so no
    provider can bill above it. Not live-verified: switch off here if OpenRouter rejects it."""

    def for_request(self, request: LLMRequest) -> int:
        if request.max_tokens is not None:
            return request.max_tokens
        return int(self.by_task.get(request.task, self.default))

    def bound(self, request: LLMRequest) -> LLMRequest:
        """``request`` with its ``max_tokens`` filled in (the same object when already set)."""
        if request.max_tokens is not None:
            return request
        return request.model_copy(update={"max_tokens": self.for_request(request)})

    @classmethod
    def from_config(cls, section: Mapping[str, Any] | None) -> TokenLimits:
        if not section:
            return cls()
        tasks = section.get("task_max_tokens", {})
        return cls(
            default=int(section.get("default_max_tokens", FALLBACK_MAX_TOKENS)),
            by_task={str(k): int(v) for k, v in tasks.items()},
            deadline_s=float(section.get("request_deadline_s", 600.0)),
            send_max_price=bool(section.get("send_max_price", True)),
        )


def estimate_prompt_tokens(request: LLMRequest) -> int:
    """At least the real count: the larger of chars / 4 and UTF-8 bytes / 3 (see the constants)."""
    text = [m.content for m in request.messages]
    if request.response_format is not None:
        text.append(json.dumps(request.response_format, separators=(",", ":")))
    chars = sum(len(t) for t in text)
    size = sum(len(t.encode("utf-8", "replace")) for t in text)
    return math.ceil(max(chars / CHARS_PER_TOKEN, size / BYTES_PER_TOKEN))


def with_ceilings(snapshot: Snapshot, section: Mapping[str, Any] | None) -> Snapshot:
    """``snapshot`` with the ceilings of ``[llm_guard.max_price]`` (USD per million tokens)."""
    models = dict(snapshot.models)
    for model_id, limit in (section or {}).get("max_price", {}).items():
        if model_id in models:
            ceiling = (float(limit["prompt"]) / 1e6, float(limit["completion"]) / 1e6)
            models[model_id] = replace(models[model_id], max_price=ceiling)
    return replace(snapshot, models=models)


def list_prices(snapshot: Snapshot | None, model_id: str) -> tuple[float, float] | None:
    """(prompt, completion) USD per token at most: the list price, or the model's own ceiling. An
    unlisted model is priced as the dearest listed one."""
    if snapshot is None or not snapshot.models:
        return None
    info = snapshot.get(model_id)
    if info is not None:
        return info.max_price or (info.prompt_price, info.completion_price)
    return (
        max(m.prompt_price for m in snapshot.models.values()),
        max(m.completion_price for m in snapshot.models.values()),
    )


def worst_case_usd(snapshot: Snapshot | None, request: LLMRequest, max_tokens: int) -> float:
    """Ceiling on the price of one call, given that the provider bills at most the list price
    (``provider.max_price`` makes OpenRouter enforce that). Where writing to the prompt cache costs
    more than plain input, the whole prompt is priced as written."""
    prices = list_prices(snapshot, request.model)
    if prices is None:
        return 0.0
    info = snapshot.get(request.model) if snapshot else None
    prompt_price = max(prices[0], (info.cache_write_price or 0.0) if info else 0.0)
    return estimate_prompt_tokens(request) * prompt_price + max_tokens * prices[1]
