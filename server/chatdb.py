"""8.1 🗄️ The person's own chat with the bot is the database.

Telegram keeps the files of a chat without any limit, so what a person makes is kept there, in their own discussion, and nowhere else for good:
  · the app sends a project and the files it stands on (videos, photos, sounds); they are put together in packs (zip, 13 MB at most) and each pack
    goes to the person's own chat as one silent file. A big video is cut over several packs
  · the index says what is in which pack. It is sealed with a key made from the bot's key and the person's number: nobody can write one or use
    another person's. It lives in Telegram too: in the person's cloud storage (the phone keeps it there) and, with the new bridge, in the pinned
    message of the chat. This server may forget everything: it finds the index again there
  · to read, the pack is brought back by the bridge (telegram-bridge.js 2), checked by its SHA-256, and given to the phone. With the older bridge
    the person forwards the pack to the bot, and it is put back in place the same way
This disk is only the table things pass over: what is confirmed in the chat leaves it after a while."""
import base64
import hashlib
import hmac
import io
import json
import os
import re
import shutil
import tempfile
import threading
import time
import zipfile
import zlib
from pathlib import Path

import guard

ROOT = Path(tempfile.gettempdir()) / "taswira-chat"
IN, PACKS, IDX = ROOT / "in", ROOT / "packs", ROOT / "index"
PACK = 13_000_000                     # with the zip's own lines it stays under what both bridges can bring back
PIECE = 12_000_000                    # one piece from the phone
ITEM_MOST = 400_000_000
DAY = {True: 6_000_000_000, False: 300_000_000}           # bytes a day: the owner, the others
ROOM = 2_000_000_000                  # all that waits here together
QUIET_S = 12                          # after the last piece, the pack leaves
KEEP_S = 6 * 3600
ITEMS = 3000
ID = re.compile(r"[A-Za-z0-9_-]{3,48}")
NAME = re.compile(r"taswira-data-([0-9a-f]{16})\.zip")

_lock = threading.RLock()
_ix: dict = {}                        # uid -> its index
_wait: dict = {}                      # uid -> {"t": last piece, "go": send now, "l": [pieces ready for a pack]}
_got: dict = {}                       # uid -> (day, bytes)
_ask: dict = {}                       # pack -> when it was asked of the bridge
bridge = {"v": 1, "at": "", "ai": False, "heard": 0.0}           # what the bridge says of itself (ai: it may ask Cloudflare's free GPU, cloud.py), and when it was here last
log = lambda *a: print("[chatdb]", *a, flush=True)
send = None                           # set by bot_sender: send(uid, action)


def _f(pid: str) -> Path:
    return PACKS / f"taswira-data-{pid}.zip"


def blank(uid: int) -> dict:
    return {"u": uid, "n": 0, "items": {}, "packs": {}, "gone": {}, "pin": None}


# ------------------------------------------------------------------ the index, sealed
def _seal_key(uid: int) -> bytes:
    return hmac.new(guard._key("chatdb"), str(uid).encode(), hashlib.sha256).digest()


def seal(uid: int) -> str:
    with _lock:
        t = base64.urlsafe_b64encode(zlib.compress(json.dumps(index(uid), ensure_ascii=False, separators=(",", ":")).encode(), 9)).decode()
    return t + "." + hmac.new(_seal_key(uid), t.encode(), hashlib.sha256).hexdigest()


def unseal(uid: int, text: str):
    """The index if this server wrote it for this person, else None"""
    t, _, sig = (text or "").strip().partition(".")
    if not t or len(t) > 4_000_000 or not hmac.compare_digest(hmac.new(_seal_key(uid), t.encode(), hashlib.sha256).hexdigest().encode(), sig.encode()):
        return None
    try:
        o = zlib.decompressobj()
        d = json.loads(o.decompress(base64.urlsafe_b64decode(t), 20_000_000))
    except (ValueError, zlib.error):
        return None
    return {**blank(uid), **d} if isinstance(d, dict) and d.get("u") == uid else None


def index(uid: int) -> dict:
    with _lock:
        if uid not in _ix:
            d = None
            try:
                d = unseal(uid, (IDX / f"{uid}.txt").read_text())
            except OSError:
                pass
            _ix[uid] = d or blank(uid)
        return _ix[uid]


def _save(uid: int, count=True):
    with _lock:
        d = index(uid)
        if count:
            d["n"] += 1
        IDX.mkdir(parents=True, exist_ok=True)
        p = IDX / f"{uid}.txt"
        p.with_suffix(".part").write_text(seal(uid))
        p.with_suffix(".part").replace(p)


