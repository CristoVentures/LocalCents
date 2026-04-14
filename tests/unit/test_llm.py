"""LLM client and transaction parsing."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from localcents.config import Settings
from localcents.errors import LlmParsingError, OllamaConnectionError
from localcents.llm import OllamaClient, _extract_chat_content, parse_transactions


def test_extract_chat_content_from_message_object() -> None:
    msg = MagicMock()
    msg.content = '{"a": 1}'
    resp = MagicMock()
    resp.message = msg
    assert _extract_chat_content(resp) == '{"a": 1}'


def test_extract_chat_content_dict_message() -> None:
    resp = MagicMock()
    resp.message = {"content": "hello"}
    assert _extract_chat_content(resp) == "hello"


def test_parse_transactions_success(mock_llm_client: MagicMock) -> None:
    settings = Settings(max_retries=2)
    txs = parse_transactions("some text", settings=settings, client=mock_llm_client)
    assert len(txs) == 3
    assert txs[0].description == "GROCERY MART"


def test_parse_transactions_retries_then_success(mock_llm_client: MagicMock) -> None:
    bad = MagicMock()
    bad.message.content = "not-json"
    good = MagicMock()
    good.message.content = json.dumps(
        {
            "transactions": [
                {
                    "date": "2025-01-01",
                    "description": "OK",
                    "amount": "1.00",
                    "type": "debit",
                }
            ]
        }
    )
    mock_llm_client.chat.side_effect = [bad, good]
    settings = Settings(max_retries=3)
    txs = parse_transactions("x", settings=settings, client=mock_llm_client)
    assert len(txs) == 1


def test_parse_transactions_llm_parsing_error(mock_llm_client: MagicMock) -> None:
    mock_llm_client.chat.return_value = MagicMock(message=MagicMock(content="not-json"))
    settings = Settings(max_retries=2)
    with pytest.raises(LlmParsingError):
        parse_transactions("x", settings=settings, client=mock_llm_client)


def test_parse_transactions_validation_retry(mock_llm_client: MagicMock) -> None:
    bad = MagicMock()
    bad.message.content = json.dumps(
        {
            "transactions": [
                {"date": "nope", "description": "x", "amount": "1", "type": "debit"}
            ]
        }
    )
    good = MagicMock()
    good.message.content = json.dumps(
        {
            "transactions": [
                {
                    "date": "2025-01-01",
                    "description": "OK",
                    "amount": "1.00",
                    "type": "debit",
                }
            ]
        }
    )
    mock_llm_client.chat.side_effect = [bad, good]
    settings = Settings(max_retries=3)
    txs = parse_transactions("x", settings=settings, client=mock_llm_client)
    assert len(txs) == 1


def test_parse_transactions_empty_response(mock_llm_client: MagicMock) -> None:
    mock_llm_client.chat.return_value = MagicMock(message=MagicMock(content="   "))
    settings = Settings(max_retries=2)
    with pytest.raises(LlmParsingError):
        parse_transactions("x", settings=settings, client=mock_llm_client)


def test_parse_transactions_default_settings(mock_llm_client: MagicMock) -> None:
    txs = parse_transactions("x", settings=None, client=mock_llm_client)
    assert len(txs) == 3


@patch("ollama.Client", autospec=True)
def test_ollama_client_connection_error(mock_client_cls: MagicMock) -> None:
    instance = mock_client_cls.return_value
    instance.chat.side_effect = ConnectionError("refused")
    client = OllamaClient(host="http://localhost:11434")
    with pytest.raises(OllamaConnectionError):
        client.chat("m", [], {})


@patch("ollama.Client", autospec=True)
def test_ollama_client_heuristic_connection(mock_client_cls: MagicMock) -> None:
    instance = mock_client_cls.return_value
    instance.chat.side_effect = ValueError("connection refused to host")
    client = OllamaClient(host="http://example:11434")
    with pytest.raises(OllamaConnectionError):
        client.chat("m", [], {})


@patch("ollama.Client", autospec=True)
def test_ollama_client_other_error_reraised(mock_client_cls: MagicMock) -> None:
    instance = mock_client_cls.return_value
    instance.chat.side_effect = ValueError("something else")
    client = OllamaClient(host="http://localhost:11434")
    with pytest.raises(ValueError, match="something else"):
        client.chat("m", [], {})


def test_parse_transactions_propagates_ollama_connection(
    mock_llm_client: MagicMock,
) -> None:
    mock_llm_client.chat.side_effect = OllamaConnectionError("down")
    settings = Settings(max_retries=2)
    with pytest.raises(OllamaConnectionError):
        parse_transactions("x", settings=settings, client=mock_llm_client)


def test_parse_transactions_stub_protocol_client() -> None:
    payload = {
        "transactions": [
            {
                "date": "2025-06-01",
                "description": "STUB MERCHANT",
                "amount": "4.00",
                "type": "debit",
            }
        ]
    }

    class StubLlm:
        def chat(
            self,
            model: str,
            messages: list[dict[str, str]],
            format: dict[str, object],
            options: dict[str, object] | None = None,
        ) -> object:
            return SimpleNamespace(
                message=SimpleNamespace(content=json.dumps(payload)),
            )

    settings = Settings(max_retries=2)
    txs = parse_transactions("statement text", settings=settings, client=StubLlm())
    assert len(txs) == 1
    assert txs[0].description == "STUB MERCHANT"
