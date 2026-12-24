"""PubMed through NCBI E-utilities: ``esearch`` for ids, ``efetch`` for the records.

Keyless, with an optional ``NCBI_API_KEY``; no e-mail is ever sent.
Without a key NCBI allows 3 requests per second; each search makes two. The XML comes from NCBI
and is parsed with the standard library.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET  # noqa: S405 - NCBI is a trusted source
from typing import Any

import httpx

from solon.evidence.base import Paper, PaperSource, SourceError, clean_text, normalise_doi

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
SEARCH_URL = f"{BASE}/esearch.fcgi"
FETCH_URL = f"{BASE}/efetch.fcgi"
TOOL = "solon"
TYPE_TERMS = {
    "review": "systematic review[pt]",
    "systematic-review": "systematic review[pt]",
    "meta-analysis": "meta-analysis[pt]",
}


def _text(node: ET.Element | None) -> str:
    """All text inside an element, including inline markup such as ``<i>`` and ``<sub>``."""
    return clean_text("".join(node.itertext())) if node is not None else ""


def _year(article: ET.Element) -> int | None:
    pub_date = article.find("Journal/JournalIssue/PubDate")
    for text in (
        _text(pub_date.find("Year")) if pub_date is not None else "",
        _text(pub_date.find("MedlineDate"))[:4] if pub_date is not None else "",
        _text(article.find("ArticleDate/Year")),
    ):
        if text.isdigit() and len(text) == 4:
            return int(text)
    return None


def _abstract(article: ET.Element) -> str:
    parts = []
    for node in article.findall("Abstract/AbstractText"):
        label = node.get("Label")
        body = _text(node)
        if body:
            parts.append(f"{label.capitalize()}: {body}" if label else body)
    return " ".join(parts)


def _authors(article: ET.Element) -> tuple[str, ...]:
    names = []
    for author in article.findall("AuthorList/Author"):
        collective = _text(author.find("CollectiveName"))
        personal = f"{_text(author.find('ForeName'))} {_text(author.find('LastName'))}".strip()
        if collective or personal:
            names.append(collective or personal)
    return tuple(names)


def _pub_types(article: ET.Element) -> tuple[str, ...]:
    nodes = article.findall("PublicationTypeList/PublicationType")
    return tuple(t for n in nodes if (t := _text(n)))


def parse_articles(xml_text: str) -> list[dict[str, Any]]:
    """Parse an ``efetch`` PubmedArticleSet into plain dicts, in document order."""
    try:
        root = ET.fromstring(xml_text)  # noqa: S314
    except ET.ParseError as exc:
        raise SourceError("pubmed", "parse", f"reply is not XML ({exc})") from exc
    records = []
    for entry in root.findall("PubmedArticle"):
        citation = entry.find("MedlineCitation")
        article = citation.find("Article") if citation is not None else None
        if citation is None or article is None:
            continue
        doi = next(
            (
                _text(i)
                for i in entry.findall("PubmedData/ArticleIdList/ArticleId")
                if i.get("IdType") == "doi"
            ),
            None,
        )
        records.append(
            {
                "pmid": _text(citation.find("PMID")),
                "title": _text(article.find("ArticleTitle")),
                "abstract": _abstract(article),
                "authors": _authors(article),
                "year": _year(article),
                "doi": normalise_doi(doi),
                "venue": _text(article.find("Journal/Title")) or None,
                "pub_types": _pub_types(article),
            }
        )
    return records


class PubMedSource(PaperSource):
    name = "pubmed"
    min_interval_s = 0.34

    def __init__(
        self, client: httpx.Client | None = None, *, api_key: str | None = None, **kwargs: Any
    ) -> None:
        super().__init__(client, **kwargs)
        self._api_key = api_key or None
        if self._api_key:
            self.min_interval_s = 0.11  # 10 requests per second with a key

    def _search(
        self, query: str, *, limit: int, since_year: int, types: tuple[str, ...] = ()
    ) -> list[Paper]:
        identity: dict[str, str | int] = {"tool": TOOL}
        if self._api_key:
            identity["api_key"] = self._api_key
        terms = list(dict.fromkeys(TYPE_TERMS[t] for t in types if t in TYPE_TERMS))
        type_clause = f" AND ({' OR '.join(terms)})" if terms else ""
        found = self._json(
            self._get(
                SEARCH_URL,
                {
                    **identity,
                    "db": "pubmed",
                    "term": (
                        f"({query}) AND hasabstract[text] AND {since_year}:3000[dp]{type_clause}"
                    ),
                    "retmax": limit,
                    "retmode": "json",
                    "sort": "relevance",
                },
            )
        )
        ids = [str(i) for i in found["esearchresult"]["idlist"]]
        if not ids:
            return []
        fetched = self._get(
            FETCH_URL,
            {**identity, "db": "pubmed", "id": ",".join(ids), "retmode": "xml"},
        )
        by_pmid = {r["pmid"]: r for r in parse_articles(fetched.text)}
        return [self._to_paper(by_pmid[i]) for i in ids if i in by_pmid]

    def _to_paper(self, record: dict[str, Any]) -> Paper:
        pmid = record["pmid"]
        return self._paper(
            source_id=pmid,
            title=record["title"],
            authors=record["authors"],
            year=record["year"],
            doi=record["doi"],
            url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            abstract=record["abstract"],
            venue=record["venue"],
            pub_types=record["pub_types"],
        )
