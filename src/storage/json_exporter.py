"""JSON exporter with persistent deduplication by URL and job fingerprint."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from src.models import InternshipRecord, now_iso

_MISSING_VALUES = {"", "not specified", "unknown", "n/a", "none"}


@dataclass
class JsonExportResult:
    file_path: Path
    total_rows: int
    added: int
    updated: int
    skipped_duplicates: int


def _load_existing(path: Path) -> List[InternshipRecord]:
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Existing JSON export is invalid: {path}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("internships"), list):
        raise ValueError(f"Existing JSON export must contain an 'internships' array: {path}")
    return [InternshipRecord.model_validate(item) for item in payload["internships"]]


def _merge(existing: InternshipRecord, incoming: InternshipRecord) -> InternshipRecord:
    data = existing.model_dump()
    incoming_data = incoming.model_dump()
    changed = False

    for field, new_value in incoming_data.items():
        old_value = data[field]
        if field == "required_skills":
            merged_skills = list(dict.fromkeys(old_value + new_value))
            if merged_skills != old_value:
                data[field] = merged_skills
                changed = True
        elif field == "quality_notes":
            notes = str(old_value).strip()
            new_notes = str(new_value).strip()
            if new_notes and new_notes not in notes:
                data[field] = f"{notes}; {new_notes}".strip("; ")
                changed = True
        elif field == "quality_status" and new_value == "Review" and old_value != "Review":
            data[field] = new_value
            changed = True
        elif str(old_value).strip().lower() in _MISSING_VALUES and str(new_value).strip().lower() not in _MISSING_VALUES:
            data[field] = new_value
            changed = True

    if changed:
        data["last_updated"] = incoming.last_updated
    return InternshipRecord.model_validate(data)


def export_to_json(
    records: List[InternshipRecord],
    output_path: str | Path = "internships.json",
) -> JsonExportResult:
    """Upsert current records into a JSON file while preserving existing listings."""
    path = Path(output_path)
    existing = _load_existing(path)
    url_index: Dict[str, int] = {}
    fingerprint_index: Dict[str, int] = {}

    for index, record in enumerate(existing):
        if record.normalized_url:
            url_index[record.normalized_url] = index
        fingerprint_index[record.secondary_key] = index

    added = 0
    updated = 0
    skipped_duplicates = 0
    for record in records:
        normalized_url = record.normalized_url
        fingerprint = record.secondary_key
        match_index = url_index.get(normalized_url) if normalized_url else None
        if match_index is None:
            match_index = fingerprint_index.get(fingerprint)

        if match_index is None:
            match_index = len(existing)
            existing.append(record)
            added += 1
        else:
            merged = _merge(existing[match_index], record)
            if merged != existing[match_index]:
                existing[match_index] = merged
                updated += 1
            else:
                skipped_duplicates += 1

        if normalized_url:
            url_index[normalized_url] = match_index
        fingerprint_index[fingerprint] = match_index

    payload = {
        "updated_at": now_iso(),
        "total": len(existing),
        "internships": [record.model_dump(mode="json") for record in existing],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return JsonExportResult(
        file_path=path,
        total_rows=len(existing),
        added=added,
        updated=updated,
        skipped_duplicates=skipped_duplicates,
    )
