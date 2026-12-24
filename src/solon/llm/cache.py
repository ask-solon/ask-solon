"""Content-addressed disk cache for live LLM answers (``.cache/llm/<aa>/<key>.json``).

The key hashes the whole request payload, ``sample_idx`` and ``attempt`` included, so the three
samples of one prompt are three entries. Only live answers are cached: a mock answer must never
be served to a real run.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from solon.core.config import repo_root
from solon.core.hashing import content_sha256
from solon.core.store import atomic_write_bytes, dump_json
from solon.llm.types import LLMRequest

CACHE_ENV = "SOLON_LLM_CACHE_DIR"


def default_cache_dir() -> Path:
    override = os.environ.get(CACHE_ENV)
    return Path(override).expanduser() if override else repo_root() / ".cache" / "llm"


def cache_key(request: LLMRequest) -> str:
    """Stable id of a request: sha256 of its canonical payload."""
    return content_sha256(request.payload())


class DiskCache:
    def __init__(self, root: Path | None = None) -> None:
        self.root = Path(root) if root is not None else default_cache_dir()

    def path(self, key: str) -> Path:
        return self.root / key[:2] / f"{key}.json"

    def get(self, key: str) -> dict[str, Any] | None:
        path = self.path(key)
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except json.JSONDecodeError:
            return None  # a torn or hand-edited entry is a miss, not an error
        return value if isinstance(value, dict) else None

    def put(self, key: str, response: dict[str, Any]) -> None:
        atomic_write_bytes(self.path(key), dump_json(response))

    def __contains__(self, key: str) -> bool:
        return self.get(key) is not None
