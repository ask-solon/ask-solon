"""Where to fetch statistics when S0 names no involved states: the places the pack is about.

The kept papers' jurisdictions (graded ISO3 codes or country names) and the cases' countries,
most frequent first. A country counts only with at least ``min_items`` kept items (one stray paper,
for example an off-topic Turkish study, must not set the geography). ``EUU`` joins only when an EU
member state is among them.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence

from solon.evidence.cases import normalize_country

EU = "EUU"
MAX_PACK_GEOGRAPHY = 5
MIN_PACK_ITEMS = 2
EU27 = frozenset(
    [
        "AUT",
        "BEL",
        "BGR",
        "HRV",
        "CYP",
        "CZE",
        "DNK",
        "EST",
        "FIN",
        "FRA",
        "DEU",
        "GRC",
        "HUN",
        "IRL",
        "ITA",
        "LVA",
        "LTU",
        "LUX",
        "MLT",
        "NLD",
        "POL",
        "PRT",
        "ROU",
        "SVK",
        "SVN",
        "ESP",
        "SWE",
    ]
)


def _iso3(value: str | None) -> str | None:
    if not value:
        return None
    code = normalize_country(value)
    if isinstance(code, str) and len(code) == 3 and code.isalpha() and code.isupper():
        return code
    return None


def geography_from_pack(
    jurisdictions: Iterable[str | None],
    case_countries: Iterable[str] = (),
    *,
    limit: int = MAX_PACK_GEOGRAPHY,
    min_items: int = MIN_PACK_ITEMS,
) -> list[str]:
    """Up to ``limit`` ISO3 codes with ``min_items``+ items, most frequent first (ties by first
    sight); empty when no country has enough, and the caller falls back to the default list."""
    codes = [c for c in map(_iso3, [*jurisdictions, *case_countries]) if c and c != EU]
    ranked = [code for code, n in Counter(codes).most_common() if n >= min_items]  # stable ties
    picked = ranked[:limit]
    if any(c in EU27 for c in picked):
        picked = [*picked[: max(limit - 1, 0)], EU]
    return picked


def jurisdictions_of(items: Sequence[object]) -> list[str | None]:
    """The ``jurisdiction`` of every graded or kept record that has the attribute."""
    return [getattr(i, "jurisdiction", None) for i in items]
