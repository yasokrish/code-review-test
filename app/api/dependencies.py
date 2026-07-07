from functools import lru_cache

from app.github.client import GitHubClient
from app.github.exceptions import GitHubAuthError
from app.models.config import Settings, get_settings
from app.models.repository import RepositoryConfig
from app.ollama.client import OllamaClient
from app.services.review_engine import ReviewEngine
from app.services.review_workflow import ReviewWorkflow
from app.services.webhook_service import WebhookService


@lru_cache
def get_ollama_client() -> OllamaClient:
    return OllamaClient(get_settings())


@lru_cache
def get_review_engine() -> ReviewEngine:
    return ReviewEngine(get_ollama_client())


def create_github_client(config: RepositoryConfig) -> GitHubClient:
    """Build a GitHub client from per-request credentials (never reads .env)."""
    return GitHubClient.from_config(config)


def create_review_workflow(github: GitHubClient) -> ReviewWorkflow:
    """Build a review workflow for dynamic/manual reviews using the supplied GitHub client."""
    return ReviewWorkflow(get_settings(), github, get_review_engine())


def get_env_github_client() -> GitHubClient:
    """GitHub client from .env — used only by webhooks and legacy env-based endpoints."""
    return GitHubClient.from_settings(get_settings())


def get_env_review_workflow() -> ReviewWorkflow:
    """Review workflow from .env — used only by webhooks and legacy env-based endpoints."""
    return create_review_workflow(get_env_github_client())


# Backward-compatible aliases for webhook/legacy paths
get_github_client = get_env_github_client
get_review_workflow = get_env_review_workflow


@lru_cache
def get_webhook_service() -> WebhookService:
    settings = get_settings()
    secret = settings.github_webhook_secret or ""
    return WebhookService(secret)


def require_github_env_config(settings: Settings | None = None) -> Settings:
    """Require .env GitHub credentials — webhooks and legacy env endpoints only."""
    settings = settings or get_settings()
    if not settings.has_github_env_config():
        raise GitHubAuthError("GitHub not configured in environment", status_code=503)
    return settings
