import time
import requests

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

SHORT = f"""Code review PR #1 file vulnerable.py. Return JSON only:
{{"summary":"one sentence","findings":[{{"issue_type":"security|bug|quality","severity":"critical|high|medium|low","file":"vulnerable.py","explanation":"","recommendation":"","suggested_fix":""}}]}}

Diff:
{patch}"""

payload = {
    "model": "phi3:mini",
    "prompt": SHORT,
    "stream": False,
    "format": "json",
    "keep_alive": "30m",
    "options": {"num_predict": 512, "temperature": 0.1, "num_ctx": 2048},
}
start = time.time()
r = requests.post("http://localhost:11434/api/generate", json=payload, timeout=300)
print(f"short+full patch: {time.time()-start:.1f}s status={r.status_code}")
print(r.json().get("response","")[:300])
