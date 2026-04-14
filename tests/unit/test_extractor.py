"""PDF extraction and classification."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from pypdf.errors import PdfReadError as PyPdfReadError

from localcents.errors import (
    EmptyPdfError,
    ImageBasedPdfError,
    PasswordProtectedError,
    PdfReadError,
)
from localcents.extractor import detect_pdf_type, extract_pages
from localcents.schemas import PdfType


def test_detect_pdf_type_text_based(sample_statement_pdf: Path) -> None:
    assert detect_pdf_type(sample_statement_pdf) == PdfType.TEXT_BASED


def test_extract_pages_sample(sample_statement_pdf: Path) -> None:
    pages = extract_pages(sample_statement_pdf)
    assert len(pages) >= 1
    assert "ACME Bank" in pages[0].raw_text
    assert pages[0].page_number == 1


@patch("localcents.extractor.detect_pdf_type", return_value=PdfType.IMAGE_BASED)
def test_extract_pages_image_based(mock_detect: MagicMock, tmp_path: Path) -> None:
    p = tmp_path / "scan.pdf"
    p.write_bytes(b"x")
    with pytest.raises(ImageBasedPdfError):
        extract_pages(p)
    mock_detect.assert_called_once()


@patch("localcents.extractor.pdfplumber.open")
def test_detect_pdf_type_password(mock_open: MagicMock, tmp_path: Path) -> None:
    mock_open.side_effect = PyPdfReadError("Password required")
    p = tmp_path / "fake.pdf"
    p.write_bytes(b"x")
    assert detect_pdf_type(p) == PdfType.PASSWORD_PROTECTED


@patch("localcents.extractor.pdfplumber.open")
def test_detect_pdf_type_empty_pages(mock_open: MagicMock, tmp_path: Path) -> None:
    pdf = MagicMock()
    pdf.pages = []
    pdf.__enter__ = MagicMock(return_value=pdf)
    pdf.__exit__ = MagicMock(return_value=False)
    mock_open.return_value = pdf
    p = tmp_path / "empty_pages.pdf"
    p.write_bytes(b"x")
    assert detect_pdf_type(p) == PdfType.EMPTY


@patch("localcents.extractor.detect_pdf_type", return_value=PdfType.PASSWORD_PROTECTED)
def test_extract_pages_password_protected(
    mock_detect: MagicMock, tmp_path: Path
) -> None:
    p = tmp_path / "pw.pdf"
    p.write_bytes(b"x")
    with pytest.raises(PasswordProtectedError):
        extract_pages(p)
    mock_detect.assert_called_once()


@patch("localcents.extractor.detect_pdf_type", return_value=PdfType.EMPTY)
def test_extract_pages_empty(mock_detect: MagicMock, tmp_path: Path) -> None:
    p = tmp_path / "empty_doc.pdf"
    p.write_bytes(b"x")
    with pytest.raises(EmptyPdfError):
        extract_pages(p)
    mock_detect.assert_called_once()


@patch("localcents.extractor.detect_pdf_type", return_value=PdfType.TEXT_BASED)
@patch("localcents.extractor.pdfplumber.open")
def test_extract_pages_corrupt(
    mock_open: MagicMock, mock_detect: MagicMock, tmp_path: Path
) -> None:
    mock_open.side_effect = RuntimeError("boom")
    p = tmp_path / "bad.pdf"
    p.write_bytes(b"x")
    with pytest.raises(PdfReadError):
        extract_pages(p)
    mock_detect.assert_called_once()


@patch("localcents.extractor.pdfplumber.open")
def test_detect_pdf_type_corrupt(mock_open: MagicMock, tmp_path: Path) -> None:
    mock_open.side_effect = RuntimeError("boom")
    p = tmp_path / "bad.pdf"
    p.write_bytes(b"x")
    with pytest.raises(PdfReadError):
        detect_pdf_type(p)
