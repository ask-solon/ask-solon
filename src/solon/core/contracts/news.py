"""The dated fact sheet of a question from the news, checked before anything is asked.

``what``, ``next`` and every fact need two sources of different names."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, ValidationError, model_validator

from solon.core.contracts.common import Frozen

_MONTHS = (
    "January", "February", "March", "April", "May", "June", "July", "August", "September",
    "October", "November", "December",
)  # fmt: skip


_ORDINALS = [
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
    "eleventh",
    "twelfth",
    "thirteenth",
    "fourteenth",
    "fifteenth",
    "sixteenth",
    "seventeenth",
    "eighteenth",
    "nineteenth",
    "twentieth",
    "twenty-first",
    "twenty-second",
    "twenty-third",
    "twenty-fourth",
    "twenty-fifth",
    "twenty-sixth",
    "twenty-seventh",
    "twenty-eighth",
    "twenty-ninth",
    "thirtieth",
    "thirty-first",
]
_UNITS = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
_TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_VALUES = {w: str(n) for n, w in enumerate(_UNITS)} | {
    w: str(10 * n) for n, w in enumerate(_TENS, 2)
}
_SCALES = "hundred thousand million billion trillion half third quarter double triple percent"
_NUMBER = re.compile(
    rf"\d+(?:[.,]\d+)*|\b(?:{'|'.join((*_UNITS, *_TENS, *_SCALES.split()))})s?\b", re.I
)
_AGES = re.compile(
    r"\b(yesterday|today|tonight|tomorrow|recently|just now|(last|this|next) (week|month|year))\b",
    re.I,
)
_SAY_WORDS = (12, 36)


class NewsError(ValueError):
    """The fact sheet cannot be read or breaks a rule."""


class NewsSource(Frozen):
    name: str = Field(min_length=1)
    url: str = Field(pattern=r"^https?://")
    date: date


class NewsFact(Frozen):
    text: str = Field(min_length=1)
    sources: tuple[int, ...]


class CheckedStatement(Frozen):
    statement: str
    """``what``, ``next``, ``place``, ``date``, ``facts[n]`` or ``say[n]``."""
    result: Literal["supported"]
    sources: tuple[int, ...] = Field(min_length=1)
    """The sources on which code found a quote of a reader."""


class NewsCheck(Frozen):
    """What ``scripts/news_check.py`` found on a pass. No page text and no quotes."""

    models: tuple[str, ...]
    """The readers that gave a usable reply."""
    date: date
    sheet_sha256: str
    """``sheet_sha`` of what was checked: a sheet edited afterwards is refused."""
    runs_before: int
    """Checks of this question's sheet run before this one, whatever their outcome."""
    passed_before: int
    not_passed_before: int
    failed_before: int
    trials_before: int
    """Of those runs, trials of the check, some with other models and older rules."""
    planted_before: int
    """Of those runs, on a copy with facts made wrong on purpose."""
    versions_before: int
    """How many other texts of the sheet were read; a planted copy is none."""
    unread: tuple[int, ...]
    statements: tuple[CheckedStatement, ...]

    @model_validator(mode="after")
    def _readers(self) -> Self:
        companies = {m.split("/")[0].casefold() for m in self.models}
        if len(companies) < 2 or len(companies) != len(self.models) or "anthropic" in companies:
            raise ValueError("checked_by needs two companies' readers, neither Anthropic")
        return self


