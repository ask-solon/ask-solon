"""does an item's finding measure a claim's outcome? The lexical matcher (no model calls).

With s1_grade v4 replies the graders' ``measures`` decides (``grader_keys``); this matcher is
then only a disagreement check, run without the topic lists, and the fallback for v3 replies."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import TYPE_CHECKING

from solon.core.contracts.s01_evidence import EvidenceItem
from solon.evidence.outcome_heads import MEASURE_FILLER, head_of, unit_synonym
from solon.evidence.outcome_text import burden_outcome, matcher_text, reports_nothing, states_burden
from solon.evidence.stemming import STOPWORDS, WORD, canon_of, stem, stems_of, word_stems

if TYPE_CHECKING:
    from solon.evidence.bodies import BodyRules


def _canon(rules: BodyRules) -> dict[str, str]:
    return canon_of(rules.synonyms)


def _without_interventions(text: str, topic: str, rules: BodyRules) -> list[str]:
    """Stems of ``text`` with each intervention phrase removed: a topic stem directly followed by
    a policy noun (``rules.policy_nouns``), e.g."""
    words = word_stems(text)
    topic_stems = stems_of(topic)
    nouns = {stem(w.lower()) for w in rules.policy_nouns}
    out: list[str] = []
    skip = False
    for n, w in enumerate(words):
        if skip:
            skip = False
        elif w in topic_stems and n + 1 < len(words) and words[n + 1] in nouns:
            skip = True
        else:
            out.append(w)
    return out


_COMPARISON = re.compile(
    r"\b(?:compared\s+(?:with|to)|relative\s+to|versus|vs|than|control\s+groups?|exempt\w*"
    r"|non-?treated|untreated)\b[^,;.]*",
    re.IGNORECASE,
)


def without_comparisons(text: str) -> str:
    """(round 10): ``text`` without comparison or control clauses ("relative to exempt new
    construction", "than non-exercise", "control group ..."): what the finding says about the
    comparator is not what it measures. A clause runs to the next comma, semicolon or full stop."""
    return _COMPARISON.sub(" ", text)


def _label_words(labels: Sequence[str], topic: str) -> list[str]:
    """Stems of the option labels (and ids) that name the option, not the question: flat, tiered,
    broad."""
    subject = stems_of(topic)

    def shared(w: str) -> bool:
        return any(len(w) >= 4 and (t.startswith(w) or w.startswith(t)) for t in subject)

    words = (stem(w) for label in labels for w in WORD.findall(label.lower().replace("_", " ")))
    return [w for w in words if w not in STOPWORDS and not shared(w)]


MIN_LABELS = 3


def generic_stems(
    topic: str, outcome_names: Sequence[str], rules: BodyRules
) -> tuple[frozenset[str], frozenset[str]]:
    """(v9): the stems that name the topic, not an outcome: in more than half of the outcome
    labels (synonym groups folded), or in the topic question."""
    canon = _canon(rules)
    topic_stems = frozenset(canon.get(w, w) for w in stems_of(topic))
    counts: dict[str, int] = {}
    for name in outcome_names:
        for w in {canon.get(w, w) for w in stems_of(name)}:
            counts[w] = counts.get(w, 0) + 1
    few = len(outcome_names) < MIN_LABELS  # a share of one or two labels says nothing
    common = frozenset(w for w, n in counts.items() if not few and n * 2 > len(outcome_names))
    return common | topic_stems, topic_stems


def _is_generic(w: str, data: frozenset[str], topic_stems: frozenset[str]) -> bool:
    return w in data or any(
        min(len(w), len(t)) >= 4 and (t.startswith(w) or w.startswith(t)) for t in topic_stems
    )


def measures_outcome(
    item: EvidenceItem,
    terms: Sequence[str],
    rules: BodyRules,
    topic: str = "",
    labels: Sequence[str] = (),
    outcome_names: Sequence[str] = (),
    unit: str | None = None,
) -> bool:
    """the item's pooled finding names the claim's outcome. Per outcome term (label or search term), after folding the
    synonym groups: a stem is generic when it is configured generic, an option-label word, in the
    topic question, or in more than half of ``outcome_names``. A generic stem never makes a match
    on its own: at least one of the term's other stems must be found, and the share of those
    reaches ``outcome_min_share``. The outcome's label (the first term), when made only of generic
    stems, needs every stem that is not configured generic; a search term of that kind is skipped. No terms or a zero share: True.

    the text is the title, summary and abstract when the item has an abstract (else the
    summary), numeric threshold phrases removed (``matcher_text``); a regressive-burden outcome
    also needs a burden term in it (``burden_outcome``). A summary that says the abstract reports
    no finding measures nothing (``reports_nothing``).

    (``outcome_heads``): the label's head noun is never generic; measure fillers ("related",
    "level", "rate") never count; ``unit`` (the plan's unit hint) adds one synonym of the head."""
    if rules.outcome_min_share <= 0 or not terms:
        return True
    text = matcher_text(item)
    if reports_nothing(item) or (burden_outcome(terms) and not states_burden(text)):
        return False
    canon = _canon(rules)
    head = head_of(terms[0])
    head = canon.get(head, head) if head else None
    if head and (synonym := unit_synonym(unit)) and canon.get(synonym, synonym) != head:
        canon = {**canon, synonym: head}

    def fold(words: Sequence[str] | frozenset[str]) -> set[str]:
        return {canon.get(w, w) for w in words}

    configured = fold(
        [stem(w.lower()) for w in (*rules.generic, *rules.population, *_label_words(labels, topic))]
    ) - {head}
    data, topic_stems = generic_stems(topic, outcome_names, rules)
    have = fold(_without_interventions(without_comparisons(text), topic, rules))
    for n, term in enumerate(terms):
        full = fold(stems_of(term)) - MEASURE_FILLER
        want = full - configured
        specific = {w for w in want if w == head or not _is_generic(w, data, topic_stems)}
        if specific:
            hit = len(specific & have)
            if hit and hit / len(specific) >= rules.outcome_min_share - 1e-9:
                return True
        elif want:
            if n == 0 and want <= have:
                return True
        elif n == 0 and full and full <= have:
            return True
    return False
