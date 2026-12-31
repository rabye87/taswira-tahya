"""🔌 10.2 The makers outside: pictures, music, corrections and moving pictures from programs that speak MCP (the Model Context Protocol), the way an AI
assistant asks its tools, and free.

  who       mcp.json: public Spaces of Hugging Face with an open licence that allows any use, best first; and the servers that the owner adds by itself
  the way   1. with the owner's own Hugging Face account, through Hugging Face's own MCP server (huggingface.co/mcp): the key is shown to nobody else
            2. straight to the Space's MCP server, with no key
            3. a Space that doesn't speak MCP is asked in its own language (Gradio), with no key
  a tool    says itself what it takes (its schema). Nothing here is written for one Space only: what is asked (words, size, length, a picture) is laid on the
            names and the kinds that the tool gives, so a Space that renames or adds something still gets the right things (fill)
  used up   the free share of the GPU ends every day: that maker rests until it is back, the next one is asked, and in the end this server's own hands do it
What comes back is data: a file whose first bytes are looked at (media.py), never larger than MOST, never followed as an instruction."""
import base64
import ipaddress
import json
import os
import re
import socket
import threading
import time
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

import httpx

HERE = Path(__file__).resolve().parent
LIST = json.loads((HERE / "mcp.json").read_text(encoding="utf-8"))
KINDS = tuple(k for k in LIST if k != "hub")
TOKEN = lambda: os.environ.get("HF_TOKEN", "").strip()                                 # noqa: E731 - read when it is needed: the tests change it
MINE = Path(os.environ.get("MCP_FILE") or Path(os.environ.get("AMPIXA_TH_CACHE") or Path.home() / ".cache") / "mcp.json")
MOST, SPEAK = 40_000_000, "2025-06-18"
SIZES = {"9:16": (768, 1344), "16:9": (1344, 768), "1:1": (1024, 1024), "4:5": (896, 1120)}
GROUP = {"picture": ("jpg", "png", "webp"), "edit": ("jpg", "png", "webp"), "music": ("wav", "mp3", "flac", "ogg", "mp4"), "video": ("mp4", "webm")}
_rest, _good, _lock = {}, {}, threading.Lock()                 # who -> (until, why); (who, kind) -> the way that worked last


class Off(RuntimeError):
    """This maker can't now: the next one is asked."""


class Used(Off):
    """The free share of the day is used up. .secs: when it comes back"""

    def __init__(self, text, secs=3600.0):
        super().__init__(text)
        self.secs = secs


# ------------------------------------------------------------------ where a line may go
def public(url: str) -> str:
    """an https address of the open internet, or ValueError: never this machine, never a house behind it"""
    u = urlsplit(url.strip())
    if os.environ.get("MCP_TEST") and u.hostname == "127.0.0.1":
        return url.strip()
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.port not in (None, 443):
        raise ValueError("only https addresses")
    if "." not in u.hostname or re.search(r"(^|\.)(localhost|local|internal|home|lan)$", u.hostname, re.I):
        raise ValueError("not a public address")
    try:
        spots = {a[4][0] for a in socket.getaddrinfo(u.hostname, 443, type=socket.SOCK_STREAM)}
    except OSError:
        if os.environ.get("HTTPS_PROXY"):                      # behind a proxy the names are looked up there
            spots = set()
        else:
            raise ValueError("no such address")
    if any(not ipaddress.ip_address(a).is_global for a in spots):
        raise ValueError("not a public address")
    return url.strip()


def _near(url: str, home: str) -> bool:
    """is this file kept by the maker itself, or by Hugging Face?"""
    a, b = urlsplit(url), urlsplit(home)
    if a.hostname == b.hostname and a.port == b.port and a.scheme == b.scheme:
        return True
    return a.scheme == "https" and bool(re.search(r"(^|\.)(hf\.space|huggingface\.co|hf\.co)$", a.hostname or ""))


def _get(url: str, home: str) -> bytes:
    """a file that a maker points to: from its own house only, no further than two doors, never too big"""
    for _ in range(3):
        if not _near(url, home):
            raise Off("the file is somewhere else")
        public(url)
        with httpx.stream("GET", url, timeout=120, follow_redirects=False) as r:
            if r.is_redirect:
                url = urljoin(url, r.headers.get("location", ""))
                continue
            if r.status_code != 200:
                raise Off(f"the file: HTTP {r.status_code}")
            out = bytearray()
            for b in r.iter_bytes():
                out += b
                if len(out) > MOST:
                    raise Off("the file is too big")
            return bytes(out)
    raise Off("the file goes round and round")


