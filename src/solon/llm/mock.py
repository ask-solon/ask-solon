"""``MockLLM``: a deterministic offline backend that dispatches on the prompt's ``task``.

Register one handler per task. A handler gets the ``LLMRequest`` and returns text, a mapping
(sent as JSON) or a pydantic model. A task without a handler gets a JSON instance built from the
request's ``response_format`` schema, or a fixed sentence when there is none. Answers depend only
on the request, so a mock run replays identically.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

from pydantic import BaseModel

from solon.core.contracts.ledger import CallOrigin, CostSource
from solon.llm.types import LLMRequest, LLMResponse

MockHandler = Callable[[LLMRequest], "str | Mapping[str, Any] | list[Any] | BaseModel"]


class MockMiss(LookupError):
    """Strict mode: a task has no handler."""


class MockLLM:
    origin = CallOrigin.MOCK

    def __init__(self, handlers: Mapping[str, MockHandler] | None = None, *, strict: bool = False):
        self._handlers = dict(handlers or {})
        self._strict = strict
        self.calls: list[LLMRequest] = []

    def on(self, task: str, handler: MockHandler) -> MockLLM:
        self._handlers[task] = handler
        return self

    def calls_for(self, task: str) -> list[LLMRequest]:
        return [c for c in self.calls if c.task == task]

    def complete(self, request: LLMRequest) -> LLMResponse:
        self.calls.append(request)
        handler = self._handlers.get(request.task)
        if handler is not None:
            text = _to_text(handler(request))
        elif self._strict:
            raise MockMiss(f"no mock handler for task {request.task!r}")
        else:
            text = default_text(request)
        return LLMResponse(
            text=text,
            model=request.model,
            provider="mock",
            finish_reason="stop",
            prompt_tokens=sum(len(m.content.split()) for m in request.messages),
            completion_tokens=len(text.split()),
            cost_usd=0.0,
            cost_source=CostSource.NONE,
            origin=CallOrigin.MOCK,
        )


def _to_text(value: str | Mapping[str, Any] | list[Any] | BaseModel) -> str:
    if isinstance(value, BaseModel):
        return value.model_dump_json()
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True)


def default_text(request: LLMRequest) -> str:
    schema = ((request.response_format or {}).get("json_schema") or {}).get("schema")
    if schema:
        return json.dumps(schema_example(schema), sort_keys=True)
    return f"[mock {request.task}] {request.model} sample {request.sample_idx}"


def schema_example(schema: Mapping[str, Any], root: Mapping[str, Any] | None = None) -> Any:
    """A minimal value of the right shape for a JSON schema (shape only, not meaning)."""
    root = root or schema
    if "$ref" in schema:
        node: Any = root
        for part in str(schema["$ref"]).removeprefix("#/").split("/"):
            node = node[part]
        return schema_example(node, root)
    for keyword in ("const", "default"):
        if keyword in schema:
            return schema[keyword]
    if "enum" in schema:
        return schema["enum"][0]
    for union in ("anyOf", "oneOf"):
        if union in schema:
            options = [o for o in schema[union] if o.get("type") != "null"]
            return schema_example(options[0] if options else schema[union][0], root)
    kind = schema.get("type")
    if kind == "object" or "properties" in schema:
        required = schema.get("required", [])
        props = schema.get("properties", {})
        return {k: schema_example(props[k], root) for k in props if k in required}
    if kind == "array":
        item = schema.get("items", {})
        return [schema_example(item, root) for _ in range(schema.get("minItems", 0))]
    if kind == "string":
        return "mock".ljust(schema.get("minLength", 0), "x")
    if kind in ("integer", "number"):
        low = schema.get("minimum", schema.get("exclusiveMinimum"))
        value = 0 if low is None else low
        high = schema.get("maximum")
        value = value if high is None else min(value, high)
        return int(value) if kind == "integer" else float(value)
    if kind == "boolean":
        return False
    return None
