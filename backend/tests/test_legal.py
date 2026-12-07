"""Legal retrieval component: corpus integrity, no invented citations, could-not-verify behaviour, missing information vs
inconsistency, and the full API workflow upload -> analyse -> clauses -> legal (real PostgreSQL)."""
import hashlib
import json
import re
import shutil
from pathlib import Path

import pytest

from app.domain import CLAUSE_LABELS, DOCUMENT_CATEGORIES
from app.legal.analysis import DISCLAIMER, analyse
from app.legal.corpus import CorpusError, LegalCorpus
from app.models.analysis import FINDING_TYPES
from tests.conftest import upload

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "legal_corpus"
SUPPLIED = ROOT / "machine_learning" / "datasets" / "bd_employment" / "supplied"


@pytest.fixture(scope="module")
def corpus():
    return LegalCorpus(CORPUS)


def _cl(i, label, text, **ex):
    return {"index": i, "label": label, "text": text, "start": i * 1000, "end": i * 1000 + len(text), "confidence": 0.9, "extracted": ex}


# ---------------------------------------------------------------- corpus
def test_corpus_is_the_supplied_file_unchanged(corpus):
    info = corpus.info()
    raw = (CORPUS / "legal_references.jsonl").read_bytes()
    assert info["integrity_ok"] and info["records_file_sha256"] == hashlib.sha256(raw).hexdigest()
    assert info["records"] == len([ln for ln in raw.decode().splitlines() if ln.strip()]) == 19
    assert info["records_with_excerpt"] == 5          # s.4, s.4(8), s.5, s.26 (opening words), s.27
    assert all(p.verification_required for p in corpus.all())
    assert set(info["topics_without_provisions"]) == {"Responsibilities", "Confidentiality"}


def test_every_record_maps_to_exactly_one_key_and_topics_are_valid(corpus):
    keys = [p.key for p in corpus.all()]
    assert len(keys) == len(set(keys))
    for p in corpus.all():
        assert set(p.topic_labels) <= set(CLAUSE_LABELS)
        assert p.source_url.startswith("http")


def test_corpus_mismatch_fails_loudly(tmp_path):
    shutil.copy(CORPUS / "legal_references.jsonl", tmp_path)
    man = json.loads((CORPUS / "corpus_manifest.json").read_text())
    man["provisions"].append(dict(man["provisions"][0], key="INVENTED-s999", match={"legal_document_prefix": "Imaginary Act", "section": "999"}))
    (tmp_path / "corpus_manifest.json").write_text(json.dumps(man))
    with pytest.raises(CorpusError):
        LegalCorpus(tmp_path).info()
    assert not LegalCorpus(tmp_path / "missing").is_available()


def test_search_is_grounded(corpus):
    hits = corpus.search("probation period")
    assert hits and hits[0][0].key.startswith("BLA2006-s4") and "probation" in hits[0][2]
    assert corpus.search("dinosaur fossils excavation") == []


# ---------------------------------------------------------------- rules
def test_citations_only_reference_corpus_keys(corpus):
    cl = [_cl(0, "Probation", "You will be on probation for nine (9) months.", durations=[{"text": "nine (9) months", "months": 9, "days": 270}]),
          _cl(1, "Notice Period", "If you wish to resign you must give 90 days' notice.", durations=[{"text": "90 days'", "months": 3, "days": 90}], applies_to=["employee"]),
          _cl(2, "Working Hours", "You shall work 10 hours a day.", hours_per_day={"value": 10, "text": "10 hours a day"}),
          _cl(3, "Leave & Holidays", "Female employees are entitled to maternity leave."),
          _cl(4, "Confidentiality", "You shall not disclose confidential information.")]
    out = analyse(cl, "appointment_letter", corpus, " ".join(c["text"] for c in cl))
    keys = {p.key for p in corpus.all()}
    assert {r["provision_key"] for r in out["references"]} <= keys
    assert {f["provision_key"] for f in out["findings"] if f["provision_key"]} <= keys
    assert {f["finding_type"] for f in out["findings"]} <= set(FINDING_TYPES)
    for r in out["references"]:
        p = corpus.get(r["provision_key"])
        assert r["section"] == p.section and r["legal_document"] == p.legal_document and r["corpus_version"] == corpus.version
        assert r["relevance_reason"].startswith("Potentially relevant because")
    assert not any(r["clause_index"] == 4 for r in out["references"])          # no provision on confidentiality -> no link
    assert "Confidentiality" in out["summary"]["topics_without_provisions"]
    assert out["summary"]["disclaimer"] == DISCLAIMER and "not legal advice" in DISCLAIMER