# ------------------------------------------------------------------ the two languages
def _lines(r):
    """the messages of a stream (SSE): (event, data)"""
    ev, data, size = "", [], 0
    for line in r.iter_lines():
        size += len(line)
        if size > MOST * 1.6:
            raise Off("it says too much")
        if not line:
            if data:
                yield ev, "\n".join(data)
            ev, data = "", []
        elif line.startswith("event:"):
            ev = line[6:].strip()
        elif line.startswith("data:"):
            data.append(line[5:].lstrip())
    if data:
        yield ev, "\n".join(data)


class MCP:
    """One MCP server over streamable HTTP. with MCP(url) as m: m.tools(), m.call(name, args)"""

    def __init__(self, url: str, token="", wait=300.0):
        self.url, self.n, self.sid, self.v = public(url), 0, "", ""
        self.home = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}"
        head = {"accept": "application/json, text/event-stream", "content-type": "application/json", "user-agent": "studio-mcp/1"}
        if token:
            if urlsplit(url).hostname != "huggingface.co" and not os.environ.get("MCP_TEST"):       # the key opens the owner's whole account: nobody else sees it
                raise ValueError("the key goes to huggingface.co alone")
            head["authorization"] = "Bearer " + token
        self.web = httpx.Client(headers=head, timeout=httpx.Timeout(wait, connect=20), follow_redirects=False)

    def __enter__(self):
        d = self._ask("initialize", {"protocolVersion": SPEAK, "capabilities": {}, "clientInfo": {"name": "studio", "version": "1"}})
        self.v = str(d.get("protocolVersion") or SPEAK)
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return self

    def __exit__(self, *_):
        try:
            if self.sid:
                self.web.request("DELETE", self.url, headers={"mcp-session-id": self.sid}, timeout=5)
        except httpx.HTTPError:
            pass
        self.web.close()

    def _head(self):
        return {**({"mcp-session-id": self.sid} if self.sid else {}), **({"mcp-protocol-version": self.v} if self.v else {})}

    def _send(self, msg):
        try:
            self.web.post(self.url, json=msg, headers=self._head(), timeout=20)
        except httpx.HTTPError:
            pass

    def _ask(self, method: str, params: dict):
        self.n += 1
        i, got = self.n, None
        try:
            with self.web.stream("POST", self.url, json={"jsonrpc": "2.0", "id": i, "method": method, "params": params}, headers=self._head()) as r:
                self.sid = r.headers.get("mcp-session-id", self.sid)
                if r.status_code != 200:
                    r.read()
                    raise _said(r.text[:600], r.status_code)
                if "event-stream" in r.headers.get("content-type", ""):
                    for _, d in _lines(r):
                        try:
                            m = json.loads(d)
                        except ValueError:
                            continue
                        if isinstance(m, dict) and m.get("id") == i:
                            got = m
                            break
                else:
                    raw = bytearray()
                    for b in r.iter_bytes():
                        raw += b
                        if len(raw) > MOST * 1.6:
                            raise Off("it says too much")
                    got = json.loads(raw)
        except httpx.HTTPError as e:
            raise Off(type(e).__name__)
        except ValueError:
            raise Off("not an answer")
        if not isinstance(got, dict):
            raise Off("no answer")
        if got.get("error"):
            raise _said(str((got["error"] or {}).get("message") or got["error"]))
        return got.get("result") or {}

    def tools(self) -> list:
        out, at = [], None
        for _ in range(8):
            d = self._ask("tools/list", {"cursor": at} if at else {})
            out += [{"name": str(t["name"]), "about": str(t.get("description") or "")[:1200], "schema": t.get("inputSchema") or {}} for t in d.get("tools") or [] if isinstance(t, dict) and t.get("name")]
            at = d.get("nextCursor")
            if not at:
                break
        return out

    def call(self, name: str, args: dict, home=""):
        """-> [bytes or an address of a file, ...] what the tool gave"""
        d = self._ask("tools/call", {"name": name, "arguments": args})
        words, out = [], []
        for c in d.get("content") or []:
            k = c.get("type")
            if k in ("image", "audio") and c.get("data"):
                out.append(base64.b64decode(c["data"], validate=False))
            elif k == "resource" and (c.get("resource") or {}).get("blob"):
                out.append(base64.b64decode(c["resource"]["blob"], validate=False))
            elif k == "resource_link" and c.get("uri"):
                out.append(str(c["uri"]))
            elif k == "text":
                words.append(str(c.get("text") or ""))
        if d.get("isError"):
            raise _said(" ".join(words)[:600] or "the tool failed")
        # a file that is said in words: «Image URL: https://...», {'path': ..., 'url': 'https://...'}
        for w in words:
            out += _wrapped(w) or re.findall(r"https?://[^\s'\"<>\\)\]]+", w)
        if not out:
            raise _said(" ".join(words)[:600] or "nothing came")
        return out


