export const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : '—')
export const fmtSize = (b) => (b == null ? '—' : b < 1024 ? `${b} B` : b < 1048576 ? `${(b / 1024).toFixed(1)} KB` : `${(b / 1048576).toFixed(2)} MB`)
export const pct = (x) => `${(x * 100).toFixed(0)}%`
export const DISCLAIMER =
  'This system provides AI-assisted legal document analysis for informational purposes only. It does not provide professional legal advice and should not replace consultation with a qualified legal professional.'

// Mirrors backend/app/domain.py (CLAUSE_LABELS, DOCUMENT_CATEGORIES). A backend test fails if these drift apart.
export const CLAUSE_ORDER = [
  "Employment Terms",
  "Salary & Compensation",
  "Working Hours",
  "Leave & Holidays",
  "Probation",
  "Termination",
  "Notice Period",
  "Responsibilities",
  "Confidentiality",
]
export const CLAUSE_COLOR = {
  'Employment Terms': 'c-emp', 'Salary & Compensation': 'c-pay', 'Working Hours': 'c-hours', 'Leave & Holidays': 'c-leave',
  Probation: 'c-prob', Termination: 'c-term', 'Notice Period': 'c-notice', Responsibilities: 'c-resp', Confidentiality: 'c-conf',
}
// Labels of the earlier 5-class contract model; rows analysed before the upgrade keep them and are shown as "legacy".
export const LEGACY_LABELS = ['Payment', 'Termination', 'Confidentiality', 'Responsibility / Obligation']

export const DOCUMENT_CATEGORIES = {
  appointment_letter: 'Appointment letter',
  employment_agreement: 'Employment agreement',
  probation_agreement: 'Probation agreement',
  termination_letter: 'Termination letter',
  resignation_letter: 'Resignation letter',
  salary_compensation_policy: 'Salary & compensation policy',
  leave_working_hour_policy: 'Leave & working-hour policy',
  other: 'Other / not an employment document',
}
export const CATEGORY_METHOD = { user: 'set by you', rule: 'detected from the document title / wording', none: 'could not be detected' }

export const FINDING_TYPES = {
  potential_inconsistency: { label: 'Potential inconsistency', kind: 'warn', help: 'A stated value differs from a captured excerpt of the law in a way that may matter. Needs human review.' },
  differs_from_reference: { label: 'Differs from reference', kind: 'info', help: 'A stated value differs from a captured excerpt, but not necessarily to the employee’s detriment.' },
  conflicting_sources: { label: 'Conflicting sources', kind: 'warn', help: 'The supplied sources disagree; the current rule could not be determined.' },
  could_not_verify: { label: 'Could not verify', kind: 'info', help: 'The relevant provision text is not in the supplied corpus, so no check was possible.' },
  missing_information: { label: 'Missing information', kind: 'info', help: 'A topic this kind of document normally covers was not detected. This is not a legal violation.' },
}
export const TEXT_STATUS = {
  short_attributed_excerpt: 'Short excerpt captured (unofficial translation)',
  not_captured: 'Provision text not captured in the corpus',
}
export const escapeRegex = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
