from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class IssueType(str, Enum):
    BUG = "bug"
    SECURITY = "security"
    PERFORMANCE = "performance"
    QUALITY = "quality"
    READABILITY = "readability"
    MAINTAINABILITY = "maintainability"
    BEST_PRACTICE = "best_practice"
    REFACTOR = "refactor"


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


SEVERITY_ORDER = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFO: 4,
}


class ReviewFinding(BaseModel):
    issue_type: IssueType
    severity: Severity
    category: str = ""
    file: str = ""
    line: Optional[int] = None
    explanation: str
    impact: str = ""
    production_risk: str = ""
    recommendation: str
    suggested_fix: str = ""
    confidence: str = "confirmed"


class ReviewResult(BaseModel):
    pr_number: int
    summary: str
    findings: list[ReviewFinding] = Field(default_factory=list)
    files_reviewed: list[str] = Field(default_factory=list)
    files_skipped: list[str] = Field(default_factory=list)
    overall_risk: str = "LOW"
    issue_counts: dict[str, int] = Field(default_factory=dict)
    categories_checked: list[str] = Field(default_factory=list)
    ai_status: str = "complete"
    github_review_id: Optional[int] = None
    github_review_url: Optional[str] = None
