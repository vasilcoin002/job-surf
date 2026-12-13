"""HTTP client factory and retry helper."""

import time
from typing import Any

import httpx

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def create_client(*, verify_ssl: bool = True, timeout: float = 25.0) -> httpx.Client:
    """Create a configured httpx.Client."""
    return httpx.Client(
        verify=verify_ssl,
        timeout=timeout,
        follow_redirects=True,
        headers={
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9,cs;q=0.8",
        },
    )


def request_with_retry(
    client: httpx.Client,
    method: str,
    url: str,
    *,
    retries: int = 2,
    backoff: float = 1.0,
    **kwargs: Any,
) -> httpx.Response:
    """Execute an HTTP request with simple retry on transient transport/5xx errors."""
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = client.request(method, url, **kwargs)
            if response.status_code >= 500 and attempt < retries:
                time.sleep(backoff * (attempt + 1))
                continue
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError:
            raise
        except httpx.HTTPError as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(backoff * (attempt + 1))
                continue
            raise
    assert last_exc is not None
    raise last_exc
