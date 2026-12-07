"""Sequence diagram steps 3-6: NLP/ML engine processes the extracted text; results are stored in PostgreSQL.

Workflow per analysis:
  cleaned text -> clause units (boilerplate skipped, mixed-topic paragraphs split) -> nine-class classification
  -> per-clause information extraction -> document category (user choice kept; otherwise rule-based)
  -> extractive summary + facts + parties + keywords -> legal retrieval + review findings -> one DB transaction
"""
import logging

from flask import current_app

from app.domain import ANALYSIS_VERSION, DOCUMENT_CATEGORIES, LABEL_SCHEME
from app.extensions import db
from app.legal.analysis import analyse as legal_analyse
from app.legal.corpus import CorpusError, get_corpus
from app.ml.classifier import ClassifierUnavailable, get_classifier, min_confidence
from app.models import AnalysisResult, Clause, ComplianceFinding, LegalReference
from app.nlp import info_extraction as ie
from app.nlp.clauses import clause_units, detect_category
from app.nlp.employment_extraction import employment_terms, extract_from_clause
from app.nlp.preprocess import NLPResourceError
from app.nlp.summarizer import summarize
from app.utils.errors import ApiError

log = logging.getLogger(__name__)
MAX_UNCLASSIFIED_STORED = 60


def _need_text(doc):
    if doc.processing_status == "failed" or not doc.text:
        raise ApiError("This document has no extracted text (%s)." % (doc.error_message or "processing failed"), 422, "no_text")
    return doc.text.cleaned_text


def _apply_category(doc, cleaned):
    if doc.category_method == "user" and doc.document_category:
        return {"category": doc.document_category, "method": "user", "evidence": None}
    cat, phrase = detect_category(cleaned)
    doc.document_category, doc.category_method = cat, ("rule" if cat else "none")
    return {"category": cat, "method": doc.category_method, "evidence": phrase}


def analyze_document(doc, summary_length="medium"):
    cleaned = _need_text(doc)
    prev = doc.processing_status
    doc.processing_status = "analyzing"; db.session.commit()
    try:
        clf = get_classifier()
        th = min_confidence(current_app.config, clf)
        units, skipped, truncated = clause_units(cleaned, clf, th, current_app.config["MAX_ANALYSIS_UNITS"])
        Clause.query.filter_by(document_id=doc.document_id).delete()           # re-analysis replaces previous clauses
        counts, classified, unclassified, rows = {}, [], [], {}
        for u in units:
            p = u.prediction
            if not u.label:
                if len(unclassified) < MAX_UNCLASSIFIED_STORED:
                    unclassified.append({"text": u.text[:400], "start": u.start, "end": u.end, "location": u.location,
                                         "best_guess": p["predicted_label"], "confidence": p["confidence"]})
                continue
            ex = extract_from_clause(u.label, u.text, u.start)
            row = Clause(document_id=doc.document_id, clause_type=u.label, content=u.text, location=u.location,
                         confidence_score=p["confidence"], start_char=u.start, end_char=u.end, label_scheme=LABEL_SCHEME,
                         model_version=clf.model_version, probabilities={"top": p["top"], "margin": p["margin"]},
                         needs_review=p["needs_review"], extracted=ex or None)
            db.session.add(row); rows[u.index] = row
            counts[u.label] = counts.get(u.label, 0) + 1
            classified.append({"index": u.index, "label": u.label, "text": u.text, "start": u.start, "end": u.end,
                               "confidence": p["confidence"], "extracted": ex, "clause_index": u.index})
        db.session.flush()                                                     # clause ids for the legal links
        cat = _apply_category(doc, cleaned)
        s = summarize(cleaned, summary_length)
        terms = employment_terms(classified)
        res = AnalysisResult(
            document_id=doc.document_id, result_type="analysis", summary=s["summary"], summary_length=s.get("length"),
            key_points={"key_sentences": s["key_sentences"], "conditions": s["conditions"]},
            key_info=ie.key_info(cleaned), parties=ie.parties(cleaned), keywords=ie.keywords(cleaned),
            analysis_version=ANALYSIS_VERSION, model_version=clf.model_version, employment_terms=terms,
            stats={"units_analysed": len(units), "clauses_found": sum(counts.values()), "clause_counts": counts,
                   "needs_review": sum(1 for c in classified if rows[c["index"]].needs_review),
                   "unclassified_count": len(units) - len(classified), "unclassified": unclassified,
                   "boilerplate_skipped": len(skipped), "boilerplate": [dict(b, text=b["text"][:200]) for b in skipped[:20]],
                   "split_paragraph_units": sum(1 for u in units if u.split_from_paragraph), "truncated": truncated,
                   "max_units": current_app.config["MAX_ANALYSIS_UNITS"], "sentence_count": s["sentence_count"],
                   "model": clf.metadata.get("selected_model"), "model_version": clf.model_version, "label_scheme": LABEL_SCHEME,
                   "min_confidence": th, "category": cat})
        db.session.add(res); db.session.flush()
        res.legal_summary = _legal(res, doc, classified, rows, cleaned)
        doc.processing_status = "analyzed"
        doc.error_message = ("Only the first %d passages were analysed (document too long)." % current_app.config["MAX_ANALYSIS_UNITS"]) if truncated else None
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


