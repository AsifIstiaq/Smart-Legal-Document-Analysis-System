"""
Labour-law review aid: links classified clauses to corpus provisions and produces items FOR HUMAN REVIEW.

Ground rules (enforced here and tested in tests/test_legal.py):
  * Only provisions present in the supplied corpus are cited; every citation carries its source, section and version.
  * A numeric comparison is made ONLY against a captured statutory excerpt (text_status == short_attributed_excerpt).
    Where the corpus holds only a heading or a summarised note, the result is "could_not_verify", never a violation.
  * Missing information ("no working-hours clause was found") is reported separately from potential inconsistencies.
  * Nothing here states that a document or clause is compliant or non-compliant. Applicability (definition of "worker",
    establishment scope, exclusions, amendments) cannot be determined from the corpus and is always reported as unknown.
"""
import re

from app.domain import DOCUMENT_CATEGORIES, EXPECTED_TOPICS

DISCLAIMER = ("Analytical aid only, not legal advice. The supplied legal corpus is partial (headings and a few short excerpts from an "
              "unofficial translation); every reference must be verified against the official text on bdlaws.minlaw.gov.bd and "
              "reviewed by a qualified professional.")
MANAGERIAL = re.compile(r"\b(manager|head of|director|chief|general manager|managing|supervisor|superintendent|vice president|\bvp\b|ceo|cfo|coo)\b", re.I)
EPZ = re.compile(r"\b(?:export processing zone|EPZ|economic zone)\b", re.I)
MATERNITY = re.compile(r"\bmaternity\b", re.I)
EXTENSION = re.compile(r"\bextend|\bextension", re.I)
DISMISSAL = re.compile(r"\b(?:misconduct|dismiss\w*|disciplinary|show[- ]cause|inquiry)\b", re.I)
OVERTIME = re.compile(r"\bovertime\b", re.I)
PAY_TIMING = re.compile(r"\b(?:paid|payable|disbursed)\b.{0,40}\b(?:by|before|within|on or before)\b.{0,30}\b(?:day|month|working day)\b", re.I)


def _f(ftype, severity, topic, title, message, clause=None, provision=None, certainty="low", **evidence):
    ev = dict(evidence)
    if clause:
        ev.update({"clause_text": clause["text"], "start": clause["start"], "end": clause["end"], "clause_index": clause["index"]})
    return {"finding_type": ftype, "severity": severity, "topic": topic, "title": title, "message": message,
            "provision_key": provision.key if provision else None, "certainty": certainty, "evidence": ev or None,
            "clause_index": clause["index"] if clause else None}


def _cite(p):
    return "%s (%s)" % (p.short_title, "excerpt captured, unofficial translation" if p.has_excerpt else "text not captured in corpus")


