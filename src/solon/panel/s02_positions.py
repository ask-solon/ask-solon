"""S2 positions: the strongest honest case for each option, ITT-judged by another bloc.

1. **Writer.** One writer model, chosen by the topic hash (``panel.writer_for``), writes a steelman
   of about 60 words for every option from the same evidence pack, with the same prompt. The reply
   must cite pack evidence, stay inside the word range and name no banned entity (one re-ask).
2. **ITT judge.** A utility model of another bloc scores each steelman 1-5 on how well a sincere
   holder of that view would recognise it. The same judge scores every side.
3. **Rewrite.** An option is rewritten (with the judge's note) when its score is below
   ``itt_min_score``, or more than ``itt_max_side_diff`` below the best side. After
   ``max_rewrites`` rounds an option that is still below the bar leaves the flag ``itt_failed``.

When S1 kept the arguments each side makes (``S1Evidence.arguments``), a case has to make every
kept argument of its option. The writer names their ids and code checks them; the judge names the
ones it does not find in the text, and then the case is written again. An argument still missing
after ``max_rewrites`` leaves the flag ``argument_missing:<option>:<id>``.

The loaded terms the writer lists are collected for G13. A position that never gets a valid
steelman and a score ends the stage ``failed``.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import Field

from solon.core.adapter_mode import LIVE
from solon.core.contracts.common import Bloc, GateResult, StageStatus
from solon.core.contracts.debate import debate_view
from solon.core.contracts.s00_framing import Option, S0Framing
from solon.core.contracts.s01_evidence import Argument, S1Evidence
from solon.core.contracts.s02_positions import STAGE_KEY, Position, S2Positions
from solon.core.contracts.topic import Grade
from solon.core.ids import PackId
from solon.core.stage import Stage, StageContext, StageError
from solon.core.store import RunStore
from solon.llm import Panel, StructuredError
from solon.llm.judging import SERVICE, Judge, Reply, ask, lexicon_hits, rater_for
from solon.llm.panel import vendor_of
from solon.llm.prompts import PLAIN_RULE
from solon.llm.types import CallTimedOut
from solon.panel.certainty_words import (
    JUDGE_OTHER,
    LOOSE_NOTE,
    OTHER,
    added_fact,
    listed,
    loose_findings,
    not_backed,
    too_sure,
)
from solon.panel.certainty_words import NOTE as SURE_NOTE
from solon.panel.certainty_words import PLAIN as SURE_PLAIN
from solon.panel.certainty_words import RULE as SURE_RULE

STOPPED = "S2 stops after"


def params_for(mode: str = LIVE, store: RunStore | None = None) -> dict[str, Any]:
    """The ``params=`` a pipeline passes to ``run_stage``: ``live`` or ``mock`` (manifest label),
    and ``after_stop`` once S2 has stopped on a text (``strict_text``). Every reply is stored by its
    request, so without it the next run would read the same replies and stop again."""
    stop = _last_stop(store) if store is not None else 0
    return {"mode": mode, "after_stop": stop} if stop else {"mode": mode}


def _last_stop(store: RunStore) -> int:
    """The attempt that ended in the stop. Later runs keep it, so a good S2 is not asked again."""
    record = store.record(STAGE_KEY)
    last = record.last_failure or record
    if STOPPED in (last.error or ""):
        return last.attempt
    try:
        return int(store.read_stage_input(STAGE_KEY)["params"].get("after_stop", 0))
    except (OSError, KeyError, ValueError):
        return 0


# --- model replies and settings -----------------------------------------------------------------


class SteelmanReply(Reply):
    core_claim: str = Field(min_length=1)
    values: tuple[str, ...] = Field(min_length=1, max_length=4)
    steelman_60w: str = Field(min_length=1)
    evidence_ids: tuple[PackId, ...] = ()
    loaded_terms: tuple[str, ...] = ()


class CitedSteelmanReply(SteelmanReply):
    """The same reply, with a source required in the schema the model gets, as ``_check_steelman``
    does. While the schema called ``evidence_ids`` optional, DeepSeek left it out in 5 of 21 first
    replies and 3 of 6 re-asks, and a question stopped (2026-12-24)."""

    evidence_ids: tuple[PackId, ...] = Field(min_length=1)


class ArguedSteelmanReply(CitedSteelmanReply):
    """With the ids of the arguments the case makes."""

    arguments: tuple[PackId, ...] = Field(min_length=1)


class IttReply(Reply):
    score: int = Field(ge=1, le=5)
    reason: str = ""
    fix: str = ""


class MadeArgument(Reply):
    argument: PackId
    words: str


class ArguedIttReply(IttReply):
    made: tuple[MadeArgument, ...]


WORDS_MIN = 4
"""Fewer words copied from a case do not show that it makes an argument (3 in runs recorded
without ``plain_words``)."""


def not_made(
    kept: Sequence[Argument], made: Sequence[MadeArgument], text: str, *, plain: bool = True
) -> list[Argument]:
    """The arguments for which the judge copied no words of ``text``. Until 2026-12-24 the judge
    only named what was missing, and passed a case without one of its three arguments. With
    ``plain`` the same words for two arguments show neither."""

    def loose(said: str) -> str:
        return f" {' '.join(re.findall(r'[^\W_]+', said.casefold()))} "

    least = WORDS_MIN if plain else 3
    shown = {
        (m.argument, loose(m.words))
        for m in made
        if len(loose(m.words).split()) >= least and loose(m.words) in loose(text)
    }
    times = Counter(words for _, words in shown)
    found = {argument for argument, words in shown if times[words] == 1 or not plain}
    return [a for a in kept if a.argument_id not in found]


WRITER_RULE = """
Arguments. These are the ones that supporters of this option make most often, strongest first. Make
every one of them in steelman_60w, in words a supporter would say aloud:
$listed
Where the pack has a study that confirms an argument, say it as strongly as the certainty allows.
Where it has none, say it as what supporters expect or fear ("we expect", "we fear"), not as a
finding. That is enough: add no sentence about how weak the evidence is, and give nothing away to
the other side, because a supporter would do neither. An argument about what is right needs no
source: say it as a principle, in full, and do not turn it into a claim about effects.
"""
WRITER_FIELD = """
- arguments: the ids of the arguments above that steelman_60w makes (all of them)."""
JUDGE_RULE = """
Supporters of this view make these arguments most often:
$listed
made: one entry for each of these arguments, with its id and the words of the statement that make
it. Copy the words exactly from the statement, at least $least in a row. An argument counts as made
when the statement gives the same reason in other words, not when it only touches the topic. When
the statement does not make an argument, leave its words empty.
"""

LEAST = {True: "four", False: "three"}
OWN_WORDS = """Give every argument words of its own: the same words for two arguments count
for neither.
"""
MADE_JSON = ', "made": [{"argument": "k01", "words": "words copied from the statement"}]'


def _listed(kept: Sequence[Argument]) -> str:
    return "\n".join(f"- {a.argument_id}: {a.text}" for a in kept)


@dataclass(frozen=True)
class Settings:
    """``[s2_positions]`` in gates.toml."""

    itt_min_score: int = 4
    itt_max_side_diff: int = 1
    max_rewrites: int = 2
    steelman_words_min: int = 45
    steelman_words_max: int = 80
    require_sources: int = 0
    """1: ``CitedSteelmanReply``. Runs recorded before 2026-12-24 lack the key."""
    plain_words: int = 0
    """1: a case does not exaggerate, and the judge shows each argument with at least four words of
    its own. Runs recorded before 2026-12-24 lack the key."""
    certainty_words: int = 0
    """1: each argument is said no more surely than its studies are (``certainty_words.py``). Runs
    recorded before 2026-12-24 lack the key."""
    strict_text: int = 0
    """1: a text names no id of the pack, a writer of another company takes over after two refused
    drafts, and a text that still misses an argument or adds a fact stops the stage. Runs recorded
    before 2026-12-25 lack the key."""

    @classmethod
    def from_config(cls, c: Mapping[str, Any]) -> Settings:
        known = cls.__dataclass_fields__
        return cls(**{name: int(c[name]) for name in known if name in c})


@dataclass(frozen=True)
class _Draft:
    """One steelman and the judgement it earned."""

    reply: SteelmanReply
    itt: IttReply
    missing: tuple[str, ...] = ()
    """Ids of the option's arguments that the judge shows no words for (``not_made``)."""
    sure: tuple[str, ...] = ()
    """Ids of the arguments said more surely than their studies are (``too_sure``),
    ``other_finding`` when the text says that studies show something else (``loose_findings``), and
    ``other_fact`` when the judge copied a fact that is none of the arguments (``added_fact``)."""
    writer: str = ""

    @property
    def score(self) -> int:
        return self.itt.score

    @property
    def words(self) -> int:
        return len(self.reply.steelman_60w.split())

    @property
    def broken(self) -> bool:
        """It leaves out an argument or adds a fact: ``strict_text`` does not let it go on."""
        return bool(self.missing) or "other_fact" in self.sure

    def rank(self, min_score: int, strict: bool = False) -> tuple[bool, bool, int, int]:
        """Higher is better: with ``strict`` one that may go on, then over the bar, then the most
        arguments, then the score."""
        whole = not (strict and self.broken)
        return whole, self.score >= min_score, -len(self.missing) - len(self.sure), self.score


