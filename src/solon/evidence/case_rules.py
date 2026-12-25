"""a case is an enacted policy that was in force. Pure text and claim checks for S1 cases.

- ``is_not_policy``: guidelines and recommendations (medical or professional societies), voluntary
  industry codes and proposals are not policy cases.
- ``not_in_force``: enjoined, struck down, repealed before the period starts, or not yet in force.
  A missing status is "unknown" and keeps today's behaviour; only the case's own words can flip it.
- ``case_params`` / ``option_params`` / ``params_mismatch`` / ``params_match``: the key parameter of
  a measure against an option's definition, where it is structured: an age number, flat against
  tiered, a broad against a targeted scope. A dimension that either side does not state is not
  checked, so an unclear parameter never moves or drops a case.
- ``contradicts_keys``: a verdict against the case's own keyed items (failed while they confirm the
  option's benefit, worked while they contradict it).
- ``supports_unbacked`` (D34b): a case's ``supports`` tag against its own keyed items (they all
  contradict the supported option's benefit, or every finding on it is "mixed").
- ``sources_not_case`` (D34b): every cited item is an attitudes survey or says the policy has not
  yet been adopted, by generic design and status words, never topic words."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from solon.core.contracts.s01_evidence import CaseOutcome, OptionClaim

_NOT_POLICY_WORDS = re.compile(
    r"\b(guidelines?|recommendations?|advisory|voluntary|pledge|position statement|"
    r"consensus statement|code of (?:practice|conduct)|white paper)\b",
    re.I,
)
_BODY_WORDS = re.compile(
    r"\b(society|association|academy|college of|paediatric|pediatric|medical council)\b", re.I
)
_LAW_WORDS = re.compile(
    r"\b(act|acts|law|laws|bill|ordinance|regulations?|decree|statute|tax|levy|ban|"
    r"amendment|legislation|cap|control)\b",
    re.I,
)
NOT_POLICY_INSTRUMENTS = frozenset(
    {
        "guideline",
        "recommendation",
        "voluntary_code",
        "code_of_practice",
        "proposal",
        "study",
        "trend",
        "policy_trend",
        "survey",
    }
)
NOT_IN_FORCE_STATUSES = frozenset(
    {
        "enjoined",
        "struck_down",
        "not_yet_in_force",
        "never_in_force",
        "suspended",
        "proposed",
        "planned",
        "pending",
        "under_consideration",
    }
)
_NOT_IN_FORCE_TEXT = re.compile(
    r"\b(enjoined|preliminary injunction|struck down|declared unconstitutional|"
    r"never (?:took|came into) (?:effect|force)|(?:has|have) not (?:yet )?(?:taken|come into) "
    r"(?:effect|force)|not yet in (?:force|effect))\b",
    re.I,
)
_YEAR = re.compile(r"\b(1[89]\d\d|20\d\d)\b")


def is_not_policy(policy: str, instrument: str = "unknown") -> bool:
    """A guideline, recommendation, society statement, voluntary code or proposal."""
    if instrument in NOT_POLICY_INSTRUMENTS:
        return True
    if _NOT_POLICY_WORDS.search(policy):
        return True
    return bool(_BODY_WORDS.search(policy)) and not _LAW_WORDS.search(policy)


_ATTITUDE = re.compile(
    r"\b(attitudes?|perceptions?|opinions?|public support|perspectives?|willingness|"
    r"acceptability|acceptance|preferences?)\b",
    re.I,
)
_SURVEY = re.compile(
    r"\b(survey(?:s|ed)?|questionnaires?|polls?|interviews?|focus groups?|respondents)\b", re.I
)
_NOT_YET = re.compile(
    r"\b(?:(?:has|have|had) not yet (?:\w+ )?|not yet (?:been )?)"
    r"(?:considered|adopted|enacted|introduced|implemented|passed|approved)\b"
    r"|\bprospective (?:study|survey)\b|\bunder consideration\b|\bis being considered\b",
    re.I,
)
_EVALUATION = re.compile(
    r"difference[- ]in[- ]differences?|diff[- ]in[- ]diff|regression discontinuity|"
    r"synthetic control|"
    r"event[- ]study|quasi[- ]experiment\w*|natural experiment|randomi[sz]ed|"
    r"interrupted time[- ]series|panel (?:data|regression)|instrumental variable|meta[- ]analysis|"
    r"systematic review",
    re.I,
)


def not_a_case_source(text: str) -> bool:
    """An item that only surveys attitudes, or says the policy has not yet been adopted, and shows
    no outcome-evaluation design: it cannot show that a measure was in force and what followed."""
    if _EVALUATION.search(text):
        return False
    return bool(_NOT_YET.search(text)) or bool(_ATTITUDE.search(text) and _SURVEY.search(text))


def sources_not_case(texts: Sequence[str]) -> bool:
    """D34b: a case whose cited items are all attitude surveys or proposal-only is not a case."""
    return bool(texts) and all(not_a_case_source(t) for t in texts)


def in_force_year(value: object) -> int | None:
    """A year between 1800 and 2100, else ``None`` (a model's "present" or null)."""
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        return None
    try:
        year = int(value)
    except ValueError:
        return None
    return year if 1800 <= year <= 2100 else None


def _period_years(period: str) -> tuple[int | None, int | None]:
    years = [int(y) for y in _YEAR.findall(period)]
    return (years[0], years[-1]) if years else (None, None)


def not_in_force(
    status: str,
    summary: str,
    period: str,
    in_force_from: int | None = None,
    in_force_until: int | None = None,
) -> bool:
    """Enjoined, struck down, repealed before the evidence period, or not yet in force."""
    if status in NOT_IN_FORCE_STATUSES or _NOT_IN_FORCE_TEXT.search(summary):
        return True
    start, end = _period_years(period)
    if in_force_until is not None and start is not None and in_force_until < start:
        return True
    return in_force_from is not None and end is not None and in_force_from > end


@dataclass(frozen=True)
class Params:
    """The structured parameters of a measure or an option; ``None`` is not stated."""

    age: int | None = None
    no_age: bool = False  # the option sets no age threshold
    shape: str | None = None  # "flat" | "tiered"
    scope: str | None = None  # "broad" | "targeted"


_AGE = re.compile(
    r"\b(?:under|below|(?:minimum|age[sd]?)(?: age)?(?: of| at)?)[ -]+(\d{1,2})\b(?![ ]?%)"
    r"|\b(\d{1,2})[ -]years?[ -]old\b|\b(\d{1,2})-year-olds?\b",
    re.I,
)
_NO_AGE = re.compile(
    r"\b(?:no|not|without|do not|don't|never)\b[^.;]{0,30}\b(?:minimum|threshold|age)\b", re.I
)
_FLAT = re.compile(
    r"\b(flat|fixed|uniform|volumetric|per[- ](?:litre|liter|oz|ounce|gram|volume))\b|¢/oz"
    r"|/\s?(?:litre|liter|oz)\b",
    re.I,
)
_TIERED = re.compile(
    r"\b(tiered|tiers?|graduated|banded|sugar[- ]content|sugar[- ]based|higher rates? on|"
    r"more sugar)\b",
    re.I,
)
_REGARDLESS = re.compile(r"regardless of [^.,;]*", re.I)
_BROAD = re.compile(r"\b(broad(?:ly)?|statewide|nationwide|national|across (?:most|all))\b", re.I)
_TARGETED = re.compile(r"\b(target\w*|selective\w*|designated|pressure zones?|only in)\b", re.I)


def _age_of(text: str) -> int | None:
    ages = {int(n) for m in _AGE.finditer(text) for n in m.groups() if n and 6 <= int(n) <= 25}
    return next(iter(ages)) if len(ages) == 1 else None


def _one(text: str, a: re.Pattern[str], b: re.Pattern[str], names: tuple[str, str]) -> str | None:
    has_a, has_b = bool(a.search(text)), bool(b.search(text))
    if has_a == has_b:
        return None
    return names[0] if has_a else names[1]


def _shape_of(text: str) -> str | None:
    return _one(_REGARDLESS.sub("", text), _FLAT, _TIERED, ("flat", "tiered"))


def case_params(policy: str, key_parameter: str, summary: str) -> Params:
    """A case's parameters: the age from its name, key parameter or summary; the shape and scope
    only from its name and key parameter (a summary may discuss the alternatives)."""
    own = f"{policy} {key_parameter}"
    return Params(
        age=_age_of(f"{own} {summary}"),
        shape=_shape_of(own),
        scope=_one(own, _BROAD, _TARGETED, ("broad", "targeted")),
    )


def option_params(label: str, description: str) -> Params:
    text = f"{label}. {description}"
    negated = bool(_NO_AGE.search(text))
    age = _age_of(text)
    return Params(
        age=None if negated else age,
        no_age=negated,
        shape=_shape_of(text),
        scope=_one(text, _BROAD, _TARGETED, ("broad", "targeted")),
    )


def params_mismatch(case: Params, option: Params) -> bool:
    """True when a dimension both sides state differs (a case with an age against an option with no
    age threshold counts)."""
    if case.age is not None and (option.no_age or option.age not in (None, case.age)):
        return True
    if case.shape and option.shape and case.shape != option.shape:
        return True
    return bool(case.scope and option.scope and case.scope != option.scope)


def params_match(case: Params, option: Params) -> bool:
    """No mismatch, and at least one dimension is stated by both and equal."""
    if params_mismatch(case, option):
        return False
    return (
        (case.age is not None and case.age == option.age)
        or (case.shape is not None and case.shape == option.shape)
        or (case.scope is not None and case.scope == option.scope)
    )


def contradicts_keys(
    outcome: CaseOutcome,
    policy_option: str | None,
    evidence_ids: Sequence[str],
    claims: Sequence[OptionClaim],
) -> bool:
    """A failed case whose cited items key the option's benefit claims as confirmed, or a worked
    case whose cited items key them as contradicted. Mirror claims and harm claims do not count,
    and mixed directions among the cited keys settle nothing."""
    if outcome not in (CaseOutcome.FAILED, CaseOutcome.WORKED) or policy_option is None:
        return False
    cited = set(evidence_ids)
    directions = {
        c.direction
        for c in claims
        if c.option_id == policy_option
        and c.role == "benefit"
        and c.mirror_of is None
        and c.direction in ("confirms", "contradicts")
        and cited & set(c.key_ids)
    }
    wrong = "confirms" if outcome == CaseOutcome.FAILED else "contradicts"
    return directions == {wrong}


def mixed_evidence(
    outcome: CaseOutcome,
    policy_option: str | None,
    evidence_ids: Sequence[str],
    claims: Sequence[OptionClaim],
    findings: Mapping[str, Mapping[str, str]],
) -> bool:
    """A worked or failed verdict needs a cited item whose finding on the option's claims agrees
    with it. When the cited items do carry findings on those claims and every one is "mixed" (none
    confirms, none contradicts), the verdict is unsupported. No findings at all settles nothing."""
    if outcome not in (CaseOutcome.FAILED, CaseOutcome.WORKED) or policy_option is None:
        return False
    own = {c.claim_id for c in claims if c.option_id == policy_option and c.mirror_of is None}
    votes = {v for e in evidence_ids for k, v in findings.get(e, {}).items() if k in own}
    return bool(votes) and votes == {"mixed"}


def supports_unbacked(
    supports: str | None,
    outcome: CaseOutcome,
    evidence_ids: Sequence[str],
    claims: Sequence[OptionClaim],
    findings: Mapping[str, Mapping[str, str]],
) -> bool:
    """D34b: a worked or failed case's ``supports`` option is against the case's own items. Its
    benefit claims keyed by the cited items are all contradicted, or every cited finding on its
    claims is "mixed". Mirror claims, and an option with no cited keys or findings, settle
    nothing."""
    if outcome not in (CaseOutcome.FAILED, CaseOutcome.WORKED) or supports is None:
        return False
    cited = set(evidence_ids)
    directions = {
        c.direction
        for c in claims
        if c.option_id == supports
        and c.role == "benefit"
        and c.mirror_of is None
        and c.direction in ("confirms", "contradicts")
        and cited & set(c.key_ids)
    }
    if directions == {"contradicts"}:
        return True
    return mixed_evidence(CaseOutcome.WORKED, supports, evidence_ids, claims, findings)