def _wait_of(text: str) -> float:
    """«... try again in 3:12:09» -> seconds"""
    m = re.search(r"(\d+):(\d\d):(\d\d)", text)
    return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + 60 if m else 3 * 3600


def _said(text: str, status=0) -> Off:
    """what a maker answered instead of a file, understood"""
    t = re.sub(r"\s+", " ", re.sub(r"[^ -~]", " ", str(text)))[:300]
    if status == 429 or re.search(r"quota|exceeded your|rate.?limit|too many requests|daily limit|unlogged|sign.?in|log.?in", t, re.I):
        return Used(t or "used up", _wait_of(t))
    return Off(f"HTTP {status} {t}" if status else t)


class Gradio:
    """A Space that doesn't speak MCP: the same three doors, in its own language"""

    def __init__(self, home: str, wait=300.0):
        self.home = public(home).rstrip("/")
        self.web = httpx.Client(headers={"user-agent": "studio-mcp/1"}, timeout=httpx.Timeout(wait, connect=20), follow_redirects=False)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.web.close()

    def tools(self) -> list:
        try:
            r = self.web.get(self.home + "/gradio_api/info", timeout=60)
            if r.status_code != 200:
                raise _said(r.text[:300], r.status_code)
            d = r.json()
        except httpx.HTTPError as e:
            raise Off(type(e).__name__)
        except ValueError:
            raise Off("not a Gradio Space")
        out = []
        for name, e in (d.get("named_endpoints") or {}).items():
            ps, order = {}, []
            for i, p in enumerate(e.get("parameters") or []):
                n = p.get("parameter_name") or f"p{i}"
                q = dict(p.get("type") or {}) if isinstance(p.get("type"), dict) else {}
                q["title"], q["_part"] = str(p.get("label") or ""), str(p.get("component") or "").lower()
                if p.get("parameter_has_default"):
                    q["default"] = p.get("parameter_default")
                ps[n] = q
                order.append(n)
            back = [str(x.get("component") or "").lower() for x in e.get("returns") or []]
            out.append({"name": name, "about": str(e.get("description") or "") + " -> " + ", ".join(back), "schema": {"properties": ps, "required": [n for n in order if "default" not in ps[n]]}, "order": order, "back": back})
        return out

    def call(self, name: str, args: dict, order=()):
        data = [args.get(n) for n in order]
        try:
            r = self.web.post(f"{self.home}/gradio_api/call{name if name.startswith('/') else '/' + name}", json={"data": data}, timeout=60)
            if r.status_code != 200:
                raise _said(r.text[:400], r.status_code)
            ev = r.json()["event_id"]
            with self.web.stream("GET", f"{self.home}/gradio_api/call{name if name.startswith('/') else '/' + name}/{quote(str(ev))}") as s:
                if s.status_code != 200:
                    s.read()
                    raise _said(s.text[:300], s.status_code)
                for e, d in _lines(s):
                    if e == "error":
                        raise _said(d if d and d != "null" else "used up: the Space gave no reason (quota)")
                    if e == "complete":
                        got = _files(json.loads(d), self.home)
                        if not got:
                            raise Off("no file came")
                        return got
        except httpx.HTTPError as e:
            raise Off(type(e).__name__)
        except (ValueError, KeyError, TypeError):
            raise Off("not an answer")
        raise Off("it stopped in the middle")


