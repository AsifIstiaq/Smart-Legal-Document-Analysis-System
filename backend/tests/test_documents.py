import io
import os

from app.extensions import db
from app.models import Clause, Document, DocumentText
from tests.conftest import SAMPLES, upload


def test_upload_valid_docx_and_pdf(client, auth, app):
    r = upload(client, auth, "lease_agreement_v1.docx")
    assert r.status_code == 201
    d = r.get_json()["document"]
    assert d["file_type"] == "docx" and d["processing_status"] == "processed" and d["word_count"] > 100
    r = upload(client, auth, "service_agreement.pdf")
    assert r.get_json()["document"]["file_type"] == "pdf" and r.get_json()["document"]["processing_status"] == "processed"
    with app.app_context():                                   # file really stored on disk + metadata in PostgreSQL
        for doc in Document.query.all():
            assert os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], doc.file_path))
            assert doc.file_path.startswith("%d/" % doc.user_id) and "lease" not in doc.file_path   # server-generated name


def test_text_extraction_returns_real_content(client, auth):
    d = upload(client, auth, "lease_agreement_v1.docx").get_json()["document"]
    t = client.get("/api/documents/%d/text" % d["document_id"], headers=auth).get_json()
    assert "monthly rent of $1,200" in t["cleaned_text"] and "60 days written notice" in t["raw_text"]
    p = upload(client, auth, "service_agreement.pdf").get_json()["document"]
    assert "USD 24,000" in client.get("/api/documents/%d/text" % p["document_id"], headers=auth).get_json()["cleaned_text"]


def test_unsupported_and_mismatched_files_rejected(client, auth):
    assert upload(client, auth, "x.txt", content=b"hello world").status_code == 415
    assert upload(client, auth, "x.exe", content=b"MZ\x90").status_code == 415
    r = upload(client, auth, "edge_fake.pdf")                  # .pdf extension, plain-text content
    assert r.status_code == 400 and r.get_json()["code"] == "content_mismatch"
    assert upload(client, auth, "fake.docx", content=b"not a zip at all").status_code == 400
    assert upload(client, auth, "e.pdf", content=b"").status_code == 400
    assert client.post("/api/documents", headers=auth).status_code == 400
    assert client.get("/api/documents", headers=auth).get_json()["total"] == 0      # nothing was stored


def test_path_traversal_filename_is_harmless(client, auth, app):
    r = upload(client, auth, "../../etc/evil.pdf", content=(SAMPLES / "service_agreement.pdf").read_bytes())
    assert r.status_code == 201
    with app.app_context():
        p = Document.query.one().file_path
        assert ".." not in p and "evil" not in p


def test_oversize_rejected(client, auth, app):
    app.config["MAX_UPLOAD_MB"] = 1
    big = b"%PDF-1.4\n" + b"0" * (1024 * 1024 + 10)
    r = upload(client, auth, "big.pdf", content=big)
    app.config["MAX_UPLOAD_MB"] = 10
    assert r.status_code == 413


def test_problem_files_get_failed_status_with_clear_message(client, auth):
    expect = {"edge_encrypted.pdf": "password", "edge_scanned_no_text.pdf": "scanned", "edge_corrupt.pdf": "corrupt", "edge_empty.docx": "empty"}
    for fn, word in expect.items():
        r = upload(client, auth, fn)
        assert r.status_code == 201, fn
        d = r.get_json()["document"]
        assert d["processing_status"] == "failed" and word in d["error_message"].lower(), (fn, d)
        assert client.get("/api/documents/%d/text" % d["document_id"], headers=auth).status_code == 422
        assert client.post("/api/documents/%d/analyze" % d["document_id"], headers=auth).status_code == 422


def test_list_rename_delete(client, auth, app):
    a = upload(client, auth, "lease_agreement_v1.docx", analyze=True).get_json()["document"]
    upload(client, auth, "nda_agreement.docx")
    assert client.get("/api/documents", headers=auth).get_json()["total"] == 2
    assert client.get("/api/documents?q=nda", headers=auth).get_json()["total"] == 1
    r = client.put("/api/documents/%d" % a["document_id"], json={"title": "My Lease"}, headers=auth)
    assert r.get_json()["document"]["title"] == "My Lease"
    assert client.put("/api/documents/%d" % a["document_id"], json={"title": "  "}, headers=auth).status_code == 422
    with app.app_context():
        path = os.path.join(app.config["UPLOAD_FOLDER"], db.session.get(Document, a["document_id"]).file_path)
        assert os.path.exists(path) and Clause.query.count() > 0
    assert client.delete("/api/documents/%d" % a["document_id"], headers=auth).status_code == 200
    assert client.get("/api/documents/%d" % a["document_id"], headers=auth).status_code == 404
    with app.app_context():                                   # file AND dependent rows are gone
        assert not os.path.exists(path)
        assert Clause.query.filter_by(document_id=a["document_id"]).count() == 0
        assert DocumentText.query.filter_by(document_id=a["document_id"]).count() == 0


def test_cross_user_access_is_blocked(client, auth, auth2):
    d = upload(client, auth, "lease_agreement_v1.docx", analyze=True).get_json()["document"]["document_id"]
    for method, suffix in [("get", ""), ("get", "/text"), ("get", "/clauses"), ("get", "/summary"), ("get", "/file"), ("post", "/analyze"),
                           ("delete", ""), ("put", "")]:
        r = getattr(client, method)("/api/documents/%d%s" % (d, suffix), headers=auth2, json={"title": "hijack"} if method == "put" else None)
        assert r.status_code == 404, (method, suffix, r.status_code)
    assert client.get("/api/documents", headers=auth2).get_json()["total"] == 0
    assert client.post("/api/comparisons", json={"document_a_id": d, "document_b_id": d}, headers=auth2).status_code == 404
    assert client.get("/api/documents/%d" % d, headers=auth).status_code == 200      # owner unaffected


def test_download_original_file(client, auth):
    d = upload(client, auth, "service_agreement.pdf").get_json()["document"]["document_id"]
    r = client.get("/api/documents/%d/file" % d, headers=auth)
    assert r.status_code == 200 and r.data.startswith(b"%PDF-")
