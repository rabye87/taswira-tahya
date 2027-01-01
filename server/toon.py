"""10.8 🎞️ Clean drawings, one after the other, as in a cartoon or a flip book. Nothing is bent, nothing is melted from one picture into the next (10.6 and 10.7 did that, and faces paid for it):
the painter paints one sheet with four drawings of the same shot, each a little later than the one before; here it is cut, each drawing is made fine and laid exactly over the first, so that only who
acts changes and the place stands still. Then they are shown one after another:
    talk     mouth shut, a little open, wide open, and a blink: which one stands when is heard in the line itself
    round    a movement that goes on and on: walking, waving, rocking, breathing
    once     something that happens: before, in the middle, done; afterwards a blink now and then, for nobody stands there frozen
    little   the painting, and only the faces change: now and then another look, and a blink
Somebody (the eye of makhrej_shots.py) looks at every sheet first; a drawing with a mistake in it is left out. The camera only goes nearer, back or along, as over a painted page."""
import io
import math
import os
import time

import numpy as np

import cine as C
import cine_gfx as CG
import cine_sound as CS

log = lambda *a: print("[toon]", *a, flush=True)  # noqa: E731
AT = ("Upper left", "Upper right", "Lower left", "Lower right")
_off = [0.0]                                                             # until then the engine for fine lines isn't asked for again
SHEET = "One sheet with four drawings of an animator, two above and two below, all of the same size, edge to edge, no gap, no border. All four show exactly the picture of reference image 1: seen from the same place and the same distance, everybody the same size in the picture, the same place, light and colours, the same faces and clothes, the same hand of the painter. Only the movement goes on from drawing to drawing. {m} Everybody of reference image 1 is in all four drawings, each of them only once, in the same place, with the same things in the same hands. Nothing new appears, nothing is left out. Every drawing is finished and clean, every face has its two eyes, every person two arms and two hands. No text, no numbers."
SMALL = 7.0                                                              # per cent of the picture's height: a face that is smaller loses its eyes on a sheet, so the camera stands nearer


def on_() -> bool:
    return os.environ.get("TOON", "on") != "off"


# ------------------------------------------------------------------ the order for the painter
def words(z) -> str:
    """z: {"kind", "who": who speaks, "a", "b", "c", "d"} -> the sheet in the painter's words"""
    say = lambda t: str(t or "").strip().rstrip(".")  # noqa: E731
    if z["kind"] == "talk":
        w = say(z.get("who")) or "the one in the middle"
        l = [f"{w}'s mouth is shut, the eyes are open", f"{w}'s mouth is a little open, the eyes are open as before", f"{w}'s mouth is wide open, as one who says ah, the eyes are open as before", f"{w}'s mouth is shut and both eyes are closed, a blink"]
        head = f"{w[0].upper() + w[1:]} speaks, nobody else moves. "
    else:
        l = [say(z.get(k)) for k in "abcd"]
        if z["kind"] == "once":
            l[3] = l[3] or "exactly as in the drawing before it, only the eyes are closed, a blink"
        head = ""
    return SHEET.format(m=head + " ".join(f"{a}: {t}." for a, t in zip(AT, l)))


def quiet(names) -> dict:
    """a little life that a painter always manages: the picture as it is, and only the faces change. For shots where nobody said what moves, and for those whose large movement came out badly"""
    w = " and ".join(names[:3]) or "the figures"
    same = f"{w} exactly as in reference image 1"
    return {"kind": "little", "fast": False, "a": f"{same}, all eyes are open", "b": f"{same}, all eyes are open, only the mouths are a little more open and the heads are tilted slightly to the left", "c": f"{same}, only all eyes are closed, a blink",
            "d": f"{same}, all eyes are open, only the mouths are shut and the heads are tilted slightly to the right"}


def part(w, h, box=None, face=0.0) -> tuple:
    """the part of a painting (w x h) that the sheet shows, in the painting's own shape: all of it, or nearer when the faces would be too small on a sheet. box: who acts [%], face: the height of his face [%]"""
    if not box or not face or face >= SMALL:
        return 0, 0, w, h
    bw, bh = (box[2] - box[0]) / 100, (box[3] - box[1]) / 100
    k = max(.46, min(1.0, max(face / SMALL, bw * 1.12, bh * 1.10)))
    if k > .93:
        return 0, 0, w, h
    cw, ch = round(w * k), round(h * k)
    x = int(CG.clamp((box[0] + box[2]) / 200 * w - cw / 2, 0, w - cw))
    y = int(CG.clamp((box[1] + box[3]) / 200 * h - ch / 2, 0, h - ch))
    return x, y, x + cw, y + ch


