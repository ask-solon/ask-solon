"""Which studies stand under an argument, and what they say about it (``argument_studies``).

Seven real packs of 2026-12-24 showed four faults, most after the readers had done their work:

1. Two AIs say of each study whether it measured what an argument says (``measures``), but a word
   match overruled them, both ways: a study of violent crime counted for "finds missing children",
   and three studies of family budgets did not count for "helps parents with costs".
2. A study outside the list of policy designs counted for nothing, whatever it measured: a survey
   of 23,631 smokers during a ban ("case study"), and every test of how often face recognition is
   wrong ("other"). A study without a policy ("exposure") was left out as well, without a word.
3. A search that got no answer was shown as "no study was found".
4. The first screen compared a paper with the words of the argument and not with what it would take
   to measure it: tests of error rates were not linked to "it causes unfair treatment".

So with this switch: what the readers say decides; a study of something close counts one step lower
(``indirectness``) instead of not at all; the screen sees the outcome of each argument
(``named_outcomes``); a key study says the same as the line it is a key of; and
the search for each argument goes first, is asked again when no source answered, and stops the
question when nobody answers then. The rule is the same for every argument of every side. Runs
recorded before have no key and keep the older rules.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import replace

from solon.core.contracts.s01_evidence import Case, Evaluates, EvidenceItem, OptionClaim
from solon.core.contracts.topic import Grade
from solon.evidence.designs import normalise_design
from solon.evidence.outcomes import Claim, Outcome

OUTCOME_RULE = """
  Name what the argument itself says happens, the way studies usually measure it, and not a later
  result of it. When it says two things, take the one that happens first. For "seat belts save lives
  and money" that is the number of people killed in cars, not the cost of hospitals. When it says
  that X can lead to Y, measure X, the first result, and not Y: for "seat belts leave bruises that
  can lead to blood clots" that is bruises."""
DESIGN_RULE = """
  measurement: a test, count or audit that measures the thing itself without comparing policies (a
  laboratory test of seat belts, an official test programme, a count of empty houses).
  cross_sectional also covers a survey of people during or after an event in one place. Use review,
  case_study, other and unclear only for a source without data of its own: when the abstract gives
  figures that its authors collected or computed, one of the other words fits."""
CONDITION_RULE = """
  A condition in the question or the option counts (a way of doing it, a time, a place, a group, a
  size): when the text does not say that its policy meets that condition, it is "variant", never
  "direct"."""
MEASURES_RULE = """\
- measures: a list with one {"claim_id": ..., "measured": true or false, "reason": ...} per claim
  on the source's tags line. "measured" judges the outcome only, never the study design. true when
  the source's own outcome is the claim's outcome, a component of it, or a proxy for it. A proxy
  counts only when it measures the same quantity in the same population with a different
  instrument (ticket sales for public-transport ridership; hospital admissions for injury rates);
  name the indirectness in the reason. An outcome that is caused by, or correlated with, the
  claim's outcome is a different outcome, so false (school test scores are not a proxy for school
  funding; life expectancy is not a proxy for health spending). A model measures what it outputs; a
  review or meta-analysis measures what its included studies measure. A design (model, review,
  survey) never makes it false: the design is graded under "grade". false only when the source's outcome is a different
  outcome, a mechanism, another sector or another group. The reason names, in at most 15 words,
  the outcome the source does measure. Before you set true, read your reason: if it names an
  outcome other than the claim's outcome, set false. No tags line: []."""  # noqa: E501
