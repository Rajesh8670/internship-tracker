"""The Muse public v2 jobs API adapter (keyless or optional free API key)."""

from __future__ import annotations

import os

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class TheMuseAdapter(BaseSourceAdapter):
    """Collects internship-level postings from The Muse public API."""

    name = "themuse"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        if not self.config.get("feeds", {}).get("themuse", True):
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        api_key = os.getenv("THEMUSE_API_KEY", "").strip()
        if not api_key:
            stats.status = "skipped"
            stats.error = "THEMUSE_API_KEY not set (public endpoint returns 403 without free key)"
            return AdapterResult(stats=stats)
        records: list[InternshipRecord] = []

        for page in range(0, 3):
            if len(records) >= self.max_records:
                break
            params: dict[str, object] = {
                "level": "Internship",
                "page": page,
            }
            if api_key:
                params["api_key"] = api_key
            data = self.http.get_json("https://www.themuse.com/api/public/v2/jobs", params=params, min_delay=0.7)
            results = data.get("results", []) if isinstance(data, dict) else []
            if not results:
                break
            for job in results:
                if len(records) >= self.max_records:
                    break
                stats.raw_fetched += 1
                comp = job.get("company") or {}
                locs = [l.get("name") for l in (job.get("locations") or []) if isinstance(l, dict) and l.get("name")]
                location = ", ".join(locs[:3]) if locs else "Not specified"
                cats = [c.get("name") for c in (job.get("categories") or []) if isinstance(c, dict) and c.get("name")]
                refs = job.get("refs") or {}

                rec = self.build_record(
                    title=job.get("name") or "",
                    company=comp.get("name") or "",
                    application_url=refs.get("landing_page") or "",
                    source_platform="The Muse",
                    location=location,
                    raw_description=job.get("contents") or "",
                    employment_type="Internship",
                    posted_date=job.get("publication_date") or "",
                    extra_skills=cats[:4],
                    stats=stats,
                )
                if rec:
                    records.append(rec)

        return AdapterResult(records=records, stats=stats)
