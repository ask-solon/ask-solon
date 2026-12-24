"""The verdict rules: when Solon gives an answer, and when it reports a split. Pure counting.

Solon gives an answer only if one option

1. ``majority``: is picked in more than half of all usable answers (an answer that cannot choose
   counts against it, an answer that never came back does not count),
2. ``both_wordings``: is the single most picked option under each wording that was asked, and
3. ``criteria``: is the single leader on the weighted criteria (V).

Anything else is a split, and the failed tests are listed. Two dated versions are in use, named in
``gates.toml``. The run decides which one applies, never the day it is computed:

* ``[s5_verdict.rule]`` for a panel without seats (the seven recorded runs): two wordings;
* ``[s5_verdict.seat_rule]`` for a panel with seats: each wording or round, companies count alike
  in the criteria, and there is no result at all below the floors of ``shortfalls``.

The site applies the same rule to the exported file (``web/src/lib/verdict.ts``), so the two must
stay equal. A changed rule needs a new name and date there and in ``docs/methodology.md``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

from solon.core.contracts.s03_panel import CANNOT_CHOOSE, FAILED, Framing, Pick
from solon.core.contracts.s05_verdict import Conditions, PickTally, VerdictRule
from solon.core.contracts.topic import OptionId

RULE_NAME = "majority_both_wordings_criteria"
SEAT_RULE_NAME = "majority_every_wording_criteria"
TWO_WORDINGS = (Framing.A, Framing.B)
THREE_WORDINGS = (Framing.NEUTRAL, Framing.A, Framing.B)
TIE = 2e-6
"""V is published at six decimals: anything closer than this is a tie."""


class TooFewAnswers(ValueError):
    """The floors of the seat rule are not met: no result, and a person has to look."""


def _rule(s5: Mapping[str, object], key: str, implemented: str) -> tuple[VerdictRule, Mapping]:
    raw = s5.get(key)
    if not isinstance(raw, Mapping):
        raise ValueError(f"gates.toml [s5_verdict.{key}] is missing")
    rule = VerdictRule(name=str(raw["name"]), date=str(raw["date"]))
    if rule.name != implemented:
        raise ValueError(f"the config names rule {rule.name!r}, this code applies {implemented!r}")
    return rule, raw


def rule_from_config(s5: Mapping[str, object]) -> VerdictRule:
    """The rule named in the config, refused when this code implements another one."""
    return _rule(s5, "rule", RULE_NAME)[0]


def seat_rule_from_config(s5: Mapping[str, object]) -> tuple[VerdictRule, int]:
    """The rule for a panel with seats, and its floor on usable answers for each wording asked."""
    rule, raw = _rule(s5, "seat_rule", SEAT_RULE_NAME)
    return rule, int(raw["usable_per_wording"])


def shortfalls(
    picks: Sequence[Pick], seats: int, wordings: Sequence[Framing], usable_min: int
) -> tuple[str, ...]:
    """Where a panel with seats has too few usable answers for any result; empty when it has enough.

    All wordings together need ``usable_min``, and each wording asked needs more than half of the
    ``seats`` (a company that is missing altogether still counts as a seat).
    """
    usable = [p for p in picks if p.pick != FAILED]
    short = [f"all:{len(usable)}"] if len(usable) < usable_min else []
    for wording in wordings:
        answered = len({p.model_id for p in usable if p.framing is wording})
        if answered * 2 <= seats:
            short.append(f"{wording.value}:{answered}")
    return tuple(short)


def tally(option_ids: Sequence[OptionId], picks: Iterable[Pick]) -> PickTally:
    noted = [p.pick for p in picks]
    if unknown := set(noted) - {*option_ids, CANNOT_CHOOSE, FAILED}:
        raise ValueError(f"picks name unknown options: {sorted(unknown)}")
    failed = noted.count(FAILED)
    return PickTally(
        options={o: noted.count(o) for o in option_ids},
        cannot_choose=noted.count(CANNOT_CHOOSE),
        failed=failed,
        usable=len(noted) - failed,
    )


def tally_by_wording(
    option_ids: Sequence[OptionId], picks: Sequence[Pick]
) -> dict[Framing, PickTally]:
    """One tally per wording that was asked, in the order of ``Framing``."""
    asked = {p.framing for p in picks}
    return {
        f: tally(option_ids, [p for p in picks if p.framing is f]) for f in Framing if f in asked
    }


def leaders(numbers: Mapping[OptionId, float]) -> tuple[OptionId, ...]:
    """Every option that shares the highest number."""
    top = max(numbers.values())
    return tuple(o for o, n in numbers.items() if top - n <= TIE)


def most_picked(t: PickTally) -> tuple[OptionId, ...]:
    """The most picked option or options; empty when nobody picked one."""
    return leaders(t.options) if max(t.options.values()) > 0 else ()


def apply_rule(
    total: PickTally,
    by_wording: Mapping[Framing, PickTally],
    values: Mapping[OptionId, float],
    wordings: Sequence[Framing] = TWO_WORDINGS,
) -> Conditions:
    """The three tests for the single most picked option. All fail when there is no single one."""
    most = most_picked(total)
    if len(most) != 1:
        return Conditions(majority=False, both_wordings=False, criteria=False)
    asked = [by_wording.get(f) for f in wordings]
    return Conditions(
        majority=total.options[most[0]] * 2 > total.usable,
        both_wordings=all(t is not None and most_picked(t) == most for t in asked),
        criteria=leaders(values) == most,
    )
