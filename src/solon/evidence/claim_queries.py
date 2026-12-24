"""Claim-track paper queries: retrieval follows the claims, in both directions ().

Both taxes' harm sat on cross-border buying, regressivity and obesity were never searched on the
claim track, and no_tax ended with 0 supporting items. Here each option also gets a query on the
sub-question outcomes the plan listed (used by a claim or not), whatever the claim wording: the
benefit side on the primary outcome's sub-question, the harm side on the others (the reverse for
the status quo, whose support is the reforms' harm). Nothing here calls a model."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from solon.evidence.claim_budget import picked as budget_picked
from solon.evidence.outcomes import Claim, Outcome
from solon.evidence.queries import CLAIM, PlannedQuery

SEARCH_OUTCOMES = 4
"""Outcomes searched per option on the claim track, one per sub-question first."""
ANCHOR_MIN_WORDS = 2


def anchor_of(queries: Sequence[str]) -> str:
    """The leading words an option's claim queries share: the policy they name (the s1_outcomes
    prompt asks for the anchor first). Empty when they share fewer than two words."""
    split = [q.lower().split() for q in queries if q.strip()]
    if len(split) < 2:
        return ""
    common: list[str] = []
    for words in zip(*split, strict=False):
        if len(set(words)) != 1:
            break
        common.append(words[0])
    return " ".join(common) if len(common) >= ANCHOR_MIN_WORDS else ""


def picked(
    search: Sequence[tuple[str, str]], limit: int = SEARCH_OUTCOMES
) -> list[tuple[str, str]]:
    """At most ``limit`` (sub-question, outcome) pairs: one per sub-question in priority order,
    then the next of each (the claim budget picks its due outcomes the same way)."""
    return budget_picked(search, limit)


def claim_queries(
    claims: Sequence[Claim],
    outcomes: Sequence[Outcome],
    search: Sequence[tuple[str, str]],
    labels: Mapping[str, str],
    status_quo: str | None,
    default_sub: str,
) -> list[PlannedQuery]:
    """One query per claim (as before), then per option one query on each picked sub-question
    outcome its claims do not already cover, ``"<anchor> <outcome>"``."""
    sub_of = {o.outcome_id: o.sub_question_id for o in outcomes}
    name_of = {o.outcome_id: o.name.lower() for o in outcomes}
    primary_sub = outcomes[0].sub_question_id if outcomes else None
    plan = [
        PlannedQuery(
            sub_of.get(c.outcome_id) or default_sub,
            c.query,
            CLAIM,
            c.option_id,
            "for" if c.role == "benefit" else "against",
        )
        for c in claims
    ]
    pairs = picked(search or [(o.sub_question_id, o.name) for o in outcomes if o.sub_question_id])
    for option in dict.fromkeys(c.option_id for c in claims):
        own = [c for c in claims if c.option_id == option]
        anchor = anchor_of([c.query for c in own]) or labels.get(option, option).lower()
        covered = {name_of.get(c.outcome_id, "") for c in own}
        for sub, name in pairs:
            if name.lower() in covered:
                continue
            benefit_side = (sub == primary_sub) != (option == status_quo)
            direction = "for" if benefit_side else "against"
            plan.append(PlannedQuery(sub, f"{anchor} {name}", CLAIM, option, direction))
    return plan
