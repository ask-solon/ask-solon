"""Two companies prepare the evidence: the roles, and the fixed rules for what they differ on."""

from __future__ import annotations

from collections import Counter
from types import SimpleNamespace

import pytest

from solon.core.config import load_toml
from solon.core.contracts.s00_framing import Option, S0Framing, SubQuestion
from solon.core.contracts.s01_evidence import CaseOutcome
from solon.core.stage import StageError
from solon.evidence import cases_check, claims_check, prep, queries_check
from solon.evidence.case_entry import CaseEntry
from solon.evidence.cases import same_policy
from solon.evidence.cases_check import CasesCheckReply, Reading
from solon.evidence.claim_cache import ClaimPlan
from solon.evidence.claim_coverage import ClaimFrame
from solon.evidence.outcomes import Claim, ClaimsReply, Outcome
from solon.evidence.prep import in_turn, prep_roster
from solon.evidence.queries import PlannedQuery
from solon.llm import Panel, StructuredError
from solon.llm.panel import vendor_of

PANEL = Panel.from_mapping(load_toml("panel"))
WRITERS = tuple(load_toml("gates")["s1_evidence"]["claim_writers"])
OPTIONS = ["cap", "tax", "no_cap"]


def roles(topic: str) -> dict[str, list[str]]:
    r = prep_roster(PANEL, topic, WRITERS)
    first = [r.claims.writer, r.queries.writer, r.cases.writer, r.screen.screener, r.stats]
    second = [s.checkers[0] for s in (r.claims, r.queries, r.cases)]
    stand_ins = [s.checkers[1] for s in (r.claims, r.queries, r.cases)]
    second += [r.screen.checker, r.screen.tiebreaker, r.screen.checker, *r.graders]  # c confirms
    return {
        k: [vendor_of(j.model_id) for j in v]
        for k, v in (
            ("first", first),
            ("all", first + second),
            ("stand_ins", stand_ins),
            ("table", first + second[: -len(r.graders)] + stand_ins),  # its rows without grading
        )
    }


TOPICS = [f"20261224-question-{n}-ab{n:02d}" for n in range(200)]


def test_no_company_does_most_steps_and_the_first_hand_goes_round() -> None:
    first: Counter[str] = Counter()
    for topic in TOPICS:
        got = roles(topic)
        assert max(Counter(got["all"] + got["stand_ins"]).values()) <= 5
        assert len(got["stand_ins"]) == 3 and max(Counter(got["table"]).values()) <= 4
        assert max(Counter(got["first"]).values()) <= 2
        assert max(Counter(got["all"]).values()) <= 4 and len(got["all"]) == 14
        first[got["first"][0]] += 1
        r = prep_roster(PANEL, topic, WRITERS)  # as now: lists of arguments and no country cases
        gone = Counter(
            j.model_id for j in (r.cases.writer, r.cases.checkers[0], r.claims.checkers[0])
        )
        everyone = [r.claims.writer, r.queries.writer, r.screen.screener, r.stats]
        assert len({j.model_id for j in everyone}) == 4  # nobody goes first in more than one step
        now = Counter(got["all"]) - Counter({vendor_of(m): n for m, n in gone.items()})
        assert sum(now.values()) == 11 and now["anthropic"] >= 2 and max(now.values()) <= 4
    assert set(first) == {vendor_of(w) for w in WRITERS} and min(first.values()) >= 60


@pytest.mark.parametrize("topic", TOPICS[:20])
def test_writer_and_checker_are_two_companies_and_a_stand_in_keeps_it_so(topic: str) -> None:
    r = prep_roster(PANEL, topic, WRITERS)
    everyone = {vendor_of(m) for m in PANEL.utility.values()}
    for step in (r.claims, r.queries, r.cases):
        writer = vendor_of(step.writer.model_id)
        checkers = {vendor_of(j.model_id) for j in step.checkers}
        assert writer not in checkers and len(checkers) == 2
        may_write = everyone - step.writer_excludes
        may_check = everyone - step.checker_excludes
        assert not may_write & may_check
    screeners = {
        j.model_id for j in (r.screen.screener, r.screen.checker, r.screen.tiebreaker) if j
    }
    assert r.claims.writer.model_id not in screeners


