from app.github.client import GitHubClient
from app.models.config import Settings
from app.models.review import ReviewResult
from app.services.review_engine import ReviewEngine
from app.utils.diff_utils import chunk_patch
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
        logger.info("Starting review workflow for PR #%d", pr_number)
        pr = self.github.get_pull_request(pr_number)
        files = self.github.get_pull_request_files(pr_number)

        files_reviewed: list[str] = []
        files_skipped: list[str] = []
        all_findings = []
        summaries: list[str] = []
        ollama_calls = 0
        limit_notes: list[str] = []

        reviewable = [f for f in files if self._should_review_file(f.filename, f.patch)]
        skipped = [f for f in files if not self._should_review_file(f.filename, f.patch)]
        files_skipped.extend(f.filename for f in skipped)

        if len(reviewable) > self.settings.max_files_per_pr:
            excess = reviewable[self.settings.max_files_per_pr :]
            reviewable = reviewable[: self.settings.max_files_per_pr]
            files_skipped.extend(f.filename for f in excess)
            limit_notes.append(
                f"Review limited to first {self.settings.max_files_per_pr} files."
            )
            logger.warning("PR #%d has too many files; reviewing first %d", pr_number, self.settings.max_files_per_pr)

        for changed_file in reviewable:
            if ollama_calls >= self.settings.max_ollama_calls_per_pr:
                files_skipped.append(changed_file.filename)
                continue

            if not changed_file.patch:
                files_skipped.append(changed_file.filename)
                continue

            chunks = chunk_patch(changed_file.patch, self.settings.max_diff_chars_per_chunk)
            if len(chunks) > self.settings.max_chunks_per_file:
                chunks = chunks[: self.settings.max_chunks_per_file]
                limit_notes.append(
                    f"{changed_file.filename}: reviewed first {self.settings.max_chunks_per_file} diff chunks."
                )

            file_had_review = False
            for chunk_index, chunk in enumerate(chunks):
                if ollama_calls >= self.settings.max_ollama_calls_per_pr:
                    limit_notes.append(
                        f"Stopped after {self.settings.max_ollama_calls_per_pr} AI analysis calls."
                    )
                    break

                logger.info(
                    "Analyzing PR #%d file %s chunk %d/%d (call %d/%d)",
                    pr_number,
                    changed_file.filename,
                    chunk_index + 1,
                    len(chunks),
                    ollama_calls + 1,
                    self.settings.max_ollama_calls_per_pr,
                )
                summary, findings = self.engine.analyze_chunk(
                    pr=pr,
                    filename=changed_file.filename,
                    file_status=changed_file.status,
                    patch=chunk,
                )
                ollama_calls += 1
                summaries.append(summary)
                all_findings.extend(findings)
                file_had_review = True

            if file_had_review:
                files_reviewed.append(changed_file.filename)
            else:
                files_skipped.append(changed_file.filename)

        merged_summary = self.engine.merge_summaries(summaries)
        if limit_notes:
            merged_summary = f"{merged_summary} Note: {' '.join(limit_notes)}"
        if not files_reviewed:
            merged_summary = "No reviewable file changes found in this pull request."

        result = ReviewResult(
            pr_number=pr_number,
            summary=merged_summary,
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
        logger.info(
            "Review posted for PR #%d (review id: %s, ollama_calls=%d)",
            pr_number,
            result.github_review_id,
            ollama_calls,
        )
        return result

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
