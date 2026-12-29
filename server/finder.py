"""🔎 4.3 «زيد تصويرة متاع ...»: looks for a free photo or video in the open libraries (Openverse, Wikimedia Commons; no key,
no account), lets the quick agent choose by looking, and gives it to the studio with its author and licence.
The phone asks the same libraries by itself first (js/finder.js); this is for when they don't answer it: hosting addresses are shared, so
the libraries often say "too many requests" here. Only licences that allow using and changing it are asked for, and files come only from the libraries' own hosts."""
import base64
import html
import json
import re
import tempfile
import time
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import httpx

import media

UA = {"User-Agent": "media-finder/1.0"}
HOSTS = ("api.openverse.org", "commons.wikimedia.org", "upload.wikimedia.org")
OPENVERSE, COMMONS = "https://api.openverse.org/v1", "https://commons.wikimedia.org/w/api.php"
MOST = 60_000_000
FREE = re.compile(r"^(cc0|pdm|public domain|pd|cc by|by|cc-by|by-sa)", re.I)


def _only(request):
    if request.url.scheme != "https" or request.url.host not in HOSTS:
        raise httpx.RequestError("host not allowed: " + str(request.url.host))


def client():
    return httpx.Client(headers=UA, timeout=20, follow_redirects=True, event_hooks={"request": [_only]})


def _load(c, url, most=MOST, params=None) -> bytes:
    with c.stream("GET", url, params=params) as r:
        r.raise_for_status()
        out = bytearray()
        for b in r.iter_bytes():
            out += b
            if len(out) > most:
                raise ValueError("too big")
        return bytes(out)


def _text(v):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", str(v or "")))).strip()[:120]


def openverse(c, q, free=False) -> list:                     # free: only what asks for no credit
    r = c.get(f"{OPENVERSE}/images/", params={"q": q, "page_size": 12, **({"license": "cc0,pdm"} if free else {"license_type": "commercial,modification"}), "mature": "false"})
    r.raise_for_status()
    return [{"id": "ov:" + x["id"], "title": _text(x.get("title")), "by": _text(x.get("creator")), "license": f"{x.get('license', '')} {x.get('license_version') or ''}".strip().upper(),
             "page": str(x.get("foreign_landing_url") or "")[:300], "small": f"{OPENVERSE}/images/{x['id']}/thumb/", "file": f"{OPENVERSE}/images/{x['id']}/thumb/",
             "params": {"full_size": "true", "compressed": "false"}} for x in r.json().get("results", []) if re.fullmatch(r"[0-9a-f-]{36}", x.get("id", ""))]


def commons(c, q, video) -> list:
    prop, p = ("videoinfo", "vi") if video else ("imageinfo", "ii")
    ask = lambda: c.get(COMMONS, params={"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 16, "gsrsearch": f"filetype:{'video' if video else 'bitmap'} {q}",
                               "prop": prop, p + "prop": "url|size|mime|extmetadata" + ("|derivatives" if video else ""), p + "urlwidth": 1280})      # one of the sizes they keep ready
    r = ask()
    if r.status_code == 429 and (r.headers.get("retry-after") or "").isdigit() and int(r.headers["retry-after"]) <= 8:     # they say how long to wait: once
        time.sleep(int(r.headers["retry-after"]) + .5)
        r = ask()
    r.raise_for_status()
    if r.json().get("error"):                                              # «too busy» comes as a good answer: it isn't «nothing found»
        raise RuntimeError("commons: " + str(r.json()["error"].get("code"))[:40])
    out = []
    for x in sorted((r.json().get("query") or {}).get("pages", {}).values(), key=lambda v: v.get("index", 99)):
        i = (x.get(prop) or [{}])[0]
        m = {k: (v or {}).get("value") for k, v in (i.get("extmetadata") or {}).items()}
        lic, url = _text(m.get("LicenseShortName")), i.get("url", "")
        if not FREE.match(lic) or not url.startswith("https://upload.wikimedia.org/"):
            continue
        if video:
            if not 1 <= float(i.get("duration") or 0) <= 180:
                continue
            d = sorted((v for v in i.get("derivatives", []) if str(v.get("src", "")).startswith("https://upload.wikimedia.org/") and 360 <= int(v.get("height") or 0) <= 1100 and "video" in v.get("type", "")),
                       key=lambda v: abs(int(v["height"]) - 720))
            url = d[0]["src"] if d else url
        out.append({"id": f"cm:{x.get('pageid')}", "title": _text(x.get("title", "")[5:]), "by": _text(m.get("Artist")), "license": lic, "page": str(i.get("descriptionurl") or "")[:300],
                    "small": (i.get("thumburl") or "").replace("/1280px-", "/500px-"), "file": url if video else i.get("thumburl") or url, "params": None})
    return out


