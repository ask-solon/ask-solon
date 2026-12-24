"""Standard library only, on a run folder, so the pipeline and the export script can share it. Format:
``{"version": 1, "announcement": str, "topic_id": str, "sha256": {stage: hex of output.json},
"news_sha256": hex or null, "origin_commit": hex, "checked_at": ISO 8601}``."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

READY = "publish_ready.json"
VERSION = 1
ASKED_STAGES = ("s00_framing", "s01_evidence", "s02_positions")


def stage_hashes(run: Path) -> dict[str, str]:
    """The sha256 of the bytes of every output the AIs' question is made from."""
    return {
        s: hashlib.sha256((run / "stages" / s / "output.json").read_bytes()).hexdigest()
        for s in ASKED_STAGES
    }


def news_digest(news: Mapping[str, Any] | None) -> str | None:
    if not news:
        return None
    kept = {k: v for k, v in news.items() if k != "say"}
    return hashlib.sha256(json.dumps(kept, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def ready_problem(run: Path, news: Mapping[str, Any] | None) -> str | None:
    """Why the note does not allow asking this run with this sheet (the plain JSON object, dates as
    strings), or None."""
    try:
        note = json.loads((run / READY).read_text(encoding="utf-8"))
        framing = json.loads((run / "stages/s00_framing/output.json").read_text(encoding="utf-8"))
        if note["version"] != VERSION:
            return "the --ready note has another version"
        if note["topic_id"] != framing["topic_id"]:
            return "the --ready note is for another question"
        if note["sha256"] != stage_hashes(run):
            return "the question, evidence or positions changed after the --ready check"
        if note["news_sha256"] != news_digest(news):
            return "the news sheet is not the one of the --ready check"
    except FileNotFoundError:
        return "no --ready check was made before this question was asked"
    except (KeyError, TypeError, ValueError):
        return "the --ready note cannot be read"
    return None
