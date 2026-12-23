"""Opt-in LinkedIn and Naukri internship collection via python-jobspy."""

from __future__ import annotations

from typing import Any

from jobspy import scrape_jobs

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats

_ROBOTS_CHECK_URLS = {
    "linkedin": "https://www.linkedin.com/jobs/search/?keywords=intern",
    "naukri": "https://www.naukri.com/internship-jobs",
}


def _text(value: Any) -> str:
    if value is None:
        return ""
    result = str(value).strip()
    return "" if result.lower() in {"nan", "nat", "<na>", "none"} else result


class JobSpyAdapter(BaseSourceAdapter):
    """Collects recent internships from LinkedIn and Naukri when explicitly enabled."""

    name = "jobspy"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        settings = self.config.get("jobspy", {})
        if not settings.get("enabled", False):
            stats.status = "skipped"
            stats.error = "Disabled by config (jobspy.enabled=false)"
            return AdapterResult(stats=stats)

        sites = settings.get("sites", ["linkedin", "naukri"])
        if isinstance(sites, str):
            sites = [sites]
        sites = [str(site).lower() for site in sites]
        invalid_sites = [site for site in sites if site not in _ROBOTS_CHECK_URLS]
        if invalid_sites:
            raise ValueError(f"Unsupported JobSpy site(s): {', '.join(invalid_sites)}")

        results_wanted = min(
            int(settings.get("results_wanted", 25)),
            self.max_records,
        )
        records: list[InternshipRecord] = []
        errors: list[str] = []
        attempted = 0

        for site in sites:
            check_url = _ROBOTS_CHECK_URLS[site]
            if not self.robots.can_fetch(check_url):
                errors.append(f"{site}: robots.txt disallows search URL")
                continue

            attempted += 1
            try:
                jobs = scrape_jobs(
                    site_name=site,
                    search_term=str(settings.get("search_term", "intern")),
                    location=str(settings.get("location", "India")),
                    hours_old=int(settings.get("hours_old", 24)),
                    job_type=str(settings.get("job_type", "internship")),
                    results_wanted=results_wanted,
                    user_agent=self.http.user_agent,
                    verbose=0,
                )
            except Exception as exc:
                message = f"{site}: {type(exc).__name__}: {exc}"
                errors.append(message)
                self.logger.warning("[jobspy] %s", message)
                continue

            if jobs is None or jobs.empty:
                continue

            for item in jobs.to_dict(orient="records"):
                if len(records) >= self.max_records:
                    break
                stats.raw_fetched += 1
                title = _text(item.get("title"))
                company = _text(item.get("company"))
                application_url = _text(item.get("job_url")) or _text(item.get("job_url_direct"))
                description = _text(item.get("description"))
                is_remote = _text(item.get("is_remote")).lower() in {"true", "1", "yes"}
                stipend = ""
                minimum = _text(item.get("min_amount"))
                maximum = _text(item.get("max_amount"))
                currency = _text(item.get("currency"))
                interval = _text(item.get("interval"))
                if minimum or maximum:
                    amount_range = f"{minimum}-{maximum}" if minimum and maximum else minimum or maximum
                    stipend = " ".join(part for part in (currency, amount_range, interval) if part)

                record = self.build_record(
                    title=title,
                    company=company,
                    application_url=application_url,
                    source_platform=f"JobSpy ({site.title()})",
                    location=_text(item.get("location")) or "Not specified",
                    raw_description=description,
                    employment_type=_text(item.get("job_type")) or "internship",
                    explicit_work_mode="Remote" if is_remote else "",
                    explicit_stipend=stipend,
                    posted_date=item.get("date_posted") or "",
                    stats=stats,
                )
                if record:
                    records.append(record)

        if errors:
            stats.error = "; ".join(errors)
            stats.status = "partial" if records else ("error" if attempted else "skipped")

        return AdapterResult(records=records, stats=stats)
