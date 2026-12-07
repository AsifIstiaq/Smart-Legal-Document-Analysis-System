import { Link, useParams } from "react-router-dom";
import { AlertTriangle, Landmark, LocateFixed, MapPin } from "lucide-react";
import { DocsAPI } from "../services/api";
import useAsync from "../hooks/useAsync";
import {
  Alert,
  ClauseBadge,
  Empty,
  ErrorBox,
  PanelHead,
  Spinner,
} from "../components/ui";
import { CLAUSE_ORDER, pct } from "../utils/format";

const anchor = (t) => `c-${t.replace(/\W+/g, "")}`;

/** "Clauses" tab: the clause library for this document, grouped by the nine employment categories. */
export default function ExtractedClauses() {
  const { id } = useParams();
  const { data, loading, error, reload } = useAsync(
    () => DocsAPI.clauses(id),
    [id],
  );
  if (loading) return <Spinner />;
  if (error) return <ErrorBox message={error} onRetry={reload} />;
  // Legacy rows (5-class contract model) are shown under their stored label, after the nine categories.
  const order = [
    ...CLAUSE_ORDER,
    ...Object.keys(data.grouped).filter((t) => !CLAUSE_ORDER.includes(t)),
  ];
  const unclassified = data.unclassified || [];
  return (
    <>
      <PanelHead
        title="Clauses"
        description="Passages classified into the nine employment categories. Open any clause in the source text."
      />
      {data.legacy && (
        <Alert kind="warn">
          These clauses were classified by the earlier contract model (labels
          marked “legacy”). Re-analyse the document from the Overview tab to use
          the nine employment categories.
        </Alert>
      )}
      {data.clauses.length === 0 && unclassified.length === 0 ? (
        <Empty
          flat
          title={data.analysed ? "No clauses detected" : "Not analysed yet"}
        >
          {data.analysed ? (
            "The classifier found no passages above its confidence threshold."
          ) : (
            <>
              Run the analysis from the{" "}
              <Link to={`/documents/${id}/analysis`}>Analysis details tab</Link>
              .
            </>
          )}
        </Empty>
      ) : (
        <>
          <nav className="cat-nav" aria-label="Clause categories">
            {order.map((t) => (
              <a key={t} href={`#${anchor(t)}`} className="cat-link">
                {t} <b>{data.counts[t] || 0}</b>
              </a>
            ))}
            {unclassified.length > 0 && (
              <a href="#c-unclassified" className="cat-link">
                Unclassified <b>{data.unclassified_count}</b>
              </a>
            )}
          </nav>
          {order
            .filter((t) => data.grouped[t])
            .map((t) => (
              <section key={t} className="clause-group" id={anchor(t)}>
                <div className="cat-head">
                  <ClauseBadge
                    type={t}
                    legacy={data.grouped[t][0]?.is_legacy}
                  />
                  <span className="count">{data.grouped[t].length} found</span>
                </div>
                {data.grouped[t].map((c) => (
                  <ClauseCard key={c.clause_id} c={c} />
                ))}
              </section>
            ))}
          {CLAUSE_ORDER.filter((t) => !data.grouped[t]).length > 0 &&
            data.clauses.length > 0 &&
            !data.legacy && (
              <p className="muted small">
                No clause detected for:{" "}
                {CLAUSE_ORDER.filter((t) => !data.grouped[t]).join(", ")}.
              </p>
            )}
          {unclassified.length > 0 && (
            <section className="clause-group" id="c-unclassified">
              <div className="cat-head">
                <ClauseBadge type={null} />
                <span className="count">
                  {data.unclassified_count} passage(s) below the{" "}
                  {pct(data.min_confidence ?? 0)} confidence threshold
                </span>
              </div>
              <p className="muted small">
                These passages were not forced into a category. They may be
                boilerplate, mixed-topic text, or topics outside the nine
                categories. The best guess is shown for review only.
              </p>
              {unclassified.map((u) => (
                <article key={`${u.start}-${u.end}`} className="clause">
                  <p>{u.text}</p>
                  <div className="clause-meta">
                    <span className="where">
                      <MapPin size={13} aria-hidden />
                      {u.location}
                    </span>
                    <span className="alt-list">
                      Best guess: {u.best_guess} ({pct(u.confidence)})
                    </span>
                    <Link
                      className="btn btn-sm btn-ghost"
                      to={`?start=${u.start}&end=${u.end}`}
                    >
                      <LocateFixed size={14} aria-hidden />
                      View in source text
                    </Link>
                  </div>
                </article>
              ))}
            </section>
          )}
        </>
      )}
    </>
  );
}

function ClauseCard({ c }) {
  const alts = (c.probabilities?.top || [])
    .slice(1)
    .filter((t) => t.probability >= 0.05);
  const ex = c.extracted || {};
  const facts = [
    ...(ex.durations || []).map((d) => [`d${d.start}`, d.text]),
    ...(ex.amounts || []).map((a) => [`a${a.start}`, a.value]),
  ];
  return (
    <article className="clause">
      <p>{c.content}</p>
      {facts.length > 0 && (
        <div className="chips mt" aria-label="Values found">
          {facts.map(([k, v]) => (
            <span key={k} className="chip">
              {v}
            </span>
          ))}
        </div>
      )}
      <div className="clause-meta">
        <span className="where">
          <MapPin size={13} aria-hidden />
          {c.location}
        </span>
        <span className="conf">
          Confidence <span className="num">{pct(c.confidence_score)}</span>
          <span className="meter" aria-hidden>
            <i style={{ width: pct(c.confidence_score) }} />
          </span>
        </span>
        {c.needs_review && (
          <span
            className="review-flag"
            title="The top two categories were close; check the label"
          >
            <AlertTriangle size={13} aria-hidden /> Needs review
          </span>
        )}
        {alts.length > 0 && (
          <span className="alt-list">
            Also possible:{" "}
            {alts.map((t) => `${t.label} ${pct(t.probability)}`).join(", ")}
          </span>
        )}
        <Link
          className="btn btn-sm btn-ghost"
          to={`?start=${c.start_char}&end=${c.end_char}`}
        >
          <LocateFixed size={14} aria-hidden />
          View in source text
        </Link>
      </div>
      {c.legal_references?.length > 0 && (
        <ul className="ref-list" aria-label="Possibly relevant provisions">
          {c.legal_references.map((r) => (
            <li key={r.provision_key}>
              <Landmark size={12} aria-hidden />{" "}
              <Link to={`../legal#ref-${r.provision_key}`} relative="path">
                {r.provision_key}
              </Link>{" "}
              {r.heading ? `— ${r.heading}` : ""}
              {r.text_status !== "short_attributed_excerpt"
                ? " (text not in corpus)"
                : ""}
            </li>
          ))}
        </ul>
      )}
    </article>
  );
}
