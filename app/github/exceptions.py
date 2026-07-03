class GitHubError(Exception):
    """Base exception for GitHub API errors."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class GitHubAuthError(GitHubError):
    """Authentication or authorization failure."""


class GitHubNotFoundError(GitHubError):
    """Resource not found."""


class GitHubRateLimitError(GitHubError):
    """Rate limit exceeded."""


class GitHubValidationError(GitHubError):
    """Request validation failed."""
