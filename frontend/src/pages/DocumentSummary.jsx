import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { DocsAPI, errMsg } from "../services/api";
import useAsync from "../hooks/useAsync";
import { useToast } from "../context/ToastContext";
import { Alert, Empty, ErrorBox, PanelHead, Spinner } from "../components/ui";
import { fmtDate } from "../utils/format";

/** "Summary" tab. */
export default function DocumentSummary() {
  const { id } = useParams();
  const toast = useToast();
  const { data, loading, error, status, reload } = useAsync(
    () => DocsAPI.summary(id),
    [id],
  );
  const [busy, setBusy] = useState(false);
  const make = async (length) => {
    setBusy(true);
    try {
      await DocsAPI.makeSummary(id, length);
      toast.success(`New ${length} summary saved`);
      reload();
    } catch (e) {
      toast.error(errMsg(e));
    } finally {
      setBusy(false);
    }
  };
  if (loading) return <Spinner />;
  if (error && status !== 404)
    return <ErrorBox message={error} onRetry={reload} />;
  const s = data?.summary;
  return (
    <>
      <PanelHead
        title="Summary"
        description="An extractive summary: every sentence is copied from your document."
        actions={
          <div className="seg">
            {["short", "medium", "long"].map((l) => (
              <button key={l} disabled={busy} onClick={() => make(l)}>
                {busy ? "…" : `Generate ${l}`}
              </button>
            ))}
          </div>
        }
      />
      {!s ? (
        <Empty flat title="No summary yet">
          Analyse the document first from the{" "}
          <Link to={`/documents/${id}/analysis`}>Analysis details tab</Link>, or
          generate one above.
        </Empty>
      ) : (
        <>
          <section className="sec">
            <div className="row gap wrap mb">
              <span className="tag cap">{s.summary_length} summary</span>
              <span className="muted small">
                Saved {fmtDate(s.generated_date)}
              </span>
            </div>
            <p className="summary-text">{s.summary}</p>
          </section>
          <section className="sec">
            <h3>Key sentences</h3>
            <ol className="keylist mt">
              {(s.key_points?.key_sentences || []).map((k, i) => (
                <li key={i}>{k.text} </li>
              ))}
            </ol>
          </section>
          <section className="sec">
            <h3>Contractual conditions & deadlines</h3>
            <div className="mt">
              {s.key_points?.conditions?.length ? (
                <ul>
                  {s.key_points.conditions.map((c, i) => (
                    <li key={i} className="cond">
                      {c}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="muted">
                  No obligation-with-condition sentences identified.
                </p>
              )}
            </div>
          </section>
          {data.history.length > 1 && (
            <section className="sec">
              <h3>Saved versions</h3>
              <ul className="list">
                {data.history.map((h) => (
                  <li key={h.result_id}>
                    <span>{h.summary_length || "—"} summary</span>
                    <span className="muted small">
                      {fmtDate(h.generated_date)}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          )}
          <Alert kind="warn">
            Automated summaries may omit important legal details. Read the full
            document before relying on any summary.
          </Alert>
        </>
      )}
    </>
  );
}
