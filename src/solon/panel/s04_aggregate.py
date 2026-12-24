"""S4 aggregate: bloc statistics from the S3 panel. Pure, so it replays identically under mock.

All the math is ``solon.panel.aggregate.aggregate``; this module only reads the upstream outputs,
calls
it with the thresholds from ``config/gates.toml`` and persists the result. It makes no model call.
"""

from __future__ import annotations

from solon.core.contracts.common import StageStatus
from solon.core.contracts.s00_framing import S0Framing
from solon.core.contracts.s01_evidence import S1Evidence
from solon.core.contracts.s03_panel import S3Panel
from solon.core.contracts.s04_aggregate import STAGE_KEY, S4Aggregate
from solon.core.stage import Stage, StageContext, StageError
from solon.panel.aggregate import AggregateParams, AggregationError, aggregate

FLAG_CONTESTED = "regionally_contested"


class AggregateStage(Stage):
    key = STAGE_KEY
    output_model = S4Aggregate
    upstream = ("s00_framing", "s01_evidence", "s03_panel")
    config_keys = ("gates.s4_aggregate",)
    deterministic = True

    def run(self, ctx: StageContext) -> S4Aggregate:
        s0 = ctx.upstream_model("s00_framing", S0Framing)
        s1 = ctx.upstream_model("s01_evidence", S1Evidence)
        s3 = ctx.upstream_model("s03_panel", S3Panel)
        if s3.status is not StageStatus.OK or not s3.extractions:
            raise StageError(f"S4 needs an S3 panel with status ok, got {s3.status.value}")
        params = AggregateParams.from_config({"s4_aggregate": ctx.config["gates.s4_aggregate"]})
        try:
            result = aggregate(
                s3,
                s0.involved_states,
                params=params,
                case_ids=tuple(c.case_id for c in s1.cases),
            )
        except AggregationError as exc:
            raise StageError(f"S4 cannot aggregate the panel: {exc}") from exc
        flags = tuple(f"{FLAG_CONTESTED}:{oid}" for oid in result.regionally_contested)
        return result.model_copy(update={"flags": flags})


STAGE = AggregateStage()
