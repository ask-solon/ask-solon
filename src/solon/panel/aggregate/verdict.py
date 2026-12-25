"""S5 verdict: the rule applied to the picks, plus the weighted criteria. Pure and seeded.

``decide(aggregate, grades, panel, ...)`` turns the S3 picks and an ``S4Aggregate`` into an
``S5Verdict``. The rule itself is ``solon.panel.aggregate.rule``. The only
randomness is the Dirichlet resampling of the criterion weights, and its generator is seeded from
the topic id, so the same inputs always give the same output. Method notes: ``docs/methodology.md``.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from solon.core.config import get as config_get
from solon.core.contracts.common import Bloc
from solon.core.contracts.s03_panel import Framing, S3Panel, round_view
from solon.core.contracts.s04_aggregate import S4Aggregate
from solon.core.contracts.s05_verdict import (
    S5Verdict,
    TippingPoint,
    Tradeoff,
    VerdictRule,
    VerdictType,
)
from solon.core.contracts.topic import Criterion, Grade, OptionId
from solon.core.seeds import seed_for
from solon.panel.aggregate.rule import (
    TWO_WORDINGS,
    TooFewAnswers,
    apply_rule,
    most_picked,
    rule_from_config,
    seat_rule_from_config,
    shortfalls,
    tally,
    tally_by_wording,
)
from solon.panel.aggregate.stats import rounded

BISECT_STEPS = 40
WEIGHT_SUM_TOLERANCE = 1e-9
FLIP_DP = 6


@dataclass(frozen=True)
class VerdictParams:
    """The rules in force, the value framework weights and the robustness draws."""

    weights: Mapping[Criterion, float]
    weights_version: str
    quality: Mapping[Grade, float]
    rule: VerdictRule
    dirichlet_draws: int
    dirichlet_concentration: float
    seat_rule: VerdictRule | None = None
    """The rule for a panel with seats; ``usable_per_wording`` times the wordings is its floor."""
    usable_per_wording: int = 0

    def __post_init__(self) -> None:
        if set(self.weights) != set(Criterion):
            raise ValueError("weights must cover exactly the five criteria")
        if abs(math.fsum(self.weights.values()) - 1.0) > WEIGHT_SUM_TOLERANCE:
            raise ValueError("criterion weights must sum to 1")
        if any(w <= 0 for w in self.weights.values()):
            raise ValueError("criterion weights must be positive (Dirichlet alpha > 0)")
        if set(self.quality) != set(Grade):
            raise ValueError("quality must cover every GRADE level")
        if self.dirichlet_draws < 1 or self.dirichlet_concentration <= 0:
            raise ValueError("dirichlet draws and concentration must be positive")

    @classmethod
    def from_config(
        cls, gates: Mapping[str, object], weights_v1: Mapping[str, object]
    ) -> VerdictParams:
        s5 = config_get(gates, "s5_verdict")
        # a recorded run replays with the config of its day, which may predate the rule for seats
        seat_rule, per_wording = seat_rule_from_config(s5) if "seat_rule" in s5 else (None, 0)
        return cls(
            weights={c: float(config_get(weights_v1, f"criteria.{c.value}")) for c in Criterion},
            weights_version=str(config_get(weights_v1, "version")),
            quality={g: float(config_get(weights_v1, f"quality.{g.value}")) for g in Grade},
            rule=rule_from_config(s5),
            seat_rule=seat_rule,
            usable_per_wording=per_wording,
            dirichlet_draws=int(config_get(gates, "s5_verdict.dirichlet_draws")),
            dirichlet_concentration=float(config_get(gates, "s5_verdict.dirichlet_concentration")),
        )

    def rule_for(self, panel: S3Panel) -> VerdictRule:
        """The rule the run was asked under. ``TooFewAnswers`` below the floors of the seat rule."""
        if not panel.seats:
            return self.rule
        if self.seat_rule is None:
            raise ValueError("gates.toml [s5_verdict.seat_rule] is missing")
        counted = round_view(panel)
        wordings = _wordings(panel, counted)
        floor = self.usable_per_wording * len(wordings)
        if short := shortfalls(counted.picks, len(panel.seats), wordings, floor):
            raise TooFewAnswers(f"too few usable answers for a result: {', '.join(short)}")
        return self.seat_rule


Scores = Mapping[OptionId, Mapping[Criterion, float]]
Grades = Mapping[OptionId, Grade | None]
"""None: S1 gave no grade, because no argument for the option is one a study could settle."""


def quality_of(option: OptionId, grades: Grades, params: VerdictParams) -> float:
    """q_o. An option without evidence gets the lowest multiplier. One that has no grade because no
    study could settle its arguments gets the mean of the graded options (1 when there are none), so
    that the evidence counts neither for nor against it."""
    grade = grades.get(option, Grade.VERY_LOW)
    if grade is not None:
        return params.quality[grade]
    others = [params.quality[g] for g in grades.values() if g is not None]
    return rounded(math.fsum(others) / len(others)) if others else 1.0


def option_values(
    scores: Scores,
    grades: Grades,
    params: VerdictParams,
    weights: Mapping[Criterion, float] | None = None,
) -> dict[OptionId, float]:
    """V_o = (sum_c w_c * s_{o,c}) * q_o, under ``weights`` (default: the framework weights)."""
    w = params.weights if weights is None else weights
    return {
        o: math.fsum(w[c] * scores[o][c] for c in Criterion) * quality_of(o, grades, params)
        for o in scores
    }


def ranked(values: Mapping[OptionId, float]) -> list[OptionId]:
    """Option ids best first on the published (rounded) V; ties break on the option id."""
    return sorted(values, key=lambda o: (-rounded(values[o]), o))


def robustness(
    scores: Scores,
    grades: Grades,
    params: VerdictParams,
    leader: OptionId,
    seed: int,
) -> float:
    """Share of Dirichlet(concentration * w) weight draws under which ``leader`` still has top V."""
    options = list(scores)
    matrix = np.array(
        [[scores[o][c] * quality_of(o, grades, params) for c in Criterion] for o in options]
    )
    alpha = np.array([params.dirichlet_concentration * params.weights[c] for c in Criterion])
    draws = np.random.default_rng(seed).dirichlet(alpha, size=params.dirichlet_draws)
    winners = np.argmax(draws @ matrix.T, axis=1)
    return int(np.count_nonzero(winners == options.index(leader))) / params.dirichlet_draws


def _reweighted(
    params: VerdictParams, criterion: Criterion, x: float
) -> dict[Criterion, float] | None:
    """Weights with ``criterion`` at ``x`` and the others scaled to keep the sum at 1."""
    base = params.weights[criterion]
    if base >= 1.0:
        return None
    scale = (1.0 - x) / (1.0 - base)
    return {c: (x if c == criterion else w * scale) for c, w in params.weights.items()}


def _gap(
    scores: Scores,
    grades: Grades,
    params: VerdictParams,
    leader: OptionId,
    criterion: Criterion,
    x: float,
) -> float:
    """Leader's V minus the best rival's V when ``criterion`` is weighted ``x``."""
    w = _reweighted(params, criterion, x)
    values = option_values(scores, grades, params, w)
    return values[leader] - max(v for o, v in values.items() if o != leader)


def _round_out(x: float, base: float) -> float:
    """Round away from ``base`` so the published weight is on the far side of the flip."""
    scaled = x * 10**FLIP_DP
    value = (math.ceil(scaled) if x >= base else math.floor(scaled)) / 10**FLIP_DP
    return min(1.0, max(0.0, value))


def tipping_points(
    scores: Scores, grades: Grades, params: VerdictParams, leader: OptionId
) -> tuple[TippingPoint, ...]:
    """Per criterion, the nearest weight (up or down) at which ``leader`` loses the lead.

    The lead is over the best of all N rivals, so ``flips_to`` may be any of them, not only the
    runner-up (a third option can overtake first when one criterion is weighted heavily).

    Found by bisection on the leader's gap, which is concave in the weight, so a crossing between
    the base weight and either end of [0, 1] is unique. A criterion that cannot flip the result is
    omitted.
    """
    points: list[TippingPoint] = []
    for criterion in Criterion:
        base = params.weights[criterion]
        if _reweighted(params, criterion, base) is None:
            continue
        best: tuple[float, float] | None = None  # (distance, flip weight)
        for end in (1.0, 0.0):
            if _gap(scores, grades, params, leader, criterion, end) >= 0:
                continue
            lo, hi = base, end
            for _ in range(BISECT_STEPS):
                mid = (lo + hi) / 2
                if _gap(scores, grades, params, leader, criterion, mid) >= 0:
                    lo = mid
                else:
                    hi = mid
            if best is None or abs(hi - base) < best[0]:
                best = (abs(hi - base), _round_out(hi, base))
        if best is None:
            continue
        flip = best[1]
        flipped = option_values(scores, grades, params, _reweighted(params, criterion, flip))
        points.append(
            TippingPoint(
                criterion=criterion,
                base_weight=base,
                flip_weight=flip,
                flips_to=min(flipped, key=lambda o: (-flipped[o], o)),  # raw V, not rounded
            )
        )
    return tuple(points)


def tradeoffs(scores: Scores, leader: OptionId, runner_up: OptionId) -> tuple[Tradeoff, ...]:
    """Per criterion: which of leader and runner-up scores higher (leader on a tie), by how much."""
    result = []
    for criterion in Criterion:
        diff = scores[runner_up][criterion] - scores[leader][criterion]
        result.append(
            Tradeoff(
                criterion=criterion,
                favours=runner_up if diff > 0 else leader,
                delta=rounded(abs(diff)),
            )
        )
    return tuple(result)


def _best_gap(scores: Scores, grades: Grades, params: VerdictParams, leader: OptionId) -> float:
    """Leader's V minus the best rival's V, unrounded, under the framework weights."""
    values = option_values(scores, grades, params)
    return values[leader] - max(v for o, v in values.items() if o != leader)


def _pool(
    per_bloc: Mapping[Bloc, Scores], weights: Mapping[Bloc, float], skip: Bloc | None = None
) -> dict[OptionId, dict[Criterion, float]]:
    """Weighted pool of the bloc criterion scores, ``skip`` left out and the rest renormalised."""
    kept = {b: w for b, w in weights.items() if b is not skip and w > 0}
    total = math.fsum(kept.values())
    first = next(iter(per_bloc.values()))
    return {
        o: {c: math.fsum(w / total * per_bloc[b][o][c] for b, w in kept.items()) for c in Criterion}
        for o in first
    }


def leave_one_bloc_out(
    agg: S4Aggregate, grades: Grades, params: VerdictParams, leader: OptionId
) -> dict[Bloc, float]:
    """Per non-conflicted bloc: the leader's V gap over the best rival with that bloc removed."""
    if not agg.bloc_criterion_scores:
        raise ValueError("S4 lacks bloc_criterion_scores: re-run --from-stage s04_aggregate")
    return {
        b: _best_gap(
            _pool(agg.bloc_criterion_scores, agg.bloc_weights, skip=b), grades, params, leader
        )
        for b, w in agg.bloc_weights.items()
        if w > 0
    }


