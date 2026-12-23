"""Optional Jooble official API adapter (requires free JOOBLE_API_KEY)."""

from __future__ import annotations

import os

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class JoobleAdapter(BaseSourceAdapter):
    """Queries Jooble's official REST API only when user provides a free API key."""

    name = "jooble"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        if not self.config.get("feeds", {}).get("jooble", True):
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        api_key = os.getenv("JOOBLE_API_KEY", "").strip()
        host = os.getenv("JOOBLE_HOST", "in.jooble.org").strip() or "in.jooble.org"
        if not api_key:
            stats.status = "skipped"
            stats.error = "No JOOBLE_API_KEY in .env (optional)"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        url = f"https://{host}/api/{api_key}"
        for kw in ("software intern", "SDE intern", "AI ML intern"):
            if len(records) >= self.max_records:
                break
            data = self.http.post_json(
                url,
                json_body={"keywords": kw, "location": "India", "page": "1"},
                min_delay=0.8,
            )
            for item in data.get("jobs", []):
                if len(records) >= self.max_records:
                    break
                stats.raw_fetched += 1
                rec = self.build_record(
                    title=item.get("title") or "",
                    company=item.get("company") or "",
                    application_url=item.get("link") or "",
                    source_platform="Jooble",
                    location=item.get("location") or "India",
                    raw_description=item.get("snippet") or "",
                    employment_type=str(item.get("type") or ""),
                    explicit_stipend=str(item.get("salary") or ""),
                    posted_date=item.get("updated") or "",
                    stats=stats,
                )
                if rec:
                    records.append(rec)

        return AdapterResult(records=records, stats=stats)