@pytest.mark.parametrize("topic", TOPICS[:20])
def test_upstage_neither_writes_nor_checks_claims_also_as_a_stand_in(topic: str) -> None:
    step = prep_roster(PANEL, topic, WRITERS).claims
    asked = [step.writer, *step.checkers]
    assert "upstage" not in {vendor_of(j.model_id) for j in asked}
    everyone = {vendor_of(m) for m in PANEL.utility.values()}
    assert everyone - step.writer_excludes == {vendor_of(step.writer.model_id)}  # nobody stands in
    assert "upstage" in step.checker_excludes


def test_the_roles_do_not_depend_on_the_day() -> None:
    assert roles("20261224-should-we-ab12") == roles("20270103-should-we-ab12")


def test_a_limit_cuts_the_options_alike() -> None:
    assert in_turn(["a1", "a2", "a3", "b1", "c1"], lambda s: s[0])[:3] == ["a1", "b1", "c1"]


# --- claims ---------------------------------------------------------------------------------------


def frame() -> S0Framing:
    return S0Framing.model_construct(
        question_neutral="Should rent be capped?",
        options=tuple(
            Option(option_id=o, label=o.replace("_", " "), description="") for o in OPTIONS
        ),
        sub_questions=(SubQuestion(sub_question_id="q1", text="Does the rent fall?"),),
    )


def plan(*claims: tuple[str, str, str]) -> ClaimPlan:
    return ClaimPlan(
        (Outcome("o01", "q1", "rent level"), Outcome("o02", None, "new homes")),
        tuple(
            Claim(f"k{n:02d}", o, r, out, f"{o} {r} {out}", "q")  # type: ignore[arg-type]
            for n, (o, r, out) in enumerate(claims, start=1)
        ),
    )


FULL = plan(
    ("cap", "benefit", "o01"), ("cap", "harm", "o02"),
    ("tax", "benefit", "o01"), ("tax", "harm", "o02"),
    ("no_cap", "benefit", "o02"), ("no_cap", "harm", "o01"),
)  # fmt: skip


def claim(option: str, role: str, outcome: str, text: str | None = None) -> dict[str, str]:
    text = text or f"{option} moves {outcome} as a {role}"
    return {"option_id": option, "role": role, "outcome": outcome, "statement": text, "query": "q"}


def new(*keys: str) -> list[dict[str, str]]:
    return [{"key": k, "name": f"thing {k}", "sub_question_id": "q1"} for k in keys]


def merged(p: ClaimPlan, claims: list[dict], outcomes: list[dict] | None = None) -> ClaimPlan:
    reply = ClaimsReply.model_validate({"claims": claims, "outcomes": outcomes or []})
    return claims_check.with_additions(p, reply, OPTIONS, ["q1"], ClaimFrame.of(frame()))


def test_the_checker_adds_and_never_removes() -> None:
    done = merged(FULL, [claim("cap", "harm", "n1")], new("n1"))
    assert done.claims[: len(FULL.claims)] == FULL.claims
    (added,) = done.claims[len(FULL.claims) :]
    assert (added.claim_id, added.outcome_id) == ("k07", "o03")
    assert done.outcomes[-1].name == "thing n1" and done.outcomes[-1].option_ids == ("cap",)
    assert done.search == (("q1", "thing n1"),)


def test_additions_that_break_a_rule_are_not_taken() -> None:
    bad = [
        claim("cap", "harm", "o01"),  # it has a claim on that outcome
        claim("other", "harm", "o01"),
        claim("cap", "harm", "n9"),  # an outcome nobody named
        claim("tax", "harm", "n1", "A tax costs more than a cap"),  # compares options
        claim("cap", "harm", "n2"),  # take-up of the policy itself
    ]
    names = [*new("n1"), {"key": "n2", "name": "cap compliance rate"}]
    assert merged(FULL, bad, names) == FULL


def test_the_limit_takes_a_missing_side_first_then_the_options_in_turn() -> None:
    bare = plan(*[(c.option_id, c.role, c.outcome_id) for c in FULL.claims[:5]])  # no_cap: no harm
    keys = [f"n{n}" for n in range(1, 3)]
    asked = [claim("cap", "benefit", k) for k in keys] + [claim("tax", "benefit", k) for k in keys]
    asked.append(claim("no_cap", "harm", "o01"))
    done = merged(bare, asked, new(*keys))
    got = [(c.option_id, c.role) for c in done.claims[5:]]
    assert got[0] == ("no_cap", "harm") and len(got) == claims_check.MAX_ADDED
    assert Counter(o for o, _ in got) == {"no_cap": 1, "cap": 2, "tax": 1}
    assert claims_check.lacking(done.claims, OPTIONS) == []


