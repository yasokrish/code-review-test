"""Quick integration check: static scan (instant) + optional Ollama enhancement."""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.models.config import Settings
from app.models.github import PullRequest
from app.ollama.client import OllamaClient
from app.services.review_engine import ReviewEngine
from app.services.static_analyzer import analyze_patch

patch = """@@ -0,0 +1,10 @@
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

start = time.time()
static_findings = analyze_patch("vulnerable.py", patch)
static_elapsed = time.time() - start
print(f"Static scan: {len(static_findings)} finding(s) in {static_elapsed * 1000:.1f}ms")
for f in static_findings:
    print(f" - [{f.severity}] {f.issue_type}: {f.explanation[:80]}")

settings = Settings(
    OLLAMA_HOST="http://localhost:11434",
    OLLAMA_MODEL="phi3:mini",
    OLLAMA_TIMEOUT_SECONDS=600,
    OLLAMA_AI_TIMEOUT_SECONDS=120,
    OLLAMA_NUM_PREDICT=256,
    OLLAMA_NUM_CTX=2048,
)
client = OllamaClient(settings)
engine = ReviewEngine(client)
pr = PullRequest(number=1, title="test", state="open", html_url="http://x", head_sha="abc")

print("\nOptional AI enhancement (set ENABLE_AI_ENHANCEMENT=true in .env to use in app)...")
if "--static-only" in sys.argv:
    raise SystemExit(0)

start = time.time()
try:
    summary, ai_findings = engine.analyze_pull_request(
        pr,
        [("vulnerable.py", "added", patch)],
        timeout_seconds=settings.ollama_ai_timeout_seconds,
    )
    elapsed = time.time() - start
    print(f"AI OK in {elapsed:.1f}s — {len(ai_findings)} finding(s)")
    print("summary:", summary)
except Exception as exc:
    print(f"AI skipped/failed ({time.time() - start:.1f}s): {exc}")
