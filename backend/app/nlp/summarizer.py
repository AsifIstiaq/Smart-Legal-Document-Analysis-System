"""Extractive summarisation. Pipeline (Week-3 3.5):
   text -> sentence tokenisation -> keyword frequency -> sentence ranking -> summary (original order)."""
import re
from collections import Counter

from app.nlp.info_extraction import CONDITION_CUE, OBLIGATION_CUE, conditions, find_facts
from app.nlp.preprocess import tokens
from app.nlp.segmenter import doc_sentences

LENGTHS = {"short": 3, "medium": 6, "long": 10}
BANNER_RE = re.compile(r"^\s*\[(?:FICTIONAL|SYNTHETIC)[^\]]{0,200}\]\s*", re.I)    # test-sample banners are not content


def summarize(text, length="medium"):
    n_target = LENGTHS.get(length, LENGTHS["medium"])
    sents = [x for x in (BANNER_RE.sub("", s) for s in doc_sentences(text)) if x]
    if not sents:
        return {"summary": "", "key_sentences": [], "conditions": [], "sentence_count": 0}
    sent_tokens = [[t for t in tokens(s) if t not in ("moneytoken", "numtoken") and len(t) > 2] for s in sents]
    freq = Counter(t for ts in sent_tokens for t in ts)
    top = max(freq.values()) if freq else 1
    scored = []
    for i, (s, ts) in enumerate(zip(sents, sent_tokens)):
        nwords = len(s.split())
        if nwords < 6 or not ts:
            continue
        base = sum(freq[t] / top for t in ts) / (len(ts) ** 0.6)        # keyword-frequency score, length-damped
        bonus = 0.0
        if OBLIGATION_CUE.search(s): bonus += 0.25
        if CONDITION_CUE.search(s): bonus += 0.10
        if any(find_facts(s).values()): bonus += 0.20                    # amounts, deadlines, dates
        if i < 3: bonus += 0.10                                          # lead sentences often name the parties/purpose
        if nwords > 70: bonus -= 0.30                                    # unwieldy run-ons make poor summaries
        scored.append((base + bonus, i, s))
    chosen = sorted(sorted(scored, reverse=True)[:n_target], key=lambda x: x[1])
    key_sentences = [{"text": s, "score": round(sc, 3), "position": i} for sc, i, s in chosen]
    summary = " ".join(k["text"] for k in key_sentences)
    return {"summary": summary, "key_sentences": key_sentences,
            "conditions": conditions([s for _, _, s in sorted(scored, reverse=True)[: n_target * 2]])[:8],
            "sentence_count": len(sents), "length": length if length in LENGTHS else "medium"}
