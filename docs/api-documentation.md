# REST API

Base URL: `http://127.0.0.1:5001` (or via the Vite proxy `http://localhost:5173`). JSON in/out. Protected endpoints need `Authorization: Bearer <token>`.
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


## Employment / labour-law additions (analysis version `bd-employment-pipeline-2.0.0`)

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `/api/documents` multipart `file`, `title?`, `analyze?`, **`document_category?`**, **`source_note?`** (≤ 500 chars) | ✔ | Upload. An invalid category gives 422 `invalid_category`. A given category is stored with `category_method = "user"` and kept by later analyses. |
| GET | `/api/documents?category=<key>` | ✔ | Filter by category (`appointment_letter`, `employment_agreement`, `probation_agreement`, `termination_letter`, `resignation_letter`, `salary_compensation_policy`, `leave_working_hour_policy`, `other`). |
| PUT | `/api/documents/:id` `{title?, document_category?}` | ✔ | Rename and/or set the category (`null` = detect again on the next analysis). 422 if neither is given. |
| GET | `/api/documents/:id/clauses` | ✔ | Adds per clause: `label_scheme`, `is_legacy`, `model_version`, `probabilities {top, margin}`, `needs_review`, `extracted`, `legal_references[]`. Adds at top level: `legacy`, `unclassified[]`, `unclassified_count`, `min_confidence`. |
| GET | `/api/documents/:id/legal` | ✔ | `{document, legal: {result_id, generated_date, summary, references[], findings[]}}`. Returns 404 `no_analysis` or `no_legal_analysis` (analysed before this release; re-analyse). |
| GET | `/api/legal/corpus` | ✔ | `{corpus: {corpus_version, records, records_with_excerpt, integrity_ok, ...}, provisions[]}` |
| GET | `/api/legal/provisions/:key` | ✔ | One record; 404 `not_in_corpus` |
| GET | `/api/legal/search?q=` (2-300 chars) | ✔ | `{query, corpus_version, total, results[] (with score, matched_terms), message}`. The message says "does not mean no law applies" when there are no hits. |
| GET | `/api/meta/taxonomy` | – | `clause_labels`, `label_scheme`, `legacy_label_scheme`, `legacy_labels`, `document_categories`, `analysis_version` |
| POST | `/api/ml/classify` | ✔ | Applies the abstention threshold: `label` is `null` below it. Returns `predicted_label`, `confidence`, `margin`, `needs_review`, `probabilities` (nine), `top` (3), plus `min_confidence` and `model_version`. |
| GET | `/api/dashboard` | ✔ | Adds `stats.clauses_needing_review`, `stats.legal_references`, `stats.review_items` (potential inconsistencies), `clause_label_counts` (nine), `category_breakdown`, `finding_counts` (latest analysis per document). |
| GET | `/api/health` | – | Adds `checks.legal_corpus` and `analysis_version`. The classifier check fails if the model's labels are not the nine labels. |

**Analysis result** (`GET /api/documents/:id/analysis`, `analysis` object) adds:
- `analysis_version`, `model_version`;
- `employment_terms` (designation, employment_type, salary_amounts[], hours_per_day / week, time_range, working_days, leave_entitlements[], probation_period, notice_periods[] with `applies_to`, `during_probation`, `pay_in_lieu`; every item has offsets and a `source` clause span);
- `legal_summary`;
- in `stats`: `unclassified_count`, `unclassified[]`, `needs_review`, `boilerplate_skipped`, `split_paragraph_units`, `truncated`, `max_units`, `category {category, method, evidence}`, `label_scheme`, `min_confidence`.

**Finding types:**
- `potential_inconsistency`: severity `review`, certainty `medium`; only against a captured excerpt.
- `differs_from_reference`
- `conflicting_sources`
- `could_not_verify`
- `missing_information`: never a violation; has no provision.
