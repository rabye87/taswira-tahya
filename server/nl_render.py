"""🧠 2.23 neural engine, part 2: hears the sounds (any language) -> mouth shapes -> LivePortrait lips, frame by frame.
Opening follows the voice's own rhythm (300-3000 Hz energy) shaded by the sound heard; lips shut on b/m/p; width and
rounding from the sound; how far the lips move per sound was learned from 13 real speakers (nl_model3.npz); the mouth
opens as wide as this person opens it when they talk (calibrated on their own video); blinks (and, for still pictures,
head motion) learned from real speakers (nl_moves.npz).
usage: nl_render.py timeline.mp4 voice.wav out.mp4     (env: NL_DIR models, MOVE=1 for a still picture)"""
import os, sys, time, json, subprocess, numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nl_lp as lpx, lipsync as L, nl_phones
from scipy.ndimage import gaussian_filter1d as g1
from scipy.spatial.transform import Rotation as _Rot
fps = 25.0
GAIN = float(os.environ.get("GAIN", "1.35")); K = float(os.environ.get("K", "1.3"))
LEAD = float(os.environ.get("LEAD", "-0.04"))   # learned: real mouths (a child, a man, his own video) follow the heard sound ~40 ms later
MIXV = float(os.environ.get("MIXV", "0.6"))
OPEN_TO = 0.1443                                 # LivePortrait lip opening for a wide-open mouth (learned on the first face)
M3 = np.load(os.path.join(HERE, "nl_model3.npz"))["W"]   # learned from 13 people (leave-one-person-out R2 0.52)
WSD3 = float(os.environ.get("WSD", "0.06"))
MV = np.load(os.path.join(HERE, "nl_moves.npz"))
FF = os.environ.get("NL_FF") or L.FF

# ------------------------------------------------------------------ sounds -> mouth shapes (coarticulation by weighted keys)
BILAB = set("pbmɓʙɸβ"); LABDENT = set("fvɱʋ")
ROUND_V = {"u", "uː", "ʊ", "o", "oː", "ɔ", "ɒ", "ɵ", "ʉ", "y", "ø", "œ", "ɔː"}; ROUND_C = set("wɥʷ")
SPREAD = {"i", "iː", "ɪ", "e", "eː", "ɛ", "ɛː", "j", "ij", "ɨ", "ɯ", "æ"}
OPEN = {"a", "aː", "ɑ", "ɑː", "ʌ", "ɐ", "ã", "ă", "ə", "ɜ", "ɘ"}; SIB = set("sʃzʒʂʐɕʑçtʃ")


def base(p):
    return p.rstrip("ːˑʰʲʷ̪̩̞̠̻ʼ̃").strip() or p


def shape(p):
    """(open, width, closed, weight): weight = how strongly this sound pulls the mouth (vowels and lips strong)."""
    b = base(p); c0 = b[:1]
    if c0 in BILAB: return (0.0, 0.0, 1, 3.0)
    if c0 in LABDENT: return (0.12, 0.3, 0, 2.0)
    if p in ROUND_V or b in ROUND_V:
        return (0.35 if b[:1] in "uʊyʉ" else 0.55, -2.6, 0, 1.6)
    if c0 in ROUND_C: return (0.2, -2.4, 0, 1.6)
    if p in SPREAD or b in SPREAD:
        return (0.3 if b[:1] in "iɪjɨ" else (0.75 if b == "æ" else 0.5), 1.8, 0, 1.4)
    if p in OPEN or b in OPEN or c0 in "aɑɐ": return (1.0, 0.4, 0, 1.6)
    if c0 in SIB: return (0.15, 0.8, 0, 0.8)
    return (0.3, 0.2, 0, 0.5)


