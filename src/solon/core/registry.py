"""Stage keys, their order, and the registry of stage implementations.

``STAGE_ORDER`` is the single source for the manifest's ``stage_order``, the module, contract,
doc and run-directory names. A stage module ``solon.<domain>.<key>`` (``module_name``) defines
``STAGE``;
``discover()`` imports the modules that exist and registers them, so adding a stage is adding
one file.
"""

from __future__ import annotations

import importlib
import importlib.util
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from solon.core.stage import Stage

STAGE_ORDER: tuple[str, ...] = (
    "s00_framing",
    "s01_evidence",
    "s02_positions",
    "s03_panel",
    "s04_aggregate",
    "s05_verdict",
)

_DOMAINS = {
    "questions": ("s00",),
    "evidence": ("s01",),
    "panel": ("s02", "s03", "s04", "s05"),
}


def module_name(key: str) -> str:
    """The module that defines the stage ``key``: ``solon.<domain>.<key>``."""
    domain = next(d for d, prefixes in _DOMAINS.items() if key.startswith(prefixes))
    return f"solon.{domain}.{key}"


_STAGES: dict[str, Stage] = {}
_HANDLER_FACTORIES: dict[str, Callable[[], Mapping[str, Callable[[Mapping[str, Any]], Any]]]] = {}


class UnknownStage(KeyError):
    """A stage key that is not in ``STAGE_ORDER`` (or not registered)."""


def stage_index(key: str, order: tuple[str, ...] = STAGE_ORDER) -> int:
    try:
        return order.index(key)
    except ValueError:
        raise UnknownStage(f"unknown stage {key!r}; expected one of {', '.join(order)}") from None


def require_stage_key(key: str, order: tuple[str, ...] = STAGE_ORDER) -> str:
    stage_index(key, order)
    return key


def register(stage: Stage) -> Stage:
    """Register ``stage`` under its key. Re-registering the same key replaces it."""
    require_stage_key(stage.key)
    _STAGES[stage.key] = stage
    return stage


def unregister(key: str) -> None:
    _STAGES.pop(key, None)


def get(key: str) -> Stage:
    require_stage_key(key)
    discover()
    try:
        return _STAGES[key]
    except KeyError:
        raise UnknownStage(f"stage {key!r} has no implementation yet") from None


def registered() -> dict[str, Stage]:
    return dict(_STAGES)


def discover() -> list[str]:
    """Import ``module_name(key)`` for every key whose module exists; register its ``STAGE``."""
    found: list[str] = []
    for key in STAGE_ORDER:
        if key in _STAGES:
            found.append(key)
            continue
        if importlib.util.find_spec(module_name(key)) is None:
            continue
        module = importlib.import_module(module_name(key))
        stage = getattr(module, "STAGE", None)
        if stage is None:
            raise RuntimeError(f"{module_name(key)} defines no STAGE")
        register(stage)
        found.append(key)
    return found


def register_handlers(
    source: str, factory: Callable[[], Mapping[str, Callable[[Mapping[str, Any]], Any]]]
) -> None:
    """Let a later phase supply call handlers for replay ``--source cache`` or ``mock``."""
    _HANDLER_FACTORIES[source] = factory


def handlers_for(source: str) -> Mapping[str, Callable[[Mapping[str, Any]], Any]]:
    factory = _HANDLER_FACTORIES.get(source)
    return factory() if factory else {}
