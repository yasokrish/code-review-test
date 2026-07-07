"""Production-grade PR review categories and AI prompt."""

REVIEW_CATEGORIES: list[str] = [
    "Security",
    "Authentication",
    "Authorization",
    "Secrets Management",
    "Input Validation",
    "SQL Injection",
    "Command Injection",
    "Path Traversal",
    "SSRF",
    "XSS",
    "CSRF",
    "Insecure Cryptography",
    "Sensitive Data Exposure",
    "Dependency Risks",
    "Logic Bugs",
    "Edge Cases",
    "Null Reference Errors",
    "Race Conditions",
    "Concurrency Problems",
    "Memory Leaks",
    "Resource Leaks",
    "Error Handling",
    "Exception Handling",
    "Performance Issues",
    "N+1 Queries",
    "Inefficient Loops",
    "Excessive API Calls",
    "Scalability Concerns",
    "Architecture Violations",
    "Maintainability Issues",
    "Code Smells",
    "Duplication",
    "Test Coverage Gaps",
    "Missing Unit Tests",
    "Missing Integration Tests",
    "Documentation Gaps",
    "Logging Gaps",
    "Observability Concerns",
    "Reliability Issues",
    "Production Readiness",
]

# Categories covered by the fast static security scanner.
STATIC_SCAN_CATEGORIES: list[str] = [
    "Security",
    "Secrets Management",
    "SQL Injection",
    "Command Injection",
    "Insecure Cryptography",
    "Sensitive Data Exposure",
    "Error Handling",
    "Exception Handling",
]

PRODUCTION_REVIEW_JSON_SCHEMA = """{
  "summary": "2-3 sentence executive summary",
  "overall_risk": "LOW|MEDIUM|HIGH|CRITICAL",
  "categories_checked": ["list every category you evaluated"],
  "findings": [{
    "severity": "critical|high|medium|low|info",
    "category": "one of the review categories",
    "issue_type": "security|bug|performance|quality|maintainability|best_practice",
    "file": "path/from/repo",
    "line": 0,
    "problem": "what is wrong",
    "impact": "user/business impact",
    "production_risk": "what breaks in production under attack or load",
    "recommendation": "how to fix",
    "suggested_fix": "code example or empty string",
    "confidence": "confirmed|potential"
  }]
}"""

PRODUCTION_REVIEW_PROMPT = """You are a Senior Staff Software Engineer, Security Engineer, SRE, and Architect reviewing a PR for high-scale production deployment.

Analyze every changed line in the diff. Never assume code is safe. Consider malicious users, unexpected inputs, failure scenarios, and rollback risk.

Evaluate ALL categories: {categories}.

For each issue provide severity, category, problem, impact, production_risk, recommendation, and example fix when possible.
Mark CRITICAL for: security compromise, data exposure, auth bypass, financial loss, or production outage.
Report potential risks with confidence "potential" — do not ignore low-confidence concerns.

If no issues: explain why code appears safe and list every category you checked. Do not return empty categories_checked.

Return JSON only matching this schema:
{schema}

PR #{pr_number}: {pr_title}

DIFF:
{combined_diff}"""


def build_production_review_prompt(pr_number: int, pr_title: str, combined_diff: str) -> str:
    categories = ", ".join(REVIEW_CATEGORIES)
    return PRODUCTION_REVIEW_PROMPT.format(
        categories=categories,
        schema=PRODUCTION_REVIEW_JSON_SCHEMA,
        pr_number=pr_number,
        pr_title=pr_title,
        combined_diff=combined_diff,
    )
