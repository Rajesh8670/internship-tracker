"""RemoteOK public JSON feed adapter (keyless; preserves attribution)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class RemoteOKAdapter(BaseSourceAdapter):
    """Collects internship-matching listings from RemoteOK's public JSON API."""

    name = "remoteok"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        if not self.config.get("feeds", {}).get("remoteok", True):
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        data = self.http.get_json("https://remoteok.com/api", min_delay=1.0)
        if not isinstance(data, list):
            stats.status = "error"
            stats.error = "Unexpected response format"
            return AdapterResult(stats=stats)

        for item in data:
            if not isinstance(item, dict) or not item.get("position"):
                continue  # First element is legal notice metadata
            if len(records) >= self.max_records:
                break
            stats.raw_fetched += 1
            title = item.get("position") or ""
            tags = [str(t) for t in (item.get("tags") or [])]
            if not any(kw in f"{title} {' '.join(tags)}".lower() for kw in ("intern", "internship", "co-op", "apprentice", "trainee", "fellow")):
                stats.rejected_non_intern += 1
                continue

            salary = ""
            if item.get("salary_min") or item.get("salary_max"):
                salary = f"USD {item.get('salary_min', '')}-{item.get('salary_max', '')} /year"

            rec = self.build_record(
                title=title,
                company=item.get("company") or "",
                application_url=item.get("url") or item.get("apply_url") or "",
                source_platform="RemoteOK",
                location=item.get("location") or "Remote",
                raw_description=item.get("description") or "",
                explicit_work_mode="Remote",
                explicit_stipend=salary,
                posted_date=item.get("date") or item.get("epoch") or "",
                extra_skills=tags[:8],
                stats=stats,
            )
            if rec:
                records.append(rec)

        return AdapterResult(records=records, stats=stats)
