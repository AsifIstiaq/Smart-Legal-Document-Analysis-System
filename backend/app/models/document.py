from sqlalchemy.dialects.postgresql import JSONB

from app.domain import CLAUSE_LABELS, DOCUMENT_CATEGORIES, LABEL_SCHEME, LEGACY_LABEL_SCHEME
from app.extensions import db

_CATS = ",".join("'%s'" % c for c in DOCUMENT_CATEGORIES)
_LABELS = ",".join("'%s'" % l.replace("'", "''") for l in CLAUSE_LABELS)


class Document(db.Model):
    """Class diagram: Document(document_id, title, file_path, upload_date, type) + extractText()/getContent()."""
    __tablename__ = "documents"

    document_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)          # relative to UPLOAD_FOLDER, uuid-named (never user-supplied)
    file_type = db.Column(db.String(10), nullable=False)           # pdf | docx
    original_filename = db.Column(db.String(255))
    file_size = db.Column(db.Integer)
    upload_date = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    processing_status = db.Column(db.String(20), nullable=False, default="uploaded")  # uploaded|processing|processed|analyzing|analyzed|failed
    error_message = db.Column(db.Text)
    document_category = db.Column(db.String(40))                   # app.domain.DOCUMENT_CATEGORIES key, NULL = not determined
    category_method = db.Column(db.String(10))                     # user | rule | none
    source_metadata = db.Column(JSONB)                             # provenance: sha256, upload channel, extractor, user note

    __table_args__ = (db.CheckConstraint("file_type in ('pdf','docx')", name="ck_documents_file_type"),
                      db.CheckConstraint("processing_status in ('uploaded','processing','processed','analyzing','analyzed','failed')",
                                         name="ck_documents_status"),
                      db.CheckConstraint("document_category IS NULL OR document_category IN (%s)" % _CATS, name="ck_documents_category"),
                      db.CheckConstraint("category_method IS NULL OR category_method IN ('user','rule','none')", name="ck_documents_category_method"))

    owner = db.relationship("User", back_populates="documents")
    text = db.relationship("DocumentText", back_populates="document", uselist=False, cascade="all, delete-orphan", passive_deletes=True)
    clauses = db.relationship("Clause", back_populates="document", cascade="all, delete-orphan", passive_deletes=True,
                              order_by="Clause.start_char")
    results = db.relationship("AnalysisResult", back_populates="document", cascade="all, delete-orphan", passive_deletes=True,
                              order_by="AnalysisResult.generated_date.desc()")

    def to_dict(self, detail=False):
        d = {"document_id": self.document_id, "user_id": self.user_id, "title": self.title, "file_type": self.file_type,
             "original_filename": self.original_filename, "file_size": self.file_size,
             "upload_date": self.upload_date.isoformat() if self.upload_date else None,
             "processing_status": self.processing_status, "error_message": self.error_message,
             "document_category": self.document_category, "category_label": DOCUMENT_CATEGORIES.get(self.document_category),
             "category_method": self.category_method}
        if detail:
            d["source_metadata"] = self.source_metadata
            d["word_count"] = self.text.word_count if self.text else None
            d["page_count"] = self.text.page_count if self.text else None
            d["clause_count"] = len(self.clauses)
            d["analysis_count"] = len(self.results)
        return d


class DocumentText(db.Model):
    """DFD store D2 (Extracted Text). raw_text is the untouched extraction; cleaned_text is what NLP runs on."""
    __tablename__ = "document_texts"
    text_id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, unique=True)
    raw_text = db.Column(db.Text, nullable=False)
    cleaned_text = db.Column(db.Text, nullable=False)
    page_count = db.Column(db.Integer)
    word_count = db.Column(db.Integer)
    sentence_count = db.Column(db.Integer)
    extracted_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())
    document = db.relationship("Document", back_populates="text")


class Clause(db.Model):
    """Class diagram: Clause(clause_id, type, content, location) + classify()/getDetails(). DFD store D3."""
    __tablename__ = "clauses"
    clause_id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True)
    clause_type = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(255))
    confidence_score = db.Column(db.Float)
    start_char = db.Column(db.Integer)       # offsets into DocumentText.cleaned_text -> trace each clause to its source passage
    end_char = db.Column(db.Integer)
    label_scheme = db.Column(db.String(40), nullable=False, default=LABEL_SCHEME)   # legacy rows: contract-5class-v1
    model_version = db.Column(db.String(60))
    probabilities = db.Column(JSONB)         # top-3 calibrated probabilities
    needs_review = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    extracted = db.Column(JSONB)             # values extracted from this clause (amounts, durations, ...)
    document = db.relationship("Document", back_populates="clauses")

    __table_args__ = (db.CheckConstraint("label_scheme <> '%s' OR clause_type IN (%s)" % (LABEL_SCHEME, _LABELS),
                                         name="ck_clauses_nine_labels"),)

    @property
    def is_legacy(self):
        return self.label_scheme == LEGACY_LABEL_SCHEME

    def to_dict(self):
        return {"clause_id": self.clause_id, "document_id": self.document_id, "clause_type": self.clause_type, "content": self.content,
                "location": self.location, "confidence_score": self.confidence_score, "start_char": self.start_char, "end_char": self.end_char,
                "label_scheme": self.label_scheme, "is_legacy": self.is_legacy, "model_version": self.model_version,
                "probabilities": self.probabilities, "needs_review": self.needs_review, "extracted": self.extracted}
