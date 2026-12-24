"""S5 with three options: runner-up, the top-2 test, robustness against two rivals, tipping points.

The maths is the same code as with two options; these tests pin what changes with N (see
``docs/methodology.md``, "Value score" to "Tipping points").
"""

from __future__ import annotations

import pytest
from aggregate_toy import aggregate_of, decide, four_blocs, panel, scores, uniform

from solon.core.contracts.common import Bloc
from solon.core.contracts.s05_verdict import S5Verdict, VerdictType
from solon.core.contracts.topic import Criterion, Grade
from solon.panel.aggregate.stats import AggregateParams, aggregate
from solon.panel.aggregate.verdict import VerdictParams, ranked, robustness, tipping_points

pytestmark = pytest.mark.unit

THREE = {"a": uniform(2), "b": uniform(1), "c": uniform(0)}
HIGH3 = dict.fromkeys(THREE, Grade.HIGH)


def test_the_runner_up_is_second_on_published_v_and_margin_is_the_gap_to_it(
    params: VerdictParams,
) -> None:
    out = decide(aggregate_of(THREE), HIGH3, params=params)
    assert (out.option_id, out.runner_up) == ("a", "b")
    assert out.margin == out.V["a"] - out.V["b"] == 1.0
    assert out.runner_up == ranked(out.V)[1]
    assert [t.criterion for t in out.tradeoffs] == list(Criterion)
    assert {t.favours for t in out.tradeoffs} == {"a"}  # leader against runner-up only


def test_a_tie_for_second_breaks_on_the_option_id(params: VerdictParams) -> None:
    tied = {"a": uniform(2), "c": uniform(1), "b": uniform(1)}
    out = decide(aggregate_of(tied), dict.fromkeys(tied, Grade.HIGH), params=params)
    assert (out.option_id, out.runner_up) == ("a", "b")


def test_the_evidence_grade_can_move_the_runner_up(params: VerdictParams) -> None:
    grades = {"a": Grade.HIGH, "b": Grade.VERY_LOW, "c": Grade.HIGH}
    flat = {"a": uniform(2), "b": uniform(1.2), "c": uniform(1)}
    out = decide(aggregate_of(flat), grades, params=params)
    assert (out.option_id, out.runner_up) == ("a", "c")  # b: 1.2 * 0.6 = 0.72 < c: 1.0


def test_the_runner_up_must_be_another_scored_option(params: VerdictParams) -> None:
    good = decide(aggregate_of(THREE), HIGH3, params=params).model_dump()
    for bad in ("a", "z"):
        with pytest.raises(ValueError, match="runner_up"):
            S5Verdict.model_validate({**good, "runner_up": bad})


def test_robustness_is_the_share_of_draws_where_the_leader_beats_every_rival(
    params: VerdictParams,
) -> None:
    rivals = {"a": scores(wellbeing=2), "b": uniform(-1), "c": scores(sustainability=2)}
    grades = dict.fromkeys(rivals, Grade.HIGH)
    with_b_only = {o: rivals[o] for o in ("a", "b")}
    assert robustness(with_b_only, grades, params, "a", seed=7) == 1.0
    against_both = robustness(rivals, grades, params, "a", seed=7)
    assert 0.5 < against_both < 1.0  # c takes the lead when sustainability is weighted up


def test_a_tipping_point_can_flip_to_the_third_option(params: VerdictParams) -> None:
    options = {
        "a": scores(wellbeing=2),
        "c": scores(fairness=1.2, rights=1.2),  # runner-up: 0.48 against a's 0.6
        "b": scores(sustainability=2),  # third: 0.30
    }
    out = decide(aggregate_of(options), dict.fromkeys(options, Grade.HIGH), params=params)
    assert (out.option_id, out.runner_up) == ("a", "c")
    flips = {t.criterion: t.flips_to for t in out.tipping_points}
    assert flips[Criterion.SUSTAINABILITY] == "b"  # not the runner-up: the 3rd option takes over
    assert flips[Criterion.FAIRNESS] == "c"
    point = next(t for t in out.tipping_points if t.criterion is Criterion.SUSTAINABILITY)
    again = tipping_points(options, dict.fromkeys(options, Grade.HIGH), params, "a")
    assert point in again


def test_three_options_from_the_panel_to_the_verdict(
    params: VerdictParams, agg_params: AggregateParams
) -> None:
    def model(a: int, b: int, c: int) -> dict[str, list[int]]:
        return {"cap": [a], "no_cap": [b], "vouchers": [c]}

    models = four_blocs(*([[model(2, 0, 1), model(2, 0, 1)]] * 4))
    agg = aggregate(panel(models), (), params=agg_params)
    grades = dict.fromkeys(("cap", "no_cap", "vouchers"), Grade.HIGH)
    out = decide(agg, grades, params=params)
    assert (out.option_id, out.runner_up) == ("cap", "vouchers")
    assert set(out.V) == {"cap", "no_cap", "vouchers"}
    assert all(r[0] == "cap" for r in agg.bloc_ranks.values())
    assert out.per_bloc_rank == dict.fromkeys(Bloc, 1)
    assert out.verdict_type is VerdictType.VERDICT


def test_an_exact_tie_for_first_is_a_split(params: VerdictParams) -> None:
    tied = {"a": uniform(2), "b": uniform(2), "c": uniform(0)}
    out = decide(aggregate_of(tied), dict.fromkeys(tied, Grade.HIGH), params=params)
    assert out.margin == 0 and not out.conditions.criteria
    assert out.verdict_type is VerdictType.VALUES_QUESTION  # the alphabetical leader never wins
