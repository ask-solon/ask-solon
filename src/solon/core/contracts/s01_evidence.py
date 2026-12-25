"""S1 evidence: the graded pack every later stage reads (and the panel sees verbatim)."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import Field, StringConstraints, model_validator

from solon.core.contracts.common import Envelope, Frozen
from solon.core.contracts.topic import Criterion, Grade, Iso3, OptionId, Sha256Hex, SubQuestionId
from solon.core.hashing import bytes_sha256

STAGE_KEY = "s01_evidence"

EvidenceId = Annotated[str, StringConstraints(pattern=r"^e[0-9]{2,3}$")]
CaseId = Annotated[str, StringConstraints(pattern=r"^case[0-9]{2}$")]
StatId = Annotated[str, StringConstraints(pattern=r"^st[0-9]{2}$")]


class EvidenceKind(StrEnum):
    PAPER = "paper"
    STATISTIC = "statistic"
    REPORT = "report"


class CaseOutcome(StrEnum):
    WORKED = "worked"
    FAILED = "failed"
    MIXED = "mixed"
    UNCLEAR = "unclear"  # the verdict contradicts the case's own keyed items


Stance = Literal["supports", "opposes", "mixed", "none"]
"""How one item bears on one option: its finding favours it, counts against it, both, or neither."""
StanceModel = Annotated[str, StringConstraints(min_length=1, max_length=120)]
ClaimKey = Annotated[str, StringConstraints(pattern=r"^k[0-9]{2}$")]
ClaimFinding = Literal["confirms", "contradicts", "mixed"]
ClaimVote = Literal["confirms", "contradicts", "mixed", "none"]
Indirectness = Literal["none", "population", "intervention", "both"]
"""How far a study is from the question: another population, another exposure, or both."""
CheckStatus = Literal["agreed", "tiebreak", "screener_only"]
Fit = Literal["same", "close", "no"]
"""How one claim tag was settled: screener and checker agreed, the tie-break decided, or only the
screener tagged it (not shortlisted, check failed, or settled conservatively). Only ``agreed`` and
``tiebreak`` tags may be key items of a claim's body ()."""
DesignSource = Literal["abstract", "metadata"]
"""Where the study design came from: a quote found in the abstract, or the database's own type."""
Evaluates = Literal["direct", "variant", "exposure", "behaviour", "none"]
"""what an item studies, for one reform option: the option's own policy (enacted anywhere), a
variant of its lever (pilot, trial, voluntary adoption, policy model, another parameter), an
exposure -> outcome association, individual behaviour change, or none of these."""


class StanceVote(Frozen):
    """One model's direction per option for one item (screener, checker or tie-break)."""

    model: StanceModel
    stances: dict[OptionId, Stance]
    claim_findings: dict[ClaimKey, ClaimVote] = Field(
        default_factory=dict, description="This model's finding per claim; a missing claim is none."
    )


