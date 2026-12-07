from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db


class AnalysisResult(db.Model):
    """Class diagram: AnalysisResult(result_id, summary, similarity_score, generated_on). DFD store D4."""
    __tablename__ = "analysis_results"
    result_id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    result_type = db.Column(db.String(20), nullable=False, default="analysis")      # analysis | summary | comparison
    summary = db.Column(db.Text)
    similarity_score = db.Column(db.Float)                                         # only for comparisons
    generated_date = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    summary_length = db.Column(db.String(10))
    key_points = db.Column(JSONB)                                                  # key sentences + conditions
    key_info = db.Column(JSONB)                                                    # amounts / durations / dates
    parties = db.Column(JSONB)
    keywords = db.Column(JSONB)
    stats = db.Column(JSONB)                                                       # clause counts, model used, ...
    comparison_id = db.Column(db.Integer, db.ForeignKey("comparisons.comparison_id", ondelete="SET NULL"))
    analysis_version = db.Column(db.String(40))                                     # pipeline version (app.domain.ANALYSIS_VERSION)
    model_version = db.Column(db.String(60))                                        # classifier version from metrics.json
    employment_terms = db.Column(JSONB)                                             # structured employment terms with source offsets
    legal_summary = db.Column(JSONB)                                                # applicability notes, counts, corpus version
    document = db.relationship("Document", back_populates="results")
    legal_references = db.relationship("LegalReference", back_populates="result", cascade="all, delete-orphan", passive_deletes=True,
                                       order_by="LegalReference.reference_id")
    findings = db.relationship("ComplianceFinding", back_populates="result", cascade="all, delete-orphan", passive_deletes=True,
                               order_by="ComplianceFinding.finding_id")

    def to_dict(self, with_title=False):
        d = {"result_id": self.result_id, "document_id": self.document_id, "result_type": self.result_type, "summary": self.summary,
             "similarity_score": self.similarity_score, "generated_date": self.generated_date.isoformat() if self.generated_date else None,
             "summary_length": self.summary_length, "key_points": self.key_points, "key_info": self.key_info,
             "parties": self.parties, "keywords": self.keywords, "stats": self.stats, "comparison_id": self.comparison_id,
             "analysis_version": self.analysis_version, "model_version": self.model_version, "employment_terms": self.employment_terms,
             "legal_summary": self.legal_summary}
        if with_title and self.document:
            d["document_title"] = self.document.title
        return d


class Comparison(db.Model):
    """Stored document comparison (FR-06)."""
    __tablename__ = "comparisons"
    comparison_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    document_a_id = db.Column(db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False)
    document_b_id = db.Column(db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False)
    similarity_score = db.Column(db.Float, nullable=False)
    result_json = db.Column(JSONB, nullable=False)
    created_date = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    doc_a = db.relationship("Document", foreign_keys=[document_a_id])
    doc_b = db.relationship("Document", foreign_keys=[document_b_id])
    __table_args__ = (db.CheckConstraint("document_a_id <> document_b_id", name="ck_comparisons_distinct_docs"),)

    def to_dict(self, full=False):
        d = {"comparison_id": self.comparison_id, "document_a_id": self.document_a_id, "document_b_id": self.document_b_id,
             "document_a_title": self.doc_a.title if self.doc_a else None, "document_b_title": self.doc_b.title if self.doc_b else None,
             "similarity_score": self.similarity_score, "counts": (self.result_json or {}).get("counts"),
             "created_date": self.created_date.isoformat() if self.created_date else None}
        if full:
            d["result"] = self.result_json
        return d


class SearchHistory(db.Model):
    __tablename__ = "search_history"
    search_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    query_text = db.Column(db.String(500), nullable=False)   # NOT named "query": that would shadow Model.query
    result_count = db.Column(db.Integer, nullable=False, default=0)
    top_document_id = db.Column(db.Integer, db.ForeignKey("documents.document_id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

    def to_dict(self):
        return {"search_id": self.search_id, "query": self.query_text, "result_count": self.result_count,
                "top_document_id": self.top_document_id, "created_at": self.created_at.isoformat() if self.created_at else None}


FINDING_TYPES = ("potential_inconsistency", "differs_from_reference", "could_not_verify", "missing_information", "conflicting_sources")


class LegalReference(db.Model):
    """A link from an extracted clause to a provision of the supplied legal corpus, with the citation snapshotted at analysis time."""
    __tablename__ = "legal_references"
    reference_id = db.Column(db.Integer, primary_key=True)
    result_id = db.Column(db.Integer, db.ForeignKey("analysis_results.result_id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    clause_id = db.Column(db.Integer, db.ForeignKey("clauses.clause_id", ondelete="SET NULL"))   # clause rows are replaced on re-analysis
    clause_label = db.Column(db.String(100))
    clause_start = db.Column(db.Integer)
    clause_end = db.Column(db.Integer)
    provision_key = db.Column(db.String(60), nullable=False)
    legal_document = db.Column(db.String(255), nullable=False)
    section = db.Column(db.String(60))
    heading = db.Column(db.String(255))
    source_url = db.Column(db.String(500))
    text_status = db.Column(db.String(40))          # short_attributed_excerpt | not_captured
    verification_required = db.Column(db.Boolean, nullable=False, default=True)
    corpus_version = db.Column(db.String(80), nullable=False)
    relevance_score = db.Column(db.Float, nullable=False)
    relevance_reason = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    result = db.relationship("AnalysisResult", back_populates="legal_references")

    def to_dict(self):
        return {k: getattr(self, k) for k in ("reference_id", "result_id", "document_id", "clause_id", "clause_label", "clause_start", "clause_end",
                                               "provision_key", "legal_document", "section", "heading", "source_url", "text_status",
                                               "verification_required", "corpus_version", "relevance_score", "relevance_reason")}


class ComplianceFinding(db.Model):
    """An item for HUMAN REVIEW. It is never a determination that a document is compliant or non-compliant."""
    __tablename__ = "compliance_findings"
    finding_id = db.Column(db.Integer, primary_key=True)
    result_id = db.Column(db.Integer, db.ForeignKey("analysis_results.result_id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    clause_id = db.Column(db.Integer, db.ForeignKey("clauses.clause_id", ondelete="SET NULL"))
    finding_type = db.Column(db.String(30), nullable=False)
    severity = db.Column(db.String(10), nullable=False)        # review | info
    topic = db.Column(db.String(100))
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    evidence = db.Column(JSONB)                                # {clause_text, start, end, stated_value, reference_value, ...}
    provision_key = db.Column(db.String(60))
    certainty = db.Column(db.String(10), nullable=False)       # low | medium
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    result = db.relationship("AnalysisResult", back_populates="findings")
    __table_args__ = (db.CheckConstraint("finding_type IN (%s)" % ",".join("'%s'" % t for t in FINDING_TYPES), name="ck_findings_type"),
                      db.CheckConstraint("severity IN ('review','info')", name="ck_findings_severity"),
                      db.CheckConstraint("certainty IN ('low','medium')", name="ck_findings_certainty"))

    def to_dict(self):
        return {k: getattr(self, k) for k in ("finding_id", "result_id", "document_id", "clause_id", "finding_type", "severity", "topic", "title",
                                               "message", "evidence", "provision_key", "certainty")}
