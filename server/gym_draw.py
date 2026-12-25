"""🎞️ 6.5 The drawing class of the training ground (gym.py): a thing that moves, made of plain shapes, is measured here by code and painted
for the one who has to say what it is. The numbers are those of layer() in js/motion.js, so what is measured is what the app shows.
A drawing lives in a square page (x, y, w and h in the same unit); the app puts it in the page of the video."""
import math
import re

TAU = math.pi * 2
KINDS = ("rect", "circle", "ring", "line", "tri", "star", "heart")
INS = ("pop", "up", "down", "left", "right", "fade", "draw", "spin", "none")
LOOPS = ("spin", "float", "pulse", "swing", "none")
LONG = 5.0                                              # seconds of one drawing


def clamp(v, a=0.0, b=1.0):
    return min(b, max(a, v))


def out(t):
    return 1 - (1 - t) ** 4


def back(t):
    return 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2


def io(t):
    return 4 * t ** 3 if t < .5 else 1 - (2 - 2 * t) ** 3 / 2


def on(u, a, d, f=out):
    return f(clamp((u - a) / d))


def num(v, lo, hi, d=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return d
    return round(clamp(float(v), lo, hi), 4)


def tidy(layers, start=True) -> list:
    """Only what can be drawn. start: the moments (keys) are counted from the start of the drawing, as they are asked for; the painter counts
    them from the moment the layer comes, so they are turned into that."""
    res = []
    for l in layers if isinstance(layers, list) else []:
        if not isinstance(l, dict) or l.get("k") not in KINDS or len(res) >= 24:
            continue
        t = num(l.get("t"), 0, LONG, 0.0)
        r = {"k": l["k"], "x": num(l.get("x"), -.5, 1.5, .5), "y": num(l.get("y"), -.5, 1.5, .5), "w": num(l.get("w"), .005, 2, .2), "h": num(l.get("h"), .005, 2, .2 if l["k"] != "circle" else num(l.get("w"), .005, 2, .2)), "t": t,
             "c": l["c"].lower() if re.fullmatch(r"#[0-9a-fA-F]{6}", str(l.get("c") or "")) else "#ffffff", "in": l.get("in") if l.get("in") in INS else "pop"}
        if re.fullmatch(r"#[0-9a-fA-F]{6}", str(l.get("c2") or "")):
            r["c2"] = l["c2"].lower()
        for n, lo, hi in (("r", 0, 1), ("a", 0, 1), ("rot", -720, 720), ("line", 0, .2)):
            v = num(l.get(n), lo, hi)
            if v or (n == "r" and v == 0):
                r[n] = v
        if num(l.get("a"), 0, 1) == 0:
            continue
        if l.get("loop") in LOOPS and l["loop"] != "none":
            r["loop"] = l["loop"]
        keys = []
        for q in l.get("keys") if isinstance(l.get("keys"), list) else []:
            at = num(q.get("t"), -LONG, LONG * 2) if isinstance(q, dict) else None
            if at is None or len(keys) >= 12:
                continue
            z = {n: num(q.get(n), lo, hi) for n, lo, hi in (("x", -.6, 1.6), ("y", -.6, 1.6), ("s", 0, 4), ("rot", -1440, 1440), ("a", 0, 1)) if num(q.get(n), lo, hi) is not None}
            if z:
                keys.append({"t": round(at - (t if start else 0), 3), **z})
        if keys:
            r["keys"] = sorted(keys, key=lambda q: q["t"])
        res.append(r)
    return res


def _key(l, n, u, d):
    q = [z for z in l.get("keys") or [] if n in z]
    if not q:
        return d
    if u <= q[0]["t"]:
        p = io(clamp(u / q[0]["t"])) if q[0]["t"] > 0 else 1
        return d + (q[0][n] - d) * p
    for a, b in zip(q, q[1:]):
        if u < b["t"]:
            return a[n] + (b[n] - a[n]) * io(clamp((u - a["t"]) / max(.01, b["t"] - a["t"])))
    return q[-1][n]


def pose(l, u, d=LONG):
    """where a layer is at the moment u: (x, y, scale, turn in radians, how much it shows), or None when it isn't there"""
    v = u - l["t"]
    if v < 0 or u >= d:
        return None
    k = l["in"]
    a = 1 if k == "none" else on(v, 0, .55, back if k in ("pop", "spin") else out)
    e = io(clamp(1 - (d - u) / .35))
    x, y, s, r = _key(l, "x", v, l["x"]), _key(l, "y", v, l["y"]), _key(l, "s", v, 1), math.radians(_key(l, "rot", v, l.get("rot", 0)))
    show = clamp(_key(l, "a", v, l.get("a", 1))) * (1 if k in ("draw", "none") else clamp(v / .2)) * (1 - e)
    z = .22 * (1 - a)
    if k == "up":
        y += z
    elif k == "down":
        y -= z
    elif k == "left":
        x += z
    elif k == "right":
        x -= z
    elif k in ("pop", "spin"):
        s *= max(0, a)
    if k == "spin":
        r -= (1 - a) * math.pi
    p = l.get("loop")
    if p == "spin":
        r += v * TAU / 5
    elif p == "float":
        y += math.sin(v * 2.2 + l["x"] * 9) * .014
    elif p == "pulse":
        s *= 1 + .05 * math.sin(v * 5)
    elif p == "swing":
        r += math.sin(v * 3) * .12
    return x, y, s, r, show


def outline(l):
    """the shape around (0,0), before it is turned and moved"""
    w, h, k = l["w"] / 2, l["h"] / 2, l["k"]
    if k in ("circle", "ring"):
        h = w if k == "ring" else h
        return [(math.cos(i / 40 * TAU) * w, math.sin(i / 40 * TAU) * h) for i in range(40)]
    if k == "line":
        h = (l.get("line") or min(l["h"], .03)) / 2
        return [(-w, -h), (w, -h), (w, h), (-w, h)]
    if k == "tri":
        return [(0, -h), (w, h), (-w, h)]
    if k == "star":
        return [(math.cos(-TAU / 4 + i / 10 * TAU) * w * (.42 if i % 2 else 1), math.sin(-TAU / 4 + i / 10 * TAU) * w * (.42 if i % 2 else 1)) for i in range(10)]
    if k == "heart":
        z = w * 2 / 2.4
        def bez(a, b, c, e, n=12):
            return [tuple((1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * b[i] + 3 * (1 - t) * t * t * c[i] + t ** 3 * e[i] for i in (0, 1)) for t in (j / n for j in range(n))]
        return bez((0, z * .9), (-z * 1.5, -z * .2), (-z * .7, -z * 1.2), (0, -z * .35)) + bez((0, -z * .35), (z * .7, -z * 1.2), (z * 1.5, -z * .2), (0, z * .9))
    r = min(l.get("r", .2) * min(l["w"], l["h"]), w, h)
    if r < .002:
        return [(-w, -h), (w, -h), (w, h), (-w, h)]
    p = []
    for cx, cy, a in ((w - r, -h + r, -TAU / 4), (w - r, h - r, 0), (-w + r, h - r, TAU / 4), (-w + r, -h + r, TAU / 2)):
        p += [(cx + math.cos(a + i / 6 * TAU / 4) * r, cy + math.sin(a + i / 6 * TAU / 4) * r) for i in range(7)]
    return p


def place(l, u, d=LONG):
    q = pose(l, u, d)
    if q is None or q[4] < .05 or q[2] <= .01:
        return None
    x, y, s, r, _ = q
    c, n = math.cos(r) * s, math.sin(r) * s
    return [(x + a * c - b * n, y + a * n + b * c) for a, b in outline(l)]


def paint(layers, u, size=360, page="#9db4c8", d=LONG):
    """one moment as a picture (BGR), at least as good as needed to say what it is"""
    import cv2
    import numpy as np
    k, rgb = 2, lambda c: tuple(int(c[i:i + 2], 16) for i in (5, 3, 1))
    im = np.zeros((size * k, size * k, 3), np.float32) + np.array(rgb(page), np.float32)
    for l in layers:
        p = place(l, u, d)
        if not p:
            continue
        pts, m = np.round(np.array(p) * size * k * 16).astype(np.int32), np.zeros(im.shape[:2], np.uint8)
        thick = l.get("line") or (.02 if l["k"] == "ring" else 0)
        if thick and l["k"] != "line":
            cv2.polylines(m, [pts], True, 255, max(1, round(thick * size * k)), cv2.LINE_AA, 4)
        else:
            cv2.fillPoly(m, [pts], 255, cv2.LINE_AA, 4)
        col = np.array(rgb(l["c"]), np.float32)
        if l.get("c2"):
            ys, xs = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32) / (size * k)
            (x0, y0), (x1, y1) = min(p, key=lambda q: q[0] + q[1]), max(p, key=lambda q: q[0] + q[1])
            n = max(1e-6, (x1 - x0) ** 2 + (y1 - y0) ** 2)
            g = np.clip(((xs - x0) * (x1 - x0) + (ys - y0) * (y1 - y0)) / n, 0, 1)[..., None]
            col = col * (1 - g) + np.array(rgb(l["c2"]), np.float32) * g
        a = (m.astype(np.float32) / 255 * pose(l, u, d)[4])[..., None]
        im = im * (1 - a) + col * a
    return cv2.resize(im.clip(0, 255).astype(np.uint8), (size, size), interpolation=cv2.INTER_AREA)


def strip(layers, times=(1.3, 2.4, 3.6), size=360) -> bytes:
    """three moments side by side, as a JPEG"""
    import cv2
    import numpy as np
    return cv2.imencode(".jpg", np.hstack([np.pad(paint(layers, t, size), ((0, 0), (0, 6), (0, 0))) for t in times]), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()


def _boxes(ps):
    return [p and (min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p), max(y for _, y in p)) for p in ps]


def measure(layers, d=LONG) -> tuple:
    """(0 to 1, what is wrong in plain English, is it good enough to be shown?)"""
    if len(layers) < 5:
        return 0.0, [f"only {len(layers)} shapes: build it from 6 to 20"], False
    bad, small = [], []
    all_in = max(l["t"] for l in layers) + .6
    if all_in > 2.0:
        small.append("the last parts come too late: all of them must be in before 1 second")
    t0 = min(all_in, 2.2)
    P = _boxes([place(l, t0, d) for l in layers])
    there = [b for b in P if b]
    if len(there) < 4:
        return .1, ["most shapes can't be seen"], False
    box = (min(b[0] for b in there), min(b[1] for b in there), max(b[2] for b in there), max(b[3] for b in there))
    big = max(box[2] - box[0], box[3] - box[1])
    if big < .4:
        bad.append(f"it is too small: it fills {big:.0%} of the page, make it 60 to 80%")
    if box[0] < -.03 or box[1] < -.03 or box[2] > 1.03 or box[3] > 1.03:
        bad.append("it goes over the edge of the page before it moves: everything between 0.05 and 0.95")
    # one thing, not pieces: which shapes touch (6% of the page is near enough: the rays of a sun, the steam of a cup)
    n, left, group = len(layers), {i for i, b in enumerate(P) if b}, []
    near = lambda a, b: a[0] - .06 <= b[2] and b[0] - .06 <= a[2] and a[1] - .06 <= b[3] and b[1] - .06 <= a[3]  # noqa: E731
    while left:
        g, todo = set(), [left.pop()]
        while todo:
            i = todo.pop()
            g.add(i)
            more = {j for j in left if near(P[i], P[j])}
            left -= more
            todo += more
        group.append(g)
    group.sort(key=len, reverse=True)
    if len(group) > 1 and sum(map(len, group[1:])) > .4 * n:
        bad.append("it is in pieces that don't touch: build one thing whose parts overlap a little")
    # what happens after everything has come
    ts = [t0 + i * (d - .45 - t0) / 60 for i in range(61)]
    Q = [[pose(l, t, d) for t in ts] for l in layers]
    far = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])  # noqa: E731
    moved = [max(far(a, q[0]) + abs(a[2] - q[0][2]) * .5 + min(1, abs(a[3] - q[0][3])) * max(l["w"], l["h"]) * .5 for a in q) for l, q in zip(layers, Q) if all(q)]
    if not moved or max(moved) < .03:
        bad.append("nothing moves: give it a movement that can be seen (keys, or loop)")
    dt = ts[1] - ts[0]
    if any(far(a, b) / dt > 3.2 for q in Q if all(q) for a, b in zip(q, q[1:]) if min(a[4], b[4]) > .12 and min(a[2], b[2]) > .05):        # what comes back unseen (steam) doesn't jump
        bad.append("something jumps: leave more time between two moments of the same part")
    main = sorted(group[0])
    pairs = [(i, j) for a, i in enumerate(main) for j in main[a + 1:] if near(P[i], P[j]) and all(Q[i]) and all(Q[j]) and not any(layers[k].get("loop") in ("spin", "swing") for k in (i, j))]
    # two parts go apart, unless one of them turns (a hand of a clock, a wing)
    apart = [1 for i, j in pairs if max(math.hypot((a[0] - b[0]) - (Q[i][0][0] - Q[j][0][0]), (a[1] - b[1]) - (Q[i][0][1] - Q[j][0][1])) for a, b in zip(Q[i], Q[j])) > .12]
    if pairs and len(apart) > len(pairs) * .4:
        bad.append("its parts come apart while it moves: parts that belong together need the same key times and the same distance")
    gone = [t for k, t in enumerate(ts[:42]) if sum(1 for q in Q if q[k] and -.02 < q[k][0] < 1.02 and -.02 < q[k][1] < 1.02) < n * .6]
    if gone:
        bad.append("it leaves the page too early: it must be seen for at least 3 of the 5 seconds")
    if len({l["c"] for l in layers}) < 2:
        small.append("one colour only: use 3 to 5, with light and shadow")
    return round(max(0.0, 1 - .35 * len(bad) - .1 * len(small)), 2), bad + small, not bad
