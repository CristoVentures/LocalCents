"""Exception hierarchy for LocalCents."""


class LocalCentsError(Exception):
    """Base exception for all LocalCents errors."""


class PdfReadError(LocalCentsError):
    """Raised when a PDF file cannot be opened or read."""


class PasswordProtectedError(PdfReadError):
    """Raised when a PDF requires a password to open."""


class ImageBasedPdfError(PdfReadError):
    """Raised when a PDF contains only scanned images (no extractable text)."""


class EmptyPdfError(PdfReadError):
    """Raised when a PDF contains no pages or no text content."""


class OllamaConnectionError(LocalCentsError):
    """Raised when Ollama is unreachable at the configured host."""


class LlmParsingError(LocalCentsError):
    """Raised when the LLM returns un-parseable output after all retries."""
