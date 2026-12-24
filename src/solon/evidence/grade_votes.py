"""D43c, D43d, D43f: the graders' field readings after the main grade calls.

* ``reask_missing`` (D43c): an ``evaluates`` or ``measures`` entry a grader was asked for and
  left out (absent, empty, or an invalid class word) is never a reading. Per call that answered,
  the sources with a hole go back to the same grader once, for those sources and entries only
  (``sample_idx`` 1, so the cache does not hand back the first reply). What is still missing
  stays missing: the other grader's reading stands as given.
* ``settle`` (D43d): per source, ``grade_fields.merge_fields``; splits across the key line go to
  a third grader of another vendor, batched in as few calls as possible
  (``grade_fields.break_ties``). A tie-break that fails, is refused or leaves an entry out keeps
  the conservative reading and is flagged.
* ``Call`` returns ``None`` for a failed or refused call (D43f): the caller flags it and the
  topic carries on with the readings it has.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

from solon.core.contracts.s01_evidence import EvidenceKind
from solon.evidence.grade_fields import Measure, MergedFields, break_ties, merge_fields
from solon.evidence.grade_roster import grade_pool
from solon.evidence.grade_schema import GradeEntry
from solon.evidence.pack import Candidate
from solon.llm.judging import Judge
from solon.llm.panel import Panel

REASK_SAMPLE = 1
TIEBREAK_BATCH = 10
"""Split sources per tie-break call. D43m: 25 per call let mistral answer 1 of 16 in the trial;
10 x ~330 tokens is 3.3k of the 12k s1_grade cap."""
FIELDS = ("evaluates", "measures")

Entries = dict[str, dict[str, GradeEntry]]
"""Source ref -> grader model id -> that grader's entry."""


@dataclass(frozen=True)
class FieldAsk:
    """One ``s1_grade`` call: its sources, the reform options and, per source, the claims."""

    cands: tuple[Candidate, ...]
    reform: tuple[str, ...]
    tags: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    sample_idx: int = 0

    def asked(self, c: Candidate) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """The options and claims this call asks of ``c`` (a statistic evaluates no option)."""
        options = () if c.kind is EvidenceKind.STATISTIC else self.reform
        return options, self.tags.get(c.ref, ())


Call = Callable[[Judge, FieldAsk], "tuple[GradeEntry, ...] | None"]


def grade_tiebreaker(panel: Panel, topic_id: str, graders: Sequence[Judge]) -> Judge | None:
    """D43d, D43l: the next model in the topic's grading rotation after the graders (mistral is
    not in it); None when there is none."""
    used = {g.model_id for g in graders}
    return next((j for j in grade_pool(panel, topic_id) if j.model_id not in used), None)


