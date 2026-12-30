"""☁️ 9.8 a free GPU for the pictures, and one more brain: Cloudflare's Workers AI, asked through the person's own bridge (telegram-bridge.js 3 with
the binding AI), so there is no new key and no new account.
  the way  9.9.1 the bridge can always reach this server, this server can't always reach the bridge. So the bridge comes (telegram-bridge.js 4: somebody of it
           stands here the whole minute), takes the question that waits, asks the GPU and brings the answer. With bridge 3: straight, as before
  pictures FLUX.2 klein 4B (Black Forest Labs, Apache-2.0): a picture in some seconds; it can be shown a face that must stay the same
  words    Gemma 4 26B (Google's open model): it answers when Gemini's free share of the day is used up
The free share is 10,000 neurons a day for the whole account and comes back at midnight, Greenwich. On the free plan nothing can be paid: Cloudflare says
no. This file counts too and stops a little before, so that an account with a paid plan isn't charged for this app either. Then the painter of this
server goes on (draw.py): slower, and without any limit."""
import base64
import io
import json
import os
import re
import threading
import time
from pathlib import Path

import httpx

PAINTER, BRAIN = "@cf/black-forest-labs/flux-2-klein-4b", "@cf/google/gemma-4-26b-a4b-it"
SIZES = {"9:16": (768, 1360), "16:9": (1360, 768), "1:1": (1024, 1024), "4:5": (912, 1136)}      # at most one million points: the smallest price
MOST, OTHERS, WORDS = 9700, 3500, 4000      # neurons a day: together, what those who aren't the owner may use of it, and what questions may (the rest is for pictures)
PICTURE, SHOWN = 104.2, 5.5           # one picture; one face that it is shown
READ, WRITE = 9091e-6, 27273e-6       # a word that the brain reads, one that it writes
KEY = None                            # set by bot_sender: the key that the bridge knows
FILE = Path(os.environ.get("AMPIXA_TH_CACHE") or Path.home() / ".cache") / "cloud.json"
_L, _S = threading.RLock(), {"day": 0, "used": 0.0, "others": 0.0, "words": 0.0, "off": 0.0, "why": "", "bad": 0, "read": False}
_C, _asks, BORN = threading.Condition(), {}, time.time()      # the questions that the bridge will take: id -> {model, type, body, told, taken, back}
web = httpx.Client(timeout=90)


class Out(RuntimeError):
    """The free share of the day is used up, or it can't be reached now: somebody else does it."""


