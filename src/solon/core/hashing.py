"""Content hashing. The same logical content always gives the same sha256.

``content_sha256`` hashes canonical JSON: sorted keys, compact separators, UTF-8, with the
volatile fields (timestamps and timings) removed at every depth. Binaries hash their raw
bytes. Replay and ``audit verify`` compare these hashes, never file bytes of JSON.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel

VOLATILE_FIELDS: frozenset[str] = frozenset(
    {"created_at", "started_at", "ended_at", "duration_ms", "latency_ms"}
)
CHUNK = 1 << 20


def to_plain(value: Any) -> Any:
    """Convert models, mappings, tuples, enums and datetimes to plain JSON types."""
    if isinstance(value, BaseModel):
        return to_plain(value.model_dump(mode="json"))
    if isinstance(value, Mapping):
        return {str(key): to_plain(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [to_plain(item) for item in value]
    if isinstance(value, Enum):
        return to_plain(value.value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Path):
        return value.as_posix()
    return value


def strip_volatile(value: Any, volatile: frozenset[str] = VOLATILE_FIELDS) -> Any:
    """Return a copy of plain JSON data without the volatile keys at any depth."""
    if isinstance(value, dict):
        return {k: strip_volatile(v, volatile) for k, v in value.items() if k not in volatile}
    if isinstance(value, list):
        return [strip_volatile(item, volatile) for item in value]
    return value


def canonical_json(value: Any) -> bytes:
    """Canonical bytes of ``value`` with volatile fields removed."""
    return json.dumps(
        strip_volatile(to_plain(value)),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def content_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def bytes_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()
