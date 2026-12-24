"""a statistics slice matches the outcome's population.

The total slice (both sexes, all incomes, every tenure) is preferred. A subgroup slice (one sex,
one income group, an age band outside the outcome's) is kept only if the outcome or option names
that subgroup. The outcome's population comes from a narrow parser: age words and numbers, sex,
income quintile or decile, and household composition (D35b: "one adult", "with dependent
children"). An unknown population checks nothing but the subgroups, so the total slice stays.
Age is checked numerically when the slice has an age band: "adolescent" is about 10-19, so a 65+
slice fails.

D35b: when the outcome names a group (low income, adolescents, women), that group's slice wins.
A slice that is "Total" on a dimension the outcome names is a proxy: it is dropped when a named
slice of the same indicator and country is kept, else it is kept once and labelled ``proxy``."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from solon.evidence.stats import StatSeries

_OPEN_END = 100
_AGE_WORDS: tuple[tuple[str, tuple[int, int]], ...] = (
    (r"\b(?:adolescen\w*|teen\w*)", (10, 19)),
    (r"\b(?:children|child|kids?|pupils?|minors?)\b", (0, 17)),
    (r"\b(?:youth|young people|young adults?)\b", (15, 24)),
    (r"\b(?:elderly|older (?:adults|people)|seniors?|pension\w*)\b", (65, _OPEN_END)),
    (r"\badults?\b", (18, _OPEN_END)),
)
_AGE_RANGE = (
    (r"\b(?:from\s+)?(\d{1,2})\s*(?:to|-|–)\s*(\d{1,2})\s*(?:years?|yrs?)?\b", "range"),
    (r"\b(\d{1,2})\s*(?:\+|years?\s+(?:or|and)\s+(?:over|older|more)|and over)", "open"),
    (r"\b(?:under|less than|below)\s+(\d{1,2})\b", "under"),
)
_SEX = re.compile(r"\b(?:sex|gender)?:?\s*(females?|males?|women|men|girls?|boys?)\b", re.I)
_BOTH = re.compile(r"\bboth sexes\b|\bsex:\s*total\b", re.I)
_INCOME = re.compile(
    r"\b(?:income|poverty|poor|wealth\w*|deprived|quintile|decile|at[- ]risk)\b", re.I
)
_LOW = re.compile(r"\b(?:low\w*|poor\w*|poverty|below|first|second|bottom|deprived)\b", re.I)
_HIGH = re.compile(r"\b(?:high\w*|top|above|fifth|fourth|upper|rich\w*|wealth\w*)\b", re.I)


@dataclass(frozen=True)
class Population:
    """What a text says about its population; ``None`` and empty are not stated."""

    age: tuple[int, int] | None = None
    sexes: frozenset[str] = frozenset()
    income: str | None = None  # "low" | "high" | "any": named, with its polarity
    household: str | None = None  # a household-composition subgroup, as worded
    totals: frozenset[str] = frozenset()  # kinds a slice is "Total" on: age, sex, income, household


def _band(text: str) -> tuple[int, int] | None:
    for pattern, kind in _AGE_RANGE:
        m = re.search(pattern, text, re.I)
        if not m:
            continue
        lo = int(m.group(1))
        if kind == "range" and int(m.group(2)) >= lo:
            return (lo, int(m.group(2)))
        if kind == "open":
            return (lo, _OPEN_END)
        if kind == "under":
            return (0, lo - 1)
    return None


def _sexes(text: str) -> frozenset[str]:
    found = {
        "female" if m.group(1).lower().startswith(("f", "w", "g")) else "male"
        for m in _SEX.finditer(text)
    }
    return frozenset(found)


def _income(text: str) -> str | None:
    if not _INCOME.search(text):
        return None
    low, high = bool(_LOW.search(text)), bool(_HIGH.search(text))
    return "any" if low == high else ("low" if low else "high")


def population_of(text: str) -> Population:
    """The age band, sexes and income group a text names (outcome, option or slice label)."""
    age = _band(text)
    if age is None:
        age = next((b for p, b in _AGE_WORDS if re.search(p, text, re.I)), None)
    household = _HOUSEHOLD.search(text)
    return Population(
        age=age,
        sexes=_sexes(text),
        income=_income(text),
        household=household.group(0).lower() if household else None,
    )


_HOUSEHOLD = re.compile(
    r"\b(?:single[- ]parents?|lone[- ]parents?|one adult|single adults?|single person|couples?|"
    r"famil(?:y|ies)|households? (?:with|without)|(?:with|without) (?:dependent )?children|"
    r"living alone|two adults|three or more adults)\b",
    re.I,
)
_HOUSEHOLD_DIM = re.compile(r"hh|house|famil|type|compos", re.I)
_INCOME_DIM = re.compile(r"inc|pov|quint|decil|wealth|depriv", re.I)
_TOTAL = re.compile(r"\b(?:total|all)\b", re.I)


def _slice_population(s: StatSeries) -> Population:
    """The slice's own population, from its dimension values (name, label) when it has them, else
    from its title (OWID puts "Sex: both sexes - Age group: 18+ years" in the title)."""
    if not s.dimensions:
        text = _BOTH.sub("", s.title)
        return Population(age=_band(text), sexes=_sexes(text), income=None)
    sexes: set[str] = set()
    age: tuple[int, int] | None = None
    income: str | None = None
    household: str | None = None
    totals: set[str] = set()
    for name, label in s.dimensions:
        kind = _dim_kind(name)
        if _TOTAL.search(label) or _BOTH.search(label):
            if kind:
                totals.add(kind)
            continue
        if kind == "sex":
            sexes |= _sexes(label)
        elif kind == "age":
            age = age or _band(label)
        elif kind == "income":
            low, high = bool(_LOW.search(label)), bool(_HIGH.search(label))
            income = income or ("any" if low == high else ("low" if low else "high"))
        elif kind == "household":
            household = household or label
    return Population(
        age=age,
        sexes=frozenset(sexes),
        income=income,
        household=household,
        totals=frozenset(totals),
    )


def _dim_kind(name: str) -> str | None:
    """The kind of population a dimension splits by: sex, age, income or household."""
    if re.search(r"sex|gender", name, re.I):
        return "sex"
    if re.search(r"age", name, re.I):
        return "age"
    if _INCOME_DIM.search(name):
        return "income"
    if _HOUSEHOLD_DIM.search(name):
        return "household"
    return None


def _age_fits(slice_band: tuple[int, int], outcome_band: tuple[int, int]) -> bool:
    """At least half of the slice's band lies inside the outcome's."""
    lo, hi = max(slice_band[0], outcome_band[0]), min(slice_band[1], outcome_band[1])
    width = slice_band[1] - slice_band[0] + 1
    return hi >= lo and (hi - lo + 1) / width >= 0.5


def population_mismatch(s: StatSeries, outcome_text: str, named_text: str = "") -> bool:
    """True when the slice is a subgroup the outcome (or option) does not name, or an age band
    outside the outcome's."""
    mine = _slice_population(s)
    out = population_of(outcome_text)
    extra = population_of(named_text)
    named = Population(
        age=out.age or extra.age,
        sexes=out.sexes | extra.sexes,
        income=out.income or extra.income,  # the outcome's polarity wins over the options'
    )
    named = Population(
        age=named.age,
        sexes=named.sexes,
        income=named.income,
        household=out.household or extra.household,
    )
    if mine.sexes and not mine.sexes <= named.sexes:
        return True
    if mine.household is not None and named.household is None:
        return True
    if mine.income is not None:
        if named.income is None:
            return True
        if "any" not in (named.income, mine.income) and named.income != mine.income:
            return True
    band = named.age
    return bool(mine.age and band and not _age_fits(mine.age, band))


