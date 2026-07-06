from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app.core.deps import DB, CurrentUser
from app.models.audit import AuditLog
from app.models.project import Project
from app.schemas.audit import AuditLogOut

router = APIRouter(prefix="/projects/{project_id}", tags=["audit"])


@router.get("/audit", response_model=list[AuditLogOut])
def project_audit(
    project_id: int,
    _: CurrentUser,
    db: DB,
    entity_type: Optional[str] = None,
    limit: int = Query(default=200, le=1000),
    offset: int = 0,
) -> list[AuditLogOut]:
    if db.get(Project, project_id) is None:
        raise HTTPException(status_code=404, detail="Project not found")
    stmt = select(AuditLog).where(AuditLog.project_id == project_id)
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type)
    stmt = stmt.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
    return [AuditLogOut.model_validate(r) for r in db.scalars(stmt).all()]
