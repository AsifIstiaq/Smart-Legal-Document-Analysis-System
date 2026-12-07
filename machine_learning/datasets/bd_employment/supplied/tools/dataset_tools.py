#!/usr/bin/env python3
"""Local tooling for the Bangladesh Employment Dataset (stdlib only; pypdf optional).

Commands
  fetch  --registry metadata/source_registry.csv --raw raw/
         Downloads ONLY rows whose auto_download == "yes" (you set that after checking the
         licence/terms yourself). Never bypasses logins/paywalls. Saves under raw/<category>/.
  build  --input <dir of .txt/.pdf> --meta <csv: document_id,document_type,source_type,source_name,
         source_url,jurisdiction,language,publication_date,retrieval_date,licence_status>
         --out processed/
         Segments into clauses, adds WEAK keyword pre-labels (always flagged for human review),
         finds exact + near duplicates, makes a document-level split (near-dup groups stay together),
         writes employment_clauses.csv, employment_documents.jsonl, class_distribution.csv.
"""
import argparse, csv, hashlib, json, os, re, sys, time, urllib.request
from collections import Counter, defaultdict
from datetime import date

LABELS = ["Employment Terms", "Salary & Compensation", "Working Hours", "Leave & Holidays",
          "Probation", "Termination", "Notice Period", "Responsibilities", "Confidentiality"]

# Weak, order-sensitive keyword rules. A pre-label to speed up human annotation, NOT ground truth.
RULES = [
    ("Confidentiality", r"confidential|non-?disclosure|trade secret|proprietary information"),
    ("Probation", r"probation|confirmation of (your )?(employment|service)"),
    ("Notice Period", r"notice period|days'? (written )?notice|notice in lieu|in lieu of notice|months'? notice"),
    ("Termination", r"terminat|dismiss|misconduct|retrench|discharge"),
    ("Leave & Holidays", r"\bleave\b|holiday|vacation|maternity|casual leave|sick leave"),
    ("Working Hours", r"working hours|office hours|overtime|\bshift\b|hours of work|weekly (holiday|rest)"),
    ("Salary & Compensation", r"salary|wage|allowance|bonus|gratuity|provident fund|remuneration|\bbdt\b|\btaka\b|\btk\.?\b"),
    ("Responsibilities", r"report(s|ing)? to|duties|responsib|perform|assigned"),
    ("Employment Terms", r"appoint|designation|position|joining|date of joining|place of (work|posting)|employment"),
]

def weak_label(text):
    t = text.lower()
    for label, pat in RULES:
        if re.search(pat, t):
            return label
    return ""

def read_text(path):
    """Read a file; lines starting with '[SYNTHETIC' (banner) are dropped so they are not treated as clauses."""
    return "\n".join(l for l in _read_raw(path).split("\n") if not l.startswith("[SYNTHETIC"))

def _read_raw(path):
    if path.lower().endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError:
            sys.exit("pip install pypdf  (needed for PDFs)")
        return "\n".join((p.extract_text() or "") for p in PdfReader(path).pages)
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()

def ocr_suspect(text):
    """Cheap extraction-problem flag: high share of odd characters / very short lines."""
    if not text:
        return True
    odd = sum(1 for c in text if ord(c) > 0xF000 or c == "�")
    return odd / max(len(text), 1) > 0.02

def segment(text, min_len=40):
    """Split on blank lines / numbered headings; merge fragments shorter than min_len into the next."""
    parts = re.split(r"\n\s*\n|\n(?=\s*(?:\d+(?:\.\d+)*[.)]|\([a-z0-9]+\)|[A-Z][A-Z &/-]{6,}\n))", text)
    out, buf = [], ""
    for p in parts:
        p = re.sub(r"\s+", " ", p).strip()
        if not p:
            continue
        buf = (buf + " " + p).strip() if buf else p
        if len(buf) >= min_len:
            out.append(buf); buf = ""
    if buf:
        out.append(buf) if not out else out.__setitem__(-1, out[-1] + " " + buf)
    return out

def norm(t):
    return re.sub(r"[^a-z0-9 ]", "", t.lower()).split()

def shingles(t, k=5):
    w = norm(t)
    return {" ".join(w[i:i + k]) for i in range(max(len(w) - k + 1, 1))}

def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0

def dup_groups(docs, thr=0.8):
    """Union-find over documents: exact (hash) or near-duplicate (shingle Jaccard >= thr)."""
    ids = list(docs); parent = {i: i for i in ids}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    sh = {i: shingles(docs[i]) for i in ids}
    pairs = []
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            j = jaccard(sh[ids[a]], sh[ids[b]])
            if j >= thr:
                parent[find(ids[a])] = find(ids[b]); pairs.append((ids[a], ids[b], round(j, 3)))
    groups = defaultdict(list)
    for i in ids:
        groups[find(i)].append(i)
    return {i: find(i) for i in ids}, pairs

