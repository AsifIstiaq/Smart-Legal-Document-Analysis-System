"""
Train + evaluate the NINE-CLASS Bangladesh employment clause classifier.

    clause text -> ml_features_text() (same function as inference) -> TF-IDF -> Linear SVM
                -> sigmoid calibration (group-aware CV folds) -> label + probability

Data sources (each row keeps its source_type; results are reported per source, never pooled silently):
  * synthetic_template  machine_learning/datasets/bd_employment/template_clauses.csv  (project-authored)
  * synthetic_supplied  .../supplied/synthetic/clauses.csv                            (supplied dataset, fictional)
  * authentic           .../supplied/processed/employment_clauses.csv                 (EMPTY in dataset v0.1)
    Rows whose annotation_notes say "WEAK" (keyword pre-labels) are excluded unless --allow-weak-labels.

Protocol (no test data is ever used for training, feature selection, tuning or threshold choice):
  1. Splits are by document / template family (given in the data files). The script asserts that no
     document or family id appears in two splits, and removes test rows that are near-duplicates of any
     training row (word 3-shingle Jaccard >= 0.8), reporting how many.
  2. Hyper-parameters (C, n-gram range) are chosen by macro-F1 on the VALIDATION split, model fit on TRAIN.
  3. The abstention threshold is chosen on VALIDATION (in-scope validation clauses + out-of-scope boilerplate).
  4. The final model is refit on TRAIN + VALIDATION with the chosen settings and evaluated ONCE on TEST.
  5. A separate diagnostic (not used for any choice) trains on template data only and scores all 46 supplied
     synthetic clauses ("cross-author transfer").

Usage (from the repository root, backend venv active):
    python machine_learning/datasets/bd_employment/build_template_corpus.py   # regenerate the template corpus
    python machine_learning/training/train.py
    python machine_learning/training/train.py --authentic-csv path/to/reviewed_real_clauses.csv
"""
import argparse
import csv
import hashlib
import json
import platform
import re
import sys
import time
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import scipy
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import ComplementNB
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.domain import CLAUSE_LABELS, LABEL_SCHEME  # noqa: E402
from app.nlp.preprocess import ml_features_text  # noqa: E402  (identical code path at inference)

DS = ROOT / "machine_learning" / "datasets" / "bd_employment"
MODELS = ROOT / "machine_learning" / "models"
EVAL = ROOT / "machine_learning" / "evaluation"
MODEL_VERSION = "bdemp-tfidf-linsvc-1.0.0"
RANDOM_STATE = 42
C_GRID = [0.1, 0.3, 1.0, 3.0, 10.0]
NGRAMS = [(1, 1), (1, 2)]
THRESHOLDS = [round(x, 2) for x in np.arange(0.20, 0.81, 0.05)]
NEAR_DUP = 0.8


# ----------------------------------------------------------------------------------------------- data loading
def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest() if Path(p).exists() else None


def read_csv(p):
    if not Path(p).exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_rows(authentic_csv, allow_weak):
    rows, skipped = [], Counter()
    for r in read_csv(DS / "template_clauses.csv"):
        rows.append(dict(text=r["clause_text"], label=r["clause_label"], split=r["split"], group=r["split_group"],
                         source="synthetic_template", row_id=r["clause_id"]))
    for r in read_csv(DS / "supplied" / "synthetic" / "clauses.csv"):
        rows.append(dict(text=r["clause_text"], label=r["clause_label"], split=r["split"], group=r["document_id"],
                         source="synthetic_supplied", row_id=r["clause_id"]))
    real_files = [DS / "supplied" / "processed" / "employment_clauses.csv"] + ([Path(authentic_csv)] if authentic_csv else [])
    for p in real_files:
        for r in read_csv(p):
            if (r.get("source_type") or "").lower().startswith("synthetic"):
                skipped["synthetic row in authentic file"] += 1; continue
            if not r.get("clause_label"):
                skipped["unlabelled"] += 1; continue
            if "WEAK" in (r.get("annotation_notes") or "") and not allow_weak:
                skipped["weak keyword pre-label (not human-reviewed)"] += 1; continue
            rows.append(dict(text=r["clause_text"], label=r["clause_label"], split=r["split"], group=r["document_id"],
                             source="authentic", row_id=r["clause_id"]))
    abstain = [dict(text=r["clause_text"], split=r["split"], group=r["split_group"], row_id=r["clause_id"])
               for r in read_csv(DS / "abstention_sentences.csv")]
    bad = {r["label"] for r in rows} - set(CLAUSE_LABELS)
    assert not bad, "unknown labels: %s" % bad
    bad_split = {r["split"] for r in rows} - {"train", "validation", "test"}
    assert not bad_split, "unknown splits: %s" % bad_split
    return rows, abstain, dict(skipped)


