import json
from pathlib import Path

import pytest

from src.models import InternshipRecord
from src.storage.json_exporter import export_to_json


def _record(url: str, *, skills: list[str] | None = None) -> InternshipRecord:
    return InternshipRecord(
        title="Software Development Intern",
        company="Acme",
        location="Bengaluru",
        required_skills=skills or [],
        application_url=url,
        source_platform="Greenhouse",
    )


def test_json_exporter_persists_and_deduplicates_by_normalized_url(tmp_path: Path):
    output = tmp_path / "internships.json"
    first = _record("https://jobs.example.com/123?utm_source=feed", skills=["Python"])
    duplicate = _record("https://jobs.example.com/123?ref=another", skills=["React"])
    second = InternshipRecord(
        title="Data Analyst Intern",
        company="Beta",
        location="Pune",
        application_url="https://jobs.example.com/456",
        source_platform="Lever",
    )

    export_to_json([first], output)
    result = export_to_json([duplicate, second], output)

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["total"] == 2
    assert len(payload["internships"]) == 2
    assert payload["updated_at"]
    assert result.total_rows == 2
    assert result.added == 1
    assert result.updated == 1
    stored = next(item for item in payload["internships"] if item["application_url"] == first.application_url)
    assert stored["required_skills"] == ["Python", "React"]


def test_json_exporter_does_not_overwrite_invalid_existing_file(tmp_path: Path):
    output = tmp_path / "internships.json"
    output.write_text("{invalid", encoding="utf-8")

    with pytest.raises(ValueError, match="Existing JSON export is invalid"):
        export_to_json([], output)

    assert output.read_text(encoding="utf-8") == "{invalid"
