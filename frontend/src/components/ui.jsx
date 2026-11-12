import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { CLAUSE_COLOR, DISCLAIMER, escapeRegex } from '../utils/format'

export const Spinner = ({ label = 'Loading…' }) => (
  <div className="spinner-wrap"><span className="spinner" aria-hidden /> <span>{label}</span></div>
)

export const ErrorBox = ({ message, onRetry }) => (
  <div className="alert alert-error" role="alert">{message}{onRetry && <button className="btn btn-sm" onClick={onRetry}>Retry</button>}</div>
)

export const Empty = ({ title, children }) => (
  <div className="empty"><div className="empty-ico">📄</div><h3>{title}</h3><div className="muted">{children}</div></div>
)

export const Disclaimer = () => <div className="disclaimer" role="note"><strong>⚖️ Disclaimer.</strong> {DISCLAIMER}</div>

const STATUS = {
  uploaded: ['Uploaded', 'b-gray'], processing: ['Extracting text…', 'b-blue'], processed: ['Text extracted', 'b-blue'],
  analyzing: ['Analysing…', 'b-amber'], analyzed: ['Analysed', 'b-green'], failed: ['Failed', 'b-red'],
}
export const StatusBadge = ({ status }) => {
  const [t, c] = STATUS[status] || [status, 'b-gray']
  return <span className={`badge ${c}`}>{t}</span>
}
export const ClauseBadge = ({ type }) => <span className={`badge ${CLAUSE_COLOR[type] || 'b-gray'}`}>{type}</span>

export function Modal({ title, children, onClose, actions }) {
  useEffect(() => {
    const h = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', h); return () => window.removeEventListener('keydown', h)
  }, [onClose])
  return (
    <div className="modal-back" onMouseDown={onClose}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} onMouseDown={(e) => e.stopPropagation()}>
        <h3>{title}</h3><div>{children}</div><div className="modal-actions">{actions}</div>
      </div>
    </div>
  )
}

export function PageHeader({ title, subtitle, actions }) {
  return <div className="page-head"><div><h1>{title}</h1>{subtitle && <p className="muted">{subtitle}</p>}</div><div className="row gap">{actions}</div></div>
}

export function DocTabs({ id, active }) {
  const tabs = [['', 'Details & Text'], ['analysis', 'Analysis'], ['clauses', 'Clauses'], ['summary', 'Summary']]
  return (
    <nav className="tabs" aria-label="Document sections">
      {tabs.map(([p, l]) => <Link key={p} to={`/documents/${id}${p ? '/' + p : ''}`} className={`tab ${active === p ? 'active' : ''}`}>{l}</Link>)}
    </nav>
  )
}

/** Highlights search terms inside text (safe: builds React nodes, never uses innerHTML). */
export function Highlight({ text, terms }) {
  const ts = (terms || []).filter(Boolean)
  if (!ts.length) return <>{text}</>
  const re = new RegExp(`(${ts.map((t) => escapeRegex(t) + '\\w*').join('|')})`, 'gi')
  return <>{text.split(re).map((p, i) => (i % 2 ? <mark key={i}>{p}</mark> : <span key={i}>{p}</span>))}</>
}
