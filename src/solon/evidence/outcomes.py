"""Outcomes first: what the options aim to change, and the provenance of a series that measures it.

The statistics search uses an outcome's
``search_terms`` instead of the sub-question wording. ``StatMeta`` travels with a fetched series
from the screen to the pack line and the contract."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Literal

from pydantic import field_validator

from solon.core.contracts.topic import Criterion
from solon.evidence.claim_budget import CLAIMS_PER_OPTION, OPPOSITE, Problem, budget_problem
from solon.evidence.claim_checks import failures, messages
from solon.evidence.claim_coverage import ClaimFrame, coverage_problem
from solon.evidence.claim_trim import capped
from solon.llm.judging import Reply

Direction = Literal["increase", "decrease", "either"]
MAX_OUTCOMES = 3
MAX_TERMS = 4


class OutcomeSpec(Reply):
    name: str
    unit_hint: str = ""
    direction: Direction = "either"
    option_ids: tuple[str, ...] = ()
    search_terms: tuple[str, ...] = ()

    @field_validator("direction", mode="before")
    @classmethod
    def _direction(cls, value: object) -> object:
        aliases = {"up": "increase", "down": "decrease", "higher": "increase", "lower": "decrease"}
        return aliases.get(str(value).strip().lower(), str(value).strip().lower() or "either")


class OutcomesReply(Reply):
    outcomes: tuple[OutcomeSpec, ...] = ()


def outcomes_problem(reply: OutcomesReply) -> str | None:
    if not any(o.name.strip() for o in reply.outcomes):
        return "name 1 to 3 measurable outcomes for the sub-question"
    return None


@dataclass(frozen=True)
class Outcome:
    outcome_id: str
    sub_question_id: str | None
    name: str
    unit_hint: str = ""
    direction: Direction = "either"
    option_ids: tuple[str, ...] = ()
    search_terms: tuple[str, ...] = ()

    @property
    def queries(self) -> tuple[str, ...]:
        """The name plus synonyms, de-duplicated, at most ``MAX_TERMS`` (the name always first)."""
        terms = dict.fromkeys(t.strip() for t in (self.name, *self.search_terms) if t.strip())
        return tuple(terms)[:MAX_TERMS]


def outcomes_of(
    sub_question_id: str,
    reply: OutcomesReply,
    option_ids: Sequence[str],
    *,
    start: int,
    seen: Sequence[str] = (),
) -> list[Outcome]:
    """The reply as outcomes numbered from ``start`` (``o01``...); at most ``MAX_OUTCOMES``.

    A name already in ``seen`` (an earlier sub-question) or in this reply is skipped.
    """
    known = set(option_ids)
    made: list[Outcome] = []
    taken = {n.strip().lower() for n in seen}
    for spec in reply.outcomes:
        if not spec.name.strip() or spec.name.strip().lower() in taken:
            continue
        taken.add(spec.name.strip().lower())
        made.append(
            Outcome(
                outcome_id=f"o{start + len(made):02d}",
                sub_question_id=sub_question_id,
                name=spec.name.strip(),
                unit_hint=spec.unit_hint.strip(),
                direction=spec.direction,
                option_ids=tuple(o for o in spec.option_ids if o in known),
                search_terms=tuple(t.strip() for t in spec.search_terms if t.strip()),
            )
        )
        if len(made) == MAX_OUTCOMES:
            break
    return made


# --- claims (s1_outcomes v7: one call per topic, anchor, budget) ------------------------

ROLES = ("benefit", "harm")
CLAIM_STATEMENT_MAX = 160
MAX_CLAIM_OUTCOMES = 8
"""4 sub-question outcomes plus a distinguishing outcome per reform option fit."""


class ClaimOutcomeSpec(Reply):
    key: str
    name: str
    unit_hint: str = ""
    search_terms: tuple[str, ...] = ()
    sub_question_id: str | None = None


class ClaimSpec(Reply):
    option_id: str
    role: Literal["benefit", "harm"]
    outcome: str
    statement: str
    query: str
    """Required (v6): v5 replies omitted it on the first try, 3/3 repairs."""
    criterion: Criterion | None = None
    effect: Literal["increase", "decrease"] | None = None
    """What the option does to the outcome against the status quo (v5; informational)."""

    @field_validator("effect", mode="before")
    @classmethod
    def _effect(cls, value: object) -> object:
        text = str(value or "").strip().lower()
        return text if text in ("increase", "decrease") else None

    @field_validator("criterion", mode="before")
    @classmethod
    def _criterion(cls, value: object) -> object:
        """An unknown criterion is informational noise: read it as none."""
        known = {c.value for c in Criterion}
        return value if value in known else None


class ClaimsReply(Reply):
    outcomes: tuple[ClaimOutcomeSpec, ...] = ()
    status_quo: str | None = None
    claims: tuple[ClaimSpec, ...] = ()


def truncated(reply: ClaimsReply) -> tuple[ClaimsReply, int]:
    """The reply with at most ``MAX_CLAIM_OUTCOMES`` outcomes, the first by the model's priority
    (list order), and how many were cut (flag ``outcomes_truncated:<n>``)."""
    cut = max(len(reply.outcomes) - MAX_CLAIM_OUTCOMES, 0)
    if not cut:
        return reply, 0
    return reply.model_copy(update={"outcomes": reply.outcomes[:MAX_CLAIM_OUTCOMES]}), cut


@dataclass(frozen=True)
class Claim:
    claim_id: str
    option_id: str
    role: Literal["benefit", "harm"]
    outcome_id: str
    statement: str
    query: str
    criterion: Criterion | None = None
    effect: Literal["increase", "decrease"] | None = None


def claims_problem(
    reply: ClaimsReply,
    option_ids: Sequence[str],
    sub_question_ids: Sequence[str] = (),
    frame: ClaimFrame | None = None,
    cap: int = CLAIMS_PER_OPTION,
) -> str | None:
    """A message for the model when option ids, outcome keys, the anchor or the budget do
    not close. Outcomes past ``MAX_CLAIM_OUTCOMES`` are cut and over-cap claims trimmed first
    (neither is a problem)."""
    hard, soft = checked(reply, option_ids, sub_question_ids, frame, cap)
    return hard or "; ".join(p.message for p in soft) or None


def checked(
    reply: ClaimsReply,
    option_ids: Sequence[str],
    sub_question_ids: Sequence[str] = (),
    frame: ClaimFrame | None = None,
    cap: int = CLAIMS_PER_OPTION,
) -> tuple[str | None, tuple[Problem, ...]]:
    """``(hard, soft)``: the problem that leaves the reply with no plan (bad ids or keys), else
    every //problem of the truncated, trimmed plan (such a plan is still kept)."""
    reply, _ = truncated(reply)
    hard = structure_problem(reply, option_ids, sub_question_ids)
    if hard is not None:
        return hard, ()
    plan, _ = capped(reply, option_ids, cap, frame)
    return None, tuple(anchor_problems(plan, option_ids, sub_question_ids, frame, cap))


