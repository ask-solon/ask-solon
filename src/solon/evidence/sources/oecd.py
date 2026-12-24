"""OECD Data Explorer through the keyless SDMX REST API (``sdmx.oecd.org``), SDMX-JSON 1.0 replies.

* ``search`` ranks the ~1,500 dataflows by keyword overlap on name and description. The dataflow
  list is large (about 6 MB), so it is fetched once per instance and cached. ``source_id`` is the
  flow reference ``AGENCY,FLOW,VERSION``, e.g. ``OECD.ELS.SAE,DSD_EARNINGS@RMW,1.0``.
* ``series`` takes that reference, optionally followed by ``/KEY`` (the SDMX dimension filter, for
  example ``/USA+FRA.SM_WG.USD_PPP.H.Q._Z._Z``). Without a key the whole flow is requested, so
  pass a key (or ``start_year``) for large flows. ``geography`` is then also matched client-side
  against the area dimension, by code or by name.
* One ``StatSeries`` is produced per SDMX series; the other dimensions land in ``dimensions``.
  Both reply layouts are read: series-level (``dimensionAtObservation=TIME_PERIOD``, the one we
  request) and flat ``AllDimensions``.
"""

from __future__ import annotations

from typing import Any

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

BASE_URL = "https://sdmx.oecd.org/public/rest"
STRUCTURE_ACCEPT = "application/vnd.sdmx.structure+json; charset=utf-8; version=2"
EXPLORER_URL = "https://data-explorer.oecd.org/?lc=en&df[ds]=dsDisseminateFinalDMZ&df[id]={flow}&df[ag]={agency}"
AREA_DIMENSIONS = ("REF_AREA", "LOCATION", "COUNTRY", "AREA")
TIME_DIMENSION = "TIME_PERIOD"
NOT_APPLICABLE = {"_Z", "_T", "_O"}  # SDMX codes for "not applicable / total / other"


def split_reference(source_id: str) -> tuple[str, str]:
    """``flow/key`` -> (flow, key); a bare flow reference gets the key ``all``."""
    flow, _, key = source_id.partition("/")
    return flow.strip(), key.strip() or "all"


def _label(value: dict[str, Any]) -> str:
    return str(value.get("name") or value.get("id") or "")


def _attribute(structure: dict[str, Any], series: dict[str, Any], attribute_id: str) -> str | None:
    """The code of a series-level attribute (``UNIT_MULT``...), or ``None``."""
    for position, attribute in enumerate(structure.get("attributes", {}).get("series", [])):
        if attribute.get("id") != attribute_id:
            continue
        index = (series.get("attributes") or [])[position : position + 1]
        if index and index[0] is not None:
            return str(attribute["values"][index[0]]["id"])
    return None


