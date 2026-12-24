"""Eurostat through the keyless dissemination API (catalogue TOC + JSON-stat 2.0 statistics).

* ``search`` ranks the ~10,000 tables and datasets of the catalogue (the TOC, one tab-separated
  file) by keyword overlap on their titles. The TOC is fetched once per instance and cached.
  ``source_id`` is the dataset code, e.g. ``prc_hpi_a`` (house price index, annual).
* ``series`` takes that code, optionally followed by ``/dim=VAL+VAL&dim2=VAL`` (JSON-stat
  dimension filters, for example ``prc_hpi_a/unit=RCH_A_AVG&purchase=TOTAL``). ``geography`` is
  a list of ISO3 codes; each one is mapped to its Eurostat ``geo`` code. The EU27 aggregate is
  always requested, after the countries (it is the whole default), under the code ``EUU``. ISO3
  codes Eurostat does
  not cover (the US, China...) are skipped without an error: a non-European place yields no
  series, and every series says "EU coverage only" in its description.
* One ``StatSeries`` per combination of the non-time, non-geo dimensions; ``unit`` is the label
  of the ``unit`` dimension and the other dimensions land in ``dimensions``.
* Reuse is allowed with attribution: ``CC BY 4.0 (Eurostat)``.
"""

from __future__ import annotations

import math
import re
from typing import Any

import httpx

from solon.core.http import request_with_retry
from solon.evidence.stats import (
    HttpStatSource,
    StatIndicator,
    StatPoint,
    StatSeries,
    in_years,
    query_words,
)

BASE_URL = "https://ec.europa.eu/eurostat/api/dissemination"
TOC_URL = f"{BASE_URL}/catalogue/toc/txt"
DATA_URL = f"{BASE_URL}/statistics/1.0/data"
BROWSER_URL = "https://ec.europa.eu/eurostat/databrowser/view/{code}/default/table?lang=en"
LICENCE = "CC BY 4.0 (Eurostat)"
COVERAGE_NOTE = "Eurostat, EU coverage only (EU27, EFTA, candidates)."
EU27 = "EU27_2020"
EU_CODE = "EUU"  # the code the World Bank also uses for the European Union
EU_NAME = "European Union (27 countries)"
EU_ALIASES = frozenset({"EUU", "EU", "EU27", "EU27_2020"})
STRUCTURAL_DIMENSIONS = frozenset({"freq", "geo", "time", "unit"})
DATASET_TYPES = frozenset({"dataset", "table"})

ISO3_TO_GEO: dict[str, str] = {
    # EU27 (Eurostat writes Greece as EL)
    "AUT": "AT", "BEL": "BE", "BGR": "BG", "HRV": "HR", "CYP": "CY", "CZE": "CZ",
    "DNK": "DK", "EST": "EE", "FIN": "FI", "FRA": "FR", "DEU": "DE", "GRC": "EL",
    "HUN": "HU", "IRL": "IE", "ITA": "IT", "LVA": "LV", "LTU": "LT", "LUX": "LU",
    "MLT": "MT", "NLD": "NL", "POL": "PL", "PRT": "PT", "ROU": "RO", "SVK": "SK",
    "SVN": "SI", "ESP": "ES", "SWE": "SE",
    # EFTA, the UK (Eurostat writes UK) and candidates
    "ISL": "IS", "LIE": "LI", "NOR": "NO", "CHE": "CH", "GBR": "UK", "TUR": "TR",
    "SRB": "RS", "MNE": "ME", "MKD": "MK", "ALB": "AL", "BIH": "BA", "XKX": "XK",
    "MDA": "MD", "UKR": "UA", "GEO": "GE",
}  # fmt: skip
GEO_TO_ISO3 = {geo: iso3 for iso3, geo in ISO3_TO_GEO.items()} | {EU27: EU_CODE}


def split_reference(source_id: str) -> tuple[str, list[tuple[str, str]]]:
    """``code/dim=A+B&dim2=C`` -> (code, [(dim, "A+B"), (dim2, "C")])."""
    code, _, filters = source_id.partition("/")
    pairs = []
    for part in filters.split("&"):
        name, _, values = part.partition("=")
        if name.strip() and values.strip():
            pairs.append((name.strip(), values.strip().replace(" ", "+")))
    return code.strip(), pairs


