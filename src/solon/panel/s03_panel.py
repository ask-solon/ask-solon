"""S3 panel: every model answers the same pack; a model of another bloc reads each answer.

1. **Answers.** Each model of the profile answers each framing of the question ``samples`` times
   (temperature ``[s3_panel] temperature``, a seed per framing and sample). Every request carries
   the S1 pack text (only the order of its sides may turn), so all answers rest on one
   ``pack_sha256``. The options (those of ``debate_view``: the ones S1 kept)
   are listed in S0 order rotated by model, wording and sample
   (``order_shift``; with seats by ``seat_places``), so no option always sits first. Each answer
   records the order its model saw; the extraction and pick prompts keep S0 order.
2. **Extraction.** The answer of bloc X is read by the utility model of the next bloc in the
   rotation (``panel.extractor_model``), so the reader never shares the answerer's bloc. It
   records a stance and five criterion scores per option, the claims, the cited cases, and any
   rights the answer says an option breaches.
3. **Picks.** Two reader models each note the option every answer picks (``solon.panel.picks``). In
   a profile with seats neither they nor the extractor are from the company that gave the answer.
4. **Framing sensitivity.** ``FS_m`` is the mean over options of ``|s_A - s_B|`` for model ``m``;
   ``fs_mean`` is their mean and above ``fs_unstable_above`` the flag ``framing_unstable`` is set.
5. **Coverage.** A bloc with fewer answering models than its ``min_models``, or an answer a reader
   could not read, makes the status ``needs_human``. With seats: fewer usable answers than the
   floors of the seat rule, or a company whose answers nobody could score.

A profile with seats (``twelve``) puts the pack at the start of the prompt. The pack's own question
and options lines are left out there (``evidence_only``). The studies, the cases and the news are
the same in every call and marked for the providers' prompt caches: the next call to one model then
pays a fraction for them. The grades, the arguments of each side and the gaps come after that, with
``turned_sides`` in the order of the call's options (``core.sides``). A pack without arguments is
the same in every call as a whole.
"""

from __future__ import annotations

import hashlib
import logging
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Annotated, Any

from pydantic import ConfigDict, Field, WithJsonSchema, field_validator

from solon.core.adapter_mode import LIVE
from solon.core.contracts.common import Bloc, GateResult, StageStatus
from solon.core.contracts.debate import debate_view
from solon.core.contracts.manifest import CodeState
from solon.core.contracts.news import NewsSheet
from solon.core.contracts.s00_framing import S0Framing
from solon.core.contracts.s01_evidence import S1Evidence
from solon.core.contracts.s03_panel import (
    FAILED,
    STAGE_KEY,
    Answer,
    Extraction,
    Framing,
    Pick,
    Profile,
    S3Panel,
    Seat,
)
from solon.core.contracts.topic import Criterion, Stance
from solon.core.hashing import bytes_sha256, to_plain
from solon.core.ids import call_id as make_call_id
from solon.core.seeds import seed_for as topic_seed
from solon.core.sides import arranged, split_sides
from solon.core.stage import Stage, StageContext, StageError
from solon.core.store import ReplaySource, RunStore, code_state
from solon.llm import (
    BudgetExceeded,
    EmptyReplyError,
    LLMError,
    LLMRequest,
    LLMResponse,
    Message,
    Panel,
    cache_key,
    load_prompt,
)
from solon.llm.judging import SERVICE, Reply, ask
from solon.llm.panel import READERS_PER_ANSWER, check_seats, vendor_of
from solon.llm.profiles import apply_profile
from solon.llm.reasoning import empty_flag, retry_cap, task_reasoning
from solon.llm.service import given_record
from solon.llm.structured import resend
from solon.panel.aggregate.rule import seat_rule_from_config, shortfalls
from solon.panel.picks import failed_pick, read_pick

