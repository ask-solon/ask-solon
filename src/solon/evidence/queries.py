"""The S1 query plan: per sub-question, a query for and against every option, plus one synthesis.

Each planned query carries the ``option_id`` and ``direction`` it looks for and the ``track`` it
belongs to: ``direct`` (primary studies) or ``synthesis`` (reviews and meta-analyses, searched with
the sources' ``types`` filter). ``cap_queries`` keeps the free-API load bounded.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import field_validator

from solon.llm.judging import Reply

Direction = Literal["for", "against"]
DIRECTIONS: tuple[Direction, ...] = ("for", "against")
DIRECT = "direct"
SYNTHESIS = "synthesis"
CLAIM = "claim"
SYNTHESIS_TYPES = ("review", "meta-analysis")
"""``types`` filter of the synthesis track: OpenAlex ``type:review``, PubMed SR and MA types."""


class QuerySpec(Reply):
    query: str
    option_id: str | None = None
    direction: Direction | None = None


class QueriesReply(Reply):
    queries: tuple[QuerySpec, ...]
    synthesis_query: str = ""
    stat_queries: tuple[str, ...] = ()

    @field_validator("queries", mode="before")
    @classmethod
    def _plain_strings(cls, value: object) -> object:
        """Prompt v1 replies listed bare strings; read them as undirected queries."""
        if isinstance(value, (list, tuple)):
            return [{"query": v} if isinstance(v, str) else v for v in value]
        return value


@dataclass(frozen=True)
class PlannedQuery:
    sub_question_id: str
    query: str
    track: str = DIRECT
    option_id: str | None = None
    direction: Direction | None = None

    @property
    def types(self) -> tuple[str, ...]:
        return SYNTHESIS_TYPES if self.track == SYNTHESIS else ()


def missing_coverage(reply: QueriesReply, option_ids: Sequence[str]) -> str | None:
    """A message for the model when a (option, direction) pair or the synthesis query is missing."""
    have = {(q.option_id, q.direction) for q in reply.queries if q.query.strip()}
    lacking = [f"{o}/{d}" for o in option_ids for d in DIRECTIONS if (o, d) not in have]
    if lacking:
        return f"give at least one query for every option and direction; missing: {lacking}"
    if not reply.synthesis_query.strip():
        return "give a synthesis_query (reviews and meta-analyses) for the sub-question"
    return None


def plan_of(
    sub_question_id: str, reply: QueriesReply, option_ids: Sequence[str]
) -> list[PlannedQuery]:
    """The reply as planned queries: directional ones in option order, then the synthesis query."""
    known = set(option_ids)
    planned = [
        PlannedQuery(sub_question_id, q.query.strip(), DIRECT, q.option_id, q.direction)
        for q in reply.queries
        if q.query.strip() and (q.option_id is None or q.option_id in known)
    ]
    planned.sort(
        key=lambda p: (
            option_ids.index(p.option_id) if p.option_id in known else len(option_ids),
            DIRECTIONS.index(p.direction) if p.direction else len(DIRECTIONS),
        )
    )
    if reply.synthesis_query.strip():
        planned.append(PlannedQuery(sub_question_id, reply.synthesis_query.strip(), SYNTHESIS))
    return planned


def dedupe_queries(plan: Sequence[PlannedQuery]) -> list[PlannedQuery]:
    """One lookup per distinct (text, track); the first planned query keeps its labels."""
    seen: dict[tuple[str, str], PlannedQuery] = {}
    for p in plan:
        seen.setdefault((" ".join(p.query.lower().split()), p.track), p)
    return list(seen.values())


def cap_queries(plan: Sequence[PlannedQuery], limit: int) -> tuple[list[PlannedQuery], int]:
    """At most ``limit`` queries, plus how many were cut.

    Synthesis queries go first (one per sub-question, the cheapest way to cover everything), then
    the claim queries (they name the policy and the outcome, so harms are searched too), then
    directional ones by depth within their (sub-question, option, direction) group, so no option
    or direction is starved before another gets a second query.
    """
    if len(plan) <= limit:
        return list(plan), 0
    depth: dict[tuple[str, str | None, str | None], int] = {}
    ranked: list[tuple[tuple[int, int, int], PlannedQuery]] = []
    order = {SYNTHESIS: 0, CLAIM: 1}
    for index, p in enumerate(plan):
        group = (p.sub_question_id, p.option_id, p.direction)
        depth[group] = depth.get(group, -1) + 1
        ranked.append(((order.get(p.track, 2), depth[group], index), p))
    kept = {id(p) for _, p in sorted(ranked, key=lambda t: t[0])[:limit]}
    return [p for p in plan if id(p) in kept], len(plan) - limit
