"""10.6 👄 The faces of a drawn film, in a process of its own (anim.py starts it). A drawn face is drawn again a few times by LivePortrait: with the mouth of each kind of sound, with half-shut and
shut eyes. That is how animated films do it: a sheet of mouths, and for each picture of the film the right one is laid on. Which mouth comes when is heard in the line itself, in any language.

    python -I anim_face.py job.json      {"shots": [{"i", "file": picture, "face": [x0, y0, x1, y1] in %, "wav": sound at 16 kHz or "", "at": when it begins in the shot, "secs", "mouths": so many at most, "out": x.npz}], "most": seconds}
One line of JSON for each shot: {"i", "ok", "why", "mouths", "took"}. A shot whose face isn't found has no file: its picture stays as it is."""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FPS = 25.0


def shapes(O, Wd, Cl, most):
    """the mouths of a line -> (the few kinds of it [(open, wide, shut)], which one each picture has). Kind 0 is the mouth as it was painted"""
    import numpy as np
    X = np.c_[O, Wd * .22, Cl * .8]
    quiet = (O < .05) & (np.abs(Wd) < .35) & (Cl < .3)
    idx = np.zeros(len(X), int)
    if quiet.all():
        return [], idx
    Y = X[~quiet]
    k = min(most, len(np.unique(Y.round(2), axis=0)))
    c = [Y[np.argmax(Y[:, 0])]]                                          # the widest open mouth is always one of them, then what is farthest from all others
    while len(c) < k:
        c.append(Y[np.argmax(np.min([((Y - q) ** 2).sum(1) for q in c], 0))])
    c = np.array(c)
    for _ in range(25):
        a = np.argmin(((Y[:, None] - c[None]) ** 2).sum(2), 1)
        c = np.array([Y[a == j].mean(0) if (a == j).any() else c[j] for j in range(len(c))])
    d = ((Y[:, None] - np.vstack([[0, 0, 0], c])[None]) ** 2).sum(2)
    idx[~quiet] = np.argmin(d, 1)
    for i in range(1, len(idx) - 1):                                     # a mouth that is there for one single picture only flickers
        if idx[i] != idx[i - 1] and idx[i] != idx[i + 1] and idx[i - 1] == idx[i + 1]:
            idx[i] = idx[i - 1]
    return [(float(a), float(b / .22), float(min(1, s / .8))) for a, b, s in c], idx


def blinks(n, quiet, seed):
    """when the eyes shut: every two to five seconds, rather in a pause -> 0 open, 1 half, 2 shut, for each picture"""
    import numpy as np
    r, out = np.random.default_rng(seed), np.zeros(n, int)
    k = int(r.uniform(.5, 1.6) * FPS)
    while k < n - 6:
        near = [j for j in range(max(1, k - 10), min(n - 6, k + 10)) if quiet[j]]
        k = min(near, key=lambda j: abs(j - k)) if near else k
        out[k:k + 5] = [1, 2, 2, 1, 1]
        if r.random() < .16 and k + 14 < n:                              # twice, now and then
            out[k + 8:k + 12] = [1, 2, 2, 1]
        k += int(r.uniform(2.0, 4.6) * FPS)
    return out


