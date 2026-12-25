"""Candidates, the evidence pack text and the pure bookkeeping around it (no model calls).

The pack is what S2, S3 and S6 read verbatim, so it is deterministic: items sorted by weight
then key, ids assigned in that order, chunk text truncated to a budget derived from
``pack_tokens_target``, and nothing in it depends on the clock or on arrival order.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from solon.core.authors import author_label
from solon.core.contracts.s01_evidence import (
    Argument,
    Arguments,
    Case,
    Coverage,
    EvidenceGap,
    EvidenceItem,
    EvidenceKind,
    OptionClaim,
    OptionDrop,
)
from solon.core.contracts.s01_evidence import StatPoint as ContractPoint
from solon.core.contracts.s01_evidence import StatSeries as ContractSeries
from solon.core.contracts.topic import Grade
from solon.core.sides import ARGUMENTS_HEAD, GAPS_HEAD
from solon.evidence.argument_studies import CASE_NOTE, CASES_NOTE, NOTE, study_words, told_by_cases
from solon.evidence.base import Paper
from solon.evidence.claim_checks import Failed
from solon.evidence.outcomes import StatMeta
from solon.evidence.stats import StatSeries, year_of

CHARS_PER_TOKEN = 4
"""Rough size of a token for the budget; the pack is English prose and numbers."""
ITEM_OVERHEAD_CHARS = 120
"""Characters per item outside ``chunk_text``: id, tag, grade, design, SMS level and title."""
ABSTRACT_CHARS = 2500
"""Abstract characters a screening or grading model reads (the pack itself carries less)."""
GRADE_SCORE: Mapping[Grade, int] = {
    Grade.HIGH: 4,
    Grade.MODERATE: 3,
    Grade.LOW: 2,
    Grade.VERY_LOW: 1,
}
SOURCE_LABELS = {
    "openalex": "OpenAlex",
    "crossref": "Crossref",
    "semantic_scholar": "Semantic Scholar",
    "pubmed": "PubMed",
    "worldbank": "World Bank",
    "worldbank_docs": "World Bank",
    "owid": "OWID",
    "datacommons": "Data Commons",
    "oecd": "OECD",
    "eurostat": "Eurostat",
    "europepmc": "Europe PMC",
    "campbell": "Campbell Collaboration",
}
MAX_TAG = 24


@dataclass(frozen=True)
class Candidate:
    """A paper or a statistics series on its way to becoming an ``EvidenceItem``."""

    ref: str
    kind: EvidenceKind
    key: str
    title: str
    text: str
    year: int | None
    authors: tuple[str, ...]
    doi_url: str | None
    source_name: str
    series: StatSeries | None = None
    stat_meta: StatMeta | None = None
    venue: str | None = None
    pub_types: tuple[str, ...] = ()
    cited_by_count: int | None = None
    citation_percentile: float | None = None
    open_access: bool | None = None
    tracks: tuple[str, ...] = ()
    openalex_id: str | None = None
    """The OpenAlex work id (``W123``) of a paper OpenAlex found; a snowball seed without a DOI."""

    def meta(self) -> str:
        """Compact metadata for the model line: ``venue | cites p97 | PubMed: Randomized ...``."""
        parts = []
        if self.venue:
            parts.append(_clean(self.venue))
        if self.citation_percentile is not None:
            parts.append(f"cites p{round(self.citation_percentile * 100)}")
        elif self.cited_by_count is not None:
            parts.append(f"cites {self.cited_by_count}")
        if self.pub_types:
            kinds = ", ".join(_clean(t) for t in self.pub_types)
            parts.append(f"{self.source_name}: {kinds}")
        if self.open_access:
            parts.append("OA")
        return "".join(f" | {p}" for p in parts)

    def describe(self, limit: int = ABSTRACT_CHARS) -> str:
        """One line for a model: ``[ref | kind | year | venue | cites p97 | types] title: text``."""
        head = f"{self.ref} | {self.kind.value} | {self.year or 'n.d.'}{self.meta()}"
        return f"[{head}] {self.title}: " + truncate(self.text, limit)


def _clean(text: str) -> str:
    """Metadata goes inside ``[...]``: no brackets and no line breaks."""
    return " ".join(text.replace("[", "(").replace("]", ")").split())


def _inline(text: str) -> str:
    """Text a model wrote, on one line of the pack: it can neither start a new entry nor close the
    fence around the pack."""
    return _clean(text).replace("<", "(").replace(">", ")")


def _link(paper: Paper) -> str | None:
    if paper.doi_url:
        return paper.doi_url
    for raw in (paper.url, paper.oa_url):
        url = (raw or "").strip()
        if url.lower().startswith(("http://", "https://")):
            return url
    return None


def from_paper(paper: Paper) -> Candidate:
    return Candidate(
        ref="",
        kind=EvidenceKind.PAPER,
        key=paper.sha256(),
        title=paper.title,
        text=paper.abstract,
        year=paper.year,
        authors=paper.authors,
        doi_url=_link(paper),
        source_name=SOURCE_LABELS.get(paper.source, paper.source),
        venue=paper.venue,
        pub_types=paper.pub_types,
        cited_by_count=paper.cited_by_count,
        citation_percentile=paper.citation_percentile,
        open_access=paper.open_access,
        openalex_id=paper.source_id.rstrip("/").rsplit("/", 1)[-1]
        if paper.source == "openalex"
        else None,
    )


def describe_series(series: StatSeries, points: int = 10, meta: StatMeta | None = None) -> str:
    """The numbers of a series as one sentence, newest ``points`` points in time order.

    With ``meta`` the sentence opens with the outcome it measures and the source with its licence
    (figures plus attribution), so a clipped chunk keeps both.
    """
    shown = series.points[-points:]
    values = "; ".join(f"{p.period}: {p.value:g}" for p in shown)
    unit = f" ({series.unit})" if series.unit else ""
    where = series.geography or series.geography_code or "unknown place"
    head = ""
    if meta is not None:
        label = SOURCE_LABELS.get(series.source, series.source)
        licence = series.licence
        head = f"Outcome: {meta.label}. Source: {label}{f', {licence}' if licence else ''}. "
    return f"{head}{series.title}, {where}{unit}. {values}."


def from_series(series: StatSeries, meta: StatMeta | None = None) -> Candidate:
    latest = series.latest
    return Candidate(
        ref="",
        kind=EvidenceKind.STATISTIC,
        key=series.sha256(),
        title=series.title,
        text=describe_series(series, meta=meta),
        year=year_of(latest.period) if latest else None,
        authors=(),
        doi_url=series.url,
        source_name=SOURCE_LABELS.get(series.source, series.source),
        series=series,
        stat_meta=meta,
    )


def assign_refs(candidates: Sequence[Candidate], start: int = 1) -> tuple[Candidate, ...]:
    """Sort by key (arrival order never matters) and number them ``c001``, ``c002`` ..."""
    ordered = sorted(candidates, key=lambda c: c.key)
    return tuple(
        Candidate(**{**c.__dict__, "ref": f"c{i:03d}"}) for i, c in enumerate(ordered, start=start)
    )


def iso3_of(series: StatSeries) -> str | None:
    """The 3-letter country code of a series, or ``None`` when the place is not a country."""
    code = (series.geography_code or "").removeprefix("country/")
    return code if len(code) == 3 and code.isalpha() and code.isupper() else None


# --- text ---------------------------------------------------------------------------------------


def estimate_tokens(text: str) -> int:
    return math.ceil(len(text) / CHARS_PER_TOKEN)


def truncate(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: max(limit - 3, 1)].rsplit(" ", 1)[0].rstrip(".,;: ") + "..."


def chunk_limit(
    n_items: int,
    target_tokens: int,
    reserve_chars: int,
    *,
    cap: int = 1200,
    floor: int = 200,
) -> int:
    """Characters of ``chunk_text`` each item may carry so the pack fits ``target_tokens``."""
    budget = target_tokens * CHARS_PER_TOKEN - reserve_chars - n_items * ITEM_OVERHEAD_CHARS
    return max(floor, min(cap, budget // max(n_items, 1)))


def tag_of(c: Candidate) -> str:
    """The short on-screen tag, at most 24 characters: ``Smith et al. 2023`` or ``OECD 2022``."""
    when = f" {c.year}" if c.year else ""
    label = author_label(c.authors, c.year) if c.authors else f"{c.source_name}{when}"
    return label if len(label) <= MAX_TAG else label[: MAX_TAG - 1].rstrip() + "."


def contract_series(
    series: StatSeries, stat_id: str, evidence_id: str, meta: StatMeta | None = None
) -> ContractSeries | None:
    """The S1 contract form of a series; ``None`` when it has no country or no dated point."""
    country = iso3_of(series)
    points = tuple(
        ContractPoint(year=y, value=p.value) for p in series.points if (y := year_of(p.period))
    )
    if country is None or not points:
        return None
    return ContractSeries(
        stat_id=stat_id,
        source_name=SOURCE_LABELS.get(series.source, series.source),
        indicator=series.source_id,
        label=series.title,
        country=country,
        unit=series.unit or "",
        points=points,
        url=series.url,
        evidence_id=evidence_id,
        outcome_id=meta.outcome_id if meta else None,
        outcome=meta.outcome if meta else "",
        match=meta.match if meta else None,
        match_score=meta.score if meta else None,
        population=meta.population if meta else "",
        screen_match=meta.screen_match if meta and meta.screen_match != "unrelated" else None,
        confirm_match=meta.confirm_match if meta and meta.confirm_match != "unrelated" else None,
        confirm_score=meta.confirm_score if meta else None,
        confirm_model=meta.confirm_model if meta else "",
        geography=series.geography or "",
        licence=series.licence,
        citation=series.citation,
    )


# --- pack, coverage, grades, flags ----------------------------------------------------------------


def render_pack(
    question: str,
    options: Sequence[tuple[str, str]],
    items: Sequence[EvidenceItem],
    cases: Sequence[Case],
    option_grades: Mapping[str, Grade | None],
    claims: Sequence[OptionClaim] = (),
    gaps: Sequence[EvidenceGap] = (),
    dropped: Sequence[Failed] = (),
    arguments: Arguments | None = None,
    *,
    sure: bool = False,
    no_cases: str = "",
) -> str:
    """The pack text, byte-for-byte deterministic for the same items and cases.

    An evidence line shows the direction per option: ``cap:+`` supports, ``cap:-`` opposes,
    ``cap:~`` mixed; an option the item does not bear on is left out. With ``claims`` the pack
    adds a CLAIMS section (certainty per claim), an EVIDENCE GAPS section and ``k01:+`` marks on
    evidence lines. It never prints more abstract text than the evidence chunks. With ``arguments``
    the CLAIMS section is ``_argument_lines``, the gaps are those of the claims shown there, and
    everything that names a side stands after the studies and the cases. ``sure``: the words of
    ``argument_studies`` (how sure the studies are, and how many measured it); ``no_cases``: what
    stands in the place of the cases when there is none (else ``CASES_NOTE`` stands above them).
    """
    shown = [oid for oid, _ in options]
    head = [
        "EVIDENCE PACK",
        f"Question: {question}",
        "Options: " + "; ".join(f"{oid} = {label}" for oid, label in options),
    ]
    what = "of each option's main benefit" if claims else "by option"
    each = "; ".join(f"{oid} {_grade_text(option_grades[oid])}" for oid in shown)
    grades = f"Certainty {what} (GRADE): {each}"
    shown_claims = [c for c in claims if c.option_id in shown]
    told = told_by_cases(claims, items, cases) if sure else {}
    counted = {c.claim_id: c.evidence_ids for c in claims} if sure else None
    lost = [d for d in dropped if d.option_id in shown]
    missing = _gap_lines(claims, gaps, lost, arguments, told)
    if arguments is not None:  # the part that turns comes last (``core.sides``)
        lines = [
            *head,
            *("", "EVIDENCE", EVIDENCE_NOTE, *_study_lines(items, sorted(shown), counted)),
            *_case_lines(cases, no_cases, noted=sure),
            *("", grades),
            *("", *_argument_lines(arguments, shown_claims, shown, items if sure else None)),
            *missing,
        ]
    else:
        lines = [
            *(*head, grades),
            *(("", "CLAIMS", *(_claim_line(c) for c in shown_claims)) if shown_claims else ()),
            *missing,
            *("", "EVIDENCE", *_study_lines(items, shown)),
            *_case_lines(cases, noted=sure),
        ]
    return "\n".join(lines) + "\n"


def _gap_lines(
    claims: Sequence[OptionClaim],
    gaps: Sequence[EvidenceGap],
    dropped: Sequence[Failed],
    arguments: Arguments | None,
    told: Mapping[str, Sequence[str]],
) -> list[str]:
    side = _sides(arguments)
    if arguments is not None:
        gaps = [g for g in gaps if g.claim_id in side]
    if not gaps and not dropped:
        return []
    by_id = {c.claim_id: c for c in claims}
    lines = ["", GAPS_HEAD]
    lines += [
        f"- {g.claim_id} {side.get(g.claim_id) or _side_of(by_id[g.claim_id])}: {_inline(g.text)}"
        + (CASE_NOTE.format(cases=" and ".join(told[g.claim_id])) if g.claim_id in told else "")
        for g in gaps
    ]
    return lines + [_dropped_line(d) for d in dropped]


def _study_lines(
    items: Sequence[EvidenceItem],
    option_ids: Sequence[str],
    counted: Mapping[str, Sequence[str]] | None = None,
) -> list[str]:
    return [
        f"[{i.evidence_id} | {i.source_tag}"
        f"{_directions(i, option_ids)}{_claim_marks(i, counted)} | "
        f"{i.grade.value} | "
        f"{i.design}{f' SMS{i.sms}' if i.sms is not None else ''}] "
        f"{i.title}: {i.chunk_text}"
        for i in items
    ]


def _case_lines(cases: Sequence[Case], none: str = "", *, noted: bool = False) -> list[str]:
    if not cases:
        return ["", "COUNTRY CASES", none] if none else []
    return ["", "COUNTRY CASES", *([CASES_NOTE] if noted else [])] + [
        f"[{c.case_id} | {c.country} | {c.period} | {c.outcome.value}] "
        f"{c.policy}{f' (enacted {c.enacted_year})' if c.enacted_year else ''}. "
        f"{c.outcome_summary} ({', '.join(c.evidence_ids)})"
        for c in cases
    ]


STANCE_MARK = {"supports": "+", "opposes": "-", "mixed": "~"}
FINDING_MARK = {"confirms": "+", "contradicts": "-", "mixed": "~"}


DROPPED_REASON = {
    "takeup_outcome": "planner proposed a take-up outcome, which is not an effect on people",
    "comparative": (
        "planner proposed a comparative claim; comparisons are answered by distinguishing claims"
    ),
}


def _dropped_line(d: Failed) -> str:
    """a claim the plan lost is a stated gap under its option, never a block (, )."""
    what = f" ({d.name})" if d.name else ""
    return f"- {d.option_id} dropped claim{what}: {DROPPED_REASON.get(d.code, d.code)}"


def _claim_marks(item: EvidenceItem, counted: Mapping[str, Sequence[str]] | None = None) -> str:
    """The findings on the claims. With ``counted`` (claim id -> its ``evidence_ids``) only where
    the study counts, so that these marks add up to the numbers on the argument's own line."""
    marks = [
        f"{k}:{FINDING_MARK[f]}"
        for k, f in sorted(item.claim_findings.items())
        if counted is None or item.evidence_id in counted.get(k, ())
    ]
    return f" | {' '.join(marks)}" if marks else ""


