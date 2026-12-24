"""S3 panel: every model answers the same pack. Another bloc's model extracts the stances, and two
readers each note which option every answer picks."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Self

from pydantic import Field, StringConstraints, model_validator

from solon.core.contracts.common import Bloc, Envelope, Frozen
from solon.core.contracts.news import NewsSheet
from solon.core.contracts.s01_evidence import CaseId
from solon.core.contracts.topic import Criterion, OptionId, Sha256Hex, Stance

STAGE_KEY = "s03_panel"

AnswerId = Annotated[str, StringConstraints(pattern=r"^a[0-9]{3,4}$")]


class Profile(StrEnum):
    SLIM = "slim"
    FULL = "full"
    TWELVE = "twelve"


class Framing(StrEnum):
    """The question wording shown: the neutral one, or the A or B mirror."""

    NEUTRAL = "neutral"
    A = "a"
    B = "b"


def _vendor(model_id: str) -> str:
    return model_id.split("/", 1)[0]


CANNOT_CHOOSE = "cannot_choose"
FAILED = "failed"


class Strength(StrEnum):
    """How plainly an answer picks: a plain choice, or a hedged one that still favours an option."""

    CLEAR = "clear"
    LEANING = "leaning"


class Seat(Frozen):
    """One company at the table: its public name and the exact model that answered for it."""

    model_id: str
    name: str = Field(min_length=1)
    company: str = Field(min_length=1)


class Answer(Frozen):
    """``option_order`` is the order the options were listed in for this model and wording (empty
    in runs recorded before 2026-12-21, which all used the S0 order)."""

    answer_id: AnswerId
    model_id: str
    vendor: str
    bloc: Bloc
    framing: Framing
    sample_idx: int = Field(ge=0)
    call_id: str
    text: str
    option_order: tuple[OptionId, ...] = ()


class Reading(Frozen):
    """What one reader model noted for one answer: an option id or ``cannot_choose``."""

    reader_model: str
    pick: OptionId
    quote: str = Field(min_length=1)
    strength: Strength | None

    @model_validator(mode="after")
    def _strength(self) -> Self:
        if (self.strength is None) != (self.pick == CANNOT_CHOOSE):
            raise ValueError("strength is null exactly when the reading is cannot_choose")
        return self


class Pick(Frozen):
    """The option one answer explicitly picks, as two readers noted it.

    ``pick`` is an option id, ``cannot_choose``, or ``failed`` when no usable answer came back.
    Readers that differ, or a reader that gave no reading, make it ``cannot_choose`` with
    ``readers_agreed`` false. ``quote`` is copied from the answer. The rule in S5 counts these.
    """

    answer_id: AnswerId
    model_id: str
    framing: Framing
    sample_idx: int = Field(default=0, ge=0)
    pick: OptionId
    quote: str | None
    strength: Strength | None
    readers_agreed: bool
    readings: tuple[Reading, ...] = ()

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if (self.strength is None) != (self.pick in (CANNOT_CHOOSE, FAILED)):
            raise ValueError(f"{self.answer_id}: strength belongs to a picked option only")
        if self.pick == FAILED and (self.quote is not None or self.readings):
            raise ValueError(f"{self.answer_id}: a failed answer has no quote and no reading")
        readers = [r.reader_model for r in self.readings]
        if len(set(readers)) != len(readers):
            raise ValueError(f"{self.answer_id}: the readers must be different models")
        if not self.readers_agreed and self.pick != CANNOT_CHOOSE:
            raise ValueError(f"{self.answer_id}: readers that disagree make it cannot_choose")
        return self


class Extraction(Frozen):
    """Structured reading of one answer by a model of a different bloc.

    ``stance`` and every ``criterion_scores`` entry run -2..+2 per option. ``rights_breach`` maps
    an option to the rights (from the ``rights_veto`` instruments of ``weights_v1.toml``, e.g.
    "UDHR art. 25") that the answer says the option breaches; an option it names none for is absent.
    S5 flags an option when at least 3 of the 4 blocs name a breach.
    """

    answer_id: AnswerId
    extractor_model: str
    extractor_bloc: Bloc
    stance: dict[OptionId, Stance]
    criterion_scores: dict[OptionId, dict[Criterion, Stance]]
    claims: tuple[str, ...] = ()
    cited_case_ids: tuple[CaseId, ...] = ()
    rights_breach: dict[OptionId, tuple[str, ...]] = Field(default_factory=dict)


class S3Panel(Envelope):
    """``stages/s03_panel/output.json``.

    ``fs_by_model[m]`` is the mean over options of ``|s_A - s_B|``; ``fs_mean`` is their mean and
    flag ``framing_unstable`` is set above ``[s3_panel] fs_unstable_above``. A bloc with fewer
    answering models than its ``min_models`` makes the status ``needs_human``.

    ``seats`` is filled in runs that give every company one seat (profile ``twelve``); it also says
    that the rule for seats applies (``solon.panel.aggregate.rule``). Such a run is ``needs_human``
    when too few answers came back, and nobody in it reads or scores an answer of its own company.
    """

    stage: str = STAGE_KEY
    profile: Profile
    framings: tuple[Framing, ...] = Field(min_length=1)
    samples: int = Field(ge=1)
    seats: tuple[Seat, ...] = ()
    news: NewsSheet | None = Field(default=None, exclude_if=lambda v: v is None)
    two_rounds: bool = Field(default=False, exclude_if=lambda v: not v)
    """Round 1 is the neutral wording; round 2 is wording a for half of the seats, b for the other
    (since 2026-12-23). The verdict rule counts by round (``round_view``)."""
    pack_sha256: Sha256Hex
    answers: tuple[Answer, ...] = ()
    extractions: tuple[Extraction, ...] = ()
    fs_by_model: dict[str, float] = Field(default_factory=dict)
    fs_mean: float = Field(default=0.0, ge=0)
    pick_readers: tuple[str, ...] = Field(
        default=(),
        description="The models that read answers. Two read each answer; with seats this is the "
        "pool they come from, and ``picks[].readings`` names two, or three if those disagreed.",
    )
    picks: tuple[Pick, ...] = Field(
        default=(),
        description="One per model, wording and sample, failed answers included. Empty in runs "
        "recorded before 2026-12-21.",
    )

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.stage != STAGE_KEY:
            raise ValueError(f"stage must be {STAGE_KEY!r}")
        by_id = {a.answer_id: a for a in self.answers}
        if len(by_id) != len(self.answers):
            raise ValueError("duplicate answer_id")
        seen: set[str] = set()
        for e in self.extractions:
            answer = by_id.get(e.answer_id)
            if answer is None:
                raise ValueError(f"extraction for unknown answer {e.answer_id}")
            if e.answer_id in seen:
                raise ValueError(f"two extractions for {e.answer_id}")
            seen.add(e.answer_id)
            if e.extractor_bloc == answer.bloc:
                raise ValueError(f"{e.answer_id}: extractor must come from another bloc")
        picked = {p.answer_id: p for p in self.picks}
        if len(picked) != len(self.picks):
            raise ValueError("two picks for one answer")
        if self.picks and {i for i, p in picked.items() if p.pick != FAILED} != set(by_id):
            raise ValueError("every answer needs a pick, and every pick an answer")
        for i, p in picked.items():
            if p.quote is not None and p.quote not in by_id[i].text:
                raise ValueError(f"{i}: the quote is not in the answer word for word")
        if self.seats:
            self._one_company_one_seat()
        return self

    def _one_company_one_seat(self) -> None:
        makers = [_vendor(s.model_id) for s in self.seats]
        if len(set(makers)) != len(makers) or len({s.company for s in self.seats}) != len(makers):
            raise ValueError("a company has more than one seat")
        seated = {s.model_id for s in self.seats}
        read = [(a.answer_id, a.model_id, ()) for a in self.answers]
        read += [
            (p.answer_id, p.model_id, [r.reader_model for r in p.readings]) for p in self.picks
        ]
        model_of = {a.answer_id: a.model_id for a in self.answers}
        read += [
            (e.answer_id, model_of[e.answer_id], [e.extractor_model]) for e in self.extractions
        ]
        for answer, model, readers in read:
            if model not in seated:
                raise ValueError(f"{answer}: {model} has no seat")
            if _vendor(model) in {_vendor(r) for r in readers}:
                raise ValueError(f"{answer}: read or scored by the company that gave it")


def round_view(panel: S3Panel) -> S3Panel:
    """The panel counted by round: ``a`` stands for round 1, ``b`` for round 2. These are also the
    keys of ``rounds`` in the script and of ``tally_by_wording`` in S5. A panel that asked without
    rounds is returned as it is. Only for counting: what each AI was asked stays in S3."""
    if not panel.two_rounds:
        return panel

    def turn(row: Any) -> Any:
        round_ = Framing.A if row.framing is Framing.NEUTRAL else Framing.B
        return row.model_copy(update={"framing": round_})

    return panel.model_copy(
        update={
            "answers": tuple(map(turn, panel.answers)),
            "picks": tuple(map(turn, panel.picks)),
        }
    )


SCHEMAS = (S3Panel,)
