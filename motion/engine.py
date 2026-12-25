"""👐 The hands and body, drawn by code (no GPU, no model that makes video).

A photo becomes a puppet: the arms are cut out as layers, what was behind them is filled in, and every joint
(shoulder, elbow, wrist, neck, waist) can turn. A "score" says which gesture happens when; the sound says when the
beats are. Springs make the hand arrive a little after the elbow, and the elbow after the shoulder, as in a real body.

Everything that decides HOW it moves is data (KNOBS and gestures, plain numbers), so learn.py and Gemini can change it
without touching this code.
"""
import hashlib
import math
import os
import subprocess
import threading
import urllib.request

import cv2
import numpy as np

FPS, RATE = 25, 16000
# 6.12 a file that somebody sent can only be a file of this disk, in a known kind: never a list that points somewhere else (the same as server/media.py)
SAFE = ["-protocol_whitelist", "file,pipe,fd", "-format_whitelist", "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,wav,mp3,ogg,flac,aac,amr,aiff,caf,avi,png_pipe,jpeg_pipe,webp_pipe,image2,mjpeg"]
MODELS = os.environ.get("MOTION_MODELS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "models"))
SKIN = "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/1/selfie_multiclass_256x256.tflite"
POSE = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task"
SHA = {SKIN: "c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0", POSE: "64437af838a65d18e5ba7a0d39b465540069bc8aae8308de3e318aad31fcbc7b"}
_good = set()

# channel: (lowest, highest) in degrees; for the arms + is away from the body and up. L/R = left/right in the picture
CH = {"shL": (-15, 75), "elL": (-80, 120), "wrL": (-35, 35), "shR": (-15, 75), "elR": (-80, 120), "wrR": (-35, 35),
      "head": (-9, 9), "nod": (-6, 6), "body": (-4, 4)}
#        start, low, high, what it means (Gemini reads this)
KNOBS = {"amp": (1.0, 0.4, 1.6, "size of the arm gestures"),
         "gap": (1.5, 0.7, 3.5, "seconds between two gestures; smaller = busier hands"),
         "lead": (0.06, -0.1, 0.25, "seconds the stroke lands before the stressed syllable"),
         "hold": (0.35, 0.0, 1.2, "seconds the hands stay up after the stroke"),
         "speed": (1.0, 0.6, 1.7, "how fast each gesture is made"),
         "soft": (0.5, 0.1, 1.0, "follow-through: 0.1 stiff, 1 loose and late wrists"),
         "nod": (1.0, 0.0, 2.0, "head nods on stressed syllables"),
         "sway": (1.0, 0.0, 2.0, "slow idle movement of head and body, breathing"),
         "loud": (0.6, 0.0, 1.0, "how much louder words make bigger gestures"),
         "both": (0.5, 0.0, 1.0, "share of gestures made with both hands")}
START = {k: v[0] for k, v in KNOBS.items()}
SKIN_CUT = 0.22           # the most of an arm's outline that may run through bare skin

# A gesture is written for ONE arm (sh, el, wr) with optional head/nod/body. Keys: [when 0..1, {channel: degrees}].
# "stroke" is the moment that lands on the stressed syllable; "secs" is how long it takes without the hold.
GESTURES = {
    "beat": {"secs": 0.9, "stroke": 0.45, "keys": [[0, {}], [0.25, {"sh": 8, "el": 34, "wr": 10}], [0.45, {"sh": 5, "el": 20, "wr": -8}], [1, {}]]},
    "open": {"secs": 1.3, "stroke": 0.45, "keys": [[0, {}], [0.2, {"sh": 3, "el": 12, "wr": -6}], [0.45, {"sh": 14, "el": 42, "wr": 14}], [1, {}]]},
    "offer": {"secs": 1.2, "stroke": 0.5, "keys": [[0, {}], [0.25, {"sh": -2, "el": -10}], [0.5, {"sh": 9, "el": 30, "wr": 18, "nod": 2}], [1, {}]]},
    "double": {"secs": 1.4, "stroke": 0.35, "keys": [[0, {}], [0.2, {"sh": 7, "el": 32, "wr": 8}], [0.35, {"sh": 5, "el": 20, "wr": -8}], [0.5, {"sh": 7, "el": 31, "wr": 8}], [0.65, {"sh": 5, "el": 21, "wr": -6}], [1, {}]]},
}


def limit(p, most=int(os.environ.get("RENDER_MAX_SEC", "14400"))):
    """An ffmpeg that is fed picture by picture is stopped when its time is over (the drawing got stuck)."""
    def look():
        try:
            p.wait(timeout=most)
        except subprocess.TimeoutExpired:
            p.kill()
    threading.Thread(target=look, daemon=True).start()
    return p


def run(*a):
    subprocess.run([str(x) for x in a], check=True, stdin=subprocess.DEVNULL, timeout=1800)


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()


def model(url=POSE):
    """One fixed version of the model, and only the file whose SHA-256 is written above (looked at once by each start)."""
    os.makedirs(MODELS, exist_ok=True)
    p = os.path.join(MODELS, url.rsplit("/", 1)[1])
    if p in _good and os.path.exists(p): return p
    if not os.path.exists(p) or _sha(p) != SHA[url]:
        with urllib.request.urlopen(url, timeout=120) as r, open(p + ".part", "wb") as f:
            while b := r.read(1 << 20): f.write(b)
        if _sha(p + ".part") != SHA[url]:
            os.remove(p + ".part"); raise RuntimeError("the model file is not the expected one: " + os.path.basename(p))
        os.replace(p + ".part", p)
    _good.add(p); return p


def landmarker(video=False):
    from mediapipe.tasks import python as P
    from mediapipe.tasks.python import vision as V
    return V.PoseLandmarker.create_from_options(V.PoseLandmarkerOptions(
        base_options=P.BaseOptions(model_asset_path=model()), output_segmentation_masks=not video,
        running_mode=V.RunningMode.VIDEO if video else V.RunningMode.IMAGE))


def skin_of(im, box):
    """Bare skin of the body (arms, hands) inside a box, 0..1 for the whole picture."""
    from mediapipe.tasks import python as P
    from mediapipe.tasks.python import vision as V
    x0, y0, x1, y1 = box; seg = V.ImageSegmenter.create_from_options(V.ImageSegmenterOptions(
        base_options=P.BaseOptions(model_asset_path=model(SKIN)), output_confidence_masks=True))
    crop = np.ascontiguousarray(im[y0:y1, x0:x1]); r = seg.segment(mp_image(crop))
    m = np.squeeze(r.confidence_masks[2].numpy_view()).astype(np.float32).copy(); seg.close()
    out = np.zeros(im.shape[:2], np.float32); out[y0:y1, x0:x1] = cv2.resize(m, (x1 - x0, y1 - y0)); return out


def mp_image(bgr):
    import mediapipe as mp
    return mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))


