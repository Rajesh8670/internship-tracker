"""Unit tests for deterministic field extraction helpers."""

from src.extractors.field_extractor import (
    extract_deadline,
    extract_duration,
    extract_eligibility,
    extract_skills,
    extract_stipend_and_paid,
    extract_work_mode,
    html_to_text,
    normalize_date,
)


def test_html_to_text_strips_tags():
    assert html_to_text("<p>Hello <b>World</b></p><script>bad()</script>") == "Hello World"


def test_extract_skills_distinguishes_java_and_javascript():
    skills = extract_skills("Strong skills in Java, C++, React, Python, Machine Learning, and SQL.")
    assert "Java" in skills
    assert "JavaScript" not in skills
    assert "C++" in skills
    assert "React" in skills
    assert "Python" in skills
    assert "Machine Learning" in skills
    assert "SQL" in skills


def test_extract_work_mode():
    assert extract_work_mode("SDE Intern", "Remote - India", "") == "Remote"
    assert extract_work_mode("ML Intern", "Bengaluru (Hybrid)", "") == "Hybrid"
    assert extract_work_mode("Web Intern", "Pune, On-site", "") == "On-site"


def test_extract_stipend_inr_and_unpaid():
    stipend, paid = extract_stipend_and_paid("Stipend: ₹25,000 - ₹35,000/month for selected interns.")
    assert "25,000" in stipend
    assert paid == "Paid"

    stipend2, paid2 = extract_stipend_and_paid("Note: this is an unpaid internship focused on learning.")
    assert stipend2 == "Unpaid"
    assert paid2 == "Unpaid"


def test_extract_duration_and_eligibility():
    assert extract_duration("Backend Intern (6 months)", "") == "6 months"
    elig = extract_eligibility("Open to B.Tech / M.Tech 2026 batch final year Computer Science students.")
    assert "B.Tech" in elig
    assert "2026 batch" in elig


def test_extract_deadline_and_normalize_date():
    assert "May 15" in extract_deadline("Application deadline: May 15, 2026. Apply early!")
    assert normalize_date("2026-04-12T09:30:00Z") == "2026-04-12"
    assert normalize_date(1700000000000) == "2023-11-14"
