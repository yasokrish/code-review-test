import json
import re
from typing import Any

from pydantic import ValidationError

from app.models.github import PullRequest
from app.models.review import IssueType, ReviewFinding, Severity
from app.ollama.client import OllamaClient
from app.ollama.exceptions import OllamaError
from app.prompts.production_review import build_production_review_prompt
from app.utils.logging import get_logger

logger = get_logger(__name__)

MAX_COMBINED_DIFF_CHARS = 16000
SECURITY_PATH_HINTS = ("service", "payment", "auth", "api", "security", "secret")


class ReviewEngine:
    def __init__(self, ollama_client: OllamaClient):
        self.ollama = ollama_client

    def analyze_pull_request(
        self,
        pr: PullRequest,
        file_diffs: list[tuple[str, str, str]],
        timeout_seconds: int | None = None,
    ) -> tuple[str, list[ReviewFinding], str, list[str]]:
        """Production-grade AI review. Returns (summary, findings, overall_risk, categories_checked)."""
        combined = self._build_combined_diff(file_diffs)
        prompt = build_production_review_prompt(pr.number, pr.title, combined)

        logger.info(
            "Production AI review for PR #%d — prompt %d chars, timeout=%ss",
            pr.number,
            len(prompt),
            timeout_seconds or self.ollama.timeout,
        )
        raw_response = self.ollama.generate(
            prompt,
            json_mode=True,
            timeout_seconds=timeout_seconds,
        )
        return self._parse_response(raw_response, default_file=file_diffs[0][0] if file_diffs else "")

    def _build_combined_diff(self, file_diffs: list[tuple[str, str, str]]) -> str:
        ordered = sorted(
            file_diffs,
            key=lambda item: (
                0 if any(h in item[0].lower() for h in SECURITY_PATH_HINTS) else 1,
                item[0],
            ),
        )
        parts: list[str] = []
        remaining = MAX_COMBINED_DIFF_CHARS
        for filename, status, patch in ordered:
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

    def _parse_response(
        self,
        raw: str,
        default_file: str,
    ) -> tuple[str, list[ReviewFinding], str, list[str]]:
        try:
            data = self._extract_json(raw)
            summary = str(data.get("summary", "Production review completed."))
            overall_risk = str(data.get("overall_risk", "LOW")).upper()
            categories = [str(c) for c in data.get("categories_checked", [])]
            findings = self._parse_findings(data.get("findings", []), default_file)
            if not overall_risk or overall_risk not in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}:
                overall_risk = "LOW"
            return summary, findings, overall_risk, categories
        except (json.JSONDecodeError, ValidationError, KeyError) as exc:
            logger.warning("Failed to parse Ollama response: %s", exc)
            return "AI review returned unstructured output.", [], "LOW", []

    def _extract_json(self, raw: str) -> dict[str, Any]:
        cleaned = raw.strip()
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
        if fence_match:
            cleaned = fence_match.group(1)
        return json.loads(cleaned)

    def _normalize_issue_type(self, raw: str) -> IssueType:
        value = raw.lower().strip()
        aliases = {
            "logic": "bug",
            "logic bug": "bug",
            "reliability": "bug",
        }
        value = aliases.get(value, value)
        if "|" in value:
            for part in value.split("|"):
                try:
                    return IssueType(part.strip())
                except ValueError:
                    continue
        try:
            return IssueType(value)
        except ValueError:
            return IssueType.QUALITY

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
                problem = str(item.get("problem") or item.get("explanation") or "").strip()
                if not problem:
                    continue
                line_raw = item.get("line")
                line_no = int(line_raw) if line_raw is not None and str(line_raw).isdigit() else None
                findings.append(
                    ReviewFinding(
                        issue_type=self._normalize_issue_type(str(item.get("issue_type", "quality"))),
                        severity=self._normalize_severity(str(item.get("severity", "info"))),
                        category=str(item.get("category", "")),
                        file=str(item.get("file", default_file)),
                        line=line_no,
                        explanation=problem,
                        impact=str(item.get("impact", "")),
                        production_risk=str(item.get("production_risk", "")),
                        recommendation=str(item.get("recommendation", "")),
                        suggested_fix=str(item.get("suggested_fix", "")),
                        confidence=str(item.get("confidence", "confirmed")),
                    )
                )
            except (ValueError, ValidationError) as exc:
                logger.warning("Skipping invalid finding: %s", exc)
        return findings

    def merge_summaries(self, static_summary: str, ai_summary: str) -> str:
        parts = [s for s in (static_summary, ai_summary) if s and s.strip()]
        return " ".join(parts) if parts else "Review completed."