def merge(uid: int, d: dict) -> bool:
    """What another copy of the index knows and this one doesn't. Nothing is lost by it: the newer word on each thing stays."""
    with _lock:
        mine, new = index(uid), False
        for k, t in d.get("gone", {}).items():
            if t > mine["gone"].get(k, 0):
                mine["gone"][k], new = t, True
        for k, p in d.get("packs", {}).items():
            was = mine["packs"].get(k)
            if not was or (p.get("f") and not was.get("f")) or (p.get("m") and not was.get("m")):
                mine["packs"][k], new = {**(was or {}), **p}, True
        for k, x in d.get("items", {}).items():
            was = mine["items"].get(k)
            if (not was or x["t"] > was["t"]) and x["t"] > mine["gone"].get(k, 0):
                mine["items"][k], new = x, True
        for k in [k for k, x in mine["items"].items() if mine["gone"].get(k, 0) >= x["t"]]:
            del mine["items"][k]
            new = True
        if d.get("pin") and not mine.get("pin"):
            mine["pin"], new = d["pin"], True
        if new:
            mine["n"] = max(mine["n"], d.get("n", 0))
            _save(uid)
        return new


# ------------------------------------------------------------------ in: from the phone to the chat
def _used(uid: int, n: int, owner: bool) -> bool:
    day = int(time.time() // 86400)
    with _lock:
        d, b = _got.get(uid, (day, 0))
        b = b if d == day else 0
        if b + n > DAY[owner]:
            return False
        _got[uid] = (day, b + n)
        return True


def room() -> int:
    return ROOM - sum(f.stat().st_size for f in ROOT.rglob("*") if f.is_file()) if ROOT.exists() else ROOM


def safe(uid: int, x: dict) -> bool:
    """Every pack it is in was confirmed by Telegram"""
    packs = index(uid)["packs"]
    return bool(x["at"]) and all(packs.get(p, {}).get("m") for p, *_ in x["at"])


def put(uid: int, iid: str, kind: str, name: str, i: int, n: int, sha: str, data: bytes, about: dict, owner=False) -> dict:
    """One piece of one thing. -> {"have": the pieces that are here} or {"ok": True} when the whole thing is on its way or already in the chat"""
    if not ID.fullmatch(iid) or kind not in ("p", "m", "w") or not 0 <= i < n <= ITEM_MOST // PIECE + 1 or not re.fullmatch(r"[0-9a-f]{64}", sha) or not 0 < len(data) <= PIECE + 4096:
        raise ValueError("bad piece")
    with _lock:
        d = index(uid)
        was = d["items"].get(iid)
        if was and was["h"] == sha and (safe(uid, was) or any((_f(p)).exists() for p, *_ in was["at"])):
            return {"ok": True}
        if len(d["items"]) >= ITEMS and not was:
            raise OverflowError("full")
    if room() < len(data) or not _used(uid, len(data), owner):
        raise OverflowError("today")
    box = IN / str(uid) / f"{iid}-{sha[:16]}"
    box.mkdir(parents=True, exist_ok=True)
    (box / f"{i}.part").write_bytes(data)
    (box / f"{i}.part").replace(box / str(i))
    with _lock:
        have = sorted(int(f.name) for f in box.iterdir() if f.name.isdigit())
        if len(have) < n:
            return {"have": have}
        h, size = hashlib.sha256(), 0
        for k in range(n):
            b = (box / str(k)).read_bytes()
            h.update(hashlib.sha256(b).hexdigest().encode())          # the phone can't hold a long video whole: its mark is made of the pieces' marks
            size += len(b)
        if h.hexdigest() != sha:
            shutil.rmtree(box, ignore_errors=True)
            raise ValueError("it didn't arrive whole")
        w = _wait.setdefault(uid, {"t": 0, "go": False, "l": []})
        if not any(x[0] == iid and x[3] == sha for x in w["l"]):
            w["l"] = [x for x in w["l"] if x[0] != iid] + [(iid, kind, _clean(name), sha, size, n, box, _about(about))]
        w["t"] = time.time()
    return {"ok": True}


def _clean(t, n=60):
    return re.sub(r"\s+", " ", re.sub(r"[<>{}\\\x00-\x1f]", " ", str(t or ""))).strip()[:n]


def _about(a) -> dict:
    """Small facts that come back with the thing: numbers, short words, and a small picture"""
    out = {}
    for k, v in (a if isinstance(a, dict) else {}).items():
        if re.fullmatch(r"\w{1,12}", str(k)) and (isinstance(v, (int, float, bool)) or isinstance(v, str) and len(v) <= (4000 if k == "pic" else 120)):
            out[k] = v
    return dict(list(out.items())[:16])


def go(uid: int):
    with _lock:
        if uid in _wait:
            _wait[uid]["go"] = True


def pack(uid: int) -> list:
    """What is waiting for this person -> packs on their way. The names of the packs are given back"""
    with _lock:
        w = _wait.pop(uid, None)
    if not w or not w["l"]:
        return []
    out, buf, z, inside, size = [], None, None, [], 0

    def close():
        nonlocal buf, z, inside, size
        if not inside:
            return
        z.close()
        data = buf.getvalue()
        pid = hashlib.sha256(data).hexdigest()[:16]
        PACKS.mkdir(parents=True, exist_ok=True)
        (_f(pid)).write_bytes(data)
        with _lock:
            index(uid)["packs"][pid] = {"s": len(data), "h": hashlib.sha256(data).hexdigest(), "t": int(time.time()), "m": None, "f": None}
        for x, e in inside:
            x["at"].append([pid, e])
        out.append((pid, [x["n"] for x, _ in inside if x["k"] == "p"] or [x["n"] for x, _ in inside]))
        buf, z, inside, size = None, None, [], 0
    done = []
    for iid, kind, name, sha, total, n, box, about in w["l"]:
        x = {"k": kind, "n": name, "s": total, "h": sha, "t": int(time.time() * 1000), "at": [], "x": about}
        for k in range(n):
            b = (box / str(k)).read_bytes()
            if size + len(b) > PACK:
                close()
            if buf is None:
                buf = io.BytesIO()
                z = zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED)
            e = f"{iid}.{k}"
            z.writestr(e, b)
            inside.append((x, e))
            size += len(b)
        done.append((iid, x, box))
    close()
    with _lock:
        d = index(uid)
        for iid, x, box in done:
            d["items"][iid] = x
            d["gone"].pop(iid, None)
            shutil.rmtree(box, ignore_errors=True)
        _save(uid)
    for pid, names in out:
        _go_out(uid, pid, names)
    return [p for p, _ in out]


