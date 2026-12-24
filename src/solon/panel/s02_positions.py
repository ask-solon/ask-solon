"""S2 positions: the strongest honest case for each option, ITT-judged by another bloc.

1. **Writer.** One writer model, chosen by the topic hash (``panel.writer_for``), writes a steelman
   of about 60 words for every option from the same evidence pack, with the same prompt. The reply
   must cite pack evidence, stay inside the word range and name no banned entity (one re-ask).
2. **ITT judge.** A utility model of another bloc scores each steelman 1-5 on how well a sincere
   holder of that view would recognise it. The same judge scores every side.
3. **Rewrite.** An option is rewritten (with the judge's note) when its score is below
   ``itt_min_score``, or more than ``itt_max_side_diff`` below the best side. After
   ``max_rewrites`` rounds an option that is still below the bar leaves the flag ``itt_failed``.

The loaded terms the writer lists are collected for G13. A position that never gets a valid
steelman and a score ends the stage ``failed``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import Field

from solon.core.adapter_mode import LIVE
from solon.core.contracts.common import Bloc, GateResult, StageStatus
from solon.core.contracts.debate import debate_view
from solon.core.contracts.s00_framing import Option, S0Framing
from solon.core.contracts.s01_evidence import S1Evidence
from solon.core.contracts.s02_positions import STAGE_KEY, Position, S2Positions
from solon.core.stage import Stage, StageContext, StageError
from solon.llm import Panel, StructuredError
from solon.llm.judging import SERVICE, Judge, Reply, ask, lexicon_hits, rater_for
from solon.llm.types import CallTimedOut


def params_for(mode: str = LIVE) -> dict[str, str]:
    """The ``params=`` a pipeline passes to ``run_stage``: ``live`` or ``mock`` (manifest label)."""
    return {"mode": mode}


# --- model replies and settings -----------------------------------------------------------------


class SteelmanReply(Reply):
    core_claim: str = Field(min_length=1)
    values: tuple[str, ...] = Field(min_length=1, max_length=4)
    steelman_60w: str = Field(min_length=1)
    evidence_ids: tuple[str, ...] = ()
    loaded_terms: tuple[str, ...] = ()


class IttReply(Reply):
    score: int = Field(ge=1, le=5)
    reason: str = ""
    fix: str = ""


@dataclass(frozen=True)
class Settings:
    """``[s2_positions]`` in gates.toml."""

    itt_min_score: int = 4
    itt_max_side_diff: int = 1
    max_rewrites: int = 2
    steelman_words_min: int = 45
    steelman_words_max: int = 80

    @classmethod
    def from_config(cls, c: Mapping[str, Any]) -> Settings:
        known = cls.__dataclass_fields__
        return cls(**{name: int(c[name]) for name in known if name in c})


@dataclass(frozen=True)
class _Draft:
    """One steelman and the judgement it earned."""

    reply: SteelmanReply
    itt: IttReply

    @property
    def score(self) -> int:
        return self.itt.score

    @property
    def words(self) -> int:
        return len(self.reply.steelman_60w.split())


def words_of(text: str) -> int:
    return len(text.split())


def needs_rewrite(scores: Mapping[str, int], min_score: int, max_diff: int) -> tuple[str, ...]:
    """Option ids below the ITT bar: under ``min_score`` or over ``max_diff`` below the best."""
    if not scores:
        return ()
    best = max(scores.values())
    return tuple(
        oid for oid, score in scores.items() if score < min_score or best - score > max_diff
    )


# --- the stage ----------------------------------------------------------------------------------


class PositionsStage(Stage):
    key = STAGE_KEY
    output_model = S2Positions
    upstream = ("s00_framing", "s01_evidence")
    config_keys = ("gates.s2_positions", "gates.llm_guard", "panel")  # reasoning room

    def run(self, ctx: StageContext) -> S2Positions:
        return _Positions(ctx).run()


class _Positions:
    def __init__(self, ctx: StageContext) -> None:
        self.ctx = ctx
        self.cfg = Settings.from_config(ctx.config["gates.s2_positions"])
        self.topic_id = ctx.store.run_id
        s1 = ctx.upstream_model("s01_evidence", S1Evidence)
        s0 = debate_view(ctx.upstream_model("s00_framing", S0Framing), s1)  # only debated options
        if s0.status is not StageStatus.OK or not s0.question_neutral or not s0.options:
            raise StageError("S2 needs a framed question from S0 (status ok, with options)")
        if s1.status is not StageStatus.OK or not s1.items:
            raise StageError("S2 needs an evidence pack from S1 (status ok, with items)")
        self.s0, self.s1 = s0, s1
        self.evidence_ids = frozenset(i.evidence_id for i in s1.items)
        panel = Panel.from_mapping(ctx.config["panel"])
        self.writer = panel.writer_for(self.topic_id)
        self.writer_bloc = Bloc(panel.bloc_of(self.writer))
        self.judge: Judge = rater_for(panel, self.writer_bloc)
        self.drafts: dict[str, _Draft] = {}
        self.feedback: dict[str, str] = {}
        self.flags: list[str] = []

    def run(self) -> S2Positions:
        options = {o.option_id: o for o in self.s0.options}
        pending: tuple[str, ...] = tuple(options)
        rewrites = 0
        for attempt in range(self.cfg.max_rewrites + 1):
            for oid in pending:
                self._attempt(options[oid], attempt)
            missing = [oid for oid in options if oid not in self.drafts]
            pending = tuple(dict.fromkeys([*missing, *self._below_bar()]))
            if not pending or attempt == self.cfg.max_rewrites:
                break
            rewrites += 1
        missing = [oid for oid in options if oid not in self.drafts]
        if missing:
            return self._failed(missing, rewrites)
        positions = tuple(self._position(o) for o in self.s0.options)
        failing = self._below_bar()
        if failing:
            self.flags.append("itt_failed")
        return S2Positions(
            topic_id=self.topic_id,
            status=StageStatus.OK,
            gates=self._gates(),
            flags=tuple(dict.fromkeys(self.flags)),
            cost_usd=SERVICE.cost_for(self.ctx),
            positions=positions,
            loaded_terms=self._loaded_terms(),
            rewrites=rewrites,
        )

    # --- steps --------------------------------------------------------------------------------

    def _attempt(self, option: Option, attempt: int) -> None:
        oid = option.option_id
        previous = self.drafts.get(oid)
        try:
            reply = self._write(option, attempt, previous)
        except (StructuredError, CallTimedOut) as exc:  # a timeout fails the step cleanly
            self.flags.append(f"steelman_failed:{oid}")
            errors = exc.errors if isinstance(exc, StructuredError) else "the call timed out"
            self.feedback[oid] = f"the last reply was unusable: {errors}"
            return
        try:
            itt = ask(
                self.ctx,
                "s2_itt",
                {
                    "question": self.s0.question_neutral,
                    "option_id": oid,
                    "option_label": option.label,
                    "steelman": reply.steelman_60w,
                },
                self.judge.model_id,
                IttReply,
                sample_idx=attempt,
            )
        except (StructuredError, CallTimedOut):
            self.flags.append(f"itt_judge_failed:{oid}")
            return
        draft = _Draft(reply, itt)
        self.feedback[oid] = " ".join(p for p in (itt.reason, itt.fix) if p) or "none"
        if previous is None or draft.score >= previous.score:
            self.drafts[oid] = draft

    def _write(self, option: Option, attempt: int, previous: _Draft | None) -> SteelmanReply:
        oid = option.option_id
        others = "; ".join(
            f"{o.option_id}: {o.label}" for o in self.s0.options if o.option_id != oid
        )
        return ask(
            self.ctx,
            "s2_steelman",
            {
                "question": self.s0.question_neutral,
                "option_id": oid,
                "option_label": option.label,
                "option_description": option.description or option.label,
                "others": others or "none",
                "pack": self.s1.pack_text,
                "words_min": self.cfg.steelman_words_min,
                "words_max": self.cfg.steelman_words_max,
                "previous": previous.reply.steelman_60w if previous else "none",
                "feedback": self.feedback.get(oid, "none"),
            },
            self.writer,
            SteelmanReply,
            sample_idx=attempt,
            check=lambda r: self._check_steelman(r, oid),
        )

    def _opposing(self, option_id: str) -> frozenset[str]:
        """Pack items whose S1 finding opposes the option: never cited as its evidence ()."""
        return frozenset(
            i.evidence_id for i in self.s1.items if i.option_stances.get(option_id) == "opposes"
        )

    def _favouring(self, option_id: str) -> tuple[str, ...]:
        """Linked pack items whose S1 finding supports the option, heaviest first."""
        found = [
            i for i in self.s1.items if i.doi_url and i.option_stances.get(option_id) == "supports"
        ]
        return tuple(i.evidence_id for i in sorted(found, key=lambda i: (-i.weight, i.evidence_id)))

    def _stance_problem(self, option_id: str, cited: set[str]) -> str | None:
        """Ids that oppose the option are dropped; at least one id must support it when S1 has one
        that does (so S6 never has to call the side's evidence thin while the pack favours it)."""
        kept = cited - self._opposing(option_id)
        favouring = self._favouring(option_id)
        if favouring and not kept & set(favouring):
            return (
                "evidence_ids must include at least one item whose finding supports this "
                f"option; cite one of: {', '.join(favouring[:5])}"
            )
        if not kept:
            return "every cited id opposes this option; cite items that do not"
        return None

    def _check_steelman(self, reply: SteelmanReply, option_id: str = "") -> str | None:
        lo, hi = self.cfg.steelman_words_min, self.cfg.steelman_words_max
        n = words_of(reply.steelman_60w)
        if not lo <= n <= hi:
            return f"steelman_60w has {n} words; it must have between {lo} and {hi}"
        cited = set(reply.evidence_ids)
        if not cited:
            return "evidence_ids is empty; cite at least one id from the pack"
        if not cited <= self.evidence_ids:
            return f"evidence_ids not in the pack: {sorted(cited - self.evidence_ids)}"
        if problem := self._stance_problem(option_id, cited):
            return problem
        hits = lexicon_hits(reply.steelman_60w, self.s0.banned_entities)
        if hits:
            return f"steelman names banned entities: {', '.join(hits)}"
        return None

    # --- results ------------------------------------------------------------------------------

    def _scores(self) -> dict[str, int]:
        return {oid: d.score for oid, d in self.drafts.items()}

    def _below_bar(self) -> tuple[str, ...]:
        return needs_rewrite(self._scores(), self.cfg.itt_min_score, self.cfg.itt_max_side_diff)

    def _position(self, option: Option) -> Position:
        draft = self.drafts[option.option_id]
        r = draft.reply
        opposing = self._opposing(option.option_id)
        return Position(
            option_id=option.option_id,
            core_claim=r.core_claim,
            values=r.values,
            steelman_60w=r.steelman_60w,
            evidence_ids=tuple(e for e in dict.fromkeys(r.evidence_ids) if e not in opposing),
            writer_bloc=self.writer_bloc,
            writer_model=self.writer,
            itt_score=draft.score,
            itt_judge_model=self.judge.model_id,
            itt_judge_bloc=self.judge.bloc,
        )

    def _loaded_terms(self) -> tuple[str, ...]:
        seen: dict[str, str] = {}
        for option in self.s0.options:
            for term in self.drafts[option.option_id].reply.loaded_terms:
                clean = term.strip()
                if clean:
                    seen.setdefault(clean.lower(), clean)
        return tuple(seen.values())

    def _gates(self) -> tuple[GateResult, ...]:
        scores = list(self._scores().values())
        words = [d.words for d in self.drafts.values()]
        cfg = self.cfg
        return (
            GateResult(
                name="s2_itt_min",
                passed=min(scores) >= cfg.itt_min_score,
                value=min(scores),
                threshold=cfg.itt_min_score,
            ),
            GateResult(
                name="s2_itt_side_diff",
                passed=max(scores) - min(scores) <= cfg.itt_max_side_diff,
                value=max(scores) - min(scores),
                threshold=cfg.itt_max_side_diff,
            ),
            GateResult(
                name="s2_steelman_words",
                passed=all(cfg.steelman_words_min <= w <= cfg.steelman_words_max for w in words),
                value=f"{min(words)}-{max(words)}",
                threshold=f"{cfg.steelman_words_min}-{cfg.steelman_words_max}",
            ),
        )

    def _failed(self, missing: Sequence[str], rewrites: int) -> S2Positions:
        flags = [*self.flags, *(f"no_position:{oid}" for oid in missing)]
        return S2Positions(
            topic_id=self.topic_id,
            status=StageStatus.FAILED,
            flags=tuple(dict.fromkeys(flags)),
            cost_usd=SERVICE.cost_for(self.ctx),
            rewrites=rewrites,
        )


STAGE = PositionsStage()
