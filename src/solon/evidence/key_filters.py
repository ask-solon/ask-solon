"""Two per-item key filters for claim bodies: option parameters and measured costs. No model
calls and no topic word lists.

when an item's text states a parameter that tells the kept reform options apart (flat vs
tiered, broad vs targeted, an age), it keys only the options that parameter matches. A parameter
the options do not differ on is ignored; an item that states none keys every option that shares
the lever. The parser is 's (``case_rules``), so cases and keys read parameters the same way.

ex-post cost accounting (actual programme budgets, built projects' costs and build times) is
observational evidence: it enters the body whatever its free-text design (other, case study),
starts at most at low (``BodyRules.primary_cap``) and R7 can lift it to moderate. An ex-ante
model or simulation keeps the modelling cap. The words are generic design and measurement words."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import replace

from solon.core.contracts.s01_evidence import EvidenceItem, EvidenceKind
from solon.evidence.case_rules import Params, case_params, option_params, params_mismatch

# --- ----------------------------------------------------------------------------------------


def item_params(item: EvidenceItem) -> Params:
    """The parameters an item states: its title and the graders' summary of what it studied."""
    return case_params(item.title, item.finding_summary, "")


def option_param_map(options: Mapping[str, tuple[str, str]]) -> dict[str, Params]:
    """``options``: option id -> (label, description), reform options only."""
    return {o: option_params(label, description) for o, (label, description) in options.items()}


def _differs(values: Sequence[object]) -> bool:
    stated = {v for v in values if v is not None}
    return len(stated) >= 2


def telling(params: Mapping[str, Params]) -> Params:
    """A mask of the dimensions on which at least two options state different values."""
    ps = list(params.values())
    return Params(
        age=1 if _differs([p.age for p in ps]) else None,
        shape="x" if _differs([p.shape for p in ps]) else None,
        scope="x" if _differs([p.scope for p in ps]) else None,
    )


def _masked(p: Params, mask: Params) -> Params:
    return replace(
        p,
        age=p.age if mask.age is not None else None,
        no_age=False,
        shape=p.shape if mask.shape is not None else None,
        scope=p.scope if mask.scope is not None else None,
    )


def param_out(items: Sequence[EvidenceItem], option: Params | None, mask: Params) -> frozenset[str]:
    """Ids of the items whose stated parameter (on a telling dimension) differs from ``option``."""
    if option is None or mask == Params():
        return frozenset()
    own = _masked(option, mask)
    return frozenset(
        i.evidence_id for i in items if params_mismatch(_masked(item_params(i), mask), own)
    )


# --- ----------------------------------------------------------------------------------------

_COST = re.compile(
    r"\b(?:costs?|spending|expenditures?|budgets?|overruns?|outlays?|fiscal|delays?|durations?"
    r"|lead[\s-]+times?|build[\s-]+times?|construction\s+times?|schedules?)\b",
    re.IGNORECASE,
)
"""A cost, budget or time measure."""
_EX_POST = re.compile(
    r"\bex[\s-]?post\b|\bretrospective\w*|\bhistorical\b|\bactual\b|\breali[sz]ed\b|\boutturn\b"
    r"|\boverruns?\b|\baudit\w*|\baccounting\b|\badministrative\s+(?:data|records)\b"
    r"|\b(?:completed|built|finished|operating|recent)\b[^.;]{0,60}?\b(?:projects?|plants?"
    r"|programmes?|programs?|builds?|facilities)\b|\b\d{2,}\s+(?:\w+\s+){0,2}(?:projects|plants"
    r"|programmes|programs|facilities)\b",
    re.IGNORECASE,
)
"""Ex-post accounting: costs or times measured on things that were built or run."""
_EX_ANTE = re.compile(
    r"\bmodel\w*|\bsimulat\w*|\bscenarios?\b|\bprojections?\b|\bprojected\b|\bforecast\w*"
    r"|\belicitation\b|\bmonte\s+carlo\b|\boptimi[sz]\w*|\bhypothetical\b|\bproposed\b"
    r"|\bwould\b|\bex[\s-]?ante\b",
    re.IGNORECASE,
)
"""Ex-ante modelling: costs estimated for what does not exist yet."""
COST_ACCOUNTING = "cost_accounting"
"""``designs.normalise_design``'s name for ex-post cost accounting ()."""
_STRONG = frozenset({"rct", "quasi_experimental", "meta_analysis", "systematic_review"})


def ex_post_cost(item: EvidenceItem) -> bool:
    """the item accounts measured costs or times ex post (not a model, not a review)."""
    if item.kind is EvidenceKind.STATISTIC or item.design in _STRONG or "review" in item.design:
        return False
    if item.design == COST_ACCOUNTING:  # the item build's normalised name (``designs``)
        return True
    text = " ".join((item.title, item.finding_summary, item.design_quote or ""))
    return bool(_COST.search(text) and _EX_POST.search(text)) and not _EX_ANTE.search(text)