def _go_out(uid: int, pid: str, names=()):
    p = index(uid)["packs"][pid]
    p["q"] = time.time()
    said = "، ".join(dict.fromkeys(x for x in names if x))[:300]
    send(uid, {"method": "sendDocument", "ack": f"db:{uid}:{pid}", "params": {"chat_id": uid, "document": _f(pid), "disable_notification": True,
         "caption": f"🗄️ {said or 'الداتا متاعك'} · {p['s'] / 1e6:.1f} MB\nخلّيه هوني: منّو ترجع خدمتك."}}, pid)


def acked(uid: int, pid: str, ok: bool, a: dict) -> None:
    """Telegram's word on a pack: it is in the chat (its message, and with the new bridge its file), or it was refused"""
    with _lock:
        p = index(uid)["packs"].get(pid)
        if not p:
            return
        p.pop("q", None)
        if ok:
            p["m"] = a.get("message_id") if isinstance(a.get("message_id"), int) else -1
            if isinstance(a.get("file_id"), str) and len(a["file_id"]) < 300:
                p["f"] = a["file_id"]
            p.pop("bad", None)
        else:
            p["bad"] = _clean(a.get("description"), 120) or "refused"
        _save(uid)
    if ok:
        pin(uid)


# ------------------------------------------------------------------ the index in the chat itself: the pinned message (the new bridge)
_pin_at: dict = {}


def pin(uid: int, now=False):
    if bridge["v"] < 2:
        return
    if not now:
        _pin_at.setdefault(uid, time.time() + 40)
        return
    _pin_at.pop(uid, None)
    PACKS.mkdir(parents=True, exist_ok=True)
    f = PACKS / f"index-{uid}.zip"
    with zipfile.ZipFile(f.with_suffix(".part"), "w", zipfile.ZIP_STORED) as z:
        z.writestr("index.txt", seal(uid))
    f.with_suffix(".part").replace(f)
    d = index(uid)
    n = sum(1 for x in d["items"].values() if x["k"] == "p")
    cap = f"🗄️ قاعدة البيانات متاعك: {n} مشاريع، {len(d['packs'])} ملفات، {sum(p['s'] for p in d['packs'].values()) / 1e6:.0f} MB.\nما تفسخش الرسالة هذي: بيها السرفار يلقى خدمتك."
    m = (d.get("pin") or {}).get("m")
    if m:
        send(uid, {"method": "editMessageMedia", "ack": f"dbpin:{uid}:edit", "params": {"chat_id": uid, "message_id": m, "media": {"type": "document", "media": f, "caption": cap}}}, f"index-{uid}")
    else:
        send(uid, {"method": "sendDocument", "ack": f"dbpin:{uid}:new", "params": {"chat_id": uid, "document": f, "caption": cap, "disable_notification": True}}, f"index-{uid}")


