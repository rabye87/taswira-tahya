"""✨ 10.1 «الفازات»: the moves and the effects of the big video studios, built here again from nothing, by looking at what each one does on a screen.
  fazat.fx    the effects: one small program each. The phone runs the same file (js/fazat.js), so the app shows what the server makes;
  fazat.json  the camera's ways: a few key moments each (where it stands, how it turns, its lens), the same table for the phone.
Here: a photo and how far everything in it is (alive.py, or the library's own maps) -> the camera goes through it (Deep), then an effect is laid on (Skia runs
the program on the processor). No model, no network, no key. The names are ours, and no program of anybody else is in here."""
import json
import math
import re
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = """
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1., 0.)), f.x), mix(hash(i + vec2(0., 1.)), hash(i + vec2(1., 1.)), f.x), f.y); }
float fbm(vec2 p){ float v = 0., a = .5; for (int i = 0; i < 4; i++) { v += a * noise(p); p = p * 2.03 + 17.; a *= .5; } return v / .9375; }
float odd(int i){ return mod(float(i), 2.); }
float lum(vec3 c){ return dot(c, vec3(.299, .587, .114)); }
vec2 vor(vec2 p){ vec2 n = floor(p), f = fract(p); float a = 9., b = 9., id = 0.; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) { vec2 g = vec2(float(i), float(j)), o = vec2(hash(n + g), hash(n + g + 31.)) * .8 + .1; float d = length(g + o - f); if (d < a) { b = a; a = d; id = hash(n + g + 7.); } else if (d < b) b = d; } return vec2(id, b - a); }
vec2 vorc(vec2 p){ vec2 n = floor(p), f = fract(p), c = p; float a = 9.; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) { vec2 g = vec2(float(i), float(j)), o = vec2(hash(n + g), hash(n + g + 31.)) * .8 + .1; float d = length(g + o - f); if (d < a) { a = d; c = n + g + o; } } return c; }
"""
HEAD = """uniform shader uP; uniform shader uB; uniform shader uM; uniform float t; uniform float s; uniform float k; uniform float asp; uniform vec2 R; uniform vec2 C; uniform vec4 Q; uniform vec3 c1; uniform vec3 c2; uniform vec3 c3;
const float TAU = 6.2831853;
vec3 P(vec2 u){ return uP.eval(u * R).rgb; }
vec3 B(vec2 u){ return uB.eval(u * R).rgb; }
float M(vec2 u){ if (u.x < 0. || u.x > 1. || u.y < 0. || u.y > 1.) return 0.; return uM.eval(u * R).r; }
float D(vec2 u){ return uM.eval(u * R).g; }
"""
TAIL = "\nvec4 main(vec2 p){ return vec4(clamp(fx(p / R).rgb, 0., 1.), 1.); }"


def _read() -> dict:
    out = {}
    for b in re.split(r"^//@ (?=[a-z0-9]+\|)", (HERE / "fazat.fx").read_text(encoding="utf-8"), flags=re.M)[1:]:
        head, code = b.split("\n", 1)
        i, kind, name, words, sec, need = head.split("|")
        out[i] = {"id": i, "kind": kind, "n": name, "w": words, "d": float(sec), "need": need[0] == "1", "video": "v" in need, "code": code.strip()}
    return out


FX = _read()
CAMS = json.loads((HERE / "fazat.json").read_text(encoding="utf-8"))["cams"] if (HERE / "fazat.json").is_file() else {}
_made, _lock = {}, threading.Lock()


def program(i):
    """the effect, ready to run; the same text is only read once"""
    import skia
    with _lock:
        if i not in _made:
            _made[i] = skia.RuntimeEffect.MakeForShader(HEAD + KIT + FX[i]["code"] + TAIL)
        return _made[i]


def _image(a):
    import numpy as np
    import skia
    if a.ndim == 2:
        a = np.dstack([a, a, a])
    if a.shape[2] == 3:
        a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    return skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType)


