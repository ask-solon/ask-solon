"""Word stems shared by the matcher (``bodies``), (``reform_eval``) and 
(``outcome_text``): a crude suffix strip, stopwords and synonym folding. No model calls."""

from __future__ import annotations

import re
from collections.abc import Sequence

STOPWORDS = frozenset(
    {"a", "an", "and", "as", "at", "by", "for", "from", "in", "into", "of", "on", "or", "per"}
    | {"the", "to", "than", "that", "this", "with", "without"}
)
WORD = re.compile(r"[a-z0-9]+")


def stem(word: str) -> str:
    for suffix in ("ies", "ing", "ed", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)] + ("y" if suffix == "ies" else "")
            break
    return word[:-1] if word.endswith("e") and len(word) > 3 else word


def stems_of(text: str) -> frozenset[str]:
    return frozenset(stem(w) for w in WORD.findall(text.lower()) if w not in STOPWORDS)


def word_stems(text: str) -> list[str]:
    """Stems of ``text`` in order, stopwords dropped."""
    return [stem(w) for w in WORD.findall(text.lower()) if w not in STOPWORDS]


def canon_of(synonyms: Sequence[Sequence[str]]) -> dict[str, str]:
    """Stem -> the stem of its synonym group's first word (purchases/sales -> purchase)."""
    return {stem(w.lower()): stem(g[0].lower()) for g in synonyms for w in g}
