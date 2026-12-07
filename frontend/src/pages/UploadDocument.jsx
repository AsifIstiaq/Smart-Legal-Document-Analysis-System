import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { FileText, Lock, UploadCloud, X } from "lucide-react";
import { DocsAPI, errMsg } from "../services/api";
import { useToast } from "../context/ToastContext";
import { Alert, PageHeader } from "../components/ui";
import { DOCUMENT_CATEGORIES, fmtSize } from "../utils/format";

const MAX_MB = 10;
export default function UploadDocument() {
  const nav = useNavigate(),
    toast = useToast(),
    inp = useRef();
  const [file, setFile] = useState(null),
    [title, setTitle] = useState(""),
    [analyze, setAnalyze] = useState(true);
  const [category, setCategory] = useState(""),
    [note, setNote] = useState("");
  const [prog, setProg] = useState(0),
    [phase, setPhase] = useState("idle"),
    [err, setErr] = useState(""),
    [drag, setDrag] = useState(false);

  const pick = (f) => {
    setErr("");
    if (!f) return;
    const ext = f.name.split(".").pop().toLowerCase();
    if (!["pdf", "docx"].includes(ext))
      return setErr("Only PDF and DOCX files are supported.");
    if (f.size > MAX_MB * 1024 * 1024)
      return setErr(`File is larger than ${MAX_MB} MB.`);
    if (f.size === 0) return setErr("That file is empty.");
    setFile(f);
  };
  const submit = async (e) => {
    e.preventDefault();
    if (!file) return setErr("Choose a PDF or DOCX file first.");
    setErr("");
    setPhase("uploading");
    setProg(0);
    try {
      const r = await DocsAPI.upload(
        file,
        title.trim(),
        analyze,
        (p) => {
          setProg(p);
          if (p === 100) setPhase(analyze ? "processing" : "extracting");
        },
        { document_category: category, source_note: note.trim() },
      );
      const d = r.document;
      if (d.processing_status === "failed") {
        toast.error(`Uploaded, but processing failed: ${d.error_message}`);
        nav("/documents");
      } else if (r.analysis_error) {
        toast.error(`Text extracted, but analysis failed: ${r.analysis_error}`);
        nav(`/documents/${d.document_id}`);
      } else {
        toast.success(
          analyze ? "Uploaded and analysed" : "Uploaded; text extracted",
        );
        nav(`/documents/${d.document_id}${analyze ? "/analysis" : ""}`);
      }
    } catch (x) {
      setErr(errMsg(x));
      setPhase("idle");
    }
  };
  const busy = phase !== "idle";
  const msg = {
    uploading: `Uploading… ${prog}%`,
    extracting: "Extracting and cleaning text…",
    processing:
      "Extracting text, classifying clauses and summarising (offline)…",
  }[phase];
  return (
    <>
      <PageHeader
        title="Upload Document"
        subtitle="Add employment documents (appointment letters, agreements, policies…) or other contracts to your private workspace."
      />
      <form className="card narrow" onSubmit={submit}>
        {err && (
          <Alert kind="error" role="alert">
            {err}
          </Alert>
        )}
        <div
          className={`dropzone ${drag ? "drag" : ""} ${busy ? "busy" : ""}`}
          onClick={() => !busy && inp.current.click()}
          onDragOver={(e) => {
            e.preventDefault();
            setDrag(true);
          }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDrag(false);
            !busy && pick(e.dataTransfer.files[0]);
          }}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => e.key === "Enter" && inp.current.click()}
        >
          <input
            ref={inp}
            type="file"
            hidden
            accept=".pdf,.docx"
            onChange={(e) => pick(e.target.files[0])}
          />
          <span className="dz-ico">
            <UploadCloud size={24} aria-hidden />
          </span>
          <strong>Drag and drop a file here</strong>
          <div className="muted">
            Supported formats: PDF and DOCX, up to {MAX_MB} MB.
          </div>
          <span className="btn">Browse files</span>
        </div>
        {file && (
          <ul className="file-list" aria-label="Selected file">
            <li>
              <span className="doc-ico">
                <FileText size={16} aria-hidden />
              </span>
              <span className="fname">{file.name}</span>
              <span className="fsize">{fmtSize(file.size)}</span>
              <button
                type="button"
                className="icon-btn"
                disabled={busy}
                onClick={() => {
                  setFile(null);
                  if (inp.current) inp.current.value = "";
                }}
                aria-label="Remove selected file"
                title="Remove"
              >
                <X size={16} />
              </button>
            </li>
          </ul>
        )}
        <label>
          Title (optional)
          <input
            value={title}
            maxLength={255}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Defaults to the file name"
            disabled={busy}
          />
        </label>
        <label>
          Document type
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            disabled={busy}
          >
            <option value="">Detect automatically</option>
            {Object.entries(DOCUMENT_CATEGORIES).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <label>
          Source note (optional)
          <input
            value={note}
            maxLength={500}
            onChange={(e) => setNote(e.target.value)}
            placeholder="e.g. Offer letter received March 2026 (stored with the document)"
            disabled={busy}
          />
        </label>
        <label className="check">
          <input
            type="checkbox"
            checked={analyze}
            onChange={(e) => setAnalyze(e.target.checked)}
            disabled={busy}
          />{" "}
          Analyse immediately (clauses, employment terms, labour-law references,
          summary)
        </label>
        {busy && (
          <div className="progress-box">
            <div className="progress">
              <div
                className="progress-bar"
                style={{ width: `${phase === "uploading" ? prog : 100}%` }}
              />
            </div>
            <div className="spinner-wrap">
              <span className="spinner" /> {msg}
            </div>
          </div>
        )}
        <div className="form-actions">
          <button className="btn btn-primary" disabled={busy || !file}>
            {busy ? "Working…" : "Upload"}
          </button>
          <Link to="/documents" className="btn">
            Cancel
          </Link>
        </div>
        <div className="upload-notes">
          <Lock size={14} aria-hidden />
          <span>
            The file is stored on this machine only and is processed locally.
          </span>
        </div>
      </form>
    </>
  );
}
