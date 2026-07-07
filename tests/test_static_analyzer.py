from app.models.review import IssueType, Severity
from app.services.static_analyzer import analyze_patch, analyze_files, should_analyze_file

VULNERABLE_PATCH = """@@ -0,0 +1,10 @@
+import os
+
+user_input = input("Enter command: ")
+os.system(user_input)
+
+password = "admin123"
+
+def login(password):
+    if password == "admin123":
+        print("Login Success")"""

PAYMENT_SERVICE_PATCH = """@@ -0,0 +1,40 @@
+import sqlite3
+import hashlib
+
+SECRET_KEY = "super-secret-prod-key"
+
+class PaymentService:
+    def create_user(self, username, password):
+        hashed_password = hashlib.md5(password.encode()).hexdigest()
+        query = f\"\"\"
+        INSERT INTO users(username,password)
+        VALUES('{username}','{hashed_password}')
+        \"\"\"
+        self.connection.execute(query)
+
+    def login(self, username, password):
+        hashed_password = hashlib.md5(password.encode()).hexdigest()
+        query = f\"\"\"
+        SELECT * FROM users
+        WHERE username='{username}'
+        AND password='{hashed_password}'
+        \"\"\"
+        self.connection.execute(query)"""


def test_static_analyzer_detects_command_injection():
    findings = analyze_patch("vulnerable.py", VULNERABLE_PATCH)
    types = {f.issue_type for f in findings}
    severities = {f.severity for f in findings}
    assert IssueType.SECURITY in types
    assert Severity.CRITICAL in severities
    assert any("os.system" in f.explanation for f in findings)


def test_static_analyzer_detects_hardcoded_secret():
    findings = analyze_patch("vulnerable.py", VULNERABLE_PATCH)
    assert any("Hardcoded credential" in f.explanation for f in findings)
    assert any(f.severity == Severity.HIGH for f in findings)


def test_static_analyzer_empty_patch():
    assert analyze_patch("empty.py", None) == []
    assert analyze_patch("empty.py", "") == []


def test_static_analyzer_clean_patch():
    patch = """@@ -1,2 +1,2 @@
 def greet():
-    print("hi")
+    print("hello")"""
    assert analyze_patch("app.py", patch) == []


def test_static_analyzer_detects_removed_line_vulnerability():
    patch = """@@ -10,3 +10,3 @@
 def run(cmd):
-    os.system(cmd)
+    subprocess.run([cmd], shell=False)"""
    findings = analyze_patch("runner.py", patch)
    assert any("Command injection" in f.explanation for f in findings)


def test_static_analyzer_skips_test_files():
    findings = analyze_patch("tests/test_review_workflow.py", VULNERABLE_PATCH)
    assert findings == []
    assert should_analyze_file("tests/test_app.py") is False
    assert should_analyze_file("scripts/test_review_integration.py") is False


def test_static_analyzer_skips_rule_documentation_strings():
    patch = """@@ -20,3 +20,3 @@
     _Rule(
-        "old",
+        "Use of os.system() can lead to command injection when input is user-controlled.",
         "recommendation","""
    findings = analyze_patch("app/services/static_analyzer.py", patch)
    assert findings == []


def test_static_analyzer_payment_service_real_issues():
    findings = analyze_patch("payment_service.py", PAYMENT_SERVICE_PATCH)
    titles = " ".join(f.explanation for f in findings)
    assert "Hardcoded secret key" in titles or "SECRET_KEY" in titles
    assert "SQL injection" in titles
    assert "Weak password hashing" in titles or "MD5" in titles
    assert not any("tests/" in f.file for f in findings)
    assert len(findings) >= 4


def test_static_analyzer_no_false_positive_on_sql_placeholder_label():
    patch = """@@ -32,3 +32,3 @@
         SELECT * FROM users
-        WHERE username='{username}'
+        WHERE username = ?
         AND password='{hashed_password}'"""
    findings = analyze_patch("payment_service.py", patch)
    assert not any("Hardcoded credential" in f.explanation for f in findings)


def test_analyze_files_only_production():
    findings = analyze_files([
        ("tests/test_app.py", VULNERABLE_PATCH),
        ("payment_service.py", PAYMENT_SERVICE_PATCH),
    ])
    files = {f.file for f in findings}
    assert "payment_service.py" in files
    assert not any(f.startswith("tests/") for f in files)
