"""Arbeitnow free public job board JSON API adapter (keyless)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class ArbeitnowAdapter(BaseSourceAdapter):
    """Aggregates public ATS-sourced jobs from Arbeitnow (keyless JSON)."""

    name = "arbeitnow"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        if not self.config.get("feeds", {}).get("arbeitnow", True):
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        max_pages = 3
        for page in range(1, max_pages + 1):
            if len(records) >= self.max_records:
                break
            data = self.http.get_json(
                "https://www.arbeitnow.com/api/job-board-api",
                params={"page": page},
                min_delay=0.6,
            )
            jobs = data.get("data", []) if isinstance(data, dict) else []
            if not jobs:
                break
            for job in jobs:
                if len(records) >= self.max_records:
                    break
                stats.raw_fetched += 1
                title = job.get("title") or ""
                job_types = " ".join(str(x) for x in (job.get("job_types") or []))
                tags = [str(x) for x in (job.get("tags") or [])]
                if not any(kw in f"{title} {job_types}".lower() for kw in ("intern", "co-op", "apprentice", "trainee", "student", "werkstudent", "praktikum", "fellow")):
                    stats.rejected_non_intern += 1
                    continue
                rec = self.build_record(
                    title=title,
                    company=job.get("company_name") or "",
                    application_url=job.get("url") or "",
                    source_platform="Arbeitnow",
                    location=job.get("location") or ("Remote" if job.get("remote") else "Not specified"),
                    raw_description=job.get("description") or "",
                    employment_type=job_types,
                    explicit_work_mode="Remote" if job.get("remote") else "",
                    posted_date=job.get("created_at") or "",
                    extra_skills=tags[:8],
                    stats=stats,
                )
                if rec:
                    records.append(rec)
            if not data.get("links", {}).get("next"):
                break

        return AdapterResult(records=records, stats=stats)
