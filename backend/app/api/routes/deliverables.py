from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import DB, AdminUser, CurrentUser
from app.models.project import Deliverable, Project
from app.services.audit import compute_diff, record_audit, snapshot
from app.services.progress import invalidate_project
from app.schemas.deliverable import DeliverableCreate, DeliverableOut, DeliverableUpdate

router = APIRouter(prefix="/projects/{project_id}/deliverables", tags=["deliverables"])

_FIELDS = ["kind", "title", "description", "jira_key", "status", "percent_complete", "sort_order"]


def _project_or_404(db, project_id: int) -> Project:
    p = db.get(Project, project_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


def _deliverable_or_404(db, project_id: int, deliverable_id: int) -> Deliverable:
    d = db.get(Deliverable, deliverable_id)
    if d is None or d.project_id != project_id:
        raise HTTPException(status_code=404, detail="Deliverable not found")
    return d


@router.get("", response_model=list[DeliverableOut])
def list_deliverables(project_id: int, _: CurrentUser, db: DB) -> list[DeliverableOut]:
    _project_or_404(db, project_id)
    rows = db.scalars(
        select(Deliverable)
        .where(Deliverable.project_id == project_id)
        .order_by(Deliverable.sort_order, Deliverable.id)
    ).all()
    return [DeliverableOut.model_validate(r) for r in rows]


@router.post("", response_model=DeliverableOut, status_code=status.HTTP_201_CREATED)
def create_deliverable(
    project_id: int, body: DeliverableCreate, admin: AdminUser, db: DB
) -> DeliverableOut:
    _project_or_404(db, project_id)
    d = Deliverable(project_id=project_id, **body.model_dump())
    db.add(d)
    db.flush()
    record_audit(
        db, actor=admin, action="create", entity_type="deliverable", entity_id=d.id,
        entity_label=d.title, project_id=project_id,
        changes={"snapshot": snapshot(d, _FIELDS)},
    )
    db.commit()
    invalidate_project(project_id)
    db.refresh(d)
    return DeliverableOut.model_validate(d)


@router.patch("/{deliverable_id}", response_model=DeliverableOut)
def update_deliverable(
    project_id: int, deliverable_id: int, body: DeliverableUpdate, admin: AdminUser, db: DB
) -> DeliverableOut:
    d = _deliverable_or_404(db, project_id, deliverable_id)
    before = snapshot(d, _FIELDS)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(d, field, value)
    diff = compute_diff(before, snapshot(d, _FIELDS))
    if diff:
        record_audit(
            db, actor=admin, action="update", entity_type="deliverable", entity_id=d.id,
            entity_label=d.title, project_id=project_id, changes=diff,
        )
    db.commit()
    invalidate_project(project_id)
    db.refresh(d)
    return DeliverableOut.model_validate(d)


@router.delete("/{deliverable_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_deliverable(
    project_id: int, deliverable_id: int, admin: AdminUser, db: DB
) -> None:
    d = _deliverable_or_404(db, project_id, deliverable_id)
    record_audit(
        db, actor=admin, action="delete", entity_type="deliverable", entity_id=d.id,
        entity_label=d.title, project_id=project_id,
        changes={"snapshot": snapshot(d, _FIELDS)},
    )
    db.delete(d)
    db.commit()
    invalidate_project(project_id)
