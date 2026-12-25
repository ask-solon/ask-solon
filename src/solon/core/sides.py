"""The order in a pack with arguments: what is the same for every AI first, the sides last.

S1 writes such a pack as studies, country cases, then the grade line, the arguments of each side and
the gaps. S3 turns only that last part, so all calls start alike and the providers' prompt caches
hold for the rest. ``with_sides`` in the public ``verify.py`` does the same as ``turned``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

ARGUMENTS_HEAD = "ARGUMENTS OF EACH SIDE"
GAPS_HEAD = "EVIDENCE GAPS"


def split_sides(text: str) -> tuple[str, str]:
    """``text`` cut before the grade line, two lines above the arguments. The second part is empty
    when there are no arguments. The last heading counts: a study stands above it."""
    lines = text.split("\n")
    if ARGUMENTS_HEAD not in lines:
        return text, ""
    grades = len(lines) - lines[::-1].index(ARGUMENTS_HEAD) - 3
    start = sum(len(line) + 1 for line in lines[:grades])
    return text[:start], text[start:]


def turned(text: str, order: Sequence[str]) -> str:
    """``text`` with its sides in the order of ``order``: in the grade line, the arguments and the
    gaps. The lines of one side keep their order. A pack without arguments stays as it is."""
    fixed, sides = split_sides(text)
    if not sides:
        return text
    lines = sides.split("\n")
    at = {option_id: n for n, option_id in enumerate(order)}

    def by_side(rows: list[str], side: Callable[[str], str]) -> list[str]:
        return sorted(rows, key=lambda row: at[side(row)])

    title, mark, grades = lines[0].partition("(GRADE): ")
    lines[0] = title + mark + "; ".join(by_side(grades.split("; "), lambda g: g.split(" ")[0]))
    # the grades, a blank line, the heading and the note come before the arguments
    end = next(n for n in range(4, len(lines)) if not lines[n].startswith("["))
    lines[4:end] = by_side(lines[4:end], lambda a: a.split(" | ")[1].removeprefix("for "))
    if lines[end + 1 : end + 2] == [GAPS_HEAD]:
        start = end + 2
        stop = next(n for n in range(start, len(lines)) if not lines[n].startswith("- "))
        lines[start:stop] = by_side(
            lines[start:stop], lambda g: g.split(" for ", 1)[1].split(": ", 1)[0]
        )
    return fixed + "\n".join(lines)


def arranged(pack: str, news: str, order: Sequence[str]) -> str:
    """What an AI reads: ``pack`` with its sides in the order of ``order``. The news, the same for
    all, stands before the sides; in a pack without arguments it stands at the end."""
    fixed, sides = split_sides(turned(pack, order))
    if not news:
        return pack if not sides else fixed + sides
    return f"{fixed}{news}\n\n{sides}" if sides else f"{pack}\n\n{news}"
