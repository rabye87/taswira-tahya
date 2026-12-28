"""🚢 8.2 The last step of the engineer, only after its owner's tap: one repair becomes one release, made the way a person makes it (pin.py):
      1. the code   2. server/files.json with the new fingerprints   3. app.py and Dockerfile name it
Then the server takes it like every other version (updates.py): named by its full number, every file checked. Nothing in that way was changed for the engineer.

It needs one key, GITHUB_FIX_KEY, that the owner makes and puts in the Space himself: a «fine-grained» GitHub key for this one repository, with «Contents: read
and write» and nothing else. This file alone uses it; no model sees it, and what the engineer tries never runs where it is.
What is published is exactly what was tried: the change is signed when it was tried, it is judged again here, and what GitHub gives back is compared before «main» moves.
«main» only moves forward, and only when nobody else published something in between. Without the key the repair is given as a file."""
import base64
import hashlib
import json
import os
import re

import httpx

import code_map as C
import updates

API = "https://api.github.com/repos/" + updates.REPO


class Cannot(RuntimeError):
    """In the owner's words: why nothing was published. Nothing was changed."""


_K = {"key": ""}


def key() -> str:
    """Taken out of the environment the first time: the programs that this server starts (ffmpeg, the drawing scripts) don't inherit it"""
    k = os.environ.pop("GITHUB_FIX_KEY", None)
    if k is not None:
        _K["key"] = k.strip()
    return _K["key"]


def _call(method, path, **body):
    r = httpx.request(method, API + path, headers={"Authorization": "Bearer " + key(), "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "taswira-engineer/1.0"}, json=body or None, timeout=40, follow_redirects=False)
    if r.status_code in (401, 403, 404):
        raise Cannot("مفتاح GitHub ما قبلوش، ولا ما عندوش الحق يكتب. شوف كان مازال صالح وفيه «Contents: Read and write».")
    if r.status_code >= 300:
        raise Cannot(f"GitHub ما قبلش الخطوة ({r.status_code}). ما بدّلنا شي.")
    return r.json() if r.content else {}


def head() -> str:
    return str(_call("GET", "/git/ref/heads/main")["object"]["sha"])


def _text(name, at) -> str:
    d = _call("GET", f"/contents/{name}?ref={at}")
    if d.get("content"):
        return base64.b64decode(d["content"]).decode("utf-8")
    return base64.b64decode(_call("GET", f"/git/blobs/{d['sha']}")["content"]).decode("utf-8")          # files over 1 MB come this way


def _commit(files: dict, note: str, parent: str) -> str:
    tree = [{"path": n, "mode": "100644", "type": "blob", "sha": _call("POST", "/git/blobs", content=base64.b64encode(t.encode()).decode(), encoding="base64")["sha"]} for n, t in files.items()]
    t = _call("POST", "/git/trees", base_tree=_call("GET", f"/git/commits/{parent}")["tree"]["sha"], tree=tree)
    return _call("POST", "/git/commits", message=note, tree=t["sha"], parents=[parent])["sha"]


def _pins(at, commit, raw) -> dict:
    """what pin.py --release writes"""
    h, out = hashlib.sha256(raw.encode()).hexdigest(), {}
    for f, p, new in (("app.py", r"^PINNED = \(.*\)$", f'PINNED = ("{commit}", "{h}")'), ("Dockerfile", r"SERVER_COMMIT=[0-9a-f]{40}", f"SERVER_COMMIT={commit}"), ("Dockerfile", r"SERVER_MANIFEST_SHA256=[0-9a-f]*$", f"SERVER_MANIFEST_SHA256={h}")):
        t, k = re.subn(p, new, out.get("server/" + f) or _text("server/" + f, at), flags=re.M)
        if k != 1:
            raise Cannot("ملف النسخة ما يشبّهش للي نعرفوه. ما بدّلنا شي.")
        out["server/" + f] = t
    return out


def release(files: dict, was: dict, note: str, name: str) -> str:
    """files: {server/x.py: the whole new text}; was: {server/x.py: SHA-256 of the text it was made from}. → the new number of «main»"""
    if not key():
        raise Cannot("key")
    if not files or any(C.SHUT.fullmatch(n) or not re.fullmatch(r"(server|motion)/[A-Za-z0-9_]{1,60}\.py", n) for n in files):
        raise Cannot("الملفات هاذم مسكّرين على المهندس.")
    at = head()
    m = json.loads(_text("server/files.json", at))
    if any(m["files"].get(n) != h for n, h in was.items()):
        raise Cannot("الكود هذا تبدّل من وقت اللي تجرّبت التصليحة. لازم نعاودو نجرّبوها على النسخة الجديدة.")
    note = re.sub(r"[^\w\s.,:;()«»-]", " ", note)[:160] + "\n\nMade by the platform's own engineer, tried in its cage, published by its owner's tap."
    one = _commit(files, note, at)
    m = {"commit": one, "files": {**m["files"], **{n: hashlib.sha256(t.encode()).hexdigest() for n, t in files.items()}}}
    raw = json.dumps(m, indent=1) + "\n"
    two = _commit({"server/files.json": raw}, f"{name}: the list of the server's files", one)
    three = _commit(_pins(at, two, raw), f"{name}: the server runs this list", two)
    _call("POST", "/git/refs", ref=f"refs/heads/engineer/{re.sub(r'[^a-z0-9-]', '', name.lower().replace(' ', '-'))}-{three[:7]}", sha=three)
    _, code, got = updates.read(three)                                    # what GitHub really has now, read without the key, like the server will
    if code != one or got != m["files"]:
        raise Cannot("GitHub رجّع حاجة موش كيف اللي بعثناها. ما نشرنا شي.")
    if head() != at:
        raise Cannot("نسخة أخرى تنشرت في نفس الوقت. عاود بعد دقيقة.")
    _call("PATCH", "/git/refs/heads/main", sha=three, force=False)
    return three


def old(name: str, at: str) -> str:
    """a file as it was in a version, to take a repair back"""
    return _text(name, at)
