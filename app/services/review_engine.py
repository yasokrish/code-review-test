import json
import re
from typing import Any

from pydantic import ValidationError

from app.models.github import PullRequest
from app.models.review import IssueType, ReviewFinding, Severity
from app.ollama.client import OllamaClient
from app.ollama.exceptions import OllamaError
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Ultra-compact single-call prompt for an entire PR.
PR_REVIEW_PROMPT = """Review this pull request diff. Return JSON only:
{{"summary":"one sentence","findings":[{{"issue_type":"security","severity":"critical","file":"path.py","explanation":"","recommendation":"","suggested_fix":""}}]}}

issue_type: bug, security, performance, quality, readability, maintainability, best_practice, refactor
severity: critical, high, medium, low, info
Return empty findings if clean.

PR #{pr_number}: {pr_title}

{combined_diff}"""

MAX_COMBINED_DIFF_CHARS = 3500


class ReviewEngine:
    def __init__(self, ollama_client: OllamaClient):
        self.ollama = ollama_client

    def analyze_pull_request(
        self,
        pr: PullRequest,
        file_diffs: list[tuple[str, str, str]],
        timeout_seconds: int | None = None,
    ) -> tuple[str, list[ReviewFinding]]:
        """One Ollama call for the whole PR. file_diffs: (filename, status, patch)."""
        combined = self._build_combined_diff(file_diffs)
        prompt = PR_REVIEW_PROMPT.format(
            pr_number=pr.number,
            pr_title=pr.title,
            combined_diff=combined,
        )

        logger.info(
            "Single AI review for PR #%d — prompt %d chars, timeout=%ss",
            pr.number,
            len(prompt),
            timeout_seconds or self.ollama.timeout,
        )
        try:
            raw_response = self.ollama.generate(
                prompt,
                json_mode=True,
                timeout_seconds=timeout_seconds,
            )
        except OllamaError:
            raise

        return self._parse_response(raw_response, default_file=file_diffs[0][0] if file_diffs else "")

    def _build_combined_diff(self, file_diffs: list[tuple[str, str, str]]) -> str:
        parts: list[str] = []
        remaining = MAX_COMBINED_DIFF_CHARS
        for filename, status, patch in file_diffs:
            if not patch:
                continue
            header = f"### {filename} ({status})\n"
            body = patch if len(patch) <= remaining - len(header) else patch[: max(0, remaining - len(header) - 20)] + "\n..."
            block = header + body
            parts.append(block)
            remaining -= len(block)
            if remaining <= 0:
                break
        return "\n\n".join(parts) if parts else "(no diff)"

    def _parse_response(self, raw: str, default_file: str) -> tuple[str, list[ReviewFinding]]:
        try:
            data = self._extract_json(raw)
            summary = data.get("summary", "Review completed.")
            findings = self._parse_findings(data.get("findings", []), default_file)
            return summary, findings
        except (json.JSONDecodeError, ValidationError, KeyError) as exc:
            logger.warning("Failed to parse Ollama response: %s", exc)
            return "AI review returned unstructured output.", []

    def _extract_json(self, raw: str) -> dict[str, Any]:
        cleaned = raw.strip()
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
        if fence_match:
            cleaned = fence_match.group(1)
        return json.loads(cleaned)

    def _normalize_issue_type(self, raw: str) -> IssueType:
        value = raw.lower().strip()
        if "|" in value:
            for part in value.split("|"):
                try:
                    return IssueType(part.strip())
                except ValueError:
                    continue
        return IssueType(value)

    def _normalize_severity(self, raw: str) -> Severity:
        value = raw.lower().strip()
        if "|" in value:
            for part in value.split("|"):
                try:
                    return Severity(part.strip())
                except ValueError:
                    continue
        return Severity(value)

    def _parse_findings(self, findings_data: list[dict[str, Any]], default_file: str) -> list[ReviewFinding]:
        findings: list[ReviewFinding] = []
        for item in findings_data:
            try:
                issue_type = self._normalize_issue_type(str(item.get("issue_type", "quality")))
                severity = self._normalize_severity(str(item.get("severity", "info")))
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

    def merge_summaries(self, static_summary: str, ai_summary: str) -> str:
        parts = [s for s in (static_summary, ai_summary) if s and s.strip()]
        return " ".join(parts) if parts else "Review completed."
