"""Who prepares the evidence: one company writes, another one checks (``prep_check``).

Until 2026-12-24 one small model alone chose the outcomes and wrote the claims of every question,
and on some questions the search queries and the country cases too. Now each of these three steps
has a writer and a checker of two companies, and the roles are shared out by one number: the
sha256 of the question id without its date, so asking again on another day changes nothing.

With ``a`` the claim writer of the question and ``b``, ``c``, ``d`` the other companies, shared out
by the same number (``b`` is never one of ``CLAIMS_EXCLUDED_VENDORS``):

=================  =======  ==========================  ==============================
step               first    second                      third
=================  =======  ==========================  ==============================
claims             a        b checks                    c or d (not the excluded one), only
                                                        when b's reply is unusable
search queries     c        a checks                    d, or b when d waits for the claims, only
                                                        when a's reply is unusable
cases              d        b checks                    a, only when b's reply is unusable
screening          b        c checks                    d breaks ties
statistics         d        c confirms
grading            b, c, d without the excluded vendor  a breaks ties
=================  =======  ==========================  ==============================

With ``argument_writers`` nobody checks the claims: they are the arguments two companies named
(``arguments``), and ``a`` only says what to measure and how to search for it. Without
``country_cases`` (new questions since 2026-12-25) nobody has the row of the cases, and the
other rows stay as they are: 11 roles, at most 4 for one company.

So the company that wrote the claims does not screen sources (only as a stand-in after a refused
call), and no company has more than 4 of the 14 roles, or 5 of 17 with the
three stand-ins for a checker. A stand-in never joins the two sides of a
step: writer and checker stay two companies. Nobody stands in for the claim writer: the stage stops.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass

from solon.core.ids import question_number
from solon.core.stage import StageContext
from solon.evidence.grade_roster import GRADE_EXCLUDED_VENDORS
from solon.evidence.stance_check import ScreenRoster
from solon.llm import Panel, StructuredError
from solon.llm.judging import Judge, Reply, ask_utility, judge_for
from solon.llm.panel import vendor_of

CLAIMS_EXCLUDED_VENDORS: frozenset[str] = frozenset({"upstage"})
"""Vendors that neither write nor check claims. In the trial of 2026-12-24 (two questions, two tries
each) solar-pro4 gave no usable plan in 4 of 4: it put two claims of one option on one outcome, and
did it again when told. The check asks for claims under that very rule. mistral-small wrote poor
plans in November, but a checker only adds single claims, and code drops the faults seen then."""


@dataclass(frozen=True)
class Step:
    writer: Judge
    checkers: tuple[Judge, Judge]
    """In order: the second is asked only when the first gives no usable reply."""
    spare: Judge
    spare_writes: bool = True
    """Whether ``spare`` may stand in for the writer after a refused call."""

    @property
    def writer_excludes(self) -> frozenset[str]:
        """Vendors that may not stand in for the writer: they check, or cannot do it."""
        out = self.checkers if self.spare_writes else (*self.checkers, self.spare)
        return frozenset(vendor_of(j.model_id) for j in out)

    @property
    def checker_excludes(self) -> frozenset[str]:
        """Vendors that may not stand in for a checker: they write, or may have."""
        return frozenset(vendor_of(j.model_id) for j in (self.writer, self.spare))


@dataclass(frozen=True)
class PrepRoster:
    claims: Step
    queries: Step
    cases: Step
    screen: ScreenRoster
    stats: Judge
    graders: tuple[Judge, ...]
    """In order: the first ``n_graders`` grade, the next breaks ties."""


def prep_roster(panel: Panel, question_id: str, claim_writers: Sequence[str]) -> PrepRoster:
    """The roles of one question (table above). ``claim_writers``: the models that may write
    claims (``[s1_evidence] claim_writers``)."""
    number, turn = divmod(question_number(question_id), len(claim_writers))
    writer = claim_writers[turn]
    models = [panel.utility[b] for b in panel.extractor_cycle]
    others = [m for m in models if vendor_of(m) != vendor_of(writer)]
    fit = [m for m in others if vendor_of(m) not in CLAIMS_EXCLUDED_VENDORS]
    if len(others) != 3 or len(fit) < 2:
        raise ValueError(f"no two companies left to check the claims of {writer}: {others}")
    number, turn = divmod(number, len(fit))
    first, second = fit[turn], fit[(turn + 1) % len(fit)]
    rest = [m for m in others if m != first]
    names = (writer, first, *(rest if number % 2 else reversed(rest)))
    a, b, c, d = (judge_for(panel, m) for m in names)
    backup, spare = (c, d) if c.model_id == second else (d, c)
    third, stand_in = (b, d) if backup is d else (d, b)  # d never waits in both steps
    return PrepRoster(
        claims=Step(a, (b, backup), spare, spare_writes=False),
        queries=Step(c, (a, third), stand_in),
        cases=Step(d, (b, a), c),
        screen=ScreenRoster(b, c, d),
        stats=d,
        graders=tuple(
            j for j in (b, c, d, a) if vendor_of(j.model_id) not in GRADE_EXCLUDED_VENDORS
        ),
    )


def ask_checker[M: Reply](
    ctx: StageContext,
    prompt_id: str,
    values: Mapping[str, object],
    step: Step,
    reply: type[M],
    *,
    flags: list[str],
    check: Callable[[M], str | None],
) -> M | None:
    """The checker's reply; the next checker's when it stays unusable after one re-ask (flag
    ``<prompt>_failed:<model>``); None when both fail."""
    for judge in step.checkers:
        try:
            return ask_utility(
                ctx,
                prompt_id,
                values,
                judge.model_id,
                reply,
                flags=flags,
                check=check,
                exclude_vendors=step.checker_excludes,
            )
        except StructuredError:
            flags.append(f"{prompt_id}_failed:{judge.model_id}")
    return None


def in_turn[T](items: Iterable[T], group: Callable[[T], str], had: Iterable[str] = ()) -> list[T]:
    """Every group's first item, then every group's second, and so on: a limit cuts them alike.
    ``had``: the groups of the items already taken, which count as turns."""
    seen: Counter[str] = Counter(had)
    ranked: list[tuple[int, T]] = []
    for item in items:
        ranked.append((seen[group(item)], item))
        seen[group(item)] += 1
    return [item for _, item in sorted(ranked, key=lambda pair: pair[0])]
