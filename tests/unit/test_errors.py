"""Exception hierarchy sanity checks."""

from localcents.errors import (
    EmptyPdfError,
    ImageBasedPdfError,
    LlmParsingError,
    LocalCentsError,
    OllamaConnectionError,
    PasswordProtectedError,
    PdfReadError,
)


def test_exception_inheritance() -> None:
    assert issubclass(PdfReadError, LocalCentsError)
    assert issubclass(PasswordProtectedError, PdfReadError)
    assert issubclass(ImageBasedPdfError, PdfReadError)
    assert issubclass(EmptyPdfError, PdfReadError)
    assert issubclass(OllamaConnectionError, LocalCentsError)
    assert issubclass(LlmParsingError, LocalCentsError)
