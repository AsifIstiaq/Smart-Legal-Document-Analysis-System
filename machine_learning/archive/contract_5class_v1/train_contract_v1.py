"""
Train + evaluate the clause classifier (Week-3 section 6.1):
    Legal paragraph -> preprocessing -> TF-IDF -> {Naive Bayes | LinearSVC | Logistic Regression} -> category

Model SELECTION uses 5-fold stratified cross-validation on the TRAINING set only (macro-F1).
The independent hand-written HOLDOUT set is evaluated once, after selection, and reported as-is.

Usage (from repo root, venv active):
    python machine_learning/training/train.py
    python machine_learning/training/train.py --extra-csv my_real_labelled_clauses.csv
"""
import argparse, csv, json, sys, time
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.naive_bayes import ComplementNB
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.nlp.preprocess import ml_features_text  # noqa: E402  (same code path as inference)

DATA = ROOT / "machine_learning" / "datasets"
MODELS = ROOT / "machine_learning" / "models"
EVAL = ROOT / "machine_learning" / "evaluation"
LABELS = ["Payment", "Termination", "Confidentiality", "Obligation", "Other"]


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r["text"] for r in rows], [r["label"] for r in rows]


def candidates():
    return {
        "naive_bayes": ComplementNB(alpha=0.3),
        "svm_linear": CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced"), cv=3),
        "logistic_regression": LogisticRegression(C=10, max_iter=2000, class_weight="balanced"),
    }


def metrics(y_true, y_pred):
    p, r, f, _ = precision_recall_fscore_support(y_true, y_pred, labels=LABELS, average="macro", zero_division=0)
    return {"accuracy": round(accuracy_score(y_true, y_pred), 4), "precision_macro": round(p, 4),
            "recall_macro": round(r, 4), "f1_macro": round(f, 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extra-csv", help="additional labelled data (text,label) appended to training set")
    a = ap.parse_args()

    X_text, y = load(DATA / "clause_training.csv")
    if a.extra_csv:
        xt, yt = load(a.extra_csv); X_text += xt; y += yt
        print(f"Added {len(xt)} extra rows from {a.extra_csv}")
    H_text, H_y = load(DATA / "clause_holdout.csv")
    bad = set(y) - set(LABELS)
    assert not bad, f"unknown labels {bad}"

    t0 = time.time()
    X_feat = [ml_features_text(t) for t in X_text]
    H_feat = [ml_features_text(t) for t in H_text]
    y = np.array(y); H_y = np.array(H_y)

    # ---- model selection: 5-fold CV on TRAIN only. Vectorizer is fit inside each fold (no leakage).
    from sklearn.pipeline import make_pipeline
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_results = {}
    for name, clf in candidates().items():
        pipe = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1), clf)
        pred = cross_val_predict(pipe, X_feat, y, cv=skf)
        cv_results[name] = metrics(y, pred)
        print(f"[CV ] {name:20s} {cv_results[name]}")
    best = max(cv_results, key=lambda n: cv_results[n]["f1_macro"])
    print("Selected (best CV macro-F1):", best)

    # ---- final fit on all training data, then ONE evaluation on the holdout
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)
    Xv = vec.fit_transform(X_feat)
    holdout_by_model, fitted = {}, {}
    for name, clf in candidates().items():
        clf.fit(Xv, y); fitted[name] = clf
        holdout_by_model[name] = metrics(H_y, clf.predict(vec.transform(H_feat)))
        print(f"[HOLD] {name:20s} {holdout_by_model[name]}")

    clf = fitted[best]
    Hp = clf.predict(vec.transform(H_feat))
    report = classification_report(H_y, Hp, labels=LABELS, zero_division=0, output_dict=True)
    cm = confusion_matrix(H_y, Hp, labels=LABELS).tolist()
    errors = [{"text": t, "true": a_, "pred": b_} for t, a_, b_ in zip(H_text, H_y, Hp) if a_ != b_]

    MODELS.mkdir(parents=True, exist_ok=True); EVAL.mkdir(parents=True, exist_ok=True)
    joblib.dump(vec, MODELS / "tfidf_vectorizer.joblib")
    joblib.dump(clf, MODELS / "clause_classifier.joblib")
    meta = {
        "selected_model": best, "labels": list(clf.classes_), "trained_rows": int(len(y)),
        "holdout_rows": int(len(H_y)), "sklearn_version": sklearn.__version__,
        "cv_metrics_train_set": cv_results, "holdout_metrics_all_candidates": holdout_by_model,
        "holdout_metrics_selected": holdout_by_model[best], "holdout_per_class": {k: report[k] for k in LABELS},
        "holdout_confusion_matrix": {"labels": LABELS, "matrix": cm}, "holdout_errors": errors,
        "training_seconds": round(time.time() - t0, 1),
        "caveats": [
            "Training data is project-authored and template-expanded (not a public corpus); CV scores are optimistic.",
            "Holdout set is small (75 sentences) and written by the same authors; real-world accuracy on arbitrary contracts will be lower.",
            "Classification is sentence/paragraph-level; clause boundaries in PDFs are heuristic.",
        ],
    }
    (MODELS / "metrics.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    (EVAL / "evaluation_report.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("\nHOLDOUT per-class report (selected model):")
    print(classification_report(H_y, Hp, labels=LABELS, zero_division=0))
    print("Confusion matrix (rows=true, cols=pred):", LABELS); [print(r) for r in cm]
    print(f"Holdout errors: {len(errors)}"); [print("  -", e) for e in errors]
    print("Saved to", MODELS)


if __name__ == "__main__":
    main()
