"""Dashboard, history, ML endpoints and health check."""
import shutil

from flask import Blueprint, current_app, jsonify
from sqlalchemy import func, text

from app.extensions import db
from app.domain import ANALYSIS_VERSION, CLAUSE_LABELS, DOCUMENT_CATEGORIES, LABEL_SCHEME, LEGACY_LABEL_SCHEME, LEGACY_LABELS
from app.legal.corpus import get_corpus
from app.ml.classifier import ClassifierUnavailable, get_classifier, min_confidence
from app.models import AnalysisResult, Clause, Comparison, ComplianceFinding, Document, LegalReference, SearchHistory
from app.nlp.preprocess import check_nltk_resources
from app.utils.auth import current_user, token_required
from app.utils.errors import ApiError
from app.utils.validators import require_json

bp = Blueprint("misc", __name__, url_prefix="/api")


@bp.get("/health")
def health():
    checks = {}
    try:
        db.session.execute(text("select 1")); checks["database"] = "ok"
    except Exception as e:
        checks["database"] = "error: %s" % type(e).__name__
    try:
        get_classifier().metadata; checks["classifier"] = "ok"
    except ClassifierUnavailable as e:
        checks["classifier"] = "unavailable: %s" % e
    corpus = get_corpus()
    checks["legal_corpus"] = ("ok" if corpus.integrity_ok else "ok (records file changed since manifest was written)") if corpus.is_available() \
        else "missing (legal analysis disabled)"
    miss = check_nltk_resources()
    checks["nltk_resources"] = "ok" if not miss else "missing: " + ", ".join(miss)
    try:
        import spacy
        spacy.load("en_core_web_sm"); checks["spacy_model"] = "ok"
    except Exception:
        checks["spacy_model"] = "missing (party extraction falls back to patterns only)"
    ok = checks["database"] == "ok" and checks["classifier"] == "ok" and checks["nltk_resources"] == "ok"
    return jsonify(status="ok" if ok else "degraded", checks=checks, offline=True, analysis_version=ANALYSIS_VERSION), (200 if ok else 503)


@bp.get("/meta/taxonomy")
def taxonomy():
    """Labels and categories used by model, DB and UI (single source: app/domain.py)."""
    return jsonify(clause_labels=CLAUSE_LABELS, label_scheme=LABEL_SCHEME, legacy_label_scheme=LEGACY_LABEL_SCHEME,
                   legacy_labels=LEGACY_LABELS, document_categories=DOCUMENT_CATEGORIES, analysis_version=ANALYSIS_VERSION)


