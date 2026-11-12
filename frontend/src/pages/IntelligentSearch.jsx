import { useState } from 'react'
import { Link } from 'react-router-dom'
import { SearchAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { ClauseBadge, Empty, Highlight, PageHeader, Spinner } from '../components/ui'
import { fmtDate } from '../utils/format'

const EXAMPLES = ['What are the termination conditions?', 'What are the payment requirements?', "What are the tenant's responsibilities?", 'Find the confidentiality clause']

export default function IntelligentSearch() {
  const [q, setQ] = useState(''), [res, setRes] = useState(null), [busy, setBusy] = useState(false), [err, setErr] = useState('')
  const hist = useAsync(() => SearchAPI.history(), [])
  const run = async (text) => {
    const query = (text ?? q).trim(); setErr('')
    if (query.length < 2) return setErr('Type at least 2 characters.')
    setQ(query); setBusy(true)
    try { setRes(await SearchAPI.run(query)); hist.reload() } catch (e) { setErr(errMsg(e)); setRes(null) } finally { setBusy(false) }
  }
  return (
    <>
      <PageHeader title="Intelligent Search" subtitle="Retrieves matching passages from your own documents, offline. Nothing is generated, so every answer is quoted from the source." />
      <form className="card search-box" onSubmit={(e) => { e.preventDefault(); run() }}>
        <div className="row gap"><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask about your documents…" maxLength={300} aria-label="Search query" autoFocus /><button className="btn btn-primary" disabled={busy}>{busy ? 'Searching…' : 'Search'}</button></div>
        <div className="chips">{EXAMPLES.map((x) => <button type="button" key={x} className="chip chip-btn" onClick={() => run(x)}>{x}</button>)}</div>
        {err && <div className="alert alert-error">{err}</div>}
      </form>
      {busy && <Spinner label="Matching your query against document passages…" />}
      {res && !busy && (
        <>
          <p className="muted small">Searched {res.searched_documents} document(s). Key terms: <strong>{res.query_processing.core_terms.join(', ') || '—'}</strong>
            {res.query_processing.expanded_terms.length > 0 && <> · related terms: {res.query_processing.expanded_terms.join(', ')}</>}</p>
          {res.total === 0 ? <Empty title="No relevant passages found">{res.message || 'Try different keywords.'}</Empty> : res.results.map((r) => (
            <article key={`${r.document_id}-${r.start}`} className="card result">
              <div className="row between wrap"><div className="row gap"><span className="rank">#{r.rank}</span><Link to={`/documents/${r.document_id}?start=${r.start}&end=${r.end}`}><strong>{r.document_title}</strong></Link>{r.clause_type && <ClauseBadge type={r.clause_type} />}</div>
                <div className="muted small" title="Heuristic blend of TF-IDF cosine similarity and keyword coverage">relevance {(r.score * 100).toFixed(0)} · TF-IDF {r.tfidf_similarity.toFixed(2)} · keyword coverage {(r.keyword_coverage * 100).toFixed(0)}%</div></div>
              <div className="muted small">📍 {r.location}</div>
              <p className="passage"><Highlight text={r.text} terms={r.matched_terms} /></p>
              <div className="explain"><strong>Most relevant sentence:</strong> {r.best_sentence}
                {Object.values(r.facts).some((v) => v.length) && <div className="chips mt">{Object.entries(r.facts).flatMap(([k, v]) => v.map((x) => <span key={k + x} className="chip">{k.replace(/s$/, '')}: {x}</span>))}</div>}</div>
            </article>))}
        </>)}
      <section className="card"><div className="row between"><h2>Recent searches</h2>{hist.data?.history.length > 0 && <button className="btn btn-sm" onClick={async () => { await SearchAPI.clear(); hist.reload() }}>Clear</button>}</div>
        {hist.loading ? <Spinner /> : !hist.data?.history.length ? <p className="muted">No searches yet.</p> : <ul className="list">{hist.data.history.slice(0, 10).map((h) => <li key={h.search_id}><button className="linklike" onClick={() => run(h.query)}>{h.query}</button><span className="muted small">{h.result_count} results · {fmtDate(h.created_at)}</span></li>)}</ul>}</section>
    </>
  )
}
