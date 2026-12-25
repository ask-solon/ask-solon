"""The ``s1_grade`` reply models and their per-call JSON schema (D43b).

``evaluates`` and ``measures`` are arrays of fixed-property objects in the schema the model is
sent, with every property required and no other property allowed. D43h (): the schema is the
same bytes on every call, ``option_id`` and ``claim_id`` are plain strings. v5 built the ids as
per-call enums and anthropic, which compiles each new schema, took 145-196 s and rejected 12 of 17
as too complex. v4 (2026-11-16 trial): both fields were free-form maps, and haiku's constrained
decoding could only produce ``{}`` for them. The parse stays lenient: a v5/v6/v7 array, a v4 map
and a v3 reply with neither field all validate (``grade_fields.coerce_*``). An unknown class drops
only that entry, so it counts as missing instead of failing the batch; an unknown or duplicate id
is dropped and counted (``drop_unknown_ids``, flag ``grade_unknown_id:<model>:<n>``)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Annotated, Any, cast, get_args

from pydantic import ConfigDict, Field, WithJsonSchema, field_validator, model_validator
from pydantic.json_schema import SkipJsonSchema

from solon.core.contracts.s01_evidence import DesignSource, Evaluates, Indirectness
from solon.core.contracts.topic import Grade
from solon.evidence.grade_effect import EffectText
from solon.evidence.grade_fields import (
    EVALUATES_ORDER,
    REASON_WORDS,
    Measure,
    coerce_evaluates,
    coerce_measures,
)
from solon.llm.judging import Reply

DEFAULT_DESIGN = "unknown"
CLASS_WORDS: tuple[Evaluates, ...] = tuple(reversed(EVALUATES_ORDER))
"""The only valid ``class`` words (D43e), as the prompt lists them."""


def _array(item: dict[str, Any], description: str) -> dict[str, Any]:
    item = {"type": "object", **item, "required": list(item["properties"])}
    return {
        "type": "array",
        "description": description,
        "items": item | {"additionalProperties": False},
    }


def evaluates_schema() -> dict[str, Any]:
    """D43b: ``[{option_id, class}]``, one per reform option; empty for a statistic."""
    props = {
        "option_id": {"type": "string"},
        "class": {"type": "string", "enum": list(CLASS_WORDS)},
    }
    return _array({"properties": props}, "One entry per reform option; [] for a statistic.")


def measures_schema() -> dict[str, Any]:
    """D43b: ``[{claim_id, measured, reason}]``, one per claim on the source's tags line."""
    props = {
        "claim_id": {"type": "string"},
        "measured": {"type": "boolean"},
        "reason": {"type": "string", "description": f"At most {REASON_WORDS} words."},
    }
    return _array({"properties": props}, "One entry per claim on the tags line; [] for none.")


def _fields_extra(schema: dict[str, Any]) -> None:
    """the entry schema is closed and every property is required (in the schema only: the
    parse still takes a reply without them). Anthropic compiles each schema into a grammar, and
    optional or nullable properties are what made v5-v7's too complex: every field is plain."""
    props = schema.setdefault("properties", {})
    props["evaluates"] = evaluates_schema()
    props["measures"] = measures_schema()
    schema["properties"] = {
        k: {x: y for x, y in v.items() if x != "default"} for k, v in props.items()
    }
    schema["required"] = list(props)
    schema["additionalProperties"] = False


NEEDED = "The outcome on the claim's line, only that."
CLAIM_NEEDED = "What the claim says happens, in its own words."


def fits_schema(needed: str = NEEDED) -> dict[str, Any]:
    """``argument_studies``: what was measured comes first, then the comparison, then the result."""
    props = {
        "claim_id": {"type": "string"},
        "what": {"type": "string", "description": "What it counted, on whom, where. 25 words."},
        "needed": {"type": "string", "description": needed},
        "same_thing": {"type": "string", "enum": ["yes", "no"]},
        "same_conditions": {"type": "string", "enum": ["yes", "no"]},
        "finding": {"type": "string", "enum": ["for", "against", "mixed", "none"]},
    }
    return _array({"properties": props}, "One entry per claim on the tags line; [] for none.")


