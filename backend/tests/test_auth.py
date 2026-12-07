from app.extensions import db
from app.models import User
from tests.conftest import register


def test_register_success_persists_in_postgres(client, app):
    r = register(client)
    assert r.status_code == 201
    body = r.get_json()
    assert body["user"]["email"] == "alice@example.com" and "password" not in body["user"] and "password_hash" not in body["user"]
    with app.app_context():
        u = User.query.filter_by(email="alice@example.com").one()
        assert u.password_hash != "Passw0rdX" and len(u.password_hash) > 50      # hashed, not plaintext


def test_duplicate_email_rejected(client):
    register(client)
    r = register(client, email="ALICE@example.com")      # case-insensitive uniqueness
    assert r.status_code == 409 and r.get_json()["code"] == "email_taken"


def test_register_validation(client):
    assert register(client, email="not-an-email").status_code == 422
    assert register(client, password="short1").status_code == 422
    assert register(client, password="allletters").status_code == 422
    assert register(client, name="A").status_code == 422
    assert client.post("/api/auth/register", data="nope").status_code == 400


def test_login_correct_and_incorrect(client):
    register(client)
    ok = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "Passw0rdX"})
    assert ok.status_code == 200 and ok.get_json()["token"]
    bad = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "wrongpass1"})
    unknown = client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "Passw0rdX"})
    assert bad.status_code == 401 and unknown.status_code == 401
    assert bad.get_json()["error"] == unknown.get_json()["error"]      # no account enumeration


def test_me_requires_token_and_logout_revokes(client, auth):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    assert client.get("/api/auth/me", headers=auth).get_json()["user"]["email"] == "alice@example.com"
    assert client.post("/api/auth/logout", headers=auth).status_code == 200
    r = client.get("/api/auth/me", headers=auth)          # same token is now dead server-side
    assert r.status_code == 401 and r.get_json()["code"] == "token_revoked"


def test_profile_update(client, auth):
    r = client.put("/api/users/profile", json={"name": "Alice B", "email": "alice.b@example.com"}, headers=auth)
    assert r.status_code == 200 and r.get_json()["user"]["name"] == "Alice B"
    assert client.post("/api/auth/login", json={"email": "alice.b@example.com", "password": "Passw0rdX"}).status_code == 200
    # password change needs the current password
    assert client.put("/api/users/profile", json={"new_password": "NewPassw0rd", "current_password": "bad"}, headers=auth).status_code == 403
    assert client.put("/api/users/profile", json={"new_password": "NewPassw0rd", "current_password": "Passw0rdX"}, headers=auth).status_code == 200
    assert client.post("/api/auth/login", json={"email": "alice.b@example.com", "password": "NewPassw0rd"}).status_code == 200


def test_profile_email_conflict(client, auth, auth2):
    r = client.put("/api/users/profile", json={"email": "bob@example.com"}, headers=auth)
    assert r.status_code == 409


def test_all_protected_endpoints_reject_anonymous(client):
    for method, url in [("get", "/api/documents"), ("post", "/api/documents"), ("get", "/api/documents/1"), ("delete", "/api/documents/1"),
                        ("get", "/api/documents/1/text"), ("post", "/api/documents/1/analyze"), ("get", "/api/documents/1/clauses"),
                        ("get", "/api/documents/1/summary"), ("post", "/api/comparisons"), ("get", "/api/comparisons/1"),
                        ("post", "/api/search"), ("get", "/api/analysis/history"), ("get", "/api/dashboard"), ("put", "/api/users/profile"),
                        ("post", "/api/ml/classify"), ("post", "/upload"), ("post", "/summarize")]:
        assert getattr(client, method)(url).status_code == 401, (method, url)
