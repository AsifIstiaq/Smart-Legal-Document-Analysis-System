import { useEffect, useMemo, useRef, useState } from 'react'
import { Outlet, useOutletContext, useParams, useSearchParams } from 'react-router-dom'
import { Download, FileText } from 'lucide-react'
import { DocsAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { DocTabs, ErrorBox, Spinner, StatusBadge } from '../components/ui'
import { fmtSize } from '../utils/format'

/**
 * Split-screen workspace shared by every /documents/:id/* route.
 * Left: the source text (cleaned/original toggle, ?start&end highlight — the logic that used to live in DocumentDetails).
 * Right: tabbed analysis panels, each rendered by the existing page component through <Outlet />.
 */
export default function DocumentWorkspace() {
  const { id } = useParams()
  const { setDocTitle } = useOutletContext()
  const [sp] = useSearchParams()
  const toast = useToast()
  const doc = useAsync(() => DocsAPI.get(id), [id])
  const text = useAsync(() => DocsAPI.text(id).catch(() => null), [id])
  const [view, setView] = useState('cleaned')
  const mark = useRef()
  const hs = Number(sp.get('start')), he = Number(sp.get('end'))
  const d = doc.data?.document
  const fresh = d && String(d.document_id) === String(id)

  useEffect(() => {
    const m = mark.current, pane = m?.closest('.ws-pane-body')
    if (!m || !pane) return
    const behavior = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
    // Centre the passage inside the source pane only, so the page itself does not jump.
    const top = m.getBoundingClientRect().top - pane.getBoundingClientRect().top + pane.scrollTop - pane.clientHeight / 2 + m.offsetHeight / 2
    pane.scrollTo({ top, behavior })
    // When the panes are stacked (narrow screens) also bring the source pane into view.
    if (window.matchMedia?.('(max-width: 900px)').matches) pane.closest('.ws-pane').scrollIntoView({ block: 'start', behavior })
  }, [text.data, view, hs, he])
  useEffect(() => { setDocTitle(fresh ? d.title : ''); return () => setDocTitle('') }, [fresh, d?.title, setDocTitle])

  const body = useMemo(() => {
    if (!text.data) return null
    const t = view === 'cleaned' ? text.data.cleaned_text : text.data.raw_text
    if (view === 'cleaned' && he > hs && he <= t.length) return <>{t.slice(0, hs)}<mark key={`${hs}-${he}`} className="focus" ref={mark}>{t.slice(hs, he)}</mark>{t.slice(he)}</>
    return t
  }, [text.data, view, hs, he])

  if (!fresh && doc.loading) return <Spinner />
  if (!fresh) return <ErrorBox message={doc.status === 404 ? 'Document not found.' : doc.error} onRetry={doc.status === 404 ? undefined : doc.reload} />

  const download = async () => {
    try {
      const blob = await DocsAPI.download(id); const url = URL.createObjectURL(blob)
      const a = document.createElement('a'); a.href = url; a.download = d.original_filename || d.title; a.click(); URL.revokeObjectURL(url)
    } catch (e) { toast.error(errMsg(e)) }
  }

  return (
    <>
      <div className="ws-head">
        <div className="ws-title">
          <span className="ws-file" aria-hidden><FileText size={22} /></span>
          <div>
            <h1>{d.title}</h1>
            {d.original_filename && d.original_filename !== d.title && <div className="sub">{d.original_filename}</div>}
            <div className="ws-meta"><span className="tag">{d.file_type.toUpperCase()}</span><StatusBadge status={d.processing_status} /><span className="tag num">{fmtSize(d.file_size)}</span></div>
          </div>
        </div>
        <div className="page-actions"><button className="btn" onClick={download}><Download size={16} aria-hidden />Download original</button></div>
      </div>

      <div className="ws">
        <section className="ws-pane ws-pane--source" aria-label="Source document">
          <div className="ws-pane-head">
            <div className="ws-pane-title"><FileText size={16} aria-hidden />Source document</div>
            <div className="seg" role="group" aria-label="Text version">
              <button className={view === 'cleaned' ? 'on' : ''} onClick={() => setView('cleaned')} title="The cleaned text that the NLP pipeline reads">Cleaned text</button>
              <button className={view === 'raw' ? 'on' : ''} onClick={() => setView('raw')}>Original extraction</button>
            </div>
          </div>
          {he > hs && view === 'cleaned' && <p className="source-note">Highlighted passage: the clause or search result you opened.</p>}
          <div className="ws-pane-body">
            <div className="source-body">
              {text.loading ? <Spinner /> : !text.data ? <p className="muted">No text available.</p> : <pre className="source-text">{body}</pre>}
            </div>
          </div>
        </section>

        <section className="ws-pane ws-pane--analysis" aria-label="Analysis">
          <div className="ws-pane-head tabbed"><DocTabs id={id} /></div>
          <div className="ws-pane-body"><div className="panel"><Outlet context={{ reloadDoc: doc.reload }} /></div></div>
        </section>
      </div>
    </>
  )
}
