# Architecture (Week-3 five-layer design → implementation)

```
 Browser ──HTTP/REST (JSON, JWT)──► Flask (Layer 2) ──► Document Processor (Layer 3) ─┐
 React (Layer 1)                        │                                              ├─► NLP & ML Engine (Layer 4)
                                        └──────────── SQLAlchemy ────────────────────► PostgreSQL (Layer 5)
                                                                                         + local file system (uploads/)
```

| Layer (Week 3) | Implementation | Key files |
|---|---|---|
| 1 User Interface | React 18, React Router, Axios, protected routes, toasts | `frontend/src/**` |
| 2 Application Logic | Flask blueprints, JWT auth + server-side logout, validation, authorisation, transactions | `backend/app/routes/*`, `app/services/*`, `app/utils/*` |
| 3 Document Processing | PyPDF2 / python-docx extraction → cleaning → stored raw + cleaned text | `app/document_processing/extractor.py`, `cleaner.py`, `app/services/document_service.py` |
| 4 NLP & ML | NLTK (sentences, stop-words, lemmas), spaCy (NER for parties), scikit-learn (TF-IDF, SVM, cosine) | `app/nlp/*`, `app/ml/classifier.py`, `machine_learning/training/train.py` |
| 5 Database | PostgreSQL via SQLAlchemy; Alembic migrations; uploads on local disk with metadata in DB | `app/models/*`, `migrations/`, `database/schema.sql` |

## Pipelines
* **Document processing (FR-03):** `PDF/DOCX → extract_text → clean_text → DocumentText(raw, cleaned) → segment into clause units`.
  Cleaning re-joins hyphenated words and removes bare page numbers only; digits, currency, negations and modals are never stripped.
* **Clause classification (FR-04):** `unit text → ml_features_text (lowercase, money/number placeholders, stop-words minus protected legal words, lemmas) → TF-IDF (1–2-grams, sublinear) → calibrated Linear SVM → label + probability`. Units predicted "Other", or below the confidence threshold (default 0.45), are not stored.
* **Summarisation (FR-05):** `sentences (per clause unit) → keyword frequency → score (frequency, length damping, +bonus for obligations / conditions / amounts / dates) → top-k in document order`.
* **Comparison (FR-06):** `segment both → TF-IDF (digits kept) → cosine matrix → greedy best-first alignment (≥0.45) → unchanged / modified / added / removed → word-level diff + value-change detection (amount, duration, date, %)`. Document-level cosine is reported separately and never used alone.
* **Search (FR-07):** `query → stop-words/lemmas → local legal thesaurus → TF-IDF cosine + keyword coverage + category bonus (classifier) → passages above a threshold`. Retrieval only; nothing is generated.

## Offline guarantee
No HTTP client is used by the backend for analysis. The only network use is the one-time download of dependencies/NLTK data/spaCy model.
`/api/health` reports `"offline": true` and checks that all local resources are present.

## Security design
Passwords: salted scrypt (Werkzeug). JWT (HS256, expiry) + `revoked_tokens` table so logout is real. Every document/comparison query filters on the caller's `user_id`
(others get 404). Uploads: extension + magic-bytes + zip-structure check, size limit, server-generated UUID file names inside `uploads/<user_id>/`, resolved-path containment check.
SQL injection: ORM / bound parameters only. Secrets via `.env`. Generic error messages; details logged server-side only.
