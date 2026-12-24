"""🧠 2.23 neural engine, part 3 (layers): Finishing for a neural render: the speaker's REAL pixels back on the new face geometry (DIS optical flow, smoothed in time inside
each shot); the generator is kept only inside the open mouth (MediaPipe inner lips measured on the render); eyes always original.
usage: neural_finish.py --base base.mp4 --render neural.mp4 --mp-base mp_base.npz --mp-render mp_neural.npz --fps 24
                        --cuts "0,29,..." --skip "a-b,..." --out final.mp4"""
import argparse, sys, cv2, numpy as np
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from enc import Encoder
FF = _os.environ.get("NL_FF", "ffmpeg")
from scipy.ndimage import gaussian_filter1d
ap = argparse.ArgumentParser()
for a in ("--base", "--render", "--mp-base", "--mp-render", "--out"): ap.add_argument(a, required=True)
ap.add_argument("--fps", type=float, default=24); ap.add_argument("--cuts", default=""); ap.add_argument("--skip", default="")
ap.add_argument("--audio", default=""); ap.add_argument("--teeth", type=int, default=1); ap.add_argument("--layers", type=int, default=1); ap.add_argument("--qa", default=""); ap.add_argument("--moved", type=int, default=0)
A = ap.parse_args(); FPS = A.fps
MPS = np.load(A.mp_base)["lmk"]; MPG = np.load(A.mp_render)["lmk"]; NF = min(len(MPS), len(MPG))
SKIP = [(int(round(float(a) * FPS)), int(round(float(b) * FPS))) for a, b in (r.split("-") for r in A.skip.split(",") if r.strip())]
skip = lambda k: any(a <= k < b for a, b in SKIP)
cuts = sorted(set([0] + [int(c) for c in A.cuts.split(",") if c.strip()] + [NF]))
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
EYE_L = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]; EYE_R = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]
INNER = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(0); dis.setPatchSize(8); dis.setPatchStride(3)
dis.setGradientDescentIterations(25); dis.setVariationalRefinementIterations(5)
TH = 9.0
def poly(shape, pts, scale, blur):
    m = np.zeros(shape, np.float32); c = pts.mean(0); cv2.fillPoly(m, [np.round(c + (pts - c) * scale).astype(np.int32)], 1.0)
    return cv2.GaussianBlur(m, (0, 0), blur) if blur > 0 else m
def frames(p):
    c = cv2.VideoCapture(p)
    while True:
        ok, f = c.read()
        if not ok: return
        yield f
