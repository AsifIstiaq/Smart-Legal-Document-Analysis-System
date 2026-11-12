"""
Split cleaned legal text into clause-sized units (paragraph / numbered item / long-paragraph sentences),
keeping character offsets into the cleaned text so every clause can be traced to its source passage.
"""
import re
from dataclasses import dataclass

from app.nlp.preprocess import sentences

NUMBERED = re.compile(r"^\s*(?:(?:article|section|clause)\s+[\dIVXivx]+[.:)]?|\d+(?:\.\d+)*[.)]|\(?[a-zA-Z]\)|\([ivxIVX]+\))\s+")
HEADING_NUM = re.compile(r"^\s*(?:(?:article|section|clause)\s+[\dIVXivx]+[.:)]?|\d+(?:\.\d+)*[.)]?)\s+\S")
LONG_BLOCK = 700
MIN_LEN = 25


@dataclass
class Unit:
    index: int
    text: str
    start: int
    end: int
    section: str = ""
    paragraph: int = 0

    @property
    def location(self):
        loc = "Paragraph %d" % self.paragraph
        return ("%s \u00b7 %s" % (self.section, loc)) if self.section else loc


def _is_heading(line):
    s = line.strip()
    if not s or len(s) > 80 or s.endswith((".", ";", ",")) and not HEADING_NUM.match(s):
        return False
    letters = [c for c in s if c.isalpha()]
    if not letters:
        return False
    upper = sum(c.isupper() for c in letters) / len(letters)
    return upper > 0.8 or (len(s.split()) <= 6 and HEADING_NUM.match(s) and not s.endswith("."))


def _collapse_map(s):
    """collapse whitespace; return (collapsed, list mapping collapsed idx -> original idx)."""
    out, mp, prev_space = [], [], False
    for i, ch in enumerate(s):
        if ch.isspace():
            if prev_space or not out:
                continue
            out.append(" "); mp.append(i); prev_space = True
        else:
            out.append(ch); mp.append(i); prev_space = False
    return "".join(out), mp


def _split_long(block_text, base_start):
    sents = sentences(block_text)
    collapsed, mp = _collapse_map(block_text)
    res, cursor = [], 0
    for s in sents:
        k = collapsed.find(s, cursor)
        if k < 0:
            k = cursor
        a = base_start + mp[min(k, len(mp) - 1)]
        e_idx = min(k + len(s) - 1, len(mp) - 1)
        res.append((s, a, base_start + mp[e_idx] + 1))
        cursor = k + len(s)
    return res


def segment(cleaned):
    lines, pos = [], 0
    for ln in cleaned.split("\n"):
        lines.append((ln, pos)); pos += len(ln) + 1

    blocks, cur, section = [], None, ""

    def close():
        nonlocal cur
        if cur:
            blocks.append(cur); cur = None

    for ln, off in lines:
        s = ln.strip()
        if not s:
            close(); continue
        if _is_heading(ln):
            close(); section = s.rstrip(":")[:60]; continue
        if NUMBERED.match(ln) and cur:
            close()
        if cur is None:
            cur = {"text": s, "start": off + (len(ln) - len(ln.lstrip())), "end": off + len(ln.rstrip()), "section": section}
        else:
            cur["text"] += " " + s; cur["end"] = off + len(ln.rstrip())
    close()

    units, para = [], 0
    for b in blocks:
        para += 1
        if len(b["text"]) > LONG_BLOCK:
            pieces = _split_long(cleaned[b["start"]:b["end"]], b["start"])
        else:
            pieces = [(b["text"], b["start"], b["end"])]
        for text, a, e in pieces:
            if len(text) < MIN_LEN:
                continue
            units.append(Unit(len(units), text, a, e, b["section"], para))
    return units


def doc_sentences(cleaned, units=None):
    """Sentences of the document body: split per clause unit so headings are never glued onto sentences."""
    out = []
    for u in (units if units is not None else segment(cleaned)):
        out.extend(sentences(u.text))
    return out
