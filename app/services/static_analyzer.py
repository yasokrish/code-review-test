import re
from dataclasses import dataclass

from app.models.review import IssueType, ReviewFinding, Severity

# Production application code only — tests/scripts hold intentional examples.
EXCLUDED_PATH_PREFIXES = ("tests/", "scripts/")
EXCLUDED_BASENAMES = {
    "conftest.py",
    "static_analyzer.py",
}


@dataclass(frozen=True)
class _Rule:
    pattern: re.Pattern[str]
    issue_type: IssueType
    severity: Severity
    title: str
    explanation: str
    recommendation: str
    suggested_fix: str
    skip_if_quoted: bool = True


RULE_CATEGORY: dict[str, str] = {
    "Command injection risk": "Command Injection",
    "Shell injection risk": "Command Injection",
    "Arbitrary code execution": "Security",
    "Hardcoded secret key": "Secrets Management",
    "Hardcoded credential": "Secrets Management",
    "Unsafe deserialization": "Security",
    "SQL injection (f-string query)": "SQL Injection",
    "SQL injection (interpolated query)": "SQL Injection",
    "SQL injection (INSERT values)": "SQL Injection",
    "SQL injection (WHERE clause)": "SQL Injection",
    "Weak password hashing": "Insecure Cryptography",
    "Bare except clause": "Exception Handling",
    "Stripe secret key exposed": "Secrets Management",
    "Raw card data in code": "Sensitive Data Exposure",
    "Sensitive data in logs": "Sensitive Data Exposure",
}


def _impact_for(severity: Severity, title: str, explanation: str) -> str:
    if severity == Severity.CRITICAL:
        return f"{explanation} This can lead to data breach, account takeover, or service compromise."
    if severity == Severity.HIGH:
        return f"{explanation} This weakens production security and may violate compliance requirements."
    return explanation


def _production_risk_for(severity: Severity, category: str) -> str:
    if severity == Severity.CRITICAL:
        return (
            f"Under real customer traffic, {category} issues at this severity can cause "
            "active exploitation, data loss, or financial impact before rollback completes."
        )
    if severity == Severity.HIGH:
        return (
            f"Production exposure to {category} increases attack surface and may fail "
            "security audits or incident response playbooks."
        )
    if severity == Severity.MEDIUM:
        return "May cause incorrect behavior or masked failures under edge cases or load."
    return "Low immediate production risk; address during normal hardening cycles."


