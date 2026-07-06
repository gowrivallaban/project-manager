"""Explicit, service-layer audit logging.

Every mutating endpoint calls record_audit() so we capture the acting user
(request context) and a field-level diff. Audit rows are written in the SAME
transaction as the change they describe, so they're atomic with it.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Iterable, Optional

from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.user import User

JSONABLE = (str, int, float, bool, type(None))


def _jsonable(value: Any) -> Any:
    """Coerce a value into something JSONB-safe for the diff/snapshot."""
    if isinstance(value, JSONABLE):
        return value
    if isinstance(value, (dt.date, dt.datetime, dt.time)):
        return value.isoformat()
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    return str(value)


def snapshot(obj: Any, fields: Iterable[str]) -> dict:
    """Plain, JSON-safe dict of the named ORM attributes."""
    return {f: _jsonable(getattr(obj, f, None)) for f in fields}


def compute_diff(before: dict, after: dict) -> dict:
    """{field: {"old": x, "new": y}} for changed fields only."""
    diff: dict[str, dict] = {}
    for key in before.keys() | after.keys():
        old, new = before.get(key), after.get(key)
        if old != new:
            diff[key] = {"old": old, "new": new}
    return diff


def record_audit(
    db: Session,
    *,
    actor: Optional[User],
    action: str,
    entity_type: str,
    entity_id: Optional[int],
    entity_label: Optional[str] = None,
    project_id: Optional[int] = None,
    changes: Optional[dict] = None,
    via_ai: bool = False,
) -> AuditLog:
    """Add an audit row to the current session (caller commits)."""
    entry = AuditLog(
        project_id=project_id,
        entity_type=entity_type,
        entity_id=entity_id,
        entity_label=entity_label,
        action=action,
        changes=changes or {},
        actor_id=actor.id if actor else None,
        actor_username=actor.username if actor else None,
        via_ai=via_ai,
    )
    db.add(entry)
    return entry
