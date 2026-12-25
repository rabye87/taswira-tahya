"""🌍 6.9 The agent's own browser, on this free server: a real Chromium without a window (open source; the build that needs nothing
installed). It opens a page, reads it, presses, writes in a search box, and takes a picture of what it sees.

  · It comes once from the npm registry, one fixed version, checked before it is unpacked. No installation rights are needed.
  · It is driven through a pipe: no port is open, nobody else can talk to it.
  · It is closed by itself when nobody needs it, and starts clean every time: no accounts, no cookies kept.
  · What it opens is somebody else's page, so it is kept away from everything here: it starts with an empty environment (no keys),
    this program's own memory is closed to it, its only way out refuses addresses inside the server's network (way.py),
    nothing is downloaded, and passwords and bank cards are never typed.
  · 6.12 It only runs behind walls: Chromium's own sandbox, or, where the machine doesn't allow that one, a cage made by the kernel
    (cage.py), tried before it is trusted. Without either there is no browser: pages are read as text (Plain), and state() says so.
    SURF_ALLOW_UNSANDBOXED=1 is the owner's own decision to run it without walls; nothing here ever decides that by itself.
Only the owner's agent uses it (mate.py)."""
import base64
import fcntl
import hashlib
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request

import way
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

PACK = "https://registry.npmjs.org/@sparticuz/chromium/-/chromium-158.0.1.tgz"
SHA = "7501f4d7659320a25c86568246c2ca87f5517860fb4af0e165d67c2e940fb84e"
HOME = Path(os.environ.get("SURF_DIR") or Path.home() / ".cache" / "taswira-surf")
LOCAL = way.LOCAL                                           # only for the tests: pages of this very machine
OPEN = os.environ.get("SURF_ALLOW_UNSANDBOXED") == "1"      # the owner's own decision, never the program's
W, H, IDLE = 412, 800, 150
S = {"state": "off", "why": "", "sandbox": None, "walls": None, "again": 0}
_L, _hosts = threading.RLock(), {}


class Lost(RuntimeError):
    """The browser stopped or doesn't answer."""


class No(RuntimeError):
    """This must not be done; the words say why."""


# ------------------------------------------------------------------ getting it
def ready() -> bool:
    return (HOME / "ok").exists() and (HOME / "ok").read_text() == SHA


def _brotli():
    try:
        import brotli
    except ImportError:
        import pkgs
        pkgs.install("brotli")
        import brotli
    return brotli


def get():
    """Brings the browser once (76 MB) and unpacks it."""
    with _L:
        if ready():
            return
        S.update(state="getting", why="")
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            data, h = io.BytesIO(), hashlib.sha256()
            with urllib.request.urlopen(urllib.request.Request(PACK, headers={"User-Agent": "media-finder/1.0"}), timeout=120) as r:
                while b := r.read(1 << 20):
                    h.update(b)
                    data.write(b)
                    if data.tell() > 120_000_000:
                        break
            if h.hexdigest() != SHA:
                raise RuntimeError("the browser file is not the expected one")
            br, data = _brotli(), (data.seek(0), data)[1]
            with tarfile.open(fileobj=data) as t:
                def part(n):
                    return br.decompress(t.extractfile("package/bin/" + n).read())
                for n, to in (("al2023.tar.br", "sys"), ("fonts.tar.br", "fonts")):
                    with tarfile.open(fileobj=io.BytesIO(part(n))) as a:
                        a.extractall(HOME / to, filter="data")
                (HOME / "chromium").write_bytes(part("chromium.br"))
            (HOME / "chromium").chmod(0o755)
            ar = Path(__file__).resolve().parent / "Cairo-Bold.ttf"          # so that Arabic pages can be read in the picture
            if ar.exists():
                shutil.copy(ar, HOME / "fonts" / "fonts" / ar.name)
            (HOME / "fonts" / "fonts.conf").write_text(f'<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><dir>{HOME}/fonts/fonts</dir><dir>/usr/share/fonts</dir><cachedir>{HOME}/fonts/cache</cachedir></fontconfig>')
            (HOME / "ok").write_text(SHA)
            S.update(state="ready")
        except Exception as e:
            S.update(state="failed", why=f"{type(e).__name__}: {str(e)[:120]}")
            raise


