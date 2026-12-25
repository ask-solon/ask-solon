"""S1 screening and GRADE grading by cross-bloc utility models, and the item weights.

* ``screen_batches``: batches of candidates get a relevance score, sub-question tags, a direction
  per option (``supports | opposes | mixed | none``) and sparse claim findings from one utility
  model. ``claim_keep`` then keeps ``keep_top`` of those above ``min_relevance``: reserved slots
  per claim first (best evidence first), so no claim is crowded out; the rest by relevance.
* ``grade``: the same survivors are graded by ``n_graders`` utility models from different blocs.
  The lower GRADE wins, so a lenient grader never lifts a source (decision ).
* ``build_items``: weight = quality(GRADE) x relevance x recency x citation factor, then ids in
  weight order. Recency is a tie-breaker (floor 0.5), never a filter.

A model whose reply is unusable after the repair and the re-ask is skipped and named in a flag;
the stage carries on with the other graders."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Protocol, cast

from solon.core.contracts.s00_framing import Option, SubQuestion
from solon.core.contracts.s01_evidence import (
    CheckStatus,
    ClaimFinding,
    DesignSource,
    Evaluates,
    EvidenceItem,
    EvidenceKind,
    Fit,
    Indirectness,
    Stance,
    StanceVote,
)
from solon.core.contracts.s01_evidence import StatSeries as ContractSeries
from solon.core.contracts.topic import Grade
from solon.core.hashing import bytes_sha256
from solon.core.stage import StageContext
from solon.evidence.argument_studies import grade_texts, without_a_policy
from solon.evidence.claim_coverage import option_line
from solon.evidence.designs import design_raw_of, normalise_design
from solon.evidence.grade_fields import ClaimCard, MergedFields, claims_block, tags_line
from solon.evidence.grade_roster import GRADE_EXCLUDED_VENDORS
from solon.evidence.grade_schema import (  # noqa: F401  (GradeReply re-exported)
    DEFAULT_DESIGN,
    GradeEntry,
    GradeReply,
    drop_unknown_ids,
    grade_reply_model,
)
from solon.evidence.grade_votes import Entries, FieldAsk, merged_of, reask_missing, settle
from solon.evidence.pack import GRADE_SCORE, Candidate, contract_series, iso3_of, tag_of, truncate
from solon.evidence.screen_schema import (  # noqa: F401  (re-exported)
    ScreenReply,
    ScreenScore,
    capped_claims,
    coerced_count,
    screen_reply_model,
    stance_map,
)
from solon.llm import LLMError, StructuredError
from solon.llm.fence import is_injection_suspect
from solon.llm.judging import Judge, ask_utility
from solon.llm.panel import vendor_of

UNCLEAR_DESIGN = "unclear"
NO_QUOTE_NEEDED = frozenset({DEFAULT_DESIGN, UNCLEAR_DESIGN, "statistic"})
METADATA_DESIGNS = (
    ("meta-analysis", "meta_analysis"),
    ("systematic review", "systematic_review"),
    ("randomized controlled trial", "rct"),
)
"""Database publication types (lower case, substring) that type a paper by themselves, in order of
precedence. OpenAlex ``review`` is deliberately absent: it does not say systematic."""
DIRECTIONS = ("supports", "opposes")


# --- replies ------------------------------------------------------------------------------------


# --- results ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Scored:
    candidate: Candidate
    relevance: float
    sub_question_ids: tuple[str, ...]
    option_stances: Mapping[str, Stance]
    votes: tuple[StanceVote, ...] = ()
    """Per-model directions behind ``option_stances``; empty when the item was not cross-checked."""
    claim_findings: Mapping[str, ClaimFinding] = field(default_factory=dict)
    """Sparse finding per claim the paper measures (claim id -> finding)."""
    claim_status: Mapping[str, str] = field(default_factory=dict)
    """Per claim in ``claim_findings``: ``agreed`` (screener and checker), ``tiebreak`` or
    ``screener_only`` (not checked, check failed, or settled conservatively)."""
    shortlist_reasons: tuple[str, ...] = ()
    """Why the item joined the cross-vendor check shortlist (empty when it was not shortlisted)."""

    @property
    def option_ids(self) -> tuple[str, ...]:
        """The old tag list, derived: options with a direction (not ``none``), in option order."""
        return tuple(o for o, d in self.option_stances.items() if d != "none")


@dataclass(frozen=True)
class Graded:
    scored: Scored
    grade: Grade
    design: str
    sms: int | None
    effect: float | None
    ci: tuple[float, float] | None
    n: int | None
    jurisdiction: str | None
    funder_coi: str | None
    finding_summary: str
    design_quote: str | None = None
    design_source: DesignSource | None = None
    indirectness: Indirectness | None = None
    coi: bool | None = None
    evaluates: Mapping[str, Evaluates] = field(default_factory=dict)
    """the graders' most conservative reading per reform option (empty for a v3 reply)."""
    measures: Mapping[str, bool] = field(default_factory=dict)
    """per claim, whether every grader that judged it says the item measures its outcome."""
    fits: Mapping[str, Fit] = field(default_factory=dict)
    """``argument_studies``: per claim, how close what it measured is to the claim's outcome."""