def inside(q, face) -> list:
    """a face [%] of the painting, in its part q (0..1), or [] when it isn't there"""
    f = lambda v, a, b: max(0.0, min(100.0, (v / 100 - a) / (b - a) * 100))  # noqa: E731
    r = [f(face[0], q[0], q[2]), f(face[1], q[1], q[3]), f(face[2], q[0], q[2]), f(face[3], q[1], q[3])]
    return r if r[2] - r[0] > 2 and r[3] - r[1] > 2 else []


# ------------------------------------------------------------------ the sheet becomes drawings
def cells(im) -> list:
    """a sheet -> its four drawings (arrays of one size), cut inside the white lines that a painter likes to leave between them"""
    a = np.asarray(im.convert("RGB"))
    H, W = a.shape[:2]
    q = a.astype(np.int16)
    paper = (q.min(2) > 218) & (q.max(2) - q.min(2) < 28)
    if paper.mean() > .5:                                                # drawn on white paper: there is no line to find
        paper[:] = False

    def middle(p, n, x):
        m, r = n // 2, int(n * .05)
        l = [k for k in range(m - r, m + r) if p[k] > .74]
        if not l:                                                        # no line between them: one drawing ends and the other begins where all changes at once, which needn't be the middle
            j = [(np.abs(x[k] - x[k - 1]).max(1) > 18).mean() for k in range(m - int(n * .03), m + int(n * .03) + 1)]
            k = int(np.argmax(j))
            return (m - int(n * .03) + k,) * 2 if j[k] > .5 and j[k] > 2.5 * float(np.median(j)) else (m, m)
        a = b = min(l, key=lambda k: abs(k - m))
        while a > 0 and p[a - 1] > .74:
            a -= 1
        while b < n - 1 and p[b + 1] > .74:
            b += 1
        return (a, b + 1) if b - a < n * .07 else (m, m)                 # as wide as that it is snow or sky

    def ends(p, n):
        a, b, most = 0, n, int(n * .06)
        while a < most and p[a] > .74:
            a += 1
        while n - b < most and p[b - 1] > .74:
            b -= 1
        return a if a < most else 0, b if n - b < most else n
    r, c, e = paper.mean(1), paper.mean(0), max(2, round(W / 300))
    (y0, y1), (x0, x1), (ya, yb), (xa, xb) = ends(r, H), ends(c, W), middle(r, H, q), middle(c, W, q.swapaxes(0, 1))
    w, h = min(xa - x0, x1 - xb) - 2 * e, min(ya - y0, y1 - yb) - 2 * e
    at = [(slice(y + e, y + e + h), slice(x + e, x + e + w)) for y in (y0, yb) for x in (x0, xb)]
    # the page lay a little crooked: a wedge of paper is left at some sides
    side = [0, 0, 0, 0]
    for q in at:
        p = paper[q]
        for k, l in enumerate((p.mean(1), p.mean(1)[::-1], p.mean(0), p.mean(0)[::-1])):
            n = 0
            while n < len(l) * .05 and l[n] > .1:
                n += 1
            side[k] = max(side[k], n)
    y0, y1, x0, x1 = side[0], h - side[1], side[2], w - side[3]
    w, h = min(x1 - x0, round((y1 - y0) * W / H)), min(y1 - y0, round((x1 - x0) * H / W))      # in the page's own shape: nobody becomes wider
    y0, x0 = y0 + (y1 - y0 - h) // 2, x0 + (x1 - x0 - w) // 2
    return [a[q][y0:y0 + h, x0:x0 + w] for q in at]


def four(im) -> bool:
    """is this a page of four pictures? Everything changes at once in its middle, both ways. Measured: 23 painted sheets have .85 to 1 one way and at least .39 the other, 160 single pictures at most .6 in any"""
    a = np.asarray(im.convert("RGB").resize((240, max(8, round(240 * im.height / im.width))), 1)).astype(np.int16)

    def cut(x):
        n, m = len(x), len(x) // 2
        return max(float((np.abs(x[k] - x[k - 2]).max(1) > 22).mean()) for k in range(m - int(n * .045), m + int(n * .045) + 1))
    l, h = sorted((cut(a), cut(a.swapaxes(0, 1))))
    return l > .62 or h > .84 and l > .35


