"""The per-run inputs of the key filters that ``bodies.with_bodies`` hands to ``body_of``: D36b
readings, parameter mismatches per claim and unit hints per outcome. No model calls; every
word comes from the topic's S0 text and plan. With s1_grade v4 fields () the graders' readings
replace the lexical ones per item and option (``grader_keys``); the per-claim maps hold the result."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from solon.core.contracts.s01_evidence import EvidenceItem, OptionClaim, StatOutcome
from solon.evidence.grader_keys import d36_split, measured_map, option_readings
from solon.evidence.key_filters import option_param_map, param_out, telling
from solon.evidence.reform_eval import Lever, lever_of, readings


@dataclass(frozen=True)
class KeyInputs:
    lever: Lever = field(default_factory=Lever)
    mechanism: frozenset[str] = frozenset()
    """exposure and behaviour items (never key a reform claim)."""
    variant: frozenset[str] = frozenset()
    """D36b: close variants of the lever (key a reform claim one R4 level down)."""
    params_out: Mapping[str, frozenset[str]] = field(default_factory=dict)
    """claim id -> items whose stated parameter is another option's."""
    units: Mapping[str, str | None] = field(default_factory=dict)
    """outcome id -> the plan's unit hint."""
    mechanism_by: Mapping[str, frozenset[str]] = field(default_factory=dict)
    """/D36c: reform claim id -> items that never key it (lexical exposure, or v4 exposure,
    behaviour or none for the claim's option)."""
    variant_by: Mapping[str, frozenset[str]] = field(default_factory=dict)
    close_by: Mapping[str, frozenset[str]] = field(default_factory=dict)
    """Claim id -> items that measured its outcome for others or elsewhere (``fits``)."""
    """D36b/D36c: reform claim id -> items that key it one R4 level down."""
    direct_by: Mapping[str, frozenset[str]] = field(default_factory=dict)
    """D36c: reform claim id -> items the graders read as the option's own policy."""
    measured: Mapping[str, Mapping[str, bool]] = field(default_factory=dict)
    """D14c: claim id -> item id -> the graders' ``measures`` (items without v4 fields absent)."""
    d36_split: int = 0
    """tagged (item, option) pairs whose v4 class differs from the lexical reading."""


def split_label(option_label: str) -> tuple[str, str]:
    """``"<option_id> <label>"`` (the S1 stage's form) -> (option id, label)."""
    option_id, _, label = option_label.partition(" ")
    return option_id, label


def key_inputs(
    claims: Sequence[OptionClaim],
    items: Sequence[EvidenceItem],
    status_quo: str | None,
    outcomes: Sequence[StatOutcome],
    topic: str,
    option_labels: Sequence[str],
    option_texts: Mapping[str, str],
    *,
    near: bool = False,
) -> KeyInputs:
    """``option_labels``: ``"<id> <label>"`` of the kept options; ``option_texts``: id -> the S0
    description (may be empty); ``near``: see ``option_readings``."""
    reform = {
        o: (label, option_texts.get(o, ""))
        for o, label in map(split_label, option_labels)
        if o != status_quo
    }
    lever = lever_of(topic, list(reform.values()), [o.name for o in outcomes])
    read = readings(items, lever)
    params = option_param_map(reform)
    mask = telling(params)
    per_option = {o: option_readings(o, items, read, near=near) for o in reform}
    out = {
        c.claim_id: param_out(items, params.get(c.option_id), mask) - per_option[c.option_id].judged
        for c in claims
        if c.option_id in params
    }
    of = {c.claim_id: per_option[c.option_id] for c in claims if c.option_id in per_option}
    return KeyInputs(
        lever=lever,
        mechanism=frozenset(e for e, r in read.items() if r == "exposure"),
        variant=frozenset(e for e, r in read.items() if r == "variant"),
        params_out=out,
        units={o.outcome_id: o.unit_hint for o in outcomes},
        mechanism_by={k: r.excluded for k, r in of.items()},
        variant_by={k: r.variant for k, r in of.items()},
        direct_by={k: r.direct for k, r in of.items()},
        close_by={
            c.claim_id: frozenset(i.evidence_id for i in items if i.fits.get(c.claim_id) == "close")
            for c in claims
        },
        measured=measured_map(
            [c.claim_id for c in claims], items, {c.claim_id: c.outcome_id for c in claims}
        ),
        d36_split=d36_split(
            items, read, {c.claim_id: c.option_id for c in claims if c.option_id in reform}
        ),
    )
