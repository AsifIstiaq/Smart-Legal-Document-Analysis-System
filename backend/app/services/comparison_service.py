from app.extensions import db
from app.ml.classifier import get_classifier
from app.models import AnalysisResult, Comparison
from app.nlp.comparator import compare_texts
from app.utils.errors import ApiError


def compare_documents(user, doc_a, doc_b):
    if doc_a.document_id == doc_b.document_id:
        raise ApiError("Choose two different documents to compare.", 400, "same_document")
    for d in (doc_a, doc_b):
        if not d.text:
            raise ApiError("'%s' has no extracted text and cannot be compared." % d.title, 422, "no_text")
    clf = get_classifier()
    try:
        clf.predict(["x"])
    except Exception:
        clf = None          # comparison still works without clause-type labels
    try:
        result = compare_texts(doc_a.text.cleaned_text, doc_b.text.cleaned_text, clf)
    except ValueError as e:
        raise ApiError(str(e), 422, "no_text")
    result["document_a"] = {"document_id": doc_a.document_id, "title": doc_a.title}
    result["document_b"] = {"document_id": doc_b.document_id, "title": doc_b.title}
    cmp_ = Comparison(user_id=user.user_id, document_a_id=doc_a.document_id, document_b_id=doc_b.document_id,
                      similarity_score=result["overall_similarity"], result_json=result)
    db.session.add(cmp_); db.session.flush()
    c = result["counts"]
    db.session.add(AnalysisResult(
        document_id=doc_a.document_id, result_type="comparison", similarity_score=result["overall_similarity"], comparison_id=cmp_.comparison_id,
        summary="Compared with '%s': %.1f%% similar; %d modified, %d added, %d removed, %d unchanged clauses."
                % (doc_b.title, result["overall_similarity"], c["modified"], c["added"], c["removed"], c["unchanged"])))
    db.session.commit()
    return cmp_