def structure_problem(
    reply: ClaimsReply, option_ids: Sequence[str], sub_question_ids: Sequence[str] = ()
) -> str | None:
    """A problem no plan can be built past: outcome keys or names, sub-question, option or
    outcome ids, a missing option, a repeated claim, an empty statement or query."""
    keys = [o.key.strip() for o in reply.outcomes]
    if not keys or any(not k for k in keys) or len(set(keys)) != len(keys):
        return "name outcomes with distinct non-empty keys"
    if any(not o.name.strip() for o in reply.outcomes):
        return "every outcome needs a name"
    bad_sub = sorted(
        {o.sub_question_id for o in reply.outcomes if o.sub_question_id} - set(sub_question_ids)
    )
    if sub_question_ids and bad_sub:
        return f"sub_question_id must be one of {sorted(sub_question_ids)} or null; got {bad_sub}"
    known = set(option_ids)
    unknown = sorted({c.option_id for c in reply.claims} - known)
    if unknown:
        return f"claims name unknown option ids {unknown}; use {sorted(known)}"
    pairs = [(c.option_id, c.outcome) for c in reply.claims]
    missing = [o for o in option_ids if o not in {p[0] for p in pairs}]
    extra = sorted({f"{o} on {k}" for o, k in pairs if pairs.count((o, k)) > 1})
    if missing or extra:
        return (
            "give every option its claims, one per outcome "
            f"(missing: {missing or 'none'}; repeated: {extra or 'none'})"
        )
    unknown_outcome = sorted({c.outcome for c in reply.claims} - set(keys))
    if unknown_outcome:
        return f"claims name unknown outcome keys {unknown_outcome}; use {keys}"
    if any(not c.statement.strip() or not c.query.strip() for c in reply.claims):
        return "every claim needs a statement and a query"
    return None


