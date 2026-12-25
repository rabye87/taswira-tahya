"""✨ 3.1 «حسّن»: a photo or a video made sharper and cleaner, up to 4K, graded like a colourist would, on the CPU, free.

   1. 🧹 the frame is cleaned at a working size (720 x 1280 at most): compression blocks and noise go (light temporal denoise)
   2. 🙂 the face is repaired: GFPGAN redraws it on a 512 crop, and only part of it is kept (the person stays the person),
      graded back to the frame's own tone, softly blended into the frame
   3. 🔎 an upscaler (Clear Reality x4, a small SPAN network, ~1.7 MB) draws the frame four times larger, then it is brought
      down to the size asked for (4K = 3840 on the long side), which also hides what the network got wrong
   4. 🎨 one grade for the whole clip, worked out from frames across it (so the colour never flickers): white balance,
      black and white points, exposure, a film-like curve, vibrance that leaves the skin alone, and a "look"
      (natural / cinema / warm). It is a 3D LUT, applied by ffmpeg while encoding; local contrast at the working size
   5. 📦 H.264 High, a bitrate that keeps the file under Telegram's 50 MB; the voice is copied as it was
"""
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request

import cv2
import numpy as np

import lipsync as L
import media

_FF = "https://github.com/facefusion/facefusion-assets/releases/download/models-3.0.0/"
FILES = {"clear_reality_x4.onnx": (_FF + "clear_reality_x4.onnx", "bbce9d5a653281cfae07788d620bd4ec45712709bdf6349a06a893159efd97ce")}
THREADS = int(os.environ.get("ENH_THREADS", os.environ.get("NL_THREADS", "2")))
WORK = {"4k": 1280, "2k": 960, "hd": 720}                   # the working size's long side (the upscaler's input), per size
MAX_SEC = float(os.environ.get("ENH_MAX_SEC", "30"))
TG_MAX = 47e6                                                # a little under Telegram's 50 MB for a bot
SIZES = {"4k": 3840, "2k": 2560, "hd": 1920}
LOOKS = ("natural", "cinema", "warm")
_lock = threading.Lock()
_S = {}


# ------------------------------------------------------------------ models
def ensure_models():
    with _lock:
        L.ensure_models()                                    # GFPGAN and the face landmarker come with the engine
        for name, (url, sha) in FILES.items():
            path = os.path.join(L.MODELS, name)
            if os.path.exists(path + ".ok"):
                continue
            if os.path.exists(path) and L._sha(path) == sha:
                open(path + ".ok", "w").write(sha)
                continue
            tmp = path + ".part"
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if L._sha(tmp) != sha:
                os.remove(tmp)
                raise RuntimeError(f"{name}: the download does not match its SHA-256")
            os.replace(tmp, path)
            open(path + ".ok", "w").write(sha)
    return True


def _sess(name):
    if name not in _S:
        import onnxruntime as ort
        so = ort.SessionOptions()
        so.intra_op_num_threads = THREADS
        so.inter_op_num_threads = 1
        so.log_severity_level = 3
        _S[name] = ort.InferenceSession(os.path.join(L.MODELS, name), so, providers=["CPUExecutionProvider"])
    return _S[name]


