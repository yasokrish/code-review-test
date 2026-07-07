from dataclasses import dataclass

from app.github.client import GitHubClient
from app.models.config import Settings
from app.models.github import ChangedFile, PullRequest
from app.models.review import ReviewFinding, ReviewResult
from app.ollama.exceptions import OllamaError
from app.services.review_engine import ReviewEngine
from app.services.static_analyzer import analyze_files, content_to_synthetic_patch
from app.utils.formatting import format_review_body
from app.utils.logging import get_logger
from app.utils.review_stats import (
    build_no_issues_summary,
    compute_overall_risk,
    count_by_severity,
    resolve_categories_checked,
)

logger = get_logger(__name__)

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip",
    ".tar", ".gz", ".woff", ".woff2", ".ttf", ".eot", ".mp4",
    ".mp3", ".exe", ".dll", ".so", ".bin", ".lock",
}

SOURCE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java",
    ".rb", ".php", ".cs", ".kt", ".swift",
}

SKIP_FILENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Cargo.lock",
}

SKIP_PATH_PREFIXES = (
    "frontend/public/",
    "frontend/src/assets/",
    "node_modules/",
    "tests/",
    "scripts/",
)


@dataclass
class _ReviewContext:
    pr: PullRequest
    reviewable: list[ChangedFile]
    files_reviewed: list[str]
    files_skipped: list[str]
    static_findings: list[ReviewFinding]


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

    def review_pull_request(self, pr_number: int, *, defer_ai: bool = False) -> ReviewResult:
        """Review a PR. In realtime mode, defer_ai=True returns instant results; AI runs separately."""
        realtime = self.settings.realtime_review_mode and defer_ai
        logger.info(
            "Review workflow for PR #%d (realtime=%s, defer_ai=%s)",
            pr_number,
            self.settings.realtime_review_mode,
            defer_ai,
        )

        ctx = self._prepare_context(pr_number)
        ai_summary = ""
        ai_findings: list[ReviewFinding] = []
        ai_overall_risk = ""
        ai_categories: list[str] = []
        ai_enhancement_ran = False
        ai_status = "skipped"

        run_ai_now = (
            self.settings.enable_ai_enhancement
            and ctx.reviewable
            and not defer_ai
        )

        if run_ai_now:
            ai_summary, ai_findings, ai_overall_risk, ai_categories, ai_enhancement_ran = (
                self._run_ai_review(ctx)
            )
            ai_status = "complete" if ai_enhancement_ran else "failed"
        elif self.settings.enable_ai_enhancement and ctx.reviewable and realtime:
            ai_status = "enhancing"

        all_findings = self._merge_findings(ctx.static_findings, ai_findings)
        issue_counts = count_by_severity(all_findings)
        overall_risk = ai_overall_risk or compute_overall_risk(all_findings)
        categories_checked = resolve_categories_checked(
            all_findings,
            ai_categories or None,
            ai_enhancement_ran,
        )
        summary = self._build_summary(
            ctx.static_findings,
            ai_summary,
            all_findings,
            ctx.files_skipped,
            len(ctx.files_reviewed),
            categories_checked,
            ai_status,
        )

        if not ctx.files_reviewed:
            summary = "No reviewable file changes found in this pull request."

        result = ReviewResult(
            pr_number=pr_number,
            summary=summary,
            findings=all_findings,
            files_reviewed=ctx.files_reviewed,
            files_skipped=ctx.files_skipped,
            overall_risk=overall_risk,
            issue_counts=issue_counts,
            categories_checked=categories_checked,
            ai_status=ai_status,
        )

        return self._post_github_review(ctx.pr, result)

    def enhance_pull_request(self, pr_number: int, base: ReviewResult) -> ReviewResult:
        """Background AI enhancement after instant static review."""
        ctx = self._prepare_context(pr_number)
        ai_summary, ai_findings, ai_overall_risk, ai_categories, ai_ran = self._run_ai_review(ctx)
        all_findings = self._merge_findings(base.findings, ai_findings)
        categories_checked = resolve_categories_checked(
            all_findings,
            ai_categories or None,
            ai_ran,
        )
        summary = self._build_summary(
            [],
            ai_summary or "AI production review complete.",
            all_findings,
            base.files_skipped,
            len(base.files_reviewed),
            categories_checked,
            "complete",
        )
        enhanced = base.model_copy(
            update={
                "summary": summary,
                "findings": all_findings,
                "overall_risk": ai_overall_risk or compute_overall_risk(all_findings),
                "issue_counts": count_by_severity(all_findings),
                "categories_checked": categories_checked,
                "ai_status": "complete" if ai_ran else "failed",
            }
        )
        return self._post_github_review(ctx.pr, enhanced, note="AI-enhanced review")

    def _prepare_context(self, pr_number: int) -> _ReviewContext:
        pr = self.github.get_pull_request(pr_number)
        files = self.github.get_pull_request_files(pr_number)
        files = self._enrich_missing_patches(files, pr.head_sha)

        candidates = [f for f in files if self._is_review_candidate(f.filename)]
        non_candidates = [f for f in files if not self._is_review_candidate(f.filename)]
        files_skipped = [f.filename for f in non_candidates]

        candidates.sort(key=self._file_priority)
        reviewable = [f for f in candidates if f.patch and f.patch.strip()]
        patch_missing = [f for f in candidates if not f.patch or not f.patch.strip()]
        files_skipped.extend(f.filename for f in patch_missing)

        if len(reviewable) > self.settings.max_files_per_pr:
            excess = reviewable[self.settings.max_files_per_pr :]
            reviewable = reviewable[: self.settings.max_files_per_pr]
            files_skipped.extend(f.filename for f in excess)

        static_input = [(f.filename, f.patch) for f in reviewable]
        static_findings = analyze_files(static_input)
        files_reviewed = [f.filename for f in reviewable]

        return _ReviewContext(
            pr=pr,
            reviewable=reviewable,
            files_reviewed=files_reviewed,
            files_skipped=files_skipped,
            static_findings=static_findings,
        )

    def _run_ai_review(
        self,
        ctx: _ReviewContext,
    ) -> tuple[str, list[ReviewFinding], str, list[str], bool]:
        file_diffs = [
            (f.filename, f.status, f.patch or "")
            for f in sorted(ctx.reviewable, key=self._file_priority)
        ]
        try:
            ai_summary, ai_findings, ai_overall_risk, ai_categories = self.engine.analyze_pull_request(
                ctx.pr,
                file_diffs,
                timeout_seconds=self.settings.ollama_ai_timeout_seconds,
            )
            logger.info("AI review found %d issue(s) for PR #%d", len(ai_findings), ctx.pr.number)
            return ai_summary, ai_findings, ai_overall_risk, ai_categories, True
        except OllamaError as exc:
            logger.warning("AI review failed for PR #%d: %s", ctx.pr.number, exc)
            return (
                "AI production review unavailable (Ollama timeout or error). Static scan results remain valid.",
                [],
                "",
                [],
                False,
            )

    def _post_github_review(
        self,
        pr: PullRequest,
        result: ReviewResult,
        note: str = "",
    ) -> ReviewResult:
        body = format_review_body(result)
        if note:
            body = f"_{note}_\n\n{body}"
        review_response = self.github.create_pull_request_review(
            pr_number=result.pr_number,
            body=body,
            commit_id=pr.head_sha,
        )
        result.github_review_id = review_response.get("id")
        result.github_review_url = review_response.get("html_url")
        logger.info("Review posted for PR #%d (findings=%d)", result.pr_number, len(result.findings))
        return result

    def _build_summary(
        self,
        static_findings: list[ReviewFinding],
        ai_summary: str,
        all_findings: list[ReviewFinding],
        files_skipped: list[str],
        files_reviewed_count: int,
        categories_checked: list[str],
        ai_status: str,
    ) -> str:
        skipped_note = f" {len(files_skipped)} file(s) skipped or deferred." if files_skipped else ""

        if ai_status == "enhancing":
            count = len(all_findings)
            return (
                f"Real-time scan complete — {count} issue(s) found instantly. "
                f"Full AI production review (40 categories) is running in the background.{skipped_note}"
            )

        if ai_summary and ai_summary.strip():
            return f"{ai_summary.strip()}{skipped_note}"

        if all_findings:
            return (
                f"Production security review found {len(all_findings)} issue(s) "
                f"in application code.{skipped_note}"
            )

        return build_no_issues_summary(categories_checked, files_reviewed_count) + skipped_note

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

    def _enrich_missing_patches(self, files: list[ChangedFile], head_sha: str) -> list[ChangedFile]:
        enriched: list[ChangedFile] = []
        for file in files:
            if file.patch and file.patch.strip():
                enriched.append(file)
                continue
            if not self._is_source_file(file.filename):
                enriched.append(file)
                continue
            if file.status not in ("added", "modified", "changed"):
                enriched.append(file)
                continue
            try:
                content = self.github.get_file_content(file.filename, head_sha)
                patch = content_to_synthetic_patch(content)
                enriched.append(file.model_copy(update={"patch": patch}))
            except Exception as exc:
                logger.warning("Could not fetch content for %s: %s", file.filename, exc)
                enriched.append(file)
        return enriched

    def _is_review_candidate(self, filename: str) -> bool:
        basename = filename.rsplit("/", 1)[-1]
        if basename in SKIP_FILENAMES:
            return False
        if basename.startswith("test_") or basename.endswith("_test.py") or basename == "conftest.py":
            return False
        if any(filename.startswith(prefix) for prefix in SKIP_PATH_PREFIXES):
            return False
        ext = self._extension(filename)
        if ext in BINARY_EXTENSIONS:
            return False
        if basename == "static_analyzer.py":
            return False
        return self._is_source_file(filename) or ext in {".env", ".example", ".md", ".json", ".yaml", ".yml"}

    @staticmethod
    def _is_source_file(filename: str) -> bool:
        ext = ReviewWorkflow._extension(filename)
        return ext in SOURCE_EXTENSIONS

    @staticmethod
    def _extension(filename: str) -> str:
        return "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    @staticmethod
    def _file_priority(file: ChangedFile) -> tuple[int, int, str]:
        name = file.filename.lower()
        ext = ReviewWorkflow._extension(file.filename)
        changes = file.changes or (file.additions + file.deletions)

        if ext == ".py" and ("service" in name or "payment" in name):
            return (0, -changes, file.filename)
        if ext in SOURCE_EXTENSIONS:
            return (1, -changes, file.filename)
        if ext in {".env", ".example"}:
            return (2, -changes, file.filename)
        return (3, -changes, file.filename)
