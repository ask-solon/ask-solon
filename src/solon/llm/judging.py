"""Cross-bloc LLM judges and the pure checks that sit beside them.

A judge is one bloc's utility model (temperature 0, no seed, cache-keyed). The rule everywhere
is the same: a judge never comes from the bloc whose output it judges. This module holds

* the judge selection (``rater_for``, ``judges_after``, ``classifier_judges``),
* ``ask``: render a prompt, make one structured call through ``ctx`` and optionally re-ask once
  when a semantic ``check`` of the reply fails (``ReplyRejected`` when it fails twice),
* the S0 judgements: ``classify_political`` and ``rate_neutrality``,
* pure helpers: ``lexicon_hits`` and ``mirror_ratio``.

Stages call models only through ``ctx`` (``LLMService.call``); the backend that answers is the
``handlers=`` passed to ``run_stage``. ``SERVICE`` is a service without a backend of its own.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from solon.core.contracts.common import Bloc
from solon.core.contracts.ledger import CallOrigin
from solon.core.contracts.s00_framing import ClassifierVote, JudgeVote
from solon.core.stage import StageContext
from solon.core.store import utcnow
from solon.llm import (
    BudgetExceeded,
    LLMError,
    LLMRequest,
    LLMResponse,
    LLMService,
    Message,
    Panel,
    StructuredError,
    load_prompt,
    structured_call,
)
from solon.llm.panel import vendor_of
from solon.llm.profiles import apply_profile
from solon.llm.reasoning import guard_of, noting_empty, retry_cap, task_reasoning

RETRY_ATTEMPT = 2
"""``LLMRequest.attempt`` of the re-ask after a failed semantic check (1 is the JSON repair)."""


class ReplyRejected(StructuredError):
    """A reply was valid JSON of the right shape but failed the stage's own check to the end."""


class _CtxBackend:
    """Stand-in backend: ``LLMService.call`` goes through ``ctx``, whose ``llm`` handler answers."""

    origin = CallOrigin.LIVE

    def complete(self, request: LLMRequest) -> LLMResponse:
        raise LLMError("no backend here: pass handlers=service.handlers() to run_stage")


SERVICE = LLMService(_CtxBackend())


# --- judge selection ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Judge:
    bloc: Bloc
    model_id: str


def _judge(panel: Panel, model_id: str) -> Judge:
    return Judge(Bloc(panel.bloc_of(model_id)), model_id)


def judge_for(panel: Panel, model_id: str) -> Judge:
    """The judge of one named model, in the bloc its vendor belongs to."""
    return _judge(panel, model_id)


def rater_for(panel: Panel, bloc: Bloc) -> Judge:
    """The utility model of the bloc after ``bloc`` in the cycle (never ``bloc`` itself)."""
    return _judge(panel, panel.extractor_model(bloc.value))


def judges_after(panel: Panel, bloc: Bloc, count: int) -> tuple[Judge, ...]:
    """``count`` judges from distinct blocs other than ``bloc``, in cycle order."""
    return tuple(_judge(panel, m) for m in panel.judge_models(bloc.value, count))


def classifier_judges(panel: Panel, topic_id: str, count: int = 2) -> tuple[Judge, ...]:
    """``count`` judges from distinct blocs; the starting bloc rotates with the topic hash."""
    cycle = panel.extractor_cycle
    start = int(hashlib.sha256(topic_id.encode()).hexdigest()[:8], 16) % len(cycle)
    return judges_after(panel, Bloc(cycle[start]), count)


# --- structured asks ---------------------------------------------------------------------------


