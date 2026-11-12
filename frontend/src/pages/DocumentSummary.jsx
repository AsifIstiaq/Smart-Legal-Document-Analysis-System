import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { DocsAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { DocTabs, Empty, ErrorBox, PageHeader, Spinner } from '../components/ui'
import { fmtDate } from '../utils/format'

export default function DocumentSummary() {
  const { id } = useParams()
  const toast = useToast()
  const { data, loading, error, status, reload } = useAsync(() => DocsAPI.summary(id), [id])
  const [busy, setBusy] = useState(false)
  const make = async (length) => {
    setBusy(true)
    try { await DocsAPI.makeSummary(id, length); toast.success(`New ${length} summary saved`); reload() } catch (e) { toast.error(errMsg(e)) } finally { setBusy(false) }
  }
  if (loading) return <Spinner />
  if (error && status !== 404) return <ErrorBox message={error} onRetry={reload} />
  const s = data?.summary
  return (
    <>
      <PageHeader title="Document Summary" actions={<div className="seg">{['short', 'medium', 'long'].map((l) => <button key={l} disabled={busy} onClick={() => make(l)}>{busy ? '…' : `Generate ${l}`}</button>)}</div>} />
      <DocTabs id={id} active="summary" />
      {!s ? <Empty title="No summary yet">Analyse the document first from the <Link to={`/documents/${id}/analysis`}>Analysis tab</Link>, or generate one above.</Empty> : (
        <>
          <section className="card"><p className="muted small">{s.summary_length} summary · saved {fmtDate(s.generated_date)} · extractive (sentences are copied from your document)</p>
            <p className="summary-text">{s.summary}</p></section>
          <section className="card"><h2>Key sentences</h2>
            <ol className="keylist">{(s.key_points?.key_sentences || []).map((k, i) => <li key={i}>{k.text} <span className="muted small">(rank score {k.score})</span></li>)}</ol></section>
          <section className="card"><h2>Contractual conditions & deadlines</h2>
            {s.key_points?.conditions?.length ? <ul>{s.key_points.conditions.map((c, i) => <li key={i} className="cond">{c}</li>)}</ul> : <p className="muted">No obligation-with-condition sentences identified.</p>}</section>
          {data.history.length > 1 && <section className="card"><h2>Saved versions</h2><ul className="list">{data.history.map((h) => <li key={h.result_id}><span>{h.summary_length || '—'} summary</span><span className="muted small">{fmtDate(h.generated_date)}</span></li>)}</ul></section>}
          <div className="alert alert-warn">⚠️ Automated summaries may omit important legal details. Read the full document before relying on any summary.</div>
        </>)}
    </>
  )
}
