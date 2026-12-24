"""Statistics sources: the shared shapes and the interface for World Bank, OWID, Data Commons, OECD.

A statistics source answers two questions and nothing else: *which indicators match this query*
(``search``) and *what are the observations for this indicator* (``series``). Grading, choosing
which numbers matter and persistence belong to stage S1 (), which keeps ``StatSearchOutcome``
errors as its ``source_errors`` and routes anything it needs to replay through the run store.

Rules every statistics source follows, the same as the paper sources:

* HTTP goes through ``solon.core.http.request_with_retry``; keys and contact data travel in headers
  or
  the library client, never in the URL, so recorded request hashes stay stable.
* A source that fails raises ``SourceError`` (``http`` or ``parse``); ``search_stats`` records it
  and carries on. An unrecorded request under a replay transport raises ``ReplayMiss`` and is
  never swallowed.
* Non-numeric and missing observations are dropped. Periods stay strings (``2023``, ``2023-01``)."""

from __future__ import annotations

import math
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from typing import Any

import httpx

from solon.core.contracts.common import Frozen
from solon.core.hashing import content_sha256
from solon.core.http import HttpError, RateLimited, ReplayMiss, make_client, request_with_retry
from solon.evidence.base import DEFAULT_LIMIT, SourceError, SourceFailure, clamp_limit, clean_text

DEFAULT_MAX_SERIES = 25


class StatPoint(Frozen):
    period: str
    value: float


class StatIndicator(Frozen):
    """A catalogue hit: something ``series`` can fetch, not yet any numbers."""

    source: str
    source_id: str  # what to pass to ``series``
    title: str
    kind: str  # indicator | chart | dataflow | variable | topic
    description: str = ""
    unit: str | None = None
    url: str | None = None

    def sha256(self) -> str:
        return content_sha256(self.model_dump(mode="json"))


class StatSeries(Frozen):
    """One time series for one place (and, for OECD, one combination of dimensions)."""

    source: str
    source_id: str
    title: str
    points: tuple[StatPoint, ...]
    geography: str | None = None  # display name
    geography_code: str | None = None
    unit: str | None = None
    description: str = ""
    url: str | None = None
    dimensions: tuple[tuple[str, str], ...] = ()  # (dimension, label) pairs, e.g. OECD pay period
    licence: str = ""  # reuse terms, set by the adapter: figures plus attribution
    citation: str = ""  # how to credit the series: publisher, title, id and link

    @property
    def latest(self) -> StatPoint | None:
        return self.points[-1] if self.points else None

    def sha256(self) -> str:
        return content_sha256(self.model_dump(mode="json"))


class StatSearchOutcome(Frozen):
    indicators: tuple[StatIndicator, ...]
    errors: tuple[SourceFailure, ...] = ()


def year_of(period: str) -> int | None:
    """``2023`` / ``2023-01`` / ``2023-Q1`` -> 2023; anything else -> ``None``."""
    head = str(period).strip()[:4]
    return int(head) if head.isdigit() and len(head) == 4 else None


def in_years(period: str, start_year: int | None, end_year: int | None) -> bool:
    year = year_of(period)
    if year is None:
        return False
    return (start_year is None or year >= start_year) and (end_year is None or year <= end_year)