def holes(
    entry: GradeEntry, options: Sequence[str], claims: Sequence[str]
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The asked options and claims ``entry`` gave no valid reading for."""
    return (
        tuple(o for o in options if o not in entry.evaluates),
        tuple(k for k in claims if k not in entry.measures),
    )


def fill(
    entry: GradeEntry, extra: GradeEntry, options: Sequence[str], claims: Sequence[str]
) -> GradeEntry:
    """``entry`` with ``extra``'s readings for ``options`` and ``claims`` it lacks (its own stand;
    GRADE and the other fields stay the first reply's)."""
    ev = {**{o: v for o, v in extra.evaluates.items() if o in options}, **entry.evaluates}
    me = {**{k: v for k, v in extra.measures.items() if k in claims}, **entry.measures}
    return entry.model_copy(update={"evaluates": ev, "measures": me})


def _count_flags(prefix: str, counts: Counter[tuple[str, str]]) -> list[str]:
    return [f"{prefix}:{model}:{name}:{n}" for (model, name), n in counts.items() if n]


def omit_none(entry: GradeEntry, options: Sequence[str]) -> tuple[GradeEntry, int]:
    """D43q: a non-empty ``evaluates`` that leaves some asked options out reads ``none`` for
    them; an empty one is a missing field (D43c). ``(entry, options filled)``."""
    left = tuple(o for o in options if o not in entry.evaluates)
    if not entry.evaluates or not left:
        return entry, 0
    ev = {**entry.evaluates, **{o: "none" for o in left}}
    return entry.model_copy(update={"evaluates": ev}), len(left)


def reask_missing(
    call: Call, made: Sequence[tuple[Judge, FieldAsk]], entries: Entries
) -> tuple[Entries, list[str]]:
    """D43c: one re-ask per answered call, for its sources with a hole and only those entries.
    Flags ``grade_field_missing:<model>:<field>:<n>`` (sources with a hole in the first reply)
    and ``grade_field_unfilled:<model>:<field>:<n>`` (sources still lacking it after the re-ask)."""
    out: Entries = {ref: dict(by) for ref, by in entries.items()}
    first: Counter[tuple[str, str]] = Counter()
    left: Counter[tuple[str, str]] = Counter()
    omitted: Counter[tuple[str, str]] = Counter()
    for judge, ask in made:
        model = judge.model_id
        for c in ask.cands:
            if (e := out.get(c.ref, {}).get(model)) is not None:
                out[c.ref][model], n = omit_none(e, ask.asked(c)[0])
                omitted.update({(model, "n"): n})
        gaps = {
            c.ref: gap
            for c in ask.cands
            if (e := out.get(c.ref, {}).get(model)) is not None
            and any(gap := holes(e, *ask.asked(c)))
        }
        if not gaps:
            continue
        for ev, me in gaps.values():
            first.update({(model, "evaluates"): bool(ev), (model, "measures"): bool(me)})
        again = FieldAsk(
            tuple(c for c in ask.cands if c.ref in gaps),
            tuple(o for o in ask.reform if any(o in ev for ev, _ in gaps.values())),
            {ref: me for ref, (_, me) in gaps.items() if me},
            REASK_SAMPLE,
        )
        by_ref = {g.ref: g for g in call(judge, again) or ()}
        for ref, (ev, me) in gaps.items():
            if ref in by_ref:
                out[ref][model] = fill(out[ref][model], by_ref[ref], ev, me)
            ev2, me2 = holes(out[ref][model], ev, me)
            left.update({(model, "evaluates"): bool(ev2), (model, "measures"): bool(me2)})
    return out, [
        *(f"grade_omitted_none:{m}:{n}" for (m, _), n in omitted.items() if n),
        *_count_flags("grade_field_missing", first),
        *_count_flags("grade_field_unfilled", left),
    ]


def merged_of(
    by_grader: Mapping[str, GradeEntry], reform: Sequence[str], card_ids: Sequence[str]
) -> MergedFields:
    """``merge_fields`` over the graders' entries for one source, limited to the asked ids."""
    got = list(by_grader.values())
    return merge_fields(
        [{o: v for o, v in e.evaluates.items() if o in reform} for e in got],
        [{k: v for k, v in e.measures.items() if k in card_ids} for e in got],
    )


def _gaps(m: MergedFields, got: GradeEntry | None) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The split options and claims of ``m`` ``got`` (the tie-breaker's entry) lacks."""
    ev = got.evaluates if got else {}
    me = got.measures if got else {}
    return (
        tuple(o for o in m.split_evaluates if o not in ev),
        tuple(k for k in m.split_measures if k not in me),
    )


def _ask_splits(
    call: Call,
    judge: Judge,
    refs: Sequence[str],
    merged: Mapping[str, MergedFields],
    cands: Mapping[str, Candidate],
    reform: Sequence[str],
    answers: Mapping[str, GradeEntry],
    sample_idx: int,
) -> dict[str, GradeEntry]:
    """``answers`` plus ``judge``'s readings for the split entries of ``refs`` (batches of
    ``TIEBREAK_BATCH``). On the second round only the entries still missing are asked."""
    out = dict(answers)
    for start in range(0, len(refs), TIEBREAK_BATCH):
        part = refs[start : start + TIEBREAK_BATCH]
        want = {r: _gaps(merged[r], out.get(r)) if sample_idx else None for r in part}
        ev = {r: w[0] if w else tuple(merged[r].split_evaluates) for r, w in want.items()}
        me = {r: w[1] if w else tuple(merged[r].split_measures) for r, w in want.items()}
        ask = FieldAsk(
            tuple(cands[r] for r in part),
            tuple(o for o in reform if any(o in ev[r] for r in part)),
            {r: me[r] for r in part if me[r]},
            sample_idx,
        )
        for e in call(judge, ask) or ():
            if e.ref in merged:
                prev = out.get(e.ref)
                out[e.ref] = fill(prev, e, ev[e.ref], me[e.ref]) if prev else e
    return out


def settle(
    call: Call,
    tiebreaker: Judge | None,
    merged: Mapping[str, MergedFields],
    cands: Mapping[str, Candidate],
    reform: Sequence[str],
) -> tuple[dict[str, MergedFields], list[str]]:
    """D43d: send the split entries to ``tiebreaker`` (the split sources only, their split
    options and claims only) and settle them. Flags ``grade_tiebreak:<field>:<n>`` (entries
    sent) and ``grade_tiebreak_failed:<field>:<n>`` (left at the conservative reading: the call
    failed or was refused, the entry was left out, or there is no third grader)."""
    split = [r for r, m in merged.items() if m.split_evaluates or m.split_measures]
    out = dict(merged)
    if not split:
        return out, []
    sent = {
        "evaluates": sum(len(merged[r].split_evaluates) for r in split),
        "measures": sum(len(merged[r].split_measures) for r in split),
    }
    answers: dict[str, GradeEntry] = {}
    reasked = 0
    if tiebreaker is not None:
        answers = _ask_splits(call, tiebreaker, split, merged, cands, reform, answers, 0)
        again = [r for r in split if any(_gaps(merged[r], answers.get(r)))]
        if again:  # D43m: what the tie-breaker left out is asked once more, those entries only
            reasked = sum(len(g) for r in again for g in _gaps(merged[r], answers.get(r)))
            answers = _ask_splits(call, tiebreaker, again, merged, cands, reform, answers, 1)
    lost: Counter[str] = Counter()
    for r in split:
        e = answers.get(r)
        no_ev: dict[str, Measure] = {}
        out[r], lost_ev, lost_me = break_ties(
            merged[r], e.evaluates if e else {}, e.measures if e else no_ev
        )
        lost.update({"evaluates": lost_ev, "measures": lost_me})
    flags = [f"grade_tiebreak:{f}:{sent[f]}" for f in FIELDS if sent[f] and tiebreaker is not None]
    if reasked:
        flags.append(f"grade_tiebreak_reask:{reasked}")
    return out, flags + [f"grade_tiebreak_failed:{f}:{lost[f]}" for f in FIELDS if lost[f]]
