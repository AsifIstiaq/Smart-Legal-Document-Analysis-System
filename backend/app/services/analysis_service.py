"""Sequence diagram steps 3-6: NLP/ML engine processes the extracted text; results are stored in PostgreSQL."""
import logging

from flask import current_app

from app.extensions import db
from app.ml.classifier import ClassifierUnavailable, get_classifier
from app.models import AnalysisResult, Clause
from app.nlp import info_extraction as ie
from app.nlp.preprocess import NLPResourceError
from app.nlp.segmenter import segment
from app.nlp.summarizer import summarize
from app.utils.errors import ApiError

log = logging.getLogger(__name__)


def _need_text(doc):
    if doc.processing_status == "failed" or not doc.text:
        raise ApiError("This document has no extracted text (%s)." % (doc.error_message or "processing failed"), 422, "no_text")
    return doc.text.cleaned_text


def analyze_document(doc, summary_length="medium"):
    cleaned = _need_text(doc)
    prev = doc.processing_status
    doc.processing_status = "analyzing"; db.session.commit()
    try:
        clf = get_classifier()
        units = segment(cleaned)
        preds = clf.predict([u.text for u in units], min_confidence=current_app.config["CLAUSE_MIN_CONFIDENCE"])
        Clause.query.filter_by(document_id=doc.document_id).delete()           # re-analysis replaces previous clauses
        counts = {}
        for u, p in zip(units, preds):
            if p["label"] == "Other":
                continue
            db.session.add(Clause(document_id=doc.document_id, clause_type=p["label"], content=u.text, location=u.location,
                                  confidence_score=p["confidence"], start_char=u.start, end_char=u.end))
            counts[p["label"]] = counts.get(p["label"], 0) + 1
        s = summarize(cleaned, summary_length)
        res = AnalysisResult(
            document_id=doc.document_id, result_type="analysis", summary=s["summary"], summary_length=s.get("length"),
            key_points={"key_sentences": s["key_sentences"], "conditions": s["conditions"]},
            key_info=ie.key_info(cleaned), parties=ie.parties(cleaned), keywords=ie.keywords(cleaned),
            stats={"units_analysed": len(units), "clauses_found": sum(counts.values()), "clause_counts": counts,
                   "sentence_count": s["sentence_count"], "model": clf.metadata.get("selected_model"),
                   "min_confidence": current_app.config["CLAUSE_MIN_CONFIDENCE"]})
        db.session.add(res)
        doc.processing_status, doc.error_message = "analyzed", None
        db.session.commit()
        return res
    except (ClassifierUnavailable, NLPResourceError) as e:
        db.session.rollback(); d = db.session.get(type(doc), doc.document_id)
        d.processing_status = prev if prev != "analyzing" else "processed"; db.session.commit()
        raise ApiError(str(e), 503, "model_unavailable")
    except ApiError:
        raise
    except Exception as e:
        db.session.rollback(); log.exception("analysis failed")
        d = db.session.get(type(doc), doc.document_id)
        d.processing_status, d.error_message = "failed", "Analysis failed: %s" % type(e).__name__
        db.session.commit()
        raise ApiError("Analysis failed unexpectedly. The error was logged.", 500, "analysis_failed")


def regenerate_summary(doc, length):
    cleaned = _need_text(doc)
    s = summarize(cleaned, length)
    res = AnalysisResult(document_id=doc.document_id, result_type="summary", summary=s["summary"], summary_length=s.get("length"),
                         key_points={"key_sentences": s["key_sentences"], "conditions": s["conditions"]},
                         stats={"sentence_count": s["sentence_count"]})
    db.session.add(res); db.session.commit()
    return res


def latest_result(doc, types=("analysis", "summary")):
    return (AnalysisResult.query.filter(AnalysisResult.document_id == doc.document_id, AnalysisResult.result_type.in_(types))
            .order_by(AnalysisResult.generated_date.desc(), AnalysisResult.result_id.desc()).first())
