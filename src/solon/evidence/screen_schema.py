"""The screen's reply model, closed per topic.

An open ``dict[str, Stance]`` schema (``additionalProperties`` only) lets a vendor's structured
output emit ``{}`` (haiku did, on every call of a live run) or garble an option id. For a topic
the ``option_stances`` of every score is instead an object whose properties are exactly the
topic's option ids: all required, each the ``Stance`` enum, nothing else allowed. A missing or
extra key then fails validation and goes down the repair path.

Option ids need not be valid identifiers, so each field gets a safe name and the option id as its
alias; the schema (and the JSON a model must send) use the alias.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from typing import Any, Literal, Self, cast

from pydantic import (
    ConfigDict,
    Field,
    ModelWrapValidatorHandler,
    PrivateAttr,
    create_model,
    model_validator,
)

from solon.core.contracts.s01_evidence import ClaimFinding, Stance
from solon.core.ids import PackId
from solon.llm.judging import Reply

LABEL_COERCION: dict[str, ClaimFinding] = {"supports": "confirms", "opposes": "contradicts"}
"""Option-stance words a model writes into a claim finding (v8: mistral, 3 batches lost)."""


class ClaimTag(Reply):
    """The finding of the paper on one claim (sparse: claims it does not measure are left out).

    Before validation an option-stance label in ``finding`` is coerced (``LABEL_COERCION``) and
    the tag remembers it (``coerced``); the JSON schema is unchanged."""

    claim: PackId
    finding: ClaimFinding
    _coerced: bool = PrivateAttr(default=False)

    @model_validator(mode="wrap")
    @classmethod
    def _coerce_label(cls, data: Any, handler: ModelWrapValidatorHandler[Self]) -> Self:
        label = data.get("finding") if isinstance(data, dict) else None
        to = LABEL_COERCION.get(label.strip().lower()) if isinstance(label, str) else None
        if to is None:
            return handler(data)
        tag = handler({**cast("dict[str, Any]", data), "finding": to})
        tag._coerced = True
        return tag

    @property
    def coerced(self) -> bool:
        return self._coerced


class ScreenScore(Reply):
    ref: str
    relevance: float = Field(ge=0, le=1)
    sub_question_ids: tuple[str, ...] = ()
    option_stances: dict[str, Stance] = Field(default_factory=dict)
    claims: tuple[ClaimTag, ...] = ()
    option_ids: tuple[str, ...] = ()
    """Legacy (prompt v1) tags without a direction; read as ``supports`` when no stance is given."""


class ScreenReply(Reply):
    scores: tuple[ScreenScore, ...]


@lru_cache(maxsize=64)
def _model_for(option_ids: tuple[str, ...], claim_ids: tuple[str, ...] = ()) -> type[ScreenReply]:
    stance_fields: dict[str, Any] = {
        f"opt_{n}": (Stance, Field(alias=option_id)) for n, option_id in enumerate(option_ids)
    }
    stances = create_model(
        "OptionStances",
        __config__=ConfigDict(extra="forbid", frozen=True),
        **stance_fields,
    )
    extra: dict[str, Any] = {}
    if claim_ids:
        claim_enum: Any = Literal[claim_ids]  # type: ignore[valid-type]
        tag = create_model(
            "ClaimTag",
            __base__=ClaimTag,
            claim=(claim_enum, Field(description="One of the listed claim ids.")),
        )
        extra["claims"] = (tuple[tag, ...], Field(default=()))  # type: ignore[valid-type]
    score = create_model(
        "ScreenScore",
        __base__=ScreenScore,
        option_stances=(stances, Field(description="One direction for every option id.")),
        **extra,
    )
    scores: Any = tuple[score, ...]
    reply = create_model("ScreenReply", __base__=ScreenReply, scores=(scores, ...))
    return cast("type[ScreenReply]", reply)


def screen_reply_model(
    option_ids: Sequence[str], claim_ids: Sequence[str] = ()
) -> type[ScreenReply]:
    """The ``ScreenReply`` whose ``option_stances`` (and claim tags) are closed (cached)."""
    return _model_for(tuple(option_ids), tuple(claim_ids))


def claim_map(score: ScreenScore) -> dict[str, ClaimFinding]:
    """The claim tags of a parsed score as ``claim id -> finding`` (the first tag per claim)."""
    found: dict[str, ClaimFinding] = {}
    for tag in score.claims:
        found.setdefault(str(tag.claim), tag.finding)
    return found


MAX_CLAIM_TAGS = 3


def capped_claims(
    score: ScreenScore, claim_ids: Sequence[str], cap: int = MAX_CLAIM_TAGS
) -> tuple[dict[str, ClaimFinding], int]:
    """the first ``cap`` known claim tags of ``score`` in reply order (the first tag per
    claim), and how many known claims past the cap were cut (flag ``<pass>_tags_capped:<n>``)."""
    known = set(claim_ids)
    found: dict[str, ClaimFinding] = {k: v for k, v in claim_map(score).items() if k in known}
    kept: dict[str, ClaimFinding] = dict(list(found.items())[:cap])
    return kept, len(found) - len(kept)


def coerced_count(reply: ScreenReply) -> int:
    """How many claim findings of ``reply`` were coerced from an option-stance label."""
    return sum(1 for s in reply.scores for t in s.claims if t.coerced)


def stance_map(score: ScreenScore) -> dict[str, Stance]:
    """``option_stances`` of a parsed score as a plain ``option id -> Stance`` dict."""
    stances: Any = score.option_stances
    if isinstance(stances, dict):
        return dict(stances)
    return dict(stances.model_dump(by_alias=True))
