"""10.7 🗄️ What a film is made of stands in the owner's own Telegram chat (chatdb.py), and not only on this server, which forgets everything when it sleeps.

    keep(name, data)      a finished piece goes to the chat: a whole project (its script, paintings, voices, plan), the moving pictures of one shot, a chapter of a long film
    bring(name)           and comes back from there when this server has lost it
    freeze(r) / thaw(b)   a project as one file: words and numbers as JSON, pictures as pictures, sounds as FLAC. Nothing in it can run
    again()               after a new start: the last projects are there again, and the film that was being made goes on where it stopped

Only the owner's films are kept here (the director works for the owner only). They aren't shown among the app's own projects: their kind is "w"."""
import hashlib
import io
import json
import os
import re
import threading
import time
import zipfile

import numpy as np

KIND, MOST, DAYS = "w", 240, 30
person = None                                                            # set by bot_sender: person() -> the owner's number, or None while the bridge isn't there
log = lambda *a: print("[filmbase]", *a, flush=True)  # noqa: E731


def _me():
    if os.environ.get("FILMBASE", "on") == "off" or person is None:
        return None
    try:
        return person()
    except Exception as e:  # noqa: BLE001
        log(type(e).__name__, str(e)[:100])
        return None


# ------------------------------------------------------------------ one project, one file
def freeze(r) -> bytes:
    from PIL import Image
    f = io.BytesIO()
    z, seen = zipfile.ZipFile(f, "w", zipfile.ZIP_STORED), {}

    def put(data, end):
        n = hashlib.sha256(data).hexdigest()[:20] + end
        if n not in z.NameToInfo:
            z.writestr(n, data)
        return n

    def one(o):
        if o is None or isinstance(o, (bool, int, float, str)) and type(o) in (bool, int, float, str):
            return o
        if isinstance(o, np.generic):
            return one(o.item())
        if isinstance(o, dict):
            return {"d": [[one(k), one(v)] for k, v in o.items() if not callable(v)]}
        if isinstance(o, (list, tuple, set)):
            return {{list: "l", tuple: "t", set: "s"}[type(o)] if type(o) in (list, tuple, set) else "l": [one(v) for v in o]}
        if id(o) in seen:
            return seen[id(o)][0]
        if isinstance(o, (bytes, bytearray)):
            a = {"b": put(bytes(o), ".bin")}
        elif isinstance(o, Image.Image):
            b, plain = io.BytesIO(), o.mode in ("RGB", "L")
            o.save(b, "JPEG", quality=95, subsampling=0) if plain else o.save(b, "PNG", compress_level=3)
            a = {"i": put(b.getvalue(), ".jpg" if plain else ".png")}
        elif isinstance(o, np.ndarray) and o.dtype.kind in "fiub":
            b = io.BytesIO()
            if o.ndim == 1 and o.dtype.kind == "f" and len(o) > 4000 and float(np.abs(o).max()) <= 1.0:      # a sound
                import soundfile as sf
                sf.write(b, np.round(o * 32767).astype(np.int16), 44100, format="FLAC", subtype="PCM_16")
                a = {"f": put(b.getvalue(), ".flac"), "t": o.dtype.str}
            else:
                np.savez_compressed(b, a=o.astype(np.float16) if o.dtype.kind == "f" and o.size > 4000 and float(np.abs(o).max()) < 100 else o)
                a = {"n": put(b.getvalue(), ".npz"), "t": o.dtype.str}
        elif isinstance(o, os.PathLike):
            a = {"p": os.fspath(o)}
        else:
            raise TypeError(f"{type(o).__name__} can't be kept")
        seen[id(o)] = (a, o)                                             # held, so that no other thing gets its number
        return a
    with z:
        z.writestr("project.json", json.dumps(one(r), ensure_ascii=False), zipfile.ZIP_DEFLATED)
    return f.getvalue()


def thaw(data: bytes, most=600_000_000):
    from PIL import Image
    z, seen = zipfile.ZipFile(io.BytesIO(data)), {}
    if sum(i.file_size for i in z.infolist()) > most:
        raise ValueError("too big")

    def one(a):
        if not isinstance(a, dict):
            return a
        if "d" in a:
            return {one(k): one(v) for k, v in a["d"]}
        for k, t in (("l", list), ("t", tuple), ("s", set)):
            if k in a and isinstance(a[k], list):
                return t(one(v) for v in a[k])
        k = next(k for k in "binfp" if k in a)
        if k == "p":
            from pathlib import Path
            return Path(a["p"])
        if a[k] not in seen:
            b = z.read(a[k])
            if k == "i":
                v = Image.open(io.BytesIO(b))
                v.load()
                v = v if v.mode != "RGB" else v.copy()
            elif k == "f":
                import soundfile as sf
                v = (sf.read(io.BytesIO(b), dtype="int16")[0] / 32767).astype(np.dtype(a["t"]))
            elif k == "n":
                with np.load(io.BytesIO(b), allow_pickle=False) as q:
                    v = q["a"].astype(np.dtype(a["t"]))
            else:
                v = b
            seen[a[k]] = v
        return seen[a[k]]
    return one(json.loads(z.read("project.json")))


# ------------------------------------------------------------------ to the chat and back
def _id(name) -> str:
    return "w-" + re.sub(r"[^A-Za-z0-9_-]", "", name)[:44]


