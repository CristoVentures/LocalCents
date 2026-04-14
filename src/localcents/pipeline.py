from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from localcents.config import Settings
from localcents.errors import LlmParsingError, OllamaConnectionError
from localcents.extractor import extract_pages
from localcents.llm import LlmClient, parse_transactions
from localcents.schemas import PageContent, ProcessingResult, Transaction
from localcents.writer import transactions_to_dataframe, write_csv


def _infer_year_from_pages(pages: list[PageContent]) -> int | None:
    """Pick a statement year hinted in headers (e.g. 'Statement Period: 01/01/2025')."""
    text = "\n".join(p.raw_text for p in pages)
    years = [int(m) for m in re.findall(r"\b(20[0-9]{2})\b", text)]
    if not years:
        return None
    year, count = Counter(years).most_common(1)[0]
    if count >= 1 and 1990 <= year <= 2100:
        return year
    return None


def process_statement(
    pdf_path: Path,
    output_path: Path,
    settings: Settings | None = None,
    client: LlmClient | None = None,
    year: int | None = None,
) -> ProcessingResult:
    """Full pipeline: PDF → extract → LLM parse → validate → CSV.

    This is the single entry point for both CLI and (future) API.

    Args:
        pdf_path: Path to the input PDF statement.
        output_path: Path to the target CSV file.
        settings: Application configuration (model, host, etc.).
        client: Optional LLM client (for mocking/alternative backends).
        year: Optional year to disambiguate MM/DD dates (CLI ``--year``).

    Returns:
        ProcessingResult: Summary of the pipeline's execution.

    Raises:
        LocalCentsError: If the PDF cannot be processed (e.g. password,
            image-only, corrupt) or Ollama is unreachable.
    """
    if settings is None:
        settings = Settings()

    errors: list[str] = []
    all_transactions: list[Transaction] = []
    pages_processed = 0
    pages_skipped = 0

    page_contents = extract_pages(pdf_path)

    resolution_year = (
        year if year is not None else _infer_year_from_pages(page_contents)
    )
    if resolution_year is None:
        resolution_year = datetime.now().year

    for page in page_contents:
        try:
            transactions = parse_transactions(
                page.raw_text,
                settings=settings,
                client=client,
                year=resolution_year,
            )
        except OllamaConnectionError:
            raise
        except LlmParsingError as e:
            errors.append(f"Page {page.page_number}: {e}")
            pages_skipped += 1
            continue

        if not transactions:
            errors.append(f"Page {page.page_number}: no transactions extracted")

        all_transactions.extend(transactions)
        pages_processed += 1

    if all_transactions:
        df = transactions_to_dataframe(all_transactions)
        write_csv(df, output_path)

    return ProcessingResult(
        input_path=str(pdf_path),
        output_path=str(output_path),
        pages_processed=pages_processed,
        transactions_found=len(all_transactions),
        pages_skipped=pages_skipped,
        errors=errors,
    )
