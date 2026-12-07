# Dataset provenance report: Bangladesh Employment Dataset v0.1

_Inspected 2026-12-04/05 when the dataset was integrated. Every number below was counted from the files, not copied from the dataset's own README. Where the two disagree, that is noted._

## 1. Summary

| Question | Answer |
|---|---|
| Authentic (real-world) documents | **0.** `processed/employment_clauses.csv` has a header only, `processed/employment_documents.jsonl` is empty and every `raw/*` folder holds only a README stub. |
| Synthetic documents | **8 fictional documents** (SYN001-SYN008) with **46 labelled clauses**, covering all 9 labels. |
| Legal corpus | **19 records** in `legal_corpus/legal_references.jsonl`: 16 section-level records of the Bangladesh Labour Act 2006 plus 3 instrument-level records. **5** carry a short attributed excerpt; 14 have `provision_text_status = not_captured`. Every record has `verification_required = true` and `currency_status = uncertain`. |
| Source registry | 16 entries: 12 candidate sources, 3 explicitly excluded, 1 commentary site. **None** is cleared for redistribution or ML training (`redistribution_ml_ok` is `unknown`, `not established` or `NO`). |
| Licence of the supplied files | No licence statement covers the synthetic documents or the corpus records. The corpus records quote short excerpts from an **unofficial** English consolidation (OGR Legal, source SRC003). |

**Consequences for this project**

- No real-world accuracy can be reported. The model report says "NOT EVALUATED" for the authentic test set instead of a number.
- The training data is synthetic: the 46 supplied clauses plus a clearly labelled project-authored template corpus (section 4). Synthetic rows are never counted or reported as real.
- The legal component only cites what the 19 records contain. It compares numbers only against the 5 captured excerpts. For everything else it reports "could not verify".

## 2. Supplied synthetic data

| Document | Type | Supplied split | Clauses |
|---|---|---|---:|
| SYN001 | appointment_letter | train | 9 |
| SYN002 | appointment_letter | **test** | 6 |
| SYN003 | employment_agreement | train | 8 |
| SYN004 | probation_agreement | train | 5 |
| SYN005 | termination_letter | train | 5 |
| SYN006 | resignation_letter | **validation** | 4 |
| SYN007 | resignation_letter | train | 3 |
| SYN008 | leave_working_hour_policy | train | 6 |

- Split counts in `synthetic/clauses.csv`: train 36, validation 4, test 6. The split is at **document level**, and this project keeps it unchanged.
- Label counts (all splits): Employment Terms 6, Salary & Compensation 7, Working Hours 4, Leave & Holidays 6, Probation 4, Termination 3, Notice Period 7, Responsibilities 5, Confidentiality 4. That is small, but not badly imbalanced.
- The test document SYN002 contains only 6 of the 9 labels, so its macro scores are anecdotal.
- `source_type` is `synthetic` for all 46 rows. The project keeps that marking: these rows are loaded as source `synthetic_supplied` and are never mixed into an "authentic" figure.
- Duplicates: there are no exact duplicates between splits. Near-duplicate checking (Jaccard ≥ 0.8 on word 3-shingles) runs at training time across all sources; it found nothing to remove (`near_duplicates_removed_from_evaluation: {}` in `metrics.json`).
- Missing values: no empty `clause_text` or `clause_label`. The `split` column is filled for every clause row. `documents_meta.csv` has no `split` column, so the split is read from `clauses.csv`.

## 3. Legal corpus

