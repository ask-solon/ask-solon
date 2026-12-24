"""OpenRouter chat-completions client.

Timeouts, retries (3, with backoff that honours ``Retry-After``) and the transport hook come
from ``solon.core.http``. Requests ask for ``usage.include`` so the ledger gets the real cost, pin
one
provider with fallbacks off when the request names one, and drop parameters the snapshot says the
model does not support (``seed`` for the utility models, ``response_format`` where unsupported).
The API key is read from ``OPENROUTER_API_KEY`` by name and never logged or stored.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import httpx

from solon.core.config import env
from solon.core.contracts.ledger import CallOrigin, CostSource
from solon.core.http import HttpError, RequestTimedOut, make_client, request_with_retry
from solon.llm.guard import list_prices
from solon.llm.ledger import estimate
from solon.llm.schema_filter import sanitize_response_format
from solon.llm.snapshot import ModelInfo, Snapshot
from solon.llm.types import (
    BilledUsage,
    CallTimedOut,
    EmptyReplyError,
    LLMError,
    LLMRequest,
    LLMResponse,
)

OPENROUTER_URL = "https://openrouter.ai/api/v1"
API_KEY_ENV = "OPENROUTER_API_KEY"
DEFAULT_DEADLINE_S = 600.0
"""Wall-clock limit of one request, retries included (``[llm_guard] request_deadline_s``)."""
STRUCTURED_PARAMETERS = ("response_format", "structured_outputs")


def _messages(request: LLMRequest, info: ModelInfo | None) -> list[dict[str, Any]]:
    """The messages as sent. A shared prefix goes out as a text block of its own with a cache mark
    where the model lists a price for cache writes: those providers (OpenAI, Anthropic, Alibaba)
    cache what is marked. The others cache a repeated start by themselves and get plain text."""
    sent: list[dict[str, Any]] = [m.model_dump() for m in request.messages]
    if request.prefix_chars and info is not None and info.cache_write_price is not None:
        text = request.messages[0].content
        shared, rest = text[: request.prefix_chars], text[request.prefix_chars :]
        sent[0]["content"] = [
            {"type": "text", "text": shared, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": rest},
        ]
    return sent


class OpenRouterClient:
    origin = CallOrigin.LIVE

    def __init__(
        self,
        snapshot: Snapshot | None = None,
        *,
        api_key: str | None = None,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        deadline_s: float | None = DEFAULT_DEADLINE_S,
        send_max_price: bool = True,
    ) -> None:
        self._send_max_price = send_max_price
        self._deadline_s = deadline_s
        self._snapshot = snapshot
        self._api_key = api_key
        self._sleep = sleep
        self._http = make_client(transport=transport, base_url=OPENROUTER_URL)

    def close(self) -> None:
        self._http.close()

    def body(self, request: LLMRequest) -> dict[str, Any]:
        """The JSON sent to OpenRouter for ``request``."""
        info = self._snapshot.get(request.model) if self._snapshot else None
        body: dict[str, Any] = {
            "model": request.model,
            "messages": _messages(request, info),
            "temperature": request.temperature,
            "usage": {"include": True},
        }
        if request.require_parameters and info is not None and not info.supports("temperature"):
            # D43k: with require_parameters a key no endpoint lists makes OpenRouter 404, so a
            # model that takes no sampling temperature is sent without one.
            del body["temperature"]
        if request.session is not None:
            body["session_id"] = request.session
        if request.max_tokens is not None:
            body["max_tokens"] = request.max_tokens
        if request.seed is not None and (info is None or info.supports("seed")):
            body["seed"] = request.seed
        wants_format = request.response_format is not None
        if wants_format and (info is None or any(info.supports(p) for p in STRUCTURED_PARAMETERS)):
            body["response_format"] = sanitize_response_format(
                request.model, request.response_format
            )
        if request.provider:
            body["provider"] = {"order": [request.provider], "allow_fallbacks": False}
        elif request.avoid_providers:
            body["provider"] = {"ignore": list(request.avoid_providers)}
        prices = list_prices(self._snapshot, request.model) if self._send_max_price else None
        if prices is not None and prices[0] > 0 and prices[1] > 0:
            # OpenRouter routes only to providers at or under these prices, the
            # list price or the model's own ceiling ([llm_guard.max_price])
            # (USD per million tokens), so the worst case holds whoever serves the call
            body["provider"] = {
                **body.get("provider", {}),
                "max_price": {
                    "prompt": round(prices[0] * 1_000_000, 6),
                    "completion": round(prices[1] * 1_000_000, 6),
                },
            }
        if request.require_parameters:
            body["provider"] = {**body.get("provider", {}), "require_parameters": True}
        if request.reasoning_tokens:
            body["reasoning"] = {"max_tokens": request.reasoning_tokens}
        elif request.reasoning == "off":
            body["reasoning"] = {"enabled": False}
        elif request.reasoning in ("minimal", "low"):
            body["reasoning"] = {"effort": request.reasoning}
        return body

    def complete(
        self, request: LLMRequest, on_lost: Callable[[bool], None] | None = None
    ) -> LLMResponse:
        """``on_lost``: see ``request_with_retry``; a reply that is not JSON counts as lost too."""
        key = self._api_key or env(API_KEY_ENV)
        if not key:
            raise LLMError(f"{API_KEY_ENV} is not set")
        started = time.monotonic()
        try:
            http_response = request_with_retry(
                self._http,
                "POST",
                "/chat/completions",
                sleep=self._sleep,
                deadline_s=self._deadline_s,
                read_until_deadline=True,
                resend_on_timeout=False,  # a completion that timed out may already be billed
                on_lost=on_lost,
                json=self.body(request),
                headers={"Authorization": f"Bearer {key}", "X-Title": "Solon"},
            )
            data = http_response.json()
        except RequestTimedOut as exc:
            raise CallTimedOut(f"{request.model}: {exc}") from exc
        except HttpError as exc:
            detail = f": {exc.body}" if exc.body else ""
            raise LLMError(
                f"{request.model}: {exc}{detail}", status=exc.status, body=exc.body
            ) from exc
        except ValueError as exc:
            if on_lost is not None:
                on_lost(False)
            raise LLMError(f"{request.model}: reply is not JSON") from exc
        latency_ms = round((time.monotonic() - started) * 1000)
        return self.parse(request, data, latency_ms)

    def parse(self, request: LLMRequest, data: dict[str, Any], latency_ms: int) -> LLMResponse:
        # Read the charge first: a reply that is then rejected (empty content after a reasoning
        # model used up max_tokens) is still billed, and the meter and ledger must see it.
        usage = data.get("usage")
        usage = usage if isinstance(usage, dict) else {}
        prompt = int(usage.get("prompt_tokens") or 0)
        completion = int(usage.get("completion_tokens") or 0)
        seen = usage.get("prompt_tokens_details")
        seen = seen if isinstance(seen, dict) else {}
        cached = int(seen.get("cached_tokens") or 0)
        written = int(seen.get("cache_write_tokens") or 0)
        cost, source = self._cost(request.model, usage, prompt, completion, cached, written)
        details = usage.get("completion_tokens_details")
        reasoning = details.get("reasoning_tokens") if isinstance(details, dict) else None
        choices = data.get("choices")
        first = choices[0] if isinstance(choices, list) and choices else None
        finish = first.get("finish_reason") if isinstance(first, dict) else None
        billed = BilledUsage(
            cost_usd=cost,
            cost_source=source,
            prompt_tokens=prompt,
            completion_tokens=completion,
            provider=data.get("provider"),
            latency_ms=latency_ms,
            finish_reason=finish if isinstance(finish, str) else None,
            reasoning_tokens=reasoning if isinstance(reasoning, int) else None,
            cached_tokens=cached,
            cache_write_tokens=written,
        )
        if isinstance(data.get("error"), dict):
            message = data["error"].get("message", "unknown error")
            raise LLMError(f"{request.model}: provider error: {message}", billed=billed)
        try:
            choice = data["choices"][0]
            text = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(
                f"{request.model}: reply has no choices[0].message.content", billed=billed
            ) from exc
        if not isinstance(text, str) or not text.strip():
            raise EmptyReplyError(f"{request.model}: empty reply", billed=billed)
        return LLMResponse(
            text=text,
            model=str(data.get("model") or request.model),
            provider=data.get("provider"),
            generation_id=data.get("id"),
            finish_reason=choice.get("finish_reason"),
            prompt_tokens=prompt,
            completion_tokens=completion,
            cached_tokens=cached,
            cache_write_tokens=written,
            cost_usd=cost,
            cost_source=source,
            latency_ms=latency_ms,
            origin=CallOrigin.LIVE,
        )

    def _cost(
        self,
        model_id: str,
        usage: dict[str, Any],
        prompt: int,
        completion: int,
        cached: int,
        written: int,
    ) -> tuple[float, CostSource]:
        if usage.get("cost") is not None:
            return float(usage["cost"]), CostSource.USAGE
        estimated = estimate(
            self._snapshot, model_id, prompt, completion, cached=cached, written=written
        )
        if estimated is not None:
            return estimated, CostSource.ESTIMATE
        return 0.0, CostSource.NONE
