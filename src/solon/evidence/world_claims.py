"""No line that S1 writes says something is the only, the first, the largest or unique in the world.

One source cannot know that, and a summary repeats it as a fact: on 2026-12-24 a country case took
"the only state with such a ban" from one abstract while another country had one too. The prompts
of the cases ask for it (``CASE_RULE``, ``CHECK_RULE``) and ``without_claim`` takes out what still
comes: an aside goes, else the sentence. A case with no sentence left goes too.

Only S1's own words change: a paper's title and abstract stay as they are. A comparison inside one
study ("the only one of the five countries studied") is a result and stays. Behind ``[s1_evidence]
plain_words``: runs recorded before have no key.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from solon.core.contracts.s01_evidence import EvidenceItem
from solon.evidence.case_entry import CaseEntry

CASE_RULE = """
Never say that a place, law or result is the only one, the first, the largest or unique in the
world, even when a source says so: one source cannot know that."""
CHECK_RULE = """ Also false when it says that a
  place, law or result is the only one, the first, the largest or unique in the world: one source
  cannot know that."""
WORDS_MIN = 4
"""Fewer words left of a sentence say nothing."""

_RANK = r"(?:only|sole|first|largest|biggest)"
_WORD = r"[\w.'’-]+ "
_PLACE = (
    r"(?:countr(?:y|ies)|nations?|states?|governments?|jurisdictions?|places?|territor(?:y|ies))"
)
_WORLD = r"(?:in the world|on earth|worldwide|globally|anywhere|of its kind)"
_TIME = r"(?:year|month|week|day|decade|quarter|half|wave|phase)s?"
_OF_WORLD = r"\bworld(?:['’]s |[ -])(?:very )?"
_CLAIM = re.compile(
    rf"\b(?:the|its|a) (?:{_WORD})?{_RANK} (?:{_WORD}){{0,3}}{_PLACE} (?:in (?:{_WORD}){{1,3}})?"
    rf"(?:to|with an?|that ha(?:s|ve)|{_WORLD})\b"
    rf"|\bthe {_RANK} (?!(?:{_WORD})?{_TIME}\b)(?:{_WORD}){{0,4}}{_WORLD}\b"
    rf"|{_OF_WORLD}{_RANK}\b"
    rf"|\bunique(?:ly)? (?:{_WORD}){{0,3}}(?:{_WORLD}|among (?:{_WORD})?{_PLACE})\b"
    rf"|\bno other (?:{_WORD}){{0,2}}{_PLACE}\b|\bnowhere else\b"
    rf"|\bthan (?:in )?any other (?:{_WORD}){{0,2}}{_PLACE}\b",
    re.I,
)
_IN_STUDY = re.compile(
    r"\b(?:study|studied|sampled?|compared|surveyed|included|analy[sz]ed|examined"
    r"|of (?:the )?(?:\w+ )?(?:countries|states|nations|places))\b",
    re.I,
)
_LABEL = re.compile(rf"{_OF_WORLD}{_RANK}[ -](?!to\b|(?:{_WORD}){{0,3}}{_PLACE}\b)", re.I)
"""In "the world's first law on it" only the label goes."""
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[\"'“‘(]?[A-Z0-9])")
_MARK = re.compile(r"(\s*[,;]\s+|\s+[–—-]\s+)")
_JOIN = r"(?:and|but|while|yet|whereas)"
_VERB = (
    r"(?:is|are|was|were|has|have|had|did|saw|led|cut|kept|found|made|became|remains?|fell|rose"
    r"|grew|lost|won|\w+ed)"
)
_OWN = re.compile(rf"{_JOIN} (?!{_VERB}\b)(?=.*\b{_VERB}\b)", re.I)
"""A clause that is a sentence of its own: "and prices fell", not "and saw prices fall"."""
_ASIDE = re.compile(
    rf"(?:(?:and |but |thus |thereby )?(?:making|becoming|being|remaining)|which {_VERB}"
    rf"|{_JOIN} {_VERB}|(?:as |still )?(?:the|a|its))\b",
    re.I,
)
_GOES_ON = re.compile(rf"(?:{_JOIN}|which|\w+ing)\b", re.I)


def _says(text: str) -> bool:
    return any(_CLAIM.search(c) and not _IN_STUDY.search(c) for c in _MARK.split(text)[::2])


def _without_asides(group: Sequence[tuple[str, str]]) -> str:
    """A main clause and what hangs on it, without its asides; "" when the main clause says it."""
    out, cut = "", False
    for n, (mark, clause) in enumerate(group):
        if _says(clause):
            if not (_ASIDE if n else re.compile("as the ", re.I)).match(clause):
                return ""
            cut = True
            continue
        out += (mark if not cut or _GOES_ON.match(clause) else " ") + clause
        cut = False
    return out


def _sentence(sentence: str) -> str:
    bits = _MARK.split(sentence)
    if not any(map(_says, bits[::2])):
        return sentence
    groups: list[list[tuple[str, str]]] = []
    for mark, clause in zip(["", *bits[1::2]], bits[::2], strict=True):
        if not groups or mark.strip() == ";" or _OWN.match(clause):
            groups.append([])
        groups[-1].append((mark, clause))
    said = "".join(map(_without_asides, groups))
    said = re.sub(rf"^[\s,;–—-]+(?:{_JOIN} )?", "", said).rstrip(" ,;.")
    return f"{said[0].upper()}{said[1:]}." if len(said.split()) >= WORDS_MIN else ""


def without_claim(text: str) -> str:
    """``text`` without such a claim: the same text when it has none, "" when nothing is left."""
    if not _says(text):
        return text
    text = re.sub(r"\s*\(([^()]*)\)", lambda m: "" if _says(m[1]) else m[0], _LABEL.sub("", text))
    return " ".join(filter(None, map(_sentence, _SENTENCE.split(text))))


def plain_cases(entries: Sequence[CaseEntry], flags: list[str]) -> list[CaseEntry]:
    """The cases without such claims (flags ``case_world_claim_cut:<country>`` and
    ``case_dropped:world_claim:<country>``)."""
    out: list[CaseEntry] = []
    for e in entries:
        summary, policy = without_claim(e.outcome_summary), _LABEL.sub("", e.policy)
        new = {
            "policy": policy,
            "outcome_summary": summary,
            "supports_reason": without_claim(e.supports_reason) or summary,
        }
        if not e.supports_reason:
            del new["supports_reason"]
        if e.outcome_summary.strip() and not summary:
            flags.append(f"case_dropped:world_claim:{e.country}")
        elif any(getattr(e, k) != v for k, v in new.items()):
            flags.append(f"case_world_claim_cut:{e.country}")
            out.append(e.model_copy(update=new))
        else:
            out.append(e)
    return out


def plain_findings(items: Sequence[EvidenceItem], flags: list[str]) -> tuple[EvidenceItem, ...]:
    """The sources, their one-line findings without such claims (``finding_world_claim_cut:<id>``).
    The source stays, also when no finding is left: the pack shows its abstract."""
    out: list[EvidenceItem] = []
    for i in items:
        said = without_claim(i.finding_summary)
        if said != i.finding_summary:
            flags.append(f"finding_world_claim_cut:{i.evidence_id}")
            i = i.model_copy(update={"finding_summary": said})
        out.append(i)
    return tuple(out)
