# السرفار متاع «تصويرة تحيا»: ما يخدّم كان نسخة وحدة معروفة من GitHub، ويتثبّت من كل ملف قبل ما يحلّو.
# This file is the only one kept in the Space itself. It never runs what is on a branch: only one commit, named by its full number.
#   SERVER_COMMIT           (Space variable, optional) the commit to run: 40 hex digits. Without it: PINNED below.
#   SERVER_MANIFEST_SHA256  (optional) the SHA-256 of server/files.json at that commit: then even that list is checked.
#   SERVER_APPROVALS=off    (optional) only the two above decide; the owner's «حدّث السرفار» in the bot changes nothing.
# The owner's tap in the bot approves one commit (server/updates.py): the approval is signed with a key made from BOT_TOKEN, says which pin it
# replaces, and is dropped as soon as SERVER_COMMIT (or PINNED) is changed: so a rollback by hand always wins.
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

RAW = "https://raw.githubusercontent.com/rabye87/taswira-tahya/"
HERE = Path(__file__).resolve().parent
PINNED = ("8e8c3d47552dfa64459dcacaf233bcd30b568b20", "f25041def41c5977a9040ab1b9a6b6a34b9d49a80f1e6d36592e7e8df9d64c31")
COMMIT, SHA = re.compile(r"[0-9a-f]{40}"), re.compile(r"[0-9a-f]{64}")
NAME = re.compile(r"(server|motion)/[A-Za-z0-9_][A-Za-z0-9._-]{0,80}")
OWN = {"app.py", "Dockerfile", "requirements.txt", "packages.txt"}      # the Space's own: never replaced from here
WAITS = (0, 3, 10, 30)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def get(path, headers=None, most=30_000_000):
    err = None
    for wait in WAITS:
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(path, headers={"User-Agent": "media-finder/1.0", **(headers or {})}), timeout=60) as r:
                data = r.read(most + 1)
            if len(data) > most:
                raise ValueError("too big: " + path)
            return data
        except OSError as e:
            err = e
            if getattr(e, "code", 0) in (401, 403, 404):
                break
    raise err


def pin():
    """The commit chosen by hand: the variable, else the one written above. A badly written one stops everything."""
    c, m = os.environ.get("SERVER_COMMIT", "").strip(), os.environ.get("SERVER_MANIFEST_SHA256", "").strip()
    c, m = (c, m) if c else PINNED
    if not COMMIT.fullmatch(c):
        raise SystemExit("SERVER_COMMIT must be the full commit number: 40 digits, 0-9 a-f")
    if m and not SHA.fullmatch(m):
        raise SystemExit("SERVER_MANIFEST_SHA256 must be 64 digits, 0-9 a-f")
    return c, m


def signature(rec):
    key = hashlib.sha256(b"taswira-update:" + os.environ.get("BOT_TOKEN", "").strip().encode()).digest()
    return hmac.new(key, "|".join(str(rec.get(k, "")) for k in ("commit", "manifest", "base", "at")).encode(), hashlib.sha256).hexdigest()


def approval(raw, base):
    """What the owner approved in the bot, only when it is whole, signed by this server, and made on top of the pin of today."""
    try:
        r = json.loads(raw)
        good = os.environ.get("BOT_TOKEN", "").strip() and COMMIT.fullmatch(r["commit"]) and SHA.fullmatch(r["manifest"]) and r["base"] == base and hmac.compare_digest(r["sig"], signature(r))
        return (r["commit"], r["manifest"], int(r["at"])) if good else None
    except (ValueError, KeyError, TypeError):
        return None


def approved(base):
    if os.environ.get("SERVER_APPROVALS", "on").strip().lower() == "off":
        return None
    got = []
    f = HERE / ".release" / "approved.json"                             # this disk (a restart), then the private copy (a new machine)
    if f.exists():
        got.append(approval(f.read_bytes(), base))
    token, who = os.environ.get("HF_TOKEN", "").strip(), os.environ.get("SPACE_ID", "").partition("/")[0]
    repo = os.environ.get("AGENT_DB_REPO", "").strip() or (who + "/taswira-agent-db" if who else "")
    if token and re.fullmatch(r"[\w.-]+/[\w.-]+", repo) and not any(got):
        try:
            got.append(approval(get(f"https://huggingface.co/datasets/{repo}/resolve/main/global/update.json", {"Authorization": "Bearer " + token}, 10_000), base))
        except Exception as e:  # noqa: BLE001
            print("server files: no approval read:", type(e).__name__, flush=True)
    got = [x for x in got if x]
    return max(got, key=lambda x: x[2])[:2] if got else None


def place(name):
    """server/x.py -> x.py, motion/y.py -> motion/y.py; nothing else, and never out of this folder"""
    if not NAME.fullmatch(name) or ".." in name or name.removeprefix("server/") in OWN:
        raise ValueError("a file that may not come: " + name[:60])
    return HERE / name.removeprefix("server/")


def manifest(raw, want=""):
    if want and sha(raw) != want:
        raise ValueError("files.json is not the approved one")
    m = json.loads(raw)
    if not COMMIT.fullmatch(m["commit"]) or not m["files"] or not all(SHA.fullmatch(h) for h in m["files"].values()):
        raise ValueError("files.json is not written well")
    return m["commit"], {place(n): (n, h) for n, h in m["files"].items()}


def update(commit, want=""):
    """All the files of that commit, each one checked, or nothing at all is changed."""
    keep = HERE / ".release" / (commit + ".json")
    raw = keep.read_bytes() if keep.exists() else b""
    if not raw or (want and sha(raw) != want):
        raw = get(f"{RAW}{commit}/server/files.json")
    at, files = manifest(raw, want)
    new = {}
    for f, (name, h) in files.items():
        if not f.exists() or sha(f.read_bytes()) != h:
            new[f] = get(f"{RAW}{at}/{name}")
            if sha(new[f]) != h:
                raise ValueError("not the expected file: " + name)
    for f, data in new.items():
        f.parent.mkdir(exist_ok=True)
        f.with_name(f.name + ".new").write_bytes(data)
    for f in new:
        os.replace(f.with_name(f.name + ".new"), f)
    if any(sha(f.read_bytes()) != h for f, (_, h) in files.items()):
        raise ValueError("a file changed while it was put in place")
    keep.parent.mkdir(exist_ok=True)
    keep.write_bytes(raw)
    print("server files:", commit[:10], len(files), "checked,", len(new), "new", flush=True)
    return commit


def choose():
    base, want = pin()
    err = None
    for c, m in [x for x in (approved(base), (base, want)) if x]:
        try:
            return update(c, m), base
        except Exception as e:  # noqa: BLE001
            err = e
            print("server files:", c[:10], "not used:", type(e).__name__, str(e)[:120], flush=True)
    raise SystemExit(f"no checked version of the server can be run: {err!r}"[:300])


if __name__ == "__main__":
    os.environ["SERVER_RUNNING"], os.environ["SERVER_BASE"] = choose()
    sys.path.insert(0, str(HERE))
    import uvicorn
    from bot_sender import app
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT") or 7860), proxy_headers=False, server_header=False, timeout_keep_alive=20)