def choose(c, got, q, gem, want=""):
    """The quick agent looks at small pictures of up to 6 and says which one it is; without it, the library's own first."""
    pics = []
    for x in got[:12 if want else 6]:
        try:
            b = _load(c, x["small"], 3_000_000) if x["small"] else b""
            if b[:3] == b"\xff\xd8\xff" or b[:4] == b"\x89PNG":
                pics.append((x, b))
        except Exception:  # noqa: BLE001
            continue
    if want and pics:                                      # 9.7 for a film: only a photograph that does show the scene (eye.py); a title says little
        import eye
        try:
            f = eye.fit([b for _, b in pics], want)
        except Exception as e:  # noqa: BLE001
            print("eye:", str(e)[:120], flush=True)
        else:
            ok = sorted((n for n in range(len(pics)) if eye.good(f[n])), key=lambda n: -f[n][0])
            return pics[ok[0]][0] if ok else None
    if want and not pics:
        return None
    if len(pics) < 2 or not gem:
        return pics[0][0] if pics else got[0]
    parts = [{"inline_data": {"mime_type": "image/png" if b[:1] == b"\x89" else "image/jpeg", "data": base64.b64encode(b).decode()}} for _, b in pics]
    d = gem(parts + [{"text": f"photo picker: {len(pics)} pictures, numbered from 0 in order. Which one shows «{q}» best, clear, good looking, with no text or watermark? Answer JSON {{\"best\": number}}"}], 60)
    n = (d or {}).get("best")
    return pics[n][0] if isinstance(n, int) and 0 <= n < len(pics) else pics[0][0]


SAID = {}


def english(q: str, gem=None) -> str:
    """5.8 what the person typed, in the words that the libraries know ("" when nobody can translate it)"""
    q = re.sub(r"\s+", " ", re.sub(r"[^\w '-]", " ", q)).strip()[:60]
    if not re.search(r"[^\x00-\x7f]", q):
        return q
    if q not in SAID and gem:
        d = gem([{"text": f"Translate for a photo search. «{q}» was typed in Tunisian Arabic (or French). What would the photo show? 1 to 3 plain English words, a thing or a place. Answer JSON {{\"q\": \"...\"}}"}], 40)
        e = re.sub(r"[^A-Za-z0-9 '-]", "", str((d or {}).get("q") or "")).strip()[:48]
        if e:
            if len(SAID) > 500:
                SAID.clear()
            SAID[q] = e
    return SAID.get(q, "")


def find(what: str, q: str, skip: list, gem=None, want=""):
    """(bytes, mime, about) or None when nothing free was found"""
    with client() as c:
        got, why = [], None
        ways = [lambda: commons(c, q, True)] if what == "video" else [lambda: commons(c, q, False), lambda: openverse(c, q)]
        for f in ways[::-1] if want else ways:
            try:
                got = [x for x in f() if x["id"] not in skip]
            except Exception as e:  # noqa: BLE001
                why = e
            if got and want:
                x = choose(c, got, q, None, want)
                got = [x] if x else []
            if got:
                break
        if not got:
            if why:
                raise RuntimeError(type(why).__name__)
            return None
        first = got[0] if want else choose(c, got, q, gem)
        for x in [first] + [g for g in got if g is not first][:3]:
            try:
                data = _load(c, x["file"], params=x["params"])
                about = {k: x[k] for k in ("id", "title", "by", "license", "page")}
                if what != "video":
                    if data[:3] == b"\xff\xd8\xff" or data[:4] == b"\x89PNG" or data[8:12] == b"WEBP":
                        return data, "image/png" if data[:1] == b"\x89" else "image/webp" if data[8:12] == b"WEBP" else "image/jpeg", about
                    continue
                with tempfile.TemporaryDirectory() as t:                   # 12 s at most, in the format every phone plays
                    a, b = Path(t) / "in", Path(t) / "out.mp4"
                    a.write_bytes(data)
                    media.run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-t", "12", "-vf", "scale='min(1280,iw)':-2,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                                    "-c:a", "aac", "-movflags", "+faststart", str(b)], check=True, timeout=120)
                    return b.read_bytes(), "video/mp4", about
            except Exception:  # noqa: BLE001
                continue
    return None


