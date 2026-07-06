from fastapi import APIRouter, HTTPException

from app.core.deps import DB, CurrentUser
from app.models.project import Project
from app.schemas.progress import ProjectProgress
from app.services.progress import compute_progress

router = APIRouter(prefix="/projects/{project_id}", tags=["progress"])


@router.get("/progress", response_model=ProjectProgress)
def project_progress(project_id: int, _: CurrentUser, db: DB) -> ProjectProgress:
    if db.get(Project, project_id) is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return compute_progress(db, project_id)
