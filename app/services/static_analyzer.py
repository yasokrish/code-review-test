import re
from dataclasses import dataclass

from app.models.review import IssueType, ReviewFinding, Severity

ADDED_LINE = re.compile(r"^\+(?!\+\+)(.*)$", re.MULTILINE)


@dataclass(frozen=True)
class _Rule:
    pattern: re.Pattern[str]
    issue_type: IssueType
    severity: Severity
    explanation: str
    recommendation: str
    suggested_fix: str


RULES: list[_Rule] = [
    _Rule(
        re.compile(r"os\.system\s*\(", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "Use of os.system() can lead to command injection when input is user-controlled.",
        "Use subprocess.run() with a list of arguments and never pass unsanitized user input to a shell.",
        'subprocess.run([program, arg], check=True)  # avoid shell=True',
    ),
    _Rule(
        re.compile(r"subprocess\.(call|run|Popen)\s*\([^)]*shell\s*=\s*True", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.HIGH,
        "subprocess with shell=True is vulnerable to shell injection.",
        "Call subprocess with shell=False and pass arguments as a list.",
        "subprocess.run(['cmd', user_input], shell=False)",
    ),
    _Rule(
        re.compile(r"\b(eval|exec)\s*\(", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "eval/exec on dynamic input allows arbitrary code execution.",
        "Remove eval/exec or replace with safe parsing logic.",
        "# parse input with ast.literal_eval for literals only",
    ),
    _Rule(
        re.compile(r"(password|passwd|secret|api_key|apikey|token)\s*=\s*['\"][^'\"]+['\"]", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.HIGH,
        "Hardcoded credential detected in source code.",
        "Load secrets from environment variables or a secret manager.",
        'password = os.environ.get("APP_PASSWORD")',
    ),
    _Rule(
        re.compile(r"pickle\.loads?\s*\(", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.HIGH,
        "pickle deserialization of untrusted data can execute arbitrary code.",
        "Use JSON or another safe serialization format for untrusted input.",
        "data = json.loads(payload)",
    ),
    _Rule(
        re.compile(r"execute\s*\(\s*f?['\"].*%", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.HIGH,
        "Possible SQL injection via string formatting in SQL execution.",
        "Use parameterized queries / prepared statements.",
        "cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))",
    ),
    _Rule(
        re.compile(r"except\s*:\s*$", re.MULTILINE),
        IssueType.BUG,
        Severity.MEDIUM,
        "Bare except catches all exceptions including KeyboardInterrupt.",
        "Catch specific exception types.",
        "except ValueError as exc:",
    ),
    _Rule(
        re.compile(r"print\s*\(\s*f?['\"].*\{.*\}.*['\"]", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.LOW,
        "Logging or printing sensitive data may leak information.",
        "Avoid logging secrets; redact sensitive fields.",
        "logger.info('Login attempt for user=%s', user_id)",
    ),
]


def extract_added_lines(patch: str) -> list[tuple[int, str]]:
    """Return (line_number_in_file, line_text) for added lines from a unified diff."""
    lines: list[tuple[int, str]] = []
    current_line = 0
    for raw in patch.splitlines():
        if raw.startswith("@@"):
            match = re.search(r"\+(\d+)", raw)
            current_line = int(match.group(1)) if match else 0
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            lines.append((current_line, raw[1:]))
            current_line += 1
        elif raw.startswith("-") and not raw.startswith("---"):
            continue
        elif raw.startswith(" "):
            current_line += 1
    return lines


def analyze_patch(filename: str, patch: str | None) -> list[ReviewFinding]:
    if not patch or not patch.strip():
        return []

    findings: list[ReviewFinding] = []
    seen: set[str] = set()

    for line_no, line in extract_added_lines(patch):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        for rule in RULES:
            if not rule.pattern.search(line):
                continue
            key = f"{filename}:{rule.pattern.pattern}:{line_no}"
            if key in seen:
                continue
            seen.add(key)
            findings.append(
                ReviewFinding(
                    issue_type=rule.issue_type,
                    severity=rule.severity,
                    file=filename,
                    explanation=f"{rule.explanation} (line {line_no}: `{stripped[:120]}`)",
                    recommendation=rule.recommendation,
                    suggested_fix=rule.suggested_fix,
                )
            )
            break

    return findings


def analyze_files(file_patches: list[tuple[str, str | None]]) -> list[ReviewFinding]:
    all_findings: list[ReviewFinding] = []
    for filename, patch in file_patches:
        all_findings.extend(analyze_patch(filename, patch))
    return all_findings
