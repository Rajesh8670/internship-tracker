"""Core data models and URL/fingerprint normalization utilities."""

from __future__ import annotations

import hashlib
import re
from datetime import date, datetime
from typing import List, Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import BaseModel, Field

# Query parameters that should be stripped when deduplicating application URLs.
_TRACKING_PARAM_PREFIXES = ("utm_", "gh_src", "lever-", "ref_", "mc_", "fbclid", "gclid")
_TRACKING_PARAM_EXACT = {
    "ref",
    "source",
    "src",
    "referer",
    "referrer",
    "trk",
    "trackingid",
    "cid",
    "iid",
    "sid",
    "campaign",
    "medium",
    "gh_jid",  # kept only if missing elsewhere; usually greenhouse canonical id is path
}


def normalize_text(value: str) -> str:
    """Lowercase and collapse whitespace/punctuation for fuzzy fingerprinting."""
    if not value:
        return ""
    text = value.lower().strip()
    text = re.sub(r"[^a-z0-9+#\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_url(url: str) -> str:
    """Canonicalize a URL by removing fragments, trailing slashes, and tracking params."""
    raw = (url or "").strip()
    if not raw:
        return ""
    try:
        parsed = urlparse(raw)
    except Exception:
        return raw.lower().rstrip("/")

    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]

    path = re.sub(r"/+", "/", parsed.path).rstrip("/")
    if not path:
        path = ""

    kept_params = []
    for key, val in parse_qsl(parsed.query, keep_blank_values=False):
        kl = key.lower()
        if kl in _TRACKING_PARAM_EXACT and kl != "gh_jid":
            continue
        if kl.startswith(_TRACKING_PARAM_PREFIXES):
            continue
        kept_params.append((key, val))
    kept_params.sort(key=lambda kv: (kv[0].lower(), kv[1]))
    query = urlencode(kept_params)

    return urlunparse((scheme, netloc, path, "", query, ""))


def make_secondary_fingerprint(company: str, title: str, location: str = "") -> str:
    """Create a deterministic fallback dedup key using company + title + location."""
    norm_company = normalize_text(company)
    norm_title = normalize_text(title)
    norm_location = normalize_text(location)
    # Collapse common generic locations
    if norm_location in {"not specified", "unknown", "na", "n a"}:
        norm_location = ""
    raw = f"{norm_company}|{norm_title}|{norm_location}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def today_iso() -> str:
    return date.today().isoformat()


def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


class InternshipRecord(BaseModel):
    """Normalized schema for every internship saved to Excel."""

    title: str
    company: str
    location: str = "Not specified"
    work_mode: str = "Not specified"  # Remote | Hybrid | On-site | Not specified
    stipend: str = "Not specified"
    is_paid: str = "Unknown"  # Paid | Unpaid | Unknown
    duration: str = "Not specified"
    required_skills: List[str] = Field(default_factory=list)
    eligibility: str = "Not specified"
    deadline: str = ""
    posted_date: str = ""
    application_url: str
    source_platform: str
    date_collected: str = Field(default_factory=today_iso)
    last_updated: str = Field(default_factory=now_iso)
    quality_status: str = "Verified"  # Verified | Review
    quality_notes: str = ""
    description_snippet: str = ""

    @property
    def normalized_url(self) -> str:
        return normalize_url(self.application_url)

    @property
    def secondary_key(self) -> str:
        return make_secondary_fingerprint(self.company, self.title, self.location)

    @property
    def record_key(self) -> str:
        """Primary deduplication key (URL hash if available, else fingerprint)."""
        norm_url = self.normalized_url
        if norm_url:
            return "url_" + hashlib.sha1(norm_url.encode("utf-8")).hexdigest()[:16]
        return "fp_" + self.secondary_key

    @property
    def skills_str(self) -> str:
        return ", ".join(self.required_skills) if self.required_skills else "Not specified"


class SearchLink(BaseModel):
    """Authorized direct search URL for platforms that disallow scraping."""

    platform: str
    role: str
    location: str
    url: str
    notes: str = "Link only (no automated scraping)"


class SourceRunStats(BaseModel):
    """Execution telemetry recorded per source adapter."""

    source: str
    status: str = "ok"  # ok | partial | skipped | error
    raw_fetched: int = 0
    internships_kept: int = 0
    rejected_non_intern: int = 0
    rejected_scam: int = 0
    added: int = 0
    updated: int = 0
    duration_sec: float = 0.0
    error: str = ""
    timestamp: str = Field(default_factory=now_iso)


class AdapterResult(BaseModel):
    """Return payload from any source adapter run."""

    records: List[InternshipRecord] = Field(default_factory=list)
    search_links: List[SearchLink] = Field(default_factory=list)
    stats: SourceRunStats
