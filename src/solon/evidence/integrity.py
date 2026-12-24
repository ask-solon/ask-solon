"""Retraction screen: drop papers that were retracted ().

Two signals, both free and keyless:

* OpenAlex ``is_retracted``. The DOIs of papers from every source are checked in batches of at
  most ``BATCH`` (``filter=doi:a|b|...``). A paper that already carries OpenAlex's own flag, or a
  Crossref ``retraction`` notice (``Paper.retracted`` set by the adapter), is not asked again.
* Crossref ``updated-by`` / ``update-to`` of type ``retraction``, read by the Crossref adapter.

Requests go through ``solon.core.http.request_with_retry`` like every other source, so recorded
fixtures and mock transports cover them. A failed batch keeps its papers (fail open) and is
reported as a ``SourceFailure``; ``ReplayMiss`` is never swallowed."""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from typing import Any

import httpx

from solon.core.contracts.common import Frozen
from solon.core.http import HttpError, RateLimited, ReplayMiss, make_client, request_with_retry
from solon.evidence.base import Paper, SourceFailure

URL = "https://api.openalex.org/works"
BATCH = 50
NAME = "retraction_check"


class ScreenOutcome(Frozen):
    kept: tuple[Paper, ...]
    retracted_dois: tuple[str, ...] = ()
    errors: tuple[SourceFailure, ...] = ()


def _checkable(doi: str) -> bool:
    return doi.startswith("10.") and "|" not in doi and "," not in doi


class RetractionChecker:
    def __init__(
        self,
        client: httpx.Client | None = None,
        *,
        api_key: str | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._client = client
        self._api_key = api_key or None
        self._sleep = sleep

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = make_client()
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()

    def screen(self, papers: Sequence[Paper]) -> ScreenOutcome:
        """Split ``papers`` into kept ones and the DOIs (or titles) of the retracted ones."""
        unknown = sorted(
            {p.doi for p in papers if p.doi and p.retracted is None and _checkable(p.doi)}
        )
        retracted: set[str] = set()
        errors: list[SourceFailure] = []
        for start in range(0, len(unknown), BATCH):
            batch = unknown[start : start + BATCH]
            try:
                retracted |= self._retracted_in(batch)
            except ReplayMiss:
                raise  # recorded replays are strict: a miss is never a network error
            except HttpError as exc:
                errors.append(
                    SourceFailure(
                        source=NAME,
                        query=f"{len(batch)} dois",
                        kind="http",
                        message=str(exc),
                        status=exc.status,
                        unavailable=isinstance(exc, RateLimited),
                    )
                )
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                errors.append(
                    SourceFailure(
                        source=NAME,
                        query=f"{len(batch)} dois",
                        kind="parse",
                        message=f"unreadable reply ({type(exc).__name__}: {exc})",
                    )
                )
        kept: list[Paper] = []
        dropped: list[str] = []
        for paper in papers:
            if paper.retracted or (paper.doi and paper.doi in retracted):
                dropped.append(paper.doi or paper.title)
            else:
                kept.append(paper)
        return ScreenOutcome(
            kept=tuple(kept),
            retracted_dois=tuple(sorted(set(dropped))),
            errors=tuple(errors),
        )

    def _retracted_in(self, dois: Sequence[str]) -> set[str]:
        params: dict[str, str | int] = {
            "filter": "doi:" + "|".join(dois),
            "select": "doi,is_retracted",
            "per_page": BATCH,
        }
        if self._api_key:
            params["api_key"] = self._api_key
        response = request_with_retry(
            self._http(), "GET", URL, params=params, headers={}, sleep=self._sleep
        )
        data: Any = response.json()
        flagged = set()
        for work in data["results"]:
            if work.get("is_retracted") and work.get("doi"):
                doi = str(work["doi"]).lower()
                flagged.add(doi.removeprefix("https://doi.org/"))
        return flagged
