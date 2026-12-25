"""A case for an option speaks no more surely than the studies behind it (``certainty_words``).

On 2026-12-24 one side's case said "Evidence confirms that ..." over two facts of very low
certainty, while the other side's case said "We fear ...". So the writer gets for each argument the
words its certainty allows, the same for every option, and code reads the sentence in which the
judge found the argument: below moderate its main clause needs a word such as "may", "suggests" or
"we expect" ("can" is not one: "can help" is said as a fact), and below high it may not say that
something is proven, confirmed or shown. Where the counted studies disagree or point the other way,
as where there are none, it may not name studies as its reason ("as studies suggest", over 3 for, 3
against and 1 mixed). Nowhere else may a case say that studies show something, or add a fact that is
in none of the arguments ("restrictions often drive demand underground"): it was never graded for
this option. That second one is a matter of meaning, so the judge copies its words (``OTHER``).

An argument of principle is not a finding: it is said in full, and nothing is checked.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Collection, Mapping, Sequence

from solon.core.contracts.s01_evidence import Argument, OptionClaim
from solon.core.contracts.topic import Grade

HOW: Mapping[Grade | None, str] = {
    Grade.HIGH: "the studies are sure: say it as a fact",
    Grade.MODERATE: 'fairly sure: say "probably" or "is likely to"',
    Grade.LOW: 'not very sure: say "may", "suggests" or "we expect"',
    Grade.VERY_LOW: 'very unsure: say "may", "suggests" or "we expect"',
    None: 'not measured: say "we expect" or "we fear", and name no study or evidence',
}
SPLIT = (
    'the studies disagree or point the other way: say "may" or "we expect", and name no study or '
    "evidence"
)
RULE = """
The words after "studies:" say how surely each may be said. Say none more surely, also not by
writing that evidence, research or a model proves, confirms or shows it. "Can" is not careful
enough. Where the studies disagree or point the other way, do not name studies, research or evidence
as the reason for that argument. Take every fact in core_claim and steelman_60w from these arguments
and add no other fact, also not to explain one of them; a reason of principle may be added. The
evidence_ids are for the record: no finding of a study goes into the text unless it is one of these
arguments. This is the same for the supporters of every option.
"""
PLAIN = """ Say each fact only as
  surely as its line above allows: for one that is not measured "we expect that it helps", not "it
  helps". Use plain words without exaggeration, the same for every side: never say that something
  helps or harms beyond measure."""
"""In place of ``PLAIN_RULE``, whose "say that something helps or harms" is the last thing the
writer read: two rewrites in a row said "helps officers" of a fact nobody measured (2026-12-25)."""
OTHER = "other"
JUDGE_OTHER = f"""
Then one last entry, with the id "{OTHER}": the words of the statement that give a fact which is in
none of these arguments, so something that happens, has happened or will happen. Copy only those
words, at least four in a row. A reason of principle, a wish, a call to act, or one of these
arguments in other words is not an added fact. When there is none, leave the words empty.
"""
"""For the judge, in the reply it gives already: ``made`` with one entry more."""
NOTE = "Say these no more surely than the studies allow, in the same sentence"
LOOSE_NOTE = (
    "Leave out what is not one of the arguments, and do not say that studies show it. When the "
    "text gets too short, say more about why this matters to supporters"
)

_SURE = re.compile(
    r"\b(?:prov(?:e[sdn]?|ing)|confirm\w*|show(?:s|n|ed|ing)?|demonstrat\w*|establish(?:es|ed)"
    r"|certainly|certain(?=\s+(?:that|to)\b)|(?:is|are) certain(?=\s*(?:[.,;:!?]|$))"
    r"|clearly|undoubtedly|definitely|guarantee\w*|no doubt|we know)\b",
    re.I,
)
_CAREFUL = re.compile(
    r"\b(?:may|might|could|suggest\w*|expect\w*|fear\w*|hope\w*|believe\w*|think|worr\w+"
    r"|likely|unlikely|probably|perhaps|possibl\w+|risk\w*|indicat\w+|appears?|seems?"
    r"|estimat\w+|predict\w*|concern\w*)\b",
    re.I,
)
_SOURCE = re.compile(
    r"\b(?:stud(?:y|ies)|evidence|research(?:ers)?|data|science|scientists|experts|models?|trials?"
    r"|surveys?|reviews?|analys[ei]s)\b",
    re.I,
)
_REPORTS = re.compile(
    rf"(?:{_SOURCE.pattern})(?:\W+\w+){{0,3}}?\W+(?:suggest|indicat|show|find|found|say|said|point"
    r"|support|back|confirm|report|estimat|predict|prov)\w*|\bevidence that\b"
    rf"|\b(?:according to|based on|backed by|supported by) (?:\w+ ){{0,2}}(?:{_SOURCE.pattern})",
    re.I,
)
"""A source that is said to report something ("studies suggest"), not the bare word: "personal
data" is a thing an argument may be about."""
_DISAGREE = re.compile(
    r"\b(?:disagree\w*|not agree|mixed|conflicting|divided|contradict\w*)\b", re.I
)
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_WORD = re.compile(r"[^\W_]+")
_CLAUSE = 4
"""Words before a comma that make a clause of their own ("Moreover," does not)."""


