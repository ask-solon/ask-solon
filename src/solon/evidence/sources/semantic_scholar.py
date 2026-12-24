"""Semantic Scholar Graph API. Off by default: its API licence is non-commercial.

``default_paper_sources`` wires it only when ``[s1_evidence] semantic_scholar`` is true in
gates.toml AND ``S2_API_KEY`` is set. The key is passed in by the caller and only ever sent as
a header. No contact e-mail is sent.
"""

from __future__ import annotations

from typing import Any

from solon.evidence.base import Paper, PaperSource, as_int

URL = "https://api.semanticscholar.org/graph/v1/paper/search"
PUBLICATION_TYPES = {
    "review": "Review",
    "systematic-review": "Review",
    "meta-analysis": "MetaAnalysis",
}
FIELDS = (
    "title,abstract,url,authors,year,externalIds,venue,citationCount,isOpenAccess,publicationTypes"
)


class SemanticScholarSource(PaperSource):
    name = "semantic_scholar"
    min_interval_s = 1.0  # the documented limit is 1 request per second, with or without a key

    def __init__(self, *args: Any, api_key: str | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.api_key = api_key or None

    def _headers(self) -> dict[str, str]:
        headers = {}
        if self.api_key:
            headers["x-api-key"] = self.api_key
        return headers

    def _search(
        self, query: str, *, limit: int, since_year: int, types: tuple[str, ...] = ()
    ) -> list[Paper]:
        params: dict[str, str | int] = {
            "query": query,
            "limit": limit,
            "fields": FIELDS,
            "year": f"{since_year}-",
        }
        kinds = sorted({PUBLICATION_TYPES[t] for t in types if t in PUBLICATION_TYPES})
        if kinds:
            params["publicationTypes"] = ",".join(kinds)
        data = self._json(self._get(URL, params))
        return [self._to_paper(item) for item in data.get("data") or []]

    def _to_paper(self, item: dict[str, Any]) -> Paper:
        ids = item.get("externalIds") or {}
        paper_id = str(item["paperId"])
        return self._paper(
            source_id=paper_id,
            title=item.get("title") or "",
            authors=tuple(n for a in item.get("authors") or [] if (n := a.get("name"))),
            year=as_int(item.get("year")),
            doi=ids.get("DOI"),
            url=item.get("url") or f"https://www.semanticscholar.org/paper/{paper_id}",
            abstract=item.get("abstract") or "",
            venue=item.get("venue") or None,
            cited_by_count=as_int(item.get("citationCount")),
            open_access=item.get("isOpenAccess"),
            pub_types=tuple(item.get("publicationTypes") or ()),
        )
