"""S0 framing: the neutral question, its options and the cast. Or a decline."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import Field, model_validator

from solon.core.contracts.common import Bloc, Envelope, Frozen, StageStatus
from solon.core.contracts.topic import CharacterId, Iso3, OptionId, SubQuestionId

STAGE_KEY = "s00_framing"


class DeclineReason(StrEnum):
    PARTY = "party"
    CANDIDATE = "candidate"
    POLITICIAN = "politician"


class Tension(StrEnum):
    """The axis the topic splits on. It selects the anchor pair (``[tension.*]`` in cast.toml)."""

    FAIRNESS_COST = "fairness_cost"
    NEW_PROVEN = "new_proven"
    BOTH = "both"


class Decline(Frozen):
    reason: DeclineReason
    detail: str = ""
    lexicon_hits: tuple[str, ...] = ()


class Option(Frozen):
    option_id: OptionId
    label: str = Field(min_length=1)
    description: str = ""


class SubQuestion(Frozen):
    sub_question_id: SubQuestionId
    text: str = Field(min_length=1)


class Draft(Frozen):
    """One bloc's draft of the neutral question. The lowest ``bias_p`` below 0.5 wins."""

    bloc: Bloc
    model_id: str
    question: str
    bias_p: float = Field(ge=0, le=1)


class JudgeVote(Frozen):
    """A neutrality judge from a bloc other than the winning draft's."""

    judge_model_id: str
    judge_bloc: Bloc
    neutral: bool
    bias_p: float | None = Field(default=None, ge=0, le=1)
    # The model's own flag, kept for audit; ``neutral`` is derived from ``bias_p`` (see judge_vote).
    model_neutral: bool | None = None


class ClassifierVote(Frozen):
    """A cross-bloc classifier on 'is this about a party, candidate or politician?'."""

    model_id: str
    bloc: Bloc
    political: bool


class CastAssignment(Frozen):
    """The LLM writes both."""

    characters: tuple[CharacterId, ...] = Field(min_length=2, max_length=4)
    side_assignment: dict[CharacterId, OptionId]
    reason: str = ""


type ThirdFault = Literal["not_real", "not_heard", "part_of_a_side"]
"""Which of the three conditions for a third option it does not meet (``questions/options.py``)."""


class OptionDoubt(Frozen):
    """The checker's objection to the wording of one option."""

    option_id: OptionId
    problem: Literal["unclear", "one_sided"]
    instead: str = Field(min_length=1)
    """The label the checker would write: a doubt without better words is not one."""
    reason: str = ""


class OptionsLook(Frozen):
    """One version of the options, with the writer's case and what the second company said of it."""

    question: str
    writer_model_id: str
    options: tuple[Option, ...]
    third_option_case: str = ""
    """The writer's: which option is the third, who has it, and why it meets the conditions."""
    checker_model_id: str
    third_fails: tuple[ThirdFault, ...] = ()
    doubts: tuple[OptionDoubt, ...] = ()
    checker_reason: str = ""


class OptionsCheck(Frozen):
    """What two companies said of the options: every version of every redraft, in order. With status
    ``ok`` the last is the one used."""

    looks: tuple[OptionsLook, ...] = Field(min_length=1)
    added_sub_questions: tuple[SubQuestionId, ...] = ()


class S0Framing(Envelope):
    """``stages/s00_framing/output.json``.

    Status ``declined`` carries only ``decline``. ``needs_human`` (after 2
    redrafts) keeps the drafts and votes but may lack the winner.

    ``core_options`` are the two options the anchor pair argues; ``framing_a`` and ``framing_b``
    mirror them. ``option_count_reason`` says why the frame stopped at 2 options and is required
    then."""

    stage: str = STAGE_KEY
    decline: Decline | None = None
    question_neutral: str | None = None
    framing_a: str | None = None
    framing_b: str | None = None
    options: tuple[Option, ...] = ()
    option_count_reason: str = ""
    core_options: tuple[OptionId, ...] = ()
    sub_questions: tuple[SubQuestion, ...] = ()
    tension: Tension | None = None
    cast: CastAssignment | None = None
    involved_states: tuple[Iso3, ...] = ()
    banned_entities: tuple[str, ...] = ()
    drafts: tuple[Draft, ...] = ()
    winner_bloc: Bloc | None = None
    judge_votes: tuple[JudgeVote, ...] = ()
    classifier_votes: tuple[ClassifierVote, ...] = ()
    mirror_length_ratio: float | None = Field(default=None, gt=0)
    options_check: OptionsCheck | None = Field(default=None, exclude_if=lambda v: v is None)
    """Absent in runs from before 2026-12-24, when one model alone wrote the options."""
    redrafts: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.stage != STAGE_KEY:
            raise ValueError(f"stage must be {STAGE_KEY!r}")
        if self.status == StageStatus.DECLINED:
            if self.decline is None:
                raise ValueError("status declined needs a decline reason")
            return self
        if self.decline is not None:
            raise ValueError("decline is only allowed with status declined")
        ids = [o.option_id for o in self.options]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate option_id")
        sub_ids = [q.sub_question_id for q in self.sub_questions]
        if len(set(sub_ids)) != len(sub_ids):
            raise ValueError("duplicate sub_question_id")
        if self.status == StageStatus.NEEDS_HUMAN:
            return self
        if self.status in (StageStatus.OK, StageStatus.FLAGGED):
            self._require_framed(ids)
        return self

    def _require_framed(self, ids: list[str]) -> None:
        if not (self.question_neutral and self.framing_a and self.framing_b):
            raise ValueError("question_neutral, framing_a and framing_b are required")
        if not 2 <= len(ids) <= 4:
            raise ValueError("options must hold 2-4 entries")
        if len(ids) == 2 and not self.option_count_reason.strip():
            raise ValueError("option_count_reason is required when the frame has 2 options")
        if self.cast is None or self.tension is None or self.winner_bloc is None:
            raise ValueError("cast, tension and winner_bloc are required")
        unknown = set(self.cast.side_assignment.values()) - set(ids)
        if unknown:
            raise ValueError(f"side_assignment names unknown options: {sorted(unknown)}")
        if set(self.cast.side_assignment) != set(self.cast.characters):
            raise ValueError("side_assignment must cover exactly the cast characters")
        if sorted(self.cast.side_assignment.values()) != sorted(ids):
            raise ValueError("the cast needs exactly one debater per option")
        if len(set(self.core_options)) != 2 or not set(self.core_options) <= set(ids):
            raise ValueError("core_options must name 2 distinct options of the frame")


SCHEMAS = (S0Framing,)
