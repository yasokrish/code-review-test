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
    settings = Settings(ENABLE_AI_ENHANCEMENT=False)
    engine = ReviewEngine(MagicMock())
    workflow = ReviewWorkflow(settings, mock_github, engine)

    result = workflow.review_pull_request(1)

    assert len(result.findings) >= 2
    assert any(f.severity == Severity.CRITICAL for f in result.findings)
    assert "Fast static scan" in result.summary
    mock_github.create_pull_request_review.assert_called_once()
    engine.ollama.generate.assert_not_called()


def test_fast_review_returns_static_when_ai_times_out(mock_github):
    mock_ollama = MagicMock()
    mock_ollama.generate.side_effect = OllamaTimeoutError("timed out")

    settings = Settings(ENABLE_AI_ENHANCEMENT=True, OLLAMA_AI_TIMEOUT_SECONDS=30)
    engine = ReviewEngine(mock_ollama)
    workflow = ReviewWorkflow(settings, mock_github, engine)

    result = workflow.review_pull_request(1)

    assert len(result.findings) >= 2
    assert any(f.issue_type == IssueType.SECURITY for f in result.findings)
    mock_github.create_pull_request_review.assert_called_once()
