# Database design

PostgreSQL 16, schema managed by Alembic (`backend/migrations`), mirrored in `database/schema.sql` (a `pg_dump --schema-only` of the migrated DB; loads on an empty database).

## ER relationships (Week-3 preserved)
`users 1──M documents`, `documents 1──M clauses`, `documents 1──M analysis_results`. All foreign keys are `ON DELETE CASCADE` (deleting a document removes its text, clauses, results and comparisons; deleting a user removes everything they own).

## Required tables
| Table | Columns |
|---|---|
| **users** | `user_id` PK, `name`, `email` UNIQUE, `password_hash`, `created_at`, `updated_at` |
| **documents** | `document_id` PK, `user_id` FK, `title`, `file_path`, `file_type` (CHECK pdf/docx), `upload_date`, `processing_status` (CHECK uploaded/processing/processed/analyzing/analyzed/failed), + `original_filename`, `file_size`, `error_message` |
| **clauses** | `clause_id` PK, `document_id` FK, `clause_type`, `content`, `location`, `confidence_score`, + `start_char`, `end_char` (offsets into cleaned text) |
| **analysis_results** | `result_id` PK, `document_id` FK, `summary`, `similarity_score`, `generated_date`, + `result_type`, `summary_length`, JSONB `key_points`, `key_info`, `parties`, `keywords`, `stats`, `comparison_id` |

## Supporting tables (added only where functionality needs them)
| Table | Why |
|---|---|
| `document_texts` | DFD store **D2 Extracted Text** (raw + cleaned text, counts); 1:1 with documents |
| `comparisons` | stores FR-06 results (`result_json` JSONB); CHECK that the two documents differ |
| `search_history` | FR-07 history (`query_text`, result count) |
| `revoked_tokens` | server-side logout (JWT `jti` blacklist) |

## Design decisions / deviations from Week 3
* The table is `users`, not `User`: `user` is a reserved word in PostgreSQL, and the Week-4 `CREATE TABLE User(...)` was invalid. This was the cause of the missing users table.
* `password` → `password_hash` (the spec's required name); `upload_date` / `generated_date` are `timestamptz` instead of `date` (so history can be ordered precisely).
* The column that stores search text is `query_text` (a column called `query` would shadow SQLAlchemy's `Model.query`; found and fixed during testing).
* Files live on disk as `uploads/<user_id>/<uuid>.<ext>`; only the relative path is stored.

See `database-verification-report.md` for real captured evidence from the running database.


## Migration `a7d4e2b91c10`: nine labels + labour-law retrieval (additive)

| Table | Added |
|---|---|
| **documents** | `document_category` (CHECK: one of the 8 category keys or NULL), `category_method` (CHECK user/rule/none or NULL), `source_metadata` JSONB (sha256, channel, extractor, user note, declared category, provenance note) |
| **clauses** | `label_scheme` NOT NULL (existing rows get `contract-5class-v1`; new rows use `bd-employment-9class-v1`), `model_version`, `probabilities` JSONB (top-3 + margin), `needs_review` bool, `extracted` JSONB. CHECK `ck_clauses_nine_labels`: on the new scheme, `clause_type` must be one of the nine labels. Legacy rows keep their old labels. |
| **analysis_results** | `analysis_version`, `model_version`, `employment_terms` JSONB, `legal_summary` JSONB |
| **legal_references** (new) | `reference_id` PK; `result_id` FK → analysis_results CASCADE; `document_id` FK → documents CASCADE; `clause_id` FK → clauses SET NULL; `clause_label`, `clause_start`, `clause_end`; citation snapshot: `provision_key`, `legal_document`, `section`, `heading`, `source_url`, `text_status`, `verification_required`, `corpus_version`; `relevance_score`, `relevance_reason` |
| **compliance_findings** (new) | `finding_id` PK; `result_id`, `document_id` (CASCADE) and `clause_id` (SET NULL) FKs; `finding_type` (CHECK 5 values), `severity` (CHECK review/info), `topic`, `title`, `message`, `evidence` JSONB, `provision_key` (NULL for missing information), `certainty` (CHECK low/medium) |

**How existing data is handled:**
- Nothing is deleted or relabelled. The `label_scheme` server default tags all existing clauses as legacy and is then removed.
- Downgrade drops only the added tables and columns.
- `tests/test_migrations.py` checks upgrade, preservation, the constraint, downgrade and re-upgrade on a separate temporary database.

**Citation snapshots.** The citation is copied into `legal_references` at analysis time, together with `corpus_version` (manifest version + sha256 prefix of the records file). An old analysis therefore still shows what it cited, even if the corpus changes later.
