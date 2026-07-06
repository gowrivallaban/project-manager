from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import DB, AdminUser, CurrentUser
from app.models.project import Project, RagHistory
from app.models.status import StatusUpdate
from app.services.audit import record_audit
from app.schemas.status import RagHistoryOut, StatusUpdateCreate, StatusUpdateOut

router = APIRouter(prefix="/projects/{project_id}", tags=["status"])


def _project_or_404(db, project_id: int) -> Project:
    p = db.get(Project, project_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


@router.get("/status-updates", response_model=list[StatusUpdateOut])
def list_status_updates(project_id: int, _: CurrentUser, db: DB) -> list[StatusUpdateOut]:
    _project_or_404(db, project_id)
    rows = db.scalars(
        select(StatusUpdate)
        .where(StatusUpdate.project_id == project_id)
        .order_by(StatusUpdate.created_at.desc())
    ).all()
    return [StatusUpdateOut.model_validate(r) for r in rows]


@router.post(
    "/status-updates", response_model=StatusUpdateOut, status_code=status.HTTP_201_CREATED
)
def create_status_update(
    project_id: int, body: StatusUpdateCreate, admin: AdminUser, db: DB
) -> StatusUpdateOut:
    project = _project_or_404(db, project_id)
    entry = StatusUpdate(
        project_id=project_id,
        author_id=admin.id,
        author_name=admin.full_name or admin.username,
        note=body.note,
        rag_status=project.rag_status,  # snapshot current RAG
    )
    db.add(entry)
    db.flush()
    record_audit(
        db, actor=admin, action="create", entity_type="status_update", entity_id=entry.id,
        entity_label=body.note[:80], project_id=project_id,
        changes={"snapshot": {"note": body.note, "rag_status": project.rag_status}},
    )
    db.commit()
    db.refresh(entry)
    return StatusUpdateOut.model_validate(entry)


@router.get("/rag-history", response_model=list[RagHistoryOut])
def rag_history(project_id: int, _: CurrentUser, db: DB) -> list[RagHistoryOut]:
    _project_or_404(db, project_id)
    rows = db.scalars(
        select(RagHistory)
        .where(RagHistory.project_id == project_id)
        .order_by(RagHistory.changed_at)
    ).all()
    return [RagHistoryOut.model_validate(r) for r in rows]
