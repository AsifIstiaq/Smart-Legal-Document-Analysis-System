from flask import Blueprint, jsonify

from app.extensions import db
from app.models import Comparison, Document
from app.services.comparison_service import compare_documents
from app.utils.auth import current_user, token_required
from app.utils.errors import ApiError
from app.utils.validators import require_json

bp = Blueprint("comparisons", __name__, url_prefix="/api/comparisons")


def _own_doc(i):
    try:
        i = int(i)
    except (TypeError, ValueError):
        raise ApiError("document_a_id and document_b_id are required integers.", 422, "invalid_ids")
    d = Document.query.filter_by(document_id=i, user_id=current_user().user_id).first()
    if not d:
        raise ApiError("Document %s not found." % i, 404, "not_found")
    return d


@bp.post("")
@token_required
def create():
    b = require_json()
    c = compare_documents(current_user(), _own_doc(b.get("document_a_id")), _own_doc(b.get("document_b_id")))
    return jsonify(comparison=c.to_dict(full=True)), 201


@bp.get("")
@token_required
def list_():
    rows = Comparison.query.filter_by(user_id=current_user().user_id).order_by(Comparison.created_date.desc()).limit(100).all()
    return jsonify(comparisons=[r.to_dict() for r in rows])


def _own_cmp(i):
    c = Comparison.query.filter_by(comparison_id=i, user_id=current_user().user_id).first()
    if not c:
        raise ApiError("Comparison not found.", 404, "not_found")
    return c


@bp.get("/<int:cid>")
@token_required
def get(cid):
    return jsonify(comparison=_own_cmp(cid).to_dict(full=True))


@bp.delete("/<int:cid>")
@token_required
def delete(cid):
    db.session.delete(_own_cmp(cid)); db.session.commit()
    return jsonify(message="Comparison deleted.")
