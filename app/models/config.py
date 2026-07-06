from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    github_token: Optional[str] = Field(default=None, alias="GITHUB_TOKEN")
    github_owner: Optional[str] = Field(default=None, alias="GITHUB_OWNER")
    github_repository: Optional[str] = Field(default=None, alias="GITHUB_REPOSITORY")
    github_webhook_secret: Optional[str] = Field(default=None, alias="GITHUB_WEBHOOK_SECRET")

    ollama_host: str = Field(default="http://localhost:11434", alias="OLLAMA_HOST")
    ollama_model: str = Field(default="mistral", alias="OLLAMA_MODEL")
    ollama_timeout_seconds: int = Field(default=600, alias="OLLAMA_TIMEOUT_SECONDS")
    ollama_max_retries: int = Field(default=2, alias="OLLAMA_MAX_RETRIES")
    ollama_num_predict: int = Field(default=512, alias="OLLAMA_NUM_PREDICT")
    ollama_num_ctx: int = Field(default=2048, alias="OLLAMA_NUM_CTX")

    max_diff_chars_per_chunk: int = Field(default=8000, alias="MAX_DIFF_CHARS_PER_CHUNK")
    max_files_per_pr: int = Field(default=15, alias="MAX_FILES_PER_PR")
    max_chunks_per_file: int = Field(default=3, alias="MAX_CHUNKS_PER_FILE")
    max_ollama_calls_per_pr: int = Field(default=12, alias="MAX_OLLAMA_CALLS_PER_PR")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    frontend_origin: str = Field(default="http://localhost:5173", alias="FRONTEND_ORIGIN")

    def has_github_env_config(self) -> bool:
        return bool(self.github_token and self.github_owner and self.github_repository)


@lru_cache
def get_settings() -> Settings:
    return Settings()
