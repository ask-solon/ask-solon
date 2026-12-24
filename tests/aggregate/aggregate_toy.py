"""Builders for the aggregate tests: small synthetic panels and aggregates (all fake data)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from solon.core.contracts.common import Bloc
from solon.core.contracts.s03_panel import (
    CANNOT_CHOOSE,
    FAILED,
    Answer,
    Extraction,
    Framing,
    Pick,
    Profile,
    S3Panel,
    Strength,
)
from solon.core.contracts.s04_aggregate import S4Aggregate
from solon.core.contracts.s05_verdict import S5Verdict
from solon.core.contracts.topic import Criterion, Grade
from solon.panel.aggregate.stats import bloc_weights
from solon.panel.aggregate.verdict import VerdictParams
from solon.panel.aggregate.verdict import decide as real_decide

TOPIC = "20261102-toy-topic-a1b2"
CAP, NO_CAP = "cap", "no_cap"
BLOCS = tuple(Bloc)
PACK = "0" * 64

# One model's answers: option id -> its stance in each sample (all options need equal lengths).
ModelStances = Mapping[str, Sequence[int]]


def _extractor_bloc(answer_bloc: Bloc) -> Bloc:
    return BLOCS[(BLOCS.index(answer_bloc) + 1) % len(BLOCS)]


def panel(
    models: Mapping[str, tuple[Bloc, ModelStances]],
    *,
    cites: Mapping[str, Sequence[str]] | None = None,
    skip_extraction: Sequence[str] = (),
    topic_id: str = TOPIC,
) -> S3Panel:
    """A panel where each model answers once per sample; every criterion score equals the stance.

    ``cites`` maps a model id to the case ids each of its answers cites; ``skip_extraction`` lists
    model ids whose answers have no extraction.
    """
    answers: list[Answer] = []
    extractions: list[Extraction] = []
    for model, (bloc, stances) in models.items():
        for sample in range(len(next(iter(stances.values())))):
            answer_id = f"a{len(answers) + 1:03d}"
            answers.append(
                Answer(
                    answer_id=answer_id,
                    model_id=model,
                    vendor=model.split("/")[0],
                    bloc=bloc,
                    framing=Framing.A,
                    sample_idx=sample,
                    call_id=f"call-{answer_id}",
                    text="[synthetic]",
                )
            )
            if model in skip_extraction:
                continue
            at = {o: values[sample] for o, values in stances.items()}
            extractions.append(
                Extraction(
                    answer_id=answer_id,
                    extractor_model="x/extractor",
                    extractor_bloc=_extractor_bloc(bloc),
                    stance=at,
                    criterion_scores={o: dict.fromkeys(Criterion, v) for o, v in at.items()},
                    cited_case_ids=tuple((cites or {}).get(model, ())),
                )
            )
    return S3Panel(
        topic_id=topic_id,
        profile=Profile.SLIM,
        framings=(Framing.A,),
        samples=1,
        pack_sha256=PACK,
        answers=tuple(answers),
        extractions=tuple(extractions),
    )


def four_blocs(
    us: Sequence[ModelStances],
    eu: Sequence[ModelStances],
    china: Sequence[ModelStances],
    row: Sequence[ModelStances],
) -> dict[str, tuple[Bloc, ModelStances]]:
    """Models named ``<bloc>/m<i>``; each bloc is a list of per-model stances."""
    spec = {Bloc.US: us, Bloc.EU: eu, Bloc.CHINA: china, Bloc.ROW: row}
    return {f"{b.value}/m{i}": (b, s) for b, models in spec.items() for i, s in enumerate(models)}


def flat(cap: int, no_cap: int) -> ModelStances:
    """A model that gives the same two stances in one sample."""
    return {CAP: [cap], NO_CAP: [no_cap]}


def unanimous(cap: int, no_cap: int) -> dict[str, tuple[Bloc, ModelStances]]:
    """Two models per bloc, all giving the same stances."""
    return four_blocs(*([[flat(cap, no_cap), flat(cap, no_cap)]] * 4))


def scores(**by_criterion: float) -> dict[Criterion, float]:
    """Criterion scores from keywords; unnamed criteria are 0."""
    return {c: float(by_criterion.get(c.value, 0.0)) for c in Criterion}


def uniform(value: float) -> dict[Criterion, float]:
    return dict.fromkeys(Criterion, value)


def aggregate_of(
    criterion_scores: Mapping[str, Mapping[Criterion, float]],
    *,
    ranks: Mapping[Bloc, Sequence[str]] | None = None,
    conflicted: Sequence[Bloc] = (),
    bloc_scores: Mapping[Bloc, Mapping[str, Mapping[Criterion, float]]] | None = None,
    lofo: Mapping[Framing, Mapping[str, Mapping[Criterion, float]]] | None = None,
) -> S4Aggregate:
    """A consistent S4 output whose criterion scores are given; the other fields are neutral.

    Every bloc scores ``criterion_scores`` unless ``bloc_scores`` overrides some blocs; ``lofo``
    sets the leave-one-framing-out pools (none by default).
    """
    options = tuple(criterion_scores)
    per_bloc = {
        b: {o: dict(sc) for o, sc in ((bloc_scores or {}).get(b) or criterion_scores).items()}
        for b in BLOCS
    }
    zero = dict.fromkeys(options, 0.0)
    return S4Aggregate(
        topic_id=TOPIC,
        bloc_weights=bloc_weights(conflicted),
        conflicted_blocs=tuple(conflicted),
        model_means={"m": zero},
        bloc_medians={b: zero for b in BLOCS},
        bloc_ranks={b: tuple((ranks or {}).get(b, options)) for b in BLOCS},
        support_S=zero,
        cross_region_B=zero,
        dispersion_D=zero,
        criterion_scores={o: dict(s) for o, s in criterion_scores.items()},
        bloc_criterion_scores=per_bloc,
        lofo_criterion_scores={
            f: {o: dict(sc) for o, sc in pool.items()} for f, pool in (lofo or {}).items()
        },
    )


def picks(first: Sequence[str], turned: Sequence[str]) -> tuple[Pick, ...]:
    """What each answer picked under wording A and under wording B."""
    rows = [(Framing.A, p) for p in first] + [(Framing.B, p) for p in turned]
    return tuple(
        Pick(
            answer_id=f"a{n:03d}",
            model_id="us/m0",
            framing=framing,
            pick=pick,
            quote=None if pick == FAILED else "[synthetic]",
            strength=None if pick in (CANNOT_CHOOSE, FAILED) else Strength.CLEAR,
            readers_agreed=True,
        )
        for n, (framing, pick) in enumerate(rows, start=1)
    )


def picking(first: Sequence[str], turned: Sequence[str]) -> S3Panel:
    """A panel with nothing but picks, for the tests of the rule."""
    noted = picks(first, turned)
    return S3Panel.model_construct(picks=noted)


def decide(
    agg: S4Aggregate, grades: Mapping[str, Grade], *, params: VerdictParams, option: str = ""
) -> S5Verdict:
    """``decide`` with a panel that picks ``option`` in every answer (default: the first one)."""
    chosen = option or next(iter(agg.criterion_scores))
    return real_decide(agg, grades, picking([chosen] * 8, [chosen] * 8), params=params)
