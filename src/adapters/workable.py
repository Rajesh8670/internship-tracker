"""Workable public widget JSON feed adapter (keyless)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class WorkableAdapter(BaseSourceAdapter):
    """Collects public internship postings from Workable career widgets."""

    name = "workable"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        accounts = self.config.get("workable_accounts", [])
        if not accounts:
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        failed = 0

        for acct in dict.fromkeys(str(a).strip() for a in accounts if str(a).strip()):
            if len(records) >= self.max_records:
                break
            url = f"https://apply.workable.com/api/v1/widget/accounts/{acct}"
            try:
                data = self.http.get_json(url, min_delay=0.5)
                jobs = data.get("jobs", []) if isinstance(data, dict) else []
                company_name = data.get("name") or acct.replace("-", " ").title()
                for job in jobs:
                    if len(records) >= self.max_records:
                        break
                    stats.raw_fetched += 1
                    title = job.get("title") or ""
                    if not any(kw in title.lower() for kw in ("intern", "co-op", "apprentice", "trainee", "student", "fellow")):
                        stats.rejected_non_intern += 1
                        continue
                    loc_parts = [job.get("city"), job.get("state"), job.get("country")]
                    location = ", ".join(str(p).strip() for p in loc_parts if p)
                    work_mode = "Remote" if job.get("telecommuting") else ""
                    rec = self.build_record(
                        title=title,
                        company=company_name,
                        application_url=job.get("url") or job.get("application_url") or "",
                        source_platform="Workable",
                        location=location or "Not specified",
                        raw_description=job.get("description") or title,
                        employment_type=str(job.get("employment_type") or ""),
                        explicit_work_mode=work_mode,
                        posted_date=job.get("published_on") or "",
                        stats=stats,
                    )
                    if rec:
                        records.append(rec)
            except Exception as exc:
                failed += 1
                self.logger.warning("[workable] account '%s' skipped: %s", acct, exc)

        if failed:
            stats.status = "partial"
            stats.error = f"{failed} account(s) unavailable"

        return AdapterResult(records=records, stats=stats)
