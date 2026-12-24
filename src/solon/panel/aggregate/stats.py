"""S4 aggregation: from the panel's extracted stances to bloc statistics. Pure and deterministic.

``aggregate(panel, involved_states, params=...)`` turns an ``S3Panel`` into an ``S4Aggregate``. It
does no I/O and draws no random numbers, so the same S3 output always gives the same S4 output
(the stage replays identically, even under ``mock``). Method notes: ``docs/methodology.md``.

Floats are rounded to ``ROUND_DP`` places on output, so the stored hash does not depend on
last-bit noise in the intermediate arithmetic.
"""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass

from solon.core.config import get as config_get
from solon.core.contracts.common import Bloc
from solon.core.contracts.s03_panel import Extraction, Framing, S3Panel, round_view
from solon.core.contracts.s04_aggregate import CaseSupport, S4Aggregate
from solon.core.contracts.topic import Criterion, OptionId

ROUND_DP = 6

_EU27_CODES = (
    "AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU "
    "SVK SVN ESP SWE"
)
EU27: frozenset[str] = frozenset(_EU27_CODES.split())
HOME_STATES: Mapping[Bloc, frozenset[str]] = {
    Bloc.US: frozenset({"USA"}),
    Bloc.EU: EU27,
    Bloc.CHINA: frozenset({"CHN"}),
}
"""Home states of the blocs that can be conflicted. ``row`` has none and is never conflicted."""


class AggregationError(ValueError):
    """The panel cannot be aggregated (a bloc without answers, or options that disagree)."""


@dataclass(frozen=True)
class AggregateParams:
    """Thresholds read from ``config/gates.toml``; never inline a number in this module."""

    dispersion_flag_above: float

    @classmethod
    def from_config(cls, gates: Mapping[str, object]) -> AggregateParams:
        return cls(
            dispersion_flag_above=float(config_get(gates, "s4_aggregate.dispersion_flag_above"))
        )


def rounded(value: float) -> float:
    return round(value, ROUND_DP) + 0.0  # + 0.0 turns -0.0 into 0.0


def conflicted_blocs(
    involved_states: Collection[str],
    home_states: Mapping[Bloc, frozenset[str]] = HOME_STATES,
) -> tuple[Bloc, ...]:
    """Blocs whose home state is named by the topic. ``row`` is never conflicted."""
    involved = set(involved_states)
    return tuple(b for b in Bloc if b != Bloc.ROW and home_states.get(b, frozenset()) & involved)


def bloc_weights(conflicted: Collection[Bloc]) -> dict[Bloc, float]:
    """1/4 per bloc, 0 for a conflicted bloc, renormalised so the weights sum to 1 (decision )."""
    if Bloc.ROW in conflicted:
        raise AggregationError("row is never conflicted")
    raw = {b: 0.0 if b in conflicted else 1.0 / len(Bloc) for b in Bloc}
    total = math.fsum(raw.values())
    return {b: w / total for b, w in raw.items()}


def seat_weights(members: Mapping[Bloc, Collection[str]]) -> dict[Bloc, float]:
    """Each bloc's share of the companies that answered: every company counts the same."""
    total = sum(len(ms) for ms in members.values())
    return {b: len(ms) / total for b, ms in members.items()}


def _options(extractions: Iterable[Extraction]) -> tuple[OptionId, ...]:
    """The option ids, in first-seen order; every extraction must score exactly the same set."""
    options: tuple[OptionId, ...] = ()
    for e in extractions:
        if not options:
            options = tuple(e.stance)
        keys = set(e.stance)
        if keys != set(options) or set(e.criterion_scores) != keys:
            raise AggregationError(f"{e.answer_id}: options differ from the other extractions")
        for option, scores in e.criterion_scores.items():
            if set(scores) != set(Criterion):
                raise AggregationError(f"{e.answer_id}: {option} lacks some criterion scores")
    if len(options) < 2:
        raise AggregationError("need at least two options and one extraction")
    return options


