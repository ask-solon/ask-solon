"""A second company looks at the search queries (``s1_queries_check``): what is not searched for?

The rule, fixed in code: **the checker can add, never remove.** At most ``MAX_ADDED`` queries are
taken, the options in turn; they come on top of ``max_paper_queries``, so the cap cannot cut them.
After that every option must have a query for studies that favour it and one for studies that count
against it, else the stage stops.
"""

from __future__ import annotations

from collections.abc import Sequence

from solon.core.contracts.s00_framing import S0Framing
from solon.core.stage import StageContext, StageError
from solon.evidence.prep import Step, ask_checker, in_turn
from solon.evidence.queries import DIRECT, DIRECTIONS, Direction, PlannedQuery
from solon.llm.judging import Reply

PROMPT_ID = "s1_queries_check"
MAX_ADDED = 6


class AddedQuery(Reply):
    sub_question_id: str
    option_id: str
    direction: Direction
    query: str


class QueriesCheckReply(Reply):
    queries: tuple[AddedQuery, ...] = ()


def _words(text: str) -> str:
    return " ".join(text.lower().split())


def additions(
    plan: Sequence[PlannedQuery],
    reply: QueriesCheckReply,
    option_ids: Sequence[str],
    sub_ids: Sequence[str],
) -> list[PlannedQuery]:
    """The checker's new queries that name a known sub-question and option: first the
    directions an option lacks, then the options in turn."""
    seen = {_words(p.query) for p in plan}
    fresh: list[PlannedQuery] = []
    for q in reply.queries:
        text = _words(q.query)
        if text and text not in seen and q.option_id in option_ids and q.sub_question_id in sub_ids:
            seen.add(text)
            fresh.append(
                PlannedQuery(q.sub_question_id, q.query.strip(), DIRECT, q.option_id, q.direction)
            )
    have = {(p.option_id, p.direction) for p in plan}
    first: list[PlannedQuery] = []
    rest: list[PlannedQuery] = []
    for p in fresh:
        (rest if (p.option_id, p.direction) in have else first).append(p)
        have.add((p.option_id, p.direction))
    had = [p.option_id or "" for p in first]
    return [*first, *in_turn(rest, lambda p: p.option_id or "", had)][:MAX_ADDED]


def second_look(
    ctx: StageContext,
    plan: Sequence[PlannedQuery],
    step: Step,
    s0: S0Framing,
    flags: list[str],
) -> list[PlannedQuery]:
    """The queries to add (flag ``queries_checked:<added>``). Stops the stage when no checker
    leaves every option searched in both directions."""
    option_ids = [o.option_id for o in s0.options]
    sub_ids = [q.sub_question_id for q in s0.sub_questions]
    values = {
        "question": s0.question_neutral or "",
        "options": "\n".join(f"- {o.option_id}: {o.label}" for o in s0.options),
        "sub_questions": "\n".join(f"- {q.sub_question_id}: {q.text}" for q in s0.sub_questions),
        "queries": "\n".join(
            f"- {p.sub_question_id} | {p.option_id or 'all options'} | {p.direction or p.track} | "
            f"{p.query}"
            for p in plan
        ),
        "max_added": MAX_ADDED,
    }

    def check(reply: QueriesCheckReply) -> str | None:
        both = (*plan, *additions(plan, reply, option_ids, sub_ids))
        have = {(p.option_id, p.direction) for p in both}
        gaps = [f"{o}/{d}" for o in option_ids for d in DIRECTIONS if (o, d) not in have]
        return f"no query yet for {gaps}; add one for each" if gaps else None

    reply = ask_checker(ctx, PROMPT_ID, values, step, QueriesCheckReply, flags=flags, check=check)
    if reply is None:
        raise StageError("S1: no usable second look at the search queries")
    added = additions(plan, reply, option_ids, sub_ids)
    flags.append(f"queries_checked:{len(added)}")
    return added
