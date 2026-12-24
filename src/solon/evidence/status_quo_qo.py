"""D26b: the claim each option's q_o grade reads.

q_o is a certainty measure, so every option is read on the same outcome, the main outcome o01
(the primary outcome: the first outcome of S0's first sub-question).

- A reform reads its benefit claim on o01 (/). With none, its first benefit claim.
- The status quo reads its claims on o01 (its mirrors of the reforms' o01 claims): the highest
  certainty across reforms wins, then the lower claim id. Its role does not matter.
- No claim on o01: its highest-certainty claim of any outcome, flagged ``q_o_sq_fallback``.
- The flag ``q_o_sq:<claim id>`` always names the claim; with none, no flag."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from solon.evidence.claim_budget import grade_claims
from solon.evidence.pack import GRADE_SCORE


class _Outcome(Protocol):
    @property
    def outcome_id(self) -> str: ...
    @property
    def sub_question_id(self) -> str | None: ...


class _Claim(Protocol):
    @property
    def claim_id(self) -> str: ...
    @property
    def option_id(self) -> str: ...
    @property
    def role(self) -> str: ...
    @property
    def outcome_id(self) -> str: ...
    @property
    def certainty(self) -> object | None: ...


def _placed(outcomes: Sequence[_Outcome], sub_order: Sequence[str]) -> list[tuple[int, int, str]]:
    """(sub-question rank, outcome position, outcome id) of each outcome that has a sub-question."""
    rank = {q: n for n, q in enumerate(sub_order)}
    return sorted(
        (rank[o.sub_question_id], n, o.outcome_id)
        for n, o in enumerate(outcomes)
        if o.sub_question_id in rank
    )


def primary_outcome(outcomes: Sequence[_Outcome], sub_order: Sequence[str]) -> str:
    """The main outcome o01: the first outcome of S0's first sub-question, else the first listed."""
    placed = _placed(outcomes, sub_order)
    if placed:
        return placed[0][2]
    return outcomes[0].outcome_id if outcomes else ""


def _best[C: _Claim](claims: Sequence[C]) -> C:
    def score(c: C) -> int:
        return GRADE_SCORE[c.certainty] if c.certainty is not None else 0  # type: ignore[index]

    return min(claims, key=lambda c: (-score(c), c.claim_id))


def status_quo_claim[C: _Claim](
    claims: Sequence[C],
    outcomes: Sequence[_Outcome],
    sub_order: Sequence[str],
    status_quo: str,
) -> tuple[C | None, bool]:
    """The status quo claim its q_o reads, and whether it is a fallback (not on o01)."""
    primary = primary_outcome(outcomes, sub_order)
    own = [c for c in claims if c.option_id == status_quo]
    on_primary = [c for c in own if c.outcome_id == primary]
    if on_primary:
        return _best(on_primary), False
    return (_best(own), True) if own else (None, True)


def reform_claims[C: _Claim](
    claims: Sequence[C], primary: str, status_quo: str | None
) -> tuple[C, ...]:
    """Each reform's o01 benefit claim (the first one), else its first benefit claim ()."""
    reforms = [c for c in claims if c.option_id != status_quo]
    first: dict[str, C] = {}
    for c in reforms:
        if c.role == "benefit" and c.outcome_id == primary:
            first.setdefault(c.option_id, c)
    legacy = {c.option_id: c for c in grade_claims(reforms)}
    order = list(dict.fromkeys(c.option_id for c in reforms))
    return tuple(first.get(o) or legacy[o] for o in order if o in first or o in legacy)


def q_o_claims[C: _Claim](
    claims: Sequence[C],
    outcomes: Sequence[_Outcome],
    sub_order: Sequence[str],
    status_quo: str | None,
) -> tuple[tuple[C, ...], tuple[str, ...]]:
    """The claim each option's q_o reads, and the flags ``q_o_sq:<id>`` / ``q_o_sq_fallback``."""
    reforms = reform_claims(claims, primary_outcome(outcomes, sub_order), status_quo)
    if status_quo is None:
        return reforms, ()
    pick, fallback = status_quo_claim(claims, outcomes, sub_order, status_quo)
    if pick is None:
        return reforms, ()
    flags = (f"q_o_sq:{pick.claim_id}", *(("q_o_sq_fallback",) if fallback else ()))
    return (*reforms, pick), flags
