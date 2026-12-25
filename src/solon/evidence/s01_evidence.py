"""S1 evidence: search papers and statistics, screen, grade and assemble the pack.

1. **Queries.** One utility model writes, per sub-question of S0, a paper query for and a query
   against every option, one synthesis query (reviews and meta-analyses, searched with the
   sources' ``types`` filter) and 1 to 2 statistics keywords. ``max_paper_queries`` caps the total.
2. **Lookups.** Every paper and statistics lookup is an ``adapter`` call through ``ctx.call`` (see
   ``solon.evidence.lookup``), so the run store holds each request and response and a replay
   needs no network. A failing source is logged in ``source_errors`` and skipped.
3. **Screen.** Papers and statistics get a relevance and a direction per option (supports,
   opposes, mixed, none) in batches of ``screen_batch``; ``keep_top`` survive, with per-(option,
   direction) quotas so no option crowds out another.
4. **Grade.** ``n_graders`` utility models from different blocs assign a GRADE; the lower wins.
   weight = quality(GRADE) x relevance x recency x citation factor.
5. **Extra options.** An option outside S0's ``core_options`` with fewer than
   ``thin_min_per_option`` directional items (not ``none``) is dropped (``options_dropped``); the
   rest are ``options_kept``.
   Core options are never dropped. Flags, cases, grades and the pack cover the kept options.
6. **Cases.** Only in runs recorded before 2026-12-25 (``country_cases``): one model names country
   cases from the kept evidence, for the kept options.
7. **Pack.** The deterministic pack text (about ``pack_tokens_target`` tokens) and its hash.

Zero kept sources ends ``failed``. Thin coverage and one-sided evidence are flags, not failures.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import replace
from typing import Any

from solon.core.adapter_mode import LIVE
from solon.core.contracts.common import GateResult, StageStatus
from solon.core.contracts.s00_framing import S0Framing
from solon.core.contracts.s01_evidence import (
    STAGE_KEY,
    Coverage,
    OptionClaim,
    S1Evidence,
    SourceError,
    StatOutcome,
)
from solon.core.contracts.topic import Grade
from solon.core.hashing import bytes_sha256
from solon.core.stage import Stage, StageContext, StageError
from solon.evidence import StatIndicator, StatSeries, dedupe_papers
from solon.evidence.argument_studies import named_outcomes, no_cases, told_by_cases, unanswered
from solon.evidence.arguments import minus_claims
from solon.evidence.base import Paper, SourceFailure
from solon.evidence.bodies import option_grades_from_bodies, pool_of, with_bodies
from solon.evidence.cases import cases_thin, extract_cases, status_quo_ids
from solon.evidence.claim_queries import claim_queries
from solon.evidence.claims_planning import ClaimsPlanning
from solon.evidence.designs import design_out_flags
from solon.evidence.geography import geography_for
from solon.evidence.grade_fields import claim_cards
from solon.evidence.grade_roster import grade_graders
from solon.evidence.grade_votes import grade_tiebreaker
from solon.evidence.grading import Scored, build_items, grade
from solon.evidence.lookup import (
    OP_PAPERS,
    OP_STAT_SEARCH,
    OP_STAT_SERIES,
    SHARED_HOSTS,
    call_lookup,
    failures_of,
    indicators_of,
    papers_of,
    retracted_of,
    retraction_checked,
    series_of,
)
from solon.evidence.one_study import once_each
from solon.evidence.outcomes import Claim, Outcome, StatMeta
from solon.evidence.pack import (
    Candidate,
    assign_refs,
    chunk_limit,
    coverage_of,
    estimate_tokens,
    evidence_flags,
    from_paper,
    from_series,
    iso3_of,
    one_sided_options,
    option_grades,
    render_pack,
    thin_extras,
)
from solon.evidence.pack_geography import geography_from_pack
from solon.evidence.queries import (
    DIRECT,
    SYNTHESIS,
    PlannedQuery,
    QueriesReply,
    cap_queries,
    dedupe_queries,
    missing_coverage,
    plan_of,
)
from solon.evidence.queries_check import second_look
from solon.evidence.s1_assemble import stage_gates, with_gaps
from solon.evidence.settings import Settings, pick_indicators
from solon.evidence.snowball_run import TRACK as SNOWBALL_TRACK
from solon.evidence.snowball_run import snowball
from solon.evidence.stance_check import check_and_keep, screen_pass, screen_roster
from solon.evidence.stats_confirm import confirm_chosen, meta_of, reserve_series
from solon.evidence.stats_population import drop_population_mismatch
from solon.evidence.stats_rank import rank_candidates, serves_geography
from solon.evidence.stats_screen import (
    Screened,
    StatScreenReply,
    candidates_text,
    outcome_block,
    screened_of,
    select_fetch,
    verdicts_problem,
)
from solon.evidence.stats_slices import (
    POPULATION_PAIRS,
    dedupe_slices,
    drop_conflicting,
    label_slices,
    outcome_stems,
    pin_slices,
)
from solon.evidence.status_quo_qo import q_o_claims
from solon.evidence.synthesis import core_phrase, core_terms, count_on_topic, on_topic
from solon.evidence.title_dedupe import collapse_versions
from solon.evidence.world_claims import plain_findings
from solon.llm import Panel, StructuredError
from solon.llm.judging import SERVICE, Judge, ask_utility, classifier_judges, judge_for
from solon.llm.panel import vendor_of

MAX_GEOGRAPHY = 3
"""Involved states passed as ``geography`` to a statistics source (the EU27 list is too long)."""


def params_for(mode: str = LIVE, claims_plan_sha256: str | None = None) -> dict[str, str]:
    """The ``params=`` a pipeline passes to ``run_stage``: ``live`` or ``mock`` (manifest label).

    ``claims_plan_sha256`` is the sha of the pinned claim plan S1 will read (), so the
    pin is part of the input hash; absent when no pin is in use."""
    if claims_plan_sha256 is None:
        return {"mode": mode}
    return {"mode": mode, "claims_plan_sha256": claims_plan_sha256}


def _unique(values: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(v.strip() for v in values if v.strip()))


def _error(f: SourceFailure) -> SourceError:
    return SourceError(source=f.source, error=f"{f.kind}: {f.message}", query=f.query)


class EvidenceStage(Stage):
    key = STAGE_KEY
    output_model = S1Evidence
    upstream = ("s00_framing",)
    config_keys = ("gates.s1_evidence", "gates.llm_guard", "panel", "weights_v1.quality")

    def run(self, ctx: StageContext) -> S1Evidence:
        return _Evidence(ctx).run()


class _Evidence(ClaimsPlanning):
    def __init__(self, ctx: StageContext) -> None:
        self.ctx = ctx
        self.cfg = Settings.from_config(ctx.config["gates.s1_evidence"])
        self.quality: Mapping[str, float] = ctx.config["weights_v1.quality"]
        self.mode = str(ctx.params.get("mode", LIVE))
        s0 = ctx.upstream_model("s00_framing", S0Framing)
        if s0.status is not StageStatus.OK or not s0.question_neutral or not s0.options:
            raise StageError("S1 needs a framed question from S0 (status ok, with options)")
        self.s0 = s0
        self.question = s0.question_neutral
        self.topic_id = ctx.store.run_id
        panel = Panel.from_mapping(ctx.config["panel"])
        pool = classifier_judges(panel, self.topic_id, min(self.cfg.n_graders + 1, 3))
        self.graders: tuple[Judge, ...] = grade_graders(panel, self.topic_id, self.cfg.n_graders)
        self.helper: Judge = pool[self.cfg.n_graders] if len(pool) > self.cfg.n_graders else pool[0]
        self.grade_tiebreaker = grade_tiebreaker(panel, self.topic_id, self.graders)  # D43d
        self.planner: Judge = judge_for(panel, self.cfg.planner_model)
        self.roster = screen_roster(panel, self.topic_id)
        if self.cfg.prep_check:
            self._share_roles(panel)
        self.confirmer: Judge | None = next(
            (
                j
                for j in (self.roster.checker, self.roster.tiebreaker, self.roster.screener)
                if j is not None and vendor_of(j.model_id) != vendor_of(self.helper.model_id)
            ),
            None,
        )
        self.flags: list[str] = []
        self.errors: list[SourceError] = []
        self.retracted: list[str] = []
        self.retraction_blind = False
        self.outcomes: tuple[StatOutcome, ...] = ()
        self.claims: tuple[Claim, ...] = ()
        self.status_quo: str | None = None
        self.claims_replanned = False
        self.search_outcomes: tuple[tuple[str, str], ...] = ()
        self._sub_of: dict[str, str | None] = {}
        self.pack_jurisdictions: tuple[str | None, ...] = ()
        self._geography_cache: list[str] | None = None
        self._geo_filtered: set[tuple[str, str]] = set()

    def run(self) -> S1Evidence:
        cfg0 = self.cfg
        outcomes, claims = self._plan_claims()
        self.claims = tuple(claims)
        paper_queries, stat_queries = self._plan_queries(self._claim_queries(outcomes, claims))
        papers, tracks = self._search_papers(paper_queries)
        outcomes = outcomes or self._fallback_outcomes(stat_queries)
        self._sub_of = {o.outcome_id: o.sub_question_id for o in outcomes}
        candidates = assign_refs(
            [replace(from_paper(p), tracks=tracks.get(p.dedupe_key, ())) for p in papers]
        )
        cfg, s0 = self.cfg, self.s0
        # Papers are screened and graded first: the statistics geography, when S0 names no
        # involved states, comes from the jurisdictions of the papers that were kept.
        pool: list[Scored] = []
        ask: dict[str, Any] = {
            "question": self.question,
            "options": s0.options,
            "sub_questions": s0.sub_questions,
            "roster": self.roster,
            "batch_size": cfg.screen_batch,
            "claims": named_outcomes(claims, outcomes) if cfg.argument_studies else claims,
        }
        first, f0 = screen_pass(self.ctx, candidates, **ask)
        extra, found = self._snowball(first, papers, paper_queries, len(candidates))
        second, f0b = screen_pass(self.ctx, extra, **ask) if extra else ((), ())
        candidates = (*candidates, *extra)
        scored, f1 = check_and_keep(
            self.ctx,
            (*first, *second),
            keep_top=cfg.keep_top,
            min_relevance=cfg.min_relevance,
            quota=cfg.claim_quota,
            claim_min_relevance=cfg.claim_min_relevance,
            conflict_cap=cfg.conflict_cap,
            check=cfg.stance_check,
            shortlist_factor=cfg.stance_shortlist_factor,
            none_cap=cfg.stance_none_cap,
            r7_cap=cfg.stance_r7_cap,
            none_floor=cfg.stance_none_floor,
            harm_cap=cfg.stance_harm_cap,
            tiebreak_scope=cfg.stance_tiebreak_scope,
            pool_sink=pool,
            **ask,
        )
        f1 = (*f0, *found, *f0b, *f1)
        graded_papers, f2 = grade(
            self.ctx,
            scored,
            question=self.question,
            graders=self.graders,
            studies=cfg.argument_studies,
            claim_words=cfg.claim_words,
            batch_size=cfg.screen_batch,
            options=s0.options,
            claims=claim_cards(claims, outcomes, cfg.claim_words),  # v4 measures per claim
            status_quo=self.status_quo,
            tiebreaker=self.grade_tiebreaker,
        )
        self.flags += [*f1, *f2]
        if not cfg.stance_check and cfg.body_key_needs_check:
            self.flags.append("key_unchecked")
        graded_papers, outcomes, claims, pool = self._orphan_check(
            graded_papers, outcomes, claims, {**ask, "claims": claims}, pool
        )
        self.claims = tuple(claims)
        self.pack_jurisdictions = tuple(g.jurisdiction for g in graded_papers)
        series, left_out = reserve_series(self._search_stats(outcomes), cfg0.max_stats)
        if left_out:
            self.flags.append(f"stats_over_cap:{left_out}")
        reserved = assign_refs([from_series(s, m) for s, m in series], start=len(candidates) + 1)
        self.outcomes, gap_flags = with_gaps(outcomes, {m.outcome_id for _, m in series})
        self.flags.extend(gap_flags)
        if not candidates and not reserved:
            return self._failed()
        graded_stats, f2b = grade(
            self.ctx,
            tuple(self._reserved_score(c) for c in reserved),
            question=self.question,
            graders=self.graders,
            studies=cfg.argument_studies,
            claim_words=cfg.claim_words,
            batch_size=cfg.screen_batch,
            options=s0.options,
        )
        self.flags += f2b
        graded = (*graded_papers, *graded_stats)
        if not graded:
            return self._failed()
        reserve = 700 + cfg.max_cases * 350 + 200 * len(claims)  # +120 per claim, +80 per gap
        items, stats = build_items(
            graded,
            quality=self.quality,
            ref_year=int(self.topic_id[:4]),
            chunk_chars=chunk_limit(len(graded), cfg.token_target, reserve),
            recency_full_years=cfg.recency_full_years,
            recency_floor_years=cfg.recency_floor_years,
            recency_floor=cfg.recency_floor,
            citation_base=cfg.citation_base,
            citation_span=cfg.citation_span,
        )
        if cfg.plain_words:
            items = plain_findings(items, self.flags)
        if cfg.one_study:
            items, same = once_each(items)
            self.flags.extend(same)
        option_ids = [o.option_id for o in s0.options]
        sub_ids = [q.sub_question_id for q in s0.sub_questions]
        dropped = thin_extras(
            coverage_of(items, len(stats), 0, option_ids, sub_ids).per_option,
            core_options=s0.core_options,
            thin_min_per_option=cfg.thin_min_per_option,
        )
        gone = {d.option_id for d in dropped}
        kept = tuple(o for o in s0.options if o.option_id not in gone)
        kept_ids = [o.option_id for o in kept]
        if self.arguments is not None:
            claims = [*claims, *minus_claims(claims, option_ids, self.status_quo)]
        claim_models = tuple(
            OptionClaim(
                claim_id=c.claim_id,
                option_id=c.option_id,
                role=c.role,
                outcome_id=c.outcome_id,
                statement=c.statement,
                criterion=c.criterion,
            )
            for c in claims
        )
        claim_models, gaps, f4 = with_bodies(
            claim_models,
            items,
            kept_ids,
            pool_of(pool, [c.claim_id for c in claims]),
            cfg.body_rules(),
            status_quo=self.status_quo,
            outcomes=self.outcomes,
            topic=self.question,
            option_labels=[f"{o.option_id} {o.label}" for o in kept],
            option_texts={o.option_id: o.description for o in kept},
            grader_keys=cfg.grader_keys,
        )
        cases, f3 = (
            extract_cases(
                self.ctx,
                items,
                question=self.question,
                options=kept,
                model=self.helper,
                max_cases=cfg.max_cases,
                status_quo=self.status_quo,
                claims=claim_models,
                step=self.prep.cases if self.prep else None,
                plain=cfg.plain_words,
                studies=cfg.argument_studies,
            )
            if cfg.country_cases
            else ((), ())
        )
        coverage = coverage_of(
            items, len(stats), len(cases), option_ids, sub_ids, [c.claim_id for c in claims]
        )
        thin = cfg.country_cases and cases_thin(
            cases, kept_ids, status_quo_ids(kept, self.status_quo)
        )
        one_sided = one_sided_options(items, kept_ids, cfg.one_sided_min)
        flags = evidence_flags(
            len(items),
            {o: coverage.per_option[o] for o in kept_ids},
            thin_min_items=cfg.thin_min_items,
            thin_min_per_option=cfg.thin_min_per_option,
            cases_thin=thin,
            one_sided=one_sided,
        )
        picks, qo_flags = q_o_claims(
            claim_models,
            self.outcomes,
            [q.sub_question_id for q in s0.sub_questions],
            self.status_quo,
        )  # 
        grades = (
            option_grades_from_bodies(picks, kept_ids, picked=True)
            if claims
            else option_grades(items, kept_ids)
        )
        if (said := self.arguments) is not None:  # no fact argument: nothing to grade
            grades = {o: g if said.has_fact(o) else None for o, g in grades.items()}
            if self.status_quo and grades.get(self.status_quo, Grade.VERY_LOW) is None:
                qo_flags = ()
        labels = [(o.option_id, o.label) for o in kept]
        pack = render_pack(
            self.question,
            labels,
            items,
            cases,
            grades,
            claim_models,
            gaps,
            self.dropped_claims,
            self.arguments,
            sure=cfg.argument_studies,
            no_cases=no_cases(f3) if cfg.argument_studies else "",
        )
        told = told_by_cases(claim_models, items, cases) if cfg.argument_studies else {}
        uncovered = tuple(
            c.claim_id for c in claim_models if c.option_id in kept_ids and c.certainty is None
        )
        n_kept_claims = sum(c.option_id in kept_ids for c in claim_models)
        return self._out(
            StageStatus.OK,
            extra_flags=(
                *flags,
                *design_out_flags(items),
                *f3,
                *f4,
                *(qo_flags if claims else ()),
                *(f"claim_uncovered:{k}" for k in uncovered),
                *(f"argument_told_by_case:{k}:{c}" for k, ids in told.items() for c in ids),
            ),
            gates=stage_gates(
                cfg,
                len(items),
                coverage,
                kept_ids,
                thin,
                estimate_tokens(pack),
                n_kept_claims,
                uncovered,
                {g.claim_id for g in gaps},
            ),
            items=items,
            stats=stats,
            outcomes=self.outcomes,
            claims=claim_models,
            evidence_gaps=gaps,
            arguments=self.arguments,
            cases=cases,
            option_grades=grades,
            pack_text=pack,
            pack_sha256=bytes_sha256(pack.encode("utf-8")),
            coverage=coverage,
            options_kept=tuple(kept_ids),
            options_dropped=dropped,
        )

    # --- steps --------------------------------------------------------------------------------

    def _claim_queries(
        self, outcomes: Sequence[Outcome], claims: Sequence[Claim]
    ) -> list[PlannedQuery]:
        """Track ``claim``: one query per claim, plus every option on the plan's sub-question
        outcomes in both directions (``claim_queries``)."""
        first = self.s0.sub_questions[0].sub_question_id if self.s0.sub_questions else ""
        labels = {o.option_id: o.label for o in self.s0.options}
        return claim_queries(claims, outcomes, self.search_outcomes, labels, self.status_quo, first)

    def _plan_queries(
        self, claim_plan: Sequence[PlannedQuery] = ()
    ) -> tuple[list[PlannedQuery], list[str]]:
        """Per sub-question: queries for and against every option, and a synthesis query.

        The claim queries join the plan; ``cap_queries`` ranks them right after synthesis."""
        s0 = self.s0
        option_ids = [o.option_id for o in s0.options]
        options = "\n".join(f"- {o.option_id}: {o.label}" for o in s0.options)
        plan: list[PlannedQuery] = []
        stat_q: list[str] = []
        for sq in s0.sub_questions:
            values = {
                "question": self.question,
                "options": options,
                "sub_id": sq.sub_question_id,
                "sub_text": sq.text,
            }
            try:
                reply = ask_utility(
                    self.ctx,
                    "s1_queries",
                    values,
                    (self.prep.queries.writer if self.prep else self.helper).model_id,
                    QueriesReply,
                    flags=self.flags,
                    check=lambda r: missing_coverage(r, option_ids),
                    exclude_vendors=self.prep.queries.writer_excludes if self.prep else (),
                )
                plan += plan_of(sq.sub_question_id, reply, option_ids)
                stat_q += _unique(reply.stat_queries)
            except StructuredError:
                self.flags.append(f"queries_failed:{sq.sub_question_id}")
                plan.append(PlannedQuery(sq.sub_question_id, sq.text))
        capped, cut = cap_queries(dedupe_queries([*plan, *claim_plan]), self.cfg.max_paper_queries)
        if cut:
            self.flags.append(f"queries_capped:{cut}")
        if self.prep is not None:
            capped += second_look(self.ctx, capped, self.prep.queries, s0, self.flags)
        return capped, _unique(stat_q)

    def _search_papers(
        self, queries: Sequence[PlannedQuery]
    ) -> tuple[tuple[Paper, ...], dict[str, tuple[str, ...]]]:
        """Run every planned query; hits are deduped across queries and remember their tracks."""
        found: list[Paper] = []
        tracks: dict[str, set[str]] = {}
        own = {c.query for c in self.claims} if self.cfg.argument_studies else set[str]()
        # a source that stops answering must not cost an argument its own search
        queries = sorted(queries, key=lambda q: q.query not in own)
        asked: dict[str, tuple[int, int]] = {}
        for q, again in self._with_second_try(queries, own, asked):
            params: dict[str, Any] = {
                "query": q.query,
                "limit": self.cfg.papers_per_query,
                "since_year": self.cfg.since_year,
            }
            if q.types:
                params["types"] = list(q.types)
            if again:
                params["again"] = 1
            response = call_lookup(self.ctx, OP_PAPERS, params, mode=self.mode)
            hits = papers_of(response)
            if again or q.query not in asked:  # the same words may be planned for reviews too
                asked[q.query] = (len(hits), len(failures_of(response)))
            found += hits
            for paper in hits:
                tracks.setdefault(paper.dedupe_key, set()).add(q.track)
            self._note_papers(response)
            if q.track == SYNTHESIS:
                for paper in self._synthesis_fallback(q, hits):
                    found.append(paper)
                    tracks.setdefault(paper.dedupe_key, set()).add(DIRECT)
        papers, moved = collapse_versions(dedupe_papers(found))
        for loser, winner in moved.items():
            if loser in tracks:
                tracks.setdefault(winner, set()).update(tracks[loser])
        return papers, {k: tuple(sorted(v)) for k, v in tracks.items()}

    def _with_second_try(
        self,
        queries: Sequence[PlannedQuery],
        own: set[str],
        asked: Mapping[str, tuple[int, int]],
    ) -> Iterator[tuple[PlannedQuery, bool]]:
        """The queries; then, as ``True``, once more each argument's own search that no source
        answered. "Not measured" needs a fair try: when nobody answers again, the question stops."""
        yield from ((q, False) for q in queries)
        silent = set(unanswered(asked)) & own
        if silent:
            self.flags.append(f"argument_search_again:{len(silent)}")
        yield from ((q, True) for q in queries if q.query in silent)
        if silent := set(unanswered(asked)) & own:
            raise StageError(
                "S1: no paper source answered the search for an argument, twice: "
                f"{'; '.join(sorted(silent))}. Run S1 again later (rate limit)"
            )

    def _snowball(
        self,
        scored: Sequence[Scored],
        papers: Sequence[Paper],
        queries: Sequence[PlannedQuery],
        taken: int,
    ) -> tuple[tuple[Candidate, ...], tuple[str, ...]]:
        """New candidates (track ``snowball``, refs after the first ``taken``) and their flags."""
        if not self.cfg.snowball or not scored:
            return (), ()
        anchor = next((q.query for q in queries if q.track == SYNTHESIS), self.question)

        def lookup(op: str, params: Mapping[str, Any]) -> Mapping[str, Any]:
            response = call_lookup(self.ctx, op, params, mode=self.mode)
            self._note_papers(response)
            return response

        found = snowball(scored, papers, anchor, self.cfg.snowball_rules(), lookup)
        new = assign_refs(
            [replace(from_paper(p), tracks=(SNOWBALL_TRACK,)) for p in found.papers],
            start=taken + 1,
        )
        return new, found.flags

    def _synthesis_fallback(self, q: PlannedQuery, hits: Sequence[Paper]) -> tuple[Paper, ...]:
        """On-topic hits of the quoted core phrase, searched without ``types``, when the typed
        synthesis search found fewer than ``synthesis_min_on_topic`` on-topic papers."""
        terms = core_terms(q.query)
        phrase = core_phrase(q.query)
        if not phrase or count_on_topic(hits, terms) >= self.cfg.synthesis_min_on_topic:
            return ()
        params: dict[str, Any] = {
            "query": phrase,
            "limit": self.cfg.papers_per_query,
            "since_year": self.cfg.since_year,
        }
        response = call_lookup(self.ctx, OP_PAPERS, params, mode=self.mode)
        self._note_papers(response)
        self.flags.append(f"synthesis_fallback:{q.sub_question_id}")
        return tuple(p for p in papers_of(response) if on_topic(p, terms))

    def _fallback_outcomes(self, stat_queries: Sequence[str]) -> list[Outcome]:
        """Without claims, the plain statistics keywords of ``s1_queries`` stand in as outcomes."""
        s0 = self.s0
        if not s0.sub_questions:
            return []
        first = s0.sub_questions[0].sub_question_id
        return [
            Outcome(f"o{n:02d}", first, q, search_terms=(q,))
            for n, q in enumerate(stat_queries[:6], start=1)
        ]

    def _search_stats(self, outcomes: Sequence[Outcome]) -> list[tuple[StatSeries, StatMeta]]:
        """Candidates per outcome, screened before fetch; only qualifying ones are fetched."""
        cfg = self.cfg
        screened: list[Screened] = []
        for outcome in outcomes:
            found = self._candidates_for(outcome)
            if not found:
                continue
            refs = {f"k{n:03d}": ind for n, ind in enumerate(found, start=1)}
            try:
                reply = ask_utility(
                    self.ctx,
                    "s1_stats_screen",
                    {
                        "question": self.question,
                        "outcome": outcome_block(outcome),
                        "candidates": candidates_text(refs),
                    },
                    self.helper.model_id,
                    StatScreenReply,
                    flags=self.flags,
                    check=lambda r: verdicts_problem(r, cfg.stats_min_match),
                )
            except StructuredError:
                self.flags.append(f"stats_screen_failed:{outcome.outcome_id}")
                continue
            screened += screened_of(outcome.outcome_id, refs, reply)
        if self._geo_filtered:
            self.flags.append(f"stats_geo_filtered:{len(self._geo_filtered)}")
        selection = select_fetch(
            [o.outcome_id for o in outcomes],
            screened,
            threshold=cfg.stats_min_match,
            cap=cfg.max_stats,
        )
        self.flags += [f"stats_capped:{o}" for o in selection.capped]
        chosen = self._confirmed(selection.chosen, outcomes)
        found_series: dict[str, tuple[StatSeries, StatMeta]] = {}
        names = {o.outcome_id: o.name for o in outcomes}
        wanted = {o.outcome_id: outcome_stems(o.name, *o.queries) for o in outcomes}
        texts = {o.outcome_id: " ".join(o.queries) for o in outcomes}
        option_text = {
            o.outcome_id: " ".join(
                f"{x.label} {x.description}" for x in self.s0.options if x.option_id in o.option_ids
            )
            for o in outcomes
        }
        population_pairs = (*POPULATION_PAIRS, *self.cfg.stats_population_pairs)
        dim_conflicts = 0
        queue = list(chosen)
        spare = list(selection.spare)
        tried: set[tuple[str, str]] = set()
        while queue:
            pick = queue.pop(0)
            ind = pick.indicator
            tried.add((ind.source, ind.source_id))
            response = call_lookup(
                self.ctx,
                OP_STAT_SERIES,
                {
                    "source": ind.source,
                    "source_id": ind.source_id,
                    "geography": geography_for(ind.source, self._geography()),
                    "start_year": cfg.since_year,
                    "max_series": cfg.eurostat_series_per_indicator
                    if ind.source == "eurostat"
                    else cfg.series_per_indicator,
                },
                mode=self.mode,
            )
            failed = failures_of(response)
            self._note_failures(failed)
            if not failed and not series_of(response):
                self.errors.append(
                    SourceError(
                        source=ind.source,
                        error="empty_result: 0 series for the requested geography",
                        query=ind.source_id,
                    )
                )
            if failed and not series_of(response):
                stand_in = next(
                    (
                        s
                        for s in spare
                        if s.outcome_id == pick.outcome_id
                        and (s.indicator.source, s.indicator.source_id) not in tried
                    ),
                    None,
                )
                if stand_in is not None:
                    spare.remove(stand_in)
                    queue.append(stand_in)
                    self.flags.append(f"stats_skipped:{ind.source}:{ind.source_id}")
                continue
            meta = meta_of(pick, names[pick.outcome_id])
            text = texts[pick.outcome_id]
            slices = pin_slices(
                series_of(response), wanted[pick.outcome_id], text, population_pairs
            )
            slices, meta, conflicts = drop_conflicting(slices, meta, text, population_pairs)
            dim_conflicts += conflicts
            slices, rejected = drop_population_mismatch(
                slices, f"{names[pick.outcome_id]} {text}", option_text[pick.outcome_id]
            )  # 
            if rejected:
                self.flags.append(f"stat_population_mismatch:{ind.source_id}:{rejected}")
            slices = dedupe_slices(label_slices(slices))
            for series in slices:
                if iso3_of(series) is None:
                    self.errors.append(
                        SourceError(
                            source=series.source,
                            error=f"no country code for {series.geography or 'series'}; skipped",
                            query=ind.source_id,
                        )
                    )
                else:
                    found_series.setdefault(series.sha256(), (series, meta))
        if dim_conflicts:
            self.flags.append(f"stats_dim_conflict:{dim_conflicts}")
        return list(found_series.values())

    def _geography(self) -> list[str]:
        """S0's involved states; else the places the kept papers are about; else the default.

        The pack's places (countries with ``stats_geo_min_items``+ kept items) are flagged
        ``stats_geo:pack``, the static list ``stats_geo:default``. The flag is added once per run.
        """
        states = list(self.s0.involved_states[:MAX_GEOGRAPHY])
        if states:
            return states
        if self._geography_cache is None:
            from_pack = geography_from_pack(
                self.pack_jurisdictions, min_items=self.cfg.stats_geo_min_items
            )
            self.flags.append("stats_geo:pack" if from_pack else "stats_geo:default")
            self._geography_cache = from_pack or list(self.cfg.default_geography)
        return list(self._geography_cache)

    def _note_failures(self, failed: Sequence[SourceFailure]) -> None:
        """Log source failures; a source out for the run is flagged, and so is a blind checker."""
        self.errors += [_error(f) for f in failed]
        for f in failed:
            if f.unavailable:
                self.flags.append(f"source_unavailable:{f.source}")
                if f.source in SHARED_HOSTS:
                    self.flags.append("retraction_check_unavailable")
                    self.retraction_blind = True

    def _note_papers(self, response: Mapping[str, Any]) -> None:
        self.retracted += retracted_of(response)
        self._note_failures(failures_of(response))
        if not retraction_checked(response):
            self.flags.append("retraction_check_unavailable")
            self.retraction_blind = True

    def _confirmed(
        self, chosen: Sequence[Screened], outcomes: Sequence[Outcome]
    ) -> tuple[Screened, ...]:
        """The chosen indicators re-graded by a model of another vendor; the lower grade wins."""
        if not self.cfg.stats_confirm or self.confirmer is None or not chosen:
            return tuple(chosen)
        done = confirm_chosen(
            self.ctx,
            chosen,
            {o.outcome_id: o for o in outcomes},
            question=self.question,
            model=self.confirmer,
            threshold=self.cfg.stats_min_match,
            tiebreaker=self._stats_tiebreaker(),
        )
        self.flags += [*done.flags, f"stats_confirm:{done.agreed}/{done.total}"]
        return done.chosen

    def _stats_tiebreaker(self) -> Judge | None:
        """A roster model of a vendor that neither screened nor confirmed the statistics."""
        used = {vendor_of(self.helper.model_id)}
        if self.confirmer is not None:
            used.add(vendor_of(self.confirmer.model_id))
        pool = (self.roster.tiebreaker, self.roster.checker, self.roster.screener)
        return next((j for j in pool if j is not None and vendor_of(j.model_id) not in used), None)

    def _reserved_score(self, c: Candidate) -> Scored:
        """A matched series skips the paper screen: its relevance is the match score."""
        meta = c.stat_meta
        sub = self._sub_of.get(meta.outcome_id) if meta else None
        return Scored(
            c,
            meta.score if meta else 0.0,
            (sub,) if sub else (),
            {o.option_id: "none" for o in self.s0.options},
        )

    def _candidates_for(self, outcome: Outcome) -> tuple[StatIndicator, ...]:
        """Catalogue hits for the outcome's name and synonyms, every wired source, up to N."""
        hits: list[StatIndicator] = []
        for query in outcome.queries:
            response = call_lookup(
                self.ctx,
                OP_STAT_SEARCH,
                {"query": query, "limit": self.cfg.stats_per_query},
                mode=self.mode,
            )
            hits += indicators_of(response)
            self._note_failures(failures_of(response))
        pooled = pick_indicators(hits, len(hits))
        served = tuple(i for i in pooled if serves_geography(i, self.cfg.stats_unservable))
        self._geo_filtered |= {(i.source, i.source_id) for i in pooled if i not in served}
        pooled = served
        return rank_candidates(
            pooled,
            outcome.queries,
            floor=self.cfg.stats_overlap_floor,
            limit=self.cfg.stats_candidates,
        )

    # --- output -------------------------------------------------------------------------------

    def _failed(self) -> S1Evidence:
        empty = Coverage(
            papers=0,
            stats=0,
            cases=0,
            per_option={o.option_id: 0 for o in self.s0.options},
            per_sub_question={q.sub_question_id: 0 for q in self.s0.sub_questions},
        )
        flags = tuple(f"no_evidence_found:{o.option_id}" for o in self.s0.options)
        return self._out(
            StageStatus.FAILED, extra_flags=flags, pack_text="",
            pack_sha256=bytes_sha256(b""), coverage=empty,
        )  # fmt: skip

    def _out(
        self,
        status: StageStatus,
        *,
        extra_flags: Sequence[str] = (),
        gates: tuple[GateResult, ...] = (),
        **fields: Any,
    ) -> S1Evidence:
        return S1Evidence(
            topic_id=self.topic_id,
            status=status,
            gates=gates,
            flags=tuple(dict.fromkeys([*self.flags, *extra_flags])),
            cost_usd=SERVICE.cost_for(self.ctx),
            screen_model=self.roster.screener.model_id,
            source_errors=tuple(self.errors),
            retractions_dropped=None if self.retraction_blind else len(set(self.retracted)),
            retracted_dois=tuple(sorted(set(self.retracted))),
            **fields,
        )


STAGE = EvidenceStage()
