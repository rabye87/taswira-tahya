"""Video + voice -> same video with the mouth following the voice (CPU, ONNX only, no torch).

Engine: EDTalk 256 (Apache-2.0, ONNX export from FaceFusion assets) re-draws the lower face from the voice's mel frames.
Face tracking: MediaPipe FaceLandmarker (478 points), smoothed inside each shot.
Finishing ("best"): GFPGAN 1.4 restores the 512 face crop, then only the mouth/chin area is blended back
(eyes, nose, hair and background stay the original pixels), LAB colour match, soft mask, light temporal smoothing.

usage: python3 lipsync.py video.mp4 voice.(wav|mp3|m4a|ogg) out.mp4 [--quality best|fast] [--length voice|video]
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time

import cv2
import numpy as np
import scipy.signal

from enc import Encoder

MODELS = os.environ.get("LIPSYNC_MODELS", os.path.join(os.path.expanduser("~"), ".cache", "taswira-lipsync"))
_FF = "https://github.com/facefusion/facefusion-assets/releases/download/"
# every file is checked against its SHA-256 before it is used (hashes taken from the reviewed downloads)
FILES = {
    "edtalk_256.onnx": (_FF + "models-3.3.0/edtalk_256.onnx", "c4dd933458814f280b9b4b94a6d6bd73a103ce8db9a531542831327c0a14d43e"),
    "gfpgan_1.4.onnx": (_FF + "models-3.0.0/gfpgan_1.4.onnx", "accc4757b26bdb89b32b4d3500d4f79c9dff97c1dd7c7104bf9dcb95e3311385"),
    "face_landmarker.task": ("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
                             "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff"),
}


_lock = __import__("threading").Lock()


def _sha(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ensure_models():
    """Download the three model files once (about 615 MB) and check their SHA-256. Safe to call again, from any thread."""
    import urllib.request
    with _lock:
        os.makedirs(MODELS, exist_ok=True)
        for name, (url, sha) in FILES.items():
            path = os.path.join(MODELS, name)
            if os.path.exists(path + ".ok"):
                continue
            if os.path.exists(path) and _sha(path) == sha:   # a copy put there by hand
                open(path + ".ok", "w").write(sha)
                continue
            tmp = path + ".part"
            with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if _sha(tmp) != sha:
                os.remove(tmp)
                raise RuntimeError(f"{name}: the download does not match its SHA-256")
            os.replace(tmp, path)
            open(path + ".ok", "w").write(sha)
    return True


def models_ready():
    return all(os.path.exists(os.path.join(MODELS, n + ".ok")) for n in FILES)
THREADS = int(os.environ.get("LIPSYNC_THREADS", os.cpu_count() or 2))
cv2.setNumThreads(THREADS)                            # 3.8.1: as many OpenCV threads as the server really has CPUs
FFHQ = np.array([[0.37691676, 0.46864664], [0.62285697, 0.46912813], [0.50123859, 0.61331904],
                 [0.39308822, 0.72541100], [0.61150205, 0.72490465]], np.float32) * 512
EYE_L = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
EYE_R = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]
MAX_SECONDS = float(os.environ.get("LIPSYNC_MAX_SECONDS", 120))
YAW_MAX = 0.55
FPS_CAP = float(os.environ.get("LIPSYNC_FPS", 30))   # the server sets 25: each frame costs CPU time


def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


def run(cmd, net=False):
    import media                                               # 6.12: only files of this disk, known kinds, a time limit
    r = media.run(cmd, net=net, check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise RuntimeError(" ".join(cmd[:6]) + " ... failed: " + r.stderr.decode(errors="ignore")[-800:])
    return r.stdout


def _ffmpeg():
    import shutil as _sh
    exe = os.environ.get("FFMPEG") or _sh.which("ffmpeg")
    if not exe:
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:  # noqa: BLE001
            exe = "ffmpeg"
    return exe


FF = _ffmpeg()


def video_info(path):
    """Duration, size, frame rate and rotation, read from ffmpeg's own report (no ffprobe needed)."""
    import media
    r = media.run([FF, "-hide_banner", "-i", path], timeout=60, check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    t = r.stderr.decode(errors="ignore")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    v = re.search(r"Stream #[^\n]*Video:[^\n]*?(\d{2,5})x(\d{2,5})[^\n]*", t)
    if not v:
        return None
    fps = re.search(r"([\d.]+) fps", v.group(0)) or re.search(r"([\d.]+) tbr", v.group(0))
    rot = re.search(r"rotation of (-?[\d.]+) degrees", t) or re.search(r"rotate\s*:\s*(-?\d+)", t)
    return {"w": int(v.group(1)), "h": int(v.group(2)), "fps": float(fps.group(1)) if fps else 25.0,
            "dur": dur, "rot": int(round(float(rot.group(1)))) if rot else 0, "audio": "Audio:" in t}


# ------------------------------------------------------------------ audio (same mel frames as FaceFusion / Wav2Lip)
def load_voice(path):
    pcm = run([FF, "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"])
    x = np.frombuffer(pcm, np.float32).astype(np.float64)
    if len(x) < 1600:
        raise ValueError("voice too short")
    return x


def mel_bank():
    hz2mel = lambda h: 2595 * np.log10(1 + h / 700)
    mel2hz = lambda m: 700 * (10 ** (m / 2595) - 1)
    bank = np.zeros((80, 401))
    rng = np.linspace(hz2mel(55.0), hz2mel(7600.0), 82)
    idx = np.floor(801 * mel2hz(rng) / 16000).astype(int)
    for i in range(80):
        bank[i, idx[i]:idx[i + 1]] = scipy.signal.windows.triang(idx[i + 1] - idx[i])
    return bank


def mel_frames(x, fps, n):
    # level the voice by its loud parts, not by its single highest peak: a quiet voice with one click in it
    # otherwise gives a small, lifeless mouth
    a = np.clip(x / (np.percentile(np.abs(x), 99.7) + 1e-9), -1.0, 1.0)
    a = scipy.signal.lfilter([1.0, -0.97], [1.0], a)
    spec = mel_bank() @ np.abs(scipy.signal.stft(a, nperseg=800, nfft=800, noverlap=600)[2])
    spec = np.log10(np.maximum(1e-5, spec)) * 1.6 + 3.2
    spec = spec.clip(-4, 4).astype(np.float32)
    out = []
    for k in range(n):  # frame k sees the 16 mel steps (0.2 s) that start at its time (Wav2Lip / FaceFusion convention)
        s = min(int(k * 80.0 / fps), max(0, spec.shape[1] - 16))
        out.append(np.ascontiguousarray(spec[:, s:s + 16]))
    return out


def voice_energy(x, fps, n):
    hop = 16000.0 / fps
    e = np.array([np.sqrt(np.mean(x[int(k * hop):int((k + 1) * hop)] ** 2)) if int(k * hop) < len(x) else 0.0
                  for k in range(n)])
    return e / (np.percentile(e, 95) + 1e-9)


# ------------------------------------------------------------------ timeline
def build_timeline(video, dur, fps, tmp, max_h=1920):
    """Silent CFR clip of exactly `dur` seconds. Shorter footage is played forward then backward (no jump)."""
    v = video_info(video)
    vd, w, h, rot = v["dur"], v["w"], v["h"], v["rot"]
    if abs(rot) in (90, 270):
        w, h = h, w
    s = min(1.0, max_h / max(w, h))
    W, H = int(w * s) // 2 * 2, int(h * s) // 2 * 2
    out = os.path.join(tmp, "timeline.mp4")
    base = f"fps={fps},scale={W}:{H}:flags=lanczos,setsar=1"
    if vd >= dur - 0.02:
        run([FF, "-v", "error", "-y", "-i", video, "-an", "-vf", base, "-t", f"{dur:.3f}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", out])
    else:
        use = min(vd, 20.0)
        pp = os.path.join(tmp, "pingpong.mp4")
        run([FF, "-v", "error", "-y", "-t", f"{use:.3f}", "-i", video, "-an", "-filter_complex",
             f"[0:v]{base},split[a][b];[b]reverse,trim=start_frame=1,setpts=PTS-STARTPTS[r];[a][r]concat=n=2:v=1[o]",
             "-map", "[o]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", pp])
        run([FF, "-v", "error", "-y", "-stream_loop", "-1", "-i", pp, "-t", f"{dur:.3f}", "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", out])
    return out, W, H


def frames(path):
    cap = cv2.VideoCapture(path)
    while True:
        ok, f = cap.read()
        if not ok:
            return
        yield f


# ------------------------------------------------------------------ face tracking
class Landmarks:
    """MediaPipe FaceLandmarker with a follow-the-face window: once a face is found, the next frames are searched in a
    window around it at a good size, so small and moving faces (a person walking, a wide shot) are tracked too.
    When nothing is found, the frame is searched again whole and then in overlapping tiles (every few frames)."""
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks import python as mpt
        from mediapipe.tasks.python import vision
        self.mp = mp
        self.lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=mpt.BaseOptions(model_asset_path=os.path.join(MODELS, "face_landmarker.task")),
            num_faces=2, running_mode=vision.RunningMode.IMAGE,
            min_face_detection_confidence=0.4, min_face_presence_confidence=0.4))
        self.roi, self.lost, self.faces, self.fresh = None, 0, [], True

    def follow(self, f):
        fw = max(np.ptp(f[:, 0]), np.ptp(f[:, 1]))
        self.roi = (float(f[:, 0].mean()), float(f[:, 1].mean()), max(96.0, fw * 3.2))

    def _detect(self, img, x0, y0, side):
        """Faces inside img[y0:y0+side, x0:x0+side] (clamped), seen at about 640 px; points in full-frame pixels."""
        h, w = img.shape[:2]
        x1, y1 = min(w, x0 + side), min(h, y0 + side)
        x0, y0 = max(0, x0), max(0, y0)
        sub = img[y0:y1, x0:x1]
        if sub.shape[0] < 16 or sub.shape[1] < 16:
            return []
        s = 640.0 / max(sub.shape[:2])
        sub = cv2.resize(sub, (max(1, int(sub.shape[1] * s)), max(1, int(sub.shape[0] * s))),
                         interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        r = self.lm.detect(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=cv2.cvtColor(sub, cv2.COLOR_BGR2RGB)))
        return [np.array([[p.x * sub.shape[1] / s + x0, p.y * sub.shape[0] / s + y0] for p in f], np.float32)
                for f in (r.face_landmarks or [])]

    def __call__(self, img, ms=0):
        h, w = img.shape[:2]
        faces = []
        if self.roi is not None:
            cx, cy, side = self.roi
            faces = self._detect(img, int(cx - side / 2), int(cy - side / 2), int(side))
        in_roi = bool(faces)
        if not faces:
            side = max(h, w)
            faces = self._detect(img, (w - side) // 2, (h - side) // 2, side)
        if not faces and (self.roi is not None or self.lost % 4 == 0):
            t = int(min(h, w) * 0.55)
            for ty in range(0, max(1, h - t // 2), t // 2):
                for tx in range(0, max(1, w - t // 2), t // 2):
                    faces += self._detect(img, tx, ty, t)
                if faces:
                    break
        self.faces, self.fresh = faces, not in_roi
        if not faces:
            self.roi, self.lost = None, self.lost + 1
            return None
        self.lost = 0
        if self.roi is not None:   # keep the same person: the face nearest to where the last one was
            f = min(faces, key=lambda p: np.hypot(p[:, 0].mean() - self.roi[0], p[:, 1].mean() - self.roi[1]))
        else:                      # a new shot: the biggest face speaks (even turned away: then no face is redrawn,
            f = max(faces, key=lambda p: np.ptp(p[:, 1]))     # not someone else's)
        self.follow(f)
        return f

    def close(self):
        self.lm.close()


def yaw(l):
    """0 = facing the camera; about 0.5 = turned 45 degrees (nose against the eyes' middle, in eye distances)."""
    el, er = l[EYE_L].mean(0), l[EYE_R].mean(0)
    return float((l[1, 0] - (el[0] + er[0]) / 2) / (np.linalg.norm(er - el) + 1e-6))


def five(l):
    return np.array([l[EYE_L].mean(0), l[EYE_R].mean(0), l[1], l[61], l[291]], np.float32)


def shot_cuts(small_frames, th=0.35):
    cuts, prev = [0], None
    for i, s in enumerate(small_frames):
        hst = cv2.calcHist([cv2.cvtColor(s, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 16], [0, 180, 0, 256])
        hst = cv2.normalize(hst, hst).flatten()
        if prev is not None and cv2.compareHist(prev, hst, cv2.HISTCMP_BHATTACHARYYA) > th:
            cuts.append(i)
        prev = hst
    return cuts


def track(path, fps, n):
    det = Landmarks()
    L = np.full((n, 478, 2), np.nan, np.float32)
    small = []
    for k, f in enumerate(frames(path)):
        if k >= n:
            break
        small.append(cv2.resize(f, (72, 128)))
        p = det(f, int(round(k * 1000 / fps)))
        if p is not None:
            L[k] = p
    det.close()
    cuts = shot_cuts(small) + [n]
    ok = ~np.isnan(L[:, 0, 0])
    sig = max(0.6, 0.9 * fps / 25)
    for a, b in zip(cuts[:-1], cuts[1:]):
        idx = np.arange(a, b)
        # a jump of the face (another person, a cut the colour test missed) starts a new piece: never smooth across it
        cen = L[a:b].mean(axis=1)
        fw_ = np.linalg.norm(L[a:b, 454] - L[a:b, 234], axis=1)
        for i in range(1, b - a):
            if ok[a + i] and ok[a + i - 1] and np.hypot(*(cen[i] - cen[i - 1])) > 0.35 * max(fw_[i], fw_[i - 1], 1.0):
                if a + i not in cuts:
                    cuts.append(a + i)
    cuts = sorted(set(cuts))
    for a, b in zip(cuts[:-1], cuts[1:]):
        idx = np.arange(a, b)
        g = ok[a:b]
        if g.sum() < max(2, 0.3 * (b - a)):
            ok[a:b] = False
            continue
        # fill holes up to 0.4 s, leave longer gaps untouched
        miss = np.where(~g)[0]
        fill = np.zeros(b - a, bool)
        if len(miss):
            runs = np.split(miss, np.where(np.diff(miss) > 1)[0] + 1)
            for r in runs:
                if len(r) <= 0.4 * fps and r[0] > 0 and r[-1] < b - a - 1:
                    fill[r] = True
        flat = L[a:b].reshape(b - a, -1)
        for j in range(flat.shape[1]):
            flat[fill, j] = np.interp(idx[fill], idx[g], flat[g, j])
        use = g | fill
        sm = flat.copy()
        segs = np.split(np.arange(b - a), np.where(np.diff(use.astype(int)) != 0)[0] + 1)
        for sgm in segs:
            if use[sgm[0]] and len(sgm) > 2:
                from scipy.ndimage import gaussian_filter1d
                sm[sgm] = gaussian_filter1d(flat[sgm], sig, axis=0, mode="nearest")
        L[a:b] = sm.reshape(b - a, 478, 2)
        ok[a:b] = use
    for k in np.where(ok)[0]:   # side views stay as they are: a mouth drawn on a profile looks wrong
        if abs(yaw(L[k])) > YAW_MAX:
            ok[k] = False
    return L, ok, cuts


# ------------------------------------------------------------------ models
def session(name):
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = THREADS
    so.inter_op_num_threads = 1
    so.log_severity_level = 3
    return ort.InferenceSession(os.path.join(MODELS, name), so, providers=["CPUExecutionProvider"])


def lower_face_mask():
    m = np.zeros((512, 512), np.float32)
    cv2.ellipse(m, (256, 395), (150, 118), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), 14)
    y = np.arange(512, dtype=np.float32)[:, None]
    ramp = np.clip((y - 300) / 40.0, 0, 1)
    ramp = ramp * ramp * (3 - 2 * ramp)
    return np.clip(m * ramp * 1.15, 0, 1)


def ring_region():
    """Colour statistics over the whole lower face, lips included: the new lips take the original's tone."""
    o = np.zeros((512, 512), np.uint8)
    cv2.ellipse(o, (256, 395), (150, 118), 0, 0, 360, 255, -1)
    o[:330] = 0
    return o > 0


def colour_match(src, ref, region):
    a = cv2.cvtColor(src, cv2.COLOR_BGR2LAB).astype(np.float32)
    b = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).astype(np.float32)
    for c in range(3):
        sa, sb = a[..., c][region], b[..., c][region]
        if sa.size > 50:
            g = 1.0 + 0.5 * ((sb.std() + 1e-3) / (sa.std() + 1e-3) - 1.0)
            a[..., c] = (a[..., c] - sa.mean()) * g + sb.mean()
    return cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


LIPS = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]


def mouth_zone(l, Mx):
    """Where the mouth can move, in the 512 face crop: the lips grown by half and down to the chin's middle.
    The original pixels never come back there (they would bring back the old mouth)."""
    pts = cv2.transform(l[LIPS].reshape(1, -1, 2).astype(np.float32), Mx).reshape(-1, 2)
    c = pts.mean(0)
    pts = c + (pts - c) * np.array([1.35, 1.9], np.float32) + np.array([0, 10], np.float32)
    m = np.zeros((512, 512), np.float32)
    cv2.fillPoly(m, [np.round(pts).astype(np.int32)], 1.0)
    return cv2.GaussianBlur(m, (0, 0), 7)


def bring_texture(face, crop, th=18.0, keep=None):
    """Puts the original pixels back (skin, beard hairs, the light on the cheek) wherever the new face matches the
    original at low frequency; inside the moving mouth and jaw, where they differ, the new pixels stay."""
    f, c = face.astype(np.float32), crop.astype(np.float32)
    fb, cb = cv2.GaussianBlur(f, (0, 0), 2.2), cv2.GaussianBlur(c, (0, 0), 2.2)
    err = np.abs(fb - cb).mean(2)
    rel = np.clip((th * 1.6 - err) / (th * 0.6), 0, 1)
    rel = cv2.GaussianBlur(cv2.erode(rel, np.ones((5, 5), np.uint8)), (0, 0), 3)
    if keep is not None:
        rel = rel * (1 - keep)
    rel = rel[..., None]
    low = fb + (c - cb)                                   # the new shape with the original fine detail
    return np.clip(f * (1 - rel) + (0.5 * low + 0.5 * c) * rel, 0, 255).astype(np.uint8)


def gfpgan(sess, crop):
    x = crop[:, :, ::-1].astype(np.float32) / 255.0
    x = ((x - 0.5) / 0.5).transpose(2, 0, 1)[None]
    y = sess.run(None, {"input": x})[0][0]
    y = ((y.clip(-1, 1) + 1) / 2).transpose(1, 2, 0)[:, :, ::-1]
    return (y * 255).round().astype(np.uint8)


def mouth_gap(l):
    fw = np.linalg.norm(l[454] - l[234]) + 1e-6
    return float((l[14, 1] - l[13, 1]) / fw)


# ------------------------------------------------------------------ main
WEIGHT = float(os.environ.get("LIPSYNC_WEIGHT", 1.5))   # how much the mouth moves (1.0 = the model's own, 2.0 = too much)


def lipsync(video, voice, out, quality="best", length="voice", weight=None, progress=None, tmp=None):
    t_start = time.time()
    own_tmp = tmp is None
    tmp = tmp or tempfile.mkdtemp(prefix="lipsync_")
    os.makedirs(tmp, exist_ok=True)
    say = progress or (lambda stage, frac, note="": log(stage, f"{frac * 100:.0f}%", note))
    try:
        ensure_models()
        v = video_info(video)
        if v is None:
            raise ValueError("no video stream")
        src_fps = v["fps"]
        fps = 25.0 if not (10 <= src_fps <= 61) else min(FPS_CAP, round(src_fps, 3))
        x = load_voice(voice)
        vdur = len(x) / 16000.0
        if length == "video":
            dur = v["dur"]
        else:
            dur = vdur + 0.25
        dur = min(dur, MAX_SECONDS)
        say("prepare", 0.02, f"{dur:.1f}s @ {fps:g}fps")
        tl, W, H = build_timeline(video, dur, fps, tmp)
        n = int(cv2.VideoCapture(tl).get(cv2.CAP_PROP_FRAME_COUNT))
        say("track", 0.05)
        L, ok, cuts = track(tl, fps, n)
        if not ok.any():
            raise ValueError("no face found")
        mels = mel_frames(x, fps, n)
        energy = voice_energy(x, fps, n)
        say("models", 0.12, f"face in {ok.mean() * 100:.0f}% of frames")
        ed = session("edtalk_256.onnx")
        gf = session("gfpgan_1.4.onnx") if quality == "best" else None
        M = lower_face_mask()
        RING = ring_region()
        silent = os.path.join(tmp, "silent.mp4")
        enc = Encoder([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                                "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                                "-pix_fmt", "yuv420p", silent])
        w_arr = np.array([WEIGHT if weight is None else weight], np.float32)
        prev_face, prev_k = None, -9
        cutset = set(cuts)
        t0, done, todo = time.time(), 0, int(ok.sum())
        for k, img in enumerate(frames(tl)):
            if k >= n:
                break
            if not ok[k]:
                enc.write(img.tobytes())
                continue
            Mx = cv2.estimateAffinePartial2D(five(L[k]), FFHQ, method=cv2.LMEDS)[0]
            crop = cv2.warpAffine(img, Mx, (512, 512), borderMode=cv2.BORDER_REPLICATE, flags=cv2.INTER_AREA)
            inp = cv2.resize(crop, (256, 256), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 255.0
            mel = mels[k][None, None]
            y = ed.run(None, {"source": mel, "target": inp.transpose(2, 0, 1)[None], "weight": w_arr})[0][0]
            y = (y.transpose(1, 2, 0).clip(0, 1) * 255).astype(np.uint8)[:, :, ::-1]
            face = cv2.resize(y, (512, 512), interpolation=cv2.INTER_CUBIC)
            if gf is not None:
                face = gfpgan(gf, face)
            face = colour_match(face, crop, RING)
            if gf is not None:
                face = bring_texture(face, crop, keep=mouth_zone(L[k], Mx))
            # light temporal smoothing of the new mouth inside a shot (kills shimmer, keeps motion)
            if prev_face is not None and prev_k == k - 1 and k not in cutset:
                face = cv2.addWeighted(face, 0.92, prev_face, 0.08, 0)
            prev_face, prev_k = face, k
            Mi = cv2.invertAffineTransform(Mx)
            back = cv2.warpAffine(face, Mi, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            m = cv2.warpAffine(M, Mi, (W, H), flags=cv2.INTER_LINEAR)[..., None]
            o = img.astype(np.float32) * (1 - m) + back.astype(np.float32) * m
            enc.write(np.clip(o + 0.5, 0, 255).astype(np.uint8).tobytes())
            done += 1
            if done % 10 == 0 or done == todo:
                el = time.time() - t0
                say("render", 0.12 + 0.8 * done / max(1, todo), f"{done}/{todo} eta {el / done * (todo - done):.0f}s")
        enc.close()
        say("mux", 0.94)
        af = "highpass=f=60,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=80:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=11"
        run([FF, "-v", "error", "-y", "-i", silent, "-i", voice, "-map", "0:v", "-map", "1:a", "-af", af,
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{dur:.3f}",
             "-movflags", "+faststart", out])
        rep = qc(out, L, ok, energy, fps, n)
        rep.update(seconds=round(dur, 2), fps=fps, frames=n, face_pct=round(100 * float(ok.mean())),
                   took_s=round(time.time() - t_start), quality=quality, size=f"{W}x{H}")
        say("done", 1.0, json.dumps(rep))
        return rep
    finally:
        if own_tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def qc(out, L, ok, energy, fps, n):
    """Measures only the frames that were redrawn, on the speaker's own face: mouth opening on the result against the
    voice (sync), the mouth in pauses, and how much the old mouth of the footage still shows (leak)."""
    det = Landmarks()
    ga, gb = np.full(n, np.nan), np.full(n, np.nan)
    for k, fa in enumerate(frames(out)):
        if k >= n:
            break
        if not ok[k]:
            continue
        det.follow(L[k])
        pa = det(fa)
        if pa is not None and np.hypot(*(pa.mean(0) - L[k].mean(0))) < 0.3 * np.ptp(L[k][:, 0]):
            ga[k], gb[k] = mouth_gap(pa), mouth_gap(L[k])
    det.close()
    m = ~np.isnan(ga)
    if m.sum() < 8:
        return dict(sync=None, note="face too small or too few frames to measure")
    from scipy.ndimage import gaussian_filter1d
    es = gaussian_filter1d(energy[:n], 0.8 * fps / 25)
    best, lag = -1.0, 0
    for L_ in range(-3, 4):
        a_ = np.roll(es, -L_)[m]
        c = np.corrcoef(a_, ga[m])[0, 1] if np.std(ga[m]) > 1e-6 else 0.0
        if c > best:
            best, lag = c, L_
    sil = es < 0.08
    leak = np.corrcoef(ga[m], gb[m])[0, 1] if np.std(gb[m]) > 1e-4 else 0.0
    return dict(sync=round(float(best), 3), lag_frames=int(lag), measured=int(m.sum()),
                open_speech=round(float(np.mean(ga[m & ~sil])) * 100, 2) if (m & ~sil).any() else None,
                open_pause=round(float(np.mean(ga[m & sil])) * 100, 2) if (m & sil).any() else None,
                old_mouth_leak=round(float(leak), 3))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("voice"); ap.add_argument("out")
    ap.add_argument("--quality", choices=["best", "fast"], default="best")
    ap.add_argument("--length", choices=["voice", "video"], default="voice")
    ap.add_argument("--weight", type=float, default=None)
    a = ap.parse_args()
    print(json.dumps(lipsync(a.video, a.voice, a.out, a.quality, a.length, a.weight)))