def leave_one_framing_out(
    agg: S4Aggregate, grades: Grades, params: VerdictParams, leader: OptionId
) -> dict[Framing, float]:
    """Per framing in S4's leave-one-framing-out pools: the leader's V gap over the best rival."""
    return {
        f: _best_gap(scores, grades, params, leader)
        for f, scores in agg.lofo_criterion_scores.items()
    }


def bloc_ranks_on_v(
    agg: S4Aggregate, grades: Grades, params: VerdictParams, leader: OptionId
) -> dict[Bloc, int]:
    """The leader's rank (1 = best) on each answering bloc's own V; ties break on the option id."""
    return {
        b: ranked(option_values(agg.bloc_criterion_scores[b], grades, params)).index(leader) + 1
        for b in Bloc
        if b in agg.bloc_criterion_scores
    }


def criterion_leaders(scores: Scores) -> dict[Criterion, OptionId | None]:
    """The option with the top published score per criterion, ``None`` when two share it."""
    result: dict[Criterion, OptionId | None] = {}
    for c in Criterion:
        top = max(rounded(scores[o][c]) for o in scores)
        tied = [o for o in scores if rounded(scores[o][c]) == top]
        result[c] = tied[0] if len(tied) == 1 else None
    return result


def _wordings(panel: S3Panel, counted: S3Panel) -> tuple[Framing, ...]:
    """What the rule counts: both rounds whenever there are rounds, even one without picks."""
    if panel.two_rounds:
        return (Framing.A, Framing.B)
    return tuple(dict.fromkeys(p.framing for p in counted.picks))


