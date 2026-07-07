from unittest.mock import MagicMock

import pytest

from app.models.config import Settings
from app.models.github import ChangedFile, PullRequest
from app.models.review import IssueType, Severity
from app.ollama.exceptions import OllamaTimeoutError
from app.services.review_engine import ReviewEngine
from app.services.review_workflow import ReviewWorkflow

VULNERABLE_PATCH = """@@ -0,0 +1,10 @@
+import os
+
+user_input = input("Enter command: ")
+os.system(user_input)
+
+password = "admin123"
+
+def login(password):
+    if password == "admin123":
+        print("Login Success")"""


@pytest.fixture
def mock_github():
    github = MagicMock()
    github.get_pull_request.return_value = PullRequest(
        number=1,
        title="Add vulnerable code",
        state="open",
        html_url="https://github.com/acme/repo/pull/1",
        head_sha="abc123",
    )
    github.get_pull_request_files.return_value = [
        ChangedFile(
            filename="vulnerable.py",
            status="added",
            patch=VULNERABLE_PATCH,
            additions=10,
            deletions=0,
            changes=10,
        )
    ]
    github.create_pull_request_review.return_value = {
        "id": 99,
        "html_url": "https://github.com/acme/repo/pull/1#review-99",
    }
    return github


def test_fast_review_static_only_when_ai_disabled(mock_github):
    settings = Settings(ENABLE_AI_ENHANCEMENT=False, REALTIME_REVIEW_MODE=False)
    engine = ReviewEngine(MagicMock())
    workflow = ReviewWorkflow(settings, mock_github, engine)

    result = workflow.review_pull_request(1)

    assert len(result.findings) >= 2
    assert any(f.severity == Severity.CRITICAL for f in result.findings)
    assert "Production security review found" in result.summary or "Real-time scan complete" in result.summary
    mock_github.create_pull_request_review.assert_called_once()
    engine.ollama.generate.assert_not_called()


def test_fast_review_returns_static_when_ai_times_out(mock_github):
    mock_ollama = MagicMock()
    mock_ollama.generate.side_effect = OllamaTimeoutError("timed out")

    settings = Settings(ENABLE_AI_ENHANCEMENT=True, OLLAMA_AI_TIMEOUT_SECONDS=30, REALTIME_REVIEW_MODE=False)
    engine = ReviewEngine(mock_ollama)
    workflow = ReviewWorkflow(settings, mock_github, engine)

    result = workflow.review_pull_request(1)

    assert len(result.findings) >= 2
    assert any(f.issue_type == IssueType.SECURITY for f in result.findings)
    mock_github.create_pull_request_review.assert_called_once()


def test_review_prioritizes_payment_service_over_lockfile(mock_github):
    mock_github.get_pull_request_files.return_value = [
        ChangedFile(filename="package-lock.json", status="modified", patch="+{}", changes=1),
        ChangedFile(filename=".gitignore", status="modified", patch="+node_modules", changes=1),
        ChangedFile(
            filename="app/services/payment_service.py",
            status="added",
            patch=VULNERABLE_PATCH,
            changes=10,
        ),
        ChangedFile(filename="frontend/index.html", status="added", patch="+<html>", changes=1),
    ]
    settings = Settings(ENABLE_AI_ENHANCEMENT=False, MAX_FILES_PER_PR=2)
    workflow = ReviewWorkflow(settings, mock_github, ReviewEngine(MagicMock()))

    result = workflow.review_pull_request(1)

    assert "app/services/payment_service.py" in result.files_reviewed
    assert "package-lock.json" not in result.files_reviewed
    assert len(result.findings) >= 2


def test_review_fetches_content_when_github_omits_patch(mock_github):
    payment_patch = """@@ -0,0 +1,3 @@
+api_key = "sk_live_abc123"
+def charge(card_number):
+    logger.info("card=%s", card_number)"""
    mock_github.get_pull_request_files.return_value = [
        ChangedFile(filename="app/services/payment_service.py", status="added", patch=None, changes=3),
    ]
    mock_github.get_file_content.return_value = (
        'api_key = "sk_live_abc123"\n'
        "def charge(card_number):\n"
        '    logger.info("card=%s", card_number)\n'
    )
    workflow = ReviewWorkflow(Settings(ENABLE_AI_ENHANCEMENT=False), mock_github, ReviewEngine(MagicMock()))

    result = workflow.review_pull_request(1)

    mock_github.get_file_content.assert_called_once_with("app/services/payment_service.py", "abc123")
    assert "app/services/payment_service.py" in result.files_reviewed
    assert len(result.findings) >= 2


def test_realtime_mode_defers_ai(mock_github):
    settings = Settings(ENABLE_AI_ENHANCEMENT=True, REALTIME_REVIEW_MODE=True)
    engine = ReviewEngine(MagicMock())
    workflow = ReviewWorkflow(settings, mock_github, engine)

    result = workflow.review_pull_request(1, defer_ai=True)

    assert result.ai_status == "enhancing"
    assert "Real-time scan complete" in result.summary
    assert len(result.findings) >= 2
    engine.ollama.generate.assert_not_called()