def batches[T](seq: Sequence[T], size: int) -> Iterator[Sequence[T]]:
    for start in range(0, len(seq), max(size, 1)):
        yield seq[start : start + max(size, 1)]


def _refs_check(expected: set[str], got: Sequence[str]) -> str | None:
    if len(got) != len(set(got)) or set(got) != expected:
        missing, extra = sorted(expected - set(got)), sorted(set(got) - expected)
        return (
            f"give exactly one entry per ref (missing: {missing or 'none'}; "
            f"unknown: {extra or 'none'})"
        )
    return None


LAZY_RELEVANT = 0.7
LAZY_MIN = 3


def _screen_check(
    refs: set[str],
    valid_options: set[str],
    reply: ScreenReply,
    claim_ids: Sequence[str] = (),
) -> str | None:
    """Refs must be exact and every ``option_stances`` key an option id (garbled keys re-ask).

    With claims, a batch of 3+ scores at relevance 0.7 or more and no claim tag at all is a lazy
    empty reply (a model that skips the optional block) and is repaired."""
    problem = _refs_check(refs, [s.ref for s in reply.scores])
    if problem:
        return problem
    bad = sorted({k for s in reply.scores for k in stance_map(s)} - valid_options)
    if bad:
        return f"option_stances keys must be option ids {sorted(valid_options)}; unknown: {bad}"
    if claim_ids:
        relevant = sum(1 for s in reply.scores if s.relevance >= LAZY_RELEVANT)
        if relevant >= LAZY_MIN and not any(s.claims for s in reply.scores):
            return (
                f"{relevant} candidates are relevant but none has a claims entry: add "
                f"claims tags for the claims each paper measures, from {list(claim_ids)}"
            )
    return None


class ClaimLike(Protocol):
    @property
    def claim_id(self) -> str: ...
    @property
    def option_id(self) -> str: ...
    @property
    def role(self) -> str: ...
    @property
    def statement(self) -> str: ...


def claim_line(c: ClaimLike) -> str:
    return f"{c.option_id} {c.role}: {c.statement}"


def _lines(candidates: Sequence[Candidate]) -> str:
    return "\n".join(c.describe() for c in candidates)


# --- screening ----------------------------------------------------------------------------------


