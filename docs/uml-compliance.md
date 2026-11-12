# UML compliance and requirements traceability

## Use-case diagram (Week 2, Fig 1.1)
| Use case | Implementation |
|---|---|
| Register / Login | `POST /api/auth/register|login`, pages `Register`, `Login` (+ logout, profile — additions) |
| Upload Document «include» Extract Text | `POST /api/documents` → `document_service.store_and_process` → `extractor.extract_text`; page `UploadDocument` |
| Analyze Document «include» Extract Legal Clauses «include» Generate Summary | `POST /api/documents/:id/analyze` → `analysis_service.analyze_document` (clauses then summary in one transaction); page `DocumentAnalysis` |
| Search Information | `POST /api/search`; page `IntelligentSearch` |
| Compare Documents | `POST /api/comparisons`; page `CompareDocuments` |
| View Analysis Result | `GET …/analysis|clauses|summary`, `/api/analysis/history`; pages `DocumentAnalysis`, `ExtractedClauses`, `DocumentSummary`, `AnalysisHistory` |

## Class diagram (Fig 1.2)
| Class (attributes) | Implementation | Methods |
|---|---|---|
| User | `models/user.py::User` (`password` → `password_hash`) | register() → `auth.register`; login() → `auth.login`; updateProfile() → `users.update_profile` |
| Document | `models/document.py::Document` (`type` → `file_type`) | extractText() → `extractor.extract_text`; getContent() → `GET /documents/:id/text` |
| Clause | `models/document.py::Clause` | classify() → `ml/classifier.py::predict`; getDetails() → `Clause.to_dict`, `GET …/clauses` |
| AnalysisResult | `models/analysis.py::AnalysisResult` (`generated_on` → `generated_date`) | generateSummary() → `nlp/summarizer.summarize`; compareDocuments() → `nlp/comparator.compare_texts` |
| User 1—0..* Document (uploads) | FK `documents.user_id` | |
| Document 1—0..* Clause (contains) | FK `clauses.document_id` | |
| User 1—0..* AnalysisResult (has) | **derived** via `analysis_results → documents.user_id` (no direct FK, as in the ER diagram) | |
| AnalysisResult 0..*—0..* Clause (refers to, dashed) | **Not a table** (the Week-3 ER has none). `analysis_results.stats.clause_counts` records counts and both rows hang off the same document | *deviation* |

## Sequence diagram (Fig 1.3)
1 Upload (`POST /api/documents`) → 2 extract text → 3 processed text → 4 analyse (`analysis_service`) → 5 analysis results → 6 store (`db.session.commit()`) → 7 confirmation → 8 frontend navigates to the saved result and loads it from the DB (`/documents/:id/analysis`).
*Deviation:* the diagram sends "Extract Text" to the NLP Engine; Week-3's architecture (and this implementation) put extraction in the **Document Processor** layer, which then feeds the NLP engine.

## ER diagram / schema (Figs 2–3)
Implemented as specified, with documented additions and type changes — see `database-design.md`.

## DFD
| DFD element | Implementation |
|---|---|
| 1.0 Upload Document → D1 Documents | `document_service.store_and_process` → `documents` table + file system |
| 2.0 Document Processing | `cleaner.clean_text` |
| 3.0 Text Extraction → D2 Extracted Text | `extractor.extract_text` → `document_texts` |
| 4.0 NLP Engine → D3 Clauses | `segmenter` + `classifier` → `clauses` |
| 5.0 Analysis Module → D4 Analysis Results | summariser, info extraction, comparator → `analysis_results`, `comparisons` |
| 6.0 Result Display (fetch D4) | `GET` endpoints + React result pages |
*Order note:* the DFD shows Processing before Extraction; in code, extraction necessarily precedes cleaning.

## Requirements traceability matrix
| Req | Description | UML / DFD | Tables | Backend API | Frontend page | Tests |
|---|---|---|---|---|---|---|
| FR-01 | Accounts, login/logout, profile, hashing, access control | Use case Register/Login; class User | users, revoked_tokens | `/api/auth/*`, `/api/users/profile` | Login, Register, Profile | test_auth.py (8) |
| FR-02 | Upload/view/delete/manage PDF & DOCX | Upload Document; class Document; DFD 1.0/D1 | documents | `/api/documents*` | UploadDocument, MyDocuments, DocumentDetails | test_documents.py (9) |
| FR-03 | Extract & preprocess text | Extract Text; DFD 2.0/3.0/D2 | document_texts | `/api/documents/:id/text` | DocumentDetails | test_documents (text, edge files), test_nlp_ml (preprocess, segmentation) |
| FR-04 | Clause classification (ML) + parties | Extract Legal Clauses; class Clause; DFD 4.0/D3 | clauses | `/documents/:id/analyze|clauses`, `/api/ml/classify` | DocumentAnalysis, ExtractedClauses | test_nlp_ml (classification, metrics recompute, info), test_integration |
| FR-05 | Extractive summarisation | Generate Summary; AnalysisResult.generateSummary | analysis_results | `/documents/:id/summary` | DocumentSummary | test_nlp_ml (summariser), test_integration |
| FR-06 | Compare documents | Compare Documents; AnalysisResult.compareDocuments | comparisons, analysis_results | `/api/comparisons*` | CompareDocuments | test_nlp_ml (30→60 days, identical, unrelated), test_integration |
| FR-07 | Intelligent search | Search Information | search_history | `/api/search*` | IntelligentSearch | test_nlp_ml (grounding, no-result, synonyms), test_integration |
| NFR | Offline, security, reliability | architecture §security | – | `/api/health` | footer disclaimer | test_documents (traversal, cross-user, edge files), test_integration (restart, cascade) |
