"""D14c, D36c and (): with s1_grade v4 fields, the graders' readings decide which items key
a claim. No model calls, and no topic lists: nothing here reads ``gates.toml``.

- D14c: an item measures a claim's outcome when its ``measures`` entry says so. After routing
  a tag can sit on a claim the graders never saw (the mirror's reform twin); the twin shares the
  mirror's outcome, so an entry on another claim with the same outcome stands in (false wins).
- D36c: per reform option, ``evaluates`` ``direct`` keys at the item's grade (the intervention
  half of the graders' indirectness is dropped: the option's own policy is no indirect lever);
  ``variant`` keys one R4 level down (D36b); ``exposure``, ``behaviour`` and ``none`` never key a
  reform claim. Status quo claims read every item, as in .
- a design with another option's parameter is a ``variant`` for that option, so the
  parameter parser is not used for an item the graders judged.

An item without an entry for the option or claim falls back to the lexical reading."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from solon.core.contracts.s01_evidence import Evaluates, EvidenceItem, Indirectness
from solon.evidence.grade_fields import EXCLUDED
from solon.evidence.reform_eval import Reading

if TYPE_CHECKING:
    from solon.evidence.bodies import BodyRules

LEXICAL_CLASS: Mapping[Evaluates, Reading] = {
    "direct": "direct",
    "variant": "variant",
    "exposure": "exposure",
    "behaviour": "exposure",
    "none": "exposure",
}
"""A v4 class in the lexical reading's terms, for the ``d36_disagree`` check."""
_LEVER_DROPPED: Mapping[Indirectness, Indirectness] = {"intervention": "none", "both": "population"}


@dataclass(frozen=True)
class OptionReadings:
    """Per reform option: which items never key its claims, which key one level down, and which
    the graders read as the option's own policy."""

    excluded: frozenset[str] = frozenset()
    variant: frozenset[str] = frozenset()
    direct: frozenset[str] = frozenset()
    """v4 ``direct`` items (``as_direct`` drops the lever half of their indirectness)."""
    judged: frozenset[str] = frozenset()
    """Items with a v4 entry for the option (the parameter parser skips them)."""


def option_readings(
    option_id: str,
    items: Sequence[EvidenceItem],
    lexical: Mapping[str, Reading],
    *,
    near: bool = False,
) -> OptionReadings:
    """With ``near`` a study without a policy (``exposure``, ``behaviour``) keys one level down, as
    a variant does; only a study of another policy (``none``) is out."""
    excluded: set[str] = set()
    variant: set[str] = set()
    direct: set[str] = set()
    for item in items:
        e = item.evidence_id
        v4 = item.evaluates.get(option_id)
        if v4 is None:
            reading = lexical.get(e, "direct")
            excluded |= {e} if reading == "exposure" else set()
            variant |= {e} if reading == "variant" else set()
        elif v4 in EXCLUDED and not (near and v4 != "none"):
            excluded.add(e)
        elif v4 != "direct":
            variant.add(e)
        else:
            direct.add(e)
    judged = frozenset(i.evidence_id for i in items if option_id in i.evaluates)
    return OptionReadings(frozenset(excluded), frozenset(variant), frozenset(direct), judged)


def as_direct(items: Sequence[EvidenceItem], direct: frozenset[str]) -> tuple[EvidenceItem, ...]:
    """Items for one reform claim: a v4 ``direct`` item loses the intervention half of its
    indirectness (a population indirectness stays). Copies only the items that change."""

    def view(i: EvidenceItem) -> EvidenceItem:
        dropped = _LEVER_DROPPED.get(i.indirectness) if i.indirectness is not None else None
        if i.evidence_id not in direct or dropped is None:
            return i
        return i.model_copy(update={"indirectness": dropped})

    return tuple(view(i) for i in items)


def measured_of(item: EvidenceItem, claim_id: str, outcome_of: Mapping[str, str]) -> bool | None:
    """D14c: the item's ``measures`` entry on the claim, else the entries on claims with the same
    outcome (all must be true), else None (the lexical check decides)."""
    if claim_id in item.measures:
        return item.measures[claim_id]
    outcome = outcome_of.get(claim_id)
    same = [v for k, v in item.measures.items() if outcome and outcome_of.get(k) == outcome]
    return all(same) if same else None


def measured_map(
    claim_ids: Sequence[str], items: Sequence[EvidenceItem], outcome_of: Mapping[str, str]
) -> dict[str, dict[str, bool]]:
    """Claim id -> item id -> the v4 answer, for every item that has one."""
    out: dict[str, dict[str, bool]] = {}
    for k in claim_ids:
        found = {i.evidence_id: measured_of(i, k, outcome_of) for i in items if i.measures}
        out[k] = {e: v for e, v in found.items() if v is not None}
    return out


def d36_split(
    items: Sequence[EvidenceItem],
    lexical: Mapping[str, Reading],
    claim_options: Mapping[str, str],
) -> int:
    """(item, reform option) pairs, for options whose claims the item is tagged on, where the v4
    class and the lexical reading differ (``d36_disagree:<n>``; never changes a key)."""
    n = 0
    for item in items:
        options = {claim_options[k] for k in item.claim_findings if k in claim_options}
        for o in options & set(item.evaluates):
            n += LEXICAL_CLASS[item.evaluates[o]] != lexical.get(item.evidence_id, "direct")
    return n


def lexical_rules(rules: BodyRules) -> BodyRules:
    """The rules for the disagreement check: no topic lists (synonyms, population words,
    intervention nouns), so a v4 run never reads them."""
    return replace(rules, synonyms=(), population=(), policy_nouns=())
