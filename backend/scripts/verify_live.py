"""
Live end-to-end verification against a RUNNING server (spec sections 19/20). Two phases so you can restart the backend in between:

    python -m scripts.verify_live setup  --base http://127.0.0.1:5173     # via the Vite proxy (what the React app uses)
    ... stop and start the Flask server ...
    python -m scripts.verify_live after-restart --base http://127.0.0.1:5173

Besides the HTTP API it queries PostgreSQL directly, to prove the rows really exist.
"""
import argparse, json, os, sys
from pathlib import Path

import psycopg2
import requests

from app.config import BASE_DIR  # noqa: F401  (loads .env)

SAMPLES = Path(__file__).resolve().parents[2] / "sample_documents"
EMAIL, PW = "verify.user@example.com", "VerifyPass123"
STATE = Path(__file__).with_name("_verify_state.json")


def db():
    return psycopg2.connect(dbname=os.getenv("DB_NAME", "legal_analysis_db"), user=os.getenv("DB_USER", "postgres"),
                            password=os.getenv("DB_PASSWORD", ""), host=os.getenv("DB_HOST", "localhost"), port=os.getenv("DB_PORT", "5432"))


def sql(q, args=()):
    with db() as c, c.cursor() as cur:
        cur.execute(q, args); return cur.fetchall()


def check(label, cond, extra=""):
    print(("  PASS  " if cond else "  FAIL  ") + label + (("  -> " + str(extra)) if extra != "" else ""))
    if not cond:
        check.failed += 1
check.failed = 0


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("phase", choices=["setup", "after-restart"]); ap.add_argument("--base", default="http://127.0.0.1:5000")
    a = ap.parse_args(); B = a.base.rstrip("/")
    print("== phase:", a.phase, "| base:", B)
    h = requests.get(B + "/api/health").json(); check("health endpoint ok (offline=%s)" % h.get("offline"), h["status"] == "ok", h["checks"])

    if a.phase == "setup":
        sql("select 1")
        with db() as c, c.cursor() as cur:
            cur.execute("delete from users where email=%s", (EMAIL,))
        r = requests.post(B + "/api/auth/register", json={"name": "Verify User", "email": EMAIL, "password": PW}); check("register -> 201", r.status_code == 201)
        rows = sql("select user_id, name, email, left(password_hash,12), created_at is not null from users where email=%s", (EMAIL,))
        check("user row exists in PostgreSQL users table", len(rows) == 1, rows[0] if rows else None)
        check("password stored hashed (not plaintext)", rows and rows[0][3] != PW[:12])
        r = requests.post(B + "/api/auth/login", json={"email": EMAIL, "password": PW}); check("login -> 200", r.status_code == 200)
        H = {"Authorization": "Bearer " + r.json()["token"]}
        ids = {}
        for fn in ["lease_agreement_v1.docx", "lease_agreement_v2.docx", "service_agreement.pdf"]:
            r = requests.post(B + "/api/documents", headers=H, files={"file": (fn, open(SAMPLES / fn, "rb"))}, data={"analyze": "true"})
            j = r.json(); ids[fn] = j["document"]["document_id"]
            check("upload+analyse %s -> status %s" % (fn, j["document"]["processing_status"]), r.status_code == 201 and j["document"]["processing_status"] == "analyzed",
                  "%d clauses" % j["document"]["clause_count"])
        c = requests.post(B + "/api/comparisons", headers=H, json={"document_a_id": ids["lease_agreement_v1.docx"], "document_b_id": ids["lease_agreement_v2.docx"]})
        cj = c.json()["comparison"]; check("comparison saved", c.status_code == 201, "similarity %s%% counts %s" % (cj["similarity_score"], cj["result"]["counts"]))
        s = requests.post(B + "/api/search", headers=H, json={"query": "What are the termination conditions?"}).json()
        check("search returns grounded passages", s["total"] > 0, s["results"][0]["text"][:70])
        State = {"ids": ids, "comparison_id": cj["comparison_id"], "clause_total": sql("select count(*) from clauses")[0][0]}
        STATE.write_text(json.dumps(State))
        print("\n  Direct SQL snapshot:")
        for t in ["users", "documents", "document_texts", "clauses", "analysis_results", "comparisons", "search_history"]:
            print("   %-18s %s rows" % (t, sql("select count(*) from " + t)[0][0]))
        print("\n  NOW RESTART THE BACKEND and run the 'after-restart' phase.")
    else:
        st = json.loads(STATE.read_text())
        r = requests.post(B + "/api/auth/login", json={"email": EMAIL, "password": PW}); check("login with saved account after restart", r.status_code == 200)
        H = {"Authorization": "Bearer " + r.json()["token"]}
        docs = requests.get(B + "/api/documents", headers=H).json()
        check("uploaded documents still listed", docs["total"] == 3, [d["title"] for d in docs["documents"]])
        d1 = st["ids"]["lease_agreement_v1.docx"]
        cl = requests.get(B + "/api/documents/%d/clauses" % d1, headers=H).json()
        check("clauses persisted", len(cl["clauses"]) > 0, cl["counts"])
        check("summary persisted", bool(requests.get(B + "/api/documents/%d/summary" % d1, headers=H).json()["summary"]["summary"]))
        cmp_ = requests.get(B + "/api/comparisons/%d" % st["comparison_id"], headers=H).json()["comparison"]
        check("comparison persisted", cmp_["result"]["counts"]["modified"] == 3, cmp_["result"]["counts"])
        check("clause rows in DB unchanged", sql("select count(*) from clauses")[0][0] == st["clause_total"])
        check("uploaded file still on disk", all((Path(os.getenv("UPLOAD_FOLDER", BASE_DIR / "uploads")) / p).exists() for (p,) in sql("select file_path from documents")))
        dash = requests.get(B + "/api/dashboard", headers=H).json()["stats"]; print("  dashboard:", dash)
    print("\nRESULT:", "ALL CHECKS PASSED" if not check.failed else "%d CHECK(S) FAILED" % check.failed)
    sys.exit(1 if check.failed else 0)


if __name__ == "__main__":
    main()