def close_memory():
    """This program holds the keys. The kernel keeps other programs of the same user (the browser) out of its memory and environment."""
    try:
        import ctypes
        return ctypes.CDLL(None).prctl(4, 0, 0, 0, 0) == 0          # PR_SET_DUMPABLE
    except Exception:  # noqa: BLE001
        return False


# ------------------------------------------------------------------ where it may go
def public(host: str) -> bool:
    """Is it an address of the open internet, and not something inside this server's own network? A first look, for a clear answer to people:
    what really decides is way.py, at the moment of the connection."""
    host = (host or "").strip("[]").rstrip(".").lower()
    if not host:
        return False
    t, ok = _hosts.get(host, (0, False))
    if time.time() - t < 300:
        return ok
    ok = bool(way.names(host)) or bool(way.OUT) and "." in host and not re.fullmatch(r"[\d.]+|.*:.*", host) and not way._resolves(host)
    if len(_hosts) > 2000:
        _hosts.clear()
    _hosts[host] = (time.time(), ok)
    return ok


def address(url: str) -> str:
    """An address as people write it -> a full one that may be opened, or No."""
    u = (url or "").strip().strip("<>«»\"'")
    if not re.match(r"^[a-z][a-z0-9+.-]*:", u, re.I) or re.match(r"^[\w.-]+:\d+(/|$)", u):
        u = "https://" + u.lstrip("/")
    try:
        p = urlsplit(u)
        host, port = p.hostname, p.port
    except ValueError:
        raise No("the address is not written well")
    if p.scheme not in ("http", "https") or p.username or p.password or " " in u or len(u) > 2000:
        raise No("only plain web addresses can be opened")
    if not public(host) or (port not in (None, 80, 443, 8080, 8443) and not LOCAL):
        raise No("this address is not on the open internet, or it doesn't exist")
    return u


