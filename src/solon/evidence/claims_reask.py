"""the second ``s1_outcomes`` re-ask, allowed only after a hard error.

``gates.judges.ask`` re-asks once when the check fails. Now, when the first reply or the re-ask hit a
hard error (a reply that does not parse, or one with bad ids or keys), one more re-ask is sent,
the conversation carrying both rejected replies, so there are at most 2 re-asks in all. A plan
whose replies were all soft keeps the single re-ask."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from solon.core.stage import StageContext
from solon.evidence.outcomes import ClaimsReply
from solon.llm import LLMError, LLMRequest, Message, StructuredError, load_prompt, structured_call
from solon.llm.judging import RETRY_ATTEMPT, SERVICE, ReplyRejected

SECOND_REASK_ATTEMPT = RETRY_ATTEMPT + 1
PROMPT_ID = "s1_outcomes"


@dataclass(frozen=True)
class Asked:
    """One checked reply: its JSON as the model is shown it, the problem, and whether the
    problem is hard (no plan can be built from the reply)."""

    text: str
    problem: str
    hard: bool


AGAIN = "Reply again with only the corrected JSON object, nothing else."
"""The closing line of every re-ask (as ``gates.judges.ask`` and ``structured_call`` word it)."""


def _rejected(problem: str) -> str:
    return f"That reply was rejected: {problem}\n{AGAIN}"


def _invalid(error: str) -> str:
    return f"That reply was not valid: {error}\n{AGAIN}"


def second_turns(asked: Sequence[Asked], exc: StructuredError) -> tuple[Message, ...] | None:
    """The turns after the prompt for the second re-ask, or None when it is not allowed: only
    after a hard error in the first reply or the re-ask, and only once the re-ask was spent."""
    turns: list[Message] = []
    if exc.empty and not asked:
        # D33c: the call came back empty twice (no reply to show): the second re-ask is the same
        # prompt once more, counted as a hard error
        return ()
    if exc.empty and len(asked) == 1:
        # the re-ask came back empty: show only the first reply and its problem
        return (
            Message(role="assistant", content=asked[0].text),
            Message(role="user", content=_rejected(asked[0].problem)),
        )
    if len(asked) == 1 and not isinstance(exc, ReplyRejected):
        # the re-ask's reply did not parse (hard): show it with its parse error
        turns += [Message(role="assistant", content=asked[0].text)]
        turns += [Message(role="user", content=_rejected(asked[0].problem))]
        turns += [Message(role="assistant", content=exc.text)]
        turns += [Message(role="user", content=_invalid(exc.errors))]
        return tuple(turns)
    if len(asked) == 2 and isinstance(exc, ReplyRejected) and any(a.hard for a in asked):
        for a in asked:
            turns += [Message(role="assistant", content=a.text)]
            turns += [Message(role="user", content=_rejected(a.problem))]
        return tuple(turns)
    return None


def reask_again(
    ctx: StageContext,
    values: Mapping[str, object],
    model_id: str,
    turns: Sequence[Message],
    check: Callable[[ClaimsReply], str | None],
) -> ClaimsReply | None:
    """The second re-ask (attempt ``SECOND_REASK_ATTEMPT``, plus its JSON repair). Its reply when
    it passes ``check``, else None (``check`` records a parsed reply for soft mode)."""
    prompt = load_prompt(PROMPT_ID).render(values)
    request = LLMRequest(
        task=prompt.task,
        model=model_id,
        messages=(Message(role="user", content=prompt.text), *turns),
        temperature=0.0,
        attempt=SECOND_REASK_ATTEMPT,
    )
    try:
        value = structured_call(SERVICE.completer(ctx, prompt=prompt.ref), request, ClaimsReply)
    except LLMError:
        return None
    return value.value if check(value.value) is None else None
