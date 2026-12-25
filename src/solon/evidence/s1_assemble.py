"""S1 output assembly helpers: statistics outcomes with gaps, and the stage gates. Pure."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from typing import Protocol

from solon.core.contracts.common import GateResult
from solon.core.contracts.s01_evidence import Coverage, StatOutcome
from solon.evidence.outcomes import Outcome
from solon.evidence.s1_gates import cases_gate, claim_coverage_gate


class GateSettings(Protocol):
    @property
    def thin_min_items(self) -> int: ...
    @property
    def thin_min_per_option(self) -> int: ...
    @property
    def token_target(self) -> int: ...
    @property
    def claim_coverage_min(self) -> float: ...
    @property
    def country_cases(self) -> bool: ...


def with_gaps(
    outcomes: Sequence[Outcome], covered: set[str]
) -> tuple[tuple[StatOutcome, ...], tuple[str, ...]]:
    """The outcomes as ``StatOutcome`` rows, plus a ``stats_gap:<id>`` flag per uncovered one."""
    flags = tuple(f"stats_gap:{o.outcome_id}" for o in outcomes if o.outcome_id not in covered)
    rows = tuple(
        StatOutcome(
            outcome_id=o.outcome_id,
            sub_question_id=o.sub_question_id,
            name=o.name,
            unit_hint=o.unit_hint,
            direction=o.direction,
            option_ids=o.option_ids,
            search_terms=o.queries[1:],
            stats_gap=o.outcome_id not in covered,
        )
        for o in outcomes
    )
    return rows, flags


def stage_gates(
    cfg: GateSettings,
    n_items: int,
    coverage: Coverage,
    kept_ids: Sequence[str],
    thin_cases: bool,
    tokens: int,
    n_claims: int = 0,
    uncovered: Sequence[str] = (),
    gap_ids: Collection[str] = (),
) -> tuple[GateResult, ...]:
    weakest = min((coverage.per_option[o] for o in kept_ids), default=0)
    claim_gate = claim_coverage_gate(n_claims, uncovered, gap_ids, cfg.claim_coverage_min)
    return (
        GateResult(name="s1_items", passed=n_items >= cfg.thin_min_items, value=n_items,
                   threshold=cfg.thin_min_items),
        GateResult(name="s1_option_coverage", passed=weakest >= cfg.thin_min_per_option,
                   value=weakest, threshold=cfg.thin_min_per_option),
        *((cases_gate(thin_cases, coverage.cases, len(kept_ids)),) if cfg.country_cases else ()),
        GateResult(name="s1_pack_tokens", passed=tokens <= cfg.token_target, value=tokens,
                   threshold=cfg.token_target),
        *((claim_gate,) if claim_gate else ()),
    )  # fmt: skip