def _day() -> int:
    return int(time.time() // 86400)


def _state() -> dict:
    with _L:
        if not _S["read"]:
            _S["read"] = True
            try:
                d = json.loads(FILE.read_text())
                _S.update({k: float(d[k]) for k in ("used", "others", "words")}, day=int(d["day"]))
            except (OSError, ValueError, KeyError, TypeError):
                pass
        if _S["day"] != _day():
            _S.update(day=_day(), used=0.0, others=0.0, words=0.0)
        return _S


def _spent(n: float, own: bool, words=False):
    with _L:
        s = _state()
        s["used"] += n
        s["others"] += 0 if own else n
        s["words"] += n if words else 0
        try:
            FILE.parent.mkdir(parents=True, exist_ok=True)
            FILE.write_text(json.dumps({k: s[k] for k in ("day", "used", "others", "words")}))
        except OSError:
            pass


def there() -> bool:
    """is the bridge there, with its GPU?"""
    import chatdb
    b = chatdb.bridge
    return bool(KEY and b["v"] >= 3 and b.get("ai") and (time.time() - b.get("heard", 0) < 200 if b["v"] >= 4 else b["at"]))


def left(own=True) -> float:
    """the neurons that this person may still use today"""
    with _L:
        s = _state()
        return max(0.0, MOST - s["used"] if own else min(MOST - s["used"], OTHERS - s["others"]))


def on(own=True, n=1) -> bool:
    """can it paint n pictures now?"""
    return there() and time.time() > _S["off"] and left(own) >= n * (PICTURE + SHOWN)


def soon(own=True) -> bool:
    """not now, but in a minute or two: nobody starts the slow painter for that"""
    import chatdb
    if not KEY or left(own) < PICTURE + SHOWN:
        return False
    if not chatdb.bridge.get("heard"):                   # this server has just started: the bridge comes every minute
        return time.time() - BORN < 130
    return there() and _S["bad"] < 3 and 0 < _S["off"] - time.time() < 130


def state() -> dict:
    """for the owner's page: is it there, how many pictures are left today"""
    import chatdb
    return {"bridge": chatdb.bridge["v"], "at": chatdb.bridge["at"], "ai": bool(chatdb.bridge.get("ai")), "left": int(left() // (PICTURE + SHOWN)) if there() else 0, "of": int(MOST // (PICTURE + SHOWN)),
            "rests": there() and time.time() <= _S["off"], "why": _S["why"] if _S["bad"] or time.time() <= _S["off"] else ""}


def _rest(until: float, why: str):
    with _L:
        _S.update(off=until, why=why, bad=_S["bad"] + 1)
    print("cloud:", why, "for", round(max(0, until - time.time())), "s", flush=True)


class _Back:
    def __init__(self, status: int, body: bytes):
        self.status_code, self.body = status, body

    @property
    def text(self):
        return self.body.decode("utf-8", "replace")

    def json(self):
        return json.loads(self.body)


def waiting() -> list:
    """the questions that nobody took yet, told to the bridge that stands here; again after some seconds when it didn't take them"""
    now = time.time()
    with _C:
        l = [(i, a) for i, a in _asks.items() if not a["taken"] and now - a["told"] > 6][:4]
        for _, a in l:
            a["told"] = now
    return [{"id": i, "model": a["model"]} for i, a in l]


def take(i: str):
    """one question, given once -> (its type, its body) or None"""
    with _C:
        a = _asks.get(i)
        if not a or a["taken"]:
            return None
        a["taken"] = time.time()
        _C.notify_all()
        return a["type"], a["body"]


def back(i: str, status: int, body: bytes) -> bool:
    with _C:
        a = _asks.get(i)
        if not a or not a["taken"] or a["back"]:
            return False
        a["back"] = _Back(status, body)
        _C.notify_all()
        return True


def _round(model: str, wait: float, body: dict) -> _Back:
    """the question lies here until the bridge takes it, then until it brings the answer. Out: it didn't come, or it came back without one"""
    import secrets
    q = web.build_request("POST", "https://bridge/ai", **body)
    i, a = secrets.token_urlsafe(12), {"model": model, "type": q.headers["content-type"], "body": q.read(), "told": 0.0, "taken": 0.0, "back": None}
    with _C:
        _asks[i] = a
        try:
            if not _C.wait_for(lambda: a["taken"], min(wait, 75)):
                raise Out("the bridge didn't come")
            if not _C.wait_for(lambda: a["back"], wait):
                raise Out("the bridge brought no answer")
            return a["back"]
        finally:
            _asks.pop(i, None)


def _ask(model: str, wait: float, body: dict):
    import chatdb
    return _round(model, wait, body) if chatdb.bridge["v"] >= 4 else web.post(chatdb.bridge["at"] + "/ai", headers={"x-hook-key": KEY(), "x-ai-model": model}, timeout=wait, **body)


def _call(model: str, wait: float, **body) -> dict:
    import chatdb
    if not there():
        raise Out("not there")
    for again in (True, False):
        try:
            r = _ask(model, wait, body)
        except Out as e:
            _rest(time.time() + 60, str(e))
            raise
        except httpx.HTTPError as e:
            if again and isinstance(e, (httpx.ConnectError, httpx.ConnectTimeout, httpx.RemoteProtocolError)):               # a line that failed once is tried once more
                time.sleep(2.5)
                continue
            _rest(time.time() + 60, type(e).__name__)
            raise Out(type(e).__name__)
        if r.status_code == 200:
            _S["bad"] = 0
            try:
                d = r.json()
            except ValueError:
                raise RuntimeError("cloud: no answer")
            return d["result"] if isinstance(d, dict) and isinstance(d.get("result"), dict) else d
        said = r.text[:400]
        if re.search(r"\b3036\b|daily free allocation", said):               # the share of the day is gone, whoever used it
            with _L:
                _state()["used"] = float(MOST)
            _rest((_day() + 1) * 86400 + 60, "used up for today")
            raise Out("used up")
        if r.status_code == 501:                                              # the binding was taken away
            chatdb.bridge["ai"] = False
            raise Out("no binding")
        if r.status_code in (408, 429, 500, 502, 503, 504) and again:         # many ask at once: one more try
            time.sleep(2.5)
            continue
        if r.status_code in (401, 403, 404, 410, 429, 500, 502, 503, 504):
            _rest(time.time() + (3600 if r.status_code < 429 else 60), f"HTTP {r.status_code}")
            raise Out(f"HTTP {r.status_code}")
        raise RuntimeError(f"cloud: HTTP {r.status_code} {re.sub(r'[^ -~]', ' ', said)[:120]}")       # this one question only (its own rules refused the words, for example)
    raise Out("busy")


def small(jpg: bytes, most=504) -> bytes:
    """a picture that it may be shown: under 512 points on each side"""
    from PIL import Image
    im = Image.open(io.BytesIO(jpg)).convert("RGB")
    im.thumbnail((most, most), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=92)
    return b.getvalue()


def paint(words: str, ratio="9:16", seed=None, face=None, own=True) -> bytes:
    """English words -> the picture as it came (nobody has looked at it yet: draw.py does, before anybody sees it). face: a picture of the person who must be in it;
    10.3 or a list of at most four: everybody who must be in it, each on his own"""
    faces = [face] if isinstance(face, bytes) else list(face or [])[:4]
    if left(own) < PICTURE + SHOWN * max(1, len(faces)):
        raise Out("used up")
    w, h = SIZES.get(ratio, SIZES["9:16"])
    form = {"prompt": (None, words[:1800]), "width": (None, str(w)), "height": (None, str(h)), **({"seed": (None, str(int(seed) % (1 << 31)))} if seed is not None else {})}
    for i, x in enumerate(faces):
        form[f"input_image_{i}"] = (f"face{i}.jpg", small(x), "image/jpeg")
    d = _call(PAINTER, 90, files=form)
    _spent(PICTURE + SHOWN * len(faces), own)
    try:
        b = base64.b64decode(d["image"], validate=False)
    except (KeyError, TypeError, ValueError):
        raise RuntimeError("cloud: no picture")
    if len(b) < 3000 or b[:3] != b"\xff\xd8\xff" and b[:8] != b"\x89PNG\r\n\x1a\n" and b[8:12] != b"WEBP":
        raise RuntimeError("cloud: not a picture")
    return b


def think(parts: list, tokens=None, temp=.2, read=None, wait=45.0, own=True) -> dict:
    """a question in Gemini's own form (words and pictures, no sound) -> the answer, a JSON object like gem.ask gives"""
    import gem
    if not there() or time.time() <= _S["off"] or left(own) < 60 or _state()["words"] >= WORDS:
        raise Out("not now")
    said = []
    for p in parts:
        if "text" in p:
            said.append({"type": "text", "text": p["text"]})
        elif str((p.get("inlineData") or {}).get("mimeType", "")).startswith("image/"):
            said.append({"type": "image_url", "image_url": {"url": f"data:{p['inlineData']['mimeType']};base64,{p['inlineData']['data']}"}})
        else:
            raise RuntimeError("cloud: it can't hear")
    only = all(x["type"] == "text" for x in said)
    d = _call(BRAIN, wait, json={"messages": [{"role": "user", "content": "\n".join(x["text"] for x in said) if only else said}], "max_completion_tokens": min(int(tokens or 3000), 6000), "temperature": temp,
                                 "chat_template_kwargs": {"enable_thinking": False}, **({} if read else {"response_format": {"type": "json_object"}})})
    u = d.get("usage") or {}
    _spent(float(u.get("prompt_tokens") or 2000) * READ + float(u.get("completion_tokens") or 600) * WRITE, own, True)
    t = d.get("response")
    if t is None:
        t = ((d.get("choices") or [{}])[0].get("message") or {}).get("content")
    if isinstance(t, dict) and not read:
        return t
    a = (read or gem.loads)(re.sub(r"<think>.*?</think>|<\|channel>.*?<channel\|>", "", str(t or ""), flags=re.S))
    if a is None:
        raise RuntimeError("cloud: nothing that can be read")
    return a
