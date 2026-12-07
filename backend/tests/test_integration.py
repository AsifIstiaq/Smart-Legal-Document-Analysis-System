"""End-to-end journey (spec section 19) incl. persistence across a simulated restart, against real PostgreSQL."""
import os
from sqlalchemy import text

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import AnalysisResult, Clause, Comparison, Document, SearchHistory, User
from app.domain import CLAUSE_LABELS, LABEL_SCHEME
from tests.conftest import register, upload


def test_full_user_journey_and_restart_persistence(client, app):
    # 1-2 register + login
    assert register(client, "carol@example.com", "Carol").status_code == 201
    tok = client.post("/api/auth/login", json={"email": "carol@example.com", "password": "Passw0rdX"}).get_json()["token"]
    h = {"Authorization": "Bearer " + tok}
    # 3-7 upload -> extract -> classify -> summarise -> store (sequence diagram)
    r = upload(client, h, "bd_appointment_letter_v1.docx", analyze=True)
    assert r.status_code == 201
    j = r.get_json(); d1 = j["document"]["document_id"]
    assert j["document"]["processing_status"] == "analyzed" and "analysis_error" not in j
    assert j["analysis"]["summary"] and j["analysis"]["stats"]["clauses_found"] >= 9
    assert j["document"]["document_category"] == "appointment_letter" and j["document"]["category_method"] == "rule"
    d2 = upload(client, h, "bd_appointment_letter_v2.docx", analyze=True).get_json()["document"]["document_id"]
    cl = client.get("/api/documents/%d/clauses" % d1, headers=h).get_json()
    assert set(cl["grouped"]) == set(CLAUSE_LABELS) and cl["legacy"] is False       # this letter covers all nine topics
    assert cl["unclassified_count"] >= 1 and cl["min_confidence"] == 0.55
    assert all(c["label_scheme"] == LABEL_SCHEME and c["model_version"] for c in cl["clauses"])
    assert all(c["confidence_score"] and c["location"] and c["end_char"] > c["start_char"] for c in cl["clauses"])
    summ = client.get("/api/documents/%d/summary" % d1, headers=h).get_json()
    assert summ["summary"]["summary"] and client.post("/api/documents/%d/summary" % d1, json={"length": "short"}, headers=h).status_code == 201
    assert client.post("/api/documents/%d/summary" % d1, json={"length": "huge"}, headers=h).status_code == 422
    # 8 search
    s = client.post("/api/search", json={"query": "What is the salary?"}, headers=h).get_json()
    assert s["total"] > 0 and s["results"][0]["document_title"] and s["searched_documents"] == 2
    assert client.post("/api/search", json={"query": "x"}, headers=h).status_code == 422
    # 9 compare
    c = client.post("/api/comparisons", json={"document_a_id": d1, "document_b_id": d2}, headers=h)
    assert c.status_code == 201 and c.get_json()["comparison"]["result"]["counts"]["modified"] == 3
    cid = c.get_json()["comparison"]["comparison_id"]
    assert client.post("/api/comparisons", json={"document_a_id": d1, "document_b_id": d1}, headers=h).status_code == 400
    # 10 logout, "restart" (brand-new app object + connection pool), log in again
    assert client.post("/api/auth/logout", headers=h).status_code == 200
    with app.app_context():
        db.session.remove(); db.engine.dispose()      # drop every pooled connection, as a process restart would
    app2 = create_app(TestConfig); c2 = app2.test_client()
    h2 = {"Authorization": "Bearer " + c2.post("/api/auth/login", json={"email": "carol@example.com", "password": "Passw0rdX"}).get_json()["token"]}
    assert c2.get("/api/documents", headers=h2).get_json()["total"] == 2
    assert c2.get("/api/documents/%d/clauses" % d1, headers=h2).get_json()["counts"] == cl["counts"]
    assert c2.get("/api/documents/%d/summary" % d1, headers=h2).get_json()["summary"]["summary"]
    assert c2.get("/api/comparisons/%d" % cid, headers=h2).get_json()["comparison"]["similarity_score"] == c.get_json()["comparison"]["similarity_score"]
    dash = c2.get("/api/dashboard", headers=h2).get_json()
    assert dash["stats"]["documents"] == 2 and dash["stats"]["comparisons"] == 1 and dash["stats"]["searches"] == 1 and dash["recent_activity"]
    hist = c2.get("/api/analysis/history", headers=h2).get_json()["history"]
    assert {x["result_type"] for x in hist} >= {"analysis", "summary", "comparison"}
    assert c2.get("/api/search/history", headers=h2).get_json()["history"][0]["query"].startswith("What is the salary")


