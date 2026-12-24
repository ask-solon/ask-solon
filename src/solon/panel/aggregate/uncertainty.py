"""Weak signals that must reach the verdict (): one extreme model, a partial panel.

``leave_one_model_out`` drops each model in turn from the S3 panel, pools the rest the way S4 does
(bloc medians weighted by S4's own bloc weights, or every company the same with seats) and
measures the leader's V gap over the best rival. A model whose removal alone takes the lead is an
outlier the verdict leans on."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

from solon.core.contracts.common import Bloc
from solon.core.contracts.s03_panel import S3Panel
from solon.core.contracts.topic import Criterion, Grade, OptionId
from solon.panel.aggregate.stats import AggregationError, model_scores, pooled_criteria
from solon.panel.aggregate.verdict import VerdictParams, _best_gap

GAP_DP = 6
FLAG_EVIDENCE_THIN = "evidence_thin"
FLAG_MODEL_OUTLIER = "model_outlier_sensitive"
FLAG_VERY_UNCERTAIN = "evidence_very_uncertain"
TRIMMED = "most_favourable_per_bloc"
PANEL_FLAGS = ("answer_failed", "framing_unstable")


def _lean(crit: Mapping[OptionId, Mapping[Criterion, float]], leader: OptionId) -> float:
    """How far one model's criterion scores favour the leader over its best rival."""
    return math.fsum(
        crit[leader][c] - max(v[c] for o, v in crit.items() if o != leader) for c in Criterion
    )


def leave_one_model_out(
    panel: S3Panel,
    options: Sequence[OptionId],
    weights: Mapping[Bloc, float] | None,
    grades: Mapping[OptionId, Grade],
    params: VerdictParams,
    leader: OptionId,
) -> dict[str, float]:
    """The leader's V gap over the best rival with models left out, keyed by what was dropped.

    - one entry per model (``"<model>"``): that model alone removed;
    - ``"most_favourable_per_bloc"``: in every bloc of two or more models, the one that leans most
      to the leader is removed together (one extreme model per bloc, a case no single removal
      shows, because the other blocs' extremes still carry the lead).

    A removal that would empty a bloc is skipped (nobody could stand in).
    """
    bloc_of, _, crit = model_scores(panel, tuple(options))

    def gap(dropped: set[str]) -> float | None:
        kept = {m: c for m, c in crit.items() if m not in dropped}
        try:
            _, pooled = pooled_criteria(kept, bloc_of, options, weights)
        except AggregationError:
            return None
        return _best_gap(pooled, grades, params, leader)

    gaps = {m: g for m in bloc_of if (g := gap({m})) is not None}
    top: set[str] = set()
    for bloc in Bloc:
        members = sorted(m for m in crit if bloc_of[m] is bloc)
        if len(members) >= 2:
            top.add(max(members, key=lambda m: (_lean(crit[m], leader), m)))
    if top and (g := gap(top)) is not None:
        gaps[TRIMMED] = g
    return gaps


def outliers(gaps: Mapping[str, float]) -> tuple[str, ...]:
    """What was dropped when the leader stopped leading (``TRIMMED`` or model ids)."""
    return tuple(sorted(m for m, g in gaps.items() if round(g, GAP_DP) <= 0))


def panel_flags(panel_flags_in: Sequence[str]) -> tuple[str, ...]:
    """The S3 flags S5 must carry: failed answers and unstable framing, verbatim, in order."""
    return tuple(f for f in panel_flags_in if f.split(":", 1)[0] in PANEL_FLAGS)
