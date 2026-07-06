"""Single source of truth for what each section 'contains'.

gather(section, project_id, db) returns a plain dict shared by the Excel
exporter, the PDF exporter, and the executive-summary API — so all three stay
consistent.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.impacted_application import ImpactedApplication
from app.models.meeting import Meeting, MeetingActionItem
from app.models.milestone import Milestone
from app.models.project import Deliverable, Project, RagHistory
from app.models.risk import RiskBlocker
from app.models.status import StatusUpdate
from app.services.progress import compute_progress

SECTIONS = [
    "overview",
    "impacted_applications",
    "meetings",
    "solution_intents",
    "risks",
    "milestones",
    "status_log",
    "audit",
    "executive",
]


def _project(db: Session, project_id: int) -> Project:
    p = db.get(Project, project_id)
    if p is None:
        raise ValueError("Project not found")
    return p


def _duration_minutes(m: Meeting) -> int:
    s = m.start_time.hour * 60 + m.start_time.minute
    e = m.end_time.hour * 60 + m.end_time.minute
    return e - s


def gather(section: str, project_id: int, db: Session) -> dict[str, Any]:
    project = _project(db, project_id)

    if section == "overview":
        deliverables = db.scalars(
            select(Deliverable).where(Deliverable.project_id == project_id)
        ).all()
        return {
            "project": project,
            "rows": [
                {
                    "Field": k,
                    "Value": v,
                }
                for k, v in {
                    "Name": project.name,
                    "Description": project.description or "",
                    "RAG status": project.rag_status,
                    "Start date": project.start_date,
                    "Go-live date": project.go_live_date,
                    "PM": f"{project.pm_name or ''} ({project.pm_employee_id or ''})",
                    "TPM": f"{project.tpm_name or ''} ({project.tpm_employee_id or ''})",
                    "Tech Lead": f"{project.tech_lead_name or ''} ({project.tech_lead_employee_id or ''})",
                    "Testing Lead": f"{project.testing_lead_name or ''} ({project.testing_lead_employee_id or ''})",
                }.items()
            ],
            "deliverables": [
                {"Type": d.kind, "Title": d.title, "Jira": d.jira_key or "", "Status": d.status}
                for d in deliverables
            ],
        }

    if section == "impacted_applications":
        rows = db.scalars(
            select(ImpactedApplication).where(ImpactedApplication.project_id == project_id)
        ).all()
        return {
            "project": project,
            "rows": [
                {
                    "Product": r.product_name,
                    "SEAL ID": r.seal_id,
                    "Product Owner": f"{r.product_owner_name or ''} ({r.product_owner_employee_id or ''})",
                    "Tech Lead": f"{r.tech_lead_name or ''} ({r.tech_lead_employee_id or ''})",
                    "Architect Lead": f"{r.architect_lead_name or ''} ({r.architect_lead_employee_id or ''})",
                }
                for r in rows
            ],
        }

    if section == "meetings":
        rows = db.scalars(select(Meeting).where(Meeting.project_id == project_id)).all()
        return {
            "project": project,
            "rows": [
                {
                    "Meeting": m.title,
                    "Frequency": m.frequency,
                    "From": m.start_time.strftime("%H:%M"),
                    "To": m.end_time.strftime("%H:%M"),
                    "Duration (min)": _duration_minutes(m),
                    "Action items": len(m.action_items),
                }
                for m in rows
            ],
        }

    if section == "risks":
        rows = db.scalars(select(RiskBlocker).where(RiskBlocker.project_id == project_id)).all()
        return {
            "project": project,
            "rows": [
                {
                    "Kind": r.kind,
                    "Title": r.title,
                    "Severity": r.severity or "",
                    "Status": r.status,
                    "Due": r.due_date,
                    "Assignee": f"{r.assigned_to_name or ''} ({r.assigned_to_employee_id or ''})",
                    "Impacted apps": ", ".join(a.seal_id for a in r.impacted_applications),
                }
                for r in rows
            ],
        }

    if section == "milestones":
        rows = db.scalars(
            select(Milestone)
            .where(Milestone.project_id == project_id)
            .order_by(Milestone.sort_order, Milestone.due_date)
        ).all()
        return {
            "project": project,
            "rows": [
                {
                    "Milestone": m.title,
                    "Start": m.start_date,
                    "Due": m.due_date,
                    "Status": m.status,
                }
                for m in rows
            ],
        }

    if section in ("status_log", "solution_intents"):
        notes = db.scalars(
            select(StatusUpdate)
            .where(StatusUpdate.project_id == project_id)
            .order_by(StatusUpdate.created_at.desc())
        ).all()
        return {
            "project": project,
            "rows": [
                {
                    "Date": n.created_at.strftime("%Y-%m-%d %H:%M"),
                    "Author": n.author_name or "",
                    "RAG": n.rag_status or "",
                    "Note": n.note,
                }
                for n in notes
            ],
        }

    if section == "audit":
        rows = db.scalars(
            select(AuditLog)
            .where(AuditLog.project_id == project_id)
            .order_by(AuditLog.created_at.desc())
            .limit(500)
        ).all()
        return {
            "project": project,
            "rows": [
                {
                    "When": r.created_at.strftime("%Y-%m-%d %H:%M"),
                    "Actor": (r.actor_username or "") + (" (AI)" if r.via_ai else ""),
                    "Action": r.action,
                    "Entity": r.entity_type,
                    "Label": r.entity_label or "",
                }
                for r in rows
            ],
        }

    if section == "executive":
        return gather_executive(project_id, db)

    raise ValueError(f"Unknown section: {section}")


def gather_executive(project_id: int, db: Session) -> dict[str, Any]:
    """The full snapshot used by the Executive Updates page + its exports."""
    project = _project(db, project_id)
    progress = compute_progress(db, project_id)

    milestones = db.scalars(
        select(Milestone)
        .where(Milestone.project_id == project_id)
        .order_by(Milestone.due_date)
    ).all()
    risks = db.scalars(
        select(RiskBlocker).where(RiskBlocker.project_id == project_id)
    ).all()
    meetings = db.scalars(select(Meeting).where(Meeting.project_id == project_id)).all()
    apps = db.scalars(
        select(ImpactedApplication).where(ImpactedApplication.project_id == project_id)
    ).all()
    rag_history = db.scalars(
        select(RagHistory)
        .where(RagHistory.project_id == project_id)
        .order_by(RagHistory.changed_at)
    ).all()
    overdue_items = db.execute(
        select(MeetingActionItem, Meeting.title)
        .join(Meeting, MeetingActionItem.meeting_id == Meeting.id)
        .where(
            Meeting.project_id == project_id,
            MeetingActionItem.due_date.is_not(None),
            MeetingActionItem.due_date < date.today(),
            MeetingActionItem.status != "done",
        )
    ).all()

    open_risks = [r for r in risks if r.status not in ("closed", "mitigated")]

    return {
        "project": project,
        "generated_snapshot": {
            "name": project.name,
            "rag_status": project.rag_status,
            "go_live_date": project.go_live_date.isoformat() if project.go_live_date else None,
            "completion_percent": progress.percent,
            "completion_source": progress.source,
        },
        "completion": {
            "percent": progress.percent,
            "source": progress.source,
            "items": [
                {"title": i.title, "percent": i.percent, "source": i.source}
                for i in progress.items
            ],
        },
        "rag_trend": [
            {"changed_at": h.changed_at.isoformat(), "status": h.new_status}
            for h in rag_history
        ],
        "risks_summary": {
            "open": len(open_risks),
            "total": len(risks),
            "by_status": _count_by(risks, "status"),
            "by_severity": _count_by([r for r in risks if r.severity], "severity"),
        },
        "milestones": [
            {
                "title": m.title,
                "start_date": m.start_date.isoformat() if m.start_date else None,
                "due_date": m.due_date.isoformat(),
                "status": m.status,
            }
            for m in milestones
        ],
        "meetings_count": len(meetings),
        "impacted_apps": [{"product_name": a.product_name, "seal_id": a.seal_id} for a in apps],
        "overdue_action_items": [
            {
                "description": it.description,
                "meeting": title,
                "due_date": it.due_date.isoformat() if it.due_date else None,
            }
            for it, title in overdue_items
        ],
    }


def _count_by(rows: list, attr: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for r in rows:
        key = getattr(r, attr)
        counts[key] = counts.get(key, 0) + 1
    return counts
