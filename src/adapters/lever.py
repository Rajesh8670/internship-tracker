"""Lever public Postings JSON API adapter (keyless, US + EU hosts)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class LeverAdapter(BaseSourceAdapter):
    """Collects public internship postings from Lever career sites."""

    name = "lever"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        boards = self.config.get("lever_boards", [])
        if not boards:
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        failed_boards = 0

        for slug in dict.fromkeys(str(b).strip() for b in boards if str(b).strip()):
            if len(records) >= self.max_records:
                break
            postings = None
            last_err = None
            for base_url in (
                f"https://api.lever.co/v0/postings/{slug}",
                f"https://api.eu.lever.co/v0/postings/{slug}",
            ):
                try:
                    resp = self.http.get_json(base_url, params={"mode": "json"}, min_delay=0.35)
                    if isinstance(resp, list):
                        postings = resp
                        break
                except Exception as exc:
                    last_err = exc

            if postings is None:
                failed_boards += 1
                self.logger.warning("[lever] board '%s' skipped: %s", slug, last_err)
                continue

            company_name = slug.replace("-", " ").title()
            for post in postings:
                if len(records) >= self.max_records:
                    break
                stats.raw_fetched += 1
                title = post.get("text") or ""
                cats = post.get("categories") or {}
                commitment = cats.get("commitment") or ""
                if not any(kw in f"{title} {commitment}".lower() for kw in ("intern", "co-op", "coop", "apprentice", "trainee", "student", "fellow", "summer", "winter", "campus", "university", "werkstudent", "praktikum")):
                    stats.rejected_non_intern += 1
                    continue

                location = cats.get("location") or ""
                if not location and isinstance(cats.get("allLocations"), list):
                    location = ", ".join(str(x) for x in cats["allLocations"][:3])
                work_mode = str(post.get("workplaceType") or "").capitalize()
                if work_mode == "Onsite":
                    work_mode = "On-site"
                elif work_mode not in {"Remote", "Hybrid", "On-site"}:
                    work_mode = ""

                desc_parts = [post.get("descriptionPlain") or post.get("description") or ""]
                for lst in post.get("lists") or []:
                    if isinstance(lst, dict):
                        desc_parts.append(str(lst.get("text") or ""))
                        desc_parts.append(str(lst.get("content") or ""))
                desc = "\n".join(desc_parts)

                salary = ""
                sr = post.get("salaryRange")
                if isinstance(sr, dict) and (sr.get("min") or sr.get("max")):
                    cur = sr.get("currency") or ""
                    interval = sr.get("interval") or ""
                    lo, hi = sr.get("min", ""), sr.get("max", "")
                    salary = f"{cur} {lo}-{hi} {interval}".strip()

                rec = self.build_record(
                    title=title,
                    company=company_name,
                    application_url=post.get("hostedUrl") or post.get("applyUrl") or "",
                    source_platform="Lever",
                    location=location or "Not specified",
                    raw_description=desc,
                    employment_type=commitment,
                    explicit_work_mode=work_mode,
                    explicit_stipend=salary,
                    posted_date=post.get("createdAt") or "",
                    stats=stats,
                )
                if rec:
                    records.append(rec)

        if failed_boards and not records:
            stats.status = "partial"
            stats.error = f"{failed_boards}/{len(boards)} boards failed"
        elif failed_boards:
            stats.status = "partial"
            stats.error = f"{failed_boards} board(s) unavailable"

        return AdapterResult(records=records, stats=stats)
