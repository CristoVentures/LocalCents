from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Protocol

from pydantic import ValidationError

from localcents.errors import LlmParsingError, OllamaConnectionError
from localcents.schemas import Transaction, TransactionList

if TYPE_CHECKING:
    from localcents.config import Settings


class LlmClient(Protocol):
    """Protocol for any LLM backend. Swap Ollama for vLLM/llama.cpp by
    writing a new adapter that satisfies this interface."""

    def chat(
        self,
        model: str,
        messages: list[dict[str, str]],
        format: dict[str, object],
        options: dict[str, object] | None = None,
    ) -> object:
        """Send a chat request and return a response with .message.content."""
        ...


def _extract_chat_content(response: object) -> str:
    """Normalize Ollama (and test mock) chat responses to a string body."""
    msg = getattr(response, "message", None)
    if msg is not None:
        content = getattr(msg, "content", None)
        if content is not None and not callable(content):
            return str(content).strip()
        if isinstance(msg, dict):
            raw = msg.get("content")
            if raw is not None:
                return str(raw).strip()
    return ""


class OllamaClient:
    """Default LlmClient implementation backed by the official Ollama library."""

    def __init__(self, host: str = "http://localhost:11434") -> None:
        import ollama

        self._host = host
        self._client = ollama.Client(host=host)

    def chat(
        self,
        model: str,
        messages: list[dict[str, str]],
        format: dict[str, object],
        options: dict[str, object] | None = None,
    ) -> object:
        try:
            return self._client.chat(
                model=model,
                messages=messages,
                format=format,
                options=options or {},
            )
        except (ConnectionError, TimeoutError, OSError) as e:
            raise OllamaConnectionError(
                f"Failed to connect to Ollama at {self._host}: {e}"
            ) from e
        except Exception as e:
            err = str(e).lower()
            if any(
                token in err
                for token in (
                    "connection refused",
                    "failed to establish",
                    "name or service not known",
                    "nodename nor servname",
                    "timed out",
                    "timeout",
                )
            ):
                raise OllamaConnectionError(
                    f"Failed to connect to Ollama at {self._host}: {e}"
                ) from e
            raise


def parse_transactions(
    page_text: str,
    settings: Settings | None = None,
    client: LlmClient | None = None,
    year: int | None = None,
) -> list[Transaction]:
    """Send page text to LLM, return validated Transaction objects.

    Args:
        page_text: Raw text extracted from a single PDF page.
        settings: App config (model name, temperature, retries).
        client: LLM backend — defaults to OllamaClient if not provided.
        year: Optional year to inject into the system prompt for date disambiguation.

    Returns:
        list[Transaction] — validated financial transactions.

    Raises:
        OllamaConnectionError: If the LLM backend is unreachable.
        LlmParsingError: If JSON parsing fails after max_retries.
    """
    from localcents.config import Settings as SettingsCls

    resolved_settings = settings or SettingsCls()

    if client is None:
        client = OllamaClient(host=resolved_settings.ollama_host)

    current_year = year if year is not None else datetime.now().year
    year_instruction = (
        f"Assume all transactions occurred in the year {current_year} "
        "unless explicitly stated otherwise in the text."
    )

    system_prompt = (
        "You are an expert financial data parser. Extract transaction information "
        "from the following bank/credit card statement text. Output strictly JSON "
        "following the provided schema. "
        "Rules: "
        "- 'date' must be in YYYY-MM-DD format. "
        "- 'amount' must be a positive decimal. "
        "- 'type' must be 'debit' (for charges/outputs) or 'credit' "
        "(for payments/refunds/inputs). "
        f"- {year_instruction}"
    )

    user_prompt = f"Extract transactions from this text:\n\n{page_text}"

    messages: list[dict[str, str]] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    json_format = TransactionList.model_json_schema()

    last_error = ""
    for attempt in range(resolved_settings.max_retries):
        try:
            response = client.chat(
                model=resolved_settings.model_name,
                messages=messages,
                format=json_format,
                options={"temperature": resolved_settings.temperature},
            )

            content = _extract_chat_content(response)
            if not content:
                raise ValueError("Empty model response")

            data = json.loads(content)
            transaction_list = TransactionList.model_validate(data)
            return transaction_list.transactions

        except (json.JSONDecodeError, ValueError, ValidationError) as e:
            last_error = f"Attempt {attempt + 1} failed: {e}"
            messages.append({"role": "assistant", "content": f"I had an error: {e}"})
            messages.append(
                {"role": "user", "content": "Please retry with valid JSON output."}
            )
            continue

    raise LlmParsingError(
        f"Failed to parse transactions after {resolved_settings.max_retries} attempts. "
        f"Last error: {last_error}"
    )