def _named_kinds(outcome_text: str, named_text: str) -> frozenset[str]:
    """The population kinds (income, age, sex, household) the outcome or the options name."""
    out, extra = population_of(outcome_text), population_of(named_text)
    return frozenset(
        k
        for k, v in (
            ("income", out.income or extra.income),
            ("age", out.age or extra.age),
            ("sex", out.sexes or extra.sexes),
            ("household", out.household or extra.household),
        )
        if v
    )


def _is_named(s: StatSeries, kinds: frozenset[str]) -> bool:
    """The slice is a subgroup (not "Total") on a kind the outcome names."""
    mine = _slice_population(s)
    have = {
        "income": mine.income is not None,
        "age": mine.age is not None,
        "sex": bool(mine.sexes),
        "household": mine.household is not None,
    }
    return any(have[k] for k in kinds)


def _is_proxy(s: StatSeries, kinds: frozenset[str]) -> bool:
    return bool(kinds & _slice_population(s).totals) and not _is_named(s, kinds)


def drop_population_mismatch(
    series: Sequence[StatSeries], outcome_text: str, named_text: str = ""
) -> tuple[list[StatSeries], int]:
    """The slices that match the outcome's population, and how many were rejected.

    D35b: a slice that is "Total" on a group the outcome names is a proxy. Per indicator,
    country and measure it is dropped when a slice of the named group is kept, else the first one
    stays, labelled ``proxy``. A slice with no such dimension is neither."""
    kept = [s for s in series if not population_mismatch(s, outcome_text, named_text)]
    kinds = _named_kinds(outcome_text, named_text)
    groups: dict[tuple[str, str | None, tuple[tuple[str, str], ...]], list[StatSeries]] = {}
    for s in kept:
        measure = tuple((n, v) for n, v in s.dimensions if _dim_kind(n) is None)
        groups.setdefault((s.source_id, s.geography_code, measure), []).append(s)
    replaced: dict[int, StatSeries | None] = {}
    for group in groups.values():
        proxies = [s for s in group if _is_proxy(s, kinds)]
        if not proxies:
            continue
        has_named = any(_is_named(s, kinds) for s in group)
        for s in proxies:
            replaced[id(s)] = None
        if not has_named:
            first = proxies[0]
            missing = "/".join(sorted(kinds & _slice_population(first).totals))
            label = f"total population, no {missing} slice"
            replaced[id(first)] = first.model_copy(
                update={"dimensions": (*first.dimensions, ("proxy", label))}
            )
    final = [replaced.get(id(s), s) for s in kept]
    out = [s for s in final if s is not None]
    return out, len(series) - len(out)