# ------------------------------------------------------------------ what is read from a page (runs apart from the page's own scripts)
READ = r"""(() => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 2 && r.height > 2 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > .05; };
  const say = t => (t || '').replace(/\s+/g, ' ').trim(), els = [], out = [], seen = new Set();
  const name = e => say(e.getAttribute('aria-label') || e.innerText || e.value || e.title || e.querySelector('img')?.alt || '').slice(0, 90);
  const label = e => say(e.getAttribute('aria-label') || e.labels?.[0]?.innerText || e.placeholder || e.name || '').slice(0, 60);
  for (const e of document.querySelectorAll('input,textarea,select,button,a[href],[role=button],[role=link],[role=tab],[role=menuitem],[contenteditable=true],summary')) {
    if (els.length >= 90) break; if (!vis(e) || e.disabled) continue; const t = e.tagName, k = (e.type || '').toLowerCase();
    if (t === 'INPUT' && k === 'hidden') continue;
    if (t === 'TEXTAREA' || e.isContentEditable || (t === 'INPUT' && !/^(submit|button|reset|checkbox|radio|image|file)$/.test(k))) { els.push(e); out.push({ n: els.length, k: 'box', t: label(e), type: k || 'text', v: k === 'password' ? '' : say(e.value).slice(0, 60) }); continue; }
    if (t === 'SELECT') { els.push(e); out.push({ n: els.length, k: 'list', t: label(e), v: say(e.selectedOptions[0]?.text), o: [...e.options].slice(0, 14).map(o => say(o.text).slice(0, 30)) }); continue; }
    const s = name(e), h = t === 'A' ? e.href : ''; if (!s && k !== 'checkbox' && k !== 'radio') continue; if (h && !/^https?:/.test(h)) continue; const key = s + '|' + h; if (seen.has(key)) continue; seen.add(key);
    els.push(e); out.push(h ? { n: els.length, k: 'link', t: s, u: h } : { n: els.length, k: k === 'checkbox' || k === 'radio' ? 'tick' : 'button', t: s || label(e), ...(k === 'checkbox' || k === 'radio' ? { v: e.checked } : {}) });
  }
  window.__els = els;
  const root = [...document.querySelectorAll('article,main,[role=main]')].sort((a, b) => b.innerText.length - a.innerText.length)[0], all = document.body ? document.body.innerText : '', txt = root && root.innerText.length > Math.min(700, all.length * .4) ? root.innerText : all;
  const meta = n => document.querySelector(`meta[name="${n}"],meta[property="${n}"]`)?.content || '';
  return { url: location.href, title: say(document.title).slice(0, 160), about: say(meta('description') || meta('og:description')).slice(0, 300), date: say(meta('article:published_time') || document.querySelector('time[datetime]')?.dateTime || '').slice(0, 30),
    text: txt.replace(/[ \t\u00a0]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim().slice(0, 60000), els: out, y: Math.round(scrollY), high: document.documentElement.scrollHeight };
})()"""
RESULTS = r"""(() => { const say = t => (t || '').replace(/\s+/g, ' ').trim(), l = []; for (const [box, a, s] of [['.result,.web-result', '.result__a', '.result__snippet'], ['li.b_algo', 'h2 a', '.b_caption p,.b_lineclamp2,p']]) for (const r of document.querySelectorAll(box)) { const q = r.querySelector(a); if (!q || /result--ad/.test(r.className)) continue; let u = q.href; try { const p = new URL(u), d = p.searchParams.get('uddg'); if (d) u = d; const b = /bing\.com$/.test(p.hostname) && p.searchParams.get('u'); if (b && b.startsWith('a1')) u = atob(b.slice(2).replace(/-/g, '+').replace(/_/g, '/')); } catch {} if (/^https?:/.test(u)) l.push({ t: say(q.innerText).slice(0, 120), u, s: say(r.querySelector(s)?.innerText).slice(0, 260) }); } return l.slice(0, 8); })()"""
SECRET = re.compile(r"passw|mot de passe|كلمة ?(ال)?(سر|مرور)|cvv|cvc|card.?num|cc-|carte|iban|pin\b|otp", re.I)
RISK = re.compile(r"\b(buy|pay|purchase|order now|place order|checkout|subscribe|sign ?up|register|send|submit|post|publish|delete|remove|confirm|donate|book now|acheter|payer|commander|s'inscrire|envoyer|publier|supprimer|valider|confirmer|réserver)\b|اشتر|شراء|ادفع|دفع|اطلب|أطلب|ارسل|إرسال|أرسل|انشر|نشر|احذف|حذف|تأكيد|سج[ّ]?ل|اشترك|احجز", re.I)


# ------------------------------------------------------------------ the walls
class NoWalls(Lost):
    """No way to close it in on this machine: then it doesn't run at all."""


def cage(folder, port, fds=(), more=()):
    """How a program is started in the kernel's cage: it reads itself, its fonts and the system's libraries, writes only in its folder."""
    return [str(Path(__file__).resolve().parent / "cage.py"), json.dumps({"port": port, "fds": list(fds), "write": [str(folder), "/dev/null", "/dev/zero", "/dev/full"],
            "read": [str(HOME), "/usr", "/lib", "/lib64", "/bin", "/etc/fonts", "/etc/ld.so.cache", "/etc/localtime", "/dev/urandom", "/dev/random", "/proc", "/sys/devices/system/cpu", *more]})]


TRY = """import os, socket, sys
said = []
def no(name, f):
    try:
        f()
        said.append(name)
    except OSError:
        pass
key, port, inside = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
no("reads a file outside", lambda: open(key).read())
no("writes outside", lambda: open(key + "2", "w"))
no("lists the folder outside", lambda: os.listdir(os.path.dirname(key)))
no("reads the memory of the program that started it", lambda: open(f"/proc/{os.getppid()}/environ").read())
no("connects to another port", lambda: socket.create_connection(("127.0.0.1", inside), 3))
no("sends UDP", lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
no("listens", lambda: socket.create_server(("127.0.0.1", 0)))
no("signals the program that started it", lambda: os.kill(os.getppid(), 0))
open(os.environ["TMPDIR"] + "/w", "w").write("x")
socket.create_connection(("127.0.0.1", port), 5).close()
print("walls:" + ";".join(said))"""


