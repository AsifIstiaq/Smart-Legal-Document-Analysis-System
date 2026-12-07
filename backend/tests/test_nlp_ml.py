import csv
import json
from pathlib import Path

import pytest

from app.document_processing.cleaner import clean_text
from app.document_processing.extractor import extract_text
from app.ml.classifier import ClauseClassifier
from app.nlp import info_extraction as ie
from app.nlp.comparator import compare_texts
from app.nlp.preprocess import ml_features_text, tokens
from app.nlp.search_engine import process_query, search
from app.nlp.segmenter import segment
from app.nlp.summarizer import summarize
from app.domain import CLAUSE_LABELS, LABEL_SCHEME
from tests.conftest import SAMPLES

MODELS = Path(__file__).resolve().parents[2] / "machine_learning" / "models"


@pytest.fixture(scope="module")
def clf():
    return ClauseClassifier(MODELS)


def doc(name, kind):
    return clean_text(extract_text(SAMPLES / name, kind).text)


def test_preprocessing_keeps_legal_meaning():
    t = tokens("The Tenant shall NOT pay later than 30 days", keep_numbers=True)
    assert "not" in t and "shall" in t and "30" in t
    f = ml_features_text("Fee of $1,500 due in 30 days")
    assert "moneytoken" in f and "numtoken" in f
    assert clean_text("termi-\nnation\nPage 3 of 9\nPay $50 within 30 days") == "termination\nPay $50 within 30 days"


def test_segmentation_offsets_trace_back_to_source():
    c = doc("lease_agreement_v1.docx", "docx")
    units = segment(c)
    assert len(units) >= 14
    for u in units:
        assert c[u.start:u.end].split()[:3] == u.text.split()[:3]
    assert any(u.section.startswith("2. RENT") for u in units)


def test_clause_classification_real_model(clf):
    cases = {"Your gross monthly salary will be BDT 45,000 including house rent allowance.": "Salary & Compensation",
             "Office hours are 9:00 am to 5:00 pm, Sunday to Thursday.": "Working Hours",
             "You will be entitled to 14 days of sick leave in each calendar year.": "Leave & Holidays",
             "You will be on probation for six months from the date of joining.": "Probation",
             "If you wish to resign, you must give 60 days written notice.": "Notice Period",
             "The Company may dismiss you for gross misconduct after an inquiry.": "Termination",
             "You shall not disclose any confidential information of the Company.": "Confidentiality",
             "You will report to the Head of Sales and prepare the monthly sales reports.": "Responsibilities",
             "We are pleased to appoint you as Senior Officer in the Finance Department.": "Employment Terms"}
    preds = clf.predict(list(cases), clf.recommended_threshold)
    for p, want in zip(preds, cases.values()):
        assert p["label"] == want, p
        assert 0 < p["confidence"] <= 1 and abs(sum(p["probabilities"].values()) - 1) < 1e-3
        assert list(p["probabilities"]) == CLAUSE_LABELS and len(p["top"]) == 3


def test_low_confidence_is_unclassified_not_forced(clf):
    """There is no 'Other' class: out-of-scope text falls below the threshold and is returned as label=None."""
    p = clf.predict(["This agreement is governed by the laws of Bangladesh.", "Please sign the duplicate copy of this letter."],
                    clf.recommended_threshold)
    assert [x["label"] for x in p] == [None, None] and all(x["predicted_label"] in CLAUSE_LABELS and x["needs_review"] for x in p)


def test_reported_metrics_match_recomputation(clf):
    """Guards against invented numbers: recompute the template-test accuracy and macro-F1 from the saved model."""
    from sklearn.metrics import f1_score
    meta = json.loads((MODELS / "metrics.json").read_text())
    rows = [r for r in csv.DictReader(open(MODELS.parent / "datasets" / "bd_employment" / "template_clauses.csv", encoding="utf-8"))
            if r["split"] == "test"]
    pred = [p["predicted_label"] for p in clf.predict([r["clause_text"] for r in rows])]
    gold = [r["clause_label"] for r in rows]
    t = meta["test"]["synthetic_template_test"]
    assert t["n"] == len(rows)
    assert abs(sum(a == b for a, b in zip(pred, gold)) / len(rows) - t["accuracy"]) < 0.001
    assert abs(f1_score(gold, pred, average="macro") - t["f1_macro"]) < 0.001
    assert meta["test"]["authentic_test"]["n"] == 0 and meta["test"]["authentic_test"].get("accuracy") is None
    assert meta["display_order"] == CLAUSE_LABELS and meta["label_scheme"] == LABEL_SCHEME


