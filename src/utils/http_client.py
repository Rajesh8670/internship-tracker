"""Shared polite HTTP client with retries, timeouts, and per-domain rate limiting."""

from __future__ import annotations

import logging
import time
from typing import Any, Optional

import httpx

from src.utils.rate_limiter import DomainRateLimiter

logger = logging.getLogger("internship_portal.http")

_RETRY_STATUSES = {429, 500, 502, 503, 504}


class PoliteHttpClient:
    """Thin httpx wrapper applying polite headers, timeouts, throttling, and retries."""

    def __init__(
        self,
        user_agent: str,
        timeout: float = 20.0,
        default_delay: float = 0.8,
        max_retries: int = 2,
    ) -> None:
        self.user_agent = user_agent
        self.timeout = timeout
        self.max_retries = max_retries
        self.limiter = DomainRateLimiter(default_delay=default_delay)
        self._client = httpx.Client(
            headers={
                "User-Agent": user_agent,
                "Accept": "application/json, text/html, application/xml;q=0.9, */*;q=0.8",
            },
            timeout=timeout,
            follow_redirects=True,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "PoliteHttpClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        min_delay: float | None = None,
        timeout: float | None = None,
    ) -> httpx.Response:
        last_exc: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            self.limiter.wait(url, min_delay=min_delay)
            try:
                resp = self._client.request(
                    method,
                    url,
                    params=params,
                    json=json_body,
                    headers=headers,
                    timeout=timeout or self.timeout,
                )
                if resp.status_code in _RETRY_STATUSES and attempt < self.max_retries:
                    backoff = 1.5 * (2**attempt)
                    retry_after = resp.headers.get("Retry-After")
                    if retry_after and retry_after.isdigit():
                        backoff = min(float(retry_after), 15.0)
                    logger.debug("HTTP %s for %s; retrying in %.1fs", resp.status_code, url, backoff)
                    time.sleep(backoff)
                    continue
                resp.raise_for_status()
                return resp
            except httpx.HTTPStatusError as exc:
                last_exc = exc
                if exc.response.status_code not in _RETRY_STATUSES or attempt >= self.max_retries:
                    raise
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_exc = exc
                if attempt >= self.max_retries:
                    raise
                backoff = 1.5 * (2**attempt)
                logger.debug("Network error for %s (%s); retrying in %.1fs", url, exc, backoff)
                time.sleep(backoff)
        if last_exc:
            raise last_exc
        raise RuntimeError(f"Request failed unexpectedly: {url}")

    def get_json(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        min_delay: float | None = None,
    ) -> Any:
        return self.request("GET", url, params=params, headers=headers, min_delay=min_delay).json()

    def get_text(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        min_delay: float | None = None,
    ) -> str:
        return self.request("GET", url, params=params, headers=headers, min_delay=min_delay).text

    def post_json(
        self,
        url: str,
        *,
        json_body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        min_delay: float | None = None,
    ) -> Any:
        return self.request("POST", url, json_body=json_body, headers=headers, min_delay=min_delay).json()