def _legal(res, doc, classified, rows, cleaned):
    """Legal retrieval is a separate component: if the corpus is missing the analysis still succeeds and says so."""
    try:
        corpus = get_corpus()
        out = legal_analyse(classified, doc.document_category, corpus, cleaned)
    except CorpusError as e:
        log.warning("legal corpus unavailable: %s", e)
        return {"status": "unavailable", "reason": str(e)}
    for r in out["references"]:
        cid = rows[r["clause_index"]].clause_id if r["clause_index"] in rows else None
        db.session.add(LegalReference(result_id=res.result_id, document_id=doc.document_id, clause_id=cid,
                                      **{k: v for k, v in r.items() if k != "clause_index"}))
    for f in out["findings"]:
        cid = rows[f["clause_index"]].clause_id if f.get("clause_index") in rows else None
        db.session.add(ComplianceFinding(result_id=res.result_id, document_id=doc.document_id, clause_id=cid,
                                         **{k: v for k, v in f.items() if k != "clause_index"}))
    return dict(out["summary"], status="ok", applicability=out["applicability"], document_category=doc.document_category,
                document_category_label=DOCUMENT_CATEGORIES.get(doc.document_category))


def regenerate_summary(doc, length):
    cleaned = _need_text(doc)
    s = summarize(cleaned, length)
    res = AnalysisResult(document_id=doc.document_id, result_type="summary", summary=s["summary"], summary_length=s.get("length"),
                         key_points={"key_sentences": s["key_sentences"], "conditions": s["conditions"]},
                         stats={"sentence_count": s["sentence_count"]}, analysis_version=ANALYSIS_VERSION)
    db.session.add(res); db.session.commit()
    return res


def latest_result(doc, types=("analysis", "summary")):
    return (AnalysisResult.query.filter(AnalysisResult.document_id == doc.document_id, AnalysisResult.result_type.in_(types))
            .order_by(AnalysisResult.generated_date.desc(), AnalysisResult.result_id.desc()).first())


def legal_view(doc):
    """Latest legal analysis of a document: summary + references + findings (each with its clause snapshot)."""
    r = latest_result(doc, ("analysis",))
    if not r:
        raise ApiError("This document has not been analysed yet.", 404, "no_analysis")
    if not r.legal_summary:
        raise ApiError("This analysis was made before legal analysis existed. Re-analyse the document.", 404, "no_legal_analysis")
    return {"result_id": r.result_id, "generated_date": r.generated_date.isoformat() if r.generated_date else None,
            "summary": r.legal_summary, "references": [x.to_dict() for x in r.legal_references],
            "findings": [x.to_dict() for x in r.findings]}
