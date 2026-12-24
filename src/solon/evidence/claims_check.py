"""A second company looks at the claim plan (``s1_claims_check``): what is missing or one-sided?

The rule, fixed in code: **the checker can add, never remove or reword.** What the two companies
do not agree on is therefore in the plan, and the studies decide: each one can confirm or
contradict a claim. An addition counts when it names a known option, sits on an outcome that
option has no claim on yet, and passes the code checks every claim passes (no comparison of
options, no take-up of the policy itself). At most ``MAX_ADDED`` are taken, and at most
``MAX_PER_OPTION`` for one option: first the ones that give an option a side it lacks, then the
options in turn, where a missing side that was filled counts as a turn. After that every option must
have a claim for it (benefit) and a claim against it (harm), else the stage stops.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from solon.core.contracts.s00_framing import S0Framing
from solon.core.contracts.topic import Criterion
from solon.core.stage import StageContext, StageError
from solon.evidence.claim_cache import ClaimPlan
from solon.evidence.claim_checks import comparative, takeup_outcome
from solon.evidence.claim_coverage import ClaimFrame, option_line
from solon.evidence.outcomes import (
    CLAIM_STATEMENT_MAX,
    ROLES,
    Claim,
    ClaimOutcomeSpec,
    ClaimsReply,
    Outcome,
)
from solon.evidence.prep import Step, ask_checker, in_turn

PROMPT_ID = "s1_claims_check"
MAX_ADDED = 4
MAX_PER_OPTION = 2
MAX_NEW_OUTCOMES = 2
SIDE = {"benefit": "for", "harm": "against"}


@dataclass(frozen=True)
class _Addition:
    claim: Claim
    new_outcome: ClaimOutcomeSpec | None


def lacking(claims: Sequence[Claim], option_ids: Sequence[str]) -> list[tuple[str, str]]:
    """The (option, role) pairs without a claim."""
    have = {(c.option_id, c.role) for c in claims}
    return [(o, r) for o in option_ids for r in ROLES if (o, r) not in have]


def _additions(
    plan: ClaimPlan, reply: ClaimsReply, option_ids: Sequence[str], frame: ClaimFrame
) -> list[_Addition]:
    """The claims of ``reply`` that may join the plan, in reply order (rule above)."""
    known = {o.outcome_id: o.outcome_id for o in plan.outcomes}
    by_name = {o.name.lower(): o.outcome_id for o in plan.outcomes}
    new: dict[str, ClaimOutcomeSpec] = {}
    for spec in reply.outcomes:
        key, name = spec.key.strip(), spec.name.strip().lower()
        if not key or not name or key in known or takeup_outcome(name):
            continue
        if name in by_name:
            known[key] = by_name[name]
        else:
            new.setdefault(key, spec)
    taken = {(c.option_id, c.outcome_id) for c in plan.claims}
    said = {c.statement.lower() for c in plan.claims}
    out: list[_Addition] = []
    for c in reply.claims:
        key = c.outcome.strip()
        outcome, text = known.get(key, key), c.statement.strip()[:CLAIM_STATEMENT_MAX]
        if (
            c.option_id not in option_ids
            or (key not in known and key not in new)
            or (c.option_id, outcome) in taken
            or not text
            or text.lower() in said
            or not c.query.strip()
            or comparative(text, c.option_id, option_ids, frame.labels)
        ):
            continue
        taken.add((c.option_id, outcome))
        said.add(text.lower())
        claim = Claim(
            "", c.option_id, c.role, outcome, text, c.query.strip(), c.criterion, c.effect
        )
        out.append(_Addition(claim, new.get(key)))
    return out


def with_additions(
    plan: ClaimPlan,
    reply: ClaimsReply,
    option_ids: Sequence[str],
    sub_ids: Sequence[str],
    frame: ClaimFrame,
) -> ClaimPlan:
    """``plan`` plus the checker's claims and outcomes the rule accepts, numbered after its own."""
    empty = set(lacking(plan.claims, option_ids))
    filling: list[_Addition] = []
    rest: list[_Addition] = []
    for add in _additions(plan, reply, option_ids, frame):
        side = (add.claim.option_id, add.claim.role)
        (filling if side in empty else rest).append(add)
        empty.discard(side)
    outcomes, claims, search = list(plan.outcomes), list(plan.claims), list(plan.search)
    ids: dict[str, str] = {}
    had = [a.claim.option_id for a in filling]
    for add in (*filling, *in_turn(rest, lambda a: a.claim.option_id, had)):
        got = [c.option_id for c in claims[len(plan.claims) :]]
        if len(got) == MAX_ADDED:
            break
        claim, spec = add.claim, add.new_outcome
        if got.count(claim.option_id) == MAX_PER_OPTION:
            continue
        if spec is not None and claim.outcome_id not in ids:
            if len(ids) == MAX_NEW_OUTCOMES:
                continue
            ids[claim.outcome_id] = f"o{len(outcomes) + 1:02d}"
            sub = spec.sub_question_id if spec.sub_question_id in sub_ids else None
            outcomes.append(
                Outcome(
                    outcome_id=ids[claim.outcome_id],
                    sub_question_id=sub,
                    name=spec.name.strip(),
                    unit_hint=spec.unit_hint.strip(),
                    search_terms=tuple(t.strip() for t in spec.search_terms if t.strip()),
                )
            )
            if sub:
                search.append((sub, spec.name.strip()))
        outcome_id = ids.get(claim.outcome_id, claim.outcome_id)
        claims.append(replace(claim, claim_id=f"k{len(claims) + 1:02d}", outcome_id=outcome_id))
        outcomes = [
            replace(o, option_ids=tuple(dict.fromkeys((*o.option_ids, claim.option_id))))
            if o.outcome_id == outcome_id
            else o
            for o in outcomes
        ]
    return replace(plan, outcomes=tuple(outcomes), claims=tuple(claims), search=tuple(search))


