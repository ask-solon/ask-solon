"""Europe PMC REST search (keyless; no contact parameter is ever sent).

Metadata is CC licensed and the index carries abstracts that OpenAlex lacks (Elsevier, Springer).
It serves the synthesis track: without ``types`` the source makes no request. ``types`` maps to
the ``PUB_TYPE`` field (systematic review, meta-analysis). Documentation:
https://europepmc.org/RestfulWebService
"""

from __future__ import annotations

from typing import Any

from solon.evidence.base import Paper, PaperSource, as_int

URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
TYPE_TERMS = {
    "review": "systematic review",
    "systematic-review": "systematic review",
    "meta-analysis": "meta-analysis",
}
RETRACTION_TYPES = frozenset({"retracted publication", "retraction of publication"})


def _licence(value: Any) -> str | None:
    """``cc by`` -> ``cc-by`` (the form OpenAlex uses)."""
    text = str(value or "").strip().lower().replace(" ", "-")
    return text or None


def _authors(record: dict[str, Any]) -> tuple[str, ...]:
    listed = (record.get("authorList") or {}).get("author") or []
    names = [str(a.get("fullName")) for a in listed if a.get("fullName")]
    if names:
        return tuple(names)
    text = str(record.get("authorString") or "").strip().rstrip(".")
    return tuple(n.strip() for n in text.split(",") if n.strip())


def _oa_url(record: dict[str, Any]) -> str | None:
    entries = (record.get("fullTextUrlList") or {}).get("fullTextUrl") or []
    free = [e for e in entries if e.get("availabilityCode") in ("OA", "F") and e.get("url")]
    return str(free[0]["url"]) if free else None


class EuropePMCSource(PaperSource):
    name = "europepmc"
    min_interval_s = 0.15  # about 10 requests per second per IP is the reported ceiling

    def _search(
        self, query: str, *, limit: int, since_year: int, types: tuple[str, ...] = ()
    ) -> list[Paper]:
        terms = list(dict.fromkeys(TYPE_TERMS[t] for t in types if t in TYPE_TERMS))
        if not terms:  # synthesis track only: no typed query, no request
            return []
        kinds = " OR ".join(f'PUB_TYPE:"{t}"' for t in terms)
        data = self._json(
            self._get(
                URL,
                {
                    "query": (
                        f"({query}) AND ({kinds}) AND HAS_ABSTRACT:y "
                        f"AND FIRST_PDATE:[{since_year}-01-01 TO 3000-12-31]"
                    ),
                    "format": "json",
                    "resultType": "core",
                    "pageSize": limit,
                },
            )
        )
        return [self._to_paper(r) for r in data["resultList"]["result"]]

    def _to_paper(self, record: dict[str, Any]) -> Paper:
        pmid, pmcid = record.get("pmid"), record.get("pmcid")
        ident = str(record.get("id") or pmid or pmcid or "")
        kinds = tuple(str(t) for t in (record.get("pubTypeList") or {}).get("pubType") or [] if t)
        retracted = any(t.lower() in RETRACTION_TYPES for t in kinds)
        journal = (record.get("journalInfo") or {}).get("journal") or {}
        flag = record.get("isOpenAccess")
        return self._paper(
            source_id=str(pmid or pmcid or ident),
            title=record.get("title") or "",
            authors=_authors(record),
            year=as_int(record.get("pubYear")),
            doi=record.get("doi"),
            url=f"https://europepmc.org/article/{record.get('source') or 'MED'}/{ident}",
            abstract=record.get("abstractText") or "",
            venue=journal.get("title") or None,
            cited_by_count=as_int(record.get("citedByCount")),
            open_access={"Y": True, "N": False}.get(str(flag)) if flag else None,
            pub_types=kinds,
            retracted=True if retracted else None,
            oa_url=_oa_url(record),
            license=_licence(record.get("license")),
        )
