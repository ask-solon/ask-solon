"""The policy parts of the cross-vendor check: split retry, who gets a tie-break, shortlist reasons.

* ``screen_with_retry``: a screener or checker batch that fails (unusable reply or provider
  error) is retried once, split into two halves; only the items still unscored keep the
  ``<fail_flag>:<ref>`` flag.
* ``needs_tiebreak``: with scope ``scoped`` the third vendor only sees option-stance disagreements
  and claim disagreements on key-eligible items (SR/MA, RCT, quasi-experiment). Other claim
  disagreements resolve conservatively (``mixed``; dropped when one side says ``none``).
  Scope ``all`` sends every difference, as before.
* ``tiebreak_out_of_range``: claims whose tie-break vote is neither of the two original votes.
  They resolve to ``mixed`` and are flagged ``tiebreak_out_of_range:<n>``.
* ``claim_status_of``: how each final claim tag was settled (agreed / tiebreak / screener_only).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Literal

from solon.core.contracts.s00_framing import Option, SubQuestion
from solon.core.contracts.s01_evidence import ClaimFinding, ClaimVote
from solon.core.stage import StageContext
from solon.evidence.grading import (
    ClaimLike,
    Scored,
    batches,
    label_coerced_flag,
    quality_key,
    screen_batches,
    tags_capped_flag,
)
from solon.evidence.pack import Candidate
from solon.llm import LLMError
from solon.llm.judging import Judge

TiebreakScope = Literal["scoped", "all"]
ClaimStatus = Literal["agreed", "tiebreak", "screener_only"]


def screen_with_retry(
    ctx: StageContext,
    candidates: Sequence[Candidate],
    *,
    batch_size: int,
    fail_flag: str,
    question: str,
    options: Sequence[Option],
    sub_questions: Sequence[SubQuestion],
    model: Judge,
    claims: Sequence[ClaimLike] = (),
    retry_flag: str | None = None,
) -> tuple[list[Scored], list[str]]:
    """``screen_batches`` where a failed batch is retried once as two halves.

    Flags: ``<retry_flag>:<first ref>`` for each batch retried (default
    ``<fail_flag>_retry``; the screener pass uses ``screen_retry``), ``<fail_flag>:<first ref>``
    for each (half-)batch that still failed, and one ``<pass>_label_coerced:<n>`` with the
    claim labels coerced over the whole pass (and one ``<pass>_tags_capped:<n>``, )."""
    coerced_prefix = f"{label_coerced_flag(fail_flag)}:"

    def one(batch: Sequence[Candidate]) -> tuple[list[Scored], list[str], bool]:
        try:
            got, fl = screen_batches(
                ctx,
                batch,
                question=question,
                options=options,
                sub_questions=sub_questions,
                model=model,
                batch_size=len(batch),
                fail_flag=fail_flag,
                claims=claims,
            )
        except LLMError:
            return [], [], True
        return got, [f for f in fl if not f.startswith(f"{fail_flag}:")], len(got) < len(batch)

    scored: list[Scored] = []
    flags: list[str] = []
    for batch in batches(candidates, batch_size):
        got, fl, failed = one(batch)
        flags += fl
        if not failed:
            scored += got
            continue
        flags.append(f"{retry_flag or fail_flag + '_retry'}:{batch[0].ref}")
        half = (len(batch) + 1) // 2
        for part in (batch[:half], batch[half:]):
            if not part:
                continue
            got2, fl2, failed2 = one(part)
            flags += fl2
            if failed2:
                flags.append(f"{fail_flag}:{part[0].ref}")
            else:
                scored += got2
    return scored, _summed(flags, (coerced_prefix, f"{tags_capped_flag(fail_flag)}:"))


def _summed(flags: Sequence[str], prefixes: Sequence[str]) -> list[str]:
    """``flags`` with each ``<prefix><n>`` count flag summed into one, placed last."""
    kept = [f for f in flags if not f.startswith(tuple(prefixes))]
    for prefix in prefixes:
        n = sum(int(f.removeprefix(prefix)) for f in flags if f.startswith(prefix))
        kept += [f"{prefix}{n}"] if n else []
    return kept


def key_eligible(candidate: Candidate) -> bool:
    """A strong design: systematic review / meta-analysis, RCT or quasi-experiment.

    Read off the item the way ``quality_key`` does (database type, then title and abstract)."""
    srma, rank = quality_key(candidate)[:2]
    return srma == 0 or rank <= 2


def needs_tiebreak(
    first: Scored,
    second: Scored,
    claim_ids: Sequence[str],
    scope: TiebreakScope,
) -> str | None:
    """Why the item goes to the third vendor (``option`` / ``claim_key`` / ``claim``), or None."""
    option_diff = any(
        first.option_stances.get(o) != second.option_stances.get(o)
        for o in first.option_stances
        if o in second.option_stances
    )
    if option_diff:
        return "option"
    claim_diff = any(
        first.claim_findings.get(k, "none") != second.claim_findings.get(k, "none")
        for k in claim_ids
    )
    if not claim_diff:
        return None
    if scope == "all":
        return "claim"
    return "claim_key" if key_eligible(first.candidate) else None


def conservative_claims(
    a: Mapping[str, ClaimFinding], b: Mapping[str, ClaimFinding], claim_ids: Sequence[str]
) -> dict[str, ClaimFinding]:
    """Two votes, no tie-break: equal stays; one side ``none`` drops the tag; else ``mixed``."""
    final: dict[str, ClaimFinding] = {}
    for k in claim_ids:
        x, y = a.get(k), b.get(k)
        if x is None and y is None:
            continue
        if x == y and x is not None:
            final[k] = x
        elif x is not None and y is not None:
            final[k] = "mixed"
    return final


def claim_status_of(
    votes: Sequence[Mapping[str, ClaimVote]], claim_ids: Sequence[str]
) -> dict[str, ClaimStatus]:
    """Status per claim the item's votes tag. ``votes`` is screener, checker[, tie-break]."""
    if len(votes) < 2:
        return {k: "screener_only" for k in claim_ids if k in votes[0]} if votes else {}
    out: dict[str, ClaimStatus] = {}
    for k in claim_ids:
        a, b = votes[0].get(k, "none"), votes[1].get(k, "none")
        if a == "none" and b == "none":
            continue
        if a == b:
            out[k] = "agreed"
        elif len(votes) > 2:
            out[k] = "tiebreak"
        else:
            out[k] = "screener_only"
    return out


def tiebreak_out_of_range(
    votes: Sequence[Mapping[str, ClaimVote]], claim_ids: Sequence[str]
) -> tuple[str, ...]:
    """Claims where the tie-break vote (third) is outside the two original votes (a missing claim
    counts as ``none``). Such a claim is settled as ``mixed``, never as the third vendor's word."""
    if len(votes) < 3:
        return ()
    return tuple(
        k
        for k in claim_ids
        if votes[0].get(k, "none") != votes[1].get(k, "none")
        and votes[2].get(k, "none") not in (votes[0].get(k, "none"), votes[1].get(k, "none"))
    )
