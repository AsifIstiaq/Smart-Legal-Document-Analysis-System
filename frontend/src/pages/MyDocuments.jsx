import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { FileText, Pencil, Plus, ScanText, Search, Trash2 } from 'lucide-react'
import { DocsAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { Empty, ErrorBox, Modal, PageHeader, Spinner, StatusBadge } from '../components/ui'
import { DOCUMENT_CATEGORIES, fmtDate, fmtSize } from '../utils/format'

export default function MyDocuments() {
  const toast = useToast()
  const [sp, setSp] = useSearchParams()
  const [q, setQ] = useState(''), [type, setType] = useState('')
  const status = sp.get('status') || '', category = sp.get('category') || ''
  const setParam = (k, v) => { const n = new URLSearchParams(sp); v ? n.set(k, v) : n.delete(k); setSp(n) }
  const { data, loading, error, reload } = useAsync(() => DocsAPI.list({ q: q || undefined, status: status || undefined, category: category || undefined }), [q, status, category])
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
  // File-type filter narrows the rows already returned by the API (presentation only).
  const docs = data ? data.documents.filter((d) => !type || d.file_type === type) : []
  const filtering = !!(q || status || category || type)
  return (
    <>
      <PageHeader title="My Documents" subtitle="Your legal document collection, organized in one workspace."
        actions={<Link className="btn btn-primary" to="/documents/upload"><Plus size={16} aria-hidden />Upload Document</Link>} />
      <div className="toolbar">
        <label className="search-field"><Search size={16} aria-hidden /><input placeholder="Search by title…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Filter by title" /></label>
        <select value={type} onChange={(e) => setType(e.target.value)} aria-label="File type"><option value="">All file types</option><option value="pdf">PDF</option><option value="docx">DOCX</option></select>
        <select value={category} onChange={(e) => setParam('category', e.target.value)} aria-label="Document category"><option value="">All document types</option>
          {Object.entries(DOCUMENT_CATEGORIES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
        <select value={status} onChange={(e) => setParam('status', e.target.value)} aria-label="Processing status">
          <option value="">All statuses</option><option value="analyzed">Analysed</option><option value="processed">Text extracted</option><option value="uploaded">Uploaded</option><option value="failed">Failed</option>
        </select>
      </div>
      {loading ? <Spinner /> : error ? <ErrorBox message={error} onRetry={reload} /> : docs.length === 0 ? (
        filtering
          ? <Empty title="No documents found">Nothing matches the current search and filters.</Empty>
          : <Empty title="Your library is empty" action={<Link className="btn btn-primary" to="/documents/upload"><Plus size={16} aria-hidden />Upload Document</Link>}>Upload a PDF or DOCX to get started.</Empty>
      ) : (
        <div className="table-wrap"><table>
          <thead><tr><th>Document</th><th>Type</th><th>Category</th><th>Size</th><th>Uploaded</th><th>Status</th><th>Clauses</th><th></th></tr></thead>
          <tbody>{docs.map((d) => (
            <tr key={d.document_id}>
              <td><div className="doc-cell"><span className="doc-ico"><FileText size={16} aria-hidden /></span><div><Link to={`/documents/${d.document_id}`}>{d.title}</Link>{d.error_message && <div className="field-err">{d.error_message}</div>}</div></div></td>
              <td>{d.file_type.toUpperCase()}</td><td className="muted small">{DOCUMENT_CATEGORIES[d.document_category] || '—'}</td><td className="nowrap muted num">{fmtSize(d.file_size)}</td><td className="nowrap muted">{fmtDate(d.upload_date)}</td><td><StatusBadge status={d.processing_status} /></td><td className="num">{d.clause_count}</td>
              <td><div className="row-actions">
                <Link className="icon-btn" to={`/documents/${d.document_id}/analysis`} title="Analysis" aria-label={`Analysis for ${d.title}`}><ScanText size={16} /></Link>
                <button className="icon-btn" onClick={() => setRen({ document_id: d.document_id, title: d.title })} title="Rename" aria-label={`Rename ${d.title}`}><Pencil size={16} /></button>
                <button className="icon-btn danger" onClick={() => setDel(d)} title="Delete" aria-label={`Delete ${d.title}`}><Trash2 size={16} /></button>
              </div></td></tr>))}</tbody></table></div>)}
      {del && <Modal title="Delete document?" onClose={() => setDel(null)} actions={<><button className="btn" onClick={() => setDel(null)}>Cancel</button><button className="btn btn-danger btn-solid" disabled={busy} onClick={doDelete}>{busy ? 'Deleting…' : 'Delete permanently'}</button></>}>
        <p>“{del.title}” and its extracted text, clauses, summaries and comparisons will be permanently deleted, including the stored file.</p></Modal>}
      {ren && <Modal title="Rename document" onClose={() => setRen(null)} actions={<><button className="btn" onClick={() => setRen(null)}>Cancel</button><button className="btn btn-primary" disabled={busy} onClick={doRename}>Save</button></>}>
        <input value={ren.title} maxLength={255} onChange={(e) => setRen({ ...ren, title: e.target.value })} autoFocus aria-label="Document title" /></Modal>}
    </>
  )
}
