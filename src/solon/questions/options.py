"""The options of a question: the rule for them, and the look of a second company.

Until 2026-12-24 the writer aimed for three options and one model alone wrote them. A yearly wealth
tax then stood beside a yearly tax on unrealised gains: a listener cannot expect the second, and it
splits the people who say yes, so a majority can be lost by the way we cut the options.

A third needs a
place in the public debate, must be clear to a listener, and may not be a part of one of the two
sides. The writer gives its case for a third, and a model of another company, picked by the question
id, checks it (``s0_options_check``). The checker

* may object to a third option, or to unclear or one-sided wording: the writer writes them once
  more, with the objection. If the checker still objects to the third, two options stay;
* may add up to ``MAX_ADDED`` sub-questions, and never removes one.

A third option refused twice stays refused, also when the question is drafted again.

Every version is kept with the writer's case and the checker's words (``S0Framing.options_check``)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from pydantic import Field

from solon.core.contracts.s00_framing import (
    Option,
    OptionDoubt,
    OptionsLook,
    SubQuestion,
    Tension,
    ThirdFault,
)
from solon.core.contracts.topic import Iso3, OptionId, SubQuestionId
from solon.core.stage import StageContext, StageError
from solon.evidence.prep import question_number
from solon.llm import Panel
from solon.llm.judging import Reply, ask
from solon.llm.panel import vendor_of
from solon.llm.types import BudgetExceeded, LLMError

PROMPT_ID = "s0_options_check"
MAX_ADDED = 2
CHECK_EXCLUDED_VENDORS: frozenset[str] = frozenset({"mistralai"})
"""Vendors that do not check options. On 2026-12-24 the four small models judged four recorded sets
whose third option was a part of one side: claude-haiku, deepseek-v4-flash and solar-pro4 refused it
4 of 4 times, mistral-small accepted all four and doubted plain labels."""
SPOKEN_ANSWERS = "The question as it is spoken has two answers, and they are the options."
"""``option_count_reason`` of a two-option question under rule 2."""


# --- what the writer is asked ---------------------------------------------------------------------


@dataclass(frozen=True)
class Wording:
    """The passages of ``s0_frame`` that differ between the rules."""

    count_rule: str
    core_rule: str
    reason_rule: str
    reason_key: str


def aim_for_three(target: int, least: int, most: int) -> Wording:
    """Rule 1, word for word as recorded runs were asked."""
    return Wording(
        count_rule=(
            f"Option count: aim for {target} when that many distinct policy answers exist; "
            f"between\n{least} and {most} is allowed. Never pad to reach the target and never "
            "add a strawman:\nevery option must be a policy that someone really proposes. A status "
            "quo, phased or hybrid option\ncounts only when it is a distinct policy of that kind."
        ),
        core_rule=(
            "the option_ids of the two options that stand furthest apart on the tension. They\n"
            "  anchor the debate."
        ),
        reason_rule=(
            "- two_option_reason: when you give exactly 2 options, one sentence on why no third "
            "option is a\n  distinct policy that someone proposes. Otherwise an empty string."
        ),
        reason_key="two_option_reason",
    )


SPOKEN_RULE = """\
The options are the answers a listener expects after hearing the question as it is spoken.
- A question that can be answered with yes or no has two options: the yes and the no. A question
  that itself names two choices has those two.
- The no is what stays when the yes does not happen. It holds no new policy.
- The labels are short everyday words that a person would say aloud, and mirror images of each other
  where possible, such as "Offer it" and "Do not offer it".