def one(s, cv2, np, R, L, voices):
    im = cv2.imread(s["file"], cv2.IMREAD_COLOR)
    if im is None:
        return "no picture"
    H, W = im.shape[:2]
    a, b, c, d = [v / 100 for v in s["face"]]
    w, h = (c - a) * W, (d - b) * H
    if min(w, h) < 34:
        return "too small"
    l = None
    for more in (.5, .9, .25):                                           # a drawn face is found more easily with some air around it
        x0, y0, x1, y1 = [int(v) for v in (max(0, a * W - w * more), max(0, b * H - h * more), min(W, c * W + w * more), min(H, d * H + h * more))]
        q = im[y0:y1, x0:x1]
        k = 900 / max(q.shape[:2])
        q = cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)
        l = L.landmarks_img(q)
        if l is not None:
            break
    if l is None:
        return "no face found"
    e1, e2 = l[L.EYE_L].mean(0), l[L.EYE_R].mean(0)
    wide = float(np.hypot(*(e2 - e1)))
    tall = float(np.ptp(l[:, 1]))
    if wide < .22 * tall:                                                # seen from the side: the other half of the mouth would have to be invented
        return "from the side"
    n = max(2, int(round(s["secs"] * FPS)) + 2)
    O = Wd = Cl = np.zeros(n)
    if s.get("wav"):
        O, Wd, Cl = voices(s["wav"], n, s["at"])
    kinds, idx = ([tuple(q) for q in s["kinds"]], np.zeros(n, int)) if s.get("kinds") else shapes(O, Wd, Cl, int(s.get("mouths") or 4))      # 10.6 one sheet for a whole long film: its mouths are fixed
    c512, Af = L.crop(q, l)
    x = L.prep(c512)
    fv = L.S["feature_extractor"].run(None, {"input": x})[0]
    p, y, r, sc_, tr, ex, kp = L.S["motion_extractor"].run(None, {"input": x})
    turn = L.Rotation.from_euler("xyz", [float(np.ravel(v)[0]) for v in (p, y, r)], degrees=True).as_matrix().astype(np.float32)
    own = ex[0][L.LIP]
    xt = (sc_ * (kp @ turn.T + ex) + tr).astype(np.float32)
    tall_ = [float(np.hypot(*(l[a_] - l[b_])) / max(1e-3, np.hypot(*(l[c_] - l[d_])))) for a_, b_, c_, d_ in ((159, 145, 33, 133), (386, 374, 263, 362))]
    lidway = .021 * float(np.clip(max(tall_) / .27, 1.0, 2.6))           # large drawn eyes have a longer way to shut

    def draw(lip, lid):
        en = ex.copy()
        en[0, L.LIP] = lip
        en[0, [11, 15], 1] += lidway * lid
        xs = L.S["stitcher"].run(None, {"source": (sc_ * (kp @ turn.T + en) + tr).astype(np.float32), "target": xt})[0].astype(np.float32)
        g = L.S["generator"].run(None, {"feature_volume": fv, "source": xs, "target": xt})[0][0]
        return (g.transpose(1, 2, 0).clip(0, 1) * 255)[:, :, ::-1].astype(np.float32)
    # what the engine makes of the face as it is: the painted one may differ from it a little in colour and line. Only the DIFFERENCE between two of its drawings is laid on the painting, so the hand of the painter stays
    still = draw(own, 0.0)
    pt = lambda ids: cv2.transform(l[ids][None].astype(np.float32), Af)[0]  # noqa: E731
    mouth, chin, nose = pt([61, 291, 0, 17]), pt([152])[0], pt([2])[0]
    mw = float(np.hypot(*(mouth[1] - mouth[0])))
    mid = mouth.mean(0)
    yy, xx = np.mgrid[0:512, 0:512].astype(np.float32)
    soft = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))  # noqa: E731
    low = (chin[1] - nose[1])
    M = soft((1.25 - np.sqrt(((xx - mid[0]) / max(8, mw * 1.05)) ** 2 + ((yy - (nose[1] + low * .60)) / max(8, low * .62)) ** 2)) / .42)
    E = np.zeros((512, 512), np.float32)
    for ids in (L.EYE_L, L.EYE_R):
        p = pt(ids)
        z, ew = p.mean(0), max(10., float(np.ptp(p[:, 0])))
        E = np.maximum(E, soft((1.35 - np.sqrt(((xx - z[0]) / (ew * .82)) ** 2 + ((yy - z[1]) / (ew * .72)) ** 2)) / .45))
    E *= 1 - M
    Ai = cv2.invertAffineTransform(Af)
    Ai = Ai / k                                                          # from the 512 page of the engine straight to the painting
    Ai[:, 2] += (x0, y0)
    cr = cv2.transform(np.float32([[[0, 0], [511, 0], [511, 511], [0, 511]]]), Ai)[0]
    bx0, by0, bx1, by1 = max(0, int(cr[:, 0].min())), max(0, int(cr[:, 1].min())), min(W, int(cr[:, 0].max()) + 1), min(H, int(cr[:, 1].max()) + 1)
    Ai[:, 2] -= (bx0, by0)
    size = (bx1 - bx0, by1 - by0)
    part = im[by0:by1, bx0:bx1].astype(np.float32)
    lay = lambda v: cv2.warpAffine(v, Ai, size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)  # noqa: E731

    def patch(g, m):
        """where the mouth moved the engine's drawing is taken, where nothing moved the painting stays"""
        diff = cv2.GaussianBlur(np.abs(g - still).max(2), (0, 0), 4)
        m = m * soft((diff - 1.5) / 7)
        m = cv2.GaussianBlur(m, (0, 0), 3)
        col = (c512.astype(np.float32) - still)                          # the painter's colour, taken broadly
        col = cv2.GaussianBlur(col, (0, 0), 14)
        v, al = lay(np.clip(g + col, 0, 255)), np.clip(lay(m), 0, 1)[..., None]
        return np.clip(part * (1 - al) + v * al, 0, 255).astype(np.uint8)[:, :, ::-1], (np.clip(lay(m), 0, 1) * 255).astype(np.uint8)
    rows = []
    for o, wd, cl in kinds:
        rows.append(patch(draw(R.lips3(np.array([o]), np.array([wd]), np.array([cl]), own)[0], 0.0), M))
    lids = [patch(draw(own, v), E) for v in (.55, 1.0)] if s.get("eyes", True) else []
    moved = max([float(m.mean()) for _, m in rows + lids] or [0])
    if moved < .15:
        return "nothing moved"
    quiet = O < .05
    np.savez_compressed(s["out"], box=np.array([bx0, by0, bx1, by1]), mouths=np.array([p for p, _ in rows], np.uint8).reshape(-1, by1 - by0, bx1 - bx0, 3), mm=np.array([m for _, m in rows], np.uint8).reshape(-1, by1 - by0, bx1 - bx0),
                        lids=np.array([p for p, _ in lids], np.uint8).reshape(-1, by1 - by0, bx1 - bx0, 3), lm=np.array([m for _, m in lids], np.uint8).reshape(-1, by1 - by0, bx1 - bx0),
                        idx=idx.astype(np.uint8), eye=blinks(n, quiet, s["i"] + 5).astype(np.uint8), loud=np.clip(O, 0, 1).astype(np.float32),
                        head=np.array([*(cv2.transform(np.float32([[pt([10])[0], chin, mid]]), Ai)[0] + (bx0, by0)).ravel()], np.float32))
    return ""


