import { useEffect } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ExternalLink, LocateFixed } from "lucide-react";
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
import {
  DOCUMENT_CATEGORIES,
  FINDING_TYPES,
  TEXT_STATUS,
  fmtDate,
} from "../utils/format";

const ORDER = [
  "potential_inconsistency",
  "conflicting_sources",
  "differs_from_reference",
  "could_not_verify",
  "missing_information",
];

/** "Labour law" tab: retrieved provisions of the supplied Bangladesh labour-law corpus, and items for human review. */
export default function DocumentLegal() {
  const { id } = useParams();
  const { hash } = useLocation();
  const { data, loading, error, status, reload } = useAsync(
    () => DocsAPI.legal(id),
    [id],
  );
  useEffect(() => {
    if (!data || !hash) return;
    document
      .getElementById(decodeURIComponent(hash.slice(1)))
      ?.scrollIntoView({ block: "center" });
  }, [data, hash]);
  if (loading) return <Spinner />;
  if (status === 404)
    return (
      <>
        <PanelHead title="Labour law" />
        <Empty flat title="No labour-law analysis yet">
          {error} Run it from the{" "}
          <Link to={`/documents/${id}`}>Overview tab</Link>.
        </Empty>
      </>
    );
  if (error) return <ErrorBox message={error} onRetry={reload} />;
  const L = data.legal,
    s = L.summary;
  if (s.status !== "ok")
    return (
      <>
        <PanelHead title="Labour law" />
        <Alert kind="warn">
          The legal corpus was unavailable when this document was analysed:{" "}
          {s.reason}. Clause analysis was still saved.
        </Alert>
      </>
    );
  const byType = Object.fromEntries(
    ORDER.map((t) => [t, L.findings.filter((f) => f.finding_type === t)]),
  );
  const byProvision = {};
  for (const r of L.references)
    (byProvision[r.provision_key] ||= { ...r, clauses: [] }).clauses.push(r);
  return (
    <>
      <PanelHead
        title="Labour law"
        description="Provisions of the supplied Bangladesh labour-law corpus that may relate to the clauses, and points for human review."
      />
      <dl className="kv">
        <dt>Document type</dt>
        <dd>{DOCUMENT_CATEGORIES[s.document_category] || "Not determined"}</dd>
        <dt>Analysed</dt>
        <dd>{fmtDate(L.generated_date)}</dd>
        <dt>Provisions linked</dt>
        <dd className="num">{s.provisions_linked}</dd>
      </dl>

      <section className="sec">
        <h3>Points for review</h3>
        {L.findings.length === 0 ? (
          <p className="muted mt">No review items were produced.</p>
        ) : (
          ORDER.filter((t) => byType[t].length).map((t) => (
            <div key={t} className="mt">
              <h4>
                {FINDING_TYPES[t].label}{" "}
                <span className="muted small">({byType[t].length})</span>
              </h4>
              <p className="hint small">{FINDING_TYPES[t].help}</p>
              {byType[t].map((f) => (
                <Finding key={f.finding_id} f={f} />
              ))}
            </div>
          ))
        )}
      </section>

      <section className="sec">
        <h3>Possibly relevant provisions</h3>
        <p className="hint">
          Retrieved from the supplied corpus only. Each link says why it was
          made. Verify every provision on the official source.
        </p>
        {Object.keys(byProvision).length === 0 ? (
          <p className="muted">No clause matched a provision in the corpus.</p>
        ) : (
          Object.values(byProvision).map((r) => (
            <article
              key={r.provision_key}
              id={`ref-${r.provision_key}`}
              className="provision"
            >
              <h4>
                {r.legal_document}, section {r.section}
              </h4>
              {r.heading && <div className="small">{r.heading}</div>}
              <div className="finding-meta">
                <span className="tag">{r.provision_key}</span>
                <span>{TEXT_STATUS[r.text_status] || r.text_status}</span>
                {r.verification_required && (
                  <span className="review-flag">Verification required</span>
                )}
                {r.source_url && (
                  <a href={r.source_url} target="_blank" rel="noreferrer">
                    Source <ExternalLink size={12} aria-hidden />
                  </a>
                )}
              </div>
              <ul className="ref-list">
                {r.clauses.map((c) => (
                  <li key={c.reference_id}>
                    <ClauseBadge type={c.clause_label} /> relevance{" "}
                    {c.relevance_score.toFixed(2)}: {c.relevance_reason}{" "}
                    <Link to={`?start=${c.clause_start}&end=${c.clause_end}`}>
                      view clause
                    </Link>
                  </li>
                ))}
              </ul>
            </article>
          ))
        )}
        {Object.keys(s.topics_without_provisions || {}).length > 0 && (
          <Alert kind="info">
            {Object.entries(s.topics_without_provisions).map(([t, m]) => (
              <div key={t}>
                <strong>{t}:</strong> {m}
              </div>
            ))}
          </Alert>
        )}
      </section>
    </>
  );
}

function Finding({ f }) {
  const ev = f.evidence || {};
  return (
    <div className="finding">
      <h4>{f.title}</h4>
      <div className="small">{f.message}</div>
      {ev.clause_text && (
        <blockquote className="quote">{ev.clause_text}</blockquote>
      )}
      <div className="finding-meta">
        <ClauseBadge type={f.topic} />
        {f.provision_key && (
          <Link to={`#ref-${f.provision_key}`}>{f.provision_key}</Link>
        )}
        <span>Certainty: {f.certainty}</span>
        {ev.stated_value && (
          <span>
            Stated: <strong>{ev.stated_value}</strong>
          </span>
        )}
        {ev.reference_value && (
          <span>
            Reference: <strong>{ev.reference_value}</strong>
          </span>
        )}
        {ev.start != null && (
          <Link
            className="btn btn-sm btn-ghost"
            to={`?start=${ev.start}&end=${ev.end}`}
          >
            <LocateFixed size={13} aria-hidden />
            View in source
          </Link>
        )}
      </div>
    </div>
  );
}