def shingles(t, k=3):
    w = re.sub(r"[^a-z0-9 ]", " ", t.lower()).split()
    return {" ".join(w[i:i + k]) for i in range(max(len(w) - k + 1, 1))}


def leakage_checks(rows):
    """Asserts document/family-level separation; drops test/validation rows that near-duplicate a training row."""
    by_group = {}
    for r in rows:
        key = (r["source"], r["group"])
        assert by_group.setdefault(key, r["split"]) == r["split"], "group %s appears in two splits" % (key,)
    train_sh = [shingles(r["text"]) for r in rows if r["split"] == "train"]
    removed = Counter()
    keep = []
    for r in rows:
        if r["split"] != "train":
            s = shingles(r["text"])
            mx = max((len(s & t) / len(s | t) for t in train_sh), default=0)
            if mx >= NEAR_DUP:
                removed["%s/%s" % (r["source"], r["split"])] += 1
                continue
        keep.append(r)
    return keep, dict(removed)


# ----------------------------------------------------------------------------------------------- modelling
def svm(C, groups, X, y):
    cv = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=RANDOM_STATE).split(X, y, groups))
    return CalibratedClassifierCV(LinearSVC(C=C, class_weight="balanced", random_state=RANDOM_STATE, max_iter=10000),
                                  method="sigmoid", cv=cv)


def vectorizer(ngram):
    return TfidfVectorizer(ngram_range=ngram, sublinear_tf=True, min_df=1)


def summary_metrics(y, p):
    out = {"n": int(len(y)), "accuracy": round(accuracy_score(y, p), 4)}
    for avg in ("macro", "weighted"):
        pr, rc, f, _ = precision_recall_fscore_support(y, p, labels=sorted(set(y)), average=avg, zero_division=0)
        out.update({"precision_%s" % avg: round(pr, 4), "recall_%s" % avg: round(rc, 4), "f1_%s" % avg: round(f, 4)})
    out["labels_present"] = sorted(set(y), key=CLAUSE_LABELS.index)
    out["labels_absent"] = [l for l in CLAUSE_LABELS if l not in set(y)]
    out["note"] = "macro averages are over the labels present in this subset only"
    return out


def full_eval(y, p):
    m = summary_metrics(y, p)
    rep = classification_report(y, p, labels=CLAUSE_LABELS, zero_division=0, output_dict=True)
    m["per_class"] = {l: {k: round(v, 4) if isinstance(v, float) else v for k, v in rep[l].items()} for l in CLAUSE_LABELS}
    m["confusion_matrix"] = {"labels": CLAUSE_LABELS, "rows_true_cols_pred": confusion_matrix(y, p, labels=CLAUSE_LABELS).tolist()}
    m["classification_report_text"] = classification_report(y, p, labels=[l for l in CLAUSE_LABELS if l in set(y) | set(p)], zero_division=0)
    return m


def select_threshold(proba, y_true, classes, abstain_proba):
    """Objective on VALIDATION: mean of (in-scope accepted-and-correct rate, out-of-scope abstention rate)."""
    best, table = None, []
    top, arg = proba.max(1), proba.argmax(1)
    correct = np.array([classes[i] == t for i, t in zip(arg, y_true)])
    a_top = abstain_proba.max(1) if len(abstain_proba) else np.array([])
    for th in THRESHOLDS:
        acc_ok = float(np.mean(correct & (top >= th)))
        rej = float(np.mean(a_top < th)) if len(a_top) else 0.0
        score = 0.5 * acc_ok + 0.5 * rej
        table.append({"threshold": th, "in_scope_accepted_correct": round(acc_ok, 4), "out_of_scope_abstained": round(rej, 4), "objective": round(score, 4)})
        if best is None or score > best[0] + 1e-9:
            best = (score, th)
    return best[1], table