EVIDENCE_NOTE = (
    "The studies stand in the order of their ids. The options named in a line stand in the "
    "alphabetical order of their ids, which says nothing about them. What k01 and the like mean "
    "stands after the studies."
)
ARGUMENTS_NOTE = (
    "What supporters of each option say, strongest first. A line with k is about what happens: "
    '"confirms" means that the studies confirm the sentence, "contradicts" that they find the '
    'opposite, and "none" that no study was found that tests it. A line with v is about what is '
    "right: no study can settle it, so none was searched, and that says nothing for or against it."
)
NO_GRADE = "has no grade (its arguments are about what is right, which no study can settle)"


def _grade_text(grade: Grade | None) -> str:
    return NO_GRADE if grade is None else grade.value


def _sides(arguments: Arguments | None) -> dict[str, str]:
    """Argument id -> ``for <option>``."""
    kept: Sequence[Argument] = arguments.kept() if arguments is not None else ()
    return {a.argument_id: f"for {a.option_id}" for a in kept if a.argument_id is not None}


def _argument_lines(
    arguments: Arguments,
    claims: Sequence[OptionClaim],
    shown: Sequence[str],
    items: Sequence[EvidenceItem] | None = None,
) -> list[str]:
    """Every kept argument once, under the option whose supporters make it. With two options what
    speaks for one speaks against the other, so nothing is said twice."""
    by_id = {c.claim_id: c for c in claims}
    side = _sides(arguments)
    lines = [ARGUMENTS_HEAD, ARGUMENTS_NOTE if items is None else NOTE]
    for option_id in shown:
        for a in arguments.kept(option_id):
            claim = by_id.get(a.argument_id or "")
            lines.append(
                f"[{a.argument_id} | for {option_id} | what is right] {_inline(a.text)}"
                if claim is None
                else _claim_line(claim, side[claim.claim_id])
                if items is None
                else f"[{claim.claim_id} | {side[claim.claim_id]} | {claim.outcome_id} | "
                f"{study_words(claim, items)}] {_inline(claim.statement)}"
            )
    return lines


