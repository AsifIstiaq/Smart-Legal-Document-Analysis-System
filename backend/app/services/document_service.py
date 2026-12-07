"""Upload, validation, storage, extraction (Layer 2 -> Layer 3 -> Layer 5)."""
import hashlib
import os
import uuid
import zipfile
from pathlib import Path

from flask import current_app
from werkzeug.utils import secure_filename

from app.document_processing.cleaner import clean_text
from app.document_processing.extractor import ExtractionError, extract_text
from app.domain import DOCUMENT_CATEGORIES
from app.extensions import db
from app.models import Document, DocumentText
from app.nlp.preprocess import sentences
from app.utils.errors import ApiError

def remove_nul_characters(value):
    if isinstance(value, str):
        return value.replace("\x00", "")
    return value


def upload_root():
    p = Path(current_app.config["UPLOAD_FOLDER"]); p.mkdir(parents=True, exist_ok=True)
    return p.resolve()


def safe_path(rel):
    """Resolve a stored relative path and make sure it stays inside the upload root (path-traversal guard)."""
    root = upload_root()
    full = (root / rel).resolve()
    if root not in full.parents:
        raise ApiError("Invalid file path.", 400, "bad_path")
    return full


def validate_upload(f):
    name = secure_filename(f.filename or "")
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]:
        raise ApiError("Unsupported file type. Only PDF and DOCX files are accepted.", 415, "unsupported_type")
    f.stream.seek(0, os.SEEK_END); size = f.stream.tell(); f.stream.seek(0)
    limit = current_app.config["MAX_UPLOAD_MB"] * 1024 * 1024
    if size == 0:
        raise ApiError("The uploaded file is empty.", 400, "empty_file")
    if size > limit:
        raise ApiError("File too large (limit %d MB)." % current_app.config["MAX_UPLOAD_MB"], 413, "too_large")
    head = f.stream.read(1024); f.stream.seek(0)
    if ext == "pdf" and b"%PDF-" not in head:
        raise ApiError("The file content is not a valid PDF (extension does not match content).", 400, "content_mismatch")
    if ext == "docx":
        try:
            ok = zipfile.is_zipfile(f.stream)
            f.stream.seek(0)
            ok = ok and "word/document.xml" in zipfile.ZipFile(f.stream).namelist()
        except Exception:
            ok = False
        f.stream.seek(0)
        if not ok:
            raise ApiError("The file content is not a valid DOCX document (extension does not match content).", 400, "content_mismatch")
    return name, ext, size


def valid_category(cat):
    if cat in (None, ""):
        return None
    if cat not in DOCUMENT_CATEGORIES:
        raise ApiError("document_category must be one of: %s." % ", ".join(DOCUMENT_CATEGORIES), 422, "invalid_category")
    return cat


def store_and_process(user, f, title=None, category=None, source_note=None):
    """Sequence-diagram steps 1-2: receive upload, save to local disk, extract text, persist metadata + text."""
    title = remove_nul_characters(title) if title else None
    source_note = remove_nul_characters(source_note) if source_note else None
    name, ext, size = validate_upload(f)
    category = valid_category(category)
    if source_note is not None and len(source_note) > 500:
        raise ApiError("source_note must be at most 500 characters.", 422, "invalid_source_note")
    digest = hashlib.sha256(f.stream.read()).hexdigest(); f.stream.seek(0)
    rel = "%d/%s.%s" % (user.user_id, uuid.uuid4().hex, ext)          # server-generated name; user input never touches the path
    full = safe_path(rel); full.parent.mkdir(parents=True, exist_ok=True)
    f.save(str(full))
    default_title = name.rsplit(".", 1)[0].replace("_", " ")[:255] or "Untitled"
    meta = {"source_type": "user_upload", "channel": "web_upload", "sha256": digest, "original_filename": name[:255],
            "user_source_note": source_note or None, "declared_category": category,
            "extractor": "PyPDF2" if ext == "pdf" else "python-docx",
            "note": "Uploaded by the user; authenticity and provenance are as declared by the user and were not verified."}
    doc = Document(user_id=user.user_id, title=(title or default_title)[:255], file_path=rel, file_type=ext,
                   original_filename=name[:255], file_size=size, processing_status="processing",
                   document_category=category, category_method="user" if category else None, source_metadata=meta)
    db.session.add(doc)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback(); full.unlink(missing_ok=True); raise
    process_document(doc)
    return doc



def remove_nul_characters(value):
    """Remove PostgreSQL-incompatible NULL characters from text."""
    if isinstance(value, str):
        return value.replace("\x00", "")
    return value


def process_document(doc):
    """Layer 3: PDF/DOCX -> extraction -> cleaning -> database storage."""
    try:
        res = extract_text(safe_path(doc.file_path), doc.file_type)

        # Remove NULL characters immediately after extraction.
        raw_text = remove_nul_characters(res.text)

        limit = current_app.config["MAX_TEXT_CHARS"]

        if len(raw_text) > limit:
            raise ExtractionError(
                "text_too_long",
                "The extracted text is too long to analyse safely "
                "(%d characters, limit %d)." % (len(raw_text), limit)
            )

        # Run your existing text-cleaning pipeline.
        cleaned = clean_text(raw_text)

        # Final database safety check.
        cleaned = remove_nul_characters(cleaned)

        if len(cleaned) < 20:
            raise ExtractionError(
                "empty_document",
                "The document contains too little text after cleaning."
            )

        if doc.text:
            db.session.delete(doc.text)
            db.session.flush()

        db.session.add(
            DocumentText(
                document_id=doc.document_id,
                raw_text=raw_text,
                cleaned_text=cleaned,
                page_count=res.page_count or None,
                word_count=len(cleaned.split()),
                sentence_count=len(sentences(cleaned))
            )
        )

        doc.processing_status = "processed"
        doc.error_message = remove_nul_characters(
            "; ".join(res.warnings) or ""
        ) or None

    except ExtractionError as e:
        db.session.rollback()

        doc = db.session.get(Document, doc.document_id)
        doc.processing_status = "failed"
        doc.error_message = remove_nul_characters(e.message)

    db.session.commit()
    return doc


def delete_document(doc):
    path = safe_path(doc.file_path)
    db.session.delete(doc)          # DB cascade removes text, clauses, analysis results, comparisons
    db.session.commit()
    try:
        path.unlink(missing_ok=True)
    except OSError:
        current_app.logger.warning("Could not remove file %s", path)