def upscale4(img, tile=320, pad=12):
    """The frame four times larger, in tiles with an overlap (no seams)."""
    s = _sess("clear_reality_x4.onnx")
    inp = s.get_inputs()[0].name
    x = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    h, w = x.shape[:2]
    out = np.empty((h * 4, w * 4, 3), np.float32)
    for y0 in range(0, h, tile):
        for x0 in range(0, w, tile):
            y1, x1 = min(y0 + tile, h), min(x0 + tile, w)
            a, b, c, d = max(0, y0 - pad), max(0, x0 - pad), min(h, y1 + pad), min(w, x1 + pad)
            o = s.run(None, {inp: np.ascontiguousarray(x[a:c, b:d].transpose(2, 0, 1)[None])})[0][0].transpose(1, 2, 0)
            out[y0 * 4:y1 * 4, x0 * 4:x1 * 4] = o[(y0 - a) * 4:(y1 - a) * 4, (x0 - b) * 4:(x1 - b) * 4]
    return cv2.cvtColor((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR)


# ------------------------------------------------------------------ 🙂 the face
def _face_mask():
    m = np.zeros((512, 512), np.float32)
    cv2.ellipse(m, (256, 262), (178, 214), 0, 0, 360, 1.0, -1)       # the face in GFPGAN's 512 crop, hair line to chin
    return cv2.GaussianBlur(m, (0, 0), 18)


class FaceFix:
    """GFPGAN on the face, `keep` of it mixed into the frame (0.5 = half the repaired face, half the person's own).
    GFPGAN is the slow part, so it runs again only when the face in its crop has changed enough since the last run
    (or every `every` frames); in between, the repaired detail of the last run is kept and the frame's own change since
    then (the mouth talking, the eyes) is added to it at full strength, so nothing lags."""
    def __init__(self, keep=0.42, every=3, tol=6.0):
        self.keep, self.every, self.tol = keep, every, tol
        self.ref = None                       # (crop at the last GFPGAN run, its repaired face, frame number)
        self.prev = None
        self.runs = 0
        self.mask = _face_mask()

    def __call__(self, img, lm, k):
        H, W = img.shape[:2]
        Mx = cv2.estimateAffinePartial2D(L.five(lm), L.FFHQ, method=cv2.LMEDS)[0]
        if Mx is None:
            self.ref = self.prev = None
            return img
        crop = cv2.warpAffine(img, Mx, (512, 512), borderMode=cv2.BORDER_REPLICATE, flags=cv2.INTER_AREA)
        change = 1e9 if self.ref is None else float(np.abs(crop.astype(np.int16) - self.ref[0]).mean())
        if self.ref is None or change > self.tol or k - self.ref[2] >= self.every:
            g = L.gfpgan(_sess("gfpgan_1.4.onnx"), crop)
            g = L.colour_match(g, crop, self.mask > 0.5)
            # the person's own skin: GFPGAN's finest layer (its smooth, made-up pores) swapped for half of the person's own
            gf_, cf_ = g.astype(np.float32), crop.astype(np.float32)
            g = np.clip(gf_ - 0.6 * (gf_ - cv2.GaussianBlur(gf_, (0, 0), 1.6))
                        + 0.6 * (cf_ - cv2.GaussianBlur(cf_, (0, 0), 1.6)), 0, 255).astype(np.uint8)
            self.ref = (crop.astype(np.int16), g.astype(np.int16), k)
            self.runs += 1
            face = g
        else:
            face = np.clip(self.ref[1] + (crop.astype(np.int16) - self.ref[0]), 0, 255).astype(np.uint8)
        if self.prev is not None:                                     # a little of the last frame: no shimmer
            face = cv2.addWeighted(face, 0.85, self.prev, 0.15, 0)
        self.prev = face
        Mi = cv2.invertAffineTransform(Mx)
        back = cv2.warpAffine(face, Mi, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        m = cv2.warpAffine(self.mask, Mi, (W, H), flags=cv2.INTER_LINEAR)[..., None] * self.keep
        return np.clip(img * (1 - m) + back * m + 0.5, 0, 255).astype(np.uint8)

    def lost(self):
        self.ref = self.prev = None


# ------------------------------------------------------------------ 🎨 the grade
def _lum(x):
    return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722


def measure(frames_rgb):
    """What the clip needs, from small frames across it (RGB 0..1)."""
    px = np.concatenate([f.reshape(-1, 3) for f in frames_rgb])
    y = _lum(px)
    lo, hi = np.percentile(y, 0.4), np.percentile(y, 99.6)
    mx, mn = px.max(1), px.min(1)
    sat = (mx - mn) / (mx + 1e-4)
    grey = (y > 0.12) & (y < 0.92) & (sat < 0.22)
    if grey.sum() < 500:
        grey = (y > 0.12) & (y < 0.92)
    g = px[grey].mean(0) if grey.any() else np.full(3, 0.5)
    gains = np.clip(g.mean() / (g + 1e-4), 0.9, 1.1)
    gains = 1 + 0.4 * (gains - 1)                                     # part of the cast only: the scene and the skin keep their warmth
    yn = np.clip((y - lo) / max(1e-3, hi - lo), 1e-3, 1)
    mid = float(np.exp(np.log(yn).mean()))                            # the mid-tone, after the levels
    gamma = float(np.clip(np.log(0.36) / np.log(max(mid, 1e-3)), 0.86, 1.2))
    return {"lo": float(max(0.0, min(lo, 0.08))), "hi": float(min(1.0, max(hi, 0.85))), "gains": gains.round(4).tolist(),
            "gamma": round(gamma, 4), "sat": float(np.median(sat))}


def grade_fn(p, look="natural"):
    """The grade as a function on RGB 0..1 (vectorised), built from measure()."""
    gains = np.array(p["gains"], np.float32)
    lo, hi, gm = p["lo"], p["hi"], p["gamma"]
    vib = 0.22 if p["sat"] < 0.25 else 0.12

    def f(x):
        x = x * gains
        # the tone is worked on the light alone, and the colours follow it (a curve on each channel would wash them out)
        y0 = _lum(x)[..., None]
        y = np.clip((y0 - lo) / (hi - lo), 0, 1.0) ** gm
        s_ = y * y * (3 - 2 * y)                                       # film-like curve: a soft S around the middle
        y = y + 0.42 * (s_ - y)
        x = x * (y / np.maximum(y0, 1e-4))
        mx = x.max(-1, keepdims=True)                                 # past white: towards white, not a colour clip
        over = mx > 1
        x = np.where(over, y + (x - y) * np.clip((1 - y) / np.maximum(mx - y, 1e-4), 0, 1), x)
        mx, mn = x.max(-1, keepdims=True), x.min(-1, keepdims=True)
        sat = (mx - mn) / (mx + 1e-4)
        # skin (red over green over blue, warm hue) is left almost as it is; the rest gets vibrance
        r, g_, b = x[..., 0:1], x[..., 1:2], x[..., 2:3]
        skin = np.clip((r - g_) * 6, 0, 1) * np.clip((g_ - b) * 6, 0, 1) * np.clip(1.6 - sat * 2.5, 0, 1)
        amt = vib * (1 - sat) * (1 - 0.6 * skin) + 0.05 * skin           # the skin keeps (a touch more of) its colour
        x = y + (x - y) * (1 + amt)
        if look == "cinema":                                          # teal shadows, warm highlights, a bit of film fade
            w = np.clip(1 - y * 2.2, 0, 1)
            hl = np.clip(y * 2 - 1, 0, 1)
            x = x + w * np.array([-0.035, 0.012, 0.045]) + hl * np.array([0.035, 0.012, -0.03])
            x = 0.025 + x * 0.96
            yy = _lum(x)[..., None]
            x = yy + (x - yy) * 0.93
        elif look == "warm":
            x = x * np.array([1.045, 1.005, 0.94]) + 0.01
        return np.clip(x, 0, 1)
    return f


def write_cube(f, path, n=33):
    r = np.linspace(0, 1, n, dtype=np.float32)
    b, g, rr = np.meshgrid(r, r, r, indexing="ij")                   # .cube: red changes fastest
    out = f(np.stack([rr, g, b], -1).reshape(-1, 3))
    with open(path, "w") as fh:
        fh.write(f"LUT_3D_SIZE {n}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n")
        fh.write("\n".join(f"{a:.5f} {c:.5f} {d:.5f}" for a, c, d in out))
    return path


def clarity(img, amt=0.28):
    """Local contrast on the light only (the colours stay): the picture gets depth. The wide blur is worked out on a
    quarter-size copy (the same result, a tenth of the time)."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l_ = lab[..., 0].astype(np.float32)
    h, w = l_.shape
    q = cv2.resize(l_, (max(8, w // 4), max(8, h // 4)), interpolation=cv2.INTER_AREA)
    q = cv2.GaussianBlur(q, (0, 0), max(2.0, max(h, w) / 256))
    base = cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR)
    d = l_ - base
    d = d / (1 + np.abs(d) / 40)                                      # big edges get less: no halos
    lab[..., 0] = np.clip(l_ + amt * d, 0, 255).astype(np.uint8)
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


# ------------------------------------------------------------------ sizes
def out_size(w, h, size):
    if size == "orig":                       # 3.3 «لوّن برك»: the same size, only the colours and the clean-up
        return int(w) // 2 * 2, int(h) // 2 * 2
    long_ = SIZES.get(size, 3840)
    s = long_ / max(w, h)
    return int(round(w * s / 2)) * 2, int(round(h * s / 2)) * 2


def work_size(w, h, size="4k"):
    s = min(1.0, (1920 if size == "orig" else WORK.get(size, 1280)) / max(w, h))
    return int(w * s) // 2 * 2, int(h * s) // 2 * 2


# ------------------------------------------------------------------ 🧽 3.3 a watermark off (the owner's own videos)
ZONES = {"tl": (0, 0, .5, .3), "tr": (.5, 0, 1, .3), "bl": (0, .7, .5, 1), "br": (.5, .7, 1, 1), "bc": (.2, .75, .8, 1)}


def find_mark(clip, zone="auto", n=40):
    """Where a logo or text sits still over a moving picture: its edges stay in the same place in almost every frame,
    while the picture's own edges move. Returns a mask (uint8 0/255, the frame's size) or None when nothing is found.
    zone: auto (the borders of the frame) or a corner (tl, tr, bl, br, bc = bottom centre)."""
    cap = cv2.VideoCapture(clip)
    N = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    acc, cnt, grays, full = None, 0, [], []
    for k in np.linspace(0, N - 1, min(n, N)).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k))
        ok, f = cap.read()
        if not ok:
            continue
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        e = cv2.Canny(cv2.GaussianBlur(g, (3, 3), 0), 60, 140) > 0
        acc = e.astype(np.float32) if acc is None else acc + e
        grays.append(cv2.resize(g, (g.shape[1] // 4, g.shape[0] // 4)).astype(np.float32))
        full.append(g)
        cnt += 1
    cap.release()
    if cnt < 6:
        return None
    H, W = acc.shape
    rate = acc / cnt
    stay = rate >= 0.55                                       # an edge in more than half the frames
    sd = np.std(np.stack(full).astype(np.float32), 0)          # the mark's own pixels hardly change
    near = cv2.dilate(stay.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    stay = stay | (near & (sd < 7))
    moving = float(np.std(np.stack(grays), 0).mean())          # a picture that does not move hides nothing
    if moving < 2.0:
        return None
    region = np.zeros((H, W), bool)
    zs = [ZONES[zone]] if zone in ZONES else [(0, 0, 1, .22), (0, .78, 1, 1), (0, 0, .2, 1), (.8, 0, 1, 1)]
    for x0, y0, x1, y1 in zs:
        region[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = True
    m = (stay & region).astype(np.uint8) * 255
    if m.sum() / 255 < 30:
        return None
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    k = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, k[0]):
        x, y, w, h, a = k[2][i]
        if a >= 20 and w < 0.6 * W and h < 0.3 * H:            # text and logos, not a door frame
            keep[k[1] == i] = 255
    if keep.sum() / 255 < 30 or keep.sum() / 255 > 0.08 * H * W:
        return None
    return cv2.dilate(keep, np.ones((7, 7), np.uint8))


def unmark(img, mask):
    return cv2.inpaint(img, mask, 5, cv2.INPAINT_TELEA)


# ------------------------------------------------------------------ 📷 a photo
def photo(src, out, size="4k", look="natural", face=0.45, progress=None, live=None):
    say = progress or (lambda *a: None)
    ensure_models()
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("not a picture")
    h, w = img.shape[:2]
    say("prepare", 0.05, f"{w}x{h}")
    s = min(1.0, 1600 / max(w, h))                                   # a photo can afford a bigger working size
    if s < 1:
        img = cv2.resize(img, (int(w * s) // 2 * 2, int(h * s) // 2 * 2), interpolation=cv2.INTER_AREA)
    img = cv2.fastNlMeansDenoisingColored(img, None, 2, 2, 5, 15)
    lm = _landmarks_one(img)
    if lm is not None and face > 0:
        say("face", 0.2)
        img = FaceFix(face)(img, lm, 0)
    img = clarity(img)
    say("upscale", 0.35)
    big = upscale4(img) if size != "orig" else img
    W, H = out_size(img.shape[1], img.shape[0], size)
    big = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA if W < big.shape[1] else cv2.INTER_LANCZOS4)
    say("grade", 0.9)
    small = cv2.resize(img, (360, int(360 * img.shape[0] / img.shape[1])), interpolation=cv2.INTER_AREA)
    f = grade_fn(measure([cv2.cvtColor(small, cv2.COLOR_BGR2RGB).astype(np.float32) / 255]), look)
    rgb = cv2.cvtColor(big, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    big = cv2.cvtColor((f(rgb) * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR)
    cv2.imwrite(out, big, [cv2.IMWRITE_JPEG_QUALITY, 95] if out.lower().endswith((".jpg", ".jpeg")) else [])
    if live:            # 3.3: before | after on the stages page, the tool seen fixing the face and painting the colours
        os.makedirs(live, exist_ok=True)
        before = cv2.resize(cv2.imread(src, cv2.IMREAD_COLOR), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_AREA)
        _live(live, 0, 1, before, big, W, H, None, 1 if lm is not None else 0, 0.0,
              _box(lm, img.shape[1], img.shape[0]) if lm is not None else None)
    say("done", 1.0, f"{W}x{H}")
    return {"w": W, "h": H, "face": lm is not None}


def _landmarks_one(img):
    det = L.Landmarks()
    try:
        return det(img, 0)
    finally:
        det.close()


# ------------------------------------------------------------------ 🎬 a video
def video(src, out, size="4k", look="natural", face=0.42, progress=None, live=None, tmp=None, max_sec=None, wm=None):
    """live: a folder where every 10th finished frame is written as a small JPEG (for the stages page)."""
    t_start = time.time()
    say = progress or (lambda *a: None)
    ensure_models()
    own = tmp is None
    tmp = tmp or tempfile.mkdtemp(prefix="enh_")
    try:
        v = L.video_info(src)
        if v is None:
            raise ValueError("no video stream")
        fps = v["fps"] if 10 <= v["fps"] <= 61 else 25.0
        dur = min(v["dur"], MAX_SEC if max_sec is None else min(MAX_SEC, float(max_sec)))
        w, h = (v["h"], v["w"]) if abs(v["rot"]) in (90, 270) else (v["w"], v["h"])
        ww, wh = work_size(w, h, size)
        W, H = out_size(ww, wh, size)
        # 🧹 the working copy: constant frame rate, light temporal denoise and deblock while it is read
        clip = os.path.join(tmp, "work.mp4")
        L.run([L.FF, "-v", "error", "-y", "-i", src, "-an", "-t", f"{dur:.3f}", "-vf",
               f"fps={fps},scale={ww}:{wh}:flags=lanczos,deblock=filter=weak:block=8,hqdn3d=1.2:1.2:2.5:2.5,setsar=1",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-pix_fmt", "yuv420p", clip])
        n = int(cv2.VideoCapture(clip).get(cv2.CAP_PROP_FRAME_COUNT))
        say("prepare", 0.03, f"{w}x{h} -> {W}x{H}, {n} frames")
        mark = None
        if wm:                                                  # 🧽 3.3 the watermark, found once for the whole clip
            say("prepare", 0.04, "watermark")
            mark = find_mark(clip, wm)
            if mark is not None:
                fixed = os.path.join(tmp, "unmarked.mp4")       # the rest of the work reads the clean frames
                capm = cv2.VideoCapture(clip)
                em = media.popen([L.FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ww}x{wh}",
                                       "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "10",
                                       "-pix_fmt", "yuv420p", fixed], stdin=subprocess.PIPE)
                while True:
                    okm, fm = capm.read()
                    if not okm:
                        break
                    em.stdin.write(unmark(fm, mark).tobytes())
                capm.release(); em.stdin.close(); em.wait()
                clip = fixed
        lms, ok = None, None
        if face > 0:
            say("track", 0.05)
            lms, ok, _ = L.track(clip, fps, n)
            if not ok.any():
                lms = None
        # 🎨 the grade, from 12 frames across the clip, before anything is drawn
        cap = cv2.VideoCapture(clip)
        samp = []
        for k in np.linspace(0, max(0, n - 1), 12).astype(int):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(k))
            okk, fr = cap.read()
            if okk:
                fr = cv2.resize(fr, (240, int(240 * fr.shape[0] / fr.shape[1])), interpolation=cv2.INTER_AREA)
                samp.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255)
        cap.release()
        p = measure(samp)
        cube = write_cube(grade_fn(p, look), os.path.join(tmp, "grade.cube"))
        # 📦 a bitrate that keeps it under 50 MB with the voice
        has_audio = bool(v.get("audio"))
        vbr = int(min({"4k": 40e6, "2k": 16e6}.get(size, 10e6), (TG_MAX * 8 / max(dur, 1)) - (192e3 if has_audio else 0)) * 0.94)   # 3.8.1: 2K at 16 Mb/s (YouTube's own 1440p rate), a lighter file
        silent = os.path.join(tmp, "silent.mp4")
        enc = media.popen([L.FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                                "-r", f"{fps}", "-i", "-", "-vf", f"lut3d=file={cube}:interp=tetrahedral,cas=strength=0.25",
                                "-c:v", "libx264", "-threads", str(THREADS), "-preset", "fast", "-profile:v", "high", "-b:v", str(vbr),
                                "-maxrate", str(int(vbr * 1.3)), "-bufsize", str(int(vbr * 2)), "-pix_fmt", "yuv420p",
                                "-movflags", "+faststart", silent], stdin=subprocess.PIPE)
        fx = FaceFix(face) if lms is not None else None
        gf = grade_fn(p, look)
        t0 = time.time()
        if live:
            os.makedirs(live, exist_ok=True)
        try:
            for k, img in enumerate(L.frames(clip)):
                if k >= n:
                    break
                raw = img
                if fx is not None and ok[k]:
                    img = fx(img, lms[k], k)
                elif fx is not None:
                    fx.lost()
                img = clarity(img)
                big = upscale4(img) if size != "orig" else img
                if big.shape[1] != W or big.shape[0] != H:
                    big = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA)
                enc.stdin.write(big.tobytes())
                if live:
                    _live(live, k, n, raw, big, W, H, gf, fx.runs if fx else 0, time.time() - t0,
                          _box(lms[k], raw.shape[1], raw.shape[0]) if lms is not None and ok[k] else None)
                el = time.time() - t0
                say("render", 0.08 + 0.86 * (k + 1) / n, f"{k + 1}/{n} eta {el / (k + 1) * (n - k - 1):.0f}s")
        finally:
            enc.stdin.close()
            enc.wait()
        if enc.returncode:
            raise RuntimeError("the encoder stopped")
        say("mux", 0.96)
        if has_audio:
            L.run([L.FF, "-v", "error", "-y", "-i", silent, "-i", src, "-map", "0:v", "-map", "1:a:0", "-c:v", "copy",
                   "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", "-movflags", "+faststart", out])
        else:
            shutil.move(silent, out)
        took = time.time() - t_start
        say("done", 1.0, f"{W}x{H} in {took:.0f}s")
        return {"mark": mark is not None, "w": W, "h": H, "frames": n, "seconds": round(took), "per_frame": round((time.time() - t0) / max(1, n), 2),
                "face": lms is not None, "face_runs": fx.runs if fx else 0, "grade": p, "look": look, "mb": round(os.path.getsize(out) / 1e6, 1)}
    finally:
        if own:
            shutil.rmtree(tmp, ignore_errors=True)


def _box(lm, w, h):
    """3.3: where the face is, 0..1 of the picture (for the tool that is seen fixing it on the stages page)."""
    try:
        p = np.asarray(lm, np.float32)[:, :2]
        x0, y0 = p.min(0); x1, y1 = p.max(0)
        return [round(float(np.clip(v, 0, 1)), 3) for v in (x0 / w, y0 / h, x1 / w, y1 / h)]
    except Exception:  # noqa: BLE001
        return None


def _live(folder, k, n, before, after, W, H, gf=None, runs=0, el=0.0, box=None):
    """2.28's live view for this job too: each finished frame, small, before | after (graded as the video will be)."""
    try:
        h = 480
        a = cv2.resize(before, (int(h * before.shape[1] / before.shape[0]) // 2 * 2, h), interpolation=cv2.INTER_AREA)
        b = cv2.resize(after, (a.shape[1], h), interpolation=cv2.INTER_AREA)
        if gf is not None:
            b = cv2.cvtColor((gf(cv2.cvtColor(b, cv2.COLOR_BGR2RGB).astype(np.float32) / 255) * 255 + 0.5).astype(np.uint8),
                             cv2.COLOR_RGB2BGR)
        ok_, buf = cv2.imencode(".jpg", np.hstack([a, b]), [cv2.IMWRITE_JPEG_QUALITY, 78])
        tmp = os.path.join(folder, "f.part")
        with open(tmp, "wb") as f:
            f.write(buf.tobytes())
        os.replace(tmp, os.path.join(folder, f"{k:05d}.jpg"))
        with open(tmp, "w") as f:
            json.dump({"k": k, "n": n, "kind": "enhance", "w": W, "h": H, "face": runs, "t": round(el, 1), "box": box}, f)
        os.replace(tmp, os.path.join(folder, "state.json"))
    except Exception:  # noqa: BLE001  the page is a bonus: the video goes on
        pass