def analyse(clauses, category, corpus, full_text=""):
    """clauses: [{index, label, text, start, end, confidence, extracted}] (classified clauses only).
    -> {references: [...], findings: [...], applicability: [...], summary: {...}}"""
    refs, findings, cant_verify = [], [], {}

    # ---- 1. clause -> provision links
    for c in clauses:
        for p, score, why in corpus.link_clause(c["label"], c["text"]):
            refs.append({"clause_index": c["index"], "clause_label": c["label"], "clause_start": c["start"], "clause_end": c["end"],
                         "provision_key": p.key, "legal_document": p.legal_document, "section": p.section,
                         "heading": ("%s / %s" % (p.heading_en, p.heading_bn)) if p.heading_bn else p.heading_en,
                         "source_url": p.source_url, "text_status": p.text_status, "verification_required": p.verification_required,
                         "corpus_version": corpus.version, "relevance_score": score,
                         "relevance_reason": "Potentially relevant because %s. %s" % (why, "A short excerpt is available." if p.has_excerpt
                                                                                    else "The provision text itself is not in the supplied corpus.")})
            if not p.has_excerpt:
                cant_verify.setdefault(p.key, (p, c))

    # s.26 is headed "other than by dismissal": say so when a misconduct / dismissal clause is linked to it
    for r in refs:
        c = next(c for c in clauses if c["index"] == r["clause_index"])
        if r["provision_key"] == "BLA2006-s26" and DISMISSAL.search(c["text"]):
            r["relevance_reason"] += (" Note: this record's heading covers termination OTHER THAN by dismissal; the clause concerns "
                                      "misconduct/dismissal, and provisions on dismissal are not in the supplied corpus.")
    for c in clauses:
        if c["label"] == "Termination" and DISMISSAL.search(c["text"]):
            findings.append(_f("could_not_verify", "info", "Termination", "Misconduct / dismissal terms could not be checked",
                "The clause deals with dismissal or misconduct. The supplied corpus does not contain the Labour Act provisions on misconduct, "
                "dismissal or disciplinary procedure, so the grounds and procedure in this clause could not be checked.", c, None, "low"))
            break

    # ---- 2. comparisons against CAPTURED excerpts only
    s48 = corpus.get("BLA2006-s4-8"); s4 = corpus.get("BLA2006-s4"); s27 = corpus.get("BLA2006-s27"); s26 = corpus.get("BLA2006-s26")
    for c in clauses:
        ex = c.get("extracted") or {}
        if c["label"] == "Probation" and ex.get("durations"):
            d = ex["durations"][0]
            if s48 and s48.has_excerpt and d["months"] > 6:
                findings.append(_f("potential_inconsistency", "review", "Probation", "Probation period longer than the captured excerpt states",
                    "The clause states a probation period of %s (about %g months). The captured excerpt of %s reads: \"%s\". "
                    "Whether that rule applies depends on whether the employee is a 'worker' doing clerical work; the subsection "
                    "number and wording come from an unofficial translation and must be verified." % (d["text"], d["months"], s48.short_title, s48.excerpt),
                    c, s48, "medium", stated_value=d["text"], reference_value="6 months (clerical-nature work, per excerpt)"))
            elif s4 and 3 < d["months"] <= 6:
                findings.append(_f("could_not_verify", "info", "Probation", "Probation period could not be checked for non-clerical roles",
                    "The clause states %s. The corpus record for %s contains only a source summary (not statutory text) reporting 6 months for "
                    "clerical-nature work and 3 months for other workers. The applicable period depends on the role and could not be verified."
                    % (d["text"], s4.short_title), c, s4, "low", stated_value=d["text"]))
            if ex.get("extension_mentioned") and s4:
                findings.append(_f("could_not_verify", "info", "Probation", "Probation extension terms could not be verified",
                    "The clause allows the probation to be extended. The corpus mentions a possible extension for some skilled workers only in a "
                    "summarised note (%s); the conditions are not captured." % s4.short_title, c, s4, "low"))
        if c["label"] == "Notice Period" and ex.get("durations"):
            terms = ex.get("notice_terms") or [dict(ex["durations"][0], applies_to=ex.get("applies_to") or [], during_probation=False)]

            def pick(party):
                ts = [t for t in terms if party in (t.get("applies_to") or [])]
                regular = [t for t in ts if not t.get("during_probation")]
                return (regular or ts)[:1]                # the post-probation period is the one the statute excerpt speaks to
            for d in pick("employee"):
                if not (s27 and s27.has_excerpt):
                    break
                when = " (stated for the probation period)" if d.get("during_probation") else ""
                if d["days"] > 60:
                    findings.append(_f("potential_inconsistency", "review", "Notice Period", "Resignation notice longer than the captured excerpt",
                        "The clause requires %s of notice from the employee%s. The captured excerpt of %s reads: \"%s\" A longer period "
                        "required of the worker may be inconsistent; this depends on the employee being a permanent 'worker' under the Act."
                        % (d["text"], when, s27.short_title, s27.excerpt), c, s27, "medium", stated_value=d["text"], reference_value="60 days"))
                elif d["days"] != 60:
                    findings.append(_f("differs_from_reference", "info", "Notice Period", "Resignation notice differs from the captured excerpt",
                        "The clause states %s of notice for resignation%s; the captured excerpt of %s mentions 60 days for a permanent worker. "
                        "A shorter period may be more favourable to the employee and is not necessarily a problem; review."
                        % (d["text"], when, s27.short_title), c, s27, "low", stated_value=d["text"], reference_value="60 days"))
            for d in pick("employer"):
                if s26:
                    findings.append(_f("could_not_verify", "info", "Notice Period", "Employer notice period could not be verified",
                        "The clause states %s of notice by the employer%s. The corpus record for %s only has the opening words of the section "
                        "and a summarised note (not statutory text) about notice periods for permanent workers, so the stated period could not be verified."
                        % (d["text"], " (during probation)" if d.get("during_probation") else "", s26.short_title), c, s26, "low", stated_value=d["text"]))
        if c["label"] == "Working Hours":
            for k, key in (("hours_per_day", "BLA2006-s100"), ("hours_per_week", "BLA2006-s102")):
                p = corpus.get(key)
                if ex.get(k) and p and not p.has_excerpt:
                    findings.append(_f("could_not_verify", "info", "Working Hours", "Stated %s could not be checked" % k.replace("_", " "),
                        "The clause states %s. The text of %s is not in the supplied corpus, so the limit could not be checked." % (ex[k]["text"], p.short_title),
                        c, p, "low", stated_value=ex[k]["text"]))
                    cant_verify.pop(key, None)
        if OVERTIME.search(c["text"]) and corpus.get("BLA2006-s108") and not corpus.get("BLA2006-s108").has_excerpt:
            cant_verify.setdefault("BLA2006-s108", (corpus.get("BLA2006-s108"), c))
        if c["label"] == "Salary & Compensation" and PAY_TIMING.search(c["text"]) and corpus.get("BLA2006-s123"):
            cant_verify.setdefault("BLA2006-s123", (corpus.get("BLA2006-s123"), c))
        if MATERNITY.search(c["text"]) and corpus.get("CONFLICT-2023-AMENDMENT"):
            p = corpus.get("CONFLICT-2023-AMENDMENT")
            findings.append(_f("conflicting_sources", "info", "Leave & Holidays", "Maternity leave: sources in the corpus conflict",
                "The clause mentions maternity leave. The corpus records conflicting reports about a 2023 amendment (%s). The current "
                "entitlement could not be determined from the supplied sources." % p.amendment_info, c, p, "low"))

    # one aggregated "could not verify" item per provision whose text is missing (avoids one item per clause)
    reported = {f["provision_key"] for f in findings}
    for key, (p, c) in cant_verify.items():
        if key not in reported and not p.instrument_level:
            findings.append(_f("could_not_verify", "info", c["label"], "%s: provision text not in corpus" % p.short_title,
                "One or more clauses were linked to %s (%s). Its text was not captured in the supplied corpus, so the clause could not be "
                "checked against it. Verify on the official source." % (p.short_title, p.heading_en), c, p, "low"))

    # ---- 3. missing information (NOT violations)
    present = {c["label"] for c in clauses}
    for topic in EXPECTED_TOPICS.get(category or "", []):
        if topic not in present:
            findings.append(_f("missing_information", "info", topic, "No %s clause found" % topic,
                "No clause about %s was detected in this %s. This is not a legal violation: the information may be in a separate policy, "
                "phrased in a way the classifier did not recognise, or genuinely absent. Check the document." % (topic.lower(), DOCUMENT_CATEGORIES[category].lower())))

    # ---- 4. applicability (always uncertain)
    appl = ["The Bangladesh Labour Act, 2006 applies to 'workers' in covered establishments. The definition of 'worker', the list of "
            "establishments covered and the statutory exclusions are NOT in the supplied corpus, so whether this employee is covered could not be determined.",
            "Amendments: the corpus notes that 2013 and 2018 amendment Acts exist, but section-level amendment status was not captured. Labour Rules "
            "2015 are listed as an instrument only; none of their provisions are in the corpus. Currency of every record is marked 'uncertain'."]
    desig = next((c["extracted"]["designation"]["value"] for c in clauses if (c.get("extracted") or {}).get("designation")), None)
    if desig and MANAGERIAL.search(desig):
        appl.append("The stated designation ('%s') suggests a managerial, supervisory or administrative role. Such staff may fall outside the "
                    "Act's definition of 'worker'; this could not be checked against the corpus." % desig)
    if EPZ.search(full_text or ""):
        appl.append("The document mentions an export processing / economic zone. Establishments there may be governed by separate zone "
                    "labour legislation, which is not in the supplied corpus.")
    if category in (None, "other"):
        appl.append("The document category could not be determined as an employment document; links below may be less relevant.")

    by_type = {}
    for f in findings:
        by_type[f["finding_type"]] = by_type.get(f["finding_type"], 0) + 1
    return {"references": refs, "findings": findings, "applicability": appl,
            "summary": {"corpus_version": corpus.version, "corpus_integrity_ok": corpus.integrity_ok, "references": len(refs),
                        "provisions_linked": len({r["provision_key"] for r in refs}), "findings_by_type": by_type,
                        "topics_without_provisions": {t: m for t, m in corpus.manifest.get("topics_without_provisions", {}).items() if t in present},
                        "disclaimer": DISCLAIMER}}