CRITERIA: tuple[str, ...] = tuple(c.value for c in Criterion)
PACK_END = "</source>"
"""The end of the shared start of a pack-first prompt; ``fence`` defuses one inside the pack."""
log = logging.getLogger(__name__)

CUT_REASONS = frozenset({"length", "max_tokens"})
"""``finish_reason`` of a reply stopped by its token cap (OpenAI-style and Anthropic-style)."""


def params_for(
    profile: str = "slim", mode: str = LIVE, news: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """The ``params=`` a pipeline passes to ``run_stage``: the panel profile and a mode label."""
    return {"profile": profile, "mode": mode} | ({"news": dict(news)} if news else {})


def seed_for(topic_id: str, framing: str, sample_idx: int) -> int:
    """The seed of one sample slot: stable per topic, framing and sample, shared by all models."""
    digest = hashlib.sha256(f"{topic_id}|{framing}|{sample_idx}".encode()).hexdigest()
    return int(digest[:8], 16) % 2**31


# --- model replies and settings -----------------------------------------------------------------


def _entries(value: object, what: str) -> list[dict[str, Any]] | None:
    """``value`` as a list of ``{option_id, ...}`` objects, or ``None`` when it is not one (a v1
    reply sent these fields as ``{option id: ...}`` maps, which still parse)."""
    if not isinstance(value, list):
        return None
    if not all(isinstance(e, dict) and isinstance(e.get("option_id"), str) for e in value):
        raise ValueError(f"{what} entries must be objects with a string option_id")
    return value


def _option_array(props: dict[str, Any], note: str) -> dict[str, Any]:
    keys = {"option_id": {"type": "string"}, **props}
    item = {"type": "object", "properties": keys, "required": list(keys)}
    return {
        "type": "array",
        "description": note,
        "items": item | {"additionalProperties": False},
    }


_SCORE = {"type": "integer", "description": "-2 to 2; 0 when silent."}
STANCE_SCHEMA = _option_array({"score": _SCORE}, "One entry per option id.")
SCORES_SCHEMA = _option_array(
    {c: _SCORE for c in CRITERIA}, "One entry per option id, a score for every criterion."
)
RIGHTS_SCHEMA = _option_array(
    {"breaches": {"type": "array", "items": {"type": "string"}}},
    "One entry per option id; breaches is [] when the answer names none.",
)


def _all_required(schema: dict[str, Any]) -> None:
    """Anthropic's structured-output limits: every property required, the object closed, no
    defaults. The parse still takes a reply that leaves the lists out."""
    props = schema.get("properties", {})
    schema["properties"] = {
        k: {x: y for x, y in v.items() if x != "default"} for k, v in props.items()
    }
    schema["required"] = list(props)
    schema["additionalProperties"] = False


class ExtractReply(Reply):
    """The s3_extract reply. The schema sent has arrays of ``{option_id, ...}`` objects (every
    property required, objects closed: the free-form ``{id: ...}`` maps of v1 are what haiku's
    constrained decoding could not fill); the parse takes those arrays and the v1 maps alike."""

    model_config = ConfigDict(frozen=True, json_schema_extra=_all_required)

    stance: Annotated[dict[str, Stance], WithJsonSchema(STANCE_SCHEMA)]
    criterion_scores: Annotated[dict[str, dict[Criterion, Stance]], WithJsonSchema(SCORES_SCHEMA)]
    claims: tuple[str, ...] = ()
    cited_case_ids: tuple[str, ...] = ()
    rights_breach: Annotated[dict[str, tuple[str, ...]], WithJsonSchema(RIGHTS_SCHEMA)] = Field(
        default_factory=dict
    )

    @field_validator("stance", mode="before")
    @classmethod
    def _stance_array(cls, value: object) -> object:
        rows = _entries(value, "stance")
        return value if rows is None else {r["option_id"]: r.get("score") for r in rows}

    @field_validator("criterion_scores", mode="before")
    @classmethod
    def _scores_array(cls, value: object) -> object:
        rows = _entries(value, "criterion_scores")
        if rows is None:
            return value
        return {r["option_id"]: {k: v for k, v in r.items() if k != "option_id"} for r in rows}

    @field_validator("rights_breach", mode="before")
    @classmethod
    def _rights_array(cls, value: object) -> object:
        rows = _entries(value, "rights_breach")
        return value if rows is None else {r["option_id"]: r.get("breaches") or () for r in rows}


CITE_CASES = ", and country cases by id, such as [case01]"
"""Ends the last line of ``s3_answer_pack_first`` when the pack has a section for country cases."""


@dataclass(frozen=True)
class Settings:
    """``[s3_panel]`` in gates.toml."""

    temperature: float = 0.7
    fs_unstable_above: float = 0.5
    answer_words: int = 300
    answer_max_tokens: int = 1200
    claims_max: int = 5
    pick_quote_chars: int = 200
    pick_quote_chars_min: int = 20
    balanced_order: bool = False  # `seat_places`; runs recorded before 2026-12-24 have no key
    turned_sides: bool = False  # `core.sides`, panels with seats; older runs have no key

    @classmethod
    def from_config(cls, c: Mapping[str, Any]) -> Settings:
        known = cls.__dataclass_fields__
        return cls(**{n: type(f.default)(c[n]) for n, f in known.items() if n in c})


# --- pure helpers -------------------------------------------------------------------------------


def framing_sensitivity(
    rows: Iterable[tuple[str, Framing, Mapping[str, int]]], option_ids: Sequence[str]
) -> dict[str, float]:
    """``FS_m`` per model from ``(model_id, framing, stance)`` rows.

    For each option the stances under framing A and under B are averaged over samples; FS is the
    mean over options of ``|s_A - s_B|``. A model with no stance under both A and B is left out.
    """
    cells: dict[tuple[str, Framing, str], list[int]] = {}
    for model_id, framing, stance in rows:
        if framing is Framing.NEUTRAL:
            continue
        for oid in option_ids:
            if oid in stance:
                cells.setdefault((model_id, framing, oid), []).append(stance[oid])
    result: dict[str, float] = {}
    for model_id in dict.fromkeys(m for m, _, _ in cells):
        diffs = [
            abs(fmean(cells[(model_id, Framing.A, oid)]) - fmean(cells[(model_id, Framing.B, oid)]))
            for oid in option_ids
            if (model_id, Framing.A, oid) in cells and (model_id, Framing.B, oid) in cells
        ]
        if diffs:
            result[model_id] = round(fmean(diffs), 6)
    return result


def rotated[T](items: Sequence[T], k: int) -> tuple[T, ...]:
    """``items`` rotated left by ``k`` places (``k`` modulo the length), as a new tuple."""
    if not items:
        return ()
    shift = k % len(items)
    return (*items[shift:], *items[:shift])


def evidence_only(pack: str) -> str:
    """The pack without the ``Question:`` and ``Options:`` lines of its header.

    They hold the neutral question and one fixed order of the options. In front of a leaning wording
    they would show every AI the neutral one first, and undo the turning of the options.
    """
    head, sep, claims = pack.partition("\n\n")
    kept = [ln for ln in head.split("\n") if not ln.startswith(("Question: ", "Options: "))]
    return "\n".join(kept) + sep + claims


def order_shift(model_idx: int, framing_idx: int, sample: int) -> int:
    """How far the option list is rotated for one slot.

    Neighbouring models and the two wordings of one model start one place apart, so each option
    comes first about equally often under each wording, at one sample too.
    """
    return model_idx + framing_idx + sample


def _unique(values: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(v.strip() for v in values if v.strip()))


# --- the stage ----------------------------------------------------------------------------------


def wording_groups(panel: Panel, seats: Sequence[str], topic_id: str) -> dict[str, Framing]:
    """Who gets wording a and who b in round 2: in turn by seat order within each region, so six
    and six. The topic decides who starts."""
    order = list(Bloc)
    by_region = sorted(seats, key=lambda m: order.index(Bloc(panel.bloc_of(m))))
    start = topic_seed(f"{topic_id}:turn") % 2
    return {m: (Framing.A, Framing.B)[(i + start) % 2] for i, m in enumerate(by_region)}


def seat_places(groups: Mapping[str, Framing], topic_id: str, n_options: int) -> dict[str, int]:
    """The place of each seat for ``order_shift``: its rank among the seats that share its wording,
    from a start the topic draws. With six seats for a wording, two or three options then come first
    equally often in every round under every wording, and as round 2 turns the list one place
    further, no seat sees the same option first twice.

    The place in the whole panel does not do that: wording and order both went in turn by seat, so
    with two options every seat of one wording saw the same option first."""
    start = topic_seed(f"{topic_id}:order") % n_options
    taken: Counter[Framing] = Counter()
    places: dict[str, int] = {}
    for model, wording in groups.items():
        places[model] = start + taken[wording]
        taken[wording] += 1
    return places


class PanelStage(Stage):
    key = STAGE_KEY
    output_model = S3Panel
    upstream = ("s00_framing", "s01_evidence")
    config_keys = (
        "gates.s3_panel",
        "gates.llm_guard",
        "gates.s5_verdict",
        "panel",
        "weights_v1.rights_veto",
    )

    def run(self, ctx: StageContext) -> S3Panel:
        try:
            return _PanelRun(ctx).run()
        finally:  # also after a failed attempt: it may have asked
            if ctx.params.get("mode") == "live" and ctx.source is not ReplaySource.RECORDED:
                _record_code(ctx.store, ctx.attempt)


STARTED = code_state(Path(__file__).parent)
"""Read when the program starts: what was loaded, however the checkout changes later."""


def _record_code(store: RunStore, attempt: int) -> None:
    """Which code asked, into the manifest, for the public record. ``clean`` only when the checkout
    was clean at the start and, on the same commit, still is now."""
    if STARTED is None:
        return
    now = code_state(Path(__file__).parent)
    same = now is not None and now.commit == STARTED.commit
    clean = STARTED.clean and same and now is not None and now.clean
    moved = now.commit if now is not None and not same else None
    state = CodeState(commit=STARTED.commit, clean=clean, attempt=attempt, ended_commit=moved)
    if not clean:
        log.warning(
            "s3: the recorded commit %s is not exactly the code that ran (%s)",
            STARTED.commit[:12],
            f"the checkout moved to {moved[:12]}" if moved else "files were changed",
        )
    manifest = store.manifest()
    asked_by = (*manifest.asked_by, state)
    store.save_manifest(manifest.model_copy(update={"asked_by": asked_by}))


class _PanelRun:
    def __init__(self, ctx: StageContext) -> None:
        self.ctx = ctx
        self.reused = 0
        self.cfg = Settings.from_config(ctx.config["gates.s3_panel"])
        self.guard = ctx.config.get("gates.llm_guard")
        self.topic_id = ctx.store.run_id
        self.rights_text = str(ctx.config["weights_v1.rights_veto"])
        s1 = ctx.upstream_model("s01_evidence", S1Evidence)
        s0 = debate_view(ctx.upstream_model("s00_framing", S0Framing), s1)  # only debated options
        if s0.status is not StageStatus.OK or not s0.question_neutral or not s0.options:
            raise StageError("S3 needs a framed question from S0 (status ok, with options)")
        if s1.status is not StageStatus.OK or not s1.pack_text:
            raise StageError("S3 needs an evidence pack from S1 (status ok, with a pack)")
        if s1.pack_sha256 != bytes_sha256(s1.pack_text.encode("utf-8")):
            raise StageError("S1 pack_sha256 is not the hash of its pack_text")
        self.s0, self.s1 = s0, s1
        self.option_ids = tuple(o.option_id for o in s0.options)
        self.case_ids = tuple(c.case_id for c in s1.cases)
        self.panel = Panel.from_mapping(ctx.config["panel"])
        name = str(ctx.params.get("profile", "slim"))
        try:
            self.profile = self.panel.profile(name)
        except KeyError as exc:
            raise StageError(str(exc.args[0])) from exc
        if self.profile.seats and (wrong := check_seats(self.panel, self.profile)):
            raise StageError("; ".join(wrong))
        self.framings = tuple(Framing(f) for f in self.profile.framings)
        sheet = ctx.params.get("news")
        self.news = NewsSheet.model_validate(to_plain(sheet)) if sheet else None
        self.questions = {
            Framing.NEUTRAL: s0.question_neutral,
            Framing.A: s0.framing_a,
            Framing.B: s0.framing_b,
        }
        for framing in self.framings:
            if not self.questions[framing]:
                raise StageError(f"S0 has no {framing.value!r} question, which the profile needs")
        self.flags: list[str] = []
        self.failed: list[Pick] = []

    def run(self) -> S3Panel:
        answers = self._answers()
        if self.reused:
            self.flags.append(f"answers_reused:{self.reused}")
        extractions = self._extractions(answers)
        picks = self._picks(answers)
        by_id = {a.answer_id: a for a in answers}
        fs_by_model = framing_sensitivity(
            (
                (by_id[e.answer_id].model_id, self._lean(by_id[e.answer_id].framing), e.stance)
                for e in extractions
            ),
            self.option_ids,
        )
        fs_mean = round(fmean(fs_by_model.values()), 6) if fs_by_model else 0.0
        unstable = fs_mean > self.cfg.fs_unstable_above
        if unstable:
            self.flags.append("framing_unstable")
        gates, short = self._gates(answers, extractions, picks, fs_mean)
        self.flags += [f"bloc_below_min:{bloc}" for bloc in short]
        if self.profile.seats:
            more, low = self._seat_gates(answers, extractions, picks)
            gates, short = (*gates, *more), (*short, *low)
            self.flags += low
        unread = any(self._unread(p) for p in picks)
        return S3Panel(
            topic_id=self.topic_id,
            status=StageStatus.NEEDS_HUMAN if short or unread else StageStatus.OK,
            gates=gates,
            flags=tuple(dict.fromkeys(self.flags)),
            cost_usd=SERVICE.cost_for(self.ctx),
            profile=Profile(self.profile.name),
            news=self.news,
            two_rounds=self.profile.halves,
            framings=self.framings,
            samples=self.profile.samples,
            seats=tuple(
                Seat(model_id=s.model, name=s.name, company=s.company) for s in self.profile.seats
            ),
            pack_sha256=self.s1.pack_sha256,
            answers=tuple(answers),
            extractions=tuple(extractions),
            fs_by_model=fs_by_model,
            fs_mean=fs_mean,
            pick_readers=self.profile.readers or self.panel.pick_readers,
            picks=tuple(picks),
        )

    # --- answers ------------------------------------------------------------------------------

    def _answers(self) -> list[Answer]:
        pack_first = bool(self.profile.seats)
        template = load_prompt("s3_answer_pack_first" if pack_first else "s3_answer")
        evidence = evidence_only(self.s1.pack_text) if pack_first else self.s1.pack_text
        # inside the fence of the evidence: data, the same for every seat
        news = self.news.background() if self.news else ""
        session = f"solon-{hashlib.sha256(self.topic_id.encode()).hexdigest()[:16]}"
        lines = {
            o.option_id: f"- {o.option_id}: {o.label}"
            + (f" ({o.description})" if o.description else "")
            for o in self.s0.options
        }
        answers: list[Answer] = []
        slot = 0
        groups: dict[str, Framing] = {}
        places = {m: i for i, m in enumerate(self.profile.models)}
        if self.profile.halves:
            groups = wording_groups(self.panel, self.profile.models, self.topic_id)
            if self.cfg.balanced_order:
                places = seat_places(groups, self.topic_id, len(self.option_ids))
        for model_id in self.profile.models:
            bloc = Bloc(self.panel.bloc_of(model_id))
            asked = (Framing.NEUTRAL, groups[model_id]) if groups else self.framings
            for framing_idx, framing in enumerate(asked):
                for sample in range(self.profile.samples):
                    order = rotated(
                        self.option_ids, order_shift(places[model_id], framing_idx, sample)
                    )
                    turns = pack_first and self.cfg.turned_sides
                    sides = order if turns else self.option_ids
                    prompt = template.render(
                        {
                            "question": self.questions[framing],
                            "options": "\n".join(lines[oid] for oid in order),
                            "pack": arranged(evidence, news, sides),
                            "words": self.cfg.answer_words,
                            "rights_text": self.rights_text,
                            "cite_cases": CITE_CASES if self.s1.asked_for_cases else "",
                        }
                    )
                    shared = 0
                    if pack_first:
                        same, own = split_sides(prompt.text)
                        shared = len(same) if own else prompt.text.index(PACK_END) + len(PACK_END)
                    slot += 1
                    request = apply_profile(
                        self.guard,
                        LLMRequest(
                            task=prompt.task,
                            model=model_id,
                            messages=(Message(role="user", content=prompt.text),),
                            temperature=self.cfg.temperature,
                            seed=seed_for(self.topic_id, framing.value, sample),
                            max_tokens=self.cfg.answer_max_tokens,
                            sample_idx=sample,
                            reasoning=task_reasoning(self.guard, prompt.task),
                            prefix_chars=shared,
                            session=session if pack_first else None,
                        ),
                    )
                    text, request = self._given(request, prompt.ref) or self._call(
                        request, prompt.ref, framing.value, sample
                    )
                    answer = Answer(
                        answer_id=f"a{slot:03d}",
                        model_id=model_id,
                        vendor=vendor_of(model_id),
                        bloc=bloc,
                        framing=framing,
                        sample_idx=sample,
                        call_id=make_call_id(self.ctx.stage, "llm", cache_key(request)),
                        text=text,
                        option_order=order,
                    )
                    if not text:
                        self.flags.append(f"answer_failed:{model_id}:{framing.value}:{sample}")
                        self.failed.append(failed_pick(answer))
                        continue
                    answers.append(answer)
        return answers

    def _lean(self, framing: Framing) -> Framing:
        """For framing sensitivity: with halves it compares round 1 with round 2."""
        if not self.profile.halves:
            return framing
        return Framing.A if framing is Framing.NEUTRAL else Framing.B

    def _given(self, request: LLMRequest, ref: Any) -> tuple[str, LLMRequest] | None:
        """The answer this run already has to exactly this question. It is never asked again: only
        a slot whose answer failed is."""
        if (record := given_record(self.ctx, request)) is None:
            return None
        self.ctx.reuse(record)
        self.ctx.note_prompt(ref)
        self.reused += 1
        return str(record["response"]["text"]).strip(), LLMRequest.from_payload(record["request"])

    def _call(
        self, request: LLMRequest, ref: Any, framing: str, sample: int
    ) -> tuple[str, LLMRequest]:
        """The answer text and the request that gave it; an empty string when the model failed
        (flagged by the caller). an empty reply is asked once more of the same model
        (another provider, a larger cap), flagged ``empty_retry:s3_answer:<model>:<framing>:<n>``.
        a reply cut at its cap (``finish_reason`` length) is a failure too, never an answer;
        and a model with a single endpoint is asked again at that endpoint."""

        def complete(r: LLMRequest) -> LLMResponse:
            return SERVICE.call(self.ctx, r, prompt=ref)

        try:
            reply = complete(request)
            if reply.finish_reason not in CUT_REASONS:
                return reply.text.strip(), request
            served = reply.provider
        except BudgetExceeded:
            raise
        except EmptyReplyError as exc:
            served = exc.billed.provider if exc.billed is not None else None
        except LLMError:
            return "", request
        cap = retry_cap(self.guard, request)
        if cap is None:
            return "", request
        self.flags.append(empty_flag(request, framing, str(sample)))
        try:
            again_reply, again = resend(complete, request, served, cap)
        except BudgetExceeded:
            raise
        except LLMError:
            return "", request
        if again_reply.finish_reason in CUT_REASONS:
            return "", again
        return again_reply.text.strip(), again

    # --- picks --------------------------------------------------------------------------------

    def _picks(self, answers: Sequence[Answer]) -> list[Pick]:
        """One pick per slot in slot order, the failed answers included."""
        if not (self.profile.readers or self.panel.pick_readers):
            raise StageError("panel.toml has no [pick_readers]: nobody can read the answers")
        picks = list(self.failed)
        labels = {o.option_id: o.label for o in self.s0.options}
        for answer in answers:
            pick, flags = read_pick(
                self.ctx,
                answer,
                question=str(self.questions[answer.framing]),
                # in the order the answerer saw, so "the second option" means the same one
                options={o: labels[o] for o in answer.option_order or labels},
                readers=self.panel.readers_for(self.profile.name, answer.model_id),
                quote_chars=self.cfg.pick_quote_chars,
                quote_chars_min=self.cfg.pick_quote_chars_min,
                third=self.panel.third_reader(self.profile.name, answer.model_id),
            )
            picks.append(pick)
            self.flags += flags
        return sorted(picks, key=lambda p: p.answer_id)

    def _unread(self, pick: Pick) -> bool:
        if self.profile.seats:  # no two of the (up to three) readers agree
            return pick.pick != FAILED and not pick.readers_agreed
        return pick.pick != FAILED and len(pick.readings) < READERS_PER_ANSWER

    # --- extraction ---------------------------------------------------------------------------

    def _extractions(self, answers: Sequence[Answer]) -> list[Extraction]:
        options = "\n".join(f"- {o.option_id}: {o.label}" for o in self.s0.options)
        found: list[Extraction] = []
        for answer in answers:
            model_id = self.panel.extractor_model(answer.bloc.value)
            extractor_bloc = Bloc(self.panel.bloc_of(model_id))
            try:
                reply = ask(
                    self.ctx,
                    "s3_extract",
                    {
                        "options": options,
                        "case_ids": ", ".join(self.case_ids) or "none",
                        "answer": answer.text,
                        "criteria": ", ".join(CRITERIA),
                        "claims_max": self.cfg.claims_max,
                        "rights_text": self.rights_text,
                    },
                    model_id,
                    ExtractReply,
                    check=self._check_extract,
                )
            except BudgetExceeded:
                raise
            except LLMError:
                self.flags.append(f"extraction_failed:{answer.answer_id}")
                continue
            found.append(self._extraction(answer, model_id, extractor_bloc, reply))
        return found

    def _check_extract(self, reply: ExtractReply) -> str | None:
        expected = set(self.option_ids)
        for name, keys in (
            ("stance", set(reply.stance)),
            ("criterion_scores", set(reply.criterion_scores)),
        ):
            if keys != expected:
                want, got = sorted(expected), sorted(keys)
                return f"{name} must have exactly the option ids {want}, not {got}"
        for oid, scores in reply.criterion_scores.items():
            if {c.value for c in scores} != set(CRITERIA):
                return f"criterion_scores for {oid} must score exactly {list(CRITERIA)}"
        if not set(reply.rights_breach) <= expected:
            unknown = sorted(set(reply.rights_breach) - expected)
            return f"rights_breach has unknown option ids {unknown}"
        return None

    def _extraction(
        self, answer: Answer, model_id: str, bloc: Bloc, reply: ExtractReply
    ) -> Extraction:
        known = set(self.case_ids)
        rights = {oid: _unique(reply.rights_breach.get(oid, ())) for oid in self.option_ids}
        return Extraction(
            answer_id=answer.answer_id,
            extractor_model=model_id,
            extractor_bloc=bloc,
            stance={oid: reply.stance[oid] for oid in self.option_ids},
            criterion_scores={
                oid: {c: reply.criterion_scores[oid][c] for c in Criterion}
                for oid in self.option_ids
            },
            claims=_unique(reply.claims)[: self.cfg.claims_max],
            cited_case_ids=tuple(c for c in _unique(reply.cited_case_ids) if c in known),
            rights_breach={oid: names for oid, names in rights.items() if names},
        )

    # --- gates --------------------------------------------------------------------------------

    def _seat_gates(
        self, answers: Sequence[Answer], extractions: Sequence[Extraction], picks: Sequence[Pick]
    ) -> tuple[tuple[GateResult, ...], tuple[str, ...]]:
        """Enough usable answers for a result, and every company that gave one has a scored one."""
        _, per_wording = seat_rule_from_config(self.ctx.config["gates.s5_verdict"])
        wordings = self.framings
        if self.profile.halves:
            wordings = (Framing.A, Framing.B)  # the two rounds
            picks = [p.model_copy(update={"framing": self._lean(p.framing)}) for p in picks]
        usable_min = per_wording * len(wordings)
        short = shortfalls(picks, len(self.profile.seats), wordings, usable_min)
        scored = {e.answer_id for e in extractions}
        gave = {a.model_id for a in answers}
        unscored = sorted(gave - {a.model_id for a in answers if a.answer_id in scored})
        gates = (
            GateResult(
                name="s3_usable_answers",
                passed=not short,
                value=len(answers),
                threshold=usable_min,
                detail="also needed: answers from more than half of the seats under each wording",
            ),
            GateResult(
                name="s3_companies_scored",
                passed=not unscored,
                value=len(gave) - len(unscored),
                threshold=len(gave),
            ),
        )
        low = [f"too_few_answers:{s}" for s in short] + [f"company_unscored:{m}" for m in unscored]
        return gates, tuple(low)

    def _gates(
        self,
        answers: Sequence[Answer],
        extractions: Sequence[Extraction],
        picks: Sequence[Pick],
        fs_mean: float,
    ) -> tuple[tuple[GateResult, ...], tuple[str, ...]]:
        by_id = {a.answer_id: a for a in answers}
        blocs = [b.value for b in Bloc]  # a fixed order: config mappings come back key-sorted
        answering: dict[str, set[str]] = {name: set() for name in blocs}
        for e in extractions:
            a = by_id[e.answer_id]
            answering[a.bloc.value].add(a.model_id)
        gates: list[GateResult] = [
            GateResult(
                name="s3_pack_identical",
                passed=True,
                value=self.s1.pack_sha256[:12],
                detail="every request carries the S1 pack text"
                + (
                    ", without its question and options lines"
                    if self.profile.seats
                    else " verbatim"
                ),
            )
        ]
        short: list[str] = []
        for name in blocs:
            need = int(self.profile.min_models.get(name, 0))
            have = len(answering[name])
            gates.append(
                GateResult(
                    name=f"s3_models_{name}", passed=have >= need, value=have, threshold=need
                )
            )
            if have < need:
                short.append(name)
        gates.append(
            GateResult(
                name="s3_framing_stable",
                passed=fs_mean <= self.cfg.fs_unstable_above,
                value=fs_mean,
                threshold=self.cfg.fs_unstable_above,
            )
        )
        gates.append(
            GateResult(
                name="s3_picks_read",
                passed=not any(self._unread(p) for p in picks),
                value=sum(p.readers_agreed for p in picks),
                threshold=len(picks),
                detail="answers on whose pick both readers agree, of all answers asked for",
            )
        )
        return tuple(gates), tuple(short)


STAGE = PanelStage()
