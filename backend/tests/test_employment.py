"""Bangladesh employment pipeline: dataset splits, model artefacts, extraction, segmentation, category detection,
information extraction. Uses the FICTIONAL samples from sample_documents/generate_employment_samples.py."""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

import pytest

from app.document_processing.cleaner import clean_text
from app.document_processing.extractor import extract_text
from app.domain import CLAUSE_LABELS, DOCUMENT_CATEGORIES, EXPECTED_TOPICS, LABEL_SCHEME
from app.ml.classifier import ClauseClassifier
from app.nlp.clauses import boilerplate_kind, clause_units, detect_category
from app.nlp.employment_extraction import durations, employment_terms, extract_from_clause, notice_parties, working_hours
from tests.conftest import SAMPLES

ROOT = Path(__file__).resolve().parents[2]
ML = ROOT / "machine_learning"
DS = ML / "datasets" / "bd_employment"


@pytest.fixture(scope="module")
def clf():
    return ClauseClassifier(ML / "models")


def doc(name):
    return clean_text(extract_text(SAMPLES / name, name.rsplit(".", 1)[1]).text)


# ---------------------------------------------------------------- dataset / model artefacts
def _rows():
    return list(csv.DictReader(open(DS / "template_clauses.csv", encoding="utf-8")))


def test_template_split_is_by_family_and_has_no_leakage():
    groups = defaultdict(set)
    rows = _rows()
    for r in rows:
        groups[r["split_group"]].add(r["split"])
        assert r["clause_label"] in CLAUSE_LABELS and r["source_type"] == "synthetic_template"
    assert all(len(s) == 1 for s in groups.values()), "a template family appears in more than one split"
    texts = defaultdict(set)
    for r in rows:
        texts[re.sub(r"\s+", " ", r["clause_text"].lower()).strip()].add(r["split"])
    assert all(len(s) == 1 for s in texts.values()), "an identical text appears in more than one split"
    for split in ("train", "validation", "test"):
        assert {r["clause_label"] for r in rows if r["split"] == split} == set(CLAUSE_LABELS), split


def test_supplied_synthetic_records_are_never_marked_authentic():
    meta = json.loads((ML / "models" / "metrics.json").read_text())
    by_source = meta["trained_rows_by_source"]
    assert by_source.get("authentic", 0) == 0
    assert meta["test"]["authentic_test"]["status"].startswith("NOT EVALUATED")
    assert set(meta["test"]) >= {"synthetic_template_test", "synthetic_supplied_test", "all_synthetic_test", "authentic_test"}
    cfg = json.loads((ML / "models" / "training_config.json").read_text())
    assert cfg["random_state"] == meta["training_config"]["random_state"]


def test_model_has_exactly_the_nine_labels(clf):
    assert clf.is_available() and clf.metadata["display_order"] == CLAUSE_LABELS and sorted(clf.metadata["labels"]) == sorted(CLAUSE_LABELS) and clf.metadata["label_scheme"] == LABEL_SCHEME
    assert 0.3 <= clf.recommended_threshold <= 0.9


def test_model_refuses_wrong_label_set(tmp_path):
    import joblib
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    t = ["alpha beta", "gamma delta"]; v = TfidfVectorizer().fit(t); m = LogisticRegression().fit(v.transform(t), ["Payment", "Other"])
    joblib.dump(v, tmp_path / "tfidf_vectorizer.joblib"); joblib.dump(m, tmp_path / "clause_classifier.joblib")
    assert not ClauseClassifier(tmp_path).is_available()


# ---------------------------------------------------------------- extraction / segmentation / category
def test_docx_and_pdf_employment_extraction():
    a = doc("bd_appointment_letter_v1.docx")
    assert "BDT 65,000" in a and "Sunday to Thursday" in a
    p = doc("bd_employment_agreement.pdf")
    assert "Tk. 18,500" in p and "120 days" in p


@pytest.mark.parametrize("name,cat", [("bd_appointment_letter_v1.docx", "appointment_letter"),
                                      ("bd_appointment_letter_v2.docx", "appointment_letter"),
                                      ("bd_employment_agreement.pdf", "employment_agreement"),
                                      ("bd_resignation_letter.docx", "resignation_letter"),
                                      ("lease_agreement_v1.docx", None)])
def test_document_category_detection(name, cat):
    got, phrase = detect_category(doc(name))
    assert got == cat and (phrase is None) == (cat is None)
    assert got is None or got in DOCUMENT_CATEGORIES


def test_banner_is_not_used_as_category_evidence():
    assert detect_category("[FICTIONAL SAMPLE - not a real appointment letter]\nSubject: Resignation from the post of Clerk\nDear Sir,")[0] \
        == "resignation_letter"


def test_letter_boilerplate_detection():
    assert boilerplate_kind("Dear Ms. Rahman,") == "salutation"
    assert boilerplate_kind("Subject: Letter of Appointment") == "subject_line"
    assert boilerplate_kind("Yours sincerely,") == "sign_off"
    assert boilerplate_kind("Authorised Signatory, Human Resources") == "signature_block"
    assert boilerplate_kind("You will be on probation for six months.") is None


