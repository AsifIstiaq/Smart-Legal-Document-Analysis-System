
"""Local OCR processing for scanned PDF pages."""

import io

import fitz
import pytesseract
from PIL import Image
from pytesseract import TesseractNotFoundError


OCR_DPI = 300
MIN_PAGE_CHARS = 20


class OCRUnavailableError(Exception):
    """Raised when the local Tesseract engine is unavailable."""


def extract_scanned_pages(pdf_path, pages):
    """
    Apply OCR only to pages with insufficient normally extracted text.

    Args:
        pdf_path: Original PDF file path.
        pages: List of text extracted by the existing PDF extractor.

    Returns:
        Updated page text and a list of extraction warnings.
    """

    updated_pages = list(pages)
    warnings = []

    pages_needing_ocr = [
        i for i, text in enumerate(updated_pages)
        if len(text.strip()) < MIN_PAGE_CHARS
    ]

    if not pages_needing_ocr:
        return updated_pages, warnings

    # Check that the local OCR engine is installed.
    try:
        pytesseract.get_tesseract_version()
    except TesseractNotFoundError as exc:
        raise OCRUnavailableError(
            "Scanned PDF detected, but Tesseract OCR is not "
            "installed or could not be found. Install Tesseract "
            "and configure its executable path to extract text "
            "from scanned documents."
        ) from exc

    try:
        pdf = fitz.open(str(pdf_path))
    except Exception as exc:
        raise RuntimeError(
            "The PDF could not be opened for OCR."
        ) from exc

    try:
        for index in pages_needing_ocr:

            page_number = index + 1

            try:
                page = pdf.load_page(index)

                # Render PDF page at 300 DPI.
                scale = OCR_DPI / 72
                pix = page.get_pixmap(
                    matrix=fitz.Matrix(scale, scale),
                    alpha=False
                )

                image = Image.open(
                    io.BytesIO(pix.tobytes("png"))
                )

                # Perform local OCR.
                recognized_text = pytesseract.image_to_string(
                    image,
                    lang="eng",
                    config="--psm 3"
                ).strip()

                if recognized_text:
                    updated_pages[index] = recognized_text
                else:
                    warnings.append(
                        "Page %d: OCR could not recognize readable text."
                        % page_number
                    )

            except TesseractNotFoundError as exc:
                raise OCRUnavailableError(
                    "Tesseract OCR became unavailable during processing."
                ) from exc

            except Exception as exc:
                warnings.append(
                    "Page %d: OCR failed (%s)."
                    % (page_number, type(exc).__name__)
                )

    finally:
        pdf.close()

    return updated_pages, warnings
