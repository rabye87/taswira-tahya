"""🌊 8.0 A real photo comes alive: what the phone needs to move it like a camera would (js/alive.js draws; nothing here makes a person up).

One photo in, a few small pictures out:
  · depth: how near every point is (Depth Anything V2 small, Apache-2.0);
  · what is water, sky, plant, person (DETR panoptic, Apache-2.0), so that the sea flows, the clouds pass and the people stay as they are;
  · behind: the photo with what stands behind the near things filled in (LaMa, Apache-2.0), only in the narrow band that a camera can uncover;
  · flow: which way each piece of water runs, read from its own streaks; where a fire, a lamp or a glint is;
  · what kind of picture it is, and what suits it.
Everything runs on this processor, one photo at a time; the photo is never written to the disk, and the last few answers leave the memory with the models."""
import base64
import math
import os
import threading
import time
from collections import OrderedDict
from pathlib import Path

import cv2
import numpy as np

import weights

SIDE, WORK, BAND = 1600, 1024, 0.045                    # the photo's long side, the maps' long side, how far a near thing may slide over what is behind it (share of the width)
HOME = Path(os.environ.get("ALIVE_DIR", os.path.expanduser("~/.cache/taswira-alive")))
REST = 600                                              # the models leave the memory after ten minutes without a photo
WATER, SKY, PLANT, PERSON = (148, 155, 178), (187,), (184, 193, 119), (1,)
PETS = tuple(range(16, 26))
BUILT = (95, 128, 151, 171, 175, 185, 191, 149, 197)
INSIDE = (107, 118, 130, 156, 176, 177, 186, 188, 189, 190, 199, 200, 180, 181, 112, 109, 62, 63, 65, 67, 70, 72)
FOOD = tuple(range(46, 62)) + (122, 196, 44, 47)
_lock, _wait, _s, _used = threading.Lock(), threading.BoundedSemaphore(6), {}, [0.0]
_seen: OrderedDict = OrderedDict()                       # sha -> answer, the last few: the same photo asked twice is answered at once


class Busy(RuntimeError):
    pass


def ready() -> bool:
    """All three models are on this disk (they come once, in the background)."""
    return all((HOME / n / f).is_file() for n in ("depth", "scene", "behind") for f in weights.FILES[n][2])


def fetch() -> None:
    for n in ("depth", "scene", "behind"):
        weights.bring(n, HOME / n)


def _model(name):
    _used[0] = time.time()
    if name not in _s:
        import onnxruntime as ort
        o = ort.SessionOptions()
        o.intra_op_num_threads = int(os.environ.get("ALIVE_THREADS", "2"))
        o.inter_op_num_threads, o.log_severity_level, o.enable_cpu_mem_arena, o.enable_mem_pattern = 1, 3, False, False
        weights.bring(name, HOME / name)
        first = not _s
        _s[name] = ort.InferenceSession(str(HOME / name / next(iter(weights.FILES[name][2]))), o, providers=["CPUExecutionProvider"])
        if first:
            threading.Thread(target=_leave, daemon=True).start()
    return _s[name]


def _leave():
    while _s:
        time.sleep(60)
        if time.time() - _used[0] > REST and _lock.acquire(blocking=False):
            try:
                _s.clear()
                _seen.clear()
            finally:
                _lock.release()


def _norm(im):
    return ((im[:, :, ::-1] / 255.0 - (0.485, 0.456, 0.406)) / (0.229, 0.224, 0.225)).astype(np.float32).transpose(2, 0, 1)[None]


def _depth(im):
    """0 far .. 1 near."""
    h, w = im.shape[:2]
    k = min(518 / min(h, w), 924 / max(h, w))
    a, b = (max(14, round(v * k / 14) * 14) for v in (h, w))
    d = _model("depth").run(None, {"pixel_values": _norm(cv2.resize(im, (b, a), interpolation=cv2.INTER_AREA))})[0][0]
    lo, hi = np.percentile(d, 0.5), np.percentile(d, 99.5)
    return np.clip((d - lo) / (hi - lo + 1e-6), 0, 1).astype(np.float32)


