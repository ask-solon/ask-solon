"""S0 framing: screen a topic, then frame one neutral question with its options and its cast.

Order, cheapest first:

1. **Lexicon pre-check** on ``banned_terms.toml``: a party or politician name declines the topic
   with no model call. Election-call words (``vote for``) are only a hint to the classifiers. 2. **Two cross-bloc classifiers** ask "is this about a party, candidate or politician?". If
   either says yes, the topic is declined. 3. **Four drafts**, one per bloc (the writer rotation), each rated for bias by the *next* bloc's
   utility model. The lowest ``bias_p`` below ``win_bias_p_below`` wins. 4. **Two judges** from blocs other than the winner's rate the winning question; a third is asked
   when they differ, and a majority must call it neutral. 5. Also the two core
   options, mirrored framings A/B of them (word ratio within ``mirror_ratio_min..max``), tension,
   involved states and banned entities. 6. The tension's anchor pair (``cast.toml``) argues the
   two core options; the other options go to the remaining characters. The model assigns them and
   writes the reason.

A round that fails at step 3, 4, 5 or 6 is redrafted with the failure as feedback, up to
``max_redrafts`` times; then the status is ``needs_human``. Every model call is temperature 0,
without a seed, and goes through ``ctx`` so it is persisted, ledgered and replayable."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

from pydantic import Field

from solon.core.config import get as config_get
from solon.core.contracts.common import Bloc, GateResult, StageStatus
from solon.core.contracts.s00_framing import (
    CastAssignment,
    ClassifierVote,
    Decline,
    DeclineReason,
    Draft,
    JudgeVote,
    OptionsCheck,
    OptionsLook,
    S0Framing,
    Tension,
)
from solon.core.contracts.topic import CharacterId, OptionId, SubQuestionId
from solon.core.stage import Stage, StageContext
from solon.llm import Panel, StructuredError
from solon.llm.fence import NOTICE, fence
from solon.llm.judging import (
    SERVICE,
    Judge,
    Reply,
    ask,
    classifier_judges,
    classify_political,
    judge_vote,
    judges_after,
    lexicon_hits,
    mirror_ratio,
    rate_neutrality,
    rater_for,
)
from solon.llm.structured import failure_flag
from solon.questions.options import (
    SPOKEN,
    SPOKEN_ANSWERS,
    FrameReply,
    SpokenFrameReply,
    Wording,
    aim_for_three,
    checked_frame,
    third_problem,
)

STAGE_KEY = "s00_framing"
LEXICON_DECLINES = {
    "party_names": DeclineReason.PARTY,
    "politicians": DeclineReason.POLITICIAN,
}
"""Lexicon tables (``banned_terms.toml``) that decline a topic on sight, and the reason."""
log = logging.getLogger(__name__)
HINT_TABLE = "election_calls"
KIND_REASON = {
    "party": DeclineReason.PARTY,
    "candidate": DeclineReason.CANDIDATE,
    "politician": DeclineReason.POLITICIAN,
}


def _background(news: Mapping[str, str] | None, spoken_options: bool = False) -> str:
    """What happened and what comes next, for a question from the news: quoted data."""
    if not news:
        return ""
    quoted = fence("news", f"What happened: {news['what']}\nWhat comes next: {news['next']}")
    head = f"\n\nBackground from the news. {NOTICE}\n{quoted}\nUse it only to know what is being "
    if spoken_options:
        return f"{head}decided. Keep the question neutral."
    return (
        f"{head}decided. Keep the question neutral, and make the options the policy choices that "
        "are really on the table."
    )


QUESTION_WORDS = 25
"""The longest drafted question, unless the params give ``max_words`` (a panel with seats)."""


SPOKEN_QUESTION = (
    "\n- Everyday words a 12-year-old knows. It is spoken aloud."
    '\n- No list of aspects ("considering its costs, benefits and effects"): ask only about the '
    "choice."
    "\n- Stay as close to the words of the topic as neutrality allows."
)


def params_for(
    raw_text: str, news: Mapping[str, Any] | None = None, max_words: int | None = None
) -> dict[str, Any]:
    """The ``params=`` a pipeline passes to ``run_stage``: the topic text, so it is hashed."""
    params: dict[str, Any] = {"raw_text": raw_text}
    if news:
        params["news"] = {"what": news["what"], "next": news["next"]}
    if max_words:
        params["max_words"] = max_words
    return params


# --- model replies -----------------------------------------------------------------------------


class DraftReply(Reply):
    question: str = Field(min_length=1)


class CastReply(Reply):
    side_assignment: dict[CharacterId, OptionId]
    reason: str = ""


# --- settings and rounds -----------------------------------------------------------------------


@dataclass(frozen=True)
class Settings:
    """``[s0_framing]`` in gates.toml."""

    n_drafts: int
    win_below: float
    n_judges: int
    ratio_min: float
    ratio_max: float
    max_redrafts: int
    target_options: int
    min_options: int
    max_options: int
    spoken_options: bool
    """``options_rule = 2`` (``questions/options.py``). Older runs have no key and aim for three."""

    @classmethod
    def from_config(cls, c: Mapping[str, Any]) -> Settings:
        return cls(
            n_drafts=int(c["n_drafts"]),
            win_below=float(c["win_bias_p_below"]),
            n_judges=int(c["n_judges"]),
            ratio_min=float(c["mirror_ratio_min"]),
            ratio_max=float(c["mirror_ratio_max"]),
            max_redrafts=int(c["max_redrafts"]),
            target_options=int(c["target_options"]),
            min_options=int(c["min_options"]),
            max_options=int(c["max_options"]),
            spoken_options=int(c.get("options_rule", 1)) == 2,
        )


@dataclass(frozen=True)
class _Framed:
    frame: FrameReply
    core: tuple[OptionId, ...]
    cast: CastAssignment
    ratio: float


@dataclass(frozen=True)
class _Round:
    drafts: tuple[Draft, ...]
    votes: tuple[JudgeVote, ...] = ()
    winner: Draft | None = None
    framed: _Framed | None = None
    failure: str = ""
    feedback: str = ""


def lexicon_screen(text: str, banned: Mapping[str, Any]) -> tuple[Decline | None, tuple[str, ...]]:
    """Decline on a party or politician name; otherwise return the election-call hints."""
    hits: dict[DeclineReason, tuple[str, ...]] = {}
    for table, reason in LEXICON_DECLINES.items():
        found = lexicon_hits(text, tuple(config_get(banned, f"{table}.terms", ())))
        if found:
            hits[reason] = found
    if hits:
        reason = next(iter(hits))
        every = tuple(dict.fromkeys(t for found in hits.values() for t in found))
        return Decline(reason=reason, detail=f"lexicon: {', '.join(every)}", lexicon_hits=every), ()
    hints = lexicon_hits(text, tuple(config_get(banned, f"{HINT_TABLE}.terms", ())))
    return None, hints


def core_of(frame: FrameReply) -> tuple[OptionId, ...]:
    """The two core options: as named, or both options of a 2-option frame."""
    if frame.core_options or len(frame.options) != 2:
        return frame.core_options
    return tuple(o.option_id for o in frame.options)


def anchors_for(cast_cfg: Mapping[str, Any], tension: Tension) -> tuple[tuple[str, ...], ...]:
    """The tension's anchor pairs (``[tension.*].anchor`` in cast.toml), first choice first."""
    return tuple(
        tuple(str(c) for c in pair)
        for pair in config_get(cast_cfg, f"tension.{tension.value}.anchor")
    )


