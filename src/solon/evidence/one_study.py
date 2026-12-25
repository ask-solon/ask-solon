"""One study that the pack holds under several titles counts once.

``title_dedupe`` merges papers of the same title before anyone reads them. What is left are a data
deposit ("Replication data for: ..."), a policy brief and a working paper with a shorter title: the
readers grade each of them, and every argument they stand under counted one study two or three
times. After the grading, two papers with the same first author, where every content word of the
shorter title is in the longer one, are one study. No model reads anything again.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence

from solon.core.contracts.s01_evidence import EvidenceItem
from solon.evidence.stemming import STOPWORDS, WORD

MIN_WORDS = 3
"""A shorter title is too general to say that two papers are one study."""
LABELS = re.compile(r"replication data for|policy brief|working paper", re.IGNORECASE)
"""Say what kind of paper it is, not what the study is about."""
DESIGNS = (
    "meta_analysis",
    "systematic_review",
    "rct",
    "quasi_experimental",
    "cohort",
    "cross_sectional",
    "cost_accounting",
    "modelling",
    "measurement",
    "case_study",
    "qualitative",
    "review",
)
"""Best first; any other design comes last."""


def _plain(text: str) -> str:
    """Lower case without accents: González and Gonzalez are one name."""
    split = unicodedata.normalize("NFKD", text)
    return "".join(c for c in split if not unicodedata.combining(c)).lower()


def title_words(title: str) -> frozenset[str]:
    """The content words of ``title``, each without a plural s."""
    words = WORD.findall(LABELS.sub(" ", _plain(title)))
    return frozenset(
        w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
        for w in words
        if w not in STOPWORDS
    )


def _first_author(item: EvidenceItem) -> tuple[str, str]:
    """Surname and first initial (empty when the source gives only a surname)."""
    if not item.authors:
        return "", ""
    name = _plain(item.authors[0])
    last, comma, given = name.partition(",")
    if not comma:
        *before, last = name.split() or [""]
        given = " ".join(before)
    return " ".join(WORD.findall(last)), given.strip()[:1]


def same_study(a: EvidenceItem, b: EvidenceItem) -> bool:
    (name_a, initial_a), (name_b, initial_b) = _first_author(a), _first_author(b)
    if not name_a or name_a != name_b:
        return False
    if initial_a and initial_b and initial_a != initial_b:
        return False
    short, long = sorted((title_words(a.title), title_words(b.title)), key=len)
    return len(short) >= MIN_WORDS and short <= long


def _best_first(item: EvidenceItem) -> tuple[int, int, float, str]:
    design = DESIGNS.index(item.design) if item.design in DESIGNS else len(DESIGNS)
    return design, -(item.year or 0), -item.weight, item.evidence_id


def once_each(
    items: Sequence[EvidenceItem],
) -> tuple[tuple[EvidenceItem, ...], tuple[str, ...]]:
    """``items`` with one paper per study, the best design and then the newest, in their order;
    and a flag ``same_study:<left out>=<kept>`` for each paper left out. A paper that found
    something for an argument that the kept one did not find stays too."""
    kept: list[EvidenceItem] = []
    flags: dict[str, str] = {}
    for item in sorted(items, key=_best_first):
        twin = next(
            (
                k
                for k in kept
                if same_study(k, item) and set(item.claim_findings) <= set(k.claim_findings)
            ),
            None,
        )
        if twin is None:
            kept.append(item)
        else:
            flags[item.evidence_id] = f"same_study:{item.evidence_id}={twin.evidence_id}"
    left = tuple(i for i in items if i.evidence_id not in flags)
    return left, tuple(flags[i.evidence_id] for i in items if i.evidence_id in flags)