def _fits_extra(schema: dict[str, Any]) -> None:
    _fields_extra(schema)
    schema["properties"]["measures"] = fits_schema()


def _claim_words_extra(schema: dict[str, Any]) -> None:
    _fields_extra(schema)
    fits = fits_schema(CLAIM_NEEDED)
    props = fits["items"]["properties"]
    first = ("claim_id", "needed")
    fits["items"]["properties"] = {
        k: props[k] for k in (*first, *(p for p in props if p not in first))
    }
    fits["items"]["required"] = list(fits["items"]["properties"])
    schema["properties"]["measures"] = fits


def _closed(schema: dict[str, Any]) -> None:
    schema["additionalProperties"] = False


def _empty_below(value: object, floor: int) -> object:
    if isinstance(value, str) and not value.strip():
        return None
    return (
        None if isinstance(value, int) and not isinstance(value, bool) and value < floor else value
    )


def _plain(kind: str, note: str) -> Any:
    return WithJsonSchema({"type": kind, "description": note})


EMPTY_TEXT = "Empty string when the text gives none."
INDIRECTNESS_WORDS = (*get_args(Indirectness), "unknown")
COI_WORDS = ("yes", "no", "unknown")


class GradeEntry(Reply):
    model_config = ConfigDict(frozen=True, json_schema_extra=_fields_extra)

    ref: str
    grade: Grade
    design: str = DEFAULT_DESIGN
    design_quote: Annotated[str | None, _plain("string", EMPTY_TEXT)] = None
    design_source: SkipJsonSchema[DesignSource | None] = None
    """Set by ``check_design``, never asked of a model."""
    sms: Annotated[int | None, _plain("integer", "1 to 5; 0 when no design applies.")] = Field(
        default=None, ge=1, le=5
    )
    effect: EffectText = None
    ci: Annotated[
        tuple[float, float] | None,
        WithJsonSchema(
            {"type": "array", "items": {"type": "number"}, "description": "[low, high] or []."}
        ),
    ] = None
    n: Annotated[int | None, _plain("integer", "Sample size; -1 when not stated.")] = Field(
        default=None, ge=0
    )
    jurisdiction: Annotated[str | None, _plain("string", EMPTY_TEXT)] = None
    funder_coi: Annotated[str | None, _plain("string", EMPTY_TEXT)] = None
    indirectness: Annotated[
        Indirectness | None, WithJsonSchema({"type": "string", "enum": list(INDIRECTNESS_WORDS)})
    ] = None
    coi: Annotated[bool | None, WithJsonSchema({"type": "string", "enum": list(COI_WORDS)})] = None
    finding_summary: str = ""
    evaluates: Annotated[dict[str, Evaluates], WithJsonSchema(evaluates_schema())] = Field(
        default_factory=dict
    )
    """what the source studies per reform option (v5 array, v4 map); absent in a v3 reply."""
    measures: Annotated[dict[str, Measure], WithJsonSchema(measures_schema())] = Field(
        default_factory=dict
    )
    """per tagged claim, does the source measure its outcome; absent in a v3 reply."""
    ids_dropped: SkipJsonSchema[int] = Field(default=0, exclude=True)
    """D43h: repeated ids the parse dropped (not part of the reply schema)."""

    @model_validator(mode="before")
    @classmethod
    def _count_repeats(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        raw = cast("dict[str, object]", data)
        n = duplicate_ids(raw.get("evaluates"), "option_id") + duplicate_ids(
            raw.get("measures"), "claim_id"
        )
        return {**raw, "ids_dropped": n} if n else raw

    @field_validator("evaluates", mode="before")
    @classmethod
    def _known_classes(cls, value: object) -> object:
        return coerce_evaluates(value)

    @field_validator("measures", mode="before")
    @classmethod
    def _boolean_measures(cls, value: object) -> object:
        return coerce_measures(value)

    @field_validator("design_quote", "jurisdiction", "funder_coi", mode="before")
    @classmethod
    def _blank_is_none(cls, value: object) -> object:
        """the schema's empty value for a text or number field is ``""``."""
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("sms", mode="before")
    @classmethod
    def _zero_sms_is_none(cls, value: object) -> object:
        """``sms`` 0 is the schema's empty value (a real one is 1-5)."""
        return _empty_below(value, 1)

    @field_validator("n", mode="before")
    @classmethod
    def _negative_n_is_none(cls, value: object) -> object:
        """``n`` -1 is the schema's empty value (a real sample size is >= 0)."""
        return _empty_below(value, 0)

    @field_validator("indirectness", mode="before")
    @classmethod
    def _unknown_indirectness_is_none(cls, value: object) -> object:
        return None if value in ("unknown", "") else value

    @field_validator("coi", mode="before")
    @classmethod
    def _coi_word(cls, value: object) -> object:
        """``yes``/``no``/``unknown`` (the schema) and true/false/null (v3-v7) read the same."""
        if isinstance(value, str):
            return {"yes": True, "true": True, "no": False, "false": False}.get(value.lower())
        return value

    @field_validator("ci", mode="before")
    @classmethod
    def _all_null_ci_is_none(cls, value: object) -> object:
        """A model's ``[null, null]`` means no interval; so does a half-empty pair (unusable)."""
        if isinstance(value, (list, tuple)) and (not value or any(v is None for v in value)):
            return None
        return value


class GradeReply(Reply):
    model_config = ConfigDict(frozen=True, json_schema_extra=_closed)

    grades: tuple[GradeEntry, ...]


class FitEntry(GradeEntry):
    """A ``GradeEntry`` whose ``measures`` say what was measured before they judge it."""

    model_config = ConfigDict(frozen=True, json_schema_extra=_fits_extra)


class FitReply(Reply):
    model_config = ConfigDict(frozen=True, json_schema_extra=_closed)

    grades: tuple[FitEntry, ...]


class ClaimFitEntry(GradeEntry):
    """A ``FitEntry`` that compares with the claim's own words (``claim_words``)."""

    model_config = ConfigDict(frozen=True, json_schema_extra=_claim_words_extra)


class ClaimFitReply(Reply):
    model_config = ConfigDict(frozen=True, json_schema_extra=_closed)

    grades: tuple[ClaimFitEntry, ...]


def grade_reply_model(
    studies: bool = False, claim_words: bool = False
) -> type[GradeReply] | type[FitReply] | type[ClaimFitReply]:
    """The reply sent with every call (D43h): one static schema per set of switches."""
    if studies and claim_words:
        return ClaimFitReply
    return FitReply if studies else GradeReply


def duplicate_ids(raw: object, key: str) -> int:
    """How many entries of a raw v5+ array repeat an id (the parse keeps the first)."""
    if not isinstance(raw, (list, tuple)):
        return 0
    ids = [r.get(key) for r in cast("list[object]", raw) if isinstance(r, dict)]  # pyright: ignore[reportUnknownVariableType,reportUnknownMemberType]
    return len(ids) - len(set(map(str, ids)))


def drop_unknown_ids(
    entry: GradeEntry, options: Sequence[str], claims: Sequence[str]
) -> tuple[GradeEntry, int]:
    """D43h: ``entry`` limited to the asked option and claim ids, and how many ids were dropped
    (unknown here, plus the duplicates the parse already dropped)."""
    ev = {o: v for o, v in entry.evaluates.items() if o in options}
    me = {k: v for k, v in entry.measures.items() if k in claims}
    n = len(entry.evaluates) - len(ev) + len(entry.measures) - len(me) + entry.ids_dropped
    if not n:
        return entry, 0
    return entry.model_copy(update={"evaluates": ev, "measures": me, "ids_dropped": 0}), n
