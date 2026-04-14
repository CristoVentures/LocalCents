"""Pipeline orchestration."""

from datetime import date as Date
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from localcents.errors import (
    LlmParsingError,
    OllamaConnectionError,
    PasswordProtectedError,
)
from localcents.pipeline import _infer_year_from_pages, process_statement
from localcents.schemas import PageContent, Transaction, TransactionType


def test_infer_year_from_pages_finds_year() -> None:
    pages = [
        PageContent(
            page_number=1,
            raw_text="Statement Period: 01/01/2025 - 01/31/2025",
            table_rows=[],
        )
    ]
    assert _infer_year_from_pages(pages) == 2025


def test_infer_year_from_pages_none() -> None:
    pages = [PageContent(page_number=1, raw_text="no digits like this", table_rows=[])]
    assert _infer_year_from_pages(pages) is None


def test_process_statement_writes_csv(
    sample_statement_pdf: Path, tmp_path: Path, mock_llm_client: MagicMock
) -> None:
    out = tmp_path / "out.csv"
    result = process_statement(
        sample_statement_pdf,
        out,
        settings=None,
        client=mock_llm_client,
        year=2025,
    )
    assert result.transactions_found == 3
    assert out.is_file()


def test_process_statement_skips_llm_parse_errors(tmp_path: Path) -> None:
    pages = [
        PageContent(page_number=1, raw_text="a", table_rows=[]),
        PageContent(page_number=2, raw_text="b", table_rows=[]),
    ]
    ok = Transaction(
        txn_date=Date(2025, 1, 1),
        description="OK",
        amount=Decimal("10.00"),
        txn_type=TransactionType.DEBIT,
    )

    with (
        patch("localcents.pipeline.extract_pages", return_value=pages),
        patch(
            "localcents.pipeline.parse_transactions",
            side_effect=[LlmParsingError("bad json"), [ok]],
        ),
    ):
        out = tmp_path / "out.csv"
        result = process_statement(tmp_path / "dummy.pdf", out)
    assert result.pages_skipped == 1
    assert result.pages_processed == 1
    assert result.transactions_found == 1
    assert out.is_file()


def test_process_statement_raises_on_ollama_down(tmp_path: Path) -> None:
    pages = [PageContent(page_number=1, raw_text="x", table_rows=[])]
    with (
        patch("localcents.pipeline.extract_pages", return_value=pages),
        patch(
            "localcents.pipeline.parse_transactions",
            side_effect=OllamaConnectionError("down"),
        ),
        pytest.raises(OllamaConnectionError),
    ):
        process_statement(tmp_path / "x.pdf", tmp_path / "o.csv")


def test_process_statement_propagates_pdf_errors(tmp_path: Path) -> None:
    with (
        patch(
            "localcents.pipeline.extract_pages",
            side_effect=PasswordProtectedError("locked"),
        ),
        pytest.raises(PasswordProtectedError),
    ):
        process_statement(tmp_path / "x.pdf", tmp_path / "o.csv")


def test_process_statement_warns_on_empty_transactions(
    tmp_path: Path, mock_llm_client: MagicMock
) -> None:
    empty_json = '{"transactions": []}'
    mock_llm_client.chat.return_value = MagicMock(message=MagicMock(content=empty_json))
    pages = [PageContent(page_number=1, raw_text="x", table_rows=[])]
    with patch("localcents.pipeline.extract_pages", return_value=pages):
        result = process_statement(
            tmp_path / "x.pdf",
            tmp_path / "out.csv",
            client=mock_llm_client,
        )
    assert result.transactions_found == 0
    assert any("no transactions" in e for e in result.errors)
