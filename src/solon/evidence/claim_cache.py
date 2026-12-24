"""the claim plan of a topic, cached so a rerun reuses its claims (no ``s1_outcomes`` call).

the cache file is ``<dir>/<slug-sha4>.json``, the run id without its date prefix (run ids
are ``{intake:%Y%m%d}-{slug}-{sha4}``, ``ids.topic_id``), so a run on a later day finds it.

its key is computed from the run, never from the file: the stable topic, a hash of the S0
frame (question, options with their definitions, sub-questions: the S0 inputs of
``s1_outcomes``), the ``s1_outcomes`` prompt version and a hash of the claim reply schema
(``ClaimsReply``). ``load`` compares the stored key with that fresh key, so a prompt version bump
or a reply schema change misses (v6 keys held neither, and a v7 run would have reused v6 claims). A v6-format file (no version in its key) is ignored. The file also stores a hash of its outcome
list: an entry whose outcomes were edited, whose claims name an unknown outcome, or whose options
differ from the run's S0 options is ignored too, and the claims are planned again."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from solon.core.config import repo_root
from solon.core.contracts.s00_framing import S0Framing
from solon.core.contracts.topic import Criterion
from solon.core.hashing import bytes_sha256
from solon.evidence.claim_checks import Failed, dropped
from solon.evidence.claim_coverage import ClaimFrame
from solon.evidence.claim_trim import capped
from solon.evidence.outcomes import Claim, ClaimsReply, Outcome, claims_of, truncated
from solon.llm.prompts import load_prompt

CACHE_ENV = "SOLON_CLAIM_CACHE_DIR"
PIN_ENV = "SOLON_CLAIMS_PLAN_DIR"
"""A directory of reviewed plans (``<stable topic>.json``, the cache format); see ``pinned``."""
PROMPT_ID = "s1_outcomes"
DATE_PREFIX = re.compile(r"^\d{8}-(?=.)")


@dataclass(frozen=True)
class ClaimPlan:
    """Outcomes (``o01`` is the primary), claims, the status quo option and plan flags."""

    outcomes: tuple[Outcome, ...]
    claims: tuple[Claim, ...]
    status_quo: str | None = None
    truncated: int = 0
    replanned: bool = False
    search: tuple[tuple[str, str], ...] = ()
    """``(sub_question_id, outcome name)`` of every listed outcome of a sub-question, used by a
    claim or not, in priority order: the claim-track queries search them for every option."""
    trimmed: int = 0
    """Over-cap claims cut in code (D19b, flag ``claims_trimmed:<n>``)."""
    soft: tuple[str, ...] = ()
    """the problem codes of a plan kept after a failed re-ask (``claims_anchor_soft``).
    Not saved: a soft plan is never cached, so the next run asks again (the LLM cache replays)."""
    dropped: tuple[str, ...] = ()
    """``claim_dropped:<code>:<option>/<key>`` of the claims a soft plan lost (not saved)."""
    lost: tuple[Failed, ...] = ()
    """The claims behind ``dropped``, for the pack's stated gaps (not saved)."""
    pinned: bool = False
    """Loaded from a reviewed plan (``PIN_ENV``): no ``s1_outcomes`` call and no re-plan."""


def plan_of(
    reply: ClaimsReply,
    option_ids: Sequence[str],
    cap: int | None = None,
    frame: ClaimFrame | None = None,
    drop: bool = False,
) -> ClaimPlan:
    """The plan of a checked reply: outcomes past ``MAX_CLAIM_OUTCOMES`` cut, and with ``cap``
    each option's claims trimmed to the budget (``claim_trim.capped``; in S0 order with
    ``frame``, ). ``drop`` (soft mode): kept claims that fail a code check are removed
    after the trim, so their slot stays a stated gap (``ClaimPlan.dropped``)."""
    trimmed, cut = truncated(reply)
    trimmed, over = capped(trimmed, option_ids, cap, frame) if cap is not None else (trimmed, 0)
    lost: tuple[Failed, ...] = ()
    if drop:
        trimmed, lost = dropped(trimmed, option_ids, frame.labels if frame is not None else None)
    outcomes, claims = claims_of(trimmed, option_ids)
    sq = reply.status_quo if reply.status_quo in option_ids else None
    search = tuple(
        (o.sub_question_id, o.name.strip())
        for o in trimmed.outcomes
        if o.sub_question_id and o.name.strip()
    )
    return ClaimPlan(
        tuple(outcomes),
        tuple(claims),
        sq,
        cut,
        search=search,
        trimmed=over,
        dropped=tuple(f.flag for f in lost),
        lost=lost,
    )


def stable_topic(run_id: str) -> str:
    """The run id without its ``YYYYMMDD-`` intake date: the same topic on any day."""
    return DATE_PREFIX.sub("", run_id)


def frame_hash(s0: S0Framing) -> str:
    """Hash of the S0 inputs of ``s1_outcomes``: question, options (with their definitions) and
    sub-questions. A changed S0 frame misses the cache."""
    rows = [
        s0.question_neutral or "",
        [[o.option_id, o.label, o.description] for o in s0.options],
        [[q.sub_question_id, q.text] for q in s0.sub_questions],
    ]
    return bytes_sha256(json.dumps(rows, sort_keys=True).encode("utf-8"))


