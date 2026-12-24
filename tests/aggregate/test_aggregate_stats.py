"""S4: bloc weights, medians, dispersion and the conflicted-bloc rule (4 blocs, decision D2)."""

from __future__ import annotations

import pytest
from aggregate_toy import CAP, NO_CAP, flat, four_blocs, panel, unanimous

from solon.core.contracts.common import Bloc
from solon.core.contracts.s03_panel import Framing
from solon.core.contracts.s04_aggregate import S4Aggregate
from solon.panel.aggregate.stats import (
    EU27,
    AggregateParams,
    AggregationError,
    aggregate,
    bloc_weights,
    conflicted_blocs,
    rounded,
)

pytestmark = pytest.mark.unit


def run(spec, agg_params: AggregateParams, involved=(), **kw) -> S4Aggregate:
    return aggregate(panel(spec, **kw.pop("panel", {})), involved, params=agg_params, **kw)


def test_params_come_from_config(agg_params: AggregateParams) -> None:
    assert agg_params.dispersion_flag_above == 1.0


def test_clear_winner(agg_params: AggregateParams) -> None:
    out = run(unanimous(2, -2), agg_params)
    assert out.bloc_weights == dict.fromkeys(Bloc, 0.25)
    assert out.conflicted_blocs == ()
    assert out.support_S == {CAP: 2.0, NO_CAP: -2.0}
    assert out.cross_region_B == {CAP: 2.0, NO_CAP: -2.0}
    assert out.dispersion_D == {CAP: 0.0, NO_CAP: 0.0}
    assert out.regionally_contested == ()
    assert all(r == (CAP, NO_CAP) for r in out.bloc_ranks.values())
    assert out.criterion_scores[CAP]["wellbeing"] == 2.0


def test_near_tie_gives_equal_support_and_a_stable_rank_order(agg_params: AggregateParams) -> None:
    out = run(unanimous(0, 0), agg_params)
    assert out.support_S == {CAP: 0.0, NO_CAP: 0.0}
    assert all(r == (CAP, NO_CAP) for r in out.bloc_ranks.values())  # tie breaks on option id


def test_blocs_weigh_equally_whatever_their_size(agg_params: AggregateParams) -> None:
    spec = four_blocs(
        us=[flat(2, -2)] * 4, eu=[flat(-2, 2)], china=[flat(2, -2)] * 3, row=[flat(-2, 2)] * 2
    )
    out = run(spec, agg_params)
    assert out.bloc_medians[Bloc.EU][CAP] == -2.0
    assert out.support_S[CAP] == 0.0  # two blocs for, two against, each 1/4


def test_bloc_median_is_robust_to_one_outlier_model_but_b_uses_the_mean(
    agg_params: AggregateParams,
) -> None:
    outlier = [flat(2, 0), flat(2, 0), flat(-2, 0)]
    out = run(
        four_blocs(us=outlier, eu=[flat(2, 0)], china=[flat(2, 0)], row=[flat(2, 0)]), agg_params
    )
    assert out.bloc_medians[Bloc.US][CAP] == 2.0
    assert out.support_S[CAP] == 2.0
    assert out.cross_region_B[CAP] == rounded((2 + 2 - 2) / 3)  # US bloc mean is the minimum


def test_model_mean_averages_over_samples(agg_params: AggregateParams) -> None:
    spec = four_blocs(*([[{CAP: [2, 0], NO_CAP: [-1, -1]}]] * 4))
    out = run(spec, agg_params)
    assert out.model_means["us/m0"] == {CAP: 1.0, NO_CAP: -1.0}


def test_conflicted_eu_has_weight_zero_and_the_rest_renormalise(
    agg_params: AggregateParams,
) -> None:
    spec = four_blocs(us=[flat(2, -2)], eu=[flat(-2, 2)], china=[flat(2, -2)], row=[flat(2, -2)])
    open_eu = run(spec, agg_params, involved=("BRA",))  # not a home state: nobody conflicted
    assert open_eu.conflicted_blocs == ()
    assert open_eu.support_S[CAP] == 1.0  # (2 - 2 + 2 + 2) / 4

    out = run(spec, agg_params, involved=("DEU", "FRA"))
    assert out.conflicted_blocs == (Bloc.EU,)
    assert out.bloc_weights[Bloc.EU] == 0.0
    assert out.bloc_weights[Bloc.US] == pytest.approx(1 / 3)
    assert sum(out.bloc_weights.values()) == pytest.approx(1.0)
    assert out.support_S[CAP] == 2.0  # the EU view no longer counts towards S
    assert out.cross_region_B[CAP] == 2.0  # nor does it set the B_o minimum
    assert out.dispersion_D[CAP] == 4.0  # but D_o still spans all four blocs
    assert out.regionally_contested == (CAP, NO_CAP)


def test_each_home_state_conflicts_its_own_bloc_and_row_never() -> None:
    assert conflicted_blocs(["USA"]) == (Bloc.US,)
    assert conflicted_blocs(["CHN"]) == (Bloc.CHINA,)
    assert conflicted_blocs(["FRA"]) == (Bloc.EU,)
    assert conflicted_blocs(["USA", "CHN", "DEU"]) == (Bloc.US, Bloc.EU, Bloc.CHINA)
    assert conflicted_blocs(["BRA", "IND", "JPN"]) == ()
    assert len(EU27) == 27 and "GBR" not in EU27
    assert bloc_weights([Bloc.US, Bloc.EU]) == {
        Bloc.US: 0.0,
        Bloc.EU: 0.0,
        Bloc.CHINA: 0.5,
        Bloc.ROW: 0.5,
    }
    with pytest.raises(AggregationError, match="row"):
        bloc_weights([Bloc.ROW])


