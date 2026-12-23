"""Optional Adzuna official API adapter (requires free ADZUNA_APP_ID & ADZUNA_APP_KEY)."""

from __future__ import annotations

import os

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class AdzunaAdapter(BaseSourceAdapter):
    """Queries Adzuna's official REST API only when user provides free-tier keys."""

    name = "adzuna"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        if not self.config.get("feeds", {}).get("adzuna", True):
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        app_id = os.getenv("ADZUNA_APP_ID", "").strip()
        app_key = os.getenv("ADZUNA_APP_KEY", "").strip()
        country = os.getenv("ADZUNA_COUNTRY", "in").strip().lower() or "in"
        if not app_id or not app_key:
            stats.status = "skipped"
            stats.error = "No ADZUNA_APP_ID/ADZUNA_APP_KEY in .env (optional)"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        queries = ["software intern", "web developer intern", "machine learning intern"]
        for what in queries:
            if len(records) >= self.max_records:
                break
            url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
            data = self.http.get_json(
                url,
                params={
                    "app_id": app_id,
                    "app_key": app_key,
                    "what": what,
                    "results_per_page": 25,
                    "content-type": "application/json",
                },
                min_delay=0.8,
            )
            for item in data.get("results", []):
                if len(records) >= self.max_records:
                    break
                stats.raw_fetched += 1
                comp = (item.get("company") or {}).get("display_name") or ""
                loc = (item.get("location") or {}).get("display_name") or ""
                salary = ""
                if item.get("salary_min") or item.get("salary_max"):
                    salary = f"{item.get('salary_min', '')}-{item.get('salary_max', '')}"
                rec = self.build_record(
                    title=item.get("title") or "",
                    company=comp,
                    application_url=item.get("redirect_url") or "",
                    source_platform="Adzuna",
                    location=loc or country.upper(),
                    raw_description=item.get("description") or "",
                    employment_type=str(item.get("contract_type") or ""),
                    explicit_stipend=salary,
                    posted_date=item.get("created") or "",
                    stats=stats,
                )
                if rec:
                    records.append(rec)

        return AdapterResult(records=records, stats=stats)
