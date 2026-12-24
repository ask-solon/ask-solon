"""claim coverage: the checks ``anchor_problem`` adds to the ``s1_outcomes`` claim plan.

1. 2. tax reduces ..." and "A tiered ... tax reduces ..."). 3.

Nothing here calls a model; every check reads the reply and the S0 frame only."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from solon.evidence.claim_budget import Problem

if TYPE_CHECKING:
    from solon.core.contracts.s00_framing import Option, S0Framing
    from solon.evidence.outcomes import ClaimSpec, ClaimsReply

WORD = re.compile(r"[a-z0-9]+")
LABEL_WORD_MIN = 4
"""Label words shorter than this ("a", "at", "by") never count as an option's name."""

GROUP = re.compile(
    r"\b(vulnerable|disadvantaged|marginali[sz]ed|needy|deprived|elderly|at[- ]risk|"
    r"poor(?:er|est)?|low(?:er)?[- ]income)\b"
)
GROUP_CONTEXT: Mapping[str, tuple[str, ...]] = {
    "vulnerable": ("vulnerab",),
    "disadvantaged": ("disadvantag",),
    "marginali": ("marginali",),
    "needy": ("needy", "need-based", "means-test"),
    "deprived": ("depriv", "poverty"),
    "elderly": ("elder", "older", "pension"),
    "at risk": ("at risk", "at-risk"),
    "poor": ("poor", "poverty", "income", "regressiv"),
    "income": ("income", "poor", "poverty", "regressiv", "means-test"),
}
"""A matched group word (by its key) is in scope when the context holds one of these stems."""


def option_line(option: Option) -> str:
    """``- id: label (description)``: the option as S0 defines it, for the S1 prompts."""
    desc = option.description.strip()
    return f"- {option.option_id}: {option.label}" + (f" ({desc})" if desc else "")


@dataclass(frozen=True)
class ClaimFrame:
    """What the scope check reads from S0: the question, each option's label and description,
    and the sub-question texts."""

    question: str = ""
    scopes: Mapping[str, str] = field(default_factory=dict)
    labels: Mapping[str, str] = field(default_factory=dict)
    sub_questions: Mapping[str, str] = field(default_factory=dict)

    @classmethod
    def of(cls, s0: S0Framing) -> ClaimFrame:
        return cls(
            question=s0.question_neutral or "",
            scopes={o.option_id: f"{o.label}. {o.description}".strip() for o in s0.options},
            labels={o.option_id: o.label for o in s0.options},
            sub_questions={q.sub_question_id: q.text for q in s0.sub_questions},
        )


def _stem(word: str) -> str:
    for suffix in ("ly", "es", "s"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def _stems(text: str) -> list[str]:
    return [_stem(w) for w in WORD.findall(text.lower())]


def harm_off_sub(
    reply: ClaimsReply, option_ids: Sequence[str], sub_question_ids: Sequence[str]
) -> list[str]:
    """Reform options with no harm claim on an outcome of a sub-question, when S0 has a
    sub-question besides the primary outcome's (a harm sub-question). a further harm on an
    outcome of no sub-question (a distinguishing claim) is allowed beside it."""
    primary = reply.outcomes[0].sub_question_id
    if not any(q != primary for q in sub_question_ids):
        return []
    sub_of = {o.key.strip(): o.sub_question_id for o in reply.outcomes}
    claimed = {c.option_id for c in reply.claims}
    return [
        o
        for o in option_ids
        if o != reply.status_quo and o in claimed
        and not any(
            c.option_id == o and c.role == "harm" and sub_of.get(c.outcome) for c in reply.claims
        )
    ]  # fmt: skip


def _names(a: str, b: str, labels: Mapping[str, str]) -> set[str]:
    """Words that name option ``a`` or ``b``: their id words, and the label words that tell the
    two labels apart."""
    words = set(_stems(a.replace("_", " "))) | set(_stems(b.replace("_", " ")))
    la, lb = set(_stems(labels.get(a, ""))), set(_stems(labels.get(b, "")))
    return words | {w for w in la ^ lb if len(w) >= LABEL_WORD_MIN}


def _stripped(claim: ClaimSpec, names: set[str]) -> tuple[str, ...]:
    return tuple(w for w in _stems(claim.statement) if w not in names)


def identical_pairs(reply: ClaimsReply, labels: Mapping[str, str] | None = None) -> list[str]:
    """``a/role = b/role`` for claims of two options whose statements are word-identical once the
    two options' names are removed."""
    claims = list(reply.claims)
    out: list[str] = []
    for i, a in enumerate(claims):
        for b in claims[i + 1 :]:
            if a.option_id == b.option_id:
                continue
            names = _names(a.option_id, b.option_id, labels or {})
            left = _stripped(a, names)
            if left and left == _stripped(b, names):
                out.append(f"{a.option_id}/{a.role} = {b.option_id}/{b.role}")
    return out


def _context(claim: ClaimSpec, reply: ClaimsReply, frame: ClaimFrame) -> str:
    outcome = next((o for o in reply.outcomes if o.key.strip() == claim.outcome), None)
    parts = [frame.question, frame.scopes.get(claim.option_id, "")]
    if outcome is not None:
        parts += [outcome.name, *outcome.search_terms]
        parts.append(frame.sub_questions.get(outcome.sub_question_id or "", ""))
    return " ".join(parts).lower()


def _group_key(match: str) -> str:
    text = match.replace("-", " ")
    if "income" in text:
        return "income"
    if text.startswith("poor"):
        return "poor"
    if text.startswith("marginali"):
        return "marginali"
    return text


def scope_drift(reply: ClaimsReply, frame: ClaimFrame) -> list[tuple[str, str]]:
    """``(option/role, group)`` for each claim that names a target group its option's S0
    definition, the question and the claim's outcome (with its sub-question) do not name."""
    out: list[tuple[str, str]] = []
    for c in reply.claims:
        context = _context(c, reply, frame)
        for m in GROUP.finditer(c.statement.lower()):
            key = _group_key(m.group(1))
            if not any(stem in context for stem in GROUP_CONTEXT.get(key, (key,))):
                out.append((f"{c.option_id}/{c.role}", m.group(1)))
    return out


def coverage_problem(
    reply: ClaimsReply,
    option_ids: Sequence[str],
    sub_question_ids: Sequence[str] = (),
    frame: ClaimFrame | None = None,
) -> list[Problem]:
    """Every problem of the reply, each with its code and message (empty when none)."""
    problems: list[Problem] = []
    off = harm_off_sub(reply, option_ids, sub_question_ids)
    if off:
        subs = sorted(q for q in sub_question_ids if q != reply.outcomes[0].sub_question_id)
        problems.append(
            Problem(
                "harm_off_sub",
                f"the harm claims of {off} sit on an outcome with no sub-question; put each "
                f"reform's harm on an outcome of a sub-question ({subs}) that asks about costs "
                "or harms",
            )
        )
    same = identical_pairs(reply, frame.labels if frame else {})
    if same:
        problems.append(
            Problem(
                "identical",
                f"claims {same} are word-identical apart from the option name; state what is "
                "specific to each option (its own mechanism, scope or outcome)",
            )
        )
    drift = scope_drift(reply, frame) if frame else []
    if drift and frame is not None:
        defs = {c.split("/")[0]: frame.scopes.get(c.split("/")[0], "") for c, _ in drift}
        problems.append(
            Problem(
                "scope_drift",
                f"claims {[f'{c} ({g})' for c, g in drift]} narrow the option to a group its S0 "
                f"definition does not name; keep each option's scope as defined: {defs}",
            )
        )
    return problems
