"""The bootstrap seed of a topic: S5 draws with it and S6 reports it."""

from __future__ import annotations

import hashlib


def seed_for(topic_id: str) -> int:
    """A 32-bit seed derived from the topic id (stable across runs, platforms and Python)."""
    return int.from_bytes(hashlib.sha256(topic_id.encode("utf-8")).digest()[:4], "big")