"""Runs recorded before ``argument_studies``: the answer first, then the reason."""
FIT_RULE = """\
- measures: a list with one {"claim_id": ..., "what": ..., "needed": ..., "same_thing": ...,
  "same_conditions": ..., "finding": ...} per claim on the source's tags line, judged the same way
  for every claim. Write them in this order.
  "what": what this source itself counted, on whom and in which setting, in at most 25 words of your
  own and before you look at the claim: "car trips of commuters in 40 towns that opened a tram line,
  2005 to 2015". A model counts what it calculates, a review what its studies counted. A source that
  only argues, warns or repeats what others say counted nothing: write "nothing".
  "needed": the outcome between the bars on the claim's line, in its own words and nothing else:
  never the policy, the people or the place ("car trips", not "car trips after a tram opened").
  "same_thing": "yes" when "what" has a count of that outcome in it, in any unit or way, or a count
  of a part of it ("cars on the road" for "car trips"). The policy, the people and the place do not
  matter here. "no" when it is another event or quantity, however closely related: a cause, a
  result, a sign or a "proxy" (fewer road deaths are not more drunk drivers caught). "nothing" is
  always "no".
  "same_conditions": "yes" only when the source itself says that every condition named in the claim
  or the question was met (a way of doing it, a time, a place, an age, a group, a size). "no" when
  it was about others or elsewhere, or when the source does not say.
  "finding": what that count says about the claim: "for", "against" (it points the other way, or
  shows no effect) or "mixed"; "none" when "same_thing" is "no".
  Which policy it was and which design it has change none of these: they are judged under
  "evaluates" and "grade". No tags line: []."""
"""The reader first writes what a source counted, then compares it with the outcome in the plan, and
code makes the label (``fit_of``). Tried on 2026-12-24 and not good enough: the answer before the
reason ("yes", then "violent crime as a proxy"); one label (violent crime became "close" to
finding wanted people); a list of outcomes made by the reader, which bent towards the source at
hand; and the search terms of the plan as that list, which are too wide."""
CLAIM_RULE = """\
- measures: a list with one {"claim_id": ..., "needed": ..., "what": ..., "same_thing": ...,
  "same_conditions": ..., "finding": ...} per claim on the source's tags line, judged the same way
  for every claim. Write them in this order.
  "needed": what the claim says happens, in the claim's own words, never the whole claim: leave out
  the policy, the people and the place. "Driving less" for "a tram makes people in towns drive
  less". When the claim also names what that leads to, leave the later result out: "fewer cars on
  the road" for "a tram takes cars off the road, which can lead to cleaner air".
  "what": what this source itself counted, on whom and in which setting, in at most 25 words of your
  own and not bent towards the claim: "car trips of commuters in 40 towns that opened a tram line,
  2005 to 2015". A model counts what it calculates, a review what its studies counted. A source that
  only argues, warns or repeats what others say counted nothing: write "nothing".
  "same_thing": "yes" when "what" has a count, an estimate or a model result of that in it, or of
  one part of it. One part is enough. Another unit, index, group or instrument for the same thing is
  the same thing: car trips a week, the share of commuters who drive and the kilometres driven all
  count for "driving less". The policy, the people and the place do not matter here: they belong
  under "same_conditions". "no" when it is a cause of it, a later result of it, or another quantity,
  however closely related: ticket prices and cleaner air do not count for "driving less", and fewer
  road deaths are not more drunk drivers caught. "nothing" is always "no".
  "same_conditions": "yes" only when the source itself says that every condition named in the claim
  or the question was met (a way of doing it, a time, a place, an age, a group, a size). "no" when
  it was about others or elsewhere, or when the source does not say.
  "finding": what that count says about the claim: "for", "against" (it points the other way, or
  shows no effect) or "mixed"; "none" when "same_thing" is "no".
  Which policy it was and which design it has change none of these: they are judged under
  "evaluates" and "grade". No tags line: []."""
"""``claim_words``: the comparison is with the argument itself. With ``FIT_RULE`` the readers
compared with the plan's name and unit for it, and read "tax revenue (percent of GDP)" to the
letter: an estimate of the revenue in euros was "no" in one run, "yes" in the next (2026-12-25)."""
OPTION_RULE = """
The option a measure belongs to ("policy_option") is the one it is an example of: the same kind of
measure for the same purpose, also with another size, age, place or target. A measure that only
shares a word with an option (another tax, another ban, another subsidy) belongs to none: null."""
OPTION_FIELD = """
- option: the id of the option this measure is an example of, or null. An example is the same kind
  of measure for the same purpose, also with another size, age, place or target. A measure that only
  shares a word with an option (another tax, another ban, another subsidy) is no example: null."""
