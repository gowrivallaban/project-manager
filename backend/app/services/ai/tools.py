"""Neutral tool schemas + service-layer executors for the AI assistant.

Read tools run immediately inside the agent loop (all users). Write tools are
admin-only and NEVER execute inside the loop — the loop emits a pending action
and stops; execution happens only after explicit human confirmation, and every
such write is audited with ``via_ai=True``.
"""

from __future__ import annotations

import json
from datetime import date, datetime, time
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.meeting import Meeting, MeetingActionItem
from app.models.milestone import Milestone
from app.models.project import Deliverable, Project, RagHistory
from app.models.impacted_application import ImpactedApplication
from app.models.risk import RiskBlocker
from app.models.status import StatusUpdate
from app.models.user import User
from app.services import audit as audit_service
from app.services.exports.data import gather_executive
from app.services.progress import compute_progress, invalidate_project

# ── Tool schemas (JSON-Schema subset all three providers accept) ──────────────

READ_TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_projects",
        "description": "List all projects with id, name, RAG status, go-live date and PM.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "get_project",
        "description": "Get full detail for one project by id or by exact/partial name.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer", "description": "Project id (preferred)."},
                "name": {"type": "string", "description": "Project name if id unknown."},
            },
            "required": [],
        },
    },
    {
        "name": "get_project_progress",
        "description": "Get the live work-completion percentage and per-deliverable breakdown.",
        "parameters": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
        },
    },
    {
        "name": "get_risks_blockers",
        "description": "List risks and blockers for a project, optionally filtered by status.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "status": {"type": "string", "description": "Optional status filter, e.g. open."},
            },
            "required": ["project_id"],
        },
    },
    {
        "name": "get_overdue_items",
        "description": "List overdue risks/blockers and overdue meeting action items for a project.",
        "parameters": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
        },
    },
    {
        "name": "get_meetings",
        "description": "List a project's meetings with cadence and times.",
        "parameters": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
        },
    },
    {
        "name": "get_milestones",
        "description": "List a project's milestones with due dates and status.",
        "parameters": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
        },
    },
    {
        "name": "get_impacted_applications",
        "description": "List impacted applications (products + SEAL IDs) for a project.",
        "parameters": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
        },
    },
    {
        "name": "get_rag_history",
        "description": "Get the RAG status change history (trend) for a project.",
        "parameters": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
        },
    },
    {
        "name": "get_executive_summary",
        "description": "Get the aggregated executive summary (completion, risks, milestones, overdue).",
        "parameters": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
        },
    },
]

WRITE_TOOLS: list[dict[str, Any]] = [
    {
        "name": "create_risk",
        "description": "Create a risk or blocker on a project.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "kind": {"type": "string", "description": "risk, blocker or issue."},
                "title": {"type": "string"},
                "details": {"type": "string"},
                "due_date": {"type": "string", "description": "YYYY-MM-DD."},
                "assigned_to_name": {"type": "string"},
                "assigned_to_employee_id": {"type": "string"},
                "severity": {"type": "string", "description": "e.g. low, medium, high."},
            },
            "required": ["project_id", "title"],
        },
    },
    {
        "name": "update_rag_status",
        "description": "Change a project's RAG status (red, amber or green).",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "rag_status": {"type": "string", "description": "red, amber or green."},
            },
            "required": ["project_id", "rag_status"],
        },
    },
    {
        "name": "add_status_update",
        "description": "Add a PM status note to a project's status log.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "note": {"type": "string"},
            },
            "required": ["project_id", "note"],
        },
    },
    {
        "name": "create_action_item",
        "description": "Add an action item to a meeting.",
        "parameters": {
            "type": "object",
            "properties": {
                "meeting_id": {"type": "integer"},
                "description": {"type": "string"},
                "owner_name": {"type": "string"},
                "owner_employee_id": {"type": "string"},
                "due_date": {"type": "string", "description": "YYYY-MM-DD."},
            },
            "required": ["meeting_id", "description"],
        },
    },
]

WRITE_TOOL_NAMES = {t["name"] for t in WRITE_TOOLS}


def tool_schemas(is_admin: bool, write_enabled: bool) -> list[dict[str, Any]]:
    """Tools offered to the model. Write tools appear only for admins when the
    YAML master switch is on — a viewer never even sees them."""
    tools = list(READ_TOOLS)
    if is_admin and write_enabled:
        tools += WRITE_TOOLS
    return tools


# ── Serialization helpers ────────────────────────────────────────────────────