def test_summarizer_uses_document_content():
    c = doc("service_agreement.pdf", "pdf")
    s = summarize(c, "short")
    assert 1 <= len(s["key_sentences"]) <= 3 and s["summary"] in c.replace("\n", " ") or all(k["text"][:30] in c.replace("\n", " ") for k in s["key_sentences"])
    assert len(summarize(c, "long")["key_sentences"]) > len(s["key_sentences"])
    assert "USD 24,000" in summarize(c, "long")["summary"]          # amounts get priority
    assert summarize("")["summary"] == ""


def test_info_extraction():
    c = doc("lease_agreement_v1.docx", "docx")
    p = {x["role"]: x["name"] for x in ie.parties(c)}
    assert p["Landlord"].startswith("Riverside") and p["Tenant"] == "Rahim Chowdhury"
    k = ie.key_info(c)
    assert "$1,200" in [a["value"] for a in k["amounts"]] and "30 days" in [a["value"] for a in k["durations"]]


def test_comparison_detects_30_to_60_days(clf):
    r = compare_texts(doc("lease_agreement_v1.docx", "docx"), doc("lease_agreement_v2.docx", "docx"), clf)
    assert r["counts"] == {"unchanged": 12, "modified": 3, "added": 1, "removed": 1}
    pay = [i for i in r["items"] if i["status"] == "modified" and "30 days" in i["a"]["text"]][0]
    assert "30 days to 60 days" in pay["description"]        # lease docs are outside the employment model's domain: no label check
    assert [(d["a"], d["b"]) for d in pay["diff"] if d["type"] == "replace"] == [("30", "60")]
    assert pay["similarity"] < 100                              # numeric edit is visible to similarity
    assert any(i["status"] == "removed" and "sublet" in i["a"]["text"] for i in r["items"])
    assert any(i["status"] == "added" and "mediation" in i["b"]["text"] for i in r["items"])
    assert 90 < r["overall_similarity"] < 100


def test_comparison_of_appointment_letter_versions(clf):
    r = compare_texts(doc("bd_appointment_letter_v1.docx", "docx"), doc("bd_appointment_letter_v2.docx", "docx"), clf)
    assert r["counts"] == {"unchanged": 10, "modified": 3, "added": 1, "removed": 1}
    mod = {i["clause_type"]: i["description"] for i in r["items"] if i["status"] == "modified"}
    assert "30 days to 60 days" in mod["Notice Period"] and "six (6) months to nine (9) months" in mod["Probation"]
    assert "BDT 65,000 to BDT 72,000" in mod["Salary & Compensation"]
    assert any(i["status"] == "removed" and "festival bonuses" in i["a"]["text"] for i in r["items"])
    assert any(i["status"] == "added" and "property of the Company" in i["b"]["text"] for i in r["items"])


def test_identical_and_unrelated_documents(clf):
    a = doc("lease_agreement_v1.docx", "docx")
    same = compare_texts(a, a, clf)
    assert same["overall_similarity"] == 100 and same["counts"]["modified"] == same["counts"]["added"] == same["counts"]["removed"] == 0
    other = compare_texts(a, doc("nda_agreement.docx", "docx"), clf)
    assert other["overall_similarity"] < 60 and other["counts"]["unchanged"] == 0


def test_search_returns_grounded_passages(clf):
    docs = [(1, "lease", doc("lease_agreement_v1.docx", "docx"), {}), (2, "nda", doc("nda_agreement.docx", "docx"), {})]
    r = search("What are the tenant's responsibilities?", docs, clf)
    assert r["total"] >= 2 and "tenant" in r["results"][0]["text"].lower() and all(x["document_title"] == "lease" for x in r["results"][:3])
    assert r["results"][0]["score"] >= r["results"][-1]["score"]
    r = search("Find the confidentiality clause", docs, clf)
    assert r["results"][0]["document_title"] == "nda" and r["results"][0]["clause_type"] == "Confidentiality"
    emp = [(3, "appointment", doc("bd_appointment_letter_v1.docx", "docx"), {}), (4, "agreement", doc("bd_employment_agreement.pdf", "pdf"), {})]
    r = search("probation period", emp, clf)
    assert {x["document_title"] for x in r["results"][:2]} == {"appointment", "agreement"} and r["results"][0]["clause_type"] == "Probation"
    r = search("payment within 60 days", docs, clf)
    full = " ".join(d[2] for d in docs)
    assert all(x["text"].split(" ")[0] in full for x in r["results"])      # every result text exists in the source


def test_search_no_result_handling(clf):
    docs = [(1, "lease", doc("lease_agreement_v1.docx", "docx"), {})]
    for q in ["dinosaur fossils excavation", "who won the football world cup"]:
        r = search(q, docs, clf)
        assert r["total"] == 0 and "No relevant" in r["message"]
    assert search("the of", docs, clf)["total"] == 0
    assert search("termination", [], clf)["total"] == 0


def test_query_processing_expands_synonyms():
    q = process_query("What are the termination conditions?")
    assert q["core_terms"] == ["termination"] and "terminate" in q["expanded_terms"] and "Termination" in q["categories"]
