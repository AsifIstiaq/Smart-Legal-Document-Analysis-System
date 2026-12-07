import { useState } from "react";
import { ExternalLink, Search } from "lucide-react";
import { LegalAPI, errMsg } from "../services/api";
import useAsync from "../hooks/useAsync";
import { Alert, Empty, ErrorBox, PageHeader, Spinner } from "../components/ui";
import { TEXT_STATUS } from "../utils/format";

/** Browse and search the supplied Bangladesh labour-law reference corpus (retrieval only, nothing generated). */
export default function LegalCorpus() {
  const corpus = useAsync(() => LegalAPI.corpus(), []);
  const [q, setQ] = useState(""),
    [res, setRes] = useState(null),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState("");
  const run = async (e) => {
    e.preventDefault();
    setErr("");
    if (q.trim().length < 2) return setErr("Type at least 2 characters.");
    setBusy(true);
    try {
      setRes(await LegalAPI.search(q.trim()));
    } catch (x) {
      setErr(errMsg(x));
      setRes(null);
    } finally {
      setBusy(false);
    }
  };
  if (corpus.loading) return <Spinner />;
  if (corpus.error)
    return <ErrorBox message={corpus.error} onRetry={corpus.reload} />;
  const info = corpus.data.corpus;
  const list = res ? res.results : corpus.data.provisions;
  return (
    <>
      <PageHeader title="Labour Law Corpus" subtitle="" />
      <form onSubmit={run} className="mt">
        <div className="searchbar">
          <Search size={18} aria-hidden />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="e.g. annual leave, resignation notice, probation"
            maxLength={300}
            aria-label="Search the corpus"
          />
          <button className="btn btn-primary" disabled={busy}>
            {busy ? "Searching…" : "Search"}
          </button>
          {res && (
            <button
              type="button"
              className="btn"
              onClick={() => {
                setRes(null);
                setQ("");
              }}
            >
              Show all
            </button>
          )}
        </div>
        {err && (
          <div className="mt">
            <Alert kind="error">{err}</Alert>
          </div>
        )}
      </form>
      {res && (
        <p className="query-info">
          {res.total} record(s) for “{res.query}”.
        </p>
      )}
      {list.length === 0 ? (
        <Empty title="No matching record">{res?.message}</Empty>
      ) : (
        list.map((p) => (
          <article key={p.key} className="provision">
            <h4>
              {p.legal_document}
              {p.section && !p.section.startsWith("n/a")
                ? `, section ${p.section}`
                : ""}
            </h4>
            <div className="small">
              {p.heading_en}
              {p.heading_en_is_gloss
                ? " (English gloss of the Bangla heading)"
                : ""}
              {p.heading_bn ? ` / ${p.heading_bn}` : ""}
            </div>
            <div className="finding-meta">
              <span className="tag">{p.key}</span>
              <span>{TEXT_STATUS[p.text_status] || p.text_status}</span>
              <span>Currency: {p.currency_status || "unknown"}</span>
              {p.verification_required && (
                <span className="review-flag">Verification required</span>
              )}
              {p.score != null && (
                <span>
                  Score {p.score.toFixed(2)} (matched:{" "}
                  {p.matched_terms.join(", ")})
                </span>
              )}
              {p.source_url && (
                <a href={p.source_url} target="_blank" rel="noreferrer">
                  Source <ExternalLink size={12} aria-hidden />
                </a>
              )}
            </div>
            {p.excerpt && (
              <div className="excerpt">
                “{p.excerpt}”{" "}
                <span className="muted small">({p.excerpt_source})</span>
              </div>
            )}
            {p.scope_notes && <p className="muted small mt">{p.scope_notes}</p>}
            {p.amendment_info && (
              <p className="muted small">Amendments: {p.amendment_info}</p>
            )}
          </article>
        ))
      )}
    </>
  );
}
