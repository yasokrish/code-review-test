from app.models.review import ReviewFinding, Severity
from app.prompts.production_review import REVIEW_CATEGORIES, STATIC_SCAN_CATEGORIES

RISK_FROM_SEVERITY: dict[Severity, str] = {
    Severity.CRITICAL: "CRITICAL",
    Severity.HIGH: "HIGH",
    Severity.MEDIUM: "MEDIUM",
    Severity.LOW: "LOW",
    Severity.INFO: "LOW",
}


def count_by_severity(findings: list[ReviewFinding]) -> dict[str, int]:
    counts = {level.value: 0 for level in Severity}
    for finding in findings:
        counts[finding.severity.value] += 1
    return counts


def compute_overall_risk(findings: list[ReviewFinding]) -> str:
    if any(f.severity == Severity.CRITICAL for f in findings):
        return "CRITICAL"
    if any(f.severity == Severity.HIGH for f in findings):
        return "HIGH"
    if any(f.severity == Severity.MEDIUM for f in findings):
        return "MEDIUM"
    return "LOW"


def resolve_categories_checked(
    findings: list[ReviewFinding],
    ai_categories: list[str] | None,
    ai_enhancement_ran: bool,
) -> list[str]:
    if ai_categories:
        return ai_categories
    if ai_enhancement_ran:
        return list(REVIEW_CATEGORIES)
    checked = set(STATIC_SCAN_CATEGORIES)
    for finding in findings:
        if finding.category:
            checked.add(finding.category)
    return sorted(checked)


def build_no_issues_summary(categories_checked: list[str], files_reviewed_count: int) -> str:
    sample = ", ".join(categories_checked[:12])
    more = f" (+{len(categories_checked) - 12} more)" if len(categories_checked) > 12 else ""
    return (
        f"No confirmed issues in {files_reviewed_count} reviewed application file(s). "
        f"Categories evaluated: {sample}{more}. "
        "Enable AI enhancement for full 40-category architecture, performance, and test-coverage analysis."
    )
