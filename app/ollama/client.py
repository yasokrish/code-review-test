import time
from typing import Any

import requests

from app.models.config import Settings
from app.ollama.exceptions import (
    OllamaConnectionError,
    OllamaError,
    OllamaResponseError,
    OllamaTimeoutError,
)
from app.utils.logging import get_logger

logger = get_logger(__name__)


class OllamaClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.ollama_host.rstrip("/")
        self.model = settings.ollama_model
        self.timeout = settings.ollama_timeout_seconds
        self.max_retries = settings.ollama_max_retries

    def generate(self, prompt: str, json_mode: bool = True) -> str:
        url = f"{self.base_url}/api/generate"
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }
        if json_mode:
            payload["format"] = "json"

        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                response = requests.post(url, json=payload, timeout=self.timeout)
                return self._parse_response(response)
            except requests.Timeout as exc:
                last_error = OllamaTimeoutError(f"Ollama request timed out after {self.timeout}s")
                logger.warning("Ollama timeout (attempt %d): %s", attempt + 1, exc)
            except requests.ConnectionError as exc:
                last_error = OllamaConnectionError(f"Cannot connect to Ollama at {self.base_url}: {exc}")
                logger.warning("Ollama connection error (attempt %d): %s", attempt + 1, exc)
            except OllamaResponseError:
                raise
            except OllamaError as exc:
                last_error = exc
                logger.warning("Ollama error (attempt %d): %s", attempt + 1, exc)

            if attempt < self.max_retries - 1:
                wait = 2**attempt
                time.sleep(wait)

        raise last_error  # type: ignore[misc]

    def _parse_response(self, response: requests.Response) -> str:
        if response.status_code >= 500:
            raise OllamaError(f"Ollama server error {response.status_code}: {response.text}", response.status_code)
        if not response.ok:
            raise OllamaError(f"Ollama API error {response.status_code}: {response.text}", response.status_code)

        data = response.json()
        text = data.get("response", "").strip()
        if not text:
            raise OllamaResponseError("Ollama returned an empty response")
        return text

    def check_health(self) -> dict[str, Any]:
        """Check Ollama connectivity and list available models."""
        url = f"{self.base_url}/api/tags"
        try:
            response = requests.get(url, timeout=10)
            if not response.ok:
                raise OllamaError(f"Ollama health check failed: {response.status_code}")
            return response.json()
        except requests.ConnectionError as exc:
            raise OllamaConnectionError(f"Cannot connect to Ollama at {self.base_url}: {exc}") from exc
        except requests.Timeout as exc:
            raise OllamaTimeoutError("Ollama health check timed out") from exc

    def is_model_available(self) -> bool:
        try:
            tags = self.check_health()
            models = [m.get("name", "").split(":")[0] for m in tags.get("models", [])]
            return self.model.split(":")[0] in models
        except OllamaError:
            return False