OPTION_JSON = ', "option": "cap"'


def rules(on: bool, **texts: str) -> dict[str, str]:
    """The prompt values of a run with the switch; empty for a run recorded without it."""
    return {name: text if on else "" for name, text in texts.items()}


GRADE_TEXTS = {
    "design_rule": DESIGN_RULE,
    "condition_rule": CONDITION_RULE,
}
OLD_MEASURES = {
    "measures_rule": MEASURES_RULE,
    "measures_json": '{"claim_id": "k01", "measured": true, '
    '"reason": "construction cost overrun per km of line"}',
    "measured_word": "measured",
    "claim_format": "id: option | outcome (unit) | statement",
}
FIT_MEASURES = {
    "measures_rule": FIT_RULE,
    "measures_json": '{"claim_id": "k01", "what": "construction cost per km of 40 tram lines in '
    'Europe", "needed": "construction cost", "same_thing": "yes", '
    '"same_conditions": "yes", "finding": "against"}',
    "measured_word": "same_thing",
    "claim_format": OLD_MEASURES["claim_format"],
}


CLAIM_MEASURES = {
    **FIT_MEASURES,
    "measures_rule": CLAIM_RULE,
    "measures_json": '{"claim_id": "k01", "needed": "building the line costs too much", '
    '"what": "construction cost per km of 40 tram lines in Europe", "same_thing": "yes", '
    '"same_conditions": "yes", "finding": "against"}',
    "claim_format": "id: option | the claim | one way to measure it, never the only one",
}


def grade_texts(on: bool, claim_words: bool = False) -> dict[str, str]:
    """The texts of ``s1_grade`` with the switches, or those of a run recorded without them."""
    if on and claim_words:
        return rules(on, **GRADE_TEXTS) | CLAIM_MEASURES
    return rules(on, **GRADE_TEXTS) | (FIT_MEASURES if on else OLD_MEASURES)


SAYS: Mapping[Grade, Mapping[str, str]] = {
    Grade.HIGH: {"confirms": "true", "contradicts": "not true"},
    Grade.MODERATE: {"confirms": "probably true", "contradicts": "probably not true"},
    Grade.LOW: {"confirms": "may be true", "contradicts": "may not be true"},
    Grade.VERY_LOW: {
        "confirms": "very unsure, points to true",
        "contradicts": "very unsure, points to not true",
    },
}
"""What the studies say, never more surely than their certainty. "confirms" next to a very low
certainty was copied into a case as "evidence confirms" (2026-12-24)."""
NOTE = (
    "What supporters of each option say, strongest first. A line with k is about what happens. It "
    "gives how sure the studies are (GRADE: high, moderate, low, very_low), what they say in words "
    "and how many measured it: for, against or mixed. Say it no more surely than that. "
    '"not measured" means that two AIs found no study in this pack that measured it, not that it '
    "is untrue. A line "
    "with v is about what is right: no study can settle it, so none was searched, and that says "
    "nothing for or against it."
)
MARKS = (("confirms", "for"), ("contradicts", "against"), ("mixed", "mixed"))


def named_outcomes(claims: Sequence[Claim], outcomes: Sequence[Outcome]) -> tuple[Claim, ...]:
    """The claims for the screen, each with the outcome a study would measure. The readers compared
    a test of error rates with "it causes unfair treatment" and left the argument out."""
    names = {o.outcome_id: o.name for o in outcomes}
    return tuple(
        replace(
            c,
            statement=f"{c.statement} [a paper bears on this when it measured: "
            f"{names[c.outcome_id]}, also in another place, group or setting]",
        )
        if c.outcome_id in names
        else c
        for c in claims
    )


