"""Crossref works search (keyless, no contact e-mail sent; the public pool is enough)."""

from __future__ import annotations

from typing import Any

from solon.evidence.base import Paper, PaperSource, as_int

URL = "https://api.crossref.org/works"
SELECT = (
    "DOI,title,author,abstract,issued,container-title,URL,type,is-referenced-by-count,"
    "license,update-to,updated-by"
)


def _year(item: dict[str, Any]) -> int | None:
    for key in ("issued", "published", "created"):
        parts = (item.get(key) or {}).get("date-parts") or [[None]]
        year = as_int(parts[0][0]) if parts[0] else None
        if year:
            return year
    return None


def _is_retraction(item: dict[str, Any]) -> bool:
    """True when the record is retracted (``updated-by``) or is itself a retraction notice."""
    notices = [*(item.get("updated-by") or []), *(item.get("update-to") or [])]
    return any(str(n.get("type", "")).lower() == "retraction" for n in notices)


def _licence(item: dict[str, Any]) -> str | None:
    urls = [str(entry["URL"]) for entry in item.get("license") or [] if entry.get("URL")]
    return urls[0] if urls else None


def _author_name(author: dict[str, Any]) -> str:
    given, family = author.get("given", ""), author.get("family", "")
    return f"{given} {family}".strip() or author.get("name", "")


class CrossrefSource(PaperSource):
    name = "crossref"
    min_interval_s = 0.1

    def _search(
        self, query: str, *, limit: int, since_year: int, types: tuple[str, ...] = ()
    ) -> list[Paper]:
        # Crossref has no review / meta-analysis type, so ``types`` is ignored here.
        params = {
            "query": query,
            "rows": limit,
            "filter": f"from-pub-date:{since_year},has-abstract:true",
            "select": SELECT,
        }
        data = self._json(self._get(URL, params))
        return [self._to_paper(item) for item in data["message"]["items"]]

    def _to_paper(self, item: dict[str, Any]) -> Paper:
        titles = item.get("title") or [""]
        venues = item.get("container-title") or []
        kind = item.get("type")
        doi = item.get("DOI")
        return self._paper(
            source_id=str(doi),
            title=titles[0],
            authors=tuple(n for a in item.get("author") or [] if (n := _author_name(a))),
            year=_year(item),
            doi=doi,
            url=item.get("URL") or (f"https://doi.org/{doi}" if doi else ""),
            abstract=item.get("abstract", ""),
            venue=venues[0] if venues else None,
            cited_by_count=as_int(item.get("is-referenced-by-count")),
            pub_types=(kind,) if kind else (),
            retracted=True if _is_retraction(item) else None,
            license=_licence(item),
        )
