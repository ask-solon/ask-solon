"""S1 claim planning and the orphan check, as a mixin of the S1 run (``stages/s01_evidence``).

The claim plan (cache or one ``s1_outcomes`` call; coverage and the claim budget,
``claims_per_option``, checked with one re-ask; D19b over-cap claims trimmed in code; a plan
that still has problems after the re-ask is kept soft, never dropped; cache key on the
topic's stable identity, plus the prompt version and the reply schema), and the orphan
check: a re-plan when the orphans share an option stance, else a re-tag of the orphans against
the claims on the outcome they serve; both re-tags go through the cross-vendor re-check, and the
per-claim pool is recomputed after them."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from solon.core.adapter_mode import LIVE
from solon.core.contracts.s00_framing import S0Framing
from solon.core.contracts.s01_evidence import Arguments
from solon.core.contracts.topic import Criterion
from solon.core.ids import question_number
from solon.core.stage import StageContext, StageError
from solon.evidence.arguments import claim_plan, named_arguments
from solon.evidence.claim_budget import Problem
from solon.evidence.claim_cache import CACHE_ENV as CLAIM_CACHE_ENV
from solon.evidence.claim_cache import PIN_ENV as CLAIMS_PIN_ENV
from solon.evidence.claim_cache import ClaimCache, ClaimPlan, frame_hash
from solon.evidence.claim_cache import default_dir as claim_cache_dir
from solon.evidence.claim_cache import pinned as claims_pinned
from solon.evidence.claim_cache import plan_of as claim_plan_of
from solon.evidence.claim_checks import Failed
from solon.evidence.claim_coverage import ClaimFrame, option_line
from solon.evidence.claim_orphans import (
    merged,
    needs_replan,
    orphan_context,
    orphans_of,
    repooled,
    retag_groups,
    retag_refs,
)
from solon.evidence.claims_check import second_look
from solon.evidence.claims_reask import Asked, reask_again, second_turns
from solon.evidence.grading import Graded, Scored
from solon.evidence.outcomes import Claim, ClaimsReply, Outcome, checked, renamed
from solon.evidence.prep import PrepRoster, prep_roster
from solon.evidence.settings import Settings
from solon.evidence.stance_check import ScreenRoster, recheck, screen_pass
from solon.llm import Panel, StructuredError
from solon.llm.judging import Judge, ask_utility
from solon.llm.structured import failure_flag


def soft_kept(
    seen: Sequence[tuple[ClaimsReply, tuple[Problem, ...]]],
) -> tuple[ClaimsReply, tuple[str, ...]]:
    """the reply with the fewest problems (a tie goes to the later one, the re-ask) and its
    problem codes, each once."""
    reply, problems = min(reversed(seen), key=lambda pair: len(pair[1]))
    return reply, tuple(dict.fromkeys(p.code for p in problems))


class ClaimsPlanning:
    ctx: StageContext
    cfg: Settings
    s0: S0Framing
    question: str
    topic_id: str
    mode: str
    helper: Judge
    planner: Judge
    prep: PrepRoster | None = None
    roster: ScreenRoster
    graders: tuple[Judge, ...]
    grade_tiebreaker: Judge | None
    flags: list[str]
    status_quo: str | None
    claims_replanned: bool
    arguments: Arguments | None = None
    dropped_claims: tuple[Failed, ...] = ()
    search_outcomes: tuple[tuple[str, str], ...]

    def _share_roles(self, panel: Panel) -> None:
        """``prep_check``: every S1 role from one roster, instead of the fixed planner and the
        date-hashed helper, screeners and graders."""
        n = self.cfg.n_graders
        prep = prep_roster(panel, self.topic_id, self.cfg.claim_writers)
        self.prep, self.planner, self.helper = prep, prep.claims.writer, prep.stats
        self.roster, self.graders = prep.screen, prep.graders[:n]
        self.grade_tiebreaker = next(iter(prep.graders[n:]), None)

    def _plan_claims(self) -> tuple[list[Outcome], list[Claim]]:
        """Outcomes plus the claims of every option (one per sub-question outcome, up to
        ``claims_per_option``), anchored on the outcome list (): from the topic's claim cache
        when it holds a valid entry (, flag ``claims_cached``, no model call), else one
        ``s1_outcomes`` call per topic.

        On failure the flag ``claims_failed`` is set and the run carries on without claims
        (rank-only keep, legacy option grades, no claim gate)."""
        option_ids = [o.option_id for o in self.s0.options]
        cache = self._claim_cache()
        frame = frame_hash(self.s0)
        plan = self._pinned_plan(option_ids)
        if plan is not None:
            plan = self._checked(plan)  # nobody wrote it today, but a company still checks it
        elif self.prep is not None and self.cfg.argument_writers:
            plan = self._argued_plan(self.prep)
        if plan is None and cache is not None:
            plan = cache.load(self.topic_id, option_ids, frame)
            if plan is not None:
                self.flags.append("claims_cached")
        if plan is None:
            plan = self._new_plan("")
            if plan is None and self.prep is not None:
                raise StageError(f"S1 claims: no usable plan from {self.planner.model_id}")
            if plan is None:
                self.flags.append("claims_failed")
                return [], []
            if cache is not None and not plan.soft:
                cache.save(self.topic_id, plan, frame)
        self.status_quo = plan.status_quo
        self.claims_replanned = plan.replanned
        self.search_outcomes = plan.search
        return list(plan.outcomes), list(plan.claims)

    def _argued_plan(self, prep: PrepRoster) -> ClaimPlan:
        """The claims are the fact arguments of each side (``arguments``). They are not planned
        again when strong studies fit none: a study must not change what people argue."""
        turn = question_number(self.topic_id) % 2  # whose list goes first when two places tie
        writers = (*self.cfg.argument_writers[turn:], *self.cfg.argument_writers[:turn])
        self.arguments = named_arguments(
            self.ctx, writers, self.s0, self.flags, plain=self.cfg.plain_words
        )
        plan = claim_plan(
            self.ctx,
            prep.claims,
            self.s0,
            self.arguments,
            self.flags,
            studies=self.cfg.argument_studies,
        )
        return replace(plan, replanned=True)

    def _new_plan(self, context: str) -> ClaimPlan | None:
        """``_ask_claims``, then another company's additions (``claims_check``, ``prep_check``)."""
        plan = self._ask_claims(context)
        return plan if plan is None else self._checked(plan)

    def _checked(self, plan: ClaimPlan) -> ClaimPlan:
        if self.prep is None:
            return plan
        return second_look(self.ctx, plan, self.prep.claims, self.s0, self.flags)

    def _ask_claims(self, context: str) -> ClaimPlan | None:
        """One ``s1_outcomes`` call (a failed check, anchor, coverage, budget or 
        code check, is re-asked once inside ``ask``; once more, ``claims_reask_2``, after a hard
        error, ). Over-cap claims are trimmed in S0 order (D19b, , ``claims_trimmed:<n>``).

        fail soft: when the re-asks still have problems, the better of the replies that parse
        into a plan is kept (fewest problems, a tie goes to the later reply), flagged
        ``claims_anchor_soft:<codes>``, minus its claims that fail a code check
        (``claim_dropped:<code>:<option>/<key>``, a stated gap). ``None`` (``claims_failed``)
        only when no reply parses into a plan."""
        s0 = self.s0
        frame = ClaimFrame.of(s0)
        option_ids = [o.option_id for o in s0.options]
        sub_ids = [q.sub_question_id for q in s0.sub_questions]
        cap = self.cfg.claims_per_option
        values = {
            "question": self.question,
            "options": "\n".join(option_line(o) for o in s0.options),
            "sub_questions": "\n".join(
                f"- {q.sub_question_id}: {q.text}" for q in s0.sub_questions
            ),
            "criteria": ", ".join(c.value for c in Criterion),
            "context": context,
            "claims_per_option": str(cap),
        }
        seen: list[tuple[ClaimsReply, tuple[Problem, ...]]] = []
        asked: list[Asked] = []

        def check(r: ClaimsReply) -> str | None:
            hard, soft = checked(r, option_ids, sub_ids, frame, cap)
            if hard is None:
                seen.append((r, soft))
            problem = hard or "; ".join(p.message for p in soft) or None
            asked.append(Asked(r.model_dump_json(), problem or "", hard is not None))
            return problem

        codes: tuple[str, ...] = ()
        try:
            reply = ask_utility(
                self.ctx,
                "s1_outcomes",
                values,
                self.planner.model_id,
                ClaimsReply,
                flags=self.flags,
                check=check,
                exclude_vendors=self.prep.claims.writer_excludes if self.prep else (),
            )
        except StructuredError as exc:
            cut = failure_flag(exc)
            if cut is not None and cut not in self.flags:
                self.flags.append(cut)
            turns = second_turns(asked, exc)
            again = None
            if turns is not None:
                self.flags.append("claims_reask_2")
                again = reask_again(self.ctx, values, self.planner.model_id, turns, check)
            if again is not None:
                reply = again
            elif not seen:
                return None
            else:
                reply, codes = soft_kept(seen)
                self.flags.append("claims_anchor_soft:" + ",".join(codes))
        plan = claim_plan_of(reply, option_ids, cap, frame, drop=bool(codes))
        plan = replace(plan, soft=codes)
        self.flags += plan.dropped
        self.dropped_claims = (*self.dropped_claims, *plan.lost)
        if plan.truncated:
            self.flags.append(f"outcomes_truncated:{plan.truncated}")
        if plan.trimmed:
            self.flags.append(f"claims_trimmed:{plan.trimmed}")
        return plan

    def _pinned_plan(self, option_ids: Sequence[str]) -> ClaimPlan | None:
        """A reviewed plan from ``SOLON_CLAIMS_PLAN_DIR`` (flag ``claims_pinned``): no
        ``s1_outcomes`` call and no orphan re-plan. A set directory with no usable plan for the
        topic flags ``claims_pin_missing`` and the run plans as usual."""
        root = os.environ.get(CLAIMS_PIN_ENV)
        if not root:
            return None
        subs = [q.sub_question_id for q in self.s0.sub_questions]
        plan = claims_pinned(Path(root).expanduser(), self.topic_id, option_ids, subs)
        self.flags.append("claims_pinned" if plan is not None else "claims_pin_missing")
        return plan

    def _claim_cache(self) -> ClaimCache | None:
        """The claim cache: live runs, or any run when ``SOLON_CLAIM_CACHE_DIR`` is set (a mock
        plan must never land in the default cache). Not with ``prep_check``: a stored plan does
        not say who wrote and checked it, and the LLM cache makes asking again free."""
        if self.prep is not None:
            return None
        if not self.cfg.claim_cache or (self.mode != LIVE and CLAIM_CACHE_ENV not in os.environ):
            return None
        return ClaimCache(claim_cache_dir())

    def _orphan_check(
        self,
        graded: Sequence[Graded],
        outcomes: Sequence[Outcome],
        claims: Sequence[Claim],
        ask: Mapping[str, Any],
        pool: Sequence[Scored] = (),
    ) -> tuple[tuple[Graded, ...], list[Outcome], list[Claim], list[Scored]]:
        """Strong kept studies with no claim tag (flag ``claim_orphans:<n>``): re-plan the claims
        once when the orphans of one option stance reach the minimum (``claim_replanned``), else
        re-tag the orphans of an outcome group against that outcome's claims (``claim_retagged``).
        Returns the graded items, outcomes, claims and the recomputed per-claim pool."""
        orphans = orphans_of(graded)
        same = (tuple(graded), list(outcomes), list(claims), list(pool))
        if not claims or not orphans:
            return same
        self.flags.append(f"claim_orphans:{len(orphans)}")
        pinned = "claims_pinned" in self.flags
        if (
            not self.claims_replanned
            and not pinned
            and needs_replan(orphans, self.cfg.claim_orphan_min)
        ):
            return self._replan(graded, orphans, (outcomes, claims), ask, pool)
        groups = retag_groups(orphans, outcomes, self.cfg.claim_orphan_min)
        if not groups:
            return same
        targets = {g.scored.candidate.ref: g for v in groups.values() for g in v}
        matching = [c for c in claims if c.outcome_id in groups]
        self.flags.append("claim_retagged:" + ",".join(f"{k}={len(v)}" for k, v in groups.items()))
        retagged = self._retag([g.scored.candidate for g in targets.values()], matching, ask)
        out = merged(graded, retagged, (), set(targets))
        return out, list(outcomes), list(claims), repooled(pool, out, set(targets), ())

    def _replan(
        self,
        graded: Sequence[Graded],
        orphans: Sequence[Graded],
        current: tuple[Sequence[Outcome], Sequence[Claim]],
        ask: Mapping[str, Any],
        pool: Sequence[Scored],
    ) -> tuple[tuple[Graded, ...], list[Outcome], list[Claim], list[Scored]]:
        """One re-plan with the orphan titles as context; only the orphans and the items tagged
        on a changed claim are re-tagged."""
        outcomes, claims = current
        try:
            plan = self._new_plan(orphan_context(orphans))
        except StageError:  # the plan in use was checked: keep it
            plan = None
        if plan is None or not plan.claims:
            self.flags.append("claim_replan_failed")
            return tuple(graded), list(outcomes), list(claims), list(pool)
        self.flags.append("claim_replanned")
        self.claims_replanned = True
        changed = renamed(plan.claims, claims)
        refs = retag_refs(graded, orphans, changed)
        targets = [g.scored.candidate for g in graded if g.scored.candidate.ref in refs]
        retagged = self._retag(targets, list(plan.claims), ask)
        out = merged(graded, retagged, changed, {g.scored.candidate.ref for g in orphans})
        self.status_quo = plan.status_quo
        self.search_outcomes = plan.search
        cache = self._claim_cache()
        if cache is not None and not plan.soft:
            cache.save(self.topic_id, replace(plan, replanned=True), frame_hash(self.s0))
        return out, list(plan.outcomes), list(plan.claims), repooled(pool, out, refs, changed)

    def _retag(
        self, targets: Sequence[Any], claims: Sequence[Claim], ask: Mapping[str, Any]
    ) -> dict[str, Scored]:
        """Screen ``targets`` against ``claims``, then the cross-vendor re-check (E4)."""
        retagged, more = screen_pass(self.ctx, targets, **{**ask, "claims": list(claims)})
        self.flags += more
        if self.cfg.stance_check:
            retagged, more = recheck(
                self.ctx,
                retagged,
                question=ask["question"],
                options=ask["options"],
                sub_questions=ask["sub_questions"],
                roster=self.roster,
                batch_size=ask["batch_size"],
                claims=list(claims),
                tiebreak_scope=self.cfg.stance_tiebreak_scope,
            )
            self.flags += more
        return {s.candidate.ref: s for s in retagged}
