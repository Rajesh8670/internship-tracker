"""Ashby public Job Board JSON API adapter (keyless)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class AshbyAdapter(BaseSourceAdapter):
    """Collects public internship postings from Ashby job boards."""

    name = "ashby"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        boards = self.config.get("ashby_boards", [])
        if not boards:
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        failed_boards = 0

        for board in dict.fromkeys(str(b).strip() for b in boards if str(b).strip()):
            if len(records) >= self.max_records:
                break
            url = f"https://api.ashbyhq.com/posting-api/job-board/{board}"
            try:
                data = self.http.get_json(url, params={"includeCompensation": "true"}, min_delay=0.35)
                jobs = data.get("jobs", []) if isinstance(data, dict) else []
                company_name = board.replace("-", " ").title()
                for job in jobs:
                    if len(records) >= self.max_records:
                        break
                    stats.raw_fetched += 1
                    title = job.get("title") or ""
                    emp_type = str(job.get("employmentType") or "")
                    if not any(kw in f"{title} {emp_type}".lower() for kw in ("intern", "co-op", "coop", "apprentice", "trainee", "student", "fellow", "summer", "winter", "campus", "university")):
                        stats.rejected_non_intern += 1
                        continue

                    location = job.get("location") or ""
                    if not location and isinstance(job.get("secondaryLocations"), list):
                        locs = [x.get("location") for x in job["secondaryLocations"] if isinstance(x, dict) and x.get("location")]
                        location = ", ".join(locs[:3])

                    work_mode = "Remote" if job.get("isRemote") else ""
                    if not work_mode and job.get("workplaceType"):
                        wt = str(job["workplaceType"]).lower()
                        if "hybrid" in wt:
                            work_mode = "Hybrid"
                        elif "remote" in wt:
                            work_mode = "Remote"
                        elif "onsite" in wt or "on-site" in wt:
                            work_mode = "On-site"

                    comp_summary = ""
                    comp = job.get("compensation")
                    if isinstance(comp, dict):
                        comp_summary = str(comp.get("compensationTierSummary") or comp.get("scrapeableCompensationSalarySummary") or "")

                    rec = self.build_record(
                        title=title,
                        company=company_name,
                        application_url=job.get("jobUrl") or job.get("applyUrl") or "",
                        source_platform="Ashby",
                        location=location or "Not specified",
                        raw_description=job.get("descriptionPlain") or job.get("descriptionHtml") or "",
                        employment_type=emp_type,
                        explicit_work_mode=work_mode,
                        explicit_stipend=comp_summary,
                        posted_date=job.get("publishedAt") or "",
                        stats=stats,
                    )
                    if rec:
                        records.append(rec)
            except Exception as exc:
                failed_boards += 1
                self.logger.warning("[ashby] board '%s' skipped: %s", board, exc)

        if failed_boards:
            stats.status = "partial"
            stats.error = f"{failed_boards} board(s) unavailable"

        return AdapterResult(records=records, stats=stats)
