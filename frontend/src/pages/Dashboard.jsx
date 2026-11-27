import { Link } from 'react-router-dom'
import { CircleCheck, ClipboardList, FileText, Files, GitCompare, Plus, Quote, ScanText, Search, Upload, FolderOpen } from 'lucide-react'
import { MiscAPI } from '../services/api'
import useAsync from '../hooks/useAsync'
import { Alert, Empty, ErrorBox, PageHeader, Spinner, StatusBadge } from '../components/ui'
import { fmtDate } from '../utils/format'

const ICON = { upload: Upload, analysis: ScanText, summary: FileText, comparison: GitCompare, search: Search }

export default function Dashboard() {
  const { data, loading, error, reload } = useAsync(MiscAPI.dashboard)
  if (loading) return <Spinner />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  const s = data.stats
  const cards = [['Documents', s.documents, '/documents', Files], ['Analysed', s.analysed_documents, '/documents?status=analyzed', CircleCheck], ['Clauses extracted', s.clauses, '/documents', Quote],
    ['Analyses & summaries', s.analyses, '/history', ClipboardList], ['Comparisons', s.comparisons, '/compare', GitCompare], ['Searches', s.searches, '/search', Search]]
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

      <div className="section-head"><h2>Recent documents</h2>{data.recent_documents.length > 0 && <Link to="/documents">View all</Link>}</div>
      {data.recent_documents.length === 0 ? (
        <Empty title="Your workspace is empty." action={<Link className="btn btn-primary" to="/documents/upload"><Plus size={16} aria-hidden />Upload Document</Link>}>Upload a PDF or DOCX contract to begin. Everything stays on this machine.</Empty>
      ) : (
        <div className="table-wrap"><table>
          <thead><tr><th>Document name</th><th>Type</th><th>Uploaded</th><th>Status</th><th></th></tr></thead>
          <tbody>{data.recent_documents.map((d) => (
            <tr key={d.document_id}>
              <td><div className="doc-cell"><span className="doc-ico"><FileText size={16} aria-hidden /></span><Link to={`/documents/${d.document_id}`}>{d.title}</Link></div></td>
              <td>{d.file_type.toUpperCase()}</td><td className="nowrap muted">{fmtDate(d.upload_date)}</td><td><StatusBadge status={d.processing_status} /></td>
              <td><div className="row-actions"><Link className="btn btn-sm btn-ghost" to={`/documents/${d.document_id}`}>Open</Link></div></td>
            </tr>))}</tbody></table></div>)}

      <div className="section-head"><h2>Recent activity</h2></div>
      {data.recent_activity.length === 0 ? <Empty title="Nothing yet">Your uploads, analyses, comparisons and searches appear here.</Empty> : (
        <ul className="list boxed activity">{data.recent_activity.map((a, i) => { const Ico = ICON[a.type] || FileText; return (
          <li key={i}><span className="act-ico"><Ico size={14} aria-hidden /></span><span className="act-text">{a.text}</span><span className="act-when">{fmtDate(a.at)}</span></li>) })}</ul>)}
    </>
  )
}