def _wrapped(w: str) -> list:
    """10.6 a file written out in letters inside an answer («data:audio/wav;base64,UklGR...») -> its bytes; what it is, is looked at later as with every file"""
    out = []
    for m in re.finditer(r"data:(?:audio|image|video)/[\w.+-]{1,40};base64,([A-Za-z0-9+/=]+)", w[:MOST * 3 // 2]):
        try:
            out.append(base64.b64decode(m[1], validate=True))
        except ValueError:
            pass
    return out


def _files(x, home: str, deep=0) -> list:
    """the addresses of the files, wherever the Space put them"""
    if deep > 7 or x is None:
        return []
    if isinstance(x, str):
        return [x] if re.match(r"https?://", x) else _wrapped(x)
    if isinstance(x, list):
        return [u for y in x for u in _files(y, home, deep + 1)]
    if isinstance(x, dict):
        if isinstance(x.get("url"), str) and x["url"].startswith("http"):
            return [x["url"]]
        if isinstance(x.get("path"), str) and x["path"]:
            return [x["path"] if x["path"].startswith("http") else f"{home}/gradio_api/file={x['path']}"]
        return [u for y in x.values() for u in _files(y, home, deep + 1)]
    return []


def lend(home: str, data: bytes, name="photo.jpg") -> str:
    """a file is given to a Space -> its place there"""
    try:
        r = httpx.post(home.rstrip("/") + "/gradio_api/upload", files={"files": (name, data)}, timeout=90)
        if r.status_code != 200:
            raise _said(r.text[:200], r.status_code)
        p = r.json()[0]
        assert isinstance(p, str) and p
        return p
    except httpx.HTTPError as e:
        raise Off(type(e).__name__)
    except (ValueError, KeyError, IndexError, TypeError, AssertionError):
        raise Off("the Space took no file")


# ------------------------------------------------------------------ what is asked is laid on what a tool takes
WORDS = r"^(?:text_?)?(?:prompt|caption|description|tags?|style|input_?text|text|query|song_?description|instruction|edit_?prompt|positive_?prompt|user_?prompt)$"
IS = {
    "picture": (r"image|picture|photo|draw|generat|infer|text.?to.?image|txt2img", r"edit|remove|background|upscale|video|caption|describe|examples?|random|lora|enhance|music|audio|song|speech"),
    "edit": (r"edit|infer|image|instruct", r"video|upscale|caption|describe|examples?|random|lora_|gallery|angle"),
    "music": (r"music|song|audio|generat|text2music|infer|compose", r"video|image|picture|transcri|separat|train|lora|load|example|sample|random|caption|retake|repaint|extend|understand|lyrics?_|score"),
    "video": (r"video|animate|i2v|generat|image.?to.?video", r"caption|upscale|examples?|random|frame|audio"),
}


def _type(q: dict) -> str:
    t = q.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), "")
    if not t:
        for k in ("anyOf", "oneOf", "allOf"):
            for x in q.get(k) or []:
                if isinstance(x, dict) and x.get("type") not in (None, "null"):
                    return x["type"]
    return t or ("string" if q.get("enum") else "")


def _choices(q: dict) -> list:
    if q.get("enum"):
        return q["enum"]
    for k in ("anyOf", "oneOf"):
        for x in q.get(k) or []:
            if isinstance(x, dict) and x.get("enum"):
                return x["enum"]
    return []


def _pictures(q: dict, n: str) -> bool:
    """does this one take a picture?"""
    s = json.dumps(q).lower()
    return q.get("_part") in ("image", "gallery", "imageeditor") or bool(re.search(r"image|img|photo|picture", n, re.I)) and _type(q) in ("string", "object", "array", "") and ("gradio file input" in s or "filedata" in s or "http" in s or "path" in s or "url" in s)


def _shape(opts: list, w: int, h: int):
    """the choice that is nearest to the wanted form: «768x1344 ( 9:16 )», «9:16», «Portrait»"""
    best, near = None, 9.0
    for o in opts:
        m = re.search(r"(\d+(?:\.\d+)?)\s*[x×*:/]\s*(\d+(?:\.\d+)?)", str(o))
        if m:
            a, b = float(m[1]), float(m[2])
        elif re.search(r"portrait|vertical|tall", str(o), re.I):
            a, b = 9, 16
        elif re.search(r"landscape|horizontal|wide", str(o), re.I):
            a, b = 16, 9
        elif re.search(r"square", str(o), re.I):
            a, b = 1, 1
        else:
            continue
        d = abs(a / max(b, .01) - w / h)
        if d < near - 1e-6:
            best, near = o, d
    return best if near < .5 else None


