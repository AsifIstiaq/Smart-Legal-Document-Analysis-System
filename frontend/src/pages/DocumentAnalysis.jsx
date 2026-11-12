import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { DocsAPI, MiscAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { ClauseBadge, DocTabs, Empty, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { CLAUSE_ORDER, fmtDate, pct } from '../utils/format'

const FACTS = [['amounts', 'Amounts'], ['durations', 'Time periods'], ['dates', 'Dates'], ['percentages', 'Percentages']]

export default function DocumentAnalysis() {
  const { id } = useParams()
  const toast = useToast(), nav = useNavigate()
  const doc = useAsync(() => DocsAPI.get(id), [id])
  const an = useAsync(() => DocsAPI.analysis(id).catch((e) => (e.response?.status === 404 ? null : Promise.reject(e))), [id])
  const model = useAsync(() => MiscAPI.modelInfo().catch(() => null), [])
  const [busy, setBusy] = useState(false), [len, setLen] = useState('medium'), [showModel, setShowModel] = useState(false)

  const run = async () => {
    setBusy(true)
    try { await DocsAPI.analyze(id, len); toast.success('Analysis complete and saved'); an.reload(); doc.reload() } catch (e) { toast.error(errMsg(e)) } finally { setBusy(false) }
  }
  if (doc.loading || an.loading) return <Spinner />
  if (doc.error) return <ErrorBox message={doc.error} />
  if (an.error) return <ErrorBox message={an.error} onRetry={an.reload} />
  const d = doc.data.document, a = an.data?.analysis
  const failed = d.processing_status === 'failed'
  return (
    <>
      <PageHeader title={`Analysis: ${d.title}`} actions={!failed && <><select value={len} onChange={(e) => setLen(e.target.value)} aria-label="Summary length"><option value="short">Short summary</option><option value="medium">Medium summary</option><option value="long">Long summary</option></select>
        <button className="btn btn-primary" disabled={busy} onClick={run}>{busy ? 'Analysing…' : a ? 'Re-run analysis' : 'Run analysis'}</button></>} />
      <DocTabs id={id} active="analysis" />
      {busy && <div className="alert alert-info"><span className="spinner" /> Running the offline NLP/ML pipeline…</div>}
      {failed ? <div className="alert alert-error">{d.error_message}</div> : !a ? <Empty title="Not analysed yet">Click “Run analysis” to extract clauses, parties and a summary.</Empty> : (
        <>
          <p className="muted small">Generated {fmtDate(a.generated_date)} · classifier: <strong>{a.stats?.model}</strong> · {a.stats?.units_analysed} passages examined · confidence threshold {pct(a.stats?.min_confidence ?? 0)}</p>
          <div className="grid-2">
            <section className="card"><h2>Parties</h2>
              {a.parties?.length ? <ul className="list">{a.parties.map((p, i) => <li key={i}><strong>{p.name}</strong><span className="badge b-gray">{p.role}</span></li>)}</ul> : <p className="muted">No parties were confidently identified.</p>}
              <h2 className="mt">Keywords</h2><div className="chips">{(a.keywords || []).map((k) => <span key={k.keyword} className="chip">{k.keyword} <small>×{k.count}</small></span>)}</div></section>
            <section className="card"><h2>Clauses found</h2>
              <ul className="list">{CLAUSE_ORDER.map((t) => <li key={t}><ClauseBadge type={t} /><strong>{a.stats?.clause_counts?.[t] || 0}</strong></li>)}</ul>
              <Link className="btn" to={`/documents/${id}/clauses`}>View all clauses</Link></section>
          </div>
          <section className="card"><h2>Summary</h2><p className="summary-text">{a.summary || 'No summary could be generated.'}</p><Link className="btn btn-sm" to={`/documents/${id}/summary`}>Open summary tools</Link></section>
          <section className="card"><h2>Key contractual information</h2>
            <p className="muted small">Pulled by pattern matching; each value is shown with its source sentence.</p>
            {FACTS.map(([k, label]) => a.key_info?.[k]?.length > 0 && (<div key={k} className="fact-block"><h3>{label}</h3>
              <ul className="list">{a.key_info[k].map((f, i) => <li key={i}><strong>{f.value}</strong><span className="muted small ctx">{f.context}</span></li>)}</ul></div>))}
            {!FACTS.some(([k]) => a.key_info?.[k]?.length) && <p className="muted">None found.</p>}</section>
          <section className="card"><div className="row between"><h2>About the classifier</h2><button className="btn btn-sm" onClick={() => setShowModel(!showModel)}>{showModel ? 'Hide' : 'Show'} evaluation</button></div>
            {showModel && (model.data ? <ModelInfo m={model.data.model} /> : <p className="muted">Model details unavailable.</p>)}</section>
        </>)}
    </>
  )
}

function ModelInfo({ m }) {
  const rows = Object.entries(m.holdout_metrics_all_candidates || {})
  return (
    <>
      <p>Selected model: <strong>{m.selected_model}</strong> (chosen by cross-validated macro-F1 on {m.trained_rows} training sentences).</p>
      <div className="table-wrap"><table><thead><tr><th>Candidate</th><th>CV macro-F1 (train)</th><th>Holdout accuracy</th><th>Holdout precision</th><th>Holdout recall</th><th>Holdout F1</th></tr></thead>
        <tbody>{rows.map(([n, h]) => <tr key={n} className={n === m.selected_model ? 'sel' : ''}><td>{n}</td><td>{m.cv_metrics_train_set[n].f1_macro}</td><td>{h.accuracy}</td><td>{h.precision_macro}</td><td>{h.recall_macro}</td><td>{h.f1_macro}</td></tr>)}</tbody></table></div>
      <ul>{(m.caveats || []).map((c, i) => <li key={i} className="small">{c}</li>)}</ul>
    </>
  )
}
