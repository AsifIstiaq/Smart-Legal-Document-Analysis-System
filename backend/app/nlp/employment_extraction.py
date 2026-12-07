"""
Rule-based extraction of employment terms from classified clauses.

Every value is returned with the exact substring it came from and its character offsets in the cleaned document text,
so the UI can highlight the source. Nothing is inferred that is not written in the clause; when a value cannot be parsed
it is simply absent.
"""
import re

from app.nlp.info_extraction import MONEY

NUM_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "forty-five": 45, "forty-eight": 48,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "one hundred twenty": 120,
    "one hundred and twenty": 120, "hundred and twenty": 120, "a": 1, "an": 1,
}
_NW = "|".join(sorted((re.escape(k) for k in NUM_WORDS if k not in ("a", "an")), key=len, reverse=True))
_BN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
UNIT_DAYS = {"day": 1, "week": 7, "month": 30, "year": 365}

# "six (6) months", "6 months", "30 days'", "one month", "sixty (60) days", "2 years", "৩ মাস" is NOT handled (English only)
DURATION_RE = re.compile(
    r"\b(?P<num>\d{1,3}|%s|an?)(?:\s*\((?P<paren>\d{1,3})\))?[\s-]*(?:(?:working|calendar|clear|consecutive)\s+)?"
    r"(?P<unit>day|week|month|year)s?(?:'|’)?" % _NW, re.I)
HOURS_RE = re.compile(r"\b(?P<num>\d{1,2}|%s)(?:\s*\((?P<paren>\d{1,2})\))?\s*(?:working\s+)?hours?\b"
                      r"(?P<tail>\s+(?:a|per|in\s+a|each|in\s+any)\s+(?:day|week)|\s+daily|\s+weekly|\s+in\s+a\s+week)?" % _NW, re.I)
TIME_RANGE_RE = re.compile(
    r"\b\d{1,2}(?:[:.]\d{2})?\s*(?:a\.?\s?m\.?|p\.?\s?m\.?)?\s*(?:to|-|–|until|till)\s*\d{1,2}(?:[:.]\d{2})?\s*(?:a\.?\s?m\.?|p\.?\s?m\.?)", re.I)
WEEKDAYS_RE = re.compile(r"\b(?:sunday|monday|tuesday|wednesday|thursday|friday|saturday)\s+(?:to|through|-|–)\s+"
                         r"(?:sunday|monday|tuesday|wednesday|thursday|friday|saturday)\b", re.I)
LEAVE_RE = re.compile(r"(?P<dur>\b(?:\d{1,3}|%s)(?:\s*\(\d{1,3}\))?\s*(?:working\s+)?days?)\s+(?:of\s+)?(?:paid\s+|full[- ]pay\s+)?"
                      r"(?P<kind>casual|sick|annual|earned|festival|maternity|paternity|medical|privilege)\s+(?:leave|holidays?)" % _NW, re.I)
LEAVE_KIND_RE = re.compile(r"\b(casual|sick|annual|earned|festival|maternity|paternity|medical|privilege|hajj|compensatory)\s+leave\b", re.I)
DESIGNATION_RE = re.compile(r"\b(?:appoint(?:ed)?|employ(?:ed)?|engag(?:ed)?|offer(?:ed)?\s+(?:you\s+)?(?:the\s+)?(?:position|post)\s+of)"
                            r"(?:\s+you)?\s+(?:as|to\s+the\s+(?:post|position)\s+of)\s+(?:an?\s+|the\s+)?"
                            r"(?P<d>[A-Z][\w&/\-]*(?:[ ,]+[A-Z&][\w&/\-]*){0,6})", re.M)
EMP_TYPE_RE = re.compile(r"\b(permanent|fixed[- ]term|contractual|probationary|temporary|seasonal|apprentice|casual|badli|part[- ]time|full[- ]time)\b", re.I)
WHO_RESIGN = re.compile(r"\bresign|\bwish(?:es)? to leave|\bdecide to leave|\bmy resignation|\bleave the company\b", re.I)
WHO_EITHER = re.compile(r"\beither (?:party|side)\b|\bboth parties\b|\bfor either side\b", re.I)
WHO_EMPLOYER = re.compile(r"\b(?:company|employer|management|organisation|organization)\s+(?:may|shall|will|reserves)\b|\bterminat\w*\s+(?:the\s+)?(?:services|employment)\s+of\b", re.I)


def _num(tok, paren=None):
    if paren:
        return int(paren)
    tok = tok.translate(_BN).lower()
    return int(tok) if tok.isdigit() else NUM_WORDS.get(tok)


def durations(text, base=0):
    out = []
    for m in DURATION_RE.finditer(text):
        n = _num(m.group("num"), m.group("paren"))
        if n is None:
            continue
        unit = m.group("unit").lower()
        t = m.group(0).rstrip("'’ ")                       # "30 days'" -> "30 days" (offsets follow the trimmed text)
        out.append({"text": t, "value": n, "unit": unit, "days": n * UNIT_DAYS[unit],
                    "months": round(n * UNIT_DAYS[unit] / 30, 2), "start": base + m.start(), "end": base + m.start() + len(t)})
    return out


def working_hours(text, base=0):
    res = {}
    for m in HOURS_RE.finditer(text):
        n = _num(m.group("num"), m.group("paren"))
        tail = (m.group("tail") or "").lower()
        if n is None or not tail:
            continue
        per = "week" if "week" in tail else "day"
        if per:
            res.setdefault("hours_per_" + per, {"value": n, "text": m.group(0).strip(), "start": base + m.start(), "end": base + m.end()})
    t = TIME_RANGE_RE.search(text)
    if t:
        res["time_range"] = {"value": t.group(0), "start": base + t.start(), "end": base + t.end()}
    w = WEEKDAYS_RE.search(text)
    if w:
        res["working_days"] = {"value": w.group(0), "start": base + w.start(), "end": base + w.end()}
    return res