- A third option is allowed only when all three are true:
  (a) it is a real alternative in the public debate: a country, a law or a proposal has it;
  (b) someone who hears only the question thinks of it, or understands at once why it is there;
  (c) it is not a variant or a part of one of the two sides, such as a milder form, the same measure
      for fewer people, or another way to do the same thing.
  Two options that share a side split its votes. In doubt, two options."""
"""Rule 2, for the writer and the checker alike."""

SPOKEN = Wording(
    count_rule=SPOKEN_RULE,
    core_rule=(
        "the option_ids of the two answers, the yes and the no or the two choices the\n"
        "  question names. A third option is never one of them."
    ),
    reason_rule=(
        "- third_option: null when you give 2 options. When you give 3: an object with option_id "
        "(the third\n  one), example (the country, law or proposal that has it, by name) and "
        "reason (one or two\n  sentences on why (a), (b) and (c) are all true)."
    ),
    reason_key="third_option",
)


class FrameReply(Reply):
    framing_a: str = Field(min_length=1)
    framing_b: str = Field(min_length=1)
    options: tuple[Option, ...] = Field(min_length=1)
    core_options: tuple[OptionId, ...] = ()
    two_option_reason: str = ""
    sub_questions: tuple[SubQuestion, ...] = Field(min_length=1)
    tension: Tension
    involved_states: tuple[Iso3, ...] = ()
    banned_entities: tuple[str, ...] = ()


class ThirdOption(Reply):
    option_id: OptionId
    example: str = Field(min_length=1)
    reason: str = Field(min_length=1)


class SpokenFrameReply(FrameReply):
    """The reply under rule 2. Its own model, so that the schema of rule 1 stays as recorded."""

    third_option: ThirdOption | None = None


def third_problem(frame: FrameReply, core: Sequence[OptionId]) -> str | None:
    """Why the writer's case for a third option cannot be used, or None."""
    if len(frame.options) == 2 or not isinstance(frame, SpokenFrameReply):
        return None
    extra = [o.option_id for o in frame.options if o.option_id not in core]
    if frame.third_option is None or [frame.third_option.option_id] != extra:
        return f"third_option must give the case for {', '.join(extra)}, or give 2 options"
    return None


# --- what the second company is asked -------------------------------------------------------------


class OptionsReply(Reply):
    third_fails: tuple[ThirdFault, ...] = ()
    doubts: tuple[OptionDoubt, ...] = ()
    sub_questions: tuple[str, ...] = ()
    reason: str = ""


def checkers(panel: Panel, question_id: str, writer: str) -> list[str]:
    """The utility models of the other companies. The question id says which one is asked; the next
    ones only stand in when it gives no usable reply."""
    others = [
        m
        for m in (panel.utility[b] for b in panel.extractor_cycle)
        if vendor_of(m) not in {vendor_of(writer), *CHECK_EXCLUDED_VENDORS}
    ]
    turn = question_number(question_id) % len(others)
    return [*others[turn:], *others[:turn]]


def _look(
    ctx: StageContext,
    frame: SpokenFrameReply,
    question: str,
    writer: str,
    background: str,
    models: Sequence[str],
    sample_idx: int,
    flags: list[str],
) -> tuple[OptionsLook, OptionsReply]:
    labels = {o.option_id: o.label.lower() for o in frame.options}
    third = frame.third_option if len(frame.options) > 2 else None
    case = f"{third.option_id}. Example: {third.example}. {third.reason}" if third else ""
    values = {
        "question": question,
        "background": background,
        "rule": SPOKEN_RULE,
        "options": "\n".join(f"- {o.option_id}: {o.label}. {o.description}" for o in frame.options),
        "third_option": case or "(there is no third option)",
        "sub_questions": "\n".join(f"- {q.text}" for q in frame.sub_questions),
        "max_added": MAX_ADDED,
    }

    def check(r: OptionsReply) -> str | None:
        if unknown := sorted({d.option_id for d in r.doubts} - set(labels)):
            return f"doubts name unknown options {unknown}; the options are {sorted(labels)}"
        same = [
            d.option_id for d in r.doubts if d.instead.strip().lower() == labels.get(d.option_id)
        ]
        if same or len({d.option_id for d in r.doubts}) != len(r.doubts):
            return "one doubt for each option at most, with other words in instead than its label"
        if r.third_fails and third is None:
            return "there is no third option: third_fails must be an empty list"
        if not r.reason.strip():
            return "reason is empty: say in one or two sentences what you found"
        return None

    for model in models:
        try:
            reply = ask(
                ctx, PROMPT_ID, values, model, OptionsReply, sample_idx=sample_idx, check=check
            )
        except BudgetExceeded:
            raise
        except LLMError:
            flags.append(f"{PROMPT_ID}_failed:{model}")
            continue
        look = OptionsLook(
            question=question,
            writer_model_id=writer,
            options=frame.options,
            third_option_case=case,
            checker_model_id=model,
            third_fails=reply.third_fails,
            doubts=reply.doubts,
            checker_reason=reply.reason.strip(),
        )
        return look, reply
    raise StageError("S0: no second company gave a usable reply on the options")


