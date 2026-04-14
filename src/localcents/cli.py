from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from localcents.config import Settings
from localcents.errors import LocalCentsError
from localcents.pipeline import process_statement

app = typer.Typer(
    name="localcents",
    help=(
        "[bold green]LocalCents[/bold green]: Privacy-first PDF-to-CSV "
        "converter powered by local LLMs."
    ),
    rich_markup_mode="rich",
)
console = Console()


@app.command()
def convert(
    input_pdf: Path = typer.Argument(
        ..., help="Path to the bank/credit card statement PDF."
    ),
    output_csv: Path = typer.Option(
        Path("output.csv"), "--output", "-o", help="Target path for the CSV file."
    ),
    model: str | None = typer.Option(
        None, "--model", "-m", help="Override the default Ollama model name."
    ),
    year: int | None = typer.Option(
        None,
        "--year",
        "-y",
        help=(
            "Assume all transactions occurred in this year (resolves MM/DD ambiguity)."
        ),
    ),
    host: str | None = typer.Option(
        None, "--host", help="Override the default Ollama host URL."
    ),
) -> None:
    """[bold]Convert[/bold] a bank/credit card PDF statement to structured CSV."""

    overrides: dict[str, Any] = {}
    if model:
        overrides["model_name"] = model
    if host:
        overrides["ollama_host"] = host
    settings = Settings(**overrides)

    console.print(
        Panel.fit(
            f"[bold blue]LocalCents Pipeline[/bold blue]\n"
            f"Input:  [cyan]{input_pdf}[/cyan]\n"
            f"Output: [cyan]{output_csv}[/cyan]\n"
            f"Model:  [yellow]{settings.model_name}[/yellow]",
            title="Processing Started",
            border_style="blue",
        )
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task(description="Parsing statement...", total=None)

        try:
            result = process_statement(
                pdf_path=input_pdf,
                output_path=output_csv,
                settings=settings,
                year=year,
            )
        except LocalCentsError as e:
            console.print(
                Panel(
                    str(e),
                    title="[bold red]LocalCents Error[/bold red]",
                    border_style="red",
                )
            )
            raise typer.Exit(code=1) from e

        progress.update(task, completed=True)

    if result.errors and not result.transactions_found:
        # Critical failure
        console.print(
            Panel(
                "\n".join(result.errors),
                title="[bold red]Pipeline Failed[/bold red]",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)

    # Success (or partial success)
    summary_table = Table(
        title="Conversion Summary", border_style="green", show_header=True
    )
    summary_table.add_column("Metric", style="bold")
    summary_table.add_column("Value")

    summary_table.add_row("Pages Processed", str(result.pages_processed))
    summary_table.add_row(
        "Transactions Found", f"[bold green]{result.transactions_found}[/bold green]"
    )
    summary_table.add_row("Pages Skipped/Errors", f"[red]{result.pages_skipped}[/red]")

    console.print(summary_table)

    if result.errors:
        console.print("\n[yellow]Warnings encountered during processing:[/yellow]")
        for err in result.errors:
            console.print(f"  [red]•[/red] {err}")

    done = (
        f"\n[bold green]✔[/bold green] Success! CSV saved to: "
        f"[cyan]{result.output_path}[/cyan]\n"
    )
    console.print(done)


@app.command()
def config() -> None:
    """Display current application settings."""
    settings = Settings()
    table = Table(title="LocalCents Settings", show_header=True, border_style="magenta")
    table.add_column("Option", style="bold")
    table.add_column("Value")

    for field, value in settings.model_dump().items():
        table.add_row(field, str(value))

    console.print(table)


if __name__ == "__main__":
    app()
