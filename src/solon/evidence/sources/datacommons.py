"""Google Data Commons through ``datacommons-client`` (keyed: ``DC_API_KEY``, read by name only).

The client is built lazily, so importing this module never needs the key (the legacy finder built
it at import). Tests inject a stand-in client; the replies in ``tests/fixtures/lib/dc`` are the real
``to_dict()`` output of the library.

* ``search`` resolves the query to statistical variables and topics (``resolve.fetch_indicators``).
  Topics group variables and have no observations of their own; they are returned with
  ``kind="topic"`` so S1 can skip them.
* ``series`` takes a statistical variable DCID (``UnemploymentRate_Person``). ``geography`` entries
  are place names (resolved through the API) or DCIDs such as ``country/USA``; the default is
  ``Earth``. The first, preferred facet is used; its measurement method and period are kept in
  ``dimensions``.
"""

from __future__ import annotations

from typing import Any, Protocol

from solon.core.config import env
from solon.evidence.base import SourceError
from solon.evidence.stats import (
    StatIndicator,
    StatPoint,
    StatSeries,
    StatSource,
    in_years,
    to_float,
)

DEFAULT_GEOGRAPHY = "Earth"
EXPLORER_URL = "https://datacommons.org/tools/timeline#place={place}&statsVar={variable}"
FACET_DIMENSIONS = ("measurementMethod", "observationPeriod", "unit", "scalingFactor")


class DCClient(Protocol):
    """The slice of ``DataCommonsClient`` used here: ``resolve`` and ``observation`` endpoints."""

    resolve: Any
    observation: Any


def is_dcid(value: str) -> bool:
    """``country/USA``, ``geoId/06`` and ``Earth`` are DCIDs; ``United States`` is a name."""
    return "/" in value or value == DEFAULT_GEOGRAPHY


class DataCommonsSource(StatSource):
    name = "datacommons"
    licence = "per source terms; attribute Data Commons"
    publisher = "Data Commons"

    def __init__(self, client: DCClient | None = None, *, api_key: str | None = None) -> None:
        self._client = client
        self._api_key = api_key

    def client(self) -> DCClient:
        if self._client is None:
            key = self._api_key or env("DC_API_KEY")
            if not key:
                raise SourceError(self.name, "http", "DC_API_KEY is not set", status=401)
            from datacommons_client.client import DataCommonsClient

            self._client = DataCommonsClient(api_key=key)
        return self._client

    def _guard_library(self, label: str, call: Any) -> Any:
        try:
            return call()
        except SourceError:
            raise
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            raise  # parse problems: StatSource._guard maps these
        except Exception as exc:  # the library raises its own and requests' errors
            raise SourceError(
                self.name, "http", f"{label} failed: {type(exc).__name__}: {exc}"
            ) from exc

    def _search(self, query: str, *, limit: int) -> list[StatIndicator]:
        reply = self._guard_library(
            "indicator lookup", lambda: self.client().resolve.fetch_indicators([query]).to_dict()
        )
        candidates = (reply.get("entities") or [{}])[0].get("candidates") or []
        found: list[StatIndicator] = []
        for item in candidates:
            dcid = str(item["dcid"])
            kinds = item.get("typeOf") or []
            found.append(
                self._indicator(
                    dcid,
                    kind="topic" if "Topic" in kinds else "variable",
                    title=(item.get("metadata") or {}).get("sentence") or dcid,
                    url=f"https://datacommons.org/browser/{dcid}",
                )
            )
        return found[:limit]

    def _resolve_places(self, geography: tuple[str, ...]) -> dict[str, str]:
        """DCID -> the label the caller used."""
        places: dict[str, str] = {}
        for label in geography or (DEFAULT_GEOGRAPHY,):
            if is_dcid(label):
                places[label] = label
                continue
            reply = self._guard_library(
                "place lookup",
                lambda label=label: self.client().resolve.fetch_dcids_by_name([label]).to_dict(),
            )
            for entity in reply.get("entities") or []:
                for candidate in (entity.get("candidates") or [])[:1]:
                    places[str(candidate["dcid"])] = label
        return places

    def _series(
        self,
        source_id: str,
        *,
        geography: tuple[str, ...],
        start_year: int | None,
        end_year: int | None,
        max_series: int,
    ) -> list[StatSeries]:
        places = self._resolve_places(geography)
        if not places:
            return []
        reply = self._guard_library(
            "observation fetch",
            lambda: (
                self.client()
                .observation.fetch(
                    variable_dcids=[source_id], entity_dcids=list(places), date="all"
                )
                .to_dict()
            ),
        )
        facets = reply.get("facets") or {}
        by_entity = (reply.get("byVariable") or {}).get(source_id, {}).get("byEntity") or {}
        out: list[StatSeries] = []
        for dcid, body in by_entity.items():
            ordered = body.get("orderedFacets") or []
            if not ordered:
                continue
            best = ordered[0]
            meta = facets.get(str(best.get("facetId")), {})
            points = tuple(
                sorted(
                    (
                        StatPoint(period=str(o["date"]), value=value)
                        for o in best.get("observations") or []
                        if (value := to_float(o.get("value"))) is not None
                        and in_years(str(o["date"]), start_year, end_year)
                    ),
                    key=lambda p: p.period,
                )
            )
            out.append(
                self._series_of(
                    source_id,
                    title=source_id,
                    points=points,
                    geography=places.get(dcid, dcid),
                    geography_code=dcid,
                    unit=meta.get("unit"),
                    url=meta.get("provenanceUrl")
                    or EXPLORER_URL.format(place=dcid, variable=source_id),
                    dimensions=tuple(
                        (k, str(meta[k])) for k in FACET_DIMENSIONS if k in meta and k != "unit"
                    ),
                )
            )
        return out