def test_clause_units_keep_exact_source_offsets_and_skip_boilerplate(clf):
    c = doc("bd_appointment_letter_v1.docx")
    units, skipped, truncated = clause_units(c, clf, clf.recommended_threshold)
    assert not truncated and {s["kind"] for s in skipped} >= {"subject_line", "banner"}
    assert all(c[u.start:u.end] == u.text for u in units)
    labels = [u.label for u in units if u.label]
    assert set(labels) == set(CLAUSE_LABELS)
    assert any(u.label is None and "duplicate copy" in u.text for u in units)       # not forced into a class
    assert not any("Subject:" in u.text for u in units)
    _, _, tr = clause_units(c, clf, 0.55, max_units=3)
    assert tr is True


def test_mixed_topic_paragraph_is_split(clf):
    text = ("You will be on probation for six (6) months from the date of joining. "
            "Your monthly salary will be BDT 40,000 paid by bank transfer. "
            "Office hours are 9:00 am to 5:00 pm, Sunday to Thursday.")
    units, _, _ = clause_units(text, clf, 0.5)
    assert [u.label for u in units] == ["Probation", "Salary & Compensation", "Working Hours"]
    assert all(u.split_from_paragraph and text[u.start:u.end] == u.text for u in units)


# ---------------------------------------------------------------- information extraction
def test_duration_and_hours_parsing():
    d = durations("a period of six (6) months, then 30 days' notice and two weeks")
    assert [(x["value"], x["unit"]) for x in d] == [(6, "month"), (30, "day"), (2, "week")]
    assert d[0]["months"] == 6 and d[1]["days"] == 30 and d[2]["days"] == 14
    wh = working_hours("Office hours are 9:00 am to 6:00 pm, Sunday to Thursday. You shall work eight (8) hours a day and 48 hours per week.")
    assert wh["hours_per_day"]["value"] == 8 and wh["hours_per_week"]["value"] == 48
    assert wh["time_range"]["value"] == "9:00 am to 6:00 pm" and wh["working_days"]["value"] == "Sunday to Thursday"
    assert notice_parties("Either party may end the employment by giving 30 days' notice.") == ["employee", "employer"]
    assert notice_parties("If you wish to resign, you must give 60 days' notice.") == ["employee"]


def test_notice_terms_are_read_per_sentence():
    from app.nlp.employment_extraction import notice_terms
    text = ("During probation, either party may end the employment by giving 30 days' written notice. "
            "After confirmation, if you wish to resign, you must give 60 days' prior written notice or pay basic salary in lieu of notice.")
    t = notice_terms(text, base=10)
    assert [(x["text"], sorted(x["applies_to"]), x["during_probation"], x["pay_in_lieu"]) for x in t] == \
        [("30 days", ["employee", "employer"], True, False), ("60 days", ["employee"], False, True)]
    assert all(text[x["start"] - 10:x["end"] - 10] == x["text"] for x in t)


def test_extract_from_clause_offsets_point_into_source():
    text = "Your gross monthly salary will be BDT 65,000, consisting of basic salary BDT 39,000."
    ex = extract_from_clause("Salary & Compensation", text, base=100)
    assert [a["value"] for a in ex["amounts"]] == ["BDT 65,000", "BDT 39,000"]
    assert all(text[a["start"] - 100:a["end"] - 100] == a["value"] for a in ex["amounts"])
    ex = extract_from_clause("Employment Terms", "We are pleased to appoint you as Assistant Manager, Accounts in the Finance Department.")
    assert ex["designation"]["value"].startswith("Assistant Manager")


def test_document_level_employment_terms(clf):
    c = doc("bd_appointment_letter_v1.docx")
    units, _, _ = clause_units(c, clf, clf.recommended_threshold)
    cl = [{"index": u.index, "label": u.label, "text": u.text, "start": u.start, "end": u.end, "confidence": u.prediction["confidence"],
           "extracted": extract_from_clause(u.label, u.text, u.start)} for u in units if u.label]
    t = employment_terms(cl)
    assert t["probation_period"]["text"] == "six (6) months" and c[t["probation_period"]["start"]:t["probation_period"]["end"]] == "six (6) months"
    assert t["salary_amounts"][0]["value"] == "BDT 65,000" and c[t["salary_amounts"][0]["start"]:t["salary_amounts"][0]["end"]] == "BDT 65,000"
    n = t["notice_periods"]
    assert [(x["days"], sorted(x["applies_to"]), x["during_probation"]) for x in n] == [(30, ["employee", "employer"], True), (30, ["employee"], False)]
    assert all(c[x["start"]:x["end"]] == x["text"] for x in n)
    assert t["designation"]["value"].startswith("Assistant Manager") and t["time_range"]["value"] == "9:00 am to 6:00 pm"
    assert {e["kind"] for e in t["leave_entitlements"]} >= {"casual", "sick"} or len(t["leave_entitlements"]) >= 2


def test_expected_topics_use_only_the_nine_labels():
    for cat, topics in EXPECTED_TOPICS.items():
        assert cat in DOCUMENT_CATEGORIES and set(topics) <= set(CLAUSE_LABELS)


def test_sentence_split_keeps_taka_amounts_together():
    from app.nlp.preprocess import sentences
    assert sentences("The Employee shall receive a monthly wage of Tk. 18,500 and a bonus. Overtime is paid.") == \
        ["The Employee shall receive a monthly wage of Tk. 18,500 and a bonus.", "Overtime is paid."]
