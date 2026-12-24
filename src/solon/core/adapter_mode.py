"""Which mode a paid adapter runs in: ``mock`` without ``--live``, else the file decides.

``--live`` makes the LLM calls and the evidence lookups live. The checked-in value is
``dry_run`` (publisher ``manual``), so a ``--live`` text run spends nothing on media."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from solon.core.config import get as config_get
from solon.core.errors import AdapterError

MODES = ("live", "dry_run", "mock")
MOCK = "mock"
LIVE = "live"

ADAPTER_SECTIONS = ("tts", "publishers")
"""The tables of ``adapters.toml`` that may carry their own ``mode`` key."""


def adapter_mode(adapters: Mapping[str, Any], section: str, *, live: bool) -> str:
    if not live:
        return MOCK
    own = config_get(adapters, f"{section}.mode", None)
    mode = str(own if own is not None else config_get(adapters, "defaults.mode"))
    if mode not in MODES:
        where = f"[{section}] mode" if own is not None else "[defaults] mode"
        raise AdapterError(f"{where} is {mode!r}; expected one of {', '.join(MODES)}")
    return mode


@dataclass(frozen=True)
class AdapterModes:
    """The paid-media modes of one run."""

    tts: str
    publish: str


def adapter_modes(adapters: Mapping[str, Any], *, live: bool) -> AdapterModes:
    return AdapterModes(
        tts=adapter_mode(adapters, "tts", live=live),
        publish=adapter_mode(adapters, "publishers", live=live),
    )
