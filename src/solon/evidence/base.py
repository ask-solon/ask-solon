"""Paper-source interface shared by OpenAlex, Crossref, Semantic Scholar and PubMed.

A source turns one query into ``Paper`` records and nothing else: no grading, no ranking, no
persistence. Stage S1 () owns those. It calls ``search_all``, keeps ``SearchOutcome.errors`` as
its ``source_errors`` and routes anything it needs to replay through the run store.

Rules every source follows:

* Requests go through ``solon.core.http.request_with_retry`` (timeouts, backoff, ``Retry-After``).
* The query string is deterministic. No contact details or e-mail address is ever sent. An
  optional API key goes in a header where the API allows it, else as the documented ``api_key``
  parameter (OpenAlex, NCBI); it is never logged.
* A failed source raises ``SourceError``; ``search_all`` records it and moves on. An unrecorded
  request under a replay transport raises ``solon.core.http.ReplayMiss`` and is never swallowed.
* Papers without a title are dropped. Papers without an abstract are dropped unless the caller
  passes ``require_abstract=False``."""

from __future__ import annotations

import html
import re
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Literal

import httpx

from solon.core.contracts.common import Frozen
from solon.core.hashing import content_sha256
from solon.core.http import HttpError, RateLimited, ReplayMiss, make_client, request_with_retry

DEFAULT_SINCE_YEAR = 2015
DEFAULT_LIMIT = 10
MAX_LIMIT = 100

_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")
_ABSTRACT_LEAD_RE = re.compile(r"^\s*abstract\b[\s:.\-]*", re.IGNORECASE)
_DOI_PREFIX_RE = re.compile(r"^(?:https?://)?(?:dx\.)?doi\.org/|^doi:\s*", re.IGNORECASE)
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


class Paper(Frozen):
    """One scholarly record, normalised across sources."""

    source: str  # the first source that returned it
    found_by: tuple[str, ...]  # every source that returned it, in discovery order
    source_id: str
    title: str
    authors: tuple[str, ...] = ()
    year: int | None = None
    doi: str | None = None  # lower-case, no URL prefix
    url: str = ""
    abstract: str = ""
    venue: str | None = None
    cited_by_count: int | None = None
    open_access: bool | None = None
    pub_types: tuple[str, ...] = ()
    retracted: bool | None = None  # the source's own retraction flag; ``None`` = unknown
    citation_percentile: float | None = None  # OpenAlex field-normalised percentile, 0..1
    oa_url: str | None = None
    license: str | None = None  # e.g. ``cc-by``

    @property
    def doi_url(self) -> str | None:
        return f"https://doi.org/{self.doi}" if self.doi else None

    @property
    def dedupe_key(self) -> str:
        """DOI when there is one, else the normalised title plus year."""
        if self.doi:
            return f"doi:{self.doi}"
        return f"title:{normalise_title(self.title)}:{self.year or ''}"

    def sha256(self) -> str:
        """Stable content hash. ``found_by`` is excluded so merging sources never changes it."""
        return content_sha256(self.model_dump(mode="json", exclude={"found_by"}))


class SourceFailure(Frozen):
    """A source that failed for one query; S1 stores these as ``source_errors``."""

    source: str
    query: str
    kind: Literal["http", "parse"]
    message: str
    status: int | None = None
    unavailable: bool = False
    """True when the source is out for the rest of the run (long rate limit): do not call it."""


class SearchOutcome(Frozen):
    papers: tuple[Paper, ...]
    errors: tuple[SourceFailure, ...] = ()


class SourceError(RuntimeError):
    """A source could not answer: the request failed (``http``) or the reply was unreadable."""

    def __init__(
        self,
        source: str,
        kind: Literal["http", "parse"],
        message: str,
        *,
        status: int | None = None,
        unavailable: bool = False,
    ) -> None:
        super().__init__(f"{source}: {message}")
        self.unavailable = unavailable
        self.source = source
        self.kind: Literal["http", "parse"] = kind
        self.status = status
        self.message = message


# --- text normalisation ---------------------------------------------------------------------


def normalise_doi(value: str | None) -> str | None:
    """``https://doi.org/10.1/ABC`` -> ``10.1/abc``; blank or non-DOI input -> ``None``."""
    if not value:
        return None
    doi = _DOI_PREFIX_RE.sub("", value.strip()).strip().lower()
    return doi if doi.startswith("10.") else None


def normalise_title(title: str) -> str:
    return _NON_ALNUM_RE.sub(" ", html.unescape(title).lower()).strip()


def clean_text(text: str | None) -> str:
    """Drop markup and entities, collapse whitespace."""
    if not text:
        return ""
    return _SPACE_RE.sub(" ", html.unescape(_TAG_RE.sub(" ", html.unescape(text)))).strip()


def clean_abstract(text: str | None) -> str:
    """``clean_text`` plus the leading word ``Abstract`` that Crossref JATS often carries."""
    return _ABSTRACT_LEAD_RE.sub("", clean_text(text), count=1).strip()


def as_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def clamp_limit(limit: int) -> int:
    return max(1, min(int(limit), MAX_LIMIT))


