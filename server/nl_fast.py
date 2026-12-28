"""⚡ 3.8 fast lip sync: each mouth shape is drawn ONCE, then put on every frame by plain code.

The old way draws the whole face with LivePortrait on every frame that talks (~8.5 s a frame on 2 CPUs, so a minute of
video takes over two hours). Here:
  1. the new voice -> lips for every frame (the same code as nl_render: sounds heard, learned mouth model, this
     person's own opening);
  2. the lips of all frames are grouped into a small "bank" of mouth shapes (k-means, ~24); each shape is drawn ONE
     time by LivePortrait, on one reference frame of this person with the mouth shut;
  3. every frame then gets its mouth from the bank: the two nearest shapes are blended along the optical flow
     between them (no ghost), moved onto this frame's face (aligned on the nose and cheeks, which don't move when
     talking), coloured like this frame (the light changes), and laid on the lower face with a soft edge.
The time is the bank (fixed, ~3.5 min) + a few hundredths of a second a frame: a minute of video in ~6-8 minutes.
usage: nl_fast.py timeline.mp4 voice.wav out.mp4
"""
import json
import os
import sys
import time

import cv2
cv2.setNumThreads(int(os.environ.get("NL_THREADS", "2")))   # 3.8.1: no more threads than CPUs
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lipsync as L  # noqa: E402
import nl_lp as lpx  # noqa: E402
import nl_render as R  # noqa: E402
from enc import Encoder  # noqa: E402

fps = R.fps
K_MAX = int(os.environ.get("NL_BANK_K", "24"))
FF = R.FF
# landmarks (MediaPipe 478) that stay put while talking: nose bridge/base, eye corners, upper cheeks
STABLE = [1, 2, 4, 5, 6, 98, 327, 168, 197, 195, 33, 133, 263, 362, 116, 345, 50, 280, 205, 425]
# the lower face that moves with the mouth and jaw: cheeks under the nose, around the chin
LOWER = [205, 36, 142, 203, 98, 97, 2, 326, 327, 423, 371, 266, 425, 411, 416, 434, 430, 431, 262, 428, 199, 208, 32,
         211, 210, 214, 192, 187]
STEADY = float(os.environ.get("NL_STEADY", "0.2"))    # how much of the last frame (moved along the flow) each frame keeps
FIX = float(os.environ.get("NL_BANK_FIX", "0.5"))     # how much of GFPGAN's redrawn mouth each bank shape keeps
OVAL_LOW = [234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 288, 361, 323, 454]
# 7.2, the contractors' proposal 21 (and the same wish in 10, 12, 14 ... 50): the mouth as sharp as his own lips, never sharper.
# The mouth laid on a frame comes from a shape moved by the flow and mixed with the last frame, which softens the lips and teeth;
# each frame, the detail inside the new lips is measured against the detail of the real lips of that same frame, and only
# what is missing is given back (no new mouth is drawn: the mouth's own lines are made as crisp as the camera's). 0 turns it off.
DETAIL = float(os.environ.get("NL_MOUTH_DETAIL", "0.9"))
LIPS = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]


def _zone(pts, h, w, grow=1.2):
    z = np.zeros((h, w), np.uint8)
    c = pts.mean(0)
    cv2.fillPoly(z, [np.round(c + (pts - c) * grow).astype(np.int32)], 1)
    return z > 0


def _detail(x, zone):
    g = cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    lap = cv2.Laplacian(g, cv2.CV_32F)
    return float(lap[zone].var()) if zone.sum() > 40 else 0.0


