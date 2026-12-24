"""D36b: does an item evaluate the option's lever, a close variant of it, or an exposure? No model
calls, and no topic word lists: the lever's words come from the topic's own S0 text.

Three readings per item (``reading_of``):

- ``direct``: the graders saw no indirect intervention (``indirectness`` none) and the text names
  no pilot, trial or voluntary scheme. It keys reform claims at its own level. - ``variant``: a close variant of the lever (a pilot, field trial, voluntary adoption or policy
  model). It keys reform claims with one R4 indirectness level off (``bodies.body_of``). It never keys a reform claim (directly or through the mirror); it
  may key a status quo claim.

The graders' ``indirectness`` is one input, not the verdict. An item they read as ``intervention``
or ``both`` is a variant when its title, summary or result sentences (``outcome_text``) name the
lever: a lever word (``Lever.instrument``), or a generic evaluation word (``EVALUATION``: pilot,
trial, experiment, programme, reform, introduction of ...) together with any topic word
(``Lever.topic``). Else it is an exposure. A single lever word from a description only (not the
lever's name in a label) beside an association phrase (``EXPOSURE``) is an exposure too ("long
working hours were associated with").

``Lever`` is built from the S0 question and the reform options' labels and descriptions:
- topic words: every content stem of those texts, less ``FILLER`` and ``PEOPLE`` (generic lists);
- instrument words: the label stems and the description stems the question lacks, less the stems
  of the outcome labels (what is measured is not the lever)."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from solon.core.contracts.s01_evidence import EvidenceItem
from solon.evidence.outcome_text import has_abstract, result_sentences
from solon.evidence.stemming import STOPWORDS, WORD, stem, stems_of

Reading = Literal["direct", "variant", "exposure"]
MECHANISM = frozenset({"intervention", "both"})

FILLER = frozenset(
    stem(w)
    for w in [
        "should",
        "must",
        "may",
        "might",
        "can",
        "could",
        "would",
        "will",
        "shall",
        "do",
        "does",
        "not",
        "no",
        "yes",
        "whether",
        "what",
        "which",
        "when",
        "where",
        "while",
        "how",
        "much",
        "many",
        "more",
        "most",
        "less",
        "few",
        "fewer",
        "every",
        "all",
        "any",
        "some",
        "other",
        "others",
        "both",
        "only",
        "also",
        "rather",
        "instead",
        "alone",
        "primarily",
        "mainly",
        "use",
        "using",
        "rely",
        "relying",
        "make",
        "set",
        "give",
        "allow",
        "allowing",
        "leave",
        "let",
        "provide",
        "providing",
        "establish",
        "established",
        "consider",
        "deciding",
        "decide",
        "factors",
        "approach",
        "approaches",
        "new",
        "increase",
        "increases",
        "decrease",
        "reduce",
        "reducing",
        "raise",
        "lower",
        "higher",
        "high",
        "low",
        "including",
        "based",
        "subject",
        "without",
        "specific",
        "specified",
        "government",
        "governments",
        "country",
        "countries",
        "state",
        "states",
        "national",
        "law",
    ]
)
"""Generic function words, modal verbs, quantifiers, direction verbs and the actors of any policy
question: never a lever word ("law" is the question's frame, not the option's lever)."""

PEOPLE = frozenset(
    stem(w)
    for w in [
        "people",
        "person",
        "persons",
        "anyone",
        "everyone",
        "adult",
        "adults",
        "child",
        "children",
        "user",
        "users",
        "worker",
        "workers",
        "employer",
        "employers",
        "household",
        "households",
        "resident",
        "residents",
        "citizen",
        "citizens",
        "individual",
        "individuals",
        "young",
        "younger",
        "older",
        "participant",
        "participants",
        "member",
        "members",
    ]
)
"""Generic population nouns: who a policy covers, not what it does."""

_DESIGN_PHRASES = re.compile(
    r"\b(?:randomi[sz]ed(?:[\s-]+controlled)?|controlled|cluster)[\s-]+trials?\b|\bRCTs?\b"
    r"|\b(?:quasi|natural)[\s-]+experiment\w*|\bexperimental\s+(?:design|study|evidence)\b",
    re.IGNORECASE,
)
"""Study-design phrases: a randomised trial or a natural experiment names a method, not a pilot."""

EVALUATION = re.compile(
    r"\b(?:pilot\w*|trials?|experiments?|programmes?|programs?|reforms?|schemes?"
    r"|introduc(?:tion|ed|ing)\s+(?:of\s+)?|implement(?:ation|ed|ing)|polic(?:y|ies))\b",
    re.IGNORECASE,
)
"""Generic evaluation words: the item studies a policy act, not an exposure."""

TRIAL = re.compile(r"\b(?:pilot\w*|trials?|experiments?|voluntar\w*)\b", re.IGNORECASE)
"""A pilot, field trial or voluntary scheme (design phrases removed): a close variant of a
statutory lever even when the graders saw no indirectness."""

EXPOSURE = re.compile(r"\b(?:associat\w*|correlat\w*|expos(?:ed|ure)|linked\s+to)\b", re.IGNORECASE)
"""An association phrase: the exposure -> outcome reading."""


@dataclass(frozen=True)
class Lever:
    """The topic's lever words (stems), from S0 and the plan's outcome labels."""

    topic: frozenset[str] = frozenset()
    instrument: frozenset[str] = frozenset()
    named: frozenset[str] = frozenset()
    """The instrument words an option label holds: the lever's name ("cap", "tax", "mandate")."""
    phrases: frozenset[tuple[str, str]] = frozenset()