def to_float(value: Any) -> float | None:
    """A finite float, or ``None`` for blanks, text and NaN."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def rank_entries[T](entries: Sequence[tuple[str, str, str, T]], words: Sequence[str]) -> list[T]:
    """Rank ``(key, title, note, payload)`` entries by query-word overlap, best first.

    A word counts 3x in the title and 1x in the note, weighted by how rare it is across the
    entries (so ``unemployment`` outweighs ``rate`` or ``youth``). Zero-score entries are dropped;
    ties break on ``key`` so the order never depends on the source's response order.
    """
    total = len(entries)
    weight = {}
    for word in words:
        seen_in = sum(1 for _, title, note, _ in entries if word in f"{title} {note}".lower())
        weight[word] = math.log(1 + total / seen_in) if seen_in else 0.0
    scored = []
    for key, title, note, payload in entries:
        score = sum(
            weight[w] * (3 if w in title.lower() else 1 if w in note.lower() else 0) for w in words
        )
        if score > 0:
            scored.append((-score, key, payload))
    scored.sort(key=lambda row: (row[0], row[1]))
    return [payload for _, _, payload in scored]


_STOPWORDS = frozenset({"the", "and", "for", "are", "was", "did", "does", "with", "that", "from"})


def query_words(query: str) -> list[str]:
    """Lower-cased query words worth matching: 3+ letters, no stopwords, de-duplicated."""
    words = [w for w in clean_text(query).lower().replace("-", " ").split() if len(w) >= 3]
    return list(dict.fromkeys(w.strip(".,;:?!\"'()") for w in words if w not in _STOPWORDS))


class StatSource(ABC):
    """Base class: error mapping and clipping for every statistics source."""

    name: str = ""
    licence: str = ""
    """Reuse terms of the source's data, stamped on every series it returns."""
    publisher: str = ""
    """Display name of the data publisher, the lead of every citation."""

    def search(self, query: str, *, limit: int = DEFAULT_LIMIT) -> list[StatIndicator]:
        """Indicators matching ``query``, best first. Raises ``SourceError`` on failure."""
        if not query.strip():
            return []
        found = self._guard(lambda: self._search(query.strip(), limit=clamp_limit(limit)))
        return found[: clamp_limit(limit)]

    def series(
        self,
        source_id: str,
        *,
        geography: Sequence[str] = (),
        start_year: int | None = None,
        end_year: int | None = None,
        max_series: int = DEFAULT_MAX_SERIES,
    ) -> list[StatSeries]:
        """Observations for one indicator, one ``StatSeries`` per place. Empty series are dropped.

        ``geography`` takes whatever the source understands (see each source); empty means the
        source default. Raises ``SourceError`` on failure.
        """
        found = self._guard(
            lambda: self._series(
                source_id,
                geography=tuple(g for g in geography if g.strip()),
                start_year=start_year,
                end_year=end_year,
                max_series=max(1, int(max_series)),
            )
        )
        kept = [s for s in found if s.points][: max(1, int(max_series))]
        return [self._with_provenance(s) for s in kept]

    def _with_provenance(self, series: StatSeries) -> StatSeries:
        """``series`` with this source's licence and a citation line, unless it already has them."""
        cite = ". ".join(
            part
            for part in (self.publisher, f"{series.title} ({series.source_id})", series.url)
            if part
        )
        return series.model_copy(
            update={
                "licence": series.licence or self.licence,
                "citation": series.citation or cite,
            }
        )

    def close(self) -> None:  # pragma: no cover - overridden where a client is owned
        return None

    # -- for subclasses ----------------------------------------------------------------------

    @abstractmethod
    def _search(self, query: str, *, limit: int) -> list[StatIndicator]: ...

    @abstractmethod
    def _series(
        self,
        source_id: str,
        *,
        geography: tuple[str, ...],
        start_year: int | None,
        end_year: int | None,
        max_series: int,
    ) -> list[StatSeries]: ...

    def _guard[T](self, call: Callable[[], T]) -> T:
        """Run a source call and map its failures onto ``SourceError``."""
        try:
            return call()
        except (SourceError, ReplayMiss):
            raise
        except HttpError as exc:
            raise SourceError(
                self.name,
                "http",
                str(exc),
                status=exc.status,
                unavailable=isinstance(exc, RateLimited),
            ) from exc
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
            raise SourceError(
                self.name, "parse", f"unreadable reply ({type(exc).__name__}: {exc})"
            ) from exc

    def _series_of(self, source_id: str, **fields: Any) -> StatSeries:
        return StatSeries(source=self.name, source_id=source_id, **fields)

    def _indicator(self, source_id: str, **fields: Any) -> StatIndicator:
        title = clean_text(fields.pop("title", ""))
        description = clean_text(fields.pop("description", ""))
        return StatIndicator(
            source=self.name, source_id=source_id, title=title, description=description, **fields
        )


class HttpStatSource(StatSource):
    """A statistics source that talks plain HTTP: owns (or borrows) a client and throttles."""

    min_interval_s: float = 0.0

    def __init__(
        self,
        client: httpx.Client | None = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._owns_client = client is None
        self.client = client if client is not None else make_client()
        self._sleep = sleep
        self._clock = clock
        self._last_request_at: float | None = None

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def _headers(self) -> dict[str, str]:
        return {}

    def _get(
        self,
        url: str,
        params: Mapping[str, str | int] | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> httpx.Response:
        self._throttle()
        try:
            return request_with_retry(
                self.client,
                "GET",
                url,
                params=dict(params or {}),
                headers={**self._headers(), **(headers or {})},
                sleep=self._sleep,
            )
        finally:
            self._last_request_at = self._clock()

    def _throttle(self) -> None:
        if self._last_request_at is None or self.min_interval_s <= 0:
            return
        wait = self.min_interval_s - (self._clock() - self._last_request_at)
        if wait > 0:
            self._sleep(wait)

    def _json(self, response: httpx.Response) -> Any:
        try:
            return response.json()
        except ValueError as exc:
            raise SourceError(self.name, "parse", f"reply is not JSON ({exc})") from exc


def search_stats(
    sources: Sequence[StatSource], query: str, *, limit: int = DEFAULT_LIMIT
) -> StatSearchOutcome:
    """Query every statistics source in order. A failing source is recorded, never fatal."""
    found: list[StatIndicator] = []
    errors: list[SourceFailure] = []
    for source in sources:
        try:
            found.extend(source.search(query, limit=limit))
        except SourceError as exc:
            errors.append(
                SourceFailure(
                    source=exc.source,
                    query=query,
                    kind=exc.kind,
                    message=exc.message,
                    status=exc.status,
                )
            )
    return StatSearchOutcome(indicators=tuple(found), errors=tuple(errors))


__all__ = [
    "HttpStatSource",
    "StatIndicator",
    "StatPoint",
    "StatSearchOutcome",
    "StatSeries",
    "StatSource",
    "in_years",
    "rank_entries",
    "query_words",
    "search_stats",
    "to_float",
    "year_of",
]