def geo_codes(geography: tuple[str, ...]) -> list[str]:
    """Eurostat ``geo`` codes for the places asked for, countries first and the EU27 aggregate
    last (always requested); unknown places are dropped."""
    codes: list[str] = []
    for place in geography:
        geo = ISO3_TO_GEO.get(place.strip().upper())
        if geo and geo not in codes:
            codes.append(geo)
    return [*codes, EU27]


def _stem(word: str) -> str:
    return word[:-1] if len(word) > 4 and word.endswith("s") and not word.endswith("ss") else word


def _normalise(text: str) -> str:
    """Lower-cased, plural-stripped words with a leading space, for whole-word-start matching."""
    cleaned = "".join(c if c.isalnum() else " " for c in text.lower())
    return "".join(f" {_stem(w)}" for w in cleaned.split())


def parse_toc(text: str) -> list[dict[str, str]]:
    """The catalogue TOC (tab-separated, quoted, indented titles) -> dataset rows."""
    rows: dict[str, dict[str, str]] = {}  # a table listed under several folders appears once
    for line in text.splitlines()[1:]:
        cells = [c.strip().strip('"').strip() for c in line.split("\t")]
        if len(cells) < 7 or cells[2] not in DATASET_TYPES or not cells[1]:
            continue
        rows.setdefault(
            cells[1],
            {
                "title": cells[0],
                "code": cells[1],
                "updated": cells[3],
                "start": cells[5],
                "end": cells[6],
            },
        )
    return list(rows.values())


