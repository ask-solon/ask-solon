"""Body-of-evidence GRADE per claim (design sec. 4-5): deterministic, no model calls.

``body_of`` applies rules R1-R7 to the kept items that carry a finding on one claim. Thresholds
live in ``BodyRules`` (``[s1_evidence]`` in gates.toml). ``option_grades_from_bodies`` turns the
benefit claim of each option into the per-option grade that selects q_o in S5.

only check-agreed tags (``agreed`` or ``tiebreak``) may be key items; screener-only tags stay
in the body (direction, single-study and indirectness rules), but a body with no key-eligible
item has no certainty and shows a gap. a status quo claim shares the body of its twin, the
reform claim on the same outcome (``mirror_twin``)."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, TypedDict

from solon.core.contracts.s01_evidence import (
    CheckStatus,
    EvidenceGap,
    EvidenceItem,
    EvidenceKind,
    OptionClaim,
    StatOutcome,
)
from solon.core.contracts.topic import Grade
from solon.evidence.body_gaps import gap_of
from solon.evidence.claim_keys import key_inputs
from solon.evidence.grader_keys import as_direct, lexical_rules
from solon.evidence.key_filters import ex_post_cost
from solon.evidence.outcome_match import (  # noqa: F401  (without_comparisons is re-exported)
    measures_outcome,
    without_comparisons,
)
from solon.evidence.pack import GRADE_SCORE

EFFECT_DESIGNS = frozenset(
    {
        "rct",
        "meta_analysis",
        "systematic_review",
        "quasi_experimental",
        "cohort",
        "cross_sectional",
        "modelling",
        "measurement",
    }
)
"""Designs that measure an effect (``measurement`` since ``argument_studies``). Narrative
reviews, case studies, other, unclear and statistics are context, not body."""
SRMA = frozenset({"systematic_review", "meta_analysis"})
DESIGN_CAPS: Mapping[str, int] = {"modelling": 1, "cross_sectional": 2, "measurement": 2}
BY_SCORE = {v: k for k, v in GRADE_SCORE.items()}
Direction = Literal["confirms", "contradicts", "mixed"]
Downgrade = Literal["risk_of_bias", "inconsistency", "indirectness", "imprecision"]


@dataclass(frozen=True)
class BodyRules:
    """The R1-R7 thresholds (``[s1_evidence]`` ``body_*`` keys)."""

    key_items: int = 3
    confirm_share: float = 2 / 3
    contradict_share: float = 1 / 3
    downgrade_cap: int = 3
    upgrade_max_start: int = 2
    upgrade_min_items: int = 2
    upgrade_min_sms: int = 4
    upgrade_min_jurisdictions: int = 2
    upgrade_ceiling: int = 3
    upgrade_min_share: float = 2 / 3
    indirect_both_steps: int = 2
    skew_gap: float = 1 / 3
    key_needs_check: bool = True
    """only ``agreed`` / ``tiebreak`` claim tags may be key items."""
    outcome_min_share: float = 0.5
    """an item measures a claim's outcome when this share of the content stems of one outcome
    term (the label or a search term) occurs in its finding. 0 switches the check off."""
    narrative_cap: int = 2
    """an item that does not measure the outcome starts at most at this level (low)."""
    synonyms: tuple[tuple[str, ...], ...] = ()
    """stem groups that count as the same word (purchases/sales, consumption/intake)."""
    generic: tuple[str, ...] = ()
    """words that never count towards a term's stems (tax, policy, ban, level, average ...)."""
    population: tuple[str, ...] = ()
    """(round 10): population and subject words (adolescent, youth, tenant ...). Like
    ``generic``, they never count towards a term's stems."""
    policy_nouns: tuple[str, ...] = ()
    r3_min_dissents: int = 2
    observational_srma_cap: int = 2
    """an SR/MA whose included studies are not randomised (or unknown) starts at most here
    (low), as GRADE starts observational evidence; R7 can lift it to ``upgrade_ceiling``."""
    """R3: a body is inconsistent when a checked, outcome-measuring dissent is ``agreed``, or when
    this many dissents (opposite findings) exist. One tie-break-only dissent does not trigger it."""
    by_readers: bool = False
    """``argument_studies``: what the readers say a study measured decides, never a word match; only
    studies that measured the claim are in its body, and a key says the same as the body."""
    primary_cap: int = 2
    """a single non-randomised primary study (DiD, ITS, synthetic control, cohort,
    cross-sectional, natural experiment, modelling) starts at most here (low), as does for
    SR/MAs. RCTs keep their own grade; R7 lifts such a body to ``upgrade_ceiling`` at most."""


