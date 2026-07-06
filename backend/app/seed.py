"""Idempotent demo-data seeder.

Run inside the backend container:  python -m app.seed

Creates a viewer account plus three projects across the RAG spectrum with
deliverables, impacted apps, meetings (incl. an overdue action item), risks
linked to apps, milestones, RAG history for the trend chart, and a solution
intent. Safe to run repeatedly — it skips anything already present by name.
"""

from __future__ import annotations

import logging
from datetime import date, time, timedelta

from sqlalchemy import select

from app.core.database import get_session_factory
from app.core.security import hash_password
from app.models.impacted_application import ImpactedApplication
from app.models.meeting import Meeting, MeetingActionItem
from app.models.milestone import Milestone
from app.models.project import Deliverable, Project, RagHistory
from app.models.risk import RiskBlocker
from app.models.solution_intent import SolutionIntent
from app.models.status import StatusUpdate
from app.models.user import User

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("portal.seed")

TODAY = date.today()


def _get_or_create_user(db, username: str, role: str, full_name: str, employee_id: str) -> User:
    user = db.scalar(select(User).where(User.username == username))
    if user:
        return user
    user = User(
        username=username,
        email=f"{username}@localhost",
        full_name=full_name,
        employee_id=employee_id,
        role=role,
        hashed_password=hash_password("change-me-now"),
        must_change_password=True,
    )
    db.add(user)
    db.flush()
    logger.info("Created %s user '%s' (password: change-me-now)", role, username)
    return user


def _seed_project(db, admin: User, spec: dict) -> None:
    if db.scalar(select(Project).where(Project.name == spec["name"])):
        logger.info("Project %r already exists — skipping", spec["name"])
        return

    project = Project(
        name=spec["name"],
        description=spec["description"],
        jira_initiatives=spec.get("jira_initiatives", []),
        pm_name=spec["pm"][0],
        pm_employee_id=spec["pm"][1],
        tpm_name=spec["tpm"][0],
        tpm_employee_id=spec["tpm"][1],
        tech_lead_name=spec["tech_lead"][0],
        tech_lead_employee_id=spec["tech_lead"][1],
        testing_lead_name=spec["testing_lead"][0],
        testing_lead_employee_id=spec["testing_lead"][1],
        start_date=spec["start_date"],
        go_live_date=spec["go_live_date"],
        rag_status=spec["rag_status"],
        created_by=admin.id,
        updated_by=admin.id,
    )
    db.add(project)
    db.flush()

    # RAG history — start red, land on the project's current status (trend line).
    prior = None
    for status in spec["rag_trail"]:
        db.add(
            RagHistory(
                project_id=project.id,
                old_status=prior,
                new_status=status,
                changed_by=admin.id,
                changed_by_username=admin.username,
            )
        )
        prior = status

    for i, (kind, title, status, pct, jira_key) in enumerate(spec["deliverables"]):
        db.add(
            Deliverable(
                project_id=project.id,
                kind=kind,
                title=title,
                status=status,
                percent_complete=pct,
                jira_key=jira_key,
                sort_order=i,
            )
        )

    apps: list[ImpactedApplication] = []
    for product, seal in spec["apps"]:
        app = ImpactedApplication(
            project_id=project.id,
            product_name=product,
            seal_id=seal,
            product_owner_name=spec["pm"][0],
            product_owner_employee_id=spec["pm"][1],
            tech_lead_name=spec["tech_lead"][0],
            tech_lead_employee_id=spec["tech_lead"][1],
        )
        db.add(app)
        apps.append(app)
    db.flush()

    meeting = Meeting(
        project_id=project.id,
        title=spec["meeting"][0],
        frequency=spec["meeting"][1],
        start_time=time(9, 0),
        end_time=time(9, 45),
        meeting_link="https://meet.example.com/standup",
    )
    db.add(meeting)
    db.flush()
    # One overdue action item so the Risks page rollup has something to show.
    db.add(
        MeetingActionItem(
            meeting_id=meeting.id,
            description=spec["overdue_item"],
            owner_name=spec["tech_lead"][0],
            owner_employee_id=spec["tech_lead"][1],
            due_date=TODAY - timedelta(days=5),
            status="open",
        )
    )

    for kind, title, sev, days in spec["risks"]:
        risk = RiskBlocker(
            project_id=project.id,
            kind=kind,
            title=title,
            details=f"Auto-seeded {kind}.",
            due_date=TODAY + timedelta(days=days),
            assigned_to_name=spec["tpm"][0],
            assigned_to_employee_id=spec["tpm"][1],
            status="open",
            severity=sev,
        )
        if apps:
            risk.impacted_applications = [apps[0]]
        db.add(risk)

    for i, (title, status, days) in enumerate(spec["milestones"]):
        db.add(
            Milestone(
                project_id=project.id,
                title=title,
                due_date=TODAY + timedelta(days=days),
                status=status,
                sort_order=i,
            )
        )

    db.add(
        StatusUpdate(
            project_id=project.id,
            author_id=admin.id,
            author_name=admin.full_name or admin.username,
            note=spec["status_note"],
            rag_status=project.rag_status,
        )
    )

    if apps:
        db.add(
            SolutionIntent(
                project_id=project.id,
                impacted_application_id=apps[0].id,
                version="1.0",
                api_spec_links=[{"label": "OpenAPI", "url": "https://specs.example.com/api.yaml"}],
                kafka_spec_links=[],
                api_names=["order.created"],
                kafka_event_names=["payments.settled"],
                notes="Initial solution intent.",
            )
        )

    logger.info("Seeded project %r", spec["name"])


