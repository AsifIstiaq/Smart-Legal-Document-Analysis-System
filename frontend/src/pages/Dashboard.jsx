import { Link } from 'react-router-dom'
import { MiscAPI } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useAuth } from '../context/AuthContext'
import { Empty, ErrorBox, PageHeader, Spinner, StatusBadge } from '../components/ui'
import { fmtDate } from '../utils/format'

const ICON = { upload: '⬆️', analysis: '🧠', summary: '📝', comparison: '🔀', search: '🔍' }

export default function Dashboard() {
  const { user } = useAuth()
  const { data, loading, error, reload } = useAsync(MiscAPI.dashboard)
  if (loading) return <Spinner />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  const s = data.stats
  const cards = [['Documents', s.documents, '/documents'], ['Analysed', s.analysed_documents, '/documents?status=analyzed'], ['Clauses extracted', s.clauses, '/documents'],
    ['Analyses & summaries', s.analyses, '/history'], ['Comparisons', s.comparisons, '/compare'], ['Searches', s.searches, '/search']]
  return (
    <>
      <PageHeader title={`Hello, ${user.name.split(' ')[0]}`} subtitle="Live figures from your PostgreSQL database." actions={<Link className="btn btn-primary" to="/documents/upload">Upload document</Link>} />
      <div className="stat-grid">
        {cards.map(([l, v, to]) => <Link key={l} to={to} className="stat"><div className="stat-v">{v}</div><div className="muted">{l}</div></Link>)}
      </div>
      {s.failed_documents > 0 && <div className="alert alert-warn">{s.failed_documents} document(s) could not be processed. Open My Documents to see why.</div>}
      <div className="grid-2">
        <section className="card"><h2>Recent uploads</h2>
          {data.recent_documents.length === 0 ? <Empty title="No documents yet">Upload a PDF or DOCX contract to begin.</Empty> : (
            <ul className="list">{data.recent_documents.map((d) => (
              <li key={d.document_id}><Link to={`/documents/${d.document_id}`}><strong>{d.title}</strong></Link><span className="muted small">{fmtDate(d.upload_date)}</span><StatusBadge status={d.processing_status} /></li>))}</ul>)}
        </section>
        <section className="card"><h2>Recent activity</h2>
          {data.recent_activity.length === 0 ? <Empty title="Nothing yet">Your uploads, analyses, comparisons and searches appear here.</Empty> : (
            <ul className="list">{data.recent_activity.map((a, i) => <li key={i}><span>{ICON[a.type]} {a.text}</span><span className="muted small">{fmtDate(a.at)}</span></li>)}</ul>)}
        </section>
      </div>
    </>
  )
}
