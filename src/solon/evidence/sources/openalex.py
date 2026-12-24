"""OpenAlex works search (keyless). Optional ``OPENALEX_API_KEY``; no e-mail is ever sent."""

from __future__ import annotations

import re
from typing import Any

import httpx

from solon.core.http import HttpError, RateLimited, ReplayMiss
from solon.evidence.base import Paper, PaperSource, SourceError, as_int

URL = "https://api.openalex.org/works"
ID_BATCH = 50
"""OpenAlex accepts at most 50 ids in one ``openalex_id`` filter."""
SELECT = (
    "id,doi,display_name,publication_year,authorships,abstract_inverted_index,"
    "primary_location,cited_by_count,open_access,type,is_retracted,"
    "citation_normalized_percentile,best_oa_location"
)
WORK_TYPES = {"review": "review", "systematic-review": "review", "article": "article"}
"""Our type names -> OpenAlex ``type`` values. Meta-analyses are ``review`` there too."""


def short_id(value: str) -> str:
    """``https://openalex.org/W123`` -> ``W123``."""
    return value.rstrip("/").rsplit("/", 1)[-1]


def _work_path(work: str) -> str:
    """The ``/works/<this>`` segment for an OpenAlex id or a DOI."""
    lowered = work.lower()
    if re.fullmatch(r"w\d+", short_id(lowered)) and "10." not in lowered:
        # (an NBER working-paper DOI such as 10.3386/w24181 also ends in w<digits>)
        return short_id(work).upper()
    return "doi:" + re.sub(r"^(?:https?://)?(?:dx\.)?doi\.org/|^doi:\s*", "", lowered)


def _norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def _family(name: str) -> str:
    """The family name of a display name (its last word), lower case."""
    parts = re.sub(r"[^\w\s-]", " ", name.lower()).split()
    return parts[-1] if parts else ""


def abstract_from_inverted_index(index: dict[str, list[int]] | None) -> str:
    """Rebuild the abstract from OpenAlex's ``{word: [positions]}`` form."""
    if not index:
        return ""
    slots: dict[int, str] = {}
    for word, positions in index.items():
        for position in positions:
            slots[position] = word
    return " ".join(slots[i] for i in sorted(slots))


