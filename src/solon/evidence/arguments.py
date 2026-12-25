"""The arguments each side really makes come first (``[s1_evidence] argument_writers``).

Until 2026-12-24 the claim plan started from what can be measured. So the strongest argument of a
side was missing when it was one of principle (freedom, privacy, equal treatment), and a rule that
only counted claims was met with filler. Now:

1. Two AIs of two companies (``argument_writers``) each name, for every option, up to
   ``MAX_NAMED`` arguments its supporters make most often, strongest first (``s1_arguments``). They
   do not see each other's list, and the second sees the options in the opposite order. Each
   argument is a ``fact`` (a study could speak to it) or a ``value``.
2. An AI of a third company says which entries are the same argument (``s1_arguments_match``) and
   of what kind each is. When it and the writer disagree on the kind, the argument is a fact.
   An effect and a principle stay two arguments, because only the first can be checked. When one
   AI gave the effect and the other the principle of one reason, both count as named by both.
3. Code ranks: what an AI calls the strongest, then what both named, then by place. Every option
   keeps the same number: ``KEEP``, or 2 for all when one option has only 2. At least one that both
   named is kept, else the stage stops. When an AI had a value argument in its first two, one value
   argument is kept too. The words are those of the AI that placed the argument higher. When places
   tie, the first list goes first; the question id decides whose that is.
4. A fact argument becomes a claim to search studies for, in its own words
   (``s1_argument_claims`` adds what to measure and how to search). A value argument is not
   searched.

With two options, one of which keeps things as they are, every claim is about the policy: a benefit
when it speaks for it, a harm when it speaks for leaving it. ``minus_claims`` gives the other option
the same claim from the other side, on the same studies. Otherwise each option has the claims that
speak for it, and nothing is called an argument against one: with three options, an argument against
one does not say which of the others it is for.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Literal

from solon.core.contracts.s00_framing import S0Framing
from solon.core.contracts.s01_evidence import (
    Argument,
    ArgumentList,
    Arguments,
    MatchedEntry,
    NamedArgument,
)
from solon.core.contracts.topic import Criterion
from solon.core.ids import PackId
from solon.core.stage import StageContext, StageError
from solon.evidence.argument_studies import OUTCOME_RULE, rules
from solon.evidence.cases import is_status_quo
from solon.evidence.claim_cache import ClaimPlan
from solon.evidence.claim_coverage import option_line
from solon.evidence.outcomes import CLAIM_STATEMENT_MAX, Claim, Outcome
from solon.evidence.prep import Step
from solon.llm import Panel, StructuredError
from solon.llm.judging import Judge, Reply, ask_utility, judge_for, lexicon_hits
from solon.llm.panel import vendor_of
from solon.llm.prompts import PLAIN_RULE

MAX_NAMED = 5
KEEP = 3
LEAST = 2
VALUE_TOP = 2
"""A value argument in the first two places of a list keeps one value argument in."""
MARKS = re.compile(r"[\[\]<>\n\r\v\f\x1c-\x1e\x85\u2028\u2029]")
"""Brackets and line breaks are how the pack marks its lines and its end: never in an argument."""


class ArgumentSpec(Reply):
    option_id: str
    kind: Literal["fact", "value"]
    text: str


# Every field is required in the schema: DeepSeek leaves out what a schema calls optional.
class ArgumentsReply(Reply):
    arguments: tuple[ArgumentSpec, ...]


class GroupEntry(Reply):
    id: str
    kind: Literal["fact", "value"]


class ReasonGroup(Reply):
    reason: str
    entries: tuple[GroupEntry, ...]


class MatchReply(Reply):
    groups: tuple[ReasonGroup, ...]


class ArgumentClaim(Reply):
    argument: PackId
    outcome: str
    query: str
    unit_hint: str
    search_terms: tuple[str, ...]
    sub_question_id: str | None
    criterion: str | None


class ArgumentClaimsReply(Reply):
    claims: tuple[ArgumentClaim, ...]
    status_quo: str | None


@dataclass(frozen=True)
class _Entry:
    """An argument with the list (0 or 1) and the place in it."""

    source: int
    place: int
    named: NamedArgument


@dataclass(frozen=True)
class _Reason:
    """One argument: the entries that give it, all facts or all values."""

    entries: tuple[_Entry, ...]
    places: tuple[tuple[int, int], ...]
    """(list, place in it) of each AI that gave the reason, as an effect or as a principle."""

    @property
    def words(self) -> _Entry:
        """The entry whose words are used: the one placed higher."""
        return min(self.entries, key=lambda e: (e.place, e.source))

    @property
    def kind(self) -> str:
        return self.words.named.kind

    @property
    def by_both(self) -> bool:
        return len(self.places) == 2

    @property
    def order(self) -> tuple[bool, bool, float, int, int]:
        """What an AI calls the strongest, then what both named, then the mean of the places."""
        mean = sum(place for _, place in self.places) / len(self.places)
        first = self.words.place == 1
        return not first, not self.by_both, mean, self.words.place, self.words.source


# --- the two lists --------------------------------------------------------------------------------


def _list_problem(reply: ArgumentsReply, s0: S0Framing) -> str | None:
    option_ids = [o.option_id for o in s0.options]
    unknown = sorted({a.option_id for a in reply.arguments} - set(option_ids))
    if unknown:
        return f"unknown option ids {unknown}; use {option_ids}"
    n = Counter(a.option_id for a in reply.arguments)
    if few := [o for o in option_ids if n[o] < LEAST]:
        return f"give at least {LEAST} arguments for {', '.join(few)}"
    if long := [a.text for a in reply.arguments if len(a.text.strip()) > CLAIM_STATEMENT_MAX]:
        return f"say these in at most 20 words: {long}"
    if any(not a.text.strip() for a in reply.arguments):
        return "an argument has no text"
    if marked := [a.text for a in reply.arguments if MARKS.search(a.text.strip())]:
        return f"write these on one line, without the signs [ ] < >: {marked}"
    hits = lexicon_hits(" ".join(a.text for a in reply.arguments), s0.banned_entities)
    return f"name no party or politician: {', '.join(hits)}" if hits else None


def _two_lists(
    ctx: StageContext, judges: Sequence[Judge], s0: S0Framing, flags: list[str], plain: bool
) -> tuple[ArgumentList, ArgumentList]:
    """The lists of the first two companies that give a usable one."""
    lists: list[ArgumentList] = []
    everyone = frozenset(vendor_of(j.model_id) for j in judges)
    for judge in judges:
        if vendor_of(judge.model_id) in {vendor_of(one.model_id) for one in lists}:
            continue
        options = [option_line(o) for o in s0.options]
        values = {
            "question": s0.question_neutral or "",
            "options": "\n".join(reversed(options) if lists else options),
            "max_named": MAX_NAMED,
            "plain_rule": PLAIN_RULE if plain else "",
        }
        try:
            reply = ask_utility(
                ctx,
                "s1_arguments",
                values,
                judge.model_id,
                ArgumentsReply,
                flags=flags,
                check=lambda r: _list_problem(r, s0),
                exclude_vendors=everyone,  # a list says who wrote it: nobody stands in unseen
            )
        except StructuredError:
            flags.append(f"s1_arguments_failed:{judge.model_id}")
            continue
        named = [
            NamedArgument(option_id=a.option_id, kind=a.kind, text=a.text.strip())
            for o in s0.options
            for a in [a for a in reply.arguments if a.option_id == o.option_id][:MAX_NAMED]
        ]
        lists.append(ArgumentList(model_id=judge.model_id, arguments=tuple(named)))
        if len(lists) == 2:
            return lists[0], lists[1]
    raise StageError("S1 arguments: fewer than two companies gave a usable list")


# --- the same argument twice ----------------------------------------------------------------------


def _entries(lists: Sequence[ArgumentList]) -> dict[str, _Entry]:
    """``a1`` ... for the first list, ``b1`` ... for the second."""
    out: dict[str, _Entry] = {}
    for source, one in enumerate(lists):
        place: Counter[str] = Counter()
        for n, named in enumerate(one.arguments, start=1):
            place[named.option_id] += 1
            out[f"{'ab'[source]}{n}"] = _Entry(source, place[named.option_id], named)
    return out


def _match_problem(reply: MatchReply, entries: Mapping[str, _Entry]) -> str | None:
    groups = [[e.id for e in group.entries] for group in reply.groups]
    n = Counter(i for group in groups for i in group)
    if wrong := sorted(i for i in {*n, *entries} if n[i] != 1 or i not in entries):
        return f"put every entry in exactly one group; wrong: {wrong}"
    for group in groups:
        if len({entries[i].named.option_id for i in group}) > 1:
            return f"{group} are for different options"
    return None


def _settled(entry: _Entry, matched: MatchedEntry) -> _Entry:
    """A value only when the writer and the matcher both say so. One of them may miss that a study
    could speak to it, and what is called a value is never searched."""
    if matched.kind == entry.named.kind or entry.named.kind == "fact":
        return entry
    return replace(entry, named=entry.named.model_copy(update={"kind": "fact"}))


def _reasons(group: Sequence[_Entry]) -> list[_Reason]:
    """The arguments in one group of the matcher. An effect and a principle are two, because only
    the first can be checked. Where one AI gave the effect and the other the principle of the same
    reason, both arguments count as named by both."""
    out: list[_Reason] = []
    for kind in ("fact", "value"):
        own = tuple(e for e in group if e.named.kind == kind)
        places = tuple(
            (
                s,
                min(
                    (e for e in group if e.source == s), key=lambda e: (e not in own, e.place)
                ).place,
            )
            for s in sorted({e.source for e in group})
        )
        if own:
            out.append(_Reason(own, places))
    return out


def _matched(
    ctx: StageContext,
    judges: Sequence[Judge],
    s0: S0Framing,
    lists: tuple[ArgumentList, ArgumentList],
    flags: list[str],
) -> tuple[str, tuple[tuple[MatchedEntry, ...], ...]]:
    """The company that matched, and its groups of entries: each group is one argument."""
    entries = _entries(lists)
    blocks = [
        f"Option {option_line(o).removeprefix('- ')}\n"
        + "\n".join(
            f"- {i}: {e.named.text}" for i, e in entries.items() if e.named.option_id == o_id
        )
        for o in s0.options
        for o_id in (o.option_id,)
    ]
    wrote = {vendor_of(one.model_id) for one in lists}
    values = {"question": s0.question_neutral or "", "lists": "\n\n".join(blocks)}
    everyone = frozenset(vendor_of(j.model_id) for j in judges)
    for judge in judges:
        if vendor_of(judge.model_id) in wrote:
            continue
        try:
            reply = ask_utility(
                ctx,
                "s1_arguments_match",
                values,
                judge.model_id,
                MatchReply,
                flags=flags,
                check=lambda r: _match_problem(r, entries),
                exclude_vendors=everyone,
            )
        except StructuredError:
            flags.append(f"s1_arguments_match_failed:{judge.model_id}")
            continue
        return judge.model_id, tuple(
            tuple(MatchedEntry(entry=e.id, kind=e.kind) for e in g.entries)
            for g in reply.groups
            if g.entries
        )
    raise StageError("S1 arguments: no third company said which arguments are the same")


# --- which ones stay ------------------------------------------------------------------------------


def _kept(reasons: Sequence[_Reason], n: int) -> list[tuple[_Reason, str]]:
    """The first ``n`` of an option and why. One that both named must be among them. When an AI
    had one of principle in its first two, so must one of those: it takes the last free place."""
    out = list(reasons[:n])
    if not any(r.by_both for r in out):
        out[-1] = next(r for r in reasons if r.by_both)
    top = [r for r in reasons if r.kind == "value" and r.words.place <= VALUE_TOP]
    if not top or any(r.kind == "value" for r in out):
        return [(r, _why(r)) for r in out]
    without = [out[:i] + out[i + 1 :] for i in reversed(range(n))]  # the last place first
    rest = next(left for left in without if any(r.by_both for r in (*left, top[0])))
    return [*((r, _why(r)) for r in rest), (top[0], "principle")]


def _why(reason: _Reason) -> str:
    if reason.by_both:
        return "named_by_both"
    return "placed_first" if reason.words.place == 1 else "next_in_rank"


def ranked(
    lists: tuple[ArgumentList, ArgumentList],
    matcher: str,
    groups: Sequence[Sequence[MatchedEntry]],
    option_ids: Sequence[str],
) -> Arguments:
    """Rule 3 of the module text. ``StageError`` when an option has no argument both AIs named, or
    fewer than ``LEAST``: then a person has to look at the question."""
    entries = _entries(lists)
    reasons = [r for g in groups for r in _reasons([_settled(entries[m.entry], m) for m in g])]
    of = {
        o: sorted((r for r in reasons if r.words.named.option_id == o), key=lambda r: r.order)
        for o in option_ids
    }
    if alone := [o for o, rs in of.items() if not any(r.by_both for r in rs)]:
        raise StageError(f"S1 arguments: the two AIs share no argument for {', '.join(alone)}")
    n = min(KEEP, *(len(rs) for rs in of.values()))
    if n < LEAST:
        raise StageError(f"S1 arguments: an option has fewer than {LEAST} arguments")
    out: list[Argument] = []
    number: Counter[str] = Counter()

    def add(reason: _Reason, key: str | None, why: str | None) -> None:
        places = {lists[source].model_id: place for source, place in reason.places}
        said = reason.words.named.model_dump()
        out.append(
            Argument.model_validate({**said, "argument_id": key, "places": places, "reason": why})
        )

    for rs in of.values():
        kept = _kept(rs, n)
        for reason, why in kept:
            letter = "k" if reason.kind == "fact" else "v"
            number[letter] += 1
            add(reason, f"{letter}{number[letter]:02d}", why)
        for reason in rs:
            if reason not in [r for r, _ in kept]:
                add(reason, None, None)
    same = tuple(tuple(g) for g in groups)
    return Arguments(lists=lists, matcher_model_id=matcher, groups=same, ranked=tuple(out))


def named_arguments(
    ctx: StageContext,
    writers: Sequence[str],
    s0: S0Framing,
    flags: list[str],
    *,
    plain: bool = False,
) -> Arguments:
    """``writers`` name the arguments; the first utility model of a third company matches them.
    The utility models also stand in, in their order, when a reply stays unusable."""
    panel = Panel.from_mapping(ctx.config["panel"])
    helpers = [panel.utility[b] for b in panel.extractor_cycle]
    judges = [judge_for(panel, m) for m in dict.fromkeys((*writers, *helpers))]
    lists = _two_lists(ctx, judges, s0, flags, plain)
    matcher, groups = _matched(ctx, judges, s0, lists, flags)
    return ranked(lists, matcher, groups, [o.option_id for o in s0.options])


# --- facts become claims --------------------------------------------------------------------------


def claim_plan(
    ctx: StageContext,
    step: Step,
    s0: S0Framing,
    arguments: Arguments,
    flags: list[str],
    *,
    studies: bool = False,
) -> ClaimPlan:
    """One claim and one outcome for each fact argument, in the words of the argument."""
    facts = {a.argument_id or "": a for a in arguments.kept() if a.kind == "fact"}
    if not facts:
        return ClaimPlan((), ())
    option_ids = [o.option_id for o in s0.options]
    sub_ids = {q.sub_question_id for q in s0.sub_questions}

    def check(reply: ArgumentClaimsReply) -> str | None:
        got = [c.argument for c in reply.claims]
        if sorted(got) != sorted(facts):
            return f"give exactly one entry for each of {sorted(facts)}; got {sorted(got)}"
        if empty := [
            c.argument for c in reply.claims if not c.outcome.strip() or not c.query.strip()
        ]:
            return f"{empty} need an outcome and a query"
        if reply.status_quo is not None and reply.status_quo not in option_ids:
            return f"status_quo must be one of {option_ids} or null"
        return None

    values = {
        "question": s0.question_neutral or "",
        "options": "\n".join(option_line(o) for o in s0.options),
        "sub_questions": "\n".join(f"- {q.sub_question_id}: {q.text}" for q in s0.sub_questions),
        "arguments": "\n".join(f"- {k} | {a.option_id} | {a.text}" for k, a in facts.items()),
        "criteria": ", ".join(c.value for c in Criterion),
        **rules(studies, outcome_rule=OUTCOME_RULE),
    }
    try:
        reply = ask_utility(
            ctx,
            "s1_argument_claims",
            values,
            step.writer.model_id,
            ArgumentClaimsReply,
            flags=flags,
            check=check,
        )
    except StructuredError as exc:
        raise StageError(f"S1 claims: no usable reply from {step.writer.model_id}") from exc
    by_id = {c.argument: c for c in reply.claims}
    unchanged = [o.option_id for o in s0.options if is_status_quo(o)]
    status_quo = reply.status_quo or (unchanged[0] if len(unchanged) == 1 else None)
    policy = _policy(option_ids, status_quo)
    outcomes: list[Outcome] = []
    claims: list[Claim] = []
    for n, (key, a) in enumerate(facts.items(), start=1):
        spec = by_id[key]
        about = policy or a.option_id
        outcomes.append(
            Outcome(
                outcome_id=f"o{n:02d}",
                sub_question_id=spec.sub_question_id if spec.sub_question_id in sub_ids else None,
                name=spec.outcome.strip(),
                unit_hint=spec.unit_hint.strip(),
                option_ids=(about,),
                search_terms=tuple(t.strip() for t in spec.search_terms if t.strip()),
            )
        )
        criterion = next((c for c in Criterion if c.value == spec.criterion), None)
        role = "benefit" if about == a.option_id else "harm"
        claims.append(Claim(key, about, role, f"o{n:02d}", a.text, spec.query.strip(), criterion))
    search = tuple((o.sub_question_id, o.name) for o in outcomes if o.sub_question_id)
    return ClaimPlan(tuple(outcomes), tuple(claims), status_quo, search=search)


def _policy(option_ids: Sequence[str], status_quo: str | None) -> str | None:
    """Of two options, the one that changes something, when the other keeps things as they are."""
    if len(option_ids) != 2 or status_quo not in option_ids:
        return None
    return next(o for o in option_ids if o != status_quo)


def minus_claims(
    claims: Sequence[Claim], option_ids: Sequence[str], status_quo: str | None
) -> list[Claim]:
    """What speaks for the policy speaks against leaving it, and the other way round: the same
    claims for the status quo with the opposite role (``bodies.mirror_twin`` gives them the same
    studies). The pack shows each argument once, so these are only in the record."""
    if _policy(option_ids, status_quo) is None or status_quo is None:
        return []
    flip: dict[str, Literal["benefit", "harm"]] = {"benefit": "harm", "harm": "benefit"}
    start = max((int(c.claim_id[1:]) for c in claims), default=0)
    return [
        replace(c, claim_id=f"k{start + n:02d}", option_id=status_quo, role=flip[c.role])
        for n, c in enumerate(claims, start=1)
    ]
