"""Quick integration check: Ollama review with production prompt settings."""
import time

from app.models.config import Settings
from app.models.github import PullRequest
from app.ollama.client import OllamaClient
from app.services.review_engine import ReviewEngine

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

settings = Settings(
    OLLAMA_HOST="http://localhost:11434",
    OLLAMA_MODEL="phi3:mini",
    OLLAMA_TIMEOUT_SECONDS=600,
    OLLAMA_NUM_PREDICT=512,
    OLLAMA_NUM_CTX=2048,
)
client = OllamaClient(settings)
client.warmup()
engine = ReviewEngine(client)
pr = PullRequest(number=1, title="test", state="open", html_url="http://x", head_sha="abc")

start = time.time()
summary, findings = engine.analyze_chunk(pr, "vulnerable.py", "added", patch)
elapsed = time.time() - start
print(f"OK in {elapsed:.1f}s")
print("summary:", summary)
print("findings:", len(findings))
for f in findings:
    print(f" - [{f.severity}] {f.issue_type}: {f.explanation[:80]}")
