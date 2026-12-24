"""S1 drops an extra option whose evidence is too thin (``S1Evidence.options_dropped``). S2, S3, S6,
S7 and S16 load S0 through ``debate_view`` so they only ever see the options that are debated.
The function is pure: it returns a copy and reads nothing but its two arguments."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable

from solon.core.contracts.s00_framing import S0Framing
from solon.core.contracts.s01_evidence import S1Evidence
from solon.core.contracts.topic import OptionId


def debate_view(s0: S0Framing, s1: S1Evidence) -> S0Framing:
    """``s0`` without the options in ``s1.options_dropped`` and the cast members who argued them.

    With nothing dropped (or a failed S1) the frame comes back equal to ``s0``. ``core_options``
    are never dropped, so the anchor pair and at least two options always remain. When the drop
    leaves two options and S0 gave no reason for a two-option frame, the drop is the reason, so
    the view is itself a valid frame.
    """
    gone = {d.option_id for d in s1.options_dropped}
    if not gone:
        return s0
    options = tuple(o for o in s0.options if o.option_id not in gone)
    update: dict[str, object] = {"options": options}
    if len(options) == 2 and not s0.option_count_reason.strip():
        update["option_count_reason"] = "; ".join(
            f"{d.option_id} dropped for thin evidence: {d.reason}" for d in s1.options_dropped
        )
    if s0.cast is not None:
        kept = {c: o for c, o in s0.cast.side_assignment.items() if o not in gone}
        update["cast"] = s0.cast.model_copy(
            update={
                "characters": tuple(c for c in s0.cast.characters if c in kept),
                "side_assignment": kept,
            }
        )
    return s0.model_copy(update=update)


def side_order(seed: int, option_ids: Iterable[str]) -> tuple[OptionId, ...]:
    """The published speaking order of the debated options: sorted by ``sha256(f"{seed}:{id}")``.

    Pure and numpy-free, so anyone can re-run it from the published seed. It reads nothing but the
    seed and the ids, and the result does not depend on the order the ids arrive in, so no verdict
    or S0 order can steer who goes first. Over many topic ids each option goes first 1/N of the
    time. The seed is ``seed_for(f"{topic_id}:order")``.
    """
    return tuple(
        sorted(
            option_ids,
            key=lambda i: (hashlib.sha256(f"{seed}:{i}".encode()).hexdigest(), i),
        )
    )
