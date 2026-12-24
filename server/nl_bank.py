"""🧠 2.23 neural engine, part 4 (real-lip detail layer): Real-mouth layer: for every frame, the person's OWN mouth from the frames of their video whose lip shape is closest
to the shape wanted, warped onto it (triangles over the lips and the skin around them) and blended in. Sharp real lips
and real teeth instead of the generator's soft ones.
usage: mouth_bank.py finished.mp4 render_lmk.npz bank.mp4 bank_lmk.npz out.mp4 audio [qa.json]"""
import sys, json, cv2, numpy as np
import os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
from enc import Encoder
FF = _os.environ.get("NL_FF", "ffmpeg")
from scipy.spatial import Delaunay
fin, rl, bank, bl, out, audio = sys.argv[1:7]; qa = sys.argv[7] if len(sys.argv) > 7 else ""
OUTER = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
INNER = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]
RING = [164, 393, 391, 322, 410, 287, 273, 335, 406, 313, 18, 83, 182, 106, 43, 57, 186, 92, 165, 167]
PTS = OUTER + INNER + RING
G = np.load(rl)["lmk"][:, :, :2]; B = np.load(bl)["lmk"][:, :, :2]
def desc(l):
    c = l[OUTER].mean(0); fw = np.linalg.norm(l[454] - l[234]) + 1e-6
    gap = (np.linalg.norm(l[14] - l[13])) / fw
    return np.r_[((l[INNER] - c) / fw).ravel() * 1.5, ((l[OUTER] - c) / fw).ravel(), gap * 12.0]   # the opening counts most
bf = [cv2.VideoCapture(bank)]; BF = []
while True:
    ok, f = bf[0].read()
    if not ok: break
    BF.append(f)
okb = [j for j in range(min(len(BF), len(B))) if not np.isnan(B[j, 0, 0])]
BD = np.array([desc(B[j]) for j in okb])
tri = Delaunay(B[okb[0]][PTS]).simplices
# the colour of HIS teeth, from the frames of his video where the mouth is open (the teeth layer is graded to it)
_tp = []
for j in okb:
    l = B[j]; fwj = np.linalg.norm(l[454] - l[234]) + 1e-6
    if np.linalg.norm(l[14] - l[13]) / fwj > 0.03:
        mm = np.zeros(BF[j].shape[:2], np.uint8); cv2.fillPoly(mm, [np.round(l[INNER]).astype(np.int32)], 1)
        lab_ = cv2.cvtColor(BF[j], cv2.COLOR_BGR2LAB).reshape(-1, 3)[mm.ravel() > 0].astype(np.float32)
        if len(lab_) > 30:
            th_ = np.percentile(lab_[:, 0], 70); _tp.append(lab_[lab_[:, 0] >= th_])
TEETH = np.concatenate(_tp).mean(0) if _tp else None          # one triangulation for all frames (same point order)
def warp_tri(src, dst_img, s_pts, d_pts, acc, wacc):
    for t in tri:
        s, d = s_pts[t].astype(np.float32), d_pts[t].astype(np.float32)
        x, y, w, h = cv2.boundingRect(d)
        if w < 1 or h < 1: continue
        M = cv2.getAffineTransform(s, (d - [x, y]).astype(np.float32))
        patch = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        m = np.zeros((h, w), np.float32); cv2.fillConvexPoly(m, np.round(d - [x, y]).astype(np.int32), 1.0)
        H, W = acc.shape[:2]; x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0: continue
        pm = m[y0 - y:y1 - y, x0 - x:x1 - x]; pp = patch[y0 - y:y1 - y, x0 - x:x1 - x]
        acc[y0:y1, x0:x1] = acc[y0:y1, x0:x1] * (1 - pm[..., None]) + pp * pm[..., None]
        wacc[y0:y1, x0:x1] = np.maximum(wacc[y0:y1, x0:x1], pm)
