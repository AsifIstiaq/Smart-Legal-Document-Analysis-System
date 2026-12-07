from flask import Blueprint, jsonify, request, send_file

from app.extensions import db
from app.models import Clause, Document
from app.services import analysis_service as an
from app.services import document_service as ds
from app.utils.auth import current_user, token_required
from app.utils.errors import ApiError
from app.utils.validators import require_json, truthy

bp = Blueprint("documents", __name__, url_prefix="/api/documents")
MIME = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


def owned_document(doc_id):
    """Authorization: a document the caller does not own is reported as 404 (existence is not leaked)."""
    d = Document.query.filter_by(document_id=doc_id, user_id=current_user().user_id).first()
    if not d:
        raise ApiError("Document not found.", 404, "not_found")
    return d


@bp.post("")
@token_required
def upload():
    f = request.files.get("file")
    if f is None or not f.filename:
        raise ApiError("No file provided (multipart field name must be 'file').", 400, "no_file")
    doc = ds.store_and_process(current_user(), f, (request.form.get("title") or "").strip() or None,
                               (request.form.get("document_category") or "").strip() or None,
                               (request.form.get("source_note") or "").strip() or None)
    out = {"document": doc.to_dict(detail=True)}
    if truthy(request.form.get("analyze")) and doc.processing_status == "processed":
        try:
            out["analysis"] = an.analyze_document(doc).to_dict()
        except ApiError as e:
            out["analysis_error"] = e.message
        db.session.refresh(doc); out["document"] = doc.to_dict(detail=True)
    return jsonify(out), 201


@bp.get("")
@token_required
def list_documents():
    q = Document.query.filter_by(user_id=current_user().user_id)
    s = (request.args.get("q") or "").strip()
    if s:
        q = q.filter(Document.title.ilike("%" + s.replace("%", "\\%").replace("_", "\\_") + "%"))
    if request.args.get("status"):
        q = q.filter(Document.processing_status == request.args["status"])
    if request.args.get("category"):
        q = q.filter(Document.document_category == request.args["category"])
    docs = q.order_by(Document.upload_date.desc()).all()
    return jsonify(documents=[d.to_dict(detail=True) for d in docs], total=len(docs))


@bp.get("/<int:doc_id>")
@token_required
def get_document(doc_id):
    return jsonify(document=owned_document(doc_id).to_dict(detail=True))


@bp.put("/<int:doc_id>")
@token_required
def rename(doc_id):
    """Rename and/or set the document category. A category set here is kept by later analyses (category_method=user)."""
    d, body = owned_document(doc_id), require_json()
    if "title" not in body and "document_category" not in body:
        raise ApiError("Provide 'title' and/or 'document_category'.", 422, "invalid_update")
    if "title" in body:
        title = (body.get("title") or "").strip()
        if not 1 <= len(title) <= 255:
            raise ApiError("Title must be 1-255 characters.", 422, "invalid_title")
        d.title = title
    if "document_category" in body:
        cat = ds.valid_category(body.get("document_category"))
        d.document_category, d.category_method = cat, ("user" if cat else None)
        if d.source_metadata is not None:
            d.source_metadata = dict(d.source_metadata, declared_category=cat)
    db.session.commit()
    return jsonify(document=d.to_dict(detail=True))


@bp.delete("/<int:doc_id>")
@token_required
def delete(doc_id):
    ds.delete_document(owned_document(doc_id))
    return jsonify(message="Document deleted.")


@bp.get("/<int:doc_id>/file")
@token_required
def download(doc_id):
    d = owned_document(doc_id)
    return send_file(ds.safe_path(d.file_path), mimetype=MIME[d.file_type], as_attachment=True, download_name=d.original_filename or d.title)


@bp.get("/<int:doc_id>/text")
@token_required
def text(doc_id):
    d = owned_document(doc_id)
    if not d.text:
        raise ApiError(d.error_message or "No text has been extracted from this document.", 422, "no_text")
    t = d.text
    return jsonify(document_id=d.document_id, raw_text=t.raw_text, cleaned_text=t.cleaned_text, page_count=t.page_count,
                   word_count=t.word_count, sentence_count=t.sentence_count)


@bp.post("/<int:doc_id>/analyze")
@token_required
def analyze(doc_id):
    d = owned_document(doc_id)
    body = request.get_json(silent=True) or {}
    res = an.analyze_document(d, body.get("summary_length", "medium"))
    return jsonify(document=d.to_dict(detail=True), analysis=res.to_dict()), 200


@bp.get("/<int:doc_id>/analysis")
@token_required
def analysis(doc_id):
    d = owned_document(doc_id)
    r = an.latest_result(d, ("analysis",))
    if not r:
        raise ApiError("This document has not been analysed yet.", 404, "no_analysis")
    return jsonify(document=d.to_dict(detail=True), analysis=r.to_dict())


@bp.get("/<int:doc_id>/legal")
@token_required
def legal(doc_id):
    d = owned_document(doc_id)
    return jsonify(document=d.to_dict(detail=True), legal=an.legal_view(d))


@bp.get("/<int:doc_id>/clauses")
@token_required
def clauses(doc_id):
    d = owned_document(doc_id)
    cl = Clause.query.filter_by(document_id=d.document_id).order_by(Clause.start_char).all()
    latest = an.latest_result(d, ("analysis",))
    refs = {}
    if latest:
        for r in latest.legal_references:
            if r.clause_id:
                refs.setdefault(r.clause_id, []).append({"provision_key": r.provision_key, "section": r.section, "heading": r.heading,
                                                         "relevance_score": r.relevance_score, "text_status": r.text_status})
    out = []
    for c in cl:
        x = c.to_dict(); x["legal_references"] = refs.get(c.clause_id, []); out.append(x)
    grouped = {}
    for x in out:
        grouped.setdefault(x["clause_type"], []).append(x)
    stats = (latest.stats or {}) if latest else {}
    return jsonify(document=d.to_dict(detail=True), clauses=out, grouped=grouped, counts={k: len(v) for k, v in grouped.items()},
                   analysed=d.processing_status == "analyzed", legacy=any(c.is_legacy for c in cl),
                   unclassified=stats.get("unclassified", []), unclassified_count=stats.get("unclassified_count", 0),
                   min_confidence=stats.get("min_confidence"))


@bp.get("/<int:doc_id>/summary")
@token_required
def summary(doc_id):
    d = owned_document(doc_id)
    r = an.latest_result(d)
    if not r:
        raise ApiError("No summary yet. Analyse the document first.", 404, "no_summary")
    history = [x.to_dict() for x in d.results if x.result_type in ("analysis", "summary")]
    return jsonify(document=d.to_dict(), summary=r.to_dict(), history=[{"result_id": h["result_id"], "generated_date": h["generated_date"],
                   "summary_length": h["summary_length"]} for h in history])


@bp.post("/<int:doc_id>/summary")
@token_required
def make_summary(doc_id):
    d = owned_document(doc_id)
    length = (request.get_json(silent=True) or {}).get("length", "medium")
    if length not in ("short", "medium", "long"):
        raise ApiError("length must be short, medium or long.", 422, "invalid_length")
    return jsonify(summary=an.regenerate_summary(d, length).to_dict()), 201
