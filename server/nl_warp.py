"""🧠 2.23 neural engine, part 5 (head motion for a still picture): Head motion as a whole-picture layer: the head, hair, neck and shoulders turn and nod together around the neck
(no ghost edges), fading to still at the picture's edges. usage: motion_warp.py in.mp4 moves.npz mp_base.npz out.mp4 audio"""
import sys, cv2, numpy as np
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from enc import Encoder
FF = _os.environ.get("NL_FF", "ffmpeg")
src, mv, mpb, out, audio = sys.argv[1:6]
Z = np.load(mv); dp, dy, dr = Z["arr_0"], Z["arr_1"], Z["arr_2"]
L = np.load(mpb)["lmk"]; l = np.nanmedian(L[:, :, :2], 0)
cap = cv2.VideoCapture(src); W, H = int(cap.get(3)), int(cap.get(4)); fps = cap.get(5) or 25
fw = np.linalg.norm(l[454] - l[234]); chin = l[152]; pivot = chin + np.array([0, 0.35 * fw])        # the neck
face_c = l[[33, 263, 1, 152]].mean(0)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
d = np.sqrt(((xx - face_c[0]) / (1.25 * fw)) ** 2 + ((yy - (face_c[1] - 0.15 * fw)) / (1.45 * fw)) ** 2)
wmap = np.clip(1.6 - 0.9 * d, 0, 1)                          # the head and hair move whole
below = yy > pivot[1]                                         # the neck bends; shoulders and hands stay
wmap = np.where(below, wmap * np.exp(-((yy - pivot[1]) / (0.45 * fw)) ** 2), wmap)
wmap = cv2.GaussianBlur(wmap.astype(np.float32), (0, 0), fw * 0.18)
enc = Encoder([FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
    "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-tune", "film", "-pix_fmt", _os.environ.get("NL_PIX", "yuv420p"),
    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
k = 0
while True:
    ok, f = cap.read()
    if not ok: break
    i = min(k, len(dp) - 1)
    a = np.deg2rad(dr[i]); tx = np.sin(np.deg2rad(dy[i])) * fw * 0.55; ty = np.sin(np.deg2rad(dp[i])) * fw * 0.55
    # inverse map: where each output pixel comes from
    c, s_ = np.cos(-a), np.sin(-a)
    X0, Y0 = xx - pivot[0] - tx, yy - pivot[1] - ty
    sx = c * X0 - s_ * Y0 + pivot[0]; sy = s_ * X0 + c * Y0 + pivot[1]
    mx = xx + wmap * (sx - xx); my = yy + wmap * (sy - yy)
    o = cv2.remap(f, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    enc.write(o.tobytes()); k += 1
enc.close(); print("WARP_DONE", out)
