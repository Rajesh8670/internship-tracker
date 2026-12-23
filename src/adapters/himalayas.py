"""Himalayas public remote jobs JSON API adapter (keyless)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class HimalayasAdapter(BaseSourceAdapter):
    """Collects internship postings from Himalayas public API."""

    name = "himalayas"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        if not self.config.get("feeds", {}).get("himalayas", True):
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        # Fetch up to 2 pages of search results + recent feed
        offsets = [0, 20]
        seen_urls: set[str] = set()

        for offset in offsets:
            if len(records) >= self.max_records:
                break
            data = self.http.get_json(
                "https://himalayas.app/jobs/api",
                params={"limit": 20, "offset": offset},
                min_delay=0.7,
            )
            jobs = data.get("jobs", []) if isinstance(data, dict) else []
            if not jobs:
                break
            for job in jobs:
                app_url = job.get("applicationLink") or job.get("guid") or ""
                if app_url in seen_urls:
                    continue
                seen_urls.add(app_url)
                stats.raw_fetched += 1

                title = job.get("title") or ""
                emp_type = str(job.get("employmentType") or "")
                seniority = " ".join(str(x) for x in (job.get("seniority") or [])) if isinstance(job.get("seniority"), list) else str(job.get("seniority") or "")

                locs = job.get("locationRestrictions") or []
                location = ", ".join(str(x) for x in locs[:4]) if locs else "Remote (Worldwide)"

                salary = ""
                if job.get("minSalary") or job.get("maxSalary"):
                    cur = job.get("currency") or "USD"
                    salary = f"{cur} {job.get('minSalary', '')}-{job.get('maxSalary', '')}".strip()

                rec = self.build_record(
                    title=title,
                    company=job.get("companyName") or "",
                    application_url=app_url,
                    source_platform="Himalayas",
                    location=location,
                    raw_description=job.get("description") or job.get("excerpt") or "",
                    employment_type=f"{emp_type} {seniority}",
                    explicit_work_mode="Remote",
                    explicit_stipend=salary,
                    posted_date=job.get("pubDate") or "",
                    extra_skills=[str(x) for x in (job.get("categories") or [])[:5]],
                    stats=stats,
                )
                if rec:
                    records.append(rec)

        return AdapterResult(records=records, stats=stats)