def anchor_rule(anchors: tuple[tuple[str, ...], ...]) -> str:
    if len(anchors) == 1:
        return f"- The cast must include {' and '.join(anchors[0])}: they are the anchor pair."
    pairs = " or ".join(" and ".join(pair) for pair in anchors)
    return (
        f"- The cast must include both debaters of one of these pairs: {pairs}. Pick the pair "
        "whose lenses best fit the core options; it is the anchor pair."
    )


def cast_problem(
    sides: Mapping[CharacterId, OptionId],
    option_ids: list[OptionId],
    core: tuple[OptionId, ...],
    anchors: tuple[tuple[str, ...], ...],
    listed: set[str],
) -> str | None:
    names = [str(c) for c in sides]
    if not set(names) <= listed:
        return f"use only the listed debaters: {', '.join(sorted(listed))}"
    if len(names) != len(option_ids):
        return f"cast exactly {len(option_ids)} debaters, one per option, not {len(names)}"
    if sorted(sides.values()) != sorted(option_ids):
        return f"each option needs exactly one debater; the options are: {', '.join(option_ids)}"
    anchor = next((a for a in anchors if set(a) <= set(names)), None)
    if anchor is None:
        return "the cast must include an anchor pair: " + " or ".join("+".join(a) for a in anchors)
    if {sides[CharacterId(c)] for c in anchor} != set(core):
        pair, options = " and ".join(anchor), " and ".join(core)
        return f"the anchor pair {pair} must argue the core options {options}"
    return None


