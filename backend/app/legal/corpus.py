"""
Legal corpus loader and retrieval (separate from the clause classifier).

The corpus is the supplied legal_corpus/legal_references.jsonl, read unchanged. Each record is joined with
legal_corpus/corpus_manifest.json, which only adds a stable key, a short citation and project-authored retrieval aids.
A record that is in the JSONL but not in the manifest (or vice versa) makes loading fail loudly: the system never cites
a provision that is not in the supplied corpus.
"""
import hashlib
import json
import threading
from dataclasses import dataclass, field
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.nlp.preprocess import tokens


class CorpusError(RuntimeError):
    pass


@dataclass
class Provision:
    key: str
    short_title: str
    legal_document: str
    section: str
    heading_bn: str
    heading_en: str
    heading_en_is_gloss: bool
    excerpt: str
    text_status: str
    excerpt_source: str
    source_url: str
    source_authority: str
    authority_class: str
    effective_date: str
    amendment_info: str
    retrieval_date: str
    currency_status: str
    scope_notes: str
    verification_required: bool
    topic_labels: list = field(default_factory=list)
    retrieval_terms: list = field(default_factory=list)
    instrument_level: bool = False

    @property
    def has_excerpt(self):
        return self.text_status == "short_attributed_excerpt" and bool(self.excerpt)

    @property
    def is_binding_law_record(self):
        return self.authority_class.startswith("binding_law")

    def index_text(self):
        return " ".join([self.heading_en, self.excerpt, self.scope_notes, " ".join(self.retrieval_terms)])

    def citation(self):
        return {"key": self.key, "short_title": self.short_title, "legal_document": self.legal_document, "section": self.section,
                "heading_bn": self.heading_bn, "heading_en": self.heading_en, "heading_en_is_gloss": self.heading_en_is_gloss,
                "source_url": self.source_url, "source_authority": self.source_authority, "authority_class": self.authority_class,
                "text_status": self.text_status, "currency_status": self.currency_status, "verification_required": self.verification_required}

    def to_dict(self):
        d = self.citation()
        d.update({"excerpt": self.excerpt or None, "excerpt_source": self.excerpt_source or None, "effective_date": self.effective_date,
                  "amendment_info": self.amendment_info, "retrieval_date": self.retrieval_date, "scope_notes": self.scope_notes or None,
                  "topic_labels": self.topic_labels, "instrument_level": self.instrument_level})
        return d


