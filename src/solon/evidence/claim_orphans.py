"""Orphan check (): strong kept studies that carry no claim tag.

After the screen, check and grade, a kept SR/MA, RCT or quasi-experiment with no claim finding is
an orphan: the claim set missed what it measures (v4 social: three mental-health meta-analyses).
When the orphans of one (option, direction) reach ``claim_orphan_min``, the claims are re-planned
once with the orphan titles as context; then only the orphans and the items tagged on a changed
claim are re-tagged. Nothing here calls a model.

orphans are also grouped by the claim outcome they would serve (``outcome_groups``). v5
social had 6 strong orphans (mental-health SRs) with option stance "none" everywhere, so the
stance groups never fired, although k01 was already a mental-harm claim. An outcome group that
reaches ``claim_orphan_min`` re-tags its orphans against the claims on that outcome, without a
re-plan. ``repooled`` brings the per-claim pool up to date after either path."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import replace

from solon.evidence.grading import Graded, Scored
from solon.evidence.outcomes import Outcome
from solon.evidence.pack import truncate

STRONG_DESIGNS = frozenset({"systematic_review", "meta_analysis", "rct", "quasi_experimental"})
CONTEXT_TITLES = 12
TITLE_CHARS = 140


def orphans_of(graded: Sequence[Graded]) -> tuple[Graded, ...]:
    return tuple(g for g in graded if g.design in STRONG_DESIGNS and not g.scored.claim_findings)


def orphan_groups(orphans: Sequence[Graded]) -> Counter[tuple[str, str]]:
    """Orphans per (option, direction), for the options they support or oppose."""
    return Counter(
        (o, stance)
        for g in orphans
        for o, stance in g.scored.option_stances.items()
        if stance in ("supports", "opposes")
    )


def needs_replan(orphans: Sequence[Graded], min_count: int) -> bool:
    return min_count > 0 and any(n >= min_count for n in orphan_groups(orphans).values())


def serves(g: Graded, outcome: Outcome) -> bool:
    """The orphan's title, text or finding names the outcome (its name or a search term)."""
    c = g.scored.candidate
    text = f"{c.title} {c.text} {g.finding_summary}".lower()
    return any(term.lower() in text for term in outcome.queries)


def outcome_groups(
    orphans: Sequence[Graded], outcomes: Sequence[Outcome]
) -> dict[str, tuple[Graded, ...]]:
    """Orphans per claim outcome they would serve, in outcome order. An orphan joins every
    outcome it names; one that names none joins the first outcome of its sub-questions."""
    groups: dict[str, list[Graded]] = {o.outcome_id: [] for o in outcomes}
    for g in orphans:
        named = [o.outcome_id for o in outcomes if serves(g, o)]
        by_sub = [o.outcome_id for o in outcomes if o.sub_question_id in g.scored.sub_question_ids][
            :1
        ]
        for oid in named or by_sub:
            groups[oid].append(g)
    return {k: tuple(v) for k, v in groups.items() if v}


def retag_groups(
    orphans: Sequence[Graded], outcomes: Sequence[Outcome], min_count: int
) -> dict[str, tuple[Graded, ...]]:
    """The outcome groups that reach ``min_count`` (none when it is 0)."""
    if min_count <= 0:
        return {}
    return {k: v for k, v in outcome_groups(orphans, outcomes).items() if len(v) >= min_count}


def repooled(
    pool: Sequence[Scored], graded: Sequence[Graded], refs: set[str], changed: Sequence[str]
) -> list[Scored]:
    """The per-claim pool after a re-tag: a re-tagged item (``refs``) takes its merged findings;
    every other item drops its findings on a changed claim (tagged against the old statement)."""
    now = {g.scored.candidate.ref: g.scored for g in graded}
    gone = set(changed)
    out: list[Scored] = []
    for s in pool:
        new = now.get(s.candidate.ref) if s.candidate.ref in refs else None
        if new is not None:
            out.append(new)
        elif gone & set(s.claim_findings):
            keep = {k: v for k, v in s.claim_findings.items() if k not in gone}
            status = {k: v for k, v in s.claim_status.items() if k in keep}
            out.append(replace(s, claim_findings=keep, claim_status=status))
        else:
            out.append(s)
    return out


def orphan_context(orphans: Sequence[Graded]) -> str:
    """The ``$context`` block of the re-plan: the orphan titles, strongest designs first."""
    lines = [
        f"- {truncate(g.scored.candidate.title, TITLE_CHARS)} ({g.design})"
        for g in orphans[:CONTEXT_TITLES]
    ]
    return (
        "Kept studies that no claim covers yet. Re-plan so that the outcomes and claims cover "
        "what they measure, if it is an outcome of this question:\n" + "\n".join(lines)
    )


def retag_refs(
    graded: Sequence[Graded], orphans: Sequence[Graded], changed: Sequence[str]
) -> set[str]:
    """The items to re-tag: the orphans, and every item with a finding on a changed claim."""
    refs = {g.scored.candidate.ref for g in orphans}
    refs.update(
        g.scored.candidate.ref for g in graded if set(changed) & set(g.scored.claim_findings)
    )
    return refs


def merged(
    graded: Sequence[Graded],
    retagged: Mapping[str, Scored],
    changed: Sequence[str],
    orphan_refs: set[str],
) -> tuple[Graded, ...]:
    """``graded`` with new findings on the changed claims (every claim for an orphan). A re-tagged
    finding carries the status the checker gave it (``new.claim_status``); the rest keep theirs."""
    out: list[Graded] = []
    for g in graded:
        new = retagged.get(g.scored.candidate.ref)
        if new is None:
            out.append(g)
            continue
        fresh = set(new.claim_findings) if g.scored.candidate.ref in orphan_refs else set(changed)
        keep = {k: v for k, v in g.scored.claim_findings.items() if k not in fresh | set(changed)}
        findings = {**keep, **{k: v for k, v in new.claim_findings.items() if k in fresh}}
        status = {k: v for k, v in g.scored.claim_status.items() if k in keep}
        status.update({k: v for k, v in new.claim_status.items() if k in findings and k in fresh})
        out.append(
            replace(g, scored=replace(g.scored, claim_findings=findings, claim_status=status))
        )
    return tuple(out)
