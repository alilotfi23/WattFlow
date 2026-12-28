"""Read public JSON endpoints with bounded retries and per-host pacing."""

import logging
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlsplit

import requests

log = logging.getLogger(__name__)
RETRYABLE = {408, 429, 500, 502, 503, 504}


def retry_delay(header: str | None, attempt: int) -> float:
    # Retry-After can be a duration or an HTTP date. Keep the longer backoff.
    delay = 2**attempt
    if not header:
        return delay
    if header.isdigit():
        return max(delay, int(header))
    try:
        until = parsedate_to_datetime(header)
        return max(delay, (until - datetime.now(UTC)).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return delay


class Client:
    def __init__(self, session: requests.Session) -> None:
        self.session = session
        self.last_request: dict[str, float] = {}

    def get(self, url: str, **params: str) -> Any:
        host = urlsplit(url).netloc
        for attempt in range(4):
            # A slow or rate-limited provider must not consume the other host's budget.
            if host in self.last_request:
                time.sleep(max(0, self.last_request[host] + 1 - time.monotonic()))
            self.last_request[host] = time.monotonic()
            try:
                response = self.session.get(url, params=params, timeout=(10, 60))
                response.raise_for_status()
                return response.json()
            except (
                requests.Timeout,
                requests.ConnectionError,
                requests.HTTPError,
                requests.exceptions.ChunkedEncodingError,
            ) as exc:
                header = None
                if isinstance(exc, requests.HTTPError):
                    if exc.response.status_code not in RETRYABLE:
                        raise
                    header = exc.response.headers.get("Retry-After")
                delay = retry_delay(header, attempt)
                if attempt == 3 or delay > 120:
                    raise
                log.warning(
                    "retry host=%s attempt=%s delay_s=%s error=%s",
                    host,
                    attempt + 1,
                    delay,
                    type(exc).__name__,
                )
                time.sleep(delay)
        raise RuntimeError("Request attempts exhausted")