RULES: list[_Rule] = [
    _Rule(
        re.compile(r"os\.system\s*\(", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "Command injection risk",
        "Calling os.system() with user input lets attackers run arbitrary shell commands.",
        "Use subprocess.run() with a list of arguments. Never pass unsanitized input to a shell.",
        "subprocess.run(['program', safe_arg], check=False)",
    ),
    _Rule(
        re.compile(r"subprocess\.(call|run|Popen)\s*\([^)]*shell\s*=\s*True", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.HIGH,
        "Shell injection risk",
        "subprocess with shell=True is vulnerable to shell injection.",
        "Call subprocess with shell=False and pass arguments as a list.",
        "subprocess.run(['cmd', arg], shell=False)",
    ),
    _Rule(
        re.compile(r"\b(eval|exec)\s*\(", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "Arbitrary code execution",
        "eval/exec on dynamic input allows arbitrary code execution.",
        "Remove eval/exec or replace with safe parsing logic.",
        "value = ast.literal_eval(user_input)  # literals only",
    ),
    _Rule(
        re.compile(
            r"(?:SECRET_KEY|API_KEY|PRIVATE_KEY|ACCESS_KEY|AUTH_TOKEN)\s*=\s*['\"][^'\"{]+['\"]",
            re.IGNORECASE,
        ),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "Hardcoded secret key",
        "A production secret is embedded directly in source code.",
        "Load secrets from environment variables or a secrets manager.",
        'SECRET_KEY = os.environ["SECRET_KEY"]',
    ),
    _Rule(
        re.compile(
            r"(?:password|passwd|api_key|apikey|auth_token)\s*=\s*['\"][^'\"{]+['\"]",
            re.IGNORECASE,
        ),
        IssueType.SECURITY,
        Severity.HIGH,
        "Hardcoded credential",
        "A password or API credential is hardcoded in source code.",
        "Load credentials from environment variables or a secrets manager.",
        'password = os.environ.get("APP_PASSWORD")',
    ),
    _Rule(
        re.compile(r"pickle\.loads?\s*\(", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.HIGH,
        "Unsafe deserialization",
        "pickle deserialization of untrusted data can execute arbitrary code.",
        "Use JSON or another safe serialization format for untrusted input.",
        "data = json.loads(payload)",
    ),
    _Rule(
        re.compile(r"=\s*f['\"]{3}", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "SQL injection (f-string query)",
        "Building SQL with an f-string lets attackers modify the query.",
        "Use parameterized queries with ? placeholders and pass values separately.",
        'cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))',
    ),
    _Rule(
        re.compile(r"=\s*f['\"]", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.HIGH,
        "SQL injection (f-string query)",
        "Building SQL with an f-string lets attackers modify the query.",
        "Use parameterized queries with ? placeholders and pass values separately.",
        'cursor.execute("SELECT * FROM users WHERE username = ?", (username,))',
        skip_if_quoted=False,
    ),
    _Rule(
        re.compile(
            r"(SELECT|INSERT|UPDATE|DELETE|DROP)\b[^;\n]*\{[\w]+\}",
            re.IGNORECASE,
        ),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "SQL injection (interpolated query)",
        "User-controlled values are embedded directly into a SQL statement.",
        "Use parameterized queries — never concatenate or format user input into SQL.",
        'cursor.execute("SELECT * FROM users WHERE username = ?", (username,))',
    ),
    _Rule(
        re.compile(r"VALUES\s*\([^)]*\{", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "SQL injection (INSERT values)",
        "INSERT values are built with string interpolation instead of parameters.",
        "Use parameterized INSERT statements.",
        'cursor.execute("INSERT INTO users(username, password) VALUES (?, ?)", (u, p))',
    ),
    _Rule(
        re.compile(r"WHERE\s+[^;\n]*\{[\w]+\}", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "SQL injection (WHERE clause)",
        "WHERE clause uses interpolated variables — classic SQL injection vector.",
        "Use ? placeholders and pass variables as query parameters.",
        'cursor.execute("SELECT * FROM users WHERE username = ?", (username,))',
    ),
    _Rule(
        re.compile(r"hashlib\.md5\s*\(", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.HIGH,
        "Weak password hashing",
        "MD5 is not safe for password storage — it is fast to brute-force.",
        "Use bcrypt, argon2, or scrypt for password hashing.",
        "hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())",
    ),
    _Rule(
        re.compile(r"except\s*:\s*$", re.MULTILINE),
        IssueType.BUG,
        Severity.MEDIUM,
        "Bare except clause",
        "Bare except catches all exceptions including KeyboardInterrupt.",
        "Catch specific exception types.",
        "except ValueError as exc:",
    ),
    _Rule(
        re.compile(r"sk_(live|test)_[A-Za-z0-9]+", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.CRITICAL,
        "Stripe secret key exposed",
        "A Stripe secret key is present in source code.",
        "Store payment API keys in environment variables or a secrets manager.",
        'stripe.api_key = os.environ["STRIPE_SECRET_KEY"]',
    ),
    _Rule(
        re.compile(r"(card_number|cvv|cvc|pan)\s*=\s*[^#\n]+", re.IGNORECASE),
        IssueType.SECURITY,
        Severity.HIGH,
        "Raw card data in code",
        "Payment card data in code violates PCI-DSS requirements.",
        "Use a payment provider's tokenization — never handle raw card numbers.",
        "# token = stripe.Token.create(card=card_details)",
    ),
    _Rule(
        re.compile(
            r"log(ger)?\.(info|debug|warning|error)\s*\([^)]*"
            r"(card_number|cvv|cvc|password|secret|api_key|token)\s*[=)]",
            re.IGNORECASE,
        ),
        IssueType.SECURITY,
        Severity.HIGH,
        "Sensitive data in logs",
        "Payment or credential data may be written to application logs.",
        "Redact or omit sensitive fields from all log statements.",
        'logger.info("Payment processed for order=%s", order_id)',
    ),
]


def should_analyze_file(filename: str) -> bool:
    """Only scan production application code."""
    norm = filename.replace("\\", "/")
    lower = norm.lower()
    if any(lower.startswith(prefix) for prefix in EXCLUDED_PATH_PREFIXES):
        return False
    base = lower.rsplit("/", 1)[-1]
    if base in EXCLUDED_BASENAMES:
        return False
    if base.startswith("test_") or base.endswith("_test.py"):
        return False
    return True


def extract_diff_lines(patch: str) -> list[tuple[int | None, str]]:
    """Return (line_number_or_none, line_text) for all code lines in a unified diff."""
    lines: list[tuple[int | None, str]] = []
    current_line = 0
    for raw in patch.splitlines():
        if raw.startswith("@@"):
            match = re.search(r"\+(\d+)", raw)
            current_line = int(match.group(1)) if match else 0
            continue
        if raw.startswith("+++") or raw.startswith("---"):
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            lines.append((current_line, raw[1:]))
            current_line += 1
        elif raw.startswith("-"):
            lines.append((None, raw[1:]))
        elif raw.startswith(" "):
            lines.append((current_line, raw[1:]))
            current_line += 1
    return lines


def content_to_synthetic_patch(content: str) -> str:
    """Build a unified diff from full file content (for added files missing GitHub patch)."""
    file_lines = content.splitlines()
    header = f"@@ -0,0 +1,{max(len(file_lines), 1)} @@"
    body = "\n".join(f"+{line}" for line in file_lines)
    return f"{header}\n{body}" if body else header


def _is_quoted_documentation_line(line: str) -> bool:
    """Skip matches inside string literals (e.g. rule descriptions in config data)."""
    stripped = line.strip()
    if not stripped:
        return False
    if stripped[0] in "\"'":
        return stripped.endswith((",", '",', "',", '"', "'"))
    return False


def _is_sql_fstring_line(line: str) -> bool:
    """Only treat = f\" as SQL risk when the line involves SQL or execute."""
    lower = line.lower()
    sql_hints = ("select", "insert", "update", "delete", "drop", "execute", "query", "values", "where")
    return any(hint in lower for hint in sql_hints)


def analyze_patch(filename: str, patch: str | None) -> list[ReviewFinding]:
    if not patch or not patch.strip():
        return []
    if not should_analyze_file(filename):
        return []

    findings: list[ReviewFinding] = []
    seen: set[str] = set()

    for line_no, line in extract_diff_lines(patch):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if _is_quoted_documentation_line(line):
            continue

        for rule in RULES:
            match = rule.pattern.search(line)
            if not match:
                continue
            if rule.skip_if_quoted and _is_quoted_documentation_line(line):
                continue
            if rule.pattern.pattern == r"=\s*f['\"]":
                if not _is_sql_fstring_line(line):
                    continue

            key = f"{filename}:{rule.title}:{line_no}"
            if key in seen:
                continue
            seen.add(key)

            category = RULE_CATEGORY.get(rule.title, "Security")
            loc = f"line {line_no}" if line_no is not None else "removed line"
            findings.append(
                ReviewFinding(
                    issue_type=rule.issue_type,
                    severity=rule.severity,
                    category=category,
                    file=filename,
                    line=line_no,
                    explanation=f"{rule.title} — {rule.explanation} (`{stripped[:100]}`)",
                    impact=_impact_for(rule.severity, rule.title, rule.explanation),
                    production_risk=_production_risk_for(rule.severity, category),
                    recommendation=rule.recommendation,
                    suggested_fix=rule.suggested_fix,
                    confidence="confirmed",
                )
            )
            break

    return findings


def analyze_files(file_patches: list[tuple[str, str | None]]) -> list[ReviewFinding]:
    all_findings: list[ReviewFinding] = []
    for filename, patch in file_patches:
        all_findings.extend(analyze_patch(filename, patch))
    return all_findings
