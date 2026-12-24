"""Cross-vendor check of the screen's for/against tags, and who screens.

One utility model screens the candidates (relevance, sub-questions, a direction per option). A
single model's direction tags were wrong on half of a live sample, so before the keep quotas apply,
a shortlist is re-tagged by a second model of another vendor:

1. ``shortlist``: up to ``factor x depth`` candidates per (option, direction) bucket, by the
   screen's own ranking (the items that would fill the quotas, with a margin), plus up to
   ``none_cap`` relevant items the screener tagged ``none`` for every option.
2. The checker re-tags the shortlist with the same ``s1_screen`` prompt.
3. Where the two disagree on an (item, option), a tie-break model of a third vendor tags those
   candidates; the majority wins. With no majority (three different directions, or a tie-break
   that failed) the stance is ``mixed``.
4. The keep quotas then apply to the final stances. Every vote is kept on the item.

``screen_roster`` picks the three models from the panel's utility models: the rotation starts
at a bloc chosen by the topic hash, so the screener is not always the same model, and no two of
the three share a vendor.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, cast

from solon.core.contracts.common import Bloc
from solon.core.contracts.s00_framing import Option, SubQuestion
from solon.core.contracts.s01_evidence import ClaimFinding, ClaimVote, Stance, StanceVote
from solon.core.stage import StageContext
from solon.evidence.grading import (
    DIRECTIONS,
    ClaimLike,
    Scored,
    claim_bucket,
    claim_depth,
    claim_keep,
    claim_slots,
    eligible_of,
)
from solon.evidence.pack import Candidate
from solon.evidence.stance_policy import (
    TiebreakScope,
    claim_status_of,
    conservative_claims,
    needs_tiebreak,
    screen_with_retry,
    tiebreak_out_of_range,
)
from solon.llm.judging import Judge
from solon.llm.panel import Panel, vendor_of

HARM_RE = re.compile(
    r"\b(harms?|harmful|harmed|burdens?|burdensome|regressiv\w*|loss(?:es)?|lost|"
    r"displace\w*|cross-border|adverse|unintended|backfir\w*|worsen\w*)\b",
    re.IGNORECASE,
)
"""Words that mark a finding about a harm of an option."""


def names_harm(scored: Scored) -> bool:
    return HARM_RE.search(f"{scored.candidate.title} {scored.candidate.text}") is not None


@dataclass(frozen=True)
class ScreenRoster:
    """The screener, the checker (another vendor) and the tie-break (a third vendor)."""

    screener: Judge
    checker: Judge | None = None
    tiebreaker: Judge | None = None


def screen_roster(panel: Panel, topic_id: str) -> ScreenRoster:
    """Three utility models of three vendors; the screener rotates with the topic hash.

    The cycle is read from a bloc chosen by the topic hash: its utility model screens. The
    helper (the last bloc of that rotation, which also writes queries and outcomes) checks, so
    the work spreads; the others break ties. A vendor is never used twice.
    """
    cycle = panel.extractor_cycle
    start = int(hashlib.sha256(topic_id.encode()).hexdigest()[:8], 16) % len(cycle)
    ordered = [panel.utility[cycle[(start + k) % len(cycle)]] for k in range(len(cycle))]
    pool = [ordered[0], *reversed(ordered[1:])] if len(ordered) > 1 else ordered
    chosen: list[str] = []
    for model_id in pool:
        if vendor_of(model_id) not in {vendor_of(m) for m in chosen}:
            chosen.append(model_id)
        if len(chosen) == 3:
            break
    judges = [Judge(Bloc(panel.bloc_of(m)), m) for m in chosen]
    return ScreenRoster(judges[0], *(judges[1:] + [None, None])[:2])


# --- the pure parts ---------------------------------------------------------------------------


def stance_depth(keep_top: int, n_options: int) -> int:
    """Items per (option, direction) bucket on the check shortlist when there are no claims."""
    return max(1, keep_top // (4 * max(n_options, 1)))


def conflicts(
    ranked: Sequence[Scored], claims: Sequence[ClaimLike], cap: int
) -> tuple[Scored, ...]:
    """Items whose claim findings contradict their stance on the option (best first, <= ``cap``).

    An item that confirms X's harm or contradicts X's benefit while X is ``supports``, or that
    confirms X's benefit while X is ``opposes`` (the e06/e21 class of wrong-way stances).
    """

    def clash(s: Scored) -> bool:
        for c in claims:
            finding, stance = s.claim_findings.get(c.claim_id), s.option_stances.get(c.option_id)
            harmful = (c.role == "harm" and finding == "confirms") or (
                c.role == "benefit" and finding == "contradicts"
            )
            if (harmful and stance == "supports") or (
                c.role == "benefit" and finding == "confirms" and stance == "opposes"
            ):
                return True
        return False

    return tuple([s for s in ranked if clash(s)][: max(cap, 0)])


def claim_shortlist_reasons(
    ranked: Sequence[Scored],
    claims: Sequence[ClaimLike],
    per_bucket: int,
    *,
    min_relevance: float,
    conflict_cap: int,
    none_cap: int,
    none_floor: float,
    harm_cap: int,
    r7_cap: int = 0,
) -> dict[str, tuple[str, ...]]:
    """The check shortlist with claims, as ref -> why it joined: ``claim`` (top ``per_bucket`` of
    a claim bucket), ``conflict`` (stance and claim conflicts), ``silent`` (up to ``none_cap``
    items with no stance and no claim), ``harm`` (up to ``harm_cap`` more items tagged on a harm
    claim) and ``r7`` (up to ``r7_cap`` R7 candidates). An item can have several reasons."""
    why: dict[str, list[str]] = {}

    def add(items: Sequence[Scored], reason: str) -> None:
        for s in items:
            why.setdefault(s.candidate.ref, []).append(reason)

    for c in claims:
        add(claim_bucket(ranked, c.claim_id, min_relevance)[: max(per_bucket, 0)], "claim")
    add(conflicts(ranked, claims, conflict_cap), "conflict")
    option_ids = {c.option_id for c in claims}
    silent = [
        s
        for s in ranked
        if s.relevance >= none_floor
        and not s.claim_findings
        and all(s.option_stances.get(o, "none") == "none" for o in option_ids)
    ]
    add(silent[: max(none_cap, 0)], "silent")
    harm_ids = {c.claim_id for c in claims if c.role == "harm"}
    harm = [s for s in ranked if s.candidate.ref not in why and harm_ids & set(s.claim_findings)]
    add(harm[: max(harm_cap, 0)], "harm")
    add(r7_candidates(ranked, claims, set(why), r7_cap), "r7")
    return {s.candidate.ref: tuple(why[s.candidate.ref]) for s in ranked if s.candidate.ref in why}


def claim_shortlist(
    ranked: Sequence[Scored], claims: Sequence[ClaimLike], per_bucket: int, **caps: Any
) -> tuple[Scored, ...]:
    """The check shortlist with claims (see ``claim_shortlist_reasons``), in rank order."""
    why = claim_shortlist_reasons(ranked, claims, per_bucket, **caps)
    return tuple(s for s in ranked if s.candidate.ref in why)


def r7_candidates(
    ranked: Sequence[Scored], claims: Sequence[ClaimLike], taken: set[str], cap: int
) -> tuple[Scored, ...]:
    """Items that could grant or veto an R7 upgrade (best first, <= ``cap``, not yet taken).

    The design is not known before grading, so a candidate is a non-review item with a direction
    (confirms or contradicts) on a claim: one unchecked screener tag must not decide an upgrade.
    """
    claim_ids = {c.claim_id for c in claims}

    def review(s: Scored) -> bool:
        return any(
            "review" in t.lower() or "meta-analysis" in t.lower() for t in s.candidate.pub_types
        )

    pick = [
        s
        for s in ranked
        if s.candidate.ref not in taken
        and not review(s)
        and any(s.claim_findings.get(k) in ("confirms", "contradicts") for k in claim_ids)
    ]
    return tuple(pick[: max(cap, 0)])


def shortlist(
    ranked: Sequence[Scored],
    option_ids: Sequence[str],
    per_bucket: int,
    none_cap: int = 0,
    none_floor: float = 0.0,
    harm_cap: int = 0,
) -> tuple[Scored, ...]:
    """The fallback shortlist (no claims): the best ``per_bucket`` of every (option, direction)
    bucket, in rank order, once each.

    A ``mixed`` item sits in both direction buckets of its option, once per bucket.
    ``ranked`` holds only items at or above the keep relevance floor; the best ``none_cap`` of
    those the screener tagged ``none`` for every option and scored at least ``none_floor`` join
    the shortlist too, so a relevant paper whose direction the screener missed gets a second look.
    So do up to ``harm_cap`` further items whose text names a harm of an option (burden, loss).
    """
    take: set[str] = set()
    for option in option_ids:
        for direction in DIRECTIONS:
            bucket = [s for s in ranked if s.option_stances.get(option) in (direction, "mixed")]
            take.update(s.candidate.ref for s in bucket[: max(per_bucket, 0)])
    silent = [
        s
        for s in ranked
        if s.relevance >= none_floor
        and all(s.option_stances.get(o, "none") == "none" for o in option_ids)
    ]
    take.update(s.candidate.ref for s in silent[: max(none_cap, 0)])
    harm = [s for s in ranked if s.candidate.ref not in take and names_harm(s)]
    take.update(s.candidate.ref for s in harm[: max(harm_cap, 0)])
    return tuple(s for s in ranked if s.candidate.ref in take)


def resolve_stance(votes: Sequence[Stance]) -> Stance:
    """The majority of the votes; ``mixed`` when there is none (and for no votes, ``none``)."""
    if not votes:
        return "none"
    top, count = Counter(votes).most_common(1)[0]
    return top if count * 2 > len(votes) else "mixed"


def disagreeing_options(a: Mapping[str, Stance], b: Mapping[str, Stance]) -> tuple[str, ...]:
    return tuple(o for o in a if o in b and a[o] != b[o])


def resolved(votes: Sequence[StanceVote], option_ids: Sequence[str]) -> dict[str, Stance]:
    """The final stance per option from every vote."""
    return {o: resolve_stance([v.stances.get(o, "none") for v in votes]) for o in option_ids}


def resolved_claims(
    votes: Sequence[StanceVote], claim_ids: Sequence[str]
) -> dict[str, ClaimFinding]:
    """The final finding per claim: the majority of the votes (a missing claim counts as none),
    else ``mixed``; a claim every vote left out stays out (the map is sparse)."""
    final: dict[str, ClaimFinding] = {}
    for k in claim_ids:
        cast_ = [v.claim_findings.get(k, "none") for v in votes]
        if all(x == "none" for x in cast_):
            continue
        top, count = Counter(cast_).most_common(1)[0]
        if (
            len(cast_) > 2
            and cast_[0] != cast_[1]
            and cast_[2] not in cast_[:2]
            or count * 2 <= len(cast_)
        ):  # tie-break outside the originals
            final[k] = "mixed"
        elif top != "none":
            final[k] = cast("ClaimFinding", top)
    return final


def disagreeing_claims(
    a: Mapping[str, ClaimFinding], b: Mapping[str, ClaimFinding], claim_ids: Sequence[str]
) -> tuple[str, ...]:
    return tuple(k for k in claim_ids if a.get(k, "none") != b.get(k, "none"))


def vote_of(model: Judge, scored: Scored) -> StanceVote:
    findings: dict[str, ClaimVote] = dict(scored.claim_findings)
    return StanceVote(
        model=model.model_id, stances=dict(scored.option_stances), claim_findings=findings
    )


# --- the stage step ---------------------------------------------------------------------------


def screen_pass(
    ctx: StageContext,
    candidates: Sequence[Candidate],
    *,
    question: str,
    options: Sequence[Option],
    sub_questions: Sequence[SubQuestion],
    roster: ScreenRoster,
    batch_size: int,
    claims: Sequence[ClaimLike] = (),
) -> tuple[tuple[Scored, ...], tuple[str, ...]]:
    """One screening pass (the roster's screener) over ``candidates``: scored items and flags.

    Snowballing runs a second pass over the new candidates only; both go to ``check_and_keep``.
    A failed batch is retried once as two halves (``screen_retry:<ref>``; what still fails is
    ``screen_failed:<ref>``), as does for grading."""
    scored, flags = screen_with_retry(
        ctx,
        candidates,
        model=roster.screener,
        question=question,
        options=options,
        sub_questions=sub_questions,
        batch_size=batch_size,
        fail_flag="screen_failed",
        retry_flag="screen_retry",
        claims=claims,
    )
    return tuple(scored), tuple(flags)


def screen_and_check(
    ctx: StageContext,
    candidates: Sequence[Candidate],
    *,
    question: str,
    options: Sequence[Option],
    sub_questions: Sequence[SubQuestion],
    roster: ScreenRoster,
    batch_size: int,
    keep_top: int,
    min_relevance: float,
    claims: Sequence[ClaimLike] = (),
    **rest: Any,
) -> tuple[tuple[Scored, ...], tuple[str, ...]]:
    """``screen_pass`` then ``check_and_keep`` (see there for the remaining keywords)."""
    scored, flags = screen_pass(
        ctx,
        candidates,
        question=question,
        options=options,
        sub_questions=sub_questions,
        roster=roster,
        batch_size=batch_size,
        claims=claims,
    )
    kept, more = check_and_keep(
        ctx,
        scored,
        question=question,
        options=options,
        sub_questions=sub_questions,
        roster=roster,
        batch_size=batch_size,
        keep_top=keep_top,
        min_relevance=min_relevance,
        claims=claims,
        **rest,
    )
    return kept, (*flags, *more)


def check_and_keep(
    ctx: StageContext,
    scored: Sequence[Scored],
    *,
    question: str,
    options: Sequence[Option],
    sub_questions: Sequence[SubQuestion],
    roster: ScreenRoster,
    batch_size: int,
    keep_top: int,
    min_relevance: float,
    claims: Sequence[ClaimLike] = (),
    quota: int = 2,
    claim_min_relevance: float = 0.5,
    conflict_cap: int = 10,
    check: bool = True,
    shortlist_factor: int = 2,
    none_cap: int = 0,
    none_floor: float = 0.0,
    harm_cap: int = 0,
    r7_cap: int = 0,
    tiebreak_scope: TiebreakScope = "scoped",
    pool_sink: list[Scored] | None = None,
) -> tuple[tuple[Scored, ...], tuple[str, ...]]:
    """Cross-check the shortlist's stances and claim findings, then apply the claim keep.

    ``scored`` is every screened item (all passes). ``claim_slot_overflow:<k>`` flags a claim that
    got no reserved slot (more claims than ``keep_top // 2``); it still appears in the gaps.
    ``pool_sink``, when given, receives every eligible screened item (kept or not) for the
    per-claim pool.
    """
    ask = {
        "question": question,
        "options": options,
        "sub_questions": sub_questions,
        "batch_size": batch_size,
        "claims": claims,
    }
    flags: list[str] = []
    ranked = eligible_of(scored, min_relevance)
    option_ids = [o.option_id for o in options]
    claim_ids = [c.claim_id for c in claims]
    if check and roster.checker is not None and ranked:
        if claims:
            depth = claim_depth(quota, keep_top, len(claims))
            why = claim_shortlist_reasons(
                ranked,
                claims,
                shortlist_factor * depth,
                min_relevance=claim_min_relevance,
                conflict_cap=conflict_cap,
                none_cap=none_cap,
                none_floor=none_floor,
                harm_cap=harm_cap,
                r7_cap=r7_cap,
            )
            short = tuple(s for s in ranked if s.candidate.ref in why)
        else:
            short = shortlist(
                ranked,
                option_ids,
                shortlist_factor * stance_depth(keep_top, len(option_ids)),
                none_cap,
                none_floor,
                harm_cap,
            )
            why = {s.candidate.ref: ("bucket",) for s in short}
        ranked = [replace(s, shortlist_reasons=why.get(s.candidate.ref, ())) for s in ranked]
        short = tuple(s for s in ranked if s.candidate.ref in why)
        counts = Counter(r for rs in why.values() for r in rs)
        again, more = screen_with_retry(
            ctx,
            [s.candidate for s in short],
            model=roster.checker,
            fail_flag="stance_check_failed",
            **ask,
        )
        second = {s.candidate.ref: s for s in again}
        reason = {
            s.candidate.ref: needs_tiebreak(s, second[s.candidate.ref], claim_ids, tiebreak_scope)
            for s in short
            if s.candidate.ref in second
        }
        sent = [s for s in short if reason.get(s.candidate.ref)]
        third: dict[str, Scored] = {}
        if sent and roster.tiebreaker is not None:
            broke, extra = screen_with_retry(
                ctx,
                [s.candidate for s in sent],
                model=roster.tiebreaker,
                fail_flag="stance_tiebreak_failed",
                **ask,
            )
            third = {s.candidate.ref: s for s in broke}
            more += extra
        pairs = claim_pairs = 0
        for s in short:
            other = second.get(s.candidate.ref)
            if other is not None:
                pairs += len(disagreeing_options(s.option_stances, other.option_stances))
                claim_pairs += len(
                    disagreeing_claims(s.claim_findings, other.claim_findings, claim_ids)
                )
        conservative = {
            s.candidate.ref
            for s in short
            if s.candidate.ref in second
            and not reason.get(s.candidate.ref)
            and disagreeing_claims(
                s.claim_findings, second[s.candidate.ref].claim_findings, claim_ids
            )
        }
        ranked = [
            _with_votes(
                s,
                roster,
                second.get(s.candidate.ref),
                third.get(s.candidate.ref),
                option_ids,
                claim_ids,
                conservative=s.candidate.ref in conservative,
            )
            for s in ranked
        ]
        by_reason = Counter(r for r in reason.values() if r)
        flags = [
            *flags,
            *more,
            f"shortlist:{len(short)}",
            *(f"shortlist_reason:{k}:{n}" for k, n in sorted(counts.items())),
            *(f"stance_tiebreak_sent:{k}:{n}" for k, n in sorted(by_reason.items())),
            *([f"claim_conservative:{len(conservative)}"] if conservative else []),
            *([f"stance_disagreements:{pairs}"] if pairs else []),
            *([f"claim_disagreements:{claim_pairs}"] if claim_pairs else []),
        ]
    _, overflow = claim_slots(claim_ids, keep_top)
    flags = [*flags, *(f"claim_slot_overflow:{k}" for k in overflow)]
    flags += _out_of_range_flag(ranked, claim_ids)
    if pool_sink is not None:
        pool_sink.extend(ranked)
    kept = claim_keep(ranked, claim_ids, keep_top, quota=quota, min_relevance=claim_min_relevance)
    return kept, tuple(flags)


def recheck(
    ctx: StageContext,
    scored: Sequence[Scored],
    *,
    question: str,
    options: Sequence[Option],
    sub_questions: Sequence[SubQuestion],
    roster: ScreenRoster,
    batch_size: int,
    claims: Sequence[ClaimLike] = (),
    tiebreak_scope: TiebreakScope = "scoped",
) -> tuple[tuple[Scored, ...], tuple[str, ...]]:
    """Cross-vendor check of exactly ``scored`` (no shortlist, no keep): the checker re-tags every
    item, the tie-break settles the disagreements the scope sends on. Used for re-tagged items."""
    if roster.checker is None or not scored:
        return tuple(
            replace(s, claim_status={k: "screener_only" for k in s.claim_findings}) for s in scored
        ), ()
    ask = {
        "question": question,
        "options": options,
        "sub_questions": sub_questions,
        "batch_size": batch_size,
        "claims": claims,
    }
    option_ids = [o.option_id for o in options]
    claim_ids = [c.claim_id for c in claims]
    again, flags = screen_with_retry(
        ctx,
        [s.candidate for s in scored],
        model=roster.checker,
        fail_flag="stance_check_failed",
        **ask,
    )
    second = {s.candidate.ref: s for s in again}
    sent = [
        s
        for s in scored
        if s.candidate.ref in second
        and needs_tiebreak(s, second[s.candidate.ref], claim_ids, tiebreak_scope)
    ]
    third: dict[str, Scored] = {}
    if sent and roster.tiebreaker is not None:
        broke, extra = screen_with_retry(
            ctx,
            [s.candidate for s in sent],
            model=roster.tiebreaker,
            fail_flag="stance_tiebreak_failed",
            **ask,
        )
        third = {s.candidate.ref: s for s in broke}
        flags = (*flags, *extra)
    sent_refs = {s.candidate.ref for s in sent}
    out = tuple(
        _with_votes(
            s,
            roster,
            second.get(s.candidate.ref),
            third.get(s.candidate.ref),
            option_ids,
            claim_ids,
            conservative=s.candidate.ref in second
            and s.candidate.ref not in sent_refs
            and bool(
                disagreeing_claims(
                    s.claim_findings, second[s.candidate.ref].claim_findings, claim_ids
                )
            ),
        )
        for s in scored
    )
    return out, (*flags, *_out_of_range_flag(out, claim_ids))


def _out_of_range_flag(scored: Sequence[Scored], claim_ids: Sequence[str]) -> list[str]:
    n = sum(
        len(tiebreak_out_of_range([v.claim_findings for v in s.votes], claim_ids)) for s in scored
    )
    return [f"tiebreak_out_of_range:{n}"] if n else []


def _with_votes(
    s: Scored,
    roster: ScreenRoster,
    second: Scored | None,
    third: Scored | None,
    option_ids: Sequence[str],
    claim_ids: Sequence[str] = (),
    *,
    conservative: bool = False,
) -> Scored:
    """``s`` with every vote cast and the final stances; untouched when it was not re-tagged.

    ``conservative``: the two vendors differ on claims only and the item gets no tie-break, so
    each differing claim is ``mixed`` (dropped when one side says ``none``)."""
    if second is None or roster.checker is None:
        status = {k: "screener_only" for k in s.claim_findings}
        return replace(s, claim_status=status)
    votes = [vote_of(roster.screener, s), vote_of(roster.checker, second)]
    if third is not None and roster.tiebreaker is not None:
        votes.append(vote_of(roster.tiebreaker, third))
    findings = (
        conservative_claims(s.claim_findings, second.claim_findings, claim_ids)
        if conservative
        else resolved_claims(votes, claim_ids)
    )
    status = claim_status_of([v.claim_findings for v in votes], claim_ids)
    return replace(
        s,
        option_stances=resolved(votes, option_ids),
        claim_findings=findings,
        claim_status={k: status.get(k, "screener_only") for k in findings},
        votes=tuple(votes),
    )