@dataclass(frozen=True)
class Body:
    """What the rules say about one claim."""

    certainty: Grade | None = None
    direction: Direction | None = None
    evidence_ids: tuple[str, ...] = ()
    key_ids: tuple[str, ...] = ()
    downgrades: tuple[Downgrade, ...] = ()
    upgraded: bool = False
    indirect_only: bool = False
    single_study: bool = False
    unchecked: bool = False
    """The body has items but none is key-eligible (): no certainty, a gap instead."""
    mismatched: tuple[str, ...] = ()
    """body items whose finding does not measure the claim's outcome (narrative for it)."""
    tiebreak_single: bool = False
    """a body of one SR/MA whose only tag on the claim is ``tiebreak``."""
    mechanism: tuple[str, ...] = ()
    """body items that measure the outcome but do not evaluate the reform (never key it)."""
    variants: tuple[str, ...] = ()
    """D36b: key items that are close variants of the lever (one R4 level off)."""
    params_out: tuple[str, ...] = ()
    """body items whose stated parameter is another option's (never key the claim)."""
    design_out: tuple[str, ...] = ()
    """D20b: items tagged on the claim whose design is not an effect design (context only)."""
    tagged: int = 0
    """D20b: papers tagged on the claim, whatever their design."""


_RANDOMISED = re.compile(r"(?<![a-z-])randomi[sz]ed|\bRCTs?\b", re.IGNORECASE)


def srma_of_rcts(item: EvidenceItem) -> bool:
    """the SR/MA says (title, finding or design quote) that it pools randomised trials.
    Unknown counts as non-randomised."""
    text = " ".join((item.title, item.finding_summary, item.design_quote or ""))
    return bool(_RANDOMISED.search(text))


def level_of(item: EvidenceItem) -> int:
    """L(i): the item's own GRADE score, capped for modelling (1) and cross-sectional (2)."""
    return min(GRADE_SCORE[item.grade], DESIGN_CAPS.get(item.design, 4))


def in_body(item: EvidenceItem, claim_id: str) -> bool:
    """An effect design, or ex-post cost accounting, with a tag on the claim."""
    return (
        item.kind is not EvidenceKind.STATISTIC
        and (item.design in EFFECT_DESIGNS or ex_post_cost(item))
        and claim_id in item.claim_findings
    )


def check_status_of(item: EvidenceItem, claim_id: str) -> CheckStatus:
    """The recorded check status of the item's tag on ``claim_id``; on runs before phase 5 it is
    derived from the recorded votes (screener, checker, tie-break), else ``screener_only``."""
    if claim_id in item.claim_status:
        return item.claim_status[claim_id]
    votes = item.stance_votes
    if len(votes) < 2:
        return "screener_only"
    if votes[0].claim_findings.get(claim_id, "none") == votes[1].claim_findings.get(
        claim_id, "none"
    ):
        return "agreed"
    return "tiebreak" if len(votes) >= 3 else "screener_only"


def key_eligible(item: EvidenceItem, claim_id: str, rules: BodyRules) -> bool:
    return not rules.key_needs_check or check_status_of(item, claim_id) != "screener_only"


def _direction(items: Sequence[EvidenceItem], claim_id: str, rules: BodyRules) -> Direction:
    conf = contra = 0.0
    for i in items:
        finding = i.claim_findings[claim_id]
        conf += i.weight * (1 if finding == "confirms" else 0.5 if finding == "mixed" else 0)
        contra += i.weight * (1 if finding == "contradicts" else 0.5 if finding == "mixed" else 0)
    if conf + contra <= 0:
        return "mixed"
    share = conf / (conf + contra)
    if share >= rules.confirm_share:
        return "confirms"
    return "contradicts" if share <= rules.contradict_share else "mixed"


