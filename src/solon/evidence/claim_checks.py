"""per-claim code checks on a claim plan, and the soft-mode drop.

Two checks now run in code, each on one claim:

- ``takeup_outcome``: the claim's outcome name is take-up, compliance or enforcement of the
  policy itself (a narrow word list, ``TAKEUP``, read on the outcome name only);
- ``comparative``: the statement compares options: "than <another option>" (its id or label),
  "compared with", "in comparison with", "versus", or "<more|less|...> than" not followed by a
  number ("more than 10 percent" is a size, not a comparison).

Both are soft problems, so the re-ask names them. A plan kept soft after the re-asks no
longer keeps such claims: ``dropped`` removes them (flag ``claim_dropped:<code>:<option>/<key>``)
and the slot stays empty, a stated gap, never refilled from the reply. Nothing here calls a model."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from solon.evidence.outcomes import ClaimSpec, ClaimsReply

TAKEUP = re.compile(r"\b(?:up-?take|take[- ]?up|compliance|enforcement)\b", re.IGNORECASE)
"""word list (narrow on purpose; v7-v9 false hits are listed in the report)."""
THAN = re.compile(r"\bthan\b", re.IGNORECASE)
COMPARE = re.compile(
    r"\b(?:compared (?:with|to)|in comparison (?:with|to)|versus|vs\.?)(?=\s)", re.IGNORECASE
)
MORE_THAN = re.compile(
    r"\b(?:more|less|fewer|greater|higher|lower|larger|smaller|better|worse)\s+than\b"
    r"(?!\s*(?:\d|a\s+(?:third|quarter|half|fifth|tenth)|one|two|three|half|twice|double|"
    r"[$£€]))",
    re.IGNORECASE,
)
CODES = ("takeup_outcome", "comparative")
"""The per-claim codes, in the order their problems are reported."""


class Failed(NamedTuple):
    """A claim that fails a code check: the code, the option and the reply's outcome key."""

    code: str
    option_id: str
    outcome: str
    name: str = ""
    """The outcome's name in the reply (for the pack's stated gap; not in the flag)."""

    @property
    def flag(self) -> str:
        return f"claim_dropped:{self.code}:{self.option_id}/{self.outcome}"


def takeup_outcome(name: str) -> bool:
    """An outcome named for take-up, compliance or enforcement of the policy itself."""
    return bool(TAKEUP.search(name))


def comparative(
    statement: str, own: str, option_ids: Sequence[str], labels: Mapping[str, str] | None = None
) -> bool:
    """A claim that compares its option with another (options are compared later, via q_o)."""
    text = statement.lower()
    if COMPARE.search(text) or MORE_THAN.search(text):
        return True
    others = [o.lower().replace("_", " ") for o in option_ids if o != own]
    others += [v.lower() for k, v in (labels or {}).items() if k != own and v.strip()]
    return bool(THAN.search(text)) and any(o in text for o in others)


def failures(
    reply: ClaimsReply, option_ids: Sequence[str], labels: Mapping[str, str] | None = None
) -> tuple[Failed, ...]:
    """Every claim of ``reply`` that fails a check, each with its first failing code."""
    names = {o.key.strip(): o.name for o in reply.outcomes}
    out: list[Failed] = []
    for c in reply.claims:
        code = _code_of(c, names.get(c.outcome, ""), option_ids, labels)
        if code is not None:
            out.append(Failed(code, c.option_id, c.outcome, names.get(c.outcome, "").strip()))
    return tuple(out)


def _code_of(
    claim: ClaimSpec, name: str, option_ids: Sequence[str], labels: Mapping[str, str] | None
) -> str | None:
    if takeup_outcome(name):
        return "takeup_outcome"
    if comparative(claim.statement, claim.option_id, option_ids, labels):
        return "comparative"
    return None


def messages(found: Sequence[Failed]) -> list[tuple[str, str]]:
    """``(code, message)`` per code that ``found`` holds, for the re-ask."""
    out: list[tuple[str, str]] = []
    for code in CODES:
        bad = sorted(f"{f.option_id} on {f.outcome}" for f in found if f.code == code)
        if not bad:
            continue
        if code == "takeup_outcome":
            msg = (
                f"claims {bad} sit on an outcome that is take-up, compliance or enforcement of "
                "the policy itself; name the effect on the people or the world it targets"
            )
        else:
            msg = f"claims {bad} compare two options; state each claim about its own option only"
        out.append((code, msg))
    return out


def dropped(
    reply: ClaimsReply, option_ids: Sequence[str], labels: Mapping[str, str] | None = None
) -> tuple[ClaimsReply, tuple[Failed, ...]]:
    """soft mode: ``reply`` without the claims that fail a code check, and those claims.
    Outcomes stay listed (the slot is a stated gap; ``claims_of`` skips unused outcomes)."""
    found = failures(reply, option_ids, labels)
    if not found:
        return reply, ()
    bad = {(f.option_id, f.outcome) for f in found}
    claims = tuple(c for c in reply.claims if (c.option_id, c.outcome) not in bad)
    return reply.model_copy(update={"claims": claims}), found
