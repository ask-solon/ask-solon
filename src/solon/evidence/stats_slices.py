"""Slices of one statistics indicator: pin the one the outcome names, label every kept slice.

Some datasets return several values of a classifying dimension under one title (Eurostat
``sdg_02_10`` returns obese, pre-obese and overweight shares as "Obesity rate by body mass index").
Without a pin every slice reads as the headline figure. ``pin_slices`` keeps, per classifying
dimension, only the values whose label best matches the outcome's words (more words shared, then
fewer words the outcome does not name); when no value shares a word, every value stays as its own
series. ``label_slices`` puts the dimension values into the title the screen and the pack show, and
``dedupe_slices`` keeps one series per (indicator, dimension, country).
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import replace

from solon.evidence.outcomes import StatMeta
from solon.evidence.stats import StatSeries, query_words

_WORD = re.compile(r"[a-z0-9]+")
_FILLER = frozenset({"and", "the", "for", "with", "from", "than", "per", "all", "total"})


def _stem(word: str) -> str:
    """A crude stem so that "obesity", "obese" and "obesogenic" meet at "obes"."""
    word = word.lower()
    for suffix in ("ities", "ity", "ies", "ing", "ness", "ed", "es", "s", "e", "y"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)]
    return word


def _stems(text: str) -> set[str]:
    return {_stem(w) for w in _WORD.findall(text.lower()) if len(w) >= 3 and w not in _FILLER}


def outcome_stems(*texts: str) -> frozenset[str]:
    """The stems of the outcome's name and synonyms (the words a slice label can share)."""
    words = [w for text in texts for w in query_words(text)]
    return frozenset(_stem(w) for w in words)


POPULATION_PAIRS: tuple[tuple[str, str], ...] = (
    (
        r"\b(?:tenants?|renters?|rent(?:ers|ed|al)?|leas\w+)\b",
        r"\b(?:owners?|owner-occup\w+|home-?owners?|mortgag\w+)\b",
    ),
    (
        r"(?<!non-)(?<!non )(?<!non)\bresidential\b",
        r"\bnon-?\s?residential\b|\bcommercial\b|\bindustrial\b",
    ),
)
"""Opposed populations as regex pairs (side A, side B): a series about one side does not measure an
outcome about the other. More pairs come from ``[s1_evidence] stats_population_pairs``."""


def _side(pattern: str, text: str) -> bool:
    return re.search(pattern, text.lower()) is not None


def population_conflict(
    outcome_text: str, label: str, pairs: Sequence[tuple[str, str]] = POPULATION_PAIRS
) -> bool:
    """True when the outcome names one side of a pair and the label names only the other."""
    for a, b in pairs:
        out_a, out_b = _side(a, outcome_text), _side(b, outcome_text)
        lab_a, lab_b = _side(a, label), _side(b, label)
        if (out_a and not out_b and lab_b and not lab_a) or (
            out_b and not out_a and lab_a and not lab_b
        ):
            return True
    return False


def _labels(s: StatSeries) -> list[str]:
    head = s.title.split(" [", 1)[0]
    return [*(label for _, label in s.dimensions), head]


def drop_conflicting(
    series: Sequence[StatSeries],
    meta: StatMeta,
    outcome_text: str,
    pairs: Sequence[tuple[str, str]] = POPULATION_PAIRS,
) -> tuple[list[StatSeries], StatMeta, int]:
    """Slices of an ``exact`` match whose dimension value or title contradicts the outcome's
    population are dropped; when every slice does, they stay but the match is demoted to proxy.

    Returns (slices, meta, number of conflicting slices)."""
    if meta.match != "exact":
        return list(series), meta, 0
    bad = [
        s for s in series if any(population_conflict(outcome_text, x, pairs) for x in _labels(s))
    ]
    if not bad:
        return list(series), meta, 0
    if len(bad) < len(series):
        return [s for s in series if s not in bad], meta, len(bad)
    note = "population conflict: the slices measure another population than the outcome"
    demoted = replace(meta, match="proxy", reason=f"{meta.reason}; {note}".lstrip("; "))
    return list(series), demoted, len(bad)


def _score(label: str, wanted: frozenset[str]) -> tuple[int, int]:
    """(words shared with the outcome, words the outcome does not name), better is lower."""
    stems = _stems(label)
    return -len(stems & wanted), len(stems - wanted)


def _classifying(series: Sequence[StatSeries]) -> dict[str, set[str]]:
    """Dimension -> its values, for the dimensions that take more than one value."""
    values: dict[str, set[str]] = {}
    for s in series:
        for name, label in s.dimensions:
            values.setdefault(name, set()).add(label)
    return {name: labels for name, labels in values.items() if len(labels) > 1}


def pin_slices(
    series: Sequence[StatSeries],
    wanted: frozenset[str],
    outcome_text: str = "",
    pairs: Sequence[tuple[str, str]] = POPULATION_PAIRS,
) -> list[StatSeries]:
    """``series`` of one indicator, narrowed to the dimension values that best match ``wanted``."""
    kept = list(series)
    for name, labels in sorted(_classifying(series).items()):
        if outcome_text:
            fitting = {x for x in labels if not population_conflict(outcome_text, x, pairs)}
            if fitting and fitting != labels:
                kept = [s for s in kept if dict(s.dimensions).get(name) in fitting | {None}]
                labels = fitting
        scores = {label: _score(label, wanted) for label in labels}
        best = min(scores.values())
        if best[0] == 0:  # no value shares a word with the outcome: keep them all, labelled
            continue
        winners = {label for label, score in scores.items() if score == best}
        kept = [s for s in kept if dict(s.dimensions).get(name) in winners | {None}]
    return kept


def label_slices(series: Iterable[StatSeries]) -> list[StatSeries]:
    """Add the dimension values to the title: ``Title [BMI: Obese; Sex: Total]``."""
    out = []
    for s in series:
        tail = "; ".join(f"{name}: {label}" for name, label in s.dimensions)
        if tail and f"[{tail}]" not in s.title:
            s = s.model_copy(update={"title": f"{s.title} [{tail}]"})
        out.append(s)
    return out


def dedupe_slices(series: Iterable[StatSeries]) -> list[StatSeries]:
    """One series per (source, indicator, dimensions, country); the first one wins."""
    seen: set[tuple[object, ...]] = set()
    out = []
    for s in series:
        key = (s.source, s.source_id, s.dimensions, s.geography_code or s.geography)
        if key not in seen:
            seen.add(key)
            out.append(s)
    return out
