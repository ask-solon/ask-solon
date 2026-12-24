"""Config and environment access.

Thresholds and tunables live in ``config/*.toml``; nothing numeric is inlined in Python.
Loaded config is deep-frozen (mappings become read-only views, lists become tuples), so a
stage cannot mutate shared state by accident. Secrets are read from the environment by
name only and are never logged, printed or stored.
"""

from __future__ import annotations

import hashlib
import os
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from dotenv import load_dotenv


CONFIG_FILES: tuple[str, ...] = ("gates", "weights_v1", "banned_terms")
"""TOML files owns. ``panel`` () is added by its phase."""

OPTIONAL_CONFIG_FILES: tuple[str, ...] = ("panel",)

OVERLAY_ENV = "SOLON_CONFIG_OVERLAY"
OVERLAY_DIR = "local"
OVERLAY_SHA_PREFIX = "overlay/"
"""The untracked, machine-specific layer over ``config/*.toml``: ``config/local/<name>.toml``, or
the directory in ``$SOLON_CONFIG_OVERLAY``. Tables merge key by key; scalars and lists replace."""

REQUIRED_KEYS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "gates": (
            "s4_aggregate.dispersion_flag_above",
            "s5_verdict.rule.name",
            "s5_verdict.rule.date",
            "s5_verdict.seat_rule.name",
            "s5_verdict.seat_rule.date",
            "s5_verdict.seat_rule.usable_per_wording",
            "s5_verdict.dirichlet_draws",
        ),
        "weights_v1": ("version", "criteria.wellbeing", "criteria.evidence_reversibility"),
        "banned_terms": ("match", "party_names.terms", "allowlist.phrases"),
    }
)

WEIGHT_SUM_TOLERANCE = 1e-9


@dataclass(frozen=True)
class EnvVar:
    """An environment variable the pipeline reads, by name only."""

    name: str
    purpose: str
    required_for: str


ENV_VARS: tuple[EnvVar, ...] = (
    EnvVar("OPENROUTER_API_KEY", "OpenRouter LLM panel", "llm"),
    EnvVar(
        "S2_API_KEY", "Semantic Scholar key (off by default; needs the gates.toml flag)", "evidence"
    ),
    EnvVar("S2_API_KEY_0", "Legacy name for S2_API_KEY (fallback only)", "evidence"),
    EnvVar("NCBI_API_KEY", "Optional PubMed key (faster rate limit)", "evidence"),
    EnvVar("OPENALEX_API_KEY", "Optional OpenAlex key", "evidence"),
    EnvVar("DC_API_KEY", "Data Commons", "evidence"),
)


class ConfigError(ValueError):
    """A config file is missing, unreadable or lacks a required key."""


def repo_root() -> Path:
    """Repo root: ``SOLON_HOME`` if set, else the parent of ``src`` (editable install)."""
    home = os.environ.get("SOLON_HOME")
    if home:
        return Path(home).expanduser().resolve()
    return Path(__file__).resolve().parents[3]


def config_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "config"


def load_env(root: Path | None = None) -> bool:
    """Load ``<root>/.env`` into ``os.environ`` without overriding. Returns True if it existed."""
    path = (root or repo_root()) / ".env"
    if not path.is_file():
        return False
    load_dotenv(path, override=False)
    return True


def env(name: str, default: str | None = None) -> str | None:
    """Read an environment variable; an empty string counts as unset."""
    value = os.environ.get(name)
    return value if value else default


def env_present(name: str) -> bool:
    return env(name) is not None


def freeze(value: Any) -> Any:
    """Recursively convert dicts to read-only mappings and lists to tuples."""
    if isinstance(value, Mapping):
        return MappingProxyType({k: freeze(v) for k, v in value.items()})
    if isinstance(value, list | tuple):
        return tuple(freeze(v) for v in value)
    return value