def sheet_sha(sheet: dict[str, object]) -> str:
    """The hash of a sheet's JSON without ``checked_by``."""
    kept = {k: v for k, v in sheet.items() if k != "checked_by"}
    text = json.dumps(kept, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def long_date(day: date) -> str:
    """``15 December 2026``."""
    return f"{day.day} {_MONTHS[day.month - 1]} {day.year}"


def numbers(text: str) -> set[str]:
    found = (str(t).casefold() for t in _NUMBER.findall(text))
    return {_VALUES.get(t, t) for t in found}


def _say_problems(sheet: NewsSheet) -> list[str]:
    """Nothing in code checks their meaning."""
    first, both = sheet.say[0], " ".join(sheet.say)
    month, day = _MONTHS[sheet.date.month - 1], sheet.date.day
    dated = rf"\b({_ORDINALS[day - 1]}( of)? {month}|{day} {month}|{month} {day})\b"
    bad = []
    if not _SAY_WORDS[0] <= len(both.split()) <= _SAY_WORDS[1]:
        bad.append(f"say: {len(both.split())} words, {_SAY_WORDS[0]} to {_SAY_WORDS[1]} allowed")
    if not re.search(dated, first, re.I):
        bad.append(f"say: line 1 does not say the date, {day} {month}")
    if sheet.say_sources and re.search(r"[.?!]\s", sheet.say[1].strip()):
        bad.append("say: line 2 is one sentence when say_sources is given")
    if m := _AGES.search(both):
        bad.append(f"say: {m.group(0)!r} ages")
    known = " ".join((sheet.what, sheet.next, sheet.place, *(f.text for f in sheet.facts)))
    rest = re.sub(dated, " ", both, flags=re.I)
    bad += [f"say: the number {n!r} is not in the sheet"
            for n in sorted(numbers(rest) - numbers(known))]  # fmt: skip
    return bad


class NewsSheet(Frozen):
    date: date
    place: str = Field(min_length=1)
    what: str = Field(min_length=1)
    next: str = Field(min_length=1)
    facts: tuple[NewsFact, ...]
    sources: tuple[NewsSource, ...]
    what_sources: tuple[int, ...]
    next_sources: tuple[int, ...]
    say_sources: tuple[tuple[int, ...], tuple[int, ...]] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    checked: date
    say: tuple[str, str]
    written_by: str | None = Field(default=None, min_length=1, exclude_if=lambda v: v is None)
    """Who searched the news and wrote the sheet. Stored and public, sent to no AI."""

    checked_by: NewsCheck | None = Field(default=None, exclude_if=lambda v: v is None)
    """The check of the facts by AIs of other companies. Stored and public, sent to no AI."""

    @model_validator(mode="after")
    def _rules(self) -> Self:
        if self.date > self.checked:
            raise ValueError(f"date {self.date} is after checked {self.checked}")
        cited = [("what", self.what_sources), ("next", self.next_sources)]
        cited += [(f"facts[{n}]", f.sources) for n, f in enumerate(self.facts)]
        cited += [(f"say_sources[{n}]", own) for n, own in enumerate(self.say_sources or ())]
        for where, indexes in cited:
            if bad := [i for i in indexes if not 0 <= i < len(self.sources)]:
                raise ValueError(f"{where}: no source {bad[0]}")
            if len({self.sources[i].name.strip().casefold() for i in indexes}) < 2:
                raise ValueError(f"{where}: needs two sources with different names")
        if wrong := _say_problems(self):
            raise ValueError("; ".join(wrong))
        written = self.model_dump(mode="json", exclude={"checked_by"})
        if self.checked_by:
            if self.checked_by.sheet_sha256 != sheet_sha(written):
                raise ValueError("checked_by is of another sheet: run scripts/news_check.py again")
            rows = self.checked_by.statements
            named = self.statements()
            if sorted(r.statement for r in rows) != sorted(named):
                raise ValueError("checked_by does not have one row for each statement")
            for row in rows:
                own = named[row.statement][1]
                if not set(row.sources) <= set(range(len(self.sources)) if own is None else own):
                    raise ValueError(f"checked_by: {row.statement} rests on a source not named")
        return self

    def statements(self) -> dict[str, tuple[str, tuple[int, ...] | None]]:
        """``{id: (text, the sources named for it, or None for any)}``: what a check judges.

        The place and the date are statements of their own only when ``what`` does not hold them."""
        day = long_date(self.date).rsplit(" ", 1)[0]
        alone = {}
        if self.place.casefold() not in self.what.casefold():
            alone["place"] = (f"The news is about {self.place}.", None)
        if not re.search(rf"\b{day}\b", self.what):
            alone["date"] = (f"The date of the news is {long_date(self.date)}.", None)
        return {
            "what": (self.what, self.what_sources),
            "next": (self.next, self.next_sources),
            **alone,
            **{f"facts[{n}]": (f.text, f.sources) for n, f in enumerate(self.facts)},
            **{
                f"say[{n}]": (line, self.say_sources[n] if self.say_sources else None)
                for n, line in enumerate(self.say)
            },
        }

    def names(self, indexes: tuple[int, ...]) -> tuple[str, ...]:
        return tuple(dict.fromkeys(self.sources[i].name for i in indexes))

    def background(self) -> str:
        """What every AI reads: no outlet names."""
        facts = "\n".join(f"- {f.text}" for f in self.facts)
        return (
            "Background from the news (dated facts, not graded research).\n"
            f"Place: {self.place}. Date: {long_date(self.date)}.\n"
            f"What happened: {self.what}\nWhat comes next: {self.next}"
            + (f"\n{facts}" if facts else "")
        )


def read_sheet(path: Path) -> NewsSheet:
    try:
        return NewsSheet.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError) as exc:
        raise NewsError(f"cannot read the fact sheet {path}: {exc}") from exc
    except ValidationError as exc:
        why = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        raise NewsError(f"the fact sheet {path} is refused: {why.lstrip(': ')}") from exc
