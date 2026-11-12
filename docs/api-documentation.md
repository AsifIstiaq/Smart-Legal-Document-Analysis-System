# REST API

Base URL: `http://127.0.0.1:5000` (or via the Vite proxy `http://localhost:5173`). JSON in/out. Protected endpoints need `Authorization: Bearer <token>`.
Errors: `{"error": "<message>", "code": "<machine_code>"}` with 400 (bad request), 401 (auth), 404 (not found *or not yours*), 409 (conflict), 413, 415, 422 (validation / no text), 503 (model/resource missing).

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` `{name,email,password}` | – | Create account → `{user, token}` (201; 409 duplicate email) |
| POST | `/api/auth/login` `{email,password}` | – | → `{user, token}` (401 generic on failure) |
| POST | `/api/auth/logout` | ✔ | Revokes the token server-side |
| GET | `/api/auth/me` | ✔ | Current user |
| PUT | `/api/users/profile` `{name?,email?,current_password?,new_password?}` | ✔ | Update profile / password |
| POST | `/api/documents` multipart `file`, `title?`, `analyze?` | ✔ | Upload (PDF/DOCX), extract text, optionally analyse. Unreadable files are stored with `processing_status:"failed"` and an `error_message` |
| GET | `/api/documents?q=&status=` | ✔ | List own documents |
| GET / PUT / DELETE | `/api/documents/:id` | ✔ | Details / rename `{title}` / delete (file + dependent rows) |
| GET | `/api/documents/:id/file` | ✔ | Download original |
| GET | `/api/documents/:id/text` | ✔ | `{raw_text, cleaned_text, page_count, word_count, sentence_count}` |
| POST | `/api/documents/:id/analyze` `{summary_length?}` | ✔ | Clauses + summary + parties + key info, saved to PostgreSQL |
| GET | `/api/documents/:id/analysis` | ✔ | Latest full analysis |
| GET | `/api/documents/:id/clauses` | ✔ | Clauses (flat list, grouped by type, counts) |
| GET / POST | `/api/documents/:id/summary` (`{length: short|medium|long}`) | ✔ | Latest saved summary / generate a new saved one |
| POST | `/api/comparisons` `{document_a_id,document_b_id}` | ✔ | Compare and store |
| GET | `/api/comparisons`, `/api/comparisons/:id`; DELETE `/api/comparisons/:id` | ✔ | History / result / delete |
| POST | `/api/search` `{query, document_ids?, top_k?}` | ✔ | Retrieval-based search |
| GET / DELETE | `/api/search/history` | ✔ | Search history |
| GET | `/api/analysis/history` | ✔ | All saved analysis/summary/comparison results |
| GET | `/api/dashboard` | ✔ | Live statistics + recent activity |
| POST | `/api/ml/classify` `{text | texts[]}` | ✔ | Classification API → label, confidence, class probabilities |
| GET | `/api/ml/model-info` | ✔ | Selected model + real evaluation metrics |
| GET | `/api/health` | – | DB / model / NLTK / spaCy checks (503 if degraded) |
| POST | `/upload`, `/analyze`, `/summarize`, `/search`, `/compare` | ✔ | **Legacy aliases** of the Week-4/5/6 prototypes (now authenticated) |
