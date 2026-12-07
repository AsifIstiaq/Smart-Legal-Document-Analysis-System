# SMART LEGAL DOCUMENT ANALYSIS SYSTEM USING 
# OFFLINE NLP AND MACHINE-LEARNING TECHNIQUES

**Offline NLP and machine-learning techniques for understanding legal documents**
CSE 3200 System Development Project · Khulna University of Engineering & Technology (KUET)

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-backend-000000?logo=flask&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF%20%2B%20SVM-F7931E?logo=scikitlearn&logoColor=white)
![Tests](https://img.shields.io/badge/tests-70%20passing-brightgreen)
![Offline](https://img.shields.io/badge/runs-100%25%20offline-542333)

Upload a Bangladesh employment document (appointment letter, employment agreement, probation / termination / resignation letter, salary or leave policy) as PDF or DOCX. The system classifies each clause into **nine employment categories**, extracts the stated terms (salary, hours, leave, probation, notice), links clauses to the **supplied Bangladesh labour-law reference corpus** with an explanation for each link, lists points for human review, writes a short summary, answers plain-language questions, and shows what changed between two versions. Everything runs on your own computer: **after the one-time setup there is no internet connection and no external AI service, and your documents never leave your machine.**

> ⚖️ _This system provides AI-assisted legal document analysis for informational purposes only. It does not provide professional legal advice and should not replace consultation with a qualified legal professional._

> The legal corpus holds 19 records, only 5 of them with a short excerpt from an unofficial translation, so most labour-law checks end in **"could not verify"**. The system never states that a document is compliant or non-compliant. See [Dataset and model honesty](#dataset-and-model-honesty).

---

## Table of contents

- [What changed in the employment release](#what-changed-in-the-employment-release)
- [Features](#features)
- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [Getting started (Windows + VS Code)](#getting-started-windows--vs-code)
- [Using the application](#using-the-application)
- [How it works](#how-it-works)
- [Labour-law retrieval](#labour-law-retrieval)
- [Dataset and model honesty](#dataset-and-model-honesty)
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

## What changed in the employment release

The existing architecture (React 18 + Vite, Flask, PostgreSQL 16 / SQLAlchemy / Alembic, JWT, NLTK / spaCy, scikit-learn, PyPDF2, python-docx) is unchanged. All earlier features still work, and existing data is preserved.

| Area                   | Change                                                                                                                                                                                                                                                                                                                                        |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Classifier             | New **nine-class** model (`bdemp-tfidf-linsvc-1.0.0`). TF-IDF + calibrated Linear SVM with class weights, document/family-level splits, test set used once. There is no "Other" class: low-confidence passages are **unclassified**. The old 5-class model is archived in `machine_learning/archive/contract_5class_v1/`.                     |
| Clause pipeline        | Letter boilerplate (subject, salutation, sign-off, signature, reference lines) is skipped. Mixed-topic paragraphs are split into sentences. Every clause keeps its exact source offsets.                                                                                                                                                      |
| Information extraction | Designation, employment type, pay amounts (BDT / Tk / Taka / ৳, `/-`), hours per day/week, time range, working days, leave entitlements, probation (incl. "six (6) months"), and notice periods per sentence with the party they apply to and whether they apply during probation. Each value links to its source.                            |
| Document category      | One of 8 employment categories, set by the user on upload / Overview or detected from the title / subject line. A user choice is kept.                                                                                                                                                                                                        |
| Legal retrieval        | A separate `app/legal` component over the supplied corpus. Clause → provision links come with a reason, section, source URL, text status and corpus version. Review items come in 5 kinds, and missing information is kept separate from inconsistencies.                                                                                     |
| Database               | One additive Alembic migration (`a7d4e2b91c10`): new columns on `documents`, `clauses` and `analysis_results`, plus new tables `legal_references` and `compliance_findings`. Existing clauses are **kept and tagged** `contract-5class-v1` (legacy); the downgrade is complete.                                                               |
| Frontend               | Nine colour-coded categories with legacy badges, confidence, "needs review" and alternative labels, an unclassified list, a new **Labour law** tab, a **Labour Law Corpus** page with search, category select / filter / change, employment-terms table with source jumps, dashboard breakdowns, and a model evaluation table by test source. |
| Tests                  | 32 → **70** tests, including migration preservation on a separate database, corpus integrity, no-invented-citation checks, the full upload → legal API workflow, and frontend/backend taxonomy consistency.                                                                                                                                   |

## Features

| Feature                    | Description                                                                                                                                                                                                                                                                                           |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Accounts**               | Register, log in, update profile and password. Logout revokes the token on the server.                                                                                                                                                                                                                |
| **Document management**    | Upload PDF/DOCX, search, filter by status and file type, rename, delete, download the original.                                                                                                                                                                                                       |
| **Text extraction**        | PyPDF2 and python-docx (including tables). Encrypted, scanned, corrupt and empty files get a clear error message.                                                                                                                                                                                     |
| **Clause classification**  | Classifies each clause unit as _Employment Terms, Salary & Compensation, Working Hours, Leave & Holidays, Probation, Termination, Notice Period, Responsibilities_ or _Confidentiality_, with calibrated confidence, top-3 alternatives and a needs-review flag. Below the threshold: _unclassified_. |
| **Information extraction** | Parties, amounts, durations and dates, plus employment terms (designation, pay, hours, leave, probation, notice by party), each linked to the source text.                                                                                                                                            |
| **Labour-law references**  | Links clauses to records of the supplied Bangladesh labour-law corpus and explains why. Lists points for review: potential inconsistency, differs from reference, conflicting sources, could not verify, missing information.                                                                         |
| **Document categories**    | Appointment letter, employment agreement, probation / termination / resignation letter, salary or leave/working-hour policy, other. Chosen by you, or detected.                                                                                                                                       |
| **Summaries**              | Extractive summaries (short, medium, long). Every sentence is copied from the document, nothing is invented.                                                                                                                                                                                          |
| **Intelligent search**     | Ask _"What are the termination conditions?"_ and get the matching passages with their source. Says so when nothing matches.                                                                                                                                                                           |
| **Document comparison**    | Clause-by-clause comparison of two versions: unchanged, modified, added, removed, plus value changes such as _30 days → 60 days_.                                                                                                                                                                     |
| **History and dashboard**  | Saved analyses, comparisons and searches, and live statistics.                                                                                                                                                                                                                                        |
| **Document workspace**     | Source text on the left; Overview, Clauses, Labour law, Summary and Analysis tabs on the right. "View in source text" highlights a clause or finding in place.                                                                                                                                        |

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
    FE -- "HTTP/REST (JSON, JWT)" --> API["Layer 2: Flask API<br/>(port 5001)"]
    API --> DP["Layer 3: Document processing<br/>extract and clean text"]
    DP --> NLP["Layer 4: NLP and ML engine<br/>classify (9 labels), extract terms, summarise, compare, search"]
    NLP --> LEG["Legal retrieval<br/>supplied corpus only"]
    API -- SQLAlchemy --> DB[("Layer 5: PostgreSQL")]
    API --> FS[["uploads/ on local disk"]]
```

Main workflow:

```mermaid
flowchart TD
    A[Upload PDF or DOCX] --> B[Validate and store file]
    B --> C[Extract and clean text]
    C --> D[Segment into clause units]
    D --> E[Classify clauses: 9 labels or unclassified]
    E --> E2[Extract employment terms + detect category]
    E2 --> E3[Link to labour-law corpus + review items]
    E3 --> F[Summary and key information]
    F --> G[(Save results in PostgreSQL)]
    G --> H[Show results in the web interface]
```

In development the frontend runs on port 5173 and Vite proxies every `/api` request to Flask on port **5001** (`FLASK_PORT` in `backend/.env`, `VITE_PROXY_TARGET` for the proxy), so no CORS setup is needed.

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

Set `DB_PASSWORD` to your PostgreSQL password and set `SECRET_KEY` and `JWT_SECRET_KEY` to long random strings. Keep `FLASK_PORT=5001` (the Vite proxy default). Generate a secret with:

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

This creates `legal_analysis_db` (and `legal_analysis_test` for pytest) and applies the Alembic migrations.
Alternatives: `flask --app run.py db upgrade`, or load `database\schema.sql` with `psql` and then run `flask --app run.py db stamp head` (the dump has no `alembic_version` row).

**Upgrading an existing installation?** Do not reset the database. Just run `flask --app run.py db upgrade`. The migration `a7d4e2b91c10` only adds columns and tables. Existing clauses keep their old labels and are tagged `contract-5class-v1`; the UI marks them "legacy" until you re-analyse the document. `flask --app run.py db downgrade c9abe4039c19` reverses it without touching the original rows.

### 7. Train or load the ML model (optional)

The trained nine-class model is already included in `machine_learning\models\`. To regenerate the template corpus, retrain and print the evaluation, run this from the **project root** (it takes about 2 seconds and is deterministic):

```powershell
cd ..
python machine_learning\datasets\bd_employment\build_template_corpus.py
python machine_learning\training\train.py
cd backend
```

### 8. Start the backend

```powershell
python run.py
```

Leave it running and open <http://127.0.0.1:5001/api/health>. It must show `"status": "ok"`, `"offline": true`, `"classifier": "ok"` and `"legal_corpus": "ok"`.

### 9. Start the frontend (second terminal)

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open **<http://localhost:5173>**.

_Optional demo data:_ `cd backend && python ..\database\seed.py` creates `demo@example.com` / `Demo12345` with the fictional employment samples and the sample contracts.

---

## Using the application

1. **Register** a new account, then log in.
2. **Upload** `sample_documents\bd_appointment_letter_v1.docx` (a FICTIONAL letter). Leave _Document type_ on "Detect automatically" and keep _Analyse immediately_ ticked.
3. Open the document and use the tabs:
   - **Overview:** detected category (change it here) and the source record (SHA-256, extractor, your note).
   - **Clauses:** nine categories with confidence, "Needs review", alternatives, linked provisions and the unclassified passages. _View in source text_ highlights the passage.
   - **Labour law:** applicability notes, points for review grouped by kind, and every linked provision with section, status, version, source link and the reason for the link.
   - **Analysis details:** the employment-terms table (each value jumps to its source) and the classifier evaluation by test source.
4. Upload `bd_appointment_letter_v2.docx` and compare v1 with v2 in **Compare Documents**. You will see:
   - _Notice Period: duration changed from 30 days to 60 days_;
   - _Probation: six (6) months to nine (9) months_;
   - a salary change;
   - one removed clause (festival bonuses) and one added clause (IP ownership).

   On v2's Labour law tab, the 9-month probation appears as a _potential inconsistency_ with the captured s.4(8) excerpt. Whether it applies depends on whether the employee is a "worker" doing clerical work, which the page says.

5. Open **Intelligent Search** and try _What is the notice period for resignation?_ or _How long is the probation period?_
6. Open **Labour Law Corpus** to browse or search the 19 supplied records.
7. Log out, close everything and start again. Your documents, clauses, references, summaries and comparisons are still there.

The original lease / NDA / service samples still work for search and comparison. They are not employment documents, so their clause labels are not meaningful.

**Files that are refused:** unsupported types, files whose content does not match the extension, files over 10 MB, scanned PDFs (no OCR) and password-protected PDFs. Each one gets a clear message.

---

## How it works

**Processing.** PyPDF2 / python-docx extract the text. Cleaning re-joins hyphenated words and removes only bare page numbers; digits, currency, negations and modal words (_shall_, _may_, _must_) are never stripped. The original extraction and the cleaned text are both stored, and every result points back into the cleaned text by character offsets.

**Clause units.** The structural segmenter (paragraphs, numbered items, long-paragraph sentences) is unchanged. On top of it:

- letter boilerplate is skipped and counted;
- a multi-sentence unit whose sentences get different labels is split into sentences;
- a document longer than `MAX_ANALYSIS_UNITS` (1500 passages) is analysed up to that limit, and the analysis says so;
- extracted text over `MAX_TEXT_CHARS` is rejected.

**Clause classification.** `text → lower-case, money/number placeholders, Bengali digits → ASCII, stop-words (minus protected legal words), lemmas → TF-IDF (1–2-grams, sublinear) → LinearSVC (C=3, balanced class weights) → sigmoid calibration → nine probabilities`. The label is the top class if its probability is ≥ 0.55 (chosen on validation; override with `CLAUSE_MIN_CONFIDENCE`), otherwise _unclassified_. If the top two probabilities are within 0.15, the clause is marked _needs review_.

**Employment terms.** Rule-based and quoted: designation, employment type, pay amounts, hours per day / week, time range, working days, leave entitlements, probation and notice periods (per sentence, with the party and whether it applies during probation). Nothing is inferred that is not written. Values are not checked for correctness.

**Category.** If you choose a category it is kept. Otherwise the title / subject line is checked first, then the opening text, in priority order: resignation, termination, probation, appointment, agreement, leave policy, salary policy. Resignation letters often mention the earlier appointment letter, which is why resignation comes first.

**Summarisation.** Sentences are scored by keyword frequency, damped for length, with a bonus for obligations, conditions, amounts and dates. The top sentences are returned in document order.

**Comparison.** Both documents are segmented, TF-IDF vectors are built (digits kept), clauses are aligned greedily by cosine similarity, and each pair becomes unchanged, modified, added or removed. Each pair gets a word-level diff and aligned value changes (amount, duration, date, %), so `[30 days, 30 days] → [30 days, 60 days]` reads _30 days to 60 days_.

**Search.** The query is expanded with a local thesaurus (including employment terms), then scored with TF-IDF cosine, keyword coverage and a category bonus from the classifier. Search only retrieves and quotes; it never generates answers.

### Classifier evaluation

| Test set (all synthetic)                                      | Clauses |          Accuracy |  Macro-F1 |
| ------------------------------------------------------------- | ------: | ----------------: | --------: |
| Template test (27 unseen template families)                   |     130 |         **0.900** | **0.899** |
| Supplied synthetic test (SYN002, one document, 6 of 9 labels) |       6 |             1.000 |     1.000 |
| All synthetic test                                            |     136 |             0.904 |     0.904 |
| **Authentic documents**                                       |   **0** | **not evaluated** |           |

At the 0.55 threshold, 82 % of in-scope test clauses get a label (99 % correct), and 13 of 14 out-of-scope sentences are left unclassified. Weakest classes: Responsibilities (F1 0.71), Employment Terms (recall 0.71) and Confidentiality (F1 0.82).

> These are synthetic-data numbers. Template test families share the template author's style, so they are optimistic; real-world accuracy is unknown. Full report: [`machine_learning/evaluation/MODEL_EVALUATION_REPORT.md`](machine_learning/evaluation/MODEL_EVALUATION_REPORT.md). Method: [`machine_learning/README.md`](machine_learning/README.md).

## Labour-law retrieval

`backend/app/legal/` is separate from the classifier. It reads `legal_corpus/legal_references.jsonl` **unchanged** (sha256-checked against `corpus_manifest.json`) and never generates legal text.

| Rule                                             | What it means for you                                                                                                                                                                                                                                                                                                 |
| ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Only supplied records are cited                  | Every reference shows legal document, section, Bangla heading, source URL, text status and corpus version. A record missing from the manifest, or the other way round, stops loading.                                                                                                                                 |
| Links are explained                              | Score = 0.55 × topic match + 0.45 × lexical similarity, and a shared retrieval term is always required. The reason (topic, shared terms, whether text was captured) is stored with the link.                                                                                                                          |
| Numbers are compared only with captured excerpts | Probation over 6 months against the s.4(8) excerpt (clerical work) gives a **potential inconsistency**. A resignation notice that is not 60 days, checked against the s.27 excerpt, gives **potential inconsistency** (longer) or **differs from reference** (shorter). The post-probation period is the one checked. |
| Everything else is "could not verify"            | Hours (s.100 / s.102), employer notice (s.26 has only opening words), dismissal and misconduct (not in corpus), probation 3–6 months (s.4 note is a summary), overtime (s.108), wage timing (s.123), and each linked record whose text is missing.                                                                    |
| Conflicts are reported                           | Maternity leave produces **conflicting sources** (the corpus records conflicting reports about a 2023 amendment).                                                                                                                                                                                                     |
| Missing ≠ violation                              | A topic the category normally covers but that was not found is reported as **missing information**, with the explicit note "This is not a legal violation".                                                                                                                                                           |
| Applicability is always uncertain                | The definition of "worker", covered establishments, exclusions and amendments are not in the corpus, so the page always says coverage could not be determined. It adds notes for managerial designations, EPZ mentions and an unknown category.                                                                       |
| Responsibilities and Confidentiality             | The corpus has no provision on either, so the page says so instead of linking anything.                                                                                                                                                                                                                               |

## Dataset and model honesty

- **Supplied dataset (v0.1):** 0 authentic documents, 8 fictional documents (46 clauses) and 19 legal-corpus records. Nothing in it is cleared for redistribution. Details and checks: [`docs/DATASET_PROVENANCE_REPORT.md`](docs/DATASET_PROVENANCE_REPORT.md).
- **Training data:** the 46 supplied synthetic clauses plus a **project-authored synthetic template corpus** (181 families, 714 rows, fictional employers), labelled `synthetic_template` everywhere. Synthetic rows are never reported as real.
- **No test leakage:** splits are by document or template family. Hyperparameters and the threshold were chosen on validation, the final model was fitted on train + validation, and test was evaluated once. `tests/test_employment.py` and the asserts in `train.py` check this.
- **Legal documents are not training examples.** Corpus records are used only for retrieval.

## REST API

Base URL `http://127.0.0.1:5001` (or `http://localhost:5173` through the Vite proxy). JSON in and out. Protected endpoints need `Authorization: Bearer <token>`.
Errors look like `{"error": "<message>", "code": "<machine_code>"}` with status 400, 401, 404 (not found _or not yours_), 409, 413, 415, 422 or 503.

| Method             | Endpoint                                   | Auth | Purpose                                                                                         |
| ------------------ | ------------------------------------------ | :--: | ----------------------------------------------------------------------------------------------- |
| POST               | `/api/auth/register`                       |      | Create an account → `{user, token}`                                                             |
| POST               | `/api/auth/login`                          |      | Log in → `{user, token}`                                                                        |
| POST               | `/api/auth/logout`                         |  ✔   | Revoke the token                                                                                |
| GET                | `/api/auth/me`                             |  ✔   | Current user                                                                                    |
| PUT                | `/api/users/profile`                       |  ✔   | Update profile or password                                                                      |
| POST               | `/api/documents`                           |  ✔   | Upload (multipart: `file`, `title?`, `analyze?`, `document_category?`, `source_note?`)          |
| GET                | `/api/documents?q=&status=&category=`      |  ✔   | List your documents                                                                             |
| GET / PUT / DELETE | `/api/documents/:id`                       |  ✔   | Details / update `title` and/or `document_category` / delete                                    |
| GET                | `/api/documents/:id/file`                  |  ✔   | Download the original                                                                           |
| GET                | `/api/documents/:id/text`                  |  ✔   | Raw and cleaned text with counts                                                                |
| POST               | `/api/documents/:id/analyze`               |  ✔   | Clauses, summary, parties, key information                                                      |
| GET                | `/api/documents/:id/analysis`              |  ✔   | Latest full analysis                                                                            |
| GET                | `/api/documents/:id/clauses`               |  ✔   | Clauses (flat, grouped, counts, linked provisions, unclassified passages, legacy flag)          |
| GET                | `/api/documents/:id/legal`                 |  ✔   | Latest labour-law analysis: summary, applicability, references, review items                    |
| GET / POST         | `/api/documents/:id/summary`               |  ✔   | Latest summary / generate one (`short`, `medium`, `long`)                                       |
| POST               | `/api/comparisons`                         |  ✔   | Compare two documents and store the result                                                      |
| GET / DELETE       | `/api/comparisons`, `/api/comparisons/:id` |  ✔   | History / result / delete                                                                       |
| POST               | `/api/search`                              |  ✔   | Retrieval-based search                                                                          |
| GET / DELETE       | `/api/search/history`                      |  ✔   | Search history                                                                                  |
| GET                | `/api/analysis/history`                    |  ✔   | All saved results                                                                               |
| GET                | `/api/dashboard`                           |  ✔   | Statistics and recent activity                                                                  |
| POST               | `/api/ml/classify`                         |  ✔   | Classify text → label (or `null` = unclassified), confidence, margin, nine probabilities, top-3 |
| GET                | `/api/ml/model-info`                       |  ✔   | Model version, labels, validation, test results by source, config                               |
| GET                | `/api/legal/corpus`                        |  ✔   | Corpus info and all 19 records                                                                  |
| GET                | `/api/legal/provisions/:key`               |  ✔   | One record (404 if not in the corpus)                                                           |
| GET                | `/api/legal/search?q=`                     |  ✔   | Retrieve records for a query                                                                    |
| GET                | `/api/meta/taxonomy`                       |      | The nine labels, legacy labels, categories (from `app/domain.py`)                               |
| GET                | `/api/health`                              |      | Database, model, legal corpus, NLTK and spaCy checks                                            |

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
    ANALYSIS_RESULTS ||--o{ LEGAL_REFERENCES : links
    ANALYSIS_RESULTS ||--o{ COMPLIANCE_FINDINGS : "review items"
    CLAUSES |o--o{ LEGAL_REFERENCES : "linked clause"
    CLAUSES |o--o{ COMPLIANCE_FINDINGS : "about clause"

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
        string document_category
        string category_method
        jsonb source_metadata
    }
    CLAUSES {
        int clause_id PK
        int document_id FK
        string clause_type
        float confidence_score
        int start_char
        int end_char
        string label_scheme
        string model_version
        jsonb probabilities
        bool needs_review
        jsonb extracted
    }
    ANALYSIS_RESULTS {
        int result_id PK
        int document_id FK
        string result_type
        float similarity_score
        string analysis_version
        jsonb employment_terms
        jsonb legal_summary
    }
    LEGAL_REFERENCES {
        int reference_id PK
        int result_id FK
        int clause_id FK
        string provision_key
        string section
        string corpus_version
        float relevance_score
        text relevance_reason
    }
    COMPLIANCE_FINDINGS {
        int finding_id PK
        int result_id FK
        int clause_id FK
        string finding_type
        string severity
        string certainty
        jsonb evidence
    }
```

- Eleven tables: `users`, `documents`, `document_texts`, `clauses`, `analysis_results`, `comparisons`, `search_history`, `revoked_tokens`, `legal_references`, `compliance_findings` and `alembic_version`.
- Migrations: `c9abe4039c19` (initial schema) → `a7d4e2b91c10` (nine labels + legal), which is additive with a full downgrade. Check constraints:
  - `ck_clauses_nine_labels`: a clause on the new scheme must use one of the nine labels;
  - document category and method values must be valid;
  - finding type, severity and certainty must be valid.
- Re-analysing a document replaces its clauses. Earlier analysis results, their references and their findings stay in history; the dashboard counts only the latest analysis per document.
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
SELECT label_scheme, clause_type, count(*) FROM clauses GROUP BY 1, 2 ORDER BY 1, 2;
SELECT finding_type, count(*) FROM compliance_findings GROUP BY 1;
SELECT provision_key, count(*) FROM legal_references GROUP BY 1 ORDER BY 2 DESC;
SELECT result_id, document_id, result_type, similarity_score FROM analysis_results ORDER BY 1;
\dt
```

---

## Testing

```powershell
cd backend
python -m pytest -v        # 70 tests on a real PostgreSQL test database (built from the real migrations)
```

Result of the last run (2026-12-05, Python 3.13, PostgreSQL 16): **70 passed**.

| Test file             | Tests | Covers                                                                                                                                                                                                                                                                                                                                                                              |
| --------------------- | :---: | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `test_auth.py`        |   8   | Registration, login, tokens, logout, profile, anonymous access                                                                                                                                                                                                                                                                                                                      |
| `test_documents.py`   |   9   | Upload, extraction, bad files, path traversal, oversize, rename/delete, cross-user access                                                                                                                                                                                                                                                                                           |
| `test_integration.py` |   4   | Full journey (employment letters) with restart persistence, DB constraints and cascade, health and classify API, legacy endpoints                                                                                                                                                                                                                                                   |
| `test_nlp_ml.py`      |  13   | Preprocessing, segmentation, nine-class predictions, abstention, metric recomputation from the saved model, summariser, comparison (lease 30 → 60 days; appointment letter v1 → v2), search                                                                                                                                                                                         |
| `test_employment.py`  |  20   | No split leakage, synthetic never marked authentic, exact label set (and refusal of a wrong one), DOCX/PDF extraction, category detection, boilerplate, offsets, mixed-topic splitting, durations / hours / notice parsing, employment terms, "Tk." sentence splitting                                                                                                              |
| `test_legal.py`       |  15   | Corpus integrity and checksum, mismatch fails loudly, grounded search, citations only from the corpus, numeric checks only against excerpts, post-probation notice, missing vs inconsistency, applicability, dismissal note, upload → analyse → clauses → legal → dashboard via the API, category kept / validated / changed, legal endpoints and auth, frontend ↔ backend taxonomy |
| `test_migrations.py`  |   1   | On a separate temporary DB: original schema → legacy rows → upgrade (rows kept, tagged legacy) → constraint → downgrade (rows kept) → upgrade                                                                                                                                                                                                                                       |

**Live check in a browser (done for this release).** Backend and Vite dev server, a fresh account and the four fictional employment samples uploaded through the API. Verified in the browser:

- dashboard;
- clauses (nine groups, unclassified list, provision link);
- labour-law tab (hash link to a provision, "view clause" highlighting);
- analysis details (employment terms, evaluation table);
- category change on Overview;
- comparison v1 → v2 (3 modified, 1 added, 1 removed);
- search and corpus search;
- history and the category filter.

No console errors. The file picker itself was not driven (the browser tool cannot choose local files); uploading is covered by the API tests.

`scripts/verify_live.py` (lease samples) was **not** re-run for this release. Production build: `cd frontend && npm run build` succeeded.

**Not verified:** real employment documents (none exist in the dataset), scanned or complex PDFs, Windows commands, `docker-compose.yml`, and load or concurrency. See [`docs/testing-report.md`](docs/testing-report.md).

---

## Security

- Passwords: salted scrypt hashes. Sessions: JWT (HS256) with expiry and a server-side revocation list.
- Every document and comparison query filters on the caller's `user_id`; other users get `404`.
- Uploads: extension, magic-byte and zip-structure checks, size limit, server-generated UUID file names, resolved-path containment check.
- SQL: ORM and bound parameters only. Secrets come from `backend/.env`. Error details are only logged on the server.
- Trade-offs: the JWT is kept in `localStorage`; there is no rate limiting and no e-mail verification.

## Troubleshooting

| Symptom                                                   | Fix                                                                                                                  |
| --------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `password authentication failed`                          | `DB_PASSWORD` in `backend\.env` is wrong.                                                                            |
| `connection refused` on port 5432                         | Start the PostgreSQL service (`services.msc` → _postgresql-x64-16_).                                                 |
| `'psql' is not recognized`                                | Add `C:\Program Files\PostgreSQL\16\bin` to PATH, or use pgAdmin.                                                    |
| Health shows `nltk_resources: missing`                    | `python -m scripts.setup_nlp` (internet needed once).                                                                |
| `Can't find model 'en_core_web_sm'`                       | `python -m spacy download en_core_web_sm`                                                                            |
| Health shows `classifier: model files missing`            | `python machine_learning\training\train.py` from the project root.                                                   |
| Health shows `classifier: … do not match the nine labels` | An old model file is in `machine_learning\models\`. Retrain with `train.py`.                                         |
| Health shows `legal_corpus: unavailable`                  | `legal_corpus\legal_references.jsonl` or `corpus_manifest.json` is missing or edited. Restore them from the package. |
| Clauses tab says "legacy"                                 | The document was analysed by the old model. Click _Re-analyse_ on Overview.                                          |
| `flask db upgrade` fails on `ck_clauses_nine_labels`      | Rows with new-scheme labels outside the nine exist. Inspect them with the SQL above; do not drop the database.       |
| PowerShell blocks `Activate.ps1`                          | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`                                                                |
| Frontend: "Cannot reach the server"                       | Flask is not running on port 5001 (or `FLASK_PORT` and `VITE_PROXY_TARGET` disagree).                                |
| `pip install` fails building a package                    | Use Python 3.11 or 3.12 and upgrade pip.                                                                             |
| PDF shows _Failed – no extractable text_                  | It is a scanned image and OCR is not included. Use a text-based PDF or DOCX.                                         |
| Port 5001 or 5173 in use                                  | Set `FLASK_PORT` in `.env` (and `VITE_PROXY_TARGET`), or `npm run dev -- --port 5174`.                               |
| Tests fail: "database does not exist"                     | `python -m scripts.init_db --test`                                                                                   |
| `pytest` not recognized                                   | Wrong virtual environment. Activate `backend\venv` and run `python -m pytest -v`.                                    |
| `verify_live`: connection refused on 5173                 | Start both `python run.py` and `npm run dev` first.                                                                  |

## Known limitations

- **No authentic evaluation.** Every reported score is on synthetic text. The classifier has never been measured on a real Bangladeshi employment document.
- **Partial legal corpus.** 19 records, 5 short excerpts from an unofficial translation (s.26 only its opening words), no Labour Rules 2015 provisions, no "worker" definition, and currency uncertain. Most checks therefore end in "could not verify". The system cannot say whether a document complies with the law, and does not try.
- **Applicability is not determined.** Managerial / supervisory staff and EPZ establishments may fall outside the Act. The system flags those cues but cannot decide.
- **English only.** Bangla text is not segmented or classified meaningfully; only Bengali digits are normalised.
- **Rule-based extraction.** Unusual phrasing (e.g. "three calendar months' salary in lieu") may be missed or mis-assigned to a party. Values are quoted, never corrected.
- **Category detection** is keyword-based on the title / opening text. Choose the category yourself when it matters.
- **PDF layout.** PDF extraction can join lines into one paragraph. Boilerplate inside such a paragraph is then not skipped, and mixed paragraphs rely on sentence splitting.
- **No OCR.** Scanned PDFs are rejected. Word auto-numbering (e.g. "1.1") that is not typed text is not extracted.
- Summaries are extractive and may omit important details. Search is retrieval-only.
- No rate limiting or e-mail verification. Analysis runs synchronously in the request.

## Roadmap

- [ ] Collect, license-check, redact and annotate **real** employment documents, then evaluate on them (the pipeline for this is ready: `--authentic-csv`).
- [ ] Capture official statutory text (bdlaws) for the linked sections, the "worker" definition and Labour Rules 2015, so more checks can run.
- [ ] Bangla-language support.
- [ ] OCR for scanned documents. Background processing and load testing.
- [ ] E-mail verification and rate limiting.

## Project structure

```
Smart-Legal-Document-Analysis-System/
├── frontend/             React app (src/pages incl. DocumentLegal.jsx, LegalCorpus.jsx; utils/format.js mirrors the taxonomy)
├── backend/              Flask app
│   ├── app/domain.py     nine labels, categories, expected topics (single source of truth)
│   ├── app/nlp/          clauses.py (units, boilerplate, category), employment_extraction.py, segmenter, summariser, comparator, search
│   ├── app/legal/        corpus.py (loader + retrieval), analysis.py (links + review items)
│   ├── migrations/       Alembic: c9abe4039c19 initial, a7d4e2b91c10 nine labels + legal
│   ├── scripts/          init_db.py, setup_nlp.py, verify_live.py
│   ├── tests/            70 automated tests (pytest, real PostgreSQL)
│   └── .env.example      placeholders only
├── machine_learning/
│   ├── datasets/bd_employment/   supplied/ (unchanged dataset copy), template corpus + generator
│   ├── training/train.py         reproducible training + evaluation
│   ├── models/                   nine-class model, metrics.json, training_config.json
│   ├── evaluation/               MODEL_EVALUATION_REPORT.md, JSON report, confusion matrices
│   └── archive/contract_5class_v1/  the previous model, data and script
├── legal_corpus/         legal_references.jsonl (unchanged) + corpus_manifest.json (keys, retrieval aids, checksum)
├── database/             schema.sql (dumped from the migrated DB), seed.py
├── sample_documents/     FICTIONAL employment samples (bd_*) + earlier sample contracts and broken files
└── docs/                 DATASET_PROVENANCE_REPORT.md, architecture, database, API, testing, ...
```

## Documentation

- [`docs/DATASET_PROVENANCE_REPORT.md`](docs/DATASET_PROVENANCE_REPORT.md): what the supplied dataset contains, licences, what ships.
- [`docs/CHANGED_FILES.md`](docs/CHANGED_FILES.md): every file added, changed or archived in this release compared with the previous release.
- [`machine_learning/evaluation/MODEL_EVALUATION_REPORT.md`](machine_learning/evaluation/MODEL_EVALUATION_REPORT.md): full evaluation with per-class tables and confusion matrices.
- [`machine_learning/README.md`](machine_learning/README.md): training method.
- `docs/`: `architecture.md`, `api-documentation.md`, `database-design.md`, `database-verification-report.md`, `integration-report.md`, `requirements-compliance.md`, `testing-report.md`, `uml-compliance.md`.
