# Testing report

## Release: Bangladesh employment dataset integration (`bd-employment-pipeline-2.0.0`), 2026-12-05

**Environment:**
- Python 3.13.9, Node 24.21
- PostgreSQL 16.15 (Docker container)
- scikit-learn 1.8.0, spaCy 3.8.16, Flask 3.1.3, SQLAlchemy 2.1.4

### A. Automated backend tests: executed
`cd backend && pytest -q` → **70 passed** in 7.3 s, against a real PostgreSQL test database built from the Alembic migrations.

| File | Tests | Covers |
|---|---:|---|
| test_auth.py | 8 | register, login, JWT, validation (unchanged from the previous release) |
| test_documents.py | 9 | upload, list, delete, ownership, file-type checks |
| test_integration.py | 4 | full journey: register → upload the two appointment-letter versions → analyse → nine-label clauses → search → compare → dashboard; DB constraint; classify; health |
| test_nlp_ml.py | 13 | preprocessing, nine labels, abstention (low confidence gives unclassified), recomputing metrics from the saved model, comparison of v1/v2 letters, search |
| test_employment.py | 20 | split leakage, metrics by source, DOCX/PDF extraction, category detection, test banner not used as evidence, offsets, mixed-topic splitting, duration/hours/notice parsing, per-sentence notice terms |
| test_legal.py | 15 | corpus integrity and checksum, citations only from corpus keys, numeric checks only against captured excerpts, missing information kept separate from inconsistencies, applicability, legal API workflow, auth, taxonomy agrees with the frontend |
| test_migrations.py | 1 | on a temporary DB: legacy data at the previous revision, then upgrade to head (rows kept and tagged `contract-5class-v1`), constraint, downgrade, re-upgrade |

### B. Classifier: executed
`python machine_learning/training/train.py` was run twice and produced identical metrics.

| Test set | Accuracy | Macro-F1 |
|---|---:|---:|
| Template test (n = 130) | 0.900 | 0.899 |
| SYN002 test (n = 6) | 1.000 | 1.000 |
| All synthetic test | 0.904 | 0.904 |
| **Authentic** | **not evaluated** (0 records exist) | |

Details are in `machine_learning/evaluation/MODEL_EVALUATION_REPORT.md`.

### C. Database: executed
- `flask db upgrade` on a development database that already held data from the previous release: existing rows kept.
- `database/schema.sql` re-dumped and loaded on an empty database: 11 tables.

### D. Frontend: executed
`npm ci && npm run build` → success.

### E. Live browser check: executed
The built-in browser was run against Vite (5173) → Flask (5001) → PostgreSQL, with a test account. Steps:
1. Register and log in.
2. Upload through the API, because the browser tool cannot use a file-picker.
3. Open every page: Dashboard, My Documents (category filter), Details (category change), Analysis (employment terms, labour-law summary, model info), Clauses (nine groups, unclassified, legal refs → anchor), Labour law tab, Labour Law Corpus (search, Show all), Search, Compare (v1 vs v2), Upload form.

Every button that was clicked worked. There were no console errors.

### Not verified this release
| Item | Reason |
|---|---|
| `scripts/verify_live.py` | Not re-run for this release. It was written for the 5-class model; the integration test covers the same journey. |
| Upload through the browser's file-picker | The browser tool cannot open a file chooser. The same endpoint was used through the API and through pytest. |
| Real employment documents | None exist in the dataset. All results are on synthetic or fictional text. |
| Windows commands, `docker-compose.yml` | Not run. |
| Scanned PDFs, Bengali-language documents | Not supported or not tested. Bengali digits are normalised, but Bengali text is not classified meaningfully. |

