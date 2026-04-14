"""Shared fixtures: synthetic PDFs (reportlab) and mock LLM client."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


@pytest.fixture
def sample_statement_pdf(tmp_path: Path) -> Path:
    """Generate a synthetic bank statement PDF with known transactions."""
    pdf_path = tmp_path / "test_statement.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=letter)

    c.drawString(72, 750, "ACME Bank — Monthly Statement")
    c.drawString(72, 735, "Statement Period: 01/01/2025 - 01/31/2025")

    y = 700
    c.drawString(72, y, "Date        Description              Amount")
    c.drawString(72, y - 5, "─" * 55)

    transactions = [
        ("01/05", "GROCERY MART", "$42.99"),
        ("01/12", "GAS STATION", "$35.50"),
        ("01/20", "ONLINE PAYMENT - THANK YOU", "-$500.00"),
    ]

    for i, (date, desc, amount) in enumerate(transactions):
        row_y = y - 20 - (i * 15)
        c.drawString(72, row_y, f"{date}      {desc:<25} {amount}")

    c.save()
    return pdf_path


@pytest.fixture
def empty_pdf(tmp_path: Path) -> Path:
    """Generate a PDF with no drawn text (blank page)."""
    pdf_path = tmp_path / "empty.pdf"
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    c.save()
    return pdf_path


@pytest.fixture
def mock_llm_client() -> MagicMock:
    """Mock LlmClient that returns known transaction JSON."""
    client = MagicMock()
    response = MagicMock()
    response.message.content = json.dumps(
        {
            "transactions": [
                {
                    "date": "2025-01-05",
                    "description": "GROCERY MART",
                    "amount": "42.99",
                    "type": "debit",
                },
                {
                    "date": "2025-01-12",
                    "description": "GAS STATION",
                    "amount": "35.50",
                    "type": "debit",
                },
                {
                    "date": "2025-01-20",
                    "description": "ONLINE PAYMENT - THANK YOU",
                    "amount": "500.00",
                    "type": "credit",
                },
            ]
        }
    )
    client.chat.return_value = response
    return client