def _num(q: dict, v: float):
    """a number inside what the tool allows"""
    lo, hi, step = (q.get(k) for k in ("minimum", "maximum", "multipleOf"))
    if hi is not None:
        v = min(v, float(hi))
    if lo is not None:
        v = max(v, float(lo))
    if step:
        v = float(step) * round(v / float(step))
    return int(round(v)) if _type(q) == "integer" or float(v).is_integer() else float(v)


def fill(tool: dict, ask: dict, own=None):
    """a tool's schema + what is wanted {"kind","words","lyrics","w","h","secs","seed","image": place in the Space or address} -> its arguments, or None when it isn't for this.
    own: what the list says for this Space by name"""
    ps = (tool.get("schema") or {}).get("properties") or {}
    need = set((tool.get("schema") or {}).get("required") or [])
    own, out, said, shown = own or {}, {}, False, False
    plain = [n for n, q in ps.items() if re.search(WORDS, n, re.I) and _type(q) in ("string", "")]
    main = next((n for want in ("prompt", "caption", "description", "tags", "instruction") for n in plain if want in n.lower()), plain[0] if plain else None)
    for n, q in ps.items():
        low, t, opts = n.lower(), _type(q), _choices(q)
        if n == main:
            out[n], said = ask["words"], True
        elif _pictures(q, n):
            if not ask.get("image") or shown:
                if n in need and not shown and ask["kind"] in ("edit", "video"):
                    return None
                if "default" in q:
                    out[n] = q["default"]
                elif n in need:
                    if t == "array" or q.get("_part") == "gallery":
                        out[n] = []
                    elif not ask.get("image"):
                        return None
                    else:
                        out[n] = None
                continue
            shown = True
            one = ask["image"]
            if tool.get("order") is not None:                       # Gradio's own form
                f = {"path": one, "meta": {"_type": "gradio.FileData"}}
                out[n] = [{"image": f, "caption": None}] if q.get("_part") == "gallery" else {"background": f, "layers": [], "composite": None} if q.get("_part") == "imageeditor" else f
            elif t == "array":
                it = q.get("items") or {}
                out[n] = [{"image": one}] if "image" in (it.get("properties") or {}) else [one]
            else:
                out[n] = one
        elif low in own:
            out[n] = own[low] if not opts or own[low] in opts else q.get("default", opts[0])
        elif re.search(r"lyric", low) and t in ("string", ""):
            out[n] = ask.get("lyrics") or q.get("default") or "[Instrumental]"
            if not ask.get("lyrics"):
                out[n] = "[Instrumental]"
        elif re.search(r"instrumental", low) and t == "boolean":
            out[n] = not ask.get("lyrics")
        elif re.search(r"randomi[sz]e|random_seed", low) and t == "boolean":
            out[n] = False
        elif re.fullmatch(r"(?:manual_)?seeds?", low) and t in ("integer", "number"):
            out[n] = _num(q, ask.get("seed") or 0)
        elif opts and re.search(r"ratio|resol|size|aspect|orient|shape", low) and ask.get("w"):
            v = _shape(opts, ask["w"], ask["h"])
            if v is not None:
                out[n] = v
            elif n in need:
                out[n] = q.get("default", opts[0])
        elif low in ("width", "w", "image_width") and t in ("integer", "number") and ask.get("w"):
            out[n] = _num(q, ask["w"])
        elif low in ("height", "h", "image_height") and t in ("integer", "number") and ask.get("h"):
            out[n] = _num(q, ask["h"])
        elif re.search(r"duration|audio_length|seconds|secs|length_s", low) and t in ("integer", "number") and ask.get("secs"):
            out[n] = _num(q, ask["secs"])
        elif "default" in q:
            out[n] = q["default"]
        elif n in need or tool.get("order") is not None:
            if opts:
                out[n] = opts[0]
            elif t == "boolean":
                out[n] = False
            elif t in ("integer", "number"):
                out[n] = _num(q, float(q.get("minimum") or 1))
            elif t == "string":
                out[n] = ""
            elif t == "array":
                out[n] = []
            else:
                out[n] = None
    if not said or ask["kind"] in ("edit", "video") and not shown:
        return None
    return out


