"""Synthesis-track recall: spot a synthesis search with nothing on topic, and name its fallback.

The synthesis track searches reviews and meta-analyses with the sources' ``types`` filter. ``core_phrase`` takes the topic words out of the query and
``on_topic`` checks a paper's title and abstract for them; the stage re-runs the query without the
filter, with the phrase quoted, when too few hits pass."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from solon.evidence.base import Paper
from solon.evidence.stats import query_words

GENERIC_WORDS = frozenset(
    {
        "systematic", "review", "reviews", "meta", "analysis", "analyses", "metaanalysis",
        "effect", "effects", "impact", "impacts", "evidence", "studies", "study", "literature",
        "policy", "policies", "regulation", "regulations", "outcome", "outcomes", "empirical",
        "overview", "scoping", "narrative", "evaluation", "assessment", "synthesis", "research",
    }
)  # fmt: skip
MAX_CORE_WORDS = 2


def core_terms(query: str) -> tuple[str, ...]:
    """The first ``MAX_CORE_WORDS`` topic words of ``query``; generic words are skipped."""
    words = [w for w in query_words(query) if w not in GENERIC_WORDS]
    return tuple(words[:MAX_CORE_WORDS])


def core_phrase(query: str) -> str:
    terms = core_terms(query)
    return f'"{" ".join(terms)}"' if terms else ""


def on_topic(paper: Paper, terms: Sequence[str]) -> bool:
    """``True`` when every core term appears in the paper's title or abstract."""
    if not terms:
        return False
    text = f"{paper.title} {paper.abstract}".lower()
    return all(t in text for t in terms)


def count_on_topic(papers: Iterable[Paper], terms: Sequence[str]) -> int:
    return sum(1 for p in papers if on_topic(p, terms))