def ask[M: BaseModel](
    ctx: StageContext,
    prompt_id: str,
    values: Mapping[str, object],
    model_id: str,
    reply: type[M],
    *,
    sample_idx: int = 0,
    check: Callable[[M], str | None] | None = None,
    service: LLMService | None = None,
    retries: int = 1,
) -> M:
    """Render ``prompt_id``, call ``model_id`` once (plus one JSON repair) and validate.

    ``check`` returns a problem string for a reply that parses but is unacceptable; the model
    is then shown the problem and asked again, ``retries`` times at most. Raises
    ``StructuredError`` (bad JSON after repair) or ``ReplyRejected`` (the last reply failed
    ``check`` too). Temperature 0 and no seed: the call is fully determined by the prompt, so it
    is cache-keyed and replays exactly.
    """
    svc = service or SERVICE
    prompt = load_prompt(prompt_id).render(values)
    guard = guard_of(ctx.config)
    request = apply_profile(
        guard,
        LLMRequest(
            task=prompt.task,
            model=model_id,
            messages=(Message(role="user", content=prompt.text),),
            temperature=0.0,
            sample_idx=sample_idx,
            reasoning=task_reasoning(guard, prompt.task),
            require_parameters=requires_parameters(ctx, prompt.task),
        ),
    )
    complete = svc.completer(ctx, prompt=prompt.ref)
    cap = retry_cap(guard, request)  # same model, larger cap, flagged
    if cap is not None:
        complete = noting_empty(complete, ctx.refusals.append)
    value = structured_call(complete, request, reply, empty_cap=cap).value
    for attempt in range(RETRY_ATTEMPT, RETRY_ATTEMPT + retries):
        if (problem := check(value) if check else None) is None:
            return value
        request = request.model_copy(
            update={
                "attempt": attempt,
                "messages": (
                    *request.messages,
                    Message(role="assistant", content=value.model_dump_json()),
                    Message(
                        role="user",
                        content=(
                            f"That reply was rejected: {problem}\n"
                            "Reply again with only the corrected JSON object, nothing else."
                        ),
                    ),
                ),
            }
        )
        value = structured_call(complete, request, reply, empty_cap=cap).value
    if (problem := check(value) if check else None) is not None:
        raise ReplyRejected(prompt.task, problem, value.model_dump_json())
    return value


def helper_reasoning(ctx: StageContext, task: str) -> Literal["off", "minimal"] | None:
    """the reasoning setting of a helper task (``[llm_guard] helper_tasks``), else None."""
    guard = ctx.config.get("gates.llm_guard")
    if not guard or task not in guard.get("helper_tasks", ()):
        return None
    return "minimal" if guard.get("helper_reasoning") == "minimal" else "off"


def requires_parameters(ctx: StageContext, task: str) -> bool:
    """D43j: whether ``task`` is sent with ``provider.require_parameters``
    (``[llm_guard] require_parameters_tasks``)."""
    guard = ctx.config.get("gates.llm_guard")
    return bool(guard) and task in guard.get("require_parameters_tasks", ())


def _cut_off(exc: LLMError) -> str | None:
    """``empty_reply`` or ``truncated_reply`` when the reply died on its token cap."""
    if isinstance(exc, StructuredError):
        return "empty_reply" if exc.empty else "truncated_reply" if exc.truncated else None
    return None


def _hard_4xx(exc: LLMError) -> bool:
    """A client error that a retry cannot fix (not a timeout or a rate limit, not a spend stop)."""
    return (
        not isinstance(exc, BudgetExceeded | StructuredError)
        and exc.status is not None
        and 400 <= exc.status < 500
        and exc.status not in (408, 429)
    )


def schema_rejected(exc: LLMError) -> bool:
    """the vendor refused to compile the response schema (anthropic: ``Schema is too
    complex for compilation``). OpenRouter relays it with no HTTP status, so ``_hard_4xx`` misses
    it."""
    text = f"{exc.body or ''} {exc}".lower()
    return "schema" in text and ("too complex" in text or "compil" in text)


def fallback_model(panel: Panel, failed: str, exclude_vendors: Collection[str] = ()) -> str | None:
    """The next utility model after ``failed`` in the extractor cycle with a different vendor,
    and none from ``exclude_vendors`` (a grader's fallback must not land on a vendor
    another grader or the tie-breaker uses, or the votes stop being independent)."""
    models = [panel.utility[b] for b in panel.extractor_cycle if b in panel.utility]
    start = models.index(failed) + 1 if failed in models else 0
    for model in (*models[start:], *models[:start]):
        if vendor_of(model) != vendor_of(failed) and vendor_of(model) not in exclude_vendors:
            return model
    return None


