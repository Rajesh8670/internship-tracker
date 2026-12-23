"""Open-source community GitHub internship JSON/Markdown feed adapter (keyless)."""

from __future__ import annotations

import re

from src.adapters.base import BaseSourceAdapter
from src.models import AdapterResult, InternshipRecord, SourceRunStats


class GitHubFeedsAdapter(BaseSourceAdapter):
    """Collects community-maintained public internship feeds hosted on GitHub."""

    name = "github_feeds"

    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        if not self.config.get("feeds", {}).get("github_feeds", True):
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        feeds = self.config.get("github_feeds", [])
        if not feeds:
            stats.status = "skipped"
            return AdapterResult(stats=stats)

        records: list[InternshipRecord] = []
        failed = 0

        for feed in feeds:
            if not feed.get("enabled", True):
                continue
            if len(records) >= self.max_records:
                break
            feed_name = str(feed.get("name") or "GitHub Feed")
            url = str(feed.get("url") or "").strip()
            fmt = str(feed.get("format") or "generic_json").strip()
            if not url:
                continue

            try:
                if fmt == "simplify_json":
                    self._parse_simplify(feed_name, url, records, stats)
                elif fmt == "fresherflow_json":
                    self._parse_fresherflow(feed_name, url, records, stats)
                elif fmt == "markdown_table":
                    self._parse_markdown_table(feed_name, url, records, stats)
                else:
                    self._parse_fresherflow(feed_name, url, records, stats)
            except Exception as exc:
                failed += 1
                self.logger.warning("[github_feeds] '%s' skipped: %s", feed_name, exc)

        if failed and not records:
            stats.status = "partial"
            stats.error = f"{failed} GitHub feed(s) unavailable"
        elif failed:
            stats.status = "partial"
            stats.error = f"{failed} feed(s) unavailable"

        return AdapterResult(records=records, stats=stats)

    def _parse_simplify(self, feed_name: str, url: str, records: list[InternshipRecord], stats: SourceRunStats) -> None:
        data = self.http.get_json(url, min_delay=0.5)
        if not isinstance(data, list):
            return
        # Prioritize newest active listings
        active = [x for x in data if isinstance(x, dict) and x.get("active", True) and x.get("is_visible", True)]
        active.sort(key=lambda x: x.get("date_posted") or 0, reverse=True)
        for item in active:
            if len(records) >= self.max_records:
                break
            stats.raw_fetched += 1
            locs = item.get("locations") or []
            location = ", ".join(str(x) for x in locs[:3]) if isinstance(locs, list) else str(locs)
            terms = item.get("terms") or []
            duration = ", ".join(str(t) for t in terms[:2]) if isinstance(terms, list) else str(terms)
            rec = self.build_record(
                title=str(item.get("title") or ""),
                company=str(item.get("company_name") or ""),
                application_url=str(item.get("url") or ""),
                source_platform=f"GitHub ({feed_name})",
                location=location or "Not specified",
                raw_description=f"{item.get('title', '')} {item.get('category', '')} {duration}",
                employment_type="Internship",
                explicit_duration=duration,
                posted_date=item.get("date_posted") or "",
                stats=stats,
            )
            if rec:
                records.append(rec)

    def _parse_fresherflow(self, feed_name: str, url: str, records: list[InternshipRecord], stats: SourceRunStats) -> None:
        data = self.http.get_json(url, min_delay=0.5)
        items = data if isinstance(data, list) else (data.get("jobs") or data.get("data") or [])
        for item in items:
            if not isinstance(item, dict) or len(records) >= self.max_records:
                continue
            # Skip expired listings when feed explicitly tracks status
            status_val = str(item.get("status") or "").strip().upper()
            if status_val in {"EXPIRED", "CLOSED", "INACTIVE"}:
                continue
            stats.raw_fetched += 1
            title = str(item.get("title") or item.get("role") or item.get("position") or "")
            company = str(item.get("company") or item.get("company_name") or "")
            app_url = str(
                item.get("applyLink")
                or item.get("apply_link")
                or item.get("applyUrl")
                or item.get("url")
                or item.get("link")
                or ""
            )
            raw_locs = item.get("locations")
            if isinstance(raw_locs, list) and raw_locs:
                location = ", ".join(str(x).strip() for x in raw_locs if x)
            else:
                location = str(item.get("location") or "India")

            wm_raw = str(item.get("workMode") or item.get("work_mode") or "").strip().upper()
            work_mode = {"REMOTE": "Remote", "HYBRID": "Hybrid", "ONSITE": "On-site", "ON_SITE": "On-site"}.get(wm_raw, "")

            stipend = str(item.get("stipend") or item.get("salary") or "")
            duration = str(item.get("duration") or "")
            batch = str(item.get("batch") or item.get("eligibility") or "")
            notes = str(item.get("notesHighlights") or "")
            desc = str(item.get("description") or f"{title} {notes} {batch} {item.get('type', '')}")
            raw_skills = item.get("skills") if isinstance(item.get("skills"), list) else []
            raw_tags = item.get("tags") if isinstance(item.get("tags"), list) else []
            skills = [str(s) for s in (raw_skills + raw_tags) if s]

            rec = self.build_record(
                title=title,
                company=company,
                application_url=app_url,
                source_platform=f"GitHub ({feed_name})",
                location=location,
                raw_description=desc,
                employment_type=str(item.get("type") or item.get("category") or ""),
                explicit_work_mode=work_mode,
                explicit_stipend=stipend,
                explicit_duration=duration,
                explicit_eligibility=batch,
                explicit_deadline=str(item.get("deadline") or item.get("last_date") or ""),
                posted_date=item.get("dateAdded") or item.get("addedAt") or item.get("posted_date") or item.get("date_posted") or item.get("created_at") or "",
                extra_skills=skills or None,
                stats=stats,
            )
            if rec:
                records.append(rec)

    def _parse_markdown_table(self, feed_name: str, url: str, records: list[InternshipRecord], stats: SourceRunStats) -> None:
        text = self.http.get_text(url, min_delay=0.5)
        link_re = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
        for line in text.splitlines():
            if len(records) >= self.max_records:
                break
            if not line.startswith("|") or "---" in line:
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) < 4:
                continue
            if cols[0].lower() in {"company", "organization"}:
                continue
            links = link_re.findall(cols[3])
            if not links:
                continue
            stats.raw_fetched += 1
            company = re.sub(r"[*_`]", "", link_re.sub(r"\1", cols[0])).strip()
            title = re.sub(r"[*_`]", "", cols[1]).strip()
            location = re.sub(r"<[^>]+>", " ", cols[2]).strip()
            app_url = links[0][1]
            rec = self.build_record(
                title=title,
                company=company,
                application_url=app_url,
                source_platform=f"GitHub ({feed_name})",
                location=location or "Not specified",
                employment_type="Internship",
                stats=stats,
            )
            if rec:
                records.append(rec)