def notice_parties(text):
    if WHO_EITHER.search(text):
        return ["employee", "employer"]
    who = []
    if WHO_RESIGN.search(text):
        who.append("employee")
    if WHO_EMPLOYER.search(text) and "employee" not in who:
        who.append("employer")
    return who


SENT_SPLIT = re.compile(r"(?<=[.;])\s+(?=[A-Z(])")
DURING_PROBATION = re.compile(r"\b(?:during|within|in)\s+(?:the\s+)?(?:period\s+of\s+)?probation", re.I)


def notice_terms(text, base=0):
    """One entry per sentence that states a period, with the party it applies to read from THAT sentence
    ("During probation, either party ... 30 days. After confirmation, if you wish to resign ... 60 days" -> two terms)."""
    out, pos, whole = [], 0, notice_parties(text)
    for sent in SENT_SPLIT.split(text):
        off = text.index(sent, pos); pos = off + len(sent)
        d = durations(sent, base + off)
        if not d:
            continue
        out.append(dict(d[0], applies_to=notice_parties(sent) or whole, during_probation=bool(DURING_PROBATION.search(sent)),
                        pay_in_lieu=bool(re.search(r"in lieu", sent, re.I))))
    return out


def extract_from_clause(label, text, base=0):
    """Values for one clause (offsets relative to the cleaned document when base = clause start)."""
    v = {}
    if label == "Salary & Compensation":
        v["amounts"] = [{"value": m.group(0).strip(), "start": base + m.start(), "end": base + m.end()} for m in MONEY.finditer(text)]
    elif label == "Working Hours":
        v.update(working_hours(text, base))
    elif label == "Leave & Holidays":
        ents = []
        for m in LEAVE_RE.finditer(text):
            d = durations(m.group("dur"), base + m.start("dur"))
            ents.append({"kind": m.group("kind").lower(), "value": m.group("dur"), "days": d[0]["days"] if d else None,
                         "start": base + m.start(), "end": base + m.end()})
        v["entitlements"] = ents
        v["kinds_mentioned"] = sorted({k.lower() for k in LEAVE_KIND_RE.findall(text)})
    elif label in ("Probation", "Notice Period"):
        v["durations"] = durations(text, base)
        if label == "Notice Period":
            v["applies_to"] = notice_parties(text)
            v["pay_in_lieu"] = bool(re.search(r"in lieu", text, re.I))
            v["notice_terms"] = notice_terms(text, base)
        else:
            v["extension_mentioned"] = bool(re.search(r"\bextend|\bextension", text, re.I))
    elif label == "Employment Terms":
        m = DESIGNATION_RE.search(text)
        if m:
            d = re.sub(r"[ ,]+(?:in|at|with|of|on|for|from)$", "", m.group("d").strip(" ,"))
            v["designation"] = {"value": d, "start": base + m.start("d"), "end": base + m.start("d") + len(d)}
        types = sorted({t.lower().replace(" ", "-") for t in EMP_TYPE_RE.findall(text)})
        if types:
            v["employment_type"] = types
    elif label == "Termination":
        v["grounds_mentioned"] = sorted({g.lower() for g in re.findall(
            r"\b(misconduct|retrenchment|redundancy|dismiss\w*|discharge\w*|medical grounds|ill health|retirement|theft|fraud|absence)\b", text, re.I)})
        v["inquiry_mentioned"] = bool(re.search(r"\binquiry|show[- ]cause|opportunity to (?:be heard|explain)", text, re.I))
    return {k: x for k, x in v.items() if x not in (None, [], {})}


def employment_terms(clauses):
    """clauses: list of dicts {label, text, start, end, clause_index}. -> document-level summary of stated terms (with sources)."""
    out = {}
    for c in clauses:
        ex = c.get("extracted") or {}
        src = {"clause_index": c.get("clause_index"), "start": c["start"], "end": c["end"], "label": c["label"]}
        if c["label"] == "Employment Terms":
            if "designation" in ex and "designation" not in out:
                out["designation"] = dict(ex["designation"], source=src)
            if ex.get("employment_type"):
                out.setdefault("employment_type", {"value": [], "sources": []})
                out["employment_type"]["value"] = sorted(set(out["employment_type"]["value"]) | set(ex["employment_type"]))
                out["employment_type"]["sources"].append(src)
        elif c["label"] == "Salary & Compensation" and ex.get("amounts"):
            out.setdefault("salary_amounts", []).extend(dict(a, source=src) for a in ex["amounts"])
        elif c["label"] == "Working Hours":
            for k in ("hours_per_day", "hours_per_week", "time_range", "working_days"):
                if k in ex and k not in out:
                    out[k] = dict(ex[k], source=src)
        elif c["label"] == "Leave & Holidays":
            for e in ex.get("entitlements", []):
                out.setdefault("leave_entitlements", []).append(dict(e, source=src))
        elif c["label"] == "Probation" and ex.get("durations") and "probation_period" not in out:
            out["probation_period"] = dict(ex["durations"][0], source=src, extension_mentioned=ex.get("extension_mentioned", False))
        elif c["label"] == "Notice Period" and ex.get("durations"):
            for t in ex.get("notice_terms") or [dict(ex["durations"][0], applies_to=ex.get("applies_to", []), during_probation=False,
                                                     pay_in_lieu=ex.get("pay_in_lieu", False))]:
                out.setdefault("notice_periods", []).append(dict(t, source=src))
    return out
