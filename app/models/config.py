from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    github_token: str = Field(..., alias="GITHUB_TOKEN")
    github_owner: str = Field(..., alias="GITHUB_OWNER")
    github_repository: str = Field(..., alias="GITHUB_REPOSITORY")
    github_webhook_secret: str = Field(..., alias="GITHUB_WEBHOOK_SECRET")

    ollama_host: str = Field(default="http://localhost:11434", alias="OLLAMA_HOST")
    ollama_model: str = Field(default="mistral", alias="OLLAMA_MODEL")
    ollama_timeout_seconds: int = Field(default=120, alias="OLLAMA_TIMEOUT_SECONDS")
    ollama_max_retries: int = Field(default=3, alias="OLLAMA_MAX_RETRIES")

    max_diff_chars_per_chunk: int = Field(default=12000, alias="MAX_DIFF_CHARS_PER_CHUNK")
    max_files_per_pr: int = Field(default=30, alias="MAX_FILES_PER_PR")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")


@lru_cache
def get_settings() -> Settings:
    return Settings()