def decide(
    aggregate: S4Aggregate,
    grades: Grades,
    panel: S3Panel,
    *,
    params: VerdictParams,
) -> S5Verdict:
    """The S5 output: ``verdict`` only when the picks pass the rule, else ``values_question``.

    Works for any N >= 2 scored options: ``runner_up`` is the second on published V, ``margin`` the
    gap to it, and robustness the share of weight draws where the leader beats all N - 1 rivals.
    """
    if not panel.picks:
        raise ValueError("S3 has no picks: re-run --from-stage s03_panel")
    rule = params.rule_for(panel)
    scores = aggregate.criterion_scores
    if len(scores) < 2:
        raise ValueError("a verdict needs at least two options")
    seed = seed_for(aggregate.topic_id)
    values = option_values(scores, grades, params)
    order = ranked(values)
    leader, runner_up = order[0], order[1]
    published = {o: rounded(v) for o, v in values.items()}
    margin = rounded(published[leader] - published[runner_up])
    share = robustness(scores, grades, params, leader, seed)
    lobo = leave_one_bloc_out(aggregate, grades, params, leader)
    lofo = leave_one_framing_out(aggregate, grades, params, leader)
    total = tally(tuple(scores), panel.picks)
    by_wording = tally_by_wording(tuple(scores), round_view(panel).picks)
    wordings = _wordings(panel, round_view(panel)) if panel.seats else TWO_WORDINGS
    conditions = apply_rule(total, by_wording, published, wordings)
    support = aggregate.support_S
    top_support = max(support.values())
    stance_leaders = [o for o, v in support.items() if v == top_support]
    split = (
        [f"stance_split:{leader}"]
        if len(stance_leaders) == 1 and stance_leaders[0] != leader
        else []
    )
    return S5Verdict(
        topic_id=aggregate.topic_id,
        rule=rule,
        tally=total,
        tally_by_wording=by_wording,
        most_picked=most_picked(total),
        verdict_type=VerdictType.VERDICT if conditions.all_met() else VerdictType.VALUES_QUESTION,
        option_id=leader,
        runner_up=runner_up,
        V=published,
        margin=margin,
        robustness=rounded(share),
        per_bloc_rank=bloc_ranks_on_v(aggregate, grades, params, leader),
        conditions=conditions,
        lobo_min_gap=rounded(min(lobo.values())),
        lobo_gaps={b: rounded(g) for b, g in lobo.items()},
        framing_min_gap=rounded(min(lofo.values())) if lofo else None,
        criterion_leaders=criterion_leaders(scores),
        best_grade=min(
            (g for o in scores if (g := grades.get(o, Grade.VERY_LOW)) is not None),
            key=list(Grade).index,
            default=None,
        ),
        flags=tuple(split),
        tipping_points=tipping_points(scores, grades, params, leader),
        tradeoffs=tradeoffs(scores, leader, runner_up),
        weights_version=params.weights_version,
        weights=dict(params.weights),
        quality={o: quality_of(o, grades, params) for o in scores},
        rng_seed=seed,
    )
