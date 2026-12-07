import { Link } from 'react-router-dom'
import { AlertTriangle, CircleCheck, Landmark, ClipboardList, FileText, Files, GitCompare, Plus, Quote, ScanText, Search, Upload, FolderOpen } from 'lucide-react'
import { MiscAPI } from '../services/api'
import useAsync from '../hooks/useAsync'
import { Alert, Empty, ErrorBox, PageHeader, Spinner, StatusBadge } from '../components/ui'
import { CLAUSE_ORDER, DOCUMENT_CATEGORIES, FINDING_TYPES, fmtDate } from '../utils/format'
import { ClauseBadge } from '../components/ui'

const ICON = { upload: Upload, analysis: ScanText, summary: FileText, comparison: GitCompare, search: Search }

export default function Dashboard() {
  const { data, loading, error, reload } = useAsync(MiscAPI.dashboard)
  if (loading) return <Spinner />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  const s = data.stats
  const cards = [['Documents', s.documents, '/documents', Files], ['Analysed', s.analysed_documents, '/documents?status=analyzed', CircleCheck], ['Clauses extracted', s.clauses, '/documents', Quote],
    ['Analyses & summaries', s.analyses, '/history', ClipboardList], ['Comparisons', s.comparisons, '/compare', GitCompare], ['Searches', s.searches, '/search', Search],
    ['Clauses needing review', s.clauses_needing_review, '/documents?status=analyzed', AlertTriangle], ['Labour-law references', s.legal_references, '/legal', Landmark],
    ['Potential inconsistencies', s.review_items, '/documents?status=analyzed', AlertTriangle]]
  const labels = data.clause_label_counts || {}, cats = data.category_breakdown || {}, finds = data.finding_counts || {}
  return (
    <>
      <PageHeader title="Your Legal Workspace" subtitle="Manage, analyze, and explore your legal documents in one place." />
      <div className="quick">
        <Link className="btn btn-primary" to="/documents/upload"><Upload size={16} aria-hidden />Upload Document</Link>
        <Link className="btn" to="/documents"><FolderOpen size={16} aria-hidden />View Documents</Link>
        <Link className="btn" to="/compare"><GitCompare size={16} aria-hidden />Compare Documents</Link>
        <Link className="btn" to="/search"><Search size={16} aria-hidden />Intelligent Search</Link>
      </div>
      <div className="stats">
        {cards.map(([l, v, to, Ico]) => <Link key={l} to={to} className="stat"><div className="stat-label"><Ico size={16} aria-hidden />{l}</div><div className="stat-v">{v}</div></Link>)}
      </div>
      {s.failed_documents > 0 && <Alert kind="warn">{s.failed_documents} document(s) could not be processed. Open My Documents to see why.</Alert>}

      {s.clauses > 0 && (
        <div className="grid-2">
          <section><div className="section-head"><h2>Clauses by category</h2></div>
            <ul className="list boxed">{CLAUSE_ORDER.map((t) => <li key={t}><ClauseBadge type={t} /><strong className="num">{labels[t] || 0}</strong></li>)}</ul></section>
          <section><div className="section-head"><h2>Documents by type</h2></div>
            <ul className="list boxed">{Object.entries(cats).map(([k, v]) => <li key={k}><span>{DOCUMENT_CATEGORIES[k] || 'Not determined'}</span><strong className="num">{v}</strong></li>)}</ul>
            {Object.keys(finds).length > 0 && <><div className="section-head"><h2>Review items (latest analyses)</h2></div>
              <ul className="list boxed">{Object.entries(finds).map(([k, v]) => <li key={k}><span>{FINDING_TYPES[k]?.label || k}</span><strong className="num">{v}</strong></li>)}</ul></>}</section>
        </div>)}

      <div className="section-head"><h2>Recent documents</h2>{data.recent_documents.length > 0 && <Link to="/documents">View all</Link>}</div>
      {data.recent_documents.length === 0 ? (
        <Empty title="Your workspace is empty." action={<Link className="btn btn-primary" to="/documents/upload"><Plus size={16} aria-hidden />Upload Document</Link>}>Upload a PDF or DOCX employment document or contract to begin. Everything stays on this machine.</Empty>
      ) : (
        <div className="table-wrap"><table>
          <thead><tr><th>Document name</th><th>Type</th><th>Category</th><th>Uploaded</th><th>Status</th><th></th></tr></thead>
          <tbody>{data.recent_documents.map((d) => (
            <tr key={d.document_id}>
              <td><div className="doc-cell"><span className="doc-ico"><FileText size={16} aria-hidden /></span><Link to={`/documents/${d.document_id}`}>{d.title}</Link></div></td>
              <td>{d.file_type.toUpperCase()}</td><td className="muted small">{DOCUMENT_CATEGORIES[d.document_category] || '—'}</td><td className="nowrap muted">{fmtDate(d.upload_date)}</td><td><StatusBadge status={d.processing_status} /></td>
              <td><div className="row-actions"><Link className="btn btn-sm btn-ghost" to={`/documents/${d.document_id}`}>Open</Link></div></td>
            </tr>))}</tbody></table></div>)}

      <div className="section-head"><h2>Recent activity</h2></div>
      {data.recent_activity.length === 0 ? <Empty title="Nothing yet">Your uploads, analyses, comparisons and searches appear here.</Empty> : (
        <ul className="list boxed activity">{data.recent_activity.map((a, i) => { const Ico = ICON[a.type] || FileText; return (
          <li key={i}><span className="act-ico"><Ico size={14} aria-hidden /></span><span className="act-text">{a.text}</span><span className="act-when">{fmtDate(a.at)}</span></li>) })}</ul>)}
    </>
  )
}