def test_numeric_checks_only_against_captured_excerpts(corpus):
    cl = [_cl(0, "Probation", "You will be on probation for nine (9) months.", durations=[{"text": "nine (9) months", "months": 9, "days": 270}]),
          _cl(1, "Notice Period", "If you wish to resign you must give 90 days' notice.", durations=[{"text": "90 days'", "months": 3, "days": 90}], applies_to=["employee"]),
          _cl(2, "Working Hours", "You shall work 10 hours a day.", hours_per_day={"value": 10, "text": "10 hours a day"})]
    f = {(x["finding_type"], x["provision_key"]): x for x in analyse(cl, "appointment_letter", corpus)["findings"]}
    assert ("potential_inconsistency", "BLA2006-s4-8") in f and corpus.get("BLA2006-s4-8").has_excerpt
    assert ("potential_inconsistency", "BLA2006-s27") in f and corpus.get("BLA2006-s27").has_excerpt
    assert f[("potential_inconsistency", "BLA2006-s27")]["evidence"]["reference_value"] == "60 days"
    # no excerpt for s.100 -> 10 hours a day is NOT called a violation, only "could not verify"
    assert ("could_not_verify", "BLA2006-s100") in f and not corpus.get("BLA2006-s100").has_excerpt
    assert not any(t == "potential_inconsistency" and k == "BLA2006-s100" for t, k in f)
    for x in f.values():
        assert not re.search(r"\b(?:is|are) (?:non-?compliant|compliant|illegal|unlawful|a violation)\b", x["message"], re.I)


def test_matching_values_produce_no_inconsistency(corpus):
    cl = [_cl(0, "Notice Period", "If you wish to resign you must give 60 days' notice.", durations=[{"text": "60 days'", "months": 2, "days": 60}], applies_to=["employee"]),
          _cl(1, "Probation", "Probation is three (3) months.", durations=[{"text": "three (3) months", "months": 3, "days": 90}])]
    types = {x["finding_type"] for x in analyse(cl, "appointment_letter", corpus)["findings"]}
    assert "potential_inconsistency" not in types and "differs_from_reference" not in types


def test_resignation_check_uses_the_post_probation_period(corpus):
    from app.nlp.employment_extraction import extract_from_clause
    text = ("During probation, either party may end the employment by giving 30 days' written notice. "
            "After confirmation, if you wish to resign, you must give 60 days' prior written notice.")
    c = _cl(0, "Notice Period", text, **extract_from_clause("Notice Period", text))
    f = analyse([c], "appointment_letter", corpus)["findings"]
    assert not any(x["provision_key"] == "BLA2006-s27" for x in f)          # 60 days after confirmation matches the excerpt
    emp = [x for x in f if x["title"] == "Employer notice period could not be verified"]
    assert len(emp) == 1 and "during probation" in emp[0]["message"]


def test_missing_information_is_separate_from_inconsistency(corpus):
    out = analyse([_cl(0, "Salary & Compensation", "Your monthly salary will be BDT 40,000.")], "appointment_letter", corpus)
    miss = [f for f in out["findings"] if f["finding_type"] == "missing_information"]
    assert {f["topic"] for f in miss} == set(__import__("app.domain", fromlist=["x"]).EXPECTED_TOPICS["appointment_letter"]) - {"Salary & Compensation"}
    assert all(f["severity"] == "info" and "not a legal violation" in f["message"] and f["provision_key"] is None for f in miss)
    assert not any(f["finding_type"] == "missing_information" for f in analyse([], "other", corpus)["findings"])


def test_applicability_notes_and_conflicting_sources(corpus):
    cl = [_cl(0, "Employment Terms", "We appoint you as General Manager.", designation={"value": "General Manager"}),
          _cl(1, "Leave & Holidays", "You are entitled to maternity leave.")]
    out = analyse(cl, None, corpus, "The factory is located in the Dhaka Export Processing Zone.")
    a = " ".join(out["applicability"])
    assert "'worker'" in a and "managerial" in a and "export processing" in a and "could not be determined" in a
    assert any(f["finding_type"] == "conflicting_sources" and f["provision_key"] == "CONFLICT-2023-AMENDMENT" for f in out["findings"])


def test_dismissal_clause_is_not_matched_to_s26_as_if_covered(corpus):
    cl = [_cl(0, "Termination", "The Company may terminate your employment for misconduct after an inquiry.", grounds_mentioned=["misconduct"])]
    out = analyse(cl, "appointment_letter", corpus)
    assert any(f["finding_type"] == "could_not_verify" and "dismissal" in f["title"].lower() for f in out["findings"])
    for r in out["references"]:
        if r["provision_key"] == "BLA2006-s26":
            assert "OTHER THAN by dismissal" in r["relevance_reason"]


