import shutil
from pathlib import Path

import pytest
from flask_migrate import upgrade
from sqlalchemy import text

from app import create_app
from app.config import BASE_DIR, TestConfig
from app.extensions import db

SAMPLES = Path(__file__).resolve().parents[2] / "sample_documents"


@pytest.fixture(scope="session")
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.session.execute(text("drop schema public cascade; create schema public;")); db.session.commit()
        upgrade(directory=str(BASE_DIR / "migrations"))        # tests run on the REAL migrations, not create_all()
    yield app
    shutil.rmtree(TestConfig.UPLOAD_FOLDER, ignore_errors=True)


@pytest.fixture(autouse=True)
def clean(app):
    with app.app_context():
        db.session.execute(text("truncate table revoked_tokens, search_history, analysis_results, comparisons, clauses, document_texts, documents, users restart identity cascade"))
        db.session.commit()
    shutil.rmtree(TestConfig.UPLOAD_FOLDER, ignore_errors=True)
    yield


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, email="alice@example.com", name="Alice Tester", password="Passw0rdX"):
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
    return r


@pytest.fixture()
def auth(client):
    r = register(client)
    assert r.status_code == 201, r.get_json()
    return {"Authorization": "Bearer " + r.get_json()["token"]}


@pytest.fixture()
def auth2(client):
    r = register(client, "bob@example.com", "Bob Tester")
    return {"Authorization": "Bearer " + r.get_json()["token"]}


def upload(client, headers, filename, analyze=False, title=None, content=None, **form):
    data = {"file": ((open(SAMPLES / filename, "rb") if content is None else __import__("io").BytesIO(content)), filename)}
    if analyze:
        data["analyze"] = "true"
    if title:
        data["title"] = title
    data.update(form)                                   # e.g. document_category=..., source_note=...
    return client.post("/api/documents", data=data, headers=headers, content_type="multipart/form-data")