def pinned(uid: int, how: str, ok: bool, a: dict):
    with _lock:
        d = index(uid)
        if ok and isinstance(a.get("message_id"), int):
            d["pin"] = {"m": a["message_id"], "f": a.get("file_id")}
            _save(uid, False)
            if how == "new":
                send(uid, {"method": "pinChatMessage", "params": {"chat_id": uid, "message_id": a["message_id"], "disable_notification": True}}, "")
        elif how == "edit" and "not modified" not in str(a.get("description")):         # the person deleted it: another takes its place
            d["pin"] = None
            _pin_at[uid] = time.time() + 5


def look(uid: int):
    """This server doesn't know this person (it was started again): the chat's pinned message says what is there"""
    if bridge["v"] >= 2 and time.time() - _ask.get(f"look{uid}", 0) > 90:
        _ask[f"look{uid}"] = time.time()
        send(uid, {"method": "getChat", "ack": f"dblook:{uid}:x", "params": {"chat_id": uid}}, "")


def looked(uid: int, a: dict):
    p = a.get("pinned") or {}
    if isinstance(p.get("file_id"), str) and p.get("bot") and p.get("name") == f"index-{uid}.zip":
        send(uid, {"bring": p["file_id"], "ack": f"dbindex:{uid}:x"}, "")


# ------------------------------------------------------------------ out: from the chat to the phone
def arrived(uid: int, data: bytes, file_id: str = "") -> int:
    """A pack came back (brought by the bridge, or forwarded by the person): put in place when it is one of theirs. -> how many things are in it"""
    h = hashlib.sha256(data).hexdigest()
    with _lock:
        d = index(uid)
        pid = h[:16]
        p = d["packs"].get(pid)
        if not p or p["h"] != h:
            return 0
        PACKS.mkdir(parents=True, exist_ok=True)
        (_f(pid)).write_bytes(data)
        _ask.pop(pid, None)
        p.pop("no", None)
        if file_id and not p.get("f"):
            p["f"], p["m"] = file_id, p.get("m") or -1
            _save(uid)
        return sum(1 for x in d["items"].values() if any(q == pid for q, _ in x["at"]))


def not_brought(uid: int, pid: str):
    """The bridge couldn't: the next time by the message itself, and after three times the person is asked"""
    with _lock:
        p = index(uid)["packs"].get(pid)
        if p:
            p["no"] = p.get("no", 0) + 1
            if (p.get("m") or 0) > 0:
                p["f"] = None
        _ask.pop(pid, None)


