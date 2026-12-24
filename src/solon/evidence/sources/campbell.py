"""Campbell Collaboration systematic reviews, through Crossref filtered by the journal ISSN.

*Campbell Systematic Reviews* (ISSN 1891-1803, Wiley, open access, CC BY) has no public API of its
own; Crossref carries its abstracts and the licence URL in the metadata, keyless. OpenAlex's
keyless daily budget is too small to rely on, and Europe PMC does not index the journal. Every
non-protocol record is typed ``Systematic Review`` (the journal publishes systematic reviews), so
``metadata_design`` sets the design without a quote. It serves the synthesis track: without
``types`` the source makes no request. No contact e-mail is sent.
"""

from __future__ import annotations

from typing import Any

from solon.evidence.base import Paper
from solon.evidence.sources.crossref import SELECT, URL, CrossrefSource

ISSN = "1891-1803"
SYNTHESIS_TYPES = frozenset({"review", "systematic-review", "meta-analysis"})
NOT_SYNTHESES = ("protocol:", "editorial", "erratum", "correction", "retraction")
GAP_MAP = ("evidence and gap map", "evidence gap map", "gap map")


class CampbellSource(CrossrefSource):
    name = "campbell"

    def _search(
        self, query: str, *, limit: int, since_year: int, types: tuple[str, ...] = ()
    ) -> list[Paper]:
        if not SYNTHESIS_TYPES.intersection(types):  # synthesis track only
            return []
        params = {
            "query": query,
            "rows": limit,
            "filter": f"issn:{ISSN},from-pub-date:{since_year},has-abstract:true",
            "select": SELECT,
        }
        data = self._json(self._get(URL, params))
        papers = [self._to_paper(item) for item in data["message"]["items"]]
        return [p for p in papers if not p.title.lower().startswith(NOT_SYNTHESES)]

    def _to_paper(self, item: dict[str, Any]) -> Paper:
        paper = super()._to_paper(item)
        kind = "Evidence Gap Map" if _is_gap_map(paper.title) else "Systematic Review"
        return paper.model_copy(
            update={
                "pub_types": (*paper.pub_types, kind),
                "open_access": True,
            }
        )


def _is_gap_map(title: str) -> bool:
    lowered = title.lower()
    return any(marker in lowered for marker in GAP_MAP)