def free(im) -> bool:
    """four figures on one plain ground: nobody stands on the cross in the middle. One way it is empty, the other a hem or a cloud of smoke may touch it (a painted page: .0 and .08; one single figure: .24 and more both ways)"""
    a = np.asarray(im.convert("RGB").resize((240, 240), 1)).astype(np.int16)
    ground = np.median(np.concatenate([a[:6].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)]), 0)
    off = np.abs(a - ground).max(2) > 46
    l, h = sorted(min(float(x[k].mean()) for k in range(110, 131)) for x in (off, off.T))
    return l < .05 and h < .17 and all(off[y:y + 120, x:x + 120].mean() > .04 for y in (0, 120) for x in (0, 120))


def finer(a, w, h):
    """a small drawing as large as the page, its lines drawn anew (enhance.py), not blown up"""
    import cv2
    try:
        import enhance
        if time.time() < _off[0]:
            raise RuntimeError("it couldn't be brought a moment ago")
        _off[0] = time.time() + 600
        enhance.ensure_models()
        _off[0] = 0.0
        a = enhance.upscale4(np.ascontiguousarray(a[:, :, ::-1]))[:, :, ::-1]
    except Exception as e:  # noqa: BLE001 - softer, but whole
        log("finer:", type(e).__name__, str(e)[:100])
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA if a.shape[1] >= w else cv2.INTER_LANCZOS4)


def toned(l, im) -> list:
    """the drawings of a sheet in the light of the painting they were made from (an evening stays an evening): all of them by the same step, so nothing flickers"""
    import cv2
    lab = lambda a: cv2.cvtColor(a.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)  # noqa: E731
    h, w = l[0].shape[:2]
    to, have = lab(np.asarray(im.convert("RGB").resize((w, h)))), np.concatenate([lab(x) for x in l])
    m0, s0, m1, s1 = (f(q, (0, 1)) for q in (have, to) for f in (np.mean, np.std))
    k = 1 + .65 * (np.clip(s1 / np.maximum(s0, 1e-3), .75, 1.3) - 1)
    off = np.clip(.65 * (m1 - m0), -24, 24)
    return [(cv2.cvtColor(((lab(x) - m0) * k + m0 + off).astype(np.float32), cv2.COLOR_LAB2RGB) * 255 + .5).clip(0, 255).astype(np.uint8) for x in l]