@pytest.mark.parametrize("options", [OPTIONS[:2], OPTIONS])
def test_no_option_gets_more_than_half_of_the_additions(options: list[str]) -> None:
    held = [(c.option_id, c.role, c.outcome_id) for c in FULL.claims if c.option_id in options]
    bare = plan(*[c for c in held if c[:2] != ("cap", "harm")])  # cap lacks a claim against it
    asked = [claim("cap", "harm", "o02")]
    asked += [claim(o, "benefit", k) for o in options for k in ("n1", "n2")]
    reply = ClaimsReply.model_validate({"claims": asked, "outcomes": new("n1", "n2")})
    done = claims_check.with_additions(bare, reply, options, ["q1"], ClaimFrame.of(frame()))
    got = [c.option_id for c in done.claims[len(bare.claims) :]]
    want = ["cap", "tax", "tax", "cap"] if len(options) == 2 else ["cap", "tax", "no_cap", "cap"]
    assert got[0] == "cap" and sorted(got) == sorted(want)
    only_cap = ClaimsReply.model_validate({"claims": asked[:3], "outcomes": new("n1", "n2")})
    alone = claims_check.with_additions(bare, only_cap, options, ["q1"], ClaimFrame.of(frame()))
    assert len(alone.claims) - len(bare.claims) == claims_check.MAX_PER_OPTION


def ask_with(monkeypatch: pytest.MonkeyPatch, *replies: dict | str | None) -> list[str]:
    """``ask_utility`` with one reply per model asked; a reply that fails its check raises."""
    asked: list[str] = []
    queue = list(replies)

    def ask(_ctx, prompt, _values, model, reply, *, check, exclude_vendors, flags):
        asked.append(model)
        assert vendor_of(model) not in exclude_vendors
        got = queue.pop(0)
        value = reply.model_validate({} if got in (None, "broken") else got)
        problem = "not JSON" if got == "broken" else check(value)
        if problem is not None:
            raise StructuredError(prompt, problem, "")
        return value

    monkeypatch.setattr(prep, "ask_utility", ask)
    return asked


STEP = prep_roster(PANEL, TOPICS[0], WRITERS).claims


def test_every_option_ends_with_both_sides_or_there_is_no_plan(monkeypatch) -> None:
    bare = plan(*[(c.option_id, c.role, c.outcome_id) for c in FULL.claims[:5]])
    fix = {"claims": [claim("no_cap", "harm", "o01")]}
    asked, flags = ask_with(monkeypatch, None, fix), []
    ctx = SimpleNamespace()
    done = claims_check.second_look(ctx, bare, STEP, frame(), flags)  # type: ignore[arg-type]
    assert asked == [j.model_id for j in STEP.checkers]  # the first gave nothing usable
    assert claims_check.lacking(done.claims, OPTIONS) == []
    assert "claims_checked:1" in flags and "claim_added:k06" in flags
    ask_with(monkeypatch, None, None)
    with pytest.raises(StageError, match="no_cap has no claim against it. No usable reply from"):
        claims_check.second_look(ctx, bare, STEP, frame(), [])  # type: ignore[arg-type]
    ask_with(monkeypatch, "broken", "broken")
    with pytest.raises(StageError, match="has both sides, but no second company looked at it"):
        claims_check.second_look(ctx, FULL, STEP, frame(), [])  # type: ignore[arg-type]


# --- queries --------------------------------------------------------------------------------------


def test_queries_are_added_in_turn_and_never_removed() -> None:
    have = [PlannedQuery("q1", "rent cap supply", option_id="cap", direction="against")]
    rows = [("cap", f"cap words {n}") for n in range(8)] + [("tax", "tax words")]
    rows += [("cap", "Rent  cap supply"), ("nope", "x")]
    reply = queries_check.QueriesCheckReply.model_validate(
        {"queries": [{"sub_question_id": "q1", "option_id": o, "direction": "for", "query": q}
                     for o, q in rows]}
    )  # fmt: skip
    got = queries_check.additions(have, reply, OPTIONS, ["q1"])
    assert len(got) == queries_check.MAX_ADDED
    assert [p.option_id for p in got[:2]] == ["cap", "tax"]
    late = {"sub_question_id": "q1", "option_id": "tax", "direction": "against", "query": "last"}
    reply = reply.model_validate({"queries": [*(q.model_dump() for q in reply.queries), late]})
    assert "last" in [p.query for p in queries_check.additions(have, reply, OPTIONS, ["q1"])]


# --- cases ----------------------------------------------------------------------------------------