def track(ph, n):
    t = np.arange(n) / fps
    O = np.zeros(n); Wd = np.zeros(n); Cl = np.zeros(n); Ws = np.full(n, 1e-3)
    keys = [(tt + 0.035, shape(p)) for tt, p in ph]
    for i, (tc, (o, w, cl, wt)) in enumerate(keys):
        nxt = keys[i + 1][0] if i + 1 < len(keys) else tc + 0.12
        prv = keys[i - 1][0] if i else tc - 0.12
        half = np.clip((nxt - tc) / 2, 0.03, 0.12); halfp = np.clip((tc - prv) / 2, 0.03, 0.10)
        d = t - tc
        inf = np.where(d >= 0, np.exp(-(np.maximum(d - 0.01, 0) / half) ** 2), np.exp(-(np.maximum(-d - 0.01, 0) / halfp) ** 2)) * wt
        O += inf * o; Wd += inf * w; Cl += inf * cl; Ws += inf
    O /= Ws; Wd /= Ws; Cl /= Ws
    s = np.clip(Ws, 0, 1)
    return O * s, Wd * s, Cl * s


def own_rest(cap, lm):
    """The face's own lips with the mouth shut (frame with the smallest gap)."""
    gaps = [L.mouth_gap(l) for l in lm]
    k = int(np.argmin(gaps[:min(len(lm), 250)])); cap.set(1, k); ok, f = cap.read(); cap.set(1, 0)
    c, _ = lpx.crop(f, lm[k]); return lpx.motion(c)[5][0][lpx.LIP]


def lips3(O, Wd, Cl, rest_own):
    d0 = O * OPEN_TO * GAIN
    d0 = d0 * (1 - Cl) - Cl * 0.01
    return rest_own[None] + K * (np.c_[d0, Wd * WSD3] @ M3).reshape(-1, 6, 3)


def movements(n, En, gate, seed=3):
    """Head sway + nods on stressed sounds + blinks, from what real speakers do (12 clips: head sd ~2 deg,
    a blink every ~3.3 s, eyes shut in 1-2 frames and open again over ~5)."""
    rng = np.random.default_rng(seed)

    def sway(sd, cut):
        z = g1(rng.normal(0, 1, n + 100), cut * fps, mode="wrap")[50:50 + n]; return z / (z.std() + 1e-9) * sd
    dp, dy, dr = np.clip(sway(1.1, 0.9), -2.5, 2.5), np.clip(sway(1.2, 1.1), -2.5, 2.5), np.clip(sway(0.5, 1.3), -1.2, 1.2)
    pk = [k for k in range(2, n - 2) if En[k] > 0.7 and En[k] == En[k - 2:k + 3].max()]
    last = -99; nod = np.zeros(n)
    for k in pk:
        if k - last >= int(0.45 * fps): nod[k] = 1.0; last = k
    dp += g1(nod, 2.5, mode="nearest") * 2.5 * 2.2
    eye = np.zeros(n); cur = MV["blink"] / abs(MV["blink"].min()); k = int(rng.uniform(0.8, 1.6) * fps)
    while k < n - 9:
        win = range(max(0, k - 12), min(n - 9, k + 12)); quiet = [j for j in win if gate[j] < 0.2]
        if quiet: k = min(quiet, key=lambda j: abs(j - k))
        for i, v in enumerate(cur):
            if 0 <= k - 3 + i < n: eye[k - 3 + i] = min(eye[k - 3 + i], v)
        k += int(rng.uniform(2.6, 4.4) * fps)
    return dp, dy, dr, eye


BROW_KP = 2              # 2.26: LivePortrait keypoint 2 lifts both eyebrows (found by moving each keypoint in turn)


def gen_in(img, l, lip, blink=0.0, brow=0.0, nod=0.0):
    """3.3: what the generator needs for one frame, worked out here (0.1 s): the 256 crop (RGB uint8), the keypoints
    to draw from and to, the crop's affine. The drawing itself can then be done here or on the GPU."""
    S = lpx.S; c, Af = lpx.crop(img, l)
    c256 = cv2.resize(c, (256, 256), interpolation=cv2.INTER_AREA)[:, :, ::-1]
    x = np.expand_dims((c256 / 255.0).transpose(2, 0, 1), 0).astype(np.float32)
    xs, xt = _keys(S, x, lip, blink, brow, nod)
    return np.ascontiguousarray(c256), xs, xt, Af, x