def _upgrade(
    body: Sequence[EvidenceItem], claim_id: str, direction: Direction, rules: BodyRules
) -> bool:
    """R7: consistent quasi-experimental replication from several jurisdictions."""
    if direction == "mixed":
        return False
    strong = [
        i
        for i in body
        if (i.design == "quasi_experimental" and (i.sms or 0) >= rules.upgrade_min_sms)
        or ex_post_cost(i)  # measured costs from several jurisdictions can reach moderate
    ]
    same = [i for i in strong if i.claim_findings[claim_id] == direction]
    against = [i for i in strong if i.claim_findings[claim_id] not in (direction, "mixed")]
    places = {i.jurisdiction for i in same if i.jurisdiction}
    return (
        len(same) >= rules.upgrade_min_items
        and len(same) / len(strong) >= rules.upgrade_min_share - 1e-9
        and len(places) >= rules.upgrade_min_jurisdictions
        and not against
    )


def _near_set(
    body: Sequence[EvidenceItem],
    eligible: Sequence[EvidenceItem],
    key: Sequence[EvidenceItem],
    miss: set[str],
    lv: Callable[[EvidenceItem], int],
    start: int,
    claim_id: str,
    rules: BodyRules,
) -> tuple[list[EvidenceItem], Direction]:
    """R3 near set and its direction.

    Near items are within one level of the start, measure the claim's outcome and carry an
    ``agreed`` or ``tiebreak`` tag (the key items stand in when none does). When that set is mixed,
    opposite findings are dissents. Without an ``agreed`` dissent and with fewer than
    ``r3_min_dissents`` of them (one tie-break dissent against agreed items), the dissents are
    left out, so the set is no longer mixed and R3 does not fire."""
    checked = [
        i for i in body if lv(i) >= start - 1 and i.evidence_id not in miss and i in eligible
    ]
    near = checked or list(key)
    direction = _direction(near, claim_id, rules)
    if direction != "mixed" or len(near) < 2:
        return near, direction
    conf = sum(i.weight for i in near if i.claim_findings[claim_id] == "confirms")
    contra = sum(i.weight for i in near if i.claim_findings[claim_id] == "contradicts")
    lead = "confirms" if conf >= contra else "contradicts"
    against = "contradicts" if lead == "confirms" else "confirms"
    dissent = [i for i in near if i.claim_findings[claim_id] == against]
    agreed = any(check_status_of(i, claim_id) == "agreed" for i in dissent)
    if not dissent or agreed or len(dissent) >= rules.r3_min_dissents:
        return near, direction
    kept = [i for i in near if i not in dissent]
    return kept, _direction(kept, claim_id, rules)


class _WhyFields(TypedDict):
    design_out: tuple[str, ...]
    tagged: int
    params_out: tuple[str, ...]


@dataclass(frozen=True)
class _Why:
    """D20b: what a body records about the tagged items that cannot key it."""

    design_out: tuple[str, ...]
    tagged: int
    params_out: tuple[str, ...]

    def fields(self) -> _WhyFields:
        return {"design_out": self.design_out, "tagged": self.tagged, "params_out": self.params_out}


