"""Excel export via openpyxl. Per-section = one sheet; executive = multi-sheet
workbook with native charts."""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet
from sqlalchemy.orm import Session

from app.services.exports.data import gather, gather_executive

_HEADER_FILL = PatternFill("solid", fgColor="1668DC")
_HEADER_FONT = Font(bold=True, color="FFFFFF")


def _write_table(ws: Worksheet, rows: list[dict], start_row: int = 1) -> int:
    if not rows:
        ws.cell(row=start_row, column=1, value="(no data)")
        return start_row + 1
    headers = list(rows[0].keys())
    for c, h in enumerate(headers, start=1):
        cell = ws.cell(row=start_row, column=c, value=h)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
    for r, row in enumerate(rows, start=start_row + 1):
        for c, h in enumerate(headers, start=1):
            val = row[h]
            ws.cell(row=r, column=c, value=val if val is not None else "")
    # Auto-ish column widths.
    for c, h in enumerate(headers, start=1):
        width = max(len(str(h)), *(len(str(row[h])) for row in rows)) + 2
        ws.column_dimensions[get_column_letter(c)].width = min(width, 60)
    return start_row + 1 + len(rows)


def section_workbook(section: str, project_id: int, db: Session) -> bytes:
    if section == "executive":
        return executive_workbook(project_id, db)
    data = gather(section, project_id, db)
    wb = Workbook()
    ws = wb.active
    ws.title = section[:31]
    next_row = _write_table(ws, data.get("rows", []))
    # Overview also carries deliverables.
    if section == "overview" and data.get("deliverables"):
        ws2 = wb.create_sheet("deliverables")
        _write_table(ws2, data["deliverables"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def executive_workbook(project_id: int, db: Session) -> bytes:
    ex = gather_executive(project_id, db)
    wb = Workbook()

    summary = wb.active
    summary.title = "Summary"
    snap = ex["generated_snapshot"]
    _write_table(
        summary,
        [
            {"Field": "Project", "Value": snap["name"]},
            {"Field": "RAG status", "Value": snap["rag_status"]},
            {"Field": "Go-live date", "Value": snap["go_live_date"] or ""},
            {"Field": "Completion %", "Value": snap["completion_percent"]},
            {"Field": "Completion source", "Value": snap["completion_source"]},
            {"Field": "Open risks", "Value": ex["risks_summary"]["open"]},
            {"Field": "Meetings", "Value": ex["meetings_count"]},
            {"Field": "Overdue action items", "Value": len(ex["overdue_action_items"])},
        ],
    )

    comp = wb.create_sheet("Completion")
    items = ex["completion"]["items"]
    if items:
        end = _write_table(comp, [{"Item": i["title"], "%": i["percent"]} for i in items])
        chart = BarChart()
        chart.title = "Completion by deliverable"
        chart.type = "bar"
        data_ref = Reference(comp, min_col=2, min_row=1, max_row=end - 1)
        cats = Reference(comp, min_col=1, min_row=2, max_row=end - 1)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats)
        comp.add_chart(chart, "D2")

    ms = wb.create_sheet("Milestones")
    _write_table(
        ms,
        [
            {"Milestone": m["title"], "Start": m["start_date"] or "", "Due": m["due_date"], "Status": m["status"]}
            for m in ex["milestones"]
        ]
        or [{"Milestone": "", "Start": "", "Due": "", "Status": ""}],
    )

    risks = wb.create_sheet("Risks")
    _write_table(
        risks,
        [{"Status": k, "Count": v} for k, v in ex["risks_summary"]["by_status"].items()]
        or [{"Status": "", "Count": ""}],
    )

    apps = wb.create_sheet("Impacted Apps")
    _write_table(
        apps,
        [{"Product": a["product_name"], "SEAL ID": a["seal_id"]} for a in ex["impacted_apps"]]
        or [{"Product": "", "SEAL ID": ""}],
    )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
