"""Generic CRUD router factory for simple project-scoped sub-resources.

Handles list/create/patch/delete against /projects/{project_id}/<collection>,
wiring audit rows for every mutation. Resources with special behavior
(meetings' nested action items, risks' M2M links, status auto-snapshot) are
hand-written instead.

NOTE: intentionally NO `from __future__ import annotations` — FastAPI must see
the real create/update schema classes as parameter annotations to build the
request-body parsers. Stringified annotations would resolve against this
module's globals (where the closure vars don't exist) and silently fall back to
query params, yielding spurious 422s.
"""

from typing import Callable, Optional, Sequence, Type

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select

from app.core.deps import DB, AdminUser, CurrentUser
from app.models.project import Project
from app.services.audit import compute_diff, record_audit, snapshot


def make_project_child_router(
    *,
    prefix_collection: str,
    tags: list[str],
    model: Type,
    out_schema: Type[BaseModel],
    create_schema: Type[BaseModel],
    update_schema: Type[BaseModel],
    entity_type: str,
    audit_fields: Sequence[str],
    label_fn: Callable[[object], str],
    order_by: Optional[Sequence] = None,
    not_found: str = "Item not found",
) -> APIRouter:
    router = APIRouter(
        prefix=f"/projects/{{project_id}}/{prefix_collection}", tags=tags
    )

    def _project_or_404(db, project_id: int) -> Project:
        p = db.get(Project, project_id)
        if p is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return p

    def _row_or_404(db, project_id: int, row_id: int):
        row = db.get(model, row_id)
        if row is None or row.project_id != project_id:
            raise HTTPException(status_code=404, detail=not_found)
        return row

    @router.get("", response_model=list[out_schema])
    def list_rows(project_id: int, _: CurrentUser, db: DB):
        _project_or_404(db, project_id)
        stmt = select(model).where(model.project_id == project_id)
        if order_by is not None:
            stmt = stmt.order_by(*order_by)
        else:
            stmt = stmt.order_by(model.id)
        return [out_schema.model_validate(r) for r in db.scalars(stmt).all()]

    @router.post("", response_model=out_schema, status_code=status.HTTP_201_CREATED)
    def create_row(project_id: int, body: create_schema, admin: AdminUser, db: DB):  # type: ignore[valid-type]
        _project_or_404(db, project_id)
        row = model(project_id=project_id, **body.model_dump())
        db.add(row)
        try:
            db.flush()
        except Exception:
            db.rollback()
            raise HTTPException(status_code=409, detail="Conflicts with an existing entry")
        record_audit(
            db, actor=admin, action="create", entity_type=entity_type, entity_id=row.id,
            entity_label=label_fn(row), project_id=project_id,
            changes={"snapshot": snapshot(row, audit_fields)},
        )
        db.commit()
        db.refresh(row)
        return out_schema.model_validate(row)

    @router.patch("/{row_id}", response_model=out_schema)
    def update_row(project_id: int, row_id: int, body: update_schema, admin: AdminUser, db: DB):  # type: ignore[valid-type]
        row = _row_or_404(db, project_id, row_id)
        before = snapshot(row, audit_fields)
        for field, value in body.model_dump(exclude_unset=True).items():
            setattr(row, field, value)
        diff = compute_diff(before, snapshot(row, audit_fields))
        if diff:
            record_audit(
                db, actor=admin, action="update", entity_type=entity_type, entity_id=row.id,
                entity_label=label_fn(row), project_id=project_id, changes=diff,
            )
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise HTTPException(status_code=409, detail="Conflicts with an existing entry")
        db.refresh(row)
        return out_schema.model_validate(row)

    @router.delete("/{row_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_row(project_id: int, row_id: int, admin: AdminUser, db: DB):
        row = _row_or_404(db, project_id, row_id)
        record_audit(
            db, actor=admin, action="delete", entity_type=entity_type, entity_id=row.id,
            entity_label=label_fn(row), project_id=project_id,
            changes={"snapshot": snapshot(row, audit_fields)},
        )
        db.delete(row)
        db.commit()

    return router
