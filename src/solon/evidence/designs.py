"""Study-design vocabulary (): free-text designs mapped onto the names the body code uses.

The grader may answer with any string (``panel_data_analysis``, ``longitudinal_survey``). A design
outside ``bodies.EFFECT_DESIGNS`` leaves an item out of every body with no flag, so the item build
stores the canonical name and keeps the grader's words in ``design_raw``. Only generic design words
are listed here, never a topic's vocabulary.

``design_out_flags`` names the items that still sit outside the vocabulary (``other``, ``unclear``)
although a checked claim tag points at them."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from solon.core.contracts.s01_evidence import EvidenceItem

CANONICAL = frozenset(
    {
        "rct",
        "systematic_review",
        "meta_analysis",
        "quasi_experimental",
        "cohort",
        "cross_sectional",
        "modelling",
        "measurement",
        "cost_accounting",
        "case_study",
        "qualitative",
        "review",
        "statistic",
        "other",
        "unclear",
        "unknown",
    }
)
"""Names ``normalise_design`` returns. ``cost_accounting`` is ex-post cost accounting (actual
budgets, built costs); ``review`` is a narrative or overview piece."""
OUTSIDE = frozenset({"other", "unclear"})
CHECKED = frozenset({"agreed", "tiebreak"})

_WORD = re.compile(r"[a-z0-9]+")


def _words(text: str) -> tuple[str, ...]:
    return tuple(_WORD.findall(text.lower().replace("_", " ")))


def _has(joined: str, *stems: str) -> bool:
    return any(s in joined for s in stems)


def normalise_design(text: str | None) -> str:
    """The canonical design for a grader's free-text ``text`` (``other`` when nothing fits)."""
    words = _words(text or "")
    if not words:
        return "unknown"
    joined = " ".join(words)
    wordset = set(words)
    underscored = "_".join(words)
    if underscored in CANONICAL:
        return underscored
    if _has(joined, "systematic") and _has(joined, "review", "literature", "overview"):
        return "systematic_review"
    if "meta" in wordset and _has(joined, "analy", "regression") or "metaanalysis" in wordset:
        return "meta_analysis"
    if _has(joined, "review", "overview", "narrative", "synthesis of"):
        return "review"
    if _has(joined, "randomi") or "rct" in wordset or "rcts" in wordset:
        return "rct"
    if (
        _has(joined, "quasi", "difference in difference", "diff in diff", "discontinuity")
        or _has(joined, "synthetic control", "instrumental variable", "event study")
        or _has(joined, "natural experiment", "fixed effect", "panel")
        or wordset & {"did", "rdd", "iv", "trial", "trials", "experiment", "experimental"}
    ):
        return "quasi_experimental"
    if _has(joined, "case study", "case studies", "case report", "case series"):
        return "case_study"
    if _has(joined, "qualitative", "thematic", "interview", "focus group", "ethnograph"):
        return "qualitative"
    if _has(joined, "content analysis", "discourse", "grounded theory"):
        return "qualitative"
    if _has(joined, "cost") and _has(joined, "account", "ex post", "audit", "outturn", "actual"):
        return "cost_accounting"
    if _has(joined, "model", "simulat", "forecast", "projection", "equilibrium", "scenario"):
        return "modelling"
    if _has(joined, "theoretical", "microsim"):
        return "modelling"
    if _has(joined, "cohort", "longitudinal", "observational", "prospective", "retrospective"):
        return "cohort"
    if _has(joined, "case control", "time series", "econometric", "regression", "register"):
        return "cohort"
    if _has(joined, "cross section", "survey", "questionnaire", "poll"):
        return "cross_sectional"
    if "statistic" in joined or "statistics" in wordset:
        return "statistic"
    return "other"


def design_raw_of(raw: str | None, canonical: str) -> str | None:
    """The grader's words when normalising changed them, else None."""
    text = (raw or "").strip()
    return text if text and text != canonical else None


def design_out_flags(items: Iterable[EvidenceItem]) -> tuple[str, ...]:
    """``design_out:<n>`` for items whose design is still ``other`` or ``unclear`` and that carry a
    checked claim tag (agreed or tie-break): they cannot key a body for want of a design."""
    n = sum(
        1
        for i in items
        if i.design in OUTSIDE and any(s in CHECKED for s in i.claim_status.values())
    )
    return (f"design_out:{n}",) if n else ()


def mapping_table(raws: Sequence[str]) -> list[tuple[str, str, int]]:
    """``(raw, canonical, count)`` rows, most frequent first, for the report."""
    counts: dict[str, int] = {}
    for r in raws:
        counts[r] = counts.get(r, 0) + 1
    rows = [(r, normalise_design(r), n) for r, n in counts.items()]
    return sorted(rows, key=lambda t: (-t[2], t[0]))
