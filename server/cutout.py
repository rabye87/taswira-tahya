"""✂️ 10.2 The thing in a photo without what is around it, for any thing: a person, a cup, a shoe, a car. So it can stand on another background, have a word
behind it, and move by itself like in a studio's work (js/puppet.js, cine_print.py).

  lift     photo -> the same photo with only its subject (its edge soft where hair and glass are, its colours cleaned of the old background), and what it found
  erase    photo + a place painted with a finger -> the photo without what was there: a mistake of a generator, a cable, a passer-by. The place alone is painted
           again, at its own size, so the rest of the photo stays exactly as it was
  models   BiRefNet lite (MIT), careful: about 15 s and 7 GB on two processors; IS-Net (Apache-2.0), quick: 2 s and under 1 GB, when there is no room for the first.
           One photo at a time; the models leave the memory after some minutes, the photo is never kept."""
import os
import threading
import time
from collections import OrderedDict
from pathlib import Path

import cv2
import numpy as np

import weights

HOME = Path(os.environ.get("CUTOUT_DIR", os.path.expanduser("~/.cache/taswira-cutout")))
SIDE, REST = 1600, 240
_lock, _wait, _s, _used = threading.Lock(), threading.BoundedSemaphore(5), {}, [0.0]
_seen: OrderedDict = OrderedDict()                                                     # sha -> (what was asked, answer): the last few


class Busy(RuntimeError):
    pass


class Nothing(ValueError):
    """There is no subject in this picture: it is all one place."""


def fetch():
    for n in ("cutquick", "cutout"):
        weights.bring(n, HOME / n)


def ready() -> bool:
    return (HOME / "cutquick" / next(iter(weights.FILES["cutquick"][2]))).is_file()


def _room() -> bool:
    """is there memory for the careful one?"""
    if not (HOME / "cutout" / next(iter(weights.FILES["cutout"][2]))).is_file() or os.environ.get("CUTOUT", "") == "quick":
        return False
    import draw
    return draw._free_gb() > 8.0


def _model(name):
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
        time.sleep(30)
        if time.time() - _used[0] > REST and _lock.acquire(blocking=False):
            try:
                _s.clear()
            finally:
                _lock.release()


def _run(im, name):
    s = _model(name)
    x = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 255
    x = x - 0.5 if name == "cutquick" else (x - (0.485, 0.456, 0.406)) / (0.229, 0.224, 0.225)
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})
    if name == "cutquick":
        y = y[0][0, 0]
        lo, hi = float(y.min()), float(y.max())
        y = (y - lo) / max(hi - lo, 1e-6)
    else:
        y = 1 / (1 + np.exp(-np.clip(y[-1][0, 0], -30, 30)))
    return cv2.resize(y.astype(np.float32), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR)