def crisp(m, own, lips_new, lips_own, bank, fw):
    """The new mouth's lips and teeth given back the camera's detail: as much as the real lips of this frame have, no more."""
    if DETAIL <= 0:
        return m
    h, w = m.shape[:2]
    zn, zo = _zone(lips_new, h, w), _zone(lips_own, h, w)
    dn, do = _detail(m, zn), _detail(own, zo)
    if dn <= 0 or do <= 0:
        return m
    amt = float(np.clip(np.sqrt(DETAIL * do / dn) - 1.0, 0.0, 1.0))     # an unsharp mask of a lifts the detail ~(1+a)^2
    last = getattr(bank, "_crisp", None)
    amt = amt if last is None else 0.85 * last + 0.15 * amt               # steady in time: no pumping
    bank._crisp = amt
    bank._crisp_log = getattr(bank, "_crisp_log", []) + [round(dn / do, 3)]
    if amt < 0.02:
        return m
    s = max(0.8, 0.006 * fw)
    hp = m - cv2.GaussianBlur(m, (0, 0), s)
    hp = np.clip(np.sign(hp) * np.maximum(np.abs(hp) - 2.5, 0), -28, 28)  # the mouth's own lines, not its grain (grain would flicker)
    soft = cv2.GaussianBlur(zn.astype(np.float32), (0, 0), max(1.5, 0.012 * fw))[..., None]
    return m + amt * hp * soft


def kmeans(X, k, it=30, seed=0):
    rng = np.random.default_rng(seed)
    C = [X[rng.integers(len(X))]]
    for _ in range(1, k):                                     # k-means++ start: shapes far apart
        d = np.min(((X[:, None] - np.array(C)[None]) ** 2).sum(-1), 1)
        C.append(X[rng.choice(len(X), p=d / d.sum())] if d.sum() > 0 else X[rng.integers(len(X))])
    C = np.array(C)
    for _ in range(it):
        a = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        newC = np.array([X[a == j].mean(0) if (a == j).any() else C[j] for j in range(k)])
        if np.allclose(newC, C):
            break
        C = newC
    return C


def to_crop(pts, Af):
    return pts @ Af[:, :2].T + Af[:, 2]


def lower_mask(lc, h, w=None, grow=0.10):
    """Soft mask of the lower face (pixel coordinates of an h x w picture): from the nose's base down past the chin."""
    w = w or h
    m = np.zeros((h, w), np.float32)
    fw = float(np.linalg.norm(lc[454] - lc[234])) + 1e-6
    pts = np.vstack([lc[OVAL_LOW], lc[[205, 425]]])
    hull = cv2.convexHull(pts.astype(np.float32)).reshape(-1, 2)
    c = hull.mean(0)
    hull = (hull - c) * (1 + grow) + c
    cv2.fillConvexPoly(m, np.round(hull).astype(np.int32), 1.0)
    m[: max(0, int(lc[2, 1] - 0.05 * fw))] = 0               # nothing above the nose's base
    return cv2.GaussianBlur(m, (0, 0), max(2.0, fw * 0.045))


