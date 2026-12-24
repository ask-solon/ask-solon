"""S5: V and its reported numbers, tipping points by bisection and the seeded Dirichlet test.

The verdict rule itself is in ``test_verdict_rule.py``.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from aggregate_toy import (
    CAP,
    NO_CAP,
    TOPIC,
    aggregate_of,
    decide,
    panel,
    scores,
    unanimous,
    uniform,
)

from solon.core.contracts.common import Bloc
from solon.core.contracts.s03_panel import Framing
from solon.core.contracts.s05_verdict import S5Verdict, VerdictType
from solon.core.contracts.topic import Criterion, Grade
from solon.core.seeds import seed_for
from solon.panel.aggregate.stats import AggregateParams, aggregate
from solon.panel.aggregate.verdict import (
    VerdictParams,
    option_values,
    robustness,
    tipping_points,
)

pytestmark = pytest.mark.unit

HIGH = {CAP: Grade.HIGH, NO_CAP: Grade.HIGH}
EVEN = scores(wellbeing=1, fairness=-1)
SWING = {CAP: EVEN, NO_CAP: scores(wellbeing=-1, fairness=1)}


def test_params_come_from_config(params: VerdictParams) -> None:
    assert params.weights_version == "weights_v1"
    assert params.weights[Criterion.WELLBEING] == 0.30
    assert params.quality[Grade.MODERATE] == 0.9
    assert params.rule.name == "majority_both_wordings_criteria"
    assert params.rule.date == "2026-12-21"
    assert (params.dirichlet_draws, params.dirichlet_concentration) == (10_000, 10.0)


def test_params_reject_bad_weights(params: VerdictParams) -> None:
    broken = {**params.weights, Criterion.WELLBEING: 0.5}
    with pytest.raises(ValueError, match="sum to 1"):
        replace(params, weights=broken)
    with pytest.raises(ValueError, match="five criteria"):
        replace(params, weights={Criterion.WELLBEING: 1.0})
    zero = {**params.weights, Criterion.WELLBEING: 0.0, Criterion.FAIRNESS: 0.5}
    with pytest.raises(ValueError, match="positive"):
        replace(params, weights=zero)


def test_clear_winner_is_a_verdict(params: VerdictParams) -> None:
    out = decide(aggregate_of({CAP: uniform(2), NO_CAP: uniform(-2)}), HIGH, params=params)
    assert out.verdict_type == VerdictType.VERDICT and out.option_id == CAP
    assert out.runner_up == NO_CAP
    assert out.V == {CAP: 2.0, NO_CAP: -2.0} and out.margin == 4.0
    assert out.robustness == 1.0
    assert out.conditions.all_met()
    assert out.tipping_points == ()
    assert out.per_bloc_rank == dict.fromkeys(Bloc, 1)
    assert out.weights_version == "weights_v1" and out.rng_seed == seed_for(TOPIC)


def test_margin_and_robustness_are_reported_and_do_not_decide(params: VerdictParams) -> None:
    out = decide(aggregate_of(SWING), HIGH, params=params)
    assert out.verdict_type == VerdictType.VERDICT  # every answer picks it, and it leads V
    assert out.margin == pytest.approx(0.2)
    assert 0.5 < out.robustness < 0.8
    assert {t.criterion for t in out.tipping_points} == {Criterion.WELLBEING, Criterion.FAIRNESS}


def test_a_dead_heat_on_the_criteria_is_never_a_verdict(
    params: VerdictParams,
) -> None:
    wide = {CAP: scores(wellbeing=2), NO_CAP: scores(sustainability=2, evidence_reversibility=2)}
    out = decide(aggregate_of(wide), HIGH, params=params)
    assert out.margin == pytest.approx(0.0)  # .6 against 2 * .15 * 2 = .6, a dead heat
    assert out.verdict_type == VerdictType.VALUES_QUESTION and out.conditions.failed() == (
        "criteria",
    )


THREE_A = {"a": uniform(2), "b": uniform(1), "c": uniform(0)}


def test_one_bloc_carrying_the_lead_shows_in_the_lobo_gap(params: VerdictParams) -> None:
    grades = dict.fromkeys(THREE_A, Grade.HIGH)
    solo = {
        b: {"a": uniform(0), "b": uniform(0), "c": uniform(0)}
        for b in (Bloc.EU, Bloc.CHINA, Bloc.ROW)
    }
    carried = aggregate_of(
        THREE_A, bloc_scores={**solo, Bloc.US: {"a": uniform(8), "b": uniform(0), "c": uniform(0)}}
    )
    out = decide(carried, grades, params=params)
    assert out.option_id == "a" and out.lobo_min_gap == pytest.approx(0.0)
    assert out.per_bloc_rank[Bloc.US] == 1


def test_a_conflicted_bloc_is_left_out_of_lobo(params: VerdictParams) -> None:
    grades = dict.fromkeys(THREE_A, Grade.HIGH)
    dissent = {"a": uniform(-9), "b": uniform(9), "c": uniform(0)}
    dissenting = aggregate_of(THREE_A, bloc_scores={Bloc.US: dissent}, conflicted=[Bloc.US])
    out = decide(dissenting, grades, params=params)
    assert out.lobo_min_gap > 0
    assert out.per_bloc_rank[Bloc.US] == 3  # still reported on the bloc's own V


def test_a_lead_under_one_framing_only_shows_in_the_framing_gap(params: VerdictParams) -> None:
    base = {CAP: uniform(2), NO_CAP: uniform(1)}
    flip = {CAP: uniform(1), NO_CAP: uniform(2)}
    steady = aggregate_of(base, lofo={Framing.A: base, Framing.B: base})
    assert decide(steady, HIGH, params=params).framing_min_gap == pytest.approx(1.0)
    shaky = aggregate_of(base, lofo={Framing.A: flip, Framing.B: base})
    out = decide(shaky, HIGH, params=params)
    assert out.framing_min_gap == pytest.approx(-1.0)
    assert decide(aggregate_of(base), HIGH, params=params).framing_min_gap is None


def test_old_s4_without_bloc_scores_asks_for_a_rerun(params: VerdictParams) -> None:
    agg = aggregate_of({CAP: uniform(2), NO_CAP: uniform(-2)}).model_copy(
        update={"bloc_criterion_scores": {}}
    )
    with pytest.raises(ValueError, match="from-stage s04_aggregate"):
        decide(agg, HIGH, params=params)


def test_criterion_leaders_and_the_stance_split_flag(params: VerdictParams) -> None:
    agg = aggregate_of(
        {CAP: scores(wellbeing=2, fairness=1), NO_CAP: scores(wellbeing=1, fairness=1)}
    )
    out = decide(agg, HIGH, params=params)
    assert out.criterion_leaders[Criterion.WELLBEING] == CAP
    assert out.criterion_leaders[Criterion.FAIRNESS] is None
    assert out.flags == ()  # aggregate_of has a neutral (tied) support_S
    split = agg.model_copy(update={"support_S": {CAP: 0.0, NO_CAP: 1.0}})
    assert decide(split, HIGH, params=params).flags == (f"stance_split:{CAP}",)


def test_evidence_grade_scales_v_and_can_change_the_winner(params: VerdictParams) -> None:
    agg = aggregate_of({CAP: uniform(1.0), NO_CAP: uniform(0.9)})
    even = decide(agg, HIGH, params=params)
    assert even.option_id == CAP
    graded = decide(agg, {CAP: Grade.LOW, NO_CAP: Grade.HIGH}, params=params)
    assert graded.option_id == NO_CAP and graded.V == {CAP: 0.75, NO_CAP: 0.9}
    ungraded = decide(agg, {NO_CAP: Grade.HIGH}, params=params)  # no evidence for cap: very_low
    assert ungraded.V[CAP] == 0.6 and ungraded.option_id == NO_CAP


def test_tipping_points_are_found_by_bisection_in_either_direction(params: VerdictParams) -> None:
    agg = aggregate_of({CAP: scores(wellbeing=2), NO_CAP: scores(sustainability=2)})
    out = decide(agg, HIGH, params=params)
    assert out.option_id == CAP and out.margin == pytest.approx(0.3)
    points = {t.criterion: t for t in out.tipping_points}
    assert set(points) == {Criterion.SUSTAINABILITY, Criterion.WELLBEING}
    up, down = points[Criterion.SUSTAINABILITY], points[Criterion.WELLBEING]
    assert up.base_weight == 0.15 and up.flip_weight == pytest.approx(0.6 / 2.3, abs=2e-6)
    assert down.base_weight == 0.30 and down.flip_weight == pytest.approx(0.3 / 1.7, abs=2e-6)
    assert up.flips_to == down.flips_to == NO_CAP
    for criterion, point in points.items():  # the published weight is already past the flip
        w = {c: (point.flip_weight if c == criterion else v) for c, v in params.weights.items()}
        rest = sum(v for c, v in params.weights.items() if c != criterion)
        w = {c: v if c == criterion else v * (1 - point.flip_weight) / rest for c, v in w.items()}
        v = option_values(agg.criterion_scores, HIGH, params, w)
        assert v[NO_CAP] > v[CAP]


def test_tipping_point_flips_to_the_option_that_then_leads(params: VerdictParams) -> None:
    three = {
        "a": scores(wellbeing=2),
        "b": scores(sustainability=2),
        "c": scores(fairness=1.2, rights=1.2),
    }
    points = tipping_points(three, dict.fromkeys(three, Grade.HIGH), params, "a")
    assert points and all(t.flips_to in {"b", "c"} for t in points)
    by = {t.criterion: t.flips_to for t in points}
    assert by[Criterion.SUSTAINABILITY] == "b" and by[Criterion.FAIRNESS] == "c"


def test_tradeoffs_name_who_gains_on_each_criterion(params: VerdictParams) -> None:
    agg = aggregate_of({CAP: scores(wellbeing=2), NO_CAP: scores(sustainability=2)})
    out = decide(agg, HIGH, params=params)
    by = {t.criterion: t for t in out.tradeoffs}
    assert (by[Criterion.WELLBEING].favours, by[Criterion.WELLBEING].delta) == (CAP, 2.0)
    assert (by[Criterion.SUSTAINABILITY].favours, by[Criterion.SUSTAINABILITY].delta) == (
        NO_CAP,
        2.0,
    )
    assert (by[Criterion.FAIRNESS].favours, by[Criterion.FAIRNESS].delta) == (
        CAP,
        0.0,
    )  # tie: leader
    assert len(out.tradeoffs) == len(Criterion)


def test_seed_is_derived_from_the_topic_id() -> None:
    assert seed_for(TOPIC) == 412_207_787 and seed_for(TOPIC) < 2**32
    assert seed_for(TOPIC) != seed_for("20261102-other-topic-ffff")


def test_dirichlet_robustness_is_seeded_and_reproducible(params: VerdictParams) -> None:
    args = (SWING, HIGH, params, CAP)
    first = robustness(*args, seed=seed_for(TOPIC))
    assert first == robustness(*args, seed=seed_for(TOPIC))
    assert first != robustness(*args, seed=1)
    assert first == pytest.approx(0.6885, abs=1e-4)  # pinned: a numpy stream change shows up here


def test_dirichlet_robustness_of_a_symmetric_pair_is_one_half(params: VerdictParams) -> None:
    flat_weights = {c: 0.2 for c in Criterion}
    symmetric = replace(params, weights=flat_weights)
    r = robustness(SWING, HIGH, symmetric, CAP, seed=7)
    assert r == pytest.approx(0.5, abs=0.03)


def test_higher_concentration_keeps_the_weights_near_the_base_and_raises_robustness(
    params: VerdictParams,
) -> None:
    agg = aggregate_of(
        {CAP: scores(wellbeing=2), NO_CAP: scores(sustainability=2)}
    ).criterion_scores
    low = robustness(agg, HIGH, replace(params, dirichlet_concentration=3), CAP, seed=3)
    mid = robustness(agg, HIGH, params, CAP, seed=3)
    high = robustness(agg, HIGH, replace(params, dirichlet_concentration=300), CAP, seed=3)
    assert low < mid < high <= 1.0


def test_decide_is_deterministic_and_round_trips(params: VerdictParams) -> None:
    agg = aggregate_of(SWING)
    a, b = decide(agg, HIGH, params=params), decide(agg, HIGH, params=params)
    assert a.model_dump_json() == b.model_dump_json()
    assert S5Verdict.model_validate_json(a.model_dump_json()) == a
    moved = agg.model_copy(update={"topic_id": "20261102-other-topic-ffff"})
    assert decide(moved, HIGH, params=params).rng_seed != a.rng_seed


def test_two_options_are_the_minimum(params: VerdictParams) -> None:
    with pytest.raises(ValueError, match="two options"):
        decide(aggregate_of({CAP: uniform(1)}), {CAP: Grade.HIGH}, params=params)


def test_s3_to_s5_end_to_end(params: VerdictParams, agg_params: AggregateParams) -> None:
    agg = aggregate(panel(unanimous(2, -2)), (), params=agg_params)
    out = decide(agg, HIGH, params=params)
    assert out.verdict_type == VerdictType.VERDICT and out.option_id == CAP
    assert agg.topic_id == out.topic_id
