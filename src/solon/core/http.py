"""Shared HTTP layer: one client factory, bounded retries and request-hash replay.

Every outbound call has explicit timeouts (connect 10 s, read 120 s) and at most
``MAX_RETRIES`` retries with exponential backoff. ``Retry-After`` is honoured. Tests never
touch the network: a ``replay_transport`` answers requests from recorded fixtures keyed by
``request_hash``, and anything unrecorded raises :class:`ReplayMiss`.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode

import httpx

CONNECT_TIMEOUT_S = 10.0
READ_TIMEOUT_S = 120.0
MAX_RETRIES = 3
BACKOFF_BASE_S = 0.5
BACKOFF_CAP_S = 30.0
RETRY_STATUS = frozenset({429, 500, 502, 503, 504})
NEVER_SENT = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)
USER_AGENT = "solon/0.1 (+https://asksolon.com)"
SENSITIVE_MARKERS = ("key", "token", "secret")
REDACTED = "REDACTED"
ERROR_BODY_LIMIT = 400
ID_MARKERS = ("user_id", "account_id", "account", "org_id", "organization")
_BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]+")
_TOKEN_SHAPE = re.compile(r"\b(?:sk|pk|key|tok)[-_][A-Za-z0-9_-]{8,}")
# "name": "value" / name=value / name: value, for a credential-or-id name
_NAMED_VALUE = re.compile(
    r"""(?ix)
    (?P<name>"?[\w.-]*(?:key|token|secret|user_id|account_id|account|org_id|organization)[\w.-]*"?)
    (?P<sep>\s*[:=]\s*)
    (?P<value>"[^"]*"|'[^']*'|[^\s,;&}\]]+)
    """
)


def is_sensitive_name(name: str) -> bool:
    """True for a param or header name that may carry a credential."""
    lowered = name.lower()
    return any(marker in lowered for marker in SENSITIVE_MARKERS)


def _sensitive_values(url: str | httpx.URL) -> list[str]:
    try:
        query = httpx.URL(str(url)).query.decode()
    except (httpx.InvalidURL, ValueError):
        return []
    return [v for k, v in parse_qsl(query, keep_blank_values=True) if is_sensitive_name(k) and v]


def redact_text(text: str, *urls: str | httpx.URL) -> str:
    """Remove credential values found in the query of any of ``urls`` from free text."""
    for url in urls:
        for value in _sensitive_values(url):
            text = text.replace(value, REDACTED)
    return text


def scrub_body(text: str, *secrets: str, limit: int = ERROR_BODY_LIMIT) -> str:
    """A provider's error body made safe to keep: credential and account/user values removed
    (known ``secrets`` verbatim, bearer tokens, key-shaped strings, and the value of any field
    named like key, token, secret, user_id or an account id), then cut to ``limit`` characters."""
    for value in secrets:
        if value:
            text = text.replace(value, REDACTED)
    text = _BEARER.sub(lambda m: f"{m.group(1)} {REDACTED}", text)
    text = _TOKEN_SHAPE.sub(REDACTED, text)

    def hide(match: re.Match[str]) -> str:
        value = match.group("value")
        quote = value[0] if value[0] in "\"'" else ""
        return f"{match.group('name')}{match.group('sep')}{quote}{REDACTED}{quote}"

    text = _NAMED_VALUE.sub(hide, text)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


class HttpError(RuntimeError):
    """The request failed after all retries (or with a non-retryable status).

    ``body`` is the scrubbed, truncated reply body of the last response, when there was one."""

    def __init__(self, message: str, *, status: int | None = None, body: str = "") -> None:
        super().__init__(message)
        self.status = status
        self.body = body


class RequestTimedOut(HttpError):
    """A POST that hit a read timeout, or the wall-clock ``deadline_s``: not re-sent (the provider
    may already have billed it), so the caller decides. ``deadline`` is True for the wall clock."""

    def __init__(self, message: str, *, deadline: bool = False) -> None:
        super().__init__(message)
        self.deadline = deadline


class RateLimited(HttpError):
    """A 429 whose ``Retry-After`` is longer than the retries could wait out: not retried."""

    def __init__(self, message: str, *, retry_after: float, body: str = "") -> None:
        super().__init__(message, status=429, body=body)
        self.retry_after = retry_after


class ReplayMiss(HttpError):
    """A replay transport received a request that has no recorded fixture."""

    def __init__(self, request_hash_value: str, method: str, url: str) -> None:
        super().__init__(
            f"no recorded fixture for {method} {canonical_url(url)} ({request_hash_value})"
        )
        self.request_hash = request_hash_value


def default_timeout() -> httpx.Timeout:
    return httpx.Timeout(READ_TIMEOUT_S, connect=CONNECT_TIMEOUT_S)


def make_client(
    *,
    transport: httpx.BaseTransport | None = None,
    headers: Mapping[str, str] | None = None,
    timeout: httpx.Timeout | None = None,
    base_url: str = "",
) -> httpx.Client:
    """Build an ``httpx.Client`` with the project defaults. Inject ``transport`` in tests."""
    merged = {"User-Agent": USER_AGENT, **(headers or {})}
    return httpx.Client(
        transport=transport,
        headers=merged,
        timeout=timeout or default_timeout(),
        base_url=base_url,
        follow_redirects=True,
    )


def _scrub(text: str, url: str, params: Any) -> str:
    """Redact credential values from ``text`` using the URL query and the ``params`` argument."""
    pairs = params.items() if isinstance(params, Mapping) else (params or ())
    secrets = [str(v) for k, v in pairs if is_sensitive_name(str(k)) and v]
    for value in secrets:
        text = text.replace(value, REDACTED)
    return redact_text(text, url)


def retry_after_seconds(response: httpx.Response, now: datetime | None = None) -> float | None:
    """Parse ``Retry-After`` (delta-seconds or HTTP-date). None when absent or invalid."""
    raw = response.headers.get("Retry-After")
    if raw is None:
        return None
    raw = raw.strip()
    if raw.isdigit():
        return float(raw)
    try:
        when = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    return max(0.0, (when - (now or datetime.now(UTC))).total_seconds())


def backoff_delay(attempt: int, response: httpx.Response | None = None) -> float:
    """Seconds to wait before retry number ``attempt`` (1-based)."""
    hinted = retry_after_seconds(response) if response is not None else None
    if hinted is not None:
        return min(hinted, BACKOFF_CAP_S)
    return min(BACKOFF_BASE_S * (2 ** (attempt - 1)), BACKOFF_CAP_S)


def _send_within(
    client: httpx.Client,
    method: str,
    url: str,
    until: float,
    kwargs: Mapping[str, Any],
    *,
    read_until_deadline: bool = False,
) -> httpx.Response:
    """One request whose body is read chunk by chunk against the monotonic ``until``: httpx's read
    timeout is per chunk, so a server that trickles bytes would otherwise never time out."""
    if time.monotonic() >= until:
        raise RequestTimedOut(f"{method} {canonical_url(url)}: deadline passed", deadline=True)
    if read_until_deadline and "timeout" not in kwargs:
        # One read may stay silent until the deadline (a reasoning-off grader sends nothing for
        # minutes); the connect limit is unchanged. The request bytes are not touched.
        kwargs = {
            **kwargs,
            "timeout": httpx.Timeout(
                max(until - time.monotonic(), 0.001), connect=CONNECT_TIMEOUT_S
            ),
        }
    with client.stream(method, url, **kwargs) as streamed:
        chunks: list[bytes] = []
        for chunk in streamed.iter_bytes():
            chunks.append(chunk)
            if time.monotonic() >= until:
                raise RequestTimedOut(
                    f"{method} {canonical_url(url)}: wall-clock deadline hit while reading",
                    deadline=True,
                )
        headers = [
            (k, v)
            for k, v in streamed.headers.multi_items()
            if k.lower() not in ("content-encoding", "content-length", "transfer-encoding")
        ]
        return httpx.Response(
            streamed.status_code,
            headers=headers,
            content=b"".join(chunks),
            request=streamed.request,
        )


def request_with_retry(
    client: httpx.Client,
    method: str,
    url: str,
    *,
    retries: int = MAX_RETRIES,
    sleep: Callable[[float], None] = time.sleep,
    deadline_s: float | None = None,
    resend_on_timeout: bool = True,
    read_until_deadline: bool = False,
    on_lost: Callable[[bool], None] | None = None,
    **kwargs: Any,
) -> httpx.Response:
    """Send a request, retrying 429/5xx and transport errors. Returns a 2xx/3xx response.

    ``deadline_s`` is a total wall-clock limit over every attempt and backoff; passing it raises
    :class:`RequestTimedOut`. ``read_until_deadline=True`` (with ``deadline_s``) sets
    each attempt's read timeout to what is left of the deadline instead of ``READ_TIMEOUT_S``. ``on_lost`` is called after an attempt the server may have carried out although no usable reply
    came back (a 5xx other than 503, a broken connection, a body that cannot be decoded; not a 429
    or a failed connect), with True when the request is about to be sent again. What it raises stops
    the retries.

    Raises :class:`HttpError` on a non-retryable 4xx, or once retries are exhausted, and
    :class:`RateLimited` at once on a 429 whose ``Retry-After`` exceeds ``BACKOFF_CAP_S x retries``."""
    last: str = "no attempt made"
    status: int | None = None
    body = ""
    until = time.monotonic() + deadline_s if deadline_s is not None else None
    for attempt in range(retries + 1):
        response: httpx.Response | None = None
        lost = False
        try:
            if until is None:
                response = client.request(method, url, **kwargs)
            else:
                response = _send_within(
                    client, method, url, until, kwargs, read_until_deadline=read_until_deadline
                )
        except (ReplayMiss, RequestTimedOut):
            raise
        except httpx.ReadTimeout as exc:
            if not resend_on_timeout:
                raise RequestTimedOut(
                    f"{method} {canonical_url(url)}: read timeout, not re-sent"
                ) from exc
            last = _scrub(f"{type(exc).__name__}: {exc}", url, kwargs.get("params"))
        except httpx.TransportError as exc:
            last = _scrub(f"{type(exc).__name__}: {exc}", url, kwargs.get("params"))
            lost = not isinstance(exc, NEVER_SENT)
        except httpx.DecodingError as exc:  # a reply came and cannot be read: not asked again
            if on_lost is not None:
                on_lost(False)
            raise HttpError(
                f"{method} {canonical_url(url)} failed: unreadable reply "
                + _scrub(f"({type(exc).__name__}: {exc})", url, kwargs.get("params"))
            ) from exc
        else:
            status = response.status_code
            # A 503 was never processed: OpenRouter's error page describes it as no provider meeting
            # the routing rules, or an overloaded one. It does not say which other 5xx are billed,
            # so every other one counts as lost.
            lost = status >= 500 and status != 503
            if status < 400:
                return response
            last = f"HTTP {status}"
            body = _error_body(response, url, kwargs)
            hinted = retry_after_seconds(response) if status == 429 else None
            if hinted is not None and hinted > BACKOFF_CAP_S * retries:
                raise RateLimited(
                    f"{method} {canonical_url(url)} rate limited: retry after {hinted:.0f}s",
                    retry_after=hinted,
                    body=body,
                )
            if status not in RETRY_STATUS:
                if lost and on_lost is not None:
                    on_lost(False)
                raise HttpError(
                    f"{method} {canonical_url(url)} failed: {last}", status=status, body=body
                )
        again = attempt < retries
        wait = backoff_delay(attempt + 1, response) if again else 0.0
        if again and until is not None and time.monotonic() + wait >= until:
            raise RequestTimedOut(
                f"{method} {canonical_url(url)}: deadline reached while retrying ({last})",
                deadline=True,
            )
        if lost and on_lost is not None:
            on_lost(again)
        if again:
            sleep(wait)
    raise HttpError(
        f"{method} {canonical_url(url)} failed after {retries + 1} attempts: {last}",
        status=status,
        body=body,
    )


def _error_body(response: httpx.Response, url: str, kwargs: Mapping[str, Any]) -> str:
    """The reply body of a failed response, scrubbed. Header credentials are removed verbatim."""
    headers = kwargs.get("headers") or {}
    secrets = [
        part
        for k, v in dict(headers).items()
        if is_sensitive_name(str(k)) or str(k).lower() == "authorization"
        for part in str(v).split()
        if len(part) >= 8
    ]
    try:
        text = response.text
    except (UnicodeDecodeError, httpx.ResponseNotRead):
        return ""
    return scrub_body(redact_text(text, url), *secrets)


# --- request-hash replay -------------------------------------------------------------------


def canonical_url(url: str | httpx.URL) -> str:
    """URL with its query sorted and credential params dropped.

    Sorting means parameter order never changes the hash; dropping means a keyed live run
    hashes (and records, and logs) exactly like a keyless one.
    """
    parsed = httpx.URL(str(url))
    pairs = [
        (k, v)
        for k, v in parse_qsl(parsed.query.decode(), keep_blank_values=True)
        if not is_sensitive_name(k)
    ]
    query = urlencode(sorted(pairs))
    return str(parsed.copy_with(query=query.encode() if query else None))


def request_hash(request: httpx.Request) -> str:
    """Stable id of a request: method, canonical URL and body. Headers are excluded."""
    payload = "\n".join([request.method.upper(), canonical_url(request.url)]).encode()
    return hashlib.sha256(payload + b"\n" + request.content).hexdigest()


def fixture_path(directory: Path, request: httpx.Request) -> Path:
    return directory / f"{request_hash(request)}.json"


def save_fixture(directory: Path, request: httpx.Request, response: httpx.Response) -> Path:
    """Record a response for later replay. Used by one-off fixture recording scripts."""
    directory.mkdir(parents=True, exist_ok=True)
    path = fixture_path(directory, request)
    body = {
        "request": {"method": request.method.upper(), "url": canonical_url(request.url)},
        "response": {
            "status": response.status_code,
            "headers": {"content-type": response.headers.get("content-type", "application/json")},
            "text": response.text,
        },
    }
    path.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def replay_transport(directory: Path) -> httpx.MockTransport:
    """A transport that answers from ``<directory>/<request_hash>.json``; a miss raises."""

    def handler(request: httpx.Request) -> httpx.Response:
        path = fixture_path(directory, request)
        if not path.is_file():
            raise ReplayMiss(request_hash(request), request.method, str(request.url))
        recorded = json.loads(path.read_text(encoding="utf-8"))["response"]
        return httpx.Response(
            recorded["status"], headers=recorded.get("headers", {}), text=recorded["text"]
        )

    return httpx.MockTransport(handler)
