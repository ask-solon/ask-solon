"""World Bank: the WDI indicator catalogue and series (Indicators API v2), plus report search (WDS).

* ``WorldBankSource`` is a statistics source. ``search`` ranks the ~1,500 WDI indicators by keyword
  overlap (the API has no text search, so the catalogue is fetched once per instance and cached).
  ``series`` takes ISO2/ISO3 country or aggregate codes (``USA``, ``DEU``, ``WLD``); the default is
  the world aggregate ``WLD``.
* ``WorldBankDocumentSource`` is a *paper* source over the Documents & Reports search (WDS): policy
  reports with abstracts, typed ``report``. It is not part of ``default_paper_sources``; S1 opts in.
"""

from __future__ import annotations

from typing import Any

from solon.evidence.base import Paper, PaperSource, SourceError, as_int
from solon.evidence.stats import (
    HttpStatSource,
    StatIndicator,
    StatPoint,
    StatSeries,
    in_years,
    query_words,
    rank_entries,
    to_float,
)

INDICATORS_URL = "https://api.worldbank.org/v2/indicator"
SERIES_URL = "https://api.worldbank.org/v2/country/{countries}/indicator/{indicator}"
INDICATOR_PAGE_URL = "https://data.worldbank.org/indicator/{indicator}"
WDS_URL = "https://search.worldbank.org/api/v3/wds"
WDI_SOURCE_ID = 2
CATALOGUE_PAGE_SIZE = 2000
SERIES_PAGE_SIZE = 1000
MAX_PAGES = 10
DEFAULT_GEOGRAPHY = "WLD"


def _rows(data: Any) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Split a v2 reply ``[meta, rows]``; a body-level error message becomes a ``SourceError``."""
    if not isinstance(data, list) or not data:
        raise TypeError("expected a two-element list")
    meta = data[0] or {}
    if "message" in meta:
        text = "; ".join(str(m.get("value", m)) for m in meta["message"])
        raise SourceError("worldbank", "parse", f"API error: {text}")
    return meta, list(data[1] or []) if len(data) > 1 else []


class WorldBankSource(HttpStatSource):
    name = "worldbank"
    licence = "CC BY 4.0 (World Bank)"
    publisher = "World Bank"
    min_interval_s = 0.1

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._catalogue_cache: list[dict[str, Any]] | None = None

    def _pages(self, url: str, params: dict[str, str | int]) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        for page in range(1, MAX_PAGES + 1):
            meta, rows = _rows(self._json(self._get(url, {**params, "page": page})))
            collected.extend(rows)
            if page >= (as_int(meta.get("pages")) or 1):
                break
        return collected

    def catalogue(self) -> list[dict[str, Any]]:
        if self._catalogue_cache is None:
            params = {"source": WDI_SOURCE_ID, "format": "json", "per_page": CATALOGUE_PAGE_SIZE}
            self._catalogue_cache = self._pages(INDICATORS_URL, params)
        return self._catalogue_cache

    def _search(self, query: str, *, limit: int) -> list[StatIndicator]:
        entries = [
            (str(item["id"]), str(item.get("name", "")), str(item.get("sourceNote", "")), item)
            for item in self.catalogue()
        ]
        ranked = rank_entries(entries, query_words(query))
        return [
            self._indicator(
                str(item["id"]),
                kind="indicator",
                title=item.get("name", ""),
                description=item.get("sourceNote", ""),
                unit=item.get("unit") or None,
                url=INDICATOR_PAGE_URL.format(indicator=item["id"]),
            )
            for item in ranked[:limit]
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
        countries = ";".join(g.strip().upper() for g in geography) or DEFAULT_GEOGRAPHY
        params: dict[str, str | int] = {"format": "json", "per_page": SERIES_PAGE_SIZE}
        if start_year is not None or end_year is not None:
            params["date"] = f"{start_year or 1960}:{end_year or 2100}"
        rows = self._pages(SERIES_URL.format(countries=countries, indicator=source_id), params)
        grouped: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            grouped.setdefault(str(row.get("countryiso3code") or row["country"]["id"]), []).append(
                row
            )
        out: list[StatSeries] = []
        for code, items in grouped.items():
            points = tuple(
                sorted(
                    (
                        StatPoint(period=str(r["date"]), value=value)
                        for r in items
                        if (value := to_float(r.get("value"))) is not None
                        and in_years(str(r["date"]), start_year, end_year)
                    ),
                    key=lambda p: p.period,
                )
            )
            first = items[0]
            out.append(
                self._series_of(
                    source_id,
                    title=first["indicator"]["value"],
                    points=points,
                    geography=first["country"]["value"],
                    geography_code=code,
                    unit=first.get("unit") or None,
                    url=INDICATOR_PAGE_URL.format(indicator=source_id),
                )
            )
        return out


class WorldBankDocumentSource(PaperSource):
    """World Bank Documents & Reports search. Reports carry an abstract and a document type."""

    name = "worldbank_docs"
    min_interval_s = 0.1

    def _search(
        self, query: str, *, limit: int, since_year: int, types: tuple[str, ...] = ()
    ) -> list[Paper]:
        params = {
            "format": "json",
            "qterm": query,
            "rows": limit,
            "os": 0,
            "fl": "display_title,abstracts,docdt,url,pdfurl,docty",
            "strdate": f"{since_year}-01-01",
        }
        data = self._json(self._get(WDS_URL, params))
        documents = data.get("documents") or {}
        # the dict also holds a "facets" entry, which is not a document
        return [self._to_paper(doc) for doc in documents.values() if doc.get("display_title")]

    def _to_paper(self, doc: dict[str, Any]) -> Paper:
        abstract = doc.get("abstracts")
        text = abstract.get("cdata!", "") if isinstance(abstract, dict) else str(abstract or "")
        kind = doc.get("docty")
        return self._paper(
            source_id=str(doc.get("id") or doc["display_title"]),
            title=doc["display_title"],
            year=as_int(str(doc.get("docdt") or "")[:4]),
            url=doc.get("url") or doc.get("pdfurl"),
            abstract=text,
            venue="World Bank",
            pub_types=("report", kind) if kind else ("report",),
        )
