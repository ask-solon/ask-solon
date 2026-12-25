"""A second company reads the country cases (``s1_cases_check``).

A case is a statement the twelve AIs read, not a question put to the studies, so here the rule is
the other way round: **only what two companies read the same way counts.** Fixed in code:

* the checker finds the summary wrong or slanted: the case is left out;
* the two read the outcome differently: it is ``unclear`` when one of them says so, else ``mixed``,
  and the case supports no option;
* they agree on the outcome but not on the option it supports: it supports none;
* a case only the checker names (at most ``MAX_ADDED``) is read by the writer's company in the same
  way, before it counts.

Without a usable second reading there are no cases, for any option.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from pydantic import field_validator

from solon.core.contracts.s01_evidence import CaseOutcome
from solon.core.stage import StageContext
from solon.evidence.case_entry import CaseEntry
from solon.evidence.prep import Step, ask_checker
from solon.llm.judging import Reply

PROMPT_ID = "s1_cases_check"
MAX_ADDED = 2


def _none_word(value: object) -> object:
    return None if str(value).strip().lower() in ("", "none", "null") else value


class Reading(Reply):
    case: str
    fair: bool
    outcome: CaseOutcome
    supports: str | None = None

    _none = field_validator("supports", mode="before")(_none_word)


class OptionReading(Reading):
    """With ``argument_studies``: the option the measure is an example of."""

    option: str | None

    _no_option = field_validator("option", mode="before")(_none_word)


class CasesCheckReply(Reply):
    readings: tuple[Reading, ...] = ()
    missing: tuple[CaseEntry, ...] = ()


class OptionsCheckReply(Reply):
    readings: tuple[OptionReading, ...] = ()
    missing: tuple[CaseEntry, ...] = ()


def _line(key: str, e: CaseEntry) -> str:
    return (
        f"- {key} | {e.country} | {e.period} | {e.policy} | sources {', '.join(e.evidence_ids)} | "
        f"{e.outcome_summary}"
    )


def no_example(entry: CaseEntry, reading: Reading) -> bool:
    """Writer and checker both see an example of no option. One alone is not enough: a checker
    called a sales ban for teenagers no example of a sales ban for a generation."""
    return (
        isinstance(reading, OptionReading)
        and reading.option is None
        and entry.policy_option is None
    )


def settled(entry: CaseEntry, reading: Reading) -> CaseEntry | None:
    """The case after both readings (rule above); None when it is left out."""
    if not reading.fair or no_example(entry, reading):
        return None
    if reading.outcome != entry.outcome:
        unsure = CaseOutcome.UNCLEAR in (reading.outcome, entry.outcome)
        outcome = CaseOutcome.UNCLEAR if unsure else CaseOutcome.MIXED
        return entry.model_copy(
            update={"outcome": outcome, "supports": None, "supports_reason": ""}
        )
    if reading.supports != entry.supports:
        return entry.model_copy(update={"supports": None, "supports_reason": ""})
    return entry


def second_look(
    ctx: StageContext,
    entries: Sequence[CaseEntry],
    step: Step,
    values: dict[str, Any],
    problem: Callable[[Sequence[CaseEntry]], str | None],
    same: Callable[[CaseEntry, CaseEntry], bool],
    flags: list[str],
    studies: bool = False,
) -> list[CaseEntry]:
    """``entries`` as two companies read them, then the checker's own (flags
    ``cases_checked:<added>``, ``case_disputed:<country>``, ``cases_unchecked``). ``values`` holds
    the question, the options and the evidence; ``problem`` is the check every case
    must pass, ``same`` says whether two entries are one case. With ``studies`` a case that is no
    example of an option for writer and reader goes (``case_dropped:no_option:<country>``)."""
    model = OptionsCheckReply if studies else CasesCheckReply

    def read(
        step: Step, listed: Sequence[CaseEntry], may_add: int
    ) -> CasesCheckReply | OptionsCheckReply | None:
        keys = [f"c{n}" for n in range(1, len(listed) + 1)]

        def check(reply: CasesCheckReply | OptionsCheckReply) -> str | None:
            unread = sorted(set(keys) - {r.case for r in reply.readings})
            if unread:
                return f"give a reading for every listed case; missing: {unread}"
            return problem(reply.missing[:may_add])

        lines = [_line(k, e) for k, e in zip(keys, listed, strict=True)]
        asked = {**values, "cases": "\n".join(lines) or "(none)", "max_added": may_add}
        return ask_checker(ctx, PROMPT_ID, asked, step, model, flags=flags, check=check)

    def both(
        listed: Sequence[CaseEntry], reply: CasesCheckReply | OptionsCheckReply
    ) -> list[CaseEntry]:
        by_key = {r.case: r for r in reversed(reply.readings)}
        out: list[CaseEntry] = []
        for n, entry in enumerate(listed, start=1):
            seen = settled(entry, reading := by_key[f"c{n}"])
            if no_example(entry, reading):
                flags.append(f"case_dropped:no_option:{entry.country}")
            elif seen is not entry:
                flags.append(f"case_disputed:{entry.country}")
            if seen is not None:
                out.append(seen)
        return out

    first = read(step, entries, MAX_ADDED)
    if first is None:
        flags.append("cases_unchecked")
        return []
    kept = both(entries, first)
    own: list[CaseEntry] = []
    for e in first.missing[:MAX_ADDED]:
        if e.enacted and not any(same(e, known) for known in (*entries, *own)):
            own.append(e)  # one on the list was read already, also when it was left out
    if own:
        checker, other = step.checkers
        second = read(Step(checker, (step.writer, step.spare), other), own, 0)
        own = both(own, second) if second is not None else []
    flags.append(f"cases_checked:{len(own)}")
    return [*kept, *own]