### Defects found by testing in this release and fixed
1. **Category detection:** the test banner ("not a real appointment letter") made resignation letters and agreements read as appointment letters. Banner lines are now ignored, and "resignation from the post" is recognised.
2. **Notice period:** the resignation-notice check used the 30-day probation notice instead of the post-probation period. Notice terms are now parsed per sentence, and the post-probation term is preferred.
3. **Summary sentences** were cut at "Tk." The splitter now joins sentences that end in a known abbreviation.
4. **Summaries** began with the fictional-sample banner. Banners are now stripped.
5. **Comparison:**
   - a changed duration was reported as an addition ("Duration added: 60 days"), not 30 → 60. Values are now aligned with difflib.
   - money amounts kept a trailing comma. Fixed in the regex.
6. **EPZ applicability:** the pattern was case-sensitive. Fixed.
7. **Corpus excerpt count:** the dataset README says 4; the data has 5. The manifest and tests now use 5.
8. **Migration test** deadlocked on its own open transaction. Fixed by committing before each Alembic step.

---

# Previous release (5-class contract model): kept for history

Environment: Linux sandbox, Python 3.12.3, Node 22, PostgreSQL 16.15, scikit-learn 1.8.0, spaCy 3.8.16 + en_core_web_sm 3.8.0.
**Not tested on Windows** (see "Not verified").

## 1. Automated backend tests — executed
`cd backend && pytest -v` → **32 passed** (real PostgreSQL test DB built from the real Alembic migration; full log below).

## 2. Live end-to-end + restart persistence — executed
`python -m scripts.verify_live setup --base http://127.0.0.1:5173` (through the Vite dev proxy to Flask) → all checks PASS: register, SQL proof of the `users` row with a scrypt hash, login, upload+analyse 3 documents (13/12/5 clauses), comparison (95.37 %: 12 unchanged / 3 modified / 1 added / 1 removed), search, SQL row counts.
Then PostgreSQL was **stopped and started**, Flask restarted as a new process, and `verify_live after-restart` → all checks PASS (login with the saved account, 3 documents, clauses, summary, comparison, DB rows unchanged, files still on disk).

## 3. Frontend build — executed
`npm install && npm run build` → success (110 modules, 266 kB JS / 86 kB gzip). The Vite dev server proxy was used for section 2.

## 4. ML evaluation — executed (`machine_learning/models/metrics.json`)
5-fold CV on training data, then one hold-out evaluation (75 hand-written sentences): see `machine_learning/README.md`. Selected: calibrated Linear SVM; **hold-out accuracy 0.867, macro-P 0.872, macro-R 0.867, macro-F1 0.865**. Weakest classes: Termination (recall 0.73) and Obligation (recall 0.73). CV (0.98) ≫ hold-out (0.87) because the training data is templated. One test recomputes the hold-out accuracy from the saved model and asserts it matches `metrics.json`.

## 5. Not verified (and why) — do not treat as proven
| Item | Reason |
|---|---|
| **Browser/UI interaction** (clicking pages, drag-and-drop, toasts, responsive layout) | No browser could be installed in the sandbox (download blocked). The UI compiles and every page's API calls were exercised through `verify_live`/pytest, but the rendered pages were **never viewed or clicked**. Expect to find cosmetic issues. |
| Windows commands in README | Written for Windows but executed only on Linux. |
| `docker-compose.yml` | Docker not available. |
| Fresh-venv `pip install -r requirements.txt` | Only `pip install --dry-run` (resolves, no conflicts); packages were already installed. |
| Real-world contracts | Only fictional sample contracts were used. Classifier accuracy on real contracts is unknown and probably lower than 0.87. |
| Multi-page / scanned / complex-layout PDFs | One short text PDF tested; scanned PDFs are only rejected, not read. |
| Load / concurrency | Not tested. Analysis runs synchronously in the request. |

