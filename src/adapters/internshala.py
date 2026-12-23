"""Opt-in scraper for public Internshala internship category pages."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Tag

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats

_CATEGORY_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_BLOCKED_HINTS = (
    "captcha",
    "verify you are human",
    "access denied",
    "unusual traffic",
    "enable javascript and cookies",
)


class InternshalaAdapter(BaseSourceAdapter):
    """Collects listings from configured public categories without bypassing site controls."""

    name = "internshala"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        settings = self.config.get("internshala", {})
        if not settings.get("enabled", False):
            stats.status = "skipped"
            stats.error = "Disabled by config (internshala.enabled=false)"
            return AdapterResult(stats=stats)

        slugs = settings.get("category_slugs", [])
        if isinstance(slugs, str):
            slugs = [slugs]
        timeout = float(settings.get("request_timeout", 20))
        records: list[InternshipRecord] = []
        errors: list[str] = []

        for raw_slug in slugs:
            slug = str(raw_slug).strip().strip("/")
            if not _CATEGORY_SLUG_RE.fullmatch(slug):
                errors.append(f"Invalid Internshala category slug: {slug!r}")
                continue

            url = f"https://internshala.com/internships/{slug}/"
            if not self.robots.can_fetch(url):
                errors.append(f"{slug}: robots.txt disallows category URL")
                continue

            try:
                response = requests.get(
                    url,
                    headers={
                        "User-Agent": self.http.user_agent,
                        "Accept": "text/html,application/xhtml+xml",
                    },
                    timeout=timeout,
                )
                response.raise_for_status()
            except requests.RequestException as exc:
                message = f"{slug}: {type(exc).__name__}: {exc}"
                errors.append(message)
                self.logger.warning("[internshala] %s", message)
                continue

            html = response.text
            if any(hint in html[:12000].lower() for hint in _BLOCKED_HINTS):
                errors.append(f"{slug}: page appears blocked or CAPTCHA-gated")
                self.logger.warning("[internshala] %s", errors[-1])
                continue

            soup = BeautifulSoup(html, "lxml")
            cards = soup.select("div.individual_internship")
            if not cards:
                errors.append(f"{slug}: no listing cards found (page structure may have changed)")
                continue

            for card in cards:
                if len(records) >= self.max_records:
                    break
                stats.raw_fetched += 1
                title_node = card.select_one(
                    ".profile .heading_4_5, .profile a, .job-internship-name, "
                    "h3 a, h4 a, .heading_4_5"
                )
                company_node = card.select_one(
                    ".company_name, .company, [class*='company_name']"
                )
                detail_link = card.select_one(
                    "a.view_detail_button[href], a[href*='/internship/detail/']"
                )
                if not detail_link:
                    for anchor in card.select("a[href]"):
                        href = str(anchor.get("href", ""))
                        if "/internship/detail/" in href:
                            detail_link = anchor
                            break

                title = self._node_text(title_node)
                company = self._node_text(company_node)
                if not title and detail_link:
                    title = self._node_text(detail_link)
                if not title or not detail_link:
                    continue

                location_node = card.select_one(
                    ".locations, .location_link, [class*='location']"
                )
                stipend_node = card.select_one(".stipend, .stipend_container")
                duration_node = card.select_one(".duration")
                record = self.build_record(
                    title=title,
                    company=company,
                    application_url=urljoin(url, str(detail_link.get("href", ""))),
                    source_platform="Internshala",
                    location=self._node_text(location_node) or "Not specified",
                    raw_description=card.get_text(" ", strip=True),
                    explicit_stipend=self._node_text(stipend_node),
                    explicit_duration=self._node_text(duration_node),
                    employment_type="internship",
                    stats=stats,
                )
                if record:
                    records.append(record)

        if errors:
            stats.error = "; ".join(errors)
            stats.status = "partial" if records else ("error" if slugs else "skipped")

        return AdapterResult(records=records, stats=stats)

    @staticmethod
    def _node_text(node: Tag | None) -> str:
        return " ".join(node.get_text(" ", strip=True).split()) if node else ""
