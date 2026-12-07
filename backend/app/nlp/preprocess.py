"""
Text preprocessing (Layer 3/4 boundary).  Pipeline per the Week-3 design:
    cleaned text -> sentence segmentation -> tokenisation -> stop-word handling -> lemmatisation

Legal-text safeguards (spec section 9): we never delete negations, modals,
numbers, amounts or time words.  Money/number *values* are normalised to
placeholder tokens ONLY inside the ML feature path (so "$500" and "$9,000"
generalise); the original text is always preserved for display and diffing.
"""
import re
from functools import lru_cache

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer

# NLTK may store a corpus either unzipped or as <name>.zip, so accept both.
_REQUIRED = {
    "punkt_tab": ("tokenizers/punkt_tab",),
    "stopwords": ("corpora/stopwords", "corpora/stopwords.zip"),
    "wordnet": ("corpora/wordnet", "corpora/wordnet.zip"),
}


class NLPResourceError(RuntimeError):
    pass


def check_nltk_resources():
    """Return list of missing NLTK resources (empty list == all installed)."""
    missing = []
    for name, paths in _REQUIRED.items():
        for path in paths:
            try:
                nltk.data.find(path)
                break
            except LookupError:
                continue
        else:
            missing.append(name)
    return missing


def _require():
    missing = check_nltk_resources()
    if missing:
        raise NLPResourceError(
            "Missing NLTK resources: %s. Run once (needs internet): python -m scripts.setup_nlp" % ", ".join(missing))


# Words that carry legal meaning and must NOT be removed as stop-words.
PROTECTED = {
    "not", "no", "nor", "shall", "may", "must", "will", "should", "can", "cannot", "without", "unless",
    "within", "upon", "before", "after", "until", "if", "any", "all", "each", "either", "neither", "only",
    "other", "same", "such", "than", "under", "over", "against", "between", "during", "off", "out",
}
_STOP_CACHE = None


def stop_words():
    global _STOP_CACHE
    if _STOP_CACHE is None:
        _require()
        _STOP_CACHE = (set(stopwords.words("english")) - PROTECTED)
    return _STOP_CACHE


_LEMM = None


def _lemmatizer():
    global _LEMM
    if _LEMM is None:
        _require()
        _LEMM = WordNetLemmatizer()
    return _LEMM


MONEY_RE = re.compile(r"(?:(?:USD|BDT|EUR|GBP|Tk\.?|Taka|US\$|[$£€৳])\s?\d(?:[\d,]*\d)?(?:\.\d+)?(?:/-)?|\d(?:[\d,]*\d)?(?:\.\d+)?\s?(?:USD|BDT|EUR|GBP|dollars|taka|pounds|euros))", re.I)
# Bengali digits (০-৯) are mapped to ASCII inside the ML feature path only; stored/displayed text is never changed.
BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
NUM_RE = re.compile(r"\b\d(?:[\d,]*\d)?(?:\.\d+)?%?")
TOKEN_RE = re.compile(r"moneytoken|numtoken|[a-z]+(?:'[a-z]+)?")
TOKEN_NUM_RE = re.compile(r"[a-z]+(?:'[a-z]+)?|\d(?:[\d,]*\d)?(?:\.\d+)?")


def normalize_whitespace(text):
    return re.sub(r"\s+", " ", text or "").strip()


def sentences(text):
    """Sentence segmentation (NLTK punkt). Falls back to regex only on very odd input."""
    _require()
    text = normalize_whitespace(text)
    if not text:
        return []
    out = []
    for s in (x.strip() for x in nltk.sent_tokenize(text)):
        if s and out and ABBREV_END.search(out[-1]):
            out[-1] = out[-1] + " " + s                  # "... wage of Tk." + "18,500 ..." is one sentence
        elif s:
            out.append(s)
    return out


# punkt does not know these abbreviations (common in Bangladeshi documents); a "sentence" ending in one is joined to the next
ABBREV_END = re.compile(r"(?:^|\s)(?:Tk|Rs|No|Nos|Sec|Ref|Memo|Reg|approx|Dept|Govt)\.$")


@lru_cache(maxsize=50000)
def _lemma(tok):
    lm = _lemmatizer()
    return lm.lemmatize(lm.lemmatize(tok, "v"), "n")


def tokens(text, normalize_numbers=False, remove_stop=True, lemmatize=True, keep_numbers=False):
    """Lower-case tokens. Possessives ("tenant's") are split so 'tenant' is kept."""
    t = (text or "").translate(BN_DIGITS)
    if normalize_numbers:
        t = MONEY_RE.sub(" moneytoken ", t)
        t = NUM_RE.sub(" numtoken ", t)
    t = t.lower().replace("’", "'")
    out = []
    stops = stop_words() if remove_stop else ()
    for m in (TOKEN_NUM_RE if keep_numbers else TOKEN_RE).findall(t):
        if m.endswith("'s"):
            m = m[:-2]
        m = m.replace("'", "")
        if len(m) < 2 and m not in ("a",) and not m.isdigit():
            continue
        if remove_stop and m in stops:
            continue
        out.append(m if (m[0].isdigit() or not lemmatize) else _lemma(m))
    return out


def ml_features_text(text):
    """The EXACT string fed to TF-IDF for clause classification (train == inference)."""
    return " ".join(tokens(text, normalize_numbers=True, remove_stop=True, lemmatize=True))