## 6. Defects found by testing and fixed
1. NLTK WordNet stored as `wordnet.zip` was reported "missing" → would have broken fresh installs.
2. `import app.models` inside `create_app` shadowed the Flask `app` variable.
3. Digits were dropped by the tokenizer so numeric edits (30→60 days) scored 100 % similar → digits now kept for comparison/search.
4. `SearchHistory.query` column shadowed `Model.query` → every search-history route would crash (caught by the integration test; renamed `query_text`, migration regenerated).
5. PDF line-wrapped role names ("Service\nProvider") broke party detection; heading lines were glued onto summary sentences; noisy spaCy entities filtered.
6. `scripts/init_db.py` (README step 6) crashed with `Config.BASE_DIR` AttributeError. pytest did not cover it; found only when validating a fresh ZIP extraction. Fixed, then re-run on an empty database, re-run for idempotency, and with a wrong password (friendly message).

## 7. Fresh-extraction validation — executed
The final ZIP was extracted into an empty folder; with only a `.env` supplied: `init_db --test` created the DB and applied migrations, `pytest` → 32 passed, `train.py` reproduced identical hold-out metrics, `/api/health` → ok, `npm ci && npm run build` succeeded.

## 8. Full pytest output
```
============================= test session starts ==============================
testpaths: tests
collecting ... collected 32 items

tests/test_auth.py::test_register_success_persists_in_postgres PASSED    [  3%]
tests/test_auth.py::test_duplicate_email_rejected PASSED                 [  6%]
tests/test_auth.py::test_register_validation PASSED                      [  9%]
tests/test_auth.py::test_login_correct_and_incorrect PASSED              [ 12%]
tests/test_auth.py::test_me_requires_token_and_logout_revokes PASSED     [ 15%]
tests/test_auth.py::test_profile_update PASSED                           [ 18%]
tests/test_auth.py::test_profile_email_conflict PASSED                   [ 21%]
tests/test_auth.py::test_all_protected_endpoints_reject_anonymous PASSED [ 25%]
tests/test_documents.py::test_upload_valid_docx_and_pdf PASSED           [ 28%]
tests/test_documents.py::test_text_extraction_returns_real_content PASSED [ 31%]
tests/test_documents.py::test_unsupported_and_mismatched_files_rejected PASSED [ 34%]
tests/test_documents.py::test_path_traversal_filename_is_harmless PASSED [ 37%]
tests/test_documents.py::test_oversize_rejected PASSED                   [ 40%]
tests/test_documents.py::test_problem_files_get_failed_status_with_clear_message PASSED [ 43%]
tests/test_documents.py::test_list_rename_delete PASSED                  [ 46%]
tests/test_documents.py::test_cross_user_access_is_blocked PASSED        [ 50%]
tests/test_documents.py::test_download_original_file PASSED              [ 53%]
tests/test_integration.py::test_full_user_journey_and_restart_persistence PASSED [ 56%]
tests/test_integration.py::test_db_constraints_and_cascade PASSED        [ 59%]
tests/test_integration.py::test_health_and_classify_api PASSED           [ 62%]
tests/test_integration.py::test_legacy_endpoints_still_work_but_need_auth PASSED [ 65%]
tests/test_nlp_ml.py::test_preprocessing_keeps_legal_meaning PASSED      [ 68%]
tests/test_nlp_ml.py::test_segmentation_offsets_trace_back_to_source PASSED [ 71%]
tests/test_nlp_ml.py::test_clause_classification_real_model PASSED       [ 75%]
tests/test_nlp_ml.py::test_reported_metrics_match_recomputation PASSED   [ 78%]
tests/test_nlp_ml.py::test_summarizer_uses_document_content PASSED       [ 81%]
tests/test_nlp_ml.py::test_info_extraction PASSED                        [ 84%]
tests/test_nlp_ml.py::test_comparison_detects_30_to_60_days PASSED       [ 87%]
tests/test_nlp_ml.py::test_identical_and_unrelated_documents PASSED      [ 90%]
tests/test_nlp_ml.py::test_search_returns_grounded_passages PASSED       [ 93%]
tests/test_nlp_ml.py::test_search_no_result_handling PASSED              [ 96%]
tests/test_nlp_ml.py::test_query_processing_expands_synonyms PASSED      [100%]

============================= 32 passed in 10.89s ==============================
```
