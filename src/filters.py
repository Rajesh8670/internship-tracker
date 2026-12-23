"""Search and filter engine for collected internship opportunities."""

from __future__ import annotations

import re
from typing import Iterable, List, Optional

from src.models import InternshipRecord


def filter_internships(
    records: Iterable[InternshipRecord],
    *,
    roles: Optional[List[str]] = None,
    locations: Optional[List[str]] = None,
    skills: Optional[List[str]] = None,
    paid: Optional[str] = None,  # "paid" | "unpaid" | None
    duration: Optional[str] = None,
    eligibility: Optional[str] = None,
    source: Optional[str] = None,
    include_review: bool = True,
) -> List[InternshipRecord]:
    """Filter internships across role, location, skills, paid status, duration, and eligibility."""
    out: List[InternshipRecord] = []

    norm_roles = [r.strip().lower() for r in (roles or []) if r.strip()]
    norm_locs = [l.strip().lower() for l in (locations or []) if l.strip()]
    norm_skills = [s.strip().lower() for s in (skills or []) if s.strip()]
    norm_paid = (paid or "").strip().lower()
    norm_dur = (duration or "").strip().lower()
    norm_elig = (eligibility or "").strip().lower()
    norm_src = (source or "").strip().lower()

    for rec in records:
        if not include_review and rec.quality_status.lower() == "review":
            continue

        if norm_roles:
            haystack = f"{rec.title} {rec.description_snippet}".lower()
            if not any(r in haystack for r in norm_roles):
                continue

        if norm_locs:
            loc_hay = f"{rec.location} {rec.work_mode}".lower()
            if not any(l in loc_hay for l in norm_locs):
                continue

        if norm_skills:
            rec_skills = {s.lower() for s in rec.required_skills}
            desc_low = f"{rec.title} {rec.description_snippet}".lower()
            matched = False
            for sk in norm_skills:
                if sk in rec_skills or any(sk in rs for rs in rec_skills):
                    matched = True
                    break
                if re.search(rf"(?<![a-z0-9]){re.escape(sk)}(?![a-z0-9])", desc_low):
                    matched = True
                    break
            if not matched:
                continue

        if norm_paid in {"paid", "unpaid"}:
            if rec.is_paid.lower() != norm_paid:
                continue

        if norm_dur and norm_dur not in rec.duration.lower():
            continue

        if norm_elig and norm_elig not in f"{rec.eligibility} {rec.description_snippet}".lower():
            continue

        if norm_src and norm_src not in rec.source_platform.lower():
            continue

        out.append(rec)

    return out
