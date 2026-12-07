# Requirements compliance (FR-01 … FR-07)

> Written for the previous 5-class contract release. The employment release adds nine labels, labour-law retrieval and new tests; see `README.md` ("What changed in the employment release") and `testing-report.md`.


| Req | Status | Where implemented | Evidence |
|---|---|---|---|
| FR-01 Authentication | ✅ Implemented | `routes/auth.py`, `users.py`, `utils/auth.py`, `models/user.py` | 8 tests; `verify_live` registers and logs in against PostgreSQL; password hash verified in DB |
| FR-02 Document upload/management | ✅ | `routes/documents.py`, `services/document_service.py` | 9 tests incl. cross-user, traversal, oversize, delete cascade |
| FR-03 Processing pipeline | ✅ (no OCR) | `document_processing/*`, `nlp/preprocess.py`, `nlp/segmenter.py` | tests on PDF + DOCX + 4 failure modes (encrypted, scanned, corrupt, empty) |
| FR-04 Clause classification | ✅ with caveat | `ml/classifier.py`, `machine_learning/training/train.py` | real model; metrics recomputed in a test. **Accuracy limited** – hold-out 86.7% (75 sentences, own-authored data) |
| FR-05 Summarisation | ✅ | `nlp/summarizer.py` | tests; summary sentences are verbatim from document; short/medium/long saved in DB; disclaimer shown |
| FR-06 Comparison | ✅ | `nlp/comparator.py` | 30→60 days detected as "Payment clause modified: Duration changed from 30 days to 60 days"; added/removed clauses detected |
| FR-07 Intelligent search | ✅ | `nlp/search_engine.py` | 4 spec queries return correct passages; unrelated queries return "no relevant passage" |
| Offline | ✅ | no network calls at runtime | `/api/health` → `offline:true` |
| Disclaimer | ✅ | every page footer + login/register | |
| Out-of-scope (court prediction etc.) | ✅ not implemented | | |

Partially met / limitations: Week-1 mentions "RAG" and question answering: implemented as **local retrieval** (as Weeks 2–3 decide), not generative answers.