def caged():
    """Tries the cage with a small program that does what the browser must not be able to do. Raises when one of these works."""
    with tempfile.TemporaryDirectory(prefix="surf-") as d, tempfile.TemporaryDirectory(prefix="surf-") as out, socket.create_server(("127.0.0.1", 0)) as other:
        (Path(out) / "key").write_text("x")
        os.chmod(out, 0o755)
        r = subprocess.run([sys.executable, "-I", "-S", *cage(d, way.port(), more=[sys.base_prefix, sys.prefix]), sys.executable, "-I", "-S", "-c", TRY, out + "/key", str(way.port()), str(other.getsockname()[1])],
                           env={"PATH": "/usr/bin:/bin", "TMPDIR": d, "HOME": d}, cwd=d, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
    said = next((l[6:] for l in r.stdout.splitlines() if l.startswith("walls:")), None)
    if said != "":
        raise NoWalls("the cage lets out: " + said if said else "no cage: " + (r.stderr.strip().splitlines() or [f"code {r.returncode}"])[-1][:120])


# ------------------------------------------------------------------ the browser itself
class Browser:
    def __init__(self):
        if not ready():
            get()
        S.update(state="opening", shut=close_memory())
        self.dir = tempfile.mkdtemp(prefix="surf-")
        self.n, self.wait, self.lock, self.dead, self.ear = 0, {}, threading.Lock(), "", None
        self.pool = ThreadPoolExecutor(max_workers=6, thread_name_prefix="surf")
        self.used, self.loads, self.last, self.busy = time.time(), 0, None, 0
        for walls in ([S["walls"]] if S["walls"] else ["own", "cage"] + ["none"] * OPEN):
            try:
                if walls == "cage":
                    caged()                    # tried with a small program first: a cage that lets something out is not used
                self._go(walls)
                S.update(state="open", why="", walls=walls, sandbox=walls != "none")
                if walls == "none":
                    print("[surf] WARNING: SURF_ALLOW_UNSANDBOXED=1, the browser runs without walls", flush=True)
                return
            except Exception as e:  # noqa: BLE001
                self._kill()
                S.update(state="failed", why=f"{walls}: {type(e).__name__}: {str(e)[:120]}")
        self.close()
        raise (Lost if S["walls"] else NoWalls)(S["why"])

    def _go(self, walls: str):
        a, self.w = os.pipe()                  # what we say
        self.r, c = os.pipe()                  # what it answers
        r, w = (fcntl.fcntl(x, fcntl.F_DUPFD_CLOEXEC, 20) for x in (a, c))      # far from 3 and 4, where the browser looks for them
        os.close(a)
        os.close(c)
        args = ["--headless", "--remote-debugging-pipe", f"--user-data-dir={self.dir}/p", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--disable-breakpad",
                "--disable-dev-shm-usage", "--disable-gpu", "--disable-webgl", "--disable-background-networking", "--disable-component-update", "--disable-domain-reliability", "--no-pings", "--mute-audio",
                "--disk-cache-size=33554432", "--disable-file-system", "--disable-notifications", "--password-store=basic", "--use-mock-keychain", "--renderer-process-limit=3", "--font-render-hinting=none",
                "--webrtc-ip-handling-policy=disable_non_proxied_udp", "--force-webrtc-ip-handling-policy", "--disable-quic", f"--window-size={W},{H}", "--lang=ar",
                # everything goes out by way.py, this machine's own addresses too (without the last one Chromium goes to them directly); it looks no name up itself
                "--proxy-server=" + way.out(), "--proxy-bypass-list=<-loopback>", "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1"]
        if walls != "own":
            args += ["--no-sandbox", "--no-zygote", "--js-flags=--jitless"]      # no walls of its own here: the cage around all of it instead, and the pages' scripts only get the slow, safe way to run
        env = {"PATH": "/usr/bin:/bin", "HOME": self.dir, "TMPDIR": self.dir, "LANG": "C.UTF-8", "LD_LIBRARY_PATH": f"{HOME}/sys/lib", "FONTCONFIG_FILE": f"{HOME}/fonts/fonts.conf"}
        start = cage(self.dir, way.port(), [r, w]) if walls == "cage" else ["-c", f"import os, sys; os.dup2({r}, 3); os.dup2({w}, 4); os.close({r}); os.close({w}); os.execv(sys.argv[1], sys.argv[1:])"]
        self.p = subprocess.Popen([sys.executable, "-I", "-S", *start, str(HOME / "chromium"), *args, "about:blank"],
                                  env=env, cwd=self.dir, pass_fds=(r, w), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(self.dir + "/err", "wb"), start_new_session=True)
        os.close(r)
        os.close(w)
        self.dead = ""
        self.ear = threading.Thread(target=self._listen, daemon=True)
        self.ear.start()
        self.sid = None
        self.send("Browser.getVersion", wait=20)
        self.send("Browser.setDownloadBehavior", {"behavior": "deny"})
        t = next((x for x in self.send("Target.getTargets")["targetInfos"] if x["type"] == "page"), None)
        tid = t["targetId"] if t else self.send("Target.createTarget", {"url": "about:blank"})["targetId"]
        self.sid = self.send("Target.attachToTarget", {"targetId": tid, "flatten": True})["sessionId"]
        for m, a in (("Page.enable", {}), ("Runtime.enable", {}), ("Fetch.enable", {"patterns": [{"urlPattern": "*"}]}),
                     ("Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": True}),
                     ("Page.addScriptToEvaluateOnNewDocument", {"source": "window.open = u => { if (u) location.href = u; return null; };"})):
            self.send(m, a)

    # -------------------------------------------------- talking to it
    def _listen(self):
        buf, fd = b"", self.r
        while True:
            try:
                b = os.read(fd, 1 << 18)
            except OSError:
                b = b""
            if not b:
                break
            buf += b
            *full, buf = buf.split(b"\0")
            for m in full:
                try:
                    self._got(json.loads(m))
                except Exception as e:  # noqa: BLE001
                    print("[surf]", type(e).__name__, str(e)[:80], flush=True)
        self.dead = self.dead or "closed"
        self._shut("r")
        for e, _ in list(self.wait.values()):
            e.set()

    def _got(self, m):
        if "id" in m:
            w = self.wait.get(m["id"])
            if w:
                w[1].update(m)
                w[0].set()
            return
        k, p = m.get("method"), m.get("params") or {}
        if k == "Fetch.requestPaused":
            self.pool.submit(self._may, p)
        elif k == "Page.javascriptDialogOpening":
            self.pool.submit(self._quiet, "Page.handleJavaScriptDialog", {"accept": p.get("type") == "beforeunload"})
        elif k in ("Page.loadEventFired", "Page.domContentEventFired"):
            self.loads += 1
        elif k in ("Page.frameRequestedNavigation", "Page.frameStartedNavigating"):
            self.busy = time.time()

    def _quiet(self, method, params):
        try:
            self.send(method, params, wait=5)
        except RuntimeError:
            pass

    def _may(self, p):
        """Every single thing a page asks for passes here."""
        u, kind = p["request"]["url"], p.get("resourceType")
        s = urlsplit(u)
        ok = s.scheme in ("data", "blob") or (s.scheme in ("http", "https", "ws", "wss") and kind not in ("Media", "Ping", "Prefetch", "CSPViolationReport") and public(s.hostname))
        self._quiet("Fetch.continueRequest" if ok else "Fetch.failRequest", {"requestId": p["requestId"], **({} if ok else {"errorReason": "BlockedByClient"})})

    def send(self, method, params=None, wait=15.0):
        with self.lock:
            if self.dead:
                raise Lost("the browser is closed")
            self.n += 1
            i, e, got = self.n, threading.Event(), {}
            self.wait[i] = (e, got)
            try:
                d = json.dumps({"id": i, "method": method, "params": params or {}, **({"sessionId": self.sid} if self.sid and not method.startswith(("Browser.", "Target.")) else {})}).encode() + b"\0"
                while d:
                    d = d[os.write(self.w, d):]
            except OSError:
                self.dead = "closed"
        e.wait(wait)
        self.wait.pop(i, None)
        if not got:
            raise Lost("the browser is closed" if self.dead else f"no answer to {method}")
        if "error" in got:
            raise RuntimeError(str(got["error"].get("message"))[:160])
        return got.get("result") or {}

    def js(self, code, wait=10.0):
        """Reads the page from a world of its own: the page's scripts can't change what we ask, nor see it."""
        f = self.send("Page.getFrameTree")["frameTree"]["frame"]["id"]
        w = self.send("Page.createIsolatedWorld", {"frameId": f, "worldName": "mate"})["executionContextId"]
        r = self.send("Runtime.evaluate", {"expression": code, "contextId": w, "returnByValue": True, "awaitPromise": True, "userGesture": True}, wait)
        if r.get("exceptionDetails"):
            raise RuntimeError(str(r["exceptionDetails"].get("exception", {}).get("description") or "page error")[:160])
        return r["result"].get("value")

    def settle(self, most=12.0, least=.35):
        """Waits until the page is there and quiet; never longer than «most»."""
        t0, same, was = time.time(), 0, None
        time.sleep(least)
        while time.time() - t0 < most:
            try:
                q = self.js("[document.readyState, document.body ? document.body.innerText.length : 0, document.images.length, location.href]", 5)
            except Lost:
                if self.dead:
                    raise
                q = None
            except RuntimeError:
                q = None
            same = same + 1 if q and q == was else 0
            if q and ((q[0] == "complete" and same >= 2 and q[1] > 60) or (q[0] != "loading" and same >= 7)):
                return
            was = q
            time.sleep(.25)

    # -------------------------------------------------- what the agent does with it
    def open(self, url):
        u = address(url)
        self.used = time.time()
        r = self.send("Page.navigate", {"url": u}, 25)
        e = r.get("errorText", "")
        if e and "ERR_ABORTED" not in e:
            raise No({"net::ERR_NAME_NOT_RESOLVED": "there is no such site", "net::ERR_BLOCKED_BY_CLIENT": "this address may not be opened"}.get(e, "the page did not open: " + e.replace("net::ERR_", "").replace("_", " ").lower()))
        self.settle()
        return self.read()

    def read(self):
        self.used = time.time()
        for i in range(3):
            try:
                d = self.js(READ)
                break
            except RuntimeError as e:
                if self.dead or i == 2:
                    raise Lost(str(e))
                time.sleep(.6)
        if d["url"].startswith("chrome"):
            raise No("this page did not open (perhaps it is a file to download)")
        self.last = d
        return d

    def element(self, n):
        x = next((x for x in (self.last or {}).get("els", []) if x["n"] == n), None)
        if not x:
            raise No(f"there is nothing with the number {n} on this page")
        return x

    def _at(self, n):
        # the numbers belong to the page as it was read; the same reading is made again so that they fit what is there now
        d = self.js(f"""(() => {{ {READ}; const e = window.__els[{int(n) - 1}]; if (!e) return null; e.scrollIntoView({{ block: 'center', inline: 'center', behavior: 'instant' }}); const r = e.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + Math.min(r.height / 2, 40), t = document.elementFromPoint(x, y); return {{ x, y, clear: !!t && (e === t || e.contains(t) || t.contains(e)), name: (e.getAttribute('aria-label') || e.innerText || e.value || e.title || e.querySelector('img')?.alt || '').replace(/\\s+/g, ' ').trim().slice(0, 90) }}; }})()""")
        if not d:
            raise No("it is not on the page any more")
        return d

    def _press(self, n):
        a = self._at(n)
        if a["clear"]:
            for t in ("mouseMoved", "mousePressed", "mouseReleased"):
                self.send("Input.dispatchMouseEvent", {"type": t, "x": a["x"], "y": a["y"], "button": "none" if t == "mouseMoved" else "left", "buttons": 1 if t == "mousePressed" else 0, "clickCount": 0 if t == "mouseMoved" else 1})
        else:
            self.js(f"window.__els[{int(n) - 1}]?.click()")

    def click(self, n):
        x = self.element(n)
        self.used = time.time()
        if x["k"] == "link":
            return self.open(x["u"])
        self._press(n)
        self.settle(9)
        return self.read()

    def type(self, n, text, enter=False):
        x = self.element(n)
        if x["k"] == "list":
            self._at(n)
            ok = self.js(f"""(() => {{ const e = window.__els[{int(n) - 1}], w = {json.dumps(text)}.trim().toLowerCase(), o = [...e.options].find(o => o.text.trim().toLowerCase() === w) || [...e.options].find(o => o.text.toLowerCase().includes(w)); if (!o) return false; e.value = o.value; e.dispatchEvent(new Event('input', {{ bubbles: true }})); e.dispatchEvent(new Event('change', {{ bubbles: true }})); return true; }})()""")
            if not ok:
                raise No("the list has no such choice")
            self.settle(6)
            return self.read()
        if x["k"] != "box":
            raise No("this is not a box to write in")
        if x.get("type") == "password" or SECRET.search(x.get("t") or ""):
            raise No("passwords and bank cards are never typed here")
        self._press(n)
        self.js(f"(() => {{ const e = window.__els[{int(n) - 1}]; e?.focus(); e?.select?.(); }})()")
        self.send("Input.insertText", {"text": text[:300]})
        if enter:
            for t in ("keyDown", "keyUp"):
                self.send("Input.dispatchKeyEvent", {"type": t, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, **({"text": "\r"} if t == "keyDown" else {})})
            self.settle()
        return self.read()

    def scroll(self, up=False):
        self.js(f"window.scrollBy({{ top: innerHeight * {-.85 if up else .85}, behavior: 'instant' }})")
        time.sleep(.6)
        return self.read()

    def back(self):
        h = self.send("Page.getNavigationHistory")
        i = h["currentIndex"] - 1
        if i < 0 or not h["entries"][i]["url"].startswith("http"):
            raise No("there is no page before this one")
        self.send("Page.navigateToHistoryEntry", {"entryId": h["entries"][i]["id"]})
        self.settle()
        return self.read()

    def shot(self, quality=58) -> bytes:
        return base64.b64decode(self.send("Page.captureScreenshot", {"format": "jpeg", "quality": quality, "optimizeForSpeed": True}, 12)["data"])

    def results(self):
        return self.js(RESULTS) or []

    def _shut(self, name):
        """Each end of the pipe is closed once: its number is given to somebody else right after."""
        f = self.__dict__.pop(name, None)
        if f is not None:
            try:
                os.close(f)
            except OSError:
                pass

    def _kill(self):
        with self.lock:
            self.dead = self.dead or "closed"
            self._shut("w")
        p = self.__dict__.pop("p", None)
        if p:
            for _ in range(20):                    # its own group: only the browser that was started here, and what it started
                try:
                    os.killpg(p.pid, 9)
                except OSError:
                    break
                p.poll()
                time.sleep(.05)
            p.poll()
        if self.ear and self.ear is not threading.current_thread():
            self.ear.join(2)                       # it hears the end, and closes its own side

    def close(self):
        self._kill()
        self.pool.shutdown(wait=False, cancel_futures=True)
        shutil.rmtree(self.dir, ignore_errors=True)