class EvidenceItem(Frozen):
    """One citable chunk. ``sha256`` is the hash of ``chunk_text`` as UTF-8 bytes."""

    evidence_id: EvidenceId
    kind: EvidenceKind
    title: str
    authors: tuple[str, ...] = ()
    year: int | None = Field(default=None, ge=1900, le=2100)
    doi_url: str | None = None
    source_name: str
    source_tag: str = Field(max_length=24, description="Short on-screen tag, at most 24 chars.")
    design: str = Field(description="Study design: rct, quasi_experimental, cohort, modelling.")
    design_raw: str | None = Field(
        default=None, description="The grader's own design words when they were normalised."
    )
    grade: Grade
    design_quote: str | None = Field(
        default=None, description="Sentence of the abstract that states the design, verbatim."
    )
    sms: int | None = Field(default=None, ge=1, le=5, description="Maryland Scale, 1-5.")
    effect: float | None = None
    ci: tuple[float, float] | None = None
    n: int | None = Field(default=None, ge=0)
    jurisdiction: str | None = None
    funder_coi: str | None = None
    indirectness: Indirectness | None = Field(
        default=None, description="Graders' reading, the worse of the two; empty before phase 4."
    )
    coi: bool | None = Field(
        default=None, description="Stated industry or advocacy funding or conflict of interest."
    )
    finding_summary: str
    chunk_text: str
    venue: str | None = None
    pub_types: tuple[str, ...] = ()
    cited_by_count: int | None = Field(default=None, ge=0)
    citation_percentile: float | None = Field(
        default=None, ge=0, le=1, description="Field-normalised citation percentile, 0-1."
    )
    abstract_chars: int | None = Field(
        default=None, ge=0, description="Length of the full abstract the graders read."
    )
    relevance: float = Field(ge=0, le=1)
    recency: float = Field(ge=0, le=1)
    weight: float = Field(ge=0, description="GRADE weight x relevance x recency x citation factor.")
    sub_question_ids: tuple[SubQuestionId, ...] = ()
    option_ids: tuple[OptionId, ...] = Field(
        default=(), description="Options the item bears on: those whose stance is not 'none'."
    )
    option_stances: dict[OptionId, Stance] = Field(
        default_factory=dict,
        description="Direction of the item's finding per option; empty on runs before phase 2.",
    )
    claim_findings: dict[ClaimKey, ClaimFinding] = Field(
        default_factory=dict,
        description="Finding of the item per claim it measures (sparse); empty before phase 4.",
    )
    claim_status: dict[ClaimKey, CheckStatus] = Field(
        default_factory=dict,
        description=(
            "check_status per claim tag in claim_findings (sparse); a tag missing here is "
            "screener_only. Empty on runs before phase 5."
        ),
    )
    design_source: DesignSource | None = Field(
        default=None, description="'metadata' when the database typed the paper (RCT, SR, MA)."
    )
    evaluates: dict[OptionId, Evaluates] = Field(
        default_factory=dict,
        description=(
            "D43: what the item studies per reform option, the graders' most conservative "
            "reading. Empty before s1_grade v4 (the lexical D36 reading applies then)."
        ),
    )
    measures: dict[ClaimKey, bool] = Field(
        default_factory=dict,
        description=(
            "D43: whether the item measures each tagged claim's outcome (false when the graders "
            "disagree). Empty before s1_grade v4 (the lexical D14 check applies then)."
        ),
    )
    fits: dict[ClaimKey, Fit] = Field(
        default_factory=dict,
        exclude_if=lambda v: not v,
        description="With argument_studies: whether what the item measured is the outcome of the "
        "claim (same), that outcome for others or elsewhere (close), or another one (no).",
    )
    tracks: tuple[str, ...] = Field(
        default=(), description="Search tracks that found it: 'direct' and/or 'synthesis'."
    )
    stance_votes: tuple[StanceVote, ...] = Field(
        default=(),
        description=(
            "Per-model directions behind option_stances: the screener, the cross-vendor check "
            "and, on a disagreement, the tie-break. Empty when the item was not cross-checked."
        ),
    )
    sha256: Sha256Hex

    @model_validator(mode="after")
    def _chunk_hash(self) -> Self:
        if self.sha256 != bytes_sha256(self.chunk_text.encode("utf-8")):
            raise ValueError(f"{self.evidence_id}: sha256 is not the hash of chunk_text")
        return self


StatMatch = Literal["exact", "proxy"]
OutcomeId = Annotated[str, StringConstraints(pattern=r"^o[0-9]{2}$")]
OutcomeDirection = Literal["increase", "decrease", "either"]


class StatOutcome(Frozen):
    """A measurable outcome the options aim to change, and whether a statistic was found for it."""

    outcome_id: OutcomeId
    sub_question_id: SubQuestionId | None = Field(
        default=None, description="Null for an outcome outside the sub-questions (a harm)."
    )
    name: str
    unit_hint: str = ""
    direction: OutcomeDirection = "either"
    option_ids: tuple[OptionId, ...] = ()
    search_terms: tuple[str, ...] = ()
    stats_gap: bool = Field(
        default=False, description="True when no candidate series qualified for this outcome."
    )


class OptionClaim(Frozen):
    """One benefit or harm claim about an option, to be covered by evidence."""

    claim_id: ClaimKey
    option_id: OptionId
    role: Literal["benefit", "harm"]
    outcome_id: OutcomeId
    statement: Annotated[str, StringConstraints(max_length=160)]
    criterion: Criterion | None = None
    certainty: Grade | None = Field(
        default=None, description="GRADE certainty of the claim's body; None when it has no body."
    )
    direction: Literal["confirms", "contradicts", "mixed"] | None = None
    evidence_ids: tuple[EvidenceId, ...] = Field(
        default=(), description="The body: items that measure an effect, by weight."
    )
    key_ids: tuple[EvidenceId, ...] = Field(default=(), max_length=3)
    pool: dict[str, int] = Field(
        default_factory=dict,
        description="Finding -> count over every eligible screened item, kept or not.",
    )
    downgrades: tuple[
        Literal["risk_of_bias", "inconsistency", "indirectness", "imprecision"], ...
    ] = ()
    upgraded: bool = False
    mirror_of: ClaimKey | None = Field(
        default=None,
        description=(
            "Status quo claims only: the reform claim on the same outcome whose body this claim "
            "shares (same certainty, opposite effect; D12). None when it has its own body."
        ),
    )


