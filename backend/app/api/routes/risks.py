from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import DB, AdminUser, CurrentUser
from app.models.impacted_application import ImpactedApplication
from app.models.project import Project
from app.models.risk import RiskBlocker
from app.services.audit import compute_diff, record_audit, snapshot
from app.schemas.risk import RiskCreate, RiskOut, RiskUpdate

router = APIRouter(prefix="/projects/{project_id}/risks", tags=["risks"])

_FIELDS = [
    "kind", "title", "details", "due_date",
    "assigned_to_name", "assigned_to_employee_id", "status", "severity",
]


def _project_or_404(db, project_id: int) -> Project:
    p = db.get(Project, project_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


def _risk_or_404(db, project_id: int, risk_id: int) -> RiskBlocker:
    r = db.get(RiskBlocker, risk_id)
    if r is None or r.project_id != project_id:
        raise HTTPException(status_code=404, detail="Risk/blocker not found")
    return r


def _resolve_apps(db, project_id: int, ids: list[int]) -> list[ImpactedApplication]:
    if not ids:
        return []
    apps = db.scalars(
        select(ImpactedApplication).where(
            ImpactedApplication.id.in_(ids),
            ImpactedApplication.project_id == project_id,
        )
    ).all()
    found = {a.id for a in apps}
    missing = set(ids) - found
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"impacted_application_ids {sorted(missing)} not found in this project",
        )
    return list(apps)


@router.get("", response_model=list[RiskOut])
def list_risks(project_id: int, _: CurrentUser, db: DB) -> list[RiskOut]:
    _project_or_404(db, project_id)
    rows = db.scalars(
        select(RiskBlocker).where(RiskBlocker.project_id == project_id).order_by(RiskBlocker.id)
    ).all()
    return [RiskOut.model_validate(r) for r in rows]


@router.post("", response_model=RiskOut, status_code=status.HTTP_201_CREATED)
def create_risk(project_id: int, body: RiskCreate, admin: AdminUser, db: DB) -> RiskOut:
    _project_or_404(db, project_id)
    data = body.model_dump(exclude={"impacted_application_ids"})
    r = RiskBlocker(project_id=project_id, **data)
    r.impacted_applications = _resolve_apps(db, project_id, body.impacted_application_ids)
    db.add(r)
    db.flush()
    record_audit(
        db, actor=admin, action="create", entity_type="risk", entity_id=r.id,
        entity_label=r.title, project_id=project_id,
        changes={
            "snapshot": snapshot(r, _FIELDS),
            "impacted_application_ids": body.impacted_application_ids,
        },
    )
    db.commit()
    db.refresh(r)
    return RiskOut.model_validate(r)


@router.patch("/{risk_id}", response_model=RiskOut)
def update_risk(
    project_id: int, risk_id: int, body: RiskUpdate, admin: AdminUser, db: DB
) -> RiskOut:
    r = _risk_or_404(db, project_id, risk_id)
    changes = body.model_dump(exclude_unset=True)
    app_ids = changes.pop("impacted_application_ids", None)

    before = snapshot(r, _FIELDS)
    for f, v in changes.items():
        setattr(r, f, v)
    diff = compute_diff(before, snapshot(r, _FIELDS))

    if app_ids is not None:
        old_ids = sorted(a.id for a in r.impacted_applications)
        r.impacted_applications = _resolve_apps(db, project_id, app_ids)
        if sorted(app_ids) != old_ids:
            diff["impacted_application_ids"] = {"old": old_ids, "new": sorted(app_ids)}

    if diff:
        record_audit(
            db, actor=admin, action="update", entity_type="risk", entity_id=r.id,
            entity_label=r.title, project_id=project_id, changes=diff,
        )
    db.commit()
    db.refresh(r)
    return RiskOut.model_validate(r)


@router.delete("/{risk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_risk(project_id: int, risk_id: int, admin: AdminUser, db: DB) -> None:
    r = _risk_or_404(db, project_id, risk_id)
    record_audit(
        db, actor=admin, action="delete", entity_type="risk", entity_id=r.id,
        entity_label=r.title, project_id=project_id,
        changes={"snapshot": snapshot(r, _FIELDS)},
    )
    db.delete(r)
    db.commit()
