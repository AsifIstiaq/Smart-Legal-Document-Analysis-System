# Machine-learning component: nine-class Bangladesh employment clause classifier

| Item | File |
|---|---|
| Label taxonomy (single source) | `backend/app/domain.py` (`CLAUSE_LABELS`, scheme `bd-employment-9class-v1`) |
| Supplied dataset (unchanged copy) | `datasets/bd_employment/supplied/` (8 synthetic documents, 46 clauses, 0 authentic) |
| Project-authored synthetic templates | `datasets/bd_employment/template_clauses.csv`, `abstention_sentences.csv` (built by `datasets/bd_employment/build_template_corpus.py`) |
| Training + evaluation script | `training/train.py` |
| Saved artefacts | `models/tfidf_vectorizer.joblib`, `models/clause_classifier.joblib`, `models/metrics.json`, `models/training_config.json` |
| Evaluation output | `evaluation/MODEL_EVALUATION_REPORT.md`, `evaluation/evaluation_report.json`, `evaluation/confusion_matrix_*.csv` |
| Previous 5-class contract model (kept for reference) | `archive/contract_5class_v1/` |

```
python machine_learning/datasets/bd_employment/build_template_corpus.py   # regenerate the template corpus (deterministic)
python machine_learning/training/train.py                                 # train + evaluate + save (about 2 s)
python machine_learning/training/train.py --authentic-csv reviewed.csv    # add human-reviewed REAL clauses (dataset schema, with split)
```

Labels: Employment Terms, Salary & Compensation, Working Hours, Leave & Holidays, Probation, Termination, Notice Period, Responsibilities, Confidentiality. There is **no "Other" class**. A passage whose top calibrated probability is below the threshold (0.55, chosen on validation) is returned as **unclassified** and shown for review instead of being forced into a category.

## Method (reproducible)

1. **Data:** template rows plus supplied synthetic rows, each tagged with its source (`synthetic_template`, `synthetic_supplied`, `authentic`). Weak keyword pre-labels are excluded.
2. **Splits are at document / template-family level**, using the supplied split for SYN documents and a hashed family split for templates. Leakage asserts in `train.py` fail the run if a document or family, or an identical text, appears in two splits. Near-duplicates of training rows (word 3-shingle Jaccard ≥ 0.8) would be removed from evaluation; there were none.
3. **Features:** `app.nlp.preprocess.ml_features_text`, the same function the backend uses at inference. It lower-cases, replaces money and numbers with placeholders, maps Bengali digits to ASCII, removes stop-words while keeping protected legal words, and lemmatises. These feed a TF-IDF vectoriser (sublinear tf).
4. **Tuning on the validation split only:** C ∈ {0.1, 0.3, 1, 3, 10} × n-grams ∈ {(1,1), (1,2)}, scored by macro-F1. The winner was C = 3.0 with (1,2). Baselines on validation: Complement NB macro-F1 0.726, logistic regression 0.830, selected SVM 0.858.
5. **Model:** `LinearSVC(class_weight="balanced")`, wrapped in `CalibratedClassifierCV(method="sigmoid")` with group-aware folds (`StratifiedGroupKFold` by document/family). This gives probabilities, a top-3 list and a margin; a margin below 0.15 sets `needs_review`.
6. **Abstention threshold:** chosen on validation by trading in-scope accuracy against abstaining on the 28 out-of-scope sentences.
7. **Final fit on train + validation, then a single evaluation on test.** The test split is never used for tuning, feature selection or the threshold.
8. `random_state = 42`. Re-running produced identical metrics, which was checked by diffing `metrics.json`.

## Results (from `models/metrics.json`)

| Test set | Clauses | Accuracy | Macro-F1 | Weighted-F1 |
|---|---:|---:|---:|---:|
| Template test (27 unseen families) | 130 | 0.900 | 0.899 | 0.901 |
| Supplied synthetic test (SYN002, 6 of 9 labels) | 6 | 1.000 | 1.000 | 1.000 |
| All synthetic test | 136 | 0.904 | 0.904 | 0.906 |
| **Authentic (real documents)** | **0** | **not evaluated** | | |

- **Abstention at 0.55:** 82.4 % of in-scope test clauses receive a label, with 99.1 % accuracy on those; 13 of 14 (92.9 %) out-of-scope test sentences are left unclassified.
- **Cross-author diagnostic:** a separate model trained on templates only and tested on all 46 supplied SYN clauses reached accuracy 0.870 and macro-F1 0.875. This is a different author's wording, but it is still synthetic.
- **Weakest classes:** Responsibilities (F1 0.71), Employment Terms (recall 0.71) and Confidentiality (F1 0.82). The main confusions are Employment Terms ↔ Responsibilities and Responsibilities ↔ Confidentiality.

**How to read these numbers.** Every result is on synthetic text. Template test families are unseen in training but share the template author's style, so the score is optimistic. The supplied test set is a single document, so its 6/6 is anecdotal. **Accuracy on real Bangladeshi appointment letters and agreements is unknown.** No template was edited after looking at test errors. The full per-class table, confusion matrices and classification report are in `evaluation/MODEL_EVALUATION_REPORT.md`, and data provenance is in `docs/DATASET_PROVENANCE_REPORT.md`.

The model is checked at load time. If its classes are not exactly the nine labels, the backend refuses it ("Re-train the model") instead of serving wrong labels. `tests/test_nlp_ml.py::test_reported_metrics_match_recomputation` recomputes the template-test accuracy and macro-F1 from the saved model and compares them with `metrics.json`.