class NamedArgument(Frozen):
    """One argument as an AI wrote it."""

    option_id: OptionId
    kind: Literal["fact", "value"] = Field(
        description="fact: a study could speak to it. value: a matter of principle."
    )
    text: Annotated[str, StringConstraints(min_length=1, max_length=160)]


class ArgumentList(Frozen):
    """What one AI named without seeing the other list; strongest first for each option."""

    model_id: str
    arguments: tuple[NamedArgument, ...] = Field(min_length=1)


class Argument(NamedArgument):
    """One argument after matching, in the words of the AI that placed it higher."""

    argument_id: Annotated[str, StringConstraints(pattern=r"^[kv]\d{2}$")] | None = Field(
        default=None,
        description="k01: also the claim that was searched. v01: a value argument. None: left out.",
    )
    places: dict[str, int] = Field(
        description="Model id -> place in its list for this option (1 is the strongest)."
    )
    reason: Literal["named_by_both", "placed_first", "next_in_rank", "principle"] | None = Field(
        default=None,
        description="Why it was kept. principle: an AI had a value argument in its first two, and "
        "without this one the option would have none.",
    )


class MatchedEntry(Frozen):
    """What the third company's AI says of one entry. It did not see the kind its writer gave."""

    entry: Annotated[str, StringConstraints(pattern=r"^[ab]\d+$")] = Field(
        description="a1 is the first entry of the first list, b1 of the second."
    )
    kind: Literal["fact", "value"]


class Arguments(Frozen):
    """The arguments each side really makes: named by two AIs of two companies, matched by a third,
    ranked and kept by code, the same number for every option (since 2026-12-24). An argument is a
    value only when its writer and the matcher both say so; else it is a fact and is searched."""

    lists: tuple[ArgumentList, ArgumentList]
    matcher_model_id: str
    groups: tuple[tuple[MatchedEntry, ...], ...] = Field(
        default=(),
        description="Which entries the matcher called the same argument. Code splits a group with "
        "a fact and a value.",
    )
    ranked: tuple[Argument, ...] = Field(description="By option, strongest first.")

    def kept(self, option_id: str | None = None) -> tuple[Argument, ...]:
        return tuple(
            a for a in self.ranked if a.argument_id is not None and option_id in (None, a.option_id)
        )

    def has_fact(self, option_id: str) -> bool:
        """Whether a study could speak to one of the option's kept arguments."""
        return any(a.kind == "fact" for a in self.kept(option_id))

    @model_validator(mode="after")
    def _same_number_each(self) -> Self:
        ids = [a.argument_id for a in self.kept()]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate argument_id")
        numbers = {len(self.kept(o)) for o in {a.option_id for a in self.ranked}}
        if len(numbers) != 1:
            raise ValueError("every option keeps the same number of arguments")
        return self


class EvidenceGap(Frozen):
    """A claim the pack cannot back (deterministic text). Never sets ``evidence_thin``."""

    claim_id: ClaimKey
    kind: Literal["no_study", "indirect_only", "single_study"]
    text: Annotated[str, StringConstraints(max_length=200)]


class StatPoint(Frozen):
    year: int
    value: float


class StatSeries(Frozen):
    """A statistic from World Bank, OWID, Data Commons or OECD."""

    stat_id: StatId
    source_name: str
    indicator: str
    label: str
    country: Iso3
    unit: str = ""
    points: tuple[StatPoint, ...]
    url: str | None = None
    evidence_id: EvidenceId | None = None
    outcome_id: OutcomeId | None = Field(
        default=None, description="The outcome this series measures; empty on runs before S1-3."
    )
    outcome: str = Field(default="", description="Name of that outcome.")
    match: StatMatch | None = Field(
        default=None, description="'exact' when the series is the outcome, 'proxy' when near it."
    )
    match_score: float | None = Field(default=None, ge=0, le=1)
    population: str = Field(
        default="", description="Who and where the series measures (the stats screen's reading)."
    )
    screen_match: StatMatch | None = Field(
        default=None, description="The screening model's own grade, before the confirmation."
    )
    confirm_match: StatMatch | None = Field(
        default=None, description="The grade a model of another vendor gave; the lower one is kept."
    )
    confirm_score: float | None = Field(default=None, ge=0, le=1)
    confirm_model: str = Field(default="", description="Model id that confirmed the match.")
    geography: str = Field(default="", description="Display name of the place.")
    licence: str = Field(default="", description="Licence or terms of the source; attribute it.")
    citation: str = Field(
        default="", description="How to credit the series: publisher, title, link."
    )