SECOND_WRITER_FROM = 2
"""The number of refused drafts after which a writer of another company takes over. All texts that
were still refused in two batches came from one writer (2026-12-25)."""
PACK_ID = re.compile(r"\b[ekvc]\d{2,3}\b")
"""Ids that a listener cannot know: a study, an argument, a source."""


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
        self.asked = int(ctx.params.get("after_stop", 0)) * (self.cfg.max_rewrites + 1)
        """The number of the first draft: another number is another request."""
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
        self.panel = panel
        self.second = self._second_writer() if self.cfg.strict_text else self.writer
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
            lacking = [oid for oid, d in self.drafts.items() if d.missing or d.sure]
            pending = tuple(dict.fromkeys([*missing, *self._below_bar(), *lacking]))
            if not pending or attempt == self.cfg.max_rewrites:
                break
            rewrites += 1
        missing = [oid for oid in options if oid not in self.drafts]
        if missing:
            return self._failed(missing, rewrites)
        if self.cfg.strict_text and (broken := self._broken()):
            raise StageError(f"{STOPPED} {rewrites} rewrites: {'; '.join(broken)}")
        positions = tuple(self._position(o) for o in self.s0.options)
        failing = self._below_bar()
        if failing:
            self.flags.append("itt_failed")
        self.flags += [f"argument_missing:{o}:{i}" for o in options for i in self.drafts[o].missing]
        self.flags += [f"argument_too_sure:{o}:{i}" for o in options for i in self.drafts[o].sure]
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

    def _second_writer(self) -> str:
        """The next writer in the rotation of a company that neither wrote nor judges here. The
        judge stays, so it may not come from the judge's region either."""
        pool = self.panel.writers
        at = pool.index(self.writer)
        used = {vendor_of(self.writer), vendor_of(self.judge.model_id)}
        for model in (*pool[at + 1 :], *pool[:at]):
            if vendor_of(model) not in used and self.panel.bloc_of(model) != self.judge.bloc:
                return model
        return self.writer

    def _broken(self) -> list[str]:
        """What a text may not go on with, said per option."""
        out = []
        for oid, draft in self.drafts.items():
            if draft.missing:
                out.append(f"the text for {oid} leaves out {', '.join(draft.missing)}")
            if "other_fact" in draft.sure:
                out.append(f"the text for {oid} adds a fact that is none of its arguments")
        return out

    def _attempt(self, option: Option, attempt: int) -> None:
        oid = option.option_id
        kept = self._arguments(oid)
        previous = self.drafts.get(oid)
        writer = self.second if attempt >= SECOND_WRITER_FROM else self.writer
        try:
            reply = self._write(option, attempt, previous, writer)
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
                    "argument_rule": self._judge_rule(kept) if kept else "",
                    "argument_json": MADE_JSON if kept else "",
                },
                self.judge.model_id,
                ArguedIttReply if kept else IttReply,
                sample_idx=self.asked + attempt,
            )
        except (StructuredError, CallTimedOut):
            self.flags.append(f"itt_judge_failed:{oid}")
            return
        made = itt.made if isinstance(itt, ArguedIttReply) else ()
        words = {m.argument: m.words for m in made if m.words.strip()}
        if self.cfg.certainty_words:
            made = tuple(m for m in made if m.argument != OTHER)
        plain = bool(self.cfg.plain_words)
        lost = not_made(kept, made, reply.steelman_60w, plain=plain)
        sure: list[Argument] = []
        loose: list[str] = []
        fact = ""
        if self.cfg.certainty_words:
            studies = self._certainty(), not_backed(self.s1.claims)
            found = [a for a in kept if a not in lost]
            sure = too_sure(found, words, reply.steelman_60w, *studies)
            loose = loose_findings(kept, words, reply.steelman_60w, *studies)
            fact = added_fact(words, reply.steelman_60w)
        draft = _Draft(
            reply,
            itt,
            tuple(a.argument_id or "" for a in lost),
            (
                *(a.argument_id or "" for a in sure),
                *(["other_finding"] if loose else []),
                *(["other_fact"] if fact else []),
            ),
            writer,
        )
        note = f"These arguments are missing from the text: {_listed(lost)}" if lost else ""
        if lost and plain:
            note += "\nGive each argument words of its own."
        if sure:
            note += f"\n{SURE_NOTE}: {self._told(sure)}"
        if loose or fact:
            note += f"\n{LOOSE_NOTE}: {' '.join([*loose, fact]).strip()}"
        bar = self.cfg.itt_min_score
        advice = (itt.reason, itt.fix)
        if (sure or loose or fact) and itt.score >= bar:
            advice = ()  # of a good case the judge asked "name the specific research" (2026-12-25)
        self.feedback[oid] = " ".join(p for p in (*advice, note) if p) or "none"
        strict = bool(self.cfg.strict_text)
        if previous is None or draft.rank(bar, strict) >= previous.rank(bar, strict):
            self.drafts[oid] = draft

    def _judge_rule(self, kept: Sequence[Argument]) -> str:
        plain = bool(self.cfg.plain_words)
        rule = JUDGE_RULE.replace("$listed", _listed(kept)).replace("$least", LEAST[plain])
        rule = rule + OWN_WORDS if plain else rule
        return rule + JUDGE_OTHER if self.cfg.certainty_words else rule

    def _certainty(self) -> dict[str, Grade | None]:
        return {c.claim_id: c.certainty for c in self.s1.claims}

    def _writer_rule(self, kept: Sequence[Argument]) -> str:
        if not self.cfg.certainty_words:
            return WRITER_RULE.replace("$listed", _listed(kept))
        return WRITER_RULE.replace("$listed", self._told(kept)) + SURE_RULE

    def _told(self, arguments: Sequence[Argument]) -> str:
        return listed(arguments, self._certainty(), not_backed(self.s1.claims))

    def _write(
        self, option: Option, attempt: int, previous: _Draft | None, writer: str
    ) -> SteelmanReply:
        oid = option.option_id
        plain = SURE_PLAIN if self.cfg.certainty_words else PLAIN_RULE
        kept = self._arguments(oid)
        cited = CitedSteelmanReply if self.cfg.require_sources else SteelmanReply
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
                "argument_rule": self._writer_rule(kept) if kept else "",
                "plain_rule": plain if self.cfg.plain_words else "",
                "argument_field": WRITER_FIELD if kept else "",
                "argument_json": ', "arguments": ["k01"]' if kept else "",
            },
            writer,
            ArguedSteelmanReply if kept else cited,
            sample_idx=self.asked + attempt,
            check=lambda r: self._check_steelman(r, oid),
        )

    def _arguments(self, option_id: str) -> tuple[Argument, ...]:
        return self.s1.arguments.kept(option_id) if self.s1.arguments is not None else ()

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
        if isinstance(reply, ArguedSteelmanReply):
            need = {a.argument_id for a in self._arguments(option_id)}
            if lost := sorted(str(i) for i in need - set(reply.arguments)):
                return f"steelman_60w must make every argument of this option; missing: {lost}"
        text = f"{reply.core_claim} {reply.steelman_60w}"
        if self.cfg.strict_text and (named := sorted(set(PACK_ID.findall(text)))):
            return f"the text names ids of the pack: {named}; say it in words, without any id"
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
            writer_bloc=Bloc(self.panel.bloc_of(draft.writer)),
            writer_model=draft.writer,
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