def _json(value: Any) -> str:
    def default(o: Any) -> Any:
        if isinstance(o, (date, datetime, time)):
            return o.isoformat()
        return str(o)

    return json.dumps(value, default=default)


def _parse_date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


# ── Read executor ────────────────────────────────────────────────────────────

def _resolve_project(db: Session, args: dict[str, Any]) -> Project | None:
    pid = args.get("project_id")
    if pid is not None:
        return db.get(Project, int(pid))
    name = args.get("name")
    if name:
        return db.scalar(
            select(Project).where(Project.name.ilike(f"%{name}%")).limit(1)
        )
    return None


def execute_read(db: Session, name: str, args: dict[str, Any]) -> str:
    if name == "list_projects":
        rows = db.scalars(select(Project).order_by(Project.name)).all()
        return _json(
            [
                {
                    "id": p.id,
                    "name": p.name,
                    "rag_status": p.rag_status,
                    "go_live_date": p.go_live_date,
                    "pm_name": p.pm_name,
                }
                for p in rows
            ]
        )

    if name == "get_project":
        p = _resolve_project(db, args)
        if p is None:
            return _json({"error": "Project not found"})
        return _json(
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "rag_status": p.rag_status,
                "start_date": p.start_date,
                "go_live_date": p.go_live_date,
                "pm_name": p.pm_name,
                "tpm_name": p.tpm_name,
                "tech_lead_name": p.tech_lead_name,
                "testing_lead_name": p.testing_lead_name,
                "jira_initiatives": p.jira_initiatives,
            }
        )

    p = _resolve_project(db, args)
    if p is None:
        return _json({"error": "Project not found"})
    pid = p.id

    if name == "get_project_progress":
        prog = compute_progress(db, pid)
        return _json(
            {
                "percent": prog.percent,
                "source": prog.source,
                "items": [
                    {"title": i.title, "percent": i.percent, "source": i.source}
                    for i in prog.items
                ],
            }
        )

    if name == "get_risks_blockers":
        stmt = select(RiskBlocker).where(RiskBlocker.project_id == pid)
        if args.get("status"):
            stmt = stmt.where(RiskBlocker.status == args["status"])
        rows = db.scalars(stmt).all()
        return _json(
            [
                {
                    "id": r.id,
                    "kind": r.kind,
                    "title": r.title,
                    "status": r.status,
                    "severity": r.severity,
                    "due_date": r.due_date,
                    "assigned_to_name": r.assigned_to_name,
                }
                for r in rows
            ]
        )

    if name == "get_overdue_items":
        today = date.today()
        risks = db.scalars(
            select(RiskBlocker).where(
                RiskBlocker.project_id == pid,
                RiskBlocker.due_date < today,
                RiskBlocker.status != "closed",
            )
        ).all()
        items = db.scalars(
            select(MeetingActionItem)
            .join(Meeting)
            .where(
                Meeting.project_id == pid,
                MeetingActionItem.due_date < today,
                MeetingActionItem.status != "done",
            )
        ).all()
        return _json(
            {
                "overdue_risks": [
                    {"title": r.title, "due_date": r.due_date, "assigned_to_name": r.assigned_to_name}
                    for r in risks
                ],
                "overdue_action_items": [
                    {"description": i.description, "due_date": i.due_date, "owner_name": i.owner_name}
                    for i in items
                ],
            }
        )

    if name == "get_meetings":
        rows = db.scalars(select(Meeting).where(Meeting.project_id == pid)).all()
        return _json(
            [
                {
                    "id": m.id,
                    "title": m.title,
                    "frequency": m.frequency,
                    "start_time": m.start_time,
                    "end_time": m.end_time,
                }
                for m in rows
            ]
        )

    if name == "get_milestones":
        rows = db.scalars(
            select(Milestone).where(Milestone.project_id == pid).order_by(Milestone.sort_order)
        ).all()
        return _json(
            [
                {"title": m.title, "due_date": m.due_date, "status": m.status, "start_date": m.start_date}
                for m in rows
            ]
        )

    if name == "get_impacted_applications":
        rows = db.scalars(
            select(ImpactedApplication).where(ImpactedApplication.project_id == pid)
        ).all()
        return _json(
            [{"product_name": a.product_name, "seal_id": a.seal_id} for a in rows]
        )

    if name == "get_rag_history":
        rows = db.scalars(
            select(RagHistory)
            .where(RagHistory.project_id == pid)
            .order_by(RagHistory.changed_at)
        ).all()
        return _json(
            [
                {"old_status": h.old_status, "new_status": h.new_status, "changed_at": h.changed_at}
                for h in rows
            ]
        )

    if name == "get_executive_summary":
        ex = gather_executive(pid, db)
        ex.pop("project", None)
        return _json(ex)

    return _json({"error": f"Unknown read tool: {name}"})