class Case(Frozen):
    """A country case for S6's case beats.

    ``outcome`` is what happened; ``supports`` is the S0 option the case argues for, or ``None``
    when it supports neither. A worked case of an option supports that option. A failed case of
    option B supports option A only when the evidence shows A was the alternative that was tried;
    otherwise it supports nothing. ``supports_reason`` is the one-line reason for the tag, kept as
    an audit trail. S6 gives each case to the side whose option it supports.
    """

    case_id: CaseId
    country: Iso3
    un_region: str
    period: str
    policy: str
    enacted_year: int | None = Field(
        default=None, ge=1800, le=2100, description="Year the policy was enacted, when stated."
    )
    outcome: CaseOutcome
    outcome_summary: str
    evidence_ids: tuple[EvidenceId, ...] = Field(min_length=1)
    supports: OptionId | None = Field(
        default=None, description="The S0 option id this case supports; null if neither."
    )
    supports_reason: str = Field(
        default="", description="One line on why the case supports that option (or none)."
    )
    status: str | None = Field(
        default=None,
        description="Legal status the model gave (in_force, enjoined, repealed); null in old data.",
    )
    instrument: str | None = Field(
        default=None, description="law, regulation, court_order, ...; null in old data."
    )
    key_parameter: str | None = Field(
        default=None,
        description="The measure's defining parameter (an age, flat or tiered, the cap type).",
    )
    in_force_from: int | None = Field(default=None, ge=1800, le=2100)
    in_force_until: int | None = Field(default=None, ge=1800, le=2100)


class Coverage(Frozen):
    papers: int = Field(ge=0)
    stats: int = Field(ge=0)
    cases: int = Field(ge=0)
    per_option: dict[OptionId, int] = Field(default_factory=dict)
    per_sub_question: dict[SubQuestionId, int] = Field(default_factory=dict)
    per_claim: dict[ClaimKey, int] = Field(default_factory=dict)


class OptionDrop(Frozen):
    """An extra option that S1 took out of the debate because its evidence was too thin."""

    option_id: OptionId
    reason: str


class SourceError(Frozen):
    source: str
    error: str
    query: str | None = None


