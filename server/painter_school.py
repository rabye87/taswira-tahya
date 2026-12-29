"""🏛️ 9.5 the painter goes out by itself, looks at good work and learns from it, in places that are open to everybody:

  pictures  Art Institute of Chicago, Cleveland Museum of Art, The Met: only works that the museum itself marks CC0 / public domain,
            through the interfaces that they offer for programs, one question a second at most (api.artic.edu/docs, openaccess-api.clevelandart.org, metmuseum.github.io)
  films     Wikimedia Commons (free licences only, the way finder.py asks it) and the NASA library (images.nasa.gov)

What stays of a picture: its colours (counted), how rough it is, and a few words on its line, light and page (painter_film.learn_look). What stays of a film: numbers,
how long its shots are, how the camera moves in each and how strongly, and how much moves in front of it. Neither the picture nor the film is kept, nothing of them is drawn again, and
where it was learned is written beside it. Pinterest isn't here: its rules forbid it to programs, whoever asks."""
import io
import random
import re
import tempfile
import time
from pathlib import Path

import httpx

UA = {"User-Agent": "taswira-painter/1.0", "AIC-User-Agent": "taswira-painter/1.0"}
HOSTS = ("api.artic.edu", "www.artic.edu", "openaccess-api.clevelandart.org", "openaccess-cdn.clevelandart.org", "collectionapi.metmuseum.org", "images.metmuseum.org", "images-api.nasa.gov", "images-assets.nasa.gov")
MOST_STYLES, MOST_FILMS, PICS_DAY, FILMS_DAY = 60, 40, 8, 3
FLAT = re.compile(r"paint|print|drawing|watercolou?r|poster|textile|tapestr|woodblock|lithograph|manuscript|illustrat|miniature|screen|scroll|book|mosaic|stained|pastel|gouache", re.I)
# what it goes to see: (words for the museum, what such a style is good for)
SEE = [("japanese woodblock landscape", "sea mountain rain boat"), ("Hiroshige", "road rain snow bridge night"), ("Hokusai", "sea wave mountain bird"), ("lithograph poster", "city cafe dance car"), ("art nouveau", "flower woman tea"),
       ("persian miniature", "garden horse camel palace"), ("indian painting garden", "garden animal bird"), ("islamic manuscript", "desert camel palace night"), ("orientalist desert", "desert camel dune tent"), ("impressionist sea", "sea boat sunset beach"),
       ("night landscape painting", "night moon lighthouse sea"), ("sunset landscape", "sunset field tree"), ("storm at sea painting", "storm sea boat lighthouse"), ("still life fruit", "table fruit coffee food"), ("coffee house", "coffee cafe street"), ("moon", "moon night space rocket"),
       ("winter landscape", "snow mountain house"), ("botanical illustration", "flower tree plant butterfly"), ("bird print", "bird tree sky"), ("horses painting", "horse animal desert"), ("harbor", "boat harbor city sea"), ("city street painting", "city street car people"),
       ("abstract composition", "music space city"), ("textile pattern", "carpet house dance"), ("stained glass design", "light garden bird"), ("watercolor landscape", "mountain field river"), ("paper collage", "city music toy"), ("fan design", "bird flower"), ("wallpaper design", "garden bird flower"), ("comet stars", "stars rocket space night")]
WATCH = ["animated short film", "Blender open movie", "animated cartoon", "animation walking character", "motion graphics", "stop motion", "drone landscape", "aerial view coast", "time lapse city night", "horse galloping", "sailing boat sea", "steam train", "waves lighthouse", "desert dunes", "birds flying"]
SPACE = ["earth from space", "rocket launch", "moon flyover", "nebula zoom", "mars flyover", "aurora"]
_at = {}


def _wait(host):                                                              # what the museums ask for: one at a time, a second between two
    w = _at.get(host, 0) + 1.1 - time.time()
    if w > 0:
        time.sleep(w)
    _at[host] = time.time()


def _only(r):
    if r.url.scheme != "https" or r.url.host not in HOSTS:
        raise httpx.RequestError("host not allowed: " + str(r.url.host))
    _wait(r.url.host)


def client():
    return httpx.Client(headers=UA, timeout=25, follow_redirects=True, event_hooks={"request": [_only]})


def _json(c, url, params=None):
    r = c.get(url, params=params)
    r.raise_for_status()
    return r.json()


