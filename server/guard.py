"""6.12 🛡️ The gate of the server: who is counted where, how much a day, how big a file, and links that end by themselves.

Where a request comes from. X-Forwarded-For is a line anybody can write, so it is never believed as it is:
  · it is read only when the machine that opened the connection is a proxy we trust (TRUSTED_PROXIES: networks, comma separated; by default the
    private networks, because a Space is reached only through Hugging Face's own proxy);
  · in it only the entries that OUR proxies wrote count, counted from the end. How many they are is TRUSTED_PROXY_HOPS, or, without it, measured:
    the server calls its own public address with a mark in that line and sees what was written after the mark (probe());
  · until that is known, or when what is there isn't a real public address, the place is "" (unknown): all the unknown ones share one count.
Places are kept only as short keyed hashes, never as addresses."""
import asyncio
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse


def _int(name, default):
    v = os.environ.get(name, "").strip()
    return int(v) if v.isdigit() else default


def _key(what: str) -> bytes:
    return hashlib.sha256(f"taswira-{what}:".encode() + os.environ.get("BOT_TOKEN", "").strip().encode()).digest()


# ------------------------------------------------------------------ the place a request comes from
PRIVATE = "127.0.0.0/8,::1/128,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,100.64.0.0/10,fc00::/7"
MARK = "198.51.100.77"                       # an address of the documentation network (RFC 5737): nobody's
net = {"hops": None, "how": "not measured yet", "token": "", "seen": None}


def _nets(text: str) -> list:
    return [ipaddress.ip_network(x.strip(), strict=False) for x in text.split(",") if x.strip()]


TRUSTED = _nets(os.environ.get("TRUSTED_PROXIES", "") or PRIVATE)
if os.environ.get("TRUSTED_PROXY_HOPS", "").strip().isdigit():
    net.update(hops=int(os.environ["TRUSTED_PROXY_HOPS"]), how="TRUSTED_PROXY_HOPS")


def _ip(text: str):
    t = (text or "").strip().strip('"')
    m = re.fullmatch(r"\[([0-9a-fA-F:.]+)\](?::\d+)?|(\d+\.\d+\.\d+\.\d+):\d+", t)
    try:
        a = ipaddress.ip_address((m[1] or m[2]) if m else t)
        return a.ipv4_mapped or a if a.version == 6 else a
    except ValueError:
        return None


def forwarded(request) -> list:
    return [x.strip() for line in request.headers.getlist("x-forwarded-for") for x in line.split(",") if x.strip()][-40:]


def address(request):
    """The visitor's real address, or None when it can't be known for sure."""
    peer = _ip(request.client.host if request.client else "")
    if peer is None:
        return None
    if not any(peer.version == n.version and peer in n for n in TRUSTED):
        return peer                                              # reached directly: the connection itself says it, no header is read
    way, k = forwarded(request), net["hops"]
    if not k or len(way) < k:
        return None
    a = _ip(way[-k])
    return a if a is not None and a.is_global else None


def place(request) -> str:
    """A short name for the place (one IPv4 address, or one IPv6 home network /64); '' when unknown."""
    a = address(request)
    if a is None:
        return ""
    t = str(a) if a.version == 4 else str(ipaddress.ip_network((a, 64), strict=False).network_address)
    return hmac.new(_key("place"), t.encode(), hashlib.sha256).hexdigest()[:20]


def heard(token: str, way: list) -> bool:
    """Our own call came back through the front door: how many entries did the proxies write in it?"""
    if not net["token"] or not hmac.compare_digest(token.encode(), net["token"].encode()):
        return False
    net["token"] = ""
    at = max((i for i, x in enumerate(way) if x == MARK), default=-1)
    net["seen"] = {"entries": len(way), "mark": at >= 0}
    net["hops"] = len(way) - at - 1                             # nothing kept of what the caller wrote (at = -1): all of it is theirs
    net["how"] = "measured"
    return True


def probe(host: str, tries=(5, 20, 60, 300, 900)) -> None:
    """Calls https://<this Space>/net/<one-time word> from outside. Only when nobody said the number of proxies."""
    import httpx
    for wait in tries:
        time.sleep(wait)
        if net["hops"] is not None:
            return
        net["token"] = secrets.token_urlsafe(24)
        try:
            r = httpx.get(f"https://{host}/net/{net['token']}", headers={"X-Forwarded-For": MARK, "User-Agent": "media-finder/1.0"}, timeout=30)
            if r.status_code == 200 and net["hops"]:
                return print("[guard] proxies in front of this server:", net["hops"], flush=True)
            net.update(hops=None, how=f"not measured: HTTP {r.status_code}")
        except Exception as e:  # noqa: BLE001
            net["how"] = "not measured: " + type(e).__name__
        finally:
            net["token"] = ""


