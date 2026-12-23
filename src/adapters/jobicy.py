"""Jobicy public remote jobs JSON API adapter (keyless)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class JobicyAdapter(BaseSourceAdapter):
    """Collects internship-relevant remote roles from Jobicy's public API."""

    name = "jobicy"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        if not self.config.get("feeds", {}).get("jobicy", True):
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        # Query global remote jobs with intern tag + general recent feed
        queries = [
            {"count": 50, "tag": "intern"},
            {"count": 50, "tag": "internship"},
            {"count": 50},
        ]
        seen_ids: set[str] = set()

        for params in queries:
            if len(records) >= self.max_records:
                break
            try:
                data = self.http.get_json("https://jobicy.com/api/v2/remote-jobs", params=params, min_delay=0.7)
            except Exception:
                # Fallback to v1 endpoint if v2 changes
                data = self.http.get_json("https://jobicy.com/api/jobs", params=params, min_delay=0.7)
            jobs = data.get("jobs", []) if isinstance(data, dict) else []
            for job in jobs:
                jid = str(job.get("id") or job.get("url") or "")
                if jid in seen_ids:
                    continue
                seen_ids.add(jid)
                stats.raw_fetched += 1

                title = job.get("jobTitle") or ""
                jtype = ", ".join(job.get("jobType") or []) if isinstance(job.get("jobType"), list) else str(job.get("jobType") or "")
                salary = ""
                if job.get("annualSalaryMin") or job.get("annualSalaryMax"):
                    cur = job.get("salaryCurrency") or "USD"
                    salary = f"{cur} {job.get('annualSalaryMin', '')}-{job.get('annualSalaryMax', '')} /year".strip()

                rec = self.build_record(
                    title=title,
                    company=job.get("companyName") or "",
                    application_url=job.get("url") or "",
                    source_platform="Jobicy",
                    location=job.get("jobGeo") or "Remote",
                    raw_description=job.get("jobDescription") or job.get("jobExcerpt") or "",
                    employment_type=f"{jtype} {job.get('jobLevel') or ''}",
                    explicit_work_mode="Remote",
                    explicit_stipend=salary,
                    posted_date=job.get("pubDate") or "",
                    stats=stats,
                )
                if rec:
                    records.append(rec)

        return AdapterResult(records=records, stats=stats)