def hearing(np, R):
    """a line at 16 kHz -> how open, how wide, how shut the mouth is at each picture (the same ears as the app's lip sync)"""
    import nl_phones
    from scipy.ndimage import gaussian_filter1d as g1
    rec = nl_phones.Recognizer(os.path.join(R.lpx.LP, "allo_uni2005.onnx"), os.path.join(R.lpx.LP, "allo_phones.txt"))

    def go(f, n, at):
        x = np.load(f).astype(np.float32)
        ph = [(max(0.0, t - R.LEAD + at), p) for t, p in rec.phones(x)]
        O, Wd, Cl = R.track(ph, n)
        hop, pad = 16000 / FPS, np.pad(x, (640, 1920))
        e = np.zeros(n)
        for j in range(n):
            q = int((j / FPS - at) * 16000)
            if 0 <= q < len(x):
                e[j] = np.sqrt((pad[q:q + int(hop) + 640] ** 2).mean())
        e = np.clip(e / (np.percentile(e[e > 0], 95) if (e > 0).any() else 1), 0, 1.2)
        gate = np.clip((e - .06) / .12, 0, 1)
        O = g1((e ** .8 * (1 - R.MIXV) + e ** .8 * R.MIXV * np.clip(O / .6, 0, 1.5)) * .85 * gate * (1 - np.clip(Cl * 1.3, 0, 1)), .5, mode="nearest")
        return O, g1(Wd * gate, .8, mode="nearest"), np.clip(g1(Cl * np.clip(gate * 3, 0, 1), .5, mode="nearest") * 1.3, 0, 1)
    return go