def _bytes(c, url, most) -> bytes:
    with c.stream("GET", url) as r:
        r.raise_for_status()
        out = bytearray()
        for b in r.iter_bytes():
            out += b
            if len(out) > most:
                raise ValueError("too big")
        return bytes(out)


_t = lambda v, n=90: re.sub(r"[\s\x00-\x1f<>`{}\[\]]+", " ", str(v or "")).strip()[:n]  # noqa: E731  a title is somebody else's text: only shown, never asked with


def chicago(c, q) -> list:
    a = _json(c, "https://api.artic.edu/api/v1/artworks/search", {"q": q, "query[term][is_public_domain]": "true", "fields": "id,title,artist_title,image_id,is_public_domain,artwork_type_title", "limit": 30, "page": random.randint(1, 3)})
    return [{"title": _t(x.get("title")), "by": _t(x.get("artist_title"), 60), "where": "Art Institute of Chicago", "license": "CC0", "page": f"https://www.artic.edu/artworks/{int(x['id'])}", "file": f"https://www.artic.edu/iiif/2/{x['image_id']}/full/843,/0/default.jpg"}
            for x in a.get("data") or [] if x.get("is_public_domain") is True and re.fullmatch(r"[0-9a-f-]{36}", str(x.get("image_id"))) and FLAT.search(str(x.get("artwork_type_title")))]


def cleveland(c, q) -> list:
    a = _json(c, "https://openaccess-api.clevelandart.org/api/artworks/", {"q": q, "cc0": 1, "has_image": 1, "limit": 40})
    out = []
    for x in a.get("data") or []:
        url = str(((x.get("images") or {}).get("web") or {}).get("url") or "")
        if x.get("share_license_status") == "CC0" and url.startswith("https://openaccess-cdn.clevelandart.org/") and FLAT.search(f"{x.get('type')} {x.get('technique')}"):
            out.append({"title": _t(x.get("title")), "by": _t(((x.get("creators") or [{}])[0] or {}).get("description"), 60), "where": "Cleveland Museum of Art", "license": "CC0", "page": _t(x.get("url"), 200), "file": url})
    return out


