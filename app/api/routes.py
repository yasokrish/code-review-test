import json
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request

from app.api.dependencies import get_review_workflow, get_webhook_service
from app.github.exceptions import GitHubAuthError, GitHubError, GitHubNotFoundError
from app.models.github import WebhookPayload
from app.models.review import ReviewResult
from app.ollama.client import OllamaClient
from app.ollama.exceptions import OllamaError
from app.services.review_workflow import ReviewWorkflow
from app.services.webhook_service import WebhookService
from app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, Any]:
    from app.api.dependencies import get_github_client, get_ollama_client

    status: dict[str, Any] = {"status": "ok", "github": "unknown", "ollama": "unknown"}

    try:
        get_github_client().check_connection()
        status["github"] = "ok"
    except GitHubError as exc:
        status["github"] = "error"
        status["github_error"] = str(exc)
        status["status"] = "degraded"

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

    return status


@router.post("/review/pr/{pr_number}", response_model=ReviewResult)
def review_pull_request(
    pr_number: int,
    workflow: ReviewWorkflow = Depends(get_review_workflow),
) -> ReviewResult:
    logger.info("Manual review triggered for PR #%d", pr_number)
    try:
        return workflow.review_pull_request(pr_number)
    except GitHubNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except GitHubAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except GitHubError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/review/repository")
def review_repository(
    workflow: ReviewWorkflow = Depends(get_review_workflow),
) -> dict[str, Any]:
    logger.info("Manual repository review triggered")
    try:
        results = workflow.review_repository()
        return {
            "reviewed_count": len(results),
            "results": [r.model_dump() for r in results],
        }
    except GitHubAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except GitHubError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def _run_webhook_review(pr_number: int) -> None:
    try:
        workflow = get_review_workflow()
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