def abstention_eval(model, vec, texts_in, y_in, texts_out, th):
    P = model.predict_proba(vec.transform([ml_features_text(t) for t in texts_in]))
    cls = list(model.classes_)
    top, arg = P.max(1), P.argmax(1)
    acc = np.array([cls[i] == t for i, t in zip(arg, y_in)])
    res = {"threshold": th, "in_scope_n": len(texts_in), "in_scope_coverage": round(float(np.mean(top >= th)), 4),
           "in_scope_selective_accuracy": round(float(acc[top >= th].mean()) if (top >= th).any() else 0.0, 4)}
    if texts_out:
        Q = model.predict_proba(vec.transform([ml_features_text(t) for t in texts_out]))
        res.update({"out_of_scope_n": len(texts_out), "out_of_scope_abstained": round(float(np.mean(Q.max(1) < th)), 4)})
    return res


def md_table(m):
    lines = ["| Label | Precision | Recall | F1 | Support |", "|---|---:|---:|---:|---:|"]
    for l in CLAUSE_LABELS:
        c = m["per_class"][l]
        lines.append("| %s | %.3f | %.3f | %.3f | %d |" % (l, c["precision"], c["recall"], c["f1-score"], c["support"]))
    return "\n".join(lines)


def md_cm(m):
    ab = ["EmpT", "Sal", "Hrs", "Leave", "Prob", "Term", "Notice", "Resp", "Conf"]
    lines = ["| true \\ pred | " + " | ".join(ab) + " |", "|---|" + "---:|" * len(ab)]
    for l, row in zip(ab, m["confusion_matrix"]["rows_true_cols_pred"]):
        lines.append("| %s | " % l + " | ".join(str(v) for v in row) + " |")
    return "\n".join(lines)


