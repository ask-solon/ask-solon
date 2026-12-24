"""reasoning room for the S2-S7 writer, panel and judge tasks.

``[llm_guard] reasoning_low_tasks`` are sent with ``reasoning`` effort ``low`` (the S1 helpers of
send ``off``), and each cap in ``task_max_tokens`` (``[s3_panel] answer_max_tokens`` for an
S3 answer) is the visible reply plus a reasoning allowance. A reply that still comes back empty, or
cut at its cap, is sent once more to the *same model* (another provider when OpenRouter has one)
at ``empty_retry_cap_factor`` x the cap, and flagged ``empty_retry:<task>:<model>``. The model is
never swapped: the panel's regional mix and the writer's bloc are the point. Only then does the
stage record the failure (``answer_failed``, ``steelman_failed``, ``writer_failed`` ...)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Literal

from solon.llm.guard import TokenLimits
from solon.llm.types import EmptyReplyError, LLMRequest, LLMResponse

Reasoning = Literal["off", "minimal", "low"]
DEFAULT_RETRY_FACTOR = 2.0


def guard_of(config: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """``[llm_guard]`` from a stage's config snapshot: its own key (``gates.llm_guard``), or
    inside ``gates`` for a stage that snapshots all of gates.toml (S7)."""
    guard = config.get("gates.llm_guard")
    if guard is None and isinstance(config.get("gates"), Mapping):
        guard = config["gates"].get("llm_guard")
    return guard


def task_reasoning(guard: Mapping[str, Any] | None, task: str) -> Reasoning | None:
    """The ``reasoning`` of ``task``: ``off``/``minimal`` for a helper, ``low`` for a
    reasoning-room task, else ``None`` (nothing sent)."""
    if not guard:
        return None
    if task in guard.get("helper_tasks", ()):
        return "minimal" if guard.get("helper_reasoning") == "minimal" else "off"
    if task in guard.get("reasoning_low_tasks", ()):
        return "low"
    return None


def retry_cap(guard: Mapping[str, Any] | None, request: LLMRequest) -> int | None:
    """The cap of the one retry of an empty or cut reply of a reasoning-room task, else ``None``."""
    if not guard or request.task not in guard.get("reasoning_low_tasks", ()):
        return None
    cap = TokenLimits.from_config(guard).for_request(request)
    return int(cap * float(guard.get("empty_retry_cap_factor", DEFAULT_RETRY_FACTOR)))


def empty_flag(request: LLMRequest, *detail: str) -> str:
    return ":".join(("empty_retry", request.task, request.model, *detail))


def noting_empty(
    complete: Callable[[LLMRequest], LLMResponse], note: Callable[[str], None]
) -> Callable[[LLMRequest], LLMResponse]:
    """``complete`` that notes ``empty_retry:<task>:<model>`` for every empty reply it passes on."""

    def call(request: LLMRequest) -> LLMResponse:
        try:
            return complete(request)
        except EmptyReplyError:
            note(empty_flag(request))
            raise

    return call