def test_db_constraints_and_cascade(client, auth, app):
    d = upload(client, auth, "lease_agreement_v1.docx", analyze=True).get_json()["document"]["document_id"]
    d2 = upload(client, auth, "lease_agreement_v2.docx").get_json()["document"]["document_id"]
    client.post("/api/comparisons", json={"document_a_id": d, "document_b_id": d2}, headers=auth)
    client.post("/api/search", json={"query": "termination"}, headers=auth)
    with app.app_context():
        import sqlalchemy
        try:                                           # FK enforced by PostgreSQL itself
            db.session.add(Clause(document_id=99999, clause_type="Probation", content="x")); db.session.commit(); raised = False
        except sqlalchemy.exc.IntegrityError:
            db.session.rollback(); raised = True
        assert raised
        try:                                           # unique email enforced by the database
            db.session.add_all([User(name="Dup", email="dup@x.io", password_hash="h"), User(name="Dup2", email="dup@x.io", password_hash="h")])
            db.session.commit(); raised = False
        except sqlalchemy.exc.IntegrityError:
            db.session.rollback(); raised = True
        assert raised
        uid = Document.query.first().user_id
        db.session.delete(db.session.get(User, uid)); db.session.commit()   # deleting a user cascades everything
        for model in (Document, Clause, AnalysisResult, Comparison, SearchHistory):
            assert model.query.count() == 0, model.__name__
        assert db.session.execute(text("select count(*) from document_texts")).scalar() == 0


def test_health_and_classify_api(client, auth):
    h = client.get("/api/health").get_json()
    assert h["status"] == "ok" and h["offline"] is True and h["checks"]["database"] == "ok"
    r = client.post("/api/ml/classify", json={"texts": ["Your monthly salary will be BDT 40,000.", "Governing law is Singapore."]}, headers=auth)
    assert r.status_code == 200 and [p["label"] for p in r.get_json()["predictions"]] == ["Salary & Compensation", None]
    assert r.get_json()["min_confidence"] == 0.55
    assert client.post("/api/ml/classify", json={"text": ""}, headers=auth).status_code == 422
    m = client.get("/api/ml/model-info", headers=auth).get_json()["model"]
    assert m["selected_model"] and m["display_order"] == CLAUSE_LABELS and "accuracy" in m["test"]["synthetic_template_test"]
    assert h["checks"]["legal_corpus"].startswith("ok")


def test_legacy_endpoints_still_work_but_need_auth(client, auth):
    d = upload(client, auth, "service_agreement.pdf").get_json()["document"]["document_id"]
    assert client.post("/analyze", json={"document_id": d}, headers=auth).get_json()["clauses"]
    assert client.post("/summarize", json={"text": "The Client shall pay USD 5,000 within 15 days. The Provider shall deliver the work on time. " * 3}, headers=auth).status_code == 200
    r = client.post("/compare", json={"document1": "Payment within 30 days of invoice date.", "document2": "Payment within 60 days of invoice date."}, headers=auth)
    assert r.status_code == 200 and r.get_json()["similarity_percentage"] < 100
    assert client.post("/search", json={"query": "payment", "document_text": "Payment is due in 30 days."}, headers=auth).status_code == 200