def outcome_hash(outcomes: Sequence[Outcome]) -> str:
    rows = [[o.outcome_id, o.sub_question_id, o.name, o.unit_hint] for o in outcomes]
    return bytes_sha256(json.dumps(rows, sort_keys=True).encode("utf-8"))


def prompt_version() -> str:
    """The packaged ``s1_outcomes`` prompt version."""
    return load_prompt(PROMPT_ID).version


def reply_schema_hash() -> str:
    """Hash of the claim reply schema the plan was parsed with (``ClaimsReply``)."""
    schema = ClaimsReply.model_json_schema()
    return bytes_sha256(json.dumps(schema, sort_keys=True).encode("utf-8"))


def cache_key(topic_id: str, frame: str = "", version: str | None = None) -> str:
    """``<stable topic>:<frame hash 16>:s1_outcomes@v<version>:<reply schema hash 16>``, from the
    run's own inputs (``version`` None: the packaged prompt's)."""
    v = prompt_version() if version is None else version
    return f"{stable_topic(topic_id)}:{frame[:16]}:{PROMPT_ID}@v{v}:{reply_schema_hash()[:16]}"


def default_dir() -> Path:
    override = os.environ.get(CACHE_ENV)
    return Path(override).expanduser() if override else repo_root() / ".cache" / "claims"


@dataclass(frozen=True)
class ClaimCache:
    root: Path
    version: str | None = None
    """The ``s1_outcomes`` prompt version the key carries; None: the packaged prompt's."""

    def path(self, topic_id: str) -> Path:
        return self.root / f"{stable_topic(topic_id)}.json"

    def load(self, topic_id: str, option_ids: Sequence[str], frame: str = "") -> ClaimPlan | None:
        """The cached plan, or None when absent, unreadable or stale (see the module doc)."""
        read = _read(self.path(topic_id), option_ids)
        if read is None or read[0].get("key") != cache_key(topic_id, frame, self.version):
            return None
        return read[1]

    def save(self, topic_id: str, plan: ClaimPlan, frame: str = "") -> Path:
        return write_plan(
            self.path(topic_id), topic_id, plan, cache_key(topic_id, frame, self.version)
        )


def default_pin_dir() -> Path:
    """The pins committed with the repo (``config/claims_plans``)."""
    from solon.core.config import repo_root

    return repo_root() / "config" / "claims_plans"


def pin_sha256(root: Path, topic_id: str) -> str | None:
    """sha256 of the pin file of the topic under ``root``, or None when there is none."""
    path = Path(root) / f"{stable_topic(topic_id)}.json"
    return bytes_sha256(path.read_bytes()) if path.is_file() else None


def pinned(
    root: Path, topic_id: str, option_ids: Sequence[str], sub_ids: Sequence[str]
) -> ClaimPlan | None:
    """A reviewed plan pinned for the topic (``<root>/<stable topic>.json``, the cache format),
    or None. Neither its key (a pin outlives a prompt bump and names no planner model) nor its
    outcome hash (a reviewer edits outcomes) is compared; its claims must name known outcomes,
    and its option ids and sub-question ids must match the run's S0."""
    read = _read(root / f"{stable_topic(topic_id)}.json", option_ids, edited=True)
    if read is None:
        return None
    plan = read[1]
    if any(o.sub_question_id and o.sub_question_id not in sub_ids for o in plan.outcomes):
        return None
    return ClaimPlan(plan.outcomes, plan.claims, plan.status_quo, 0, True, plan.search, pinned=True)


def _read(
    path: Path, option_ids: Sequence[str], edited: bool = False
) -> tuple[dict[str, Any], ClaimPlan] | None:
    """The file's data and plan, or None; ``edited`` (a pin) skips the outcome hash, since a
    reviewer edits the outcomes on purpose."""
    try:
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        outcomes = tuple(
            Outcome(**{**o, "option_ids": tuple(o["option_ids"]),
                       "search_terms": tuple(o["search_terms"])})
            for o in data["outcomes"]
        )  # fmt: skip
        claims = tuple(
            Claim(**{**c, "criterion": Criterion(c["criterion"]) if c["criterion"] else None})
            for c in data["claims"]
        )
        search = tuple((str(q), str(n)) for q, n in data.get("search", ()))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    known = {o.outcome_id for o in outcomes}
    if (
        (not edited and data.get("outcome_hash") != outcome_hash(outcomes))
        or any(c.outcome_id not in known for c in claims)
        or {c.option_id for c in claims} != set(option_ids)
    ):
        return None
    sq = data.get("status_quo")
    sq = sq if sq in option_ids else None
    return data, ClaimPlan(outcomes, claims, sq, 0, bool(data.get("replanned")), search)


def write_plan(path: Path, topic_id: str, plan: ClaimPlan, key: str) -> Path:
    """Write ``plan`` in the cache format (also the format of a pinned plan)."""
    data = {
        "key": key,
        "outcome_hash": outcome_hash(plan.outcomes),
        "topic_id": topic_id,
        "search": [list(p) for p in plan.search],
        "status_quo": plan.status_quo,
        "replanned": plan.replanned,
        "outcomes": [asdict(o) for o in plan.outcomes],
        "claims": [
            {**asdict(c), "criterion": c.criterion.value if c.criterion else None}
            for c in plan.claims
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path