def met(c, q) -> list:
    ids = _json(c, "https://collectionapi.metmuseum.org/public/collection/v1.1/search", {"q": q, "hasImages": "true", "limit": 60}).get("objectIDs") or []
    out = []
    for i in random.sample(ids, min(5, len(ids))):
        x = _json(c, f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{int(i)}")
        url = str(x.get("primaryImageSmall") or "")
        if x.get("isPublicDomain") is True and url.startswith("https://images.metmuseum.org/") and FLAT.search(f"{x.get('classification')} {x.get('objectName')} {x.get('medium')}"):
            out.append({"title": _t(x.get("title")), "by": _t(x.get("artistDisplayName"), 60), "where": "The Met", "license": "CC0", "page": _t(x.get("objectURL"), 200), "file": url})
            break
    return out


MUSEUMS = [chicago, cleveland, met]


def _far(a, b) -> float:
    """how different two sets of colours are, dark to light"""
    import numpy as np
    f = lambda l: np.array([[int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in l], float)  # noqa: E731
    a, b = f(a), f(b)
    pick = lambda q: q[np.linspace(0, len(q) - 1, 3).round().astype(int)]  # noqa: E731
    return float(np.abs(pick(a) - pick(b)).mean())


def alive(jpg: bytes) -> bool:
    """a picture that has a style to learn: not a small thing on a grey wall, not an empty sheet"""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(io.BytesIO(jpg), formats=("JPEG", "PNG")).convert("RGB").resize((64, 64)), np.float32)
    edge = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    return float(edge.std(0).mean()) > 9 and float(a.std((0, 1)).mean()) > 26


def picture(d, learn, c=None, q=None) -> dict | None:
    """One open picture is looked at -> the style that was learned (not yet kept), or None. learn(jpg) -> a style"""
    seen, own = set(d.get("seen") or []), c is None
    c = c or client()
    try:
        for q, good in ([q] if q else random.sample(SEE, 3)):
            for m in random.sample(MUSEUMS, len(MUSEUMS)):
                try:
                    l = [x for x in m(c, q) if x["page"] not in seen]
                except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
                    print("[school]", m.__name__, type(e).__name__, str(e)[:100], flush=True)
                    continue
                for x in random.sample(l, min(2, len(l))):
                    seen.add(x["page"])
                    d["seen"] = ((d.get("seen") or []) + [x["page"]])[-400:]
                    try:
                        b = _bytes(c, x["file"], 5_000_000)
                        if not alive(b):
                            continue
                        s = learn(b)
                    except (httpx.HTTPError, ValueError, OSError):
                        continue
                    if any(s["base"] == o["base"] and _far(s["cols"], o["cols"]) < 20 for o in d.get("styles") or []):
                        continue                                              # it can that already
                    return {**s, "good": good, "from": {k: x[k] for k in ("title", "by", "where", "license", "page")}}
        return None
    finally:
        if own:
            c.close()


# ------------------------------------------------------------------ films: what the camera does
def measure(path, secs=75.0, fps=10.0) -> list:
    """A film -> its shots: [{"d": seconds, "cam": how the camera moves, "by": how strongly (1 = as the painter's own), "life": how much moves in front of it, page widths a second}]"""
    import cv2
    import numpy as np
    v = cv2.VideoCapture(str(path))
    try:
        r = v.get(cv2.CAP_PROP_FPS) or 25
        r = r if 5 <= r <= 130 else 25
        every, l, k = max(1, round(r / fps)), [], 0
        while len(l) < secs * fps:
            if not v.grab():
                break
            if k % every == 0:
                ok, f = v.retrieve()
                if not ok:
                    break
                l.append(cv2.cvtColor(cv2.resize(f, (256, max(96, round(256 * f.shape[0] / f.shape[1])))), cv2.COLOR_BGR2GRAY))
            k += 1
    finally:
        v.release()
    if len(l) < 12:
        return []
    dt, small = every / r, [cv2.resize(x, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32) for x in l]
    diff = np.array([np.abs(a - b).mean() for a, b in zip(small, small[1:])])
    near = np.array([np.median(np.delete(diff[max(0, i - 4):i + 5], min(i, 4))) if len(diff) > 5 else 0 for i in range(len(diff))])
    cuts = [0] + [i + 1 for i in range(len(diff)) if diff[i] > 13 and diff[i] > near[i] * 3.2] + [len(l)]
    out = []
    for a, b in zip(cuts, cuts[1:]):
        n = b - a
        if n * dt < .7:
            continue
        H, W = l[a].shape
        gap, z, x, y, jit, life = max(1, round(.3 / dt)), 0.0, 0.0, 0.0, [], []
        for i in range(a, b - gap, gap):
            p = cv2.goodFeaturesToTrack(l[i], 260, .008, 6)
            if p is None or len(p) < 14:
                continue
            q, ok, _ = cv2.calcOpticalFlowPyrLK(l[i], l[i + gap], p, None, winSize=(21, 21), maxLevel=3)
            g = ok.ravel() == 1
            if g.sum() < 14:
                continue
            p, q = p[g].reshape(-1, 2), q[g].reshape(-1, 2)
            m, _in = cv2.estimateAffinePartial2D(p, q, method=cv2.RANSAC, ransacReprojThreshold=1.2)
            if m is None:
                continue
            s = float(np.hypot(m[0, 0], m[1, 0]))
            c = m @ np.array([W / 2, H / 2, 1.0])
            dx, dy = float(c[0] - W / 2) / W, float(c[1] - H / 2) / H
            if abs(np.log(max(s, 1e-3))) > .25 or abs(dx) > .3 or abs(dy) > .3:
                continue
            z, x, y = z + float(np.log(s)), x + dx, y + dy
            jit.append((dx, dy))
            off = np.linalg.norm(q - (p @ m[:, :2].T + m[:, 2]), axis=1) / W
            life.append(float(np.percentile(off, 85)) / (gap * dt))
        if not life:
            continue
        T, moves = n * dt, {"push": z / .182, "pull": -z / .215, "right": -x / .20, "left": x / .20, "rise": y / .15, "drop": -y / .14}
        k = max(moves, key=moves.get)
        j = float(np.abs(np.diff(np.array(jit), axis=0)).mean()) if len(jit) > 3 else 0.0
        by = moves[k] * min(1.0, 3.6 / T)                                       # the strength that a shot of the painter's length would have
        cam = "shake" if j > .02 else k if by > (.12 if k in ("push", "pull") else .24) else "hold"
        by *= 1.5                                                               # what is far moves less than the camera does: tried on films whose camera was known
        out.append({"d": round(T, 1), "cam": cam, "by": round(max(.35, min(1.8, by if cam != "hold" else .8)), 2), "life": round(float(np.mean(life)), 3)})
    return out


def nasa(c, q) -> list:
    a = _json(c, "https://images-api.nasa.gov/search", {"q": q, "media_type": "video", "page_size": 30})
    out = []
    for x in random.sample(l := (a.get("collection") or {}).get("items") or [], min(3, len(l))):
        m = (x.get("data") or [{}])[0]
        i = str(m.get("nasa_id") or "")
        if not re.fullmatch(r"[\w .()-]{3,120}", i) or re.search(r"interview|briefing|conference|podcast|press", str(m.get("title")), re.I):
            continue
        l2 = [str(y.get("href") or "").replace("http://", "https://", 1) for y in (_json(c, "https://images-api.nasa.gov/asset/" + httpx.URL("/" + i).raw_path.decode()[1:]).get("collection") or {}).get("items") or []]
        f = next((u for e in ("~small.mp4", "~mobile.mp4", "~medium.mp4") for u in l2 if u.endswith(e) and u.startswith("https://images-assets.nasa.gov/")), "")
        if f:
            out.append({"title": _t(m.get("title")), "by": "NASA", "where": "NASA", "license": "NASA media", "page": "https://images.nasa.gov/details/" + httpx.URL("/" + i).raw_path.decode()[1:], "file": f})
    return out


def film(d, c=None, get=None) -> dict | None:
    """One open film is watched -> its rhythm (not yet kept), or None"""
    seen = set(d.get("seen") or [])
    own = c is None and get is None
    if get:
        l, load = get
    elif random.random() < .25:
        c = c or client()
        l, load = nasa(c, random.choice(SPACE)), lambda x: _bytes(c, x["file"], 60_000_000)
    else:
        import finder
        c = c or finder.client()
        l, load = finder.commons(c, random.choice(WATCH), True), lambda x: finder._load(c, x["file"])
        l = [{**x, "where": "Wikimedia Commons"} for x in l]
    try:
        for x in random.sample(l := [x for x in l if x["page"] not in seen], min(3, len(l))):
            d["seen"] = ((d.get("seen") or []) + [x["page"]])[-400:]
            try:
                b = load(x)
            except (httpx.HTTPError, ValueError):
                continue
            with tempfile.TemporaryDirectory() as t:
                p = Path(t) / "film"
                p.write_bytes(b)
                s = measure(p)
            s = [q for q in s if q["d"] >= .9][:40]
            if len(s) < 3 and not (s and s[0]["cam"] != "hold"):                 # somebody who stands and talks teaches nothing here
                continue
            i = 1 + max([int(q["id"][1:]) for q in d.get("films") or []] + [0])
            return {"id": f"f{i}", "shots": s, "at": int(time.time()), "from": {**{k: _t(x.get(k), 200 if k == "page" else 90) for k in ("title", "by", "where", "license")}, "page": x["page"][:300]}}
        return None
    finally:
        if own:
            c.close()


def rhythm(d, n) -> list:
    """The lengths and camera moves of n shots that follow one another in a film that it watched; the last film's isn't taken again. [] while it has seen none"""
    l = [f for f in d.get("films") or [] if len(f["shots"]) >= 1]
    last = {x.get("film") for x in d.get("drawn", [])[-3:]}
    l = [f for f in l if f["id"] not in last] or l
    if not l:
        return []
    f = random.choice(l)
    s = f["shots"]
    if len(s) < n:
        s = [q for g in random.sample(l, len(l)) for q in g["shots"]]
    if len(s) < n:
        s = s * n
    runs = [s[i:i + n] for i in range(len(s) - n + 1)]
    best = max(runs, key=lambda r: (len({q["cam"] for q in r}) + .5 * len({round(q["d"]) for q in r}) - 2 * all(q["cam"] == "hold" for q in r), random.random()))      # what changes from shot to shot teaches more
    return [{**q, "of": f["id"], "secs": round(max(2.0, min(5.5, q["d"])), 1)} for q in best]


def fits(style, words) -> int:
    return len(set((style.get("good") or "").split()) & set(re.findall(r"[a-z]+", words.lower())))


def count(d) -> dict:
    p = [s for s in d.get("styles") or [] if s.get("from")]
    l = sorted([{"at": s.get("at", 0), "kind": "pic", "name": s["name"], "cols": s["cols"][:5], **s["from"]} for s in p] + [{"at": f["at"], "kind": "film", "name": "", "shots": len(f["shots"]), **f["from"]} for f in d.get("films") or []], key=lambda x: -x["at"])
    return {"pics": len(p), "films": len(d.get("films") or []), "shots": sum(len(f["shots"]) for f in d.get("films") or []), "last": l[:6]}
