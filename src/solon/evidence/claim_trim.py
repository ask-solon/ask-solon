"""D19b: over-cap claims are trimmed in code, never rejected (flag ``claims_trimmed:<n>``).

The v7 models listed every outcome and claimed all of them (4 of 6 replies over the cap). The
trim keeps, per option, in priority order:

- a reform option: its primary-outcome benefit, then its due sub-question outcomes
  (``due_for``, one per sub-question first), then its other claims in outcome order, up to
  ``cap``; plus its distinguishing claim (its first exclusive outcome) on top. A harm on a
  sub-question outcome is never trimmed away when it has one ().
- the status quo: a claim whose reform twin outcome was trimmed goes first; then it keeps its
  harm on the primary outcome, its first benefit on a reform's harm outcome (), then its
  mirrors in the due order, up to ``cap``.

the trim runs at plan time, before the screen (``ClaimsPlanning._plan_claims`` ->
``claim_cache.plan_of`` -> ``capped``; the screen tags the kept claims only), so it cannot see
screen tags. S0 names no outcomes, so
outcomes it cannot tell apart keep the reply's relative order (a stable sort). Without a frame
(old callers, tests) the reply order stands. The kept claims stay in reply order. Nothing here
calls a model."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING

from solon.evidence.claim_budget import due_for, due_outcomes, exclusive

if TYPE_CHECKING:
    from solon.evidence.claim_coverage import ClaimFrame
    from solon.evidence.outcomes import ClaimOutcomeSpec, ClaimSpec, ClaimsReply

WORD = re.compile(r"[a-z0-9]+")


def _stems(text: str) -> list[str]:
    words = WORD.findall(text.lower())
    return [w[:-1] if len(w) > 4 and w.endswith("s") else w for w in words]


def s0_ordered(reply: ClaimsReply, frame: ClaimFrame | None) -> ClaimsReply:
    """``reply`` with its outcomes in S0 order (see the module doc); the primary stays
    first. Outcomes S0 cannot tell apart keep their relative order (a stable sort)."""
    if frame is None or not frame.sub_questions or len(reply.outcomes) < 2:
        return reply
    subs = frame.sub_questions
    index = {q: n for n, q in enumerate(subs)}
    texts = {q: _stems(t) for q, t in subs.items()}
    generic = set.intersection(*(set(v) for v in texts.values()))
    generic |= {w for t in (*frame.labels.values(), *frame.scopes.values()) for w in _stems(t)}

    def at(o: ClaimOutcomeSpec) -> tuple[int, int]:
        words = texts.get(o.sub_question_id or "", [])
        named = set(_stems(o.name)) - generic
        pos = next((n for n, w in enumerate(words) if w in named and len(w) > 3), len(words))
        return index.get(o.sub_question_id or "", len(index)), pos

    head, *rest = reply.outcomes
    return reply.model_copy(update={"outcomes": (head, *sorted(rest, key=at))})


def _ranked(
    claims: Sequence[ClaimSpec], first: Callable[[ClaimSpec], bool], order: Sequence[str]
) -> list[ClaimSpec]:
    """``claims`` with the ``first`` ones ahead, then by ``order`` (unlisted outcomes last)."""
    at = {k: n for n, k in enumerate(dict.fromkeys(order))}
    return sorted(claims, key=lambda c: (not first(c), at.get(c.outcome, len(at))))


def _reform_kept(
    reply: ClaimsReply, option: str, reforms: Sequence[str], cap: int, primary: str
) -> list[ClaimSpec]:
    sub_of = {o.key.strip(): o.sub_question_id for o in reply.outcomes}
    extra = exclusive(reply, reforms)[option][:1]
    order = [*due_for(reply, option, reforms, cap), *(o.key.strip() for o in reply.outcomes)]
    mine = [c for c in reply.claims if c.option_id == option]
    others = [c for c in mine if c.outcome not in extra]
    regular = _ranked(others, lambda c: c.outcome == primary, order)
    kept = regular[:cap]
    harm = next((c for c in regular if c.role == "harm" and sub_of.get(c.outcome)), None)
    if harm is not None and harm not in kept and len(kept) > 1:
        kept = [*kept[:-1], harm]
    return [*kept, *(c for c in mine if c.outcome in extra)]


def _status_quo_kept(
    reply: ClaimsReply, sq: str, before: set[str], kept: Sequence[ClaimSpec], cap: int
) -> list[ClaimSpec]:
    primary = reply.outcomes[0].key.strip()
    after = {c.outcome for c in kept}
    harms = {c.outcome for c in kept if c.role == "harm"}
    mine = [
        c
        for c in reply.claims
        if c.option_id == sq and not (c.outcome in before and c.outcome not in after)
    ]
    avoided = next((c for c in mine if c.role == "benefit" and c.outcome in harms), None)
    order = [*due_outcomes(reply, len(reply.outcomes)), *(o.key.strip() for o in reply.outcomes)]
    ranked = _ranked(mine, lambda c: c.outcome == primary and c.role == "harm", order)
    if avoided is not None:
        rest = [c for c in ranked if c is not avoided]
        head = rest[:1] if rest and rest[0].outcome == primary and rest[0].role == "harm" else []
        ranked = [*head, avoided, *rest[len(head) :]]
    return ranked[:cap]


def capped(
    reply: ClaimsReply,
    option_ids: Sequence[str],
    cap: int,
    frame: ClaimFrame | None = None,
) -> tuple[ClaimsReply, int]:
    """The reply with each option's claims within the cap, and how many claims were cut.
    ``frame`` (S0) ranks the outcomes in S0 order ()."""
    if not reply.outcomes:
        return reply, 0
    ranked = s0_ordered(reply, frame)
    sq = reply.status_quo if reply.status_quo in option_ids else None
    reforms = [o for o in option_ids if o != sq]
    primary = reply.outcomes[0].key.strip()
    kept = [c for r in reforms for c in _reform_kept(ranked, r, reforms, cap, primary)]
    if sq is not None:
        before = {c.outcome for c in reply.claims if c.option_id in reforms}
        kept += _status_quo_kept(ranked, sq, before, kept, cap)
    keep = {id(c) for c in kept}
    claims = tuple(c for c in reply.claims if id(c) in keep or c.option_id not in option_ids)
    cut = len(reply.claims) - len(claims)
    return (reply.model_copy(update={"claims": claims}), cut) if cut else (reply, 0)
