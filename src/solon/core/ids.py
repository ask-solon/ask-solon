"""Identifiers: topic ids and call ids. Both are pure functions of their inputs."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date, datetime

TOPIC_ID_RE = re.compile(r"^\d{8}-[a-z0-9]+(-[a-z0-9]+)*-[0-9a-f]{4}$")
SLUG_MAX = 40
FALLBACK_SLUG = "topic"
_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_WHITESPACE = re.compile(r"\s+")


def normalise_text(text: str) -> str:
    """NFKC, casefold, collapse whitespace. The hash input for the topic id."""
    return _WHITESPACE.sub(" ", unicodedata.normalize("NFKC", text).casefold()).strip()


def slugify(text: str, max_len: int = SLUG_MAX) -> str:
    """ASCII slug of at most ``max_len`` chars. Text with no ASCII letters gives ``topic``."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = _NON_ALNUM.sub("-", ascii_text.casefold()).strip("-")[:max_len].strip("-")
    return slug or FALLBACK_SLUG


def topic_id(raw_text: str, intake: date | datetime) -> str:
    """``{intake:%Y%m%d}-{slug<=40}-{sha256(normalised text)[:4]}``. Idempotent per text and day."""
    digest = hashlib.sha256(normalise_text(raw_text).encode("utf-8")).hexdigest()[:4]
    return f"{intake:%Y%m%d}-{slugify(raw_text)}-{digest}"


def is_topic_id(value: str) -> bool:
    return TOPIC_ID_RE.fullmatch(value) is not None


def require_topic_id(value: str) -> str:
    if not is_topic_id(value):
        raise ValueError(f"not a topic id: {value!r}")
    return value


def call_id(stage: str, kind: str, cache_key: str) -> str:
    """Stable id of one LLM or adapter call within a stage: ``c_`` plus 16 hex chars."""
    digest = hashlib.sha256(f"{stage}\n{kind}\n{cache_key}".encode()).hexdigest()
    return f"c_{digest[:16]}"
