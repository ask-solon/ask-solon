"""S2 positions: one steelman per option, written by a rotating writer and ITT-judged."""

from __future__ import annotations

from typing import Annotated, Self

from pydantic import Field, StringConstraints, model_validator

from solon.core.contracts.common import Bloc, Envelope, Frozen
from solon.core.contracts.s01_evidence import EvidenceId
from solon.core.contracts.topic import OptionId

STAGE_KEY = "s02_positions"


class Position(Frozen):
    """The strongest honest case for one option, in the words its holders would use.

    ``itt_score`` is the ideological-Turing-test score (1-5) from a judge of another bloc.
    """

    option_id: OptionId
    core_claim: str
    values: tuple[str, ...] = Field(min_length=1)
    steelman_60w: str = Field(description="About 60 words; the gate, not this schema, bounds it.")
    evidence_ids: tuple[EvidenceId, ...] = ()
    writer_bloc: Bloc
    writer_model: str
    itt_score: Annotated[int, Field(ge=1, le=5)]
    itt_judge_model: str
    itt_judge_bloc: Bloc


class S2Positions(Envelope):
    """``stages/s02_positions/output.json``. Flag ``itt_failed`` after 2 failed rewrites."""

    stage: str = STAGE_KEY
    positions: tuple[Position, ...] = ()
    loaded_terms: tuple[Annotated[str, StringConstraints(min_length=1)], ...] = ()
    rewrites: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.stage != STAGE_KEY:
            raise ValueError(f"stage must be {STAGE_KEY!r}")
        ids = [p.option_id for p in self.positions]
        if len(set(ids)) != len(ids):
            raise ValueError("two positions for one option")
        for p in self.positions:
            if p.itt_judge_bloc == p.writer_bloc:
                raise ValueError(f"{p.option_id}: the ITT judge must come from another bloc")
        return self


SCHEMAS = (S2Positions,)