# ------------------------------------------------------------------ the sound
def load_sound(path, most=60):
    raw = subprocess.run(["ffmpeg", "-v", "error", *SAFE, "-i", str(path), "-t", str(most), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                         check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=600).stdout
    return np.frombuffer(raw, np.float32).copy()


def hear(x):
    """Loudness for every frame (0..1), whether someone is speaking, and the stressed syllables [(time, strength)]."""
    n = max(1, int(math.ceil(len(x) / RATE * FPS))); hop = RATE // FPS
    pad = np.pad(x, (0, n * hop + hop - len(x) if n * hop + hop > len(x) else 0))
    e = np.array([np.sqrt(np.mean(pad[i * hop:(i + 1) * hop] ** 2)) for i in range(n)])
    env = np.clip(e / (np.percentile(e, 95) + 1e-6), 0, 1.3)
    k = np.hanning(7); k /= k.sum(); sm = np.convolve(np.pad(env, 3, mode="edge"), k, "valid")
    talk = np.convolve((sm > 0.12).astype(float), np.ones(9), "same") > 1
    beats = []
    for i in range(1, n - 1):
        if sm[i] >= sm[i - 1] and sm[i] > sm[i + 1] and sm[i] > 0.25:
            low = min(sm[max(0, i - 8):i + 1].min(), sm[i:i + 9].min())
            if sm[i] - low > 0.12: beats.append((i / FPS, float(min(1, sm[i] - low + 0.3 * sm[i]))))
    return {"n": n, "env": sm, "talk": talk, "beats": beats, "dur": n / FPS}


# ------------------------------------------------------------------ the score: which gesture, when
def compose(snd, knobs, gestures, taste=None, seed=0):
    """A score from the beats alone. taste = {gesture: weight} is what was learned about each gesture."""
    r = np.random.default_rng(seed); names = sorted(gestures)
    w = np.array([max(0.02, (taste or {}).get(k, 1.0)) for k in names]); out, last, prev, side = [], -9.0, None, "R"
    for t, s in snd["beats"]:
        if t - last < knobs["gap"]: continue
        near = [b for b in snd["beats"] if 0 <= b[0] - t < 0.35]           # the strongest syllable close by
        t, s = max(near, key=lambda b: b[1])
        p = w * np.array([0.15 if k == prev and len(names) > 1 else 1.0 for k in names])
        g = str(r.choice(names, p=p / p.sum()))
        if r.random() < knobs["both"]: hand = "both"
        else: side = "L" if side == "R" else "R"; hand = side
        out.append({"t": round(t, 2), "g": g, "hand": hand, "size": round(1 + knobs["loud"] * (s - 0.6), 2)}); last, prev = t, g
    return out


def _ease(a):
    return a * a * a * (10 + a * (-15 + 6 * a))          # minimum jerk: how a real hand speeds up and slows down


def curves(score, snd, knobs, gestures, seed=0):
    """Every channel for every frame, in degrees."""
    n = snd["n"]; T = np.arange(n) / FPS; c = {k: np.zeros(n) for k in CH}; tot = {k: np.zeros(n) + 1e-6 for k in CH}
    for ev in score:
        g = gestures.get(ev.get("g"))
        if not g: continue
        secs = g["secs"] / knobs["speed"]; st = g["stroke"]; size = float(ev.get("size", 1)); hold = knobs["hold"]
        t0 = float(ev["t"]) - knobs["lead"] - st * secs
        # time inside the gesture; it stands still for `hold` right after the stroke
        u = (T - t0) / secs; hu = hold / secs; u = np.where(u > st, np.maximum(st, u - hu), u)
        on = (T >= t0) & (u <= 1)
        if not on.any(): continue
        ks = g["keys"]; chans = {k for _, d in ks for k in d}
        for ch in chans:
            v = np.zeros(n)
            for (a, da), (b, db) in zip(ks, ks[1:]):
                m = on & (u >= a) & (u <= b)
                if b > a: v[m] = da.get(ch, 0) + (db.get(ch, 0) - da.get(ch, 0)) * _ease((u[m] - a) / (b - a))
            arm = ch in ("sh", "el", "wr")
            for tgt in ([ch + h for h in (("L", "R") if ev.get("hand", "both") == "both" else (ev["hand"],))] if arm else [ch]):
                late = 0 if tgt[-1] != "L" or ev.get("hand") != "both" else 2      # two hands never move exactly together
                vv = np.roll(v, late); vv[:late] = 0
                c[tgt] += vv * size * (knobs["amp"] if arm else 1.0); tot[tgt] += (np.abs(vv) > 1e-3)
    for k in c: c[k] = c[k] / np.maximum(1, tot[k])      # gestures that overlap share the arm
    r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 8); s = knobs["sway"]
    for t, st in snd["beats"]: c["nod"] += knobs["nod"] * 2.6 * st * np.exp(-0.5 * ((T - t) / 0.09) ** 2)
    talk = np.convolve(snd["talk"], np.ones(15) / 15, "same")
    c["head"] += s * (0.4 + 0.6 * talk) * (1.6 * np.sin(1.1 * T + ph[0]) + 0.9 * np.sin(2.3 * T + ph[1]))
    c["body"] += s * (0.7 * np.sin(0.7 * T + ph[2]) + 0.35 * np.sin(1.7 * T + ph[3]))
    for i, k in enumerate(("shL", "shR", "elL", "elR")): c[k] += s * (0.8 * np.sin(1.3 * T + ph[4 + i]) + 0.5 * np.sin(1.6 * T))
    # springs: shoulder first, then elbow, then wrist
    for k in c:
        w0 = {"sh": 22, "el": 17, "wr": 12}.get(k[:2], 20) * (1.35 - 0.8 * knobs["soft"]); z = 0.85 if k[:2] != "wr" else 0.65
        y = c[k][0]; v = 0.0; o = np.empty(n); dt = 1 / FPS / 4
        for i in range(n):
            for _ in range(4): v += dt * (w0 * w0 * (c[k][i] - y) - 2 * z * w0 * v); y += dt * v
            o[i] = y
        c[k] = np.clip(o, *CH[k])
    c["breath"] = s * np.sin(2 * math.pi * 0.27 * T)
    return c


