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
        overall_risk="HIGH",
        issue_counts={"critical": 0, "high": 1, "medium": 0, "low": 0, "info": 0},
        categories_checked=["Security", "SQL Injection"],
        findings=[
            ReviewFinding(
                issue_type=IssueType.BUG,
                severity=Severity.HIGH,
                category="Logic Bugs",
                file="app/main.py",
                line=42,
                explanation="Potential null reference",
                impact="Users may see 500 errors.",
                production_risk="Outage risk under load.",
                recommendation="Add null check",
                suggested_fix="if x is not None:",
            )
        ],
        files_reviewed=["app/main.py"],
    )
    body = format_review_body(result)
    assert "AI Code Review" in body
    assert "Overall Risk" in body
    assert "Potential null reference" in body
    assert "Production Risk" in body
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
    summary, findings = engine.analyze_pull_request(
        pr,
        [("test.py", "modified", "+print('hello')")],
    )[:2]

    assert summary == "Good changes"
    assert len(findings) == 1
    assert findings[0].severity == Severity.LOW


@patch("app.api.dependencies.get_ollama_client")
@patch("app.api.routes.get_env_github_client")
def test_health_endpoint_env_configured(mock_github, mock_ollama, client):
    mock_github.return_value.check_connection.return_value = True
    mock_ollama.return_value.check_health.return_value = {"models": [{"name": "mistral"}]}
    mock_ollama.return_value.is_model_available.return_value = True
    mock_ollama.return_value.model = "mistral"

    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["github"] == "ok"


@patch("app.api.routes.get_settings")
@patch("app.api.dependencies.get_ollama_client")
def test_health_endpoint_dynamic_mode(mock_ollama, mock_settings, client):
    mock_settings.return_value.has_github_env_config.return_value = False
    mock_ollama.return_value.check_health.return_value = {"models": [{"name": "mistral"}]}
    mock_ollama.return_value.is_model_available.return_value = True
    mock_ollama.return_value.model = "mistral"

    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["github"] == "dynamic"
    assert data["status"] == "ok"


@patch("app.api.routes.require_github_env_config")
def test_repository_info_endpoint(mock_require, client):
    from app.models.config import Settings

    settings = Settings(
        GITHUB_TOKEN="token",
        GITHUB_OWNER="acme",
        GITHUB_REPOSITORY="my-repo",
    )
    mock_require.return_value = settings

    response = client.get("/repository/info")
    assert response.status_code == 200
    data = response.json()
    assert data["owner"] == "acme"
    assert data["repository"] == "my-repo"
    assert data["html_url"] == "https://github.com/acme/my-repo"


@patch("app.api.routes.require_github_env_config")
@patch("app.api.routes.get_env_github_client")
def test_list_pull_requests_endpoint(mock_github, mock_require, client):
    mock_github.return_value.list_open_pull_requests.return_value = [
        PullRequest(
            number=7,
            title="Add feature",
            state="open",
            html_url="https://github.com/acme/repo/pull/7",
            head_sha="abc",
            user_login="dev",
        )
    ]

    response = client.get("/pull-requests")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["number"] == 7
    assert data[0]["title"] == "Add feature"


@patch("app.api.routes.get_env_review_workflow")
@patch("app.api.routes.require_github_env_config")
def test_review_pr_legacy_endpoint(mock_require, mock_get_workflow, client):
    from app.models.review import ReviewResult

    mock_workflow = MagicMock()
    mock_workflow.review_pull_request.return_value = ReviewResult(
        pr_number=5,
        summary="All good",
        github_review_id=100,
    )
    mock_get_workflow.return_value = mock_workflow

    response = client.post("/review/pr/5")
    assert response.status_code == 200
    assert response.json()["pr_number"] == 5


@patch("app.api.routes.create_github_client")
def test_connect_repository_endpoint(mock_create_client, client):
    mock_client = MagicMock()
    mock_client.validate_repository_access.return_value = {"full_name": "acme/my-repo"}
    mock_create_client.return_value = mock_client

    response = client.post(
        "/connect-repository",
        json={
            "owner": "acme",
            "repository": "my-repo",
            "github_token": "ghp_test",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["repository"] == "acme/my-repo"


@patch("app.api.routes.create_review_workflow")
@patch("app.api.routes.create_github_client")
def test_review_pr_with_config_endpoint(mock_create_client, mock_create_workflow, client):
    from app.models.review import ReviewResult

    mock_workflow = MagicMock()
    mock_workflow.review_pull_request.return_value = ReviewResult(
        pr_number=12,
        summary="Review complete",
    )
    mock_create_workflow.return_value = mock_workflow

    response = client.post(
        "/review/pr",
        json={
            "owner": "microsoft",
            "repository": "vscode",
            "github_token": "ghp_test",
            "pr_number": 12,
        },
    )
    assert response.status_code == 200
    assert response.json()["pr_number"] == 12
    mock_workflow.review_pull_request.assert_called_once_with(12, defer_ai=True)


@patch("app.api.routes.create_github_client")
def test_review_pr_dynamic_does_not_use_env_config(mock_create_client, client):
    """POST /review/pr must use from_config credentials, never .env."""
    from app.models.review import ReviewResult

    mock_github = MagicMock()
    mock_create_client.return_value = mock_github

    with patch("app.api.routes.create_review_workflow") as mock_workflow_factory:
        mock_workflow = MagicMock()
        mock_workflow.review_pull_request.return_value = ReviewResult(
            pr_number=1,
            summary="done",
        )
        mock_workflow_factory.return_value = mock_workflow

        response = client.post(
            "/review/pr",
            json={
                "owner": "acme",
                "repository": "app",
                "github_token": "ghp_dynamic",
                "pr_number": 1,
            },
        )

    assert response.status_code == 200
    mock_create_client.assert_called_once()
    config_arg = mock_create_client.call_args[0][0]
    assert config_arg.owner == "acme"
    assert config_arg.repository == "app"
    assert config_arg.github_token == "ghp_dynamic"
    mock_workflow_factory.assert_called_once_with(mock_github)


@patch("app.api.routes.create_github_client")
def test_list_repository_pull_requests_endpoint(mock_create_client, client):
    mock_client = MagicMock()
    mock_client.list_open_pull_requests.return_value = [
        PullRequest(
            number=3,
            title="Fix bug",
            state="open",
            html_url="https://github.com/acme/repo/pull/3",
            head_sha="def",
        )
    ]
    mock_create_client.return_value = mock_client

    response = client.post(
        "/repository/pull-requests",
        json={
            "owner": "acme",
            "repository": "repo",
            "github_token": "ghp_test",
        },
    )
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["number"] == 3


@patch("app.api.routes.require_github_env_config")
def test_legacy_pull_requests_503_when_env_missing(mock_require, client):
    from app.github.exceptions import GitHubAuthError

    mock_require.side_effect = GitHubAuthError("GitHub not configured in environment", status_code=503)

    response = client.get("/pull-requests")
    assert response.status_code == 503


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
