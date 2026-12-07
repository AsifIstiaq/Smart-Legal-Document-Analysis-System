from flask import Blueprint, jsonify

from app.extensions import db
from app.ml.classifier import get_classifier
from app.models import Document, SearchHistory
from app.nlp.search_engine import search
from app.utils.auth import current_user, token_required
from app.utils.errors import ApiError
from app.utils.validators import require_json

bp = Blueprint("search", __name__, url_prefix="/api/search")


@bp.post("")
@token_required
def run_search():
    b = require_json()
    q = (b.get("query") or "").strip()
    if not 2 <= len(q) <= 300:
        raise ApiError("Query must be 2-300 characters.", 422, "invalid_query")
    docs = Document.query.filter(Document.user_id == current_user().user_id, Document.processing_status.in_(("processed", "analyzed", "analyzing")))
    ids = b.get("document_ids")
    if ids:
        if not isinstance(ids, list):
            raise ApiError("document_ids must be a list.", 422, "invalid_ids")
        docs = docs.filter(Document.document_id.in_([int(i) for i in ids if str(i).isdigit()]))
    corpus = [(d.document_id, d.title, d.text.cleaned_text, {}) for d in docs.all() if d.text]
    clf = get_classifier()
    out = search(q, corpus, clf if clf.is_available() else None, top_k=min(int(b.get("top_k", 8) or 8), 20))
    top = out["results"][0]["document_id"] if out["results"] else None
    db.session.add(SearchHistory(user_id=current_user().user_id, query_text=q, result_count=out["total"], top_document_id=top))
    db.session.commit()
    out["searched_documents"] = len(corpus)
    return jsonify(out)


@bp.get("/history")
@token_required
def history():
    rows = SearchHistory.query.filter_by(user_id=current_user().user_id).order_by(SearchHistory.created_at.desc()).limit(50).all()
    return jsonify(history=[r.to_dict() for r in rows])


@bp.delete("/history")
@token_required
def clear():
    SearchHistory.query.filter_by(user_id=current_user().user_id).delete(); db.session.commit()
    return jsonify(message="Search history cleared.")
