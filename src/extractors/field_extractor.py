"""Deterministic field extraction from job descriptions and metadata."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import List, Optional, Tuple

from bs4 import BeautifulSoup

# Curated technical skills dictionary: (canonical label, regex pattern)
_SKILL_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("C++", re.compile(r"(?<![A-Za-z0-9])C\+\+(?![A-Za-z0-9])", re.IGNORECASE)),
    ("C#", re.compile(r"(?<![A-Za-z0-9])C#(?![A-Za-z0-9])", re.IGNORECASE)),
    ("C", re.compile(r"(?<![A-Za-z0-9/#+\-.])C(?![A-Za-z0-9+#\-./])")),
    ("Python", re.compile(r"\bpython\b", re.IGNORECASE)),
    ("Java", re.compile(r"\bjava\b(?!\s*script)", re.IGNORECASE)),
    ("JavaScript", re.compile(r"\b(javascript|js)\b", re.IGNORECASE)),
    ("TypeScript", re.compile(r"\b(typescript|ts)\b", re.IGNORECASE)),
    ("Go", re.compile(r"\b(golang|go\s+language|go\s+programming)\b|\bGo(?=\s*(?:,|/|\)|or|and))")),
    ("Rust", re.compile(r"\brust\b", re.IGNORECASE)),
    ("Kotlin", re.compile(r"\bkotlin\b", re.IGNORECASE)),
    ("Swift", re.compile(r"\bswift\b", re.IGNORECASE)),
    ("PHP", re.compile(r"\bphp\b", re.IGNORECASE)),
    ("Ruby", re.compile(r"\bruby\b", re.IGNORECASE)),
    ("Scala", re.compile(r"\bscala\b", re.IGNORECASE)),
    ("React", re.compile(r"\breact(\.?js)?\b", re.IGNORECASE)),
    ("Next.js", re.compile(r"\bnext\.?js\b", re.IGNORECASE)),
    ("Angular", re.compile(r"\bangular(\.?js)?\b", re.IGNORECASE)),
    ("Vue.js", re.compile(r"\bvue(\.?js)?\b", re.IGNORECASE)),
    ("Node.js", re.compile(r"\bnode\.?js\b", re.IGNORECASE)),
    ("Express.js", re.compile(r"\bexpress\.?js\b", re.IGNORECASE)),
    ("Django", re.compile(r"\bdjango\b", re.IGNORECASE)),
    ("Flask", re.compile(r"\bflask\b", re.IGNORECASE)),
    ("FastAPI", re.compile(r"\bfastapi\b", re.IGNORECASE)),
    ("Spring Boot", re.compile(r"\bspring\s*boot\b", re.IGNORECASE)),
    ("HTML/CSS", re.compile(r"\b(html5?|css3?)\b", re.IGNORECASE)),
    ("Tailwind CSS", re.compile(r"\btailwind(\s*css)?\b", re.IGNORECASE)),
    ("SQL", re.compile(r"\bsql\b", re.IGNORECASE)),
    ("PostgreSQL", re.compile(r"\bpostgres(ql)?\b", re.IGNORECASE)),
    ("MySQL", re.compile(r"\bmysql\b", re.IGNORECASE)),
    ("MongoDB", re.compile(r"\bmongodb\b", re.IGNORECASE)),
    ("Redis", re.compile(r"\bredis\b", re.IGNORECASE)),
    ("GraphQL", re.compile(r"\bgraphql\b", re.IGNORECASE)),
    ("REST API", re.compile(r"\brest(ful)?\s*api(s)?\b", re.IGNORECASE)),
    ("Machine Learning", re.compile(r"\b(machine\s+learning|ml)\b", re.IGNORECASE)),
    ("Deep Learning", re.compile(r"\bdeep\s+learning\b", re.IGNORECASE)),
    ("NLP", re.compile(r"\b(nlp|natural\s+language\s+processing)\b", re.IGNORECASE)),
    ("LLM/GenAI", re.compile(r"\b(llms?|large\s+language\s+model|generative\s+ai|genai|rag)\b", re.IGNORECASE)),
    ("Computer Vision", re.compile(r"\b(computer\s+vision|opencv)\b", re.IGNORECASE)),
    ("PyTorch", re.compile(r"\bpytorch\b", re.IGNORECASE)),
    ("TensorFlow", re.compile(r"\btensorflow\b", re.IGNORECASE)),
    ("Scikit-learn", re.compile(r"\bscikit[- ]learn|sklearn\b", re.IGNORECASE)),
    ("Pandas", re.compile(r"\bpandas\b", re.IGNORECASE)),
    ("NumPy", re.compile(r"\bnumpy\b", re.IGNORECASE)),
    ("Data Science", re.compile(r"\bdata\s+science\b", re.IGNORECASE)),
    ("AWS", re.compile(r"\b(aws|amazon\s+web\s+services)\b", re.IGNORECASE)),
    ("Azure", re.compile(r"\bazure\b", re.IGNORECASE)),
    ("GCP", re.compile(r"\b(gcp|google\s+cloud)\b", re.IGNORECASE)),
    ("Docker", re.compile(r"\bdocker\b", re.IGNORECASE)),
    ("Kubernetes", re.compile(r"\b(kubernetes|k8s)\b", re.IGNORECASE)),
    ("Git", re.compile(r"\bgit(hub|lab)?\b", re.IGNORECASE)),
    ("Linux", re.compile(r"\blinux\b", re.IGNORECASE)),
    ("CI/CD", re.compile(r"\bci/?cd\b", re.IGNORECASE)),
    ("Flutter", re.compile(r"\bflutter\b", re.IGNORECASE)),
    ("React Native", re.compile(r"\breact\s+native\b", re.IGNORECASE)),
    ("Android", re.compile(r"\bandroid\b", re.IGNORECASE)),
    ("iOS", re.compile(r"\bios\b", re.IGNORECASE)),
    ("DSA", re.compile(r"\b(data\s+structures|algorithms|dsa)\b", re.IGNORECASE)),
    ("System Design", re.compile(r"\bsystem\s+design\b", re.IGNORECASE)),
    ("Spark", re.compile(r"\b(apache\s+)?spark|pyspark\b", re.IGNORECASE)),
    ("Kafka", re.compile(r"\bkafka\b", re.IGNORECASE)),
    ("Figma", re.compile(r"\bfigma\b", re.IGNORECASE)),
]

# Currency/stipend extraction patterns
_STIPEND_PATTERNS = [
    re.compile(
        r"(?:₹|INR|Rs\.?)\s*\d[\d,]*(?:\.\d+)?\s*(?:k|K|lpa|LPA)?(?:\s*[-–to]+\s*(?:₹|INR|Rs\.?)?\s*\d[\d,]*(?:\.\d+)?\s*(?:k|K|lpa|LPA)?)?(?:\s*(?:/|per\s+)?(?:month|mo|week|wk|hour|hr|year|yr|annum))?",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:\$|USD\s*)\s*\d[\d,]*(?:\.\d+)?\s*(?:k|K)?(?:\s*[-–to]+\s*(?:\$|USD\s*)?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?)?\s*(?:/|per\s+)(?:hour|hr|month|mo|week|wk|year|yr|annum)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:€|EUR\s*|£|GBP\s*)\s*\d[\d,]*(?:\.\d+)?\s*(?:k|K)?(?:\s*[-–to]+\s*(?:€|EUR\s*|£|GBP\s*)?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?)?\s*(?:/|per\s+)(?:hour|hr|month|mo|week|wk|year|yr|annum)",
        re.IGNORECASE,
    ),
]

_DURATION_RE = re.compile(
    r"\b(\d{1,2}\s*(?:[-–to]+\s*\d{1,2}\s*)?(?:months?|weeks?))\b",
    re.IGNORECASE,
)
_SEASON_RE = re.compile(r"\b((?:summer|winter|spring|fall|autumn)\s+202[5-9])\b", re.IGNORECASE)

_DEADLINE_RE = re.compile(
    r"(?:application\s+deadline|apply\s+(?:by|before)|last\s+date(?:\s+to\s+apply)?|closes?\s+on)[:\s\-]*([A-Za-z0-9,\s/\-]{4,28})",
    re.IGNORECASE,
)

_ELIGIBILITY_PATTERNS = [
    re.compile(r"\b(b\.?\s?tech|b\.?\s?e\.?|m\.?\s?tech|m\.?\s?e\.?|mca|bca|b\.?\s?sc|m\.?\s?sc|bachelor'?s?|master'?s?|ph\.?\s?d\.?)\b", re.IGNORECASE),
    re.compile(r"\b(202[5-9]\s*(?:batch|graduates?|graduating|pass[- ]?out)|class\s+of\s+202[5-9])\b", re.IGNORECASE),
    re.compile(r"\b(final\s+year|pre[- ]?final\s+year|penultimate\s+year|currently\s+enrolled|undergraduate|graduate\s+student|freshers?)\b", re.IGNORECASE),
    re.compile(r"\b(computer\s+science|cs/it|software\s+engineering|electrical|data\s+science|stem)\b", re.IGNORECASE),
    re.compile(r"\b(cgpa\s*>=?\s*\d(?:\.\d)?|\d(?:\.\d)\+?\s*cgpa)\b", re.IGNORECASE),
]


def html_to_text(raw: str) -> str:
    """Convert HTML or encoded markup to clean normalized plain text."""
    if not raw:
        return ""
    if "<" not in raw and "&" not in raw:
        return re.sub(r"\s+", " ", raw).strip()
    soup = BeautifulSoup(raw, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def extract_work_mode(title: str = "", location: str = "", description: str = "") -> str:
    """Infer Remote / Hybrid / On-site from structured fields and text."""
    primary = f"{title} {location}".lower()
    if re.search(r"\b(hybrid)\b", primary):
        return "Hybrid"
    if re.search(r"\b(remote|work\s+from\s+home|wfh|distributed|anywhere)\b", primary):
        return "Remote"
    if re.search(r"\b(on[- ]?site|in[- ]?office|in[- ]?person)\b", primary):
        return "On-site"

    desc = (description or "").lower()
    if re.search(r"\b(hybrid\s+(work|model|role|schedule|internship)|days?\s+(a|per)\s+week\s+in\s+(the\s+)?office)\b", desc):
        return "Hybrid"
    if re.search(r"\b(fully\s+remote|100%\s+remote|remote[- ]first|work\s+from\s+home|wfh)\b", desc):
        return "Remote"
    if re.search(r"\b(on[- ]?site|in[- ]?office|in[- ]?person\s+role)\b", desc):
        return "On-site"
    return "Not specified"


def extract_skills(text: str, max_skills: int = 15) -> List[str]:
    """Extract canonical skill tags present in the text."""
    if not text:
        return []
    found: List[str] = []
    for label, pattern in _SKILL_PATTERNS:
        if pattern.search(text):
            found.append(label)
            if len(found) >= max_skills:
                break
    return found


def extract_stipend_and_paid(text: str, explicit_stipend: str = "") -> Tuple[str, str]:
    """Return (stipend_string, is_paid_label) where is_paid is Paid|Unpaid|Unknown."""
    raw = (explicit_stipend or "").strip()
    if raw and raw.lower() not in {"not specified", "none", "null", "n/a", ""}:
        if re.search(r"\bunpaid\b|no\s+stipend|without\s+pay", raw, re.IGNORECASE):
            return raw, "Unpaid"
        return raw, "Paid"

    body = text or ""
    if re.search(r"\b(unpaid\s+internship|this\s+is\s+an\s+unpaid|no\s+stipend|without\s+compensation)\b", body, re.IGNORECASE):
        return "Unpaid", "Unpaid"

    for pattern in _STIPEND_PATTERNS:
        m = pattern.search(body)
        if m:
            candidate = re.sub(r"\s+", " ", m.group(0)).strip()
            return candidate, "Paid"

    if re.search(r"\b(paid\s+internship|competitive\s+stipend|monthly\s+stipend|stipend\s+provided|generous\s+stipend|paid\s+position)\b", body, re.IGNORECASE):
        return "Paid (amount undisclosed)", "Paid"

    return "Not specified", "Unknown"


def extract_duration(title: str = "", text: str = "") -> str:
    """Extract internship duration (e.g., '6 months', '10-12 weeks', 'Summer 2026')."""
    combined = f"{title} {text}"
    m = _DURATION_RE.search(combined)
    if m:
        return re.sub(r"\s+", " ", m.group(1)).strip()
    sm = _SEASON_RE.search(combined)
    if sm:
        return sm.group(1).strip()
    return "Not specified"


def extract_eligibility(text: str) -> str:
    """Extract concise eligibility clues (degree, batch year, major, enrollment status)."""
    if not text:
        return "Not specified"
    hits: List[str] = []
    seen = set()
    for pat in _ELIGIBILITY_PATTERNS:
        for m in pat.finditer(text):
            val = re.sub(r"\s+", " ", m.group(0)).strip()
            key = val.lower()
            if key not in seen:
                seen.add(key)
                hits.append(val)
            if len(hits) >= 6:
                break
        if len(hits) >= 6:
            break
    return ", ".join(hits) if hits else "Not specified"


def extract_deadline(text: str) -> str:
    """Extract application deadline text if explicitly stated."""
    if not text:
        return ""
    m = _DEADLINE_RE.search(text)
    if not m:
        return ""
    val = m.group(1).strip(" .,:;-")
    # Keep only plausible date snippets containing a digit or month name
    if not re.search(r"\d|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec", val, re.IGNORECASE):
        return ""
    return val[:40]


def normalize_date(raw: object) -> str:
    """Normalize timestamps (epoch s/ms, ISO 8601, RFC 2822) into YYYY-MM-DD."""
    if raw is None or raw == "":
        return ""
    if isinstance(raw, (int, float)):
        ts = float(raw)
        if ts > 1e12:  # milliseconds
            ts /= 1000.0
        try:
            return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
        except Exception:
            return ""
    s = str(raw).strip()
    if not s:
        return ""
    # Pure numeric string timestamp
    if s.isdigit() and len(s) >= 10:
        return normalize_date(int(s))
    # ISO prefix
    iso_m = re.match(r"^(\d{4}-\d{2}-\d{2})", s)
    if iso_m:
        return iso_m.group(1)
    # RFC 2822 (RSS pubDate)
    try:
        dt = parsedate_to_datetime(s)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        pass
    # Common slash/text date formats
    for fmt in ("%d/%m/%Y", "%m/%d/%Y", "%B %d, %Y", "%b %d, %Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(s[:20].strip(), fmt).strftime("%Y-%m-%d")
        except Exception:
            continue
    return s[:20]


def make_snippet(text: str, max_len: int = 1200) -> str:
    """Trim plain text to a compact description snippet for downstream filtering."""
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    return clean[:max_len]
