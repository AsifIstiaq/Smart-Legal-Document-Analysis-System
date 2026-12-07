import { useState } from 'react'
import { Link } from 'react-router-dom'
import { MiscAPI } from '../services/api'
import useAsync from '../hooks/useAsync'
import { Empty, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { fmtDate } from '../utils/format'

const TYPE = { analysis: ['Full analysis', 'b-green'], summary: ['Summary', 'b-blue'], comparison: ['Comparison', 'b-amber'] }

export default function AnalysisHistory() {
  const { data, loading, error, reload } = useAsync(MiscAPI.history)
  const [f, setF] = useState('all')
  if (loading) return <Spinner />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  const rows = data.history.filter((h) => f === 'all' || h.result_type === f)
  return (
    <>
      <PageHeader title="Analysis History" subtitle="Every saved analysis, summary and comparison for your documents." actions={<select value={f} onChange={(e) => setF(e.target.value)} aria-label="Filter by type"><option value="all">All types</option><option value="analysis">Full analysis</option><option value="summary">Summaries</option><option value="comparison">Comparisons</option></select>} />
      {rows.length === 0 ? <Empty title="No saved results">Analyse or compare a document to see results here.</Empty> : (
        <div className="table-wrap"><table><thead><tr><th>When</th><th>Document</th><th>Type</th><th>Result</th><th>Similarity</th><th></th></tr></thead>
          <tbody>{rows.map((h) => { const [l, c] = TYPE[h.result_type] || [h.result_type, 'b-gray']; return (
            <tr key={h.result_id}><td className="nowrap muted">{fmtDate(h.generated_date)}</td><td><Link to={`/documents/${h.document_id}`}>{h.document_title}</Link></td><td><span className={`badge ${c}`}>{l}</span></td>
              <td className="clip">{(h.summary || '').slice(0, 200)}{(h.summary || '').length > 200 && '…'}</td><td className="num">{h.similarity_score != null ? `${h.similarity_score}%` : '—'}</td>
              <td><div className="row-actions">{h.comparison_id ? <Link className="btn btn-sm" to={`/compare/${h.comparison_id}`}>Open</Link> : <Link className="btn btn-sm" to={`/documents/${h.document_id}/${h.result_type === 'comparison' ? '' : 'summary'}`}>Open</Link>}</div></td></tr>) })}</tbody></table></div>)}
    </>
  )
}
