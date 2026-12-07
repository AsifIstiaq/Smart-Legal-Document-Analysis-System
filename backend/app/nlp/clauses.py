"""
Clause pipeline for employment documents (sits on top of the structural segmenter, which is unchanged so that
comparison and search behave exactly as before):

    cleaned text -> segment() (paragraphs / numbered items / long-paragraph sentences, with offsets)
                 -> drop letter boilerplate (salutation, subject line, sign-off, signature block)
                 -> classify each unit; if a multi-sentence unit mixes topics, classify its sentences separately
                 -> label (one of nine) or UNCLASSIFIED below the confidence threshold

Offsets always point into DocumentText.cleaned_text; the clause text is the exact source substring (never rewritten).
"""
import re
from dataclasses import dataclass, field

from app.domain import DOCUMENT_CATEGORIES
from app.nlp.segmenter import _split_long, segment

BOILERPLATE = [
    ("salutation", re.compile(r"^\s*(?:dear\s+(?:sir|madam|mr|mrs|ms|miss|candidate|colleague|employee|[A-Z])|to\s*,?$|to whom it may concern)", re.I), 120),
    ("subject_line", re.compile(r"^\s*(?:subject|sub|re)\s*[:\-]", re.I), 160),
    ("reference_line", re.compile(r"^\s*(?:ref(?:erence)?\.?\s*(?:no\.?)?|memo\s*no\.?|date)\s*[:\-]", re.I), 120),
    ("sign_off", re.compile(r"^\s*(?:yours\s+(?:sincerely|faithfully|truly)|sincerely|best\s+regards|regards|thanking\s+you|with\s+best\s+wishes)\b", re.I), 160),
    ("signature_block", re.compile(r"^\s*(?:authori[sz]ed\s+signatory|signature|signed\s*(?:by)?\s*:|name\s*:|designation\s*:|witness|for\s+and\s+on\s+behalf\s+of|"
                                   r"accepted\s+(?:and\s+agreed\s+)?by|employee'?s?\s+signature|cc\s*:|enclosures?\s*:|encl\.)", re.I), 200),
    ("banner", re.compile(r"^\s*\[(?:synthetic|fictional)", re.I), 200),
]


def boilerplate_kind(text):
    for kind, rx, maxlen in BOILERPLATE:
        if len(text) <= maxlen and rx.search(text):
            return kind
    return None


@dataclass
class ClauseUnit:
    index: int
    text: str
    start: int
    end: int
    location: str
    split_from_paragraph: bool = False
    prediction: dict = field(default_factory=dict)

    @property
    def label(self):
        return self.prediction.get("label")


def _sentence_pieces(cleaned, u):
    pieces = _split_long(cleaned[u.start:u.end], u.start)
    return [(t, a, e) for t, a, e in pieces if len(t) >= 25]


def clause_units(cleaned, classifier, min_confidence, max_units=None):
    """-> (classified units, skipped boilerplate [{kind,text,start,end}], truncated: bool)."""
    units = segment(cleaned)
    truncated = bool(max_units and len(units) > max_units)
    if truncated:
        units = units[:max_units]
    skipped, body = [], []
    for u in units:
        k = boilerplate_kind(u.text)
        if k:
            skipped.append({"kind": k, "text": u.text, "start": u.start, "end": u.end})
        else:
            body.append(u)
    preds = classifier.predict([u.text for u in body], min_confidence=min_confidence)
    out = []
    for u, p in zip(body, preds):
        pieces = _sentence_pieces(cleaned, u)
        if len(pieces) >= 2:
            sp = classifier.predict([t for t, _, _ in pieces], min_confidence=min_confidence)
            labels = {x["label"] for x in sp if x["label"]}
            # split when the sentences carry different topics (annotation guideline 6: split at sentence boundaries)
            if len(labels) >= 2:
                for (t, a, e), q in zip(pieces, sp):
                    out.append(ClauseUnit(len(out), t, a, e, u.location, True, q))
                continue
        out.append(ClauseUnit(len(out), u.text, u.start, u.end, u.location, False, p))
    return out, skipped, truncated


# ----------------------------------------------------------------------------------------------- document category
CATEGORY_RULES = [
    ("resignation_letter", r"\b(?:letter of resignation|resignation letter|i hereby (?:tender|submit|give).{0,40}resignation|please accept (?:this letter as )?my (?:formal )?resignation|resignation from (?:the )?(?:post|position|service|job))"),
    ("termination_letter", r"\b(?:termination letter|letter of termination|notice of termination|your (?:employment|services?) (?:with .{0,60})?(?:is|are|stands?|shall stand) (?:hereby )?terminated|discharge from service|dismissal letter)"),
    ("probation_agreement", r"\b(?:probation(?:ary)? (?:agreement|letter|extension|confirmation)|extension of probation|confirmation of (?:employment|service))\b"),
    ("appointment_letter", r"\b(?:appointment letter|letter of appointment|offer of appointment|we are pleased to (?:appoint|offer)|you (?:are|have been) (?:hereby )?appointed)"),
    ("employment_agreement", r"\b(?:employment (?:agreement|contract)|contract of employment|service agreement|this agreement is made)\b"),
    ("leave_working_hour_policy", r"\b(?:leave (?:policy|rules)|attendance (?:and|&) leave|working hours? policy|holiday policy)\b"),
    ("salary_compensation_policy", r"\b(?:salary|compensation|pay|remuneration|wage|benefits?) (?:policy|structure|scale)\b"),
]


def detect_category(cleaned):
    """Rule-based guess. The title / subject line is checked first, then the opening text, each in CATEGORY_RULES priority order
    (resignation and termination before appointment, because those letters often cite the earlier appointment letter).
    -> (category or None, matched phrase or None)."""
    lines = [ln.strip() for ln in cleaned[:3000].split("\n") if ln.strip() and boilerplate_kind(ln.strip()) != "banner"]
    title = " ".join(lines[:3] + [ln for ln in lines[:15] if re.match(r"(?i)(?:subject|sub|re)\s*[:\-]", ln)]).lower()
    head = re.sub(r"\s+", " ", " ".join(lines)).lower()
    for region in (title, head):
        for cat, pat in CATEGORY_RULES:
            m = re.search(pat, region)
            if m:
                assert cat in DOCUMENT_CATEGORIES
                return cat, m.group(0)
    return None, None