def index_back(uid: int, data: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            i = z.getinfo("index.txt")
            d = unseal(uid, z.read(i).decode()) if i.file_size < 5_000_000 else None
    except (zipfile.BadZipFile, KeyError, ValueError):
        return False
    return bool(d) and (merge(uid, d) or True)


def piece(uid: int, iid: str, i: int):
    """-> (bytes, None) or (None, why): "none", "wait" (the bridge is bringing it), {"need": …} (the older bridge: the person forwards it)"""
    with _lock:
        x = index(uid)["items"].get(iid)
        if not x or not 0 <= i < len(x["at"]):
            return None, "none"
        pid, e = x["at"][i]
        p = index(uid)["packs"].get(pid) or {}
    f = _f(pid)
    try:
        data = f.read_bytes()
        if hashlib.sha256(data).hexdigest() == p.get("h"):
            os.utime(f)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                return z.read(e), None
        f.unlink(missing_ok=True)
    except (OSError, KeyError, zipfile.BadZipFile):
        pass
    if bridge["v"] < 2 or p.get("no", 0) > 2 or not (p.get("f") or (p.get("m") or 0) > 0):
        return None, {"need": f"taswira-data-{pid}.zip", "t": p.get("t")}
    if time.time() - _ask.get(pid, 0) > 75:
        _ask[pid] = time.time()
        send(uid, {"bring": p["f"], "ack": f"dbpack:{uid}:{pid}"} if p.get("f") else {"bring_message": p["m"], "chat_id": uid, "ack": f"dbpack:{uid}:{pid}"}, "")
    return None, "wait"


def view(uid: int) -> dict:
    d = index(uid)
    with _lock:
        return {k: {"k": x["k"], "n": x["n"], "s": x["s"], "h": x["h"], "t": x["t"], "c": len(x["at"]), "x": x["x"], "ok": safe(uid, x)} for k, x in d["items"].items() if x["k"] not in ("b", "w")}      # what the server keeps for itself isn't shown


def forget(uid: int, ids: list) -> int:
    """The person deleted it in the app: it leaves the index (the file in the chat is theirs, they delete it there if they want)"""
    with _lock:
        d, n = index(uid), 0
        for k in ids[:200]:
            if isinstance(k, str) and d["items"].pop(k, None):
                d["gone"][k] = int(time.time() * 1000)
                n += 1
        if len(d["gone"]) > 600:
            d["gone"] = dict(sorted(d["gone"].items(), key=lambda q: -q[1])[:400])
        if n:
            _save(uid)
    if n:
        pin(uid)
    return n


# ------------------------------------------------------------------ what the agent learned stands there too (the owner's chat)
def brain(uid: int, stamp: str, files: list) -> list:
    """The copy of the agent's data that goes to the owner's chat: written in the index, so that the server finds it by itself -> the ack of each file"""
    at, out = [], []
    with _lock:
        d = index(uid)
        for p in files:
            b = Path(p).read_bytes()
            h = hashlib.sha256(b).hexdigest()
            d["packs"][h[:16]] = {"s": len(b), "h": h, "t": int(time.time()), "m": None, "f": None, "raw": 1}
            at.append([h[:16], ""])
            out.append(f"db:{uid}:{h[:16]}")
        for k in [k for k, x in d["items"].items() if x["k"] == "b"][:-2]:
            del d["items"][k]
        d["items"]["brain-" + stamp] = {"k": "b", "n": stamp, "s": 0, "h": "", "t": int(time.time() * 1000), "at": at, "x": {}}
        _save(uid)
    return out


def brain_back(uid: int, wait=240):
    """The newest copy whose files are all readable -> its bytes, or None. Asks the bridge and waits for it"""
    end = time.time() + wait
    while time.time() < end:
        if bridge["v"] >= 2:
            l = sorted((x for x in index(uid)["items"].values() if x["k"] == "b" and safe(uid, x)), key=lambda x: -x["t"])
            if not l:
                look(uid)
            else:
                out = []
                for pid, _ in l[0]["at"]:
                    f, p = _f(pid), index(uid)["packs"][pid]
                    if f.exists() and hashlib.sha256(f.read_bytes()).hexdigest() == p["h"]:
                        out.append(f.read_bytes())
                    elif time.time() - _ask.get(pid, 0) > 75:
                        _ask[pid] = time.time()
                        send(uid, {"bring": p["f"], "ack": f"dbpack:{uid}:{pid}"} if p.get("f") else {"bring_message": p["m"], "chat_id": uid, "ack": f"dbpack:{uid}:{pid}"}, "")
                if len(out) == len(l[0]["at"]):
                    return b"".join(out)
        time.sleep(3)
    return None


# ------------------------------------------------------------------ the table is kept clean
def tick(ready: bool) -> None:
    now = time.time()
    with _lock:
        calm = lambda w: 240 if all(x[1] == "w" for x in w["l"]) else QUIET_S      # 10.7 the pieces of a film go together, a few messages and not twenty  # noqa: E731
        due = [u for u, w in _wait.items() if w["l"] and (now - w["t"] > calm(w) or w["go"] and now - w["t"] > 1 or sum(x[4] for x in w["l"]) > 4 * PACK)]
        pins = [u for u, t in _pin_at.items() if now > t]
        late = [(u, k) for u, d in _ix.items() for k, p in d["packs"].items()
                if not p.get("m") and not p.get("raw") and now - p.get("q", 0) > 600 and not p.get("bad") and (_f(k)).exists()]
    if ready:
        for u in due:
            pack(u)
        for u in pins:
            pin(u, True)
        for u, k in late[:5]:
            _go_out(u, k)
    with _lock:
        sent = {k for d in _ix.values() for k, p in d["packs"].items() if p.get("m")}
        files = sorted((f for f in PACKS.glob("*.zip")), key=lambda f: f.stat().st_atime) if PACKS.exists() else []
    big = sum(f.stat().st_size for f in files)
    for f in files:
        if not f.name.startswith("index-") and (now - max(f.stat().st_atime, f.stat().st_mtime) > KEEP_S or big > ROOM // 2 and f.stem[-16:] in sent):
            big -= f.stat().st_size
            f.unlink(missing_ok=True)
    if IN.exists():
        for b in IN.glob("*/*"):
            if now - b.stat().st_mtime > KEEP_S:
                shutil.rmtree(b, ignore_errors=True)


def loop(ready):
    while True:
        time.sleep(4)
        try:
            tick(ready())
        except Exception as e:  # noqa: BLE001
            log("tick:", type(e).__name__, str(e)[:120])
