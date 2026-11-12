"""
Backward-compatible aliases for the endpoints of the three earlier prototypes
(Week-4 /upload, Week-5 /analyze, Week-6 /summarize /search /compare).
They now REQUIRE authentication (the originals were open to anyone) and delegate to the unified services.
"""
from flask import Blueprint, jsonify, request

from app.ml.classifier import get_classifier
from app.models import Document
from app.nlp.comparator import compare_texts
from app.nlp.search_engine import search as search_engine
from app.nlp.summarizer import summarize
from app.routes import documents as docs_routes
from app.services import analysis_service as an
from app.utils.auth import current_user, token_required
from app.utils.errors import ApiError
from app.utils.validators import require_json

bp = Blueprint("legacy", __name__)


@bp.post("/upload")
@token_required
def upload():
    return docs_routes.upload()


@bp.post("/analyze")
@token_required
def analyze():
    b = require_json()
    d = docs_routes.owned_document(b.get("document_id"))
    an.analyze_document(d)
    return jsonify(message="Analysis completed", clauses=[c.to_dict() for c in d.clauses])


@bp.post("/summarize")
@token_required
def summarize_():
    b = require_json()
    if b.get("document_id"):
        d = docs_routes.owned_document(b["document_id"])
        return jsonify(summary=an.regenerate_summary(d, b.get("length", "medium")).summary)
    if not b.get("text"):
        raise ApiError("'text' or 'document_id' required.", 400, "invalid")
    return jsonify(summary=summarize(b["text"], b.get("length", "medium"))["summary"])


@bp.post("/search")
@token_required
def search_():
    b = require_json()
    if not b.get("query") or not b.get("document_text"):
        raise ApiError("'query' and 'document_text' required.", 400, "invalid")
    clf = get_classifier()
    return jsonify(search_engine(b["query"], [(0, "text", b["document_text"], {})], clf if clf.is_available() else None))


@bp.post("/compare")
@token_required
def compare_():
    b = require_json()
    if not b.get("document1") or not b.get("document2"):
        raise ApiError("'document1' and 'document2' required.", 400, "invalid")
    r = compare_texts(b["document1"], b["document2"])
    return jsonify(similarity_percentage=r["overall_similarity"], **r)
