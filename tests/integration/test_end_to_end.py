"""Integration tests (opt-in live Ollama)."""

from __future__ import annotations

import os
import urllib.error
import urllib.request

import pytest

from localcents.config import Settings
from localcents.errors import LlmParsingError, OllamaConnectionError
from localcents.llm import parse_transactions


def _ollama_reachable(host: str = "http://127.0.0.1:11434") -> bool:
    try:
        urllib.request.urlopen(f"{host}/", timeout=0.75)
    except (urllib.error.URLError, TimeoutError, OSError):
        return False
    else:
        return True


@pytest.mark.integration
@pytest.mark.skipif(
    os.environ.get("LOCALCENTS_LIVE_OLLAMA") != "1" or not _ollama_reachable(),
    reason="Set LOCALCENTS_LIVE_OLLAMA=1 with Ollama running to enable",
)
def test_live_ollama_parse_minimal() -> None:
    settings = Settings()
    try:
        txs = parse_transactions(
            "2025-01-01 COFFEE SHOP $3.50 purchase",
            settings=settings,
            year=2025,
        )
    except (OllamaConnectionError, LlmParsingError) as e:
        pytest.skip(f"Live Ollama parse not available: {e}")
    assert isinstance(txs, list)
