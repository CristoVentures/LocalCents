"""Pydantic schema validation."""

from datetime import date as Date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from localcents.schemas import Transaction, TransactionList, TransactionType


def test_transaction_valid() -> None:
    t = Transaction(
        txn_date=Date(2025, 1, 5),
        description="COFFEE SHOP",
        amount=Decimal("12.34"),
        txn_type=TransactionType.DEBIT,
    )
    assert t.amount == Decimal("12.34")


def test_transaction_rejects_negative_amount() -> None:
    with pytest.raises(ValidationError):
        Transaction(
            txn_date=Date(2025, 1, 5),
            description="X",
            amount=Decimal("-1.00"),
            txn_type=TransactionType.DEBIT,
        )


def test_transaction_list_roundtrip() -> None:
    data = {
        "transactions": [
            {
                "date": "2025-02-01",
                "description": "A",
                "amount": "10.00",
                "type": "credit",
            }
        ]
    }
    tl = TransactionList.model_validate(data)
    assert len(tl.transactions) == 1
    assert tl.transactions[0].txn_type == TransactionType.CREDIT