@bp.get("/dashboard")
@token_required
def dashboard():
    uid = current_user().user_id
    docs = Document.query.filter_by(user_id=uid)
    ids = [d for (d,) in db.session.query(Document.document_id).filter_by(user_id=uid)]
    by_status = dict(db.session.query(Document.processing_status, func.count()).filter_by(user_id=uid).group_by(Document.processing_status).all())
    clause_total = Clause.query.filter(Clause.document_id.in_(ids)).count() if ids else 0
    analyses = AnalysisResult.query.filter(AnalysisResult.document_id.in_(ids)).count() if ids else 0
    events = []
    for d in docs.order_by(Document.upload_date.desc()).limit(10):
        events.append({"type": "upload", "text": "Uploaded '%s'" % d.title, "at": d.upload_date.isoformat(), "document_id": d.document_id})
    if ids:
        for r in AnalysisResult.query.filter(AnalysisResult.document_id.in_(ids), AnalysisResult.result_type != "comparison") \
                .order_by(AnalysisResult.generated_date.desc()).limit(10):
            events.append({"type": r.result_type, "text": ("Analysed '%s'" if r.result_type == "analysis" else "Generated summary for '%s'") % r.document.title,
                           "at": r.generated_date.isoformat(), "document_id": r.document_id})
    for c in Comparison.query.filter_by(user_id=uid).order_by(Comparison.created_date.desc()).limit(10):
        events.append({"type": "comparison", "text": "Compared '%s' with '%s' (%.1f%% similar)" % (c.doc_a.title, c.doc_b.title, c.similarity_score),
                       "at": c.created_date.isoformat(), "comparison_id": c.comparison_id})
    for s in SearchHistory.query.filter_by(user_id=uid).order_by(SearchHistory.created_at.desc()).limit(10):
        events.append({"type": "search", "text": "Searched \"%s\" (%d results)" % (s.query_text, s.result_count), "at": s.created_at.isoformat()})
    events.sort(key=lambda e: e["at"], reverse=True)
    label_counts, by_category, findings, needs_review = {}, {}, {}, 0
    if ids:
        label_counts = dict(db.session.query(Clause.clause_type, func.count()).filter(Clause.document_id.in_(ids), Clause.label_scheme == LABEL_SCHEME)
                            .group_by(Clause.clause_type).all())
        needs_review = Clause.query.filter(Clause.document_id.in_(ids), Clause.needs_review.is_(True)).count()
        by_category = {(k or "undetermined"): v for k, v in db.session.query(Document.document_category, func.count())
                       .filter(Document.user_id == uid).group_by(Document.document_category).all()}
        # findings of the LATEST analysis of each document only (older analyses stay in history)
        latest = (db.session.query(AnalysisResult.document_id, func.max(AnalysisResult.result_id).label("rid"))
                  .filter(AnalysisResult.document_id.in_(ids), AnalysisResult.result_type == "analysis").group_by(AnalysisResult.document_id).subquery())
        findings = dict(db.session.query(ComplianceFinding.finding_type, func.count()).join(latest, ComplianceFinding.result_id == latest.c.rid)
                        .group_by(ComplianceFinding.finding_type).all())
        legal_refs = db.session.query(func.count(LegalReference.reference_id)).join(latest, LegalReference.result_id == latest.c.rid).scalar()
    else:
        legal_refs = 0
    return jsonify(
        stats={"documents": len(ids), "analysed_documents": by_status.get("analyzed", 0), "failed_documents": by_status.get("failed", 0),
               "clauses": clause_total, "analyses": analyses, "comparisons": Comparison.query.filter_by(user_id=uid).count(),
               "searches": SearchHistory.query.filter_by(user_id=uid).count(), "clauses_needing_review": needs_review,
               "legal_references": legal_refs, "review_items": findings.get("potential_inconsistency", 0)},
        status_breakdown=by_status, clause_label_counts={l: label_counts.get(l, 0) for l in CLAUSE_LABELS},
        category_breakdown=by_category, finding_counts=findings,
        recent_documents=[d.to_dict(detail=True) for d in docs.order_by(Document.upload_date.desc()).limit(5)],
        recent_activity=events[:10])


@bp.get("/analysis/history")
@token_required
def analysis_history():
    uid = current_user().user_id
    rows = (AnalysisResult.query.join(Document).filter(Document.user_id == uid)
            .order_by(AnalysisResult.generated_date.desc(), AnalysisResult.result_id.desc()).limit(200).all())
    slim = []
    for r in rows:
        d = r.to_dict(with_title=True); d.pop("key_info", None); d.pop("parties", None); d.pop("keywords", None); d.pop("key_points", None)
        slim.append(d)
    return jsonify(history=slim)


@bp.post("/ml/classify")
@token_required
def classify():
    b = require_json()
    texts = b.get("texts") or ([b["text"]] if b.get("text") else [])
    if not texts or not isinstance(texts, list) or len(texts) > 50 or any(not isinstance(t, str) or not t.strip() for t in texts):
        raise ApiError("Provide 'text' (string) or 'texts' (list of up to 50 strings).", 422, "invalid_text")
    try:
        clf = get_classifier()
        th = min_confidence(current_app.config, clf)
        preds = clf.predict([t[:5000] for t in texts], th)
    except ClassifierUnavailable as e:
        raise ApiError(str(e), 503, "model_unavailable")
    return jsonify(predictions=[dict(p, text=t[:200]) for p, t in zip(preds, texts)], min_confidence=th, model_version=clf.model_version)


@bp.get("/ml/model-info")
@token_required
def model_info():
    try:
        m = get_classifier().metadata
    except ClassifierUnavailable as e:
        raise ApiError(str(e), 503, "model_unavailable")
    keep = ["model_version", "label_scheme", "selected_model", "labels", "display_order", "recommended_min_confidence", "trained_rows",
            "trained_rows_by_source", "sklearn_version", "data_summary", "caveats", "abstention_test", "diagnostic_cross_author_transfer"]
    out = {k: m.get(k) for k in keep}
    out["validation"] = {k: (m.get("validation") or {}).get(k) for k in ("selected", "selected_model_metrics", "baselines_on_validation")}
    out["test"] = {name: {k: v for k, v in r.items() if k not in ("errors", "classification_report_text")} for name, r in (m.get("test") or {}).items()}
    out["training_config"] = m.get("training_config")
    return jsonify(model=out, categories=CLAUSE_LABELS)