class OpenAlexSource(PaperSource):
    name = "openalex"
    min_interval_s = 0.1

    def __init__(
        self, client: httpx.Client | None = None, *, api_key: str | None = None, **kwargs: Any
    ) -> None:
        super().__init__(client, **kwargs)
        self._api_key = api_key or None
        self.last_seed_versions = 0

    def _search(
        self, query: str, *, limit: int, since_year: int, types: tuple[str, ...] = ()
    ) -> list[Paper]:
        filters = [f"from_publication_date:{since_year}-01-01", "has_abstract:true"]
        kinds = sorted({WORK_TYPES[t] for t in types if t in WORK_TYPES})
        if kinds:
            filters.append("type:" + "|".join(kinds))
        params: dict[str, str | int] = {
            "search": query,
            "filter": ",".join(filters),
            "per_page": limit,
            "select": SELECT,
        }
        if self._api_key:
            params["api_key"] = self._api_key
        data = self._json(self._get(URL, params))
        return [self._to_paper(item) for item in data["results"]]

    def references(self, work: str, *, limit: int = 40, since_year: int = 2000) -> list[Paper]:
        """Backward snowball: the works ``work`` cites, best cited first, at most ``limit``.

        ``work`` is an OpenAlex id (``W123`` or its URL) or a DOI. One request reads the reference
        list, then one request per 50 ids (at most two, so at most 100 references are looked at)
        fetches the works that have an abstract and were published in or after ``since_year``.
        Raises ``SourceError`` like ``search``.
        """
        try:
            return self._references(work.strip(), limit=max(1, int(limit)), since_year=since_year)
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

    def citing_reviews(
        self,
        work: str,
        *,
        limit: int = 10,
        since_year: int = 2000,
        version_of: tuple[str, str, int | None] | None = None,
        max_versions: int = 2,
    ) -> list[Paper]:
        """Reviews citing ``work`` (an OpenAlex id or a DOI), most cited first, at most ``limit``.

        ``version_of`` = (title, first author, year) of the seed: reviews cite the journal version
        of a working paper, so up to ``max_versions`` other versions of the work are resolved by a
        title search and the ``cites:`` results are unioned (``last_seed_versions`` counts them).

        A DOI is resolved to its OpenAlex id first (``cites:`` takes ids only): one request, then
        one ``cites:<id>,type:review`` request. Raises ``SourceError`` like ``search``."""
        self.last_seed_versions = 0
        try:
            return self._citing_reviews(
                work.strip(),
                limit=max(1, int(limit)),
                since_year=since_year,
                version_of=version_of,
                max_versions=max(0, int(max_versions)),
            )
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

    def _versions(
        self, seed: tuple[str, str, int | None], path: str, *, cap: int, key: dict[str, str | int]
    ) -> list[str]:
        """OpenAlex ids of other versions of the seed work: same title, same first author's family
        name, year within 2 of the seed's. At most ``cap``."""
        title, author, year = seed
        if cap <= 0 or not title.strip():
            return []
        want = _norm_title(title)
        family = _family(author)
        params: dict[str, str | int] = {
            "search": title,
            "per_page": 15,
            "select": "id,display_name,publication_year,authorships",
            **key,
        }
        if year is not None:
            params["filter"] = f"publication_year:{year - 2}-{year + 2}"
        found: list[str] = []
        for item in self._json(self._get(URL, params)).get("results", []):
            wid = short_id(str(item["id"]))
            if wid == path or wid in found or _norm_title(item.get("display_name") or "") != want:
                continue
            first = next(
                (
                    (a.get("author") or {}).get("display_name")
                    for a in item.get("authorships") or []
                ),
                None,
            )
            if family and _family(first or "") != family:
                continue
            found.append(wid)
            if len(found) >= cap:
                break
        return found

    def _citing_reviews(
        self,
        work: str,
        *,
        limit: int,
        since_year: int,
        version_of: tuple[str, str, int | None] | None = None,
        max_versions: int = 2,
    ) -> list[Paper]:
        if not work:
            return []
        key: dict[str, str | int] = {"api_key": self._api_key} if self._api_key else {}
        path = _work_path(work)
        if not re.fullmatch(r"W\d+", path):
            head = self._json(self._get(f"{URL}/{path}", {"select": "id", **key}))
            path = short_id(str(head["id"]))
        ids = [path]
        if version_of is not None:
            extra = self._versions(version_of, path, cap=max_versions, key=key)
            self.last_seed_versions = len(extra)
            ids += extra
        filters = [
            "cites:" + "|".join(ids),
            "type:review",
            f"from_publication_date:{since_year}-01-01",
            "has_abstract:true",
        ]
        query: dict[str, str | int] = {
            "filter": ",".join(filters),
            "sort": "cited_by_count:desc",
            "per_page": limit,
            "select": SELECT,
            **key,
        }
        data = self._json(self._get(URL, query))
        usable = [self._to_paper(item) for item in data["results"]]
        return [p for p in usable if p.title and p.abstract][:limit]

    def _references(self, work: str, *, limit: int, since_year: int) -> list[Paper]:
        if not work:
            return []
        params: dict[str, str | int] = {"select": "id,referenced_works"}
        if self._api_key:
            params["api_key"] = self._api_key
        head = self._json(self._get(f"{URL}/{_work_path(work)}", params))
        ids = [short_id(str(r)) for r in head.get("referenced_works") or []]
        found: list[Paper] = []
        for start in range(0, min(len(ids), 2 * ID_BATCH), ID_BATCH):
            batch = ids[start : start + ID_BATCH]
            filters = [
                "openalex_id:" + "|".join(batch),
                f"from_publication_date:{since_year}-01-01",
                "has_abstract:true",
            ]
            query: dict[str, str | int] = {
                "filter": ",".join(filters),
                "per_page": ID_BATCH,
                "select": SELECT,
            }
            if self._api_key:
                query["api_key"] = self._api_key
            data = self._json(self._get(URL, query))
            found.extend(self._to_paper(item) for item in data["results"])
        usable = [p for p in found if p.title and p.abstract]
        usable.sort(
            key=lambda p: (
                -(p.citation_percentile if p.citation_percentile is not None else -1.0),
                -(p.cited_by_count or 0),
                p.source_id,
            )
        )
        return usable[:limit]

    def _to_paper(self, item: dict[str, Any]) -> Paper:
        authors = tuple(
            name
            for a in item.get("authorships") or []
            if (name := (a.get("author") or {}).get("display_name"))
        )
        location = item.get("primary_location") or {}
        venue = (location.get("source") or {}).get("display_name")
        doi = item.get("doi")
        kind = item.get("type")
        best = item.get("best_oa_location") or {}
        percentile = (item.get("citation_normalized_percentile") or {}).get("value")
        return self._paper(
            source_id=str(item["id"]),
            title=item.get("display_name") or "",
            authors=authors,
            year=as_int(item.get("publication_year")),
            doi=doi,
            url=doi or str(item["id"]),
            abstract=abstract_from_inverted_index(item.get("abstract_inverted_index")),
            venue=venue,
            cited_by_count=as_int(item.get("cited_by_count")),
            open_access=(item.get("open_access") or {}).get("is_oa"),
            pub_types=(kind,) if kind else (),
            retracted=item.get("is_retracted"),
            citation_percentile=percentile if isinstance(percentile, int | float) else None,
            oa_url=best.get("pdf_url") or best.get("landing_page_url"),
            license=best.get("license"),
        )
