"""The verdict rule: three tests on the picks. The site's ``web/src/lib/verdict.ts`` is the twin."""

from __future__ import annotations

from dataclasses import replace

import pytest
from aggregate_toy import aggregate_of, picking, picks, uniform

from solon.core.contracts.s03_panel import CANNOT_CHOOSE, FAILED, Framing
from solon.core.contracts.s05_verdict import S5Verdict, VerdictRule, VerdictType
from solon.core.contracts.topic import Grade
from solon.panel.aggregate.rule import (
    RULE_NAME,
    apply_rule,
    most_picked,
    rule_from_config,
    tally,
    tally_by_wording,
)
from solon.panel.aggregate.verdict import VerdictParams, decide

pytestmark = pytest.mark.unit
OPTIONS = ("a", "b", "c")
A_LEADS = {"a": 0.4, "b": 0.1, "c": -0.2}
NO = CANNOT_CHOOSE


def failed(first: list[str], turned: list[str], values: dict[str, float] = A_LEADS):
    noted = picks(first, turned)
    return apply_rule(tally(OPTIONS, noted), tally_by_wording(OPTIONS, noted), values).failed()


@pytest.mark.parametrize(
    ("first", "turned", "expected"),
    [
        (["a", "a", "b"], ["a", "a", NO], ()),  # 4 of 6
        (["a", "a", NO], ["a", NO, NO], ("majority",)),  # 3 of 6 is not over half
        (["a", "a", "a"], ["a", "b", "b"], ("both_wordings",)),  # 4 of 6, but b leads turned
        (["a", "a", "a"], ["a", "b", "c"], ("both_wordings",)),  # 4 of 6, a tie when turned
        (["a", "a", FAILED], ["a", NO, NO], ()),  # 3 of 5: a failed answer does not count
        ([NO, NO], [NO, NO], ("majority", "both_wordings", "criteria")),  # nobody picked
        (["a", "b"], ["a", "b"], ("majority", "both_wordings", "criteria")),  # a tie overall
    ],
)
def test_the_picks_decide(first: list[str], turned: list[str], expected: tuple[str, ...]) -> None:
    assert failed(first, turned) == expected


def test_the_most_picked_option_must_lead_the_criteria_alone() -> None:
    all_a = ["a"] * 4
    assert failed(all_a, all_a, {"a": 0.1, "b": 0.4, "c": 0}) == ("criteria",)
    assert failed(all_a, all_a, {"a": 0.4, "b": 0.400001, "c": 0}) == ("criteria",)  # a tie at six
    assert failed(all_a, all_a, {"a": 0.4, "b": 0.39999, "c": 0}) == ()


def test_one_wording_is_never_enough() -> None:
    assert failed(["a"] * 4, []) == ("both_wordings",)


def test_the_tally_counts_a_refusal_and_leaves_out_a_failure() -> None:
    t = tally(OPTIONS, picks(["a", NO, FAILED], ["a", "b", NO]))
    assert (t.options, t.cannot_choose, t.failed, t.usable) == ({"a": 2, "b": 1, "c": 0}, 2, 1, 5)
    assert most_picked(t) == ("a",)
    with pytest.raises(ValueError, match="unknown options"):
        tally(OPTIONS, picks(["z"], []))


def test_the_config_names_the_rule_the_code_applies(params: VerdictParams) -> None:
    assert params.rule == VerdictRule(name=RULE_NAME, date="2026-12-21")
    with pytest.raises(ValueError, match="this code applies"):
        rule_from_config({"rule": {"name": "margin", "date": "2026-11-17"}})
    with pytest.raises(ValueError, match="missing"):
        rule_from_config({"margin_min": 0.1})


def test_s5_records_the_rule_the_counts_and_the_failed_tests(params: VerdictParams) -> None:
    agg = aggregate_of({"a": uniform(2), "b": uniform(1), "c": uniform(0)})
    grades = dict.fromkeys(OPTIONS, Grade.HIGH)
    out = decide(agg, grades, picking(["b"] * 3, ["b", "b", NO]), params=params)
    assert out.rule == params.rule and out.verdict_type is VerdictType.VALUES_QUESTION
    assert (out.option_id, out.most_picked) == ("a", ("b",))  # the criteria and the picks differ
    assert out.conditions.failed() == ("criteria",)
    assert out.tally.options["b"] == 5 and out.tally_by_wording[Framing.B].cannot_choose == 1
    good = decide(agg, grades, picking(["a"] * 3, ["a"] * 3), params=params)
    assert good.verdict_type is VerdictType.VERDICT and good.most_picked == ("a",)
    with pytest.raises(ValueError, match="most picked option"):
        S5Verdict.model_validate({**good.model_dump(), "most_picked": ("b",)})


def test_a_panel_without_picks_asks_for_a_rerun(params: VerdictParams) -> None:
    agg = aggregate_of({"a": uniform(2), "b": uniform(1)})
    with pytest.raises(ValueError, match="from-stage s03_panel"):
        decide(agg, {}, picking([], []), params=replace(params, dirichlet_draws=1))
