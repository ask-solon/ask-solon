"""the s1_grade fields. Per reform option, what an item ``evaluates``; per tagged claim,
whether it ``measures`` the claim's outcome. Reply coercion, the merge of the graders' readings
(D43c/D43d) and the prompt's claim list. No model calls.

v5 replies give both fields as arrays (``[{option_id, class}]``, ``[{claim_id, measured,
reason}]``); v4 replies gave maps (``{option: class}``, ``{claim: {measured, reason}}``); both
parse to the same maps. A v3 reply has neither field: both stay empty, and ``bodies`` falls back
to the lexical /code. A stray value (an unknown class such as ``intervention``, a
non-boolean) drops that one entry: it counts as missing (D43c), never as a reading."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Protocol, cast

from solon.core.contracts.s01_evidence import Evaluates
from solon.llm.judging import Reply

EVALUATES_ORDER: tuple[Evaluates, ...] = ("none", "behaviour", "exposure", "variant", "direct")
"""Most conservative first (exposure < variant < direct; none and behaviour key no reform)."""
EXCLUDED: frozenset[Evaluates] = frozenset({"none", "behaviour", "exposure"})
"""D36c: readings that never key a reform claim (they may key a status quo claim)."""
KEYED: frozenset[Evaluates] = frozenset({"direct", "variant"})
"""D43d: the readings on the keying side of the key line."""
REASON_WORDS = 15
_SPELLING = {"behavior": "behaviour", "indirect": "variant"}
_BOOL = {"true": True, "false": False, "yes": True, "no": False}


class Measure(Reply):
    measured: bool
    reason: str = ""


def _pairs(value: object, key: str) -> list[tuple[object, object]]:
    """``(id, body)`` pairs of a v4 map, or of a v5 array of objects keyed by ``key``."""
    if isinstance(value, Mapping):
        return list(cast("Mapping[object, object]", value).items())
    if not isinstance(value, (list, tuple)):
        return []
    rows = [cast("Mapping[str, object]", r) for r in value if isinstance(r, Mapping)]  # pyright: ignore[reportUnknownVariableType]
    return [(r.get(key), r) for r in rows]


def coerce_evaluates(value: object) -> dict[str, Evaluates]:
    """Option id -> class, with case folded; entries with an unknown class are dropped (the first
    entry per option wins)."""
    out: dict[str, Evaluates] = {}
    for key, raw in _pairs(value, "option_id"):
        if isinstance(raw, Mapping):
            raw = cast("Mapping[str, object]", raw).get("class")
        word = raw.strip().lower() if isinstance(raw, str) else ""
        word = _SPELLING.get(word, word)
        if isinstance(key, str) and word in EVALUATES_ORDER and key not in out:
            out[key] = cast("Evaluates", word)
    return out


def _flag(raw: object) -> bool | None:
    if isinstance(raw, bool):
        return raw
    return _BOOL.get(raw.strip().lower()) if isinstance(raw, str) else None


def coerce_measures(value: object) -> dict[str, dict[str, object]]:
    """Claim id -> ``{"measured", "reason"}``. A bare boolean (``{"k01": true}``) parses too; the
    reason is cut to ``REASON_WORDS`` words; an entry without a boolean is dropped."""
    out: dict[str, dict[str, object]] = {}
    for key, raw in _pairs(value, "claim_id"):
        raw = raw.model_dump() if isinstance(raw, Measure) else raw  # an already parsed entry
        body = cast("Mapping[str, object]", raw) if isinstance(raw, Mapping) else {}
        flag = _flag(body.get("measured")) if body else _flag(raw)
        if isinstance(key, str) and flag is not None and key not in out:
            reason = " ".join(str(body.get("reason") or "").split()[:REASON_WORDS])
            out[key] = {"measured": flag, "reason": reason}
    return out


# --- the merge (D43c, D43d) ---------------------------------------------------------------------


@dataclass(frozen=True)
class MergedFields:
    """The graders' readings per option and per claim. A split that needs a third grader holds
    its conservative reading here until ``break_ties`` settles it."""

    evaluates: dict[str, Evaluates]
    measures: dict[str, bool]
    disagree_evaluates: int = 0
    """Entries two graders both gave, with different values."""
    disagree_measures: int = 0
    split_evaluates: Mapping[str, tuple[Evaluates, ...]] = field(default_factory=dict)
    """D43d: option -> the two readings across the key line (direct/variant vs the rest)."""
    split_measures: Mapping[str, tuple[bool, ...]] = field(default_factory=dict)
    none_split: int = 0
    """D43g: options settled as ``variant`` from a none vs direct/variant split (no third call)."""


def _most_conservative(values: Sequence[Evaluates]) -> Evaluates:
    return min(values, key=EVALUATES_ORDER.index)


def middle_class(values: Sequence[Evaluates]) -> Evaluates:
    """The middle reading on none < behaviour < exposure < variant < direct (the lower middle
    of an even count). Of three readings: the majority when two agree, else the middle class."""
    ranked = sorted(values, key=EVALUATES_ORDER.index)
    return ranked[(len(ranked) - 1) // 2]


def is_none_split(given: Sequence[Evaluates]) -> bool:
    """D43g: exactly two readings, one ``none`` and the other ``direct`` or ``variant``."""
    return len(given) == 2 and "none" in given and any(v in KEYED for v in given)


def settle_class(given: Sequence[Evaluates]) -> tuple[Evaluates, bool]:
    """D43d for one option: ``(reading, needs a third grader)``. One reading stands as given
    (D43c: no step-down); three or more take the middle; of two that differ, direct vs variant
    gives variant and two no-key readings the more conservative, both without a call; D43g: none vs
    direct or variant gives variant, also without a call; any other pair across the key line needs
    a third grader (the conservative reading until then)."""
    if len(set(given)) == 1:
        return given[0], False
    if len(given) >= 3:
        return middle_class(given), False
    if is_none_split(given):
        return "variant", False
    return _most_conservative(given), len({v in KEYED for v in given}) > 1


def settle_flag(given: Sequence[bool]) -> tuple[bool, bool]:
    """D43d for one claim: agreement stands, a majority of three or more wins (a tie is
    ``false``), and true vs false from two graders needs a third (``false`` until then)."""
    if len(set(given)) == 1:
        return given[0], False
    if len(given) >= 3:
        return sum(given) * 2 > len(given), False
    return False, True


def merge_fields(
    evaluates: Sequence[Mapping[str, Evaluates]],
    measures: Sequence[Mapping[str, Measure]],
) -> MergedFields:
    """Per option and per claim, the readings of the graders that gave one (``settle_class``,
    ``settle_flag``). A grader that left an entry out is not a vote (D43c)."""
    ev: dict[str, Evaluates] = {}
    split_ev: dict[str, tuple[Evaluates, ...]] = {}
    ev_disagree = none_split = 0
    for option in dict.fromkeys(k for e in evaluates for k in e):
        given: tuple[Evaluates, ...] = tuple(e[option] for e in evaluates if option in e)
        ev_disagree += len(set(given)) > 1
        ev[option], third = settle_class(given)
        none_split += is_none_split(given)
        if third:
            split_ev[option] = given
    me: dict[str, bool] = {}
    split_me: dict[str, tuple[bool, ...]] = {}
    me_disagree = 0
    for claim in dict.fromkeys(k for m in measures for k in m):
        flags = tuple(m[claim].measured for m in measures if claim in m)
        me_disagree += len(set(flags)) > 1
        me[claim], third = settle_flag(flags)
        if third:
            split_me[claim] = flags
    return MergedFields(ev, me, ev_disagree, me_disagree, split_ev, split_me, none_split)


def break_ties(
    merged: MergedFields,
    evaluates: Mapping[str, Evaluates],
    measures: Mapping[str, Measure],
) -> tuple[MergedFields, int, int]:
    """Settle ``merged``'s splits with a third grader's readings: the majority, or on a three-way
    ``evaluates`` split the middle class. A split the third left out keeps its conservative
    reading. Returns the fields (no splits left) and the unsettled counts per field."""
    ev = dict(merged.evaluates)
    for option, given in merged.split_evaluates.items():
        if option in evaluates:
            ev[option] = middle_class((*given, evaluates[option]))
    me = dict(merged.measures)
    for claim, flags in merged.split_measures.items():
        if claim in measures:
            me[claim] = settle_flag((*flags, measures[claim].measured))[0]
    out = MergedFields(
        ev, me, merged.disagree_evaluates, merged.disagree_measures, none_split=merged.none_split
    )
    lost_ev = sum(o not in evaluates for o in merged.split_evaluates)
    return out, lost_ev, sum(k not in measures for k in merged.split_measures)


# --- the prompt ---------------------------------------------------------------------------------


class _Claim(Protocol):
    @property
    def claim_id(self) -> str: ...
    @property
    def option_id(self) -> str: ...
    @property
    def outcome_id(self) -> str: ...
    @property
    def statement(self) -> str: ...


class _Outcome(Protocol):
    @property
    def outcome_id(self) -> str: ...
    @property
    def name(self) -> str: ...
    @property
    def unit_hint(self) -> str | None: ...


@dataclass(frozen=True)
class ClaimCard:
    """What a grader needs to judge ``measures`` for one claim ()."""

    claim_id: str
    option_id: str
    outcome: str
    unit: str
    statement: str

    def line(self) -> str:
        unit = f" ({self.unit})" if self.unit else ""
        return f"- {self.claim_id}: {self.option_id} | {self.outcome}{unit} | {self.statement}"


def claim_cards(claims: Sequence[_Claim], outcomes: Sequence[_Outcome]) -> tuple[ClaimCard, ...]:
    by_id = {o.outcome_id: o for o in outcomes}
    cards = []
    for c in claims:
        o = by_id.get(c.outcome_id)
        name, unit = (o.name, o.unit_hint or "") if o is not None else (c.outcome_id, "")
        cards.append(ClaimCard(c.claim_id, c.option_id, name, unit, c.statement))
    return tuple(cards)


def claims_block(cards: Sequence[ClaimCard], tagged: Sequence[str]) -> str:
    """The claims a batch's sources are tagged on, once per call, in claim order."""
    wanted = set(tagged)
    return "\n".join(c.line() for c in cards if c.claim_id in wanted) or "(none)"


def tags_line(tags: Sequence[str]) -> str:
    """The line under a source that names the claims it is tagged on (empty: no line)."""
    return f"  tags: {', '.join(tags)}" if tags else ""