def choose(tools: list, kind: str) -> list:
    """the tools of a server that may do this kind of work, the likeliest first"""
    yes, no = IS[kind]
    out = []
    for t in tools:
        n, about = t["name"].lower(), t.get("about", "").lower()
        ps = (t.get("schema") or {}).get("properties") or {}
        s = 3 * bool(re.search(yes, n)) + bool(re.search(yes, about)) - 6 * bool(re.search(no, re.sub(r"^gr\d+_\w*?image_edit", "", n) if kind == "edit" else n)) - (len(ps) == 0) * 9
        s += 2 * any(re.search(WORDS, p, re.I) for p in ps)
        if t.get("back"):                                            # Gradio says what comes out
            want = {"picture": ("image", "gallery", "imageslider"), "edit": ("image", "gallery", "imageslider"), "music": ("audio", "file"), "video": ("video",)}[kind]
            s += 4 if any(b in want for b in t["back"]) else 0 if kind == "music" and "base64" in about else -6
        if kind in ("edit", "video"):
            s += 3 if any(_pictures(q, p) for p, q in ps.items()) else -9
        elif any(_pictures(q, p) and p in ((t.get("schema") or {}).get("required") or []) for p, q in ps.items()):
            s -= 6
        if s > 0:
            out.append((s, t))
    return [t for _, t in sorted(out, key=lambda x: -x[0])][:3]


# ------------------------------------------------------------------ asking
def home_of(space: str) -> str:
    """owner/name -> the house of the Space"""
    if not re.fullmatch(r"[\w.-]{1,96}/[\w.-]{1,96}", space):
        raise ValueError("a Space is owner/name")
    return "https://" + re.sub(r"[^a-z0-9]+", "-", space.lower()).strip("-") + ".hf.space"


def mine() -> list:
    """the servers that the owner added: [{"url" or "space", "name", "kinds": [...]}]"""
    try:
        l = json.loads(MINE.read_text(encoding="utf-8"))
        return [x for x in l if isinstance(x, dict) and (x.get("url") or x.get("space"))][:20]
    except (OSError, ValueError):
        return []


def _keep(l: list):
    MINE.parent.mkdir(parents=True, exist_ok=True)
    MINE.write_text(json.dumps(l, ensure_ascii=False), encoding="utf-8")


def add(where: str) -> dict:
    """the owner gives a Space (owner/name, or its page) or the https address of an MCP server: it is opened, its tools are read, and what it can make is kept"""
    w = where.strip().strip("«»\"' ")
    m = re.match(r"https://(?:www\.)?(?:huggingface\.co|hf\.co)/spaces/([\w.-]+/[\w.-]+)", w)
    x = {"space": m[1]} if m else {"space": w} if re.fullmatch(r"[\w.-]+/[\w.-]+", w) else {"url": public(w)}
    tools = _look(x)
    kinds = [k for k in KINDS if any(fill(t, _ask(k, "test", image="x")) is not None for t in choose(tools, k))]
    if not kinds:
        raise Off("none of its tools makes a picture, music or a video")
    x.update(name=(x.get("space") or urlsplit(x["url"]).hostname).split("/")[-1][:40], kinds=kinds, tools=len(tools))
    with _lock:
        _keep([x] + [y for y in mine() if (y.get("space"), y.get("url")) != (x.get("space"), x.get("url"))])
    return x


def drop(name: str) -> bool:
    with _lock:
        l = mine()
        k = [y for y in l if y.get("name") != name]
        _keep(k)
        return len(k) < len(l)


def _look(x: dict) -> list:
    last = Off("no answer")
    for way in _ways(x, True):
        try:
            with way[1]() as m:
                l = m.tools()
                if l:
                    return l
        except (Off, ValueError) as e:
            last = e if isinstance(e, Off) else Off(str(e))
    raise last


