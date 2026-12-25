"""S1 settings: ``[s1_evidence]`` in gates.toml, and the statistics-indicator pick."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from solon.evidence import StatIndicator
from solon.evidence.bodies import BodyRules
from solon.evidence.snowball_run import SnowballRules


@dataclass(frozen=True)
class Settings:
    """``[s1_evidence]`` in gates.toml. The knobs after ``n_graders`` are optional there."""

    screen_batch: int
    keep_top: int
    token_target: int
    n_graders: int
    planner_model: str = "anthropic/claude-haiku-5.5"
    prep_check: bool = False
    """Runs recorded before 2026-12-24 lack the key and keep their one-model steps."""
    claim_writers: tuple[str, ...] = ()
    argument_writers: tuple[str, ...] = ()
    """Models of two companies that name the arguments each side makes; the claims come from those
    (``arguments``, needs ``prep_check``). Empty in runs recorded before 2026-12-24."""
    plain_words: bool = False
    """S1's own lines call nothing the only, first or largest in the world (``world_claims``), and
    the arguments do not exaggerate. Runs recorded before 2026-12-24 lack the key."""
    argument_studies: bool = False
    """What the readers say a study measured decides which studies stand under an argument, and the
    pack says how sure they are (``argument_studies.py``). Older runs lack the key."""
    claim_words: bool = False
    """The readers compare a study with the argument's own words, not with the plan's outcome and
    unit (``argument_studies.CLAIM_RULE``, needs ``argument_studies``). Older runs lack the key."""
    country_cases: bool = True
    """Models name countries that tried an option. Off for new questions since 2026-12-25: these
    were short summaries by small models of studies already in the pack, with mistakes in them."""
    one_study: bool = False
    """A study under several titles counts once (``one_study.py``). Older runs lack the key."""
    since_year: int = 2000
    semantic_scholar: bool = False
    papers_per_query: int = 10
    stats_per_query: int = 4
    max_stats: int = 6
    stats_candidates: int = 8
    stats_min_match: float = 0.6
    synthesis_min_on_topic: int = 3
    stats_overlap_floor: float = 0.25
    series_per_indicator: int = 2
    eurostat_series_per_indicator: int = 8
    min_relevance: float = 0.3
    recency_full_years: int = 5
    recency_floor_years: int = 20
    recency_floor: float = 0.5
    citation_base: float = 0.8
    citation_span: float = 0.4
    thin_min_items: int = 6
    thin_min_per_option: int = 2
    max_cases: int = 4
    max_paper_queries: int = 40
    claim_quota: int = 2
    claim_min_relevance: float = 0.5
    conflict_cap: int = 10
    stance_harm_cap: int = 6
    claim_coverage_min: float = 0.8
    claim_orphan_min: int = 2
    claim_cache: bool = True
    claims_per_option: int = 4
    body_key_needs_check: bool = True
    body_key_items: int = 3
    body_confirm_share: float = 0.6667
    body_contradict_share: float = 0.3333
    body_downgrade_cap: int = 3
    body_upgrade_max_start: int = 2
    body_upgrade_min_items: int = 2
    body_upgrade_min_sms: int = 4
    body_upgrade_min_jurisdictions: int = 2
    body_upgrade_ceiling: int = 3
    body_upgrade_min_share: float = 0.6667
    body_indirect_both_steps: int = 2
    body_skew_gap: float = 0.3333
    body_outcome_min_share: float = 0.5
    body_narrative_cap: int = 2
    body_outcome_synonyms: tuple[tuple[str, ...], ...] = ()
    body_outcome_generic: tuple[str, ...] = ()
    body_outcome_population: tuple[str, ...] = ()
    body_intervention_nouns: tuple[str, ...] = ()
    body_r3_min_dissents: int = 2
    grader_keys: bool = False
    """the graders' ``evaluates``/``measures`` key the bodies (); off: lexical /."""
    stance_r7_cap: int = 8
    one_sided_min: int = 3
    stance_check: bool = True
    stance_shortlist_factor: int = 2
    stance_none_cap: int = 8
    stance_none_floor: float = 0.6
    stance_tiebreak_scope: Literal["scoped", "all"] = "scoped"
    default_geography: tuple[str, ...] = ("USA", "EUU", "CHN", "IND", "BRA")
    stats_geo_min_items: int = 2
    stats_confirm: bool = True
    stats_population_pairs: tuple[tuple[str, str], ...] = ()
    stats_unservable: tuple[str, ...] = ()
    snowball: bool = True
    snowball_seeds: int = 3
    snowball_refs_per_seed: int = 40
    snowball_max_new: int = 40
    snowball_seed_min_relevance: float = 0.7
    snowball_effect_min_relevance: float = 0.8
    snowball_effect_min_percentile: float = 0.9
    snowball_review_seeds: int = 3
    snowball_reviews_per_seed: int = 10
    snowball_review_seed_max_age: int = 2

    def snowball_rules(self) -> SnowballRules:
        return SnowballRules(
            seeds=self.snowball_seeds,
            refs_per_seed=self.snowball_refs_per_seed,
            max_new=self.snowball_max_new,
            seed_min_relevance=self.snowball_seed_min_relevance,
            effect_min_relevance=self.snowball_effect_min_relevance,
            effect_min_percentile=self.snowball_effect_min_percentile,
            review_seeds=self.snowball_review_seeds,
            reviews_per_seed=self.snowball_reviews_per_seed,
            review_seed_max_age=self.snowball_review_seed_max_age,
            since_year=self.since_year,
        )

    def body_rules(self) -> BodyRules:
        return BodyRules(
            key_items=self.body_key_items,
            confirm_share=self.body_confirm_share,
            contradict_share=self.body_contradict_share,
            downgrade_cap=self.body_downgrade_cap,
            upgrade_max_start=self.body_upgrade_max_start,
            upgrade_min_items=self.body_upgrade_min_items,
            upgrade_min_sms=self.body_upgrade_min_sms,
            upgrade_min_jurisdictions=self.body_upgrade_min_jurisdictions,
            upgrade_ceiling=self.body_upgrade_ceiling,
            upgrade_min_share=self.body_upgrade_min_share,
            indirect_both_steps=self.body_indirect_both_steps,
            skew_gap=self.body_skew_gap,
            key_needs_check=self.body_key_needs_check and self.stance_check,
            outcome_min_share=self.body_outcome_min_share,
            narrative_cap=self.body_narrative_cap,
            synonyms=tuple(tuple(g) for g in self.body_outcome_synonyms),
            generic=self.body_outcome_generic,
            population=self.body_outcome_population,
            policy_nouns=self.body_intervention_nouns,
            r3_min_dissents=self.body_r3_min_dissents,
            by_readers=self.argument_studies,
        )

    @classmethod
    def from_config(cls, c: Mapping[str, Any]) -> Settings:
        base = {
            "screen_batch": int(c["screen_batch"]),
            "keep_top": int(c["keep_top"]),
            "token_target": int(c["pack_tokens_target"]),
            "n_graders": int(c["n_graders"]),
        }
        optional = {
            name: type(field.default)(c[name])
            for name, field in cls.__dataclass_fields__.items()
            if name not in base and name in c
        }
        return cls(**base, **optional)


def pick_indicators(indicators: Sequence[StatIndicator], limit: int) -> tuple[StatIndicator, ...]:
    """The best hit of each source first, then the second best ..., without repeats."""
    by_source: dict[str, list[StatIndicator]] = {}
    for ind in indicators:
        by_source.setdefault(ind.source, []).append(ind)
    picked: list[StatIndicator] = []
    seen: set[tuple[str, str]] = set()
    depth = max((len(v) for v in by_source.values()), default=0)
    for rank in range(depth):
        for hits in by_source.values():
            if rank < len(hits) and len(picked) < limit:
                key = (hits[rank].source, hits[rank].source_id)
                if key not in seen:
                    seen.add(key)
                    picked.append(hits[rank])
    return tuple(picked)
