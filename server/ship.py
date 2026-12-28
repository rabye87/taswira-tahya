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


# ------------------------------------------------------------------ how the app looks (9.3): the style files and a few words, never code
def _app(files: dict, at: str, note: str, name: str) -> str:
    one = _commit(files, re.sub(r"[^\w\s.,:;()«»-]", " ", note)[:160] + "\n\nMade by the platform's own designer, measured on every screen, published by its owner's tap.", at)
    _call("POST", "/git/refs", ref=f"refs/heads/engineer/{re.sub(r'[^a-z0-9-]', '', name.lower().replace(' ', '-'))}-{one[:7]}", sha=one)
    for n, t in files.items():
        if updates._get(f"{updates.RAW}{one}/{n}") != t.encode():
            raise Cannot("GitHub رجّع حاجة موش كيف اللي بعثناها. ما نشرنا شي.")
    if head() != at:
        raise Cannot("نسخة أخرى تنشرت في نفس الوقت. عاود بعد دقيقة.")
    _call("PATCH", "/git/refs/heads/main", sha=one, force=False)
    return one


def release_app(files: dict, was: dict, did: list, note: str, name: str) -> str:
    """files: {styles.css: the whole new text, ..., sw.js}; did: the small changes that it was made of. They are made again here, on what GitHub has now: only
    when exactly the same comes out it is published. So nothing but these changes can go this way, whatever the files say"""
    import designer as D
    if not key():
        raise Cannot("key")
    if "sw.js" not in files or len(files) < 2 or any(n != "sw.js" and n not in D.FILES and not D.TEXT_IN.fullmatch(n) for n in files):
        raise Cannot("الملفات هاذم مسكّرين على المهندس.")
    at = head()
    now = {n: _text(n, at) for n in files}
    if any(hashlib.sha256(now[n].encode()).hexdigest() != was.get(n) for n in files):
        raise Cannot("التطبيق تبدّل من وقت اللي قسناه. اضغط «عاود» باش نقيسوه من جديد.")
    try:
        same = D.replay({n: t for n, t in now.items() if n != "sw.js"}, did) == {n: t for n, t in files.items() if n != "sw.js"} and D.newer(now["sw.js"]) == files["sw.js"]
    except C.Wrong:
        same = False
    if not same:
        raise Cannot("التبديل فيه حاجة موش من اللي قسناهم. ما نشرناهش.")
    return _app(files, at, note, name)


def undo_app(files: dict, base: str, name: str) -> str:
    """The look as it was before, with a new number, so that the phones bring it"""
    import designer as D
    at = head()
    if any(_text(n, at) != t for n, t in files.items() if n != "sw.js"):
        raise Cannot("الشكل هذا تبدّل بعد التصليحة، فما ننجّمش نرجّعو وحدي بلا ما نخسّر حاجة أخرى. قلّها لـ Claude.")
    return _app({**{n: _text(n, base) for n in files if n != "sw.js"}, "sw.js": D.newer(_text("sw.js", at))}, at, "The look is taken back as it was", name)


def old(name: str, at: str) -> str:
    """a file as it was in a version, to take a repair back"""
    return _text(name, at)