# ----------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--authentic-csv", help="extra human-reviewed REAL clauses (dataset schema incl. split column)")
    ap.add_argument("--allow-weak-labels", action="store_true", help="include WEAK keyword pre-labels (not recommended)")
    a = ap.parse_args()
    t0 = time.time()

    rows, abstain, skipped = load_rows(a.authentic_csv, a.allow_weak_labels)
    rows, near_dups_removed = leakage_checks(rows)
    for r in rows:
        r["feat"] = ml_features_text(r["text"])
    for r in abstain:
        r["feat"] = ml_features_text(r["text"])

    def part(split, sources=None):
        return [r for r in rows if r["split"] == split and (sources is None or r["source"] in sources)]

    train, val, test = part("train"), part("validation"), part("test")
    dist = {s: {src: dict(Counter(r["label"] for r in rows if r["split"] == s and r["source"] == src))
                for src in ("synthetic_template", "synthetic_supplied", "authentic")} for s in ("train", "validation", "test")}
    groups = {s: {src: len({r["group"] for r in rows if r["split"] == s and r["source"] == src})
                  for src in ("synthetic_template", "synthetic_supplied", "authentic")} for s in ("train", "validation", "test")}
    print("rows train/val/test:", len(train), len(val), len(test), "| near-duplicates removed from eval:", near_dups_removed)

    Xtr_t, ytr = [r["feat"] for r in train], np.array([r["label"] for r in train])
    gtr = np.array(["%s:%s" % (r["source"], r["group"]) for r in train])
    Xva_t, yva = [r["feat"] for r in val], np.array([r["label"] for r in val])

    # ---- 2. hyper-parameter selection on VALIDATION (fit on TRAIN only)
    tuning, best = [], None
    for ng in NGRAMS:
        v = vectorizer(ng); Xtr = v.fit_transform(Xtr_t); Xva = v.transform(Xva_t)
        for C in C_GRID:
            m = svm(C, gtr, Xtr, ytr).fit(Xtr, ytr)
            f = f1_score(yva, m.predict(Xva), average="macro", zero_division=0)
            tuning.append({"ngram_range": list(ng), "C": C, "validation_f1_macro": round(f, 4)})
            if best is None or f > best[0] + 1e-9:
                best = (f, ng, C)
    _, NG, C = best
    print("selected on validation: ngram=%s C=%s (macro-F1 %.4f)" % (NG, C, best[0]))
    baselines = {}
    v = vectorizer(NG); Xtr = v.fit_transform(Xtr_t); Xva = v.transform(Xva_t)
    for name, clf in {"complement_naive_bayes": ComplementNB(alpha=0.3),
                      "logistic_regression": LogisticRegression(C=10, max_iter=3000, class_weight="balanced")}.items():
        baselines[name] = summary_metrics(yva, clf.fit(Xtr, ytr).predict(Xva))

    # ---- 3. abstention threshold on VALIDATION
    m_tr = svm(C, gtr, Xtr, ytr).fit(Xtr, ytr)
    val_selected = summary_metrics(yva, m_tr.predict(Xva))
    a_val = [r["feat"] for r in abstain if r["split"] == "validation"]
    th, th_table = select_threshold(m_tr.predict_proba(Xva), yva, list(m_tr.classes_),
                                    m_tr.predict_proba(v.transform(a_val)) if a_val else np.zeros((0, 9)))
    th = float(th)
    print("selected abstention threshold on validation:", th)

    # ---- 4. final refit on TRAIN + VALIDATION, single evaluation on TEST
    fit_rows = train + val
    Xf_t, yf = [r["feat"] for r in fit_rows], np.array([r["label"] for r in fit_rows])
    gf = np.array(["%s:%s" % (r["source"], r["group"]) for r in fit_rows])
    vec = vectorizer(NG); Xf = vec.fit_transform(Xf_t)
    model = svm(C, gf, Xf, yf).fit(Xf, yf)
    assert list(model.classes_) == sorted(CLAUSE_LABELS), model.classes_

    test_results = {}
    for name, srcs in {"synthetic_template_test": {"synthetic_template"}, "synthetic_supplied_test": {"synthetic_supplied"},
                       "all_synthetic_test": {"synthetic_template", "synthetic_supplied"}, "authentic_test": {"authentic"}}.items():
        rs = part("test", srcs)
        if not rs:
            test_results[name] = {"n": 0, "status": "NOT EVALUATED: no rows (dataset v0.1 contains 0 authentic annotated documents)"
                                  if name == "authentic_test" else "no rows"}
            continue
        y = [r["label"] for r in rs]
        p = model.predict(vec.transform([r["feat"] for r in rs]))
        test_results[name] = full_eval(y, p)
        test_results[name]["documents_or_families"] = len({r["group"] for r in rs})
        test_results[name]["errors"] = [{"id": r["row_id"], "text": r["text"], "true": t, "pred": q} for r, t, q in zip(rs, y, p) if t != q]
        if len(rs) < 50:
            test_results[name]["small_sample_warning"] = "Only %d clauses: one error changes accuracy by %.1f points." % (len(rs), 100 / len(rs))
    a_test = [r["text"] for r in abstain if r["split"] == "test"]
    t_all = part("test", {"synthetic_template", "synthetic_supplied"})
    abst = abstention_eval(model, vec, [r["text"] for r in t_all], [r["label"] for r in t_all], a_test, th)

    # ---- 5. diagnostic: cross-author transfer (template-only model -> all supplied synthetic clauses)
    tpl_rows = [r for r in fit_rows if r["source"] == "synthetic_template"]
    syn_all = [r for r in rows if r["source"] == "synthetic_supplied"]
    v2 = vectorizer(NG); X2 = v2.fit_transform([r["feat"] for r in tpl_rows])
    m2 = svm(C, np.array([r["group"] for r in tpl_rows]), X2, np.array([r["label"] for r in tpl_rows])).fit(X2, [r["label"] for r in tpl_rows])
    transfer = full_eval([r["label"] for r in syn_all], m2.predict(v2.transform([r["feat"] for r in syn_all])))
    transfer["caveat"] = ("Diagnostic only, not used for any decision. The template author had read SYN001-SYN008 before writing "
                          "the templates, so this transfer score is optimistic. Both sources are synthetic.")

    # ---- save artefacts (repository convention: models/tfidf_vectorizer.joblib + models/clause_classifier.joblib)
    MODELS.mkdir(parents=True, exist_ok=True); EVAL.mkdir(parents=True, exist_ok=True)
    joblib.dump(vec, MODELS / "tfidf_vectorizer.joblib")
    joblib.dump(model, MODELS / "clause_classifier.joblib")
    config = {
        "model_version": MODEL_VERSION, "label_scheme": LABEL_SCHEME, "labels": CLAUSE_LABELS,
        "features": "app.nlp.preprocess.ml_features_text (lower-case, money/number placeholders, Bengali digits->ASCII, "
                    "stop-words minus protected legal words, WordNet lemmas)",
        "vectorizer": {"type": "TfidfVectorizer", "ngram_range": list(NG), "sublinear_tf": True, "min_df": 1},
        "classifier": {"type": "LinearSVC", "C": C, "class_weight": "balanced", "max_iter": 10000,
                       "calibration": "CalibratedClassifierCV(method='sigmoid', cv=3 x StratifiedGroupKFold by document/template family)"},
        "selection": {"hyperparameters": "macro-F1 on validation split", "grid": {"C": C_GRID, "ngram_range": [list(n) for n in NGRAMS]},
                      "abstention_threshold": "validation objective = 0.5*in-scope accepted&correct + 0.5*out-of-scope abstained",
                      "final_fit": "train + validation"},
        "random_state": RANDOM_STATE, "near_duplicate_threshold_jaccard_3shingle": NEAR_DUP,
        "data_files_sha256": {"template_clauses.csv": sha256(DS / "template_clauses.csv"),
                              "abstention_sentences.csv": sha256(DS / "abstention_sentences.csv"),
                              "supplied/synthetic/clauses.csv": sha256(DS / "supplied" / "synthetic" / "clauses.csv"),
                              "supplied/processed/employment_clauses.csv": sha256(DS / "supplied" / "processed" / "employment_clauses.csv")},
        "environment": {"python": platform.python_version(), "sklearn": sklearn.__version__, "numpy": np.__version__, "scipy": scipy.__version__},
    }
    meta = {
        "model_version": MODEL_VERSION, "label_scheme": LABEL_SCHEME, "selected_model": "svm_linear_calibrated",
        "labels": list(model.classes_), "display_order": CLAUSE_LABELS, "recommended_min_confidence": th,
        "sklearn_version": sklearn.__version__, "trained_rows": int(len(fit_rows)),
        "trained_rows_by_source": dict(Counter(r["source"] for r in fit_rows)),
        "data_summary": {"label_distribution": dist, "documents_or_families": groups, "skipped_rows": skipped,
                         "near_duplicates_removed_from_evaluation": near_dups_removed,
                         "authentic_documents": 0 if not any(r["source"] == "authentic" for r in rows) else len({r["group"] for r in rows if r["source"] == "authentic"})},
        "validation": {"tuning_grid_results": tuning, "selected": {"C": C, "ngram_range": list(NG)}, "selected_model_metrics": val_selected,
                       "baselines_on_validation": baselines, "threshold_table": th_table},
        "test": test_results, "abstention_test": abst, "diagnostic_cross_author_transfer": transfer,
        "training_config": config, "training_seconds": round(time.time() - t0, 1),
        "caveats": [
            "NO AUTHENTIC DATA: the supplied dataset (v0.1) contains 0 real annotated documents, so real-world accuracy is UNKNOWN.",
            "All training and test data are synthetic (project-authored templates + 8 fictional supplied documents).",
            "Template test families are unseen in training, but share the template author's style; scores are optimistic.",
            "The supplied synthetic test split is one document (SYN002, 6 clauses, 6 of 9 labels); its numbers are anecdotal.",
            "Clause boundaries in uploaded documents are heuristic; errors there are not measured here.",
        ],
    }
    (MODELS / "metrics.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    (MODELS / "training_config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (EVAL / "evaluation_report.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    for name, res in list(test_results.items()) + [("diagnostic_cross_author_transfer", transfer)]:
        if res.get("confusion_matrix"):
            with open(EVAL / ("confusion_matrix_%s.csv" % name), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f); w.writerow(["true\\pred"] + CLAUSE_LABELS)
                for l, row in zip(CLAUSE_LABELS, res["confusion_matrix"]["rows_true_cols_pred"]):
                    w.writerow([l] + row)
    write_markdown(meta)
    print(json.dumps({k: {kk: test_results[k].get(kk) for kk in ("n", "accuracy", "f1_macro", "f1_weighted", "status")} for k in test_results}, indent=1))
    print("abstention:", abst)
    print("transfer:", {k: transfer[k] for k in ("n", "accuracy", "f1_macro")})
    print("Saved model to", MODELS)


def write_markdown(meta):
    t, v = meta["test"], meta["validation"]
    L = ["# Model evaluation report - nine-class employment clause classifier", "",
         "_Generated by `machine_learning/training/train.py`; every number below is read from `evaluation_report.json`._", "",
         "## Headline", "",
         "> **There is no authentic (real-world) test data.** The supplied Bangladesh Employment Dataset v0.1 contains **0 real "
         "annotated documents**. All results below are on **synthetic** text and say little about accuracy on real appointment "
         "letters or agreements. Do not cite them as real-world performance.", "",
         "| Item | Value |", "|---|---|",
         "| Model version | `%s` |" % meta["model_version"], "| Label scheme | `%s` (9 labels) |" % meta["label_scheme"],
         "| Model | TF-IDF (%s-grams, sublinear) + Linear SVM (C=%s, class_weight=balanced) + sigmoid calibration |" % (
             "-".join(map(str, v["selected"]["ngram_range"])), v["selected"]["C"]),
         "| Trained on | %d clauses (%s) = train + validation |" % (meta["trained_rows"], ", ".join("%s: %d" % kv for kv in meta["trained_rows_by_source"].items())),
         "| Abstention threshold (chosen on validation) | %.2f |" % meta["recommended_min_confidence"], "",
         "## Test results by source", "", "| Test set | Clauses | Docs / families | Accuracy | Macro P | Macro R | Macro F1 | Weighted F1 |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name in ("synthetic_template_test", "synthetic_supplied_test", "all_synthetic_test", "authentic_test"):
        r = t[name]
        if not r.get("accuracy") and r.get("n", 0) == 0:
            L.append("| %s | 0 | 0 | - | - | - | - | - (%s) |" % (name, r.get("status", "")))
        else:
            L.append("| %s | %d | %d | %.3f | %.3f | %.3f | %.3f | %.3f |" % (name, r["n"], r["documents_or_families"], r["accuracy"], r["precision_macro"],
                                                                        r["recall_macro"], r["f1_macro"], r["f1_weighted"]))
    L += ["", "Macro averages are computed over the labels present in each subset. `synthetic_supplied_test` is a single "
          "document (SYN002) with %d clauses and only these labels: %s." % (t["synthetic_supplied_test"].get("n", 0), ", ".join(t["synthetic_supplied_test"].get("labels_present", []))), ""]
    allt = t["all_synthetic_test"]
    L += ["## Per-class results (all synthetic test clauses)", "", md_table(allt), "", "### Confusion matrix (all synthetic test clauses)", "", md_cm(allt), "",
          "### Classification report", "", "```", allt["classification_report_text"].rstrip(), "```", "",
          "### Misclassified test clauses", ""]
    for name in ("synthetic_template_test", "synthetic_supplied_test"):
        for e in t[name].get("errors", []):
            L.append("- `%s` true **%s**, predicted **%s**: %s" % (e["id"], e["true"], e["pred"], e["text"]))
    if not any(t[n].get("errors") for n in ("synthetic_template_test", "synthetic_supplied_test")):
        L.append("- none")
    ab = meta["abstention_test"]
    L += ["", "## Abstention (out-of-scope boilerplate)", "",
          "The model has exactly nine classes; passages below the threshold are reported as *unclassified* instead of being forced into a class.", "",
          "| Measure (test) | Value |", "|---|---:|", "| Threshold | %.2f |" % ab["threshold"],
          "| In-scope clauses kept (coverage) | %.3f of %d |" % (ab["in_scope_coverage"], ab["in_scope_n"]),
          "| Accuracy on kept in-scope clauses | %.3f |" % ab["in_scope_selective_accuracy"],
          "| Out-of-scope sentences correctly left unclassified | %.3f of %d |" % (ab.get("out_of_scope_abstained", 0), ab.get("out_of_scope_n", 0)), "",
          "## Validation (used for model selection only)", "", "| ngram | C | validation macro-F1 |", "|---|---:|---:|"]
    for g in v["tuning_grid_results"]:
        L.append("| %s | %s | %.4f |" % ("-".join(map(str, g["ngram_range"])), g["C"], g["validation_f1_macro"]))
    L += ["", "Baselines on validation (context only): " + "; ".join("%s macro-F1 %.3f" % (k, b["f1_macro"]) for k, b in v["baselines_on_validation"].items()), ""]
    tr = meta["diagnostic_cross_author_transfer"]
    L += ["## Diagnostic: cross-author transfer", "",
          "Model trained on project templates only, scored on all %d supplied synthetic clauses: accuracy **%.3f**, macro-F1 **%.3f**. %s" % (tr["n"], tr["accuracy"], tr["f1_macro"], tr["caveat"]), "",
          "## Data and leakage controls", "",
          "- Splits are at document level (supplied data) or template-family level (template data); the script asserts no id crosses splits.",
          "- Near-duplicates of training rows removed from evaluation: %s." % (meta["data_summary"]["near_duplicates_removed_from_evaluation"] or "none"),
          "- Test data was not used for training, feature selection, hyper-parameter tuning or threshold selection.",
          "- Rows skipped while loading: %s." % (meta["data_summary"]["skipped_rows"] or "none"), "",
          "## Caveats", ""] + ["- " + c for c in meta["caveats"]]
    (EVAL / "MODEL_EVALUATION_REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