def body_of(
    claim_id: str,
    items: Sequence[EvidenceItem],
    rules: BodyRules,
    terms: Sequence[str] = (),
    topic: str = "",
    labels: Sequence[str] = (),
    outcome_names: Sequence[str] = (),
    mechanism: frozenset[str] = frozenset(),
    variant: frozenset[str] = frozenset(),
    params_out: frozenset[str] = frozenset(),
    unit: str | None = None,
    held: frozenset[str] = frozenset(),
    measured: Mapping[str, bool] | None = None,
) -> Body:
    """Apply R1-R7 to the body of ``claim_id``; no body means no certainty.

    ``terms`` are the claim outcome's label and search terms (): an item whose finding does
    not measure the outcome is narrative for this claim (start at ``narrative_cap`` at most, never
    an R7 quasi-experiment); ``topic`` is the S0 question (see ``measures_outcome``).
    a body of one SR/MA tagged only ``tiebreak`` is a single study.
    ``mechanism`` (given for reform claims) are items that do not evaluate the reform. They
    stay in the body as narrative and never key it; a body of nothing else that measures the
    outcome has no certainty and shows the ``indirect_only`` gap.
    D36b: ``variant`` items (close variants of the lever) key with one R4 level off. 
    ``params_out`` items state another option's parameter and never key. ex-post cost
    accounting starts at most at ``primary_cap`` (``key_filters.ex_post_cost``). ``unit``: the
    outcome's unit hint (). A close variant never lowers the certainty the other items give:
    when variants key the body, it is also built with them ``held`` as narrative, and the higher
    certainty wins. D14c: ``measured`` (item id -> the graders' v4 ``measures``) decides for
    the items it names; the lexical matcher decides for the rest."""
    judged = measured or {}
    body = sorted(
        (i for i in items if in_body(i, claim_id)), key=lambda i: (-i.weight, i.evidence_id)
    )
    tagged = [
        i for i in items if i.kind is not EvidenceKind.STATISTIC and claim_id in i.claim_findings
    ]
    design_out = tuple(sorted(i.evidence_id for i in tagged if not in_body(i, claim_id)))
    if not body:
        return Body(design_out=design_out, tagged=len(tagged))

    def measures(i: EvidenceItem) -> bool:  # D14c, else the lexical (v3 replies)
        if i.evidence_id in judged:
            return judged[i.evidence_id]
        if rules.by_readers:  # no word match: nobody read whether it measured this
            return False
        return measures_outcome(i, terms, rules, topic, labels, outcome_names, unit)

    off = {i.evidence_id for i in body if not measures(i)}
    mech = {i.evidence_id for i in body if i.evidence_id in mechanism} - off
    params = {i.evidence_id for i in body if i.evidence_id in params_out} - off - mech
    miss = off | mech | params | (held & {i.evidence_id for i in body})  # none of these keys
    why = _Why(design_out, len(tagged), tuple(sorted(params)))

    def lv(i: EvidenceItem) -> int:
        capped = rules.narrative_cap if i.evidence_id in miss else 4
        if i.design in SRMA and not srma_of_rcts(i):  # 
            capped = min(capped, rules.observational_srma_cap)
        if i.design not in SRMA and i.design != "rct":  # 
            capped = min(capped, rules.primary_cap)
        if ex_post_cost(i):  # observational, not a model: the modelling cap does not apply
            return min(GRADE_SCORE[i.grade], capped)
        return min(level_of(i), capped)

    # (v9): an item that does not measure the outcome is never a key item
    eligible = [i for i in body if key_eligible(i, claim_id, rules) and i.evidence_id not in miss]
    mismatched = tuple(sorted(off))
    if mech and len(miss) == len(body):  # only mechanism studies measure the outcome
        return Body(
            evidence_ids=tuple(i.evidence_id for i in body),
            indirect_only=True,
            mismatched=mismatched,
            mechanism=tuple(sorted(mech)),
            **why.fields(),
        )
    if miss and len(miss) == len(body):  # (v9): no item measures the outcome, so no key
        return Body(mismatched=mismatched, mechanism=tuple(sorted(mech)), **why.fields())
    if rules.by_readers:  # only the studies that measured the claim are its body
        body = [i for i in body if i.evidence_id not in off | mech | params]
    if not eligible:  # screener-only tags never set a certainty
        return Body(
            evidence_ids=tuple(i.evidence_id for i in body),
            indirect_only=all(i.indirectness in ("intervention", "both") for i in body),
            single_study=len(body) == 1,
            unchecked=True,
            mismatched=mismatched,
            mechanism=tuple(sorted(mech)),
            **why.fields(),
        )
    start = max(lv(i) for i in eligible)  # R1
    at_start = sorted(
        (i for i in eligible if lv(i) == start), key=lambda i: i.evidence_id in miss
    )  # stable: items that measure the outcome fill the key slots first (weight order kept)
    key = at_start[: rules.key_items]
    near, direction = _near_set(body, eligible, key, miss, lv, start, claim_id, rules)
    if rules.by_readers and direction != "mixed":
        same = [i for i in eligible if i.claim_findings[claim_id] == direction]
        start = max(lv(i) for i in same)
        key = [i for i in same if lv(i) == start][: rules.key_items]
    down: list[Downgrade] = []
    steps = 0
    if all(i.coi is True for i in key):  # R2
        down.append("risk_of_bias")
        steps += 1
    if direction == "mixed":  # R3, and a lone mixed body is inconsistent in itself
        down.append("inconsistency")
        steps += 1
    close = tuple(i.evidence_id for i in key if i.evidence_id in variant)
    indirect = all(i.indirectness not in (None, "none") or i.evidence_id in variant for i in key)
    if indirect:  # R4: population and intervention both indirect is "very serious"
        down.append("indirectness")
        both = all(i.indirectness == "both" and i.evidence_id not in variant for i in key)
        steps += rules.indirect_both_steps if both else 1  # D36b: a close variant is one level
    imprecise = 0  # R5 (the domain caps at -2); R6 is not assessed
    tiebreak_single = (
        len(body) == 1
        and body[0].design in SRMA
        and check_status_of(body[0], claim_id) == "tiebreak"
    )  # 
    imprecise += len(body) == 1 and (body[0].design not in SRMA or tiebreak_single)
    direct_srma = any(i.design in SRMA and i.indirectness in (None, "none") for i in key)
    imprecise += not direct_srma and all(i.effect is None and i.ci is None for i in key)  # R5b
    if imprecise:
        down.append("imprecision")
        steps += imprecise
    # by_readers: nearly every study is of a close variant, and replication still counts for those
    only_variants = rules.by_readers and all(i.evidence_id in variant for i in key)
    upgraded = (
        start <= rules.upgrade_max_start
        and "inconsistency" not in down
        and ("indirectness" not in down or only_variants)
        and _upgrade([i for i in eligible if i.evidence_id not in miss], claim_id, direction, rules)
    )  # R7 (checked items only: one unchecked tag must not decide an upgrade)
    level = start - min(steps, rules.downgrade_cap) + (1 if upgraded else 0)
    if upgraded:
        level = min(level, rules.upgrade_ceiling)
    if close and not held:  # D36b: the body without variant keys may stand higher
        args = (claim_id, items, rules, terms, topic, labels, outcome_names, mechanism)
        alt = body_of(*args, frozenset(), params_out, unit, held=variant, measured=measured)
        # by_readers: a few direct studies must not turn round what all of them say
        turned = rules.by_readers and alt.direction != direction
        better = alt.certainty and GRADE_SCORE[alt.certainty] > min(max(level, 1), 4)
        if better and not turned:
            return alt
    return Body(
        certainty=BY_SCORE[min(max(level, 1), 4)],
        direction=direction,
        evidence_ids=tuple(i.evidence_id for i in body),
        key_ids=tuple(i.evidence_id for i in key),
        downgrades=tuple(down),
        upgraded=upgraded,
        indirect_only=all(i.indirectness in ("intervention", "both") for i in body),
        single_study=len(body) == 1 and (body[0].design not in SRMA or tiebreak_single),
        mismatched=mismatched,
        tiebreak_single=tiebreak_single,
        mechanism=tuple(sorted(mech)),
        variants=close,
        **why.fields(),
    )


