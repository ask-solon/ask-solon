"""the text the outcome matcher reads, and the burden rule. No model calls.

The matcher reads the graders' finding summary, plus the title and the abstract (``chunk_text``)
when the item has an abstract: of those, only sentences that report a result (``RESULT``) and do
not set the study up (``SETUP``), since abstracts name outcomes in their background and methods. The summary stays in because the pack's abstract can be cut short (``abstract_chars`` >
``len(chunk_text)``) and the summary was written from the full one. A
regressive-burden outcome (an income or spending share, regressivity) matches only an item that
states a burden term; "income" alone (health gains by income quintile) does not."""

from __future__ import annotations

import re
from collections.abc import Sequence

from solon.core.contracts.s01_evidence import EvidenceItem, EvidenceKind

_NUMBER = r"[$€£]?\d+(?:[.,]\d+)?"
_UNIT = (
    r"(?:\d+(?:[.,]\d+)?\s*)?"
    r"(?:millilit(?:re|er)s?|lit(?:re|er)s?|ml|cl|l|g|grams?|kg|oz|ounces?|cans?|bottles?"
    r"|servings?)\b"
)
THRESHOLD = re.compile(
    rf"{_NUMBER}(?:[\s-]*[a-z€$£]+){{0,4}}?(?:\s*/\s*|[\s-]+per[\s-]+){_UNIT}", re.IGNORECASE
)

SHARE = re.compile(
    r"\b(?:(?:spen[dt]\w*|income|budgets?|expenditures?)\b[^.;]{0,30}?\bshares?"
    r"|(?:shares?|proportion|percentage|fraction)\b[^.;]{0,30}?\b(?:spen[dt]\w*|income|budgets?"
    r"|expenditures?))\b",
    re.IGNORECASE,
)
"""A share of income or of spending ("income share", "spent a larger share on taxed drinks")."""
_REGRESSIVE = r"\b(?:regressiv|progressiv)\w*"
BURDEN = re.compile(
    rf"{_REGRESSIVE}|{SHARE.pattern}"
    r"|\b(?:tax|rent|rental|cost|housing[\s-]+cost)[\s-]+burden\w*"
    r"|\bburden\s+of\s+(?:the\s+|this\s+|a\s+)?(?:tax|levy|rent)\w*",
    re.IGNORECASE,
)
"""Burden terms. A bare "burden" is not one: abstracts speak of a "disease burden"."""
_BURDEN_OUTCOME = re.compile(rf"{_REGRESSIVE}|{SHARE.pattern}", re.IGNORECASE)


def strip_thresholds(text: str) -> str:
    return THRESHOLD.sub(" ", text)


def has_abstract(item: EvidenceItem) -> bool:
    return (
        item.kind is not EvidenceKind.STATISTIC
        and bool(item.abstract_chars)
        and bool(item.chunk_text.strip())
    )


_SENTENCE = re.compile(r"(?<=[.!?;])\s+|(?<=[a-z%)][.!?])(?=[A-Z])|\s*\b[A-Z][A-Za-z ,]{2,40}:\s+")
"""Sentence ends (pack abstracts can lose the space: "market.Leveraging") and section labels."""
RESULT = re.compile(
    r"\b(?:increased|reduced|reduces|reduction|decreased"
    r"|declined|lowered|rose|fell|raised|improved|worsened|associated"
    r"|found|finds|showed|shows|shown|revealed|reveals|indicated|indicates|suggested|suggests"
    r"|led\s+to|resulted|caused|averted|passed\s+(?:on|through)|pass-through"
    r"|no\s+significant|did\s+not|was\s+not|were\s+not)\b",
    re.IGNORECASE,
)
"""A sentence that reports a result."""
SETUP = re.compile(
    r"\b(?:aims?|aimed|objectives?|purpose|background|although|unknown|we\s+(?:study|examine"
    r"|assess|estimate|investigate|use|used|exploit|conduct|conducted|develop|developed|model"
    r"|simulate|evaluate)|this\s+(?:study|paper|article|review)"
    r"\s+(?:aims|aimed|examines|assesses|estimates|investigates|uses|evaluates)"
    r"|to\s+(?:examine|assess|estimate|investigate|evaluate|study|clarify|incentivi[sz]e|target)"
    r"|is\s+unclear|remains?\s+(?:unclear|poorly)|categories\s+included|while"
    r"|(?:has|have)\s+not\s+been)\b",
    re.IGNORECASE,
)
"""A sentence that sets the study up (aim, background, method): not what it found."""


def result_sentences(text: str) -> str:
    """The sentences of ``text`` that report a result and do not set the study up."""
    parts = (p.strip() for p in _SENTENCE.split(text))
    return " ".join(p for p in parts if p and RESULT.search(p) and not SETUP.search(p))


def matcher_text(item: EvidenceItem) -> str:
    """What reads: the summary, plus the title and the abstract's result sentences when there
    is an abstract; numeric threshold phrases removed. An outcome named in an abstract's
    background or method ("to incentivize reformulation", "categories included verification")
    is not one the study measured."""
    text = item.finding_summary
    if has_abstract(item):
        text = f"{text} {result_sentences(f'{item.title}. {item.chunk_text}')}"
    return strip_thresholds(text)


NO_FINDINGS = re.compile(
    r"\b(?:reports?|gives?|states?|presents?)\s+no\s+(?:findings|results)\b"
    r"|\bno\s+(?:findings|results)\s+(?:are|were)\s+(?:reported|given|stated)\b",
    re.IGNORECASE,
)
"""The graders' summary says the abstract reports no finding (a protocol, a cohort profile)."""


def reports_nothing(item: EvidenceItem) -> bool:
    return bool(NO_FINDINGS.search(item.finding_summary))


def burden_outcome(terms: Sequence[str]) -> bool:
    """The outcome is a regressive burden: a term names regressivity or an income or spending
    share ("income share", "share of food spending")."""
    return any(_BURDEN_OUTCOME.search(t) for t in terms)


def states_burden(text: str) -> bool:
    return bool(BURDEN.search(text))