def anchor_problem(
    reply: ClaimsReply,
    option_ids: Sequence[str],
    sub_question_ids: Sequence[str] = (),
    frame: ClaimFrame | None = None,
    cap: int = CLAIMS_PER_OPTION,
) -> str | None:
    """Every ``anchor_problems`` message in one string, so the one re-ask can fix them all."""
    problems = anchor_problems(reply, option_ids, sub_question_ids, frame, cap)
    return "; ".join(p.message for p in problems) or None


def anchor_problems(
    reply: ClaimsReply,
    option_ids: Sequence[str],
    sub_question_ids: Sequence[str] = (),
    frame: ClaimFrame | None = None,
    cap: int = CLAIMS_PER_OPTION,
) -> list[Problem]:
    """every reform option has a benefit on the primary outcome (the first, of a
    sub-question); the status quo has a harm on it and a benefit on a reform's harm outcome, and
    each status quo claim mirrors a reform claim on its outcome with the opposite role; no claim
    compares two options or sits on the policy's own take-up (,
    ``claim_checks``). coverage (``claim_coverage``) and the budget
    (``claim_budget``). Each problem has a code (flag ``claims_anchor_soft:<codes>``)."""
    primary = reply.outcomes[0]
    if sub_question_ids and not primary.sub_question_id:
        return [
            Problem("primary_off_sub", "the first (primary) outcome must belong to a sub-question")
        ]
    sq = reply.status_quo
    if sq is not None and sq not in option_ids:
        msg = f"status_quo must be one of {list(option_ids)} or null; got {sq!r}"
        return [Problem("status_quo", msg)]
    first = primary.key.strip()
    roles = {(c.option_id, c.outcome, c.role) for c in reply.claims}
    reform = [o for o in option_ids if o != sq]
    problems: list[Problem] = []
    off = [o for o in reform if (o, first, "benefit") not in roles]
    if off:
        problems.append(
            Problem(
                "primary_benefit",
                f"the benefit claims of {off} must be about the primary outcome {first}",
            )
        )
    if sq is not None:
        problems += _mirror_problems(reply, sq, reform, first)
    labels = frame.labels if frame is not None else None
    problems += [Problem(*m) for m in messages(failures(reply, option_ids, labels))]
    problems += coverage_problem(reply, option_ids, sub_question_ids, frame)
    problems += budget_problem(reply, option_ids, cap)
    return problems