PROJECTS = [
    {
        "name": "Payments Revamp",
        "description": "Modernize the payments ledger and settlement pipeline.",
        "jira_initiatives": [{"key": "PAY-1", "url": "https://jira.example.com/browse/PAY-1"}],
        "pm": ("Alice Chen", "E1001"),
        "tpm": ("Bob Ortiz", "E1002"),
        "tech_lead": ("Carol Singh", "E1003"),
        "testing_lead": ("Dan Lee", "E1004"),
        "start_date": TODAY - timedelta(days=60),
        "go_live_date": TODAY + timedelta(days=90),
        "rag_status": "amber",
        "rag_trail": ["red", "amber"],
        "deliverables": [
            ("epic", "Ledger migration", "in_progress", None, "PAY-10"),
            ("epic", "API contract", "done", None, "PAY-11"),
            ("deliverable", "Manual override item", "in_progress", 90, None),
        ],
        "apps": [("Ledger Service", "SEAL-9002"), ("Settlement API", "SEAL-9003")],
        "meeting": ("Daily standup", "daily"),
        "overdue_item": "Finalize schema",
        "risks": [
            ("blocker", "Vendor API delay", "high", 7),
            ("risk", "Data migration window tight", "high", 14),
        ],
        "milestones": [("Design complete", "done", -30), ("Beta launch", "planned", 45)],
        "status_note": "Ledger migration underway; vendor delay being tracked as a blocker.",
    },
    {
        "name": "Onboarding UX",
        "description": "Revamp the new-customer onboarding flow.",
        "pm": ("Erin Wells", "E2001"),
        "tpm": ("Frank Kim", "E2002"),
        "tech_lead": ("Grace Park", "E2003"),
        "testing_lead": ("Hank Diaz", "E2004"),
        "start_date": TODAY - timedelta(days=20),
        "go_live_date": TODAY + timedelta(days=120),
        "rag_status": "green",
        "rag_trail": ["amber", "green"],
        "deliverables": [
            ("epic", "New signup flow", "in_progress", None, None),
            ("epic", "Email verification", "not_started", None, None),
        ],
        "apps": [("Onboarding Web", "SEAL-7001")],
        "meeting": ("Weekly sync", "weekly"),
        "overdue_item": "Confirm analytics events",
        "risks": [("risk", "Analytics instrumentation scope", "medium", 21)],
        "milestones": [("Prototype", "in_progress", 10)],
        "status_note": "On track; prototype in progress.",
    },
    {
        "name": "Data Platform Migration",
        "description": "Migrate the analytics warehouse to the new platform.",
        "pm": ("Ivy Rao", "E3001"),
        "tpm": ("Jack Moss", "E3002"),
        "tech_lead": ("Kira Voss", "E3003"),
        "testing_lead": ("Leo Tan", "E3004"),
        "start_date": TODAY - timedelta(days=90),
        "go_live_date": TODAY + timedelta(days=30),
        "rag_status": "red",
        "rag_trail": ["amber", "red"],
        "deliverables": [
            ("epic", "Schema port", "in_progress", None, None),
            ("epic", "Backfill jobs", "not_started", None, None),
            ("deliverable", "Cutover runbook", "not_started", 10, None),
        ],
        "apps": [("Warehouse", "SEAL-5001"), ("ETL Pipeline", "SEAL-5002")],
        "meeting": ("Migration war room", "daily"),
        "overdue_item": "Sign off cutover plan",
        "risks": [
            ("blocker", "Backfill jobs failing", "high", 3),
            ("issue", "Downstream dashboards broken", "high", 5),
        ],
        "milestones": [("Cutover", "planned", 25)],
        "status_note": "At risk: backfill failures blocking cutover.",
    },
]


def seed() -> None:
    db = get_session_factory()()
    try:
        admin = db.scalar(select(User).where(User.role == "admin"))
        if admin is None:
            admin = _get_or_create_user(db, "admin", "admin", "Portal Administrator", "E0001")
        _get_or_create_user(db, "viewer", "user", "Val Viewer", "E9001")
        for spec in PROJECTS:
            _seed_project(db, admin, spec)
        db.commit()
        logger.info("Seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