def _things(im):
    """class -> soft mask at a quarter of 640; the shares of the picture; the boxes of the people."""
    h, w = im.shape[:2]
    k = 640 / max(h, w)
    a, b = round(h * k), round(w * k)
    lo, bx, ms = _model("scene").run(None, {"pixel_values": _norm(cv2.resize(im, (b, a), interpolation=cv2.INTER_AREA)), "pixel_mask": np.ones((1, 64, 64), np.int64)})
    e = np.exp(lo[0] - lo[0].max(-1, keepdims=True))
    p = e / e.sum(-1, keepdims=True)
    c, q = p[:, :-1].argmax(-1), p[:, :-1].max(-1)
    keep = (q > 0.55) & (q > p[:, -1])
    c, q, bx, m = c[keep], q[keep], bx[0][keep], 1 / (1 + np.exp(-np.clip(ms[0][keep], -30, 30)))
    out, share = {}, {}
    if not len(c):
        return out, share, []
    top = (m * q[:, None, None]).argmax(0)
    for i, cl in enumerate(c):
        part = np.where((top == i) & (m[i] > 0.35), np.clip(m[i] * 1.4, 0, 1), 0).astype(np.float32)
        if part.mean() < 0.0015:
            continue
        out[int(cl)] = np.maximum(out[int(cl)], part) if int(cl) in out else part
    share = {k: float((v > 0.5).mean()) for k, v in out.items()}
    people = [[float(x) for x in (b[0] - b[2] / 2, b[1] - b[3] / 2, b[2], b[3])] for b, cl in zip(bx, c) if cl in PERSON and b[2] * b[3] > 0.004]
    return out, share, people


def _group(things, ids, size):
    m = np.zeros((8, 8), np.float32)
    for i in ids:
        if i in things:
            m = things[i] if m.shape == (8, 8) else np.maximum(m, things[i])
    return cv2.resize(m, size, interpolation=cv2.INTER_LINEAR)


def _tight(mask, guide, r=12, eps=1e-3):
    """A coarse mask gets the picture's own outlines."""
    return np.clip(cv2.ximgproc.guidedFilter(guide, mask, r, eps), 0, 1)


def _crisp(d, guide):
    """The slopes at the outlines become steps: a thing ends where it ends in the photo."""
    d = cv2.morphologyEx(d, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) if d.shape[0] > 200 else d        # specks of sky between the leaves are leaves
    d = cv2.ximgproc.jointBilateralFilter(guide, d, 9, 0.12, 4)
    for _ in range(2):
        k = np.ones((5, 5), np.uint8)
        lo, hi = cv2.erode(d, k), cv2.dilate(d, k)
        step = np.where(d - lo < hi - d, lo, hi)
        w = np.clip((hi - lo - 0.05) / 0.06, 0, 1)
        d = d * (1 - w) + step * w
    return cv2.medianBlur((d * 255).astype(np.uint8), 5).astype(np.float32) / 255 * 0.5 + cv2.GaussianBlur(d, (0, 0), 0.8) * 0.5


def _under(d, reach, slope):
    """For every point: the depth of what is near it and behind it. slope: how fast plain ground may rise without being called a thing."""
    k = np.ones((3, 3), np.uint8)
    m = d.copy()
    for _ in range(reach):
        m = np.minimum(m, cv2.erode(m, k) + slope)
    return m