def find(j, cv2, np):
    """where the faces are that this engine can draw: {"i", "faces": [[x0, y0, x1, y1] in % from the forehead to the chin, how far it is turned to the side 0..1]}. A muzzle or a beak isn't one"""
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=os.environ["NL_FL"]), num_faces=4, min_face_detection_confidence=.4))
    for s in j["shots"]:
        out, im = [], cv2.imread(s["file"], cv2.IMREAD_COLOR)
        H, W = im.shape[:2]
        looks = [(0, 0, W, H)]
        if s.get("face"):
            a, b, c, d = [v / 100 for v in s["face"]]
            w, h = max(.12, c - a) * W, max(.08, d - b) * H
            looks += [tuple(int(v) for v in (max(0, a * W - w * m), max(0, b * H - h * m), min(W, c * W + w * m), min(H, d * H + h * m))) for m in (.9, .4)]
        looks += [(0, y, W, min(H, y + W)) for y in (0, max(0, (H - W) // 2)) if H > W * 1.3]
        for x0, y0, x1, y1 in looks:
            q = im[y0:y1, x0:x1]
            if min(q.shape[:2]) < 24:
                continue
            k = min(3.0, 1000 / max(q.shape[:2]))
            q = cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)
            for f in lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(q, cv2.COLOR_BGR2RGB))).face_landmarks:
                p = np.array([[v.x * q.shape[1] / k + x0, v.y * q.shape[0] / k + y0] for v in f])
                lo, hi = p.min(0), p.max(0)
                e = float(np.hypot(*(p[33] - p[263]))) / max(1.0, float(hi[1] - lo[1]))
                r = [round(float(v), 1) for v in (lo[0] / W * 100, lo[1] / H * 100, hi[0] / W * 100, hi[1] / H * 100)]
                mid = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
                if not any(g[0][0] < mid[0] < g[0][2] and g[0][1] < mid[1] < g[0][3] for g in out):
                    out.append([r, round(float(np.clip(1 - e / .62, 0, 1)), 2)])
            if out and len(looks) > 1 and (x0, y0, x1, y1) != looks[0]:
                break
        print(json.dumps({"i": s["i"], "ok": True, "faces": out}), flush=True)
    lm.close()


def said(j, np):
    """10.6 {"lines": [{"i", "wav", "secs", "out"}], "kinds": the mouths of the film} -> for each line, which of them is there at each picture (25 a second); 0 is the painted one"""
    import nl_render as R
    voices = hearing(np, R)
    kinds = np.array([[0, 0, 0], *j["kinds"]], np.float32) * (1, .22, .8)
    for s in j["lines"]:
        t = time.time()
        try:
            O, Wd, Cl = voices(s["wav"], max(2, int(round(s["secs"] * FPS)) + 2), 0)
            i = np.argmin(((np.c_[O, Wd * .22, Cl * .8][:, None] - kinds[None]) ** 2).sum(2), 1)
            for k in range(1, len(i) - 1):
                if i[k] != i[k - 1] and i[k - 1] == i[k + 1]:
                    i[k] = i[k - 1]
            np.save(s["out"], i.astype(np.uint8))
            why = ""
        except Exception as e:  # noqa: BLE001
            why = f"{type(e).__name__}: {str(e)[:120]}"
        print(json.dumps({"i": s["i"], "ok": not why, "why": why, "took": round(time.time() - t, 1)}), flush=True)


def main(job):
    import cv2
    import numpy as np
    j = json.load(open(job, encoding="utf-8"))
    if j.get("find"):
        return find(j, cv2, np)
    if j.get("lines"):
        return said(j, np)
    import nl_lp as L
    import nl_render as R
    voices, end = None, time.time() + j.get("most", 600)
    for s in j["shots"]:
        t = time.time()
        if t > end:
            print(json.dumps({"i": s["i"], "ok": False, "why": "no time left", "took": 0}), flush=True)
            continue
        try:
            if s.get("wav") and voices is None:
                voices = hearing(np, R)
            why = one(s, cv2, np, R, L, voices)
        except Exception as e:  # noqa: BLE001
            why = f"{type(e).__name__}: {str(e)[:160]}"
        print(json.dumps({"i": s["i"], "ok": not why, "why": why, "took": round(time.time() - t, 1)}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
