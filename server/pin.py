"""Writes files.json: which commit the server runs, and each file's SHA-256. Run after committing server changes.
5.8 It also stops when the app would not reach the phones: they keep one version whole (sw.js), so every change of its files needs a new
number, the same one in every place that names it."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
NAMED = {"sw.js": r'const VERSION = "v([\d.]+)"', "app.js": r'const VERSION = "([\d.]+)"', "js/orders.js": r'const EDITION = "([\d.]+)"', "index.html": r'^\}\)\("([\d.]+)"\);', "studio.html": r'^\}\)\("([\d.]+)"\);'}
ver = {n: re.search(p, (R / n).read_text(encoding="utf-8"), re.M)[1] for n, p in NAMED.items()}
if len(set(ver.values())) != 1:
    sys.exit(f"the version differs: {ver}")
git = lambda *a: subprocess.run(["git", *a], cwd=R, capture_output=True, text=True).stdout  # noqa: E731
live = re.search(NAMED["sw.js"], git("show", "origin/main:sw.js"))
shell = set(re.findall(r'"([^"]+\.\w+)"', re.search(r"PRECACHE = \[(.*?)\];", (R / "sw.js").read_text(encoding="utf-8"), re.S)[1]))
new = shell & set(git("diff", "--name-only", "origin/main").split("\n"))
if live and live[1] == ver["sw.js"] and new:
    sys.exit(f"{ver['sw.js']} is already published: give a new number, or phones will not get {sorted(new)}")
SKIP = {"app.py", "pin.py", "files.json", "Dockerfile", "README.md", "telegram-bridge.js", "requirements.txt", "packages.txt"}
names = [n for n in subprocess.check_output(["git", "ls-files", "server", "motion"], cwd=R, text=True).split("\n") if n and Path(n).name not in SKIP]
commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=R, text=True).strip()
files = {n: hashlib.sha256(subprocess.check_output(["git", "show", f"HEAD:{n}"], cwd=R)).hexdigest() for n in names}
(R / "server" / "files.json").write_text(json.dumps({"commit": commit, "files": files}, indent=1) + "\n")
print(commit[:7], len(files))
