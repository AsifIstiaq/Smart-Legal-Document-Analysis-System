# Smart Legal Document Analysis System

**Offline NLP and machine-learning techniques for understanding legal documents**
CSE 3200 System Development Project · Khulna University of Engineering & Technology (KUET)

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-backend-000000?logo=flask&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF%20%2B%20SVM-F7931E?logo=scikitlearn&logoColor=white)
![Tests](https://img.shields.io/badge/tests-32%20passing-brightgreen)
![Offline](https://img.shields.io/badge/runs-100%25%20offline-542333)

Upload a lease agreement or contract (PDF or DOCX) and the system finds and classifies its clauses, writes a short summary, answers plain-language questions about it, and shows what changed between two versions. Everything runs on your own computer: **after the one-time setup there is no internet connection and no external AI service, and your documents never leave your machine.**

> ⚖️ _This system provides AI-assisted legal document analysis for informational purposes only. It does not provide professional legal advice and should not replace consultation with a qualified legal professional._

---

## Table of contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [Getting started (Windows + VS Code)](#getting-started-windows--vs-code)
- [Using the application](#using-the-application)
- [How it works](#how-it-works)
- [REST API](#rest-api)
- [Database](#database)
- [Testing](#testing)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Project structure](#project-structure)
- [Documentation](#documentation)

---

## Features

| Feature                    | Description                                                                                                                                                       |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Accounts**               | Register, log in, update profile and password. Logout revokes the token on the server.                                                                            |
| **Document management**    | Upload PDF/DOCX, search, filter by status and file type, rename, delete, download the original.                                                                   |
| **Text extraction**        | PyPDF2 and python-docx (including tables). Encrypted, scanned, corrupt and empty files get a clear error message.                                                 |
| **Clause classification**  | Splits a contract into clause units and classifies each as _Payment_, _Termination_, _Confidentiality_ or _Responsibility / Obligation_, with a confidence score. |
| **Information extraction** | Finds the parties of the contract and key amounts, durations and dates.                                                                                           |
| **Summaries**              | Extractive summaries (short, medium, long). Every sentence is copied from the document, nothing is invented.                                                      |
| **Intelligent search**     | Ask _"What are the termination conditions?"_ and get the matching passages with their source. Says so when nothing matches.                                       |
| **Document comparison**    | Clause-by-clause comparison of two versions: unchanged, modified, added, removed, plus value changes such as _30 days → 60 days_.                                 |
| **History and dashboard**  | Saved analyses, comparisons and searches, and live statistics.                                                                                                    |
| **Document workspace**     | Source text on the left; Overview, Clauses, Summary and Analysis tabs on the right. "View in source text" highlights a clause in place.                           |

## Tech stack

| Layer            | Technology                                                                                    |
| ---------------- | --------------------------------------------------------------------------------------------- |
| Frontend         | React 18, Vite, React Router, Axios, lucide-react, self-hosted Inter and Source Serif 4 fonts |
| Backend          | Python, Flask, SQLAlchemy, Flask-Migrate (Alembic), JWT                                       |
| Database         | PostgreSQL 16                                                                                 |
| NLP              | NLTK, spaCy (`en_core_web_sm`)                                                                |
| Machine learning | scikit-learn (TF-IDF, calibrated Linear SVM, cosine similarity), joblib                       |
| Document parsing | PyPDF2, python-docx                                                                           |
| Testing          | pytest on a real PostgreSQL test database, `verify_live` end-to-end script                    |

## Architecture

The project follows a five-layer design.

```mermaid
flowchart LR
    U[User] --> FE["Layer 1: React frontend<br/>(Vite, port 5173)"]
    FE -- "HTTP/REST (JSON, JWT)" --> API["Layer 2: Flask API<br/>(port 5000)"]
    API --> DP["Layer 3: Document processing<br/>extract and clean text"]
    DP --> NLP["Layer 4: NLP and ML engine<br/>classify, summarise, compare, search"]
    API -- SQLAlchemy --> DB[("Layer 5: PostgreSQL")]
    API --> FS[["uploads/ on local disk"]]
```

Main workflow:

```mermaid
flowchart TD
    A[Upload PDF or DOCX] --> B[Validate and store file]
    B --> C[Extract and clean text]
    C --> D[Segment into clause units]
    D --> E[Classify clauses]
    E --> F[Summary and key information]
    F --> G[(Save results in PostgreSQL)]
    G --> H[Show results in the web interface]
```

In development the frontend runs on port 5173 and Vite proxies every `/api` request to Flask on port 5000, so no CORS setup is needed.

---

## Getting started (Windows + VS Code)

### 1. Prerequisites

| Tool       | Version                     | Notes                                                                            |
| ---------- | --------------------------- | -------------------------------------------------------------------------------- |
| Python     | **3.11 or 3.12**            | Tick _"Add python.exe to PATH"_. Newer versions may fail to build some packages. |
| Node.js    | 18 or newer (LTS)           |                                                                                  |
| PostgreSQL | 14 or newer (built with 16) | Remember the password of the `postgres` user.                                    |
| VS Code    | any                         | Optional but recommended                                                         |

Don't want to install PostgreSQL? Run `docker compose up -d db` in the project folder (password `postgres`).

```powershell
python --version
node --version
psql --version    # if not found, add C:\Program Files\PostgreSQL\16\bin to PATH, or use pgAdmin
```

### 2. Open the project

```powershell
cd C:\path\to\Smart-Legal-Document-Analysis-System
code .
```

Use the VS Code terminal (``Ctrl+` ``) for everything below.

### 3. Configure the database credentials

```powershell
cd backend
copy .env.example .env
notepad .env
```

Set `DB_PASSWORD` to your PostgreSQL password and set `SECRET_KEY` and `JWT_SECRET_KEY` to long random strings. Generate one with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

### 4. Create the virtual environment and install the backend

```powershell
# still in backend\
python -m venv venv
venv\Scripts\Activate.ps1        # cmd.exe: venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

If PowerShell blocks the script: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 5. Install the local NLP resources (internet needed, one time only)

```powershell
python -m spacy download en_core_web_sm
python -m scripts.setup_nlp
```

Expected: `NLTK punkt_tab: OK`, `stopwords: OK`, `wordnet: OK`, `spaCy en_core_web_sm: OK`.

### 6. Create the databases and run the migrations

```powershell
python -m scripts.init_db --test
```

This creates `legal_analysis_db` (and `legal_analysis_test` for pytest) and applies the Alembic migration.
Alternatives: `flask --app run.py db upgrade`, or load `database\schema.sql` with `psql`.

### 7. Train or load the ML model (optional)

The trained model files are already included in `machine_learning\models\`. To retrain and print the real evaluation metrics, run this from the **project root**:

```powershell
cd ..
python machine_learning\training\train.py
cd backend
```

### 8. Start the backend

```powershell
python run.py
```

Leave it running and open <http://127.0.0.1:5000/api/health>. It must show `"status": "ok"` and `"offline": true`.

### 9. Start the frontend (second terminal)

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open **<http://localhost:5173>**.

_Optional demo data:_ `cd backend && python ..\database\seed.py` creates `demo@example.com` / `Demo12345` with the sample contracts.

---

## Using the application

1. **Register** a new account, then log in.
2. **Upload** `sample_documents\lease_agreement_v1.docx` and keep _Analyse immediately_ ticked.
3. Open the document. Use the **Overview / Clauses / Summary / Analysis details** tabs. Clauses are grouped by category, and _View in source text_ highlights the passage.
4. Upload `lease_agreement_v2.docx`, open **Compare Documents** and compare v1 with v2. You will see _Payment duration changed from 30 days to 60 days_, plus one removed and one added clause.
5. Open **Intelligent Search** and try _What are the termination conditions?_ or _What are the tenant's responsibilities?_
6. Log out, close everything and start again. Your documents, clauses, summaries and comparisons are still there.

**Files that are refused:** unsupported types, files whose content does not match the extension, files over 10 MB, scanned PDFs (no OCR) and password-protected PDFs. Each one gets a clear message.

---

## How it works

**Processing.** PyPDF2 / python-docx extract the text. Cleaning re-joins hyphenated words and removes bare page numbers only; digits, currency, negations and modal words (_shall_, _may_, _must_) are never stripped. The text is split into clause units that keep their character offsets, so every result can be traced back to the source.

**Clause classification.** `clause text → lower-case, money/number placeholders, stop-words (minus protected legal words), lemmas → TF-IDF (1–2-grams, sublinear) → calibrated Linear SVM → label + probability`. Units predicted as _Other_, or below the confidence threshold (0.45), are not stored.

**Summarisation.** Sentences are scored by keyword frequency, damped for length, with a bonus for obligations, conditions, amounts and dates. The top sentences are returned in document order.

**Comparison.** Both documents are segmented, TF-IDF vectors are built (digits kept), clauses are aligned greedily by cosine similarity (threshold 0.45), and each pair becomes unchanged, modified, added or removed with a word-level diff and value-change detection (amount, duration, date, %). The document-level similarity is reported separately and is never used alone.

**Search.** The query is expanded with a local legal thesaurus and scored with TF-IDF cosine, keyword coverage and a category bonus from the classifier. Only passages above a threshold are returned. Search is retrieval-only and never generates answers.

### Classifier evaluation

| Measure                                       | Value                                                                |
| --------------------------------------------- | -------------------------------------------------------------------- |
| Model                                         | Calibrated Linear SVM                                                |
| Hold-out accuracy (75 hand-written sentences) | **0.867**                                                            |
| Macro precision / recall / F1                 | 0.872 / 0.867 / 0.865                                                |
| Weakest classes                               | Termination (recall 0.73), Responsibility / Obligation (recall 0.73) |

> Cross-validation accuracy is about 0.98, but the training data is templated, so the hold-out figure is the fairer one. It was measured on a small set of fictional sentences; accuracy on real contracts is unknown and probably lower. See `machine_learning/README.md` for the full numbers.

---

## REST API

Base URL `http://127.0.0.1:5000` (or `http://localhost:5173` through the Vite proxy). JSON in and out. Protected endpoints need `Authorization: Bearer <token>`.
Errors look like `{"error": "<message>", "code": "<machine_code>"}` with status 400, 401, 404 (not found _or not yours_), 409, 413, 415, 422 or 503.

| Method             | Endpoint                                   | Auth | Purpose                                                   |
| ------------------ | ------------------------------------------ | :--: | --------------------------------------------------------- |
| POST               | `/api/auth/register`                       |      | Create an account → `{user, token}`                       |
| POST               | `/api/auth/login`                          |      | Log in → `{user, token}`                                  |
| POST               | `/api/auth/logout`                         |  ✔   | Revoke the token                                          |
| GET                | `/api/auth/me`                             |  ✔   | Current user                                              |
| PUT                | `/api/users/profile`                       |  ✔   | Update profile or password                                |
| POST               | `/api/documents`                           |  ✔   | Upload (multipart: `file`, `title?`, `analyze?`)          |
| GET                | `/api/documents?q=&status=`                |  ✔   | List your documents                                       |
| GET / PUT / DELETE | `/api/documents/:id`                       |  ✔   | Details / rename / delete                                 |
| GET                | `/api/documents/:id/file`                  |  ✔   | Download the original                                     |
| GET                | `/api/documents/:id/text`                  |  ✔   | Raw and cleaned text with counts                          |
| POST               | `/api/documents/:id/analyze`               |  ✔   | Clauses, summary, parties, key information                |
| GET                | `/api/documents/:id/analysis`              |  ✔   | Latest full analysis                                      |
| GET                | `/api/documents/:id/clauses`               |  ✔   | Clauses (flat, grouped, counts)                           |
| GET / POST         | `/api/documents/:id/summary`               |  ✔   | Latest summary / generate one (`short`, `medium`, `long`) |
| POST               | `/api/comparisons`                         |  ✔   | Compare two documents and store the result                |
| GET / DELETE       | `/api/comparisons`, `/api/comparisons/:id` |  ✔   | History / result / delete                                 |
| POST               | `/api/search`                              |  ✔   | Retrieval-based search                                    |
| GET / DELETE       | `/api/search/history`                      |  ✔   | Search history                                            |
| GET                | `/api/analysis/history`                    |  ✔   | All saved results                                         |
| GET                | `/api/dashboard`                           |  ✔   | Statistics and recent activity                            |
| POST               | `/api/ml/classify`                         |  ✔   | Classify text → label, confidence, probabilities          |
| GET                | `/api/ml/model-info`                       |  ✔   | Selected model and its real metrics                       |
| GET                | `/api/health`                              |      | Database, model, NLTK and spaCy checks                    |

The week 4–6 prototype routes (`/upload`, `/analyze`, `/summarize`, `/search`, `/compare`) still exist as **authenticated legacy aliases**.

---

## Database

PostgreSQL 16, schema managed by Alembic (`backend/migrations`) and mirrored in `database/schema.sql`.

```mermaid
erDiagram
    USERS ||--o{ DOCUMENTS : uploads
    USERS ||--o{ COMPARISONS : runs
    USERS ||--o{ SEARCH_HISTORY : makes
    USERS ||--o{ REVOKED_TOKENS : logs_out
    DOCUMENTS ||--|| DOCUMENT_TEXTS : has
    DOCUMENTS ||--o{ CLAUSES : contains
    DOCUMENTS ||--o{ ANALYSIS_RESULTS : has
    DOCUMENTS ||--o{ COMPARISONS : "compared as A or B"
    COMPARISONS ||--o{ ANALYSIS_RESULTS : produces
    DOCUMENTS |o--o{ SEARCH_HISTORY : "top result"

    USERS {
        int user_id PK
        string name
        string email UK
        string password_hash
    }
    DOCUMENTS {
        int document_id PK
        int user_id FK
        string title
        string file_type
        string processing_status
    }
    CLAUSES {
        int clause_id PK
        int document_id FK
        string clause_type
        float confidence_score
        int start_char
        int end_char
    }
    ANALYSIS_RESULTS {
        int result_id PK
        int document_id FK
        string result_type
        float similarity_score
    }
```

- Nine tables: `users`, `documents`, `document_texts`, `clauses`, `analysis_results`, `comparisons`, `search_history`, `revoked_tokens` and `alembic_version`.
- Deleting a document cascades to its text, clauses, results and comparisons. Deleting a user removes everything they own.
- The table is called `users`, not `User`, because `user` is a reserved word in PostgreSQL.
- Uploaded files are stored on disk as `uploads/<user_id>/<uuid>.<ext>`; only the relative path is in the database.

Check the stored data:

```powershell
psql -U postgres -d legal_analysis_db
```

```sql
SELECT user_id, name, email, left(password_hash, 14) AS hash FROM users;
SELECT document_id, user_id, title, file_type, processing_status FROM documents;
SELECT clause_type, count(*) FROM clauses GROUP BY 1;
SELECT result_id, document_id, result_type, similarity_score FROM analysis_results ORDER BY 1;
\dt
```

---

## Testing

```powershell
cd backend
python -m pytest -v        # 32 tests on a real PostgreSQL test database
```

| Test file             | Tests | Covers                                                                                                       |
| --------------------- | :---: | ------------------------------------------------------------------------------------------------------------ |
| `test_auth.py`        |   8   | Registration, login, tokens, logout, profile, anonymous access                                               |
| `test_documents.py`   |   9   | Upload, extraction, bad files, path traversal, oversize, rename/delete, cross-user access                    |
| `test_integration.py` |   4   | Full journey with restart persistence, DB constraints and cascade, health and classify API, legacy endpoints |
| `test_nlp_ml.py`      |  11   | Preprocessing, segmentation, classifier, metrics, summariser, comparison (30 → 60 days), search              |

**Live end-to-end check and restart persistence.** Start the backend and the frontend first, then:

```powershell
python -m scripts.verify_live setup --base http://127.0.0.1:5173
# stop and restart `python run.py`, then:
python -m scripts.verify_live after-restart --base http://127.0.0.1:5173
```

In the build environment this registered a user, analysed three documents (13, 12 and 5 clauses), compared two leases (95.37 % similar: 12 unchanged, 3 modified, 1 added, 1 removed), and then, after stopping and starting PostgreSQL and restarting Flask, found all data unchanged.

Production build check: `cd frontend && npm run build`

**Not verified:** real-world contracts (only fictional samples), multi-page or scanned PDFs, load and concurrency, and `docker-compose.yml`. See `docs/testing-report.md`.

---

## Security

- Passwords: salted scrypt hashes. Sessions: JWT (HS256) with expiry and a server-side revocation list.
- Every document and comparison query filters on the caller's `user_id`; other users get `404`.
- Uploads: extension, magic-byte and zip-structure checks, size limit, server-generated UUID file names, resolved-path containment check.
- SQL: ORM and bound parameters only. Secrets come from `backend/.env`. Error details are only logged on the server.
- Trade-offs: the JWT is kept in `localStorage`; there is no rate limiting and no e-mail verification.

## Troubleshooting

| Symptom                                        | Fix                                                                                    |
| ---------------------------------------------- | -------------------------------------------------------------------------------------- |
| `password authentication failed`               | `DB_PASSWORD` in `backend\.env` is wrong.                                              |
| `connection refused` on port 5432              | Start the PostgreSQL service (`services.msc` → _postgresql-x64-16_).                   |
| `'psql' is not recognized`                     | Add `C:\Program Files\PostgreSQL\16\bin` to PATH, or use pgAdmin.                      |
| Health shows `nltk_resources: missing`         | `python -m scripts.setup_nlp` (internet needed once).                                  |
| `Can't find model 'en_core_web_sm'`            | `python -m spacy download en_core_web_sm`                                              |
| Health shows `classifier: model files missing` | `python machine_learning\training\train.py` from the project root.                     |
| PowerShell blocks `Activate.ps1`               | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`                                  |
| Frontend: "Cannot reach the server"            | Flask is not running on port 5000.                                                     |
| `pip install` fails building a package         | Use Python 3.11 or 3.12 and upgrade pip.                                               |
| PDF shows _Failed – no extractable text_       | It is a scanned image and OCR is not included. Use a text-based PDF or DOCX.           |
| Port 5000 or 5173 in use                       | Set `FLASK_PORT` in `.env` (and `VITE_PROXY_TARGET`), or `npm run dev -- --port 5174`. |
| Tests fail: "database does not exist"          | `python -m scripts.init_db --test`                                                     |
| `pytest` not recognized                        | Wrong virtual environment. Activate `backend\venv` and run `python -m pytest -v`.      |
| `verify_live`: connection refused on 5173      | Start both `python run.py` and `npm run dev` first.                                    |

## Known limitations

- Classification accuracy is limited by small, project-authored training data. There is no separate class for lease term or duration, so a clause like "The lease shall begin on…" lands under _Termination_.
- **No OCR:** scanned PDFs are rejected. Word auto-numbering (e.g. "1.1") that is not typed text is not extracted.
- Clause boundaries are heuristic (paragraphs, numbered items, sentences).
- Summaries are extractive and may omit important legal details. Search is retrieval-only.
- No rate limiting or e-mail verification. Analysis runs synchronously in the request.
- The document workspace makes one duplicate document request.

## Roadmap

- [ ] OCR for scanned documents
- [ ] Larger, more varied training data and more clause classes, evaluated on real contracts
- [ ] Better clause-boundary detection and Word auto-numbering support
- [ ] Background processing for long analyses, and load testing
- [ ] E-mail verification and rate limiting

## Project structure

```
Smart-Legal-Document-Analysis-System/
├── frontend/             React app (src/pages, components, context, services, routes, layouts)
├── backend/              Flask app (app/models, routes, services, document_processing, nlp, ml, utils)
│   ├── migrations/       Alembic migrations (the source of truth for the schema)
│   ├── scripts/          init_db.py, setup_nlp.py, verify_live.py
│   └── tests/            32 automated tests (pytest, real PostgreSQL)
├── machine_learning/     datasets, training script, trained model files, evaluation
├── database/             schema.sql (dumped from the migrated DB), seed.py (optional demo data)
├── sample_documents/     FICTIONAL sample contracts + deliberately broken files for testing
└── docs/                 architecture, database, API, UML compliance, integration, testing, ...
```

## Documentation

More detail is in the `docs/` folder: `architecture.md`, `api-documentation.md`, `database-design.md`, `database-verification-report.md`, `integration-report.md`, `requirements-compliance.md`, `testing-report.md` and `uml-compliance.md`.
