import { Link, useParams } from 'react-router-dom'
import { DocsAPI } from '../services/api'
import useAsync from '../hooks/useAsync'
import { ClauseBadge, DocTabs, Empty, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { CLAUSE_ORDER, pct } from '../utils/format'

export default function ExtractedClauses() {
  const { id } = useParams()
  const { data, loading, error, reload } = useAsync(() => DocsAPI.clauses(id), [id])
  if (loading) return <Spinner />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  const d = data.document
  return (
    <>
      <PageHeader title={`Clauses: ${d.title}`} />
      <DocTabs id={id} active="clauses" />
      {data.clauses.length === 0 ? <Empty title={data.analysed ? 'No clauses detected' : 'Not analysed yet'}>{data.analysed ? 'The classifier found no passages above its confidence threshold.' : <>Run the analysis from the <Link to={`/documents/${id}/analysis`}>Analysis tab</Link>.</>}</Empty> : (
        <>
          <div className="chips mb">{CLAUSE_ORDER.map((t) => <a key={t} href={`#c-${t.replace(/\W+/g, '')}`} className="chip"><ClauseBadge type={t} /> {data.counts[t] || 0}</a>)}</div>
          {CLAUSE_ORDER.filter((t) => data.grouped[t]).map((t) => (
            <section key={t} className="card" id={`c-${t.replace(/\W+/g, '')}`}>
              <h2><ClauseBadge type={t} /> <span className="muted">({data.grouped[t].length})</span></h2>
              {data.grouped[t].map((c) => (
                <article key={c.clause_id} className="clause">
                  <p>{c.content}</p>
                  <div className="row between small muted"><span>📍 {c.location} · confidence {pct(c.confidence_score)}</span>
                    <Link to={`/documents/${id}?start=${c.start_char}&end=${c.end_char}`}>View in source text →</Link></div>
                </article>))}
            </section>))}
          <p className="muted small">Clauses are classified per passage by a local scikit-learn model and may be wrong. Always verify against the source text.</p>
        </>)}
    </>
  )
}