def thaw(value: Any) -> Any:
    """Inverse of :func:`freeze`, for JSON/TOML serialisation."""
    if isinstance(value, Mapping):
        return {k: thaw(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [thaw(v) for v in value]
    return value


def toml_path(name: str, directory: Path | None = None) -> Path:
    return (directory or config_dir()) / f"{name}.toml"


def _read_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError as exc:
        raise ConfigError(f"missing config file: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid TOML in {path}: {exc}") from exc


def load_toml(name: str, directory: Path | None = None) -> Mapping[str, Any]:
    """Load one ``config/<name>.toml`` as a frozen mapping (the overlay is not applied)."""
    return freeze(_read_toml(toml_path(name, directory)))


def deep_merge(base: Mapping[str, Any], over: Mapping[str, Any]) -> dict[str, Any]:
    """``base`` with ``over`` laid on top: tables merge, anything else in ``over`` replaces."""
    merged = dict(base)
    for key, value in over.items():
        current = merged.get(key)
        if isinstance(current, Mapping) and isinstance(value, Mapping):
            merged[key] = deep_merge(current, value)
        else:
            merged[key] = value
    return merged


def overlay_dir(directory: Path | None = None) -> Path:
    """``$SOLON_CONFIG_OVERLAY`` if set (it must exist), else ``local/`` beside the config files."""
    chosen = env(OVERLAY_ENV)
    if chosen:
        path = Path(chosen).expanduser()
        if not path.is_dir():
            raise ConfigError(f"{OVERLAY_ENV} is not a directory: {path}")
        return path
    return (directory or config_dir()) / OVERLAY_DIR


def overlay_files(directory: Path | None = None) -> tuple[Path, ...]:
    """The overlay files in use, by name. One that matches no config file is an error (a typo)."""
    folder = overlay_dir(directory)
    if not folder.is_dir():
        return ()
    known = {f"{name}.toml" for name in (*CONFIG_FILES, *OPTIONAL_CONFIG_FILES)}
    found = tuple(sorted(p for p in folder.glob("*.toml") if p.is_file()))
    stray = [p.name for p in found if p.name not in known]
    if stray:
        raise ConfigError(f"overlay file(s) in {folder} match no config file: {', '.join(stray)}")
    return found


def get(config: Mapping[str, Any], dotted: str, default: Any = ...) -> Any:
    """Look up ``a.b.c`` in nested mappings. Raises ``KeyError`` unless a default is given.

    The longest key wins at each level, so ``assets.lock.files`` finds the file ``assets.lock``.
    """
    node: Any = config
    parts = dotted.split(".")
    start = 0
    while start < len(parts):
        for stop in range(len(parts), start, -1):
            key = ".".join(parts[start:stop])
            if isinstance(node, Mapping) and key in node:
                node, start = node[key], stop
                break
        else:
            if default is ...:
                raise KeyError(dotted)
            return default
    return node


def load_all(directory: Path | None = None) -> Mapping[str, Mapping[str, Any]]:
    """Load every config file, plus any optional file that exists, with the overlay on top."""
    base = directory or config_dir()
    overlay = {p.name.removesuffix(".toml"): p for p in overlay_files(base)}

    def one(name: str) -> Mapping[str, Any]:
        if name not in overlay:
            return load_toml(name, base)
        raw = _read_toml(toml_path(name, base)) if toml_path(name, base).is_file() else {}
        return freeze(deep_merge(raw, _read_toml(overlay[name])))

    loaded = {name: one(name) for name in CONFIG_FILES}
    for name in OPTIONAL_CONFIG_FILES:
        if toml_path(name, base).is_file() or name in overlay:
            loaded[name] = one(name)
    return MappingProxyType(loaded)


def validate(configs: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Return a list of problems; empty means the config is usable."""
    problems: list[str] = []
    for name, keys in REQUIRED_KEYS.items():
        cfg = configs.get(name)
        if cfg is None:
            problems.append(f"{name}.toml: not loaded")
            continue
        problems.extend(
            f"{name}.toml: missing key {key}" for key in keys if get(cfg, key, None) is None
        )
    weights = configs.get("weights_v1")
    if weights is not None:
        total = sum(float(v) for v in get(weights, "criteria", {}).values())
        if abs(total - 1.0) > WEIGHT_SUM_TOLERANCE:
            problems.append(f"weights_v1.toml: criteria weights sum to {total}, expected 1")
    return problems


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def config_shas(directory: Path | None = None) -> dict[str, str]:
    """sha256 of every file under ``config/``, and of each overlay file as ``overlay/<name>``.

    The run manifest records these, so a run that used an overlay says so and replays see it.
    """
    base = directory or config_dir()
    shas = {p.name: file_sha256(p) for p in sorted(base.iterdir()) if p.is_file()}
    overlay = {f"{OVERLAY_SHA_PREFIX}{p.name}": file_sha256(p) for p in overlay_files(base)}
    return {**shas, **overlay}
