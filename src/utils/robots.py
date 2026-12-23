"""Cached robots.txt checker using urllib.robotparser."""

from __future__ import annotations

import logging
import threading
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

logger = logging.getLogger("internship_portal.robots")


class RobotsChecker:
    """Checks whether fetching a URL is allowed by the target site's robots.txt."""

    def __init__(self, user_agent: str, timeout: float = 10.0, enabled: bool = True) -> None:
        self.user_agent = user_agent
        self.timeout = timeout
        self.enabled = enabled
        self._cache: dict[str, RobotFileParser | None] = {}
        self._lock = threading.Lock()

    def can_fetch(self, url: str) -> bool:
        if not self.enabled:
            return True
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return False
        origin = f"{parsed.scheme}://{parsed.netloc}"

        with self._lock:
            parser = self._cache.get(origin)
            in_cache = origin in self._cache

        if not in_cache:
            parser = self._load_parser(origin)
            with self._lock:
                self._cache[origin] = parser

        if parser is None:
            # No robots.txt (404) or explicitly unreachable -> conservative fallback:
            # if _load_parser returned None for 404, treat allowed.
            return True

        allowed = parser.can_fetch(self.user_agent, url)
        if not allowed:
            logger.info("robots.txt disallows fetching %s", url)
        return allowed

    def _load_parser(self, origin: str) -> RobotFileParser | None:
        robots_url = f"{origin}/robots.txt"
        try:
            resp = httpx.get(
                robots_url,
                headers={"User-Agent": self.user_agent},
                timeout=self.timeout,
                follow_redirects=True,
            )
            if resp.status_code == 404:
                return None
            if resp.status_code in (401, 403):
                # Explicitly blocked -> deny all
                rp = RobotFileParser()
                rp.parse(["User-agent: *", "Disallow: /"])
                logger.warning("robots.txt returned %s at %s; treating as disallowed.", resp.status_code, robots_url)
                return rp
            if resp.status_code >= 400:
                rp = RobotFileParser()
                rp.parse(["User-agent: *", "Disallow: /"])
                return rp
            rp = RobotFileParser()
            rp.parse(resp.text.splitlines())
            return rp
        except Exception as exc:
            logger.warning("Failed to fetch %s (%s); skipping crawl safely.", robots_url, exc)
            rp = RobotFileParser()
            rp.parse(["User-agent: *", "Disallow: /"])
            return rp
