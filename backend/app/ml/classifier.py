"""Offline clause-classifier inference service (loads the joblib artefacts produced by training)."""
import json
import threading
from pathlib import Path

import joblib

from app.nlp.preprocess import ml_features_text

DISPLAY = {  # model label -> label shown in UI / stored in DB
    "Payment": "Payment", "Termination": "Termination", "Confidentiality": "Confidentiality",
    "Obligation": "Responsibility / Obligation", "Other": "Other",
}
CLAUSE_LABELS = ["Payment", "Termination", "Confidentiality", "Responsibility / Obligation"]


class ClassifierUnavailable(RuntimeError):
    pass


class ClauseClassifier:
    def __init__(self, model_dir):
        self.model_dir = Path(model_dir)
        self._vec = self._clf = self._meta = None
        self._lock = threading.Lock()

    def _load(self):
        if self._clf is not None:
            return
        with self._lock:
            if self._clf is not None:
                return
            v, c = self.model_dir / "tfidf_vectorizer.joblib", self.model_dir / "clause_classifier.joblib"
            if not v.exists() or not c.exists():
                raise ClassifierUnavailable(
                    "Trained model not found in %s. Train it with: python machine_learning/training/train.py" % self.model_dir)
            try:
                self._vec, self._clf = joblib.load(v), joblib.load(c)
            except Exception as e:  # version mismatch etc.
                raise ClassifierUnavailable("Could not load model (%s). Re-train with the installed scikit-learn." % e)
            m = self.model_dir / "metrics.json"
            self._meta = json.loads(m.read_text(encoding="utf-8")) if m.exists() else {}

    @property
    def metadata(self):
        self._load()
        return self._meta

    def is_available(self):
        try:
            self._load()
            return True
        except ClassifierUnavailable:
            return False

    def predict(self, texts, min_confidence=0.0):
        """-> list of dicts {label, confidence, probabilities}. Low-confidence predictions fall back to 'Other'."""
        self._load()
        if not texts:
            return []
        X = self._vec.transform([ml_features_text(t) for t in texts])
        proba = self._clf.predict_proba(X)
        classes = list(self._clf.classes_)
        out = []
        for row in proba:
            i = int(row.argmax())
            label, conf = classes[i], float(row[i])
            if label != "Other" and conf < min_confidence:
                label = "Other"
            out.append({"label": DISPLAY.get(label, label), "confidence": round(conf, 4),
                        "probabilities": {DISPLAY.get(c, c): round(float(p), 4) for c, p in zip(classes, row)}})
        return out


_instance = None


def get_classifier(model_dir=None):
    global _instance
    if _instance is None or (model_dir and _instance.model_dir != Path(model_dir)):
        if model_dir is None:
            from flask import current_app
            model_dir = current_app.config["ML_MODEL_DIR"]
        _instance = ClauseClassifier(model_dir)
    return _instance