class FramingStage(Stage):
    key = STAGE_KEY
    output_model = S0Framing
    config_keys = ("gates.s0_framing", "banned_terms", "cast", "panel")

    def run(self, ctx: StageContext) -> S0Framing:
        return _Framing(ctx).run()


class _Framing:
    def __init__(self, ctx: StageContext) -> None:
        self.ctx = ctx
        self.cfg = Settings.from_config(ctx.config["gates.s0_framing"])
        self.panel = Panel.from_mapping(ctx.config["panel"])
        self.cast_cfg: Mapping[str, Any] = ctx.config["cast"]
        self.banned: Mapping[str, Any] = ctx.config["banned_terms"]
        self.topic: str = ctx.params.get("raw_text") or ctx.store.read_topic()["raw_text"]
        self.background = _background(ctx.params.get("news"), self.cfg.spoken_options)
        self.max_words = ctx.params.get("max_words")
        self.flags: list[str] = []
        self.gates: list[GateResult] = []
        self.classifiers: tuple[ClassifierVote, ...] = ()
        self.looks: list[OptionsLook] = []
        self.added: tuple[SubQuestionId, ...] = ()

    # --- the stage ----------------------------------------------------------------------------

    def run(self) -> S0Framing:
        decline, hints = lexicon_screen(self.topic, self.banned)
        hit_count = len(decline.lexicon_hits) if decline else 0
        self.gates.append(
            GateResult(name="s0_lexicon", passed=not decline, value=hit_count, threshold=0)
        )
        if decline:
            return self._out(StageStatus.DECLINED, decline=decline)
        decline, failed = self._classify(hints)
        if decline:
            return self._out(StageStatus.DECLINED, decline=decline)
        if failed:
            return self._needs_human(_Round(()), "classifier_failed", 0)
        feedback, last = "", _Round(())
        for redraft in range(self.cfg.max_redrafts + 1):
            last = self._round(redraft, feedback)
            if last.framed is not None and last.winner is not None:
                return self._framed(last, redraft)
            feedback = last.feedback
        return self._needs_human(last, last.failure, self.cfg.max_redrafts)

    def _note_cut(self, exc: StructuredError) -> None:
        """D33c: flag a call cut off by its token cap (``empty_reply:<task>``)."""
        flag = failure_flag(exc)
        if flag is not None and flag not in self.flags:
            self.flags.append(flag)

    # --- step 2: classifiers ------------------------------------------------------------------

    def _classify(self, hints: tuple[str, ...]) -> tuple[Decline | None, bool]:
        votes: list[ClassifierVote] = []
        political: list[tuple[Judge, str, str]] = []
        failed = False
        for judge in classifier_judges(self.panel, self.ctx.store.run_id):
            try:
                vote, reply = classify_political(self.ctx, judge, self.topic, hints, self.flags)
            except StructuredError as exc:
                self._note_cut(exc)
                self.flags.append(f"classifier_failed:{judge.bloc.value}")
                failed = True
                continue
            votes.append(vote)
            if vote.political:
                political.append((judge, reply.kind, reply.reason))
        self.classifiers = tuple(votes)
        self.gates.append(
            GateResult(
                name="s0_classifiers",
                passed=not political and not failed,
                value=len(political),
                threshold=0,
            )
        )
        if not political:
            return None, failed
        judge, kind, reason = political[0]
        decline = Decline(
            reason=KIND_REASON[kind],
            detail=f"{judge.bloc.value} classifier: {reason}".strip(),
        )
        return decline, failed

    # --- steps 3-6: one round -----------------------------------------------------------------

    def _round(self, redraft: int, feedback: str) -> _Round:
        drafts = self._drafts(redraft, feedback)
        eligible = [d for d in drafts if d.bias_p < self.cfg.win_below]
        if not eligible:
            best = min(drafts, key=lambda d: d.bias_p, default=None)
            note = (
                f" The least biased was {best.question!r} (bias_p {best.bias_p:.2f})."
                if best
                else ""
            )
            return _Round(
                drafts,
                failure="bias_above_threshold" if drafts else "no_drafts",
                feedback=f"No draft was neutral enough.{note} Remove every loaded word.",
            )
        winner = min(eligible, key=lambda d: d.bias_p)
        votes, objections = self._judge(winner)
        if sum(v.neutral for v in votes) * 2 <= len(votes):
            return _Round(
                drafts,
                votes,
                winner,
                failure="judges_not_neutral",
                feedback=f"Judges called {winner.question!r} slanted. {objections}",
            )
        try:
            framed = self._frame(winner, redraft, feedback)
        except StructuredError as exc:
            self._note_cut(exc)
            return _Round(
                drafts,
                votes,
                winner,
                failure="framing_rejected",
                feedback=f"Framing {winner.question!r} failed: {exc.errors}",
            )
        return _Round(drafts, votes, winner, framed)

    def _drafts(self, redraft: int, feedback: str) -> tuple[Draft, ...]:
        drafts: list[Draft] = []
        for model in self.panel.writers[: self.cfg.n_drafts]:
            bloc = Bloc(self.panel.bloc_of(model))
            try:
                values = {"topic": self.topic, "feedback": feedback or "none"}
                values |= {
                    "background": self.background,
                    "max_words": self.max_words or QUESTION_WORDS,
                    "spoken": SPOKEN_QUESTION if self.max_words else "",
                }
                question = ask(
                    self.ctx,
                    "s0_draft",
                    values,
                    model,
                    DraftReply,
                    sample_idx=redraft,
                    check=self._too_long if self.max_words else None,
                    retries=1,
                ).question.strip()
                rating = rate_neutrality(
                    self.ctx, rater_for(self.panel, bloc), self.topic, question, self.flags
                )
            except StructuredError as exc:
                self._note_cut(exc)
                self.flags.append(f"draft_failed:{bloc.value}:{redraft}")
                continue
            drafts.append(Draft(bloc=bloc, model_id=model, question=question, bias_p=rating.bias_p))
        return tuple(drafts)

    def _too_long(self, reply: DraftReply) -> str | None:
        if (n := len(reply.question.split())) <= int(self.max_words or QUESTION_WORDS):
            return None
        return f"the question has {n} words, at most {self.max_words}: ask it more simply"

    def _judge(self, winner: Draft) -> tuple[tuple[JudgeVote, ...], str]:
        votes: list[JudgeVote] = []
        objections: list[str] = []
        # one more than needed: asked only when the others disagree
        judges = judges_after(self.panel, winner.bloc, self.cfg.n_judges + 1)
        for n, judge in enumerate(judges):
            if n == self.cfg.n_judges and len({v.neutral for v in votes}) == 1:
                break
            try:
                rating = rate_neutrality(self.ctx, judge, self.topic, winner.question, self.flags)
            except StructuredError as exc:
                self._note_cut(exc)
                self.flags.append(f"judge_failed:{judge.bloc.value}")
                votes.append(judge_vote(judge, None, self.cfg.win_below))
                continue
            vote = judge_vote(judge, rating, self.cfg.win_below)
            votes.append(vote)
            if vote.neutral != rating.neutral:
                # Counted in the S0 flags (``judge_flag_disagrees:*``); the bias_p vote stands.
                self.flags.append(f"judge_flag_disagrees:{judge.bloc.value}")
                log.warning(
                    "s0 judge %s: neutral=%s but bias_p=%s (threshold %s)",
                    judge.model_id,
                    rating.neutral,
                    rating.bias_p,
                    self.cfg.win_below,
                )
            if vote.neutral and not rating.neutral:
                # a judge that says "not neutral" objects, whatever its bias_p.
                vote = vote.model_copy(update={"neutral": False})
                votes[-1] = vote
            if not vote.neutral:
                objections.append(rating.reason)
        return tuple(votes), " ".join(objections)

    def _frame(self, winner: Draft, redraft: int, feedback: str) -> _Framed:
        if self.cfg.spoken_options:
            frame, self.added = checked_frame(
                self.ctx,
                lambda limit, notes: self._write(
                    winner, redraft, f"{feedback} {notes}".strip(), SPOKEN, SpokenFrameReply, limit
                ),
                question=winner.question,
                background=self.background,
                writer=winner.model_id,
                max_options=self.cfg.max_options,
                looks=self.looks,
                flags=self.flags,
            )
        else:
            c = self.cfg
            wording = aim_for_three(c.target_options, c.min_options, c.max_options)
            frame = self._write(winner, redraft, feedback, wording, FrameReply, c.max_options)
        core = core_of(frame)
        cast = self._cast(winner, frame, core, redraft)
        return _Framed(frame, core, cast, mirror_ratio(frame.framing_a, frame.framing_b))

    def _write[F: FrameReply](
        self,
        winner: Draft,
        redraft: int,
        feedback: str,
        wording: Wording,
        reply: type[F],
        max_options: int,
    ) -> F:
        """The winner's model writes the options, framings and sub-questions."""
        cfg = self.cfg
        values = {
            "background": self.background,
            "topic": self.topic,
            "question": winner.question,
            **asdict(wording),
            "feedback": feedback or "none",
        }

        def check(r: F) -> str | None:
            ids = [o.option_id for o in r.options]
            if not cfg.min_options <= len(ids) <= max_options:
                least = cfg.min_options
                count = f"{least} to {max_options}" if max_options > least else f"exactly {least}"
                return f"give {count} options, not {len(ids)}"
            if len(set(ids)) != len(ids):
                return "option ids must be distinct"
            if len(ids) == 2 and not cfg.spoken_options and not r.two_option_reason.strip():
                return (
                    "you gave 2 options: fill two_option_reason with one sentence on why no "
                    f"third option is a distinct policy someone proposes (aim for "
                    f"{cfg.target_options} options when they exist)"
                )
            core = core_of(r)
            if len(set(core)) != 2 or not set(core) <= set(ids):
                return "core_options must name two distinct option ids from options"
            if (problem := third_problem(r, core)) is not None:
                return problem
            if len({q.sub_question_id for q in r.sub_questions}) != len(r.sub_questions):
                return "sub_question ids must be distinct"
            ratio = mirror_ratio(r.framing_a, r.framing_b)
            if not cfg.ratio_min <= ratio <= cfg.ratio_max:
                return (
                    f"framing_a and framing_b differ too much in length (ratio {ratio:.2f}); "
                    f"keep the word counts within {cfg.ratio_min} to {cfg.ratio_max} of each other"
                )
            return None

        return ask(
            self.ctx, "s0_frame", values, winner.model_id, reply, sample_idx=redraft, check=check
        )

    def _cast(
        self, winner: Draft, frame: FrameReply, core: tuple[OptionId, ...], redraft: int
    ) -> CastAssignment:
        anchors = anchors_for(self.cast_cfg, frame.tension)
        # in the order of the enum: a recorded config has its keys sorted, so a replay would differ
        known = config_get(self.cast_cfg, "characters")
        characters = tuple(c.value for c in CharacterId if c.value in known)
        listed = (*anchors[0], *(c for c in characters if c not in anchors[0]))
        option_ids = [o.option_id for o in frame.options]
        people = "\n".join(
            f"- {c}: lens {config_get(self.cast_cfg, f'characters.{c}.lens')}, "
            f"corner {config_get(self.cast_cfg, f'characters.{c}.corner')}"
            for c in listed
        )
        values = {
            "question": winner.question,
            "n_options": len(option_ids),
            "options": "\n".join(f"- {o.option_id}: {o.label}" for o in frame.options),
            "core_options": " and ".join(core),
            "tension": frame.tension.value,
            "characters": people,
            "anchor_rule": anchor_rule(anchors),
        }

        def check(r: CastReply) -> str | None:
            return cast_problem(r.side_assignment, option_ids, core, anchors, set(listed))

        reply = ask(
            self.ctx, "s0_cast", values, winner.model_id, CastReply, sample_idx=redraft, check=check
        )
        return CastAssignment(
            characters=tuple(CharacterId(c) for c in listed if c in reply.side_assignment),
            side_assignment=reply.side_assignment,
            reason=reply.reason,
        )

    # --- output -------------------------------------------------------------------------------

    def _framed(self, rnd: _Round, redrafts: int) -> S0Framing:
        assert rnd.winner is not None and rnd.framed is not None
        frame = rnd.framed.frame
        self._round_gates(rnd)
        return self._out(
            StageStatus.OK,
            question_neutral=rnd.winner.question,
            framing_a=frame.framing_a,
            framing_b=frame.framing_b,
            options=frame.options,
            option_count_reason=self._why_two(frame) if len(frame.options) == 2 else "",
            core_options=rnd.framed.core,
            sub_questions=frame.sub_questions,
            tension=frame.tension,
            cast=rnd.framed.cast,
            involved_states=frame.involved_states,
            banned_entities=frame.banned_entities,
            drafts=rnd.drafts,
            winner_bloc=rnd.winner.bloc,
            judge_votes=rnd.votes,
            mirror_length_ratio=rnd.framed.ratio,
            options_check=self._options_check(self.added),
            redrafts=redrafts,
        )

    def _options_check(self, added: tuple[SubQuestionId, ...] = ()) -> OptionsCheck | None:
        if not self.looks:
            return None
        return OptionsCheck(looks=tuple(self.looks), added_sub_questions=added)

    def _why_two(self, frame: FrameReply) -> str:
        return SPOKEN_ANSWERS if self.cfg.spoken_options else frame.two_option_reason.strip()

    def _needs_human(self, rnd: _Round, reason: str, redrafts: int) -> S0Framing:
        self.flags.append(f"needs_human:{reason}")
        self._round_gates(rnd)
        return self._out(
            StageStatus.NEEDS_HUMAN,
            drafts=rnd.drafts,
            winner_bloc=rnd.winner.bloc if rnd.winner else None,
            judge_votes=rnd.votes,
            options_check=self._options_check(),
            redrafts=redrafts,
        )

    def _round_gates(self, rnd: _Round) -> None:
        cfg = self.cfg
        low = min((d.bias_p for d in rnd.drafts), default=None)
        self.gates.append(
            GateResult(
                name="s0_bias", passed=rnd.winner is not None, value=low, threshold=cfg.win_below
            )
        )
        neutral = sum(v.neutral for v in rnd.votes)
        self.gates.append(
            GateResult(
                name="s0_judges",
                passed=bool(rnd.votes) and neutral == len(rnd.votes) == cfg.n_judges,
                value=neutral,
                threshold=cfg.n_judges,
            )
        )
        ratio = rnd.framed.ratio if rnd.framed else None
        self.gates.append(
            GateResult(
                name="s0_mirror",
                passed=ratio is not None and cfg.ratio_min <= ratio <= cfg.ratio_max,
                value=ratio,
                threshold=f"{cfg.ratio_min}-{cfg.ratio_max}",
            )
        )

    def _out(self, status: StageStatus, **fields: Any) -> S0Framing:
        return S0Framing(
            topic_id=self.ctx.store.run_id,
            status=status,
            gates=tuple(self.gates),
            flags=tuple(self.flags),
            classifier_votes=self.classifiers,
            cost_usd=SERVICE.cost_for(self.ctx),
            **fields,
        )


STAGE = FramingStage()