def case(country: str = "DEU", outcome: str = "worked", supports: str | None = "cap") -> CaseEntry:
    return CaseEntry.model_validate({
        "country": country, "un_region": "Europe", "period": "2015-2020", "policy": "Rent cap",
        "outcome": outcome, "outcome_summary": "Rents fell.", "evidence_ids": ["e01"],
        "policy_option": "cap", "supports": supports, "supports_reason": "it worked",
    })  # fmt: skip


def reading(**kw: object) -> Reading:
    return Reading.model_validate(
        {"case": "c1", "fair": True, "outcome": "worked", "supports": "cap", **kw}
    )


def test_a_case_counts_only_as_two_companies_read_it() -> None:
    entry = case()
    assert cases_check.settled(entry, reading()) is entry
    assert cases_check.settled(entry, reading(fair=False)) is None
    differs = cases_check.settled(entry, reading(outcome="failed", supports=None))
    assert differs and (differs.outcome, differs.supports) == (CaseOutcome.MIXED, None)
    unsure = cases_check.settled(entry, reading(outcome="unclear"))
    assert unsure and unsure.outcome == CaseOutcome.UNCLEAR
    other = cases_check.settled(entry, reading(supports="tax"))
    assert other and (other.outcome, other.supports) == (CaseOutcome.WORKED, None)


def test_a_case_of_the_checker_is_read_by_the_writers_company(monkeypatch) -> None:
    raw = case("FRA").model_dump(mode="json")
    first = {"readings": [reading().model_dump(mode="json")], "missing": [raw]}
    back = {"readings": [reading(outcome="failed").model_dump(mode="json")]}
    asked, flags = ask_with(monkeypatch, first, back), []
    step = prep_roster(PANEL, TOPICS[0], WRITERS).cases
    got = cases_check.second_look(
        SimpleNamespace(), [case()], step, {}, lambda _: None, same_policy, flags
    )  # type: ignore[arg-type]
    assert asked == [step.checkers[0].model_id, step.writer.model_id]
    assert [(e.country, e.outcome.value, e.supports) for e in got] == [
        ("DEU", "worked", "cap"), ("FRA", "mixed", None),
    ]  # fmt: skip
    assert "case_disputed:FRA" in flags and "cases_checked:1" in flags


def test_a_case_already_on_the_list_is_not_added_again(monkeypatch) -> None:
    unfair = reading(fair=False).model_dump(mode="json")
    first = {"readings": [unfair], "missing": [case().model_dump(mode="json")]}
    asked, flags = ask_with(monkeypatch, first), []
    step = prep_roster(PANEL, TOPICS[0], WRITERS).cases
    got = cases_check.second_look(
        SimpleNamespace(), [case()], step, {}, lambda _: None, same_policy, flags
    )  # type: ignore[arg-type]
    assert got == [] and len(asked) == 1


def test_without_a_second_reading_there_are_no_cases(monkeypatch) -> None:
    ask_with(monkeypatch, {"readings": []}, {"readings": []})
    step, flags = prep_roster(PANEL, TOPICS[0], WRITERS).cases, []
    got = cases_check.second_look(
        SimpleNamespace(), [case()], step, {}, lambda _: None, same_policy, flags
    )  # type: ignore[arg-type]
    assert got == [] and "cases_unchecked" in flags
    assert CasesCheckReply().missing == ()


def test_a_disputed_repeal_is_not_given_back_to_the_status_quo(monkeypatch) -> None:
    from solon.evidence import cases

    options = tuple(Option(option_id=o, label=o.replace("_", " "), description="") for o in OPTIONS)
    raw = {**case(supports=None).model_dump(mode="json"), "policy": "Repeal of the rent cap"}
    raw |= {"policy_option": None, "status": "in_force"}
    step = prep_roster(PANEL, TOPICS[0], WRITERS).cases
    items = [
        SimpleNamespace(evidence_id="e01", title="Rents", chunk_text="fell", claim_findings={})
    ]
    monkeypatch.setattr(
        cases, "ask_utility", lambda *a, **k: cases.CasesReply.model_validate({"cases": [raw]})
    )

    def supports(seen: str) -> str | None:
        ask_with(monkeypatch, {"readings": [reading(supports=seen).model_dump(mode="json")]})
        (got,), _ = cases.extract_cases(
            SimpleNamespace(), items, question="q", options=options,  # type: ignore[arg-type]
            model=step.writer, max_cases=4, status_quo="no_cap", step=step,
        )  # fmt: skip
        return got.supports

    assert supports("no_cap") == "no_cap" and supports("tax") is None
