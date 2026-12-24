"""Structured output: a json_schema ``response_format`` plus one repair call.

``structured_call`` takes any ``complete(request) -> LLMResponse`` callable, so stages pass
``lambda r: service.call(ctx, r)`` and every attempt is persisted and ledgered. The reply is
validated against the pydantic model; if it is not valid JSON of that shape, one repair call
shows the model its error. A second failure raises ``StructuredError``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from solon.llm.types import BilledUsage, EmptyReplyError, LLMError, LLMRequest, LLMResponse, Message

FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


class StructuredError(LLMError):
    """The model did not return valid JSON of the requested shape, even after a repair call."""

    def __init__(
        self, task: str, errors: str, text: str, *, empty: bool = False, truncated: bool = False
    ) -> None:
        super().__init__(f"{task}: invalid structured reply after repair: {errors}")
        self.task = task
        self.errors = errors
        self.text = text
        self.empty = empty
        """The reply was empty (D33c: all of ``max_tokens`` went on hidden reasoning)."""
        self.truncated = truncated
        """The last reply stopped at ``max_tokens`` (``finish_reason=length``) and did not parse."""


def failure_flag(exc: StructuredError) -> str | None:
    """``empty_reply:<task>`` or ``truncated_reply:<task>`` for a call cut off by its token cap."""
    if exc.empty:
        return f"empty_reply:{exc.task}"
    if exc.truncated:
        return f"truncated_reply:{exc.task}"
    return None


def _complete(
    complete: Callable[[LLMRequest], LLMResponse],
    request: LLMRequest,
    *,
    retry: bool,
    empty_cap: int | None = None,
) -> tuple[LLMResponse, LLMRequest]:
    """One call; an empty reply is retried once on the same model at another provider (the
    one that answered is skipped; a new attempt), at ``empty_cap`` when given (a larger
    cap), else at the same cap. It then fails soft as a ``StructuredError`` (``empty``) that every
    stage already catches (D33c). Returns the reply and the request that got it (a repair is
    asked at the cap and reasoning settings of that request)."""
    try:
        return complete(request), request
    except EmptyReplyError as exc:
        if not retry:
            raise StructuredError(request.task, "empty reply", "", empty=True) from exc
        served = exc.billed.provider if exc.billed is not None else None
        if reasoning_bound(exc.billed, request):
            empty_cap = None  # a bigger cap would only buy more hidden reasoning
    return _resend_soft(complete, request, served, empty_cap)


REASONING_BOUND = 0.9


def reasoning_bound(billed: BilledUsage | None, request: LLMRequest) -> bool:
    """the empty reply is all hidden reasoning (>= 90% of the cap it was given)."""
    if billed is None or billed.reasoning_tokens is None or not request.max_tokens:
        return False
    return billed.reasoning_tokens >= REASONING_BOUND * request.max_tokens


def _resend_soft(
    complete: Callable[[LLMRequest], LLMResponse],
    request: LLMRequest,
    served: str | None,
    cap: int | None,
) -> tuple[LLMResponse, LLMRequest]:
    try:
        return resend(complete, request, served, cap)
    except EmptyReplyError as exc:
        raise StructuredError(request.task, "empty reply", "", empty=True) from exc


def ignored_everywhere(exc: LLMError) -> bool:
    """OpenRouter's 404 ``All providers have been ignored``: every endpoint of the model was in
    ``provider.ignore`` (a model with a single first-party endpoint)."""
    return exc.status == 404 and "ignored" in f"{exc} {exc.body}".lower()


def resend(
    complete: Callable[[LLMRequest], LLMResponse],
    request: LLMRequest,
    served: str | None,
    cap: int | None = None,
) -> tuple[LLMResponse, LLMRequest]:
    """the same model asked again at another provider (``elsewhere``); when it has none (404
    ``All providers have been ignored``) at the provider that failed, so a single-endpoint model
    still gets its retry. Returns the reply and the request that got it."""
    again = elsewhere(request, served, cap)
    try:
        return complete(again), again
    except LLMError as exc:
        if not ignored_everywhere(exc):
            raise
    same = again.model_copy(update={"avoid_providers": request.avoid_providers})
    return complete(same), same


def elsewhere(request: LLMRequest, served: str | None, cap: int | None = None) -> LLMRequest:
    """The same call (same model) as a new attempt that skips the provider that just failed it;
    ``cap`` replaces ``max_tokens`` when given."""
    avoid = request.avoid_providers
    if served and request.provider is None and served not in avoid:
        avoid = (*avoid, served)
    update: dict[str, object] = {"attempt": request.attempt + 1, "avoid_providers": avoid}
    if cap is not None:
        update["max_tokens"] = cap
    return request.model_copy(update=update)


@dataclass(frozen=True)
class Structured[M: BaseModel]:
    value: M
    responses: tuple[LLMResponse, ...]

    @property
    def repaired(self) -> bool:
        return len(self.responses) > 1


def json_schema_format(model: type[BaseModel], *, strict: bool = False) -> dict[str, object]:
    """The ``response_format`` for ``model``. Not strict by default: pydantic optionals are not
    allowed by strict mode, and the reply is validated (and repaired) here anyway."""
    return {
        "type": "json_schema",
        "json_schema": {
            "name": model.__name__,
            "strict": strict,
            "schema": model.model_json_schema(),
        },
    }


def parse_reply[M: BaseModel](text: str, model: type[M]) -> M:
    """Parse a reply, tolerating a surrounding Markdown code fence."""
    fenced = FENCE.match(text)
    body = fenced.group(1) if fenced else text.strip()
    return model.model_validate(json.loads(body))


def structured_call[M: BaseModel](
    complete: Callable[[LLMRequest], LLMResponse],
    request: LLMRequest,
    model: type[M],
    *,
    repair: bool = True,
    strict: bool = False,
    empty_cap: int | None = None,
) -> Structured[M]:
    """``empty_cap``: the cap of the one retry of a reply that came back empty or cut at its cap
    (); ``None`` keeps the cap ()."""
    first = request.model_copy(update={"response_format": json_schema_format(model, strict=strict)})
    response, sent = _complete(complete, first, retry=True, empty_cap=empty_cap)
    try:
        return Structured(parse_reply(response.text, model), (response,))
    except (ValueError, ValidationError) as exc:
        error = _short(exc)
        if not repair:
            raise StructuredError(
                request.task, error, response.text, truncated=_cut(response)
            ) from exc
        if _cut(response) and request.reasoning is not None:
            # a helper reply cut at its cap is not repaired (the cap would cut it again); the
            # same call goes to another provider.
            again, _ = _resend_soft(complete, first, response.provider, empty_cap)
            try:
                return Structured(parse_reply(again.text, model), (response, again))
            except (ValueError, ValidationError) as exc2:
                raise StructuredError(
                    request.task, _short(exc2), again.text, truncated=_cut(again)
                ) from exc2
    # the repair is asked at the cap and reasoning of the attempt whose reply it repairs
    # (``sent``: the first call, or its retry at ``empty_cap``), and an empty reply gets the same
    # one same-model retry as any other call.
    retry = sent.model_copy(
        update={
            "attempt": sent.attempt + 1,
            "messages": (
                *sent.messages,
                Message(role="assistant", content=response.text),
                Message(
                    role="user",
                    content=(
                        f"That reply was not valid: {error}\n"
                        "Reply again with only the corrected JSON object, nothing else."
                    ),
                ),
            ),
        }
    )
    second, _ = _complete(complete, retry, retry=True, empty_cap=empty_cap)
    try:
        return Structured(parse_reply(second.text, model), (response, second))
    except (ValueError, ValidationError) as exc:
        raise StructuredError(
            request.task, _short(exc), second.text, truncated=_cut(second)
        ) from exc


def _cut(response: LLMResponse) -> bool:
    return response.finish_reason == "length"


def _short(exc: Exception, limit: int = 600) -> str:
    text = " ".join(str(exc).split())
    return text if len(text) <= limit else text[: limit - 3] + "..."