def _tidy(a):
    """islands and holes: what is far from the subject and small isn't part of it"""
    m = (a > 0.4).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 2:
        big = st[1:, cv2.CC_STAT_AREA].max()
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] < big * 0.012:
                near = cv2.dilate((lab == i).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
                a = np.where(near, 0, a)
    return np.clip((a - 0.04) / 0.92, 0, 1)


def _clean(im, a):
    """the subject's own colours, also where it is half see-through (hair, the edge): without this the old background stays as a line around it.
    Each colour near the edge is the mean of the subject inside; what is behind is taken out"""
    f = im.astype(np.float32)
    for r in (0.055, 0.009):
        k = max(3, int(max(im.shape[:2]) * r)) | 1
        b = lambda x: cv2.blur(x, (k, k), borderType=cv2.BORDER_REPLICATE)                # noqa: E731
        ba = b(a)[:, :, None]
        F = b(f * a[:, :, None]) / (ba + 1e-4)
        B = b(im.astype(np.float32) * (1 - a[:, :, None])) / (1 - ba + 1e-4)
        f = np.clip(F + a[:, :, None] * (im - a[:, :, None] * F - (1 - a[:, :, None]) * B), 0, 255)
    solid = a[:, :, None] > 0.98
    return np.where(solid, im, f).astype(np.uint8)


def alpha(im, careful=None):
    """a BGR picture -> how much of each point is the subject (0..1). Nothing: there is none"""
    with _lock:
        _used[0] = time.time()
        k = 1024 / max(im.shape[:2])
        small = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
        name = "cutout" if (careful if careful is not None else _room()) else "cutquick"
        if name == "cutout":                                                         # the quick one's memory isn't needed beside it
            _s.pop("cutquick", None)
        a = _run(small, name)
        if name == "cutout":
            _s.pop("cutout", None)                                                   # 7 GB are given back at once
        _used[0] = time.time()
    a = _tidy(a)
    share = float((a > 0.5).mean())
    if share < 0.004 or share > 0.97 or float(a[a > 0.15].mean() if (a > 0.15).any() else 0) < 0.45:
        raise Nothing("no subject")
    if k < 1:                                                                         # its edge follows the big photo's own lines
        a = cv2.resize(a, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC)
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        a = np.clip(_guide(g, np.clip(a, 0, 1), max(2, int(max(im.shape[:2]) / 400)), 1e-4), 0, 1)
    return a.astype(np.float32)


def _guide(g, p, r, e):
    b = lambda x: cv2.blur(x, (2 * r + 1, 2 * r + 1))                                     # noqa: E731
    mg, mp = b(g), b(p)
    A = (b(g * p) - mg * mp) / (b(g * g) - mg * mg + e)
    return b(A) * g + b(mp - A * mg)


def lift(data: bytes) -> tuple:
    """a photo -> (WebP with only the subject, {"box": [x0,y0,x1,y1] shares of the photo, "share", "w", "h", "stands": does it touch the bottom of the photo?})"""
    import hashlib

    import alive
    k = hashlib.sha256(data).hexdigest()
    if k in _seen:
        return _seen[k]
    if not _wait.acquire(blocking=False):
        raise Busy("busy")
    try:
        im = alive.photo(data)
        h, w = im.shape[:2]
        if max(h, w) > SIDE:
            im = cv2.resize(im, None, fx=SIDE / max(h, w), fy=SIDE / max(h, w), interpolation=cv2.INTER_AREA)
            h, w = im.shape[:2]
        a = alpha(im)
        out = np.dstack([_clean(im, a), (a * 255 + 0.5).astype(np.uint8)])
        out[a < 0.004] = 0
        ys, xs = np.where(a > 0.06)
        box = [float(xs.min() / w), float(ys.min() / h), float((xs.max() + 1) / w), float((ys.max() + 1) / h)]
        ok, b = cv2.imencode(".webp", out, [cv2.IMWRITE_WEBP_QUALITY, 92])
        if not ok:
            raise RuntimeError("could not be written")
        got = b.tobytes(), {"box": [round(v, 4) for v in box], "share": round(float((a > 0.5).mean()), 4), "w": w, "h": h, "stands": bool((a[-2:] > 0.5).mean() > 0.08)}
        _seen[k] = got
        while len(_seen) > 4:
            _seen.popitem(last=False)
        return got
    finally:
        _wait.release()


def erase(im, hole, paint) -> np.ndarray:
    """what stands under the place (hole: 0..1) goes away. paint(square, hole) -> the square painted again. Each place by itself, seen with what is around it"""
    h, w = im.shape[:2]
    m = (hole > 0.35).astype(np.uint8)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, w // 160) | 1,) * 2))
    joined = cv2.dilate(m, np.ones((max(3, w // 24) | 1,) * 2, np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(joined)
    out = im.copy()
    for i in range(1, min(n, 9)):
        x, y, bw, bh = st[i, :4]
        s = min(max(h, w), max(int(max(bw, bh) * 2.1), 256))
        sx, sy = min(s, w), min(s, h)
        x0, y0 = int(np.clip(x + bw / 2 - sx / 2, 0, w - sx)), int(np.clip(y + bh / 2 - sy / 2, 0, h - sy))
        a, b = out[y0:y0 + sy, x0:x0 + sx], (m * (lab == i))[y0:y0 + sy, x0:x0 + sx].astype(np.float32)
        if b.max() < 0.5:
            continue
        r = paint(a, b)
        f = cv2.GaussianBlur(cv2.dilate(b, np.ones((3, 3), np.uint8)), (0, 0), max(1.0, s / 500))[:, :, None]
        # the light of the painted place is set to the light around it
        ring = (cv2.dilate(b, np.ones((max(3, s // 40) | 1,) * 2, np.uint8)) > 0.5) & (b < 0.5)
        if ring.sum() > 60:
            d = np.clip(a[ring].astype(np.float32).mean(0) - r[ring].astype(np.float32).mean(0), -12, 12)
            r = np.clip(r.astype(np.float32) + d, 0, 255)
        out[y0:y0 + sy, x0:x0 + sx] = (a * (1 - f) + r * f).astype(np.uint8)
    return out
