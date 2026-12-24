"""Screen statistics candidates against an outcome before anything is fetched.

For every outcome the catalogues (every wired statistics source) return up to N candidate
indicators. A utility model scores each 0-1 against the outcome and grades it ``exact``, ``proxy``
or ``unrelated``. ``select_fetch`` keeps those at or above the threshold (never ``unrelated``),
best first, at least one per outcome that has a qualifying candidate, up to the cap. An outcome
with no qualifying candidate is a gap.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import field_validator

from solon.evidence.outcomes import Outcome
from solon.evidence.stats import StatIndicator
from solon.llm.judging import Reply

Match = Literal["exact", "proxy", "unrelated"]
_RANK = {"exact": 0, "proxy": 1}
STAT_LINE_RE = re.compile(r"^\[(k\d{3}) \| ([^\n]*)$", re.MULTILINE)
"""A candidate line of the screen prompt: ``[k001 | source | unit] title: description``."""


class StatVerdict(Reply):
    ref: str
    score: float = 0.0
    match: Match = "unrelated"
    candidate_population: str
    """Who and where the series measures (for example ``EU adults 16-74``)."""
    population_match: bool
    """True when that population is the outcome's target population; ``exact`` needs it."""
    reason: str = ""

    @field_validator("score", mode="after")
    @classmethod
    def _clip(cls, value: float) -> float:
        return min(1.0, max(0.0, value))


class StatScreenReply(Reply):
    verdicts: tuple[StatVerdict, ...] = ()


def verdicts_problem(reply: StatScreenReply, threshold: float) -> str | None:
    """A message for the model when a verdict's ``match`` and ``score`` disagree.

    ``exact`` and ``proxy`` need a score of at least ``threshold``; ``unrelated`` needs less.
    ``exact`` also needs ``population_match`` true and a named population.
    """
    bad = [v.ref for v in reply.verdicts if (v.match in _RANK) != (v.score >= threshold)]
    if bad:
        return (
            f"match and score disagree for {sorted(bad)}: exact and proxy need a score of at "
            f"least {threshold}, unrelated needs a score below {threshold}"
        )
    wrong = [
        v.ref
        for v in reply.verdicts
        if v.match == "exact" and (not v.population_match or not v.candidate_population.strip())
    ]
    if wrong:
        return (
            f"exact needs population_match true and a candidate_population for {sorted(wrong)}: "
            "when the series measures another population than the outcome's, give proxy or "
            "unrelated"
        )
    return None


def merge_confirmation(first: StatVerdict, second: StatVerdict | None) -> StatVerdict:
    """The lower of two verdicts (unrelated < proxy < exact, then the lower score).

    ``None`` (no confirmation) keeps ``first``. Both verdicts live on the stored series.
    """
    if second is None:
        return first
    rank = {"exact": 2, "proxy": 1, "unrelated": 0}
    low = min((first, second), key=lambda v: (rank[v.match], v.score))
    return low.model_copy(update={"reason": low.reason or first.reason})


@dataclass(frozen=True)
class Screened:
    outcome_id: str
    indicator: StatIndicator
    verdict: StatVerdict
    confirm: StatVerdict | None = None
    """The second vendor's verdict on the same indicator, when it was confirmed."""
    confirm_model: str = ""

    @property
    def final(self) -> StatVerdict:
        """The verdict that counts: the lower of the screen's and the confirmation's."""
        return merge_confirmation(self.verdict, self.confirm)

    @property
    def qualifies_as(self) -> str | None:
        return self.final.match if self.final.match in _RANK else None


@dataclass(frozen=True)
class Selection:
    chosen: tuple[Screened, ...]
    gaps: tuple[str, ...]  # outcome ids with no qualifying candidate
    capped: tuple[str, ...]  # outcome ids that qualified but lost their place to the cap
    spare: tuple[Screened, ...] = ()  # qualifying, not chosen: next-best stand-ins, best first


def candidate_line(ref: str, indicator: StatIndicator) -> str:
    unit = indicator.unit or "unit n/a"
    text = indicator.description or ""
    return f"[{ref} | {indicator.source} | {unit}] {indicator.title}: {text[:300]}".rstrip(": ")


def outcome_block(outcome: Outcome) -> str:
    unit = f"; unit: {outcome.unit_hint}" if outcome.unit_hint else ""
    return f"{outcome.name} (desired direction: {outcome.direction}{unit})"


def candidates_text(refs: Mapping[str, StatIndicator]) -> str:
    return "\n".join(candidate_line(ref, ind) for ref, ind in refs.items())


def _unscored(ref: str) -> StatVerdict:
    return StatVerdict(
        ref=ref, candidate_population="", population_match=False, reason="not scored"
    )


def screened_of(
    outcome_id: str, refs: Mapping[str, StatIndicator], reply: StatScreenReply
) -> list[Screened]:
    """Pair every candidate with its verdict; a candidate the model skipped is ``unrelated``."""
    by_ref = {v.ref: v for v in reply.verdicts}
    return [
        Screened(outcome_id, ind, by_ref.get(ref) or _unscored(ref)) for ref, ind in refs.items()
    ]


def _order(s: Screened) -> tuple[float, int, str, str]:
    return (
        -s.final.score,
        _RANK.get(s.final.match, 9),
        s.indicator.source,
        s.indicator.source_id,
    )


def select_fetch(
    outcome_ids: Sequence[str],
    screened: Sequence[Screened],
    *,
    threshold: float,
    cap: int,
) -> Selection:
    """Qualifying candidates (score >= threshold, not unrelated), best per outcome first.

    One indicator is fetched once even when it qualifies for two outcomes; it keeps the outcome
    where it scored best.
    """
    good: dict[str, list[Screened]] = {o: [] for o in outcome_ids}
    for s in screened:
        if s.qualifies_as and s.final.score >= threshold and s.outcome_id in good:
            good[s.outcome_id].append(s)
    for rows in good.values():
        rows.sort(key=_order)
    chosen: list[Screened] = []
    taken: set[tuple[str, str]] = set()

    def take(row: Screened) -> bool:
        key = (row.indicator.source, row.indicator.source_id)
        if key in taken or len(chosen) >= cap:
            return False
        taken.add(key)
        chosen.append(row)
        return True

    firsts = sorted((rows[0] for rows in good.values() if rows), key=_order)
    for row in firsts:
        take(row)
    rest = sorted((r for rows in good.values() for r in rows[1:]), key=_order)
    for row in rest:
        take(row)
    covered = {c.outcome_id for c in chosen}
    gaps = tuple(o for o in outcome_ids if not good[o])
    capped = tuple(o for o in outcome_ids if good[o] and o not in covered)
    spare = sorted(
        (
            r
            for rows in good.values()
            for r in rows
            if (r.indicator.source, r.indicator.source_id) not in taken
        ),
        key=_order,
    )
    return Selection(tuple(chosen), gaps, capped, tuple(spare))