class Plain:
    """When the real browser can't run here: the page's text and links only, no scripts, no picture."""
    dead, plain = "", True

    def __init__(self):
        import httpx
        self.last, self.past, self.used = None, [], time.time()
        self.c = httpx.Client(headers={"User-Agent": "media-finder/1.0", "Accept-Language": "ar,fr;q=0.8,en;q=0.6"}, timeout=20, follow_redirects=True, event_hooks={"request": [self._only]}, proxy=way.out(), trust_env=False)

    def _only(self, r):
        if r.url.scheme not in ("http", "https") or not public(r.url.host):
            raise No("this address may not be opened")

    def open(self, url, keep=True):
        import httpx
        from html.parser import HTMLParser
        from urllib.parse import urljoin
        u, raw = address(url), bytearray()
        try:
            with self.c.stream("GET", u) as r:
                if not re.search("html|text/plain", r.headers.get("content-type", "html")):
                    raise No("this is a file, not a page")
                for b in r.iter_bytes():
                    raw += b
                    if len(raw) > 3_000_000:
                        break
                u, enc = str(r.url), r.encoding or "utf-8"
        except httpx.HTTPError as e:
            raise No("the page did not open: " + type(e).__name__)
        t, links, title, st = [], [], [], {"skip": 0, "a": None, "title": False}

        class Q(HTMLParser):
            def handle_starttag(q, tag, at):  # noqa: N805
                if tag in ("script", "style", "noscript", "svg", "template"):
                    st["skip"] += 1
                elif tag == "title":
                    st["title"] = True
                elif tag == "a":
                    st["a"] = [dict(at).get("href") or "", ""]
                elif tag in ("p", "div", "li", "br", "tr", "h1", "h2", "h3", "h4", "section", "article"):
                    t.append("\n")

            def handle_endtag(q, tag):  # noqa: N805
                if tag in ("script", "style", "noscript", "svg", "template"):
                    st["skip"] = max(0, st["skip"] - 1)
                elif tag == "title":
                    st["title"] = False
                elif tag == "a" and st["a"]:
                    h, n = urljoin(u, st["a"][0]), re.sub(r"\s+", " ", st["a"][1]).strip()[:90]
                    if n and h.startswith("http") and len(links) < 90 and (n, h) not in links:
                        links.append((n, h))
                    st["a"] = None

            def handle_data(q, d):  # noqa: N805
                if st["title"]:
                    title.append(d)
                elif not st["skip"]:
                    t.append(d + " ")
                    if st["a"]:
                        st["a"][1] += d
        Q().feed(bytes(raw).decode(enc, "replace"))
        if keep and self.last:
            self.past.append(self.last)
        self.last = {"url": u, "title": re.sub(r"\s+", " ", "".join(title)).strip()[:160], "about": "", "date": "", "text": re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", "".join(t))).strip()[:60000],
                     "els": [{"n": i + 1, "k": "link", "t": n, "u": h} for i, (n, h) in enumerate(links)]}
        return self.last

    def read(self):
        return self.last

    element = Browser.element

    def click(self, n):
        return self.open(self.element(n)["u"])

    def type(self, n, text, enter=False):
        raise No("nothing can be written on pages now, only read")

    def scroll(self, up=False):
        return self.last

    def back(self):
        if not self.past:
            raise No("there is no page before this one")
        self.last = self.past.pop()
        return self.last

    def shot(self):
        return b""

    def results(self):
        return []

    def close(self):
        self.dead = "closed"
        self.c.close()


