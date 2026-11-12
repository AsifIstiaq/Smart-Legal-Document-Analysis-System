"""Layer 3 - text extraction. PDF -> PyPDF2, DOCX -> python-docx. Failures raise ExtractionError with a user-readable message."""
from dataclasses import dataclass, field

from PyPDF2 import PdfReader


class ExtractionError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message


@dataclass
class ExtractionResult:
    text: str
    page_count: int = 0
    warnings: list = field(default_factory=list)


MIN_CHARS = 20


def _extract_pdf(path):
    try:
        reader = PdfReader(str(path), strict=False)
    except Exception as e:
        raise ExtractionError("corrupt_file", "The PDF could not be read; it may be corrupt (%s)." % type(e).__name__)
    try:
        if reader.is_encrypted:
            try:
                ok = reader.decrypt("")
            except Exception:
                ok = 0
            if not ok:
                raise ExtractionError("encrypted_pdf", "The PDF is password-protected. Remove the password and upload it again.")
        pages, warnings = [], []
        for i, page in enumerate(reader.pages, 1):
            try:
                pages.append(page.extract_text() or "")
            except Exception:
                pages.append("")
                warnings.append("Page %d could not be parsed." % i)
        text = "\n\n".join(pages)
        n = len(reader.pages)
    except ExtractionError:
        raise
    except Exception as e:
        raise ExtractionError("corrupt_file", "The PDF could not be read; it may be corrupt (%s)." % type(e).__name__)
    if len(text.strip()) < MIN_CHARS:
        raise ExtractionError("no_text",
                              "No extractable text found. This looks like a scanned/image-only PDF; OCR is not included in this offline build.")
    return ExtractionResult(text, n, warnings)


def _extract_docx(path):
    try:
        from docx import Document
        from docx.table import Table
        from docx.text.paragraph import Paragraph
        doc = Document(str(path))
    except Exception as e:
        raise ExtractionError("corrupt_file", "The DOCX could not be read; it may be corrupt (%s)." % type(e).__name__)
    parts = []
    for child in doc.element.body.iterchildren():  # keep paragraphs and tables in document order
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            parts.append(Paragraph(child, doc).text)
        elif tag == "tbl":
            for row in Table(child, doc).rows:
                cells = []
                for c in row.cells:
                    t = c.text.strip()
                    if t and (not cells or cells[-1] != t):  # merged cells repeat
                        cells.append(t)
                if cells:
                    parts.append(" | ".join(cells))
    text = "\n\n".join(p for p in parts if p is not None)
    if len(text.strip()) < MIN_CHARS:
        raise ExtractionError("empty_document", "The document is empty or contains too little text to analyse.")
    return ExtractionResult(text, 0, [])


def extract_text(path, file_type):
    if file_type == "pdf":
        return _extract_pdf(path)
    if file_type == "docx":
        return _extract_docx(path)
    raise ExtractionError("unsupported", "Unsupported file type: %s" % file_type)
