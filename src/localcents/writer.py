from pathlib import Path

import polars as pl

from localcents.schemas import Transaction


def transactions_to_dataframe(transactions: list[Transaction]) -> pl.DataFrame:
    """Convert Pydantic Transaction models to a Polars DataFrame.

    Args:
        transactions: List of validated Transaction objects.

    Returns:
        pl.DataFrame: A Polars DataFrame containing transaction data.
    """
    if not transactions:
        return pl.DataFrame(
            schema={
                "date": pl.Date,
                "description": pl.String,
                "amount": pl.Decimal,
                "type": pl.String,
            }
        )

    # Convert to list of dicts for Polars
    data = [t.model_dump(by_alias=True) for t in transactions]

    df = pl.DataFrame(data)

    # Ensure correct types and sorting
    if not df.is_empty():
        df = df.with_columns(
            pl.col("date").cast(pl.Date),
            pl.col("amount").cast(pl.Decimal(precision=None, scale=2)),
        ).sort("date")

    return df


def write_csv(df: pl.DataFrame, output_path: Path) -> Path:
    """Write Polars DataFrame to CSV. Returns the output path.

    Args:
        df: The Polars DataFrame to export.
        output_path: Target path for the CSV file.

    Returns:
        Path: The confirmed output path.
    """
    # Create parent directories if they don't exist
    output_path.parent.mkdir(parents=True, exist_ok=True)

    df.write_csv(output_path)
    return output_path
