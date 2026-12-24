"""Writes files.json: which commit the server runs, and each file's SHA-256. Run after committing server changes."""
import hashlib
import json
import subprocess
from pathlib import Path

R = Path(__file__).resolve().parent.parent
SKIP = {"app.py", "pin.py", "files.json", "Dockerfile", "README.md", "telegram-bridge.js", "requirements.txt", "packages.txt"}
names = [n for n in subprocess.check_output(["git", "ls-files", "server", "motion"], cwd=R, text=True).split("\n") if n and Path(n).name not in SKIP]
commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=R, text=True).strip()
files = {n: hashlib.sha256(subprocess.check_output(["git", "show", f"HEAD:{n}"], cwd=R)).hexdigest() for n in names}
(R / "server" / "files.json").write_text(json.dumps({"commit": commit, "files": files}, indent=1) + "\n")
print(commit[:7], len(files))
