"""Per-domain polite rate limiter."""

from __future__ import annotations

import random
import threading
import time
from urllib.parse import urlparse


class DomainRateLimiter:
    """Ensures polite delays between consecutive requests to the same host."""

    def __init__(self, default_delay: float = 0.8, jitter: float = 0.25) -> None:
        self.default_delay = max(0.0, float(default_delay))
        self.jitter = max(0.0, float(jitter))
        self._last_request: dict[str, float] = {}
        self._lock = threading.Lock()

    def wait(self, url: str, min_delay: float | None = None) -> None:
        delay = self.default_delay if min_delay is None else max(0.0, float(min_delay))
        if delay <= 0:
            return
        host = urlparse(url).netloc.lower()
        if not host:
            return
        with self._lock:
            now = time.monotonic()
            last = self._last_request.get(host, 0.0)
            target_gap = delay + random.uniform(0.0, self.jitter)
            wait_for = target_gap - (now - last)
            if wait_for > 0:
                time.sleep(wait_for)
            self._last_request[host] = time.monotonic()