def _side_of(c: OptionClaim) -> str:
    return f"{c.option_id} {c.role}"


def _claim_line(c: OptionClaim, side: str | None = None) -> str:
    cert = c.certainty.value if c.certainty else "none"
    down = ",".join(c.downgrades) or "-"
    up = " | up: replication" if c.upgraded else ""
    return (
        f"[{c.claim_id} | {side or _side_of(c)} | {c.outcome_id} | {cert} | "
        f"{c.direction or '-'} | {len(c.evidence_ids)} studies | "
        f"key {' '.join(c.key_ids) or '-'} | down: {down}{up}] {_inline(c.statement)}"
    )


def stance_of(item: EvidenceItem, option_id: str) -> str:
    """The item's direction for an option. Items from before directions count their tag as
    ``supports``."""
    if item.option_stances:
        return item.option_stances.get(option_id, "none")
    return "supports" if option_id in item.option_ids else "none"


def _directions(item: EvidenceItem, option_ids: Sequence[str]) -> str:
    marks = [
        f"{o}:{STANCE_MARK[d]}" for o in option_ids if (d := stance_of(item, o)) in STANCE_MARK
    ]
    return f" | {' '.join(marks)}" if marks else ""


def _grade_of(mean: float) -> Grade:
    """Nearest GRADE for a mean score of 4 (high) down to 1 (very_low)."""
    if mean >= 3.5:
        return Grade.HIGH
    if mean >= 2.5:
        return Grade.MODERATE
    return Grade.LOW if mean >= 1.5 else Grade.VERY_LOW


