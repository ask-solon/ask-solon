"""Collapse a working paper and its journal version that carry different DOIs.

``dedupe_papers`` merges by DOI, or by title and the *same* year. An NBER working paper and the
AER article it became have two DOIs and two years, so both reach the screen and count twice. Here
papers with the same normalised title, the same first author (when both name one) and years
within ``MAX_YEAR_GAP`` (when both give one) are one paper. The journal version wins over a
working-paper series; the loser's gaps fill the winner.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from solon.evidence.base import Paper, merge_papers, normalise_title

MAX_YEAR_GAP = 5
MIN_TITLE_WORDS = 4
"""Shorter titles are too generic to match on the title alone."""

_SERIES_RE = re.compile(
    r"working paper|discussion paper|nber|ssrn|repec|cepr|iza\b|preprint|arxiv|research square|"
    r"medrxiv|osf",
    re.IGNORECASE,
)


def is_series(paper: Paper) -> bool:
    """True when the record is a working-paper or preprint series, not a journal."""
    if not paper.venue:
        return True
    if _SERIES_RE.search(paper.venue):
        return True
    return any(_SERIES_RE.search(t) for t in paper.pub_types)


def _surname(paper: Paper) -> str:
    if not paper.authors:
        return ""
    first = paper.authors[0]
    name = first.split(",")[0] if "," in first else first.split()[-1] if first.split() else ""
    return normalise_title(name)


def _same(a: Paper, b: Paper) -> bool:
    title = normalise_title(a.title)
    if title != normalise_title(b.title) or len(title.split()) < MIN_TITLE_WORDS:
        return False
    if a.year is not None and b.year is not None and abs(a.year - b.year) > MAX_YEAR_GAP:
        return False
    sa, sb = _surname(a), _surname(b)
    return not (sa and sb and sa != sb)


def collapse_versions(papers: Sequence[Paper]) -> tuple[tuple[Paper, ...], dict[str, str]]:
    """The papers with working-paper/journal pairs merged, and ``old key -> merged paper's key``.

    Keys are ``Paper.dedupe_key`` (a merge can add a DOI and change it). First-sight order is kept.
    """
    kept: list[Paper] = []
    moved: dict[str, str] = {}
    for paper in papers:
        slot = next((n for n, k in enumerate(kept) if _same(k, paper)), None)
        if slot is None:
            kept.append(paper)
            continue
        old = kept[slot]
        first, second = (paper, old) if is_series(old) and not is_series(paper) else (old, paper)
        merged = merge_papers(first, second)
        kept[slot] = merged
        for key in (old.dedupe_key, paper.dedupe_key):
            moved[key] = merged.dedupe_key
    return tuple(kept), {k: _final(moved, k) for k in moved if _final(moved, k) != k}


def _final(moved: dict[str, str], key: str) -> str:
    seen = {key}
    while key in moved and moved[key] not in seen:
        key = moved[key]
        seen.add(key)
    return key
