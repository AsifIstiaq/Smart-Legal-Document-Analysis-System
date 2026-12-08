
"""Tests for PDF OCR and document text extraction."""

import fitz
import pytest

from docx import Document as DocxDocument

from app.document_processing import extractor
from app.document_processing.ocr import OCRUnavailableError


def create_pdf(path, pages):
    """Create a test PDF with the supplied page contents."""

    pdf = fitz.open()

    for content in pages:
        page = pdf.new_page()

        if content:
            page.insert_text(
                (72, 72),
                content,
                fontsize=12
            )

    pdf.save(str(path))
    pdf.close()

    return path


def test_normal_pdf_extraction(tmp_path, monkeypatch):
    """Normal PDFs should use regular text extraction."""

    pdf_path = create_pdf(
        tmp_path / "normal.pdf",
        ["This is a normal legal employment contract."]
    )

    def unexpected_ocr(*args, **kwargs):
        pytest.fail("OCR should not run for a normal PDF.")

    monkeypatch.setattr(
        extractor,
        "extract_scanned_pages",
        unexpected_ocr
    )

    result = extractor.extract_text(pdf_path, "pdf")

    assert "normal legal employment contract" in result.text
    assert result.page_count == 1


def test_scanned_pdf_extraction(tmp_path, monkeypatch):
    """Scanned PDFs should use OCR when normal extraction fails."""

    pdf_path = create_pdf(
        tmp_path / "scanned.pdf",
        [""]
    )

    def mock_ocr(path, pages):
        assert len(pages) == 1
        return [
            "This is OCR extracted text from a scanned employment contract."
        ], []

    monkeypatch.setattr(
        extractor,
        "extract_scanned_pages",
        mock_ocr
    )

    result = extractor.extract_text(pdf_path, "pdf")

    assert "OCR extracted text" in result.text
    assert result.page_count == 1


def test_mixed_pdf_extraction(tmp_path, monkeypatch):
    """Normal and scanned pages should both be extracted."""

    pdf_path = create_pdf(
        tmp_path / "mixed.pdf",
        [
            "This is a normal page of a legal contract.",
            ""
        ]
    )

    def mock_ocr(path, pages):
        assert len(pages) == 2
        assert len(pages[0]) >= extractor.MIN_CHARS
        assert len(pages[1]) < extractor.MIN_CHARS

        pages[1] = (
            "This is OCR extracted content from the second scanned page."
        )

        return pages, []

    monkeypatch.setattr(
        extractor,
        "extract_scanned_pages",
        mock_ocr
    )

    result = extractor.extract_text(pdf_path, "pdf")

    assert "normal page" in result.text
    assert "second scanned page" in result.text
    assert result.page_count == 2


def test_blank_pdf_raises_no_text(tmp_path, monkeypatch):
    """Blank PDFs should produce a meaningful extraction error."""

    pdf_path = create_pdf(
        tmp_path / "blank.pdf",
        [""]
    )

    monkeypatch.setattr(
        extractor,
        "extract_scanned_pages",
        lambda path, pages: (pages, [])
    )

    with pytest.raises(extractor.ExtractionError) as exc:
        extractor.extract_text(pdf_path, "pdf")

    assert exc.value.code == "no_text"


def test_corrupted_pdf_raises_error(tmp_path):
    """Corrupted PDFs should be rejected."""

    pdf_path = tmp_path / "corrupted.pdf"
    pdf_path.write_bytes(b"This is not a valid PDF file.")

    with pytest.raises(extractor.ExtractionError) as exc:
        extractor.extract_text(pdf_path, "pdf")

    assert exc.value.code == "corrupt_file"


def test_docx_extraction_still_works(tmp_path):
    """OCR integration must not break existing DOCX extraction."""

    docx_path = tmp_path / "contract.docx"

    document = DocxDocument()

    document.add_paragraph(
        "This is a sample employment agreement for testing."
    )

    document.save(str(docx_path))

    result = extractor.extract_text(docx_path, "docx")

    assert "sample employment agreement" in result.text
    assert result.page_count == 0


def test_missing_tesseract_is_handled(tmp_path, monkeypatch):
    """Missing local Tesseract should produce a clear error."""

    pdf_path = create_pdf(
        tmp_path / "scanned_missing_ocr.pdf",
        [""]
    )

    def unavailable_ocr(path, pages):
        raise OCRUnavailableError(
            "Tesseract OCR is not installed."
        )

    monkeypatch.setattr(
        extractor,
        "extract_scanned_pages",
        unavailable_ocr
    )

    with pytest.raises(extractor.ExtractionError) as exc:
        extractor.extract_text(pdf_path, "pdf")

    assert exc.value.code == "ocr_unavailable"