def _keys(S, x, lip, blink, brow, nod):
    p, y, r, s_, t, e, kp = S["motion_extractor"].run(None, {"input": x})
    ang = [float(np.ravel(p)[0]), float(np.ravel(y)[0]), float(np.ravel(r)[0])]
    R = _Rot.from_euler("xyz", ang, degrees=True).as_matrix().astype(np.float32)
    R2 = _Rot.from_euler("xyz", [ang[0] + nod, ang[1], ang[2]], degrees=True).as_matrix().astype(np.float32) if nod else R
    en = e.copy(); en[0, lpx.LIP] = lip
    cb = float(np.clip(-blink, 0, 1))                     # 0 open .. 1 shut; LivePortrait keypoints 11 and 15 are the upper lids
    en[0, 11, 1] += 0.021 * cb; en[0, 15, 1] += 0.021 * cb
    en[0, BROW_KP, 1] -= brow                             # up is minus
    xt = s_ * (kp @ R.T + e) + t; xs = s_ * (kp @ R2.T + en) + t
    xs = S["stitcher"].run(None, {"source": xs.astype(np.float32), "target": xt.astype(np.float32)})[0]
    return xs.astype(np.float32), xt.astype(np.float32)


def gen_face(img, l, lip, blink=0.0, brow=0.0, nod=0.0):
    """LivePortrait: the face crop with the new lips (and lids, brows, a small nod in degrees).
    Returns (crop 512x512 BGR float, its affine)."""
    _c, xs, xt, Af, x = gen_in(img, l, lip, blink, brow, nod)
    fv = lpx.S["feature_extractor"].run(None, {"input": x})[0]
    g = generate({"feature_volume": fv, "source": xs, "target": xt})[0]
    return (g.transpose(1, 2, 0).clip(0, 1) * 255)[:, :, ::-1].astype(np.float32), Af


# ------------------------------------------------------------------ 2.27: work out the face's motion once, reuse it
# The generator is two jobs: (1) the face's motion, which part of the face follows which keypoint (37% of the time), and
# (2) drawing the picture. (1) barely changes from one frame to the next, so it is worked out again only when the lips or
# the head have moved enough since the last time (tested on his face: reused for up to 24 frames the mouth stays the same,
# 38-57 dB, under 0.7 px). How far it may be reused is LEARNED: a few times a video the code also draws a frame with the
# old motion, compares, and moves its limits (NL_LEARN json); the next video starts from what this one learned.
MK = "/model/dense_motion_network/Softmax_output_0"; OC = "/model/dense_motion_network/Sigmoid_output_0"
LEARN = os.environ.get("NL_LEARN", "")
LIM = {"lip": 0.025, "pose": 0.03, "max": 24}
try:
    LIM.update({k: v for k, v in json.load(open(LEARN)).get("limits", {}).items() if k in LIM})
except Exception:  # noqa: BLE001  first video, or no memory: the tested defaults
    pass
RU = {"mk": None, "oc": None, "d": None, "t": None, "age": 0, "drawn": 0, "fresh": 0, "checks": []}
_SPLIT = []


def _split():
    if not _SPLIT:
        a, b = os.path.join(lpx.LP, "gen_motion.onnx"), os.path.join(lpx.LP, "gen_draw.onnx")
        sp = None
        if os.environ.get("NL_REUSE", "1") != "0" and os.path.exists(a + ".ok") and os.path.exists(b + ".ok"):
            try:
                import onnxruntime as ort
                sp = (ort.InferenceSession(a, lpx.so, providers=["CPUExecutionProvider"]),
                      ort.InferenceSession(b, lpx.so, providers=["CPUExecutionProvider"]))
            except Exception as e:  # noqa: BLE001  the whole generator still works
                print("REUSE off:", str(e)[:120], flush=True)
        _SPLIT.append(sp)
    return _SPLIT[0]


