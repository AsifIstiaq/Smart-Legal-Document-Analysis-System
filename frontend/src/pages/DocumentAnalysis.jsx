import { useState } from 'react'
import { Link, useOutletContext, useParams } from 'react-router-dom'
import { RefreshCw, ScanText } from 'lucide-react'
import { DocsAPI, MiscAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { Alert, ClauseBadge, Empty, ErrorBox, PanelHead, Spinner } from '../components/ui'
import { CLAUSE_ORDER, fmtDate, pct } from '../utils/format'

const FACTS = [['amounts', 'Amounts'], ['durations', 'Time periods'], ['dates', 'Dates'], ['percentages', 'Percentages']]

/** "Analysis details" tab. */
export default function DocumentAnalysis() {
  const { id } = useParams()
  const toast = useToast()
  const { reloadDoc } = useOutletContext()
  const doc = useAsync(() => DocsAPI.get(id), [id])
  const an = useAsync(() => DocsAPI.analysis(id).catch((e) => (e.response?.status === 404 ? null : Promise.reject(e))), [id])
  const model = useAsync(() => MiscAPI.modelInfo().catch(() => null), [])
  const [busy, setBusy] = useState(false), [len, setLen] = useState('medium'), [showModel, setShowModel] = useState(false)

  const run = async () => {
    setBusy(true)
    try { await DocsAPI.analyze(id, len); toast.success('Analysis complete and saved'); an.reload(); doc.reload(); reloadDoc() } catch (e) { toast.error(errMsg(e)) } finally { setBusy(false) }
  }
  if (doc.loading || an.loading) return <Spinner />
  if (doc.error) return <ErrorBox message={doc.error} />
  if (an.error) return <ErrorBox message={an.error} onRetry={an.reload} />
  const d = doc.data.document, a = an.data?.analysis
  const failed = d.processing_status === 'failed'
  return (
    <>
      <PanelHead title="Analysis details" description="Parties, keywords, clause counts and key figures found by the local NLP pipeline."
        actions={!failed && <><select value={len} onChange={(e) => setLen(e.target.value)} aria-label="Summary length"><option value="short">Short summary</option><option value="medium">Medium summary</option><option value="long">Long summary</option></select>
          <button className="btn btn-primary" disabled={busy} onClick={run}>{a ? <RefreshCw size={16} aria-hidden /> : <ScanText size={16} aria-hidden />}{busy ? 'Analysing…' : a ? 'Re-run analysis' : 'Run analysis'}</button></>} />
      {busy && <Alert kind="info"><span className="spinner" /> Running the offline NLP/ML pipeline…</Alert>}
      {failed ? <Alert kind="error">{d.error_message}</Alert> : !a ? <Empty flat title="Not analysed yet">Click “Run analysis” to extract clauses, parties and a summary.</Empty> : (
        <>
          <dl className="kv">
            <dt>Generated</dt><dd>{fmtDate(a.generated_date)}</dd>
            <dt>Classifier</dt><dd>{a.stats?.model}</dd>
            <dt>Passages examined</dt><dd className="num">{a.stats?.units_analysed}</dd>
            <dt>Confidence threshold</dt><dd className="num">{pct(a.stats?.min_confidence ?? 0)}</dd>
          </dl>

          <section className="sec"><h3>Parties</h3>
            {a.parties?.length ? <ul className="list">{a.parties.map((p, i) => <li key={i}><strong>{p.name}</strong><span className="tag">{p.role}</span></li>)}</ul> : <p className="muted mt">No parties were confidently identified.</p>}</section>

          <section className="sec"><h3>Keywords</h3>
            <div className="chips mt">{(a.keywords || []).map((k) => <span key={k.keyword} className="chip">{k.keyword} <small>×{k.count}</small></span>)}</div></section>

          <section className="sec"><h3>Clauses found<Link className="btn btn-sm" to={`/documents/${id}/clauses`}>View all clauses</Link></h3>
            <ul className="list">{CLAUSE_ORDER.map((t) => <li key={t}><ClauseBadge type={t} /><strong className="num">{a.stats?.clause_counts?.[t] || 0}</strong></li>)}</ul></section>

          <section className="sec"><h3>Summary<Link className="btn btn-sm" to={`/documents/${id}/summary`}>Open summary tools</Link></h3>
            <p className="summary-text mt">{a.summary || 'No summary could be generated.'}</p></section>

          <section className="sec"><h3>Key contractual information</h3>
            <p className="hint">Pulled by pattern matching; each value is shown with its source sentence.</p>
            {FACTS.map(([k, label]) => a.key_info?.[k]?.length > 0 && (<div key={k} className="fact-block"><h4>{label}</h4>
              <ul className="list">{a.key_info[k].map((f, i) => <li key={i}><strong>{f.value}</strong><span className="ctx">{f.context}</span></li>)}</ul></div>))}
            {!FACTS.some(([k]) => a.key_info?.[k]?.length) && <p className="muted">None found.</p>}</section>

          <section className="sec"><h3>About the classifier<button className="btn btn-sm" onClick={() => setShowModel(!showModel)}>{showModel ? 'Hide' : 'Show'} evaluation</button></h3>
            {showModel && <div className="mt">{model.data ? <ModelInfo m={model.data.model} /> : <p className="muted">Model details unavailable.</p>}</div>}</section>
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
        <tbody>{rows.map(([n, h]) => <tr key={n} className={n === m.selected_model ? 'sel' : ''}><td>{n}</td><td className="num">{m.cv_metrics_train_set[n].f1_macro}</td><td className="num">{h.accuracy}</td><td className="num">{h.precision_macro}</td><td className="num">{h.recall_macro}</td><td className="num">{h.f1_macro}</td></tr>)}</tbody></table></div>
      <ul>{(m.caveats || []).map((c, i) => <li key={i} className="small">{c}</li>)}</ul>
    </>
  )
}
