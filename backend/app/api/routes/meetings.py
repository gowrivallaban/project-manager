from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import DB, AdminUser, CurrentUser
from app.models.meeting import Meeting, MeetingActionItem
from app.models.project import Project
from app.services.audit import compute_diff, record_audit, snapshot
from app.schemas.meeting import (
    ActionItemCreate,
    ActionItemOut,
    ActionItemUpdate,
    MeetingCreate,
    MeetingOut,
    MeetingUpdate,
    OverdueActionItemOut,
)

router = APIRouter(tags=["meetings"])

_MEETING_FIELDS = ["title", "notes", "frequency", "start_time", "end_time", "meeting_link"]
_ITEM_FIELDS = ["description", "owner_name", "owner_employee_id", "due_date", "status"]
_DONE = "done"


def _project_or_404(db, project_id: int) -> Project:
    p = db.get(Project, project_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


def _meeting_or_404(db, project_id: int, meeting_id: int) -> Meeting:
    m = db.get(Meeting, meeting_id)
    if m is None or m.project_id != project_id:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return m


def _item_or_404(db, meeting_id: int, item_id: int) -> MeetingActionItem:
    it = db.get(MeetingActionItem, item_id)
    if it is None or it.meeting_id != meeting_id:
        raise HTTPException(status_code=404, detail="Action item not found")
    return it


# ── Meetings ─────────────────────────────────────────────────────────────────
@router.get("/projects/{project_id}/meetings", response_model=list[MeetingOut])
def list_meetings(project_id: int, _: CurrentUser, db: DB) -> list[MeetingOut]:
    _project_or_404(db, project_id)
    rows = db.scalars(
        select(Meeting).where(Meeting.project_id == project_id).order_by(Meeting.title)
    ).all()
    return [MeetingOut.model_validate(r) for r in rows]


@router.post(
    "/projects/{project_id}/meetings",
    response_model=MeetingOut,
    status_code=status.HTTP_201_CREATED,
)
def create_meeting(project_id: int, body: MeetingCreate, admin: AdminUser, db: DB) -> MeetingOut:
    _project_or_404(db, project_id)
    m = Meeting(project_id=project_id, **body.model_dump())
    db.add(m)
    db.flush()
    record_audit(
        db, actor=admin, action="create", entity_type="meeting", entity_id=m.id,
        entity_label=m.title, project_id=project_id,
        changes={"snapshot": snapshot(m, _MEETING_FIELDS)},
    )
    db.commit()
    db.refresh(m)
    return MeetingOut.model_validate(m)


@router.patch("/projects/{project_id}/meetings/{meeting_id}", response_model=MeetingOut)
def update_meeting(
    project_id: int, meeting_id: int, body: MeetingUpdate, admin: AdminUser, db: DB
) -> MeetingOut:
    m = _meeting_or_404(db, project_id, meeting_id)
    changes = body.model_dump(exclude_unset=True)
    before = snapshot(m, _MEETING_FIELDS)
    for f, v in changes.items():
        setattr(m, f, v)
    # Enforce end > start after applying partial updates.
    if m.end_time <= m.start_time:
        raise HTTPException(status_code=422, detail="end_time must be after start_time")
    diff = compute_diff(before, snapshot(m, _MEETING_FIELDS))
    if diff:
        record_audit(
            db, actor=admin, action="update", entity_type="meeting", entity_id=m.id,
            entity_label=m.title, project_id=project_id, changes=diff,
        )
    db.commit()
    db.refresh(m)
    return MeetingOut.model_validate(m)


@router.delete(
    "/projects/{project_id}/meetings/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_meeting(project_id: int, meeting_id: int, admin: AdminUser, db: DB) -> None:
    m = _meeting_or_404(db, project_id, meeting_id)
    record_audit(
        db, actor=admin, action="delete", entity_type="meeting", entity_id=m.id,
        entity_label=m.title, project_id=project_id,
        changes={"snapshot": snapshot(m, _MEETING_FIELDS)},
    )
    db.delete(m)
    db.commit()


# ── Action items (nested) ────────────────────────────────────────────────────
@router.get(
    "/projects/{project_id}/meetings/{meeting_id}/action-items",
    response_model=list[ActionItemOut],
)
def list_action_items(
    project_id: int, meeting_id: int, _: CurrentUser, db: DB
) -> list[ActionItemOut]:
    _meeting_or_404(db, project_id, meeting_id)
    rows = db.scalars(
        select(MeetingActionItem)
        .where(MeetingActionItem.meeting_id == meeting_id)
        .order_by(MeetingActionItem.due_date.is_(None), MeetingActionItem.due_date)
    ).all()
    return [ActionItemOut.model_validate(r) for r in rows]


@router.post(
    "/projects/{project_id}/meetings/{meeting_id}/action-items",
    response_model=ActionItemOut,
    status_code=status.HTTP_201_CREATED,
)
def create_action_item(
    project_id: int, meeting_id: int, body: ActionItemCreate, admin: AdminUser, db: DB
) -> ActionItemOut:
    m = _meeting_or_404(db, project_id, meeting_id)
    it = MeetingActionItem(meeting_id=meeting_id, **body.model_dump())
    db.add(it)
    db.flush()
    record_audit(
        db, actor=admin, action="create", entity_type="action_item", entity_id=it.id,
        entity_label=it.description[:80], project_id=project_id,
        changes={"snapshot": snapshot(it, _ITEM_FIELDS), "meeting": m.title},
    )
    db.commit()
    db.refresh(it)
    return ActionItemOut.model_validate(it)


@router.patch(
    "/projects/{project_id}/meetings/{meeting_id}/action-items/{item_id}",
    response_model=ActionItemOut,
)
def update_action_item(
    project_id: int,
    meeting_id: int,
    item_id: int,
    body: ActionItemUpdate,
    admin: AdminUser,
    db: DB,
) -> ActionItemOut:
    _meeting_or_404(db, project_id, meeting_id)
    it = _item_or_404(db, meeting_id, item_id)
    before = snapshot(it, _ITEM_FIELDS)
    for f, v in body.model_dump(exclude_unset=True).items():
        setattr(it, f, v)
    diff = compute_diff(before, snapshot(it, _ITEM_FIELDS))
    if diff:
        record_audit(
            db, actor=admin, action="update", entity_type="action_item", entity_id=it.id,
            entity_label=it.description[:80], project_id=project_id, changes=diff,
        )
    db.commit()
    db.refresh(it)
    return ActionItemOut.model_validate(it)


@router.delete(
    "/projects/{project_id}/meetings/{meeting_id}/action-items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_action_item(
    project_id: int, meeting_id: int, item_id: int, admin: AdminUser, db: DB
) -> None:
    _meeting_or_404(db, project_id, meeting_id)
    it = _item_or_404(db, meeting_id, item_id)
    record_audit(
        db, actor=admin, action="delete", entity_type="action_item", entity_id=it.id,
        entity_label=it.description[:80], project_id=project_id,
        changes={"snapshot": snapshot(it, _ITEM_FIELDS)},
    )
    db.delete(it)
    db.commit()


# ── Cross-meeting overdue rollup (surfaces on the Risks page) ─────────────────
@router.get(
    "/projects/{project_id}/action-items", response_model=list[OverdueActionItemOut]
)
def project_action_items(
    project_id: int, _: CurrentUser, db: DB, overdue: bool = False
) -> list[OverdueActionItemOut]:
    _project_or_404(db, project_id)
    stmt = (
        select(MeetingActionItem, Meeting.title)
        .join(Meeting, MeetingActionItem.meeting_id == Meeting.id)
        .where(Meeting.project_id == project_id)
    )
    if overdue:
        stmt = stmt.where(
            MeetingActionItem.due_date.is_not(None),
            MeetingActionItem.due_date < date.today(),
            MeetingActionItem.status != _DONE,
        )
    stmt = stmt.order_by(MeetingActionItem.due_date)
    result = []
    for item, meeting_title in db.execute(stmt).all():
        out = OverdueActionItemOut.model_validate(
            {**{f: getattr(item, f) for f in _ITEM_FIELDS},
             "id": item.id, "meeting_id": item.meeting_id, "meeting_title": meeting_title}
        )
        result.append(out)
    return result
