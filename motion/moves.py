"""A photo moves with no voice, by code on a plain CPU: a chosen movement, or the body of someone in a video.
The person's own pixels are moved (engine.py); no model draws anybody, so the face stays the same."""
import math
import os
import subprocess

import cv2
import numpy as np

import engine as E

MOVES = ("wave", "gest", "clap", "dance", "turn", "near", "far", "side")
CAMERA = ("near", "far", "side")                      # these need no person in the photo
QUIET = {**E.START, "hold": 0.0, "lead": 0.0, "speed": 1.0, "amp": 1.0, "nod": 0.6}


def _still(secs):
    n = max(1, round(secs * E.FPS))
    return {"n": n, "env": np.zeros(n), "talk": np.zeros(n, bool), "beats": [], "dur": n / E.FPS}


def _angles(p, S, El, Wr, I, sg):
    """Upper arm against straight down (outward is +), elbow, wrist."""
    a = [math.degrees(math.atan2(sg * d[0], d[1])) for d in (p(El) - p(S), p(Wr) - p(El), p(I) - p(Wr))]
    return [a[0], (a[1] - a[0] + 180) % 360 - 180, (a[2] - a[1] + 180) % 360 - 180]


def rest_of(a):
    """How the arm already is in the photo."""
    pts = (a["S"], a["E"], a["W"], a["tip"]); return _angles(lambda j: pts[j], 0, 1, 2, 3, -a["sign"])


def curves(kind, secs, pup, seed=1):
    """The movement as joint angles for every frame. Arms are aimed at real poses, whatever pose the photo has."""
    snd, k = _still(secs), dict(QUIET); T = np.arange(snd["n"]) / E.FPS; ramp = lambda s: (lambda f: f * f * (3 - 2 * f))(np.clip(np.minimum(T, T[-1] - T) / s, 0, 1))
    arms = pup.arms; score = []; clear = [s for s in sorted(arms) if min(pup.vis(v) for v in ((13, 15) if (pup.pt(11)[0] > pup.neck[0]) == (s == "R") else (14, 16))) > 0.55]
    if kind == "wave" and not clear: raise ValueError("باش يسلّم، يلزم يد وحدة على الأقل هابطة وباعدة على البدن. جرّب تصويرة أخرى ولا حركة أخرى")
    if kind == "clap" and len(clear) < 2: raise ValueError("باش يصفّق، يلزم الزوز يدين يبانو هابطين وباعدين على البدن. جرّب تصويرة أخرى ولا حركة أخرى")
    if kind == "gest":
        snd["beats"] = [(float(t), 0.6 + 0.3 * (i % 2)) for i, t in enumerate(np.arange(0.7, secs - 0.6, 1.1))]; score = E.compose(snd, {**k, "gap": 1.0}, E.GESTURES, seed=seed)
    c = E.curves(score, snd, k, E.GESTURES, seed=seed)
    def aim(s, up, fore, on, wr=0.0):                 # up, fore: where the upper arm and the forearm point (0 down, 90 out, 180 up, minus = inward)
        r = rest_of(arms[s]); c["sh" + s] += on * (up - r[0]); c["el" + s] += on * (fore - up - r[1]); c["wr" + s] += on * wr
    def out_max(s, most):                             # the elbow stays in the picture
        a = arms[s]; L = np.linalg.norm(a["E"] - a["S"]); free = (a["S"][0] if a["sign"] > 0 else pup.W - a["S"][0]) - 0.12 * pup.sw
        return min(most, math.degrees(math.asin(np.clip(free / (L + 1e-6), 0.05, 1))))
    if kind == "wave":
        room = {s: (arms[s]["S"][0] if arms[s]["sign"] > 0 else pup.W - arms[s]["S"][0]) for s in clear}; s = max(room, key=room.get); on = ramp(0.7); w = 2 * math.pi * T / 0.72
        aim(s, out_max(s, 34), 163 + 15 * np.sin(w), on, 12 * np.sin(w - 0.6)); c["head"] += on * (3 if s == "R" else -3)
    elif kind == "clap":
        on = ramp(0.55); beat = 0.5 + 0.5 * np.cos(2 * math.pi * T / 0.46); c["nod"] += on * 1.2 * beat
        for s in clear:
            a = arms[s]; U, F = np.linalg.norm(a["E"] - a["S"]), np.linalg.norm(a["W"] - a["E"]) + 0.85 * np.linalg.norm(a["tip"] - a["W"]); far = abs(a["S"][0] - pup.neck[0]) + U * math.sin(math.radians(14))
            aim(s, 14, -math.degrees(math.asin(np.clip(far / F, 0.3, 0.98))), on); c["sh" + s] += on * 9 * (1 - beat); c["el" + s] += on * 16 * (1 - beat)
    elif kind == "dance":                             # 112 beats a minute: hips and shoulders, the arms take turns
        w = 2 * math.pi * 112 / 60 / 2 * T; on = ramp(0.6)
        c["body"] += on * 3.6 * np.sin(w); c["head"] += on * 5.5 * np.sin(w + 0.7); c["nod"] += on * 3.4 * np.abs(np.sin(w + 0.3))
        for s, p in (("L", 0), ("R", math.pi)):
            if s in clear: aim(s, out_max(s, 26) + 6 * np.sin(w + p), 152 + 18 * np.sin(w + p + 0.5), on, 12 * np.sin(2 * w + p))
    elif kind == "gest":
        for s in clear: arms[s]["room"] = 1.0; aim(s, 12, -28, ramp(0.6))
    elif kind == "turn":
        w = 2 * math.pi * T / min(4.0, secs); on = ramp(0.5); c["head"] += on * 7.5 * np.sin(w); c["nod"] += on * 2.6 * np.sin(w * 1.5 + 0.8); c["body"] += on * 2.2 * np.sin(w - 0.4)
    return {n: np.clip(v, *E.CH[n]) if n in ("head", "nod", "body") else v for n, v in c.items()}


