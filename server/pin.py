"""Writes files.json: which commit the server runs, and each file's SHA-256. Run after committing server changes.
5.8 It also stops when the app would not reach the phones: they keep one version whole (sw.js), so every change of its files needs a new
number, the same one in every place that names it.
6.12 A release is three commits:
    python3 server/ahead.py           the files that the pages start with (before csp.py)
    python3 server/csp.py             the pages' rules (before the first commit; this file refuses pages without the right ones)
    git commit ...                    1. the code
    python3 server/pin.py             2. commit server/files.json: the list of the server's files at (1), with their SHA-256
    python3 server/pin.py --release   3. commit app.py and Dockerfile: they now name (2) and the SHA-256 of its list. This app.py goes in the Space"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ahead
import csp

R = Path(__file__).resolve().parent.parent


def release():
    """Writes into app.py and the Dockerfile the commit that holds files.json, and the SHA-256 of that list."""
    show = lambda *a: subprocess.check_output(["git", *a], cwd=R)  # noqa: E731
    at = show("log", "-1", "--format=%H", "--", "server/files.json").decode().strip()
    raw = show("show", f"{at}:server/files.json")
    if raw != (R / "server" / "files.json").read_bytes():
        sys.exit("files.json is not committed yet")
    m, h = json.loads(raw), hashlib.sha256(raw).hexdigest()
    for n, want in m["files"].items():
        if hashlib.sha256(show("show", f"{m['commit']}:{n}")).hexdigest() != want or hashlib.sha256((R / n).read_bytes()).hexdigest() != want:
            sys.exit(f"{n} changed after files.json was written: run pin.py again")
    for f, p, new in (("app.py", r'^PINNED = \(.*\)$', f'PINNED = ("{at}", "{h}")'), ("Dockerfile", r"SERVER_COMMIT=[0-9a-f]{40}", f"SERVER_COMMIT={at}"), ("Dockerfile", r"SERVER_MANIFEST_SHA256=[0-9a-f]*$", f"SERVER_MANIFEST_SHA256={h}")):
        t = (R / "server" / f).read_text(encoding="utf-8")
        t, k = re.subn(p, new, t, flags=re.M)
        if k != 1:
            sys.exit(f"{f}: the place of the commit is not found")
        (R / "server" / f).write_text(t, encoding="utf-8")
    print("app.py and Dockerfile run", at[:10], h[:10])


old = [n for n in ahead.PAGES if not ahead.good(n)]
if old:
    sys.exit(f"the list of files inside {old} is not the right one: python3 server/ahead.py, python3 server/csp.py, then commit")
bad = [n for n in csp.PAGES if not csp.good(n)]
if bad:
    sys.exit(f"the rules inside {bad} are not the right ones: python3 server/csp.py, then commit")
if "--release" in sys.argv:
    release()
    sys.exit()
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
SKIP = {"app.py", "pin.py", "csp.py", "ahead.py", "files.json", "Dockerfile", "README.md", "telegram-bridge.js", "requirements.txt", "packages.txt"}
names = [n for n in subprocess.check_output(["git", "ls-files", "server", "motion"], cwd=R, text=True).split("\n") if n and Path(n).name not in SKIP]
commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=R, text=True).strip()
files = {n: hashlib.sha256(subprocess.check_output(["git", "show", f"HEAD:{n}"], cwd=R)).hexdigest() for n in names}
(R / "server" / "files.json").write_text(json.dumps({"commit": commit, "files": files}, indent=1) + "\n")
print(commit[:7], len(files))
