import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { DocsAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { Empty, ErrorBox, Modal, PageHeader, Spinner, StatusBadge } from '../components/ui'
import { fmtDate, fmtSize } from '../utils/format'

export default function MyDocuments() {
  const toast = useToast()
  const [sp] = useSearchParams()
  const [q, setQ] = useState('')
  const { data, loading, error, reload } = useAsync(() => DocsAPI.list({ q: q || undefined, status: sp.get('status') || undefined }), [q, sp.get('status')])
  const [del, setDel] = useState(null), [ren, setRen] = useState(null), [busy, setBusy] = useState(false)
  const doDelete = async () => {
    setBusy(true)
    try { await DocsAPI.remove(del.document_id); toast.success('Document deleted'); setDel(null); reload() } catch (e) { toast.error(errMsg(e)) } finally { setBusy(false) }
  }
  const doRename = async () => {
    if (!ren.title.trim()) return toast.error('Title cannot be empty')
    setBusy(true)
    try { await DocsAPI.rename(ren.document_id, ren.title.trim()); toast.success('Title updated'); setRen(null); reload() } catch (e) { toast.error(errMsg(e)) } finally { setBusy(false) }
  }
  return (
    <>
      <PageHeader title="My Documents" subtitle="Only you can see these documents." actions={<Link className="btn btn-primary" to="/documents/upload">Upload document</Link>} />
      <div className="toolbar"><input placeholder="Search by title…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Filter by title" />{sp.get('status') && <Link to="/documents" className="btn btn-sm">Clear status filter</Link>}</div>
      {loading ? <Spinner /> : error ? <ErrorBox message={error} onRetry={reload} /> : data.documents.length === 0 ? <Empty title="No documents found">Upload a PDF or DOCX to get started.</Empty> : (
        <div className="table-wrap"><table>
          <thead><tr><th>Title</th><th>Type</th><th>Size</th><th>Uploaded</th><th>Status</th><th>Clauses</th><th></th></tr></thead>
          <tbody>{data.documents.map((d) => (
            <tr key={d.document_id}>
              <td><Link to={`/documents/${d.document_id}`}><strong>{d.title}</strong></Link>{d.error_message && <div className="field-err">{d.error_message}</div>}</td>
              <td>{d.file_type.toUpperCase()}</td><td>{fmtSize(d.file_size)}</td><td>{fmtDate(d.upload_date)}</td><td><StatusBadge status={d.processing_status} /></td><td>{d.clause_count}</td>
              <td className="row gap nowrap">
                <Link className="btn btn-sm" to={`/documents/${d.document_id}/analysis`}>Analysis</Link>
                <button className="btn btn-sm" onClick={() => setRen({ document_id: d.document_id, title: d.title })}>Rename</button>
                <button className="btn btn-sm btn-danger" onClick={() => setDel(d)}>Delete</button>
              </td></tr>))}</tbody></table></div>)}
      {del && <Modal title="Delete document?" onClose={() => setDel(null)} actions={<><button className="btn" onClick={() => setDel(null)}>Cancel</button><button className="btn btn-danger" disabled={busy} onClick={doDelete}>{busy ? 'Deleting…' : 'Delete permanently'}</button></>}>
        <p>“{del.title}” and its extracted text, clauses, summaries and comparisons will be permanently deleted, including the stored file.</p></Modal>}
      {ren && <Modal title="Rename document" onClose={() => setRen(null)} actions={<><button className="btn" onClick={() => setRen(null)}>Cancel</button><button className="btn btn-primary" disabled={busy} onClick={doRename}>Save</button></>}>
        <input value={ren.title} maxLength={255} onChange={(e) => setRen({ ...ren, title: e.target.value })} autoFocus aria-label="Document title" /></Modal>}
    </>
  )
}
