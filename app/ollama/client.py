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
        self.num_predict = settings.ollama_num_predict
        self.num_ctx = settings.ollama_num_ctx

    def _request_timeout(self) -> tuple[float, float]:
        """(connect seconds, read seconds) for requests."""
        return (15.0, float(self.timeout))

    def warmup(self) -> None:
        """Load the model into memory so the first review is faster."""
        url = f"{self.base_url}/api/generate"
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": "ok",
            "stream": False,
            "keep_alive": "30m",
            "options": {"num_predict": 1, "num_ctx": 512},
        }
        logger.info("Warming up Ollama model %s", self.model)
        try:
            response = requests.post(url, json=payload, timeout=(15.0, 300.0))
            if response.ok:
                logger.info("Ollama model %s warmed up", self.model)
            else:
                logger.warning("Ollama warmup returned %s", response.status_code)
        except requests.RequestException as exc:
            logger.warning("Ollama warmup failed: %s", exc)

    def generate(self, prompt: str, json_mode: bool = True, timeout_seconds: int | None = None) -> str:
        read_timeout = float(timeout_seconds if timeout_seconds is not None else self.timeout)
        url = f"{self.base_url}/api/generate"
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "30m",
            "options": {
                "num_predict": self.num_predict,
                "num_ctx": self.num_ctx,
                "temperature": 0.1,
            },
        }
        if json_mode:
            payload["format"] = "json"

        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    url,
                    json=payload,
                    timeout=(15.0, read_timeout),
                )
                return self._parse_response(response)
            except requests.Timeout as exc:
                raise OllamaTimeoutError(
                    f"Ollama request timed out after {int(read_timeout)}s."
                ) from exc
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
            model_base = self.model.split(":")[0]
            for m in tags.get("models", []):
                name = m.get("name", "")
                if name == self.model or name.split(":")[0] == model_base:
                    return True
            return False
        except OllamaError:
            return False
