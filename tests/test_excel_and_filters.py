"""Unit tests for URL normalization, Excel deduplication/upsert, and search filters."""

from pathlib import Path

from openpyxl import load_workbook

from src.filters import filter_internships
from src.models import InternshipRecord, SearchLink, SourceRunStats, normalize_url
from src.storage.excel_exporter import export_to_excel


def test_normalize_url_strips_tracking_params():
    u1 = "https://www.Example.com/jobs/123/?utm_source=linkedin&utm_medium=social#top"
    u2 = "https://example.com/jobs/123?ref=twitter"
    assert normalize_url(u1) == normalize_url(u2) == "https://example.com/jobs/123"


def test_excel_upsert_deduplicates_and_preserves_old_records(tmp_path: Path):
    xlsx = tmp_path / "internships.xlsx"

    r1 = InternshipRecord(
        title="SDE Intern",
        company="Acme",
        location="Bengaluru",
        work_mode="Hybrid",
        stipend="Not specified",
        is_paid="Unknown",
        required_skills=["Python"],
        application_url="https://jobs.lever.co/acme/111?utm_source=feed",
        source_platform="Lever",
        posted_date="2026-05-01",
    )
    res1 = export_to_excel(
        [r1],
        xlsx,
        search_links=[SearchLink(platform="LinkedIn Jobs", role="SDE", location="India", url="https://linkedin.com/jobs")],
        run_stats=[SourceRunStats(source="lever", status="ok", raw_fetched=10, internships_kept=1)],
    )
    assert res1.total_rows == 1
    assert res1.added == 1

    # Re-import duplicate URL with richer stipend/skills + one brand-new internship
    r1_enriched = InternshipRecord(
        title="SDE Intern",
        company="Acme",
        location="Bengaluru",
        work_mode="Hybrid",
        stipend="₹40,000/month",
        is_paid="Paid",
        required_skills=["Python", "React"],
        application_url="https://jobs.lever.co/acme/111?ref=gh",
        source_platform="Lever",
        posted_date="2026-05-01",
    )
    r2 = InternshipRecord(
        title="AI/ML Intern",
        company="BetaAI",
        location="Remote",
        work_mode="Remote",
        stipend="Paid (amount undisclosed)",
        is_paid="Paid",
        required_skills=["Machine Learning", "PyTorch"],
        application_url="https://api.greenhouse.io/betaai/222",
        source_platform="Greenhouse",
        posted_date="2026-05-02",
    )
    res2 = export_to_excel([r1_enriched, r2], xlsx)
    assert res2.total_rows == 2
    assert res2.added == 1
    assert res2.updated == 1

    wb = load_workbook(xlsx)
    assert set(wb.sheetnames) == {"Internships", "Search Links", "Run Summary"}
    ws = wb["Internships"]
    assert ws.auto_filter.ref is not None
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(rows) == 2
    # Check Acme was enriched with stipend and React skill without duplicating row
    acme_row = [r for r in rows if r[2] == "Acme"][0]
    assert acme_row[5] == "₹40,000/month"
    assert "React" in acme_row[8]
    assert "Python" in acme_row[8]


def test_filter_internships_multi_criteria():
    records = [
        InternshipRecord(
            title="SDE Intern",
            company="Alpha",
            location="Bengaluru, India",
            work_mode="Hybrid",
            stipend="₹30,000/month",
            is_paid="Paid",
            duration="6 months",
            required_skills=["C++", "Java", "DSA"],
            eligibility="B.Tech 2026",
            application_url="https://example.com/1",
            source_platform="Greenhouse",
        ),
        InternshipRecord(
            title="Web Developer Intern",
            company="Beta",
            location="Remote",
            work_mode="Remote",
            stipend="Unpaid",
            is_paid="Unpaid",
            duration="3 months",
            required_skills=["React", "JavaScript"],
            eligibility="Any graduate",
            application_url="https://example.com/2",
            source_platform="Arbeitnow",
        ),
    ]
    assert len(filter_internships(records, locations=["India"], skills=["Java"], paid="paid")) == 1
    assert len(filter_internships(records, roles=["Web"], locations=["Remote"], paid="unpaid")) == 1
    assert len(filter_internships(records, duration="6 months", eligibility="2026")) == 1
    assert len(filter_internships(records, skills=["Python"])) == 0
