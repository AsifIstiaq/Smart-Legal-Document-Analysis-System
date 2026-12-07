import { useEffect } from 'react'
import { NavLink } from 'react-router-dom'
import { AlertCircle, AlertTriangle, CheckCircle2, FileText, Info, Scale, X } from 'lucide-react'
import { CLAUSE_COLOR, DISCLAIMER, LEGACY_LABELS, escapeRegex } from '../utils/format'

export const Spinner = ({ label = 'Loading…' }) => (
  <div className="spinner-wrap"><span className="spinner" aria-hidden /> <span>{label}</span></div>
)

const ALERT_ICON = { error: AlertCircle, warn: AlertTriangle, info: Info, success: CheckCircle2 }

/** Presentational alert: icon + message (+ optional trailing action). kind: error | warn | info | success */
export function Alert({ kind = 'info', children, action, role }) {
  const Ico = ALERT_ICON[kind] || Info
  return (
    <div className={`alert alert-${kind}`} role={role || (kind === 'error' ? 'alert' : undefined)}>
      <Ico size={16} aria-hidden />
      <div className="alert-body">{children}</div>
      {action}
    </div>
  )
}

export const ErrorBox = ({ message, onRetry }) => (
  <Alert kind="error" role="alert" action={onRetry && <button className="btn btn-sm" onClick={onRetry}>Retry</button>}>{message}</Alert>
)

export const Empty = ({ title, children, action, icon: Ico = FileText, flat }) => (
  <div className={`empty ${flat ? 'flat' : ''}`}>
    <div className="empty-ico"><Ico size={20} aria-hidden /></div>
    <h3>{title}</h3>
    {children && <div className="muted">{children}</div>}
    {action}
  </div>
)

export const Disclaimer = () => (
  <div className="disclaimer" role="note"><Scale size={14} aria-hidden /><div><strong>Disclaimer.</strong> {DISCLAIMER}</div></div>
)

const STATUS = {
  uploaded: ['Uploaded', 'b-gray'], processing: ['Extracting text…', 'b-blue'], processed: ['Text extracted', 'b-blue'],
  analyzing: ['Analysing…', 'b-amber'], analyzed: ['Analysed', 'b-green'], failed: ['Failed', 'b-red'],
}
export const StatusBadge = ({ status }) => {
  const [t, c] = STATUS[status] || [status, 'b-gray']
  return <span className={`badge ${c}`}>{t}</span>
}
/** Clause label badge. `legacy` marks rows classified by the earlier 5-class contract model (kept, not relabelled). */
export const ClauseBadge = ({ type, legacy }) => {
  if (!type) return <span className="badge b-gray" title="Below the confidence threshold: not assigned to any of the nine categories">Unclassified</span>
  const old = legacy || (LEGACY_LABELS.includes(type) && !CLAUSE_COLOR[type])
  return <span className={`badge ${old ? 'b-legacy' : CLAUSE_COLOR[type] || 'b-gray'}`} title={old ? 'Label from the earlier contract model; re-analyse to use the nine employment categories' : undefined}>{type}{old ? ' (legacy)' : ''}</span>
}

export function Modal({ title, children, onClose, actions }) {
  useEffect(() => {
    const h = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', h); return () => window.removeEventListener('keydown', h)
  }, [onClose])
  return (
    <div className="modal-back" onMouseDown={onClose}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head"><h3>{title}</h3><button type="button" className="icon-btn" onClick={onClose} aria-label="Close"><X size={16} /></button></div>
        <div className="modal-body">{children}</div>
        <div className="modal-actions">{actions}</div>
      </div>
    </div>
  )
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="page-head">
      <div><h1>{title}</h1>{subtitle && <p className="page-sub">{subtitle}</p>}</div>
      {actions && <div className="page-actions">{actions}</div>}
    </div>
  )
}

/** Heading + optional actions at the top of a workspace panel (presentation only). */
export function PanelHead({ title, description, actions }) {
  return (
    <div className="panel-head">
      <div><h2>{title}</h2>{description && <p>{description}</p>}</div>
      {actions && <div className="page-actions">{actions}</div>}
    </div>
  )
}

export function DocTabs({ id }) {
  const tabs = [['', 'Overview'], ['clauses', 'Clauses'], ['legal', 'Labour law'], ['summary', 'Summary'], ['analysis', 'Analysis details']]
  return (
    <nav className="tabs" aria-label="Document sections">
      {tabs.map(([p, l]) => <NavLink key={p} end to={`/documents/${id}${p ? '/' + p : ''}`} className={({ isActive }) => `tab ${isActive ? 'active' : ''}`}>{l}</NavLink>)}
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