# ── Write executor (post-confirmation only; caller commits) ──────────────────

def describe_action(name: str, args: dict[str, Any]) -> str:
    """Human-readable one-liner rendered on the confirmation card."""
    if name == "create_risk":
        return f"Create {args.get('kind', 'risk')} “{args.get('title')}” on project {args.get('project_id')}"
    if name == "update_rag_status":
        return f"Set project {args.get('project_id')} RAG status to {args.get('rag_status')}"
    if name == "add_status_update":
        return f"Add a status note to project {args.get('project_id')}"
    if name == "create_action_item":
        return f"Add action item “{args.get('description')}” to meeting {args.get('meeting_id')}"
    return f"{name}({args})"


def execute_write(db: Session, actor: User, name: str, args: dict[str, Any]) -> str:
    """Execute a confirmed write. Adds an audit row with via_ai=True. Caller commits."""
    if name == "create_risk":
        pid = int(args["project_id"])
        if db.get(Project, pid) is None:
            return _json({"error": "Project not found"})
        risk = RiskBlocker(
            project_id=pid,
            kind=args.get("kind", "risk"),
            title=args["title"],
            details=args.get("details"),
            due_date=_parse_date(args.get("due_date")),
            assigned_to_name=args.get("assigned_to_name"),
            assigned_to_employee_id=args.get("assigned_to_employee_id"),
            status=args.get("status", "open"),
            severity=args.get("severity"),
        )
        db.add(risk)
        db.flush()
        audit_service.record_audit(
            db,
            actor=actor,
            action="create",
            entity_type="risk",
            entity_id=risk.id,
            entity_label=risk.title,
            project_id=pid,
            changes={"snapshot": audit_service.snapshot(risk, ["kind", "title", "status", "severity", "due_date"])},
            via_ai=True,
        )
        return _json({"ok": True, "id": risk.id, "title": risk.title})

    if name == "update_rag_status":
        pid = int(args["project_id"])
        project = db.get(Project, pid)
        if project is None:
            return _json({"error": "Project not found"})
        old = project.rag_status
        new = args["rag_status"]
        project.rag_status = new
        db.add(
            RagHistory(
                project_id=pid,
                old_status=old,
                new_status=new,
                changed_by=actor.id,
                changed_by_username=actor.username,
            )
        )
        invalidate_project(pid)
        audit_service.record_audit(
            db,
            actor=actor,
            action="update",
            entity_type="project",
            entity_id=pid,
            entity_label=project.name,
            project_id=pid,
            changes={"rag_status": {"old": old, "new": new}},
            via_ai=True,
        )
        return _json({"ok": True, "old": old, "new": new})

    if name == "add_status_update":
        pid = int(args["project_id"])
        project = db.get(Project, pid)
        if project is None:
            return _json({"error": "Project not found"})
        note = StatusUpdate(
            project_id=pid,
            author_id=actor.id,
            author_name=actor.full_name or actor.username,
            note=args["note"],
            rag_status=project.rag_status,
        )
        db.add(note)
        db.flush()
        audit_service.record_audit(
            db,
            actor=actor,
            action="create",
            entity_type="status_update",
            entity_id=note.id,
            entity_label=project.name,
            project_id=pid,
            changes={"snapshot": {"note": note.note, "rag_status": note.rag_status}},
            via_ai=True,
        )
        return _json({"ok": True, "id": note.id})

    if name == "create_action_item":
        mid = int(args["meeting_id"])
        meeting = db.get(Meeting, mid)
        if meeting is None:
            return _json({"error": "Meeting not found"})
        item = MeetingActionItem(
            meeting_id=mid,
            description=args["description"],
            owner_name=args.get("owner_name"),
            owner_employee_id=args.get("owner_employee_id"),
            due_date=_parse_date(args.get("due_date")),
            status=args.get("status", "open"),
        )
        db.add(item)
        db.flush()
        audit_service.record_audit(
            db,
            actor=actor,
            action="create",
            entity_type="action_item",
            entity_id=item.id,
            entity_label=item.description[:80],
            project_id=meeting.project_id,
            changes={"snapshot": {"description": item.description, "due_date": item.due_date}},
            via_ai=True,
        )
        return _json({"ok": True, "id": item.id})

    return _json({"error": f"Unknown write tool: {name}"})