def scissors(raw, box):
    """a cut around a head (box: [left, top, right, bottom] in per cent) that goes where both drawings look alike (raw: how different they are), never nearer than the box: the cheapest way round, as 0 and 1"""
    import cv2
    h, w = raw.shape
    x0, y0, x1, y1 = box[0] / 100 * w, box[1] / 100 * h, box[2] / 100 * w, box[3] / 100 * h
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, max(4, (x1 - x0) / 2), max(4, (y1 - y0) / 2)
    N, K = 480, 56
    t = np.arange(N) / N * 2 * np.pi
    c, s = np.cos(t), np.sin(t)
    near = 1 / np.maximum((np.abs(c) ** 4 + np.abs(s) ** 4) ** .25, 1e-6)  # a box with round corners
    u = 1 + np.linspace(0, .6, K)
    X, Y = (cx + c[:, None] * near[:, None] * rx * u).astype(np.float32), (cy + s[:, None] * near[:, None] * ry * u).astype(np.float32)
    cost = np.minimum(cv2.remap(raw.astype(np.float32), X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 90) ** 1.5 + 2.0 + 14 * (u - 1)
    cost = np.concatenate([cost] * 3)                                    # round and round: in the middle turn the beginning is forgotten
    way, back = cost.copy(), np.zeros(cost.shape, np.int16)
    for i in range(1, len(cost)):
        p = np.full(K + 4, 1e12, np.float64)
        p[2:-2] = way[i - 1]
        o = np.stack([p[j:j + K] + 6 * abs(j - 2) for j in range(5)])
        k = o.argmin(0)
        way[i], back[i] = cost[i] + o[k, np.arange(K)], k - 2
    k, at = int(way[-1].argmin()), np.zeros(len(cost), int)
    for i in range(len(cost) - 1, -1, -1):
        at[i] = k
        k = int(np.clip(k + back[i][k], 0, K - 1))
    at = at[N:2 * N]
    out = np.zeros((h, w), np.uint8)
    cv2.fillPoly(out, [np.stack([X[np.arange(N), at], Y[np.arange(N), at]], 1).round().astype(np.int32)], 1)
    return out


def laid(a, b, only=None):
    """The drawing b laid exactly over a (both h x w x 3): moved to where it belongs, in a's colours, and where nothing really changed it is a itself. -> (picture, where there is something, how much changed),
    or None: this is another picture. only: [left, top, right, bottom] in per cent, nothing but this may change (the head of the one who speaks)"""
    import cv2

    import anim
    h, w = a.shape[:2]
    k = 480 / max(h, w)
    ga, gb = (cv2.GaussianBlur(cv2.resize(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY), None, fx=k, fy=k, interpolation=cv2.INTER_AREA), (0, 0), 1.2) for x in (a, b))
    orb = cv2.ORB_create(1500)
    (pa, da), (pb, db) = orb.detectAndCompute(ga, None), orb.detectAndCompute(gb, None)
    if da is None or db is None or len(da) < 30 or len(db) < 30:
        return None
    l = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, True).match(da, db), key=lambda q: q.distance)[:400]
    m, inn = cv2.estimateAffinePartial2D(np.float32([pa[q.queryIdx].pt for q in l]), np.float32([pb[q.trainIdx].pt for q in l]), method=cv2.RANSAC, ransacReprojThreshold=2.5)
    if m is None or inn.sum() < 22 or abs(np.hypot(m[0, 0], m[0, 1]) - 1) > .14 or abs(m[0, 1]) > .06 or np.abs(m[:, 2]).max() > 60:
        log("a drawing that doesn't lie on the first one", None if m is None else (int(inn.sum()), m.round(2).tolist()))
        return None
    m = m.astype(np.float32)
    m[:, 2] /= k
    here = cv2.warpAffine(np.ones((h, w), np.float32), m, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    b = cv2.warpAffine(b, m, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    clean = b.astype(np.float32)                                         # what is shown of it is as the painter drew it: it was bent here once, to lie better, and a nose went with it
    A, B = a.astype(np.float32), anim.settled(a, b, k).astype(np.float32)      # bent only to find out what really changed
    d = cv2.GaussianBlur(np.abs(A - B).max(2), (0, 0), max(2, w / 300))
    still = d <= np.percentile(d, 45)
    for c in range(3):
        more = float((A[..., c] - B[..., c])[still].mean())
        B[..., c] += more
        clean[..., c] += more
    B, clean = np.clip(B, 0, 255), np.clip(clean, 0, 255)
    d = cv2.GaussianBlur(np.abs(A - B).max(2), (0, 0), max(2, w / 260))
    hot = (d > max(13, float(np.median(d[still])) * 2)).astype(np.uint8)
    r = max(3, round(w / 130)) | 1
    hot = cv2.morphologyEx(hot, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(hot)
    far = np.abs(cv2.GaussianBlur(A, (0, 0), w / 110) - cv2.GaussianBlur(B, (0, 0), w / 110)).max(2)
    top = np.zeros(n)
    if n > 1:                                                            # leaves and grass that came out a little differently aren't a movement; a mouth is
        import scipy.ndimage as nd
        top[1:] = nd.maximum(far, lab, range(1, n))
    gone = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] < .0005 * w * h or top[i] < 20]
    hot[np.isin(lab, gone)] = 0
    big = max(9, round(w / 16)) | 1
    hot = cv2.morphologyEx(hot, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (big, big)))
    much = float(hot.mean())
    here = (here > .99).astype(np.uint8)
    # A line that ends in the middle of a cheek is worse than a leaf that trembles. So what changed is taken whole, and its edge runs where both drawings look alike; when that is nowhere, all of it is b
    raw = cv2.GaussianBlur(np.abs(A - clean).max(2), (0, 0), max(1, w / 540))
    wide = ((raw > 9) | (hot > 0)).astype(np.uint8)
    if only:                                                             # his head, cut out like with scissors; everywhere else it is the first drawing itself
        on = scissors(raw, only) * cv2.erode(here, np.ones((5, 5), np.uint8))
        al = cv2.GaussianBlur(on.astype(np.float32), (0, 0), max(1.5, w / 260))[..., None]
        return (A * (1 - al) + clean * al + .5).clip(0, 255).astype(np.uint8), np.ones((h, w), bool), much if (hot * on).any() else 0.0
    n, lab = cv2.connectedComponents(wide)
    take = np.zeros(n, bool)
    take[np.unique(lab[hot > 0])] = True
    take[0] = False
    on = take[lab].astype(np.uint8)
    shape, _ = cv2.findContours(on, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(on, shape, -1, 1, -1)                               # no holes
    on = cv2.dilate(on, np.ones((5, 5), np.uint8))
    al = cv2.GaussianBlur(on.astype(np.float32), (0, 0), max(1.2, w / 500))[..., None]
    return (A * (1 - al) + clean * al + .5).clip(0, 255).astype(np.uint8), here > 0, much if on.any() else 0.0


def whole(here) -> tuple:
    """the largest part (0..1: left, top, right, bottom) in which every line of a drawing that was moved still has something to show: taken from the edge that lacks most, line by line"""
    m = here[:: max(1, here.shape[0] // 240), :: max(1, here.shape[1] // 240)].astype(np.float32)
    y0, y1, x0, x1 = 0, m.shape[0], 0, m.shape[1]
    while y1 - y0 > 8 and x1 - x0 > 8:
        q = m[y0:y1, x0:x1]
        e = [q[:, 0].mean(), q[0].mean(), q[:, -1].mean(), q[-1].mean()]
        k = int(np.argmin(e))
        if e[k] > .985:
            break
        x0, y0, x1, y1 = x0 + (k == 0), y0 + (k == 1), x1 - (k == 2), y1 - (k == 3)
    return x0 / m.shape[1], y0 / m.shape[0], x1 / m.shape[1], y1 / m.shape[0]


def reel(im, w, h, have="abcd", kind="round", heads="", head=None, like=None) -> dict | None:
    """a sheet -> {"pics": its good drawings as JPEG, w x h, "is": which ones they are}. None: nothing moves on it, or the drawings don't belong together.
    Who speaks (head: where his head is [%], heads: the drawings in which it came out well) keeps one body, a good one: only his head changes. like: the painting it was made from"""
    from PIL import Image
    l = cells(im)
    l = toned(l, like) if like is not None else l
    only = None
    if kind == "talk" and head and len(heads) > 1:
        bx, by = (head[2] - head[0]) * .1, (head[3] - head[1]) * .08
        only = [max(0.0, head[0] - bx), max(0.0, head[1] - by), min(100.0, head[2] + bx), min(100.0, head[3] + by * .3)]
    first = [k for k in ("abdc" if only else "abcd") if k in have]
    l = {k: finer(x, w, h) for k, x in zip("abcd", l) if k in have or only and k in heads}
    if len(l) < 2 or not first:
        return None
    best = None
    for k0 in first[:2]:                                                 # the first one may be the one that doesn't fit
        got, here, much = [(k0, l[k0])], np.ones((h, w), bool), 0.0
        for k, x in l.items():
            r = laid(l[k0], x, only) if k != k0 else None
            q = whole(here & r[1]) if r else (0, 0, 0, 0)
            if r and min(q[2] - q[0], q[3] - q[1]) < .84:                # all the others would be cut because of this one
                log("a drawing that lies too far away:", k, [round(v, 2) for v in q])
                continue
            if r and .0008 < r[2] < .93:
                got.append((k, r[0]))
                here &= r[1]
                much = max(much, r[2])
        if best is None or len(got) > len(best[0]):
            best = got, here, much
        if len(got) == len(l):
            break
    got, here, much = best
    off = apart(dict(got)["c"], dict(got)["d"]) if kind == "once" and {"c", "d"} <= {k for k, _ in got} else 0
    if off > .7:
        got = [q for q in got if q[0] != "d"]                            # it should be the drawing before it with closed eyes, and is another picture
    if len(got) < 2:
        return None
    # at its edge a drawing that was moved has nothing to show: all of them are cut a little smaller
    q = whole(here)
    x0, y0, x1, y1 = q[0] * w, q[1] * h, q[2] * w, q[3] * h
    k = min(q[2] - q[0], q[3] - q[1])
    cw, ch = round(w * k), round(h * k)
    x, y = int(CG.clamp((x0 + x1 - cw) / 2, 0, w - cw)), int(CG.clamp((y0 + y1 - ch) / 2, 0, h - ch))
    out = []
    for _, p in sorted(got, key=lambda q: q[0]):
        b = io.BytesIO()
        p = Image.fromarray(p[y:y + ch, x:x + cw])
        (p if k == 1 else p.resize((w, h), Image.LANCZOS)).save(b, "JPEG", quality=95, subsampling=0)
        out.append(b.getvalue())
    return {"pics": out, "is": "".join(sorted(k for k, _ in got)), "cut": [round(v, 4) for v in (x / w, y / h, (x + cw) / w, (y + ch) / h)], "much": round(much, 3), "off": round(off, 3)}


def apart(a, b) -> float:
    """how much of a drawing is another one in b, 0..1: seen from some steps away, for a line that lies a hair beside itself is the same line"""
    import cv2
    z = (120, max(1, round(a.shape[0] * 120 / a.shape[1])))
    a, b = (cv2.resize(x, z, interpolation=cv2.INTER_AREA).astype(np.int16) for x in (a, b))
    return float((np.abs(a - b).max(2) > 30).mean())


def rich(kind, have) -> bool:
    """does it move as it was meant to? If not, the sheet is worth a second try, and what there is waits"""
    return enough(kind, have) if kind == "talk" else "c" in have and ("a" in have or len(have) > 2) if kind == "once" else len(have) > 2


def enough(kind, have) -> bool:
    """can this movement be shown with the drawings that came out well?"""
    return ("b" in have or "c" in have) and "a" in have if kind == "talk" else "c" in have and ("a" in have or "b" in have) if kind == "once" else len(have) > 1


# ------------------------------------------------------------------ which drawing stands when
def _joined(l) -> list:
    return [(round(t, 4), k) for i, (t, k) in enumerate(l) if not i or k != l[i - 1][1]]


def blinks(d, seed) -> list:
    r, t, out = np.random.default_rng(seed % 9999 + 1), .9, []
    t += r.uniform(0, .9)
    while t < d - .3:
        out.append(t)
        t += r.uniform(1.9, 3.4)
    return out


def talking(have, d, x, begins, seed=1) -> list:
    """the mouth goes with the line x that begins at begins: ten drawings a second"""
    step, hop, out, same = .1, int(CS.RATE * .1), [], 0
    e = np.array([np.sqrt((x[k * hop:(k + 1) * hop].astype(np.float64) ** 2).mean() + 1e-12) for k in range(max(1, len(x) // hop))])
    e = np.clip(e / max(1e-6, np.percentile(e, 92)), 0, 1)
    shut, half, wide = have.index("a"), have.find("b"), have.find("c")
    half, wide = half if half >= 0 else wide, wide if wide >= 0 else half
    lids = blinks(d, seed) if "d" in have else []
    for k in range(int(d / step) + 1):
        t = k * step
        q = int(round((t - begins) / step))
        v = e[q] if 0 <= q < len(e) else 0
        n = 0 if v < .16 else 1 if v < .58 else 2
        same = same + 1 if out and out[-1][2] == n and n else 0
        if same >= 2:                                                    # a held vowel isn't a frozen mouth
            n, same = n - 1, 0
        p = (shut, half, wide)[n]
        if lids and t >= lids[0] and n < 2:
            p = have.index("d")
            if t >= lids[0] + .1:
                lids.pop(0)
        out.append((t, p, n))
    return _joined([(t, p) for t, p, _ in out])


def order(r, d, voice=None, seed=1) -> list:
    """[(second, number of the drawing)] for a shot of d seconds. voice: (the line, when it begins) of the one who speaks in it, or whoever tells"""
    if r.get("then") and d > 1.4:                                        # 11.0 a second sheet that goes on from the first one's last drawing
        k, one = r["then"], {q: v for q, v in r.items() if q != "then"}
        half = float(CG.clamp(d * (.4 if one.get("kind") == "once" else .5), .7, d - .6))
        l = [q for q in order(one, half, None, seed) if q[0] < half]
        return _joined(l + [(half + t, k["at"] + n) for t, n in order(k, d - half, None, seed + 1)])
    have, kind, fast = r["is"], r.get("kind", "round"), bool(r.get("fast"))
    if kind == "talk" and voice is not None:
        return talking(have, d, voice[0], voice[1], seed)
    if kind == "talk":                                                   # no voice came: he looks and blinks
        return _joined([(0.0, have.index("a"))] + [q for t in blinks(d, seed) for q in ((t, have.index("d")), (t + .13, have.index("a")))] if "d" in have else [(0.0, have.index("a"))])
    if kind == "once":
        hold, seq = .13 if fast else .22, [k for k in "abc" if k in have]
        t = float(CG.clamp(d * .22, .3, 1.1)) if "a" in have else .3
        out = [(0.0, have.index(seq[0]))]
        for k in seq[1:]:
            out.append((t, have.index(k)))
            t += hold
        if "d" in have and "c" in have and (r.get("off") or 0) > .07:     # he stands a little differently in it: for a tenth of a second that would be a twitch, for half a second it is a movement
            g, t = np.random.default_rng(seed % 9999 + 3), t + .6
            while t < d - .3:
                out += [(t, have.index("d")), (t + .4, have.index("c"))]
                t += g.uniform(1.3, 1.9)
        elif "d" in have and "c" in have:
            out += [q for b in blinks(d, seed) if b > t + .5 for q in ((b, have.index("d")), (b + .13, have.index("c")))]
        return _joined([q for q in out if q[0] < d])
    if kind == "little":
        g, t, k, out, looks = np.random.default_rng(seed % 9999 + 7), 0.0, 0, [], [i for i, q in enumerate(have) if q != "c"] or [0]
        while t < d:
            out.append((t, looks[k % len(looks)]))
            t, k = t + g.uniform(.7, 1.3), k + 1
            if "c" in have and k % 2 and t < d - .2:                     # eyes shut between two looks, as people do it
                out.append((t, have.index("c")))
                t += .13
        return _joined(out)
    way = list(range(len(have))) if len(have) == 4 else list(range(len(have))) + list(range(len(have) - 2, 0, -1))
    # a step is quick; a flower that is picked wants to be seen: the more a drawing changes, the longer it stands
    hold = .15 * (1.5 if len(have) == 2 else 1) if fast else .42 + .24 * float(CG.clamp((float(r.get("much") or 0) - .12) / .3, 0, 1))
    return _joined([(k * hold, way[k % len(way)]) for k in range(max(1, math.ceil(d / hold)))])


def ready(F) -> int:
    """every shot of the film that has drawings gets its order, heard in the voices as they stand now -> how many drawings are shown"""
    T, n = C.times(F), 0
    for i, s in enumerate(F["scenes"]):
        if s.get("reel"):
            a, b = T[i][0], T[i][1]
            v = next(((x[1], x[0] - a) for x in F.get("voice") or [] if x[2] == i), None)
            try:
                s["reel"]["seq"] = order(s["reel"], b - a, v, i * 37 + 5)
            except Exception as e:  # noqa: BLE001 - this shot stands still on its first drawing
                log("the order of a shot:", type(e).__name__, str(e)[:100])
                s["reel"]["seq"] = [(0.0, 0)]
            n += len(s["reel"]["seq"])
    return n


# ------------------------------------------------------------------ the camera over it
class Flip(C.Photo):
    """a shot made of drawings, one after the other. s: {"file", "focus", "reel": {"pics", "seq"}}; without a reel it is a painted page under the camera. Nothing in it is ever bent"""

    def __init__(self, s, w, h, theme, d):
        import cv2
        r = s.get("reel") or {}
        pics = r.get("pics") or [s["file"]]
        cv2.setNumThreads(1)
        super().__init__(pics[0], w, h, None, theme, s.get("focus"))
        self.l = [self.a] + [C.Photo(p, w, h, None, theme, s.get("focus")).a for p in pics[1:]]
        self.seq = [(t, min(int(k), len(self.l) - 1)) for t, k in r.get("seq") or (order(r, d) if r.get("is") else [(0.0, 0)])]

    def at(self, cam, k, by=1.0, t=0.0):
        c = C.CAMS.get(cam, C.CAMS["push"])
        e = CG.mix(k, CG.soft(k), .5)
        z = 1 + (CG.mix(c[0], c[1], e) - 1) * by
        x, y = CG.mix(c[2], c[3], e) * by * self.w, CG.mix(c[4], c[5], e) * by * self.h
        if cam == "shake":
            x, y = x + math.sin(k * 41) * 3, y + math.sin(k * 53) * 3
        n = next(q for a, q in reversed(self.seq) if a <= t + 1e-6)
        m = np.float32([[1 / z, 0, self.w / 2 - self.w / 2 / z - x], [0, 1 / z, self.h / 2 - self.h / 2 / z - y]])
        return self.cv2.warpAffine(self.l[n], m, (self.w, self.h), flags=self.cv2.INTER_CUBIC | self.cv2.WARP_INVERSE_MAP, borderMode=self.cv2.BORDER_REFLECT_101)