def model_scores(
    panel: S3Panel, options: tuple[OptionId, ...], without: Framing | None = None
) -> tuple[
    dict[str, Bloc],
    dict[str, dict[OptionId, float]],
    dict[str, dict[OptionId, dict[Criterion, float]]],
]:
    """Per model: its bloc, s_{m,o} and s_{m,o,c}, each the mean over its framings and samples.

    ``without`` leaves one framing's answers out (the leave-one-framing-out pools).
    """
    by_id = {e.answer_id: e for e in panel.extractions}
    stances: dict[str, list[Extraction]] = defaultdict(list)
    bloc_of: dict[str, Bloc] = {}
    for answer in panel.answers:
        extraction = by_id.get(answer.answer_id)
        if extraction is None or (without is not None and answer.framing is without):
            continue  # an unextracted answer carries no stance
        bloc_of.setdefault(answer.model_id, answer.bloc)
        if bloc_of[answer.model_id] != answer.bloc:
            raise AggregationError(f"{answer.model_id} is listed under two blocs")
        stances[answer.model_id].append(extraction)
    means = {
        m: {o: statistics.mean(e.stance[o] for e in es) for o in options}
        for m, es in stances.items()
    }
    crit = {
        m: {
            o: {c: statistics.mean(e.criterion_scores[o][c] for e in es) for c in Criterion}
            for o in options
        }
        for m, es in stances.items()
    }
    return bloc_of, means, crit


def pooled_criteria(
    crit: Mapping[str, Mapping[OptionId, Mapping[Criterion, float]]],
    bloc_of: Mapping[str, Bloc],
    options: Iterable[OptionId],
    weights: Mapping[Bloc, float] | None,
) -> tuple[
    dict[Bloc, dict[OptionId, dict[Criterion, float]]], dict[OptionId, dict[Criterion, float]]
]:
    """Per-bloc medians of the models' criterion scores, and their ``weights``-weighted pool.

    Raises ``AggregationError`` when a bloc has no model in ``crit``. ``weights=None`` (a panel with
    seats) counts every company the same instead: bloc means weighted by how many companies each
    bloc has, which is the plain mean over the companies. A bloc nobody answers for is left out.
    """
    options = tuple(options)
    members = {b: [m for m in crit if bloc_of[m] == b] for b in Bloc}
    middle = statistics.median
    if weights is None:
        members = {b: ms for b, ms in members.items() if ms}
        weights = seat_weights(members)
        middle = statistics.mean
    empty = [b.value for b, ms in members.items() if not ms]
    if empty:
        raise AggregationError(f"no extracted answers from bloc(s): {', '.join(empty)}")
    per_bloc = {
        b: {o: {c: middle(crit[m][o][c] for m in members[b]) for c in Criterion} for o in options}
        for b in members
    }
    pooled = {
        o: {c: math.fsum(weights[b] * per_bloc[b][o][c] for b in members) for c in Criterion}
        for o in options
    }
    return per_bloc, pooled


def leave_one_framing_out(
    panel: S3Panel, options: tuple[OptionId, ...], weights: Mapping[Bloc, float] | None
) -> dict[Framing, dict[OptionId, dict[Criterion, float]]]:
    """Pooled criterion scores with one framing's answers left out, per framing.

    Only with at least two framings; a framing whose removal empties a bloc is skipped.
    """
    panel = round_view(panel)  # with two rounds, one round is left out at a time
    present = tuple(dict.fromkeys(a.framing for a in panel.answers))
    if len(present) < 2:
        return {}
    result: dict[Framing, dict[OptionId, dict[Criterion, float]]] = {}
    for framing in present:
        bloc_of, _, crit = model_scores(panel, options, without=framing)
        try:
            _, pooled = pooled_criteria(crit, bloc_of, options, weights)
        except AggregationError:
            continue
        result[framing] = pooled
    return result


def case_support(panel: S3Panel, case_ids: Iterable[str] = ()) -> dict[str, CaseSupport]:
    """Answers (and blocs) citing each case. ``case_ids`` adds cases nobody cited, with zero."""
    bloc_of_answer = {a.answer_id: a.bloc for a in panel.answers}
    answers: dict[str, int] = {c: 0 for c in case_ids}
    blocs: dict[str, set[Bloc]] = {c: set() for c in case_ids}
    for e in panel.extractions:
        for case in set(e.cited_case_ids):
            answers[case] = answers.get(case, 0) + 1
            blocs.setdefault(case, set()).add(bloc_of_answer[e.answer_id])
    return {
        case: CaseSupport(answers=answers[case], blocs=tuple(b for b in Bloc if b in blocs[case]))
        for case in sorted(answers)
    }


