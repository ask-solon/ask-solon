"""The gap a claim shows (design sec. 4): deterministic template text, safe to export and replay.

D20b: a gap text never says "no study" when papers were tagged on the claim and filtered out. It
says how many were tagged and why none keys it: they do not measure the outcome (), they study
an exposure or a behaviour, not the lever (), they state another option's parameter (), or
their design is not an effect design."""

from __future__ import annotations

from typing import TYPE_CHECKING

from solon.core.contracts.s01_evidence import EvidenceGap, OptionClaim
from solon.evidence.pack import truncate

if TYPE_CHECKING:
    from solon.evidence.bodies import Body

GAP_STATEMENT_CHARS = 120
GAP_CHARS = 200
"""``EvidenceGap.text`` max length."""


def _text(template: str, statement: str) -> str:
    """``template`` with ``{s}`` replaced by the statement, cut so the text fits."""
    room = GAP_CHARS - len(template.replace("{s}", ""))
    return template.replace("{s}", truncate(statement, max(20, min(GAP_STATEMENT_CHARS, room))))


def _papers(n: int) -> str:
    return f"{n} paper{'s' if n != 1 else ''}"


def reasons(body: Body, near: bool = False) -> str:
    """Why the tagged papers do not key the claim, largest group first (``near``: the rules of
    ``argument_studies``)."""
    parts = [
        (len(body.mismatched), "not measuring the outcome"),
        (len(body.mechanism), "of another policy" if near else "exposure or behaviour studies"),
        (len(body.params_out), "with another option's parameter"),
        (len(body.design_out), "without an effect design"),
    ]
    named = [f"{n} {why}" for n, why in sorted(parts, key=lambda p: -p[0]) if n]
    return ", ".join(named) or "none is cross-checked"


def gap_of(claim: OptionClaim, body: Body, near: bool = False) -> EvidenceGap | None:
    """The gap a claim shows, or None when its body keys it without one."""
    s = claim.statement
    k = claim.claim_id
    if not body.evidence_ids:
        if not body.tagged:
            return EvidenceGap(
                claim_id=k, kind="no_study", text=_text('no study in the pack measures "{s}"', s)
            )
        lead = f"{_papers(body.tagged)} tagged, none keys"
        return EvidenceGap(
            claim_id=k, kind="no_study", text=_text(f'{lead} "{{s}}": {reasons(body, near)}', s)
        )
    if body.certainty is None and body.indirect_only and body.mechanism:
        return EvidenceGap(
            claim_id=k,
            kind="indirect_only",
            text=_text(
                f"only {'studies of another policy' if near else 'exposure or behaviour studies'} "
                f'measure "{{s}}"; none tests the policy '
                f"({_papers(body.tagged)} tagged: {reasons(body, near)})",
                s,
            ),
        )
    if body.certainty is not None and body.indirect_only:
        what = (
            "close variants of the lever (a pilot, trial, model or related instrument)"
            if body.variants and len(body.variants) == len(body.key_ids)
            else "indirect studies (another population or intervention)"
        )
        return EvidenceGap(
            claim_id=k,
            kind="indirect_only",
            text=_text(f'only {what} measure "{{s}}"; none tests the policy itself', s),
        )
    if body.single_study:
        return EvidenceGap(
            claim_id=k,
            kind="single_study",
            text=_text(
                'a single study, not cross-checked, measures "{s}"'
                if body.unchecked
                else 'a single study measures "{s}"',
                s,
            ),
        )
    if body.unchecked:
        return EvidenceGap(
            claim_id=k,
            kind="no_study",
            text=_text(
                f'no cross-checked study in the pack measures "{{s}}" '
                f"({_papers(body.tagged)} tagged, none cross-checked)",
                s,
            ),
        )
    return None