_B = {"b": None}


def use():
    """The one browser, opened when it is needed; a new one when the last one stopped. Where it can't be closed in: the plain reader."""
    with _L:
        b = _B["b"]
        if b and not b.dead:
            b.used = time.time()
            return b
        if b:
            b.close()
        if time.time() < S["again"]:
            _B["b"] = Plain()
        else:
            try:
                _B["b"] = Browser()
            except NoWalls as e:
                print("[surf] no walls for a browser here, pages are read as text:", e, flush=True)
                S.update(state="plain", sandbox=False, again=time.time() + 6 * 3600)
                _B["b"] = Plain()
        threading.Thread(target=_rest, args=(_B["b"],), daemon=True).start()
        return _B["b"]


def _rest(b):
    while not b.dead and time.time() - b.used < IDLE:
        time.sleep(5)
    with _L:
        b.close()
        if _B["b"] is b:
            _B["b"] = None
            S.update(state="plain" if getattr(b, "plain", False) else "ready")


def state() -> dict:
    return {"browser": "text only" if S["state"] == "plain" else "open" if _B["b"] and not _B["b"].dead else "ready" if ready() else S["state"], **({"why": S["why"]} if S["why"] else {}), "sandbox": S["sandbox"], "walls": S["walls"] or ("plain" if S["state"] == "plain" else "")}
