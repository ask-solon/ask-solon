"""Replayable lookups: every paper and statistics query goes through ``ctx.call("adapter", ...)``.

The sources (``PaperSource`` / ``StatSource``) are pure functions of their HTTP client or library.
S1 never calls them directly. It describes a lookup as ``(op, params)``; ``call_lookup`` persists
the request and the response in ``calls/<call_id>.json`` and records an ``AdapterRef`` in the
manifest. ``lookup_handler`` is the live ``adapter`` handler that answers those calls with the
real sources; under ``replay --source recorded`` the recorded response answers and no source is
touched. Source failures are part of the response (``errors``), so a replay reproduces them.

Lookups are free, so they are not written to ``ledger/adapter_calls.jsonl`` (that ledger is for
paid services priced per chars, seconds, images or posts).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from solon.core.adapter_mode import LIVE
from solon.core.hashing import content_sha256
from solon.core.stage import Handler, StageContext
from solon.evidence.base import Paper, PaperSource, SourceError, SourceFailure, search_all
from solon.evidence.integrity import RetractionChecker
from solon.evidence.sources.openalex import OpenAlexSource
from solon.evidence.stats import StatIndicator, StatSeries, StatSource

OP_PAPERS = "papers.search"
OP_STAT_SEARCH = "stats.search"
OP_STAT_SERIES = "stats.series"
OP_REFERENCES = "papers.references"
OP_CITING_REVIEWS = "papers.citing_reviews"
OPS = (OP_PAPERS, OP_STAT_SEARCH, OP_STAT_SERIES, OP_REFERENCES, OP_CITING_REVIEWS)
ADAPTER = "evidence_lookup"
MOCK = "mock"
RETRACTION_SOURCE = "retraction_check"
SHARED_HOSTS = frozenset({"openalex", RETRACTION_SOURCE})
"""Sources behind one API quota: if one is rate limited out, the others are too."""
SYNTHESIS_SOURCES = frozenset({"europepmc", "campbell"})
"""Synthesis-track sources (``[s1_evidence] europepmc`` / ``campbell``, default off): called only
for queries that carry ``types`` (systematic reviews, meta-analyses); untyped means no request."""


def lookup_key(op: str, params: Mapping[str, Any]) -> str:
    """Cache key of one lookup: the hash of the operation and its parameters."""
    return content_sha256({"op": op, **params})


def call_lookup(
    ctx: StageContext, op: str, params: Mapping[str, Any], *, mode: str = LIVE
) -> dict[str, Any]:
    """Make one lookup through the run store. Returns the response mapping."""
    if op not in OPS:
        raise ValueError(f"unknown lookup {op!r}; expected one of {', '.join(OPS)}")
    request = {"op": op, **params}
    meta = {"adapter": ADAPTER, "vendor": op.split(".")[0], "mode": mode, "params": {"op": op}}
    response = ctx.call("adapter", lookup_key(op, params), request, meta)
    return dict(response)


# --- decoding -----------------------------------------------------------------------------------


def failures_of(response: Mapping[str, Any]) -> tuple[SourceFailure, ...]:
    return tuple(SourceFailure.model_validate(e) for e in response.get("errors", ()))


def papers_of(response: Mapping[str, Any]) -> tuple[Paper, ...]:
    return tuple(Paper.model_validate(p) for p in response.get("papers", ()))


def retraction_checked(response: Mapping[str, Any]) -> bool:
    """False when the retraction screen did not run (older responses: assumed run)."""
    return bool(response.get("retraction_checked", True))


def retracted_of(response: Mapping[str, Any]) -> tuple[str, ...]:
    return tuple(str(d) for d in response.get("retracted_dois", ()))


def indicators_of(response: Mapping[str, Any]) -> tuple[StatIndicator, ...]:
    return tuple(StatIndicator.model_validate(i) for i in response.get("indicators", ()))


def series_of(response: Mapping[str, Any]) -> tuple[StatSeries, ...]:
    return tuple(StatSeries.model_validate(s) for s in response.get("series", ()))


# --- the live handler ----------------------------------------------------------------------------


def lookup_handler(
    papers: Sequence[PaperSource],
    stats: Sequence[StatSource],
    retractions: RetractionChecker | None = None,
) -> Mapping[str, Handler]:
    """``run_stage(..., handlers=...)`` entry for live lookups: ``{"adapter": handler}``.

    With ``retractions`` the paper hits are screened: retracted papers are dropped and their DOIs
    listed in the response as ``retracted_dois``.

    ``ReplayMiss`` and unexpected exceptions propagate; a ``SourceError`` becomes an ``errors``
    entry so one failing source never stops the stage.
    """
    by_name = {s.name: s for s in stats}
    down: set[str] = set()

    def mark_down(failures: Sequence[SourceFailure]) -> None:
        for f in failures:
            if f.unavailable:
                down.add(f.source)
                if f.source in SHARED_HOSTS:
                    down.update(SHARED_HOSTS)

    def skipped(source: str, query: str) -> SourceFailure:
        return SourceFailure(
            source=source,
            query=query,
            kind="http",
            message="unavailable for the rest of the run (rate limited earlier); not called",
            unavailable=True,
        )

    def related(request: Mapping[str, Any], op: str) -> dict[str, Any]:
        """OpenAlex works tied to ``request["work"]``: its references or the reviews citing it."""
        work = str(request["work"])
        source = next((p for p in papers if isinstance(p, OpenAlexSource)), None)
        errors: list[SourceFailure] = []
        found: tuple[Paper, ...] = ()
        retracted: tuple[str, ...] = ()
        checked = retractions is not None
        seed_versions = 0
        if source is None:
            return {
                "papers": [],
                "retracted_dois": [],
                "retraction_checked": checked,
                "errors": [],
            }
        if source.name in down:
            errors.append(skipped(source.name, work))
        else:
            try:
                limit = int(request.get("limit", 40 if op == OP_REFERENCES else 10))
                since = int(request.get("since_year", 2000))
                if op == OP_REFERENCES:
                    found = tuple(source.references(work, limit=limit, since_year=since))
                else:
                    seed = request.get("seed_version_of")
                    version_of = (
                        (str(seed[0]), str(seed[1]), None if seed[2] is None else int(seed[2]))
                        if seed
                        else None
                    )
                    found = tuple(
                        source.citing_reviews(
                            work, limit=limit, since_year=since, version_of=version_of
                        )
                    )
                    seed_versions = source.last_seed_versions
            except SourceError as exc:
                failed = _failure(exc, work)
                errors.append(failed)
                mark_down([failed])
        if retractions is not None and found:
            if RETRACTION_SOURCE in down:
                checked = False
                errors.append(skipped(RETRACTION_SOURCE, work))
            else:
                screened = retractions.screen(found)
                found, retracted = screened.kept, screened.retracted_dois
                errors += screened.errors
                mark_down(screened.errors)
                checked = not any(e.unavailable for e in screened.errors)
        return {
            "papers": [p.model_dump(mode="json") for p in found],
            "retracted_dois": list(retracted),
            "retraction_checked": checked,
            "errors": [e.model_dump(mode="json") for e in errors],
            "seed_versions": seed_versions,
        }

    def handle(request: Mapping[str, Any]) -> dict[str, Any]:
        op = request["op"]
        if op in (OP_REFERENCES, OP_CITING_REVIEWS):
            return related(request, op)
        if op == OP_PAPERS:
            typed = bool(request.get("types"))
            live = [
                p
                for p in papers
                if p.name not in down and (typed or p.name not in SYNTHESIS_SOURCES)
            ]
            errors = [skipped(p.name, request["query"]) for p in papers if p.name in down]
            outcome = search_all(
                live,
                request["query"],
                limit=int(request["limit"]),
                since_year=int(request["since_year"]),
                types=tuple(request.get("types") or ()) or None,
            )
            found_papers, retracted = outcome.papers, ()
            errors += outcome.errors
            mark_down(outcome.errors)
            checked = retractions is not None
            if retractions is not None:
                if RETRACTION_SOURCE in down:
                    checked = False
                    errors.append(skipped(RETRACTION_SOURCE, request["query"]))
                else:
                    screened = retractions.screen(found_papers)
                    found_papers, retracted = screened.kept, screened.retracted_dois
                    errors += screened.errors
                    mark_down(screened.errors)
                    checked = not any(e.unavailable for e in screened.errors)
            return {
                "papers": [p.model_dump(mode="json") for p in found_papers],
                "retracted_dois": list(retracted),
                "retraction_checked": checked,
                "errors": [e.model_dump(mode="json") for e in errors],
            }
        if op == OP_STAT_SEARCH:
            found: list[StatIndicator] = []
            errors: list[SourceFailure] = []
            for source in stats:
                if source.name in down:
                    errors.append(skipped(source.name, request["query"]))
                    continue
                try:
                    found.extend(source.search(request["query"], limit=int(request["limit"])))
                except SourceError as exc:
                    failed_search = _failure(exc, request["query"])
                    errors.append(failed_search)
                    mark_down([failed_search])
            return {
                "indicators": [i.model_dump(mode="json") for i in found],
                "errors": [e.model_dump(mode="json") for e in errors],
            }
        if op == OP_STAT_SERIES:
            source = by_name[request["source"]]
            if source.name in down:
                return {
                    "series": [],
                    "errors": [skipped(source.name, request["source_id"]).model_dump(mode="json")],
                }
            try:
                series = source.series(
                    request["source_id"],
                    geography=tuple(request.get("geography", ())),
                    start_year=request.get("start_year"),
                    max_series=int(request.get("max_series", 3)),
                )
                failure: list[SourceFailure] = []
            except SourceError as exc:
                series, failure = [], [_failure(exc, request["source_id"])]
                mark_down(failure)
            return {
                "series": [s.model_dump(mode="json") for s in series],
                "errors": [e.model_dump(mode="json") for e in failure],
            }
        raise ValueError(f"unknown lookup {op!r}")

    return {"adapter": handle}


def _failure(exc: SourceError, query: str) -> SourceFailure:
    return SourceFailure(
        source=exc.source,
        query=query,
        kind=exc.kind,
        message=exc.message,
        status=exc.status,
        unavailable=exc.unavailable,
    )