def doc_split(group_ids, seed="bd-emp-v1", ratios=(0.7, 0.15, 0.15)):
    """Assign whole duplicate-groups to train/validation/test, deterministically."""
    gs = sorted(set(group_ids), key=lambda g: hashlib.sha1((seed + g).encode()).hexdigest())
    n = len(gs); n_val = max(1, round(n * ratios[1])) if n >= 3 else 0
    n_test = max(1, round(n * ratios[2])) if n >= 3 else 0
    out = {}
    for i, g in enumerate(gs):
        out[g] = "test" if i < n_test else "validation" if i < n_test + n_val else "train"
    return out

FIELDS = ["document_id", "clause_id", "document_type", "clause_label", "clause_text", "source_type",
          "source_name", "source_url", "jurisdiction", "language", "publication_date", "retrieval_date",
          "licence_status", "annotation_notes", "split"]

def cmd_build(a):
    meta = {r["document_id"]: r for r in csv.DictReader(open(a.meta, encoding="utf-8"))}
    texts = {}
    for fn in sorted(os.listdir(a.input)):
        did = os.path.splitext(fn)[0]
        if did in meta:
            texts[did] = read_text(os.path.join(a.input, fn))
    # exact duplicates
    seen, uniq = {}, {}
    for d, t in texts.items():
        h = hashlib.sha256(" ".join(norm(t)).encode()).hexdigest()
        if h in seen:
            print(f"exact duplicate removed: {d} == {seen[h]}"); continue
        seen[h] = d; uniq[d] = t
    grp, pairs = dup_groups(uniq)
    gsplit = doc_split(grp.values())
    os.makedirs(a.out, exist_ok=True)
    rows, jl = [], []
    for d, t in uniq.items():
        m = meta[d]; split = gsplit[grp[d]]
        flag = "possible OCR/extraction problem; " if ocr_suspect(t) else ""
        clauses = []
        for i, c in enumerate(segment(t), 1):
            lab = weak_label(c)
            note = flag + ("WEAK keyword pre-label, needs human review" if lab else "no rule matched; label manually")
            row = {"document_id": d, "clause_id": f"{d}-C{i:03d}", "document_type": m["document_type"],
                   "clause_label": lab, "clause_text": c, "source_type": m["source_type"],
                   "source_name": m["source_name"], "source_url": m["source_url"],
                   "jurisdiction": m["jurisdiction"], "language": m["language"],
                   "publication_date": m["publication_date"], "retrieval_date": m["retrieval_date"],
                   "licence_status": m["licence_status"], "annotation_notes": note, "split": split}
            rows.append(row); clauses.append(row)
        jl.append({"document_id": d, "metadata": {k: m[k] for k in m}, "split": split,
                   "near_duplicate_group": grp[d], "needs_human_review": True, "clauses": clauses})
    with open(os.path.join(a.out, "employment_clauses.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)
    with open(os.path.join(a.out, "employment_documents.jsonl"), "w", encoding="utf-8") as f:
        for r in jl: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    cnt = Counter(r["clause_label"] or "(unlabelled)" for r in rows)
    with open(os.path.join(a.out, "class_distribution.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["label", "clauses", "share"])
        for l in LABELS + (["(unlabelled)"] if "(unlabelled)" in cnt else []):
            w.writerow([l, cnt.get(l, 0), round(cnt.get(l, 0) / max(len(rows), 1), 4)])
    print(f"{len(uniq)} documents, {len(rows)} clauses, near-dup pairs: {pairs}")

def cmd_fetch(a):
    rows = list(csv.DictReader(open(a.registry, encoding="utf-8")))
    for r in rows:
        if r.get("auto_download", "").strip().lower() != "yes":
            continue
        cat = r.get("category_candidate") or "uncategorised"
        os.makedirs(os.path.join(a.raw, cat), exist_ok=True)
        dest = os.path.join(a.raw, cat, r["source_id"] + (".pdf" if r["url"].lower().endswith(".pdf") else ".html"))
        try:
            req = urllib.request.Request(r["url"], headers={"User-Agent": "research-dataset-builder/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as out:
                out.write(resp.read())
            print("saved", dest, "on", date.today().isoformat())
        except Exception as e:
            print("FAILED", r["url"], e)
        time.sleep(2)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("fetch"); f.add_argument("--registry", required=True); f.add_argument("--raw", default="raw")
    b = sp.add_parser("build"); b.add_argument("--input", required=True); b.add_argument("--meta", required=True)
    b.add_argument("--out", default="processed")
    a = ap.parse_args(); {"fetch": cmd_fetch, "build": cmd_build}[a.cmd](a)