def _labels(dimension: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
    """JSON-stat category codes in position order, and their labels."""
    category = dimension["category"]
    index = category["index"]
    codes = (
        list(index) if isinstance(index, list) else sorted(index, key=lambda code: int(index[code]))
    )
    labels = category.get("label") or {}
    return codes, {code: str(labels.get(code) or code) for code in codes}


def parse_jsonstat(message: dict[str, Any], *, source_id: str) -> list[StatSeries]:
    """A JSON-stat 2.0 dataset -> one series per non-time combination (no year filtering)."""
    ids: list[str] = list(message["id"])
    sizes: list[int] = [int(n) for n in message["size"]]
    cats = {name: _labels(message["dimension"][name]) for name in ids}
    values = message.get("value") or {}
    items = values.items() if isinstance(values, dict) else enumerate(values)
    strides = [1] * len(ids)
    for i in range(len(ids) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]
    time_at = ids.index("time")
    grouped: dict[tuple[int, ...], list[tuple[str, Any]]] = {}
    for flat, value in items:
        rest, positions = int(flat), []
        for stride, size in zip(strides, sizes, strict=True):
            positions.append(rest // stride % size)
            rest %= stride
        period = cats["time"][0][positions[time_at]]
        grouped.setdefault(tuple(p for i, p in enumerate(positions) if i != time_at), []).append(
            (period, value)
        )
    others = [name for name in ids if name != "time"]
    title = str(message.get("label") or source_id)
    out = []
    for key, observations in grouped.items():
        chosen = {name: cats[name][0][pos] for name, pos in zip(others, key, strict=True)}
        geo = chosen.get("geo")
        unit = chosen.get("unit")
        out.append(
            StatSeries(
                source="eurostat",
                source_id=source_id,
                title=title,
                points=tuple(
                    StatPoint(period=p, value=float(v))
                    for p, v in sorted(observations)
                    if isinstance(v, int | float) and not isinstance(v, bool)
                ),
                geography=cats["geo"][1][geo] if geo else None,
                geography_code=GEO_TO_ISO3.get(geo) if geo else None,
                unit=cats["unit"][1][unit] if unit else None,
                description=COVERAGE_NOTE,
                url=BROWSER_URL.format(code=source_id.partition("/")[0]),
                dimensions=tuple(
                    (name, cats[name][1][code])
                    for name, code in chosen.items()
                    if name not in STRUCTURAL_DIMENSIONS
                ),
            )
        )
    return out


_TOTAL_LABEL = re.compile(r"^(?:total|all\b)", re.I)


def _split_by(s: StatSeries) -> tuple[str, ...]:
    """The dimensions a slice is a subgroup on (not "Total")."""
    return tuple(name for name, label in s.dimensions if not _TOTAL_LABEL.match(label))


def _turns(series: list[StatSeries]) -> dict[int, int]:
    """D35b: each slice's place among the slices of its country that split by the same dimensions.
    The cap then keeps one of each kind (household, income, age) before a second of any, instead of
    all the first dimension's subgroups (the low-income slice sorted last and was cut)."""
    groups: dict[tuple[str, tuple[str, ...]], list[StatSeries]] = {}
    for s in series:
        groups.setdefault((s.geography_code or "", _split_by(s)), []).append(s)
    return {
        id(s): n
        for members in groups.values()
        for n, s in enumerate(sorted(members, key=lambda m: m.dimensions))
    }


class EurostatSource(HttpStatSource):
    """Eurostat tables and datasets: EU27, EFTA and candidate countries only."""

    name = "eurostat"
    licence = LICENCE
    publisher = "Eurostat"
    min_interval_s = 0.5

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._catalogue: list[dict[str, str]] | None = None

    def _get_with_query(self, url: str) -> httpx.Response:
        """GET a URL whose query repeats a name (``geo=DE&geo=FR``), which a params dict cannot."""
        self._throttle()
        try:
            return request_with_retry(
                self.client, "GET", url, headers=self._headers(), sleep=self._sleep
            )
        finally:
            self._last_request_at = self._clock()

    def _toc(self) -> list[dict[str, str]]:
        if self._catalogue is None:
            self._catalogue = parse_toc(self._get(TOC_URL, {"lang": "en"}).text)
        return self._catalogue

    def _search(self, query: str, *, limit: int) -> list[StatIndicator]:
        words = [f" {_stem(w)}" for w in query_words(query)]
        rows = [row for row in self._toc() if row["start"].strip() or row["end"].strip()]
        weight = {
            word: math.log(1 + len(rows) / hits)
            for word in words
            if (hits := sum(1 for row in rows if word in _normalise(row["title"])))
        }
        phrase = "".join(words)
        scored = []
        for row in rows:
            title = _normalise(row["title"])
            score = sum(w for word, w in weight.items() if word in title)
            if score <= 0:
                continue
            if (
                len(words) > 1 and phrase in title
            ):  # "house price" as a phrase beats scattered words
                score *= 1.5
            scored.append((-score / (1 + 0.05 * title.count(" ")), row["code"], row))
        scored.sort(key=lambda entry: entry[:2])
        ranked = [row for _, _, row in scored]
        return [
            self._indicator(
                row["code"],
                title=row["title"],
                description=(
                    f"Eurostat dataset {row['code']}, {row['start']} to {row['end']}, "
                    f"updated {row['updated']}. {COVERAGE_NOTE}"
                ),
                kind="dataset",
                url=BROWSER_URL.format(code=row["code"]),
            )
            for row in ranked[:limit]
        ]

    def _series(
        self,
        source_id: str,
        *,
        geography: tuple[str, ...],
        start_year: int | None,
        end_year: int | None,
        max_series: int,
    ) -> list[StatSeries]:
        code, filters = split_reference(source_id)
        pairs = [("format", "JSON"), ("lang", "en")]
        pairs += [("geo", geo) for geo in geo_codes(geography)]
        pairs += [(name, value) for name, value in filters if name not in {"geo", "time"}]
        if start_year is not None:
            pairs.append(("sinceTimePeriod", str(start_year)))
        if end_year is not None:
            pairs.append(("untilTimePeriod", str(end_year)))
        query = "&".join(f"{k}={v}" for k, v in pairs)
        message = self._json(self._get_with_query(f"{DATA_URL}/{code}?{query}"))
        order = {GEO_TO_ISO3[geo]: i for i, geo in enumerate(geo_codes(geography))}
        series = [
            s.model_copy(
                update={
                    "points": tuple(p for p in s.points if in_years(p.period, start_year, end_year))
                }
            )
            for s in parse_jsonstat(message, source_id=code)
        ]
        turns = _turns(series)
        return sorted(
            series,
            key=lambda s: (
                order.get(s.geography_code or "", len(order)),
                sum(not _TOTAL_LABEL.match(label) for _, label in s.dimensions),
                turns[id(s)],
                s.dimensions,
            ),
        )[:max_series]  # within a country, the slices with the fewest subgroups first
