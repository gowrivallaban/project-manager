from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import case, func, select

from app.core.config import get_config
from app.core.deps import DB, AdminUser, CurrentUser
from app.models.project import Project, RagHistory
from app.services.audit import compute_diff, record_audit, snapshot
from app.schemas.project import (
    ProjectCreate,
    ProjectOut,
    ProjectSummary,
    ProjectUpdate,
)

router = APIRouter(prefix="/projects", tags=["projects"])

_AUDIT_FIELDS = [
    "name", "description", "rag_status", "start_date", "go_live_date",
    "pm_name", "pm_employee_id", "tpm_name", "tpm_employee_id",
    "tech_lead_name", "tech_lead_employee_id", "testing_lead_name",
    "testing_lead_employee_id", "jira_initiatives",
]


def _get_project_or_404(db, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


def _rag_sort_expr():
    """Order RAG by YAML list position (worst first) rather than alphabetically."""
    cfg = get_config()
    whens = {s.value: idx for idx, s in enumerate(cfg.rag_statuses)}
    return case(whens, value=Project.rag_status, else_=len(whens))


@router.get("", response_model=list[ProjectSummary])
def list_projects(
    _: CurrentUser,
    db: DB,
    search: Optional[str] = None,
    rag_status: Optional[str] = None,
    sort: Literal["created_at", "go_live_date", "rag_status"] = "created_at",
    order: Literal["asc", "desc"] = "desc",
) -> list[ProjectSummary]:
    stmt = select(Project)
    if search:
        stmt = stmt.where(Project.name.ilike(f"%{search}%"))
    if rag_status:
        stmt = stmt.where(Project.rag_status == rag_status)

    if sort == "rag_status":
        sort_col = _rag_sort_expr()
    elif sort == "go_live_date":
        sort_col = Project.go_live_date
    else:
        sort_col = Project.created_at

    stmt = stmt.order_by(sort_col.desc() if order == "desc" else sort_col.asc())
    projects = db.scalars(stmt).all()
    return [ProjectSummary.model_validate(p) for p in projects]


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(body: ProjectCreate, admin: AdminUser, db: DB) -> ProjectOut:
    data = body.model_dump()
    data["jira_initiatives"] = [i.model_dump() for i in body.jira_initiatives]
    project = Project(**data, created_by=admin.id, updated_by=admin.id)
    db.add(project)
    db.flush()  # assign id

    # First RAG entry (old_status NULL) so the trend chart starts at creation.
    db.add(
        RagHistory(
            project_id=project.id,
            old_status=None,
            new_status=project.rag_status,
            changed_by=admin.id,
            changed_by_username=admin.username,
        )
    )
    record_audit(
        db,
        actor=admin,
        action="create",
        entity_type="project",
        entity_id=project.id,
        entity_label=project.name,
        project_id=project.id,
        changes={"snapshot": snapshot(project, _AUDIT_FIELDS)},
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, _: CurrentUser, db: DB) -> ProjectOut:
    return ProjectOut.model_validate(_get_project_or_404(db, project_id))


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, body: ProjectUpdate, admin: AdminUser, db: DB) -> ProjectOut:
    project = _get_project_or_404(db, project_id)
    changes = body.model_dump(exclude_unset=True)
    if "jira_initiatives" in changes and changes["jira_initiatives"] is not None:
        changes["jira_initiatives"] = [
            i if isinstance(i, dict) else i.model_dump()
            for i in changes["jira_initiatives"]
        ]

    before = snapshot(project, _AUDIT_FIELDS)
    old_rag = project.rag_status
    for field, value in changes.items():
        setattr(project, field, value)
    project.updated_by = admin.id
    after = snapshot(project, _AUDIT_FIELDS)
    diff = compute_diff(before, after)

    # Record a RAG history row whenever the status actually changed.
    if project.rag_status != old_rag:
        db.add(
            RagHistory(
                project_id=project.id,
                old_status=old_rag,
                new_status=project.rag_status,
                changed_by=admin.id,
                changed_by_username=admin.username,
                changed_at=datetime.now(timezone.utc),
            )
        )

    if diff:
        record_audit(
            db,
            actor=admin,
            action="update",
            entity_type="project",
            entity_id=project.id,
            entity_label=project.name,
            project_id=project.id,
            changes=diff,
        )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, admin: AdminUser, db: DB) -> None:
    project = _get_project_or_404(db, project_id)
    label = project.name
    record_audit(
        db,
        actor=admin,
        action="delete",
        entity_type="project",
        entity_id=project.id,
        entity_label=label,
        project_id=None,  # project row is going away; keep the audit row
        changes={"snapshot": snapshot(project, _AUDIT_FIELDS)},
    )
    db.delete(project)
    db.commit()
