"""D43k: the ``effect`` field of an ``s1_grade`` reply.

On the wire ``effect`` is text (a model writes "-2.2 to -4.0", "about 5%" or ""). ``EffectText``
carries both the schema the model is sent and the parse into ``float | None``, so the two cannot
drift (trial: a float model behind a string schema failed 13 replies on "-2.2 to -4.0")."""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import BeforeValidator, WithJsonSchema

_NUMBER = re.compile(r"[-+−]?\s?(?:\d[\d,]*\.?\d*|\.\d+)")


def parse_effect(value: object) -> float | None:
    """The first number in ``value`` with its sign ("-2.2 to -4.0" -> -2.2, "about 5%" -> 5.0);
    None for text without one ("", "n/a", "unknown"). A JSON number passes through."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if not isinstance(value, str):
        return None
    found = _NUMBER.search(value)
    if found is None:
        return None
    text = found.group().replace("−", "-").replace(" ", "").replace(",", "")
    try:
        return float(text)
    except ValueError:
        return None


EFFECT_SCHEMA = {"type": "string", "description": "The number as text; empty if none."}

EffectText = Annotated[float | None, BeforeValidator(parse_effect), WithJsonSchema(EFFECT_SCHEMA)]
"""Sent as a string; parsed to a float or None."""
