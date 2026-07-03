import json
import re
from typing import Any

from pydantic import ValidationError

from app.models.github import PullRequest
from app.models.review import IssueType, ReviewFinding, Severity
from app.ollama.client import OllamaClient
from app.utils.logging import get_logger

logger = get_logger(__name__)

REVIEW_PROMPT_TEMPLATE = """You are a senior software engineer performing a professional code review.

Analyze the following pull request code changes and provide structured feedback.

Pull Request: #{pr_number} - {pr_title}
File: {filename}
Status: {file_status}

```diff
{patch}
```

Analyze for:
- Potential bugs and logic errors
- Security concerns
- Code quality issues
- Performance improvements
- Readability improvements
- Maintainability concerns
- Best practice violations
- Refactoring opportunities

Respond with valid JSON only (no markdown fences) in this exact format:
{{
  "summary": "Brief overall assessment of this file's changes",
  "findings": [
    {{
      "issue_type": "bug|security|performance|quality|readability|maintainability|best_practice|refactor",
      "severity": "critical|high|medium|low|info",
      "file": "{filename}",
      "explanation": "What the issue is and why it matters",
      "recommendation": "What should be done",
      "suggested_fix": "Optional code snippet or concrete fix"
    }}
  ]
}}

If no issues are found, return an empty findings array with a positive summary.
"""


class ReviewEngine:
    def __init__(self, ollama_client: OllamaClient):
        self.ollama = ollama_client

    def analyze_chunk(
        self,
        pr: PullRequest,
        filename: str,
        file_status: str,
        patch: str,
    ) -> tuple[str, list[ReviewFinding]]:
        prompt = REVIEW_PROMPT_TEMPLATE.format(
            pr_number=pr.number,
            pr_title=pr.title,
            filename=filename,
            file_status=file_status,
            patch=patch,
        )

        logger.info("Sending diff for %s (PR #%d) to Ollama", filename, pr.number)
        raw_response = self.ollama.generate(prompt, json_mode=True)
        return self._parse_response(raw_response, filename)

    def _parse_response(self, raw: str, filename: str) -> tuple[str, list[ReviewFinding]]:
        try:
            data = self._extract_json(raw)
            summary = data.get("summary", "Review completed.")
            findings = self._parse_findings(data.get("findings", []), filename)
            return summary, findings
        except (json.JSONDecodeError, ValidationError, KeyError) as exc:
            logger.warning("Failed to parse Ollama response, using fallback: %s", exc)
            return self._fallback_result(raw, filename)

    def _extract_json(self, raw: str) -> dict[str, Any]:
        cleaned = raw.strip()
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
        if fence_match:
            cleaned = fence_match.group(1)
        return json.loads(cleaned)

    def _parse_findings(self, findings_data: list[dict[str, Any]], default_file: str) -> list[ReviewFinding]:
        findings: list[ReviewFinding] = []
        for item in findings_data:
            try:
                issue_type = IssueType(item.get("issue_type", "quality"))
                severity = Severity(item.get("severity", "info"))
                findings.append(
                    ReviewFinding(
                        issue_type=issue_type,
                        severity=severity,
                        file=item.get("file", default_file),
                        explanation=item.get("explanation", ""),
                        recommendation=item.get("recommendation", ""),
                        suggested_fix=item.get("suggested_fix", ""),
                    )
                )
            except (ValueError, ValidationError) as exc:
                logger.warning("Skipping invalid finding: %s", exc)
        return findings

    def _fallback_result(self, raw: str, filename: str) -> tuple[str, list[ReviewFinding]]:
        return (
            "AI review completed with unstructured response.",
            [
                ReviewFinding(
                    issue_type=IssueType.QUALITY,
                    severity=Severity.INFO,
                    file=filename,
                    explanation=raw[:2000],
                    recommendation="Review the AI output manually.",
                    suggested_fix="",
                )
            ],
        )

    def merge_summaries(self, summaries: list[str]) -> str:
        if not summaries:
            return "No changes to review."
        if len(summaries) == 1:
            return summaries[0]
        unique = list(dict.fromkeys(summaries))
        return " ".join(unique)
