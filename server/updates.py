"""6.12 🔄 The server's own updates. app.py runs one commit, never a branch; here the owner's tap in the bot (or the app) approves the next one:
the commit is named by its full number, every file of it is brought and checked, and only then the approval is signed and written. A half
published or changed version is refused and nothing moves."""
import hashlib
import hmac
import json
import os
import re
import time
from pathlib import Path

import httpx

REPO = "rabye87/taswira-tahya"
GIT, RAW = f"https://github.com/{REPO}.git", f"https://raw.githubusercontent.com/{REPO}/"
HERE = Path(__file__).resolve().parent
COMMIT, SHA = re.compile(r"[0-9a-f]{40}"), re.compile(r"[0-9a-f]{64}")
NAME = re.compile(r"(server|motion)/[A-Za-z0-9_][A-Za-z0-9._-]{0,80}")
UA = {"User-Agent": "media-finder/1.0"}


def pinned() -> bool:
    """Is the Space's own app.py the one that runs pinned commits only? (An older one still takes the last files of the branch.)"""
    try:
        return "SERVER_COMMIT" in (HERE / "app.py").read_text(encoding="utf-8")
    except OSError:
        return False


def running() -> str:
    return os.environ.get("SERVER_RUNNING", "")


def _get(url: str, most=30_000_000) -> bytes:
    with httpx.stream("GET", url, headers=UA, timeout=30, follow_redirects=False) as r:
        r.raise_for_status()
        out = bytearray()
        for b in r.iter_bytes():
            out += b
            if len(out) > most:
                raise ValueError("too big")
    return bytes(out)


def latest() -> str:
    """The full number of the last published commit (only a number is read here, nothing that runs)."""
    t = _get(GIT + "/info/refs?service=git-upload-pack", 3_000_000).decode("ascii", "replace")
    m = re.search(r"([0-9a-f]{40}) refs/heads/main\n", t)
    if not m:
        raise ValueError("the last version has no number")
    return m[1]


def read(commit: str) -> tuple:
    """files.json of one commit: (its SHA-256, the commit of the files, {name: SHA-256})"""
    if not COMMIT.fullmatch(commit or ""):
        raise ValueError("not a full commit number")
    raw = _get(f"{RAW}{commit}/server/files.json", 400_000)
    m = json.loads(raw)
    if not COMMIT.fullmatch(m["commit"]) or not m["files"]:
        raise ValueError("files.json is not written well")
    for n, h in m["files"].items():
        if not NAME.fullmatch(n) or ".." in n or not SHA.fullmatch(h):
            raise ValueError("a file that may not come: " + n[:60])
    return hashlib.sha256(raw).hexdigest(), m["commit"], m["files"]


def changed(files: dict) -> list:
    out = []
    for n, h in files.items():
        f = HERE / n.removeprefix("server/")
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != h:
            out.append(n)
    return out


def check(commit: str) -> str:
    """Brings every file that is new in that commit and checks it. Returns the SHA-256 of its list."""
    want, at, files = read(commit)
    for n in changed(files):
        if hashlib.sha256(_get(f"{RAW}{at}/{n}")).hexdigest() != files[n]:
            raise ValueError("not the expected file: " + n)
    return want


def signature(rec: dict) -> str:
    key = hashlib.sha256(b"taswira-update:" + os.environ.get("BOT_TOKEN", "").strip().encode()).digest()
    return hmac.new(key, "|".join(str(rec.get(k, "")) for k in ("commit", "manifest", "base", "at")).encode(), hashlib.sha256).hexdigest()


def approve(commit: str, manifest: str, folder=None) -> dict:
    """Signed, on this disk for the restart that follows, and in the private copy (folder) for a new machine."""
    base = os.environ.get("SERVER_BASE", "")
    if not COMMIT.fullmatch(commit) or not SHA.fullmatch(manifest) or not COMMIT.fullmatch(base):
        raise ValueError("this can't be approved")
    rec = {"commit": commit, "manifest": manifest, "base": base, "at": int(time.time())}
    rec["sig"] = signature(rec)
    for d in [HERE / ".release"] + ([Path(folder) / "global"] if folder else []):
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / "approved.part"
        tmp.write_text(json.dumps(rec))
        os.replace(tmp, d / ("approved.json" if d.name == ".release" else "update.json"))
    return rec
