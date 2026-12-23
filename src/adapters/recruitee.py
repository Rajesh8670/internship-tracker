"""Recruitee public Offers JSON API adapter (keyless)."""

from __future__ import annotations

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class RecruiteeAdapter(BaseSourceAdapter):
    """Collects public internship postings from Recruitee company boards."""

    name = "recruitee"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        accounts = self.config.get("recruitee_accounts", [])
        if not accounts:
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        failed = 0

        for acct in dict.fromkeys(str(a).strip() for a in accounts if str(a).strip()):
            if len(records) >= self.max_records:
                break
            url = f"https://{acct}.recruitee.com/api/offers"
            try:
                data = self.http.get_json(url, min_delay=0.5)
                offers = data.get("offers", []) if isinstance(data, dict) else []
                company_name = acct.replace("-", " ").title()
                for offer in offers:
                    if len(records) >= self.max_records:
                        break
                    stats.raw_fetched += 1
                    title = offer.get("title") or ""
                    if not any(kw in title.lower() for kw in ("intern", "co-op", "apprentice", "trainee", "student", "fellow", "working student", "werkstudent")):
                        stats.rejected_non_intern += 1
                        continue
                    location = offer.get("location") or ""
                    work_mode = "Remote" if offer.get("remote") else ("Hybrid" if offer.get("hybrid") else "")
                    desc = f"{offer.get('description') or ''}\n{offer.get('requirements') or ''}"
                    rec = self.build_record(
                        title=title,
                        company=offer.get("company_name") or company_name,
                        application_url=offer.get("careers_url") or offer.get("careers_apply_url") or "",
                        source_platform="Recruitee",
                        location=location or "Not specified",
                        raw_description=desc,
                        employment_type=str(offer.get("employment_type_code") or ""),
                        explicit_work_mode=work_mode,
                        posted_date=offer.get("published_at") or offer.get("created_at") or "",
                        stats=stats,
                    )
                    if rec:
                        records.append(rec)
            except Exception as exc:
                failed += 1
                self.logger.warning("[recruitee] account '%s' skipped: %s", acct, exc)

        if failed:
            stats.status = "partial"
            stats.error = f"{failed} account(s) unavailable"

        return AdapterResult(records=records, stats=stats)