def run(i, pic, back, maps, values, size=None):
    """the program i over one picture (h x w x 3). back: what stands behind the subject; maps: how much it is the subject, how near it is"""
    import numpy as np
    import skia
    h, w = pic.shape[:2]
    W, H = size or (w, h)
    b = skia.RuntimeShaderBuilder(program(i))
    if maps is None:                                                     # nobody was cut out
        maps = np.zeros((4, 4, 3), np.uint8)
        maps[..., 1] = 128
    v = {"t": 0.0, "s": 0.0, "k": .6, "C": [.5, .5], "Q": [0.0, 0.0, 1.0, 1.0], "c1": [0.0] * 3, "c2": [0.0] * 3, "c3": [0.0] * 3, **values, "asp": H / W, "R": [float(W), float(H)]}
    for n, x in v.items():
        b.setUniform(n, [float(y) for y in x] if isinstance(x, (list, tuple)) else float(x))
    smooth, tile = skia.SamplingOptions(skia.FilterMode.kLinear), skia.TileMode.kMirror
    for n, a in (("uP", pic), ("uB", pic if back is None else back), ("uM", maps)):
        im = _image(a)
        b.setChild(n, im.makeShader(tile, tile, smooth, skia.Matrix.Scale(W / im.width(), H / im.height())))
    buf = np.zeros((H, W, 4), np.uint8)
    sf = skia.Surface(buf, colorType=skia.kRGBA_8888_ColorType)
    p = skia.Paint()
    p.setShader(b.makeShader())
    sf.getCanvas().drawPaint(p)
    return buf[..., :3]


def apply(i, pic, back=None, maps=None, t=0.0, s=0.0, k=.6, cols=("#f2b33d", "#45c4ff", "#1a2440"), box=None, size=None):
    """an effect at t (0..1) of its time, s seconds in, with the film's three colours"""
    x0, y0, x1, y1 = box or (0.0, 0.0, 1.0, 1.0)
    rgb = lambda c: [int(c[j:j + 2], 16) / 255 for j in (1, 3, 5)]  # noqa: E731
    return run(i, pic, back, maps, {"t": t, "s": s, "k": k, "C": [(x0 + x1) / 2, (y0 + y1) / 2], "Q": [x0, y0, x1, y1], "c1": rgb(cols[0]), "c2": rgb(cols[1]), "c3": rgb(cols[2])}, size)


