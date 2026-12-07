"""
Document comparison (FR-06): TF-IDF + cosine similarity at BOTH document level and clause level.

 1. Segment each document into clause units.
 2. Fit TF-IDF on all units, build the cosine-similarity matrix A x B.
 3. Greedy best-first alignment of units (threshold MATCH_MIN).
 4. aligned & identical -> unchanged; aligned & different -> modified (word-level diff + detected value changes);
    unaligned A -> removed; unaligned B -> added.
The overall similarity is reported separately and is never used on its own to decide clause changes.
"""
import difflib
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.nlp.info_extraction import DATE, DURATION, MONEY, PERCENT
from app.nlp.preprocess import tokens
from app.nlp.segmenter import segment

MATCH_MIN = 0.45
_WS = re.compile(r"\s+")
NUM_TOKEN = r"\s+|\d(?:[\d,]*\d)?(?:\.\d+)?|\w+|[^\w\s]"


def _norm(t):
    return _WS.sub(" ", t.strip().lower())


def _analyzer(text):
    return tokens(text, remove_stop=False, lemmatize=True, keep_numbers=True)  # digits matter: 30 vs 60 days


def word_diff(a, b):
    ta, tb = re.findall(NUM_TOKEN, a), re.findall(NUM_TOKEN, b)
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    segs = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        segs.append({"type": {"equal": "equal", "delete": "delete", "insert": "insert", "replace": "replace"}[op],
                     "a": "".join(ta[i1:i2]), "b": "".join(tb[j1:j2])})
    return segs


def _facts(text):
    return {"amount": [m.group(0).strip() for m in MONEY.finditer(text)],
            "duration": [m.group(0).strip() for m in DURATION.finditer(text)],
            "date": [m.group(0).strip() for m in DATE.finditer(text)],
            "percentage": [m.group(0).strip() for m in PERCENT.finditer(text)]}


def detect_changes(a, b):
    """Human-readable value changes between two aligned clauses, e.g. duration 30 days -> 60 days."""
    fa, fb = _facts(a), _facts(b)
    out = []
    for kind in ("amount", "duration", "date", "percentage"):
        la, lb = [x.lower() for x in fa[kind]], [x.lower() for x in fb[kind]]
        # align the value sequences, so [30 days, 30 days] -> [30 days, 60 days] reads "changed from 30 days to 60 days"
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, la, lb, autojunk=False).get_opcodes():
            if op == "equal":
                continue
            rem, add = fa[kind][i1:i2], fb[kind][j1:j2]
            for i in range(max(len(rem), len(add))):
                f, t = (rem[i] if i < len(rem) else None), (add[i] if i < len(add) else None)
                out.append({"kind": kind, "from": f, "to": t,
                            "description": "%s %s" % (kind.capitalize(), ("changed from %s to %s" % (f, t)) if f and t else ("removed: %s" % f) if f else ("added: %s" % t))})
    return out


def compare_texts(text_a, text_b, classifier=None):
    ua, ub = segment(text_a), segment(text_b)
    if not ua or not ub:
        raise ValueError("One of the documents has no analysable text.")
    corpus = [u.text for u in ua] + [u.text for u in ub]
    vec = TfidfVectorizer(analyzer=_analyzer, sublinear_tf=True)
    X = vec.fit_transform(corpus)
    Xa, Xb = X[: len(ua)], X[len(ua):]
    sim = cosine_similarity(Xa, Xb)

    # document-level similarity (TF-IDF of the full texts, vocabulary fit on both)
    v2 = TfidfVectorizer(analyzer=_analyzer, sublinear_tf=True)
    D = v2.fit_transform([text_a, text_b])
    overall = float(cosine_similarity(D[0:1], D[1:2])[0][0])

    pairs = sorted(((sim[i, j], i, j) for i in range(len(ua)) for j in range(len(ub)) if sim[i, j] >= MATCH_MIN), reverse=True)
    ma, mb, matched = {}, {}, []
    for s, i, j in pairs:
        if i in ma or j in mb:
            continue
        ma[i], mb[j] = j, i
        matched.append((i, j, float(s)))

    types = {}
    if classifier is not None:
        try:
            preds = classifier.predict([u.text for u in ua] + [u.text for u in ub], min_confidence=classifier.recommended_threshold)
            types = {("a", i): preds[i] for i in range(len(ua))}
            types.update({("b", j): preds[len(ua) + j] for j in range(len(ub))})
        except Exception:
            types = {}

    def ctype(side, idx):
        p = types.get((side, idx))
        return p["label"] if p and p["label"] else None

    def ref(u):
        return {"text": u.text, "location": u.location, "index": u.index, "start": u.start, "end": u.end}

    items = []
    for i, j, s in matched:
        a, b = ua[i], ub[j]
        same = _norm(a.text) == _norm(b.text)
        item = {"status": "unchanged" if same else "modified", "similarity": 100.0 if same else min(99.9, round(s * 100, 1)), "a": ref(a), "b": ref(b),
                "clause_type": ctype("a", i) or ctype("b", j), "_key": i}
        if not same:
            item["diff"] = word_diff(a.text, b.text)
            item["changes"] = detect_changes(a.text, b.text)
            ct = item["clause_type"]
            item["description"] = ("%s clause modified" % ct) if ct else "Clause modified"
            if item["changes"]:
                item["description"] += ": " + "; ".join(c["description"] for c in item["changes"])
        items.append(item)
    for i, u in enumerate(ua):
        if i not in ma:
            items.append({"status": "removed", "similarity": 0, "a": ref(u), "b": None, "clause_type": ctype("a", i),
                          "description": "Clause removed from the updated version", "_key": i})
    by_b = sorted(matched, key=lambda m: m[1])
    for j, u in enumerate(ub):
        if j in mb:
            continue
        prev = [m for m in by_b if m[1] < j]
        key = (prev[-1][0] + 0.5 + j * 1e-4) if prev else (-1 + j * 1e-4)
        items.append({"status": "added", "similarity": 0, "a": None, "b": ref(u), "clause_type": ctype("b", j),
                      "description": "Clause added in the updated version", "_key": key})
    items.sort(key=lambda x: x["_key"])
    for k, it in enumerate(items):
        it.pop("_key"); it["id"] = k
    counts = {s: sum(1 for it in items if it["status"] == s) for s in ("unchanged", "modified", "added", "removed")}
    return {"overall_similarity": round(overall * 100, 2), "counts": counts, "items": items,
            "units": {"a": len(ua), "b": len(ub)}, "method": "TF-IDF (word 1-gram, sublinear tf) + cosine similarity; greedy clause alignment"}
