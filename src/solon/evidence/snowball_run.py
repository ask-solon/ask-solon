"""The snowball step S1 runs between the first screen and the check (design section 7).

Seeds come from the first screening pass. Backward: the references of up to ``seeds`` reviews (or
strong effect studies). Every
lookup goes through the run store (replayable) and the retraction screen; the new papers get the
track ``snowball`` and go through a second screen pass."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from solon.evidence.base import Paper
from solon.evidence.grading import Scored
from solon.evidence.lookup import OP_CITING_REVIEWS, OP_REFERENCES, papers_of
from solon.evidence.snowball import new_candidates, pick_seeds, seed_work, strong_primary_seeds

TRACK = "snowball"
Lookup = Callable[[str, Mapping[str, Any]], Mapping[str, Any]]


@dataclass(frozen=True)
class SnowballRules:
    """``[s1_evidence] snowball*`` (see ``Settings``)."""

    seeds: int = 3
    refs_per_seed: int = 40
    max_new: int = 40
    seed_min_relevance: float = 0.7
    effect_min_relevance: float = 0.8
    effect_min_percentile: float = 0.9
    review_seeds: int = 3
    reviews_per_seed: int = 10
    since_year: int = 2000
    review_seed_max_age: int = 2
    now_year: int = 0
    """The year the age limit counts from; 0 means this year."""


@dataclass(frozen=True)
class SnowballResult:
    papers: tuple[Paper, ...] = ()
    flags: tuple[str, ...] = ()


def snowball(
    scored: Sequence[Scored],
    pool: Sequence[Paper],
    anchor: str,
    rules: SnowballRules,
    lookup: Lookup,
) -> SnowballResult:
    """The new papers to screen (reviews first, then references) and the flags.

    ``lookup(op, params)`` returns the lookup response and records its failures and retractions."""
    seeds = pick_seeds(
        scored,
        claims_tagged={s.candidate.ref: len(s.claim_findings) for s in scored},
        n=rules.seeds,
        min_relevance=rules.seed_min_relevance,
        effect_relevance=rules.effect_min_relevance,
        effect_percentile=rules.effect_min_percentile,
    )
    studies = strong_primary_seeds(
        scored,
        n=rules.review_seeds,
        min_relevance=rules.seed_min_relevance,
        max_year=(rules.now_year or date.today().year) - rules.review_seed_max_age,
    )
    reviews: list[Paper] = []
    versions = 0
    for seed in studies:
        c = seed.candidate
        response = lookup(
            OP_CITING_REVIEWS,
            {
                "work": seed_work(seed),
                "limit": rules.reviews_per_seed,
                "since_year": rules.since_year,
                "seed_version_of": [c.title, c.authors[0] if c.authors else "", c.year],
            },
        )
        versions += int(response.get("seed_versions", 0) or 0)
        reviews += new_candidates(
            papers_of(response),
            [*pool, *reviews],
            anchor,
            max_new=rules.review_seeds * rules.reviews_per_seed,
        )
    refs: list[Paper] = []
    for seed in seeds:
        if len(refs) >= rules.max_new:
            break
        response = lookup(
            OP_REFERENCES,
            {
                "work": seed_work(seed),
                "limit": rules.refs_per_seed,
                "since_year": rules.since_year,
            },
        )
        refs += new_candidates(
            papers_of(response),
            [*pool, *reviews, *refs],
            anchor,
            max_new=rules.max_new - len(refs),
        )
    flags = (
        f"snowball_seeds:{len(seeds)}",
        f"snowball_review_seeds:{len(studies)}",
        f"snowball_new:{len(refs)}",
        f"snowball_reviews_found:{len(reviews)}",
        f"snowball_seed_versions:{versions}",
    )
    return SnowballResult(papers=(*reviews, *refs), flags=flags)
