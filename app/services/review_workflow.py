from app.github.client import GitHubClient
from app.models.config import Settings
from app.models.github import ChangedFile
from app.models.review import ReviewFinding, ReviewResult
from app.ollama.exceptions import OllamaError
from app.services.review_engine import ReviewEngine
from app.services.static_analyzer import analyze_files
from app.utils.formatting import format_review_body
from app.utils.logging import get_logger

logger = get_logger(__name__)

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip",
    ".tar", ".gz", ".woff", ".woff2", ".ttf", ".eot", ".mp4",
    ".mp3", ".exe", ".dll", ".so", ".bin",
}


class ReviewWorkflow:
    def __init__(
        self,
        settings: Settings,
        github_client: GitHubClient,
        review_engine: ReviewEngine,
    ):
        self.settings = settings
        self.github = github_client
        self.engine = review_engine

    def review_pull_request(self, pr_number: int) -> ReviewResult:
        logger.info("Starting fast review workflow for PR #%d", pr_number)
        pr = self.github.get_pull_request(pr_number)
        files = self.github.get_pull_request_files(pr_number)

        reviewable = [f for f in files if self._should_review_file(f.filename, f.patch)]
        skipped = [f for f in files if not self._should_review_file(f.filename, f.patch)]
        files_skipped = [f.filename for f in skipped]

        if len(reviewable) > self.settings.max_files_per_pr:
            excess = reviewable[self.settings.max_files_per_pr :]
            reviewable = reviewable[: self.settings.max_files_per_pr]
            files_skipped.extend(f.filename for f in excess)

        # Phase 1: instant static security scan (< 1 second)
        static_input = [(f.filename, f.patch) for f in reviewable if f.patch]
        static_findings = analyze_files(static_input)
        logger.info("Static scan found %d issue(s) for PR #%d", len(static_findings), pr_number)

        files_reviewed = [f.filename for f in reviewable if f.patch]
        ai_summary = ""
        ai_findings: list[ReviewFinding] = []

        # Phase 2: optional single AI call (enhancement, bounded timeout)
        if self.settings.enable_ai_enhancement and reviewable:
            file_diffs = [
                (f.filename, f.status, f.patch or "")
                for f in reviewable
                if f.patch
            ]
            try:
                ai_summary, ai_findings = self.engine.analyze_pull_request(
                    pr,
                    file_diffs,
                    timeout_seconds=self.settings.ollama_ai_timeout_seconds,
                )
                logger.info("AI enhancement found %d additional issue(s)", len(ai_findings))
            except OllamaError as exc:
                logger.warning("AI enhancement skipped for PR #%d: %s", pr_number, exc)
                ai_summary = "AI deep analysis skipped (timeout or error). Results from instant static scan."

        all_findings = self._merge_findings(static_findings, ai_findings)
        summary = self._build_summary(static_findings, ai_summary, all_findings)

        if not files_reviewed:
            summary = "No reviewable file changes found in this pull request."

        result = ReviewResult(
            pr_number=pr_number,
            summary=summary,
            findings=all_findings,
            files_reviewed=files_reviewed,
            files_skipped=files_skipped,
        )

        body = format_review_body(result)
        review_response = self.github.create_pull_request_review(
            pr_number=pr_number,
            body=body,
            commit_id=pr.head_sha,
        )

        result.github_review_id = review_response.get("id")
        result.github_review_url = review_response.get("html_url")
        logger.info("Review posted for PR #%d (findings=%d)", pr_number, len(all_findings))
        return result

    def _build_summary(
        self,
        static_findings: list[ReviewFinding],
        ai_summary: str,
        all_findings: list[ReviewFinding],
    ) -> str:
        if static_findings and not ai_summary:
            return (
                f"Fast static scan completed — {len(static_findings)} issue(s) found. "
                "Enable Ollama for optional AI-enhanced review."
            )
        if static_findings and ai_summary:
            return self.engine.merge_summaries(
                f"Fast static scan: {len(static_findings)} issue(s).",
                ai_summary,
            )
        if ai_summary:
            return ai_summary
        if all_findings:
            return f"Review completed with {len(all_findings)} finding(s)."
        return "No issues found in this pull request."

    def _merge_findings(
        self,
        static_findings: list[ReviewFinding],
        ai_findings: list[ReviewFinding],
    ) -> list[ReviewFinding]:
        merged = list(static_findings)
        seen = {self._finding_key(f) for f in static_findings}
        for finding in ai_findings:
            key = self._finding_key(finding)
            if key not in seen:
                merged.append(finding)
                seen.add(key)
        return merged

    @staticmethod
    def _finding_key(finding: ReviewFinding) -> str:
        return f"{finding.file}:{finding.issue_type}:{finding.severity}:{finding.explanation[:80]}"

    def review_repository(self) -> list[ReviewResult]:
        logger.info("Reviewing all open pull requests")
        open_prs = self.github.list_open_pull_requests()
        results: list[ReviewResult] = []

        for pr in open_prs:
            try:
                result = self.review_pull_request(pr.number)
                results.append(result)
            except Exception as exc:
                logger.error("Failed to review PR #%d: %s", pr.number, exc, exc_info=True)

        return results

    def _should_review_file(self, filename: str, patch: str | None) -> bool:
        ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext in BINARY_EXTENSIONS:
            return False
        return patch is not None and len(patch.strip()) > 0
