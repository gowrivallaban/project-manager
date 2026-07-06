from datetime import date

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import DB, CurrentUser
from app.models.project import Project
from app.services.exports.data import SECTIONS
from app.services.exports.excel import section_workbook
from app.services.exports.pdf import section_pdf

router = APIRouter(prefix="/projects/{project_id}", tags=["exports"])

_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _slug(name: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in name).strip("-").lower() or "project"


@router.get("/export/{section}")
def export_section(
    project_id: int,
    section: str,
    _: CurrentUser,
    db: DB,
    format: str = Query(..., pattern="^(pdf|excel)$"),
) -> Response:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    if section not in SECTIONS:
        raise HTTPException(status_code=404, detail=f"Unknown section: {section}")

    stamp = date.today().isoformat()
    base = f"{_slug(project.name)}-{section}-{stamp}"

    if format == "excel":
        content = section_workbook(section, project_id, db)
        return Response(
            content=content,
            media_type=_XLSX,
            headers={"Content-Disposition": f'attachment; filename="{base}.xlsx"'},
        )
    content = section_pdf(section, project_id, db)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{base}.pdf"'},
    )
