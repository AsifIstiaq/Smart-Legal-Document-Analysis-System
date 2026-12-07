# Annotation guidelines (v0.1)

One primary label per clause. Segment into individual clauses/paragraphs; never label a whole document. Keep original wording; log OCR fixes in `annotation_notes`. Use `annotation_notes` for every hard call.

| Label | Use when the clause mainly... | Examples of content |
|---|---|---|
| Employment Terms | creates or describes the employment: designation, type (permanent/fixed-term), start date, workplace, general conditions, confirmation outcome | "You are appointed as...", fixed term of two years |
| Salary & Compensation | states money paid or deducted: salary, allowances, bonus, gratuity, provident fund, overtime *rate*, final settlement, leave encashment | gross salary, festival bonus |
| Working Hours | fixes when/how long to work: daily/weekly hours, shifts, breaks, attendance, approval of overtime | 9-6, Sunday-Thursday |
| Leave & Holidays | grants or regulates leave or holidays: casual, sick, annual, maternity, festival, public holidays | 14 days sick leave |
| Probation | sets or governs the probation/trial period: length, review, extension, confirmation condition | 3-month trial |
| Termination | gives grounds, procedure or effect of ending employment by the employer (misconduct, dismissal, retrenchment, ending letter) | terminated for misconduct |
| Notice Period | states the duration or substitute (pay in lieu) of notice, by either party, incl. resignation notice | 30 days' written notice |
| Responsibilities | assigns duties, reporting lines, handover, conduct duties other than secrecy | reports to manager |
| Confidentiality | restricts disclosure/use of information, trade secrets, client data, incl. post-employment | NDA obligations |

## Tie-break rules
1. Label by the clause's **main obligation**, not by words that merely appear in it.
2. Duration/substitute of notice -> Notice Period (even inside probation or resignation text). Grounds/process of ending -> Termination.
3. Money dominates -> Salary & Compensation (overtime pay, leave encashment, final dues); approval or scheduling of overtime -> Working Hours; entitlement days -> Leave & Holidays.
4. Probation length/review -> Probation; confirmation as permanent -> Employment Terms unless the clause is about probation review.
5. Confidentiality surviving termination -> Confidentiality.
6. Clauses mixing several topics: split at sentence boundaries when possible; otherwise pick the first operative obligation and note the alternative in `annotation_notes`. If you want multi-label data, add a separate `secondary_labels` column; never overload `clause_label`.
7. Boilerplate (signatures, addresses, definitions, governing law) is not a clause: omit it or leave `clause_label` empty with a note. Missing labels are reported, not forced.
8. Two annotators on a ≥10% sample; report agreement (e.g. Cohen's kappa) before using the data for evaluation.

## Hygiene
Redact names, addresses, phones, NID, bank details, signatures. Template-generated or boilerplate repeated across documents counts once for evaluation (near-duplicate groups share a split). Keyword pre-labels from `dataset_tools.py` are flagged "WEAK" and must be human-reviewed.