| Field | Finding |
|---|---|
| Records | 19 (16 sections of the Labour Act 2006: s.4, s.4(8), 5, 6, 26, 27, 100, 102, 103, 108, 115, 116, 117, 118, 120, 123; plus Labour (Amendment) Act 2013, Labour Rules 2015, and a "reported 2023 amendment" record with conflicting sources) |
| Records with an excerpt | 5: s.4 (classification), s.4(8) (probation for clerical work: 6 months), s.5 (appointment letter), s.26 (**opening words only**), s.27(1) (resignation: 60 days' notice). _The dataset README says "4 with short attributed excerpts"; the data has 5 records with `provision_text_status = short_attributed_excerpt`, one of which (s.26) holds only the opening words._ |
| Excerpt source | OGR Legal unofficial English consolidation (up to 2018), retrieved via a fetch tool (SRC003). Not the official gazette text. |
| Headings | The Bangla heading is verbatim from bdlaws. The English heading is marked as an assistant gloss where `heading_en_gloss_by_assistant` is present; the UI says "(English gloss of the Bangla heading)". |
| Currency | Every record is `uncertain`. Section-level amendment status was not captured. |
| Integrity | `legal_corpus/legal_references.jsonl` is copied **unchanged** (sha256 `1e7bd8d11d3a8fbde4a5ed049fc18fa71e03f5bea26f4870ca4075a36a12736e`). `legal_corpus/corpus_manifest.json` records the checksum, and `/api/health` and the corpus page report a mismatch if the file is edited. |

`corpus_manifest.json` is written by this project. It adds only:

- a stable key per record (for example `BLA2006-s27`);
- a short citation title;
- the clause topics a record may relate to;
- a few retrieval terms taken from the record's own heading, excerpt and scope notes.

It adds no legal text. The loader fails loudly if a record has no manifest entry or a manifest entry has no record, so a provision that is not in the supplied file can never be cited (tested in `tests/test_legal.py::test_corpus_mismatch_fails_loudly`).

## 4. Project-authored template corpus (synthetic)

There was no real data and only 46 supplied clauses. To train a usable nine-class model, the project wrote its own clearly labelled synthetic corpus, continuing the convention the repository already used for the earlier contract model.

- **Generator:** `machine_learning/datasets/bd_employment/build_template_corpus.py`, which is deterministic and needs no randomness at run time. Its output is `template_clauses.csv` (714 rows) and `abstention_sentences.csv` (28 out-of-scope sentences: governing-law lines, signature requests, greetings and so on).
- **Content:** 181 template families, each instantiated with fictional employers ("… Example Ltd"), roles, amounts and periods. Every row carries:
  - `source_type = synthetic_template`;
  - `source_name = Project-authored template (fictional employers)`;
  - `jurisdiction = Bangladesh (fictional)`;
  - `licence_status = written for this project; free to reuse`.
- **Split:** by **template family**, never by row. A family is assigned by SHA-1 of its id with seed `bdemp-tpl-v1` (train/validation/test ≈ 70/15/15). Families whose texts are near-duplicates (word 3-shingle Jaccard ≥ 0.5) are merged with union-find before assignment, so near-identical wording cannot straddle splits; assignment is stratified per label. Resulting rows: train 483, validation 101, test 130. The tests `test_template_split_is_by_family_and_has_no_leakage` and the leakage assertions in `train.py` check this.
- **Class balance (train):** 35-76 rows per label. In the template **test** split, Salary & Compensation has only 3 rows because the split is by family. That is a known weakness of the test set and is reported with the results.
- **What it is not:** it is not real data. It shares one author's style, so test scores on it are optimistic. The supplied SYN documents act as a second author, and a cross-author diagnostic (train on templates only, test on all 46 SYN clauses) is reported separately.

## 5. Source registry (`metadata/source_registry.csv`)

| ID | Source (abridged) | Type | Redistribution / ML use |
|---|---|---|---|
| SRC001 | Bangladesh Labour Act 2006, bdlaws | official | unknown: confirm with the Legislative Division |
| SRC002 | Labour Act gazette copy (FAOLEX) | official gazette copy | unknown |
| SRC003 | Labour Act English (OGR Legal) | unofficial translation | unknown |
| SRC004 | Labour Rules 2015 (OGR Legal) | unofficial translation | unknown |
| SRC005 | Labour (Amendment) Act 2013 (Refworld) | third-party rendering | unknown |
| SRC006-SRC008 | TI Bangladesh HR Manuals (2025, 2025, 2018) | authentic organisational | not established: assume NO |
| SRC009-SRC012 | Other HR policies and leave rules | various, partly unverified | not established / NO / unknown |
| EXC001 | Individual appointment letters on Scribd | apparently real, personal data | **NO** (excluded: "All Rights Reserved", personal data) |
| EXC002 | BPPA notification | official | excluded (out of scope) |
| EXC003 | Siemens Bangladesh handbook (SlideShare) | unverified upload | **NO** (excluded) |
| SEC001 | BIPO commentary | commentary, not law | not established |

None of these sources was downloaded or included by this project. **One edit:** the EXC001 URL pointed to a named individual's appointment letter, so the name-bearing part of the URL was removed (personal data). Otherwise the registry ships unchanged, for whoever later populates the dataset after checking each licence themselves.

## 6. What ships in the final package

| Path | Included | Reason |
|---|---|---|
| `machine_learning/datasets/bd_employment/supplied/` (synthetic, metadata, tools, empty processed, raw README stubs, DATASET_README.md) | yes | Needed to reproduce training. Contains no third-party text except the source registry's titles and URLs. |
| `legal_corpus/legal_references.jsonl` | yes, unchanged | Needed for the legal component. It contains 5 short attributed excerpts (a sentence or two each) from an unofficial translation, with attribution. If you redistribute the project publicly, re-check whether you may include these excerpts. |
| `machine_learning/datasets/bd_employment/template_clauses.csv`, `abstention_sentences.csv` | yes | Project-authored. |
| Any real employment document | **none exist** | n/a |
| User uploads (`backend/uploads/*`) | **no** | Private user data. |

## 7. How to add authentic data later

1. Follow `supplied/DATASET_README.md` ("Next steps"). Check every source's licence, redact personal data, and run `tools/dataset_tools.py build`.
2. Human-review every weak pre-label. `train.py` **excludes** rows whose labels are weak pre-labels unless you pass `--allow-weak-labels` (not recommended).
3. Put the reviewed file at `machine_learning/datasets/bd_employment/supplied/processed/employment_clauses.csv` (with a document-level `split`), or pass `--authentic-csv`.
4. Re-run `python machine_learning/training/train.py`. Authentic rows are reported in their own `authentic_test` block. Only that number says anything about real-world performance.
