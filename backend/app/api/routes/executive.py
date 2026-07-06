from fastapi import APIRouter, HTTPException

from app.core.deps import DB, CurrentUser
from app.models.project import Project
from app.services.exports.data import gather_executive

router = APIRouter(prefix="/projects/{project_id}", tags=["executive"])


@router.get("/executive-summary")
def executive_summary(project_id: int, _: CurrentUser, db: DB) -> dict:
    """Aggregated JSON powering the Executive Updates dashboard (charts + tables)."""
    if db.get(Project, project_id) is None:
        raise HTTPException(status_code=404, detail="Project not found")
    ex = gather_executive(project_id, db)
    ex.pop("project", None)  # ORM object — not JSON-serializable, and redundant
    return ex