def option_grades(items: Sequence[EvidenceItem], option_ids: Sequence[str]) -> dict[str, Grade]:
    """q_o input: how well documented an option's case is (decision ).

    The weight-weighted mean GRADE score of the items that support the option or are mixed on it,
    rounded. Opposing evidence does not lower it (it lowers the panel's scores instead). An option
    with no supporting item is ``very_low``. Scores are 4 (high) to 1 (very_low)."""
    result: dict[str, Grade] = {}
    for oid in option_ids:
        tagged = [i for i in items if stance_of(i, oid) in ("supports", "mixed")]
        total = sum(i.weight for i in tagged)
        if not tagged or total <= 0:
            result[oid] = Grade.VERY_LOW
            continue
        mean = sum(GRADE_SCORE[i.grade] * i.weight for i in tagged) / total
        result[oid] = _grade_of(mean)
    return result


def coverage_of(
    items: Sequence[EvidenceItem],
    n_stats: int,
    n_cases: int,
    option_ids: Sequence[str],
    sub_question_ids: Sequence[str],
    claim_ids: Sequence[str] = (),
) -> Coverage:
    return Coverage(
        papers=sum(i.kind is not EvidenceKind.STATISTIC for i in items),
        stats=n_stats,
        cases=n_cases,
        per_option={o: sum(o in i.option_ids for i in items) for o in option_ids},
        per_sub_question={q: sum(q in i.sub_question_ids for i in items) for q in sub_question_ids},
        per_claim={k: sum(k in i.claim_findings for i in items) for k in claim_ids},
    )


