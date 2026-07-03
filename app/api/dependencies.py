from functools import lru_cache

from app.github.client import GitHubClient
from app.models.config import Settings, get_settings
from app.ollama.client import OllamaClient
from app.services.review_engine import ReviewEngine
from app.services.review_workflow import ReviewWorkflow
from app.services.webhook_service import WebhookService


@lru_cache
def get_github_client() -> GitHubClient:
    return GitHubClient(get_settings())


@lru_cache
def get_ollama_client() -> OllamaClient:
    return OllamaClient(get_settings())


@lru_cache
def get_review_engine() -> ReviewEngine:
    return ReviewEngine(get_ollama_client())


@lru_cache
def get_review_workflow() -> ReviewWorkflow:
    settings = get_settings()
    return ReviewWorkflow(settings, get_github_client(), get_review_engine())


@lru_cache
def get_webhook_service() -> WebhookService:
    settings = get_settings()
    return WebhookService(settings.github_webhook_secret)