# ------------------------------------------------------------------ 6.9 what a link gives
SHUT = re.compile(r"(^|\.)(youtube\.com|youtu\.be|youtube-nocookie\.com|tiktok\.com|instagram\.com|facebook\.com|fb\.watch|fbcdn\.net|cdninstagram\.com|googlevideo\.com|tiktokcdn[\w-]*\.com|twitter\.com|x\.com|snapchat\.com|netflix\.com|spotify\.com)$", re.I)
HEAD = [(b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG", "image/png"), (b"GIF8", "image/gif"), (b"\x1a\x45\xdf\xa3", "video/webm"), (b"ID3", "audio/mpeg"), (b"\xff\xfb", "audio/mpeg"), (b"\xff\xf3", "audio/mpeg"), (b"OggS", "audio/ogg")]


def kind(b: bytes) -> str:
    """What the file really is, by its first bytes: never by its name or by what the site says."""
    if b[4:8] == b"ftyp":
        return "image/avif" if b[8:12] in (b"avif", b"heic") else "audio/mp4" if b[8:11] == b"M4A" else "video/mp4"
    if b[:4] == b"RIFF":
        return {b"WEBP": "image/webp", b"WAVE": "audio/wav"}.get(b[8:12], "")
    return next((m for h, m in HEAD if b.startswith(h)), "")


def take(url: str):
    """The picture, video or sound that an address of the owner's gives: the file itself, or the main one of a page. (bytes, mime, about), None when there is
    nothing of the kind. PermissionError: a site that doesn't let its files be taken. Only the open internet, never something inside this server's network."""
    import surf
    import way
    if SHUT.search(urlsplit(url.strip()).hostname or ""):
        raise PermissionError(url[:80])
    url = surf.address(url)

    def only(r):
        if SHUT.search(r.url.host or ""):
            raise PermissionError(r.url.host)
        if r.url.scheme not in ("http", "https") or not surf.public(r.url.host):
            raise httpx.RequestError("host not allowed")
    page = url
    with httpx.Client(headers=UA, timeout=25, follow_redirects=True, event_hooks={"request": [only]}, proxy=way.out(), trust_env=False) as c:
        for again in (True, False):
            b = _load(c, url)
            m = kind(b)
            if m and m != "image/avif":
                name = re.sub(r"\.\w{2,5}$", "", unquote(urlsplit(url).path.rsplit("/", 1)[-1])).replace("_", " ").replace("-", " ").strip()
                return b, m, {"id": "", "title": _text(name)[:60] or urlsplit(url).hostname, "by": urlsplit(page).hostname, "license": "", "page": page[:300]}
            t = b[:600_000].decode("utf-8", "replace")
            tag = lambda p: next((x for x in re.findall(r"<meta\b[^>]*>", t, re.I) if re.search(rf"[\"']{p}[\"']", x, re.I)), "")
            found = [html.unescape(x[1]) for x in (re.search(r"content\s*=\s*[\"']([^\"']+)", tag(p) or "", re.I) for p in ("og:video:secure_url", "og:video:url", "og:video")) if x]
            found += [html.unescape(x) for x in re.findall(r"<(?:video|source)\b[^>]*?\bsrc\s*=\s*[\"']([^\"']+\.(?:mp4|webm)[^\"']*)", t, re.I)[:1]]
            found += [html.unescape(x[1]) for x in (re.search(r"content\s*=\s*[\"']([^\"']+)", tag(p) or "", re.I) for p in ("og:image:secure_url", "og:image", "twitter:image")) if x]
            if not again or not found:
                return None
            url = surf.address(urljoin(url, found[0]))
    return None


def header(about: dict) -> str:
    return base64.b64encode(json.dumps(about, ensure_ascii=False).encode()).decode()