def _mouth_psnr(a, b):
    mse = float(((a[0, :, 300:470, 140:372].astype(np.float32) - b[0, :, 300:470, 140:372].astype(np.float32)) ** 2).mean()) * 255 ** 2
    return 10 * np.log10(255 ** 2 / max(mse, 1e-9))


def generate(feeds):
    sp = _split()
    if not sp:
        return lpx.S["generator"].run(None, feeds)[0]
    A, B = sp; d = feeds["source"] - feeds["target"]; t = feeds["target"]; RU["drawn"] += 1
    stale = None
    if RU["mk"] is not None:
        ld = float(np.abs(d - RU["d"]).max()); pd = float(np.abs(t - RU["t"]).max())
        if ld < LIM["lip"] and pd < LIM["pose"] and RU["age"] < LIM["max"]:
            RU["age"] += 1
            return B.run(None, {**feeds, MK: RU["mk"], OC: RU["oc"]})[0]
        stale = (RU["mk"], RU["oc"], ld, pd, RU["age"])
    mk, oc = A.run(None, feeds); RU["fresh"] += 1
    out = B.run(None, {**feeds, MK: mk, OC: oc})[0]
    # learning: just past the limit, also draw with the old motion and see how different the mouth would be
    if stale and len(RU["checks"]) < 3 and RU["fresh"] % 4 == 0 and stale[2] < 2 * LIM["lip"] and stale[3] < 2 * LIM["pose"]:
        old = B.run(None, {**feeds, MK: stale[0], OC: stale[1]})[0]
        RU["checks"].append({"lip": round(stale[2] / LIM["lip"], 2), "pose": round(stale[3] / LIM["pose"], 2),
                             "age": stale[4], "psnr": round(_mouth_psnr(out, old), 1)})
    RU["mk"], RU["oc"], RU["d"], RU["t"], RU["age"] = mk, oc, d, t, 0
    return out


def learn_save():
    """After the video: move the limits from what the checks saw, keep a short history, say it in the log."""
    if not _split() or not RU["drawn"]:
        return
    ch = RU["checks"]; new = dict(LIM)
    bad = [c for c in ch if c["psnr"] < 36]; good = ch if ch and min(c["psnr"] for c in ch) >= 38 else []
    if bad:                                    # the old motion was already visible: reuse less
        new["lip"] = max(0.01, LIM["lip"] * 0.8); new["pose"] = max(0.012, LIM["pose"] * 0.8); new["max"] = max(8, LIM["max"] - 4)
    elif good:                                 # even past the limit the mouth stayed the same: reuse a little more
        r = min(1.2, max(1.0, float(np.mean([max(c["lip"], c["pose"]) for c in good]))))
        new["lip"] = min(0.06, LIM["lip"] * r); new["pose"] = min(0.07, LIM["pose"] * r)
        if any(c["age"] >= LIM["max"] for c in good): new["max"] = min(48, LIM["max"] + 4)
    new = {k: round(v, 4) if k != "max" else int(v) for k, v in new.items()}
    print("REUSE drawn", RU["drawn"], "motion worked out", RU["fresh"], "checks", json.dumps(ch), flush=True)
    print("LEARN", json.dumps({"was": LIM, "now": new}), flush=True)
    if LEARN:
        try:
            d = json.load(open(LEARN)) if os.path.exists(LEARN) else {}
            d["limits"] = new
            d["history"] = (d.get("history", []) + [{"t": int(time.time()), "drawn": RU["drawn"], "fresh": RU["fresh"],
                                                     "checks": ch, "limits": new}])[-20:]
            tmp = LEARN + ".part"; json.dump(d, open(tmp, "w")); os.replace(tmp, LEARN)
        except Exception as e:  # noqa: BLE001
            print("LEARN not saved:", str(e)[:120], flush=True)


