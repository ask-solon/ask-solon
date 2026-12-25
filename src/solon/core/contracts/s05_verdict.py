"""S5 verdict: an answer when the panel's picks earn one, else a split. Deterministic."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import Field, model_validator

from solon.core.contracts.common import Bloc, Envelope, Frozen
from solon.core.contracts.s03_panel import Framing
from solon.core.contracts.topic import Criterion, Grade, OptionId

STAGE_KEY = "s05_verdict"


RuleTest = Literal["majority", "both_wordings", "criteria"]


class VerdictType(StrEnum):
    """``verdict``: Solon gives an answer. ``values_question``: the AIs are split."""

    VERDICT = "verdict"
    VALUES_QUESTION = "values_question"


class VerdictRule(Frozen):
    """The version of the verdict rule that was applied (``gates.toml [s5_verdict.rule]``, or
    ``[s5_verdict.seat_rule]`` for a panel with seats)."""

    name: str = Field(min_length=1)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="The day it came into force.")


class PickTally(Frozen):
    """How many answers picked each option. ``usable`` leaves out only answers that failed."""

    options: dict[OptionId, int]
    cannot_choose: int = Field(ge=0)
    failed: int = Field(ge=0)
    usable: int = Field(ge=0)

    @model_validator(mode="after")
    def _adds_up(self) -> Self:
        if sum(self.options.values()) + self.cannot_choose != self.usable:
            raise ValueError("usable is not the sum of the picks and the cannot_choose answers")
        return self


class Conditions(Frozen):
    """The three tests of the verdict rule (``solon.panel.aggregate.rule``). All true means
    ``verdict``, else ``values_question`` with the failed tests listed. ``both_wordings`` covers
    every wording the rule asks about: two, or three for a panel with seats."""

    majority: bool
    both_wordings: bool
    criteria: bool

    def all_met(self) -> bool:
        return not self.failed()

    def failed(self) -> tuple[RuleTest, ...]:
        """The tests that failed, in the order of the rule."""
        tests: tuple[tuple[RuleTest, bool], ...] = (
            ("majority", self.majority),
            ("both_wordings", self.both_wordings),
            ("criteria", self.criteria),
        )
        return tuple(name for name, passed in tests if not passed)


class TippingPoint(Frozen):
    """Found by bisection: at ``flip_weight`` for ``criterion`` the lead passes to ``flips_to``."""

    criterion: Criterion
    base_weight: float = Field(ge=0, le=1)
    flip_weight: float = Field(ge=0, le=1)
    flips_to: OptionId


class Tradeoff(Frozen):
    """Per criterion: which of leader and runner-up scores higher, and by how much."""

    criterion: Criterion
    favours: OptionId
    delta: float = Field(ge=0)


class RightsFlag(Frozen):
    """At least ``rights_flag_min_blocs`` of the 4 blocs say ``option_id`` breaches a right."""

    option_id: OptionId
    blocs: tuple[Bloc, ...] = Field(min_length=1)
    rights: tuple[str, ...] = Field(min_length=1)


class S5Verdict(Envelope):
    """``stages/s05_verdict/output.json``.

    ``verdict_type`` follows from ``conditions``, the three tests of ``rule``. ``tally`` counts the
    picks of all answers, ``tally_by_wording`` those per wording, and ``most_picked`` is the option
    with the most picks (several on a tie, none when nobody picked). With a verdict it is the one
    ``option_id``; with a split the two may differ.

    ``option_id`` is the option leading on V and ``runner_up`` the option second on V. ``margin``
    is the gap between the two. ``V[o]`` is the sum over criteria of weight x criterion score x
    q_o. ``per_bloc_rank[b]`` is the rank (1 = best) of ``option_id`` on bloc b's own V (that
    bloc's criterion scores, the same grades and weights). ``lobo_min_gap`` and ``framing_min_gap``
    are the smallest leader-over-best-rival V gaps under leave-one-bloc-out and
    leave-one-framing-out (``None`` without a leave-one-out pool). ``margin``, ``robustness`` and
    these gaps are reported numbers: none of them decides the verdict.
    ``criterion_leaders[c]`` is the option with the top pooled S4 score on criterion c (``None`` on
    a tie). ``best_grade`` is the highest GRADE certainty of any option; ``very_low`` means the
    evidence is weak whatever the result, ``None`` that no option has a grade.
    """

    stage: str = STAGE_KEY
    rule: VerdictRule
    verdict_type: VerdictType
    tally: PickTally
    tally_by_wording: dict[Framing, PickTally]
    most_picked: tuple[OptionId, ...]
    option_id: OptionId
    runner_up: OptionId
    V: dict[OptionId, float]
    margin: float = Field(ge=0)
    robustness: float = Field(ge=0, le=1)
    per_bloc_rank: dict[Bloc, int]
    conditions: Conditions
    lobo_min_gap: float
    lobo_gaps: dict[Bloc, float] = Field(default_factory=dict)
    """The gap with each bloc left out in turn (a conflicted bloc has weight 0 and is absent)."""
    framing_min_gap: float | None = None
    best_grade: Grade | None = Grade.VERY_LOW
    criterion_leaders: dict[Criterion, OptionId | None] = Field(default_factory=dict)
    tipping_points: tuple[TippingPoint, ...] = ()
    tradeoffs: tuple[Tradeoff, ...] = ()
    weights_version: str
    weights: dict[Criterion, float] = Field(default_factory=dict)
    quality: dict[OptionId, float] = Field(default_factory=dict)
    """q_o per option: what its evidence grade multiplies its weighted score by (the mean of
    the others for an option without a grade)."""
    rng_seed: int
    rights_flags: tuple[RightsFlag, ...] = ()
    lomo_min_gap: float | None = None
    """Smallest leader-over-best-rival V gap with any one model left out (``None``: no pool)."""
    lomo_flips: tuple[str, ...] = ()
    """What was dropped when the leader lost the lead (flag ``model_outlier_sensitive``)."""

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.stage != STAGE_KEY:
            raise ValueError(f"stage must be {STAGE_KEY!r}")
        if self.option_id not in self.V:
            raise ValueError("option_id is not among the scored options")
        if self.runner_up not in self.V or self.runner_up == self.option_id:
            raise ValueError("runner_up must be a scored option other than option_id")
        expected = VerdictType.VERDICT if self.conditions.all_met() else VerdictType.VALUES_QUESTION
        if self.verdict_type != expected:
            raise ValueError(f"verdict_type must be {expected} given the conditions")
        if expected is VerdictType.VERDICT and self.most_picked != (self.option_id,):
            raise ValueError("a verdict is the most picked option, and it leads the criteria")
        return self


SCHEMAS = (S5Verdict,)
