export const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : '—')
export const fmtSize = (b) => (b == null ? '—' : b < 1024 ? `${b} B` : b < 1048576 ? `${(b / 1024).toFixed(1)} KB` : `${(b / 1048576).toFixed(2)} MB`)
export const pct = (x) => `${(x * 100).toFixed(0)}%`
export const DISCLAIMER =
  'This system provides AI-assisted legal document analysis for informational purposes only. It does not provide professional legal advice and should not replace consultation with a qualified legal professional.'
export const CLAUSE_ORDER = ['Payment', 'Termination', 'Confidentiality', 'Responsibility / Obligation']
export const CLAUSE_COLOR = { Payment: 'c-pay', Termination: 'c-term', Confidentiality: 'c-conf', 'Responsibility / Obligation': 'c-resp' }
export const escapeRegex = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
