"""🧠 2.23 neural engine, part 2: hears the sounds (any language) -> mouth shapes -> LivePortrait lips, frame by frame.
Opening follows the voice's own rhythm (300-3000 Hz energy) shaded by the sound heard; lips shut on b/m/p; width and
rounding from the sound; how far the lips move per sound was learned from 13 real speakers (nl_model3.npz); the mouth
opens as wide as this person opens it when they talk (calibrated on their own video); blinks (and, for still pictures,
head motion) learned from real speakers (nl_moves.npz).
usage: nl_render.py timeline.mp4 voice.wav out.mp4     (env: NL_DIR models, MOVE=1 for a still picture)"""
import os, sys, time, subprocess, numpy as np, cv2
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


def render_frame2(img, l, lip, blink=0.0):
    S = lpx.S; c, Af = lpx.crop(img, l); x = lpx.prep(c)
    fv = S["feature_extractor"].run(None, {"input": x})[0]
    p, y, r, s_, t, e, kp = S["motion_extractor"].run(None, {"input": x})
    R = _Rot.from_euler("xyz", [float(np.ravel(p)[0]), float(np.ravel(y)[0]), float(np.ravel(r)[0])], degrees=True).as_matrix().astype(np.float32)
    en = e.copy(); en[0, lpx.LIP] = lip
    cb = float(np.clip(-blink, 0, 1))                     # 0 open .. 1 shut; LivePortrait keypoints 11 and 15 are the upper lids
    en[0, 11, 1] += 0.021 * cb; en[0, 15, 1] += 0.021 * cb
    xt = s_ * (kp @ R.T + e) + t; xs = s_ * (kp @ R.T + en) + t
    xs = S["stitcher"].run(None, {"source": xs.astype(np.float32), "target": xt.astype(np.float32)})[0]
    g = S["generator"].run(None, {"feature_volume": fv, "source": xs.astype(np.float32), "target": xt.astype(np.float32)})[0][0]
    g = (g.transpose(1, 2, 0).clip(0, 1) * 255)[:, :, ::-1].astype(np.float32)
    Ai = cv2.invertAffineTransform(Af); H, W = img.shape[:2]
    back = cv2.warpAffine(g, Ai, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); fm = cv2.warpAffine(lpx.BM, Ai, (W, H))
    sel = fm > 0.5
    gl = cv2.cvtColor(np.clip(back, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32); sl = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    for ch in range(3):
        gm, gs = gl[..., ch][sel].mean(), gl[..., ch][sel].std() + 1e-6; sm, ss = sl[..., ch][sel].mean(), sl[..., ch][sel].std()
        gl[..., ch] = (gl[..., ch] - gm) * (ss / gs) + sm
    back = cv2.cvtColor(np.clip(gl, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
    return np.clip(img.astype(np.float32) * (1 - fm[..., None]) + back * fm[..., None], 0, 255).astype(np.uint8)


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
    for k in range(n):
        ok, f = cap.read()
        if not ok: break
        if gate[k] < 0.03 and closed[k] and blink[k] > -0.05 and O[k] < 0.01:
            o = f; skipped += 1                                   # silence, mouth already shut, no blink: the real frame
        else:
            o = render_frame2(f, lm[k], lipY[k], blink[k])
        enc.stdin.write(o.tobytes())
        if PV and k == PV - 1:
            enc.stdin.close(); enc.wait()
            print(f"PREVIEW_READY {PV}", flush=True)
            enc = encoder(out[:-4] + "_b.mp4")
        if k % 10 == 0: print(f"FRAME {k} {n} {round(time.time() - t0)}", flush=True)
    enc.stdin.close(); enc.wait()
    if PV:            # the two parts back into one (same settings: no re-encoding)
        lst = out + ".txt"
        with open(lst, "w") as f_:
            f_.write(f"file '{os.path.abspath(out[:-4] + '_a.mp4')}'\nfile '{os.path.abspath(out[:-4] + '_b.mp4')}'\n")
        subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    print("DONE", round(time.time() - t0), "skipped", skipped, flush=True)