def without_a_policy(
    design: str | None, evaluates: Mapping[str, Evaluates]
) -> dict[str, Evaluates]:
    """A reader who calls a source a test or a count without a policy (``measurement``) cannot also
    say that it is of another policy: ``none`` is ``exposure`` then, a close thing. One test of
    error rates was read both ways in two runs, and only that decided if an argument had a study."""
    if normalise_design(design) != "measurement":
        return dict(evaluates)
    return {o: "exposure" if seen == "none" else seen for o, seen in evaluates.items()}


def counted(claim: OptionClaim, items: Sequence[EvidenceItem]) -> str:
    """``6 studies: 5 for, 1 against (e11)``."""
    of = {i.evidence_id: i.claim_findings.get(claim.claim_id, "") for i in items}
    found = [(e, of.get(e, "")) for e in claim.evidence_ids]
    n = Counter(f for _, f in found)
    parts = []
    for finding, word in MARKS:
        if n[finding]:
            ids = " ".join(e for e, f in found if f == finding)
            parts.append(f"{n[finding]} {word}{f' ({ids})' if finding == 'contradicts' else ''}")
    total = len(claim.evidence_ids)
    return f"{total} stud{'y' if total == 1 else 'ies'}: {', '.join(parts)}"


def study_words(claim: OptionClaim, items: Sequence[EvidenceItem]) -> str:
    """The part of an argument's line that says what the studies found."""
    if claim.certainty is None or claim.direction is None:
        return "none | not measured"
    says = SAYS[claim.certainty].get(claim.direction, "the studies disagree")
    down = ",".join(claim.downgrades) or "-"
    up = " | up: replication" if claim.upgraded else ""
    return (
        f"{claim.certainty.value} | {says} | {counted(claim, items)} | "
        f"key {' '.join(claim.key_ids) or '-'} | down: {down}{up}"
    )


def told_by_cases(
    claims: Sequence[OptionClaim], items: Sequence[EvidenceItem], cases: Sequence[Case]
) -> dict[str, tuple[str, ...]]:
    """Claim id -> the cases whose sources speak about a claim that no study measured. Both can only
    stand together when the pack says so (``CASE_NOTE``, flag ``argument_told_by_case``)."""
    about = {i.evidence_id: frozenset(i.claim_findings) for i in items}
    out: dict[str, tuple[str, ...]] = {}
    for c in claims:
        if c.certainty is None and c.mirror_of is None:
            told = [
                k.case_id
                for k in cases
                if any(c.claim_id in about.get(e, ()) for e in k.evidence_ids)
            ]
            if told:
                out[c.claim_id] = tuple(told)
    return out


CASES_NOTE = (
    "A case can be about a similar measure, not exactly the one in the question. Its own words say "
    "what was tried."
)
"""Under the head of the cases. No AI could tell a neighbour from the option: "was the option itself
tried?" got a yes 12 times out of 12 for a search in stored photos (2026-12-25)."""
CASE_NOTE = "; the sources of {cases} speak about it, but did not measure it"


def no_cases(flags: Sequence[str]) -> str:
    """Why the pack has no country case, for the reader of the pack; "" when it has one."""
    if "cases_failed" in flags:
        return "None: the AI that looks for cases gave no usable answer."
    found = [f.split(":")[1] for f in flags if f.startswith("cases_none:")]
    if not found:
        return ""
    if found[0] == "0":
        return "None: no source here tells what happened after a measure like one of the options."
    return (
        f"None: {found[0]} proposed from these sources, all refused in the check. A case needs a "
        "fair summary of a measure that was in force and is an example of an option."
    )


def unanswered(asked: Mapping[str, tuple[int, int]]) -> tuple[str, ...]:
    """Queries (query -> papers, errors) that found nothing because no source answered."""
    return tuple(q for q, (papers, errors) in asked.items() if not papers and errors)
