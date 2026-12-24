"""Request and response types of the LLM layer, plus the backend protocol.

Both are frozen pydantic models whose ``model_dump`` is exactly what ``ctx.call`` persists in
``calls/<call_id>.json`` (``request`` and ``response``), so a recorded call carries everything
needed to replay it.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from pydantic import Field

from solon.core.contracts.common import Frozen
from solon.core.contracts.ledger import CallOrigin, CostSource


@dataclass(frozen=True)
class BilledUsage:
    """What the provider charged for a reply that was then rejected (empty, no choices)."""

    cost_usd: float = 0.0
    cost_source: CostSource = CostSource.NONE
    prompt_tokens: int = 0
    completion_tokens: int = 0
    provider: str | None = None
    latency_ms: int = 0
    finish_reason: str | None = None
    reasoning_tokens: int | None = None
    """of ``completion_tokens``, the hidden reasoning (``None`` = the provider did not say)."""
    cached_tokens: int = 0
    cache_write_tokens: int = 0


class LLMError(RuntimeError):
    """An LLM call failed after retries, or the reply was unusable.

    ``billed`` is set when the provider still charged for the call, so the spend meter and the
    ledger can count it.
    """

    def __init__(
        self,
        message: str,
        *,
        billed: BilledUsage | None = None,
        status: int | None = None,
        body: str = "",
    ) -> None:
        super().__init__(message)
        self.billed = billed
        self.status = status
        self.body = body
        """The provider's error body, already scrubbed and truncated (see ``solon.core.http``)."""

    @property
    def cost_usd(self) -> float:
        return self.billed.cost_usd if self.billed is not None else 0.0


class CallTimedOut(LLMError):
    """The completion POST hit a read timeout or the wall-clock deadline and was not re-sent. The
    provider may have billed it, so ``LLMService`` charges the call's worst case."""


class EmptyReplyError(LLMError):
    """The provider answered with no text (a reasoning model spent all of ``max_tokens``, D33b)."""


class BudgetExceeded(LLMError):
    """The spend cap was reached; nothing further is called."""


class CostGuardRefused(BudgetExceeded):
    """the worst case of this call would take the spend past the cap; it was not sent."""


class CostOverrun(BudgetExceeded):
    """a call was billed more than the worst case held for it. The stage fails, the run
    is flagged ``cost_overrun`` and the meter refuses every later call."""


class Message(Frozen):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMRequest(Frozen):
    task: str
    """Prompt task name (front matter ``task``). ``MockLLM`` dispatches on it."""
    model: str
    messages: tuple[Message, ...] = Field(min_length=1)
    temperature: float = Field(default=0.0, ge=0, le=2)
    seed: int | None = None
    max_tokens: int | None = Field(default=None, gt=0)
    sample_idx: int = Field(default=0, ge=0)
    """Part of the cache key: three samples of one prompt are three different calls."""
    attempt: int = Field(default=0, ge=0)
    """0 for the first call, 1 for the structured-output repair call."""
    response_format: dict[str, Any] | None = None
    provider: str | None = None
    """Pin to one OpenRouter provider; fallbacks are always off when pinned."""
    reasoning: Literal["off", "minimal", "low"] | None = None
    """ask a reasoning provider to think not at all (``off``) or as little as it allows.
    ``low`` (effort low) for the S2-S7 writer, panel and judge tasks."""
    reasoning_tokens: int | None = Field(default=None, gt=0)
    """bound the hidden reasoning to this many tokens (``reasoning.max_tokens``); wins over
    ``reasoning``'s effort word. Set only by a per-model profile."""
    avoid_providers: tuple[str, ...] = ()
    """providers OpenRouter must skip (the one whose reply came back empty or cut)."""
    require_parameters: bool = False
    """D43j: send ``provider.require_parameters``, so OpenRouter routes only to a provider that
    supports every parameter sent (``response_format``): one that ignores the schema is out."""
    prefix_chars: int = Field(default=0, ge=0)
    """The first message starts with this many characters that every call of ``session`` shares, so
    a provider with prompt caching bills them once in full and then at a discount."""
    session: str | None = None
    """OpenRouter ``session_id``: later calls to a model go to the provider holding the cache."""

    @property
    def vendor(self) -> str:
        return self.model.split("/", 1)[0]

    def payload(self) -> dict[str, Any]:
        """The persisted form. The fields are left out at their defaults, so the cache key of
        every request that does not use them is the one it had before they existed."""
        data = self.model_dump(mode="json")
        if self.reasoning is None:
            data.pop("reasoning", None)
        if self.reasoning_tokens is None:
            data.pop("reasoning_tokens", None)
        if not self.avoid_providers:
            data.pop("avoid_providers", None)
        if not self.require_parameters:
            data.pop("require_parameters", None)
        if not self.prefix_chars:
            data.pop("prefix_chars", None)
        if self.session is None:
            data.pop("session", None)
        return data

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> LLMRequest:
        return cls.model_validate(dict(payload))


class LLMResponse(Frozen):
    text: str
    model: str
    provider: str | None = None
    finish_reason: str | None = None
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    cached_tokens: int = Field(default=0, ge=0)
    """Of ``prompt_tokens``, those read from the provider's prompt cache (billed at a discount)."""
    cache_write_tokens: int = Field(default=0, ge=0)
    cost_usd: float = Field(default=0.0, ge=0)
    cost_source: CostSource = CostSource.NONE
    generation_id: str | None = Field(default=None, exclude_if=lambda v: v is None)
    """OpenRouter's id of the generation (``None``: recorded before it was kept, or no call)."""
    latency_ms: int = Field(default=0, ge=0)
    origin: CallOrigin = CallOrigin.LIVE

    def payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> LLMResponse:
        return cls.model_validate(dict(payload))


class LLMBackend(Protocol):
    """Anything that can answer a request: the OpenRouter client or ``MockLLM``."""

    origin: CallOrigin

    def complete(self, request: LLMRequest) -> LLMResponse: ...
