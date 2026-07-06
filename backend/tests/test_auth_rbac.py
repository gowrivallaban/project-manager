"""Authentication + the admin/viewer RBAC 403 matrix."""


def test_login_returns_token_and_user(client):
    resp = client.post("/api/auth/login", json={"username": "test_admin", "password": "Passw0rd!"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["access_token"]
    assert body["user"]["role"] == "admin"


def test_login_rejects_bad_password(client):
    resp = client.post("/api/auth/login", json={"username": "test_admin", "password": "wrong"})
    assert resp.status_code == 401


def test_me_requires_auth(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_token(client, viewer_headers):
    resp = client.get("/api/auth/me", headers=viewer_headers)
    assert resp.status_code == 200
    assert resp.json()["role"] == "user"


def test_viewer_can_read_projects(client, viewer_headers):
    assert client.get("/api/projects", headers=viewer_headers).status_code == 200


def test_viewer_cannot_create_project(client, viewer_headers):
    resp = client.post(
        "/api/projects",
        headers=viewer_headers,
        json={"name": "Nope", "rag_status": "green"},
    )
    assert resp.status_code == 403


def test_viewer_cannot_list_users(client, viewer_headers):
    assert client.get("/api/users", headers=viewer_headers).status_code == 403


def test_admin_can_list_users(client, admin_headers):
    assert client.get("/api/users", headers=admin_headers).status_code == 200