# ---------------------------------------------------------------- API workflow
def test_upload_analyse_legal_workflow(client, auth):
    r = upload(client, auth, "bd_appointment_letter_v2.docx", analyze=True, source_note="fictional test letter")
    assert r.status_code == 201, r.get_json()
    j = r.get_json(); did = j["document"]["document_id"]
    assert j["document"]["document_category"] == "appointment_letter" and j["document"]["source_metadata"]["user_source_note"] == "fictional test letter"
    assert j["analysis"]["legal_summary"]["status"] == "ok" and j["analysis"]["employment_terms"]["probation_period"]["months"] == 9
    lg = client.get("/api/documents/%d/legal" % did, headers=auth)
    assert lg.status_code == 200
    L = lg.get_json()["legal"]
    types = {f["finding_type"] for f in L["findings"]}
    assert "potential_inconsistency" in types                 # 9-month probation vs captured s.4(8) excerpt
    assert any(f["provision_key"] == "BLA2006-s4-8" and f["clause_id"] for f in L["findings"] if f["finding_type"] == "potential_inconsistency")
    assert L["references"] and all(x["provision_key"] and x["section"] and x["corpus_version"] for x in L["references"])
    assert L["summary"]["disclaimer"] and L["summary"]["applicability"]
    cl = client.get("/api/documents/%d/clauses" % did, headers=auth).get_json()
    linked = [c for c in cl["clauses"] if c["legal_references"]]
    assert linked and all(c["clause_type"] in CLAUSE_LABELS for c in cl["clauses"])
    text = client.get("/api/documents/%d/text" % did, headers=auth).get_json()
    t = text.get("cleaned_text") or text.get("text", {}).get("cleaned_text")
    assert all(t[c["start_char"]:c["end_char"]] == c["content"] for c in cl["clauses"])       # source highlighting offsets
    dash = client.get("/api/dashboard", headers=auth).get_json()
    assert dash["stats"]["legal_references"] == len(L["references"]) and dash["category_breakdown"]["appointment_letter"] == 1
    assert dash["stats"]["review_items"] == dash["finding_counts"]["potential_inconsistency"] >= 1
    assert set(dash["clause_label_counts"]) == set(CLAUSE_LABELS)      # (JSON object keys are sorted by Flask)


def test_user_category_is_kept_and_validated(client, auth):
    r = upload(client, auth, "bd_resignation_letter.docx", document_category="termination_letter")
    did = r.get_json()["document"]["document_id"]
    assert r.get_json()["document"]["category_method"] == "user"
    assert upload(client, auth, "bd_resignation_letter.docx", document_category="nonsense").status_code in (400, 422)
    client.post("/api/documents/%d/analyze" % did, headers=auth)
    assert client.get("/api/documents/%d" % did, headers=auth).get_json()["document"]["document_category"] == "termination_letter"
    p = client.put("/api/documents/%d" % did, json={"document_category": "resignation_letter"}, headers=auth)
    assert p.status_code == 200 and p.get_json()["document"]["document_category"] == "resignation_letter"
    assert client.put("/api/documents/%d" % did, json={"document_category": "bogus"}, headers=auth).status_code in (400, 422)
    assert client.put("/api/documents/%d" % did, json={}, headers=auth).status_code == 422
    lst = client.get("/api/documents?category=resignation_letter", headers=auth).get_json()
    assert lst["total"] == 1


def test_legal_endpoints(client, auth, auth2):
    assert client.get("/api/legal/corpus").status_code == 401
    c = client.get("/api/legal/corpus", headers=auth).get_json()
    assert c["corpus"]["records"] == 19 and len(c["provisions"]) == 19
    assert client.get("/api/legal/provisions/BLA2006-s27", headers=auth).get_json()["provision"]["excerpt"]
    assert client.get("/api/legal/provisions/INVENTED-1", headers=auth).status_code == 404
    s = client.get("/api/legal/search?q=annual leave", headers=auth).get_json()
    assert s["total"] and s["results"][0]["key"] == "BLA2006-s117"
    assert client.get("/api/legal/search?q=x", headers=auth).status_code == 422
    none = client.get("/api/legal/search?q=dinosaur", headers=auth).get_json()
    assert none["total"] == 0 and "does not mean no law applies" in none["message"]
    did = upload(client, auth, "bd_resignation_letter.docx").get_json()["document"]["document_id"]
    assert client.get("/api/documents/%d/legal" % did, headers=auth).status_code == 404       # not analysed yet
    assert client.get("/api/documents/%d/legal" % did, headers=auth2).status_code in (403, 404)  # other user's document


def test_taxonomy_endpoint_and_frontend_labels_agree(client):
    t = client.get("/api/meta/taxonomy").get_json()
    assert t["clause_labels"] == CLAUSE_LABELS and set(t["document_categories"]) == set(DOCUMENT_CATEGORIES)
    js = (ROOT / "frontend" / "src" / "utils" / "format.js").read_text(encoding="utf-8")
    block = re.search(r"export const CLAUSE_ORDER = \[(.*?)\]", js, re.S).group(1)
    assert re.findall(r'"([^"]+)"', block) == CLAUSE_LABELS
    cats = re.search(r"export const DOCUMENT_CATEGORIES = \{(.*?)\}", js, re.S).group(1)
    assert set(re.findall(r"(\w+):", cats)) == set(DOCUMENT_CATEGORIES)