# ------------------------------------------------------------------ who is in the picture, and what stands behind
def behind(im, mask):
    """im without its subject. On the server the small painter of alive.py fills the place; without it, the colours around grow into it, with the picture's own grain"""
    import cv2
    import numpy as np
    m = cv2.dilate((mask > .04).astype(np.uint8), np.ones((max(3, im.shape[1] // 60),) * 2, np.uint8))
    try:
        import alive
        if alive.ready():
            return alive._fill(im[:, :, ::-1].copy(), m.astype(np.float32))[:, :, ::-1]
    except Exception:  # noqa: BLE001 - the plain way follows
        pass
    a, g, l = im.astype(np.float32) * (1 - m[..., None]), (1 - m).astype(np.float32), []
    while min(g.shape) > 2:
        l.append((a, g))
        q = (max(1, (g.shape[1] + 1) // 2), max(1, (g.shape[0] + 1) // 2))
        a, g = cv2.resize(cv2.GaussianBlur(a, (0, 0), .9), q, interpolation=cv2.INTER_AREA), cv2.resize(cv2.GaussianBlur(g, (0, 0), .9), q, interpolation=cv2.INTER_AREA)
        k = np.minimum(1, g * 4)
        a, g = a / np.maximum(g, 1e-5)[..., None] * k[..., None], k
    a = a / np.maximum(g, 1e-5)[..., None]
    while l:
        b, g = l.pop()
        a = b + cv2.resize(a, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_CUBIC).reshape(b.shape) * (1 - g[..., None])
    fine = (im.astype(np.float32) - cv2.GaussianBlur(im, (0, 0), 1.2))[m == 0]            # a little of the picture's own grain, so that the place isn't smooth
    r = np.random.default_rng(3).normal(0, min(7.0, float(fine.std()) if len(fine) else 2.0), im.shape[:2])[..., None]
    f = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2)[..., None]
    return np.clip(im * (1 - f) + (a + r) * f, 0, 255).astype(np.uint8)


def box(mask):
    import numpy as np
    ys, xs = np.where(mask > .5)
    if not len(ys):
        return (0.0, 0.0, 1.0, 1.0)
    H, W = mask.shape
    return (float(xs.min() / W), float(ys.min() / H), float((xs.max() + 1) / W), float((ys.max() + 1) / H))


def stand(depth, w, h):
    """who stands out in a picture of w x h, from nothing but how near everything is -> (how much each point is the subject, a mark: under .3 it is surely one thing).
    The ground comes towards us row by row, a thing on it is nearer than its row; of the ways to cut, the one counts whose whole outline is a step in depth"""
    import cv2
    import numpy as np
    H = 480
    W = max(8, round(H * w / h))
    d = np.asarray(depth, np.float32)
    d = (d - d.min()) / max(1e-6, float(d.max() - d.min()))
    big, d = d, cv2.resize(d, (W, H), interpolation=cv2.INTER_AREA)
    g = np.percentile(d, 5, axis=1).astype(np.float32)
    g = np.maximum.accumulate(cv2.GaussianBlur(g[:, None], (1, 37), 6)[:, 0])
    for i in range(1, H):
        g[i] = min(g[i], g[i - 1] + .012)
    q, k3 = np.ones((7, 7), np.uint8), np.ones((3, 3), np.uint8)
    step, best = cv2.dilate(d, q) - cv2.erode(d, q), None
    for part in (1.0, .5, 0.0):
        r = np.clip(d - g[:, None] * part, 0, 1)
        t0, _ = cv2.threshold((r * 255).astype(np.uint8), 0, 255, cv2.THRESH_OTSU)
        for t in {max(t0 / 255 * z, .08) for z in (1, .7, 1.25)}:
            n, lab, st, ce = cv2.connectedComponentsWithStats((r > t).astype(np.uint8), connectivity=4)
            if n < 2:
                continue
            b = 1 + int(np.argmax([st[i, 4] * (1.25 - abs(ce[i][0] / W - .5) - .5 * abs(ce[i][1] / H - .55)) for i in range(1, n)]))
            m = cv2.morphologyEx((lab == b).astype(np.uint8), cv2.MORPH_OPEN, k3)
            n, lab, st, _ = cv2.connectedComponentsWithStats(1 - m, connectivity=4)
            m[np.isin(lab, [i for i in range(1, n) if st[i, 4] < m.size * .006])] = 1      # small holes belong to it
            s = float(m.mean())
            if not .025 < s < .62:
                continue
            e = cv2.dilate(m, k3) - cv2.erode(m, k3)
            e[:3] = e[-3:] = 0
            e[:, :3] = e[:, -3:] = 0
            leak = float((step[e > 0] < .055).mean()) if e.any() else 1.0
            mark = leak + max(0, .10 - s) * 1.5 + max(0, s - .45) * .6 + abs(float(np.where(m.any(0))[0].mean()) / W - .5) * .4 + float(m[:, 0].mean() + m[:, -1].mean()) * .25
            if best is None or mark < best[0]:
                best = (mark, m, t, part)
    if best is None:
        return None, 9.0
    mark, m, t, part = best
    k = min(1.0, 1440 / max(w, h))
    size = (max(2, round(w * k)), max(2, round(h * k)))
    r = cv2.resize(big, size, interpolation=cv2.INTER_CUBIC) - np.interp((np.arange(size[1]) + .5) / size[1] * H, np.arange(H) + .5, g)[:, None] * part
    near = cv2.resize(cv2.dilate(m, k3), size, interpolation=cv2.INTER_LINEAR)
    core = cv2.resize(cv2.erode(m, np.ones((5, 5), np.uint8)), size, interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(np.maximum(np.clip((r - t + .02) / .04, 0, 1) * near, core).astype(np.float32), (0, 0), 1.0), mark


SURE = .42


def matte(im, mask):
    """a clean edge: a little less than what was cut out, and the colours of the edge taken from inside, so that no line of the old place comes along"""
    import cv2
    import numpy as np
    n = max(1.2, im.shape[1] / 420)
    m = np.clip((cv2.GaussianBlur(mask.astype(np.float32), (0, 0), n) - .56) / .34, 0, 1)
    if not .001 < float(m.mean()) < .999:
        return im, m
    a, g, w = im.astype(np.float32), (m > .985).astype(np.float32), None
    c, k = np.zeros_like(a), np.zeros(m.shape, np.float32)
    for r in (n * 1.2, n * 2.4, n * 5):                                  # the nearest inside colour that is known
        b, z = cv2.GaussianBlur(a * g[..., None], (0, 0), r), cv2.GaussianBlur(g, (0, 0), r)
        w = np.clip(z * 8, 0, 1) * (1 - k)
        c += b / np.maximum(z, 1e-4)[..., None] * w[..., None]
        k += w
    rim = np.clip((cv2.GaussianBlur((mask > .04).astype(np.float32), (0, 0), n) > .02).astype(np.float32) - g, 0, 1) * k
    rim = cv2.GaussianBlur(rim, (0, 0), n * .5)[..., None]
    return np.clip(a * (1 - rim) + c * rim, 0, 255).astype(np.uint8), m


# ------------------------------------------------------------------ the camera
FAR = .28
ZERO = {"X": 0.0, "Y": 0.0, "Z": 0.0, "R": 0.0, "F": 1.0, "x": 0.0, "y": 0.0, "E": 0.0, "o": 0.0, "b": 0.0}


def _ease(e, q):
    q = min(1.0, max(0.0, q))
    if e == "line":
        return q
    if e == "in":
        return q * q * (.35 + .65 * q)
    if e == "out":
        return 1 - (1 - q) ** 3
    if e == "snap":
        return q * q * q * (q * (q * 6 - 15) + 10)
    return q * .35 + .65 * q * q * (3 - 2 * q)


def pose(cam, q, x=0.0, a=1.0) -> dict:
    """where the camera is at q (0..1) of its way, x seconds in; a: how strong. js/fazat.js says the same numbers (tests/security/test_26_fazat.py compares)"""
    c = CAMS[cam]
    if c.get("step"):
        n = c["step"] * c["d"]
        q = math.floor(q * n) / n
        x = math.floor(x * c["step"]) / c["step"]
    k, q = c["k"], min(1.0, max(0.0, q))
    i = max(j for j in range(len(k)) if k[j][0] <= q or j == 0)
    p, n = k[i], k[min(i + 1, len(k) - 1)]
    e = _ease(c.get("e", ""), (q - p[0]) / (n[0] - p[0])) if n[0] > p[0] else 0.0
    if len(k) > 2 and c.get("e") in ("in", "line") or len(k) == 2 or c.get("e") in ("out", "snap"):
        o = {v: p[1].get(v, d) + (n[1].get(v, d) - p[1].get(v, d)) * e for v, d in ZERO.items()}
    else:                                                                # many moments: one line through all of them, without stops
        u, o, w = (q - p[0]) / max(1e-6, n[0] - p[0]), {}, n[0] - p[0]
        for v, d in ZERO.items():
            P0, P1 = p[1].get(v, d), n[1].get(v, d)
            before, after = k[max(0, i - 1)], k[min(i + 2, len(k) - 1)]
            m0 = (P1 - before[1].get(v, d)) / max(1e-6, n[0] - before[0]) * w if i > 0 else 0.0
            m1 = (after[1].get(v, d) - P0) / max(1e-6, after[0] - p[0]) * w if i + 2 < len(k) else 0.0
            o[v] = (2 * u ** 3 - 3 * u * u + 1) * P0 + (u ** 3 - 2 * u * u + u) * m0 + (3 * u * u - 2 * u ** 3) * P1 + (u ** 3 - u * u) * m1
    for v in ("X", "Y", "Z", "R", "x", "y", "E"):
        o[v] *= a if v not in ("x", "y") or abs(o[v]) < .5 else 1
    o["F"] = max(.9, 1 + (o["F"] - 1) * (a if o["F"] < 3 else 1))
    h = c.get("h", 0) * a
    if h:
        o["X"] += h * .011 * (math.sin(x * 2.1) + .5 * math.sin(x * 5.3 + 1))
        o["Y"] += h * .009 * (math.sin(x * 2.7 + 2) + .5 * math.sin(x * 6.1))
        o["R"] += h * .006 * (math.sin(x * 1.7 + .5) + .4 * math.sin(x * 4.9))
        o["x"] += h * .0035 * math.sin(x * 7.3 + .4)
        o["y"] += h * .0035 * math.sin(x * 8.9 + 1.4)
    return o


def np_zeros(h, w):
    import numpy as np
    return np.zeros((h, w), np.float32)


def _rho(d):
    return FAR + (1 - FAR) * d


class Deep:
    """a photo that a camera goes through: its subject, and what stands behind it, each with its own distance. at(cam, q, x) -> pictures: all, behind, maps"""

    def __init__(self, im, w, h, depth=None, mask=None, plate=None, focus=None, more=1.0, face=None, work=720):
        import cv2
        import numpy as np
        self.cv2, self.np, self.w, self.h, self.work = cv2, np, w, h, work
        im = np.asarray(im.convert("RGB") if hasattr(im, "convert") else im)
        H, W = im.shape[:2]
        if mask is None and depth is not None:
            mask, mark = stand(depth, W, H)
            mask = mask if mark < SURE else None
        if mask is not None and mask.shape != (H, W):
            mask = cv2.resize(mask.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        k = max(w / W, h / H) * more
        q = (max(w, round(W * k)), max(h, round(H * k)))
        size = lambda a, way=None: cv2.resize(a, q, interpolation=way or (cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC))  # noqa: E731
        m = np.clip(size(mask.astype(np.float32), cv2.INTER_LINEAR), 0, 1) if mask is not None else None
        b = box(m) if m is not None else None
        fx, fy = focus or (((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) if b else (.5, .5))
        x, y = int(min(max(fx * q[0] - w / 2, 0), q[0] - w)), int(min(max(fy * q[1] - h / 2, 0), q[1] - h))
        s = np.s_[y:y + h, x:x + w]
        self.raw = np.ascontiguousarray(np.clip(size(im), 0, 255).astype(np.uint8)[s])
        if depth is None:
            d = np.repeat((np.linspace(0, 1, h, dtype=np.float32)[:, None] ** 1.3) * .6, w, 1)
        else:
            d = np.asarray(depth, np.float32)
            d = np.clip((d - d.min()) / max(1e-6, float(d.max() - d.min())), 0, 1)
            d = size(d, cv2.INTER_LINEAR)[s]
        self.cut = m is not None and .012 < float(m[s].mean()) < .9
        small = lambda a: cv2.resize(a, (w // 2, h // 2), interpolation=cv2.INTER_AREA)  # noqa: E731
        if self.cut:
            m = m[s]
            self.back = size(np.asarray(plate), cv2.INTER_AREA)[s].copy() if plate is not None else behind(self.raw, m)
            self.pic, self.m = matte(self.raw, m)
            wide = cv2.dilate((m > .04).astype(np.uint8), np.ones((max(3, w // 60),) * 2, np.uint8)).astype(np.float32)
            self.db = small(self._grow(d, 1 - wide))
            self.df = small(self._grow(cv2.GaussianBlur(d, (0, 0), w / 200), (m > .9).astype(np.float32)))
            self.focus = float(np.median(d[m > .6])) if (m > .6).any() else .6
            self.box = box(self.m)
        else:
            self.pic, self.back, self.m = self.raw, self.raw, None
            self.db = small(cv2.GaussianBlur(d, (0, 0), max(2, w / 110)))
            self.df, self.focus, self.box = None, float(np.median(d[h // 3:h * 2 // 3, w // 3:w * 2 // 3])), (0.0, 0.0, 1.0, 1.0)
        b = self.box                                                     # a tall thing is a body: its face is up there; a wide one is looked at in its middle
        f = face or ((b[0] + b[2]) / 2, b[1] + (b[3] - b[1]) * (.2 if (b[3] - b[1]) * h > 1.5 * (b[2] - b[0]) * w else .42)) if self.cut or face else (.5, .46)
        if self.cut and not face:                                        # several things at several distances: the one that is nearest to us
            q = np.clip(d, 0, 1)[m > .6]
            if len(q) and float(np.percentile(q, 95) - np.percentile(q, 10)) > .3:
                e = np.where(m > .6, np.clip(d - float(np.percentile(q, 55)), 0, 1) ** 2, 0)
                f = (float((e.sum(0) * np.arange(w)).sum() / max(1e-6, e.sum()) / w), float((e.sum(1) * np.arange(h)).sum() / max(1e-6, e.sum()) / h))
        self.face = f
        self.asp = h / w
        X, Y = np.meshgrid((np.arange(w // 2, dtype=np.float32) + .5) / (w // 2) - .5, (np.arange(h // 2, dtype=np.float32) + .5) / (h // 2) - .5)
        self.S = X, Y * self.asp
        self._soft = {}

    def _grow(self, d, know):
        """distances only where they are known; the rest is taken from the nearest known ones"""
        cv2, np = self.cv2, self.np
        a, g, out, done = d * know, know.copy(), d * know, know.copy()
        for r in (3, 8, 20, 50, 120):
            r = r * self.w / 540
            z = max(1, int(r / 4))
            q = (max(2, d.shape[1] // z), max(2, d.shape[0] // z))
            aa, gg = cv2.GaussianBlur(cv2.resize(a, q, interpolation=cv2.INTER_AREA), (0, 0), max(.8, r / z)), cv2.GaussianBlur(cv2.resize(g, q, interpolation=cv2.INTER_AREA), (0, 0), max(.8, r / z))
            v = cv2.resize(aa / np.maximum(gg, 1e-5), d.shape[::-1], interpolation=cv2.INTER_LINEAR)
            n = np.clip(cv2.resize(gg, d.shape[::-1], interpolation=cv2.INTER_LINEAR) * 12, 0, 1) * (1 - done)
            out, done = out + v * n, done + n
        return out + float((d * know).sum() / max(1, know.sum())) * (1 - done)

    def room(self, cam, a):
        """how much of the photo is shown, so that its ends stay out of the picture on the whole way"""
        r0, k = _rho(self.focus), 1.0
        for i in range(13):
            p = pose(cam, i / 12, i / 12 * CAMS[cam]["d"], a)
            for d in (0, 1):
                r = _rho(d)
                z = (1 - p["Z"] * r) * (1 / (1 - p["Z"] * r0) if CAMS[cam].get("dz") else 1)
                for v, half in ((abs(p["X"]), .5), (abs(p["Y"]), self.asp / 2)):
                    k = min(k, (half - v * abs(r - r0) - .004) / (half * z) * p["F"])
        return min(1.0, max(.62, k))

    def _map(self, d, p, k):
        """for every point of the page: the point of the photo that the camera sees there"""
        X, Y = self.S
        r0, u, v = _rho(self.focus), X * k, Y * k
        w, h = d.shape[1], d.shape[0]
        for _ in range(4):
            e = self.cv2.remap(d, ((u + .5) * w - .5).astype(self.np.float32), ((v / self.asp + .5) * h - .5).astype(self.np.float32), self.cv2.INTER_LINEAR, borderMode=self.cv2.BORDER_REPLICATE)
            r = FAR + (1 - FAR) * e
            z = k * (1 - p["Z"] * r)
            u, v = X * z - p["X"] * (r - r0), Y * z + p["Y"] * (r - r0)
        q = (self.w, self.h)
        return self.cv2.resize(((u + .5) * self.w - .5).astype(self.np.float32), q), self.cv2.resize(((v / self.asp + .5) * self.h - .5).astype(self.np.float32), q)

    def _blur(self, name, a, n):
        n = round(min(1, max(0, n)) * 6) / 6
        if n <= 0:
            return a
        if (name, n) not in self._soft:
            r = n * self.w / 42
            z = max(1, int(r / 3))
            q = self.cv2.resize(a, (self.w // z, self.h // z), interpolation=self.cv2.INTER_AREA)
            self._soft[name, n] = self.cv2.resize(self.cv2.GaussianBlur(q, (0, 0), max(.8, r / z)), (self.w, self.h), interpolation=self.cv2.INTER_LINEAR)
        return self._soft[name, n]

    def at(self, cam, q, x, a=1.0, look=None, fx=None, l=None, cols=None, size=None, k=.6, word=None):
        """one moment: the camera, then the effect (fx, its time is the whole scene), then the lens, then the look"""
        cv2, np = self.cv2, self.np
        l = l or CAMS[cam]["d"]
        p = pose(cam, q, x, a)
        tf = min(1.0, x / min(l, FX[fx]["d"] * 1.5)) if fx else 0.0         # what happens takes its own time, however long the scene is
        key = (cam, a)
        if getattr(self, "_rk", None) != key:
            self._rk, self._r = key, self.room(cam, a)
        z, sh = self._r, CAMS[cam].get("sh", 1)
        if CAMS[cam].get("dz"):
            z = z / (1 - p["Z"] * _rho(self.focus))
        if p["F"] < 1:                                                   # a wider lens is a step back in the photo itself: the page has nothing outside it
            z, p["F"] = z / p["F"], 1.0
        warp = lambda im, mp: cv2.remap(im, *mp, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)  # noqa: E731
        mb = self._map(self.db, p, z)
        back = warp(self._blur("b", self.back, p["b"] * (1 - p["o"])), mb)
        maps = None
        if word and self.behind:                                         # a word that stands in the picture, behind the subject
            back = self.put(back, word)
        if self.cut:
            mf = self._map(self.df, p, z)
            soft = p["b"] * p["o"]
            m = cv2.remap(self._blur("m", self.m, soft), *mf, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            front = warp(self._blur("p", self.pic, soft), mf)
            pic = np.clip(back + (front.astype(np.float32) - back) * m[..., None], 0, 255).astype(np.uint8)
            if fx:
                dd = cv2.resize(self.db, (self.w, self.h)) * (1 - m) + self.focus * m
                maps = np.dstack([(m * 255).astype(np.uint8), (dd * 255).astype(np.uint8), np.zeros((self.h, self.w), np.uint8)])
        else:
            pic, front = back, back
            if fx:
                maps = np.dstack([np.zeros((self.h, self.w), np.uint8), (cv2.resize(self.db, (self.w, self.h)) * 255).astype(np.uint8), np.zeros((self.h, self.w), np.uint8)])
        cols = cols or ("#f2b33d", "#45c4ff", "#1a2440")
        if fx and FX[fx]["kind"] == "do" and (self.cut or not FX[fx]["need"]):
            pic = keen(fx, pic, front, back, maps, tf, x, k, cols, box(maps[..., 0] / 255.0) if self.cut else self.box, self.work)
        n = pose(cam, min(1, q + .5 / 30 / l), x + .5 / 30, a)
        o = pose(cam, max(0, q - .5 / 30 / l), x - .5 / 30, a)
        v = [(n[i] - o[i]) * .55 * sh for i in ("x", "y")] + [math.log(n["F"] / o["F"]) * .55 * sh]
        if sh > 1:
            v[0] += (n["X"] - o["X"]) * .4 * sh
            v[1] += (n["Y"] - o["Y"]) * .4 * sh
            v[2] += (n["Z"] - o["Z"]) * .5 * sh
        if abs(p["F"] - 1) + abs(p["R"]) + abs(p["x"]) + abs(p["y"]) + p["E"] > .0005 or max(map(abs, v)) > .002:
            pic = self.lens(pic, p, v, cam)
        if look:
            pic = scaled(look, pic, None, None, q, x, k, cols, self.box, self.work)
        return self.put(pic, word) if word and not self.behind else pic

    behind = False

    def put(self, pic, word):
        a, y0, y1 = word                                                 # its colours are already weighed with how much of it is there
        k, to = self.calm
        pic = self.np.clip(pic * (1 - k) + to * k, 0, 255).astype(self.np.uint8)
        b = pic[y0:y1].astype(self.np.float32)
        pic[y0:y1] = self.np.clip(b * (1 - a[..., 3:4].astype(self.np.float32) / 255) + a[..., :3], 0, 255).astype(self.np.uint8)
        return pic

    def reach(self, cam, a=1.0):
        """every place where the subject stands on the camera's way"""
        cv2, np, out = self.cv2, self.np, np_zeros(self.h, self.w)
        d = CAMS[cam]["d"]
        for i in range(6):
            q = i / 5
            p = pose(cam, q, q * d, a)
            z = self.room(cam, a) / ((1 - p["Z"] * _rho(self.focus)) if CAMS[cam].get("dz") else 1)
            if p["F"] < 1:
                z, p["F"] = z / p["F"], 1.0
            m = cv2.remap(self.m, *self._map(self.df, p, z), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            m = self.lens(np.dstack([(m * 255).astype(np.uint8)] * 3), p, [0.0, 0.0, 0.0], cam)[..., 0]
            out = np.maximum(out, m / 255.0)
        return out.astype(np.float32)

    def write(self, page, cam, a=1.0):
        """page: a cine_print.Print that knows the word and its letters. The word gets its place, and the picture is made calm there"""
        if not page.L:
            return None
        page.deepen(self.raw, self.reach(cam, a) if self.cut else None, grown=True)
        self.behind = bool(page.behind)
        k = page.calm[0] * (1.0 if self.behind else 1.15)                # before the picture it needs more calm, since the picture moves under it
        self.calm = self.np.minimum(k, .84), page.calm[1]
        return page

    def film(self, z, t, d, cols=None, page=None):
        """the moment t of a scene that lasts d seconds. z: {cam, fx, look, a, k}. A quick move keeps its own time, and what is left of the scene still breathes"""
        l = min(d, CAMS[z["cam"]]["d"] * 1.35)
        q = t / l if d <= l + .05 else .93 * t / l if t < l else .93 + .07 * (t - l) / (d - l)
        return self.at(z["cam"], min(1.0, q), t, z.get("a", 1.0), z.get("look"), z.get("fx"), d * (.98 if z.get("fx") in ("shatter", "burn") else .82), z.get("cols") or cols, k=z.get("k", .6), word=page.layer(t) if page else None)

    def lens(self, pic, p, v, cam):
        cx, cy = p["x"], p["y"]
        if CAMS[cam].get("to") == "face":                                # it goes to the face, not to the middle of the page
            g = min(1.0, (p["F"] - 1) / .45) if p["F"] < 3 else 1.0
            most = .5 - .5 / max(1.0, p["F"])
            cx += min(most, max(-most, (self.face[0] - .5) * g))
            cy += min(most, max(-most, (self.face[1] - .5) * g))
        cv2, np, w, h = self.cv2, self.np, self.w, self.h
        c, s = math.cos(p["R"]), math.sin(p["R"])

        def turn(im, zoom, dx, dy):                                      # a cut and a turn: what the lens program does, by the quick way
            f = 1 / zoom
            M = np.array([[c * f, -s * f, 0], [s * f, c * f, 0]], np.float32)
            M[0, 2] = w * (.5 + dx) - (M[0, 0] * w + M[0, 1] * h) / 2
            M[1, 2] = h * (.5 + dy) - (M[1, 0] * w + M[1, 1] * h) / 2
            return cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT_101)
        much = max(abs(v[0]), abs(v[1]), abs(v[2]) * .5)
        n = 1 if much < .002 else min(24, max(5, round(much * w / 5)))   # while it is open the picture moves on
        if n == 1:
            pic = turn(pic, p["F"], cx, cy)
        else:
            a = np.zeros((h, w, 3), np.float32)
            for i in range(n):
                f = (i + .5) / n - .5
                cv2.accumulate(turn(pic, p["F"] * math.exp(v[2] * f), cx + v[0] * f, cy + v[1] * f), a)
            pic = (a / n + .5).astype(np.uint8)
        if p["E"]:                                                       # a round lens
            if getattr(self, "_round", None) is None:
                X, Y = np.meshgrid((np.arange(w, dtype=np.float32) + .5) / w - .5, (np.arange(h, dtype=np.float32) + .5) / h - .5)
                r = np.clip((np.hypot(X, Y) * 1.6 - .45) / .65, 0, 1)
                self._round = X * w, Y * h, (X * X + (Y * self.asp) ** 2) / (.25 + .25 * self.asp ** 2) - .75, (r * r * (3 - 2 * r))[..., None]
            X, Y, d, r = self._round
            k = 1 + p["E"] * d
            pic = cv2.remap(pic, X * k + w / 2 - .5, Y * k + h / 2 - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            pic = (pic * (1 - p["E"] * .55 * r)).astype(np.uint8)
        return pic


def scaled(i, pic, back, maps, t, s, k, cols, q, wide=720):
    """an effect on a picture that is bigger than it is worked out: the grain of the big one comes back where nothing changed"""
    import cv2
    import numpy as np
    h, w = pic.shape[:2]
    W = min(w, wide)
    if W == w:
        return apply(i, pic, back, maps, t, s, k, cols, q)
    H = round(h * W / w / 2) * 2
    z = lambda a: None if a is None else cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA)  # noqa: E731
    p = z(pic)
    r = apply(i, p, z(back), z(maps), t, s, k, cols, q)
    big, was = cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32), cv2.resize(p, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    same = np.exp(-np.abs(big - was).max(2, keepdims=True) / 9)
    return np.clip(big + (pic - was) * same, 0, 255).astype(np.uint8)


def keen(i, pic, front, back, maps, t, s, k, cols, q, wide=720):
    """the same for what happens to a subject: the effect is given the subject's own picture, what it leaves alone keeps every detail"""
    import cv2
    import numpy as np
    h, w = pic.shape[:2]
    W = min(w, wide)
    H = round(h * W / w / 2) * 2
    z = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA) if W < w else a  # noqa: E731
    p = z(pic)
    r = apply(i, z(front) if FX[i]["need"] else p, z(back), z(maps), t, s, k, cols, q)
    if W == w:
        return r
    big, was = cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32), cv2.resize(p, (w, h), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    same = np.exp(-np.abs(big - was).max(2, keepdims=True) / 9)
    return np.clip(big + (pic - was) * same, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ a whole scene, worked out by several processors at once
def frames(im, depth, w, h, z, ts, d, cols, folder, focus=None, workers=2, work=540, say=None):
    """yields the pictures of a scene at the moments ts. Each helper is a small program of its own (this file) that makes every n-th picture: Python alone would use one processor"""
    import subprocess
    import sys

    import numpy as np
    job = Path(folder) / f"fz{abs(hash((id(im), len(ts)))) % 10 ** 9}.npz"
    np.savez(job, im=np.asarray(im.convert("RGB") if hasattr(im, "convert") else im), depth=np.zeros((0, 0)) if depth is None else np.asarray(depth, np.float32),
             say=json.dumps({"w": w, "h": h, "z": z, "ts": [round(t, 4) for t in ts], "d": d, "cols": cols, "focus": focus, "work": work, "say": say}))
    n = max(1, min(workers, len(ts)))
    l = [subprocess.Popen([sys.executable, str(Path(__file__).resolve()), str(job), str(i), str(n)], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL) for i in range(n)]
    try:
        for i in range(len(ts)):
            b = l[i % n].stdout.read(w * h * 3)
            if len(b) != w * h * 3:
                raise RuntimeError("effects: a helper stopped")
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally:
        for p in l:
            p.kill()
            p.stdout.close()
            p.wait()
        job.unlink(missing_ok=True)


def _helper(job, i, n):
    import sys

    import numpy as np
    with np.load(job, allow_pickle=False) as f:
        j, im, depth = json.loads(str(f["say"])), f["im"], f["depth"]
    m = Deep(im, j["w"], j["h"], depth if depth.size else None, focus=j["focus"], work=j["work"])
    page = None
    if j["say"]:                                                         # the word in the film's own letters
        import cine
        from PIL import Image
        page = cine.page_for(j["say"]["F"], {**j["say"]["s"], "file": Image.fromarray(im), "depth": depth if depth.size else None}, j["w"], j["h"], m, j["z"])
    for t in j["ts"][i::n]:
        sys.stdout.buffer.write(np.ascontiguousarray(m.film(j["z"], t, j["d"], j["cols"], page)).tobytes())
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    import sys
    _helper(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
