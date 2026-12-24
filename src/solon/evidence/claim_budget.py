"""claim budget: the checks ``anchor_problem`` adds to the ``s1_outcomes`` claim plan (v7, v8),
as relaxed by D19b (a requirement applies per option).

1. Each reform option gets one claim per S0 sub-question outcome that applies to it, up to
   ``claims_per_option`` (config, 4). The outcomes due are ``picked``: one per sub-question in the
   reply's priority order (the primary outcome's first), then the next of each. The status quo is
   covered by its mirrors (rule 2). 2. The status quo keeps one mirror per reform sub-question outcome, under the same cap, in the
   same priority order (a mirror shares its twin's body). 3. Two reform options never claim the same outcome set (equal sets; a subset is distinct). That claim may sit on an outcome of no sub-question (), and it is
   allowed on top of the cap. 4. (v8) A distinguishing claim never sits on an outcome another reform option also claims
   (``distinct_reuses_outcome``; a harm every claimant claims as a harm is shared, not
   distinguishing). Like every problem it stays soft after the one re-ask ().

Over-cap claims are never a problem: ``claim_trim.capped`` trims them before the check. Every
problem carries a short code (flag ``claims_anchor_soft:<codes>``, ). Nothing here calls a
model; every check reads the reply only."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, NamedTuple, Protocol

if TYPE_CHECKING:
    from solon.evidence.outcomes import ClaimsReply

CLAIMS_PER_OPTION = 4
"""Default cap (``claims_per_option`` in gates.toml)."""
OPPOSITE = {"benefit": "harm", "harm": "benefit"}
DIRECTION_RULE = (
    "Give each added claim the direction the option's definition and the published evidence most "
    "plausibly support: a harm is allowed, and an outcome to cover is never a slot to fill with "
    "an invented benefit (right: 'broad caps reduce rental supply', harm; wrong: 'broad caps "
    "raise rental supply by retaining tenants')"
)


class Problem(NamedTuple):
    """One claim-plan problem: a short code (the flag) and the message the re-ask shows."""

    code: str
    message: str


def picked[T](search: Sequence[tuple[str, T]], limit: int) -> list[tuple[str, T]]:
    """At most ``limit`` (sub-question, outcome) pairs: one per sub-question in priority order,
    then the next of each, so a later sub-question (who pays) is not crowded out."""
    rounds: dict[str, list[tuple[str, T]]] = {}
    for pair in dict.fromkeys(search):
        rounds.setdefault(pair[0], []).append(pair)
    out: list[tuple[str, T]] = []
    depth = 0
    while len(out) < limit and any(depth < len(v) for v in rounds.values()):
        out += [v[depth] for v in rounds.values() if depth < len(v)]
        depth += 1
    return out[:limit]


def due_outcomes(reply: ClaimsReply, cap: int, skip: frozenset[str] = frozenset()) -> list[str]:
    """The sub-question outcome keys (bar ``skip``) a reform option owes a claim on (rule 1)."""
    pairs = [
        (o.sub_question_id, o.key.strip())
        for o in reply.outcomes
        if o.sub_question_id and o.key.strip() not in skip
    ]
    return [k for _, k in picked(pairs, cap)]


def _owned(reply: ClaimsReply, option_ids: Sequence[str]) -> dict[str, list[str]]:
    return {o: [c.outcome for c in reply.claims if c.option_id == o] for o in option_ids}


def exclusive(reply: ClaimsReply, reforms: Sequence[str]) -> dict[str, list[str]]:
    """Reform option -> the outcomes it claims and no other reform option claims, in outcome
    priority order (its distinguishing claims; none with fewer than two reform options)."""
    owned = {o: set(v) for o, v in _owned(reply, reforms).items()}
    order = [o.key.strip() for o in reply.outcomes]
    return {
        r: [k for k in order if k in owned[r] and all(k not in owned[o] for o in reforms if o != r)]
        if len(reforms) > 1
        else []
        for r in reforms
    }


def due_for(reply: ClaimsReply, option: str, reforms: Sequence[str], cap: int) -> list[str]:
    """D19b: the due outcomes of reform ``option``, without the distinguishing outcomes of the
    other reform options (they do not apply to it)."""
    own = exclusive(reply, reforms)
    return due_outcomes(reply, cap, frozenset(k for r, v in own.items() if r != option for k in v))


def _fill(reply: ClaimsReply, reforms: Sequence[str], cap: int) -> dict[str, list[str]]:
    """Rule 1: reform option -> the due outcome keys it lacks, for each option that falls short."""
    sub_of = {o.key.strip(): o.sub_question_id for o in reply.outcomes}
    owned = _owned(reply, reforms)
    short: dict[str, list[str]] = {}
    for option in reforms:
        due = due_for(reply, option, reforms, cap)
        on_sub = {k for k in owned[option] if sub_of.get(k)}
        missing = [k for k in due if k not in on_sub]
        due_subs = {sub_of[k] for k in due}
        if missing and (len(on_sub) < len(due) or not due_subs <= {sub_of[k] for k in on_sub}):
            short[option] = missing
    return short


def mirror_targets(
    reply: ClaimsReply, reforms: Sequence[str], cap: int
) -> tuple[list[str], set[str]]:
    """Rule 2: the reform sub-question outcomes the status quo owes a mirror on (due ones first,
    at most ``cap``), and every reform sub-question outcome (a mirror on any of them counts)."""
    sub_of = {o.key.strip(): o.sub_question_id for o in reply.outcomes}
    claimed = {c.outcome for c in reply.claims if c.option_id in reforms and sub_of.get(c.outcome)}
    order = [*due_outcomes(reply, len(reply.outcomes)), *(o.key.strip() for o in reply.outcomes)]
    return [k for k in dict.fromkeys(order) if k in claimed][:cap], claimed


def _mirror_role(reply: ClaimsReply, key: str, reforms: Sequence[str]) -> str:
    role = next((c.role for c in reply.claims if c.option_id in reforms and c.outcome == key), "")
    return OPPOSITE.get(role, "harm")


def undistinguished(reply: ClaimsReply, reforms: Sequence[str]) -> list[tuple[str, str]]:
    """Rule 3 (D19b): the pairs of reform options that claim the same outcome set."""
    owned = {o: frozenset(v) for o, v in _owned(reply, reforms).items()}
    return [
        (a, b)
        for i, a in enumerate(reforms)
        for b in reforms[i + 1 :]
        if owned[a] and owned[a] == owned[b]
    ]


def reused_distinct(reply: ClaimsReply, reforms: Sequence[str]) -> list[tuple[str, str]]:
    """Rule 4 (v8): ``(option, outcome)`` for each distinguishing claim (a reform's claim on an
    outcome of no sub-question) whose outcome another reform option also claims, so it does not
    distinguish. A further harm every claimant claims as a harm (cross-border purchases) is a
    shared harm, not a distinguishing claim, and passes."""
    if len(reforms) < 2:
        return []
    sub_of = {o.key.strip(): o.sub_question_id for o in reply.outcomes}
    by_outcome: dict[str, list[tuple[str, str]]] = {}
    for c in reply.claims:
        if c.option_id in reforms and not sub_of.get(c.outcome):
            by_outcome.setdefault(c.outcome, []).append((c.option_id, c.role))
    return sorted(
        (opt, key)
        for key, claims in by_outcome.items()
        if len({o for o, _ in claims}) > 1 and any(r != "harm" for _, r in claims)
        for opt in dict.fromkeys(o for o, _ in claims)
    )


def budget_problem(
    reply: ClaimsReply, option_ids: Sequence[str], cap: int = CLAIMS_PER_OPTION
) -> list[Problem]:
    """Every problem of the (trimmed) reply (empty when none)."""
    sq = reply.status_quo if reply.status_quo in option_ids else None
    reforms = [o for o in option_ids if o != sq]
    names = {o.key.strip(): o.name.strip() for o in reply.outcomes}
    problems: list[Problem] = []
    short = _fill(reply, reforms, cap)
    if short:
        lack = "; ".join(
            f"{o} lacks {[f'{k} ({names.get(k, k)})' for k in v]}" for o, v in short.items()
        )
        problems.append(
            Problem(
                "missing_outcome",
                f"give every reform option one claim per sub-question outcome that applies to "
                f"it, up to {cap}, primary outcome first and then one outcome of each further "
                f"sub-question (an outcome only another reform option claims, its distinguishing "
                f"claim, does not apply): {lack}. {DIRECTION_RULE}",
            )
        )
    if sq is not None:
        targets, claimed = mirror_targets(reply, reforms, cap)
        mirrored = set(_owned(reply, [sq])[sq]) & claimed
        missing = [k for k in targets if k not in mirrored]
        if missing and len(mirrored) < len(targets):
            rows = [
                f"{sq}/{_mirror_role(reply, k, reforms)} on {k} ({names.get(k, k)})"
                for k in missing
            ]
            problems.append(
                Problem(
                    "missing_mirror",
                    "the status quo keeps one mirror claim per reform sub-question outcome, up "
                    f"to {cap} ({len(mirrored)} now): missing {rows}",
                )
            )
    same = undistinguished(reply, reforms)
    if same:
        pairs = [f"{a} = {b}" for a, b in same]
        problems.append(
            Problem(
                "undistinguished",
                f"reform options {pairs} claim the same outcomes. A sub-question that compares "
                "the reforms is answered by distinguishing claims: add a new outcome (a new key) "
                "for each such option, on the mechanism its own S0 definition names, and give "
                "it to that option only (it may belong to no sub-question). The outcome is an "
                "effect on the people or the world the policy targets, never take-up, "
                "compliance or enforcement of the policy itself",
            )
        )
    reused = reused_distinct(reply, reforms)
    if reused:
        rows = [f"{o} on {k} ({names.get(k, k)})" for o, k in reused]
        problems.append(
            Problem(
                "distinct_reuses_outcome",
                f"distinguishing claims {rows} sit on an outcome another reform option also "
                "claims. Give each reform its own new outcome (a new key): a measurable benefit "
                "or harm the option is meant to change, not a mechanism, and never take-up, "
                "compliance or enforcement of the policy itself",
            )
        )
    return problems


class _GradeClaim(Protocol):
    @property
    def option_id(self) -> str: ...
    @property
    def role(self) -> str: ...


def grade_claims[G: _GradeClaim](claims: Sequence[G]) -> tuple[G, ...]:
    """The claim each option's q_o grade reads: its first benefit claim in claim order (a
    reform's primary-outcome benefit; the status quo's first avoided harm). With an option
    has several benefits, and ``option_grades_from_bodies`` keeps the last one it sees. A
    distinguishing claim never moves q_o (); it reaches the panel through the pack's CLAIMS."""
    first: dict[str, G] = {}
    for c in claims:
        if c.role == "benefit":
            first.setdefault(c.option_id, c)
    return tuple(first.values())
