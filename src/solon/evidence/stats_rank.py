"""Rank pooled statistics candidates by word overlap with the outcome, before the candidate cap.

Candidates under the floor are dropped. Ties keep the best-of-each-source
interleave order, so no single source fills the cap on equal evidence."""

from __future__ import annotations

from collections.abc import Sequence

from solon.evidence.stats import StatIndicator, query_words

MIN_PREFIX = 4

GENERIC_WORDS = frozenset(
    {"average", "mean", "level", "rate", "total", "number", "share", "index", "value", "annual"}
)


def serves_geography(ind: StatIndicator, unservable: Sequence[str]) -> bool:
    """False when ``ind`` is on the ``source:id`` list (a trailing ``*`` is a prefix) of datasets
    coded by city or region, which return no series for a country-level pack geography."""
    key = f"{ind.source}:{ind.source_id}".lower()
    for pattern in unservable:
        p = pattern.strip().lower()
        if key == p or (p.endswith("*") and key.startswith(p[:-1])):
            return False
    return True


def _same_word(a: str, b: str) -> bool:
    if a == b:
        return True
    short, long_ = sorted((a, b), key=len)
    return len(short) >= MIN_PREFIX and long_.startswith(short)


def overlap(title: str, terms: Sequence[str]) -> float:
    """Share (0 to 1) of the distinct words of ``terms`` that match a word of ``title``."""
    groups: list[list[str]] = []
    for word in dict.fromkeys(w for t in terms for w in query_words(t)):
        for group in groups:
            if any(_same_word(word, member) for member in group):
                group.append(word)
                break
        else:
            groups.append([word])
    if not groups:
        return 0.0
    have = query_words(title)
    hits = [g for g in groups if any(_same_word(w, h) for w in g for h in have)]
    only_generic = all(w in GENERIC_WORDS for g in groups for w in g)
    if not only_generic and all(w in GENERIC_WORDS for g in hits for w in g):
        return 0.0
    return len(hits) / len(groups)


def rank_candidates(
    ordered: Sequence[StatIndicator],
    terms: Sequence[str],
    *,
    floor: float,
    limit: int,
) -> tuple[StatIndicator, ...]:
    """``ordered`` (pooled, interleaved, de-duplicated) by overlap, best first, floor applied."""
    scored = [(overlap(ind.title, terms), n, ind) for n, ind in enumerate(ordered)]
    kept = sorted((row for row in scored if row[0] >= floor), key=lambda r: (-r[0], r[1]))
    return tuple(ind for _, _, ind in kept[: max(0, limit)])
