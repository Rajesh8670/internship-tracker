"""Base adapter interface and shared record-building helpers."""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Optional

from src.extractors.field_extractor import (
    extract_deadline,
    extract_duration,
    extract_eligibility,
    extract_skills,
    extract_stipend_and_paid,
    extract_work_mode,
    html_to_text,
    make_snippet,
    normalize_date,
)
from src.extractors.quality_filter import vet_internship
from src.models import AdapterResult, InternshipRecord, SourceRunStats
from src.utils.http_client import PoliteHttpClient
from src.utils.robots import RobotsChecker


class BaseSourceAdapter(ABC):
    """Abstract base class for every independent internship source adapter."""

    name: str = "base"

    def __init__(
        self,
        http: PoliteHttpClient,
        robots: RobotsChecker,
        config: dict[str, Any],
        max_records: int = 250,
    ) -> None:
        self.http = http
        self.robots = robots
        self.config = config
        self.max_records = max_records
        self.logger = logging.getLogger(f"internship_portal.adapter.{self.name}")

    @abstractmethod
    def _collect(self, stats: SourceRunStats) -> AdapterResult:
        """Implement source-specific collection logic."""

    def run(self) -> AdapterResult:
        """Execute adapter with isolated error handling and timing telemetry."""
        stats = SourceRunStats(source=self.name, status="ok")
        start = time.monotonic()
        try:
            result = self._collect(stats)
            stats.duration_sec = round(time.monotonic() - start, 2)
            stats.internships_kept = len(result.records)
            result.stats = stats
            self.logger.info(
                "[%s] status=%s raw=%d kept=%d non_intern=%d scam=%d links=%d (%.2fs)",
                self.name,
                stats.status,
                stats.raw_fetched,
                stats.internships_kept,
                stats.rejected_non_intern,
                stats.rejected_scam,
                len(result.search_links),
                stats.duration_sec,
            )
            return result
        except Exception as exc:
            stats.status = "error"
            stats.error = f"{type(exc).__name__}: {exc}"
            stats.duration_sec = round(time.monotonic() - start, 2)
            self.logger.error("[%s] failed: %s", self.name, stats.error)
            return AdapterResult(records=[], search_links=[], stats=stats)

    def build_record(
        self,
        *,
        title: str,
        company: str,
        application_url: str,
        source_platform: str,
        location: str = "Not specified",
        raw_description: str = "",
        employment_type: str = "",
        explicit_work_mode: str = "",
        explicit_stipend: str = "",
        explicit_duration: str = "",
        explicit_eligibility: str = "",
        explicit_deadline: str = "",
        posted_date: Any = "",
        extra_skills: Optional[list[str]] = None,
        stats: Optional[SourceRunStats] = None,
    ) -> Optional[InternshipRecord]:
        """Vet, enrich, and normalize a raw posting into an InternshipRecord."""
        clean_desc = html_to_text(raw_description)
        clean_title = html_to_text(title)
        clean_company = html_to_text(company)
        clean_location = html_to_text(location) or "Not specified"

        vet = vet_internship(
            title=clean_title,
            company=clean_company,
            description=clean_desc,
            application_url=application_url,
            employment_type=employment_type,
            stipend=explicit_stipend,
        )
        if not vet.keep:
            if stats is not None:
                if vet.reject_category == "scam":
                    stats.rejected_scam += 1
                else:
                    stats.rejected_non_intern += 1
            self.logger.debug("[%s] rejected (%s) '%s' @ '%s': %s", self.name, vet.reject_category, clean_title, clean_company, vet.reason)
            return None

        work_mode = explicit_work_mode.strip() if explicit_work_mode else extract_work_mode(clean_title, clean_location, clean_desc)
        stipend, is_paid = extract_stipend_and_paid(clean_desc, explicit_stipend=explicit_stipend)
        duration = explicit_duration.strip() if explicit_duration else extract_duration(clean_title, clean_desc)
        eligibility = explicit_eligibility.strip() if explicit_eligibility else extract_eligibility(clean_desc)
        deadline = explicit_deadline.strip() if explicit_deadline else extract_deadline(clean_desc)

        skills = extract_skills(f"{clean_title} {clean_desc}")
        if extra_skills:
            seen = {s.lower() for s in skills}
            for s in extra_skills:
                s_clean = str(s).strip()
                if s_clean and s_clean.lower() not in seen:
                    skills.append(s_clean)
                    seen.add(s_clean.lower())

        return InternshipRecord(
            title=clean_title,
            company=clean_company,
            location=clean_location,
            work_mode=work_mode,
            stipend=stipend,
            is_paid=is_paid,
            duration=duration,
            required_skills=skills,
            eligibility=eligibility,
            deadline=deadline,
            posted_date=normalize_date(posted_date),
            application_url=application_url.strip(),
            source_platform=source_platform,
            quality_status=vet.quality_status,
            quality_notes=vet.quality_notes,
            description_snippet=make_snippet(clean_desc),
        )
