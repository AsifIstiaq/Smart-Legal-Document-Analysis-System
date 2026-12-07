import { useState } from "react";
import { Link, useOutletContext, useParams } from "react-router-dom";
import { RefreshCw, ScanText } from "lucide-react";
import { DocsAPI, MiscAPI, errMsg } from "../services/api";
import useAsync from "../hooks/useAsync";
import { useToast } from "../context/ToastContext";
import {
  Alert,
  ClauseBadge,
  Empty,
  ErrorBox,
  PanelHead,
  Spinner,
} from "../components/ui";
import {
  CLAUSE_ORDER,
  DOCUMENT_CATEGORIES,
  FINDING_TYPES,
  fmtDate,
  pct,
} from "../utils/format";

const FACTS = [
  ["amounts", "Amounts"],
  ["durations", "Time periods"],
  ["dates", "Dates"],
  ["percentages", "Percentages"],
];

/** "Analysis details" tab. */
export default function DocumentAnalysis() {
  const { id } = useParams();
  const toast = useToast();
  const { reloadDoc } = useOutletContext();
  const doc = useAsync(() => DocsAPI.get(id), [id]);
  const an = useAsync(
    () =>
      DocsAPI.analysis(id).catch((e) =>
        e.response?.status === 404 ? null : Promise.reject(e),
      ),
    [id],
  );
  const model = useAsync(() => MiscAPI.modelInfo().catch(() => null), []);
  const [busy, setBusy] = useState(false),
    [len, setLen] = useState("medium"),
    [showModel, setShowModel] = useState(false);

  const run = async () => {
    setBusy(true);
    try {
      await DocsAPI.analyze(id, len);
      toast.success("Analysis complete and saved");
      an.reload();
      doc.reload();
      reloadDoc();
    } catch (e) {
      toast.error(errMsg(e));
    } finally {
      setBusy(false);
    }
  };
  if (doc.loading || an.loading) return <Spinner />;
  if (doc.error) return <ErrorBox message={doc.error} />;
  if (an.error) return <ErrorBox message={an.error} onRetry={an.reload} />;
  const d = doc.data.document,
    a = an.data?.analysis;
  const failed = d.processing_status === "failed";
  return (
    <>
      <PanelHead
        title="Analysis details"
        description="Employment terms, clause counts, parties, keywords and key figures found by the local NLP pipeline."
        actions={
          !failed && (
            <>
              <select
                value={len}
                onChange={(e) => setLen(e.target.value)}
                aria-label="Summary length"
              >
                <option value="short">Short summary</option>
                <option value="medium">Medium summary</option>
                <option value="long">Long summary</option>
              </select>
              <button className="btn btn-primary" disabled={busy} onClick={run}>
                {a ? (
                  <RefreshCw size={16} aria-hidden />
                ) : (
                  <ScanText size={16} aria-hidden />
                )}
                {busy ? "Analysing…" : a ? "Re-run analysis" : "Run analysis"}
              </button>
            </>
          )
        }
      />
      {busy && (
        <Alert kind="info">
          <span className="spinner" /> Running the offline NLP/ML pipeline…
        </Alert>
      )}
      {failed ? (
        <Alert kind="error">{d.error_message}</Alert>
      ) : !a ? (
        <Empty flat title="Not analysed yet">
          Click “Run analysis” to extract clauses, parties and a summary.
        </Empty>
      ) : (
        <>
          <dl className="kv">
            <dt>Generated</dt>
            <dd>{fmtDate(a.generated_date)}</dd>
            <dt>Document type</dt>
            <dd>
              {DOCUMENT_CATEGORIES[a.stats?.category?.category] ||
                "Not determined"}
              {a.stats?.category?.evidence && (
                <span className="muted small">
                  &nbsp;(matched “{a.stats.category.evidence}”)
                </span>
              )}
            </dd>
            <dt>Passages examined</dt>
            <dd className="num">
              {a.stats?.units_analysed}
              {a.stats?.boilerplate_skipped > 0 && (
                <span className="muted small">
                  &nbsp;+ {a.stats.boilerplate_skipped} letter boilerplate lines
                  skipped
                </span>
              )}
            </dd>
            <dt>Confidence threshold</dt>
            <dd className="num">{pct(a.stats?.min_confidence ?? 0)}</dd>
            {a.stats?.unclassified_count != null && (
              <>
                <dt>Unclassified</dt>
                <dd className="num">
                  {a.stats.unclassified_count} passage(s) below the threshold
                </dd>
              </>
            )}
            {a.stats?.needs_review != null && (
              <>
                <dt>Needs review</dt>
                <dd className="num">
                  {a.stats.needs_review} clause(s) with a close second category
                </dd>
              </>
            )}
          </dl>
          {a.stats?.truncated && (
            <Alert kind="warn">
              Only the first {a.stats.max_units} passages of this long document
              were analysed.
            </Alert>
          )}

          <section className="sec">
            <h3>Employment terms</h3>
            <p className="hint">
              Values stated in the document, each linked to the passage it was
              read from. They are not checked for correctness.
            </p>
            <EmploymentTerms t={a.employment_terms} />
          </section>

          {a.legal_summary?.status === "ok" && (
            <section className="sec">
              <h3>
                Labour-law review
                <Link className="btn btn-sm" to={`/documents/${id}/legal`}>
                  Open labour-law tab
                </Link>
              </h3>
              <ul className="list">
                {Object.entries(a.legal_summary.findings_by_type || {}).map(
                  ([k, v]) => (
                    <li key={k}>
                      <span>{FINDING_TYPES[k]?.label || k}</span>
                      <strong className="num">{v}</strong>
                    </li>
                  ),
                )}
                <li>
                  <span>Provisions linked</span>
                  <strong className="num">
                    {a.legal_summary.provisions_linked}
                  </strong>
                </li>
              </ul>
            </section>
          )}

          <section className="sec">
            <h3>Parties</h3>
            {a.parties?.length ? (
              <ul className="list">
                {a.parties.map((p, i) => (
                  <li key={i}>
                    <strong>{p.name}</strong>
                    <span className="tag">{p.role}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted mt">
                No parties were confidently identified.
              </p>
            )}
          </section>

          <section className="sec">
            <h3>Keywords</h3>
            <div className="chips mt">
              {(a.keywords || []).map((k) => (
                <span key={k.keyword} className="chip">
                  {k.keyword} <small>×{k.count}</small>
                </span>
              ))}
            </div>
          </section>

          <section className="sec">
            <h3>
              Clauses found
              <Link className="btn btn-sm" to={`/documents/${id}/clauses`}>
                View all clauses
              </Link>
            </h3>
            <ul className="list">
              {CLAUSE_ORDER.map((t) => (
                <li key={t}>
                  <ClauseBadge type={t} />
                  <strong className="num">
                    {a.stats?.clause_counts?.[t] || 0}
                  </strong>
                </li>
              ))}
            </ul>
          </section>

          <section className="sec">
            <h3>
              Summary
              <Link className="btn btn-sm" to={`/documents/${id}/summary`}>
                Open summary tools
              </Link>
            </h3>
            <p className="summary-text mt">
              {a.summary || "No summary could be generated."}
            </p>
          </section>

          <section className="sec">
            <h3>Key contractual information</h3>
            <p className="hint">
              Pulled by pattern matching; each value is shown with its source
              sentence.
            </p>
            {FACTS.map(
              ([k, label]) =>
                a.key_info?.[k]?.length > 0 && (
                  <div key={k} className="fact-block">
                    <h4>{label}</h4>
                    <ul className="list">
                      {a.key_info[k].map((f, i) => (
                        <li key={i}>
                          <strong>{f.value}</strong>
                          <span className="ctx">{f.context}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ),
            )}
            {!FACTS.some(([k]) => a.key_info?.[k]?.length) && (
              <p className="muted">None found.</p>
            )}
          </section>
        </>
      )}
    </>
  );
}

const src = (x) =>
  x?.source ? `?start=${x.source.start}&end=${x.source.end}` : null;
function Term({ label, value, x }) {
  return (
    <tr>
      <td>{label}</td>
      <td>{value}</td>
      <td>
        {src(x) && (
          <Link className="btn btn-sm btn-ghost" to={src(x)}>
            Source
          </Link>
        )}
      </td>
    </tr>
  );
}
function EmploymentTerms({ t }) {
  if (!t || Object.keys(t).length === 0)
    return <p className="muted">No employment terms were extracted.</p>;
  return (
    <div className="table-wrap">
      <table className="terms">
        <tbody>
          {t.designation && (
            <Term
              label="Designation"
              value={t.designation.value}
              x={t.designation}
            />
          )}
          {t.employment_type && (
            <Term
              label="Employment type"
              value={t.employment_type.value.join(", ")}
              x={{ source: t.employment_type.sources[0] }}
            />
          )}
          {(t.salary_amounts || []).map((m, i) => (
            <Term
              key={`s${i}`}
              label={i ? "" : "Amounts (pay)"}
              value={m.value}
              x={m}
            />
          ))}
          {t.time_range && (
            <Term
              label="Working time"
              value={`${t.time_range.value}${t.working_days ? `, ${t.working_days.value}` : ""}`}
              x={t.time_range}
            />
          )}
          {t.hours_per_day && (
            <Term
              label="Hours per day"
              value={t.hours_per_day.text}
              x={t.hours_per_day}
            />
          )}
          {t.hours_per_week && (
            <Term
              label="Hours per week"
              value={t.hours_per_week.text}
              x={t.hours_per_week}
            />
          )}
          {(t.leave_entitlements || []).map((e, i) => (
            <Term
              key={`l${i}`}
              label={i ? "" : "Leave"}
              value={`${e.value} — ${e.kind} leave`}
              x={e}
            />
          ))}
          {t.probation_period && (
            <Term
              label="Probation"
              value={`${t.probation_period.text}${t.probation_period.extension_mentioned ? " (extension mentioned)" : ""}`}
              x={t.probation_period}
            />
          )}
          {(t.notice_periods || []).map((n, i) => (
            <Term
              key={`n${i}`}
              label={i ? "" : "Notice"}
              value={`${n.text} — ${n.applies_to?.length ? n.applies_to.join(" / ") : "party not stated"}${n.pay_in_lieu ? ", pay in lieu mentioned" : ""}`}
              x={n}
            />
          ))}
        </tbody>
      </table>
    </div>
  );
}