def _fringe(d, hole, guide):
    """Hair, leaves and soft outlines stick out of the thing they belong to: a narrow ring around it goes with it, seen through as much as the photo itself says."""
    r = max(3, round(min(d.shape) * 0.011))
    ell = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))  # noqa: E731
    ahead = cv2.dilate(np.where(hole > 0.5, d, 0).astype(np.float32), ell(r))
    ring = (ahead - d > 0.06).astype(np.float32)
    ring = cv2.morphologyEx(ring, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if ring.mean() < 1e-4:
        return d, np.ones_like(d), ring
    a = cv2.ximgproc.guidedFilter(guide, 1 - ring, r, 2e-4).clip(0, 1)
    a = np.clip((a - 0.06) / 0.86, 0, 1)
    zone = cv2.GaussianBlur(cv2.dilate(ring, ell(max(2, r // 2))), (0, 0), 1.5)
    far = cv2.erode(1 - ring, ell(1))                         # the outer end of the ring is nothing any more
    end = cv2.GaussianBlur(np.where((ring > 0.5) | (hole > 0.5), 1, 0).astype(np.float32), (0, 0), 1.6)
    a = a * np.where(ring > 0.5, np.clip(end * 2 - 0.9, 0, 1), 1)
    soft = 1 - (1 - a) * np.where(far > 0.5, zone, 1) * ((ring > 0.5) | (hole > 0.5))
    return np.where(ring > 0.5, np.maximum(ahead, d), d).astype(np.float32), soft.astype(np.float32), cv2.dilate(ring, ell(max(1, r // 3)))


def _fill(im, hole):
    """What stands behind, painted by LaMa (512 x 512 at a time): the picture in one or two squares."""
    h, w = im.shape[:2]
    out = im.copy()
    s, long = min(h, w), max(h, w)
    n = 1 if long / s <= 1.62 else 2 if long / s <= 2.2 else 3      # one square: the whole picture, a little squeezed
    for i in range(n):
        o = round((long - s) * i / max(1, n - 1))
        y, x = (o, 0) if h >= w else (0, o)
        eh, ew = (h, w) if n == 1 else (s, s)
        a, b = out[y:y + eh, x:x + ew], hole[y:y + eh, x:x + ew]
        if b.max() < 0.5:
            continue
        g = cv2.resize(a, (512, 512), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32).transpose(2, 0, 1)[None] / 255
        z = (cv2.resize(b, (512, 512), interpolation=cv2.INTER_LINEAR) > 0.02).astype(np.float32)[None, None]
        sess = _model("behind")
        r = sess.run(None, dict(zip([q.name for q in sess.get_inputs()], (g, z))))[0][0].transpose(1, 2, 0)[:, :, ::-1]
        r = cv2.resize(np.clip(r, 0, 255).astype(np.uint8), (ew, eh), interpolation=cv2.INTER_CUBIC)
        f = cv2.GaussianBlur(cv2.dilate(b, np.ones((3, 3), np.uint8)), (0, 0), 1.2)[:, :, None]
        out[y:y + eh, x:x + ew] = (a * (1 - f) + r * f).astype(np.uint8)
        hole = hole.copy()
        hole[y:y + eh, x:x + ew] = 0
    return out


def _streams(gray, water, d):
    """Which way the water runs. Its streaks say the line, gravity says the end of it; a sea has no streaks and comes towards us."""
    g = cv2.GaussianBlur(gray, (0, 0), 1.2)
    x, y = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    xx, yy, xy, m = (cv2.GaussianBlur(v * water, (0, 0), 14) for v in (x * x, y * y, x * y, np.ones_like(gray)))
    ang = 0.5 * np.arctan2(2 * xy, xx - yy) + math.pi / 2                             # along the streaks
    clear = np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) / (xx + yy + 1e-6) * np.clip(m * 4, 0, 1)
    dx, dy = np.cos(ang), np.sin(ang)
    turn = np.where(dy < 0, -1.0, 1.0)
    dx, dy = dx * turn, dy * turn
    steep = np.abs(dy)                                                                # 1: it falls, 0: lines that lie flat (waves)
    w = water > 0.5
    if not w.any():
        return np.zeros_like(gray), np.zeros_like(gray), 0.0
    falls = float(np.average(steep[w], weights=clear[w] + 1e-6) * min(1.0, 2.2 * float(clear[w].mean())))
    k = np.clip((steep - 0.45) / 0.25, 0, 1) * np.clip(clear * 2.2, 0, 1)
    fx, fy = dx * k, dy * k + (1 - k) * 0.35
    c = (np.clip(clear * m, 0, 1) + 0.03).astype(np.float32)                          # where the streaks are faint, the clear ones around them say it
    n = cv2.GaussianBlur(c, (0, 0), 22) + 1e-6
    fx, fy = (cv2.GaussianBlur((f * c).astype(np.float32), (0, 0), 22) / n for f in (fx, fy))
    return fx, fy, falls


def _flames(im, d):
    """Fire: bright, orange to yellow, in a darker picture."""
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    dark = float(np.mean(hsv[:, :, 2]) / 255)
    hot = ((hsv[:, :, 0] < 28) & (hsv[:, :, 1] > 110) & (hsv[:, :, 2] > 190)).astype(np.float32)
    m = cv2.GaussianBlur(hot, (0, 0), 5)
    if dark >= 0.32 or not 0.004 < hot.mean() < 0.35:
        return np.zeros_like(m)
    warm = ((hsv[:, :, 0] < 28) & (hsv[:, :, 1] > 90) & (hsv[:, :, 2] > 120)).astype(np.float32)          # the sparks that rise above it: many warm points close together
    n = max(6, im.shape[0] // 60)
    rise = np.clip((cv2.GaussianBlur(warm, (0, 0), n) - 0.03) / 0.12, 0, 1)
    near = cv2.dilate((m > 0.3).astype(np.uint8), np.ones((n * 26, n * 6), np.uint8), anchor=(n * 3, 1))  # upwards only
    return np.clip(np.maximum(m * 1.5, rise * cv2.GaussianBlur(near.astype(np.float32), (0, 0), n) * 0.5), 0, 1)


def _lamps(gray):
    """Small lights and glints: much brighter than what is around them."""
    big = cv2.GaussianBlur(gray, (0, 0), 9)
    return np.clip((gray - big - 0.22) * 4, 0, 1) * (gray > 0.72)


def _kind(share, falls, fire, lamps, dark, clouds):
    has = lambda ids: sum(share.get(i, 0) for i in ids)  # noqa: E731
    people, water, sky, plant, built, inside, food = (has(g) for g in (PERSON, WATER, SKY, PLANT, BUILT, INSIDE, FOOD))
    if people > 0.12:
        return "person"
    if fire > 0.004:
        return "fire"
    if water > 0.07:
        return "fall" if falls > 0.42 else "sea"
    if has(PETS) > 0.08:
        return "pet"
    if food > 0.12:
        return "food"
    if dark < 0.3 and lamps > 0.002:
        return "night"
    if sky > 0.3 and clouds > 0.03 and built < 0.25:
        return "sky"
    if plant > 0.3:
        return "nature"
    if built > 0.18:
        return "city"
    return "inside" if inside > 0.35 else "thing"


# what suits each kind to begin with (js/alive.js learns the person's own taste from there): camera, how much, what moves by itself
SUITS = {"person": ("float", 0.8), "fire": ("push", 0.8), "fall": ("rise", 0.9), "sea": ("push", 1.0), "pet": ("orbit", 0.8), "food": ("orbit", 0.9), "night": ("slide", 1.0),
         "sky": ("rise", 1.0), "nature": ("push", 1.0), "city": ("slide", 1.0), "inside": ("push", 1.0), "thing": ("orbit", 0.9)}


def _png(a, q=None):
    ok, b = cv2.imencode(".webp" if q else ".png", a, [cv2.IMWRITE_WEBP_QUALITY, q] if q else [cv2.IMWRITE_PNG_COMPRESSION, 6])
    return base64.b64encode(b.tobytes()).decode()


def look(im) -> dict:
    """im: BGR, already upright, its long side at most SIDE."""
    t0 = time.time()
    H, W = im.shape[:2]
    k = min(1.0, WORK / max(H, W))
    w, h = round(W * k), round(H * k)
    small = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA) if k < 1 else im
    guide = small.astype(np.float32) / 255
    gray = cv2.cvtColor(guide, cv2.COLOR_BGR2GRAY)
    d = cv2.resize(_depth(small), (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    things, share, people = _things(small)
    t1 = time.time()
    d = _crisp(d, guide)
    person, water, sky, plant = (_group(things, g, (w, h)) for g in (PERSON, WATER, SKY, PLANT))
    if person.max() > 0.5:                                    # a person is almost flat: the face keeps its shape whatever the camera does
        n, lab, st, _ = cv2.connectedComponentsWithStats((person > 0.5).astype(np.uint8))
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] > 0.002 * w * h:
                p = lab == i
                m = float(np.median(d[p]))
                d[p] = m + (d[p] - m) * 0.25
    d = np.where(sky > 0.6, np.minimum(d, 0.02), d).astype(np.float32)
    reach, slope = max(4, round(BAND * min(w, h) / 2)), 3.2 / max(h, w) * 2
    half = cv2.resize(d, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    under = cv2.resize(_under(half, reach, slope), (w, h), interpolation=cv2.INTER_LINEAR)
    jump = d - under
    hole = np.clip((jump - 0.05) / 0.03, 0, 1).astype(np.float32)
    hole = cv2.morphologyEx(hole, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    hole = cv2.dilate(hole, np.ones((5, 5), np.uint8))
    back = np.where(hole > 0.02, np.minimum(d, under), d)
    f = cv2.GaussianBlur(hole, (0, 0), 3)
    back = back * (1 - f) + cv2.GaussianBlur(back, (0, 0), 5) * f
    near, soft, fringe = _fringe(d, hole, guide)
    hole = np.maximum(hole, fringe)
    plate = _fill(im, cv2.resize(hole, (W, H), interpolation=cv2.INTER_LINEAR)) if hole.mean() > 0.0005 else im
    if fringe.max() > 0.5:                                    # in the ring: what looks like what stands behind is what stands behind
        odd = np.abs(guide - cv2.resize(plate, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255).max(2)
        odd = cv2.GaussianBlur(np.clip((odd - 0.025) / 0.1, 0, 1), (0, 0), 0.8)
        soft = np.where(near > d + 0.03, soft * odd, soft)
    t2 = time.time()
    water, sky, plant = (_tight(m, guide) * (1 - person) for m in (water, sky, plant))
    if sky.max() > 0.5:                                       # wires, poles, birds and roofs in the sky stand still: only what looks like the sky around it moves
        m = cv2.medianBlur((gray * 255).astype(np.uint8), 31).astype(np.float32) / 255
        odd = np.clip((np.maximum(m - gray, np.abs(gray - cv2.GaussianBlur(gray, (0, 0), 2)) * 1.6) - 0.07) / 0.08, 0, 1)
        sky = sky * (1 - cv2.GaussianBlur(cv2.dilate(odd, np.ones((7, 7), np.uint8)), (0, 0), 1.5))
    fx, fy, falls = _streams(gray, water, d)
    fire, lamps = _flames(small, d), _lamps(gray) * (1 - person)
    if (fire > 0.6).mean() < lamps.mean() * 3:                        # many small orange lights are a town at night, not a fire
        fire = np.zeros_like(fire)
    dark = float(gray.mean())
    clouds = float(np.abs(gray - cv2.GaussianBlur(gray, (0, 0), 12))[sky > 0.6].mean()) * 4 if (sky > 0.6).mean() > 0.02 else 0.0
    kind = _kind(share, falls, float((fire > 0.6).mean()), float(lamps.mean()), dark, clouds)
    s = min(1.0, 640 / max(w, h))
    q = (max(1, round(w * s)), max(1, round(h * s)))
    r = lambda a: cv2.resize(np.asarray(a, np.float32), q, interpolation=cv2.INTER_AREA)  # noqa: E731
    u8 = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)  # noqa: E731
    maps = np.dstack([u8(soft), u8(back), u8(near)])          # as RGB on the phone: near, what is behind, how solid the near thing is
    live = np.dstack([u8(r(plant)), u8(r(sky)), u8(r(water))])
    flow = np.dstack([u8(np.maximum(r(fire), r(lamps) * 0.49)), u8(r(fy) * 0.5 + 0.5), u8(r(fx) * 0.5 + 0.5)])
    cam, much = SUITS[kind]
    can = {"water": share_of(water), "sky": share_of(sky) if clouds > 0.02 else 0.0, "plant": share_of(plant), "fire": float(fire.mean()), "lamp": float(lamps.mean())}
    ok, j = cv2.imencode(".jpg", plate, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return {"v": 1, "w": W, "h": H, "kind": kind, "cam": cam, "much": much, "can": {a: round(b, 4) for a, b in can.items()}, "falls": round(falls, 2), "people": [[round(x, 3) for x in p] for p in people[:12]],
            "deep": round(float(np.percentile(d, 95) - np.percentile(d, 5)), 3), "maps": _png(maps), "live": _png(live, 92), "flow": _png(flow, 92),
            "plate": base64.b64encode(j.tobytes()).decode(), "sec": [round(t1 - t0, 2), round(t2 - t1, 2), round(time.time() - t2, 2)]}


def share_of(m):
    return float((m > 0.5).mean())


def photo(data: bytes):
    """The bytes somebody sent -> the picture, upright, at most SIDE long. media.Bad when it can't be one."""
    import io

    import media
    from PIL import Image, ImageOps
    media.kind(data, media.PHOTO)
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as im:
            if im.size[0] * im.size[1] > 40_000_000 or min(im.size) < 64 or max(im.size) / min(im.size) > 4:
                raise media.Bad("the photo is too big, too small or too long", 413)
            im.draft("RGB", (SIDE, SIDE))
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((SIDE, SIDE), Image.LANCZOS)
            return np.asarray(im)[:, :, ::-1].copy()
    except media.Bad:
        raise
    except Exception:  # noqa: BLE001
        raise media.Bad("the photo is damaged", 422)


def make(data: bytes) -> dict:
    import hashlib
    key = hashlib.sha256(data).hexdigest()
    if key in _seen:
        return _seen[key]
    if not _wait.acquire(blocking=False):
        raise Busy("busy")
    try:
        im = photo(data)
        with _lock:
            if key not in _seen:
                _seen[key] = look(im)
                while len(_seen) > 6:
                    _seen.popitem(last=False)
            return _seen[key]
    finally:
        _wait.release()


def without(data: bytes, hole: bytes) -> bytes:
    """10.1 the photo without its subject (white in the second picture), as a JPEG. The place is painted by the same small painter as above"""
    if not _wait.acquire(blocking=False):
        raise Busy("busy")
    try:
        im, m = photo(data), photo(hole)
        if abs(im.shape[0] / im.shape[1] - m.shape[0] / m.shape[1]) > 0.05:
            import media
            raise media.Bad("the two pictures have not the same shape", 422)
        m = cv2.resize(m[:, :, 1], (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255
        if not 0.002 < float((m > 0.5).mean()) < 0.95:
            import media
            raise media.Bad("nothing to take away", 422)
        with _lock:
            out = _fill(im, (m > 0.3).astype(np.float32))
        return cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()
    finally:
        _wait.release()
