# Smart Legal Document Analysis System
**Offline NLP and Machine-Learning Techniques** · CSE 3200 System Development Project · KUET

One unified application (it replaces the three separate Week-4/5/6 prototypes):

* **Frontend:** React 18 + Vite, React Router, Axios
* **Backend:** Python Flask, SQLAlchemy, Flask-Migrate (Alembic), JWT auth
* **Database:** PostgreSQL 16 (users, documents, extracted text, clauses, analysis results, comparisons, search history)
* **NLP/ML:** NLTK, spaCy, scikit-learn (TF-IDF + Linear SVM), PyPDF2, python-docx, joblib
* **Offline:** after the one-time setup, no internet and no external AI service is used. Documents never leave your machine.

> ⚖️ *This system provides AI-assisted legal document analysis for informational purposes only. It does not provide professional legal advice and should not replace consultation with a qualified legal professional.*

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

---
## Windows + VS Code setup (step by step)

### 1. Install the prerequisites
| Tool | Version | Notes |
|---|---|---|
| Python | **3.11 or 3.12** | python.org → tick **"Add python.exe to PATH"** |
| Node.js | 18 or newer (LTS) | nodejs.org |
| PostgreSQL | 14 or newer (built with 16) | postgresql.org → remember the password you set for user `postgres` |
| VS Code | any | optional but recommended |

*(Alternative to installing PostgreSQL: `docker compose up -d db` in the project folder; password `postgres`.)*

Check in a new terminal (PowerShell):
```powershell
python --version
node --version
psql --version      # if 'psql' is not found, add C:\Program Files\PostgreSQL\16\bin to PATH, or use pgAdmin
```

### 2. Extract and open
Right-click the ZIP → *Extract All…*, then:
```powershell
cd C:\path\to\Smart-Legal-Document-Analysis-System
code .
```
Use the VS Code terminal (``Ctrl+` ``) for everything below.

### 3. Configure PostgreSQL credentials
```powershell
cd backend
copy .env.example .env
notepad .env
```
Set `DB_PASSWORD` to your PostgreSQL password, and set `SECRET_KEY` and `JWT_SECRET_KEY` to long random strings
(generate one with `python -c "import secrets; print(secrets.token_hex(32))"`).

### 4. Create the Python virtual environment and install the backend
```powershell
# still in backend\
python -m venv venv
venv\Scripts\Activate.ps1          # PowerShell. If blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
# cmd.exe users:  venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

### 5. Install the local NLP resources (needs internet, one time only)
```powershell
python -m spacy download en_core_web_sm
python -m scripts.setup_nlp
```
Expected: `NLTK punkt_tab: OK`, `stopwords: OK`, `wordnet: OK`, `spaCy en_core_web_sm: OK`.

### 6. Create the database and run migrations
```powershell
python -m scripts.init_db --test
```
This creates `legal_analysis_db` (and `legal_analysis_test` for pytest) if they do not exist, then applies the Alembic
migration that creates all tables. (Alternative: `flask --app run.py db upgrade` after creating the DB yourself, or
load `..\database\schema.sql` with psql.)

### 7. Train or load the ML model
Trained model files are **already included** in `machine_learning\models\` — you can skip training. To retrain
(and see the real evaluation metrics printed):
```powershell
cd ..
python machine_learning\training\train.py
cd backend
```
If you see *"Could not load model"* (a scikit-learn version mismatch), run the training command again.

### 8. Start the Flask backend
```powershell
python run.py
```
Leave it running. Check: open <http://127.0.0.1:5000/api/health> → `"status": "ok"`.

### 9. Install and start the React frontend (a second terminal)
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```
Open **<http://localhost:5173>**. (Vite proxies `/api` to Flask on port 5000, so no CORS setup is needed.)

### 10. Use the application
1. **Register** a new account (Register page). Then log in.
2. **Upload** `sample_documents\lease_agreement_v1.docx` (leave *Analyse immediately* ticked).
3. Open **Analysis / Clauses / Summary** tabs. Clauses are grouped by category; “View in source text” highlights the passage.
4. Upload `lease_agreement_v2.docx`, go to **Compare Documents**, choose v1 → v2. You will see *Payment duration changed from 30 days to 60 days*, one removed and one added clause.
5. **Intelligent Search**: try *What are the termination conditions?* or *What are the tenant's responsibilities?*
6. Log out, close everything, start again: your documents, clauses, summaries and comparisons are still there.

Optional demo data: `cd backend && python ..\database\seed.py` (creates `demo@example.com` / `Demo12345` with the sample contracts).

### 11. Verify the data in PostgreSQL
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
(or use pgAdmin → Databases → legal_analysis_db → Schemas → public → Tables → right-click → View/Edit Data).

### 12. Run the automated tests and the live verification
```powershell
cd backend
pytest -v                                         # 32 tests, real PostgreSQL test database
python -m scripts.verify_live setup --base http://127.0.0.1:5173
# stop and restart `python run.py`, then:
python -m scripts.verify_live after-restart --base http://127.0.0.1:5173
```
Production build check: `cd frontend && npm run build`.

---
## Common problems
| Symptom | Fix |
|---|---|
| `psycopg2.OperationalError: password authentication failed` | `DB_PASSWORD` in `backend\.env` is wrong. |
| `connection refused` on port 5432 | PostgreSQL service not running: Win+R → `services.msc` → *postgresql-x64-16* → Start. |
| `'psql' is not recognized` | Add `C:\Program Files\PostgreSQL\16\bin` to PATH or use pgAdmin. |
| `Missing NLTK resources` / health says `nltk_resources: missing` | `python -m scripts.setup_nlp` (internet needed once). |
| `Can't find model 'en_core_web_sm'` | `python -m spacy download en_core_web_sm` (party extraction still works with patterns only, but with fewer fallbacks). |
| Health says `classifier: model files missing` | `python machine_learning\training\train.py` from the project root. |
| PowerShell blocks `Activate.ps1` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| Frontend shows “Cannot reach the server” | Flask is not running on port 5000 (step 8). |
| `pip install` fails building a package | Use Python 3.11/3.12 (not 3.13+) and upgrade pip. |
| Uploaded PDF shows *Failed – no extractable text* | It is a scanned image; OCR is not included. Use a text-based PDF or DOCX. |
| *Password-protected PDF* | Remove the password first. |
| Port 5000/5173 already in use | Set `FLASK_PORT` in `.env` (and `VITE_PROXY_TARGET`), or run `npm run dev -- --port 5174`. |
| Tests fail with “database does not exist” | `python -m scripts.init_db --test` |

## Known limitations (be upfront in your viva)
* Clause classification accuracy is limited by small, project-authored training data — see `machine_learning/README.md` for real numbers.
* No OCR: scanned PDFs are rejected with a clear message. Word auto-numbering (e.g. "1.1") that is not typed text is not extracted.
* Clause boundaries are heuristic (paragraphs / numbered items / sentences).
* Summaries are extractive and may omit important legal details; search is retrieval-only (it never generates answers).
* No rate-limiting or email verification (out of scope); JWT is kept in `localStorage` (standard SPA trade-off).
* See `docs/testing-report.md` for what was and was not verified in the build environment.
