"""The OpenRouter pricing and capability snapshot (``config/models_snapshot.json``).

The snapshot is committed, so cost estimates and ``solon models check`` are reproducible and
offline. ``build_snapshot`` trims an OpenRouter ``/models`` dump to the vendors the panel uses.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from solon.core.config import config_dir

SNAPSHOT_VERSION = 1
SNAPSHOT_FILE = "models_snapshot.json"
KEPT_PARAMETERS = ("max_tokens", "response_format", "seed", "structured_outputs", "temperature")


class SnapshotError(ValueError):
    """The snapshot file or an OpenRouter dump is malformed."""


@dataclass(frozen=True)
class ModelInfo:
    id: str
    name: str
    context_length: int
    max_completion_tokens: int | None
    prompt_price: float
    """USD per prompt token."""
    completion_price: float
    """USD per completion token."""
    supported_parameters: frozenset[str]
    cache_read_price: float | None = None
    """USD per prompt token read from the provider's prompt cache (``None``: not listed)."""
    cache_write_price: float | None = None
    """USD per prompt token written to it. Listed only where a write costs extra, which is also
    where the text to cache has to be marked (OpenAI, Anthropic, Alibaba)."""
    max_price: tuple[float, float] | None = None
    """USD per prompt and completion token we accept at most, where that is not the list price."""

    @property
    def vendor(self) -> str:
        return self.id.split("/", 1)[0]

    def supports(self, parameter: str) -> bool:
        return parameter in self.supported_parameters

    def estimate_cost(
        self, prompt_tokens: int, completion_tokens: int, *, cached: int = 0, written: int = 0
    ) -> float:
        read = self.prompt_price if self.cache_read_price is None else self.cache_read_price
        write = self.prompt_price if self.cache_write_price is None else self.cache_write_price
        plain = max(0, prompt_tokens - cached - written)
        return (
            plain * self.prompt_price
            + cached * read
            + written * write
            + completion_tokens * self.completion_price
        )


@dataclass(frozen=True)
class Snapshot:
    fetched: str
    source: str
    models: Mapping[str, ModelInfo]

    def has(self, model_id: str) -> bool:
        return model_id in self.models

    def get(self, model_id: str) -> ModelInfo | None:
        return self.models.get(model_id)


def snapshot_path(directory: Path | None = None) -> Path:
    return (directory or config_dir()) / SNAPSHOT_FILE


def _price(value: Any) -> float | None:
    return None if value is None else float(value)


def _dearest(pricing: Mapping[str, Any], key: str) -> str | None:
    """The price of ``key`` at the dearest hour. Some models cost more at busy hours, and the
    snapshot is a ceiling (``max_price``, the worst case of a call). Prices for very long prompts
    (``min_prompt_tokens``) are left out: no prompt here comes near them."""
    timed = [o for o in pricing.get("overrides") or () if "min_prompt_tokens" not in o]
    found = [str(p[key]) for p in (pricing, *timed) if p.get(key) is not None]
    return max(found, key=float, default=None)


def _pricing(pricing: Mapping[str, Any]) -> dict[str, str]:
    base = {"prompt": pricing["prompt"], "completion": pricing["completion"]}
    keys = (*base, "input_cache_read", "input_cache_write")
    return {k: v for k in keys if (v := _dearest(pricing, k)) is not None}


def parse_snapshot(raw: Mapping[str, Any]) -> Snapshot:
    try:
        models = {
            model_id: ModelInfo(
                id=model_id,
                name=str(entry.get("name", model_id)),
                context_length=int(entry.get("context_length") or 0),
                max_completion_tokens=entry.get("max_completion_tokens"),
                prompt_price=float(entry["pricing"]["prompt"]),
                completion_price=float(entry["pricing"]["completion"]),
                supported_parameters=frozenset(entry.get("supported_parameters", ())),
                cache_read_price=_price(entry["pricing"].get("input_cache_read")),
                cache_write_price=_price(entry["pricing"].get("input_cache_write")),
            )
            for model_id, entry in raw["models"].items()
        }
        return Snapshot(fetched=str(raw["fetched"]), source=str(raw["source"]), models=models)
    except (KeyError, TypeError, ValueError) as exc:
        raise SnapshotError(f"malformed models snapshot: {type(exc).__name__}: {exc}") from exc


def load_snapshot(path: Path | None = None) -> Snapshot:
    target = path or snapshot_path()
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SnapshotError(f"missing models snapshot: {target}") from exc
    except json.JSONDecodeError as exc:
        raise SnapshotError(f"invalid JSON in {target}: {exc}") from exc
    return parse_snapshot(raw)


def build_snapshot(dump: Mapping[str, Any], vendors: Iterable[str], fetched: str) -> dict[str, Any]:
    """Trim an OpenRouter ``/models`` dump to the models of ``vendors``. Pure and deterministic."""
    wanted = frozenset(vendors)
    try:
        items = dump["data"]
        models: dict[str, Any] = {}
        for item in items:
            model_id = item["id"]
            if model_id.split("/", 1)[0] not in wanted:
                continue
            pricing = item["pricing"]
            models[model_id] = {
                "name": item.get("name", model_id),
                "context_length": item.get("context_length"),
                "max_completion_tokens": (item.get("top_provider") or {}).get(
                    "max_completion_tokens"
                ),
                "pricing": _pricing(pricing),
                "supported_parameters": sorted(
                    p for p in item.get("supported_parameters", ()) if p in KEPT_PARAMETERS
                ),
            }
    except (KeyError, TypeError) as exc:
        raise SnapshotError(f"not an OpenRouter /models dump: {type(exc).__name__}: {exc}") from exc
    return {
        "schema_version": SNAPSHOT_VERSION,
        "source": "openrouter /api/v1/models",
        "fetched": fetched,
        "models": dict(sorted(models.items())),
    }


def dump_snapshot(snapshot: Mapping[str, Any]) -> str:
    return json.dumps(snapshot, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
