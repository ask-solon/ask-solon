"""Per-vendor JSON-schema sanitizer for ``response_format``.

Some vendors reject a whole request when the schema carries a keyword they do not implement
(Cohere: ``minLength`` and friends). The keyword lists live in ``config/panel.toml`` under
``[schema_unsupported]`` (vendor = the model id prefix before ``/``). Only the schema sent is
changed: the reply is still validated against the full pydantic model, and a reply that breaks a
stripped constraint goes down the normal repair path. A vendor with no list gets the schema
unchanged.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from functools import lru_cache
from typing import Any

from solon.llm.panel import read_panel_data

# Keys whose value maps a *name* to a schema: the names are data, never keywords.
_NAMED_SCHEMAS = frozenset({"properties", "$defs", "definitions", "patternProperties"})
# Keys whose value is a list of schemas.
_SCHEMA_LISTS = frozenset({"anyOf", "oneOf", "allOf", "prefixItems"})
# Keys whose value is one schema.
_SCHEMA_VALUES = frozenset(
    {"items", "additionalProperties", "not", "if", "then", "else", "contains", "propertyNames"}
)


def vendor_of(model_id: str) -> str:
    return model_id.split("/", 1)[0]


@lru_cache(maxsize=1)
def _configured() -> Mapping[str, frozenset[str]]:
    table = read_panel_data().get("schema_unsupported", {})
    return {vendor: frozenset(words) for vendor, words in table.items()}


def unsupported_keywords(model_id: str) -> frozenset[str]:
    return _configured().get(vendor_of(model_id), frozenset())


def strip_keywords(schema: Any, drop: Collection[str]) -> Any:
    """A copy of ``schema`` without the ``drop`` keywords, at every depth."""
    if not drop or not isinstance(schema, dict):
        return schema
    out: dict[str, Any] = {}
    for key, value in schema.items():
        if key in drop:
            continue
        if key in _NAMED_SCHEMAS and isinstance(value, dict):
            out[key] = {name: strip_keywords(sub, drop) for name, sub in value.items()}
        elif key in _SCHEMA_LISTS and isinstance(value, list):
            out[key] = [strip_keywords(sub, drop) for sub in value]
        elif key in _SCHEMA_VALUES:
            out[key] = strip_keywords(value, drop)
        else:
            out[key] = value
    return out


def sanitize_response_format(model_id: str, response_format: Any) -> Any:
    """``response_format`` with its json_schema cleaned for ``model_id``'s vendor.

    Returns the argument itself when the vendor has no list, so the body is byte-identical."""
    drop = unsupported_keywords(model_id)
    if not drop or not isinstance(response_format, dict):
        return response_format
    inner = response_format.get("json_schema")
    if not isinstance(inner, dict) or "schema" not in inner:
        return response_format
    cleaned = {**inner, "schema": strip_keywords(inner["schema"], drop)}
    return {**response_format, "json_schema": cleaned}