# --- pool, claims, gaps -------------------------------------------------------------------------


def pool_of(screened: Sequence[object], claim_ids: Sequence[str]) -> dict[str, dict[str, int]]:
    """Finding counts per claim over every eligible screened item (anything with
    ``claim_findings``), kept or not."""
    out: dict[str, dict[str, int]] = {}
    for k in claim_ids:
        found = [f for s in screened if (f := getattr(s, "claim_findings", {}).get(k))]
        out[k] = {d: found.count(d) for d in ("confirms", "contradicts", "mixed")}
    return out


def _contra_share(findings: Sequence[str]) -> float:
    n = len(findings)
    return (findings.count("contradicts") + findings.count("mixed") / 2) / n if n else 0.0


def with_bodies(
    claims: Sequence[OptionClaim],
    items: Sequence[EvidenceItem],
    kept_options: Sequence[str],
    pools: Mapping[str, Mapping[str, int]],
    rules: BodyRules,
    status_quo: str | None = None,
    outcomes: Sequence[StatOutcome] = (),
    topic: str = "",
    option_labels: Sequence[str] = (),
    option_texts: Mapping[str, str] | None = None,
    *,
    grader_keys: bool = True,
) -> tuple[tuple[OptionClaim, ...], tuple[EvidenceGap, ...], tuple[str, ...]]:
    """Claims of kept options with their bodies, the gaps, and ``claim_keep_skew:<k>`` flags.

    A claim of ``status_quo`` with a twin (``mirror_twin``) takes the twin's body and pool, keeps
    its own statement, and records ``mirror_of``; flag ``claim_mirror:<k>=<twin>``. before the
    bodies are built, a tag on a mirror claim moves to its twin (``reroute_mirror_tags``). ``topic``
    is the S0 question (removes intervention phrases built on its stems). Flag
    ``key_outcome_mismatch:<n>``: n claims whose body holds items that do not measure the outcome.
    a mechanism item (``reform_eval``) never keys a reform claim, and its mirror tag is not
    moved to the twin; the mirror reads the twin's body rebuilt with every tag moved and no 
    filter, so a status quo key from such an item stays. Flags ``key_not_reform:<n>``: n claims
    whose body held mechanism items; ``mirror_tag_held:<n>``: n mirror tags not moved.
    (s1_grade v4 fields, ``grader_keys``): the graders' ``measures`` and ``evaluates`` decide
    and per item, claim and option; the lexical code decides only for items without them.
    Flags ``d14_disagree:<n>`` (claim-item pairs where the lexical matcher, run without the topic
    lists, says otherwise) and ``d36_disagree:<n>`` (item-option pairs) never change a key.
    ``grader_keys=False`` blanks those fields before ``key_inputs`` (the lexical code keys
    every item); the disagree flags are still counted from the graders' fields."""
    terms = {o.outcome_id: (o.name, *o.search_terms) for o in outcomes}
    outcome_names = [o.name for o in outcomes]
    texts = option_texts or {}
    near = rules.by_readers
    graded = key_inputs(claims, items, status_quo, outcomes, topic, option_labels, texts, near=near)
    keys = (
        graded
        if grader_keys or near
        else key_inputs(
            claims, lexical_only(items), status_quo, outcomes, topic, option_labels, texts
        )
    )
    mechanism = keys.mechanism
    reform = {c.claim_id for c in claims if c.option_id != status_quo}

    def body(claim: OptionClaim, pool_items: Sequence[EvidenceItem], sq_view: bool) -> Body:
        k = claim.claim_id
        screened = not sq_view and k in reform  # a status quo view reads every item
        close = keys.close_by.get(k, frozenset())
        direct = keys.direct_by.get(k, frozenset()) - close if screened else frozenset()
        return body_of(
            k,
            as_direct(pool_items, direct) if direct else pool_items,
            rules,
            terms.get(claim.outcome_id, ()),
            topic,
            option_labels,
            outcome_names,
            keys.mechanism_by.get(k, mechanism) if screened else frozenset(),
            (keys.variant_by.get(k, keys.variant) if screened else frozenset()) | close,
            keys.params_out.get(k, frozenset()),
            keys.units.get(claim.outcome_id),
            measured=keys.measured.get(k),
        )

    kept = [c for c in claims if c.option_id in kept_options]
    first = {c.claim_id: body(c, items, False) for c in kept}
    twins = {
        c.claim_id: mirror_twin(c, claims, first, items, kept_options, status_quo, rules)
        for c in kept
    }
    routes = {k: t.claim_id for k, t in twins.items() if t is not None}
    # a mechanism item's tag on a mirror claim never moves to the reform twin; the mirror
    # reads a status quo view of the twin's body built with every tag moved (its keys stay).
    stay = {
        t: frozenset() if near else keys.mechanism_by.get(t, mechanism) for t in routes.values()
    }
    routed = reroute_mirror_tags(items, routes, stay=stay)
    bodies = {c.claim_id: body(c, routed, False) for c in kept} if routes else first
    held_any = any(stay.values())
    sq_items = reroute_mirror_tags(items, routes) if held_any else routed
    by_id = {c.claim_id: c for c in claims}
    sq_bodies = {
        m: body(by_id[t], sq_items, True) if held_any else bodies[t] for m, t in routes.items()
    }
    out: list[OptionClaim] = []
    gaps: list[EvidenceGap] = []
    flags: list[str] = []
    for c in claims:
        if c.option_id not in kept_options:
            out.append(c)
            continue
        twin = twins[c.claim_id]
        source = twin.claim_id if twin is not None else c.claim_id
        b = sq_bodies[c.claim_id] if twin is not None else bodies[c.claim_id]
        read = sq_items if twin is not None else routed
        pool = dict(pools.get(source, {}))
        out.append(
            c.model_copy(
                update={
                    "certainty": b.certainty,
                    "direction": b.direction,
                    # An unchecked body () has no certainty, so it lists no items: the
                    # contract ties evidence_ids to a certainty; the gap names it instead.
                    "evidence_ids": b.evidence_ids if b.certainty is not None else (),
                    "key_ids": b.key_ids,
                    "pool": pool,
                    "downgrades": b.downgrades,
                    "upgraded": b.upgraded,
                    "mirror_of": twin.claim_id if twin is not None else None,
                }
            )
        )
        if twin is not None:
            flags.append(f"claim_mirror:{c.claim_id}={twin.claim_id}")
        gap = gap_of(c, b, near)
        if gap is not None:
            gaps.append(gap)
        if b.evidence_ids and sum(pool.values()):
            body_findings = [
                i.claim_findings[source] for i in read if i.evidence_id in b.evidence_ids
            ]
            pooled = ["contradicts"] * pool.get("contradicts", 0) + ["mixed"] * pool.get("mixed", 0)
            pooled += ["confirms"] * pool.get("confirms", 0)
            if abs(_contra_share(pooled) - _contra_share(body_findings)) > rules.skew_gap:
                flags.append(f"claim_keep_skew:{c.claim_id}")
    used = [b for k, b in bodies.items() if k not in routes]
    n_mismatch = sum(bool(b.mismatched) for b in used)
    if n_mismatch:
        flags.append(f"key_outcome_mismatch:{n_mismatch}")
    n_mechanism = sum(bool(b.mechanism) for b in used)
    if n_mechanism:  # reform claims whose body held mechanism items (kept off their keys)
        flags.append(f"key_not_reform:{n_mechanism}")
    conflicts = mirror_conflicts(items, routes, stay=stay)
    if conflicts:  # D21b: mirror tags dropped for the item's own tag on the reform twin
        flags.append(f"mirror_conflict:{conflicts}")
    held = sum(
        m in i.claim_findings and i.evidence_id in stay[t] for i in items for m, t in routes.items()
    )
    if held:  # mirror tags of mechanism items not moved to the reform twin
        flags.append(f"mirror_tag_held:{held}")
    plain = lexical_rules(rules)  # the check never reads the topic lists
    d14 = sum(
        graded.measured[c.claim_id][i.evidence_id]
        != measures_outcome(
            i, terms.get(c.outcome_id, ()), plain, topic, option_labels, outcome_names,
            keys.units.get(c.outcome_id),
        )
        for c in kept
        if c.claim_id not in routes
        for i in routed
        if in_body(i, c.claim_id) and i.evidence_id in graded.measured.get(c.claim_id, {})
    )  # fmt: skip
    d36 = graded.d36_split
    flags += [f"{f}:{n}" for f, n in (("d14_disagree", d14), ("d36_disagree", d36)) if n]
    return tuple(out), tuple(gaps), tuple(flags)