def evidence_flags(
    n_items: int,
    per_option: Mapping[str, int],
    *,
    thin_min_items: int,
    thin_min_per_option: int,
    cases_thin: bool,
    one_sided: Sequence[str] = (),
) -> tuple[str, ...]:
    """``no_evidence_found:<opt>`` per option without a directional item, ``evidence_thin``,
    ``cases_thin`` and ``evidence_one_sided`` (with ``evidence_one_sided:<opt>`` per option).

    ``per_option`` counts directional items only. One-sidedness is a flag, never a gate.
    """
    flags = [f"no_evidence_found:{o}" for o, n in per_option.items() if n == 0]
    if n_items < thin_min_items or any(n < thin_min_per_option for n in per_option.values()):
        flags.append("evidence_thin")
    if cases_thin:
        flags.append("cases_thin")
    if one_sided:
        flags += ["evidence_one_sided", *(f"evidence_one_sided:{o}" for o in one_sided)]
    return tuple(flags)


def one_sided_options(
    items: Sequence[EvidenceItem], option_ids: Sequence[str], min_supporting: int = 3
) -> tuple[str, ...]:
    """Options with ``min_supporting`` or more supporting items and no opposing or mixed one."""
    out = []
    for oid in option_ids:
        stances = [stance_of(i, oid) for i in items]
        if stances.count("supports") >= min_supporting and not {"opposes", "mixed"} & set(stances):
            out.append(oid)
    return tuple(out)


def thin_extras(
    per_option: Mapping[str, int],
    *,
    core_options: Sequence[str],
    thin_min_per_option: int,
) -> tuple[OptionDrop, ...]:
    """The extra options whose evidence is too thin to debate, in ``per_option`` order.

    An option outside ``core_options`` with fewer than ``thin_min_per_option`` tagged items is
    dropped. Core options are never dropped; their thin evidence sets ``evidence_thin`` instead.
    """
    return tuple(
        OptionDrop(
            option_id=option_id,
            reason=(
                f"{n} evidence item(s) tagged to this option, "
                f"below the minimum of {thin_min_per_option}"
            ),
        )
        for option_id, n in per_option.items()
        if option_id not in core_options and n < thin_min_per_option
    )


def settings_get(cfg: Mapping[str, Any], key: str, default: Any) -> Any:
    """A tuning knob that may be missing from ``[s1_evidence]``; the default is documented."""
    return cfg.get(key, default)
