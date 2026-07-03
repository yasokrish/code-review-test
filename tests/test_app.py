import hashlib
import hmac
import json

from unittest.mock import MagicMock, patch

import pytest

from app.models.github import PullRequest
from app.models.review import IssueType, ReviewFinding, Severity
from app.services.review_engine import ReviewEngine


def test_verify_valid_signature():
    from app.services.webhook_service import WebhookService

    secret = "my-secret"
    body = b'{"action":"opened"}'
    sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

    service = WebhookService(secret)
    assert service.verify_signature(body, sig) is True


def test_verify_invalid_signature():
    from app.services.webhook_service import WebhookService

    service = WebhookService("my-secret")
    assert service.verify_signature(b"{}", "sha256=invalid") is False
    assert service.verify_signature(b"{}", None) is False


def test_should_process_pull_request_opened():
    from app.models.github import WebhookPayload
    from app.services.webhook_service import WebhookService

    service = WebhookService("secret")
    payload = WebhookPayload(action="opened", pull_request_number=42)
    assert service.should_process_event("pull_request", payload) is True


def test_should_ignore_non_pr_events():
    from app.models.github import WebhookPayload
    from app.services.webhook_service import WebhookService

    service = WebhookService("secret")
    payload = WebhookPayload(action="opened", pull_request_number=42)
    assert service.should_process_event("push", payload) is False


def test_chunk_patch_small():
    from app.utils.diff_utils import chunk_patch

    patch = "line1\nline2\n"
    assert chunk_patch(patch, 100) == [patch]


def test_chunk_patch_large():
    from app.utils.diff_utils import chunk_patch

    patch = "a" * 5000 + "\n" + "b" * 5000
    chunks = chunk_patch(patch, 6000)
    assert len(chunks) == 2


def test_format_review_body():
    from app.models.review import ReviewResult
    from app.utils.formatting import format_review_body

    result = ReviewResult(
        pr_number=1,
        summary="Looks good overall.",
        findings=[
            ReviewFinding(
                issue_type=IssueType.BUG,
                severity=Severity.HIGH,
                file="app/main.py",
                explanation="Potential null reference",
                recommendation="Add null check",
                suggested_fix="if x is not None:",
            )
        ],
        files_reviewed=["app/main.py"],
    )
    body = format_review_body(result)
    assert "AI Code Review" in body
    assert "Potential null reference" in body
    assert "HIGH" in body


def test_review_engine_parses_json():
    mock_ollama = MagicMock()
    mock_ollama.generate.return_value = json.dumps({
        "summary": "Good changes",
        "findings": [{
            "issue_type": "quality",
            "severity": "low",
            "file": "test.py",
            "explanation": "Minor style issue",
            "recommendation": "Use snake_case",
            "suggested_fix": "",
        }],
    })

    engine = ReviewEngine(mock_ollama)
    pr = PullRequest(number=1, title="Test PR", state="open", html_url="http://example.com", head_sha="abc123")
    summary, findings = engine.analyze_chunk(pr, "test.py", "modified", "+print('hello')")

    assert summary == "Good changes"
    assert len(findings) == 1
    assert findings[0].severity == Severity.LOW


@patch("app.api.dependencies.get_github_client")
@patch("app.api.dependencies.get_ollama_client")
def test_health_endpoint(mock_ollama, mock_github, client):
    mock_github.return_value.check_connection.return_value = True
    mock_ollama.return_value.check_health.return_value = {"models": [{"name": "mistral"}]}
    mock_ollama.return_value.is_model_available.return_value = True
    mock_ollama.return_value.model = "mistral"

    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_review_pr_endpoint(client):
    from unittest.mock import MagicMock

    from app.api.dependencies import get_review_workflow
    from app.models.review import ReviewResult

    mock_workflow = MagicMock()
    mock_workflow.review_pull_request.return_value = ReviewResult(
        pr_number=5,
        summary="All good",
        github_review_id=100,
    )
    client.app.dependency_overrides[get_review_workflow] = lambda: mock_workflow

    response = client.post("/review/pr/5")
    assert response.status_code == 200
    assert response.json()["pr_number"] == 5

    client.app.dependency_overrides.clear()


def test_webhook_invalid_signature(client):
    response = client.post(
        "/webhook/github",
        content=b"{}",
        headers={
            "X-GitHub-Event": "pull_request",
            "X-Hub-Signature-256": "sha256=invalid",
        },
    )
    assert response.status_code == 401


@patch("app.api.routes._run_webhook_review")
def test_webhook_accepts_pr_opened(mock_review, client):
    secret = "test-webhook-secret"
    payload = {
        "action": "opened",
        "pull_request": {"number": 10},
    }
    body = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

    response = client.post(
        "/webhook/github",
        content=body,
        headers={
            "X-GitHub-Event": "pull_request",
            "X-Hub-Signature-256": sig,
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 202
    assert response.json()["status"] == "accepted"
