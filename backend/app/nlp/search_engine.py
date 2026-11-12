"""
Offline intelligent search (FR-07):
 query -> query processing (stop-words, lemmas, local legal synonyms) -> TF-IDF cosine + keyword coverage
       -> relevant passage retrieval -> results with source + score.
Retrieval only: nothing is generated that is not in the document. The "explanation" is the best-matching sentence
plus facts (amounts/durations/dates) regex-extracted from the passage.
"""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.nlp.info_extraction import find_facts
from app.nlp.preprocess import sentences, tokens
from app.nlp.segmenter import segment

QUERY_STOP = {"what", "which", "who", "whom", "where", "when", "how", "find", "show", "give", "tell", "list", "me", "about",
              "clause", "clauses", "section", "sections", "condition", "conditions", "requirement", "requirements", "term",
              "terms", "document", "agreement", "contract", "there", "any", "do", "does", "is", "are", "the", "of", "a", "an",
              "in", "to", "for", "and", "or", "my", "our", "please", "can", "i", "we", "s"}

# local, hand-written legal thesaurus (no external model). key lemma -> related lemmas
SYNONYMS = {
    "terminate": ["termination", "cancel", "expire", "end", "notice"], "termination": ["terminate", "cancel", "expire", "end", "notice"],
    "cancel": ["terminate", "termination", "cancellation"], "cancellation": ["cancel", "terminate"],
    "pay": ["payment", "fee", "rent", "invoice", "price", "salary", "deposit", "due"], "payment": ["pay", "fee", "rent", "invoice", "price", "deposit", "due"],
    "fee": ["payment", "pay", "charge", "invoice"], "rent": ["payment", "pay", "deposit"], "price": ["payment", "pay", "fee", "cost"],
    "cost": ["price", "fee", "payment"], "salary": ["wage", "payment", "pay"],
    "confidential": ["confidentiality", "disclose", "disclosure", "proprietary", "secret", "private"],
    "confidentiality": ["confidential", "disclose", "disclosure", "proprietary", "secret"],
    "disclose": ["disclosure", "confidential", "confidentiality"], "secret": ["confidential", "confidentiality", "proprietary"],
    "responsibility": ["obligation", "duty", "shall", "responsible", "liable"], "responsible": ["responsibility", "obligation", "liable", "duty"],
    "obligation": ["responsibility", "duty", "shall", "must"], "duty": ["obligation", "responsibility", "shall"],
    "liability": ["liable", "responsible", "damage", "indemnify"], "liable": ["liability", "responsible", "damage"],
    "penalty": ["interest", "fee", "late", "charge"], "deposit": ["payment", "refundable", "security"],
}
CATEGORY_TERMS = {
    "Payment": {"pay", "payment", "fee", "rent", "price", "cost", "salary", "invoice", "deposit", "compensation"},
    "Termination": {"terminate", "termination", "cancel", "cancellation", "expire", "expiry"},
    "Confidentiality": {"confidential", "confidentiality", "disclose", "disclosure", "secret", "proprietary", "nda", "privacy"},
    "Responsibility / Obligation": {"responsibility", "responsible", "obligation", "duty", "liable", "liability"},
}
MIN_SCORE = 0.18


def process_query(q):
    raw = tokens(q, remove_stop=True, lemmatize=True, keep_numbers=True)
    core = [t for t in raw if t not in QUERY_STOP]
    if not core:
        core = [t for t in raw if t not in ("the", "of", "a", "an")]
    expanded = []
    for t in core:
        for s in SYNONYMS.get(t, []):
            if s not in core and s not in expanded:
                expanded.append(s)
    cats = [c for c, terms in CATEGORY_TERMS.items() if terms & set(core)]
    return {"core_terms": list(dict.fromkeys(core)), "expanded_terms": expanded, "categories": cats}


def _analyzer(text):
    return tokens(text, remove_stop=True, lemmatize=True, keep_numbers=True)


def _best_sentence(passage, terms):
    best, bs = None, -1
    for s in sentences(passage):
        ts = set(tokens(s))
        sc = len(ts & terms)
        if sc > bs:
            best, bs = s, sc
    return best or passage[:300]


def search(query, documents, classifier=None, top_k=8):
    """documents: iterable of (document_id, title, cleaned_text, stored_clauses: {(start,end): (clause_id,type,conf)})."""
    qp = process_query(query)
    if not qp["core_terms"]:
        return {"query": query, "query_processing": qp, "results": [], "total": 0,
                "message": "Please enter a more specific question (e.g. 'termination conditions')."}
    cands = []
    for doc_id, title, text, _ in documents:
        for u in segment(text):
            cands.append((doc_id, title, u))
    if not cands:
        return {"query": query, "query_processing": qp, "results": [], "total": 0,
                "message": "None of your documents has searchable text yet."}
    qtext = " ".join(qp["core_terms"] + qp["expanded_terms"])
    vec = TfidfVectorizer(analyzer=lambda t: t.split(), sublinear_tf=True)
    unit_terms = [_analyzer(c[2].text) for c in cands]
    X = vec.fit_transform([" ".join(ts) for ts in unit_terms])
    q_core = vec.transform([" ".join(qp["core_terms"])])
    q_all = vec.transform([qtext])
    cos = (0.7 * cosine_similarity(X, q_core)[:, 0] + 0.3 * cosine_similarity(X, q_all)[:, 0])

    types = [None] * len(cands)
    if classifier is not None and qp["categories"]:
        try:
            types = classifier.predict([c[2].text for c in cands])
        except Exception:
            pass

    results = []
    core, exp = set(qp["core_terms"]), set(qp["expanded_terms"])
    for k, (doc_id, title, u) in enumerate(cands):
        ts = set(unit_terms[k])
        c_hit, e_hit = core & ts, exp & ts
        if not c_hit and not e_hit:
            continue
        coverage = (len(c_hit) + 0.5 * len(e_hit)) / (len(core) + 0.5 * max(len(exp), 1) * 0.3 + 1e-9)
        coverage = min(1.0, coverage)
        cat_bonus = 0.0
        p = types[k]
        if p and p["label"] in qp["categories"]:
            cat_bonus = 0.15 * p["confidence"]
        score = 0.45 * float(cos[k]) + 0.40 * coverage + cat_bonus
        if score < MIN_SCORE:
            continue
        sent = _best_sentence(u.text, core | exp)
        results.append({
            "document_id": doc_id, "document_title": title, "text": u.text, "location": u.location, "start": u.start, "end": u.end,
            "score": round(score, 4), "tfidf_similarity": round(float(cos[k]), 4), "keyword_coverage": round(coverage, 4),
            "clause_type": p["label"] if p and p["label"] != "Other" else None,
            "matched_terms": sorted(c_hit | e_hit), "best_sentence": sent, "facts": find_facts(u.text)})
    results.sort(key=lambda r: r["score"], reverse=True)
    results = results[:top_k]
    for i, r in enumerate(results, 1):
        r["rank"] = i
    return {"query": query, "query_processing": qp, "results": results, "total": len(results),
            "message": None if results else "No relevant passage was found in your documents for this query."}