cr, cs = frames(A.render), frames(A.base)
cap = cv2.VideoCapture(A.base); H, W = int(cap.get(4)), int(cap.get(3))
cmd = [FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
if A.audio: cmd += ["-i", A.audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
enc = Encoder(cmd + ["-c:v", "libx264", "-preset", "slow", "-crf", "12", "-tune", "film", "-pix_fmt", _os.environ.get("NL_PIX", "yuv420p"), "-movflags", "+faststart", A.out])
OUTER = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
def eye_open(l):
    return (np.linalg.norm(l[159] - l[145]) + np.linalg.norm(l[386] - l[374])) / (2 * np.linalg.norm(l[33] - l[263]) + 1e-6)
EOB = np.nanmedian([eye_open(MPS[i][:, :2]) for i in range(NF) if not np.isnan(MPS[i][0, 0])])
def tolab(x): return cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
def unlab(x): return cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
def grade(gl, ref, sel_g, sel_r, w):
    """Move one layer of the generator (LAB) toward the real picture's colour, inside soft weight w."""
    if sel_g.sum() < 30 or sel_r.sum() < 30: return gl
    out = gl.copy()
    for ch in range(3):
        gm, gs = gl[..., ch][sel_g].mean(), gl[..., ch][sel_g].std() + 1e-6; rm, rs = ref[..., ch][sel_r].mean(), ref[..., ch][sel_r].std()
        k = np.clip(rs / gs, 0.8, 1.25) if ch == 0 else 1.0
        out[..., ch] = gl[..., ch] + w * ((gl[..., ch] - gm) * k + rm - gl[..., ch])
    return out
QA = {"seam": [], "flicker": [], "sharp": [], "color": [], "blink": 0}
rng = np.random.default_rng(7); inner_mean = {}
for a, b in zip(cuts[:-1], cuts[1:]):
    G = [next(cr) for _ in range(a, b)]; Sx = [next(cs) for _ in range(a, b)]
    act = [i for i in range(a, b) if not skip(i) and not np.isnan(MPS[i][0, 0]) and not np.isnan(MPG[i][0, 0])]
    if not act:
        for f in G: enc.write(f.tobytes())
        continue
    pts = MPS[act][:, OVAL, :2].reshape(-1, 2); fw = np.median(np.linalg.norm(MPS[act, 454, :2] - MPS[act, 234, :2], axis=1))
    x0, y0 = np.floor(pts.min(0) - 0.45 * fw).astype(int); x1, y1 = np.ceil(pts.max(0) + 0.45 * fw).astype(int)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    FL = np.array([dis.calc(cv2.cvtColor(G[i - a][y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), cv2.cvtColor(Sx[i - a][y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), None) for i in act])
    FL = dict(zip(act, gaussian_filter1d(FL, 0.6 * FPS / 24, axis=0, mode="nearest")))     # no texture boiling
    prev = None; prev_o = prev_s = None
    for i in range(a, b):
        Gf, Sf = G[i - a], Sx[i - a]
        if i not in FL: enc.write(Gf.tobytes()); prev = None; continue
        g, s = Gf[y0:y1, x0:x1], Sf[y0:y1, x0:x1]; hh, ww = g.shape[:2]
        yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32); fl = FL[i]
        sw = cv2.remap(s, xx + fl[..., 0], yy + fl[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        err = np.abs(cv2.GaussianBlur(sw, (0, 0), 2.5).astype(np.float32) - cv2.GaussianBlur(g, (0, 0), 2.5).astype(np.float32)).mean(2)
        rel = cv2.erode(np.clip((TH * 1.6 - err) / (TH * 0.6), 0, 1), np.ones((5, 5), np.uint8))
        lg = MPG[i][:, :2] - [x0, y0]; fwi = np.linalg.norm(MPG[i][454, :2] - MPG[i][234, :2])
        inner = cv2.dilate(poly((hh, ww), lg[INNER], 1.18, 0), np.ones((5, 5), np.uint8))
        rel = cv2.GaussianBlur(rel * (1 - inner), (0, 0), max(0.8, 0.008 * fwi))
        if prev is not None: rel = 0.6 * rel + 0.4 * prev
        prev = rel
        gf = g.astype(np.float32)
        if A.layers:
            lo = cv2.dilate(poly((hh, ww), lg[OUTER], 1.0, 0), np.ones((3, 3), np.uint8)); inm = poly((hh, ww), lg[INNER], 1.0, 0)
            lipm = np.clip(lo - inm, 0, 1); skinm = 1 - lo
            GL, SL = tolab(gf), tolab(sw)
            good = rel > 0.8
            GL = grade(GL, SL, (lipm > 0.5) & good, (lipm > 0.5) & good, cv2.GaussianBlur(lipm, (0, 0), 2))          # lips layer
            GL = grade(GL, SL, (skinm > 0.5) & good, (skinm > 0.5) & good, cv2.GaussianBlur(skinm, (0, 0), 3))        # skin layer
            if inm.sum() > 30:                                                                                        # inside the mouth: steady in time
                mi = GL[inm > 0.5].mean(0); inner_mean[i] = mi
                ref = np.mean([inner_mean[j] for j in range(i - 3, i + 1) if j in inner_mean], 0)
                GL = GL + (ref - mi)[None, None, :] * cv2.GaussianBlur(inm, (0, 0), 1.5)[..., None] * np.array([0.7, 0.4, 0.4])
            gf = unlab(GL)
            # grain: the generator is smoother than the camera; give it the picture's own grain
            hp = lambda x: x - cv2.GaussianBlur(x, (0, 0), 1.2)
            sk = (skinm > 0.5) & good
            if sk.sum() > 100:
                ss_, gs_ = hp(sw.astype(np.float32))[sk].std(), hp(gf)[sk].std()
                add = np.sqrt(max(0.0, ss_ ** 2 - gs_ ** 2))
                if add > 0.3:
                    gf = gf + rng.normal(0, 0.85 * add, gf.shape[:2]).astype(np.float32)[..., None] * ((1 - rel) * (1 - cv2.GaussianBlur(cv2.dilate(lo, np.ones((7, 7), np.uint8)), (0, 0), 2)))[..., None]   # skin only: never inside the mouth or on the lips
        o = gf * (1 - rel[..., None]) + sw.astype(np.float32) * rel[..., None]
        if A.teeth:   # 2.22: the generator's teeth come out yellow and soft: whiter, cleaner, sharper, inside the lips only
            im_ = cv2.GaussianBlur(poly((hh, ww), lg[INNER], 1.0, 0), (0, 0), max(1.0, 0.006 * fwi))
            if im_.max() > 0.05:
                ob = np.clip(o, 0, 255).astype(np.uint8); lab = cv2.cvtColor(ob, cv2.COLOR_BGR2LAB).astype(np.float32)
                Lc, ac, bc = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
                tooth = np.clip((Lc - 105) / 40, 0, 1) * np.clip(1 - (np.abs(ac) + np.maximum(bc, 0)) / 45, 0, 1) * im_
                ring = cv2.dilate(im_, np.ones((9, 9), np.uint8)) - im_     # the skin and lips right around the mouth
                sb = float(np.median(bc[ring > 0.3])) if (ring > 0.3).sum() > 20 else 8.0
                tb = 0.3 * max(sb, 0.0)                                     # teeth keep a little of the picture's warmth
                lab[..., 2] = 128 + bc + 0.6 * tooth * (tb - bc); lab[..., 1] = 128 + ac * (1 - 0.4 * tooth)
                lab[..., 0] = np.clip(Lc + tooth * (0.05 * Lc + 3), 0, 255)
                t2 = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
                t2 = t2 + 0.7 * (t2 - cv2.GaussianBlur(t2, (0, 0), 1.0)) * im_[..., None]
                o = o * (1 - im_[..., None]) + np.clip(t2, 0, 255) * im_[..., None]
        ls = MPS[i][:, :2] - [x0, y0]
        if A.moved: ls = lg                       # the head moved: the real eyes come warped to where the render put them
        em = np.maximum(poly((hh, ww), ls[EYE_L], 1.35, 0.012 * fwi), poly((hh, ww), ls[EYE_R], 1.35, 0.012 * fwi))[..., None]
        bw = float(np.clip((0.92 * EOB - eye_open(MPG[i][:, :2])) / (0.45 * EOB), 0, 1)) if A.moved else (1.0 if eye_open(MPG[i][:, :2]) < 0.6 * EOB else 0.0)
        if bw > 0.5: QA["blink"] += 1
        if bw > 0:      # a blink the render made: both eyes take the render's lids (no half-open real eye left behind)
            eyez = np.maximum(poly((hh, ww), lg[EYE_L], 1.8, 0.012 * fwi), poly((hh, ww), lg[EYE_R], 1.8, 0.012 * fwi))[..., None]
            o = o * (1 - bw * eyez) + g.astype(np.float32) * bw * eyez
            em = em * (1 - bw)
        o = o * (1 - em) + (sw if A.moved else s).astype(np.float32) * em
        if A.qa:
            band = (rel > 0.25) & (rel < 0.75)
            lap = lambda x: np.abs(cv2.Laplacian(cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY), cv2.CV_32F))
            lo_, ls_ = lap(o), lap(s)
            if band.sum() > 50: QA["seam"].append(float(lo_[band].mean() / (ls_[band].mean() + 1e-6)))
            lipz = poly((hh, ww), lg[OUTER], 1.25, 0) > 0.5
            if lipz.sum() > 50: QA["sharp"].append(float(lo_[lipz].var() / (ls_[poly((hh, ww), ls[OUTER], 1.25, 0) > 0.5].var() + 1e-6)))
            ring = (poly((hh, ww), lg[OUTER], 1.6, 0) > 0.5) & ~lipz
            if ring.sum() > 50: QA["color"].append(float(np.abs(tolab(o)[ring].mean(0) - tolab(s)[poly((hh, ww), ls[OUTER], 1.6, 0) > 0.5].mean(0)).sum()))
            cheek = poly((hh, ww), lg[OVAL], 0.8, 0) > 0.5; cheek &= ~(poly((hh, ww), lg[OUTER], 2.0, 0) > 0.5)
            if prev_o is not None and cheek.sum() > 50:
                QA["flicker"].append(float(np.abs(o - prev_o)[cheek].mean() - np.abs(s.astype(np.float32) - prev_s)[cheek].mean()))
            prev_o, prev_s = o.copy(), s.astype(np.float32)
        R = Gf.copy(); R[y0:y1, x0:x1] = np.clip(o, 0, 255).astype(np.uint8); enc.write(R.tobytes())
enc.close(); print("FINISH_DONE", A.out)
if A.qa:
    import json
    summ = {k: (round(float(np.median(v)), 3) if isinstance(v, list) and v else v) for k, v in QA.items()}
    summ["flicker_p95"] = round(float(np.percentile(QA["flicker"], 95)), 2) if QA["flicker"] else None
    json.dump(summ, open(A.qa, "w")); print("QA", summ)
