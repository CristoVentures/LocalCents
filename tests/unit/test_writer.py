"""CSV and Polars writer."""

from datetime import date as Date
from decimal import Decimal
from pathlib import Path

import polars as pl

from localcents.schemas import Transaction, TransactionType
from localcents.writer import transactions_to_dataframe, write_csv


def test_transactions_to_dataframe_empty() -> None:
    df = transactions_to_dataframe([])
    assert df.is_empty()
    assert set(df.columns) == {"date", "description", "amount", "type"}


def test_transactions_to_dataframe_sorts_by_date(tmp_path: Path) -> None:
    txs = [
        Transaction(
            txn_date=Date(2025, 3, 1),
            description="Later",
            amount=Decimal("1.00"),
            txn_type=TransactionType.DEBIT,
        ),
        Transaction(
            txn_date=Date(2025, 1, 1),
            description="Earlier",
            amount=Decimal("2.00"),
            txn_type=TransactionType.CREDIT,
        ),
    ]
    df = transactions_to_dataframe(txs)
    dates = df["date"].to_list()
    assert dates == [Date(2025, 1, 1), Date(2025, 3, 1)]


def test_write_csv_roundtrip(tmp_path: Path) -> None:
    df = pl.DataFrame(
        {
            "date": [Date(2025, 1, 1)],
            "description": ["Test"],
            "amount": [Decimal("10.00")],
            "type": ["debit"],
        }
    )
    out = tmp_path / "out.csv"
    path = write_csv(df, out)
    assert path == out
    assert out.read_text().strip().splitlines()[0].lower().startswith("date")