def _sequence(text: str) -> list[str]:
    words = (stem(w) for w in WORD.findall(text.lower().replace("_", " ")) if w not in STOPWORDS)
    return [w for w in words if w not in FILLER and w not in PEOPLE]


def _content(text: str) -> set[str]:
    return set(_sequence(text))


def _pairs(words: Sequence[str]) -> set[tuple[str, str]]:
    return set(zip(words, words[1:], strict=False))


def lever_of(
    question: str, options: Sequence[tuple[str, str]], outcome_labels: Sequence[str]
) -> Lever:
    """``options``: (label, description) of each reform option (the status quo is no lever)."""
    asked = _content(question)
    labels: set[str] = set()
    described: set[str] = set()
    phrases: set[tuple[str, str]] = set()
    for label, description in options:
        labels |= _content(label)
        described |= _content(description)
        phrases |= _pairs(_sequence(label))
    measured: set[str] = set()
    for name in outcome_labels:
        measured |= stems_of(name)
    instrument = (labels | (described - asked)) - measured
    return Lever(
        topic=frozenset(asked | labels | described),
        instrument=frozenset(instrument),
        named=frozenset(instrument & labels),
        phrases=frozenset(phrases),
    )


def lever_text(item: EvidenceItem) -> str:
    """Title, summary and the abstract's result sentences; design phrases removed."""
    text = f"{item.title}. {item.finding_summary}"
    if has_abstract(item):
        text = f"{text} {result_sentences(item.chunk_text)}"
    return _DESIGN_PHRASES.sub(" ", text)


def _without_contrasts(text: str) -> str:
    """Drop "instead of ..." and "compared with ..." clauses: the other arm is not the lever."""
    return re.sub(
        r"\b(?:instead\s+of|rather\s+than|compared\s+(?:with|to)|versus|vs)\b[^,;.]*",
        " ",
        text,
        flags=re.IGNORECASE,
    )


def reading_of(item: EvidenceItem, lever: Lever) -> Reading:
    """D36b reading of one item (see the module docstring)."""
    text = lever_text(item)
    if item.indirectness not in MECHANISM:
        return "variant" if TRIAL.search(text) else "direct"
    sequence = _sequence(_without_contrasts(text))
    words = set(sequence)
    hits = words & lever.instrument
    evaluates = bool(EVALUATION.search(text)) and bool(words & lever.topic)
    named = bool(hits & lever.named) or bool(_pairs(sequence) & lever.phrases)
    if evaluates or named or len(hits) >= 2 or (hits and not EXPOSURE.search(text)):
        return "variant"
    return "exposure"


def readings(items: Sequence[EvidenceItem], lever: Lever) -> Mapping[str, Reading]:
    return {i.evidence_id: reading_of(i, lever) for i in items}


def mechanism_ids(items: Sequence[EvidenceItem], lever: Lever) -> frozenset[str]:
    """Ids of the exposure and behaviour items (): they never key a reform claim."""
    return frozenset(e for e, r in readings(items, lever).items() if r == "exposure")


def variant_ids(items: Sequence[EvidenceItem], lever: Lever) -> frozenset[str]:
    """Ids of the close variants (D36b): they key a reform claim one R4 level down."""
    return frozenset(e for e, r in readings(items, lever).items() if r == "variant")
