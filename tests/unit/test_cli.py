"""Typer CLI."""

from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from localcents.cli import app
from localcents.errors import OllamaConnectionError, PasswordProtectedError
from localcents.schemas import ProcessingResult


def test_cli_help() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "LocalCents" in result.stdout


def test_cli_config_command() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["config"])
    assert result.exit_code == 0
    assert "ollama_host" in result.stdout


def test_cli_convert_success(tmp_path: Path) -> None:
    pdf = tmp_path / "stmt.pdf"
    pdf.write_bytes(b"%PDF-1.4 minimal")
    out = tmp_path / "out.csv"
    proc = ProcessingResult(
        input_path=str(pdf),
        output_path=str(out),
        pages_processed=1,
        transactions_found=2,
        pages_skipped=0,
        errors=[],
    )
    with patch("localcents.cli.process_statement", return_value=proc):
        runner = CliRunner()
        result = runner.invoke(app, ["convert", str(pdf), "-o", str(out)])
    assert result.exit_code == 0
    assert "Conversion Summary" in result.stdout


def test_cli_convert_localcents_error(tmp_path: Path) -> None:
    pdf = tmp_path / "stmt.pdf"
    pdf.write_bytes(b"%PDF-1.4 minimal")
    out = tmp_path / "out.csv"
    with patch(
        "localcents.cli.process_statement",
        side_effect=PasswordProtectedError("locked"),
    ):
        runner = CliRunner()
        result = runner.invoke(app, ["convert", str(pdf), "-o", str(out)])
    assert result.exit_code == 1
    assert "LocalCents Error" in result.stdout


def test_cli_convert_ollama_connection(tmp_path: Path) -> None:
    pdf = tmp_path / "stmt.pdf"
    pdf.write_bytes(b"%PDF-1.4 minimal")
    out = tmp_path / "out.csv"
    with patch(
        "localcents.cli.process_statement",
        side_effect=OllamaConnectionError("down"),
    ):
        runner = CliRunner()
        result = runner.invoke(app, ["convert", str(pdf), "-o", str(out)])
    assert result.exit_code == 1


def test_cli_convert_partial_warnings(tmp_path: Path) -> None:
    pdf = tmp_path / "stmt.pdf"
    pdf.write_bytes(b"%PDF-1.4 minimal")
    out = tmp_path / "out.csv"
    proc = ProcessingResult(
        input_path=str(pdf),
        output_path=str(out),
        pages_processed=1,
        transactions_found=1,
        pages_skipped=1,
        errors=["Page 2: oops"],
    )
    with patch("localcents.cli.process_statement", return_value=proc):
        runner = CliRunner()
        result = runner.invoke(app, ["convert", str(pdf), "-o", str(out)])
    assert result.exit_code == 0
    assert "Warnings" in result.stdout


def test_cli_convert_passes_model_and_host_overrides(tmp_path: Path) -> None:
    pdf = tmp_path / "stmt.pdf"
    pdf.write_bytes(b"%PDF-1.4 minimal")
    out = tmp_path / "out.csv"
    proc = ProcessingResult(
        input_path=str(pdf),
        output_path=str(out),
        pages_processed=1,
        transactions_found=1,
        pages_skipped=0,
        errors=[],
    )
    with patch("localcents.cli.process_statement", return_value=proc) as mock_ps:
        runner = CliRunner()
        result = runner.invoke(
            app,
            [
                "convert",
                str(pdf),
                "-o",
                str(out),
                "--model",
                "custom-model",
                "--host",
                "http://ollama:11434",
            ],
        )
    assert result.exit_code == 0
    kwargs = mock_ps.call_args.kwargs
    assert kwargs["settings"].model_name == "custom-model"
    assert kwargs["settings"].ollama_host == "http://ollama:11434"


def test_cli_convert_critical_failure(tmp_path: Path) -> None:
    pdf = tmp_path / "stmt.pdf"
    pdf.write_bytes(b"%PDF-1.4 minimal")
    out = tmp_path / "out.csv"
    proc = ProcessingResult(
        input_path=str(pdf),
        output_path=str(out),
        pages_processed=0,
        transactions_found=0,
        pages_skipped=2,
        errors=["Page 1: bad", "Page 2: bad"],
    )
    with patch("localcents.cli.process_statement", return_value=proc):
        runner = CliRunner()
        result = runner.invoke(app, ["convert", str(pdf), "-o", str(out)])
    assert result.exit_code == 1