def _ways(x: dict, own: bool) -> list:
    """how this maker is reached: [(name of the way, what opens it)]"""
    if x.get("url"):
        return [("mcp", lambda: MCP(x["url"]))]
    h = x.get("home") or home_of(x["space"])
    l = [("mcp", lambda: MCP(h + "/gradio_api/mcp/")), ("gradio", lambda: Gradio(h))]
    if own and TOKEN():
        hub = x.get("hub") or LIST["hub"]
        l.insert(0, ("hub", lambda: MCP(f"{hub}?gradio={quote(x['space'], safe='/')}", TOKEN())))
    return l


def _ask(kind, words, ratio="", secs=0, lyrics="", seed=None, image=None) -> dict:
    w, h = SIZES.get(ratio, (0, 0))
    return {"kind": kind, "words": words, "w": w, "h": h, "secs": secs, "lyrics": lyrics, "seed": int(seed or 0) % (1 << 31), "image": image}


def makers(kind: str, own=True) -> list:
    """who can be asked for this now, best first"""
    l = ([x for x in mine() if kind in x.get("kinds", ())] if own else []) + LIST[kind]
    now = time.time()
    return [x for x in l if _rest.get(who(x), (0, ""))[0] < now]


who = lambda x: x.get("space") or x.get("url")                                            # noqa: E731


def make(kind: str, words: str, ratio="", secs=0, lyrics="", seed=None, image=None, own=True, on=lambda t: None, most=0.0) -> tuple:
    """words (English) -> (the file, who made it). Off when nobody can now. image: the picture that is changed or that starts to move. most: seconds for all of it"""
    import media
    end, last = time.time() + (most or 420), Off("nobody can now")
    for x in makers(kind, own):
        if time.time() > end - 15:
            break
        ways = _ways(x, own)
        ways.sort(key=lambda w: w[0] != _good.get((who(x), kind)))
        on(x.get("name") or "MCP")
        failed = used = None
        for name, opens in ways:
            if time.time() > end - 10:
                break
            try:
                with opens() as m:
                    tools = choose(m.tools(), kind)
                    ask, tried = _ask(kind, words, ratio, secs, lyrics, seed), 0
                    for t in tools:
                        if image is not None and ask["image"] is None:
                            h = x.get("home") or (home_of(x["space"]) if x.get("space") else m.home)
                            p = lend(h, image)
                            ask["image"] = p if name == "gradio" else f"{h}/gradio_api/file={p}"
                        a = fill(t, ask, {k.lower(): v for k, v in (x.get("set") or {}).items()})
                        if a is None:
                            continue
                        tried += 1
                        got = m.call(t["name"], a, t["order"]) if name == "gradio" else m.call(t["name"], a)
                        for g in got:
                            try:
                                b = g if isinstance(g, bytes) else _get(g, x.get("home") or (home_of(x["space"]) if x.get("space") else m.home))
                                if len(b) > MOST:
                                    raise Off("too big")
                                if len(b) > 2000 and media.sniff(b[:16]) in GROUP[kind]:
                                    _good[(who(x), kind)] = name
                                    _rest.pop(who(x), None)
                                    return b, x.get("name") or who(x)
                                failed = Off("what came isn't a file of this kind")
                            except (Off, ValueError) as e:
                                failed = e
                        break
                    if not tried:
                        failed = Off("no tool for this")
            except Used as e:
                used = e
            except (Off, ValueError) as e:
                failed = e
        last = used or failed or last
        # used up: until the share is back. Asleep, broken, changed: an hour, then it is asked again
        _rest[who(x)] = (time.time() + (min(used.secs, 86400) if used else 1800), str(last)[:120])
        print("mcp:", who(x), kind, type(last).__name__, str(last)[:160], flush=True)
    raise last if isinstance(last, Off) else Off(str(last))


def state() -> list:
    """for the owner's page: every maker, what it makes, does it rest"""
    now, out = time.time(), {}
    for k in KINDS:
        for x in [y for y in mine() if k in y.get("kinds", ())] + LIST[k]:
            q = out.setdefault(who(x), {"name": x.get("name") or who(x), "at": who(x), "kinds": [], "own": x in mine(), "rest": 0, "way": ""})
            if k not in q["kinds"]:
                q["kinds"].append(k)
            until, why = _rest.get(who(x), (0, ""))
            q["rest"] = max(q["rest"], int(max(0, until - now)))
            q["why"] = why if until > now else ""
            q["way"] = _good.get((who(x), k), q["way"])
    return list(out.values())