class S1Evidence(Envelope):
    """``stages/s01_evidence/output.json``.

    Flags: ``evidence_thin``, ``no_evidence_found:<opt>``, ``cases_thin``, and
    ``evidence_one_sided:<opt>`` (an option with 3+ supporting and no opposing or mixed items;
    a flag only, never a gate). A source error is
    logged in ``source_errors`` and the run continues; zero items means status ``failed``.
    ``pack_sha256`` is the hash of ``pack_text`` and is what S2/S3/S6 assert equal.

    ``options_kept`` are the options that are debated; ``options_dropped`` are extra options (not
    one of S0's ``core_options``) whose evidence was below ``thin_min_per_option``. The flags, the
    pack, ``option_grades`` and the cases cover the kept options only. ``debate_view`` applies the
    drop to S0 for the later stages.
    """

    stage: str = STAGE_KEY
    items: tuple[EvidenceItem, ...] = ()
    stats: tuple[StatSeries, ...] = ()
    outcomes: tuple[StatOutcome, ...] = Field(
        default=(), description="Outcomes the statistics search looked for; empty before S1-3."
    )
    claims: tuple[OptionClaim, ...] = Field(
        default=(), description="One benefit and one harm claim per option; empty before phase 4."
    )
    arguments: Arguments | None = Field(
        default=None,
        exclude_if=lambda v: v is None,
        description="Where the claims come from; None in runs recorded before 2026-12-24.",
    )
    evidence_gaps: tuple[EvidenceGap, ...] = Field(
        default=(), description="Claims with no body, only indirect evidence or one study."
    )
    cases: tuple[Case, ...] = ()
    option_grades: dict[OptionId, Grade | None] = Field(
        default_factory=dict,
        description="Overall GRADE per option; selects q_o in S5. Null: every argument kept for "
        "the option is about what is right, so there is nothing to grade.",
    )
    pack_text: str = ""
    pack_sha256: Sha256Hex
    coverage: Coverage
    options_kept: tuple[OptionId, ...] = ()
    options_dropped: tuple[OptionDrop, ...] = ()
    source_errors: tuple[SourceError, ...] = ()
    screen_model: str | None = Field(
        default=None, description="The utility model that screened the candidates (rotates)."
    )
    retractions_dropped: int | None = Field(
        default=0,
        ge=0,
        description="Papers dropped because they were retracted; null when the retraction "
        "check was unavailable (the count is unknown, not zero).",
    )
    retracted_dois: tuple[str, ...] = Field(
        default=(), description="DOIs (or titles, when there is no DOI) of the dropped papers."
    )

    @property
    def asked_for_cases(self) -> bool:
        """False for a question without country cases (every new one since 2026-12-25). A run that
        looked for them has cases, or the flag that there are too few."""
        return bool(self.cases) or "cases_thin" in self.flags

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.stage != STAGE_KEY:
            raise ValueError(f"stage must be {STAGE_KEY!r}")
        if self.pack_sha256 != bytes_sha256(self.pack_text.encode("utf-8")):
            raise ValueError("pack_sha256 is not the hash of pack_text")
        ids = [i.evidence_id for i in self.items]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate evidence_id")
        known = set(ids)
        dropped = [d.option_id for d in self.options_dropped]
        if len(set(dropped)) != len(dropped) or set(dropped) & set(self.options_kept):
            raise ValueError("an option is either kept or dropped, once")
        if (
            self.options_kept
            and self.option_grades
            and set(self.option_grades) != set(self.options_kept)
        ):
            raise ValueError("option_grades must cover exactly the kept options")
        for option_id, grade in self.option_grades.items():
            if grade is None and (self.arguments is None or self.arguments.has_fact(option_id)):
                raise ValueError(f"{option_id} needs a grade: not all its arguments are values")
        self._check_claims()
        for case in self.cases:
            missing = set(case.evidence_ids) - known
            if missing:
                raise ValueError(f"{case.case_id} cites unknown evidence {sorted(missing)}")
            bad_option = case.supports is not None and case.supports not in self.option_grades
            if self.option_grades and bad_option:
                raise ValueError(f"{case.case_id} supports unknown option {case.supports!r}")
        return self

    def _check_claims(self) -> None:
        if not self.claims:
            return
        keys = [c.claim_id for c in self.claims]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate claim_id")
        outcome_ids = {o.outcome_id for o in self.outcomes}
        options = {*self.options_kept, *(d.option_id for d in self.options_dropped)}
        for c in self.claims:
            if options and c.option_id not in options:
                raise ValueError(f"{c.claim_id} names unknown option {c.option_id!r}")
            if outcome_ids and c.outcome_id not in outcome_ids:
                raise ValueError(f"{c.claim_id} names unknown outcome {c.outcome_id!r}")
        for option in self.options_kept:
            outcomes = [c.outcome_id for c in self.claims if c.option_id == option]
            if not outcomes and self.arguments is None:  # a case can be all principle
                raise ValueError(f"{option}: needs at least one claim")
            if len(set(outcomes)) != len(outcomes):
                raise ValueError(f"{option}: at most one claim per outcome (D19)")
        known = set(keys)
        for item in self.items:
            if set(item.claim_findings) - known:
                raise ValueError(f"{item.evidence_id} tags unknown claims")
        if set(self.coverage.per_claim) - known:
            raise ValueError("coverage.per_claim names unknown claims")
        item_ids = {i.evidence_id for i in self.items}
        for c in self.claims:
            if (c.certainty is None) != (not c.evidence_ids):
                raise ValueError(f"{c.claim_id}: certainty is None exactly when the body is empty")
            if set(c.evidence_ids) - item_ids:
                raise ValueError(f"{c.claim_id} cites unknown evidence")
            if set(c.key_ids) - set(c.evidence_ids):
                raise ValueError(f"{c.claim_id}: key_ids must be in the body")
        if {g.claim_id for g in self.evidence_gaps} - known:
            raise ValueError("evidence_gaps names unknown claims")


SCHEMAS = (S1Evidence,)
