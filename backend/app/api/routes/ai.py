"""AI assistant endpoints: streaming chat + one-shot draft helpers.

All three require the active provider's key to be present (``runtime_enabled``);
otherwise they 503 so the UI can hide the feature without breaking the portal.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.core.config import get_config
from app.core.deps import DB, CurrentUser
from app.schemas.ai import (
    ChatRequest,
    DraftEmailRequest,
    DraftEmailResponse,
    ExecNarrativeRequest,
    ExecNarrativeResponse,
)
from app.services.ai.assistant import complete_text, run_chat
from app.services.exports.data import gather_executive
from app.models.project import Project

router = APIRouter(prefix="/ai", tags=["ai"])


def _require_ai():
    cfg = get_config()
    if not cfg.ai.runtime_enabled():
        raise HTTPException(status_code=503, detail="AI assistant is not enabled")
    return cfg


@router.post("/chat")
def chat(body: ChatRequest, user: CurrentUser, db: DB) -> StreamingResponse:
    cfg = _require_ai()
    confirm = body.confirm.model_dump() if body.confirm else None
    stream = run_chat(db, cfg, user, body.messages, body.project_id, confirm)
    return StreamingResponse(
        stream,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/draft-email", response_model=DraftEmailResponse)
def draft_email(body: DraftEmailRequest, user: CurrentUser) -> DraftEmailResponse:
    cfg = _require_ai()
    system = (
        f"You draft short, professional internal emails for {cfg.app.company_name} project "
        "managers. Return ONLY a JSON object with keys \"subject\" and \"body\". No prose, no "
        "code fences. Keep the body under 120 words, courteous and specific."
    )
    to = f"Recipient: {body.to_name}. " if body.to_name else ""
    hint = f"Subject should relate to: {body.subject_hint}. " if body.subject_hint else ""
    prompt = f"{to}{hint}Context:\n{body.context}"

    raw = complete_text(cfg, system, prompt)
    subject, email_body = _parse_email(raw, fallback_subject=body.subject_hint or "Project update")
    return DraftEmailResponse(subject=subject, body=email_body)


@router.post("/exec-narrative", response_model=ExecNarrativeResponse)
def exec_narrative(body: ExecNarrativeRequest, user: CurrentUser, db: DB) -> ExecNarrativeResponse:
    cfg = _require_ai()
    if db.get(Project, body.project_id) is None:
        raise HTTPException(status_code=404, detail="Project not found")

    ex = gather_executive(body.project_id, db)
    ex.pop("project", None)
    system = (
        f"You are an executive-communications assistant for {cfg.app.company_name}. Write a crisp "
        "executive update (5-8 sentences) from the JSON metrics provided. Lead with overall health "
        "and completion, then call out top risks, overdue items and upcoming milestones. Plain prose, "
        "no markdown headings."
    )
    prompt = "Executive summary data (JSON):\n" + json.dumps(ex, default=str)
    narrative = complete_text(cfg, system, prompt)
    return ExecNarrativeResponse(narrative=narrative)


def _parse_email(raw: str, fallback_subject: str) -> tuple[str, str]:
    text = raw.strip()
    # Strip accidental code fences.
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    try:
        data = json.loads(text)
        return str(data.get("subject") or fallback_subject), str(data.get("body") or "").strip()
    except json.JSONDecodeError:
        # Fall back to treating the whole thing as the body.
        return fallback_subject, text
