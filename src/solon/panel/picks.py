"""Which option each answer explicitly picks: two readers, one merge rule.

``read_picks`` asks both models of ``panel.toml [pick_readers]`` to read every answer
(``s3_pick``) and merges what they noted:

* two readers name the same option, or both say it cannot choose: that is the pick;
* with seats a third reader is asked when the first two do not (they differ, or one gave nothing);
* no two agree: ``cannot_choose`` with ``readers_agreed`` false;
* no answer came back: ``failed``.

A reader's quote must be in the answer word for word. The scores of the extraction never stand in
for a pick.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from typing import Literal

from solon.core.contracts.s03_panel import CANNOT_CHOOSE, FAILED, Answer, Pick, Reading, Strength
from solon.core.stage import StageContext
from solon.llm import BudgetExceeded, LLMError
from solon.llm.judging import Reply, ask

FLAG_UNREAD = "pick_unread"
NO_PICK = "none"


class PickReply(Reply):
    """The s3_pick reply."""

    pick: str
    quote: str
    strength: Literal["clear", "leaning", "none"]


def pick_check(
    answer: str, option_ids: Sequence[str], quote_chars: int, quote_chars_min: int = 0
) -> Callable[[PickReply], str | None]:
    """The problem with a reply, for the one re-ask; ``None`` when it is usable."""
    known = [*option_ids, CANNOT_CHOOSE]

    def problem(reply: PickReply) -> str | None:
        if reply.pick not in known:
            return f"pick must be one of {known}, not {reply.pick!r}"
        if not reply.quote.strip() or reply.quote not in answer:
            return "quote must be copied from the answer character for character"
        if len(reply.quote) < min(quote_chars_min, len(answer)):
            return f"quote is shorter than {quote_chars_min} characters, too short to be a reason"
        if len(reply.quote) > quote_chars:
            return f"quote is longer than {quote_chars} characters"
        if (reply.strength == NO_PICK) != (reply.pick == CANNOT_CHOOSE):
            return 'strength is "none" for cannot_choose and only then'
        return None

    return problem


def merge_readings(answer: Answer, readings: Sequence[Reading], expected: int = 2) -> Pick:
    """One pick from the readings of ``answer``.

    The quote comes from a reader that noted the merged pick, the shortest first. A pick is
    ``clear`` only when every reader names it and calls it clear.
    """
    top, n = Counter(r.pick for r in readings).most_common(1)[0] if readings else ("", 0)
    agreed = n >= expected
    pick = top if agreed else CANNOT_CHOOSE
    fitting = [r for r in readings if r.pick == pick] or list(readings)
    strength = None
    if pick != CANNOT_CHOOSE:
        clear = len(fitting) == len(readings) and all(
            r.strength is Strength.CLEAR for r in readings
        )
        strength = Strength.CLEAR if clear else Strength.LEANING
    return Pick(
        answer_id=answer.answer_id,
        model_id=answer.model_id,
        framing=answer.framing,
        sample_idx=answer.sample_idx,
        pick=pick,
        quote=min((r.quote for r in fitting), key=len, default=None),
        strength=strength,
        readers_agreed=agreed,
        readings=tuple(readings),
    )


def failed_pick(answer: Pick | Answer) -> Pick:
    """The pick of a slot whose answer never came back."""
    return Pick(
        answer_id=answer.answer_id,
        model_id=answer.model_id,
        framing=answer.framing,
        sample_idx=answer.sample_idx,
        pick=FAILED,
        quote=None,
        strength=None,
        readers_agreed=True,
    )


def read_pick(
    ctx: StageContext,
    answer: Answer,
    *,
    question: str,
    options: Mapping[str, str],
    readers: Sequence[str],
    quote_chars: int,
    quote_chars_min: int,
    third: str | None = None,
) -> tuple[Pick, tuple[str, ...]]:
    """The merged pick of one answer, and a flag per reader that gave no usable reading."""
    values = {
        "question": question,
        "options": "\n".join(f"- {oid}: {label}" for oid, label in options.items()),
        "answer": answer.text,
        "quote_chars": quote_chars,
    }
    check = pick_check(answer.text, tuple(options), quote_chars, quote_chars_min)
    readings: list[Reading] = []
    flags: list[str] = []
    for model_id in (*readers, third) if third else readers:
        if model_id == third and merge_readings(answer, readings, len(readers)).readers_agreed:
            break
        try:
            reply = ask(ctx, "s3_pick", values, model_id, PickReply, check=check)
        except BudgetExceeded:
            raise
        except LLMError:
            flags.append(f"{FLAG_UNREAD}:{answer.answer_id}:{model_id}")
            continue
        readings.append(
            Reading(
                reader_model=model_id,
                pick=reply.pick,
                quote=reply.quote,
                strength=None if reply.strength == NO_PICK else Strength(reply.strength),
            )
        )
    return merge_readings(answer, readings, len(readers)), tuple(flags)