# ------------------------------------------------------------------ how much a day, for one place and for everybody together
LIMITS = {"guest-pass": _int("GUEST_PASSES_DAY", 300), "guest-pass:place": 12, "guest-pass:unknown": 60,
          "guest-job": _int("GUEST_JOBS_DAY", 40), "guest-job:place": 6, "guest-job:unknown": 20,
          "public-job": _int("PUBLIC_JOBS_DAY", 80),
          "guest-ai": _int("GUEST_AI_DAY", 300), "guest-ai:place": 60, "guest-ai:unknown": 120,
          "public-ai": _int("PUBLIC_AI_DAY", 600)}
QUEUE = _int("PUBLIC_QUEUE", 8)               # videos of other people waiting or being made at the same time
AI_AT_ONCE = _int("PUBLIC_AI_AT_ONCE", 6)      # answers for other people being made at the same time; one person's agents ask together: four of them at most
FILES_AT_ONCE = _int("UPLOADS_MB", 600) * 1024 * 1024


class Days:
    """Counts of today, on the disk so that a restart doesn't give everything back. Only names of limits and hashed places, no person."""

    def __init__(self, path=None):
        self.path, self.lock, self.day, self.n = Path(path) if path else None, threading.Lock(), "", {}
        try:
            d = json.loads(self.path.read_text()) if self.path and self.path.exists() else {}
            self.day, self.n = str(d["day"]), {str(k): int(v) for k, v in d["n"].items()}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass

    def _today(self):
        t = time.strftime("%Y-%m-%d", time.gmtime())
        if t != self.day:
            self.day, self.n = t, {}

    def take(self, wants: list) -> str:
        """wants: [(name, most)]. Counts one in each, or in none: then says which one is full."""
        with self.lock:
            self._today()
            for k, most in wants:
                if self.n.get(k, 0) >= most:
                    return k
            for k, _ in wants:
                self.n[k] = self.n.get(k, 0) + 1
            self._save()
        return ""

    def full(self, wants: list) -> bool:
        with self.lock:
            self._today()
            return any(self.n.get(k, 0) >= most for k, most in wants)

    def _save(self):
        if self.path:
            try:
                tmp = self.path.with_name(self.path.name + ".part")
                tmp.write_text(json.dumps({"day": self.day, "n": self.n}))
                os.replace(tmp, self.path)
            except OSError:
                pass


days = Days()


def keep_in(folder):
    global days
    days = Days(Path(folder) / ".today.json")


def wants(what: str, guest: bool, where: str) -> list:
    """The counts one thing takes: what: 'pass', 'job' or 'ai'."""
    out = [("public-" + what, LIMITS["public-" + what])] if "public-" + what in LIMITS else []
    if guest:
        g = "guest-" + what
        out += [(g, LIMITS[g]), (f"{g}:{where or 'unknown'}", LIMITS[g + (":place" if where else ":unknown")])]
    return out


def take(what: str, guest: bool, where: str) -> str:
    return days.take(wants(what, guest, where))


_ai, _ai_lock = defaultdict(int), threading.Lock()                # who -> seats taken now; "" is all of them together


async def seat(request, who, wait=25.0) -> None:
    """One answer of the AI for somebody else than the owner: they share a few seats, and wait a little for one. Given back by the Gate, when this
    request is over."""
    end = time.monotonic() + wait
    while True:
        with _ai_lock:
            if _ai[""] < AI_AT_ONCE and _ai[who] < min(4, AI_AT_ONCE):
                _ai[""] += 1
                _ai[who] += 1
                request.scope.setdefault("seats", []).append(who)
                return
            if not _ai[who]:
                _ai.pop(who)
        if time.monotonic() > end:
            raise HTTPException(429, "many people are asking now, try again in a minute")
        await asyncio.sleep(.25)


def rise(scope) -> None:
    with _ai_lock:
        for who in scope.pop("seats", []):
            for k in ("", who):
                _ai[k] -= 1
            if _ai[who] <= 0:
                _ai.pop(who)


class Often:
    """how many times in a while, per name; the names that went quiet are forgotten (they used to stay for ever)"""

    def __init__(self):
        self.q, self.lock = defaultdict(deque), threading.Lock()

    def full(self, name, most: int, secs: float) -> bool:
        with self.lock:
            q, now = self.q[name], time.time()
            while q and now - q[0] > secs:
                q.popleft()
            return len(q) >= most

    def add(self, name):
        with self.lock:
            self.q[name].append(time.time())


