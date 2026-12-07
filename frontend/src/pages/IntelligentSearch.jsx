import { useState } from "react";
import { Link } from "react-router-dom";
import { Eye, MapPin, Search } from "lucide-react";
import { SearchAPI, errMsg } from "../services/api";
import useAsync from "../hooks/useAsync";
import {
  Alert,
  ClauseBadge,
  Empty,
  Highlight,
  PageHeader,
  Spinner,
} from "../components/ui";
import { fmtDate } from "../utils/format";

const EXAMPLES = [
  "What is the notice period for resignation?",
  "How long is the probation period?",
  "What are the working hours?",
  "What leave is the employee entitled to?",
  "Find the confidentiality clause",
];

export default function IntelligentSearch() {
  const [q, setQ] = useState(""),
    [res, setRes] = useState(null),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState("");
  const hist = useAsync(() => SearchAPI.history(), []);
  const run = async (text) => {
    const query = (text ?? q).trim();
    setErr("");
    if (query.length < 2) return setErr("Type at least 2 characters.");
    setQ(query);
    setBusy(true);
    try {
      setRes(await SearchAPI.run(query));
      hist.reload();
    } catch (e) {
      setErr(errMsg(e));
      setRes(null);
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      <PageHeader
        title="Intelligent Search"
        subtitle="Find relevant information across your legal document collection."
      />
      <div className="search-layout">
        <div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              run();
            }}
          >
            <div className="searchbar">
              <Search size={18} aria-hidden />
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Ask about your documents…"
                maxLength={300}
                aria-label="Search query"
                autoFocus
              />
              <button className="btn btn-primary" disabled={busy}>
                {busy ? "Searching…" : "Search"}
              </button>
            </div>
            <div className="examples">
              <div className="label">Example queries</div>
              <div className="chips">
                {EXAMPLES.map((x) => (
                  <button
                    type="button"
                    key={x}
                    className="chip chip-btn"
                    onClick={() => run(x)}
                  >
                    {x}
                  </button>
                ))}
              </div>
            </div>
            {err && (
              <div className="mt">
                <Alert kind="error">{err}</Alert>
              </div>
            )}
          </form>
          {busy && (
            <Spinner label="Matching your query against document passages…" />
          )}
          {res && !busy && (
            <>
              <p className="query-info">
                Searched {res.searched_documents} document(s). Key terms:{" "}
                <strong>
                  {res.query_processing.core_terms.join(", ") || "—"}
                </strong>
                .
                {res.query_processing.expanded_terms.length > 0 && (
                  <>
                    {" "}
                    Related terms:{" "}
                    {res.query_processing.expanded_terms.join(", ")}.
                  </>
                )}
              </p>
              {res.total === 0 ? (
                <Empty title="No relevant passages found">
                  {res.message || "Try different keywords."}
                </Empty>
              ) : (
                res.results.map((r) => (
                  <article
                    key={`${r.document_id}-${r.start}`}
                    className="card result"
                  >
                    <div className="result-head">
                      <div className="left">
                        <span className="rank">#{r.rank}</span>
                        <Link
                          to={`/documents/${r.document_id}?start=${r.start}&end=${r.end}`}
                        >
                          {r.document_title}
                        </Link>
                        {r.clause_type && <ClauseBadge type={r.clause_type} />}
                      </div>
                      <div
                        className="scores"
                        title="Heuristic blend of TF-IDF cosine similarity and keyword coverage"
                      >
                        <span>
                          Relevance <b>{(r.score * 100).toFixed(0)}</b>
                        </span>
                        <span>
                          TF-IDF <b>{r.tfidf_similarity.toFixed(2)}</b>
                        </span>
                        <span>
                          Keyword coverage{" "}
                          <b>{(r.keyword_coverage * 100).toFixed(0)}%</b>
                        </span>
                      </div>
                    </div>
                    <div className="result-body">
                      <div className="result-where">
                        <MapPin size={13} aria-hidden />
                        {r.location}
                      </div>
                      <p className="passage">
                        <Highlight text={r.text} terms={r.matched_terms} />
                      </p>
                      <div className="explain">
                        <strong>Most relevant sentence:</strong>{" "}
                        {r.best_sentence}
                        {Object.values(r.facts).some((v) => v.length) && (
                          <div className="chips mt">
                            {Object.entries(r.facts).flatMap(([k, v]) =>
                              v.map((x) => (
                                <span key={k + x} className="chip">
                                  {k.replace(/s$/, "")}: {x}
                                </span>
                              )),
                            )}
                          </div>
                        )}
                      </div>
                      <Link
                        className="btn btn-sm"
                        to={`/documents/${r.document_id}?start=${r.start}&end=${r.end}`}
                      >
                        <Eye size={14} aria-hidden />
                        View source
                      </Link>
                    </div>
                  </article>
                ))
              )}
            </>
          )}
        </div>
        <aside className="history-rail" aria-label="Search history">
          <section className="card">
            <div className="card-head">
              <h2>Recent searches</h2>
              {hist.data?.history.length > 0 && (
                <button
                  className="btn btn-sm btn-ghost"
                  onClick={async () => {
                    await SearchAPI.clear();
                    hist.reload();
                  }}
                >
                  Clear
                </button>
              )}
            </div>
            {hist.loading ? (
              <Spinner />
            ) : !hist.data?.history.length ? (
              <p className="muted">No searches yet.</p>
            ) : (
              <ul className="list">
                {hist.data.history.slice(0, 10).map((h) => (
                  <li key={h.search_id}>
                    <button className="linklike" onClick={() => run(h.query)}>
                      {h.query}
                    </button>
                    <span className="muted small num">
                      {h.result_count} results, {fmtDate(h.created_at)}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </aside>
      </div>
    </>
  );
}