def keep(name, data: bytes, now=False, **about) -> bool:
    """True when it is on its way to the chat. It never stops a film"""
    u = _me()
    if not u or not data:
        return False
    import chatdb as D
    try:
        P = [data[i:i + D.PIECE] for i in range(0, len(data), D.PIECE)]
        h = hashlib.sha256("".join(hashlib.sha256(p).hexdigest() for p in P).encode()).hexdigest()
        for i, p in enumerate(P):
            D.put(u, _id(name), KIND, name, i, len(P), h, p, about, True)
        if now:
            D.go(u)
        _less(u, D)
        return True
    except Exception as e:  # noqa: BLE001 - full for today, or the disk is: the film is made all the same
        log("not kept:", name, type(e).__name__, str(e)[:100])
        return False


def _less(u, D):
    l = sorted(((x["t"], k) for k, x in list(D.index(u)["items"].items()) if x["k"] == KIND), reverse=True)
    old = [k for n, (t, k) in enumerate(l) if n >= MOST or time.time() * 1000 - t > DAYS * 86400_000]
    if old:
        D.forget(u, old)


def there(start="") -> list:
    """[(name, facts, when)], the newest first"""
    u = _me()
    if not u:
        return []
    import chatdb as D
    s = _id(start) if start else "w-"
    return sorted(((k[2:], x["x"], x["t"]) for k, x in list(D.index(u)["items"].items()) if x["k"] == KIND and k.startswith(s)), key=lambda q: -q[2])


def bring(name, wait=120):
    """-> its bytes, or None"""
    u = _me()
    if not u:
        return None
    import chatdb as D
    x, end, out = D.index(u)["items"].get(_id(name)), time.time() + wait, []
    if not x or x["k"] != KIND:
        return None
    while len(out) < len(x["at"]):
        b, why = D.piece(u, _id(name), len(out))
        if b is not None:
            out.append(b)
        elif why != "wait" or time.time() > end:
            return None
        else:
            time.sleep(2)
    b = b"".join(out)
    h = hashlib.sha256("".join(hashlib.sha256(p).hexdigest() for p in out).encode()).hexdigest()
    return b if h == x["h"] else None


def mark(name, **about) -> None:
    """a fact on something that is kept: that its film is being made, or is done"""
    u = _me()
    if not u:
        return
    import chatdb as D
    with D._lock:
        x = D.index(u)["items"].get(_id(name))
        if not x:
            return
        x["x"] = D._about({**x["x"], **about})
        D._save(u)
    D.pin(u)


# ------------------------------------------------------------------ files of a folder
def pack(files, root) -> bytes:
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_STORED) as z:
        for p in files:
            z.write(p, os.path.relpath(p, root))
    return f.getvalue()


def unpack(data, root) -> int:
    """only plain names inside root; what is there already stays"""
    n, root = 0, os.path.realpath(root)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist()) > 2_000_000_000:
            return 0
        for i in z.infolist():
            to = os.path.realpath(os.path.join(root, i.filename))
            if i.is_dir() or not to.startswith(root + os.sep) or os.path.exists(to):
                continue
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(to + ".half", "wb") as w:
                w.write(z.read(i))
            os.replace(to + ".half", to)
            n += 1
    return n


_out: dict = {}


def folder(name, root, most=11_000_000) -> int:
    """everything new in a folder goes to the chat, in packs of a size that the bridge can bring back. -> how many packs"""
    if not _me():
        return 0
    have = _out.setdefault((name, str(root)), {})
    l, n, size = [], 0, 0
    files = sorted(os.path.join(a, f) for a, _, q in os.walk(root) for f in q if not f.endswith((".half", ".part", ".lock")))
    for p in [*files, None]:
        if p is not None:
            s = os.stat(p)
            if have.get(p) == (s.st_size, s.st_mtime_ns) or s.st_size > 45_000_000 or not s.st_size:
                continue
        if l and (p is None or size + s.st_size > most):
            b = pack(l, root)
            if not keep(f"{name}-{hashlib.sha256(b).hexdigest()[:10]}", b):
                return n
            for q in l:
                t = os.stat(q)
                have[q] = (t.st_size, t.st_mtime_ns)
            n, l, size = n + 1, [], 0
        if p is not None:
            l.append(p)
            size += s.st_size
    return n


def folder_back(name, root, wait=240) -> int:
    """the folder as it was: the newest of each file wins"""
    n, end = 0, time.time() + wait
    for k, _, _ in there(name + "-"):
        b = bring(k, max(5, end - time.time()))
        n += unpack(b, root) if b else 0
    have = _out.setdefault((name, str(root)), {})
    for a, _, q in os.walk(root):                                        # these are in the chat already
        for f in q:
            t = os.stat(os.path.join(a, f))
            have[os.path.join(a, f)] = (t.st_size, t.st_mtime_ns)
    return n


_again = threading.Event()


def again(then) -> None:
    """once the chat's index is here (it may take a minute after a start): then()"""
    def go():
        asked = 0
        for _ in range(90):
            if there():
                break
            u = _me()
            if u and asked < 3:                                          # a chat without any index is asked three times, not for ever
                import chatdb as D
                if not D.index(u)["items"]:
                    D.look(u)
                    asked += 1
            time.sleep(10 if asked < 2 else 60)
        else:
            return
        try:
            then()
        except Exception as e:  # noqa: BLE001
            log("again:", type(e).__name__, str(e)[:160])
        finally:
            _again.set()
    threading.Thread(target=go, daemon=True).start()
