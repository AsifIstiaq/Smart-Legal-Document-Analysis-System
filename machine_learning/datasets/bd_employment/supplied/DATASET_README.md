# Bangladesh Employment Dataset - provenance scaffold (v0.1, 2026-12-04)

**Read this first.** This package is NOT a populated real-world dataset. Authentic employment documents could not be
captured verbatim in this session, so `processed/` is empty by design and nothing real was fabricated to fill it.

## What is actually inside
| Path | Content | Status |
|---|---|---|
| `metadata/source_registry.csv` | 16 sources with provenance, licence notes, access status (12 candidates, 3 explicitly excluded, 1 commentary) | real, verified URLs |
| `legal_corpus/legal_references.jsonl` | 16 Labour Act section records (number + Bengali heading from bdlaws + link), 4 with short attributed excerpts, plus 3 instrument-level records | partial; verification required |
| `synthetic/` | 8 FICTIONAL documents, 46 clauses, all 9 labels, document-level split | synthetic only |
| `processed/` | header-only CSV, empty JSONL, zero-count distribution | empty - awaiting real data |
| `raw/`, `legal_corpus/<subfolders>` | empty (README stubs) | no redistributable originals |
| `tools/dataset_tools.py` | `fetch` and `build` (segment, weak pre-label, exact/near-dup, document-level split, distribution) | tested on synthetic |
| `metadata/annotation_guidelines.md`, `data_quality_report.md`, `dataset_manifest.json` | guidelines, 12-point report, manifest | - |

## Why no real documents
The research tool only returned summaries, not verbatim text; the shell could not reach bdlaws, TI Bangladesh or FAOLEX (egress policy), and the only real appointment letters that surfaced were individual Scribd uploads containing personal data under "All Rights Reserved". Those were excluded, not scraped.

## Next steps to populate it (on your own network)
1. Open `source_registry.csv`, check each source's licence/terms yourself, set `auto_download=yes` only where permitted.
2. `python tools/dataset_tools.py fetch --registry metadata/source_registry.csv --raw raw`
3. Convert to text, redact personal data, write a `documents_meta.csv`, then
   `python tools/dataset_tools.py build --input <texts> --meta documents_meta.csv --out processed`
4. Human-review every weak pre-label (they are keyword guesses). Copy statutory wording only from bdlaws and fill `provision_text`.

## Cautions
- Not legal advice; nothing here guarantees compliance. The Labour Act applies to "workers" in covered establishments; whether a given white-collar employee is covered must be checked against the Act's definitions (not captured here).
- Synthetic data must never be mixed into real-world evaluation or cited as legal reference.
- Synthetic label counts: 

| label | clauses |
|---|---|
| Employment Terms | 6 |
| Salary & Compensation | 7 |
| Working Hours | 4 |
| Leave & Holidays | 6 |
| Probation | 4 |
| Termination | 3 |
| Notice Period | 7 |
| Responsibilities | 5 |
| Confidentiality | 4 |
