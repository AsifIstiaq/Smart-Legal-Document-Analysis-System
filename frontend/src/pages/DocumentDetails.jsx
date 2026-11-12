import { useMemo, useRef, useState, useEffect } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { DocsAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { DocTabs, ErrorBox, PageHeader, Spinner, StatusBadge } from '../components/ui'
import { fmtDate, fmtSize } from '../utils/format'

export default function DocumentDetails() {
  const { id } = useParams()
  const [sp] = useSearchParams()
  const nav = useNavigate(), toast = useToast()
  const doc = useAsync(() => DocsAPI.get(id), [id])
  const text = useAsync(() => DocsAPI.text(id).catch(() => null), [id])
  const [view, setView] = useState('cleaned'), [busy, setBusy] = useState(false)
  const mark = useRef()
  const hs = Number(sp.get('start')), he = Number(sp.get('end'))
  useEffect(() => { mark.current && mark.current.scrollIntoView({ block: 'center' }) }, [text.data, view])

  const body = useMemo(() => {
    if (!text.data) return null
    const t = view === 'cleaned' ? text.data.cleaned_text : text.data.raw_text
    if (view === 'cleaned' && he > hs && he <= t.length) return <>{t.slice(0, hs)}<mark ref={mark}>{t.slice(hs, he)}</mark>{t.slice(he)}</>
    return t
  }, [text.data, view, hs, he])

  if (doc.loading) return <Spinner />
  if (doc.error) return <ErrorBox message={doc.status === 404 ? 'Document not found.' : doc.error} />
  const d = doc.data.document
  const analyze = async () => {
    setBusy(true)
    try { await DocsAPI.analyze(id); toast.success('Analysis complete'); nav(`/documents/${id}/analysis`) } catch (e) { toast.error(errMsg(e)) } finally { setBusy(false) }
  }
  const download = async () => {
    try {
      const blob = await DocsAPI.download(id); const url = URL.createObjectURL(blob)
      const a = document.createElement('a'); a.href = url; a.download = d.original_filename || d.title; a.click(); URL.revokeObjectURL(url)
    } catch (e) { toast.error(errMsg(e)) }
  }
  return (
    <>
      <PageHeader title={d.title} subtitle={d.original_filename} actions={<><button className="btn" onClick={download}>Download original</button>
        {d.processing_status !== 'failed' && <button className="btn btn-primary" disabled={busy} onClick={analyze}>{busy ? 'Analysing…' : d.processing_status === 'analyzed' ? 'Re-analyse' : 'Analyse document'}</button>}</>} />
      <DocTabs id={id} active="" />
      <div className="card meta-grid">
        <div><span className="muted">Status</span><StatusBadge status={d.processing_status} /></div><div><span className="muted">Type</span>{d.file_type.toUpperCase()}</div>
        <div><span className="muted">Size</span>{fmtSize(d.file_size)}</div><div><span className="muted">Uploaded</span>{fmtDate(d.upload_date)}</div>
        <div><span className="muted">Words</span>{d.word_count ?? '—'}</div><div><span className="muted">Pages</span>{d.page_count ?? '—'}</div>
        <div><span className="muted">Clauses found</span>{d.clause_count}</div><div><span className="muted">Analyses</span>{d.analysis_count}</div>
      </div>
      {d.processing_status === 'failed' && <div className="alert alert-error"><strong>Processing failed:</strong> {d.error_message}. Delete this document from <Link to="/documents">My Documents</Link> and upload a text-based, unprotected file.</div>}
      {d.processing_status === 'processed' && <div className="alert alert-info">Text is extracted but not analysed yet. Click “Analyse document” to find clauses and generate a summary.</div>}
      <section className="card">
        <div className="row between"><h2>Extracted text</h2>
          <div className="seg"><button className={view === 'cleaned' ? 'on' : ''} onClick={() => setView('cleaned')}>Cleaned (used for NLP)</button><button className={view === 'raw' ? 'on' : ''} onClick={() => setView('raw')}>Original extraction</button></div></div>
        {text.loading ? <Spinner /> : !text.data ? <p className="muted">No text available.</p> : <pre className="doc-text">{body}</pre>}
        {he > hs && <p className="muted small">Highlighted passage = the clause you opened from the Clauses page.</p>}
      </section>
    </>
  )
}