def forget(table: dict, secs: float) -> None:
    """drops from {name: deque of times} the names not seen for that long"""
    now = time.time()
    for k, q in list(table.items()):
        if not q or now - q[-1] > secs:
            table.pop(k, None)


# ------------------------------------------------------------------ links that end
WEEK = 7 * 86400
AGES = {"dl": 12 * 3600, "pv": 6 * 3600, "report": 86400, "vault": 12 * 3600, "watch": WEEK - 7200, "team": WEEK - 7200, "lib": WEEK - 7200}


def sign(what: str, name: str, now=None) -> str:
    """8 digits: when it ends (never over 7 days); 32: the signature of what, name and that time. The same for one hour, so that a page asking
    every second gets the same address."""
    end = (int(now or time.time()) // 3600 + 1) * 3600 + AGES[what]
    return f"{end:08x}" + _mac(what, name, end)


def _mac(what, name, end) -> str:
    return hmac.new(_key("link"), f"{what}:{end}:{name}".encode(), hashlib.sha256).hexdigest()[:32]


def signed(what: str, name: str, sig: str, now=None) -> bool:
    now = int(now or time.time())
    if not re.fullmatch(r"[0-9a-f]{40}", sig or ""):
        return False
    end = int(sig[:8], 16)
    return hmac.compare_digest(sig[8:], _mac(what, name, end)) and now < end <= now + WEEK


# ------------------------------------------------------------------ sizes, and what every answer says to the browser
SIZES = [("/send", 51), ("/lipsync", 56), ("/hands", 31), ("/move", 56), ("/render", 31), ("/enhance", 41), ("/captions", 41), ("/voice", 41), ("/library/add", 41),
         ("/hook/file", 51), ("/hook/db", 21), ("/hook/answer", 13), ("/db/put", 13), ("/db/open", 5), ("/studio/", 40), ("/mate", 14), ("/agent", 14)]
OTHER_MB = 3
QUIET = 60                                    # seconds without one more piece of a file: the line is closed
_flying, _fly_lock = [0], threading.Lock()


def size_of(path: str) -> int:
    return next((mb for p, mb in SIZES if path == p or path.startswith(p if p.endswith("/") else p + "/")), OTHER_MB) * 1024 * 1024


class Gate:
    """Around the whole app: a request that is too big is stopped while it arrives, not after it filled the disk or the memory."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        most, got, over = size_of(scope["path"]), 0, False
        said = next((v for k, v in scope["headers"] if k == b"content-length"), b"")
        if said and (not said.isdigit() or int(said) > most):
            return await JSONResponse({"detail": "this is too big"}, 413)(scope, receive, self.heads(scope, send))

        async def bring():
            nonlocal got, over
            if over:
                return await receive()
            try:
                m = await asyncio.wait_for(receive(), QUIET)
            except asyncio.TimeoutError:
                raise HTTPException(408, "the line went quiet")
            if m["type"] == "http.request":
                n = len(m.get("body", b""))
                got += n
                with _fly_lock:
                    _flying[0] += n
                    full = _flying[0] > FILES_AT_ONCE
                if got > most:
                    raise HTTPException(413, "this is too big")
                if full:
                    raise HTTPException(503, "many files are arriving now, try again in a minute")
                over = not m.get("more_body", False)
            return m
        try:
            await self.app(scope, bring, self.heads(scope, send))
        finally:
            with _fly_lock:
                _flying[0] -= got
            rise(scope)

    @staticmethod
    def heads(scope, send):
        async def out(m):
            if m["type"] == "http.response.start":
                have = {k.lower() for k, _ in m["headers"]}
                kind = next((v for k, v in m["headers"] if k.lower() == b"content-type"), b"")
                add = [(b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"no-referrer"), (b"strict-transport-security", b"max-age=31536000"),
                       (b"permissions-policy", b"camera=(), microphone=(), geolocation=()")]
                if kind.startswith((b"application/json", b"text/")):       # an answer, never a page: nothing in it may run or load
                    add += [(b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"), (b"cache-control", b"no-store")]
                m = {**m, "headers": [*m["headers"], *((k, v) for k, v in add if k not in have)]}
            await send(m)
        return out


def page_rules(nonce: str) -> dict:
    """The Content-Security-Policy of the one page this server draws (watch.html): only its own script, only its own server."""
    return {"Content-Security-Policy": f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
            "img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
            "Cache-Control": "no-store"}