TAG_RANK = {"agreed": 2, "tiebreak": 1, "screener_only": 0}


Stay = frozenset[str] | Mapping[str, frozenset[str]]
"""Items whose mirror tags never move: one set, or one per twin claim id (, per option)."""


def _stays(stay: Stay, twin: str) -> frozenset[str]:
    return stay if isinstance(stay, frozenset) else stay.get(twin, frozenset())


def reroute_mirror_tags(
    items: Sequence[EvidenceItem], routes: Mapping[str, str], stay: Stay = frozenset()
) -> tuple[EvidenceItem, ...]:
    """move each item's tag on a mirror claim (``routes``: mirror id -> twin id) to the twin,
    with the same value and check status; the mirror tag is dropped (the claim reads the twin's
    body). When the item already has a tag on the twin the better check wins (agreed, then
    tiebreak, then screener-only); on equal status the twin's own tag stays. Items are copied.
    the tags of items in ``stay`` (mechanism evidence) are not moved. D21b: when the twin's
    own tag disagrees with the moved one, the twin's own (direct) tag wins whatever its status
    (``mirror_conflicts`` counts these)."""
    out: list[EvidenceItem] = []
    for item in items:
        moving = {
            m: t
            for m, t in routes.items()
            if m in item.claim_findings and item.evidence_id not in _stays(stay, t)
        }
        if not moving:
            out.append(item)
            continue
        findings = dict(item.claim_findings)
        status = {k: check_status_of(item, k) for k in findings}
        for mirror, twin in moving.items():
            value, state = findings.pop(mirror), status.pop(mirror)
            if twin in findings and findings[twin] != value:
                continue  # D21b: the direct tag wins; the mirror tag is dropped
            if twin not in findings or TAG_RANK[state] > TAG_RANK[status[twin]]:
                findings[twin], status[twin] = value, state
        out.append(item.model_copy(update={"claim_findings": findings, "claim_status": status}))
    return tuple(out)