def paste(img, g, Af):
    """The generated crop back into the frame: colours matched to the frame, soft edge."""
    Ai = cv2.invertAffineTransform(Af); H, W = img.shape[:2]
    back = cv2.warpAffine(g, Ai, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); fm = cv2.warpAffine(lpx.BM, Ai, (W, H))
    sel = fm > 0.5
    gl = cv2.cvtColor(np.clip(back, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32); sl = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    for ch in range(3):
        gm, gs = gl[..., ch][sel].mean(), gl[..., ch][sel].std() + 1e-6; sm, ss = sl[..., ch][sel].mean(), sl[..., ch][sel].std()
        gl[..., ch] = (gl[..., ch] - gm) * (ss / gs) + sm
    back = cv2.cvtColor(np.clip(gl, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    return np.clip(img.astype(np.float32) * (1 - fm[..., None]) + back * fm[..., None], 0, 255).astype(np.uint8)


def render_frame2(img, l, lip, blink=0.0):
    g, Af = gen_face(img, l, lip, blink)
    return paste(img, g, Af)


def between(img, l, a, b, near_a=True, frac=0.5):
    """2.25: a frame half way between two drawn ones, without drawing it. The two generated crops are brought into this
    frame's own crop (the face is aligned the same way in every crop); the one whose lips are nearer is moved half way
    toward the other along the optical flow between them. One picture moved once stays sharp (an average of the two
    would blur the beard and teeth). Only used where the lips move in a straight line (see middles())."""
    _, Af = lpx.crop(img, l)
    side = []
    for g, Afj in (a, b):
        M = (np.vstack([Af, [0, 0, 1]]) @ np.vstack([cv2.invertAffineTransform(Afj), [0, 0, 1]]))[:2]
        side.append(cv2.warpAffine(g, M, (lpx.CROP, lpx.CROP), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))
    src, dst = (side[0], side[1]) if near_a else (side[1], side[0])
    gs = cv2.cvtColor(np.clip(src, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    gd = cv2.cvtColor(np.clip(dst, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
    fl = cv2.calcOpticalFlowFarneback(gd, gs, None, 0.5, 4, 15, 5, 5, 1.2, 0)      # dst(x) ~ src(x + fl(x))
    gx, gy = np.meshgrid(np.arange(lpx.CROP, dtype=np.float32), np.arange(lpx.CROP, dtype=np.float32))
    mid = cv2.remap(src, gx + frac * fl[..., 0], gy + frac * fl[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return paste(img, mid, Af)


def middles(lip, blink, draw, tol, brow=None, nod=None):
    """Frames that can be made from the drawn frames around them: one or (2.26) two in a row between two drawn frames,
    when their lips (and lids, brows) lie within tol of the straight line between the drawn ones'. tol is in
    LivePortrait lip units (an open mouth is ~0.14). Returns a bool array."""
    n = len(draw); mid = np.zeros(n, bool)
    ex = [lip.reshape(n, -1), blink.reshape(n, 1) * 0.04] + ([brow.reshape(n, 1) * 15, nod.reshape(n, 1) * 0.05]
                                                             if brow is not None else [])
    X = np.concatenate(ex, axis=1)                  # everything that moves, in lip-sized units

    def on_line(k0, k1):                            # frames k0+1..k1-1 on the line between k0 and k1
        for j in range(k0 + 1, k1):
            w = (j - k0) / (k1 - k0)
            if np.abs(X[j] - ((1 - w) * X[k0] + w * X[k1])).max() >= tol:
                return False
        return True
    k = 1
    while k < n - 1:
        if k + 2 < n and draw[k - 1:k + 3].all() and on_line(k - 1, k + 2):
            mid[k] = mid[k + 1] = True; k += 3
        elif draw[k - 1:k + 2].all() and on_line(k - 1, k + 1):
            mid[k] = True; k += 2
        else:
            k += 1
    return mid


def expression(n, En, gate, seed=5):
    """2.26: eyebrows and small nods that follow the NEW voice (real speakers lift the brows and nod a little on the words
    they stress, a few times in a sentence, not on every syllable). Returns (brow lift, nod degrees) per frame."""
    rng = np.random.default_rng(seed)
    BROW = float(os.environ.get("NL_BROW", "0.006")); NOD = float(os.environ.get("NL_NOD", "0"))   # off: on a real video a nod moves the face inside its frame (tested)
    pk = [k for k in range(3, n - 3) if En[k] > 0.8 and gate[k] > 0.5 and En[k] == En[k - 3:k + 4].max()]
    pk.sort(key=lambda k: -En[k])
    chosen = []
    for k in pk:                                         # the strongest stresses, at least 1.4 s apart
        if all(abs(k - c) >= int(1.4 * fps) for c in chosen):
            chosen.append(k)
    brow = np.zeros(n); nod = np.zeros(n); t = np.arange(n)
    for i, k in enumerate(sorted(chosen)):
        a = rng.uniform(0.7, 1.0)
        up = np.where(t < k, np.exp(-((k - t) / (0.12 * fps)) ** 2), np.exp(-((t - k) / (0.40 * fps)) ** 2))
        if i % 2 == 0 or a > 0.9:                        # brows on about half of them
            brow = np.maximum(brow, up * a * BROW)
        dn = np.where(t < k, np.exp(-((k - t) / (0.10 * fps)) ** 2), np.exp(-((t - k) / (0.25 * fps)) ** 2))
        nod = nod + dn * a * NOD                         # the head dips a little on the stress
    return brow, g1(nod, 1.0, mode="nearest")


def drive(x, n, lm, cap, move):
    """voice samples (16 kHz) -> per-frame LivePortrait lips (n,6,3), blink curve, movement layers, and a log."""
    rec = nl_phones.Recognizer(os.environ.get("NL_ALLO", os.path.join(lpx.LP, "allo_uni2005.onnx")),
                               os.environ.get("NL_PHONES", os.path.join(lpx.LP, "allo_phones.txt")))
    ph = [(max(0.0, t - LEAD), p) for t, p in rec.phones(x)]
    O, Wd, Cl = track(ph, n)
    e = np.array([np.sqrt(np.mean(x[int(k / fps * 16000):int((k + 1) / fps * 16000)] ** 2)) if int((k + 1) / fps * 16000) <= len(x) else 0 for k in range(n)])
    e = g1(e / (np.percentile(e, 95) + 1e-9), 0.8)
    gate = np.clip((e - 0.05) / 0.10, 0, 1)
    pres = np.zeros(n)                       # a noisy recording: the mouth opens only where sounds were heard
    for t_, p_ in ph:
        kk = int(round(t_ * fps)); pres[max(0, kk - 2):kk + 4] = 1
    gate = gate * np.clip(g1(pres, 1.5) * 2, 0, 1)
    hop = 16000 / fps; f_ = np.fft.rfftfreq(1280, 1 / 16000); band = (f_ > 300) & (f_ < 3000); pad = np.pad(x, (640, 640)); hw = np.hanning(1280)
    En = np.array([np.sqrt((np.abs(np.fft.rfft(pad[int(k * hop + hop / 2):int(k * hop + hop / 2) + 1280] * hw)) ** 2)[band].sum())
                   if int(k * hop + hop / 2) + 1280 <= len(pad) else 0.0 for k in range(n)])
    En = np.clip(En / (np.percentile(En, 95) + 1e-9), 0, 1.2) ** 0.8
    O = En * ((1 - MIXV) + MIXV * np.clip(O / 0.6, 0, 1.5)) * 0.75
    O = O * gate; Wd = Wd * gate; Cl = Cl * np.clip(gate * 3, 0, 1)
    O = O * (1 - np.clip(Cl * 1.3, 0, 1))
    O = g1(O, 0.6, mode="nearest"); Wd = g1(Wd, 0.9, mode="nearest"); Cl = np.clip(g1(Cl, 0.5, mode="nearest") * 1.3, 0, 1)
    mv = movements(n, En, gate)
    mv = (*mv, *expression(n, En, gate))
    info = {"phones": len(ph), "scale": None}
    R0 = own_rest(cap, lm)
    gaps = np.array([L.mouth_gap(l) for l in lm]); talk = gaps[gaps > 0.012]
    if not move and len(talk) > 0.15 * len(gaps):
        # learn how wide THIS person opens the mouth when talking (from their own video), and open as wide
        want90 = float(np.percentile(gaps, 90))
        kq = int(np.argmin(gaps[:min(len(gaps), 250)])); cap.set(1, kq); okq, fq = cap.read(); cap.set(1, 0)
        rq = render_frame2(fq, lm[kq], lips3(np.array([1.0]), np.array([0.0]), np.array([0.0]), R0)[0])
        lq = lpx.landmarks_img(rq)
        if lq is not None:
            per1 = max(1e-3, L.mouth_gap(lq) - gaps[kq])
            o90 = float(np.percentile(O[O > 0.02], 90)) if (O > 0.02).any() else 0.5
            scale = float(np.clip(want90 / (per1 * o90 + 1e-6), 0.7, 2.2))
            O = O * scale; info["scale"] = round(scale, 2)
    return lips3(O, Wd, Cl, R0), mv, gate, info, O


if __name__ == "__main__":
    tl, voice, out = sys.argv[1:4]
    move = os.environ.get("MOVE") == "1"
    cap = cv2.VideoCapture(tl); W, H = int(cap.get(3)), int(cap.get(4))
    x = L.load_voice(voice); n = int(round(L.video_info(tl)["dur"] * fps))
    lm = lpx.smooth_lm(lpx.landmarks(tl)); n = min(n, len(lm))
    lipY, mv, gate, info, O = drive(x, n, lm, cap, move)
    np.savez(out + ".moves.npz", *mv)
    print("INFO", info, flush=True)
    def encoder(path):
        return subprocess.Popen([FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                                 "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", os.environ.get("NL_PIX", "yuv420p"), path],
                                stdin=subprocess.PIPE)
    # 2.23.1 preview: the first PV frames go to their own file, so the owner can watch them while the rest is drawn
    PV = int(os.environ.get("NL_PREVIEW_N", "0") or 0)
    PV = PV if 0 < PV and n >= PV + 50 else 0
    enc = encoder(out[:-4] + "_a.mp4" if PV else out)
    closed = np.array([L.mouth_gap(l) for l in lm]) < 0.012
    skipped = 0; t0 = time.time()
    blink = mv[3] if move else np.zeros(n)                       # a real video keeps its own blinks
    brow = mv[4][:n]; nod = np.zeros(n) if move else mv[5][:n]   # a still picture nods through nl_warp already
    draw = ~((gate[:n] < 0.03) & closed[:n] & (blink[:n] > -0.05) & (O[:n] < 0.01) & (brow < 2e-4) & (np.abs(nod) < 0.02))   # silence, mouth shut, no blink: the real frame
    TOL = float(os.environ.get("NL_MID_TOL", "0.006"))
    mid = middles(lipY[:n], blink[:n], draw, TOL, brow, nod) if TOL > 0 else np.zeros(n, bool)
    if PV:
        mid[PV - 2:PV + 1] = False                               # the preview's last frames are drawn, never wait for the next
    GPU = {}                                  # 3.3: frame -> (drawn crop, affine), from the GPU Space
    if os.environ.get("NL_GPU") == "1":
        import gpu_draw
        tg = time.time(); ks, xs_, xt_, xx, afs = [], [], [], [], []
        cap2 = cv2.VideoCapture(tl)
        for k in range(n):
            ok2, f2 = cap2.read()
            if not ok2:
                break
            if draw[k]:
                c2, a2, b2, af2, _x = gen_in(f2, lm[k], lipY[k], blink[k], brow[k], nod[k])
                ks.append(k); xx.append(c2); xs_.append(a2); xt_.append(b2); afs.append(af2)
        cap2.release()
        print(f"GPU_PREP {len(ks)} frames {time.time() - tg:.0f} s", flush=True)
        if ks:
            got = gpu_draw.draw(np.stack(xx), np.stack(xs_), np.stack(xt_), log=lambda m: print(m, flush=True))
            for k, g_, af2 in zip(ks, got, afs):
                if g_ is not None:
                    GPU[k] = (g_.astype(np.float32), af2)
        if len(GPU) == len(ks) and ks:
            mid[:] = False                    # every frame really drawn: better than made from its neighbours
        print(f"GPU_DONE {len(GPU)}/{len(ks)} {time.time() - tg:.0f} s", flush=True)
    print("PLAN", int(draw.sum()), "to draw,", int(mid.sum()), "made from their neighbours", flush=True)
    pend = []; last = None; lastk = -1; made = 0

    LIVE = os.environ.get("NL_LIVE", "")       # 2.28: each frame, small, for the stages page (the video grows as it is drawn)
    if LIVE:
        os.makedirs(LIVE, exist_ok=True)
    _sc = 640.0 / max(W, H); LSZ = (int(W * _sc) // 2 * 2, int(H * _sc) // 2 * 2)

    def live(o, k):
        try:
            sm = cv2.resize(o, LSZ, interpolation=cv2.INTER_AREA)
            ok_, buf = cv2.imencode(".jpg", sm, [cv2.IMWRITE_JPEG_QUALITY, 72])
            tmp = os.path.join(LIVE, "f.part")
            open(tmp, "wb").write(buf.tobytes()); os.replace(tmp, os.path.join(LIVE, f"{k:05d}.jpg"))
            st = {"k": k, "n": n, "t": round(time.time() - t0, 1), "drawn": RU["drawn"], "motion": RU["fresh"], "made": made}
            open(tmp, "w").write(json.dumps(st)); os.replace(tmp, os.path.join(LIVE, "state.json"))
        except Exception:  # noqa: BLE001  the page is a bonus: the video goes on
            pass

    def write(o, k):
        global enc
        enc.stdin.write(o.tobytes())
        if LIVE:
            live(o, k)
        if k and k % 50 == 0:
            print(f"STAT {k} {n} {round(time.time() - t0)} {RU['drawn']} {RU['fresh']} {made} {skipped}", flush=True)
        if PV and k == PV - 1:
            enc.stdin.close(); enc.wait()
            print(f"PREVIEW_READY {PV}", flush=True)
            enc = encoder(out[:-4] + "_b.mp4")
        if k % 10 == 0: print(f"FRAME {k} {n} {round(time.time() - t0)}", flush=True)

    def draw_one(f, k):
        g, Af = GPU.pop(k) if k in GPU else gen_face(f, lm[k], lipY[k], blink[k], brow[k], nod[k])
        return paste(f, g, Af), (g, Af)
    for k in range(n):
        ok, f = cap.read()
        if not ok: break
        if mid[k]:
            pend.append((k, f)); continue                         # made once the next frame is drawn
        if not draw[k]:
            o = f; skipped += 1; cur = None
        else:
            o, cur = draw_one(f, k)
        for kp_, fp_ in pend:
            if last is not None and cur is not None:
                w = (kp_ - lastk) / (k - lastk)
                near_a = np.abs(lipY[kp_] - lipY[lastk]).max() <= np.abs(lipY[kp_] - lipY[k]).max()
                write(between(fp_, lm[kp_], last, cur, near_a, w if near_a else 1 - w), kp_)
            else:
                write(draw_one(fp_, kp_)[0], kp_)
            made += 1
        pend = []
        write(o, k); last, lastk = cur, k
    for kp_, fp_ in pend:
        write(draw_one(fp_, kp_)[0], kp_)
    enc.stdin.close(); enc.wait()
    if PV:            # the two parts back into one (same settings: no re-encoding)
        lst = out + ".txt"
        with open(lst, "w") as f_:
            f_.write(f"file '{os.path.abspath(out[:-4] + '_a.mp4')}'\nfile '{os.path.abspath(out[:-4] + '_b.mp4')}'\n")
        subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    learn_save()
    print("DONE", round(time.time() - t0), "skipped", skipped, "between", made, flush=True)
