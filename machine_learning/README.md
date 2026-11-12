# Machine-learning component

| Item | File |
|---|---|
| Training data (project-authored, templated) | `datasets/clause_training.csv` (built by `datasets/build_dataset.py`) |
| Independent hold-out set (hand-written) | `datasets/clause_holdout.csv` |
| Training + evaluation script | `training/train.py` |
| Saved vectoriser / classifier | `models/tfidf_vectorizer.joblib`, `models/clause_classifier.joblib` |
| Evaluation output | `models/metrics.json`, `evaluation/evaluation_report.json` |

```
python machine_learning/training/train.py                       # retrain from the bundled data
python machine_learning/training/train.py --extra-csv real.csv  # add your own labelled clauses (columns: text,label)
```
Labels: `Payment`, `Termination`, `Confidentiality`, `Obligation`, `Other`.

## Results (from the last training run, see `models/metrics.json`)
| Candidate | CV macro-F1 (train set) | Hold-out accuracy | Hold-out macro-F1 |
|---|---|---|---|
| Naive Bayes (Complement) | 0.965 | 0.760 | 0.752 |
| **Linear SVM (calibrated)** - selected | **0.975** | **0.867** | **0.865** |
| Logistic Regression | 0.971 | 0.867 | 0.865 |

**Read this honestly.** The CV score (~97%) is inflated because the training sentences are generated from templates, so
folds contain near-duplicates. The hold-out score (86.7% on 75 sentences) is the more realistic figure, and it is still
optimistic: the hold-out was written by the same authors and is small. Expect lower accuracy on arbitrary real contracts.
The model was selected using cross-validation only; the hold-out was never used for selection.
Public corpora (e.g. CUAD) were not used because they could not be downloaded in the build environment and their licences
must be checked; use `--extra-csv` to add them.
