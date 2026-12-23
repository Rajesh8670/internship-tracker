"""Public company career page crawler using Crawl4AI (primary) + Playwright fallback."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats

_INTERN_LINK_RE = re.compile(
    r"\b(intern(ship)?|co-?op|apprentice(ship)?|student\s+(developer|engineer|researcher)|trainee|fellowship)\b",
    re.IGNORECASE,
)
_ANTI_BOT_HINTS = (
    "captcha",
    "verify you are human",
    "attention required! | cloudflare",
    "just a moment...",
    "sign in to continue",
    "please log in to view",
)


class CareerPagesAdapter(BaseSourceAdapter):
    """Discovers public internships on company career websites using Crawl4AI/Playwright."""

    name = "career_pages"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        pages = self.config.get("career_pages", [])
        if not pages:
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        settings = self.config.get("settings", {})
        use_crawl4ai = bool(settings.get("enable_crawl4ai", True))
        use_playwright_fallback = bool(settings.get("enable_playwright_fallback", True))

        records: list[InternshipRecord] = []
        failed = 0

        for entry in pages:
            if len(records) >= self.max_records:
                break
            name = str(entry.get("name") or entry.get("company") or "Career Page")
            url = str(entry.get("url") or "").strip()
            company = str(entry.get("company") or name).strip()
            if not url:
                continue

            if not self.robots.can_fetch(url):
                self.logger.info("[career_pages] skipped '%s' (disallowed by robots.txt)", url)
                stats.error = (stats.error + f"; robots disallowed: {url}").strip("; ")
                continue

            try:
                html = self._fetch_page_html(url, use_crawl4ai=use_crawl4ai, use_playwright=use_playwright_fallback)
                if not html:
                    failed += 1
                    continue
                if self._looks_blocked_or_gated(html):
                    self.logger.warning("[career_pages] '%s' appears login/CAPTCHA-gated; skipping respectfully.", url)
                    failed += 1
                    continue

                extracted = self._extract_from_jsonld(html, company, url, stats)
                if not extracted:
                    extracted = self._extract_from_links(html, company, url, stats)
                records.extend(extracted[: max(0, self.max_records - len(records))])
            except Exception as exc:
                failed += 1
                self.logger.warning("[career_pages] '%s' failed: %s", name, exc)

        if failed and not records:
            stats.status = "partial"
            stats.error = f"{failed}/{len(pages)} career page(s) unavailable or skipped"
        elif failed:
            stats.status = "partial"
            stats.error = f"{failed} career page(s) unavailable"

        return AdapterResult(records=records, stats=stats)

    def _looks_blocked_or_gated(self, html: str) -> bool:
        sample = html[:4000].lower()
        # Only flag if the page is small/interstitial-like with a gate phrase
        if len(html) < 25000:
            for hint in _ANTI_BOT_HINTS:
                if hint in sample:
                    return True
        return False

    def _fetch_page_html(self, url: str, *, use_crawl4ai: bool, use_playwright: bool) -> str:
        # 1. Fast static fetch check if Crawl4AI disabled
        if use_crawl4ai:
            try:
                return asyncio.run(self._crawl_with_crawl4ai(url))
            except Exception as exc:
                self.logger.debug("[career_pages] Crawl4AI failed for %s (%s)", url, exc)

        # 2. Playwright fallback for JS-rendered public pages
        if use_playwright:
            try:
                return self._fetch_with_playwright(url)
            except Exception as exc:
                self.logger.debug("[career_pages] Playwright fallback failed for %s (%s)", url, exc)

        # 3. Lightweight HTTP fallback (static HTML / JSON-LD)
        return self.http.get_text(url, min_delay=1.2)

    async def _crawl_with_crawl4ai(self, url: str) -> str:
        from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig

        browser_cfg = BrowserConfig(headless=True, verbose=False)
        run_cfg = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            page_timeout=25000,
            verbose=False,
        )
        async with AsyncWebCrawler(config=browser_cfg) as crawler:
            result = await crawler.arun(url=url, config=run_cfg)
            if result and result.success and result.html:
                return result.html
            raise RuntimeError(getattr(result, "error_message", "Crawl4AI returned empty HTML"))

    def _fetch_with_playwright(self, url: str) -> str:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(user_agent=self.http.user_agent)
                page.goto(url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(1500)
                return page.content()
            finally:
                browser.close()

    def _extract_from_jsonld(
        self,
        html: str,
        default_company: str,
        base_url: str,
        stats: SourceRunStats,
    ) -> list[InternshipRecord]:
        soup = BeautifulSoup(html, "lxml")
        found: list[InternshipRecord] = []
        for script in soup.find_all("script", type="application/ld+json"):
            raw = script.string or script.get_text() or ""
            if not raw.strip():
                continue
            try:
                payload = json.loads(raw)
            except Exception:
                continue
            items = self._flatten_jobpostings(payload)
            for item in items:
                stats.raw_fetched += 1
                title = str(item.get("title") or "")
                org = item.get("hiringOrganization") or {}
                company = str(org.get("name") if isinstance(org, dict) else default_company) or default_company
                app_url = str(item.get("url") or base_url)
                loc = self._parse_jsonld_location(item.get("jobLocation"))
                salary = self._parse_jsonld_salary(item.get("baseSalary"))
                work_mode = "Remote" if str(item.get("jobLocationType") or "").upper() == "TELECOMMUTE" else ""
                rec = self.build_record(
                    title=title,
                    company=company,
                    application_url=urljoin(base_url, app_url),
                    source_platform=f"Career Page ({default_company})",
                    location=loc,
                    raw_description=str(item.get("description") or ""),
                    employment_type=str(item.get("employmentType") or ""),
                    explicit_work_mode=work_mode,
                    explicit_stipend=salary,
                    explicit_deadline=str(item.get("validThrough") or ""),
                    posted_date=item.get("datePosted") or "",
                    stats=stats,
                )
                if rec:
                    found.append(rec)
        return found

    def _flatten_jobpostings(self, payload: Any) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        if isinstance(payload, list):
            for el in payload:
                out.extend(self._flatten_jobpostings(el))
        elif isinstance(payload, dict):
            typ = payload.get("@type")
            if typ == "JobPosting" or (isinstance(typ, list) and "JobPosting" in typ):
                out.append(payload)
            if "@graph" in payload:
                out.extend(self._flatten_jobpostings(payload["@graph"]))
        return out

    def _parse_jsonld_location(self, loc: Any) -> str:
        if isinstance(loc, list) and loc:
            loc = loc[0]
        if isinstance(loc, dict):
            addr = loc.get("address")
            if isinstance(addr, dict):
                parts = [addr.get("addressLocality"), addr.get("addressRegion"), addr.get("addressCountry")]
                joined = ", ".join(str(p) for p in parts if p)
                if joined:
                    return joined
        return "Not specified"

    def _parse_jsonld_salary(self, sal: Any) -> str:
        if not isinstance(sal, dict):
            return ""
        cur = sal.get("currency") or ""
        val = sal.get("value")
        if isinstance(val, dict):
            lo, hi = val.get("minValue", ""), val.get("maxValue", "")
            unit = val.get("unitText") or ""
            if lo or hi:
                return f"{cur} {lo}-{hi} {unit}".strip()
        elif val:
            return f"{cur} {val}".strip()
        return ""

    def _extract_from_links(
        self,
        html: str,
        company: str,
        base_url: str,
        stats: SourceRunStats,
    ) -> list[InternshipRecord]:
        soup = BeautifulSoup(html, "lxml")
        seen_urls: set[str] = set()
        found: list[InternshipRecord] = []
        base_host = urlparse(base_url).netloc.lower()

        for a in soup.find_all("a", href=True):
            label = " ".join(a.get_text(" ", strip=True).split())
            if not label or len(label) < 6 or len(label) > 130:
                continue
            if not _INTERN_LINK_RE.search(label):
                continue
            href = urljoin(base_url, str(a["href"]).strip())
            if not href.startswith(("http://", "https://")) or href in seen_urls:
                continue
            # Ignore anchor-only or unrelated social links
            host = urlparse(href).netloc.lower()
            if any(skip in host for skip in ("facebook.com", "twitter.com", "x.com", "instagram.com", "youtube.com")):
                continue
            seen_urls.add(href)
            stats.raw_fetched += 1

            # Grab light context from parent row/card
            parent_text = a.parent.get_text(" ", strip=True)[:400] if a.parent else label
            rec = self.build_record(
                title=label,
                company=company,
                application_url=href,
                source_platform=f"Career Page ({company})",
                location="Not specified",
                raw_description=parent_text,
                stats=stats,
            )
            if rec:
                found.append(rec)
            # Guard against navigation menus returning hundreds of dupes
            if len(found) >= 25:
                break
        return found
