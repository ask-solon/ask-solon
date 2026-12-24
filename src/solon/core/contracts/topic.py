"""Topic intake and the vocabulary every text-stage contract shares.

Nothing in this module is stage output; ``TopicIntake`` is ``topic.json``."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated

from pydantic import Field, StringConstraints, field_validator

from solon.core.contracts.common import Frozen
from solon.core.ids import is_topic_id

OptionId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,23}$")]
"""Stable id of one answer option of the framed question, e.g. ``cap`` or ``no_cap``."""

SubQuestionId = Annotated[str, StringConstraints(pattern=r"^q[0-9]{1,2}$")]
"""Stable id of one sub-question, e.g. ``q1``."""

Iso3 = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]
"""ISO 3166-1 alpha-3 country code (the EU27 list uses these too)."""

Sha256Hex = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


class TopicSource(StrEnum):
    MANUAL = "manual"
    PILOT = "pilot"
    FIDER = "fider"


class Criterion(StrEnum):
    """The five value criteria of ``config/weights_v1.toml``."""

    WELLBEING = "wellbeing"
    FAIRNESS = "fairness"
    RIGHTS = "rights"
    SUSTAINABILITY = "sustainability"
    EVIDENCE_REVERSIBILITY = "evidence_reversibility"


class Grade(StrEnum):
    """GRADE certainty of the evidence; the key set of ``[quality]`` in ``weights_v1.toml``."""

    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    VERY_LOW = "very_low"


class CharacterId(StrEnum):

    DEBATER_1 = "debater_1"
    DEBATER_2 = "debater_2"
    DEBATER_3 = "debater_3"
    DEBATER_4 = "debater_4"


class Speaker(StrEnum):

    SOLON = "solon"
    DEBATER_1 = "debater_1"
    DEBATER_2 = "debater_2"
    DEBATER_3 = "debater_3"
    DEBATER_4 = "debater_4"


Stance = Annotated[int, Field(ge=-2, le=2)]
"""Extractor stance or criterion score: -2 (strongly against) .. +2 (strongly for)."""


class TopicIntake(Frozen):
    """``topic.json``: the raw request before S0 frames it."""

    topic_id: str
    raw_text: str = Field(min_length=1)
    source: TopicSource = TopicSource.MANUAL
    source_ref: str | None = None
    intake_date: date

    @field_validator("topic_id")
    @classmethod
    def _topic_id_shape(cls, value: str) -> str:
        if not is_topic_id(value):
            raise ValueError(f"not a topic id: {value!r}")
        return value


SCHEMAS = (TopicIntake,)
