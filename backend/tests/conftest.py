"""Shared pytest fixtures. Tests run in-container against the live Postgres +
seeded demo data. Write tests clean up after themselves."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import get_session_factory
from app.core.security import hash_password
from app.main import create_app
from app.models.user import User

_PASSWORD = "Passw0rd!"


@pytest.fixture(scope="session")
def app():
    return create_app()


@pytest.fixture(scope="session")
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session", autouse=True)
def _ensure_test_users():
    """Deterministic admin + viewer accounts with a known password."""
    db = get_session_factory()()
    try:
        for username, role in [("test_admin", "admin"), ("test_viewer", "user")]:
            user = db.scalar(select(User).where(User.username == username))
            if user is None:
                db.add(
                    User(
                        username=username,
                        email=f"{username}@localhost",
                        full_name=username,
                        role=role,
                        hashed_password=hash_password(_PASSWORD),
                        must_change_password=False,
                    )
                )
            else:
                user.hashed_password = hash_password(_PASSWORD)
                user.is_active = True
                user.must_change_password = False
        db.commit()
    finally:
        db.close()


def _token(client, username):
    resp = client.post("/api/auth/login", json={"username": username, "password": _PASSWORD})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.fixture
def admin_headers(client):
    return {"Authorization": f"Bearer {_token(client, 'test_admin')}"}


@pytest.fixture
def viewer_headers(client):
    return {"Authorization": f"Bearer {_token(client, 'test_viewer')}"}


@pytest.fixture
def db_session():
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
