import { Link, useParams } from 'react-router-dom'
import { LocateFixed, MapPin } from 'lucide-react'
import { DocsAPI } from '../services/api'
import useAsync from '../hooks/useAsync'
import { ClauseBadge, Empty, ErrorBox, PanelHead, Spinner } from '../components/ui'
import { CLAUSE_ORDER, pct } from '../utils/format'

/** "Clauses" tab: the clause library for this document, grouped by category. */
export default function ExtractedClauses() {
  const { id } = useParams()
  const { data, loading, error, reload } = useAsync(() => DocsAPI.clauses(id), [id])
  if (loading) return <Spinner />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  return (
    <>
      <PanelHead title="Clauses" description="Passages the classifier recognised, grouped by category. Open any clause in the source text." />
      {data.clauses.length === 0 ? <Empty flat title={data.analysed ? 'No clauses detected' : 'Not analysed yet'}>{data.analysed ? 'The classifier found no passages above its confidence threshold.' : <>Run the analysis from the <Link to={`/documents/${id}/analysis`}>Analysis details tab</Link>.</>}</Empty> : (
        <>
          <nav className="cat-nav" aria-label="Clause categories">{CLAUSE_ORDER.map((t) => <a key={t} href={`#c-${t.replace(/\W+/g, '')}`} className="cat-link">{t} <b>{data.counts[t] || 0}</b></a>)}</nav>
          {CLAUSE_ORDER.filter((t) => data.grouped[t]).map((t) => (
            <section key={t} className="clause-group" id={`c-${t.replace(/\W+/g, '')}`}>
              <div className="cat-head"><ClauseBadge type={t} /><span className="count">{data.grouped[t].length} found</span></div>
              {data.grouped[t].map((c) => (
                <article key={c.clause_id} className="clause">
                  <p>{c.content}</p>
                  <div className="clause-meta">
                    <span className="where"><MapPin size={13} aria-hidden />{c.location}</span>
                    <span className="conf">Confidence <span className="num">{pct(c.confidence_score)}</span><span className="meter" aria-hidden><i style={{ width: pct(c.confidence_score) }} /></span></span>
                    <Link className="btn btn-sm btn-ghost" to={`?start=${c.start_char}&end=${c.end_char}`}><LocateFixed size={14} aria-hidden />View in source text</Link>
                  </div>
                </article>))}
            </section>))}
          <p className="muted small">Clauses are classified per passage by a local scikit-learn model and may be wrong. Always verify against the source text.</p>
        </>)}
    </>
  )
}
