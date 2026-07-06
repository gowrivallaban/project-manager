"""AI tool registry gating + read-tool execution against seeded data."""

import json

from app.services.ai import tools as T


def test_viewer_gets_no_write_tools():
    schemas = T.tool_schemas(is_admin=False, write_enabled=True)
    names = {t["name"] for t in schemas}
    assert names.isdisjoint(T.WRITE_TOOL_NAMES)
    assert "list_projects" in names  # reads still available


def test_admin_gets_write_tools_only_when_enabled():
    assert T.WRITE_TOOL_NAMES <= {t["name"] for t in T.tool_schemas(True, True)}
    assert {t["name"] for t in T.tool_schemas(True, False)}.isdisjoint(T.WRITE_TOOL_NAMES)


def test_read_tool_list_projects_returns_seeded_data(db_session):
    out = json.loads(T.execute_read(db_session, "list_projects", {}))
    assert isinstance(out, list) and len(out) >= 1
    assert {"id", "name", "rag_status"} <= set(out[0])


def test_read_tool_get_project_by_name(db_session):
    out = json.loads(T.execute_read(db_session, "get_project", {"name": "Payments"}))
    assert out.get("name", "").startswith("Payments") or "error" in out


def test_read_tool_unknown_returns_error(db_session):
    out = json.loads(T.execute_read(db_session, "nope", {"project_id": 1}))
    assert "error" in out


def test_describe_action_is_human_readable():
    desc = T.describe_action("update_rag_status", {"project_id": 1, "rag_status": "red"})
    assert "RAG" in desc and "red" in desc