# ------------------------------------------------------------------ the puppet
def _rot(p, deg, s=1.0):
    a = math.radians(deg); c, d = math.cos(a) * s, math.sin(a) * s
    return np.array([[c, -d, p[0] - c * p[0] + d * p[1]], [d, c, p[1] - d * p[0] - c * p[1]], [0, 0, 1.0]])


def _seg(P, a, b):
    d = b - a; t = np.clip(((P - a) @ d) / (d @ d + 1e-6), 0, 1)
    return np.linalg.norm(P - (a + t[..., None] * d), axis=-1), t


def _apart(a, b, c, d):
    """The smallest distance between two bones in the picture (0 = they cross)."""
    side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0: return 0.0
    return min(float(_seg(p[None], u, v)[0][0]) for p, u, v in ((a, c, d), (b, c, d), (c, a, b), (d, a, b)))


class Puppet:
    def __init__(self, photo, height=832):
        im = cv2.imread(str(photo)) if not isinstance(photo, np.ndarray) else photo
        if im is None: raise ValueError("ما نجمتش نقرا التصويرة")
        s = min(1.0, height / im.shape[0], height / im.shape[1])
        W, H = int(im.shape[1] * s) // 2 * 2, int(im.shape[0] * s) // 2 * 2
        self.im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA); self.W, self.H = W, H
        lm = landmarker(); r = lm.detect(mp_image(self.im)); lm.close()
        if not r.pose_landmarks: raise ValueError("ما لقيتش شخص واضح في التصويرة")
        L = r.pose_landmarks[0]; self.pt = lambda i: np.array([L[i].x * W, L[i].y * H])
        self.vis = lambda i: L[i].visibility
        mask = np.squeeze(r.segmentation_masks[0].numpy_view()).astype(np.float32)
        self.mask = np.clip((cv2.GaussianBlur(mask, (0, 0), 1.0) - 0.35) / 0.4, 0, 1)
        self._build()

    def glue(self):
        """The arms go back on the body, uncut: this photo tears when they move."""
        self._build(glued=True); return self

    def _build(self, glued=False):
        W, H = self.W, self.H; pt = self.pt
        a, b = pt(11), pt(12); self.sw = max(20.0, float(np.linalg.norm(a - b)))
        self.neck = (a + b) / 2; self.hip = (pt(23) + pt(24)) / 2; self.nose = pt(0)
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32); P = np.dstack([X, Y])
        sides = {}
        for sh, el, wr, i1, i2 in ((11, 13, 15, 17, 19), (12, 14, 16, 18, 20)):
            S, E, Wr = pt(sh), pt(el), pt(wr); tip = (pt(i1) + pt(i2)) / 2; tip = Wr + (tip - Wr) * 1.7
            name = "R" if S[0] > self.neck[0] else "L"
            seen = min(self.vis(el), self.vis(wr)) > 0.55 and -0.02 * W < Wr[0] < 1.02 * W and Wr[1] < 1.0 * H
            if seen: sides[name] = (S, E, Wr, tip)
        # crossed arms, a hand on the other arm, two hands together: cutting them apart tears them, so they stay on the body
        bones = [((pt(a_), pt(b_)), (pt(b_), pt(c_) + ((pt(d_) + pt(e_)) / 2 - pt(c_)) * 1.7)) for a_, b_, c_, d_, e_ in ((11, 13, 15, 17, 19), (12, 14, 16, 18, 20))]
        (u1, f1), (u2, f2) = bones
        self.tangled = min(_apart(*f1, *f2), _apart(*f1, *u2), _apart(*f2, *u1)) < 0.2 * self.sw
        self.stuck = []
        if self.tangled or glued: self.stuck = sorted(sides); sides = {}
        self.arms = {}; sw = self.sw; armsum = np.zeros((H, W), np.float32); holes = np.zeros((H, W), np.float32)
        body = [(self.neck, self.hip, 0.40 * sw), (self.neck, self.nose, 0.25 * sw), (pt(23), pt(25), 0.2 * sw), (pt(24), pt(26), 0.2 * sw)]
        dbody = np.min([_seg(P, p, q)[0] / r for p, q, r in body], axis=0)
        ys, xs = np.where(self.mask > 0.5); top, low = int(self.nose[1] - 0.5 * sw), int(self.hip[1] + 1.1 * sw)
        skin = skin_of(self.im, (max(0, xs.min() - 8), max(0, top), min(W, xs.max() + 8), min(H, low)))
        self.skipped = []
        for name, (S, E, Wr, tip) in sides.items():
            d1, t1 = _seg(P, S, E); d2, t2 = _seg(P, E, Wr); d3, _ = _seg(P, Wr, tip)
            bare = lambda d, r: float(np.median(skin[d < r * sw])) if (d < r * sw).any() else 0.0
            if bare(d3, 0.05) < 0.4: self.skipped.append(name); continue               # hand in a pocket, behind the back, or hidden
            def sleeve(d, t):                                                           # how far along the bone the sleeve goes (0 = none, 1 = all)
                on = [float(np.median(skin[(d < 0.05 * sw) & (np.abs(t - v) < 0.06)] if ((d < 0.05 * sw) & (np.abs(t - v) < 0.06)).any() else [0])) for v in np.linspace(0.05, 0.95, 10)]
                k_ = 10
                while k_ and on[k_ - 1] > 0.4: k_ -= 1
                return k_ / 10
            s1, s2 = sleeve(d1, t1), sleeve(d2, t2)
            if s2 > 0: s1 = 1.0
            in1, in2 = np.clip((s1 + 0.06 - t1) / 0.08, 0, 1), np.clip((s2 + 0.08 - t2) / 0.08, 0, 1) * (s2 > 0)
            q1, q2, q3 = d1 / (sw * (0.24 - 0.05 * t1)), d2 / (sw * (0.20 - 0.06 * t2)), d3 / (sw * 0.17)
            sk = np.clip((cv2.GaussianBlur(skin, (0, 0), 1.0) - 0.3) / 0.35, 0, 1); open_ = np.clip((dbody - 1.25) / 0.2, 0, 1)
            up = np.clip((1.45 - q1) / 0.12, 0, 1) * (q1 < dbody * 0.95 + 0.2) * np.maximum(in1, sk)     # bare arm: follow the skin, not the shirt beside it
            fo = np.clip((1.5 - q2) / 0.12, 0, 1) * np.maximum(sk, in2 * np.clip((1.15 + 0.35 * open_ - q2) / 0.12, 0, 1))
            ha = np.clip((1.9 - q3) / 0.15, 0, 1) * sk
            nearest = np.argmin(np.stack([q1, q2, q3 + 0.25]), 0)
            am = (np.choose(nearest, [up, fo, np.maximum(ha, fo * (q3 > 1.2))]) * np.maximum(self.mask, sk * (q3 < 1.9))).astype(np.float32)
            if s2 > 0.7: am = np.maximum(am, self.mask * np.clip((0.14 * sw - np.linalg.norm(P - Wr, axis=-1)) / (0.03 * sw), 0, 1)).astype(np.float32)  # cuff to hand
            n, lab = cv2.connectedComponents(cv2.dilate((am > 0.3).astype(np.uint8), np.ones((9, 9))))              # only the piece that holds the forearm
            mid = ((E + Wr) / 2).astype(int); l0 = lab[np.clip(mid[1], 0, H - 1), np.clip(mid[0], 0, W - 1)]
            if l0: am *= (lab == l0) | (am < 0.3)
            n, lab, st, _ = cv2.connectedComponentsWithStats((am > 0.15).astype(np.uint8))
            for j in range(1, n):
                if st[j, 4] < 0.03 * sw * sw: am[lab == j] = 0                          # crumbs
            in_ = (am > 0.5).astype(np.uint8); r_ = max(2, int(0.03 * sw)); ring = (cv2.dilate(in_, np.ones((2 * r_ + 1,) * 2)) > 0) & (in_ == 0) & (np.linalg.norm(P - S, axis=-1) > 0.35 * sw)
            if ring.sum() and float((skin[ring] > 0.6).mean()) > SKIN_CUT: self.skipped.append(name); self.stuck.append(name); continue
            am = cv2.GaussianBlur(am, (0, 0), 0.8)
            # how much each joint moves each pixel: 0 before the joint, 1 after it, smooth across it
            def past(J, A, B, r):
                u = (J - A) / (np.linalg.norm(J - A) + 1e-6) + (B - J) / (np.linalg.norm(B - J) + 1e-6); u /= np.linalg.norm(u) + 1e-6
                x = np.clip(((P - J) @ u) / r * 0.5 + 0.5, 0, 1); return x * x * (3 - 2 * x)
            be = np.where((d1 < d2 * 0.6) & (d1 < d3), 0, past(E, S, Wr, 0.24 * sw)); bw = np.where(d3 < d2 * 0.5, 1, past(Wr, E, tip, 0.12 * sw)) * (be > 0.99)
            be = cv2.GaussianBlur(be.astype(np.float32), (0, 0), 3); bw = cv2.GaussianBlur(bw.astype(np.float32), (0, 0), 2)
            far = ((P - S) @ ((E - S) / (np.linalg.norm(E - S) + 1e-6))) / sw; far = np.where(d1 < np.minimum(d2, d3), far, 1)
            lay = am * np.clip((far + 0.02) / 0.14, 0, 1)                               # soft at the shoulder
            holes = np.maximum(holes, am * np.clip((far - 0.14) / 0.12, 0, 1))          # the shoulder itself stays in the picture
            m = cv2.dilate((lay > 0.01).astype(np.uint8), np.ones((9, 9))) > 0          # a few pixels more, so edges stay clean
            ys, xs = np.where(m); src = np.stack([xs, ys], 1).astype(np.float32)
            tex = np.dstack([self.im.astype(np.float32), lay * 255]).astype(np.float32)
            sg = -1.0 if name == "R" else 1.0; f = Wr - E                               # an arm that is already out has less room to go
            out_ = math.degrees(math.atan2(-sg * f[0], f[1]))
            self.arms[name] = {"S": S, "E": E, "W": Wr, "tip": tip, "sign": sg, "src": src, "be": be[ys, xs], "bw": bw[ys, xs], "tex": tex,
                               "room": float(np.clip(1.05 - max(0, out_) / 110, 0.35, 1))}
            armsum = np.maximum(armsum, lay)
        # what is behind the arms: the clothes where the body is, the background elsewhere
        hole = (cv2.dilate(holes, np.ones((13, 13))) > 0.03).astype(np.uint8)
        k = 4; small = lambda m: cv2.resize(m, (W // k, H // k), interpolation=cv2.INTER_AREA)
        pm = ((cv2.dilate(self.mask, np.ones((13, 13))) > 0.1) | (cv2.dilate(holes, np.ones((21, 21))) > 0.02)).astype(np.uint8)
        bg = cv2.inpaint(small(self.im), (small(pm * 255) > 0).astype(np.uint8), 5, cv2.INPAINT_TELEA)
        bg = cv2.GaussianBlur(cv2.resize(bg, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 2)
        rest = np.clip(self.mask - armsum, 0, 1); poly = np.array([pt(11), pt(12), pt(24), pt(23)])
        c = poly.mean(0); poly = c + (poly - c) * [1.16, 1.06]
        inner = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(inner, cv2.convexHull(poly.astype(np.int32)), 1)
        for h_, k_, a_ in ((23, 25, 27), (24, 26, 28)):
            cv2.line(inner, *[tuple(int(v) for v in pt(j)) for j in (h_, k_)], 1, int(0.42 * sw))
        inner = np.maximum(inner, cv2.morphologyEx(((self.mask > 0.5) & (cv2.dilate(holes, np.ones((13, 13))) < 0.03)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9))))
        inner = cv2.GaussianBlur((inner * (self.mask > 0.5)).astype(np.float32), (0, 0), 2)
        cloth = cv2.inpaint(self.im, ((cv2.dilate(holes, np.ones((13, 13))) > 0.03) | (self.mask < 0.6)).astype(np.uint8), 4, cv2.INPAINT_TELEA) if hole.any() else self.im
        h = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 1.5)[..., None]
        fill = bg * (1 - inner[..., None]) + cloth * inner[..., None]
        self.base = self.im * (1 - h) + fill * h
        # head and body: one smooth bend of the whole picture, strongest on the person, fading out into the background
        near = cv2.GaussianBlur(cv2.dilate(rest, np.ones((25, 25))), (0, 0), 0.16 * sw)
        up = np.clip((self.neck[1] - 0.05 * sw - Y) / (0.45 * sw), 0, 1); self.whead = (near * up * up * (3 - 2 * up)).astype(np.float32)
        up = np.clip((self.hip[1] - Y) / max(1.0, self.hip[1] - self.neck[1]), 0, 1.6); self.wbody = (near * up).astype(np.float32)
        # a side whose arm stays on the body: its gestures become a soft lift of the shoulder, with no cut anywhere
        self.wsh = {}
        for j in (11, 12):
            S = pt(j); n_ = "R" if S[0] > self.neck[0] else "L"
            if n_ not in self.arms: self.wsh[n_] = (near * np.exp(-((X - S[0]) ** 2 + (Y - S[1]) ** 2) / (2 * (0.45 * sw) ** 2)) * np.clip((Y - self.nose[1]) / (0.5 * sw), 0, 1)).astype(np.float32)
        self.X, self.Y = X, Y

    @staticmethod
    def _place(a, sh, el, wr, p, be, bw):
        """Where points of the arm go when the shoulder, elbow and wrist turn (degrees)."""
        sg = a["sign"]
        def turn(p, J, deg):
            r = np.radians(deg); c_, s_ = np.cos(r), np.sin(r); d = p - J
            return np.stack([J[0] + c_ * d[:, 0] - s_ * d[:, 1], J[1] + s_ * d[:, 0] + c_ * d[:, 1]], 1)
        return turn(turn(turn(p, a["W"], bw * wr * sg), a["E"], be * el * sg), a["S"], np.full(len(p), sh * sg))

    def fit(self, c):
        """The same movement, sized to this photo: arms that are already out move less, and hands stay in the picture."""
        c = {k: v.copy() for k, v in c.items()}
        for n, a in self.arms.items():
            for j in ("sh", "el"): c[j + n] = np.where(c[j + n] > 0, c[j + n] * a["room"], c[j + n])
            one = np.ones(1)
            for i in range(len(c["head"])):
                for _ in range(12):
                    p = self._place(a, c["sh" + n][i], c["el" + n][i], c["wr" + n][i], a["tip"][None], one, one)[0]
                    x0, y0 = a["tip"]; lim = 0.03 * self.sw
                    if (min(lim, x0) <= p[0] <= max(self.W - lim, x0)) and p[1] >= min(lim, y0): break
                    for j in ("sh", "el"): c[j + n][i] *= 0.88
            for j in ("sh", "el"): c[j + n] = cv2.GaussianBlur(c[j + n][:, None], (1, 5), 0, borderType=cv2.BORDER_REPLICATE)[:, 0]
        return c

    def frame(self, c, i):
        W, H, sw = self.W, self.H, self.sw
        body, br = c["body"][i], c["breath"][i]; k = math.radians(body) * (self.hip[1] - self.neck[1])
        head = math.radians(c["head"][i]); nod = c["nod"][i] / 6 * 0.055 * sw
        dx = k * self.wbody - self.whead * head * (self.Y - self.neck[1]); dy = -0.006 * sw * br * np.minimum(self.wbody, 1) + self.whead * (nod + head * (self.X - self.neck[0]))
        for n_, w_ in self.wsh.items(): dy = dy - 0.05 * sw * float(np.clip((c["sh" + n_][i] + 0.35 * c["el" + n_][i]) / 26, -0.25, 1)) * w_
        out = cv2.remap(self.base, (self.X - dx).astype(np.float32), (self.Y - dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out = out.astype(np.float32); acc = np.zeros((H, W, 4), np.float32)
        for n, a in self.arms.items():
            q = self._place(a, c["sh" + n][i], c["el" + n][i], c["wr" + n][i], a["src"], a["be"], a["bw"]) + [k, -0.006 * sw * br]
            # every pixel of the arm says where it lands; at half size, so a stretched elbow has no gaps
            hw, hh = W // 2 + 2, H // 2 + 2; g = q / 2; g0 = np.floor(g).astype(np.int64); fr = g - g0; acc_ = np.zeros((3, hh * hw))
            for ox in (0, 1):
                for oy in (0, 1):
                    x, y = g0[:, 0] + ox, g0[:, 1] + oy; ok = (x >= 0) & (x < hw) & (y >= 0) & (y < hh)
                    w = (np.abs(1 - ox - fr[:, 0]) * np.abs(1 - oy - fr[:, 1]))[ok]; id_ = y[ok] * hw + x[ok]
                    for j, v in enumerate((w, w * a["src"][ok, 0], w * a["src"][ok, 1])): acc_[j] += np.bincount(id_, v, hh * hw)
            cov = acc_[0].reshape(hh, hw); uv = (acc_[1:] / np.maximum(acc_[0], 1e-6)).reshape(2, hh, hw).astype(np.float32)
            seen = (cov > 0.15).astype(np.uint8); uv[:, seen == 0] = -99
            mx, my = self.X / 2, self.Y / 2
            ok = cv2.remap(cv2.erode(seen, np.ones((2, 2))).astype(np.float32), mx, my, cv2.INTER_LINEAR)
            mp_ = [cv2.remap(m, mx, my, cv2.INTER_LINEAR) for m in uv]
            lay = cv2.remap(a["tex"], mp_[0], mp_[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); lay[..., 3] *= (ok > 0.99) / 255.0
            al = lay[..., 3:]
            acc[..., :3] = acc[..., :3] * (1 - al) + lay[..., :3] * al; acc[..., 3:] = 1 - (1 - acc[..., 3:]) * (1 - al)
        if self.arms:                                                        # a soft shadow under the arms
            s = cv2.resize(acc[..., 3], (W // 4, H // 4)); s = cv2.GaussianBlur(s, (0, 0), 0.02 * sw)
            out *= 1 - 0.16 * cv2.resize(np.roll(s, max(1, int(0.01 * sw)), 0), (W, H))[..., None] * np.clip(self.wbody * 2, 0, 1)[..., None]
        al = acc[..., 3:]; prem = acc[..., :3]
        return np.clip(out * (1 - al) + prem, 0, 255).astype(np.uint8)


def why_still(pup):
    return ("⚠️ اليدين لاصقين في البدن ولا في بعضهم: نخلّيوهم في بلاصتهم باش ما يتشوّهوش، ونحرّكو الأكتاف والراس والبدن. باش يتحرّكو، اختار تصويرة اليدين فيها هابطين وباعدين على البدن"
            if pup.stuck or pup.tangled else "⚠️ اليدين ما يبانوش، نحرّكو الأكتاف والراس والبدن برك")


def whole(pup, c, gem, say=print):
    """Before a whole video is drawn, Gemini looks at the photo and at the frames where the arms go furthest.
    False = the body is torn there. With no Gemini, or no answer, the engine's own checks are enough."""
    if not gem or not pup.arms: return True
    import base64
    go = sum(np.abs(c[j + n] - c[j + n][0]) for n in pup.arms for j in ("sh", "el")); far = int(np.argmax(go)); ks = sorted({far, int(np.argmax(np.where(np.abs(np.arange(len(go)) - far) > FPS, go, -1)))})
    pic = lambda im: {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(cv2.imencode(".jpg", cv2.resize(im, None, fx=min(1, 640 / pup.H), fy=min(1, 640 / pup.H), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()).decode()}}
    try:
        d = gem.ask([pic(pup.im), *[pic(pup.frame(c, k)) for k in ks], {"text": "torn check: the first picture is a photo; the others are the same photo with the arms moved by a program. "
                     "Is the body broken in any of them: an arm cut from the shoulder or elbow, a piece missing, a hole in the clothes or the body, a hand or arm twice, a stretched limb? Small soft edges are fine. "
                     'Answer JSON {"torn": true or false, "where": "a few words"}'}], 0.1)
    except Exception as e:  # noqa: BLE001
        say("⚠️ Gemini ما شافش اللقطات: " + str(e)[:80]); return True
    if not isinstance(d, dict) or d.get("torn") is not True: return True
    say("🛡️ اليدين يتشوّهو في التصويرة هذي، نخلّيوهم في بلاصتهم ونحرّكو الأكتاف والراس والبدن"); return False


def render(pup, c, sound, out, height=None, watch=None):
    c = pup.fit(c); n = len(c["head"]); W, H = pup.W, pup.H
    vf = ["-vf", f"scale=-2:{height}"] if height and height < H else []
    p = limit(subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *SAFE, "-i", str(sound),
                          "-map", "0:v", "-map", "1:a", *vf, "-t", f"{n / FPS:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE))
    try:
        for i in range(n):
            f = pup.frame(c, i); p.stdin.write(f.tobytes())
            if watch and i % 8 == 0: watch(i, n, f)
        p.stdin.close()
    except BaseException:
        p.kill(); p.wait(); raise
    if p.wait(): raise RuntimeError("ffmpeg")
    return out
