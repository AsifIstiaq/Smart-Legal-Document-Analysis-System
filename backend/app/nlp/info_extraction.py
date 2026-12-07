"""Rule-based extraction of contractual facts: parties, amounts, durations, dates, keywords. Uses spaCy NER as a supplement."""
import re
from collections import Counter

from app.nlp.preprocess import sentences, tokens


def _doc_sents(text):
    from app.nlp.segmenter import doc_sentences
    return doc_sentences(text)

MONEY = re.compile(r"(?:(?:USD|BDT|EUR|GBP|Tk\.?|Taka|US\$|[$£€৳])\s?\d(?:[\d,]*\d)?(?:\.\d+)?|\b\d(?:[\d,]*\d)?(?:\.\d+)?\s?(?:USD|BDT|EUR|GBP|dollars|taka|pounds|euros)\b)", re.I)
NUMWORDS = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|thirty|forty-five|forty|sixty|ninety)"
DURATION = re.compile(r"\b(?:\d+|%s)(?:\s*\(\d+\))?[\s-]*(?:business\s+|calendar\s+|working\s+)?(?:day|week|month|year)s?\b" % NUMWORDS, re.I)
MONTHS = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DATE = re.compile(r"\b(?:%s\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+%s\s+\d{4}|\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})\b" % (MONTHS, MONTHS), re.I)
PERCENT = re.compile(r"\b\d+(?:\.\d+)?\s?%")

OBLIGATION_CUE = re.compile(r"\b(shall|must|will|agrees? to|required to|obliged|responsible for|liable|undertakes?)\b", re.I)
CONDITION_CUE = re.compile(r"\b(if|unless|provided that|subject to|in the event|upon|within|no later than|prior to|notice)\b", re.I)

GENERIC = {"agreement", "party", "shall", "section", "clause", "may", "will", "hereof", "thereof", "herein", "pursuant",
           "provision", "contract", "term", "date", "written", "include", "including", "set", "make", "time", "use"}


def find_facts(text):
    def uniq(seq):
        seen, out = set(), []
        for x in seq:
            k = re.sub(r"\s+", " ", x.strip().lower())
            if k not in seen:
                seen.add(k); out.append(re.sub(r"\s+", " ", x.strip()))
        return out
    return {"amounts": uniq(m.group(0) for m in MONEY.finditer(text)),
            "durations": uniq(m.group(0) for m in DURATION.finditer(text)),
            "dates": uniq(m.group(0) for m in DATE.finditer(text)),
            "percentages": uniq(m.group(0) for m in PERCENT.finditer(text))}


def key_info(text, limit=15):
    """Facts with the sentence they appear in, so each value can be verified against the source."""
    out = {"amounts": [], "durations": [], "dates": [], "percentages": []}
    seen = set()
    for s in _doc_sents(text):
        f = find_facts(s)
        for k in out:
            for v in f[k]:
                if (k, v.lower()) not in seen and len(out[k]) < limit:
                    seen.add((k, v.lower())); out[k].append({"value": v, "context": s[:300]})
    return out


def keywords(text, top=12):
    toks = [t for t in tokens(text) if len(t) > 3 and t not in GENERIC and not t.isdigit() and t not in ("moneytoken", "numtoken")]
    c = Counter(toks)
    return [{"keyword": w, "count": n} for w, n in c.most_common(top) if n > 1] or [{"keyword": w, "count": n} for w, n in c.most_common(top)]


_NLP = None


def _spacy():
    global _NLP
    if _NLP is None:
        try:
            import spacy
            _NLP = spacy.load("en_core_web_sm", disable=["lemmatizer", "textcat"])
        except Exception:
            _NLP = False
    return _NLP or None


DEFINED = re.compile(r"([A-Z][\w&.,'\- ]{2,70}?)\s*\(\s*(?:the\s+|each\s+a\s+|hereinafter\s+(?:the\s+)?|\"the\s+)?[\"“']?([A-Z][A-Za-z ]{2,30})[\"”']?\s*\)")
BETWEEN = re.compile(r"between\s+(.{3,90}?)\s+and\s+(.{3,90}?)(?:[,(.;]|\s+dated|\s+effective|\s+made)", re.I)
ROLE_WORDS = {"Landlord", "Tenant", "Lessor", "Lessee", "Company", "Client", "Contractor", "Consultant", "Employer", "Employee",
              "Supplier", "Buyer", "Seller", "Licensor", "Licensee", "Customer", "Provider", "Service Provider", "Disclosing Party",
              "Receiving Party", "Purchaser", "Vendor", "Owner", "Party A", "Party B", "Parties", "Landlord/Lessor"}


def parties(text):
    head = re.sub(r"\s+", " ", text[:2500])
    found, seen = [], set()

    def add(name, role, source):
        name = re.sub(r"\s+", " ", name).strip(" ,.;:\"'“”")
        name = re.sub(r"^(?:this\s+\w+\s+(?:agreement|contract|lease)\s+(?:is\s+)?(?:made\s+)?(?:on|between)?\s*)", "", name, flags=re.I)
        if not name or len(name) < 3 or len(name) > 80 or name.lower() in seen:
            return
        seen.add(name.lower()); found.append({"name": name, "role": role, "source": source})

    for m in DEFINED.finditer(head):
        role = m.group(2).strip()
        if role in ROLE_WORDS:
            name = re.sub(r"^.*?\b(?:between|and)\s+", "", m.group(1), flags=re.I) if re.search(r"\b(between|and)\b", m.group(1), re.I) else m.group(1)
            add(name, role, "defined-term")
    if not found:
        m = BETWEEN.search(head)
        if m:
            add(m.group(1), "Party", "between-and"); add(m.group(2), "Party", "between-and")
    nlp = _spacy()
    if nlp is not None and len(found) < 2:
        noise = re.compile(r"^(?:the|this|schedule|section|article)\b|agreement|information|^services?$|\bparty\b", re.I)
        doc = nlp(head[:1200])
        for ent in doc.ents:
            if ent.label_ in ("ORG", "PERSON") and len(ent.text) > 3 and not noise.search(ent.text) and ent.text not in ROLE_WORDS:
                add(ent.text, "Party (NER)", "spacy-ner")
    return found[:6]


def conditions(sent_list):
    """Sentences that state an obligation together with a condition/deadline/amount."""
    out = []
    for s in sent_list:
        f = find_facts(s)
        has_fact = any(f.values())
        if OBLIGATION_CUE.search(s) and (CONDITION_CUE.search(s) or has_fact):
            out.append(s)
    return out