def mirror_conflicts(
    items: Sequence[EvidenceItem], routes: Mapping[str, str], stay: Stay = frozenset()
) -> int:
    """D21b: mirror tags dropped because the item's direct tag on the twin disagrees."""
    return sum(
        m in i.claim_findings
        and t in i.claim_findings
        and i.claim_findings[m] != i.claim_findings[t]
        for i in items
        for m, t in routes.items()
        if i.evidence_id not in _stays(stay, t)
    )


OPPOSITE_ROLE = {"benefit": "harm", "harm": "benefit"}


def mirror_twin(
    claim: OptionClaim,
    claims: Sequence[OptionClaim],
    bodies: Mapping[str, Body],
    items: Sequence[EvidenceItem],
    kept_options: Sequence[str],
    status_quo: str | None,
    rules: BodyRules,
) -> OptionClaim | None:
    """twin of a status quo claim: a kept reform option's claim on the same outcome with the
    opposite role (the status quo's benefit avoids a reform's harm; its harm forgoes a reform's
    benefit). Several candidates: most key-eligible items in the body, then the larger body, then
    the lower claim id. None for a reform claim or when no reform claim shares the outcome."""
    if status_quo is None or claim.option_id != status_quo:
        return None
    twins = [
        t
        for t in claims
        if t.option_id != status_quo
        and t.option_id in kept_options
        and t.outcome_id == claim.outcome_id
        and t.role == OPPOSITE_ROLE[claim.role]
        and t.claim_id in bodies
    ]
    by_id = {i.evidence_id: i for i in items}

    def rank(t: OptionClaim) -> tuple[int, int, str]:
        body = bodies[t.claim_id]
        keyable = sum(
            key_eligible(by_id[e], t.claim_id, rules) for e in body.evidence_ids if e in by_id
        )
        return (-keyable, -len(body.evidence_ids), t.claim_id)

    return min(twins, key=rank) if twins else None


