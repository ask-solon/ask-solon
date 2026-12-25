"""Identifiers: topic ids, call ids and the ids of the evidence pack. All are pure functions."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date, datetime
from typing import Annotated

from pydantic import BeforeValidator

TOPIC_ID_RE = re.compile(r"^\d{8}-[a-z0-9]+(-[a-z0-9]+)*-[0-9a-f]{4}$")
SLUG_MAX = 40
FALLBACK_SLUG = "topic"
_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_WHITESPACE = re.compile(r"\s+")
_DATE_PREFIX = re.compile(r"^\d{8}-(?=.)")
_PACK_ID = re.compile(r"([ekv])0*(\d{1,3})")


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


def stable_topic(run_id: str) -> str:
    """The run id without its ``YYYYMMDD-`` intake date: the same topic on any day."""
    return _DATE_PREFIX.sub("", run_id)


def question_number(question_id: str) -> int:
    """The number that shares out the roles: the sha256 of the question id without its date."""
    return int(hashlib.sha256(stable_topic(question_id).encode()).hexdigest()[:8], 16)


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


def pack_id(value: object) -> object:
    """An id of the evidence pack as the pack writes it: ``e6`` and ``e006`` are ``e06``, the same
    for a claim (``k``) and an argument about what is right (``v``). Anything else is unchanged."""
    found = _PACK_ID.fullmatch(value) if isinstance(value, str) else None
    return f"{found[1]}{int(found[2]):02d}" if found else value


PackId = Annotated[str, BeforeValidator(pack_id)]
"""For a field of a reply in which a model names such an id (the JSON schema is that of
``str``). On 2026-12-24 a model wrote ``e6`` twice, and a question lost all its cases."""