THIRD_REFUSED = "third_option_refused"
TWO_ONLY = (
    "The two companies differ on a third option, so give exactly 2 options, and sub-questions and "
    "framings about those two."
)


def objection(look: OptionsLook, last: bool) -> str:
    """The checker's objection as the note to the writer. ``last``: a third option is over."""
    lines = ["A model of another company checked your options."]
    if look.third_fails:
        failed = ", ".join(FAULTS[f] for f in look.third_fails)
        lines.append(f"The third option ({look.third_option_case}) fails: {failed}.")
    lines += [
        f"{d.option_id} is {d.problem}: {d.reason} It would say {d.instead!r}." for d in look.doubts
    ]
    lines.append(f"In its words: {look.checker_reason}")
    lines.append(TWO_ONLY if last else "Correct what is right in this. Keep the rest as it was.")
    return " ".join(lines)


FAULTS: dict[ThirdFault, str] = {
    "not_real": "(a) it is not a real alternative in the public debate",
    "not_heard": "(b) a listener does not get it from the question",
    "part_of_a_side": "(c) it is a variant or a part of one of the two sides",
}


def _more(frame: SpokenFrameReply, asked: Sequence[str]) -> tuple[SubQuestion, ...]:
    """The checker's sub-questions that are new, numbered after the writer's."""
    said = {q.text.strip().lower() for q in frame.sub_questions}
    new = [t for t in dict.fromkeys(q.strip() for q in asked) if t and t.lower() not in said]
    last = max(int(q.sub_question_id[1:]) for q in frame.sub_questions)
    return tuple(
        SubQuestion(sub_question_id=f"q{last + n}", text=text)
        for n, text in enumerate(new[:MAX_ADDED], start=1)
    )


def checked_frame(
    ctx: StageContext,
    write: Callable[[int, str], SpokenFrameReply],
    *,
    question: str,
    background: str,
    writer: str,
    max_options: int,
    looks: list[OptionsLook],
    flags: list[str],
) -> tuple[SpokenFrameReply, tuple[SubQuestionId, ...]]:
    """The frame both companies saw, and the ids of the sub-questions the checker added.
    ``write(limit, notes)`` asks the writer for at most ``limit`` options. Every version goes into
    ``looks`` at once, so that a later failure does not lose it. Flags: ``options_rewritten``,
    ``third_option_refused``, ``options_disputed`` (the checker still doubts the wording) and
    ``sub_question_added:<id>``."""
    models = checkers(Panel.from_mapping(ctx.config["panel"]), ctx.store.run_id, writer)
    limit, notes = (2, TWO_ONLY) if THIRD_REFUSED in flags else (max_options, "")
    tries = 0
    while True:
        frame = write(limit, notes)
        look, reply = _look(ctx, frame, question, writer, background, models, tries, flags)
        looks.append(look)
        tries += 1
        refused = tries == 2 and bool(look.third_fails)
        if tries == 1 and (look.third_fails or look.doubts):
            flags.append("options_rewritten")
        elif refused:
            flags.append(THIRD_REFUSED)
            limit = 2
        else:
            break
        notes = objection(look, last=refused)
    if look.doubts:
        flags.append("options_disputed")
    added = _more(frame, reply.sub_questions)
    flags.extend(f"sub_question_added:{q.sub_question_id}" for q in added)
    frame = frame.model_copy(update={"sub_questions": (*frame.sub_questions, *added)})
    return frame, tuple(q.sub_question_id for q in added)
