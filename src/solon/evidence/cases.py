"""S1 country cases: places that tried a policy and what happened (feeds S6's case beats).

One utility model reads the kept evidence and names up to ``max_cases`` cases, each tied to the
evidence ids that support it. Ids that do not exist are rejected by the check, so a case never
cites a source that is not in the pack. Each case also names the debated option it supports (or
none), with a one-line reason that is stored on the ``Case``; an id that is not a debated option,
or a tag without a reason, is rejected the same way. A worked case supports its option; a failed
case supports another option only when the evidence shows that option was the alternative tried.
S6 gives each case to the side it supports. ``cases_thin`` is the flag S5/S6 read.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence

from solon.core.contracts.s00_framing import Option
from solon.core.contracts.s01_evidence import Case, CaseOutcome, EvidenceItem, OptionClaim
from solon.core.stage import StageContext
from solon.evidence.argument_studies import OPTION_FIELD, OPTION_JSON, OPTION_RULE, rules
from solon.evidence.case_entry import CaseEntry, normalize_country
from solon.evidence.case_rules import (
    case_params,
    contradicts_keys,
    is_not_policy,
    mixed_evidence,
    not_in_force,
    option_params,
    params_match,
    params_mismatch,
    sources_not_case,
    supports_unbacked,
)
from solon.evidence.cases_check import second_look
from solon.evidence.pack import truncate
from solon.evidence.prep import Step
from solon.evidence.world_claims import CASE_RULE, CHECK_RULE, plain_cases
from solon.llm import StructuredError
from solon.llm.judging import Judge, Reply, ask_utility

__all__ = ["CaseEntry", "normalize_country"]
MIN_CASES = 2


class CasesReply(Reply):
    cases: tuple[CaseEntry, ...] = ()


_STATUS_QUO_ID = re.compile(r"(^no_|status_?quo|nothing|^keep|^leave|^maintain|^retain|current)")
_STATUS_QUO_LABEL = re.compile(
    r"^(do not|don't|no\b|leave|keep|maintain|retain|set no|status quo|current|do nothing)"
    r"|\bstatus quo\b|\bno new\b",
    re.IGNORECASE,
)
_REPEAL = re.compile(r"\b(repeal\w*|abolish\w*|scrap\w*|lift\w*|revok\w*|rescind\w*|ended)\b", re.I)


def is_status_quo(option: Option) -> bool:
    """The option that keeps things as they are (no framing flag exists, so by its id and label)."""
    return bool(_STATUS_QUO_ID.search(option.option_id) or _STATUS_QUO_LABEL.search(option.label))


def status_quo_ids(options: Sequence[Option], planned: str | None = None) -> tuple[str, ...]:
    """The status-quo option ids: the claim plan's ``planned`` one when it names a kept option,
    otherwise the id/label regex."""
    if planned is not None and any(o.option_id == planned for o in options):
        return (planned,)
    return tuple(o.option_id for o in options if is_status_quo(o))


def cases_thin(
    cases: Sequence[Case], option_ids: Sequence[str], status_quo: Sequence[str] = ()
) -> bool:
    """Fewer than two cases, or a debated option with no case that supports it.

    S6 gives each side one case that supports its option, so one option with no case of its own
    leaves Part 2 without case beats. ``option_ids`` are the debated (kept) options. The status
    quo (``status_quo``) is exempt: nobody enacted it, so it needs no case of its own (a repeal
    case counts for it when one exists, see ``repeal_to_status_quo``).
    """
    if len(cases) < MIN_CASES:
        return True
    needed = set(option_ids) - set(status_quo)
    return not needed <= {c.supports for c in cases}


def repeal_to_status_quo(
    entries: Sequence[CaseEntry], status_quo: Sequence[str]
) -> list[CaseEntry]:
    """With exactly one status-quo option, an untagged case about a repeal supports it."""
    if len(status_quo) != 1:
        return list(entries)
    return [
        e.model_copy(
            update={
                "supports": status_quo[0],
                "supports_reason": e.supports_reason.strip()
                or "a repeal returns to the status quo",
            }
        )
        if e.supports is None and _REPEAL.search(e.policy)
        else e
        for e in entries
    ]


_POLICY_FILLER = frozenset({"the", "of", "and", "act", "law", "bill", "for", "on", "in"})


def _policy_words(policy: str) -> frozenset[str]:
    words = re.findall(r"[a-z0-9]+", policy.lower())
    return frozenset(w for w in words if w not in _POLICY_FILLER)


def same_policy(a: CaseEntry, b: CaseEntry) -> bool:
    x, y = _policy_words(a.policy), _policy_words(b.policy)
    return a.country == b.country and bool(x and y) and (x <= y or y <= x)


def one_side(e: CaseEntry) -> CaseEntry:
    """A failed case does not support its own option: then it supports none."""
    if e.outcome == CaseOutcome.FAILED and e.supports == e.policy_option:
        return e.model_copy(update={"supports": None, "supports_reason": ""})
    return e


def same_measure(a: CaseEntry, b: CaseEntry) -> bool:
    """``same_policy``, or one country, a shared source and names that share most of their words
    ("deployments of X by Y" and "trials of X by Y")."""
    x, y = _policy_words(a.policy), _policy_words(b.policy)
    few = min(len(x), len(y))
    alike = bool(few) and len(x & y) >= few * 2 / 3
    return same_policy(a, b) or (
        a.country == b.country and alike and bool(set(a.evidence_ids) & set(b.evidence_ids))
    )


def one_per_policy(
    entries: Sequence[CaseEntry], same: Callable[[CaseEntry, CaseEntry], bool] = same_policy
) -> list[CaseEntry]:
    """One case per (country, policy). Of a pair, the case that names the option it
    supports wins, else the first; it keeps the position of the first."""
    groups: list[list[CaseEntry]] = []
    for e in entries:
        for g in groups:
            if same(g[0], e):
                g.append(e)
                break
        else:
            groups.append([e])
    return [next((e for e in g if e.supports is not None), g[0]) for g in groups]


def fit_option(
    e: CaseEntry, options: Sequence[Option], status_quo: Sequence[str]
) -> CaseEntry | None:
    """the case maps to an option only if its key parameter matches the option's definition.

    A measure whose own option mismatches moves to the matching option, or is dropped (``None``)
    when none matches. A worked or mixed case supports its own option, so a different supported
    option whose parameter mismatches is moved to it. A failed case keeps the alternative it
    supports. The entry is returned unchanged (the same object) when nothing moves."""
    if _REPEAL.search(e.policy):
        return e
    case = case_params(e.policy, e.key_parameter, e.outcome_summary)
    params = {o.option_id: option_params(o.label, o.description) for o in options}

    def bad(option_id: str | None) -> bool:
        return option_id in params and params_mismatch(case, params[option_id])

    candidates = [
        o.option_id
        for o in options
        if o.option_id not in status_quo and params_match(case, params[o.option_id])
    ]
    own = e.policy_option
    update: dict[str, object] = {}
    if bad(own):
        if not candidates:
            return None
        own = candidates[0]
        update["policy_option"] = own
        if e.supports == own and e.outcome == CaseOutcome.FAILED:
            update.update(supports=None, supports_reason="")
    sup = update.get("supports", e.supports)
    if sup is not None and e.outcome != CaseOutcome.FAILED and sup != own and bad(str(sup)):
        target = own if own in params else (candidates[0] if candidates else None)
        update.update(
            supports=target,
            supports_reason="moved to the option whose parameter the measure matches"
            if target
            else "",
        )
    return e.model_copy(update=update) if update else e


def extract_cases(
    ctx: StageContext,
    items: Sequence[EvidenceItem],
    *,
    question: str,
    options: Sequence[Option],
    model: Judge,
    max_cases: int,
    status_quo: str | None = None,
    claims: Sequence[OptionClaim] = (),
    step: Step | None = None,
    plain: bool = False,
    studies: bool = False,
) -> tuple[tuple[Case, ...], tuple[str, ...]]:
    """Ask for cases. An unusable reply gives no cases and the flag ``cases_failed``. With
    ``step`` its writer is asked instead of ``model`` and another company reads every case
    (``cases_check``). With ``plain`` no case calls anything the only, first or largest in the
    world (``world_claims``). With ``studies`` (``argument_studies``) a case is an example of an
    option for both companies, one measure is one case, and a case that says the opposite of its
    own key study goes."""
    if not items:
        return (), ()
    known = {i.evidence_id for i in items}
    option_ids = {o.option_id for o in options}
    values = {
        "question": question,
        "options": "\n".join(
            f"- {o.option_id}: {o.label}" + (f" ({o.description})" if o.description else "")
            for o in options
        ),
        "evidence": "\n".join(
            f"[{i.evidence_id}] {i.title}: {truncate(i.chunk_text, 500)}" for i in items
        ),
        "max_cases": max_cases,
        "world_rule": CASE_RULE if plain else "",
        "world_check": CHECK_RULE if plain else "",
        **rules(
            studies,
            option_rule=OPTION_RULE,
            option_field=OPTION_FIELD,
            option_json=OPTION_JSON,
        ),
    }

    def problem(entries: Sequence[CaseEntry]) -> str | None:
        for entry in (e for e in entries if e.enacted):
            unknown = sorted(set(entry.evidence_ids) - known)
            if unknown:
                return f"evidence ids {unknown} are not in the list; cite only listed ids"
            if entry.supports is not None and entry.supports not in option_ids:
                return (
                    f"supports {entry.supports!r} is not an option; "
                    f"use one of {sorted(option_ids)} or null"
                )
            if (
                not studies  # there the support goes, not the whole list (``one_side``)
                and entry.outcome == CaseOutcome.FAILED
                and entry.supports is not None
                and entry.supports == entry.policy_option
            ):
                return (
                    f"case {entry.country} {entry.policy!r} failed, so it cannot support its own "
                    f"option {entry.supports!r}; give the alternative that was tried, or null"
                )
            if entry.supports is not None and not entry.supports_reason.strip():
                return "give a one-line supports_reason for every case that names an option"
        return None

    def check(reply: CasesReply) -> str | None:
        wrong = problem(reply.cases)
        if wrong is None and sum(e.enacted for e in reply.cases) > max_cases:
            return f"name at most {max_cases} cases"
        return wrong

    flags: list[str] = []
    try:
        reply = ask_utility(
            ctx,
            "s1_cases",
            values,
            (step.writer if step else model).model_id,
            CasesReply,
            check=check,
            flags=flags,
            exclude_vendors=step.writer_excludes if step else (),
        )
    except StructuredError:
        return (), ("cases_failed",)
    enacted_all = [one_side(e) if studies else e for e in reply.cases if e.enacted]
    sq_ids = status_quo_ids(options, status_quo)
    same = same_measure if studies else same_policy
    enacted = repeal_to_status_quo(one_per_policy(enacted_all, same), sq_ids)
    if len(enacted_all) < len(reply.cases):
        flags.append(f"cases_dropped_not_enacted:{len(reply.cases) - len(enacted_all)}")
    if len(enacted) < len(enacted_all):
        flags.append(f"cases_deduped:{len(enacted_all) - len(enacted)}")
    if plain:  # before the second company reads them: it would leave out the whole case
        enacted = plain_cases(enacted, flags)
    if step is not None:  # last, so no rule above gives a disputed case an option again
        enacted = second_look(ctx, enacted, step, values, problem, same, flags, studies)
        if plain:  # the cases it added
            enacted = plain_cases(enacted, flags)
    findings = {i.evidence_id: i.claim_findings for i in items}
    texts = {i.evidence_id: f"{i.title} {i.chunk_text}" for i in items}
    cases_out: list[Case] = []
    for n, e in enumerate(enacted, start=1):
        cid = f"case{n:02d}"
        if is_not_policy(e.policy, e.instrument):
            flags.append(f"case_dropped:not_policy:{cid}")
            continue
        if not_in_force(e.status, e.outcome_summary, e.period, e.in_force_from, e.in_force_until):
            flags.append(f"case_not_in_force:{cid}")
            continue
        if sources_not_case([texts[i] for i in e.evidence_ids if i in texts]):
            flags.append(f"case_dropped:sources_not_case:{cid}")
            continue
        if not {"policy_option", "supports"} <= e.model_fields_set:
            flags.append(f"case_option_missing:{cid}")  # kept as context; it supports no option
            e = e.model_copy(update={"supports": None, "supports_reason": ""})
        fitted = fit_option(e, options, sq_ids)
        if fitted is None:
            flags.append(f"case_option_mismatch:{cid}")
            continue
        if fitted is not e:
            flags.append(f"case_option_mismatch:{cid}")
        outcome, supports, reason = fitted.outcome, fitted.supports, fitted.supports_reason.strip()
        if fitted.enacted_year is None:
            flags.append(f"case_year_unknown:{cid}")
        if outcome in (CaseOutcome.MIXED, CaseOutcome.UNCLEAR) and supports is not None:
            flags.append(f"case_mixed_supports_dropped:{cid}")  # D34b: it argues for no option
            supports, reason = None, ""
        if supports_unbacked(supports, outcome, fitted.evidence_ids, claims, findings):
            flags.append(f"case_supports_unbacked:{cid}")
            supports, reason = None, ""
        if contradicts_keys(outcome, fitted.policy_option, fitted.evidence_ids, claims):
            flags.append(f"case_contradicts_keys:{cid}")
            if studies:  # the study and the case cannot both be right: the study stays
                continue
            outcome, supports, reason = CaseOutcome.UNCLEAR, None, ""
        elif mixed_evidence(outcome, fitted.policy_option, fitted.evidence_ids, claims, findings):
            flags.append(f"case_mixed_evidence:{cid}")
            outcome, supports, reason = CaseOutcome.UNCLEAR, None, ""
        cases_out.append(
            Case(
                case_id=cid,
                country=fitted.country,
                un_region=fitted.un_region,
                period=fitted.period,
                policy=fitted.policy.strip(),
                enacted_year=fitted.enacted_year,
                outcome=outcome,
                outcome_summary=fitted.outcome_summary,
                evidence_ids=tuple(dict.fromkeys(fitted.evidence_ids)),
                supports=supports,
                supports_reason=reason,
                status=fitted.status,
                instrument=fitted.instrument,
                key_parameter=fitted.key_parameter,
                in_force_from=fitted.in_force_from,
                in_force_until=fitted.in_force_until,
            )
        )
    cases = tuple(cases_out)
    if studies and not cases_out:
        flags.append(f"cases_none:{len(enacted_all)}")
    return cases, tuple(flags)
