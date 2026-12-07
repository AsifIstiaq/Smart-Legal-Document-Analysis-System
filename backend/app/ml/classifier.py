"""Offline clause-classifier inference service (loads the joblib artefacts produced by machine_learning/training/train.py).

The model has exactly the nine labels in app.domain.CLAUSE_LABELS. It has no "Other" class: a passage whose top
calibrated probability is below the confidence threshold is returned with label=None ("unclassified") so that it can be
shown for human review instead of being forced into a category.
"""
import json
import threading
from pathlib import Path

import joblib

from app.domain import CLAUSE_LABELS, LABEL_SCHEME
from app.nlp.preprocess import ml_features_text

UNCLASSIFIED = None
REVIEW_MARGIN = 0.15        # top-1 minus top-2 probability below this -> flagged for review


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
                vec, clf = joblib.load(v), joblib.load(c)
            except Exception as e:  # version mismatch etc.
                raise ClassifierUnavailable("Could not load model (%s). Re-train with the installed scikit-learn." % e)
            if sorted(clf.classes_) != sorted(CLAUSE_LABELS):
                raise ClassifierUnavailable("Model labels %s do not match the nine labels of %s. Re-train the model."
                                            % (list(clf.classes_), LABEL_SCHEME))
            m = self.model_dir / "metrics.json"
            self._meta = json.loads(m.read_text(encoding="utf-8")) if m.exists() else {}
            self._vec, self._clf = vec, clf

    @property
    def metadata(self):
        self._load()
        return self._meta

    @property
    def model_version(self):
        return self.metadata.get("model_version", "unknown")

    @property
    def recommended_threshold(self):
        return float(self.metadata.get("recommended_min_confidence", 0.5))

    def is_available(self):
        try:
            self._load()
            return True
        except ClassifierUnavailable:
            return False

    def predict(self, texts, min_confidence=0.0):
        """-> list of {label (None = unclassified), predicted_label, confidence, margin, needs_review, probabilities, top}."""
        self._load()
        if not texts:
            return []
        X = self._vec.transform([ml_features_text(t) for t in texts])
        proba = self._clf.predict_proba(X)
        classes = [str(c) for c in self._clf.classes_]
        out = []
        for row in proba:
            order = row.argsort()[::-1]
            i, j = int(order[0]), int(order[1])
            conf, margin = float(row[i]), float(row[i] - row[j])
            label = classes[i] if conf >= min_confidence else UNCLASSIFIED
            probs = {c: round(float(p), 4) for c, p in zip(classes, row)}
            out.append({"label": label, "predicted_label": classes[i], "confidence": round(conf, 4), "margin": round(margin, 4),
                        "needs_review": label is None or margin < REVIEW_MARGIN,
                        "probabilities": {k: probs[k] for k in CLAUSE_LABELS},
                        "top": [{"label": classes[k], "probability": round(float(row[k]), 4)} for k in order[:3]]})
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


def min_confidence(app_config, clf):
    """CLAUSE_MIN_CONFIDENCE from the environment wins; otherwise the threshold chosen on validation during training."""
    v = app_config.get("CLAUSE_MIN_CONFIDENCE")
    return float(v) if v is not None else clf.recommended_threshold
