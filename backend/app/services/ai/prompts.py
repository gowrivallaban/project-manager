"""System-prompt assembly from YAML + request context.

Stable text first (company, role guidance) so providers that cache prefixes can;
volatile context (today's date, current project) goes last.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.models.project import Project


def build_system_prompt(config, role: str, project_id: int | None, db: Session) -> str:
    project_context = ""
    if project_id is not None:
        project = db.get(Project, project_id)
        if project is not None:
            project_context = (
                f"The user is currently viewing project #{project.id} "
                f'"{project.name}" (RAG: {project.rag_status}). '
                "Prefer this project when the user's question is ambiguous."
            )

    template = config.ai.system_prompt
    return template.format(
        company_name=config.app.company_name,
        today=date.today().isoformat(),
        role=role,
        project_context=project_context,
    )