def match_colour(src, dst, ring):
    """src (float BGR) coloured like dst on the ring around the mouth (Lab mean and spread)."""
    sel = ring > 0.5
    if sel.sum() < 50:
        return src
    a = cv2.cvtColor(np.clip(src, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    b = cv2.cvtColor(np.clip(dst, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    for ch in range(3):
        am, as_ = a[..., ch][sel].mean(), a[..., ch][sel].std() + 1e-6
        bm, bs = b[..., ch][sel].mean(), b[..., ch][sel].std()
        s = np.clip(bs / as_, 0.7, 1.4) if ch == 0 else 1.0
        a[..., ch] = (a[..., ch] - am) * s + bm
    return cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)


def geom(l):
    """The mouth's shape in numbers: opening, width (both over the face's width), and where the nose points."""
    fw = np.linalg.norm(l[454] - l[234]) + 1e-6
    return np.array([(l[14, 1] - l[13, 1]) / fw, np.linalg.norm(l[291] - l[61]) / fw,
                     (l[1, 0] - (l[234, 0] + l[454, 0]) / 2) / fw, (l[1, 1] - l[168, 1]) / fw], np.float32)


class Bank:
    """The mouth shapes. Each one is, when possible, a REAL frame of his own video with that mouth (real lips, teeth,
    beard); LivePortrait draws only the shapes his video never made. Which shapes those are is learned as it goes:
    a few shapes are drawn first, the code learns from them how the drawing's lips turn into a mouth's opening and
    width, then predicts the rest and draws only where no frame of his would fit."""

    SEED = int(os.environ.get("NL_BANK_SEED", "5"))
    MAX_DRAW = int(os.environ.get("NL_BANK_MAX_DRAW", "12"))  # past this, a shape takes the nearest real frame (or drawn shape)
    SG = np.array([0.006, 0.015, 0.03, 0.03], np.float32)       # how far apart counts as different: opening, width, pose

    def __init__(self, ref_img, ref_lm, centers, log=print, live=None, video=None, lms=None):
        self.C = centers
        self.ref_lm = ref_lm
        k = len(centers)
        c, Af = lpx.crop(ref_img, ref_lm)
        self.Af = Af
        self.ref_crop_lm = to_crop(ref_lm, Af)
        c256 = cv2.resize(c, (256, 256), interpolation=cv2.INTER_AREA)[:, :, ::-1]
        self.x = np.expand_dims((c256 / 255.0).transpose(2, 0, 1), 0).astype(np.float32)
        self.fv = lpx.S["feature_extractor"].run(None, {"input": self.x})[0]
        self.img = [None] * k
        self.from_real = set()
        self.src = {}                                         # shape -> (his frame, its landmarks, same)
        self.drawn_lm = {}
        self.live, self.log = live, log
        self.t0 = time.time()
        self.n_drawn = 0
        G = np.array([geom(l) for l in lms]) if lms is not None else None
        ok_ = np.isfinite(G).all(1) if G is not None else None
        pose = geom(ref_lm)[2:]
        want = {}

        def best_real(g2):
            gj = np.r_[g2, pose].astype(np.float32)
            d = (((G - gj) / self.SG) ** 2).sum(1)
            d[~ok_] = 1e9
            r = int(np.argmin(d))
            return r, float(d[r])

        # 1. a few shapes far apart are drawn first (farthest-point order)
        order = [int(np.argmin(((centers - centers.mean(0)) ** 2).sum(1)))]
        while len(order) < k:
            dd = np.min(((centers[:, None] - centers[order][None]) ** 2).sum(-1), 1)
            dd[order] = -1
            order.append(int(np.argmax(dd)))
        seen_x, seen_g = [], []
        for i, j in enumerate(order):
            if G is not None and i >= self.SEED and len(seen_x) >= 3:
                # 2. predict this shape's mouth from what the drawings so far taught; a real frame fits: no drawing
                A = np.c_[np.array(seen_x), np.ones(len(seen_x))]
                lam = 1e-4 * np.eye(A.shape[1])
                Wr = np.linalg.solve(A.T @ A + lam, A.T @ np.array(seen_g))
                g2 = np.r_[centers[j], 1.0] @ Wr
                r, d = best_real(g2)
                if d < 2.0 or (self.n_drawn >= self.MAX_DRAW and d < 12.0):
                    want[j] = r
                    continue
                if self.n_drawn >= self.MAX_DRAW:          # nothing of his is near: the nearest drawn shape stands in
                    near = min((q for q in range(k) if self.img[q] is not None),
                               key=lambda q: float(((centers[q] - centers[j]) ** 2).sum()))
                    self.img[j] = self.img[near]
                    if near in self.drawn_lm:
                        self.drawn_lm[j] = self.drawn_lm[near]
                    continue
            self._draw(j)
            lj = lpx.landmarks_img(np.clip(self.img[j], 0, 255).astype(np.uint8))
            if lj is not None:
                self.drawn_lm[j] = lj
                gj = geom(lj)
                seen_x.append(centers[j])
                seen_g.append(gj[:2])
                if G is not None:
                    r, d = best_real(gj[:2])
                    if d < 4.0:
                        want[j] = r
        # 3. the real frames, read once
        if want:
            cap = cv2.VideoCapture(video)
            need, got, kk = set(want.values()), {}, 0
            while need - set(got):
                ok, f = cap.read()
                if not ok:
                    break
                if kk in need:
                    got[kk] = f
                kk += 1
            cap.release()
            for j, r in want.items():
                if r in got:
                    self.src[j] = (got[r], lms[r], lms[r])
                    self.from_real.add(j)
        for j in range(k):                                    # a shape predicted real but its frame unreadable: draw it
            if self.img[j] is None and j not in self.from_real:
                self._draw(j)
        self.real = len(self.from_real)
        log(f"REAL {self.real} of {k} shapes from his own video, {self.n_drawn} drawn, {time.time() - self.t0:.0f} s")
        if FIX > 0 and self.n_drawn:                          # each drawn shape sharpened once (teeth, lip lines)
            t1 = time.time()
            try:
                import enhance as E
                E.ensure_models()
                for j in range(k):
                    if j in self.from_real or self.img[j] is None:
                        continue
                    u8 = np.clip(self.img[j], 0, 255).astype(np.uint8)
                    lmc = self.drawn_lm.get(j)
                    if lmc is not None:
                        self.img[j] = E.FaceFix(keep=FIX, every=1)(u8, lmc, 0).astype(np.float32)
                log(f"FIX drawn shapes sharpened in {time.time() - t1:.0f} s")
            except Exception as e:  # noqa: BLE001  the soft shapes still work
                log("FIX skipped: " + str(e)[:160])

    def _draw(self, j):
        xs, xt = R._keys(lpx.S, self.x, self.C[j].reshape(6, 3).astype(np.float32), 0.0, 0.0, 0.0)
        g = lpx.S["generator"].run(None, {"feature_volume": self.fv, "source": xs, "target": xt})[0]
        self.img[j] = (g[0].transpose(1, 2, 0).clip(0, 1) * 255)[:, :, ::-1].astype(np.float32)
        self.n_drawn += 1
        self.log(f"BANK drew shape {j + 1} of {len(self.C)} ({self.n_drawn} drawn) {time.time() - self.t0:.0f}")
        if self.live:
            try:
                ok_, buf = cv2.imencode(".jpg", self.img[j].astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 75])
                open(os.path.join(self.live, "bank.part"), "wb").write(buf.tobytes())
                os.replace(os.path.join(self.live, "bank.part"), os.path.join(self.live, f"bank{j:02d}.jpg"))
            except Exception:  # noqa: BLE001
                pass

    def pick(self, y):
        """The two shapes nearest to lips y, and how far y lies from the first toward the second (0..1). The shape used
        last stays first while it is nearly as near (no flicker between two sources for the same mouth)."""
        d = ((self.C - y[None]) ** 2).sum(1)
        a, b = (int(v) for v in np.argsort(d)[:2]) if len(self.C) > 1 else (0, 0)
        last = getattr(self, "_last", None)
        if last is not None and last != a and d[last] <= d[a] * 1.3:
            a, b = last, a
        self._last = a
        ab = self.C[b] - self.C[a]
        w = float(np.clip(np.dot(y - self.C[a], ab) / (np.dot(ab, ab) + 1e-12), 0, 1)) if a != b else 0.0
        if w < 0.12:
            return a, a, 0.0
        if w > 0.88:
            return b, b, 0.0
        return a, b, w

    def source(self, j):
        """(picture, its landmarks for alignment, its landmarks for the mouth) of shape j: a frame of his video, or
        the drawn shape on the reference frame's crop."""
        if j in self.src:
            return self.src[j]
        return self.img[j], self.ref_crop_lm, self.drawn_lm.get(j, self.ref_crop_lm)


def compose(img, lm, bank, a, b, w, prev=None):
    """The mouth of shape a (moved toward shape b by w along the flow between them) onto this frame, in the frame's
    own pixels: each source (a frame of his video, or a drawn shape) is moved ONCE onto this face, aligned on the
    face parts that don't move when talking, coloured like this frame, laid on the lower face only, soft edges."""
    H, W = img.shape[:2]
    fw = float(np.linalg.norm(lm[454] - lm[234]))
    pts = np.vstack([lm[OVAL_LOW], lm[[2, 98, 327]]])
    x0, y0 = np.floor(pts.min(0) - 0.25 * fw).astype(int)
    x1, y1 = np.ceil(pts.max(0) + 0.25 * fw).astype(int)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 - x0 < 16 or y1 - y0 < 16:
        return img
    bw, bh = x1 - x0, y1 - y0
    lk = lm - [x0, y0]
    moved, masks, lips = [], [], []
    for j in ([a] if a == b else [a, b]):
        pic, l_al, l_m = bank.source(j)
        M, _ = cv2.estimateAffinePartial2D(l_al[STABLE].astype(np.float32), lk[STABLE].astype(np.float32))
        if M is None:
            return img
        moved.append(cv2.warpAffine(pic, M, (bw, bh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32))
        masks.append(lower_mask(l_m @ M[:, :2].T + M[:, 2], bh, bw))
        lips.append((l_m @ M[:, :2].T + M[:, 2])[LIPS])
    m = moved[0]
    if len(moved) == 2:
        ga = cv2.cvtColor(np.clip(moved[0], 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        gb = cv2.cvtColor(np.clip(moved[1], 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        sm = (bw // 2, bh // 2)                                   # the flow at half size: 4x faster, smooth anyway
        f = cv2.calcOpticalFlowFarneback(cv2.resize(gb, sm, interpolation=cv2.INTER_AREA), cv2.resize(ga, sm, interpolation=cv2.INTER_AREA),
                                         None, 0.5, 3, 11, 3, 5, 1.2, 0)                  # b(x) ~ a(x + f)
        f = cv2.resize(f, (bw, bh), interpolation=cv2.INTER_LINEAR) * 2.0
        gx, gy = np.meshgrid(np.arange(bw, dtype=np.float32), np.arange(bh, dtype=np.float32))
        m = cv2.remap(moved[0], gx + w * f[..., 0], gy + w * f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    mask = np.maximum(np.maximum(*masks) if len(masks) == 2 else masks[0], lower_mask(lk, bh, bw))
    own = img[y0:y1, x0:x1]
    ring = (cv2.GaussianBlur(mask, (0, 0), 6) > 0.05).astype(np.float32) - (mask > 0.9).astype(np.float32)
    m = match_colour(m, own, ring)
    if prev is not None and STEADY > 0:     # a little of the last frame, moved along the flow: no shimmer when the source changes
        pr = prev[y0:y1, x0:x1].astype(np.float32)
        sm = (bw // 2, bh // 2)
        g1_ = cv2.resize(cv2.cvtColor(np.clip(m, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY), sm, interpolation=cv2.INTER_AREA)
        g0_ = cv2.resize(cv2.cvtColor(np.clip(pr, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY), sm, interpolation=cv2.INTER_AREA)
        f = cv2.resize(cv2.calcOpticalFlowFarneback(g1_, g0_, None, 0.5, 3, 11, 3, 5, 1.2, 0), (bw, bh)) * 2.0
        gx, gy = np.meshgrid(np.arange(bw, dtype=np.float32), np.arange(bh, dtype=np.float32))
        pw = cv2.remap(pr, gx + f[..., 0], gy + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        m = m * (1 - STEADY) + pw * STEADY
    lip_new = lips[0] if len(lips) == 1 else (1 - w) * lips[0] + w * lips[1]
    m = crisp(m, own.astype(np.float32), lip_new, lk[LIPS], bank, fw)
    out = img.copy()
    out[y0:y1, x0:x1] = np.clip(own.astype(np.float32) * (1 - mask[..., None]) + m * mask[..., None], 0, 255).astype(np.uint8)
    return out


def main(tl, voice, out, live=None, lmk=None):
    t0 = time.time()
    cap = cv2.VideoCapture(tl)
    W, H = int(cap.get(3)), int(cap.get(4))
    x = L.load_voice(voice)
    n = int(round(L.video_info(tl)["dur"] * fps))
    raw = None
    if lmk and os.path.exists(lmk):                          # the landmarks the engine already found: not twice
        try:
            raw = np.load(lmk)["lmk"][:, :, :2].astype(np.float32)
        except Exception:  # noqa: BLE001
            raw = None
    lm = lpx.smooth_lm(raw if raw is not None else lpx.landmarks(tl))
    n = min(n, len(lm))
    print(f"STEP landmarks {time.time() - t0:.0f}", flush=True)
    lipY, mv, gate, info, O = R.drive(x, n, lm, cap, False)
    print("INFO", info, flush=True)
    print(f"STEP voice {time.time() - t0:.0f}", flush=True)
    closed = np.array([L.mouth_gap(l) for l in lm[:n]]) < 0.012
    draw = ~((gate[:n] < 0.03) & closed & (O[:n] < 0.01))
    X = lipY[:n].reshape(n, -1)
    Xd = X[draw] if draw.any() else X
    k = int(min(K_MAX, max(2, len(np.unique(np.round(Xd, 4), axis=0)))))
    C = kmeans(Xd.astype(np.float64), k)
    # the reference: a frame with the mouth shut, looking most like the clip's usual pose
    gaps = np.array([L.mouth_gap(l) for l in lm[:n]])
    noses = np.array([l[1] - (l[234] + l[454]) / 2 for l in lm[:n]]) / np.array(
        [[np.linalg.norm(l[454] - l[234]) + 1e-6] for l in lm[:n]])
    pose_off = np.linalg.norm(noses - np.median(noses, 0), axis=1)
    score = gaps / (gaps.std() + 1e-6) + pose_off / (pose_off.std() + 1e-6)
    kr = int(np.argmin(score))
    cap.set(1, kr)
    ok, ref = cap.read()
    cap.set(1, 0)
    print(f"PLAN bank {k} shapes for {int(draw.sum())} talking frames of {n}, reference frame {kr}", flush=True)
    bank = Bank(ref, lm[kr], C, log=lambda m: print(m, flush=True), live=live, video=tl, lms=lm[:n])
    print(f"STEP bank {time.time() - t0:.0f}", flush=True)
    enc = Encoder([FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps),
                            "-i", "-", "-c:v", "libx264", "-threads", os.environ.get("NL_THREADS", "2"), "-preset", "fast", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
    t1 = time.time()
    prev = None
    for kk in range(n):
        ok, f = cap.read()
        if not ok:
            break
        if draw[kk]:
            f = compose(f, lm[kk], bank, *bank.pick(X[kk]), prev=prev)
            prev = f
        else:
            prev = None
        enc.write(f.tobytes())
        if live and kk % 3 == 0:            # the stages page: the video as it is made
            try:
                sc = 640.0 / max(W, H)
                sm = cv2.resize(f, (int(W * sc) // 2 * 2, int(H * sc) // 2 * 2), interpolation=cv2.INTER_AREA)
                ok_, buf = cv2.imencode(".jpg", sm, [cv2.IMWRITE_JPEG_QUALITY, 72])
                tmpf = os.path.join(live, "f.part")
                open(tmpf, "wb").write(buf.tobytes())
                os.replace(tmpf, os.path.join(live, f"{kk:05d}.jpg"))
                open(tmpf, "w").write(json.dumps({"k": kk, "n": n, "t": round(time.time() - t0, 1), "drawn": bank.n_drawn,
                                                  "motion": bank.n_drawn, "made": bank.real, "fast": True}))
                os.replace(tmpf, os.path.join(live, "state.json"))
            except Exception:  # noqa: BLE001  the page is a bonus
                pass
        if kk % 25 == 0:
            print(f"FRAME {kk} {n} {round(time.time() - t0)}", flush=True)
    enc.close()
    print(f"STEP frames {time.time() - t0:.0f} ({(time.time() - t1) / max(n, 1) * 1000:.0f} ms a frame)", flush=True)
    rep = {"frames": n, "talking": int(draw.sum()), "bank": k, "real": bank.real, "ref": kr, "seconds": round(time.time() - t0)}
    if getattr(bank, "_crisp_log", None):                 # 7.2: how soft the mouth was against his real lips, before the detail came back
        rep["lips_detail"] = round(float(np.median(bank._crisp_log)), 3)
    print("DONE", json.dumps(rep), flush=True)
    return rep


if __name__ == "__main__":
    lv = os.environ.get("NL_LIVE") or None
    if lv:
        os.makedirs(lv, exist_ok=True)
    main(*sys.argv[1:4], live=lv, lmk=sys.argv[4] if len(sys.argv) > 4 else None)
