"""Building blocks every stage contract shares. Only edits this file.

All models are ``frozen=True, extra="forbid"``: a stage returns a new object instead of
mutating one, and an unknown field is an error rather than silent drift."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from solon.core.ids import is_topic_id

SCHEMA_VERSION = 1


class Frozen(BaseModel):
    """Base class: immutable, strict about unknown fields."""

    model_config = ConfigDict(frozen=True, extra="forbid")


class Bloc(StrEnum):
    """The four equal-weight model blocs (decision )."""

    US = "us"
    EU = "eu"
    CHINA = "china"
    ROW = "row"


class StageStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    OK = "ok"
    DECLINED = "declined"
    FLAGGED = "flagged"
    NEEDS_HUMAN = "needs_human"
    FAILED = "failed"
    SKIPPED = "skipped"
    DRY_RUN = "dry_run"


SETTLED_STATUSES: frozenset[StageStatus] = frozenset(
    {StageStatus.OK, StageStatus.DECLINED, StageStatus.FLAGGED, StageStatus.DRY_RUN}
)
"""A stage in one of these states is not re-run when its input is unchanged."""


class ArtifactRef(Frozen):
    """A binary or side file of a stage, addressed relative to the run directory."""

    path: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    bytes: int = Field(ge=0)
    media_type: str


class GateResult(Frozen):
    name: str
    passed: bool
    value: float | int | str | bool | None = None
    threshold: float | int | str | bool | None = None
    detail: str = ""


class Envelope(Frozen):
    """Base of every stage output. Hashes and timings live in the manifest, not here."""

    schema_version: int = SCHEMA_VERSION
    topic_id: str
    stage: str
    status: StageStatus = StageStatus.OK
    gates: tuple[GateResult, ...] = ()
    flags: tuple[str, ...] = ()
    cost_usd: float = Field(default=0.0, ge=0)

    @field_validator("topic_id")
    @classmethod
    def _topic_id_shape(cls, value: str) -> str:
        if not is_topic_id(value):
            raise ValueError(f"not a topic id: {value!r}")
        return value


class StageInput(Frozen):
    """What a stage consumed: enough to re-run it without the rest of the run."""

    stage: str
    upstream: dict[str, str] = Field(default_factory=dict)
    """Upstream stage key -> that stage's ``output_sha256`` at the time of the run."""
    config: dict[str, Any] = Field(default_factory=dict)
    """Snapshot of the config values the stage declared in ``config_keys``."""
    params: dict[str, Any] = Field(default_factory=dict)
    attempt: int = Field(default=1, ge=1)