class LegalCorpus:
    def __init__(self, corpus_dir):
        self.dir = Path(corpus_dir)
        self._lock = threading.Lock()
        self._loaded = False

    def _load(self):
        if self._loaded:
            return
        with self._lock:
            if self._loaded:
                return
            rec_path, man_path = self.dir / "legal_references.jsonl", self.dir / "corpus_manifest.json"
            if not rec_path.exists() or not man_path.exists():
                raise CorpusError("Legal corpus not found in %s (need legal_references.jsonl and corpus_manifest.json)." % self.dir)
            raw = rec_path.read_bytes()
            manifest = json.loads(man_path.read_text(encoding="utf-8"))
            sha = hashlib.sha256(raw).hexdigest()
            records = [json.loads(ln) for ln in raw.decode("utf-8").splitlines() if ln.strip()]
            entries, used, provs = manifest["provisions"], set(), []
            for r in records:
                hit = [i for i, e in enumerate(entries) if r["legal_document"].startswith(e["match"]["legal_document_prefix"])
                       and r.get("section") == e["match"]["section"]]
                if len(hit) != 1:
                    raise CorpusError("Corpus record %r / section %r has %d manifest entries (need exactly 1)."
                                      % (r["legal_document"], r.get("section"), len(hit)))
                e = entries[hit[0]]; used.add(hit[0])
                gloss = "heading_en_gloss_by_assistant" in r
                provs.append(Provision(
                    key=e["key"], short_title=e["short_title"], legal_document=r["legal_document"], section=r.get("section", ""),
                    heading_bn=r.get("heading_bn_verbatim_from_bdlaws", ""), heading_en=r.get("heading_en_gloss_by_assistant", "") or e["short_title"],
                    heading_en_is_gloss=gloss, excerpt=r.get("provision_text", ""), text_status=r.get("provision_text_status", ""),
                    excerpt_source=r.get("text_excerpt_source", ""), source_url=r.get("source_url", ""), source_authority=r.get("source_authority", ""),
                    authority_class=r.get("authority_class", ""), effective_date=r.get("publication_effective_date", ""),
                    amendment_info=r.get("amendment_version_info", ""), retrieval_date=r.get("retrieval_date", ""),
                    currency_status=r.get("currency_status", ""), scope_notes=r.get("scope_and_applicability_notes", ""),
                    verification_required=bool(r.get("verification_required", True)), topic_labels=e.get("topic_labels", []),
                    retrieval_terms=e.get("retrieval_terms", []), instrument_level=bool(e.get("instrument_level"))))
            if len(used) != len(entries):
                raise CorpusError("Manifest lists provisions that are not in legal_references.jsonl: %s"
                                  % [entries[i]["key"] for i in range(len(entries)) if i not in used])
            self.manifest, self.sha256, self.provisions = manifest, sha, provs
            self.by_key = {p.key: p for p in provs}
            self.version = "%s (sha256 %s)" % (manifest.get("corpus_version", "unversioned"), sha[:12])
            self.integrity_ok = manifest.get("records_file_sha256") == sha
            searchable = [p for p in provs if not p.instrument_level]
            self._search_provs = searchable
            self._vec = TfidfVectorizer(analyzer=lambda t: tokens(t, remove_stop=True, lemmatize=True, keep_numbers=True), sublinear_tf=True)
            self._X = self._vec.fit_transform([p.index_text() for p in searchable])
            self._loaded = True

    def is_available(self):
        try:
            self._load(); return True
        except CorpusError:
            return False

    def info(self):
        self._load()
        return {"corpus_name": self.manifest["corpus_name"], "corpus_version": self.version, "status": self.manifest["status"],
                "important": self.manifest["important"], "retrieved": self.manifest.get("retrieved"), "records": len(self.provisions),
                "records_with_excerpt": sum(p.has_excerpt for p in self.provisions), "records_file_sha256": self.sha256,
                "integrity_ok": self.integrity_ok, "topics_without_provisions": self.manifest.get("topics_without_provisions", {})}

    def get(self, key):
        self._load()
        return self.by_key.get(key)

    def all(self):
        self._load()
        return list(self.provisions)

    def search(self, query, top_k=8, min_score=0.05):
        """Free-text retrieval over headings, excerpts, scope notes and retrieval aids. -> [(Provision, score, matched_terms)]."""
        self._load()
        q = self._vec.transform([query])
        sims = cosine_similarity(self._X, q)[:, 0]
        qt = set(tokens(query, remove_stop=True, lemmatize=True, keep_numbers=True))
        out = []
        for p, s in zip(self._search_provs, sims):
            matched = sorted(qt & set(tokens(p.index_text(), remove_stop=True, lemmatize=True, keep_numbers=True)))
            if s >= min_score and matched:
                out.append((p, round(float(s), 4), matched))
        out.sort(key=lambda x: -x[1])
        return out[:top_k]

    def link_clause(self, label, text, top_k=3, min_score=0.30):
        """Provisions potentially relevant to one classified clause. Score = 0.55 * topic prior + 0.45 * lexical similarity.
        -> [(Provision, score, reason)]. A link needs at least one shared retrieval term AND either a matching topic or
        substantial lexical similarity; the reason states exactly why."""
        self._load()
        q = self._vec.transform([text])
        sims = cosine_similarity(self._X, q)[:, 0]
        ct = set(tokens(text, remove_stop=True, lemmatize=True, keep_numbers=True))
        out = []
        for p, s in zip(self._search_provs, sims):
            topical = label in p.topic_labels
            matched = sorted(ct & set(p.retrieval_terms))
            score = 0.55 * (1.0 if topical else 0.0) + 0.45 * float(s)
            if not matched or (not topical and float(s) < 0.25) or score < min_score:
                continue                      # a shared retrieval term is always required; the topic prior alone never links
            why = []
            if topical:
                why.append("the clause was classified as '%s', a topic covered by this record's heading" % label)
            if matched:
                why.append("shared terms: %s" % ", ".join(matched))
            out.append((p, round(score, 4), "; ".join(why) or "lexical similarity %.2f" % s))
        out.sort(key=lambda x: -x[1])
        return out[:top_k]


_instance = None


def get_corpus(corpus_dir=None):
    global _instance
    if _instance is None or (corpus_dir and _instance.dir != Path(corpus_dir)):
        if corpus_dir is None:
            from flask import current_app
            corpus_dir = current_app.config["LEGAL_CORPUS_DIR"]
        _instance = LegalCorpus(corpus_dir)
    return _instance
