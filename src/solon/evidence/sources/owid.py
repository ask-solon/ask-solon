"""Our World in Data charts through ``owid-catalog`` (keyless).

The catalog client downloads data, so it sits behind a small ``OwidBackend`` that returns plain
dicts; tests use a backend that reads ``tests/fixtures/lib/owid``. ``CatalogBackend`` is the only
code that imports the library (lazily) and the only code that changes when the library does.

* ``search`` finds published charts by title (``kind="chart"``); ``source_id`` is the chart slug.
* ``series`` fetches that chart's table: one ``StatSeries`` per entity and numeric column. The
  ``geography`` entries are entity names (``United States``) or ISO3 codes (``USA``, mapped through
  ``owid_countries``), matched case-insensitively; each series carries ``geography_code`` when the
  entity is a known country. The
  default is ``World``, falling back to every entity when the chart has no ``World`` row.

Backend shapes (this is what the recorded fixtures hold):

* ``search(query, limit)`` -> ``[{"slug", "title", "subtitle"}]``
* ``fetch(slug)`` -> ``{"slug", "title", "columns": [{"name", "title", "unit", "description"}],
  "rows": [[entity, year, [value per column]]]}``
"""

from __future__ import annotations

from typing import Any, Protocol

from solon.core.http import ReplayMiss
from solon.evidence.base import SourceError
from solon.evidence.sources.owid_countries import iso3_for, owid_name
from solon.evidence.stats import (
    StatIndicator,
    StatPoint,
    StatSeries,
    StatSource,
    in_years,
    to_float,
)

GRAPHER_URL = "https://ourworldindata.org/grapher/{slug}"
DEFAULT_GEOGRAPHY = "World"


class ChartNotFound(Exception):
    """The catalogue lists a chart slug that the chart store no longer serves (a dead link)."""


class OwidBackend(Protocol):
    def search(self, query: str, limit: int) -> list[dict[str, Any]]: ...

    def fetch(self, slug: str) -> dict[str, Any]: ...


class CatalogBackend:
    """``owid.catalog`` as an ``OwidBackend``. Imports the library on first use."""

    def search(self, query: str, limit: int) -> list[dict[str, Any]]:
        from owid import catalog  # lazy: heavy

        # the stub types ``search`` as a union of result sets; kind="chart" returns charts
        results: Any = catalog.search(query, kind="chart", limit=limit)
        return [
            {"slug": r.slug, "title": r.title, "subtitle": getattr(r, "subtitle", "") or ""}
            for r in results
        ]

    def fetch(self, slug: str) -> dict[str, Any]:
        from owid import catalog  # lazy: heavy
        from owid.catalog.api import ChartNotFoundError

        try:
            return table_to_dict(slug, catalog.fetch(slug))
        except ChartNotFoundError as exc:
            raise ChartNotFound(slug) from exc


def table_to_dict(slug: str, table: Any) -> dict[str, Any]:
    """A ``ChartTable`` (``entities``/``years`` index, value columns) as the backend dict shape."""
    import pandas as pd

    frame = table.reset_index()
    names = [
        c
        for c in frame.columns
        if c not in ("entities", "years") and pd.api.types.is_numeric_dtype(frame[c])
    ]
    columns = []
    for name in names:
        meta = getattr(table[name], "metadata", None)
        columns.append(
            {
                "name": str(name),
                "title": str(getattr(meta, "title", None) or name),
                "unit": getattr(meta, "short_unit", None) or getattr(meta, "unit", None) or None,
                "description": str(getattr(meta, "description_short", None) or ""),
            }
        )
    rows = [
        [
            str(r["entities"]),
            int(r["years"]),
            [None if pd.isna(r[n]) else float(r[n]) for n in names],
        ]
        for _, r in frame.iterrows()
    ]
    return {
        "slug": slug,
        "title": str(getattr(getattr(table, "metadata", None), "title", None) or slug),
        "columns": columns,
        "rows": rows,
    }


class OwidSource(StatSource):
    name = "owid"
    licence = "CC BY 4.0 (Our World in Data; check underlying source)"
    publisher = "Our World in Data"

    def __init__(self, backend: OwidBackend | None = None) -> None:
        self.backend: OwidBackend = backend or CatalogBackend()

    def _call(self, label: str, call: Any) -> Any:
        try:
            return call()
        except ReplayMiss:
            raise
        except ChartNotFound as exc:
            raise SourceError(
                self.name, "http", f"{label}: chart {exc} not found (404)", status=404
            ) from exc
        except (SourceError, KeyError, IndexError, TypeError, ValueError, AttributeError):
            raise
        except Exception as exc:  # the library raises its own and network errors
            raise SourceError(
                self.name, "http", f"{label} failed: {type(exc).__name__}: {exc}"
            ) from exc

    def _search(self, query: str, *, limit: int) -> list[StatIndicator]:
        hits = self._call("chart search", lambda: self.backend.search(query, limit))
        return [
            self._indicator(
                str(hit["slug"]),
                kind="chart",
                title=hit.get("title", ""),
                description=hit.get("subtitle", ""),
                url=GRAPHER_URL.format(slug=hit["slug"]),
            )
            for hit in hits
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
        table = self._call("chart fetch", lambda: self.backend.fetch(source_id))
        entities = list(dict.fromkeys(str(row[0]) for row in table["rows"]))
        wanted = [owid_name(g).lower() for g in geography] or [DEFAULT_GEOGRAPHY.lower()]
        chosen = [e for e in entities if e.lower() in wanted]
        if not chosen and not geography:
            chosen = entities
        out: list[StatSeries] = []
        for entity in chosen:
            for position, column in enumerate(table["columns"]):
                points = tuple(
                    sorted(
                        (
                            StatPoint(period=str(year), value=value)
                            for name, year, values in table["rows"]
                            if name == entity
                            and (value := to_float(values[position])) is not None
                            and in_years(str(year), start_year, end_year)
                        ),
                        key=lambda p: p.period,
                    )
                )
                out.append(
                    self._series_of(
                        source_id,
                        title=column["title"],
                        points=points,
                        geography=entity,
                        geography_code=iso3_for(entity),
                        unit=column.get("unit"),
                        description=column.get("description", ""),
                        url=GRAPHER_URL.format(slug=source_id),
                    )
                )
                if len(out) >= max_series:
                    return out
        return out