def aggregate(
    panel: S3Panel,
    involved_states: Collection[str],
    *,
    params: AggregateParams,
    case_ids: Iterable[str] = (),
    home_states: Mapping[Bloc, frozenset[str]] = HOME_STATES,
) -> S4Aggregate:
    """The S4 output for ``panel``.

    - ``s_{m,o}`` is the mean stance of model m over its framings and samples.
    - ``bloc_medians[b][o]`` is the median of ``s_{m,o}`` over the models of bloc b.
    - ``support_S[o] = sum_b w_b * bloc_median[b][o]``.
    - ``cross_region_B[o]`` is the lowest bloc mean (not median) over non-conflicted blocs.
    - ``dispersion_D[o]`` is max minus min of all four bloc medians, a conflicted bloc included.
    - ``criterion_scores[o][c]`` aggregates the per-criterion scores the same way as ``support_S``.
    - ``bloc_ranks[b]`` lists option ids best first; ties break on the option id.
    - ``bloc_criterion_scores`` and ``lofo_criterion_scores`` feed S5's leave-one-out checks.

    A panel with seats counts every company the same: ``support_S`` and ``criterion_scores`` are
    plain means over the companies, ``bloc_weights`` is each region's share of them, and a topic
    that names a country silences nobody. The regional numbers stay, as a report.
    """
    options = _options(panel.extractions)
    bloc_of, means, crit = model_scores(panel, options)
    members = {b: [m for m in means if bloc_of[m] == b] for b in Bloc}
    empty = [b.value for b, ms in members.items() if not ms]
    seated = bool(panel.seats)
    if empty and not seated:
        raise AggregationError(f"no extracted answers from bloc(s): {', '.join(empty)}")

    members = {b: ms for b, ms in members.items() if ms}
    conflicted = () if seated else conflicted_blocs(involved_states, home_states)
    weights = seat_weights(members) if seated else bloc_weights(conflicted)
    medians = {
        b: {o: statistics.median(means[m][o] for m in members[b]) for o in options} for b in members
    }
    bloc_means = {
        b: {o: statistics.mean(means[m][o] for m in members[b]) for o in options} for b in members
    }
    open_blocs = [b for b in members if b not in conflicted]
    centre = bloc_means if seated else medians
    support = {o: math.fsum(weights[b] * centre[b][o] for b in members) for o in options}
    cross = {o: min(bloc_means[b][o] for b in open_blocs) for o in options}
    spread = {
        o: rounded(max(medians[b][o] for b in members) - min(medians[b][o] for b in members))
        for o in options
    }
    pool = None if seated else weights
    bloc_crit, criterion = pooled_criteria(crit, bloc_of, options, pool)
    lofo = leave_one_framing_out(panel, options, pool)
    return S4Aggregate(
        topic_id=panel.topic_id,
        bloc_weights=weights,  # not rounded: 3 x 0.333333 would miss the contract's sum-to-1 check
        conflicted_blocs=conflicted,
        model_means={m: {o: rounded(v) for o, v in d.items()} for m, d in means.items()},
        bloc_medians={b: {o: rounded(v) for o, v in d.items()} for b, d in medians.items()},
        bloc_ranks={b: tuple(sorted(options, key=lambda o: (-medians[b][o], o))) for b in medians},
        support_S={o: rounded(v) for o, v in support.items()},
        cross_region_B={o: rounded(v) for o, v in cross.items()},
        dispersion_D=spread,
        regionally_contested=tuple(o for o in options if spread[o] > params.dispersion_flag_above),
        criterion_scores={o: {c: rounded(v) for c, v in d.items()} for o, d in criterion.items()},
        bloc_criterion_scores={
            b: {o: {c: rounded(v) for c, v in d.items()} for o, d in per.items()}
            for b, per in bloc_crit.items()
        },
        lofo_criterion_scores={
            f: {o: {c: rounded(v) for c, v in d.items()} for o, d in per.items()}
            for f, per in lofo.items()
        },
        case_support=case_support(panel, case_ids),
    )