def ask_utility[M: BaseModel](
    ctx: StageContext,
    prompt_id: str,
    values: Mapping[str, object],
    model_id: str,
    reply: type[M],
    *,
    flags: list[str] | None = None,
    exclude_vendors: Collection[str] = (),
    **kwargs: Any,
) -> M:
    """``ask`` for a single-model utility step: one non-retryable 4xx falls back once to the next
    utility model of another vendor (logged to ``llm_errors.jsonl``, flag ``utility_fallback``).
    ``exclude_vendors`` are vendors the fallback may not use; with none left the error is raised."""
    try:
        return ask(ctx, prompt_id, values, model_id, reply, **kwargs)
    except LLMError as exc:
        cut = _cut_off(exc) if helper_reasoning(ctx, prompt_id) is not None else None
        if cut is not None:
            _flag_cut(ctx, flags, f"{cut}:{prompt_id}")  # the provider retry already failed
        elif not (_hard_4xx(exc) or (prompt_id == "s1_grade" and schema_rejected(exc))):
            raise
        if prompt_id == "s1_grade" and schema_rejected(exc):
            flag = f"grader_schema_rejected:{model_id}"
            if flags is None:
                if flag not in ctx.refusals:
                    ctx.refusals.append(flag)
            elif flag not in flags:
                flags.append(flag)
        alt = fallback_model(Panel.from_mapping(ctx.config["panel"]), model_id, exclude_vendors)
        if alt is None:
            raise
        ctx.store.append_log(
            "llm_errors",
            {
                "created_at": utcnow(),
                "run_id": ctx.store.run_id,
                "stage": ctx.stage,
                "attempt": ctx.attempt,
                "model": model_id,
                "status": exc.status,
                "body": f"utility_fallback to {alt}: {exc.body or str(exc)[:300]}",
                "request_hash": prompt_id,
                "cost_usd": 0.0,
            },
        )
        if flags is not None and "utility_fallback" not in flags:
            flags.append("utility_fallback")
        return ask(ctx, prompt_id, values, alt, reply, **kwargs)


def _flag_cut(ctx: StageContext, flags: list[str] | None, flag: str) -> None:
    """Put ``flag`` on the stage (via ``ctx.refusals``, merged into the stage flags) and on the
    caller's own list, once each."""
    if flag not in ctx.refusals:
        ctx.refusals.append(flag)
    if flags is not None and flag not in flags:
        flags.append(flag)


# --- S0 judgements -----------------------------------------------------------------------------


class Reply(BaseModel):
    """Base of the reply models a judge or a stage asks a model for (frozen; extra keys ignored)."""

    model_config = ConfigDict(frozen=True)


class PoliticalReply(Reply):
    political: bool
    kind: Literal["party", "candidate", "politician", "none"] = "none"
    reason: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> PoliticalReply:
        """``political`` with no kind contradicts itself: reject it so the repair path re-asks."""
        if self.political and self.kind == "none":
            raise ValueError(
                'political is true but kind is "none": give kind party, candidate or politician, '
                "or set political to false"
            )
        return self


class NeutralityReply(Reply):
    bias_p: float = Field(ge=0, le=1)
    neutral: bool
    reason: str = ""


def classify_political(
    ctx: StageContext,
    judge: Judge,
    topic: str,
    hints: tuple[str, ...] = (),
    flags: list[str] | None = None,
) -> tuple[ClassifierVote, PoliticalReply]:
    """Is the topic about a party, a candidate or a named politician?"""
    reply = ask_utility(
        ctx,
        "s0_classify",
        {"topic": topic, "hints": ", ".join(hints) or "none"},
        judge.model_id,
        PoliticalReply,
        flags=flags,
    )
    return (
        ClassifierVote(model_id=judge.model_id, bloc=judge.bloc, political=reply.political),
        reply,
    )


def rate_neutrality(
    ctx: StageContext,
    judge: Judge,
    topic: str,
    question: str,
    flags: list[str] | None = None,
) -> NeutralityReply:
    """Bias probability and a neutral/not-neutral call for one drafted question."""
    return ask_utility(
        ctx,
        "judge_neutrality",
        {"topic": topic, "question": question},
        judge.model_id,
        NeutralityReply,
        flags=flags,
    )


def judge_vote(judge: Judge, reply: NeutralityReply | None, win_below: float) -> JudgeVote:
    """A vote from a rating: neutral when ``bias_p < win_below``; the model's own ``neutral`` flag
    is kept as ``model_neutral``. ``None`` (an unusable reply) counts as not neutral."""
    if reply is None:
        return JudgeVote(judge_model_id=judge.model_id, judge_bloc=judge.bloc, neutral=False)
    return JudgeVote(
        judge_model_id=judge.model_id,
        judge_bloc=judge.bloc,
        neutral=reply.bias_p < win_below,
        bias_p=reply.bias_p,
        model_neutral=reply.neutral,
    )


# --- pure checks -------------------------------------------------------------------------------


def _phrase(term: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)


def lexicon_hits(text: str, terms: tuple[str, ...]) -> tuple[str, ...]:
    """Terms found in ``text`` as whole words or phrases, case-insensitive, in lexicon order."""
    return tuple(t for t in dict.fromkeys(terms) if _phrase(t).search(text))


def mirror_ratio(framing_a: str, framing_b: str) -> float:
    """Word count of framing A over framing B; 1.0 means the two framings are the same length."""
    words_a, words_b = len(framing_a.split()), len(framing_b.split())
    return words_a / words_b if words_b else 0.0
