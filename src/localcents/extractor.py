from pathlib import Path

import pdfplumber
from pypdf.errors import PdfReadError as PyPdfReadError

from localcents.errors import (
    EmptyPdfError,
    ImageBasedPdfError,
    PasswordProtectedError,
    PdfReadError,
)
from localcents.schemas import PageContent, PdfType


def detect_pdf_type(pdf_path: Path) -> PdfType:
    """Classify the PDF file to determine processing routing.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        PdfType: The classification of the PDF.

    Raises:
        PdfReadError: If the file cannot be opened.
    """
    try:
        with pdfplumber.open(pdf_path) as pdf:
            if not pdf.pages:
                return PdfType.EMPTY

            # Check for text in the first few pages
            has_text = False
            for i in range(min(3, len(pdf.pages))):
                page_text = pdf.pages[i].extract_text()
                if page_text and page_text.strip():
                    has_text = True
                    break

            if not has_text:
                return PdfType.IMAGE_BASED

            return PdfType.TEXT_BASED

    except PyPdfReadError as e:
        if "password" in str(e).lower():
            return PdfType.PASSWORD_PROTECTED
        raise PdfReadError(f"Failed to read PDF: {e}") from e
    except Exception as e:
        raise PdfReadError(f"An unexpected error occurred: {e}") from e


def extract_pages(pdf_path: Path) -> list[PageContent]:
    """Extract text and table rows from each page of a PDF.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        List[PageContent]: A list of objects containing text and tables per page.

    Raises:
        PasswordProtectedError: If the PDF is password-protected.
        ImageBasedPdfError: If no text is extractable.
        EmptyPdfError: If the PDF has no pages.
        PdfReadError: For other reading failures.
    """
    pdf_type = detect_pdf_type(pdf_path)

    if pdf_type == PdfType.PASSWORD_PROTECTED:
        raise PasswordProtectedError(f"PDF is password protected: {pdf_path.name}")
    if pdf_type == PdfType.EMPTY:
        raise EmptyPdfError(f"PDF is empty: {pdf_path.name}")
    if pdf_type == PdfType.IMAGE_BASED:
        raise ImageBasedPdfError(
            f"PDF appears to be image-based/scanned: {pdf_path.name}. "
            "OCR preprocessing is required."
        )

    results: list[PageContent] = []

    try:
        with pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                # Extract text
                text = page.extract_text() or ""

                # Extract tables
                tables = page.extract_tables()
                rows: list[list[str]] = []
                if tables:
                    for table in tables:
                        for row in table:
                            # Filter out None and convert to string
                            rows.append(
                                [str(cell) if cell is not None else "" for cell in row]
                            )

                results.append(
                    PageContent(
                        page_number=i + 1,
                        raw_text=text,
                        table_rows=rows,
                    )
                )

        return results

    except Exception as e:
        raise PdfReadError(f"Error extracting pages from {pdf_path.name}: {e}") from e
