class OllamaError(Exception):
    """Base exception for Ollama API errors."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class OllamaConnectionError(OllamaError):
    """Cannot connect to Ollama server."""


class OllamaTimeoutError(OllamaError):
    """Ollama request timed out."""


class OllamaResponseError(OllamaError):
    """Invalid or empty response from Ollama."""
