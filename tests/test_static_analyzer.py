from app.models.review import IssueType, Severity
from app.services.static_analyzer import analyze_patch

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
