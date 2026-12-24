"""Cross-vendor confirmation of the statistics screen, and the reserved statistics.

* ``confirm_chosen``: the indicators the stats screen chose to fetch (graded ``exact`` or
  ``proxy``) are re-graded by a model of another vendor with the same prompt. The lower grade is
  kept; a candidate the second model calls ``unrelated`` (or scores below the threshold) is
  dropped, unless a third vendor's model, asked about those alone, sides with the screen.
  Both verdicts stay on the series. A confirmation that fails keeps the first verdict
  and is flagged.
* ``reserve_series``: fetched series that passed the screen bypass the paper screen and the
  paper quotas: up to ``max_stats`` of them are kept beside the papers, best first, spread over
  the outcomes in turn.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from solon.core.stage import StageContext
from solon.evidence.outcomes import Outcome, StatMeta
from solon.evidence.stats import StatSeries
from solon.evidence.stats_screen import (
    Screened,
    StatScreenReply,
    StatVerdict,
    candidates_text,
    outcome_block,
    screened_of,
    verdicts_problem,
)
from solon.llm import StructuredError
from solon.llm.judging import Judge, ask_utility


@dataclass(frozen=True)
class Confirmation:
    chosen: tuple[Screened, ...]
    dropped: tuple[Screened, ...]
    flags: tuple[str, ...]
    agreed: int
    total: int


def _regrade(
    ctx: StageContext,
    outcome_id: str,
    group: Sequence[Screened],
    outcome: Outcome,
    *,
    question: str,
    model: Judge,
    threshold: float,
    flags: list[str],
) -> list[StatVerdict] | None:
    """One verdict per candidate of ``group`` from ``model``; ``None`` when the call fails."""
    refs = {f"k{n:03d}": c.indicator for n, c in enumerate(group, start=1)}
    values = {
        "question": question,
        "outcome": outcome_block(outcome),
        "candidates": candidates_text(refs),
    }
    try:
        reply = ask_utility(
            ctx,
            "s1_stats_screen",
            values,
            model.model_id,
            StatScreenReply,
            flags=flags,
            check=lambda r: verdicts_problem(r, threshold),
        )
    except StructuredError:
        return None
    return [s.verdict for s in screened_of(outcome_id, refs, reply)]


def _keeps(c: Screened, threshold: float) -> bool:
    return c.qualifies_as is not None and c.final.score >= threshold


def confirm_chosen(
    ctx: StageContext,
    chosen: Sequence[Screened],
    outcomes: Mapping[str, Outcome],
    *,
    question: str,
    model: Judge,
    threshold: float,
    tiebreaker: Judge | None = None,
) -> Confirmation:
    """Re-grade ``chosen`` (one call per outcome) with ``model``; keep the lower grade.

    Where the two models disagree on keeping (exact or proxy against unrelated), ``tiebreaker``
    (a model of a third vendor) grades those candidates and the majority decides; a kept one
    takes the lower grade of the two models that kept it. Without a tie-break model, or when its
    call fails, the confirmer's drop stands.
    """
    kept: dict[tuple[str, str], Screened] = {}
    dropped: list[Screened] = []
    flags: list[str] = []
    agreed = total = 0
    for outcome_id in dict.fromkeys(c.outcome_id for c in chosen):
        group = [c for c in chosen if c.outcome_id == outcome_id]
        votes = _regrade(
            ctx,
            outcome_id,
            group,
            outcomes[outcome_id],
            question=question,
            model=model,
            threshold=threshold,
            flags=flags,
        )
        if votes is None:
            flags.append(f"stats_confirm_failed:{outcome_id}")
            for c in group:
                kept[(c.indicator.source, c.indicator.source_id)] = c
            continue
        both = [
            replace(c, confirm=vote, confirm_model=model.model_id)
            for c, vote in zip(group, votes, strict=True)
        ]
        for c, b in zip(group, both, strict=True):
            total += 1
            agreed += b.confirm is not None and b.confirm.match == c.verdict.match
        split = [b for b in both if not _keeps(b, threshold)]
        third: dict[tuple[str, str], StatVerdict] = {}
        if split and tiebreaker is not None:
            broke = _regrade(
                ctx,
                outcome_id,
                split,
                outcomes[outcome_id],
                question=question,
                model=tiebreaker,
                threshold=threshold,
                flags=flags,
            )
            if broke is None:
                flags.append(f"stats_tiebreak_failed:{outcome_id}")
            else:
                third = {
                    (b.indicator.source, b.indicator.source_id): v
                    for b, v in zip(split, broke, strict=True)
                }
        for b in both:
            key = (b.indicator.source, b.indicator.source_id)
            vote = third.get(key)
            if vote is not None and tiebreaker is not None:
                tied = replace(b, confirm=vote, confirm_model=tiebreaker.model_id)
                if _keeps(tied, threshold):
                    flags.append(f"stats_tiebreak_kept:{key[0]}:{key[1]}")
                    b = tied
                else:
                    flags.append(f"stats_tiebreak_dropped:{key[0]}:{key[1]}")
            if _keeps(b, threshold):
                kept[key] = b
            else:
                dropped.append(b)
                flags.append(f"stats_confirm_dropped:{key[0]}:{key[1]}")
    kept, dropped = _consistent_families(kept, dropped, flags)
    order = {(c.indicator.source, c.indicator.source_id): n for n, c in enumerate(chosen)}
    ordered = sorted(kept.items(), key=lambda kv: order[kv[0]])
    return Confirmation(tuple(c for _, c in ordered), tuple(dropped), tuple(flags), agreed, total)


_YEAR_SLICE = re.compile(r"(19|20)\d{2}(To(19|20)\d{2}|OrLater|OrEarlier|AndLater|AndEarlier)?")


def family_of(c: Screened) -> tuple[str, str, str]:
    """The indicators that are slices of one series: the same outcome and source, and the same id
    once its year bounds are removed (``Count_HousingUnit_2005OrLaterDateBuilt`` and
    ``..._2010To2013DateBuilt`` are siblings)."""
    return c.outcome_id, c.indicator.source, _YEAR_SLICE.sub("", c.indicator.source_id)


def _consistent_families(
    kept: Mapping[tuple[str, str], Screened], dropped: Sequence[Screened], flags: list[str]
) -> tuple[dict[tuple[str, str], Screened], list[Screened]]:
    """Sibling slices share one verdict: the family stays only when most of its members were kept.

    The majority can only drop. A member that was dropped on its own grade is ``unrelated`` or
    below the threshold, so there is no kept grade to restore, and the family keeps its kept
    members; ties drop (the conservative side).
    """
    members: dict[tuple[str, str, str], list[Screened]] = {}
    for c in [*kept.values(), *dropped]:
        members.setdefault(family_of(c), []).append(c)
    out = dict(kept)
    gone = list(dropped)
    for family in members.values():
        survivors = [c for c in family if (c.indicator.source, c.indicator.source_id) in out]
        if not survivors or len(survivors) * 2 > len(family):
            continue
        for c in survivors:
            key = (c.indicator.source, c.indicator.source_id)
            del out[key]
            gone.append(c)
            flags.append(f"stats_family_dropped:{key[0]}:{key[1]}")
    return out, gone


def meta_of(pick: Screened, outcome_name: str) -> StatMeta:
    """The provenance of a fetched series: the final verdict plus both models' grades."""
    final = pick.final
    return StatMeta(
        outcome_id=pick.outcome_id,
        outcome=outcome_name,
        match="exact" if final.match == "exact" else "proxy",
        score=final.score,
        reason=final.reason,
        population=final.candidate_population,
        screen_match=pick.verdict.match,
        confirm_match=pick.confirm.match if pick.confirm else None,
        confirm_score=pick.confirm.score if pick.confirm else None,
        confirm_model=pick.confirm_model if pick.confirm else "",
    )


def reserve_series(
    found: Sequence[tuple[StatSeries, StatMeta]], max_stats: int
) -> tuple[list[tuple[StatSeries, StatMeta]], int]:
    """Up to ``max_stats`` series, best score first, taking the outcomes in turn.

    Returns the kept series and how many were left out.
    """
    per_outcome: dict[str, list[tuple[StatSeries, StatMeta]]] = {}
    for pair in sorted(found, key=lambda p: (-p[1].score, p[1].match != "exact", p[0].sha256())):
        per_outcome.setdefault(pair[1].outcome_id, []).append(pair)
    queues = sorted(per_outcome.values(), key=lambda q: (-q[0][1].score, q[0][1].outcome_id))
    kept: list[tuple[StatSeries, StatMeta]] = []
    while len(kept) < max(max_stats, 0) and any(queues):
        for queue in queues:
            if queue and len(kept) < max_stats:
                kept.append(queue.pop(0))
    return kept, len(found) - len(kept)
