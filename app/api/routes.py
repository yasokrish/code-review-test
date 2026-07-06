import json
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request

from app.api.dependencies import (
    create_github_client,
    create_review_workflow,
    get_env_github_client,
    get_env_review_workflow,
    get_settings,
    get_webhook_service,
    require_github_env_config,
)
from app.github.exceptions import GitHubAuthError, GitHubError, GitHubNotFoundError
from app.models.github import PullRequest, WebhookPayload
from app.models.repository import (
    ConnectRepositoryResponse,
    RepositoryConfig,
    ReviewPRRequest,
)
from app.models.review import ReviewResult
from app.ollama.client import OllamaClient
from app.ollama.exceptions import OllamaError
from app.services.webhook_service import WebhookService
from app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()

# GitHub health status values returned by GET /health
GITHUB_STATUS_OK = "ok"
GITHUB_STATUS_DYNAMIC = "dynamic"
GITHUB_STATUS_ERROR = "error"


def _github_http_exception(exc: GitHubError) -> HTTPException:
    status = exc.status_code or 502
    return HTTPException(status_code=status, detail=str(exc))


def _resolve_github_health_status() -> dict[str, Any]:
    """Report GitHub readiness. Dynamic mode does not require .env credentials."""
    settings = get_settings()
    if settings.has_github_env_config():
        try:
            get_env_github_client().check_connection()
            return {"github": GITHUB_STATUS_OK}
        except GitHubError as exc:
            return {
                "github": GITHUB_STATUS_ERROR,
                "github_error": str(exc),
                "status": "degraded",
            }
    return {"github": GITHUB_STATUS_DYNAMIC}


@router.get("/health")
def health_check() -> dict[str, Any]:
    from app.api.dependencies import get_ollama_client

    status: dict[str, Any] = {"status": "ok", "ollama": "unknown"}
    status.update(_resolve_github_health_status())

    try:
        ollama: OllamaClient = get_ollama_client()
        tags = ollama.check_health()
        model_available = ollama.is_model_available()
        status["ollama"] = "ok" if model_available else "model_missing"
        status["ollama_models"] = [m.get("name") for m in tags.get("models", [])]
        if not model_available:
            status["status"] = "degraded"
            status["ollama_warning"] = f"Model '{ollama.model}' not found. Run: ollama pull {ollama.model}"
    except OllamaError as exc:
        status["ollama"] = "error"
        status["ollama_error"] = str(exc)
        status["status"] = "degraded"

    if status.get("status") != "degraded" and status.get("github") == GITHUB_STATUS_ERROR:
        status["status"] = "degraded"

    return status


@router.post("/connect-repository", response_model=ConnectRepositoryResponse)
def connect_repository(config: RepositoryConfig) -> ConnectRepositoryResponse:
    logger.info("Repository connection requested for %s/%s", config.owner, config.repository)
    try:
        client = create_github_client(config)
        client.validate_repository_access()
        return ConnectRepositoryResponse(
            success=True,
            repository=f"{config.owner}/{config.repository}",
        )
    except GitHubNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except GitHubAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except GitHubError as exc:
        raise _github_http_exception(exc) from exc


@router.post("/repository/pull-requests", response_model=list[PullRequest])
def list_repository_pull_requests(config: RepositoryConfig) -> list[PullRequest]:
    try:
        return create_github_client(config).list_open_pull_requests()
    except GitHubNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except GitHubAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except GitHubError as exc:
        raise _github_http_exception(exc) from exc


@router.post("/review/pr", response_model=ReviewResult)
def review_pull_request_with_config(request: ReviewPRRequest) -> ReviewResult:
    logger.info(
        "Dynamic review triggered for PR #%d on %s/%s",
        request.pr_number,
        request.owner,
        request.repository,
    )
    try:
        github = create_github_client(request)
        workflow = create_review_workflow(github)
        return workflow.review_pull_request(request.pr_number)
    except GitHubNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except GitHubAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except GitHubError as exc:
        raise _github_http_exception(exc) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


# --- Legacy env-based endpoints (optional .env GitHub config; not used by dynamic frontend) ---


@router.get("/repository/info")
def get_repository_info() -> dict[str, Any]:
    settings = require_github_env_config()
    owner = settings.github_owner
    repository = settings.github_repository
    return {
        "owner": owner,
        "repository": repository,
        "html_url": f"https://github.com/{owner}/{repository}",
    }


@router.get("/pull-requests", response_model=list[PullRequest])
def list_pull_requests() -> list[PullRequest]:
    try:
        require_github_env_config()
        return get_env_github_client().list_open_pull_requests()
    except GitHubAuthError as exc:
        raise _github_http_exception(exc) from exc
    except GitHubError as exc:
        raise _github_http_exception(exc) from exc


@router.post("/review/pr/{pr_number}", response_model=ReviewResult)
def review_pull_request_legacy(pr_number: int) -> ReviewResult:
    logger.info("Legacy env-based review triggered for PR #%d", pr_number)
    try:
        require_github_env_config()
        workflow = get_env_review_workflow()
        return workflow.review_pull_request(pr_number)
    except GitHubNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except GitHubAuthError as exc:
        raise _github_http_exception(exc) from exc
    except GitHubError as exc:
        raise _github_http_exception(exc) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/review/repository")
def review_repository_legacy() -> dict[str, Any]:
    logger.info("Legacy env-based repository review triggered")
    try:
        require_github_env_config()
        workflow = get_env_review_workflow()
        results = workflow.review_repository()
        return {
            "reviewed_count": len(results),
            "results": [r.model_dump() for r in results],
        }
    except GitHubAuthError as exc:
        raise _github_http_exception(exc) from exc
    except GitHubError as exc:
        raise _github_http_exception(exc) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


# --- Webhook (env-based GitHub config required) ---


def _run_webhook_review(pr_number: int) -> None:
    try:
        require_github_env_config()
        workflow = get_env_review_workflow()
        workflow.review_pull_request(pr_number)
    except Exception as exc:
        logger.error("Background review failed for PR #%d: %s", pr_number, exc, exc_info=True)


@router.post("/webhook/github", status_code=202)
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_event: str | None = Header(default=None),
    webhook_service: WebhookService = Depends(get_webhook_service),
) -> dict[str, str]:
    body = await request.body()

    if not webhook_service.verify_signature(body, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        payload_data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON payload") from exc

    payload = WebhookPayload.from_api(payload_data)
    event_type = x_github_event or ""

    if not webhook_service.should_process_event(event_type, payload):
        return {"status": "ignored", "message": f"Event {event_type}/{payload.action} not processed"}

    pr_number = payload.pull_request_number
    assert pr_number is not None

    logger.info("Webhook triggered review for PR #%d (action: %s)", pr_number, payload.action)
    background_tasks.add_task(_run_webhook_review, pr_number)

    return {"status": "accepted", "message": f"Review queued for PR #{pr_number}"}
