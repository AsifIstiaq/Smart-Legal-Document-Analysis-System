import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeftRight, GitCompare } from 'lucide-react'
import { CompareAPI, DocsAPI, errMsg } from '../services/api'
import useAsync from '../hooks/useAsync'
import { useToast } from '../context/ToastContext'
import { Alert, ClauseBadge, Empty, PageHeader, Spinner } from '../components/ui'
import { fmtDate } from '../utils/format'

function Diff({ segs, side }) {
  return <>{segs.map((s, i) => {
    if (s.type === 'equal') return <span key={i}>{s.a}</span>
    if (side === 'a' && (s.type === 'delete' || s.type === 'replace')) return <del key={i}>{s.a}</del>
    if (side === 'b' && (s.type === 'insert' || s.type === 'replace')) return <ins key={i}>{s.b}</ins>
    return null
  })}</>
}

const LABEL = { unchanged: 'Unchanged', modified: 'Modified', added: 'Added', removed: 'Removed' }

export default function CompareDocuments() {
  const { cid } = useParams()
  const nav = useNavigate(), toast = useToast()
  const docs = useAsync(() => DocsAPI.list(), [])
  const past = useAsync(() => CompareAPI.list(), [cid])
  const [a, setA] = useState(''), [b, setB] = useState(''), [busy, setBusy] = useState(false)
  const [res, setRes] = useState(null), [filter, setFilter] = useState('changed'), [err, setErr] = useState('')

  useEffect(() => {
    setErr(''); setRes(null)
    if (cid) CompareAPI.get(cid).then((d) => { setRes(d.comparison); setA(String(d.comparison.document_a_id)); setB(String(d.comparison.document_b_id)) }).catch((e) => setErr(errMsg(e)))
  }, [cid])

  const run = async () => {
    setErr('')
    if (!a || !b) return setErr('Select two documents.')
    if (a === b) return setErr('Select two different documents.')
    setBusy(true)
    try { const d = await CompareAPI.create(Number(a), Number(b)); toast.success('Comparison saved'); nav(`/compare/${d.comparison.comparison_id}`) } catch (e) { setErr(errMsg(e)) } finally { setBusy(false) }
  }
  const usable = (docs.data?.documents || []).filter((d) => d.word_count)
  const r = res?.result
  const items = r ? r.items.filter((i) => (filter === 'all' ? true : filter === 'changed' ? i.status !== 'unchanged' : i.status === filter)) : []
  return (
    <>
      <PageHeader title="Compare Documents" subtitle="Compare two versions of a contract clause by clause, with changes highlighted word by word." />
      <section className="card">
        {docs.loading ? <Spinner /> : usable.length < 2 ? <Empty flat title="You need at least two documents">Upload two versions of a contract to compare them. <Link to="/documents/upload">Upload a document</Link></Empty> : (
          <div className="pick">
            <label>Original document<select value={a} onChange={(e) => setA(e.target.value)}><option value="">Select…</option>{usable.map((d) => <option key={d.document_id} value={d.document_id}>{d.title}</option>)}</select></label>
            <label>Updated document<select value={b} onChange={(e) => setB(e.target.value)}><option value="">Select…</option>{usable.map((d) => <option key={d.document_id} value={d.document_id}>{d.title}</option>)}</select></label>
            <button className="btn btn-primary" disabled={busy} onClick={run}><GitCompare size={16} aria-hidden />{busy ? 'Comparing…' : 'Compare'}</button>
          </div>)}
        {err && <div className="mt"><Alert kind="error">{err}</Alert></div>}
      </section>

      {r && (
        <>
          <section className="card">
            <div className="cmp-overview">
              <div><div className="sim-label">Overall similarity (TF-IDF cosine)</div><div className="sim">{r.overall_similarity}%</div></div>
              <div className="counts">{Object.entries(r.counts).map(([k, v]) => <button key={k} className={`count-btn k-${k} ${filter === k ? 'on' : ''}`} onClick={() => setFilter(k)}><span className="n">{v}</span><span className="l">{LABEL[k] || k}</span></button>)}</div>
            </div>
            <div className="cmp-foot">
              <p>The overall score is only a summary. Changes are determined clause by clause below. Compared {fmtDate(res.created_date)}.</p>
              <div className="seg"><button className={filter === 'changed' ? 'on' : ''} onClick={() => setFilter('changed')}>Changes only</button><button className={filter === 'all' ? 'on' : ''} onClick={() => setFilter('all')}>All clauses</button></div>
            </div>
          </section>
          <div className="cmp-head"><div><span>Original</span><strong>{r.document_a.title}</strong></div><div><span>Updated</span><strong>{r.document_b.title}</strong></div></div>
          {items.length === 0 && <Empty title="Nothing to show for this filter" />}
          {items.map((it) => (
            <section key={it.id} className={`cmp-row s-${it.status}`}>
              <div className="cmp-meta"><span className={`pill-status p-${it.status}`}>{LABEL[it.status]}</span>{it.clause_type && <ClauseBadge type={it.clause_type} />}{it.status === 'modified' && <span className="muted small num">{it.similarity}% similar</span>}
                {it.description && it.status !== 'unchanged' && <span className="cmp-desc">{it.description}</span>}</div>
              <div className="cmp-cols">
                <div className="cmp-col">{it.a ? <><div className="loc">{it.a.location}</div><p>{it.diff ? <Diff segs={it.diff} side="a" /> : it.a.text}</p></> : <p className="absent">Not present in the original</p>}</div>
                <div className="cmp-col">{it.b ? <><div className="loc">{it.b.location}</div><p>{it.diff ? <Diff segs={it.diff} side="b" /> : it.b.text}</p></> : <p className="absent">Not present in the updated version</p>}</div>
              </div>
            </section>))}
        </>)}

      <div className="section-head"><h2>Comparison history</h2></div>
      {past.loading ? <Spinner /> : !past.data?.comparisons.length ? <Empty flat title="No comparisons yet" /> : (
        <ul className="list boxed">{past.data.comparisons.map((c) => <li key={c.comparison_id}><Link to={`/compare/${c.comparison_id}`}>{c.document_a_title} <ArrowLeftRight size={13} aria-hidden style={{ verticalAlign: '-2px' }} /> {c.document_b_title}</Link>
          <span className="muted small num">{c.similarity_score}% similar, {c.counts?.modified} modified, {fmtDate(c.created_date)}</span></li>)}</ul>)}
    </>
  )
}