cap = cv2.VideoCapture(fin); W, H = int(cap.get(3)), int(cap.get(4)); fps = cap.get(5) or 25
enc = Encoder([FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
    "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-tune", "film", "-pix_fmt", _os.environ.get("NL_PIX", "yuv420p"),
    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
prev = None; k = 0; used = []; dists = []
while True:
    ok, f = cap.read()
    if not ok: break
    if k >= len(G) or np.isnan(G[k, 0, 0]):
        enc.write(f.tobytes()); k += 1; continue
    lt = G[k]; d = np.linalg.norm(BD - desc(lt), axis=1)
    j = int(np.argmin(d))
    if prev is not None and prev + 1 < len(okb) and d[prev + 1] < d[j] * 1.12: j = prev + 1   # carry on the same real stretch
    elif prev is not None and d[prev] < d[j] * 1.08: j = prev
    prev = j; used.append(okb[j]); dists.append(float(d[j]))
    # top-2 blend softens a jump from one real frame to another
    order = np.argsort(d); j2 = int(order[0] if order[0] != j else order[1]); w2 = float(np.clip(d[j] / (d[j] + d[j2] + 1e-9), 0, 0.5)) * 0.6
    acc = np.zeros((H, W, 3), np.float32); wa = np.zeros((H, W), np.float32)
    warp_tri(BF[okb[j]].astype(np.float32), None, B[okb[j]][PTS], lt[PTS], acc, wa)
    if w2 > 0.05:
        acc2 = np.zeros_like(acc); wa2 = np.zeros_like(wa)
        warp_tri(BF[okb[j2]].astype(np.float32), None, B[okb[j2]][PTS], lt[PTS], acc2, wa2)
        acc = acc * (1 - w2) + acc2 * w2
    fw = np.linalg.norm(lt[454] - lt[234])
    m = np.zeros((H, W), np.float32); c = lt[OUTER].mean(0)
    cv2.fillPoly(m, [np.round(c + (lt[OUTER] - c) * 1.22).astype(np.int32)], 1.0)
    m = cv2.GaussianBlur(m, (0, 0), fw * 0.022) * wa
    # inside the mouth: the real one only when it is opened about as much; otherwise keep the drawn inside (teeth, dark)
    gt = np.linalg.norm(lt[14] - lt[13]) / fw; gb = np.linalg.norm(B[okb[j]][14] - B[okb[j]][13]) / (np.linalg.norm(B[okb[j]][454] - B[okb[j]][234]) + 1e-6)
    if gt > 0.012 and abs(gb - gt) > 0.3 * gt:
        ci = lt[INNER].mean(0); mi = np.zeros((H, W), np.float32)
        cv2.fillPoly(mi, [np.round(ci + (lt[INNER] - ci) * 0.92).astype(np.int32)], 1.0)
        m = m * (1 - cv2.GaussianBlur(mi, (0, 0), fw * 0.01))
    # same light as the frame: match the real mouth to the frame around the lips (LAB mean)
    ring = (cv2.GaussianBlur(m, (0, 0), fw * 0.05) > 0.05) & (m < 0.3) & (wa > 0.5)
    if ring.sum() > 50:
        a = cv2.cvtColor(np.clip(acc, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
        b = cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(np.float32)
        a += (b[ring].mean(0) - a[ring].mean(0))[None, None, :] * np.array([1, 1, 1])
        acc = cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    # 2.22: shape and opening stay the render's; the real lips give only their fine detail (lines, texture), on the
    # lips and the skin around them, never inside the mouth
    ci = lt[INNER].mean(0); mi = np.zeros((H, W), np.float32)
    cv2.fillPoly(mi, [np.round(ci + (lt[INNER] - ci) * 1.05).astype(np.int32)], 1.0)
    m = m * (1 - cv2.GaussianBlur(mi, (0, 0), fw * 0.008))
    sg = max(1.0, fw * 0.006)
    ff = f.astype(np.float32)
    acc = acc * wa[..., None] + ff * (1 - wa[..., None])          # no edge where the real mouth's warp stops
    hp = lambda x: x - cv2.GaussianBlur(x, (0, 0), sg)
    o = ff + m[..., None] * (hp(acc) - hp(ff)) * 0.9
    if TEETH is not None:      # teeth layer: the drawn teeth take the colour of his own teeth
        inner = np.zeros((H, W), np.float32); cv2.fillPoly(inner, [np.round(lt[INNER]).astype(np.int32)], 1.0)
        if inner.sum() > 30:
            lab = cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
            sel = inner > 0.5; Lv = lab[..., 0][sel]
            if len(Lv) > 30:
                th_ = np.percentile(Lv, 70); tooth = np.clip((lab[..., 0] - th_ + 8) / 16, 0, 1) * cv2.GaussianBlur(inner, (0, 0), fw * 0.006)
                cur = lab[sel & (lab[..., 0] >= th_)].mean(0) if (sel & (lab[..., 0] >= th_)).any() else TEETH
                lab += tooth[..., None] * (TEETH - cur)[None, None, :] * np.array([0.8, 1.0, 1.0])
                o = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    enc.write(np.clip(o, 0, 255).astype(np.uint8).tobytes()); k += 1
enc.close()
print("BANK_DONE", out, "frames", k, "real mouths used", len(set(used)), "median shape distance", round(float(np.median(dists)), 3))
if qa: json.dump({"used": used, "dist": dists}, open(qa, "w"))
