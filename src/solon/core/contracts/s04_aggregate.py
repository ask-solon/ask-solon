"""S4 aggregate: deterministic bloc statistics. Same S3 output gives the same S4 output."""

from __future__ import annotations

from typing import Self

from pydantic import Field, model_validator

from solon.core.contracts.common import Bloc, Envelope, Frozen
from solon.core.contracts.s01_evidence import CaseId
from solon.core.contracts.s03_panel import Framing
from solon.core.contracts.topic import Criterion, OptionId

STAGE_KEY = "s04_aggregate"


class CaseSupport(Frozen):
    """How many answers cited a case, and from which blocs (G9 needs at least two blocs)."""

    answers: int = Field(ge=0)
    blocs: tuple[Bloc, ...] = ()


class S4Aggregate(Envelope):
    """``stages/s04_aggregate/output.json``.

    - ``model_means[m][o]``: s_{m,o}, the mean stance over framings and samples.
    - ``bloc_medians[b][o]``: the median over the bloc's models of ``model_means``.
    - ``bloc_weights``: 1/4 each, 0 for a conflicted bloc, renormalised to sum 1. In a run with
      seats every company counts the same: this is each bloc's share of the companies, ``support_S``
      and ``criterion_scores`` are plain means over them, ``bloc_criterion_scores`` holds bloc
      means, no bloc is conflicted, and a bloc nobody answered for is absent.
    - ``support_S[o]``: S_o, the weighted sum of ``bloc_medians``.
    - ``cross_region_B[o]``: B_o, the minimum bloc mean over non-conflicted blocs.
    - ``dispersion_D[o]``: D_o, max minus min of the four bloc medians.
    - ``regionally_contested``: options whose D_o exceeds ``[s4_aggregate] dispersion_flag_above``.
    - ``bloc_ranks[b]``: option ids best first, published per bloc.
    - ``criterion_scores[o][c]``: s-bar_{o,c} for S5, aggregated like ``support_S`` (bloc medians of
      per-model means, weighted by ``bloc_weights``).
    - ``bloc_criterion_scores[b][o][c]``: the bloc median that ``criterion_scores`` weights; S5's
      leave-one-bloc-out drops one bloc and renormalises the rest.
    - ``lofo_criterion_scores[f]``: ``criterion_scores`` recomputed without framing f's answers,
      for each framing f when the panel has at least two framings (a framing that would empty a
      bloc is skipped).
    """

    stage: str = STAGE_KEY
    bloc_weights: dict[Bloc, float]
    conflicted_blocs: tuple[Bloc, ...] = ()
    model_means: dict[str, dict[OptionId, float]]
    bloc_medians: dict[Bloc, dict[OptionId, float]]
    bloc_ranks: dict[Bloc, tuple[OptionId, ...]]
    support_S: dict[OptionId, float]
    cross_region_B: dict[OptionId, float]
    dispersion_D: dict[OptionId, float]
    regionally_contested: tuple[OptionId, ...] = ()
    criterion_scores: dict[OptionId, dict[Criterion, float]]
    bloc_criterion_scores: dict[Bloc, dict[OptionId, dict[Criterion, float]]] = Field(
        default_factory=dict
    )
    lofo_criterion_scores: dict[Framing, dict[OptionId, dict[Criterion, float]]] = Field(
        default_factory=dict
    )
    case_support: dict[CaseId, CaseSupport] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.stage != STAGE_KEY:
            raise ValueError(f"stage must be {STAGE_KEY!r}")
        total = sum(self.bloc_weights.values())
        if self.bloc_weights and abs(total - 1.0) > 1e-6:
            raise ValueError(f"bloc_weights sum to {total}, expected 1")
        for bloc in self.conflicted_blocs:
            if self.bloc_weights.get(bloc, 0.0) != 0.0:
                raise ValueError(f"conflicted bloc {bloc} must have weight 0")
        if Bloc.ROW in self.conflicted_blocs:
            raise ValueError("row is never conflicted")
        options = set(self.support_S)
        for name in ("cross_region_B", "dispersion_D", "criterion_scores"):
            if set(getattr(self, name)) != options:
                raise ValueError(f"{name} must cover the same options as support_S")
        if set(self.regionally_contested) - options:
            raise ValueError("regionally_contested names an unknown option")
        return self


SCHEMAS = (S4Aggregate,)
