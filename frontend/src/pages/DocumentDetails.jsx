import { useState } from 'react'
import { Link, useNavigate, useOutletContext, useParams } from 'react-router-dom'
import { ScanText } from 'lucide-react'
import { DocsAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { Alert, ErrorBox, PanelHead, Spinner, StatusBadge } from '../components/ui'
import { fmtDate, fmtSize } from '../utils/format'

/** Overview tab. The extracted-text view now lives in the shared DocumentWorkspace (left pane). */
export default function DocumentDetails() {
  const { id } = useParams()
  const nav = useNavigate(), toast = useToast()
  const { reloadDoc } = useOutletContext()
  const doc = useAsync(() => DocsAPI.get(id), [id])
  const [busy, setBusy] = useState(false)

  if (doc.loading) return <Spinner />
  if (doc.error) return <ErrorBox message={doc.status === 404 ? 'Document not found.' : doc.error} />
  const d = doc.data.document
  const analyze = async () => {
    setBusy(true)
    try { await DocsAPI.analyze(id); toast.success('Analysis complete'); reloadDoc(); nav(`/documents/${id}/analysis`) } catch (e) { toast.error(errMsg(e)) } finally { setBusy(false) }
  }
  return (
    <>
      <PanelHead title="Overview" description="Properties and processing status of this document."
        actions={d.processing_status !== 'failed' && <button className="btn btn-primary" disabled={busy} onClick={analyze}><ScanText size={16} aria-hidden />{busy ? 'Analysing…' : d.processing_status === 'analyzed' ? 'Re-analyse' : 'Analyse document'}</button>} />
      {d.processing_status === 'failed' && <Alert kind="error"><strong>Processing failed:</strong> {d.error_message}. Delete this document from <Link to="/documents">My Documents</Link> and upload a text-based, unprotected file.</Alert>}
      {d.processing_status === 'processed' && <Alert kind="info">Text is extracted but not analysed yet. Click “Analyse document” to find clauses and generate a summary.</Alert>}
      <dl className="kv">
        <dt>Status</dt><dd><StatusBadge status={d.processing_status} /></dd>
        <dt>Type</dt><dd>{d.file_type.toUpperCase()}</dd>
        <dt>Size</dt><dd className="num">{fmtSize(d.file_size)}</dd>
        <dt>Uploaded</dt><dd>{fmtDate(d.upload_date)}</dd>
        <dt>Words</dt><dd className="num">{d.word_count ?? '—'}</dd>
        <dt>Pages</dt><dd className="num">{d.page_count ?? '—'}</dd>
        <dt>Clauses found</dt><dd className="num">{d.clause_count}</dd>
        <dt>Analyses</dt><dd className="num">{d.analysis_count}</dd>
      </dl>
    </>
  )
}
