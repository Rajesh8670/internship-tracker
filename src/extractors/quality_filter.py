"""Quality gate: keeps genuine internships and rejects non-internships and scams."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

# Strong positive signals in the job title indicating an internship/student role.
_TITLE_INTERN_PATTERNS = [
    r"\bintern(ship|s)?\b",
    r"\bco-?op\b",
    r"\bapprentice(ship)?\b",
    r"\bsummer\s+analyst\b",
    r"\bsummer\s+associate\b",
    r"\bsummer\s+fellow\b",
    r"\bstudent\s+(developer|engineer|researcher|analyst|intern|worker|trainee|program)\b",
    r"\bworking\s+student\b",
    r"\bwerkstudent\b",
    r"\bindustrial\s+training\b",
    r"\bsoftware\s+trainee\b",
    r"\bgraduate\s+trainee\b",
    r"\bengineering\s+trainee\b",
    r"\bfellowship\b",
    r"\bresearch\s+intern\b",
    r"\btech\s+intern\b",
    r"\bplacement\s+year\b",
    r"\bstage\b",  # EU/FR internships
    r"\bpraktikum\b",  # DE internships
    r"\btrainee\s+(developer|engineer|software|analyst|data|ml|ai|qa|web)\b",
]

# Roles that are clearly full-time/senior and NOT internships (unless paired with "intern").
_NON_INTERN_TITLE_PATTERNS = [
    r"\bsenior\b",
    r"\bsr\.?\b",
    r"\bstaff\s+(engineer|developer|scientist|designer|product|manager|analyst)\b",
    r"\bprincipal\b",
    r"\bdistinguished\b",
    r"\bdirector\b",
    r"\bvp\b",
    r"\bvice\s+president\b",
    r"\bhead\s+of\b",
    r"\bchief\b",
    r"\bc[etio]o\b",
    r"\barchitect\b",
    r"\bteam\s+lead\b",
    r"\btech\s+lead\b",
    r"\bengineering\s+manager\b",
    r"\bmanager\b",
    r"\bfounder\b",
    r"\bassociate\s+director\b",
    r"\bexecutive\b",
    r"\blead\s+(engineer|developer|scientist|designer|analyst)\b",
    r"\bexpert\b",
]

# High-confidence scam / spam indicators (reject immediately).
_SCAM_PHRASES = [
    r"registration\s+fee",
    r"security\s+deposit",
    r"refundable\s+(deposit|fee)",
    r"pay\s+(a\s+)?(small\s+)?fee\s+(to\s+)?(apply|join|register|start|train)",
    r"training\s+fee\s+(required|applicable|mandatory|charge)",
    r"processing\s+fee",
    r"pay\s+for\s+(certificate|offer\s+letter|internship)",
    r"buy\s+(our\s+)?course\s+(to\s+)?(get|qualify|unlock)",
    r"guaranteed\s+(job|placement|internship)\s+(with|for)\s*(rs\.?|₹|\$|inr|fee)",
    r"earn\s*(rs\.?|₹|\$)\s*\d[\d,]*\s*(per\s+day|daily|every\s+day)",
    r"no\s+interview[,\s]+direct\s+joining",
    r"whatsapp\s+only",
    r"telegram\s+only",
    r"dm\s+(me\s+)?on\s+(whatsapp|telegram)\s+to\s+apply",
    r"\bmlm\b",
    r"multi[- ]level\s+marketing",
    r"network\s+marketing",
    r"chain\s+marketing",
    r"pyramid\s+scheme",
    r"crypto\s+(signal|trading\s+bot|investment\s+group)",
    r"forex\s+(signal|guaranteed)",
    r"task[- ]based\s+earning",
    r"rate\s+apps\s+and\s+earn",
    r"cash\s+a?\s*check\s+for\s+(equipment|laptop)",
    r"wire\s+transfer\s+.*equipment",
    r"western\s+union",
    r"package\s+reship",
]

# Suspicious messaging/shortener hosts used as direct application URLs.
_BLOCKED_APP_DOMAINS = {
    "t.me",
    "telegram.me",
    "wa.me",
    "chat.whatsapp.com",
    "api.whatsapp.com",
    "bit.ly",
    "tinyurl.com",
    "cutt.ly",
}

# Legitimate-sometimes but warrants manual review.
_REVIEW_APP_DOMAINS = {
    "docs.google.com",
    "forms.gle",
    "airtable.com",
    "typeform.com",
}

_EXP_YEARS_RE = re.compile(
    r"\b([3-9]|1[0-5])\s*\+?\s*(?:to\s*\d+\s*)?years?\s+(?:of\s+)?(?:professional\s+|industry\s+|relevant\s+|hands[- ]on\s+)?experience\b",
    re.IGNORECASE,
)

_BOGUS_NAMES = {"", "n/a", "na", "none", "null", "unknown", "test", "sample", "demo"}

_TITLE_INTERN_RE = re.compile("|".join(_TITLE_INTERN_PATTERNS), re.IGNORECASE)
_NON_INTERN_TITLE_RE = re.compile("|".join(_NON_INTERN_TITLE_PATTERNS), re.IGNORECASE)
_SCAM_RE = re.compile("|".join(_SCAM_PHRASES), re.IGNORECASE)
_EXPLICIT_INTERN_WORD_RE = re.compile(r"\b(intern|internship|co-?op|apprentice)\b", re.IGNORECASE)
_STRICT_NON_INTERN_RE = re.compile(r"\b(senior|sr\.?|staff|principal|director|vp|chief|architect|head of)\b", re.IGNORECASE)


@dataclass
class VettingResult:
    keep: bool
    reject_category: str = ""  # "" | "non_intern" | "scam"
    reason: str = ""
    quality_status: str = "Verified"  # Verified | Review
    quality_notes: str = ""


def _extract_domain(url: str) -> str:
    try:
        host = urlparse(url or "").netloc.lower()
        return host[4:] if host.startswith("www.") else host
    except Exception:
        return ""


def vet_internship(
    title: str,
    company: str,
    description: str = "",
    application_url: str = "",
    employment_type: str = "",
    stipend: str = "",
) -> VettingResult:
    """Determine if a posting is a legitimate internship or should be rejected."""
    clean_title = (title or "").strip()
    clean_company = (company or "").strip()
    clean_desc = (description or "").strip()
    clean_type = (employment_type or "").strip()
    combined = f"{clean_title}\n{clean_type}\n{clean_desc}\n{stipend}"

    # 1. Basic validity
    if clean_title.lower() in _BOGUS_NAMES or len(clean_title) < 3:
        return VettingResult(keep=False, reject_category="non_intern", reason="Empty or bogus title")
    if clean_company.lower() in _BOGUS_NAMES:
        return VettingResult(keep=False, reject_category="scam", reason="Missing company name")
    if not application_url or not application_url.startswith(("http://", "https://")):
        return VettingResult(keep=False, reject_category="scam", reason="Invalid or missing application URL")

    # 2. Scam / spam domain checks
    domain = _extract_domain(application_url)
    if domain in _BLOCKED_APP_DOMAINS:
        return VettingResult(
            keep=False,
            reject_category="scam",
            reason=f"Suspicious direct application domain: {domain}",
        )

    # 3. Scam phrase detection
    scam_match = _SCAM_RE.search(combined)
    if scam_match:
        return VettingResult(
            keep=False,
            reject_category="scam",
            reason=f"Scam/spam signal detected: '{scam_match.group(0)}'",
        )

    # 4. Internship role classification
    title_is_intern = bool(_TITLE_INTERN_RE.search(clean_title))
    type_is_intern = bool(re.search(r"\b(intern|internship|co-?op|apprentice|student|trainee)\b", clean_type, re.IGNORECASE))
    title_is_senior = bool(_STRICT_NON_INTERN_RE.search(clean_title))
    title_is_non_intern = bool(_NON_INTERN_TITLE_RE.search(clean_title))

    # Reject clearly senior/leadership roles even if description mentions "intern".
    if title_is_senior and not re.search(r"\bintern(ship)?\b", clean_title, re.IGNORECASE):
        return VettingResult(
            keep=False,
            reject_category="non_intern",
            reason=f"Senior/leadership title: {clean_title}",
        )

    # Reject "Manager"/"Executive"/"Lead" unless explicitly marked intern/trainee (e.g., Product Manager Intern).
    if title_is_non_intern and not _EXPLICIT_INTERN_WORD_RE.search(clean_title):
        return VettingResult(
            keep=False,
            reject_category="non_intern",
            reason=f"Non-internship title: {clean_title}",
        )

    # If neither title nor employment_type signals internship, reject (prevents full-time jobs leaking in).
    if not (title_is_intern or type_is_intern):
        # Small allowance: university/summer program titles that explicitly state internship in body.
        program_title = bool(re.search(r"\b(summer|winter|campus|university|early career|emerging talent)\b", clean_title, re.IGNORECASE))
        body_says_intern = bool(re.search(r"\b(this internship|paid internship|unpaid internship|internship program|as an intern)\b", clean_desc, re.IGNORECASE))
        if not (program_title and body_says_intern):
            return VettingResult(
                keep=False,
                reject_category="non_intern",
                reason="No internship/trainee/co-op signal in title or type",
            )

    # 5. Reject roles demanding 3+ years of professional experience unless explicitly titled "intern"
    exp_match = _EXP_YEARS_RE.search(clean_desc)
    if exp_match and not _EXPLICIT_INTERN_WORD_RE.search(clean_title):
        return VettingResult(
            keep=False,
            reject_category="non_intern",
            reason=f"Requires multi-year experience: '{exp_match.group(0)}'",
        )

    # 6. Flag medium-risk legitimate edge cases for user review
    notes = []
    status = "Verified"
    if domain in _REVIEW_APP_DOMAINS:
        status = "Review"
        notes.append(f"External form URL ({domain}) — verify employer authenticity")
    if re.search(r"\b(gmail\.com|yahoo\.com|hotmail\.com|outlook\.com)\b", clean_desc, re.IGNORECASE):
        if "send resume" in clean_desc.lower() or "email your cv" in clean_desc.lower():
            status = "Review"
            notes.append("Mentions personal email address for resume submission")
    if re.search(r"\b(unpaid|no stipend|without pay|commission only)\b", combined, re.IGNORECASE):
        notes.append("Unpaid or commission-based listing")
    if exp_match and _EXPLICIT_INTERN_WORD_RE.search(clean_title):
        status = "Review"
        notes.append(f"Check experience requirement ({exp_match.group(0)})")

    return VettingResult(
        keep=True,
        quality_status=status,
        quality_notes="; ".join(notes),
    )
