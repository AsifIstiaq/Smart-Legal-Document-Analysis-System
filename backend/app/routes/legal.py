"""Read-only access to the supplied Bangladesh labour-law reference corpus (retrieval, never generation)."""
from flask import Blueprint, jsonify, request

from app.legal.corpus import CorpusError, get_corpus
from app.utils.auth import token_required
from app.utils.errors import ApiError

bp = Blueprint("legal", __name__, url_prefix="/api/legal")


def _corpus():
    c = get_corpus()
    try:
        c.info()
    except CorpusError as e:
        raise ApiError(str(e), 503, "corpus_unavailable")
    return c


@bp.get("/corpus")
@token_required
def corpus_info():
    c = _corpus()
    return jsonify(corpus=c.info(), provisions=[p.to_dict() for p in c.all()])


@bp.get("/provisions/<key>")
@token_required
def provision(key):
    p = _corpus().get(key)
    if not p:
        raise ApiError("No provision with key '%s' in the supplied corpus." % key, 404, "not_in_corpus")
    return jsonify(provision=p.to_dict())


@bp.get("/search")
@token_required
def search():
    q = (request.args.get("q") or "").strip()
    if not 2 <= len(q) <= 300:
        raise ApiError("Query must be 2-300 characters.", 422, "invalid_query")
    c = _corpus()
    hits = c.search(q)
    return jsonify(query=q, corpus_version=c.version, total=len(hits),
                   results=[dict(p.to_dict(), score=s, matched_terms=m) for p, s, m in hits],
                   message=None if hits else "No record in the supplied corpus matches this query. This does not mean no law applies.")
