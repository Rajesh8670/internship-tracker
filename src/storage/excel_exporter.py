"""Excel exporter with URL + fingerprint deduplication, upsert, and AutoFilter."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.models import (
    InternshipRecord,
    SearchLink,
    SourceRunStats,
    make_secondary_fingerprint,
    normalize_url,
    now_iso,
)

logger = logging.getLogger("internship_portal.excel")

INTERNSHIP_COLUMNS: List[Tuple[str, int]] = [
    ("Record Key", 18),
    ("Internship Title", 38),
    ("Company Name", 24),
    ("Location", 24),
    ("Work Mode", 14),
    ("Stipend", 22),
    ("Paid / Unpaid", 13),
    ("Duration", 16),
    ("Required Skills", 34),
    ("Eligibility Criteria", 28),
    ("Application Deadline", 18),
    ("Posted Date", 14),
    ("Application URL", 44),
    ("Source Platform", 22),
    ("Quality Status", 14),
    ("Quality Notes", 30),
    ("Date Collected", 14),
    ("Last Updated", 18),
]

_MISSING_VALUES = {"", "not specified", "unknown", "n/a", "none"}

_HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
_HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
_ALT_FILL = PatternFill(start_color="F5F8FC", end_color="F5F8FC", fill_type="solid")
_REVIEW_FILL = PatternFill(start_color="FFF4E5", end_color="FFF4E5", fill_type="solid")
_LINK_FONT = Font(color="0563C1", underline="single")
_CENTER = Alignment(vertical="center", horizontal="left", wrap_text=True)


@dataclass
class ExportResult:
    file_path: Path
    total_rows: int
    added: int
    updated: int
    skipped_duplicates: int


def _is_empty_val(value: object) -> bool:
    if value is None:
        return True
    return str(value).strip().lower() in _MISSING_VALUES


def _merge_skills(existing_str: str, incoming: List[str]) -> str:
    merged: List[str] = []
    seen = set()
    for s in [x.strip() for x in existing_str.split(",") if x.strip()]:
        if s.lower() not in _MISSING_VALUES and s.lower() not in seen:
            merged.append(s)
            seen.add(s.lower())
    for s in incoming:
        sc = s.strip()
        if sc and sc.lower() not in _MISSING_VALUES and sc.lower() not in seen:
            merged.append(sc)
            seen.add(sc.lower())
    return ", ".join(merged) if merged else "Not specified"


def _row_from_record(rec: InternshipRecord) -> Dict[str, str]:
    return {
        "Record Key": rec.record_key,
        "Internship Title": rec.title,
        "Company Name": rec.company,
        "Location": rec.location,
        "Work Mode": rec.work_mode,
        "Stipend": rec.stipend,
        "Paid / Unpaid": rec.is_paid,
        "Duration": rec.duration,
        "Required Skills": rec.skills_str,
        "Eligibility Criteria": rec.eligibility,
        "Application Deadline": rec.deadline,
        "Posted Date": rec.posted_date,
        "Application URL": rec.application_url,
        "Source Platform": rec.source_platform,
        "Quality Status": rec.quality_status,
        "Quality Notes": rec.quality_notes,
        "Date Collected": rec.date_collected,
        "Last Updated": rec.last_updated,
    }


def _load_existing_rows(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    try:
        wb = load_workbook(path, data_only=False)
    except Exception as exc:
        logger.warning("Could not load existing %s (%s); starting fresh workbook.", path, exc)
        return []

    if "Internships" not in wb.sheetnames:
        return []
    ws = wb["Internships"]
    rows_iter = ws.iter_rows(values_only=False)
    header_cells = next(rows_iter, None)
    if not header_cells:
        return []
    headers = [str(c.value).strip() if c.value is not None else "" for c in header_cells]
    existing: List[Dict[str, str]] = []
    for row_cells in rows_iter:
        if all(c.value is None or str(c.value).strip() == "" for c in row_cells):
            continue
        row_dict: Dict[str, str] = {}
        for idx, col_name in enumerate(headers):
            if not col_name or idx >= len(row_cells):
                continue
            cell = row_cells[idx]
            val = cell.hyperlink.target if (col_name == "Application URL" and cell.hyperlink and cell.hyperlink.target) else cell.value
            row_dict[col_name] = "" if val is None else str(val).strip()
        if row_dict.get("Internship Title") or row_dict.get("Application URL"):
            existing.append(row_dict)
    return existing


def _load_existing_run_summary(path: Path) -> List[List[object]]:
    if not path.exists():
        return []
    try:
        wb = load_workbook(path, data_only=True)
        if "Run Summary" not in wb.sheetnames:
            return []
        ws = wb["Run Summary"]
        rows = list(ws.iter_rows(values_only=True))
        # Skip header row, keep last 100 entries for clean history
        return [list(r) for r in rows[1:] if any(v is not None for v in r)][-100:]
    except Exception:
        return []


def _load_existing_search_links(path: Path) -> List[SearchLink]:
    if not path.exists():
        return []
    try:
        wb = load_workbook(path, data_only=False)
        if "Search Links" not in wb.sheetnames:
            return []
        ws = wb["Search Links"]
        rows_iter = ws.iter_rows(min_row=2, values_only=False)
        links: List[SearchLink] = []
        for row_cells in rows_iter:
            if len(row_cells) < 4 or not row_cells[0].value:
                continue
            url_cell = row_cells[3]
            url = url_cell.hyperlink.target if (url_cell.hyperlink and url_cell.hyperlink.target) else str(url_cell.value or "")
            links.append(
                SearchLink(
                    platform=str(row_cells[0].value or ""),
                    role=str(row_cells[1].value or ""),
                    location=str(row_cells[2].value or ""),
                    url=url,
                    notes=str(row_cells[4].value or "") if len(row_cells) >= 5 else "",
                )
            )
        return links
    except Exception:
        return []


def _upsert_row(existing: Dict[str, str], incoming: InternshipRecord) -> bool:
    """Update existing row dict in-place with newly discovered non-empty fields."""
    changed = False
    new_data = _row_from_record(incoming)

    for col, _ in INTERNSHIP_COLUMNS:
        if col in {"Record Key", "Date Collected", "Last Updated"}:
            continue
        if col == "Required Skills":
            merged = _merge_skills(existing.get(col, ""), incoming.required_skills)
            if merged != existing.get(col, ""):
                existing[col] = merged
                changed = True
            continue
        if col == "Quality Notes":
            notes_existing = existing.get(col, "").strip()
            notes_new = new_data.get(col, "").strip()
            if notes_new and notes_new not in notes_existing:
                existing[col] = f"{notes_existing}; {notes_new}".strip("; ")
                changed = True
            continue
        old_val = existing.get(col, "")
        new_val = new_data.get(col, "")
        # Fill missing values, or update Quality Status if upgraded to Review
        if _is_empty_val(old_val) and not _is_empty_val(new_val):
            existing[col] = new_val
            changed = True
        elif col == "Quality Status" and new_val == "Review" and old_val != "Review":
            existing[col] = new_val
            changed = True
        elif col in {"Stipend", "Application Deadline"} and not _is_empty_val(new_val) and old_val != new_val:
            # Prefer specific numeric stipend over generic "Paid (amount undisclosed)"
            if "undisclosed" in old_val.lower() and "undisclosed" not in new_val.lower():
                existing[col] = new_val
                changed = True

    if changed:
        existing["Last Updated"] = now_iso()
    return changed


def export_to_excel(
    records: List[InternshipRecord],
    output_path: str | Path = "internships.xlsx",
    *,
    search_links: Optional[List[SearchLink]] = None,
    run_stats: Optional[List[SourceRunStats]] = None,
) -> ExportResult:
    """Upsert internships into internships.xlsx preserving old rows and deduplicating."""
    path = Path(output_path)
    existing_rows = _load_existing_rows(path)
    prior_summary = _load_existing_run_summary(path)
    effective_links = search_links if search_links else _load_existing_search_links(path)

    url_index: Dict[str, int] = {}
    fp_index: Dict[str, int] = {}

    for idx, row in enumerate(existing_rows):
        norm_u = normalize_url(row.get("Application URL", ""))
        if norm_u:
            url_index[norm_u] = idx
        fp = make_secondary_fingerprint(
            row.get("Company Name", ""),
            row.get("Internship Title", ""),
            row.get("Location", ""),
        )
        fp_index[fp] = idx

    added = 0
    updated = 0
    skipped_duplicates = 0

    for rec in records:
        norm_u = rec.normalized_url
        fp = rec.secondary_key
        match_idx: Optional[int] = None

        if norm_u and norm_u in url_index:
            match_idx = url_index[norm_u]
        elif fp in fp_index:
            match_idx = fp_index[fp]

        if match_idx is not None:
            if _upsert_row(existing_rows[match_idx], rec):
                updated += 1
            else:
                skipped_duplicates += 1
            # Keep indices pointing at matched row
            if norm_u:
                url_index[norm_u] = match_idx
            fp_index[fp] = match_idx
        else:
            row_dict = _row_from_record(rec)
            new_idx = len(existing_rows)
            existing_rows.append(row_dict)
            if norm_u:
                url_index[norm_u] = new_idx
            fp_index[fp] = new_idx
            added += 1

    # Sort newest posted/collected first for easy browsing
    existing_rows.sort(
        key=lambda r: (r.get("Posted Date") or r.get("Date Collected") or "", r.get("Date Collected") or ""),
        reverse=True,
    )

    wb = Workbook()

    # ----- Sheet 1: Internships -----
    ws = wb.active
    ws.title = "Internships"
    headers = [c[0] for c in INTERNSHIP_COLUMNS]
    ws.append(headers)
    ws.row_dimensions[1].height = 24
    for col_idx, (_, width) in enumerate(INTERNSHIP_COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    url_col_idx = headers.index("Application URL") + 1
    status_col_idx = headers.index("Quality Status") + 1

    for row_idx, row_dict in enumerate(existing_rows, start=2):
        ws.append([row_dict.get(col, "") for col in headers])
        is_review = row_dict.get("Quality Status") == "Review"
        row_fill = _REVIEW_FILL if is_review else (_ALT_FILL if row_idx % 2 == 0 else None)
        for col_idx in range(1, len(headers) + 1):
            c = ws.cell(row=row_idx, column=col_idx)
            c.alignment = _CENTER
            if row_fill:
                c.fill = row_fill
        # Clickable hyperlink on Application URL
        app_url = row_dict.get("Application URL", "").strip()
        if app_url.startswith(("http://", "https://")):
            link_cell = ws.cell(row=row_idx, column=url_col_idx)
            link_cell.hyperlink = app_url
            link_cell.font = _LINK_FONT
        if is_review:
            ws.cell(row=row_idx, column=status_col_idx).font = Font(bold=True, color="9C4221")

    ws.freeze_panes = "A2"
    last_col = get_column_letter(len(headers))
    ws.auto_filter.ref = f"A1:{last_col}{max(1, len(existing_rows) + 1)}"

    # ----- Sheet 2: Search Links (authorized link-only platforms) -----
    ws_links = wb.create_sheet("Search Links")
    link_headers = [("Platform", 18), ("Role", 24), ("Location", 18), ("Search URL", 58), ("Notes", 44)]
    ws_links.append([h[0] for h in link_headers])
    ws_links.row_dimensions[1].height = 22
    for col_idx, (_, width) in enumerate(link_headers, start=1):
        c = ws_links.cell(row=1, column=col_idx)
        c.fill = _HEADER_FILL
        c.font = _HEADER_FONT
        c.alignment = Alignment(vertical="center", horizontal="center")
        ws_links.column_dimensions[get_column_letter(col_idx)].width = width

    for row_idx, sl in enumerate(effective_links, start=2):
        ws_links.append([sl.platform, sl.role, sl.location, sl.url, sl.notes])
        url_cell = ws_links.cell(row=row_idx, column=4)
        if sl.url.startswith(("http://", "https://")):
            url_cell.hyperlink = sl.url
            url_cell.font = _LINK_FONT
        if row_idx % 2 == 0:
            for ci in range(1, 6):
                ws_links.cell(row=row_idx, column=ci).fill = _ALT_FILL

    ws_links.freeze_panes = "A2"
    ws_links.auto_filter.ref = f"A1:E{max(1, len(effective_links) + 1)}"

    # ----- Sheet 3: Run Summary -----
    ws_sum = wb.create_sheet("Run Summary")
    sum_headers = [
        ("Timestamp", 18),
        ("Source", 18),
        ("Status", 12),
        ("Raw Fetched", 12),
        ("Internships Kept", 16),
        ("Rejected (Non-Intern)", 20),
        ("Rejected (Scam/Spam)", 20),
        ("Duration (s)", 12),
        ("Error / Notes", 50),
    ]
    ws_sum.append([h[0] for h in sum_headers])
    ws_sum.row_dimensions[1].height = 22
    for col_idx, (_, width) in enumerate(sum_headers, start=1):
        c = ws_sum.cell(row=1, column=col_idx)
        c.fill = _HEADER_FILL
        c.font = _HEADER_FONT
        c.alignment = Alignment(vertical="center", horizontal="center")
        ws_sum.column_dimensions[get_column_letter(col_idx)].width = width

    for old_r in prior_summary:
        ws_sum.append(old_r)
    for st in run_stats or []:
        ws_sum.append([
            st.timestamp,
            st.source,
            st.status,
            st.raw_fetched,
            st.internships_kept,
            st.rejected_non_intern,
            st.rejected_scam,
            st.duration_sec,
            st.error,
        ])

    ws_sum.freeze_panes = "A2"
    total_sum_rows = 1 + len(prior_summary) + len(run_stats or [])
    ws_sum.auto_filter.ref = f"A1:I{max(1, total_sum_rows)}"

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    logger.info(
        "Saved %s — total=%d added=%d updated=%d unchanged_dupes=%d",
        path,
        len(existing_rows),
        added,
        updated,
        skipped_duplicates,
    )
    return ExportResult(
        file_path=path,
        total_rows=len(existing_rows),
        added=added,
        updated=updated,
        skipped_duplicates=skipped_duplicates,
    )
