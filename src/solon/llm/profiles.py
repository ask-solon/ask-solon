"""per-model reasoning profiles (``[llm_guard.model_profiles."<model id>"]``).

A reasoning model that burns its whole cap on hidden thought (mistral-large, mistral-medium and
command-a-plus on ``s3_answer``, ) needs its own settings. A profile names the ``tasks`` it covers
and may set ``reasoning`` (``off``, ``minimal``, ``low``, or ``none`` = send no reasoning
parameter), ``reasoning_max_tokens`` (bounds the hidden thought) and ``cap`` (``max_tokens``).
Only a listed model on a listed task is changed: every other request keeps its bytes and cache key."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from solon.llm.types import LLMRequest

REASONING_WORDS = ("off", "minimal", "low", "none")


def model_profile(
    guard: Mapping[str, Any] | None, model: str, task: str
) -> Mapping[str, Any] | None:
    """The profile of ``model`` when it covers ``task``, else ``None``."""
    if not guard:
        return None
    profile = (guard.get("model_profiles") or {}).get(model)
    if not isinstance(profile, Mapping):
        return None
    # ``by_task.<task>`` is a profile of its own for one task (S6 writer: cap only).
    own = (profile.get("by_task") or {}).get(task)
    if isinstance(own, Mapping):
        return own
    if task not in profile.get("tasks", ()):
        return None
    word = profile.get("reasoning")
    if word is not None and word not in REASONING_WORDS:
        raise ValueError(f"model_profiles.{model}: reasoning must be one of {REASONING_WORDS}")
    return profile


def apply_profile(guard: Mapping[str, Any] | None, request: LLMRequest) -> LLMRequest:
    """``request`` with its model's profile applied; the request itself when none covers it.
    ``thinking_required`` holds for every task: "off" and "minimal" become ``low``."""
    own = ((guard or {}).get("model_profiles") or {}).get(request.model) or {}
    if own.get("thinking_required") and request.reasoning in ("off", "minimal"):
        request = request.model_copy(update={"reasoning": "low"})
    profile = model_profile(guard, request.model, request.task)
    if profile is None:
        return request
    update: dict[str, Any] = {}
    word = profile.get("reasoning")
    if word is not None:
        update["reasoning"] = None if word == "none" else word
        update["reasoning_tokens"] = None
    if profile.get("reasoning_max_tokens"):
        update["reasoning"] = update.get("reasoning") or "low"
        update["reasoning_tokens"] = int(profile["reasoning_max_tokens"])
    if profile.get("cap"):
        update["max_tokens"] = int(profile["cap"])
    return request.model_copy(update=update)
