"""Project listing: search, RAG filter, sort, and YAML-driven RAG validation.
Also covers audit + rag_history side effects of create/patch. Self-cleaning."""

import pytest


@pytest.fixture
def temp_project(client, admin_headers):
    resp = client.post(
        "/api/projects",
        headers=admin_headers,
        json={"name": "ZZ Test Project", "rag_status": "green", "go_live_date": "2027-01-01"},
    )
    assert resp.status_code in (200, 201), resp.text
    pid = resp.json()["id"]
    yield pid
    client.delete(f"/api/projects/{pid}", headers=admin_headers)


def test_create_rejects_invalid_rag(client, admin_headers):
    resp = client.post(
        "/api/projects",
        headers=admin_headers,
        json={"name": "Bad RAG", "rag_status": "purple"},
    )
    assert resp.status_code == 422


def test_search_filters_by_name(client, admin_headers, temp_project):
    resp = client.get("/api/projects?search=ZZ Test", headers=admin_headers)
    assert resp.status_code == 200
    names = [p["name"] for p in resp.json()]
    assert "ZZ Test Project" in names


def test_rag_filter(client, admin_headers, temp_project):
    resp = client.get("/api/projects?rag_status=green", headers=admin_headers)
    assert resp.status_code == 200
    assert all(p["rag_status"] == "green" for p in resp.json())


def test_sort_by_go_live_ascending(client, admin_headers):
    resp = client.get("/api/projects?sort=go_live_date&order=asc", headers=admin_headers)
    assert resp.status_code == 200
    dates = [p["go_live_date"] for p in resp.json() if p["go_live_date"]]
    assert dates == sorted(dates)


def test_create_writes_audit_and_rag_history(client, admin_headers, db_session, temp_project):
    from app.models.audit import AuditLog
    from app.models.project import RagHistory
    from sqlalchemy import select

    pid = temp_project
    audit = db_session.scalars(
        select(AuditLog).where(AuditLog.entity_type == "project", AuditLog.entity_id == pid)
    ).all()
    assert any(a.action == "create" for a in audit)

    rag = db_session.scalars(select(RagHistory).where(RagHistory.project_id == pid)).all()
    assert len(rag) >= 1 and rag[0].old_status is None


def test_patch_rag_records_history(client, admin_headers, db_session, temp_project):
    from app.models.project import RagHistory
    from sqlalchemy import select

    pid = temp_project
    resp = client.patch(f"/api/projects/{pid}", headers=admin_headers, json={"rag_status": "red"})
    assert resp.status_code == 200
    db_session.expire_all()
    rag = db_session.scalars(
        select(RagHistory).where(RagHistory.project_id == pid).order_by(RagHistory.changed_at)
    ).all()
    assert rag[-1].new_status == "red"
