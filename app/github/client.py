import base64
import time
from typing import Any
from urllib.parse import quote

import requests

from app.github.exceptions import (
    GitHubAuthError,
    GitHubError,
    GitHubNotFoundError,
    GitHubRateLimitError,
    GitHubValidationError,
)
from app.models.config import Settings
from app.models.github import ChangedFile, PullRequest
from app.models.repository import RepositoryConfig
from app.utils.logging import get_logger

logger = get_logger(__name__)

GITHUB_API_BASE = "https://api.github.com"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class GitHubClient:
    def __init__(self, owner: str, repository: str, token: str, max_retries: int = 3):
        self.owner = owner
        self.repository = repository
        self.token = token
        self.max_retries = max_retries
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )

    @classmethod
    def from_config(cls, config: RepositoryConfig, max_retries: int = 3) -> "GitHubClient":
        return cls(
            owner=config.owner,
            repository=config.repository,
            token=config.github_token,
            max_retries=max_retries,
        )

    @classmethod
    def from_settings(cls, settings: Settings, max_retries: int = 3) -> "GitHubClient":
        if not settings.has_github_env_config():
            raise GitHubAuthError(
                "GitHub not configured in environment",
                status_code=503,
            )
        return cls(
            owner=settings.github_owner,  # type: ignore[arg-type]
            repository=settings.github_repository,  # type: ignore[arg-type]
            token=settings.github_token,  # type: ignore[arg-type]
            max_retries=max_retries,
        )

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.repository}"

    @property
    def _repo_url(self) -> str:
        return f"{GITHUB_API_BASE}/repos/{self.owner}/{self.repository}"

    def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                response = self._session.request(method, url, timeout=30, **kwargs)
                return self._handle_response(response)
            except (GitHubRateLimitError, requests.ConnectionError, requests.Timeout) as exc:
                last_error = exc
                if attempt < self.max_retries - 1:
                    wait = 2**attempt
                    logger.warning("GitHub request failed (attempt %d), retrying in %ds: %s", attempt + 1, wait, exc)
                    time.sleep(wait)
                else:
                    raise
        raise last_error  # type: ignore[misc]

    def _handle_response(self, response: requests.Response) -> Any:
        if response.status_code == 401 or response.status_code == 403:
            raise GitHubAuthError(
                f"GitHub authentication failed: {response.text}",
                status_code=response.status_code,
            )
        if response.status_code == 404:
            raise GitHubNotFoundError(
                f"GitHub resource not found: {response.text}",
                status_code=404,
            )
        if response.status_code == 422:
            raise GitHubValidationError(
                f"GitHub validation error: {response.text}",
                status_code=422,
            )
        if response.status_code == 429:
            raise GitHubRateLimitError(
                f"GitHub rate limit exceeded: {response.text}",
                status_code=429,
            )
        if response.status_code in RETRYABLE_STATUS_CODES:
            raise GitHubRateLimitError(
                f"GitHub server error {response.status_code}: {response.text}",
                status_code=response.status_code,
            )
        if not response.ok:
            raise GitHubError(
                f"GitHub API error {response.status_code}: {response.text}",
                status_code=response.status_code,
            )
        if response.status_code == 204:
            return None
        return response.json()

    def check_connection(self) -> bool:
        """Verify GitHub API connectivity and authentication."""
        self._request("GET", f"{GITHUB_API_BASE}/rate_limit")
        return True

    def validate_repository_access(self) -> dict[str, Any]:
        """Verify token can access the configured repository."""
        logger.info("Validating access to repository %s", self.full_name)
        return self._request("GET", self._repo_url)

    def list_open_pull_requests(self) -> list[PullRequest]:
        logger.info("Fetching open pull requests for %s", self.full_name)
        data = self._request("GET", f"{self._repo_url}/pulls", params={"state": "open"})
        return [PullRequest.from_api(pr) for pr in data]

    def get_pull_request(self, pr_number: int) -> PullRequest:
        logger.info("Fetching pull request #%d for %s", pr_number, self.full_name)
        data = self._request("GET", f"{self._repo_url}/pulls/{pr_number}")
        return PullRequest.from_api(data)

    def get_pull_request_files(self, pr_number: int) -> list[ChangedFile]:
        logger.info("Fetching changed files for PR #%d", pr_number)
        files: list[ChangedFile] = []
        page = 1
        while True:
            data = self._request(
                "GET",
                f"{self._repo_url}/pulls/{pr_number}/files",
                params={"per_page": 100, "page": page},
            )
            if not data:
                break
            files.extend(ChangedFile.from_api(f) for f in data)
            if len(data) < 100:
                break
            page += 1
        logger.info("Fetched %d changed file(s) for PR #%d", len(files), pr_number)
        return files

    def get_file_content(self, path: str, ref: str) -> str:
        """Fetch raw file text at a ref (used when GitHub omits patch on large PRs)."""
        encoded = quote(path, safe="/")
        data = self._request(
            "GET",
            f"{self._repo_url}/contents/{encoded}",
            params={"ref": ref},
        )
        if isinstance(data, list):
            raise GitHubError(f"Path is a directory, not a file: {path}", status_code=422)
        content = data.get("content", "")
        if data.get("encoding") == "base64":
            return base64.b64decode(content).decode("utf-8", errors="replace")
        return str(content)

    def create_pull_request_review(
        self,
        pr_number: int,
        body: str,
        commit_id: str,
    ) -> dict[str, Any]:
        logger.info("Posting review comment on PR #%d", pr_number)
        payload = {
            "body": body,
            "event": "COMMENT",
            "commit_id": commit_id,
        }
        return self._request("POST", f"{self._repo_url}/pulls/{pr_number}/reviews", json=payload)
