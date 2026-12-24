"""Evidence gathering: scholarly paper sources and statistics sources."""

from solon.evidence.base import (
    Paper,
    PaperSource,
    SearchOutcome,
    SourceError,
    SourceFailure,
    dedupe_papers,
    search_all,
)
from solon.evidence.stats import (
    StatIndicator,
    StatPoint,
    StatSearchOutcome,
    StatSeries,
    StatSource,
    search_stats,
)

__all__ = [
    "Paper",
    "PaperSource",
    "SearchOutcome",
    "SourceError",
    "SourceFailure",
    "StatIndicator",
    "StatPoint",
    "StatSearchOutcome",
    "StatSeries",
    "StatSource",
    "dedupe_papers",
    "search_all",
    "search_stats",
]