def second_look(
    ctx: StageContext,
    plan: ClaimPlan,
    step: Step,
    s0: S0Framing,
    flags: list[str],
) -> ClaimPlan:
    """The plan with the checker's additions (flags ``claims_checked:<added>`` and
    ``claim_added:<id>``). ``StageError``, with the option and the side, when no checker leaves
    every option with a claim for it and one against it."""
    option_ids = [o.option_id for o in s0.options]
    sub_ids = [q.sub_question_id for q in s0.sub_questions]
    frame = ClaimFrame.of(s0)
    values = {
        "question": s0.question_neutral or "",
        "options": "\n".join(option_line(o) for o in s0.options),
        "sub_questions": "\n".join(f"- {q.sub_question_id}: {q.text}" for q in s0.sub_questions),
        "outcomes": "\n".join(
            f"- {o.outcome_id}: {o.name} ({o.sub_question_id or 'no sub-question'})"
            for o in plan.outcomes
        ),
        "claims": "\n".join(
            f"- {c.option_id} | {c.role} | {c.outcome_id} | {c.statement}" for c in plan.claims
        ),
        "criteria": ", ".join(c.value for c in Criterion),
        "max_added": MAX_ADDED,
        "max_per_option": MAX_PER_OPTION,
        "max_outcomes": MAX_NEW_OUTCOMES,
    }

    def check(reply: ClaimsReply) -> str | None:
        still = lacking(with_additions(plan, reply, option_ids, sub_ids, frame).claims, option_ids)
        if not still:
            return None
        gaps = "; ".join(f"{o} has no usable claim {SIDE[r]} it (role {r})" for o, r in still)
        return (
            f"{gaps}. Add one for each, on an outcome that option has no claim on yet, without "
            "comparing options"
        )

    reply = ask_checker(ctx, PROMPT_ID, values, step, ClaimsReply, flags=flags, check=check)
    if reply is None:
        gaps = [f"{o} has no claim {SIDE[r]} it" for o, r in lacking(plan.claims, option_ids)]
        why = "; ".join(gaps) or "the plan has both sides, but no second company looked at it"
        asked = " and ".join(j.model_id for j in step.checkers)
        raise StageError(f"S1 claims: {why}. No usable reply from {asked}")
    done = with_additions(plan, reply, option_ids, sub_ids, frame)
    added = done.claims[len(plan.claims) :]
    flags.append(f"claims_checked:{len(added)}")
    flags += [f"claim_added:{c.claim_id}" for c in added]
    return done
