"""We Work Remotely public RSS feed adapter (keyless)."""

from __future__ import annotations

import feedparser

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class WeWorkRemotelyAdapter(BaseSourceAdapter):
    """Collects internship listings from We Work Remotely's public RSS feeds."""

    name = "weworkremotely"

    _FEEDS = [
        "https://weworkremotely.com/remote-jobs.rss",
        "https://weworkremotely.com/categories/remote-programming-jobs.rss",
    ]

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        if not self.config.get("feeds", {}).get("weworkremotely", True):
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        seen: set[str] = set()
        failed = 0

        for feed_url in self._FEEDS:
            if len(records) >= self.max_records:
                break
            try:
                xml_text = self.http.get_text(feed_url, min_delay=0.8)
                parsed = feedparser.parse(xml_text)
                for entry in parsed.entries:
                    link = str(entry.get("link") or "").strip()
                    if not link or link in seen:
                        continue
                    seen.add(link)
                    stats.raw_fetched += 1

                    raw_title = str(entry.get("title") or "")
                    # WWR titles are formatted as "Company: Role Title"
                    if ":" in raw_title:
                        company, title = [part.strip() for part in raw_title.split(":", 1)]
                    else:
                        company, title = "Unknown", raw_title.strip()

                    if not any(kw in title.lower() for kw in ("intern", "internship", "co-op", "apprentice", "trainee", "fellow")):
                        stats.rejected_non_intern += 1
                        continue

                    rec = self.build_record(
                        title=title,
                        company=company,
                        application_url=link,
                        source_platform="We Work Remotely",
                        location=str(entry.get("region") or "Remote"),
                        raw_description=str(entry.get("summary") or entry.get("description") or ""),
                        explicit_work_mode="Remote",
                        posted_date=str(entry.get("published") or ""),
                        stats=stats,
                    )
                    if rec:
                        records.append(rec)
            except Exception as exc:
                failed += 1
                self.logger.warning("[weworkremotely] feed %s failed: %s", feed_url, exc)

        if failed and not records:
            stats.status = "partial"
            stats.error = f"{failed}/{len(self._FEEDS)} feeds failed"

        return AdapterResult(records=records, stats=stats)
