"""the matcher's words from the plan, not from topic lists. No model calls.

- ``MEASURE_FILLER`` stems ("related", "level", "rate", "prevalence") never count towards a term
  and are never enough to match it. - The plan's ``search_terms`` are alternative terms; its ``unit_hint`` adds one synonym of the head
  when the unit names a quantity beside its generic units ("million tonnes CO2": CO2 ~ emissions)."""

from __future__ import annotations

import re

from solon.evidence.stemming import WORD, stem, word_stems

MEASURE_FILLER = frozenset(
    stem(w)
    for w in [
        "related",
        "level",
        "levels",
        "rate",
        "rates",
        "average",
        "mean",
        "median",
        "prevalence",
        "incidence",
        "total",
        "number",
        "amount",
        "per",
        "capita",
        "index",
        "ratio",
        "percent",
        "percentage",
        "effect",
        "effects",
        "impact",
        "impacts",
        "change",
        "changes",
        "outcome",
        "outcomes",
        "measure",
    ]
)
"""Words that frame a measure (a rate, a level) rather than say what is measured. A share stays:
in "income share" or "cost share" it is what is measured."""

HEAD_SKIP = MEASURE_FILLER | {stem("share"), stem("proportion")}
"""Never the head noun ("coal share of electricity" is about coal)."""

UNIT_FILLER = frozenset(
    stem(w)
    for w in [
        "percent",
        "percentage",
        "pp",
        "point",
        "points",
        "index",
        "count",
        "number",
        "usd",
        "eur",
        "gbp",
        "dollar",
        "dollars",
        "euro",
        "euros",
        "pound",
        "pounds",
        "currency",
        "year",
        "years",
        "month",
        "months",
        "week",
        "weeks",
        "day",
        "days",
        "hour",
        "hours",
        "per",
        "capita",
        "share",
        "ratio",
        "million",
        "millions",
        "billion",
        "billions",
        "thousand",
        "thousands",
        "hundred",
        "tonne",
        "tonnes",
        "ton",
        "tons",
        "kg",
        "kilogram",
        "kilograms",
        "g",
        "gram",
        "grams",
        "litre",
        "litres",
        "liter",
        "liters",
        "ml",
        "cl",
        "metre",
        "metres",
        "meter",
        "meters",
        "cubic",
        "square",
        "km",
        "microgram",
        "micrograms",
        "kwh",
        "mwh",
        "gwh",
        "twh",
        "mw",
        "gw",
        "full",
        "time",
    ]
) | frozenset(str(n) for n in (0, 1, 10, 100, 1000, 100000, 1000000))
"""Generic units, currencies, time spans and magnitudes."""


_PHRASE_END = re.compile(r"\s(?:of|in|for|among|from|by|per|under|with)\s", re.IGNORECASE)


def head_of(label: str) -> str | None:
    for text in (_PHRASE_END.split(f" {label} ")[0], label):
        words = [w for w in word_stems(text) if w not in HEAD_SKIP]
        if words:
            return words[-1]
    return None


def unit_synonym(unit_hint: str | None) -> str | None:
    """The one quantity word a unit names beside generic units ("CO2" in "million tonnes CO2",
    "units" in "units"); the denominator after "of" ("percent of income") is not one."""
    if not unit_hint:
        return None
    quantity = unit_hint.lower().split(" of ")[0]
    words = {stem(w) for w in WORD.findall(quantity)} - UNIT_FILLER
    words = {w for w in words if not w.isdigit()}
    return next(iter(words)) if len(words) == 1 else None
