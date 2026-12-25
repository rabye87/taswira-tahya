"""6.12 🔑 The owner outside Telegram. «/app» in the bot gives a link with a word that opens the app once, for a quarter of an hour; the app
changes it for a session of its own. (Before, the link held one key made from BOT_TOKEN: the same for ever, for everybody who ever saw it.)

  · a session is 32 random bytes; only its SHA-256 is written here, with the day it ends (OWNER_SESSION_DAYS, 30);
  · «/logout» in the bot ends them all at once, on every device, and also Telegram's own signed openings made before that moment;
  · OWNER_SESSION_VERSION (a Space variable): another number there does the same without the bot;
  · nothing here comes from BOT_TOKEN and nothing of it ever leaves this server. No cookie is used: the app sends the session itself in every
    request, so another site can't make the browser send it (CSRF)."""
import hashlib
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path

CODE_SECS, MOST = 15 * 60, 12
TOKEN = re.compile(r"(\d{1,20})\.([A-Za-z0-9_-]{43})")
_codes, _lock = {}, threading.RLock()
S = {"file": None, "ready": False, "since": 0, "sessions": {}, "push": None}


def _days() -> int:
    v = os.environ.get("OWNER_SESSION_DAYS", "").strip()
    return min(90, max(1, int(v))) if v.isdigit() else 30


def _h(text: str) -> str:
    return hashlib.sha256((os.environ.get("OWNER_SESSION_VERSION", "1").strip() + ":" + text).encode()).hexdigest()


def load(file, push=None) -> None:
    """The sessions written before the last start. push(): sends the file to the private copy."""
    d = {}
    try:
        d = json.loads(Path(file).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    with _lock:
        old = d.get("sessions") if isinstance(d, dict) and isinstance(d.get("sessions"), dict) else {}
        S["sessions"].update({k: v for k, v in old.items() if re.fullmatch(r"[0-9a-f]{64}", k) and isinstance(v, dict) and isinstance(v.get("uid"), int) and isinstance(v.get("end"), (int, float))})
        S["since"] = max(S["since"], int(d.get("since") or 0) if isinstance(d, dict) else 0)
        S.update(file=Path(file), push=push, ready=True)


def _save() -> None:
    now = time.time()
    S["sessions"] = {k: v for k, v in S["sessions"].items() if v["end"] > now}
    if not S["file"]:
        return
    S["file"].parent.mkdir(parents=True, exist_ok=True)
    tmp = S["file"].with_name(S["file"].name + ".part")
    tmp.write_text(json.dumps({"since": S["since"], "sessions": S["sessions"]}), encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, S["file"])
    if S["push"]:
        S["push"]()


def code(uid: int) -> str:
    """One opening of the app, good once."""
    c, now = secrets.token_urlsafe(32), time.time()
    with _lock:
        for k in [k for k, v in _codes.items() if v[1] < now]:
            _codes.pop(k)
        while len(_codes) >= 20:
            _codes.pop(next(iter(_codes)))
        _codes[_h(c)] = (uid, now + CODE_SECS)
    return c


def open_with(c: str) -> dict:
    """The code for a session: {"token", "until"}, or None."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", c or ""):
        return None
    with _lock:
        got = _codes.pop(_h(c), None)
        if not got or got[1] < time.time() or not S["ready"]:
            return None
        uid, now = got[0], time.time()
        tok, end = f"{uid}.{secrets.token_urlsafe(32)}", int(now + _days() * 86400)
        mine = sorted((v["at"], k) for k, v in S["sessions"].items() if v["uid"] == uid)
        for _, k in mine[:max(0, len(mine) - MOST + 1)]:                  # at most a dozen devices: the oldest leaves
            S["sessions"].pop(k)
        S["sessions"][_h(tok)] = {"uid": uid, "at": int(now), "end": end}
        _save()
    return {"token": tok, "until": end}


def who(tok: str):
    """The owner's number when this session is alive; None when it isn't; "wait" while the list is still being read."""
    m = TOKEN.fullmatch(tok or "")
    if not m:
        return None
    with _lock:
        s = S["sessions"].get(_h(tok))
        if s and s["end"] > time.time() and s["uid"] == int(m[1]):
            return s["uid"]
        return None if S["ready"] else "wait"


def close(tok: str) -> bool:
    with _lock:
        if S["sessions"].pop(_h(tok or ""), None) is None:
            return False
        _save()
        return True


def close_all() -> int:
    """«/logout»: every session, every code, and every opening Telegram signed until now."""
    with _lock:
        n = len(S["sessions"])
        S["sessions"], S["since"] = {}, int(time.time())
        _codes.clear()
        _save()
    return n


def too_old(auth_date: int) -> bool:
    return auth_date <= S["since"]
