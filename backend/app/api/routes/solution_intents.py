from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import DB, AdminUser, CurrentUser
from app.models.impacted_application import ImpactedApplication
from app.models.project import Project
from app.models.solution_intent import SolutionIntent
from app.services.audit import compute_diff, record_audit, snapshot
from app.schemas.solution_intent import (
    SolutionIntentCreate,
    SolutionIntentOut,
    SolutionIntentUpdate,
)

router = APIRouter(prefix="/projects/{project_id}/solution-intents", tags=["solution-intents"])

_FIELDS = [
    "impacted_application_id", "version", "api_spec_links", "kafka_spec_links",
    "api_names", "kafka_event_names", "notes",
]


def _project_or_404(db, project_id: int) -> Project:
    p = db.get(Project, project_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


def _intent_or_404(db, project_id: int, intent_id: int) -> SolutionIntent:
    si = db.get(SolutionIntent, intent_id)
    if si is None or si.project_id != project_id:
        raise HTTPException(status_code=404, detail="Solution intent not found")
    return si


def _dump_links(body_dict: dict) -> dict:
    for k in ("api_spec_links", "kafka_spec_links"):
        if k in body_dict and body_dict[k] is not None:
            body_dict[k] = [
                link if isinstance(link, dict) else link.model_dump() for link in body_dict[k]
            ]
    return body_dict


@router.get("", response_model=list[SolutionIntentOut])
def list_intents(project_id: int, _: CurrentUser, db: DB) -> list[SolutionIntentOut]:
    _project_or_404(db, project_id)
    rows = db.scalars(
        select(SolutionIntent)
        .where(SolutionIntent.project_id == project_id)
        .order_by(SolutionIntent.impacted_application_id, SolutionIntent.version)
    ).all()
    return [SolutionIntentOut.model_validate(r) for r in rows]


@router.post("", response_model=SolutionIntentOut, status_code=status.HTTP_201_CREATED)
def create_intent(
    project_id: int, body: SolutionIntentCreate, admin: AdminUser, db: DB
) -> SolutionIntentOut:
    _project_or_404(db, project_id)
    # The app must belong to this project.
    app = db.get(ImpactedApplication, body.impacted_application_id)
    if app is None or app.project_id != project_id:
        raise HTTPException(
            status_code=422, detail="impacted_application_id not found in this project"
        )
    data = _dump_links(body.model_dump())
    si = SolutionIntent(project_id=project_id, **data)
    db.add(si)
    try:
        db.flush()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="A solution intent with this version already exists for the app"
        )
    record_audit(
        db, actor=admin, action="create", entity_type="solution_intent", entity_id=si.id,
        entity_label=f"{app.product_name} v{si.version}", project_id=project_id,
        changes={"snapshot": snapshot(si, _FIELDS)},
    )
    db.commit()
    db.refresh(si)
    return SolutionIntentOut.model_validate(si)


@router.patch("/{intent_id}", response_model=SolutionIntentOut)
def update_intent(
    project_id: int, intent_id: int, body: SolutionIntentUpdate, admin: AdminUser, db: DB
) -> SolutionIntentOut:
    si = _intent_or_404(db, project_id, intent_id)
    before = snapshot(si, _FIELDS)
    changes = _dump_links(body.model_dump(exclude_unset=True))
    for f, v in changes.items():
        setattr(si, f, v)
    diff = compute_diff(before, snapshot(si, _FIELDS))
    if diff:
        record_audit(
            db, actor=admin, action="update", entity_type="solution_intent", entity_id=si.id,
            entity_label=f"intent {si.id} v{si.version}", project_id=project_id, changes=diff,
        )
    db.commit()
    db.refresh(si)
    return SolutionIntentOut.model_validate(si)


@router.delete("/{intent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_intent(project_id: int, intent_id: int, admin: AdminUser, db: DB) -> None:
    si = _intent_or_404(db, project_id, intent_id)
    record_audit(
        db, actor=admin, action="delete", entity_type="solution_intent", entity_id=si.id,
        entity_label=f"intent {si.id} v{si.version}", project_id=project_id,
        changes={"snapshot": snapshot(si, _FIELDS)},
    )
    db.delete(si)
    db.commit()