# --- the source interface -------------------------------------------------------------------


class PaperSource(ABC):
    """Base class: client ownership, throttling, request helper and result filtering."""

    name: str = ""
    min_interval_s: float = 0.0  # polite spacing between two requests to the same API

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

    # -- public ------------------------------------------------------------------------------

    def search(
        self,
        query: str,
        *,
        limit: int = DEFAULT_LIMIT,
        since_year: int = DEFAULT_SINCE_YEAR,
        require_abstract: bool = True,
        types: Sequence[str] | None = None,
    ) -> list[Paper]:
        """Return up to ``limit`` papers published in or after ``since_year``.

        ``types`` optionally narrows to publication kinds (``review``, ``meta-analysis``); a source
        that cannot filter by type ignores it.

        Raises ``SourceError`` when the API fails or answers with something unreadable.
        """
        if not query.strip():
            return []
        try:
            papers = self._search(
                query.strip(),
                limit=clamp_limit(limit),
                since_year=int(since_year),
                types=tuple(types or ()),
            )
        except SourceError:
            raise
        except ReplayMiss:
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
        kept = [p for p in papers if p.title and (p.abstract or not require_abstract)]
        return kept[: clamp_limit(limit)]

    # -- for subclasses ----------------------------------------------------------------------

    @abstractmethod
    def _search(
        self, query: str, *, limit: int, since_year: int, types: tuple[str, ...] = ()
    ) -> list[Paper]: ...

    def _headers(self) -> dict[str, str]:
        """Extra headers for every request. Never send contact data."""
        return {}

    def _get(self, url: str, params: Mapping[str, str | int]) -> httpx.Response:
        self._throttle()
        try:
            return request_with_retry(
                self.client,
                "GET",
                url,
                params=dict(params),
                headers=self._headers(),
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

    def _paper(self, **fields: Any) -> Paper:
        """Build a ``Paper`` for this source, normalising the DOI and tidying text."""
        return Paper(
            source=self.name,
            found_by=(self.name,),
            doi=normalise_doi(fields.pop("doi", None)),
            title=clean_text(fields.pop("title", "")),
            abstract=clean_abstract(fields.pop("abstract", "")),
            **fields,
        )


# --- combining sources ----------------------------------------------------------------------


def merge_papers(first: Paper, other: Paper) -> Paper:
    """Combine two records of the same paper. ``first`` wins; gaps are filled from ``other``."""
    updates: dict[str, Any] = {}
    for field in (
        "doi",
        "year",
        "venue",
        "cited_by_count",
        "open_access",
        "citation_percentile",
        "oa_url",
        "license",
    ):
        if getattr(first, field) is None and getattr(other, field) is not None:
            updates[field] = getattr(other, field)
    if not first.abstract and other.abstract:
        updates["abstract"] = other.abstract
    if not first.authors and other.authors:
        updates["authors"] = other.authors
    if not first.url and other.url:
        updates["url"] = other.url
    if other.retracted and not first.retracted:
        updates["retracted"] = True
    elif first.retracted is None and other.retracted is not None:
        updates["retracted"] = other.retracted
    pub_types = tuple(dict.fromkeys((*first.pub_types, *other.pub_types)))
    found_by = tuple(dict.fromkeys((*first.found_by, *other.found_by)))
    return first.model_copy(update={**updates, "pub_types": pub_types, "found_by": found_by})


def dedupe_papers(papers: Sequence[Paper]) -> tuple[Paper, ...]:
    """Merge duplicates by DOI, then by normalised title and year. Order of first sight is kept."""
    merged: dict[str, Paper] = {}
    by_title: dict[str, str] = {}  # title key -> key it was filed under
    for paper in papers:
        key = paper.dedupe_key
        title_key = f"title:{normalise_title(paper.title)}:{paper.year or ''}"
        if key not in merged and title_key in by_title:
            key = by_title[title_key]
        if key in merged:
            merged[key] = merge_papers(merged[key], paper)
        else:
            merged[key] = paper
            by_title.setdefault(title_key, key)
    return tuple(merged.values())


def search_all(
    sources: Sequence[PaperSource],
    query: str,
    *,
    limit: int = DEFAULT_LIMIT,
    since_year: int = DEFAULT_SINCE_YEAR,
    require_abstract: bool = True,
    types: Sequence[str] | None = None,
) -> SearchOutcome:
    """Query every source in order. A failing source is recorded, never fatal."""
    papers: list[Paper] = []
    errors: list[SourceFailure] = []
    for source in sources:
        try:
            papers.extend(
                source.search(
                    query,
                    limit=limit,
                    since_year=since_year,
                    require_abstract=require_abstract,
                    types=types,
                )
            )
        except SourceError as exc:
            errors.append(
                SourceFailure(
                    source=exc.source,
                    query=query,
                    kind=exc.kind,
                    message=exc.message,
                    status=exc.status,
                    unavailable=exc.unavailable,
                )
            )
    return SearchOutcome(papers=dedupe_papers(papers), errors=tuple(errors))