def _mirror_problems(
    reply: ClaimsReply, sq: str, reform: Sequence[str], first: str
) -> list[Problem]:
    """/for the status quo: its harm forgoes the primary benefit, its benefit avoids a
    reform's harm, and every one of its claims has a reform twin with the opposite role."""
    roles = {(c.option_id, c.outcome, c.role) for c in reply.claims}
    problems: list[Problem] = []
    if (sq, first, "harm") not in roles:
        problems.append(
            Problem(
                "sq_primary_harm",
                f"the status quo's harm claim must be about the primary outcome {first}",
            )
        )
    harms = sorted({c.outcome for c in reply.claims if c.option_id in reform and c.role == "harm"})
    own = [c for c in reply.claims if c.option_id == sq]
    if harms and not any(c.role == "benefit" and c.outcome in harms for c in own):
        problems.append(
            Problem(
                "sq_benefit",
                f"the status quo's benefit must be about a reform's harm outcome {harms}",
            )
        )
    unmatched = sorted(
        f"{sq}/{c.role} on {c.outcome}"
        for c in own
        if not any((o, c.outcome, OPPOSITE[c.role]) in roles for o in reform)
    )
    if reform and unmatched:
        problems.append(
            Problem(
                "sq_unmatched",
                f"the status quo's claims {unmatched} mirror no reform claim: each status quo "
                "claim sits on an outcome a reform option claims, with the opposite role (its "
                "benefit avoids a reform's harm, its harm forgoes a reform's benefit)",
            )
        )
    return problems


def claims_of(reply: ClaimsReply, option_ids: Sequence[str]) -> tuple[list[Outcome], list[Claim]]:
    """Outcomes (``o01``.. in the model's priority order, so ``o01`` is the primary outcome) and
    claims (``k01``.. in option order, benefits first, each role in outcome priority order).

    Outcomes past ``MAX_CLAIM_OUTCOMES`` and outcomes no claim uses are dropped.
    ``Outcome.option_ids`` derives from the claims.
    """
    reply, _ = truncated(reply)
    by_key = {o.key.strip(): o for o in reply.outcomes}
    rank = {k: n for n, k in enumerate(by_key)}
    ordered = [
        c
        for option in option_ids
        for role in ROLES
        for c in sorted(reply.claims, key=lambda c: rank.get(c.outcome, len(rank)))
        if c.option_id == option and c.role == role
    ]
    used = {c.outcome for c in ordered}
    ids: dict[str, str] = {}
    for key in by_key:
        if key in used:
            ids[key] = f"o{len(ids) + 1:02d}"
    outcomes = [
        Outcome(
            outcome_id=oid,
            sub_question_id=by_key[key].sub_question_id or None,
            name=by_key[key].name.strip(),
            unit_hint=by_key[key].unit_hint.strip(),
            direction="either",
            option_ids=tuple(dict.fromkeys(c.option_id for c in ordered if c.outcome == key)),
            search_terms=tuple(t.strip() for t in by_key[key].search_terms if t.strip()),
        )
        for key, oid in ids.items()
    ]
    claims = [
        Claim(
            claim_id=f"k{n:02d}",
            option_id=c.option_id,
            role=c.role,
            outcome_id=ids[c.outcome],
            statement=c.statement.strip()[:CLAIM_STATEMENT_MAX],
            query=c.query.strip(),
            criterion=c.criterion,
            effect=c.effect,
        )
        for n, c in enumerate(ordered, start=1)
    ]
    return outcomes, claims


def renamed(claims: Sequence[Claim], old: Sequence[Claim]) -> tuple[str, ...]:
    """Claim ids whose option, role, outcome or statement differ from ``old`` (after a re-plan)."""
    before = {c.claim_id: replace(c, query="", criterion=None, effect=None) for c in old}
    return tuple(
        c.claim_id
        for c in claims
        if before.get(c.claim_id) != replace(c, query="", criterion=None, effect=None)
    )


@dataclass(frozen=True)
class StatMeta:
    """Provenance of one fetched series: the outcome it measures and how well it matches."""

    outcome_id: str
    outcome: str
    match: Literal["exact", "proxy"]
    score: float
    reason: str = ""
    population: str = ""
    """Who and where the series measures, as the final verdict read it."""
    screen_match: Literal["exact", "proxy", "unrelated"] | None = None
    """The helper's own verdict before the cross-vendor confirmation."""
    confirm_match: Literal["exact", "proxy", "unrelated"] | None = None
    confirm_score: float | None = None
    confirm_model: str = ""

    @property
    def label(self) -> str:
        return f"{self.outcome} ({self.match} match)"
