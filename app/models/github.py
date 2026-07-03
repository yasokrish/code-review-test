from typing import Any, Literal, Optional

from pydantic import BaseModel


class PullRequest(BaseModel):
    number: int
    title: str
    state: str
    html_url: str
    head_sha: str
    user_login: Optional[str] = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "PullRequest":
        return cls(
            number=data["number"],
            title=data["title"],
            state=data["state"],
            html_url=data["html_url"],
            head_sha=data["head"]["sha"],
            user_login=data.get("user", {}).get("login"),
        )


class ChangedFile(BaseModel):
    filename: str
    status: str
    additions: int = 0
    deletions: int = 0
    changes: int = 0
    patch: Optional[str] = None
    previous_filename: Optional[str] = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "ChangedFile":
        return cls(
            filename=data["filename"],
            status=data["status"],
            additions=data.get("additions", 0),
            deletions=data.get("deletions", 0),
            changes=data.get("changes", 0),
            patch=data.get("patch"),
            previous_filename=data.get("previous_filename"),
        )


class WebhookPayload(BaseModel):
    action: str
    pull_request_number: Optional[int] = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "WebhookPayload":
        pr_number = None
        if "pull_request" in data and data["pull_request"]:
            pr_number = data["pull_request"]["number"]
        return cls(action=data.get("action", ""), pull_request_number=pr_number)


PullRequestWebhookAction = Literal["opened", "synchronize", "reopened", "edited"]
