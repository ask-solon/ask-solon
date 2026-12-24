"""How a source is cited by its authors."""

from __future__ import annotations

import re
from collections.abc import Sequence

_INITIAL = re.compile(r"(?:[A-Z]\.)+|[A-Z]")
_ORGANISATION = re.compile(
    r"&|\b(?:for|of|the|Association|Institute|Organi[sz]ation|University|Society|Cent(?:er|re)"
    r"|Foundation|Agency|Bank|Council|Commission|Department|Ministry|Office|Group|Network"
    r"|Committee|Bureau|Laboratory|Consortium|Collaborat\w+)\b"
)


def surname_of(author: str) -> str:
    """The name to cite: a surname, or the whole name of an organisation."""
    if "," in author:
        return author.split(",")[0].strip()
    if _ORGANISATION.search(author):
        return author.strip()
    words = author.split()
    while len(words) > 1 and _INITIAL.fullmatch(words[-1]):
        words = words[:-1]
    return words[-1]


def author_label(authors: Sequence[str], year: int | None) -> str:
    """``Smith et al. 2023``, not cut."""
    when = f" {year}" if year else ""
    return f"{surname_of(authors[0])}{' et al.' if len(authors) > 1 else ''}{when}"
