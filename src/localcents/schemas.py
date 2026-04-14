from datetime import date as Date
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class TransactionType(StrEnum):
    """Whether money flowed in or out."""

    DEBIT = "debit"
    CREDIT = "credit"


class Transaction(BaseModel):
    """A single financial transaction from a statement."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        frozen=True,
        populate_by_name=True,
    )

    txn_date: Date = Field(
        alias="date",
        description="Transaction date in YYYY-MM-DD format",
    )
    description: Annotated[
        str,
        Field(
            min_length=1,
            max_length=500,
            description="Merchant name or transaction description",
        ),
    ]
    amount: Annotated[
        Decimal,
        Field(
            ge=0,
            decimal_places=2,
            description="Transaction amount in dollars (always positive)",
        ),
    ]
    txn_type: TransactionType = Field(
        alias="type",
        description="Whether this is a debit (charge) or credit (payment/refund)",
    )


class TransactionList(BaseModel):
    """Wrapper for LLM output — a list of transactions from one page."""

    model_config = ConfigDict(frozen=True)
    transactions: list[Transaction]


class PageContent(BaseModel):
    """Raw extraction result from a single PDF page."""

    page_number: int
    raw_text: str
    table_rows: list[list[str]] = Field(default_factory=list)


class PdfType(StrEnum):
    """Classification of a PDF file for routing logic."""

    TEXT_BASED = "text_based"
    IMAGE_BASED = "image_based"
    PASSWORD_PROTECTED = "password_protected"
    EMPTY = "empty"


class ProcessingResult(BaseModel):
    """Summary returned by the pipeline after processing a statement."""

    model_config = ConfigDict(frozen=True)

    input_path: str
    output_path: str
    pages_processed: int
    transactions_found: int
    pages_skipped: int = 0
    errors: list[str] = Field(default_factory=list)
