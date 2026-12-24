"""D43l: who grades, tie-breaks and stands in for a failed grader in ``s1_grade``.

mistral-small is out of ``s1_grade`` (trial: no ``ref`` on 9 of 11 first replies, short lists,
1 of 16 tie-break entries). Each topic's rotation is the utility models that are left (haiku,
deepseek, solar): the models after the topic's starting bloc in the extractor cycle, then the
starting bloc's own. The first ``n`` grade, the next breaks ties and is the fallback of a grader
whose call fails (so it may do both). Every other stage keeps ``classifier_judges``."""

from __future__ import annotations

import hashlib

from solon.llm.judging import Judge, judge_for
from solon.llm.panel import Panel, vendor_of

GRADE_EXCLUDED_VENDORS: frozenset[str] = frozenset({"mistralai"})
"""Vendors that never take an ``s1_grade`` call, as grader, tie-breaker or fallback."""


def grade_pool(panel: Panel, topic_id: str) -> tuple[Judge, ...]:
    """The topic's grading rotation: every utility model but the excluded vendors'."""
    cycle = panel.extractor_cycle
    start = int(hashlib.sha256(topic_id.encode()).hexdigest()[:8], 16) % len(cycle)
    order = [cycle[(start + step) % len(cycle)] for step in range(1, len(cycle) + 1)]
    models = [panel.utility[b] for b in order if b in panel.utility]
    return tuple(judge_for(panel, m) for m in models if vendor_of(m) not in GRADE_EXCLUDED_VENDORS)


def grade_graders(panel: Panel, topic_id: str, n: int) -> tuple[Judge, ...]:
    """The ``n`` graders of a topic."""
    return grade_pool(panel, topic_id)[:n]