def _write(path, W, H, frames, n, sound=None, watch=None):
    snd = [*E.SAFE, "-i", str(sound)] if sound else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
    p = E.limit(subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(E.FPS), "-i", "-", *snd,
                          "-map", "0:v", "-map", "1:a?", "-t", f"{n / E.FPS:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE))
    try:
        for i, f in enumerate(frames):
            p.stdin.write(f.tobytes())
            if watch and i % 8 == 0: watch(i, n, f)
        p.stdin.close()
    except BaseException:
        p.kill(); p.wait(); raise
    if p.wait(): raise RuntimeError("ffmpeg")
    return path


def camera(photo, kind, secs, path, height=1280, watch=None):
    im = cv2.imread(str(photo))
    if im is None: raise ValueError("ما نجمتش نقرا التصويرة")
    s = min(1.0, height / max(im.shape[:2])); W, H = int(im.shape[1] * s) // 2 * 2, int(im.shape[0] * s) // 2 * 2; n = round(secs * E.FPS)
    def frames():
        for i in range(n):
            u = E._ease(i / max(1, n - 1)); z = {"near": 1 + 0.22 * u, "far": 1.22 - 0.22 * u, "side": 1.16}[kind]
            w, h = im.shape[1] / z, im.shape[0] / z; x = (im.shape[1] - w) * (u if kind == "side" else 0.5); y = (im.shape[0] - h) * (0.5 if kind == "side" else 0.38)
            yield cv2.warpAffine(im, np.array([[W / w, 0, -x * W / w], [0, H / h, -y * H / h]]), (W, H), flags=cv2.INTER_AREA if W < w else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return _write(path, W, H, frames(), n, watch=watch)


def body_of(video, secs, say=print):
    """The body of the person in a video, 25 times a second: arms (as seen in the picture), head and trunk."""
    cap = cv2.VideoCapture(str(video)); fps = cap.get(cv2.CAP_PROP_FPS) or 25; fps = fps if 5 <= fps <= 240 else 25; lm = E.landmarker(video=True); rows, at, i, last = [], [], 0, -1.0
    while i / fps < secs:
        ok, im = cap.read()
        if not ok: break
        t = i / fps; i += 1
        if t - last < 0.9 / E.FPS: continue
        last = t; h = 640 / max(im.shape[:2]); im = cv2.resize(im, None, fx=min(1, h), fy=min(1, h)); r = lm.detect_for_video(E.mp_image(im), int(t * 1000)); row = [np.nan] * 9
        if r.pose_landmarks:
            P = r.pose_landmarks[0]; H, W = im.shape[:2]; p = lambda j: np.array([P[j].x * W, P[j].y * H]); mid = (p(11) + p(12)) / 2; sw = np.linalg.norm(p(11) - p(12)) + 1e-6
            for S, El, Wr, I in ((11, 13, 15, 19), (12, 14, 16, 20)):
                if min(P[S].visibility, P[El].visibility, P[Wr].visibility) < 0.5: continue
                left = p(S)[0] < mid[0]; k = 0 if left else 3; row[k:k + 3] = _angles(p, S, El, Wr, I, -1 if left else 1)
            hd = (p(7) + p(8)) / 2 - mid; row[6] = math.degrees(math.atan2(hd[0], -hd[1])); row[7] = (p(0)[1] - mid[1]) / sw
            if min(P[23].visibility, P[24].visibility) > 0.5: b = mid - (p(23) + p(24)) / 2; row[8] = math.degrees(math.atan2(b[0], -b[1]))
        rows.append(row); at.append(t)
    cap.release(); lm.close(); A = np.array(rows, float).reshape(-1, 9)
    if len(A) < 8 or np.isnan(A[:, 6]).mean() > 0.6: raise ValueError("ما لقيتش شخص واضح في الفيديو")
    T = np.arange(max(2, int(at[-1] * E.FPS) + 1)) / E.FPS; out = np.full((len(T), 9), np.nan)
    for j in range(9):
        good = ~np.isnan(A[:, j])
        if good.mean() < 0.3: continue                 # this arm is not in the video: the photo keeps its own
        v = A[good, j]; v = np.unwrap(v, period=360) if j < 6 else v
        out[:, j] = cv2.GaussianBlur(np.interp(T, np.array(at)[good], v)[:, None], (1, 7), 1.3, borderType=cv2.BORDER_REPLICATE)[:, 0]
    return out


def copy(pup, B):
    """The same angles on the photo. What the arm already has in the photo is taken off, so the poses really match."""
    n = len(B); c = {k: np.zeros(n) for k in E.CH}
    for s, k in (("L", 0), ("R", 3)):
        a = pup.arms.get(s)
        if not a or np.isnan(B[:, k]).any(): continue
        rest = rest_of(a)
        for j, ch in enumerate(("sh", "el", "wr")):
            d = B[:, k + j] - rest[j]; c[ch + s] = d - 360 * np.round(np.median(d) / 360)
    for ch, j, g in (("head", 6, 1.0), ("nod", 7, 30.0), ("body", 8, 1.0)):
        if not np.isnan(B[:, j]).any(): c[ch] = (B[:, j] - np.median(B[:, j])) * g
    c["head"] = c["head"] - c["body"]
    c = {k: np.clip(v, *E.CH[k]) if k in ("head", "nod", "body") else v for k, v in c.items()}; c["breath"] = np.sin(2 * math.pi * 0.27 * np.arange(n) / E.FPS)
    return c


def act(photo, out, kind=None, video=None, secs=5, height=832, say=print, watch=None, gem=None):
    """photo + a movement (kind) or a video to copy -> a video."""
    secs = float(max(2, min(30, secs)))
    if kind in CAMERA: return camera(photo, kind, secs, out, watch=watch)
    if not video and kind not in MOVES: raise ValueError("حركة ما نعرفهاش")
    pup = E.Puppet(photo, height=height)
    if not pup.arms: say(E.why_still(pup))
    if video: say("👀 نقراو حركة البدن من الفيديو"); B = body_of(video, secs, say)
    def plan():
        c = copy(pup, B) if video else curves(kind, secs, pup)
        return pup.fit(c) if kind == "gest" and not video else c
    c = plan()
    if pup.arms and not E.whole(pup, c, gem, say): pup.glue(); c = plan()
    n = len(c["head"]); snd = None
    if video:
        w = out + ".m4a"
        if subprocess.run(["ffmpeg", "-v", "error", "-y", *E.SAFE, "-i", str(video), "-vn", "-t", str(secs), "-c:a", "aac", w], stdin=subprocess.DEVNULL, capture_output=True, timeout=600).returncode == 0: snd = w
    say("✍️ نرسمو الحركة بالكود")
    try: return _write(out, pup.W, pup.H, (pup.frame(c, i) for i in range(n)), n, snd, watch)
    finally:
        if video and os.path.exists(out + ".m4a"): os.remove(out + ".m4a")
