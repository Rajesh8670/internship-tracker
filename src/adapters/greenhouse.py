"""Greenhouse public Job Board JSON API adapter (keyless)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class GreenhouseAdapter(BaseSourceAdapter):
    """Collects public internship postings from Greenhouse boards."""

    name = "greenhouse"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        boards = self.config.get("greenhouse_boards", [])
        if not boards:
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        failed_boards = 0

        for token in dict.fromkeys(str(b).strip() for b in boards if str(b).strip()):
            if len(records) >= self.max_records:
                break
            url = f"https://api.greenhouse.io/v1/boards/{token}/jobs"
            try:
                data = self.http.get_json(url, params={"content": "true"}, min_delay=0.35)
                jobs = data.get("jobs", []) if isinstance(data, dict) else []
                company_name = token.replace("-", " ").title()
                for job in jobs:
                    if len(records) >= self.max_records:
                        break
                    stats.raw_fetched += 1
                    title = job.get("title") or ""
                    # Fast title pre-check before heavier HTML parsing
                    if not any(kw in title.lower() for kw in ("intern", "co-op", "coop", "apprentice", "trainee", "student", "fellow", "summer", "winter", "campus", "university", "werkstudent", "praktikum")):
                        stats.rejected_non_intern += 1
                        continue
                    loc = ""
                    if isinstance(job.get("location"), dict):
                        loc = job["location"].get("name") or ""
                    rec = self.build_record(
                        title=title,
                        company=job.get("company_name") or company_name,
                        application_url=job.get("absolute_url") or "",
                        source_platform="Greenhouse",
                        location=loc or "Not specified",
                        raw_description=job.get("content") or "",
                        posted_date=job.get("first_published") or job.get("updated_at") or "",
                        stats=stats,
                    )
                    if rec:
                        records.append(rec)
            except Exception as exc:
                failed_boards += 1
                self.logger.warning("[greenhouse] board '%s' skipped: %s", token, exc)

        if failed_boards and not records:
            stats.status = "error" if failed_boards == len(boards) else "partial"
            stats.error = f"{failed_boards}/{len(boards)} boards failed"
        elif failed_boards:
            stats.status = "partial"
            stats.error = f"{failed_boards} board(s) unavailable"

        return AdapterResult(records=records, stats=stats)