# --- q_o ----------------------------------------------------------------------------------------


def option_grade(benefit: OptionClaim | None) -> Grade:
    """G_o from the body of an option's benefit claim (design sec. 5); harm bodies never enter."""
    if benefit is None or benefit.certainty is None or benefit.direction == "contradicts":
        return Grade.VERY_LOW
    if benefit.direction == "mixed":
        return BY_SCORE[max(1, GRADE_SCORE[benefit.certainty] - 1)]
    return benefit.certainty


def lexical_only(items: Sequence[EvidenceItem]) -> list[EvidenceItem]:
    """the items with the graders' ``evaluates``/``measures`` blanked (GRADE kept)."""
    return [
        i.model_copy(update={"evaluates": {}, "measures": {}}) if i.evaluates or i.measures else i
        for i in items
    ]


def option_grades_from_bodies(
    claims: Sequence[OptionClaim], option_ids: Sequence[str], picked: bool = False
) -> dict[str, Grade]:
    """q_o input per option, same type as the legacy ``option_grades`` (S5 is unchanged).
    ``picked``: ``claims`` are the claim each option's q_o reads (), whatever its role."""
    benefit = {c.option_id: c for c in claims if picked or c.role == "benefit"}
    return {o: option_grade(benefit.get(o)) for o in option_ids}
