# Integration report (Week 4 + Week 5 + Week 6 → one application)

## What the three ZIPs contained (audited)
| Stage | Content | ≈ size |
|---|---|---|
| Week 4 Prototype | `/upload` (saves file, prints preview, inserts `document`), PyPDF2/python-docx extractor, SQL schema | 110 lines |
| Week 5 Module-1 | `/analyze`: lower-case + strip punctuation, keyword-list "clause extractor", inserts `clause` rows | 80 lines |
| Week 6 Module-2 | `/summarize`, `/search`, `/compare` (word-frequency summary, single TF-IDF score), writes `analysis_result` | 130 lines |
No frontend, no authentication, no tests, no migrations, no trained model anywhere. Week 5 and 6 `database/test.sql` files were empty.

## Defects found
| # | Defect | Resolution |
|---|---|---|
| 1 | `CREATE TABLE User(...)` is invalid in PostgreSQL (`user` is reserved) → **the users table could never exist** | table is `users`; real Alembic migration; `schema.sql` verified to load on an empty DB |
| 2 | No auth: no register/login/hash/session; `document.user_id` never set; all endpoints open | JWT + server-side logout, ownership checks on every query |
| 3 | No foreign keys, no deletes, no constraints | FKs with `ON DELETE CASCADE`, CHECK constraints, unique email |
| 4 | Upload: no type/content/size checks, user filename reused as path (overwrites, traversal-prone) | extension + magic-byte + zip checks, size cap, UUID file names, containment check |
| 5 | Week 5 splits sentences on `"."` **after** removing all punctuation → it can never split | segmenter on original text with offsets; NLTK sentence tokenisation |
| 6 | "Clause extraction" = keyword lists, not ML; extra labels (Liability, Agreement) outside spec | scikit-learn TF-IDF + SVM, spec's 4 categories + "Other" |
| 7 | Search returned the **entire document** as the "result" with one score | passage-level retrieval with ranking, source, highlights, no-result handling |
| 8 | Compare returned one number only | clause alignment, word diff, added/removed/modified, value-change detection |
| 9 | Summariser keys scores by sentence text (duplicates collapse), counts punctuation-attached words differently, no stop-word handling | rebuilt (see architecture) |
| 10 | Three separate Flask apps on clashing ports with three different `database.py` copies and incompatible table names (`clause`, `analysis_result`) | single app factory, one SQLAlchemy model layer |
| 11 | `app.run(debug=True)` hard-coded; `SECRET`s absent; CORS `*` | env-driven config, restricted origins |
| 12 | Week 4 inserted `document` rows without `user_id`, `file_type`, status | complete model |

## What was preserved
PyPDF2 + python-docx extraction (extended: tables, encrypted/scanned/corrupt handling); the extractive "sentence-scoring by word frequency" summariser idea (rebuilt properly); TF-IDF + cosine for compare/search (extended); the Week-4/5/6 endpoint **names** (`/upload`, `/analyze`, `/summarize`, `/search`, `/compare`) as authenticated legacy aliases (`routes/legacy.py`, tested).
Dependencies changed: `flask-cors`, `psycopg2-binary`, `python-dotenv`, `scikit-learn` kept; added SQLAlchemy/Flask-SQLAlchemy/Flask-Migrate, PyJWT, NLTK, spaCy, joblib, numpy/scipy.

## What was NOT carried over
The `test.sql` files (empty) and the Week-5 keyword extractor (replaced by the ML classifier by requirement).
