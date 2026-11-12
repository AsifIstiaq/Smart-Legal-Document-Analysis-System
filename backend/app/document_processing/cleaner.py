"""Text cleaning. Raw extracted text is stored untouched; this produces the cleaned copy used by NLP.
Deliberately conservative: never strips digits, currency, negations or punctuation that carries legal meaning."""
import re

_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_PAGE_NO = re.compile(r"^\s*(?:page\s+\d+(?:\s+of\s+\d+)?|-\s*\d+\s*-|\d{1,3})\s*$", re.I)


def clean_text(raw):
    t = (raw or "").replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    t = _CTRL.sub("", t)
    t = re.sub(r"(\w)-\n(\w)", r"\1\2", t)                      # re-join words hyphenated across lines
    lines = [ln for ln in t.split("\n") if not _PAGE_NO.match(ln)]  # drop bare page numbers / "Page 2 of 9"
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in lines]
    t = "\n".join(lines)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()