def screen_batches(
    ctx: StageContext,
    candidates: Sequence[Candidate],
    *,
    question: str,
    options: Sequence[Option],
    sub_questions: Sequence[SubQuestion],
    model: Judge,
    batch_size: int,
    fail_flag: str = "screen_failed",
    claims: Sequence[ClaimLike] = (),
) -> tuple[list[Scored], list[str]]:
    """Score every candidate with ``model``, ``batch_size`` at a time.

    A batch whose reply is unusable after the repair is skipped and named by ``fail_flag``
    (``stance_policy.screen_with_retry`` retries it as two halves). A claim finding written as an
    option stance ("supports", "opposes") is coerced before validation; flag
    ``<pass>_label_coerced:<n>`` (n labels in this call; ``<pass>`` is ``fail_flag`` without
    ``_failed``). each voter keeps at most 3 claim tags per paper, the first in reply order;
    flag ``<pass>_tags_capped:<n>`` (n tags cut in this call)."""
    valid_q = {q.sub_question_id for q in sub_questions}
    valid_o = {o.option_id for o in options}
    option_ids = [o.option_id for o in options]
    scored: list[Scored] = []
    flags: list[str] = []
    claim_ids = [c.claim_id for c in claims]
    reply_model = screen_reply_model(option_ids, claim_ids)
    claim_text = "\n".join(f"- {c.claim_id}: {claim_line(c)}" for c in claims) or "(none)"
    coerced = capped = 0
    for cand in candidates:  # F4: a planted instruction is flagged, the source stays in
        if is_injection_suspect(f"{cand.title}\n{cand.text}"):
            flags.append(f"injection_suspect:{cand.ref}")
    for batch in batches(candidates, batch_size):
        values = {
            "question": question,
            "options": "\n".join(option_line(o) for o in options),
            "sub_questions": "\n".join(f"- {q.sub_question_id}: {q.text}" for q in sub_questions),
            "claims": claim_text,
            "candidates": _lines(batch),
        }
        refs = {c.ref for c in batch}
        try:
            reply = ask_utility(
                ctx,
                "s1_screen",
                values,
                model.model_id,
                reply_model,
                flags=flags,
                check=lambda r, refs=refs: _screen_check(refs, valid_o, r, claim_ids),
            )
        except StructuredError:
            flags.append(f"{fail_flag}:{batch[0].ref}")
            continue
        coerced += coerced_count(reply)
        by_ref = {c.ref: c for c in batch}
        for s in reply.scores:
            findings, cut = capped_claims(s, claim_ids)
            capped += cut
            scored.append(
                Scored(
                    by_ref[s.ref],
                    s.relevance,
                    tuple(q for q in s.sub_question_ids if q in valid_q),
                    stances_of(s, option_ids),
                    claim_findings=findings,
                )
            )
    if coerced:
        flags.append(f"{label_coerced_flag(fail_flag)}:{coerced}")
    if capped:
        flags.append(f"{tags_capped_flag(fail_flag)}:{capped}")
    return scored, flags


def tags_capped_flag(fail_flag: str) -> str:
    """``screen_failed`` -> ``screen_tags_capped`` (claim tags cut past 3 per voter/paper)."""
    return f"{fail_flag.removesuffix('_failed')}_tags_capped"


def label_coerced_flag(fail_flag: str) -> str:
    """``screen_failed`` -> ``screen_label_coerced`` (the prefix of the coercion count flag)."""
    return f"{fail_flag.removesuffix('_failed')}_label_coerced"


_SRMA_TEXT = ("systematic review", "meta-analysis", "meta analysis", "umbrella review")
_DESIGN_TEXT = (
    ("randomi", 1),
    ("difference-in-differences", 2),
    ("regression discontinuity", 2),
    ("instrumental variable", 2),
    ("quasi-experiment", 2),
    ("natural experiment", 2),
    ("cohort", 3),
    ("longitudinal", 3),
    ("cross-sectional", 5),
    ("survey", 5),
)


def quality_key(c: Candidate) -> tuple[int, int, float, int, str]:
    """Order among equal relevance: SR/MA, design rank, (certainty is unknown before grading),
    citation percentile, recency, then the sha256 key as the last tie-break. Lower sorts first."""
    typed = metadata_design(c.pub_types)
    text = f"{c.title} {c.text}".lower()
    srma = typed in ("systematic_review", "meta_analysis") or any(t in text for t in _SRMA_TEXT)
    rank = 1 if typed == "rct" else next((r for term, r in _DESIGN_TEXT if term in text), 4)
    pct = c.citation_percentile if c.citation_percentile is not None else 0.0
    return (0 if srma else 1, rank, -pct, -(c.year or 0), c.key)