def parse_sdmx_json(
    message: dict[str, Any], *, source_id: str, source: str = "oecd"
) -> list[StatSeries]:
    """Turn an SDMX-JSON 1.0 data message into series (no filtering; callers filter)."""
    data = message["data"]
    structure = data["structure"]
    dataset = data["dataSets"][0]
    title = str(structure.get("name") or source_id)
    description = str(structure.get("description") or "")
    series_dims = structure["dimensions"].get("series", [])
    obs_dims = structure["dimensions"]["observation"]
    # normalise both layouts to: {tuple of series dim indices: {period: raw value}}
    grouped: dict[tuple[int, ...], dict[str, Any]] = {}
    raw_series: dict[tuple[int, ...], dict[str, Any]] = {}
    if "series" in dataset:
        periods = [v["id"] for v in obs_dims[0]["values"]]
        for key, body in dataset["series"].items():
            index = tuple(int(i) for i in key.split(":"))
            raw_series[index] = body
            grouped[index] = {
                periods[int(i)]: obs[0] for i, obs in (body.get("observations") or {}).items()
            }
        dims = series_dims
    else:
        dims = [d for d in obs_dims if d["id"] != TIME_DIMENSION]
        time_at = next(i for i, d in enumerate(obs_dims) if d["id"] == TIME_DIMENSION)
        for key, obs in (dataset.get("observations") or {}).items():
            parts = [int(i) for i in key.split(":")]
            period = obs_dims[time_at]["values"][parts[time_at]]["id"]
            index = tuple(p for i, p in enumerate(parts) if i != time_at)
            grouped.setdefault(index, {})[period] = obs[0]
    out: list[StatSeries] = []
    for index, observed in grouped.items():
        chosen = [(d["id"], d["values"][i]) for d, i in zip(dims, index, strict=True)]
        area = next(((dim_id, v) for dim_id, v in chosen if dim_id in AREA_DIMENSIONS), None)
        unit = next((_label(v) for dim_id, v in chosen if dim_id == "UNIT_MEASURE"), None)
        multiplier = _attribute(structure, raw_series.get(index, {}), "UNIT_MULT")
        if unit and multiplier not in (None, "0"):
            unit = f"{unit} (x10^{multiplier})"
        points = tuple(
            sorted(
                (
                    StatPoint(period=str(period), value=value)
                    for period, raw in observed.items()
                    if (value := to_float(raw)) is not None
                ),
                key=lambda p: p.period,
            )
        )
        extra = tuple(
            (dim_id, _label(v))
            for dim_id, v in chosen
            if dim_id not in AREA_DIMENSIONS
            and dim_id != "UNIT_MEASURE"
            and v.get("id") not in NOT_APPLICABLE
        )
        out.append(
            StatSeries(
                source=source,
                source_id=source_id,
                title=title,
                points=points,
                geography=_label(area[1]) if area else None,
                geography_code=str(area[1]["id"]) if area else None,
                unit=unit,
                description=description,
                dimensions=extra,
            )
        )
    return out


class OECDSource(HttpStatSource):
    name = "oecd"
    licence = "OECD terms (see citation)"
    publisher = "OECD"
    min_interval_s = 0.2

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._flows_cache: list[dict[str, Any]] | None = None

    def dataflows(self) -> list[dict[str, Any]]:
        if self._flows_cache is None:
            reply = self._json(
                self._get(f"{BASE_URL}/dataflow/all", headers={"Accept": STRUCTURE_ACCEPT})
            )
            self._flows_cache = list(reply["data"]["dataflows"])
        return self._flows_cache

    def _search(self, query: str, *, limit: int) -> list[StatIndicator]:
        entries = [
            (
                f"{flow['agencyID']},{flow['id']},{flow['version']}",
                str(flow.get("name", "")),
                str(flow.get("description", "")),
                flow,
            )
            for flow in self.dataflows()
        ]
        ranked = rank_entries(entries, query_words(query))
        return [
            self._indicator(
                f"{flow['agencyID']},{flow['id']},{flow['version']}",
                kind="dataflow",
                title=flow.get("name", ""),
                description=flow.get("description", ""),
                url=EXPLORER_URL.format(flow=flow["id"], agency=flow["agencyID"]),
            )
            for flow in ranked[:limit]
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
        flow, key = split_reference(source_id)
        params: dict[str, str | int] = {
            "format": "jsondata",
            "dimensionAtObservation": TIME_DIMENSION,
        }
        if start_year is not None:
            params["startPeriod"] = start_year
        if end_year is not None:
            params["endPeriod"] = end_year
        message = self._json(self._get(f"{BASE_URL}/data/{flow}/{key}", params))
        wanted = {g.strip().lower() for g in geography}
        out: list[StatSeries] = []
        for series in parse_sdmx_json(message, source_id=source_id, source=self.name):
            if wanted and not wanted & {
                (series.geography_code or "").lower(),
                (series.geography or "").lower(),
            }:
                continue
            kept = tuple(p for p in series.points if in_years(p.period, start_year, end_year))
            out.append(series.model_copy(update={"points": kept}))
            if len(out) >= max_series:
                break
        return out
