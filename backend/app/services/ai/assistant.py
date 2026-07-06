"""Provider-agnostic agent loop, emitted as a Server-Sent Events stream.

Read tools run inline; write tools stop the loop for human confirmation and are
executed (audited via_ai=True) only when the client re-calls with ``confirm``.
The frontend holds the neutral message history and re-sends it verbatim, so the
backend stays stateless between turns.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Iterator

from sqlalchemy.orm import Session

from app.models.user import User
from app.services.ai.prompts import build_system_prompt
from app.services.ai.providers.base import get_provider
from app.services.ai import tools as tool_registry

logger = logging.getLogger("portal.ai")

# Friendly activity lines shown while a read tool runs.
_READ_LABELS = {
    "list_projects": "Listing projects…",
    "get_project": "Looking up the project…",
    "get_project_progress": "Checking work completion…",
    "get_risks_blockers": "Reviewing risks and blockers…",
    "get_overdue_items": "Finding overdue items…",
    "get_meetings": "Reviewing meetings…",
    "get_milestones": "Checking milestones…",
    "get_impacted_applications": "Listing impacted applications…",
    "get_rag_history": "Reading RAG history…",
    "get_executive_summary": "Building the executive summary…",
}

# Guard against a model that loops forever calling tools.
_MAX_TOOL_ROUNDS = 8


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _tool_result(tc_id: str, name: str, content: str) -> dict[str, Any]:
    return {"role": "tool", "tool_call_id": tc_id, "name": name, "content": content}


def run_chat(
    db: Session,
    config,
    user: User,
    messages: list[dict[str, Any]],
    project_id: int | None,
    confirm: dict[str, Any] | None = None,
) -> Iterator[str]:
    """Yield SSE frames for one chat request (which may span several tool rounds)."""
    is_admin = user.role == "admin"
    write_enabled = bool(config.ai.write_actions_enabled)
    can_write = is_admin and write_enabled

    system = build_system_prompt(config, user.role, project_id, db)
    tools = tool_registry.tool_schemas(is_admin, write_enabled)
    messages = [dict(m) for m in messages]  # local copy we mutate

    try:
        provider = get_provider(config)
    except Exception:
        logger.exception("Failed to init AI provider")
        yield _sse("error", {"message": "The AI assistant is not configured correctly."})
        return

    try:
        # ── Resolve a pending write from the previous turn, if any ────────────
        if confirm is not None:
            for frame in _apply_confirmation(db, user, messages, confirm, can_write):
                yield frame

        # ── Main loop: stream a turn, run read tools, repeat ─────────────────
        for _ in range(_MAX_TOOL_ROUNDS):
            assistant_text = ""
            tool_calls = []
            for ev in provider.stream_turn(system, messages, tools):
                if ev.type == "text":
                    assistant_text += ev.text
                    yield _sse("text", {"delta": ev.text})
                elif ev.type == "tool_call" and ev.tool_call is not None:
                    tool_calls.append(ev.tool_call)

            if not tool_calls:
                messages.append({"role": "assistant", "content": assistant_text})
                yield _sse("complete", {"messages": messages, "awaiting_confirmation": False})
                return

            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_text,
                    "tool_calls": [tc.as_dict() for tc in tool_calls],
                }
            )

            pending = None
            for tc in tool_calls:
                if tc.name in tool_registry.WRITE_TOOL_NAMES:
                    if not can_write:
                        messages.append(
                            _tool_result(
                                tc.id,
                                tc.name,
                                json.dumps({"error": "You do not have permission for this action."}),
                            )
                        )
                        continue
                    pending = tc
                    break  # stop at the first write; ask the human
                yield _sse("tool", {"label": _READ_LABELS.get(tc.name, f"Running {tc.name}…")})
                result = tool_registry.execute_read(db, tc.name, tc.arguments)
                messages.append(_tool_result(tc.id, tc.name, result))

            if pending is not None:
                yield _sse(
                    "pending_action",
                    {
                        "tool_call_id": pending.id,
                        "name": pending.name,
                        "arguments": pending.arguments,
                        "description": tool_registry.describe_action(pending.name, pending.arguments),
                    },
                )
                yield _sse("complete", {"messages": messages, "awaiting_confirmation": True})
                return
            # only read tools this round → continue the loop

        # Safety valve: too many tool rounds.
        yield _sse("complete", {"messages": messages, "awaiting_confirmation": False})
    except Exception:
        logger.exception("AI chat failed")
        yield _sse("error", {"message": "The assistant hit an error. Please try again."})


def complete_text(config, system: str, user_message: str) -> str:
    """One-shot, no-tools completion (used by draft-email and exec-narrative)."""
    provider = get_provider(config)
    parts: list[str] = []
    for ev in provider.stream_turn(system, [{"role": "user", "content": user_message}], []):
        if ev.type == "text":
            parts.append(ev.text)
    return "".join(parts).strip()


def _apply_confirmation(
    db: Session,
    user: User,
    messages: list[dict[str, Any]],
    confirm: dict[str, Any],
    can_write: bool,
) -> Iterator[str]:
    """Execute (or decline) the write tool call the user just responded to.

    Appends a tool_result for every not-yet-answered tool call on the most recent
    assistant turn so the model always sees a complete set of results.
    """
    last_asst = next(
        (m for m in reversed(messages) if m["role"] == "assistant" and m.get("tool_calls")),
        None,
    )
    if last_asst is None:
        return
    answered = {m["tool_call_id"] for m in messages if m["role"] == "tool"}
    approved_id = confirm.get("tool_call_id")
    approved = bool(confirm.get("approved"))

    for tc in last_asst["tool_calls"]:
        if tc["id"] in answered:
            continue
        if tc["id"] == approved_id and approved:
            if not can_write:
                content = json.dumps({"error": "You do not have permission for this action."})
            else:
                content = tool_registry.execute_write(db, user, tc["name"], tc["arguments"])
                db.commit()
                yield _sse(
                    "tool",
                    {"label": f"Applied: {tool_registry.describe_action(tc['name'], tc['arguments'])}"},
                )
        else:
            content = json.dumps({"declined": True, "message": "The user declined this action."})
        messages.append(_tool_result(tc["id"], tc["name"], content))
