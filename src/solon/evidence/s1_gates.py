"""S1 honest-gap gates (). Pure: numbers in, ``GateResult`` out.

A claim with a stated gap (``no_study``, ``indirect_only``, ``single_study``) is covered: the pack
says what it cannot back, so nothing is hidden. Thin cases warn (``passed`` with a ``warn:`` detail)
and the ``cases_thin`` flag carries the statement; neither blocks ()."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from solon.core.contracts.common import GateResult


def unstated_gaps(uncovered: Sequence[str], gap_ids: Collection[str]) -> tuple[str, ...]:
    """Claims with no certainty and no stated gap: the only ones that fail the coverage gate."""
    return tuple(c for c in uncovered if c not in gap_ids)


def claim_coverage_gate(
    n_claims: int, uncovered: Sequence[str], gap_ids: Collection[str], minimum: float
) -> GateResult | None:
    """``s1_claim_coverage``: claims of kept options that are covered or carry a stated gap."""
    if not n_claims:
        return None
    missing = unstated_gaps(uncovered, gap_ids)
    share = (n_claims - len(missing)) / n_claims
    stated = len(uncovered) - len(missing)
    return GateResult(
        name="s1_claim_coverage",
        passed=share >= minimum,
        value=round(share, 4),
        threshold=minimum,
        detail=f"{stated} stated gap(s)" if stated else "",
    )


def cases_gate(thin: bool, n_cases: int, n_options: int) -> GateResult:
    """``s1_cases``: thin cases warn, never fail (the gap is stated by the ``cases_thin`` flag)."""
    return GateResult(
        name="s1_cases",
        passed=True,
        value=n_cases,
        threshold=n_options,
        detail="warn: cases_thin, Part 2 has no case beat for every option" if thin else "",
    )
