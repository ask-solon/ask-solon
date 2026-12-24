"""S5 verdict: an answer when the panel's picks earn one, else a split. Pure and seeded.

The rule and the math are ``solon.panel.aggregate.decide``. This module adds what is reported
beside the result and never changes it: the rights flags (``Extraction.rights_breach`` read across
the four blocs) and the weak signals.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from solon.core.contracts.common import Bloc, StageStatus
from solon.core.contracts.s01_evidence import S1Evidence
from solon.core.contracts.s03_panel import S3Panel
from solon.core.contracts.s04_aggregate import S4Aggregate
from solon.core.contracts.s05_verdict import STAGE_KEY, RightsFlag, S5Verdict
from solon.core.contracts.topic import Grade
from solon.core.stage import Stage, StageContext, StageError
from solon.panel.aggregate import VerdictParams, decide
from solon.panel.aggregate.rule import TooFewAnswers
from solon.panel.aggregate.stats import rounded
from solon.panel.aggregate.uncertainty import (
    FLAG_EVIDENCE_THIN,
    FLAG_MODEL_OUTLIER,
    FLAG_VERY_UNCERTAIN,
    leave_one_model_out,
    outliers,
    panel_flags,
)


@dataclass(frozen=True)
class RightsParams:
    """When the rights flag is set (``[s5_verdict]`` in gates.toml)."""

    min_blocs: int = 3
    bloc_share_min: float = 0.5

    @classmethod
    def from_config(cls, s5: Mapping[str, Any]) -> RightsParams:
        return cls(
            min_blocs=int(s5.get("rights_flag_min_blocs", cls.min_blocs)),
            bloc_share_min=float(s5.get("rights_bloc_share_min", cls.bloc_share_min)),
        )


def rights_flags(
    panel: S3Panel, options: tuple[str, ...], p: RightsParams
) -> tuple[RightsFlag, ...]:
    """Options that at least ``min_blocs`` blocs say breach a right.

    A bloc names a breach for an option when at least ``bloc_share_min`` of its answers do.
    """
    bloc_of = {a.answer_id: a.bloc for a in panel.answers}
    answers: dict[Bloc, int] = defaultdict(int)
    for bloc in bloc_of.values():
        answers[bloc] += 1
    flags: list[RightsFlag] = []
    for option in options:
        naming: dict[Bloc, int] = defaultdict(int)
        rights: dict[str, None] = {}
        for ex in panel.extractions:
            named = ex.rights_breach.get(option, ())
            if named and ex.answer_id in bloc_of:
                naming[bloc_of[ex.answer_id]] += 1
                rights.update(dict.fromkeys(named))
        blocs = tuple(b for b in Bloc if naming[b] and naming[b] / answers[b] >= p.bloc_share_min)
        if len(blocs) >= p.min_blocs:
            flags.append(RightsFlag(option_id=option, blocs=blocs, rights=tuple(rights)))
    return tuple(flags)


def build_verdict(
    aggregate: S4Aggregate,
    evidence: S1Evidence,
    panel: S3Panel,
    params: VerdictParams,
    rights: RightsParams,
) -> S5Verdict:
    """``decide`` plus the rights flags and the weak signals (), which only report.

    Failed answers and unstable framing from S3 become S5 flags, as does thin evidence from S1.
    Leave-one-model-out marks ``model_outlier_sensitive``, and every option at very low certainty
    is ``evidence_very_uncertain``."""
    verdict = decide(aggregate, evidence.option_grades, panel, params=params)
    flags = rights_flags(panel, tuple(aggregate.support_S), rights)
    gaps = leave_one_model_out(
        panel,
        tuple(aggregate.criterion_scores),
        None if panel.seats else aggregate.bloc_weights,
        evidence.option_grades,
        params,
        verdict.option_id,
    )
    flips = outliers(gaps)
    reported = [
        *verdict.flags,
        *panel_flags(panel.flags),
        *([FLAG_EVIDENCE_THIN] if FLAG_EVIDENCE_THIN in evidence.flags else []),
        *([FLAG_MODEL_OUTLIER] if flips else []),
        *([FLAG_VERY_UNCERTAIN] if verdict.best_grade is Grade.VERY_LOW else []),
        *(f"rights_flag:{f.option_id}" for f in flags),
    ]
    return verdict.model_copy(
        update={
            "rights_flags": flags,
            "lomo_min_gap": rounded(min(gaps.values())) if gaps else None,
            "lomo_flips": flips,
            "flags": tuple(reported),
        }
    )


class VerdictStage(Stage):
    key = STAGE_KEY
    output_model = S5Verdict
    upstream = ("s01_evidence", "s03_panel", "s04_aggregate")
    config_keys = ("gates.s5_verdict", "weights_v1")
    deterministic = True

    def run(self, ctx: StageContext) -> S5Verdict:
        s1 = ctx.upstream_model("s01_evidence", S1Evidence)
        s3 = ctx.upstream_model("s03_panel", S3Panel)
        s4 = ctx.upstream_model("s04_aggregate", S4Aggregate)
        if s4.status is not StageStatus.OK:
            raise StageError(f"S5 needs an S4 aggregate with status ok, got {s4.status.value}")
        s5_cfg, weights = ctx.config["gates.s5_verdict"], ctx.config["weights_v1"]
        params = VerdictParams.from_config({"s5_verdict": s5_cfg}, weights)
        if not s3.picks:
            raise StageError("S3 has no picks: re-run --from-stage s03_panel")
        try:
            return build_verdict(s4, s1, s3, params, RightsParams.from_config(s5_cfg))
        except TooFewAnswers as exc:
            raise StageError(f"S5 gives no result: {exc}") from exc


STAGE = VerdictStage()