def eligible_of(scored: Sequence[Scored], min_relevance: float) -> list[Scored]:
    """The scored candidates at or above ``min_relevance``, best first.

    Ties in relevance go to the better evidence (``quality_key``), not to the sha256."""
    return sorted(
        (s for s in scored if s.relevance >= min_relevance),
        key=lambda s: (-s.relevance, quality_key(s.candidate)),
    )


def stances_of(score: ScreenScore, option_ids: Sequence[str]) -> dict[str, Stance]:
    """A direction per known option (``none`` when the model gave none), in option order."""
    given: dict[str, Stance] = stance_map(score)
    if not given:
        given = {o: cast("Stance", "supports") for o in score.option_ids}  # prompt v1 replies
    return {o: given.get(o, "none") for o in option_ids}


def claim_depth(quota: int, keep_top: int, n_claims: int) -> int:
    """Reserved items per claim: ``min(quota, max(1, keep_top // (2 x claims)))``; 0 if none."""
    if n_claims <= 0:
        return 0
    return min(max(quota, 1), max(1, keep_top // (2 * n_claims)))


def claim_slots(claim_ids: Sequence[str], keep_top: int) -> tuple[list[str], list[str]]:
    """The claims that get reserved slots, and the overflow (more claims than ``keep_top // 2``)."""
    room = max(keep_top // 2, 1)
    return list(claim_ids[:room]), list(claim_ids[room:])


def claim_bucket(ranked: Sequence[Scored], claim_id: str, min_relevance: float) -> list[Scored]:
    """Items tagged on ``claim_id`` at or above ``min_relevance``: relevance >= 0.7 first, then
    ``quality_key`` (SR/MA, design rank, citation percentile, recency), then relevance."""
    tagged = [s for s in ranked if claim_id in s.claim_findings and s.relevance >= min_relevance]
    return sorted(tagged, key=lambda s: (s.relevance < 0.7, quality_key(s.candidate), -s.relevance))


def claim_keep(
    ranked: Sequence[Scored],
    claim_ids: Sequence[str],
    keep_top: int,
    *,
    quota: int = 2,
    min_relevance: float = 0.5,
) -> tuple[Scored, ...]:
    """Keep ``keep_top`` of ``ranked`` (best first): reserved slots per claim, then by rank.

    Round ``r`` gives every claim (in claim order) whose kept count is at most ``r`` its best
    bucket item not yet kept; an item counts for every claim it is tagged on, so a shared item
    saves slots. The rest fills by rank. With more claims than ``keep_top // 2`` slots the depth
    is 1 and the later claims get none. With no claims it is rank-only.
    """
    kept: dict[str, Scored] = {}
    claims, _ = claim_slots(claim_ids, keep_top)
    depth = claim_depth(quota, keep_top, len(claim_ids)) if len(claims) == len(claim_ids) else 1
    buckets = {k: claim_bucket(ranked, k, min_relevance) for k in claims}
    for round_ in range(depth if claims else 0):
        for bucket in buckets.values():
            have = sum(1 for s in bucket if s.candidate.ref in kept)
            fresh = [s for s in bucket if s.candidate.ref not in kept]
            if have <= round_ and fresh and len(kept) < keep_top:
                kept[fresh[0].candidate.ref] = fresh[0]
    for s in ranked:
        if len(kept) >= keep_top:
            break
        kept.setdefault(s.candidate.ref, s)
    return tuple(sorted(kept.values(), key=lambda s: (-s.relevance, quality_key(s.candidate))))


# --- grading ------------------------------------------------------------------------------------


def _squash(text: str) -> str:
    return " ".join(text.lower().split())


def metadata_design(pub_types: Sequence[str]) -> str | None:
    """The design a database types a paper by (RCT, systematic review, meta-analysis), or None."""
    lowered = [t.lower() for t in pub_types]
    return next((d for needle, d in METADATA_DESIGNS if any(needle in t for t in lowered)), None)


def check_design(entry: GradeEntry, abstract: str, pub_types: Sequence[str] = ()) -> GradeEntry:
    """Settle the design of one graded source.

    A database publication type of RCT, systematic review or meta-analysis sets the design with
    ``design_source`` ``metadata`` and needs no quote. Otherwise the design stays only when its
    quote is in the abstract (``design_source`` ``abstract``) or else it is ``unclear``.
    Statistics, ``unknown`` and ``unclear`` need no quote and carry no source.
    """
    typed = metadata_design(pub_types) if entry.design != "statistic" else None
    if typed is not None:
        return entry.model_copy(
            update={"design": typed, "design_quote": None, "design_source": "metadata"}
        )
    if entry.design in NO_QUOTE_NEEDED:
        return entry
    quote = _squash((entry.design_quote or "").strip(" .\"'"))
    if quote and quote in _squash(abstract):
        return entry.model_copy(update={"design_source": "abstract"})
    return entry.model_copy(
        update={"design": UNCLEAR_DESIGN, "design_quote": None, "design_source": None}
    )


def worst_indirectness(values: Sequence[Indirectness | None]) -> Indirectness | None:
    """The worse of the graders' readings; a population and an intervention reading make both."""
    seen = {v for v in values if v is not None}
    if not seen:
        return None
    if "both" in seen or {"population", "intervention"} <= seen:
        return "both"
    return (
        "population"
        if "population" in seen
        else "intervention"
        if "intervention" in seen
        else "none"
    )


def any_coi(values: Sequence[bool | None]) -> bool | None:
    """True when any grader saw a stated conflict; None when none gave an answer."""
    given = [v for v in values if v is not None]
    return any(given) if given else None


def drop_grade(g: Grade) -> Grade:
    """One GRADE level lower (very low stays); an item with one grader is never trusted fully."""
    order = sorted(GRADE_SCORE, key=GRADE_SCORE.__getitem__)
    return order[max(order.index(g) - 1, 0)]


def merge_grades(entries: Sequence[GradeEntry]) -> GradeEntry:
    """Combine graders' entries for one source: the lower GRADE and the lower SMS win.

    Descriptive fields come from the first grader (graders are in a fixed order), except that
    the design comes from the first grader whose design survived the quote check.
    """
    first = next(
        (e for e in entries if e.design not in (UNCLEAR_DESIGN, DEFAULT_DESIGN)), entries[0]
    )
    sms = [e.sms for e in entries if e.sms is not None]
    return first.model_copy(
        update={
            "grade": min((e.grade for e in entries), key=GRADE_SCORE.__getitem__),
            "sms": min(sms) if sms else None,
            "indirectness": worst_indirectness([e.indirectness for e in entries]),
            "coi": any_coi([e.coi for e in entries]),
            "finding_summary": next((e.finding_summary for e in entries if e.finding_summary), ""),
            "effect": next((e.effect for e in entries if e.effect is not None), None),
            "ci": next((e.ci for e in entries if e.ci is not None), None),
        }
    )


def design_read(design: str, read: MergedFields) -> str:
    """``argument_studies``: a source without a design, because no literal quote for it was found,
    is a measurement when every reader says that it counted what a claim is about."""
    unnamed = design in (UNCLEAR_DESIGN, DEFAULT_DESIGN, "other")
    return "measurement" if unnamed and read.counted_by_all() else design


def said_by_readers(s: Scored, read: MergedFields) -> Scored:
    """``argument_studies``: what a study says about a claim comes from the readers who wrote down
    what it measured, not from the first screen."""
    found = read.findings()
    if not found:
        return s
    status = {k: "agreed" if one else "tiebreak" for k, (_, one) in found.items()}
    return replace(
        s,
        claim_findings={**s.claim_findings, **{k: f for k, (f, _) in found.items()}},
        claim_status={**s.claim_status, **status},
    )


def _other_vendors(graders: Sequence[Judge], judge: Judge) -> frozenset[str]:
    """, D43l: the vendors of the other graders, and the excluded ones (mistral): ``judge``'s
    fallback may not land there. The tie-breaker is not listed: with three models left it is the
    grader's only fallback (and may then vote twice)."""
    others = {vendor_of(j.model_id) for j in graders if j.model_id != judge.model_id}
    return frozenset(others | GRADE_EXCLUDED_VENDORS)


def grade(
    ctx: StageContext,
    scored: Sequence[Scored],
    *,
    question: str,
    graders: Sequence[Judge],
    batch_size: int,
    options: Sequence[Option] = (),
    claims: Sequence[ClaimCard] = (),
    status_quo: str | None = None,
    tiebreaker: Judge | None = None,
    studies: bool = False,
    claim_words: bool = False,
) -> tuple[tuple[Graded, ...], tuple[str, ...]]:
    """Grade every kept source with every grader; the lower GRADE wins.

    ``options`` are named in the prompt so a grader can judge indirectness against the policy.
    each source also gets ``evaluates`` per reform option (every option but ``status_quo``)
    and ``measures`` per claim it is tagged on; ``claims`` are listed once per call (only those
    the batch's sources are tagged on). Missing entries are re-asked once, never counted as a
    vote (D43c); splits across the key line go to ``tiebreaker`` (D43d, ``grade_votes``); flags
    ``grade_disagree:<field>:<n>`` count split entries. D43f: a refused or failed call (not a
    bad reply, which is retried in halves) is flagged ``grader_refused:<model>:<first ref>`` and
    the other graders' readings carry on, as single. ``studies``: the prompt texts of
    ``argument_studies``; ``claim_words``: those that compare with the argument's own words."""
    option_text = "\n".join(f"- {o.option_id}: {o.label}" for o in options) or "(none)"
    reform = tuple(o.option_id for o in options if o.option_id != status_quo)
    card_ids = tuple(c.claim_id for c in claims)
    tags = {s.candidate.ref: tuple(k for k in s.claim_findings if k in card_ids) for s in scored}
    entries: Entries = {s.candidate.ref: {} for s in scored}
    flags: list[str] = []
    made: list[tuple[Judge, FieldAsk]] = []

    def values(ask: FieldAsk) -> dict[str, str]:
        rows = [(c.describe(), tags_line(ask.tags.get(c.ref, ()))) for c in ask.cands]
        tagged = [k for c in ask.cands for k in ask.tags.get(c.ref, ())]
        return {
            "question": question,
            "options": option_text,
            "reform": ", ".join(ask.reform) or "(none)",
            "claims": claims_block(claims, tagged),
            "candidates": "\n".join(line for row in rows for line in row if line),
            **grade_texts(studies, claim_words),
        }

    unknown: Counter[str] = Counter()

    def send(judge: Judge, ask: FieldAsk) -> tuple[GradeEntry, ...] | str:
        """The checked entries, or ``failed`` (no usable reply) or ``refused`` (D43f)."""
        refs = {c.ref for c in ask.cands}
        extra = {"sample_idx": ask.sample_idx} if ask.sample_idx else {}
        try:
            reply = ask_utility(
                ctx, "s1_grade", values(ask), judge.model_id,
                grade_reply_model(studies, claim_words), flags=flags,
                exclude_vendors=_other_vendors(graders, judge),
                check=lambda r: _refs_check(refs, [g.ref for g in r.grades]), **extra,
            )  # fmt: skip
        except StructuredError:
            return "failed"
        except LLMError:
            flags.append(f"grader_refused:{judge.model_id}:{ask.cands[0].ref}")
            return "refused"
        by_ref = {c.ref: c for c in ask.cands}
        out: list[GradeEntry] = []
        for e in reply.grades:
            e, dropped = drop_unknown_ids(e, *ask.asked(by_ref[e.ref]))
            unknown[judge.model_id] += dropped
            if studies:
                e = e.model_copy(update={"evaluates": without_a_policy(e.design, e.evaluates)})
            out.append(check_design(e, by_ref[e.ref].text, by_ref[e.ref].pub_types))
        return tuple(out)

    def one(judge: Judge, cands: Sequence[Candidate]) -> bool:
        ask = FieldAsk(tuple(cands), reform, tags)
        got = send(judge, ask)
        if isinstance(got, str):
            return got == "refused"  # D43f: refused is final; failed is retried in halves
        for entry in got:
            entries[entry.ref][judge.model_id] = entry
        made.append((judge, ask))
        return True

    def follow_up(judge: Judge, ask: FieldAsk) -> tuple[GradeEntry, ...] | None:
        got = send(judge, ask)
        if got == "failed":
            flags.append(f"grade_followup_failed:{judge.model_id}:{ask.cands[0].ref}")
        return None if isinstance(got, str) else got

    for batch in batches(scored, batch_size):
        cands = [s.candidate for s in batch]
        for judge in graders:
            if one(judge, cands):
                continue
            if len(cands) < 2:
                flags.append(f"grader_failed:{judge.bloc.value}:{cands[0].ref}")
                continue
            flags.append(f"grader_retry:{judge.bloc.value}:{cands[0].ref}")
            half = (len(cands) + 1) // 2
            for part in (cands[:half], cands[half:]):
                if part and not one(judge, part):
                    flags.append(f"grader_failed:{judge.bloc.value}:{part[0].ref}")
    entries, missing = reask_missing(follow_up, made, entries)
    merged = {r: merged_of(by, reform, tags.get(r, ())) for r, by in entries.items() if by}
    cands_by = {s.candidate.ref: s.candidate for s in scored}
    merged, broke = settle(follow_up, tiebreaker, merged, cands_by, reform)
    graded = []
    single = split_ev = split_me = none_split = 0
    for s in scored:
        got = list(entries[s.candidate.ref].values())
        if not got:
            graded.append(
                Graded(s, Grade.VERY_LOW, DEFAULT_DESIGN, None, None, None, None, None, None, "")
            )
            continue
        m = merge_grades(got)
        if len(got) == 1 and len(graders) > 1:
            m = m.model_copy(update={"grade": drop_grade(m.grade)})
            single += 1
        v4 = merged[s.candidate.ref]
        split_ev += v4.disagree_evaluates
        split_me += v4.disagree_measures
        none_split += v4.none_split
        graded.append(
            Graded(
                said_by_readers(s, v4), m.grade, design_read(m.design, v4), m.sms, m.effect,
                m.ci, m.n, m.jurisdiction, m.funder_coi, m.finding_summary, m.design_quote,
                m.design_source, m.indirectness, m.coi,
                without_a_policy(m.design, v4.evaluates) if studies else v4.evaluates,
                v4.measures, v4.fits(),
            )
        )  # fmt: skip
    if single:
        flags.append(f"grade_single:{single}")
    flags += [
        f"grade_disagree:{f}:{n}" for f, n in (("evaluates", split_ev), ("measures", split_me)) if n
    ]
    if none_split:
        flags.append(f"grade_none_split:{none_split}")
    flags += [f"grade_unknown_id:{m}:{n}" for m, n in unknown.items() if n]
    return tuple(graded), tuple(dict.fromkeys([*flags, *missing, *broke]))


# --- weights and items --------------------------------------------------------------------------


def recency(
    year: int | None,
    ref_year: int,
    full_years: int = 5,
    floor_years: int = 20,
    floor: float = 0.5,
) -> float:
    """1 up to ``full_years`` old, falling linearly to ``floor`` at ``floor_years`` and beyond.

    A tie-breaker, not a filter: a classic study never drops below ``floor``. ``ref_year`` is the
    topic's intake year, never the clock, so replays hash identically. An unknown year gets the
    midpoint of the range.
    """
    if year is None:
        return round((1 + floor) / 2, 4)
    age = max(0, ref_year - year)
    span = max(floor_years - full_years, 1)
    return round(max(floor, 1 - (1 - floor) * max(0, age - full_years) / span), 4)


def citation_factor(percentile: float | None, base: float = 0.8, span: float = 0.4) -> float:
    """``base + span * percentile`` from the field-normalised percentile; 1.0 when unknown."""
    if percentile is None:
        return 1.0
    return round(base + span * min(max(percentile, 0.0), 1.0), 4)


def weight_of(
    grade_: Grade,
    relevance: float,
    recency_: float,
    quality: Mapping[str, float],
    citation: float = 1.0,
) -> float:
    return round(float(quality[grade_.value]) * relevance * recency_ * citation, 4)


def build_items(
    graded: Sequence[Graded],
    *,
    quality: Mapping[str, float],
    ref_year: int,
    chunk_chars: int,
    recency_full_years: int = 5,
    recency_floor_years: int = 20,
    recency_floor: float = 0.5,
    citation_base: float = 0.8,
    citation_span: float = 0.4,
) -> tuple[tuple[EvidenceItem, ...], tuple[ContractSeries, ...]]:
    """Weigh, order (weight desc, then key) and number the sources ``e01`` ... ``st01`` ..."""
    weighted = []
    for g in graded:
        c = g.scored.candidate
        rec = recency(c.year, ref_year, recency_full_years, recency_floor_years, recency_floor)
        cite = citation_factor(c.citation_percentile, citation_base, citation_span)
        weighted.append((weight_of(g.grade, g.scored.relevance, rec, quality, cite), rec, g))
    weighted.sort(key=lambda t: (-t[0], t[2].scored.candidate.key))
    items: list[EvidenceItem] = []
    stats: list[ContractSeries] = []
    for index, (weight, rec, g) in enumerate(weighted, start=1):
        c = g.scored.candidate
        evidence_id = f"e{index:02d}"
        chunk = truncate(c.text, chunk_chars)
        summary = g.finding_summary  # never abstract text ()
        jurisdiction = g.jurisdiction or (iso3_of(c.series) if c.series else None)
        items.append(
            EvidenceItem(
                evidence_id=evidence_id,
                kind=c.kind,
                title=truncate(c.title, 300),
                authors=c.authors,
                year=c.year,
                doi_url=c.doi_url,
                source_name=c.source_name,
                source_tag=tag_of(c),
                design=normalise_design(g.design),
                design_raw=design_raw_of(g.design, normalise_design(g.design)),
                design_quote=g.design_quote,
                design_source=g.design_source,
                grade=g.grade,
                sms=g.sms,
                effect=g.effect,
                ci=g.ci,
                n=g.n,
                jurisdiction=jurisdiction,
                funder_coi=g.funder_coi,
                indirectness=g.indirectness,
                coi=g.coi,
                evaluates=dict(g.evaluates),
                measures=dict(g.measures),
                fits=dict(g.fits),
                finding_summary=summary,
                chunk_text=chunk,
                venue=c.venue,
                pub_types=c.pub_types,
                cited_by_count=c.cited_by_count,
                citation_percentile=c.citation_percentile,
                abstract_chars=len(c.text) if c.kind is not EvidenceKind.STATISTIC else None,
                relevance=g.scored.relevance,
                recency=rec,
                weight=weight,
                sub_question_ids=g.scored.sub_question_ids,
                option_ids=g.scored.option_ids,
                option_stances=dict(g.scored.option_stances),
                claim_findings=dict(g.scored.claim_findings),
                claim_status=cast(
                    "dict[str, CheckStatus]",
                    {
                        k: v
                        for k, v in g.scored.claim_status.items()
                        if k in g.scored.claim_findings
                    },
                ),
                stance_votes=g.scored.votes,
                tracks=c.tracks,
                sha256=bytes_sha256(chunk.encode("utf-8")),
            )
        )
        if c.kind is EvidenceKind.STATISTIC and c.series is not None:
            series = contract_series(c.series, f"st{len(stats) + 1:02d}", evidence_id, c.stat_meta)
            if series is not None:
                stats.append(series)
    return tuple(items), tuple(stats)