def not_backed(claims: Sequence[OptionClaim]) -> frozenset[str]:
    """Ids of the claims on which the counted studies disagree, or that they speak against."""
    return frozenset(c.claim_id for c in claims if c.direction in ("mixed", "contradicts"))


def listed(
    kept: Sequence[Argument],
    certainty: Mapping[str, Grade | None],
    split: Collection[str] = (),
) -> str:
    """The option's arguments for the writer, each fact with the words it may use. ``split``: the
    ids of ``not_backed``."""

    def how(argument_id: str) -> str:
        grade = certainty.get(argument_id)
        return SPLIT if grade is not None and argument_id in split else HOW[grade]

    return "\n".join(
        f"- {a.argument_id}: {a.text}"
        + (f" (studies: {how(a.argument_id or '')})" if a.kind == "fact" else "")
        for a in kept
    )


def _loose(said: str) -> str:
    return f" {' '.join(_WORD.findall(said.casefold()))} "


def _main_part(sentence: str, quote: str) -> str:
    """``sentence`` up to the end of the clause in which ``quote`` starts: a "may" in a later clause
    says nothing about this one. The whole sentence when the quote is not in it."""
    words = list(_WORD.finditer(sentence.casefold()))
    asked = quote.split()
    for n in range(len(words) - len(asked) + 1):
        if [w.group() for w in words[n : n + len(asked)]] == asked:
            for k in range(n + _CLAUSE, len(words)):
                if re.search(r"[,;:]", sentence[words[k - 1].end() : words[k].start()]):
                    return sentence[: words[k - 1].end()]
            return sentence
    return sentence


def loose_findings(
    kept: Sequence[Argument],
    words: Mapping[str, str],
    text: str,
    certainty: Mapping[str, Grade | None],
    split: Collection[str] = (),
) -> list[str]:
    """The sentences that say a study shows something and make no argument of high certainty."""
    sure = [
        _loose(words.get(a.argument_id or "", ""))
        for a in kept
        if a.kind == "fact"
        and certainty.get(a.argument_id or "") is Grade.HIGH
        and a.argument_id not in split
    ]
    return [
        s
        for s in _SENTENCE.split(text)
        if _SOURCE.search(s)
        and _SURE.search(s)
        and not any(q.strip() and (q in _loose(s) or _loose(s) in q) for q in sure)
    ]


def added_fact(words: Mapping[str, str], text: str) -> str:
    """The words the judge copied under ``OTHER``, or "" when they are not in ``text`` or are the
    words of one of the arguments."""
    quote = _loose(words.get(OTHER, ""))
    own = [_loose(w) for i, w in words.items() if i != OTHER and w.strip()]
    if len(quote.split()) < _CLAUSE or quote not in _loose(text):
        return ""
    return "" if any(quote in o or o in quote for o in own) else words[OTHER]


def _sure_words(text: str) -> Counter[str]:
    return Counter(w.group().casefold() for w in _SURE.finditer(text))


def too_sure(
    kept: Sequence[Argument],
    words: Mapping[str, str],
    text: str,
    certainty: Mapping[str, Grade | None],
    split: Collection[str] = (),
) -> list[Argument]:
    """The fact arguments said more surely than their certainty. ``words``: argument id -> the words
    of ``text`` that make it (the judge's copy); one without words is missing, not too sure. For one
    of ``split`` a source may only be named when the text says there that the studies disagree."""
    sentences = _SENTENCE.split(text)
    out: list[Argument] = []
    for a in kept:
        grade, quote = (
            certainty.get(a.argument_id or ""),
            _loose(words.get(a.argument_id or "", "")),
        )
        unsettled = a.argument_id in split
        if a.kind != "fact" or (grade is Grade.HIGH and not unsettled) or not quote.strip():
            continue
        at = [n for n, s in enumerate(sentences) if quote in _loose(s) or _loose(s) in quote]
        said = [sentences[n] for n in at]
        told = unsettled and any(_DISAGREE.search(s) for n in at for s in sentences[n : n + 2])
        where = " ".join(said) or text
        main = " ".join(_main_part(s, quote) for s in said) or text
        careful = (grade is Grade.MODERATE and not unsettled) or _CAREFUL.search(main)
        named = (grade is None or unsettled) and not told and _REPORTS.search(where)
        # "help people prove who they are" is what the argument is about, not how sure it is
        sure = _sure_words(where) - _sure_words(a.text)
        if sure or named or not careful:
            out.append(a)
    return out
