"""SmartRecruiters public Postings API adapter (keyless)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class SmartRecruitersAdapter(BaseSourceAdapter):
    """Collects public internship postings from SmartRecruiters career sites."""

    name = "smartrecruiters"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        companies = self.config.get("smartrecruiters_companies", [])
        if not companies:
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        failed = 0

        for cid in dict.fromkeys(str(c).strip() for c in companies if str(c).strip()):
            if len(records) >= self.max_records:
                break
            url = f"https://api.smartrecruiters.com/v1/companies/{cid}/postings"
            try:
                data = self.http.get_json(url, params={"q": "intern", "limit": 50}, min_delay=0.45)
                content = data.get("content", []) if isinstance(data, dict) else []
                for job in content:
                    if len(records) >= self.max_records:
                        break
                    stats.raw_fetched += 1
                    title = job.get("name") or ""
                    comp_obj = job.get("company") or {}
                    company_name = comp_obj.get("name") or cid
                    loc_obj = job.get("location") or {}
                    loc_parts = [loc_obj.get("city"), loc_obj.get("region"), loc_obj.get("country")]
                    location = ", ".join(str(p).strip() for p in loc_parts if p)
                    work_mode = "Remote" if loc_obj.get("remote") else ("Hybrid" if loc_obj.get("hybrid") else "")

                    post_id = job.get("id") or ""
                    app_url = f"https://jobs.smartrecruiters.com/{cid}/{post_id}" if post_id else (job.get("ref") or "")
                    emp_type = ""
                    if isinstance(job.get("typeOfEmployment"), dict):
                        emp_type = job["typeOfEmployment"].get("label") or ""

                    rec = self.build_record(
                        title=title,
                        company=company_name,
                        application_url=app_url,
                        source_platform="SmartRecruiters",
                        location=location or "Not specified",
                        raw_description=f"{title} {emp_type}",
                        employment_type=emp_type,
                        explicit_work_mode=work_mode,
                        posted_date=job.get("releasedDate") or "",
                        stats=stats,
                    )
                    if rec:
                        records.append(rec)
            except Exception as exc:
                failed += 1
                self.logger.warning("[smartrecruiters] company '%s' skipped: %s", cid, exc)

        if failed:
            stats.status = "partial"
            stats.error = f"{failed} company board(s) unavailable"

        return AdapterResult(records=records, stats=stats)