def test_eu_outlier_raises_the_dispersion_flag(agg_params: AggregateParams) -> None:
    eu_apart = four_blocs(
        us=[flat(1, -1)], eu=[flat(-1, 1)], china=[flat(1, -1)], row=[flat(1, -1)]
    )
    out = run(eu_apart, agg_params)
    assert out.dispersion_D == {CAP: 2.0, NO_CAP: 2.0}
    assert out.regionally_contested == (CAP, NO_CAP)
    assert out.bloc_ranks[Bloc.EU] == (NO_CAP, CAP)
    assert out.bloc_ranks[Bloc.US] == (CAP, NO_CAP)


def test_dispersion_flag_needs_strictly_more_than_the_threshold(
    agg_params: AggregateParams,
) -> None:
    exactly = four_blocs(us=[flat(1, 0)], eu=[flat(0, 0)], china=[flat(1, 0)], row=[flat(1, 0)])
    out = run(exactly, agg_params)
    assert out.dispersion_D[CAP] == 1.0
    assert out.regionally_contested == ()
    wide = four_blocs(us=[flat(2, 0)], eu=[flat(0, 0)], china=[flat(2, 0)], row=[flat(2, 0)])
    assert run(wide, agg_params).regionally_contested == (CAP,)
    stricter = AggregateParams(dispersion_flag_above=0.5)
    assert run(exactly, stricter).regionally_contested == (CAP,)


def test_unextracted_answers_carry_no_stance(agg_params: AggregateParams) -> None:
    spec = {**unanimous(2, -2), "us/skipped": (Bloc.US, flat(-2, 2))}
    out = aggregate(panel(spec, skip_extraction=["us/skipped"]), (), params=agg_params)
    assert "us/skipped" not in out.model_means
    assert out.support_S[CAP] == 2.0


def test_case_support_counts_answers_and_blocs(agg_params: AggregateParams) -> None:
    spec = unanimous(1, -1)
    cites = {"us/m0": ["case01"], "eu/m0": ["case01", "case02"], "row/m1": ["case02"]}
    out = aggregate(panel(spec, cites=cites), (), params=agg_params, case_ids=["case03"])
    assert out.case_support["case01"].answers == 2
    assert out.case_support["case01"].blocs == (Bloc.US, Bloc.EU)
    assert out.case_support["case02"].blocs == (Bloc.EU, Bloc.ROW)
    assert out.case_support["case03"].answers == 0 and out.case_support["case03"].blocs == ()


def test_a_bloc_without_answers_is_an_error(agg_params: AggregateParams) -> None:
    spec = {k: v for k, v in unanimous(1, -1).items() if v[0] != Bloc.CHINA}
    with pytest.raises(AggregationError, match="china"):
        run(spec, agg_params)


def test_extractions_that_disagree_on_options_are_an_error(agg_params: AggregateParams) -> None:
    spec = {**unanimous(1, -1), "row/odd": (Bloc.ROW, {CAP: [1], "third": [0]})}
    with pytest.raises(AggregationError, match="options differ"):
        run(spec, agg_params)


def test_aggregate_is_deterministic_and_pure(agg_params: AggregateParams) -> None:
    spec = four_blocs(
        us=[flat(2, -1), flat(1, 0)], eu=[flat(0, 1)], china=[flat(1, 1)], row=[flat(-1, 2)]
    )
    a, b = run(spec, agg_params), run(spec, agg_params)
    assert a.model_dump_json() == b.model_dump_json()
    assert S4Aggregate.model_validate_json(a.model_dump_json()) == a


def test_rounding_stabilises_floats_and_drops_negative_zero() -> None:
    assert rounded(1 / 3) == 0.333333
    assert str(rounded(-1e-9)) == "0.0"


def test_bloc_scores_pool_back_to_the_criterion_scores(agg_params: AggregateParams) -> None:
    spec = four_blocs(*([[flat(2, -1), flat(0, 1)]] * 3), [flat(2, 0)])
    out = run(spec, agg_params, involved=("USA",))
    for o in (CAP, NO_CAP):
        for c in out.criterion_scores[o]:
            pooled = sum(
                w * out.bloc_criterion_scores[b][o][c] for b, w in out.bloc_weights.items()
            )
            assert pooled == pytest.approx(out.criterion_scores[o][c], abs=1e-5)
    assert out.lofo_criterion_scores == {}  # one framing only


def test_lofo_pools_leave_each_framing_out(agg_params: AggregateParams) -> None:
    two = {CAP: [2, 0], NO_CAP: [0, 0]}
    base = panel(four_blocs(*([[two]] * 4)))
    # sample 0 stays framing A, sample 1 becomes framing B
    answers = tuple(
        a.model_copy(update={"framing": Framing.B}) if a.sample_idx == 1 else a
        for a in base.answers
    )
    mixed = base.model_copy(update={"answers": answers, "framings": (Framing.A, Framing.B)})
    out = aggregate(mixed, (), params=agg_params)
    assert set(out.lofo_criterion_scores) == {Framing.A, Framing.B}
    assert out.lofo_criterion_scores[Framing.A][CAP]["wellbeing"] == 0.0  # B's answer only
    assert out.lofo_criterion_scores[Framing.B][CAP]["wellbeing"] == 2.0
    assert out.criterion_scores[CAP]["wellbeing"] == 1.0
