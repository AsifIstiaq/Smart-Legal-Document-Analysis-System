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
