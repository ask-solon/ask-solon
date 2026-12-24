"""Backward snowballing (design section 7): pick seed papers, keep the new on-topic references.

Pure functions. The OpenAlex request is the ``papers.references`` lookup (``lookup.py``); wired
into S1 (screen pass 2) by ``evidence/s01_evidence.py``; the limits are ``[s1_evidence] snowball*``."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from solon.core.contracts.s01_evidence import EvidenceKind
from solon.evidence.base import Paper
from solon.evidence.grading import Scored, quality_key
from solon.evidence.synthesis import core_terms, on_topic
from solon.evidence.title_dedupe import collapse_versions


def _is_review(scored: Scored) -> bool:
    return quality_key(scored.candidate)[0] == 0


def _seedable(scored: Scored) -> bool:
    c = scored.candidate
    return c.kind == EvidenceKind.PAPER and bool(c.doi_url or c.openalex_id)


def pick_seeds(
    scored: Sequence[Scored],
    *,
    claims_tagged: Mapping[str, int] | None = None,
    n: int = 3,
    min_relevance: float = 0.7,
    effect_relevance: float = 0.8,
    effect_percentile: float = 0.9,
) -> tuple[Scored, ...]:
    """Up to ``n`` seeds: systematic reviews / meta-analyses at relevance >= ``min_relevance``,
    ordered by (claims tagged, relevance, quality_key); topped up with the best effect studies
    (relevance >= ``effect_relevance`` and citation percentile >= ``effect_percentile``).

    ``claims_tagged`` maps a candidate ``ref`` to the number of claims it is tagged with.
    A seed needs a DOI or an OpenAlex id (the lookup resolves either through OpenAlex)."""
    tagged = claims_tagged or {}

    def order(s: Scored) -> tuple[int, float, tuple[int, int, float, int, str]]:
        return (-tagged.get(s.candidate.ref, 0), -s.relevance, quality_key(s.candidate))

    pool = [s for s in scored if _seedable(s)]
    reviews = sorted((s for s in pool if _is_review(s) and s.relevance >= min_relevance), key=order)
    seeds = reviews[:n]
    if len(seeds) < n:
        chosen = {s.candidate.key for s in seeds}
        effects = sorted(
            (
                s
                for s in pool
                if not _is_review(s)
                and s.candidate.key not in chosen
                and s.relevance >= effect_relevance
                and (s.candidate.citation_percentile or 0.0) >= effect_percentile
            ),
            key=order,
        )
        seeds += effects[: n - len(seeds)]
    return tuple(seeds)


def seed_work(scored: Scored) -> str:
    """The identifier to hand to ``papers.references``: the DOI URL, else the OpenAlex id."""
    return scored.candidate.doi_url or scored.candidate.openalex_id or ""


def strong_primary_seeds(
    scored: Sequence[Scored],
    *,
    n: int = 3,
    min_relevance: float = 0.7,
    max_year: int | None = None,
    min_cited: int = 1,
) -> tuple[Scored, ...]:
    """Up to ``n`` kept-quality primary studies (RCT or quasi-experimental by metadata or abstract
    text, design rank 1-2) as seeds for the search of reviews that cite them.

    A study nobody has cited yet has no citing reviews, so the seeds are the most cited first, and
    only works with ``year <= max_year`` and ``cited_by_count >= min_cited`` qualify. When none
    qualifies, the single most cited strong study of any year stands in."""
    pool = [
        s
        for s in scored
        if _seedable(s)
        and not _is_review(s)
        and s.relevance >= min_relevance
        and quality_key(s.candidate)[1] <= 2
    ]

    def cited(s: Scored) -> int:
        return s.candidate.cited_by_count or 0

    def order(s: Scored) -> tuple[int, float, tuple[int, int, float, int, str]]:
        return (-cited(s), -s.relevance, quality_key(s.candidate))

    eligible = [
        s
        for s in pool
        if cited(s) >= min_cited
        and (max_year is None or (s.candidate.year is not None and s.candidate.year <= max_year))
    ]
    if eligible:
        return tuple(sorted(eligible, key=order)[:n])
    return tuple(sorted(pool, key=order)[:1])


def _title_duplicate(paper: Paper, others: Iterable[Paper]) -> bool:
    return any(len(collapse_versions((o, paper))[0]) == 1 for o in others)


def new_candidates(
    references: Iterable[Paper],
    pool: Sequence[Paper],
    anchor: str,
    *,
    max_new: int = 40,
) -> tuple[Paper, ...]:
    """The references worth screening: not retracted, not already in ``pool`` (by DOI/title key,
    nor as a working-paper/journal twin of a pooled paper), on-topic for ``anchor``'s core terms.

    Best cited first (citation percentile, then count), at most ``max_new``."""
    terms = core_terms(anchor)
    seen = {p.dedupe_key for p in pool}
    ranked = sorted(
        references,
        key=lambda p: (
            -(p.citation_percentile if p.citation_percentile is not None else -1.0),
            -(p.cited_by_count or 0),
            p.dedupe_key,
        ),
    )
    kept: list[Paper] = []
    for paper in ranked:
        if len(kept) >= max_new:
            break
        if paper.retracted or not paper.title or not paper.abstract:
            continue
        if paper.dedupe_key in seen or not on_topic(paper, terms):
            continue
        if _title_duplicate(paper, [*pool, *kept]):
            continue
        seen.add(paper.dedupe_key)
        kept.append(paper)
    return tuple(kept)
