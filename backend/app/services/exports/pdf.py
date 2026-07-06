"""PDF export via Jinja2 → WeasyPrint. Charts embedded as base64 PNGs."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session
from weasyprint import HTML

from app.core.config import get_config
from app.services.exports import charts
from app.services.exports.data import gather, gather_executive

_TEMPLATE_DIR = Path(__file__).parent / "templates"
_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATE_DIR)),
    autoescape=select_autoescape(["html"]),
)

_SECTION_TITLES = {
    "overview": "Project Overview",
    "impacted_applications": "Impacted Applications",
    "meetings": "Project Meetings",
    "solution_intents": "Solution Intents",
    "risks": "Risks & Blockers",
    "milestones": "Milestones",
    "status_log": "Status Log",
    "audit": "Change History",
}


def _common(cfg, project) -> dict:
    return {
        "company": cfg.app.company_name,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "footer": cfg.exports.pdf_footer.format(company_name=cfg.app.company_name),
    }


def section_pdf(section: str, project_id: int, db: Session) -> bytes:
    cfg = get_config()
    if section == "executive":
        return executive_pdf(project_id, db)

    data = gather(section, project_id, db)
    project = data["project"]
    html = _env.get_template("section.html").render(
        title=f"{project.name} — {_SECTION_TITLES.get(section, section)}",
        section_title=_SECTION_TITLES.get(section, section),
        rows=data.get("rows", []),
        deliverables=data.get("deliverables"),
        **_common(cfg, project),
    )
    return HTML(string=html).write_pdf()


def executive_pdf(project_id: int, db: Session) -> bytes:
    cfg = get_config()
    ex = gather_executive(project_id, db)
    project = ex["project"]
    rag = next((s for s in cfg.rag_statuses if s.value == project.rag_status), None)

    html = _env.get_template("executive.html").render(
        title=f"{project.name} — Executive Update",
        ex=ex,
        rag_label=rag.label if rag else project.rag_status,
        rag_color=rag.color if rag else "#8c8c8c",
        completion_chart=charts.completion_bar(ex["completion"]["items"]),
        rag_chart=charts.rag_trend(ex["rag_trend"]),
        risk_chart=charts.risk_pie(ex["risks_summary"]["by_status"]),
        **_common(cfg, project),
    )
    return HTML(string=html).write_pdf()
