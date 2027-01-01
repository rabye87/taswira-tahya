"""10.6 🎞️ The animator. The painter paints the drawings that matter; what makes a film of them is done here, one drawing after the other, layer by layer:
    face        the mouth of each sound and the lids, drawn once for each face (anim_face.py), laid on the painting at the right picture
    body        the head turns a little and nods with the words, hair goes with it, somebody who stands there breathes. Never a frozen picture
    action      a second painting of the same shot, a moment later. The drawings between the two are made here (RIFE), slow at both ends as an animator does it
    ground      what didn't change between the two paintings stays the first painting: only who acts moves, the place stands still
    camera      cine.Photo, on every picture; the drawings themselves change twelve times a second in an anime, twenty-five in other films
A minute has 1500 to 1800 pictures, and each is made for its moment. Without the engines, or when a face isn't found, the painting is shown as before."""
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np

import cine as C
import cine_gfx as CG
import cine_sound as CS

HERE = Path(__file__).resolve().parent
KEEP = Path(tempfile.gettempdir()) / "taswira-cels"
FPS = 25.0                                                               # of the mouths
log = lambda *a: print("[anim]", *a, flush=True)  # noqa: E731
smooth = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))  # noqa: E731
_L, _at = threading.Lock(), {}


def on_() -> bool:
    return os.environ.get("ANIM", "on") != "off"


# ------------------------------------------------------------------ the faces
def _child(N, d, job, most):
    """anim_face.py in a process of its own: its rows, one after the other. No secret goes in"""
    j = os.path.join(d, "job.json")
    Path(j).write_text(json.dumps(job), encoding="utf-8")
    env = {k: q for k, q in N._env().items() if k in ("PATH", "HOME", "LANG", "TMPDIR", "LD_LIBRARY_PATH", "VIRTUAL_ENV", "PYTHONPATH") or k.startswith("NL_")} | {"OMP_NUM_THREADS": "2"}
    p = subprocess.Popen([sys.executable, "-B", str(HERE / "anim_face.py"), j], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env, cwd=d, start_new_session=True)
    timer = threading.Timer(most, p.kill)
    timer.start()
    try:
        for row in p.stdout:
            if row.startswith("{"):
                yield json.loads(row)
    finally:
        timer.cancel()
        if p.poll() is None:
            p.kill()
        p.wait()


def measure(sc, most=150) -> int:
    """where the faces really are: the eye that looks at the pictures only guesses it. s["face"] becomes the measured one, s["human"] = the engine can draw its mouth. -> how many were found"""
    import lipsync as L
    import neural_lipsync as N
    if not on_():
        return 0
    try:
        L.ensure_models()
    except Exception as e:  # noqa: BLE001
        log("no faces:", type(e).__name__, str(e)[:120])
        return 0
    n = 0
    with tempfile.TemporaryDirectory(prefix="cels-") as d:
        l = []
        for i, s in enumerate(sc):
            if s.get("file") is not None and "human" not in s and not s.get("clip"):
                f = os.path.join(d, f"{i}.png")
                s["file"].convert("RGB").save(f, compress_level=1)
                l.append({"i": i, "file": f, "face": [float(v) for v in s.get("face") or []]})
        for r in _child(N, d, {"find": True, "shots": l}, most) if l else []:
            s, was = sc[r["i"]], sc[r["i"]].get("face") or []
            s["human"] = False
            who = s.get("who") in (s.get("cast") or [])
            near = lambda q: math.hypot((q[0] + q[2] - was[0] - was[2]) / 2, (q[1] + q[3] - was[1] - was[3]) / 2) if was else 0  # noqa: E731,B023
            for q, side in sorted(r["faces"], key=lambda x: near(x[0])):
                here = not was or was[0] < (q[0] + q[2]) / 2 < was[2] and was[1] < (q[1] + q[3]) / 2 < was[3]
                if here or len(s.get("cast") or []) < 2:                 # with two in the picture the wrong one must not talk
                    s["face"], s["human"] = q, side < .62
                    n += 1
                    break
                if not who:
                    break
    return n


def faces(F, on=lambda t: None, most=420, ready=None) -> int:
    """each painted shot with a face gets its sheet of mouths and lids: s["cel"] = file. The ones that talk come first, then the big ones. -> how many"""
    import neural_lipsync as N
    if not on_():
        return 0
    if ready is None:
        try:
            N.ensure_models()
        except Exception as e:  # noqa: BLE001
            log("no faces:", type(e).__name__, str(e)[:120])
            return 0
    KEEP.mkdir(parents=True, exist_ok=True)
    T, sc, jobs = C.times(F), F["scenes"], []
    for i, ((a, b, _), s) in enumerate(zip(T, sc)):
        f = s.get("face")
        if s["src"] != "photo" or not f or not s.get("human") or s.get("cel") or s.get("reel") or s.get("fz") or s.get("lay"):
            continue
        area = (f[2] - f[0]) * (f[3] - f[1]) / 1e4
        v = next((q for q in F["voice"] if q[2] == i), None) if s.get("talks") else None      # only who is seen to talk moves his lips; the narrator is nobody in the picture
        if area < .004 or not v and area < .012:
            continue
        jobs.append((0 if v else 1, -area, i, f, v, a, b))
    jobs.sort(key=lambda q: q[:3])
    if not jobs:
        return 0
    from scipy.signal import resample_poly
    done = 0
    with tempfile.TemporaryDirectory(prefix="cels-") as d:
        shots = []
        for _, _, i, f, v, a, b in jobs:
            s = sc[i]
            h = hashlib.sha256(s["file"].tobytes() + json.dumps([f, round(b - a, 2), 0 if v is None else round(v[0] - a, 3)]).encode() + (v[1].tobytes() if v else b"")).hexdigest()[:24]
            o = KEEP / (h + ".npz")
            if o.exists():
                s["cel"] = str(o)
                done += 1
                continue
            p = os.path.join(d, f"{i}.png")
            s["file"].convert("RGB").save(p, compress_level=1)
            w = ""
            if v:
                w = os.path.join(d, f"{i}.npy")
                np.save(w, resample_poly(v[1], 160, 441).astype(np.float32))
            shots.append({"i": i, "file": p, "face": [float(q) for q in f], "wav": w, "at": float(v[0] - a) if v else 0, "secs": float(b - a), "mouths": 4, "out": str(o.with_suffix(".part.npz"))})
        if not shots:
            return done
        on(f"يحرّك في وجوه الشخصيات 0/{len(shots)}")
        for k, r in enumerate(_child(N, d, {"shots": shots, "most": most}, most + 120)):
            o = next(q["out"] for q in shots if q["i"] == r["i"])
            if r["ok"] and os.path.exists(o):
                os.replace(o, o.replace(".part.npz", ".npz"))
                sc[r["i"]]["cel"] = o.replace(".part.npz", ".npz")
                done += 1
            log(json.dumps(r, ensure_ascii=False))
            on(f"يحرّك في وجوه الشخصيات {k + 1}/{len(shots)}")
    return done


def tidy(most=900_000_000):
    l = sorted((p for p in KEEP.glob("*") if p.is_file()), key=lambda p: p.stat().st_mtime) if KEEP.exists() else []
    n = sum(p.stat().st_size for p in l)
    for p in l:
        if n <= most:
            break
        n -= p.stat().st_size
        p.unlink(missing_ok=True)


# ------------------------------------------------------------------ the drawings between two paintings
def _rife():
    with _L:
        if "rife" not in _at:
            import onnxruntime as ort

            import open_agent as OA
            import weights
            d = Path(OA.folder()) / "between"
            weights.bring("between", str(d))
            o = ort.SessionOptions()
            o.intra_op_num_threads, o.log_severity_level = 2, 3
            _at["rife"] = ort.InferenceSession(str(d / "rife_v425lite.onnx"), o, providers=["CPUExecutionProvider"])
    return _at["rife"]


def between(a, b, t, run=None) -> np.ndarray:
    """the drawing at t (0 to 1) between two, both h x w x 3"""
    h, w = a.shape[:2]
    H, W = -(-h // 64) * 64, -(-w // 64) * 64
    q = lambda x: np.pad(x, ((0, H - h), (0, W - w), (0, 0)), "edge").transpose(2, 0, 1)[None].astype(np.float32) / 255  # noqa: E731
    r = (run or _rife()).run(None, {"img0": q(a), "img1": q(b), "timestep": np.full((1, 1, 1, 1), t, np.float32)})[0][0]
    return (r.transpose(1, 2, 0)[:h, :w].clip(0, 1) * 255 + .5).astype(np.uint8)


def same_place(a, b, keep=None):
    """The second painting, laid exactly over the first: moved to where it belongs, in its colours, and only where something really changed. keep: a face [%] that stays the first one.
    -> (picture, what changed h x w 0..1)"""
    import cv2
    h, w = a.shape[:2]
    if b.shape[:2] != (h, w):
        b = cv2.resize(b, (w, h), interpolation=cv2.INTER_AREA if b.shape[1] > w else cv2.INTER_CUBIC)
    k = 480 / max(h, w)
    ga, gb = (cv2.GaussianBlur(cv2.resize(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY), None, fx=k, fy=k, interpolation=cv2.INTER_AREA), (0, 0), 1.2) for x in (a, b))
    m = np.float32([[1, 0, 0], [0, 1, 0]])
    try:
        orb = cv2.ORB_create(1500)
        (pa, da), (pb, db) = orb.detectAndCompute(ga, None), orb.detectAndCompute(gb, None)
        l = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, True).match(da, db), key=lambda q: q.distance)[:400]
        x, y = np.float32([pa[q.queryIdx].pt for q in l]), np.float32([pb[q.trainIdx].pt for q in l])
        q, inn = cv2.estimateAffinePartial2D(x, y, method=cv2.RANSAC, ransacReprojThreshold=2.0)
        if q is not None and inn.sum() > 25 and abs(np.hypot(q[0, 0], q[0, 1]) - 1) < .12 and abs(q[:, 2]).max() < 60:
            m = q.astype(np.float32)
    except cv2.error:
        pass
    m[:, 2] /= k
    b = cv2.warpAffine(b, m, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    b = settled(a, b, k)
    A, B = a.astype(np.float32), b.astype(np.float32)
    d = cv2.GaussianBlur(np.abs(A - B).max(2), (0, 0), max(2, w / 300))
    still = d <= np.percentile(d, 45)
    for c in range(3):                                                   # the light of the second painting is brought to that of the first, measured where nothing changed
        B[..., c] += float((A[..., c] - B[..., c])[still].mean())
    B = np.clip(B, 0, 255)
    d = cv2.GaussianBlur(np.abs(A - B).max(2), (0, 0), max(2, w / 260))
    base = float(np.median(d[still]))
    hot = (d > max(16, base * 2.2)).astype(np.uint8)
    r = max(3, round(w / 90)) | 1
    hot = cv2.morphologyEx(hot, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(hot)
    far = np.abs(cv2.GaussianBlur(A, (0, 0), w / 60) - cv2.GaussianBlur(B, (0, 0), w / 60)).max(2)
    for i in range(1, n):                                                # leaves and hairs that were painted a little differently aren't an action: from far away they look the same
        if st[i, cv2.CC_STAT_AREA] < .0022 * w * h or np.percentile(far[lab == i], 90) < 15:
            hot[lab == i] = 0
    big = max(9, round(w / 22)) | 1
    hot = cv2.morphologyEx(hot, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (big, big)))
    hot = cv2.dilate(hot, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r * 2 + 1, r * 2 + 1)))
    al = cv2.GaussianBlur(hot.astype(np.float32), (0, 0), max(2, w / 160))
    if keep:
        x0, y0, x1, y1 = keep[0] / 100 * w, keep[1] / 100 * h, keep[2] / 100 * w, keep[3] / 100 * h
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        q = np.hypot((xx - (x0 + x1) / 2) / max(4, (x1 - x0) * .82), (yy - (y0 * .55 + y1 * .45)) / max(4, (y1 - y0) * .84))
        al = al * smooth((q - .86) / .3)
    return (A * (1 - al[..., None]) + B * al[..., None] + .5).clip(0, 255).astype(np.uint8), al


def settled(a, b, k):
    """Who paints a picture again puts everything a few pixels elsewhere, here more and there less. That slow drift is taken back; what moves otherwise than all around it is left alone"""
    import cv2
    h, w = a.shape[:2]
    ga, gb = (cv2.resize(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY), None, fx=k, fy=k, interpolation=cv2.INTER_AREA) for x in (a, b))
    f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(ga, gb, None)
    q, ok = 17 * k * max(h, w) / 480, np.ones(ga.shape, np.float32)
    for _ in range(4):
        n = cv2.GaussianBlur(ok, (0, 0), q)
        g = cv2.GaussianBlur(f * ok[..., None], (0, 0), q) / np.maximum(n, 1e-3)[..., None]
        ok = (np.hypot(*np.moveaxis(f - g, 2, 0)) < 1.6).astype(np.float32)
    if ok.mean() < .3 or np.abs(g).max() > .06 * 480:
        return b
    g = cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR) / k
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return cv2.remap(b, x + g[..., 0], y + g[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def follows(first, then, keep=None) -> dict | None:
    """a first painting and the one that comes a moment later (PIL) -> {"to": the second one as it is used, "box": where it differs [px], "face": is the face the same}, or None: nothing moved, or it became another picture"""
    a = np.asarray(first.convert("RGB"))
    p, al = same_place(a, np.asarray(then.convert("RGB")), keep)
    on = al > .06
    much = float(on.mean())
    if not .004 < much < .62:
        log("the second drawing", "shows no movement" if much < .1 else "is another picture", round(much, 3))
        return None
    ys, xs = np.where(on.any(1))[0], np.where(on.any(0))[0]
    from PIL import Image
    return {"to": Image.fromarray(p), "box": [int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1], "much": round(much, 3), "face": bool(keep)}


def plan(d, begins, n, again, quick, fps) -> list:
    """which drawing stands from when on: [(second, number)]; 0 is the first painting, 1..n are between, n + 1 is the second one"""
    step = 1 / fps
    way = n * step + (.34 if again else 0)
    t = begins if begins is not None else d * (.30 if not again else .12)
    t = max(.2, min(t, d - way - .45))
    out, up = [(0.0, 0)], True
    while t < d - step:
        for k in range(1, n + 1):
            out.append((t, k if up else n + 1 - k))
            t += step
        out.append((t, n + 1 if up else 0))
        if not again:
            break
        t += .34 if not quick else .12
        up = not up
    return [(round(a, 4), k) for a, k in out if a < d]


def chatter(x, begins, d, n, open_first) -> list:
    """a mouth that was painted twice, shut and open, and drawn n times between: which one stands when, heard in the line itself"""
    step, out = 1 / 12, []
    hop = int(CS.RATE * step)
    e = np.array([np.sqrt((x[k * hop:(k + 1) * hop].astype(np.float64) ** 2).mean() + 1e-12) for k in range(max(1, len(x) // hop))])
    e = np.clip(e / max(1e-6, np.percentile(e, 92)), 0, 1)
    for k in range(int(d / step) + 1):
        t = k * step
        q = int((t - begins) / step)
        v = e[q] if t >= begins and q < len(e) else 0
        wide = 0 if v < .14 else 1 + min(n, int(v ** .8 * (n + 1)))
        if q % 2 and wide > 1 and out and out[-1][2] == wide:            # a held vowel isn't a frozen mouth
            wide -= 1
        out.append((round(t, 4), n + 1 - wide if open_first else wide, wide))
    return [(t, k) for i, (t, k, _) in enumerate(out) if not i or k != out[i - 1][1]]


def timed(n, d, t=.1, twos=False, back=False) -> list:
    """when each of n pictures is seen in a shot of d seconds that begins to move at t: as fast as it was drawn, or a little slower, so that it lasts. back: a quiet movement goes back the way it came, and once more, until the shot is over"""
    step, way = min(1 / 14, max(1 / 24, (d - t) / n)), list(range(1, n + 1))
    if back and n > 12:
        slow = lambda l, *at: [k for k in l for _ in range(2 if any(abs(k - q) < 5 for q in at) else 1)]  # noqa: E731 - nobody turns round at full speed
        way = slow(way, n)
        while len(way) * step < d - t:
            way += slow(range(1, n), 1, n)[::-1] + slow(range(2, n + 1), 1, n)
    seq = [(round(t + k / 12, 4), way[min(len(way) - 1, int(k / 12 / step))]) for k in range(math.ceil(len(way) * step * 12))] if twos else [(round(t + k * step, 4), q) for k, q in enumerate(way)]
    return [(0.0, 0)] + [q for q in seq if q[0] < d]


def good(n, part, stays, whole=False) -> int:
    """how many of a movement's n pictures are used when only this part of it is good. 0: the shot stays a living drawing"""
    k = round(n * part)
    return n if part >= 1 else 0 if whole or k < 14 or (k < n * .5 and not stays) else k


def chosen(todo, told, stays, on=lambda t: None, most=None, ask=None) -> dict:
    """draws the movements, lets somebody look at them, draws the ones that went wrong once more on a shorter lead, and cuts each off where it stops being good. told: {number: what should happen}, stays: the numbers of the quiet ones"""
    import living
    t0, most, by = time.time(), most or living.MOST, {q["i"]: q for q in todo}

    def look(got):
        if not ask or not got:
            return {}
        import makhrej as M
        import makhrej_shots as SH
        on("يتفرّج في كل حركة قبل ما تدخل في الفيلم")
        try:
            return SH.watched([(i, by[i]["first"].crop(tuple(x["box"])), x["film"], told[i]) for i, x in got.items()], ask, M)
        except Exception as e:  # noqa: BLE001
            log("nobody watched:", type(e).__name__, str(e)[:100])
            return {}
    got = living.make(todo, on, most)
    part = look(got)
    bad = [{**q, "seed": 11, "after": living.AFTER * 2 // 3, "free": False} for q in todo if q["last"] is None and part.get(q["i"], 1) < .5]
    left = most - (time.time() - t0)
    if bad and left > 600:
        on(f"يعاود {len(bad)} حركات ما عجبوهش")
        more = living.make(bad[:int(left // 300)], on, left)
        for i, v in look(more).items():
            if v > part[i]:
                got[i], part[i] = more[i], v
    for i in list(got):                                                  # where nobody looked, the end of a movement that has no painting to arrive at isn't trusted
        end = by[i]["last"] is not None
        got[i]["n"] = good(got[i]["n"], part.get(i, 1 if end else .6), i in stays, end)
        if not got[i]["n"]:
            del got[i]
    return got


def moves(F, on=lambda t: None, most=None, ask=None) -> int:
    """10.7 the shots whose every picture is drawn (living.py): s["act"] = {"film", "box", "seq", "heads", "face"}. -> how many. Who has a second painting comes first, then who speaks, then who is there at all"""
    import living
    if not living.on_():
        return 0
    if not living.wait(on):
        return 0
    T, sc, l = C.times(F), F["scenes"], []
    for i, s in enumerate(sc):
        d = T[i][1] - T[i][0]
        if s["src"] != "photo" or s.get("act") or s.get("reel") or s.get("fz") or s.get("lay") or d < 1.3:
            continue
        z, v = s.get("then") or {}, next((x for x in F["voice"] if x[2] == i), None)
        speaks = bool(v and s.get("who") and s["who"] in (s.get("cast") or []))
        if not z and not speaks and not s.get("cast"):
            continue                                                     # a place without anybody: the camera is enough
        W, H = s["file"].size
        face = [s["face"][k] / 100 * (W if k % 2 == 0 else H) for k in range(4)] if s.get("face") and s.get("human") else None
        box = list(z["box"]) if z.get("box") else None
        if face and box:                                                 # an arm alone says nothing to the maker: the one it belongs to is in the picture
            k = face[3] - face[1]
            box = [min(box[0], face[0] - k * .7), min(box[1], face[1] - k * .5), max(box[2], face[2] + k * .7), max(box[3], face[3] + k * 2.4)]
        elif face and s.get("cast") and len(s["cast"]) == 1:
            k = face[3] - face[1]
            box = [face[0] - k * 1.6, face[1] - k * .7, face[2] + k * 1.6, face[3] + k * 4]
        go = s.get("go") or {}
        if go.get("box") and not z.get("box"):                           # who wrote what moves has seen where
            b = [go["box"][k] / 100 * (W if k % 2 == 0 else H) for k in range(4)]
            box = [min(b[0], box[0]), min(b[1], box[1]), max(b[2], box[2]), max(b[3], box[3])] if box else b
        beast = speaks and not face
        q = {**s, "talks_as": s["who"].replace("_", " ") if beast else ""}
        l.append((0 if z else 1 if speaks else 2, -d, {"i": i, "first": s["file"], "last": z["to"] if z and not z.get("again") and not z.get("mouth") else None, "d": d, "face": face, "room": .04 if go.get("box") else .14, "small": round(go.get("face", 0) / 100 * H) or (round(face[3] - face[1]) if face else 0), "box": [max(0, box[0]), max(0, box[1]), min(W, box[2]), min(H, box[3])]
                                                       if box else None, "words": living.words_for(q, F.get("medium") or "", bool(speaks and face)), "seed": 5}))
    if not l:
        return 0
    ends = {q["i"] for *_, q in l if q["last"] is not None}
    got = chosen([q for *_, q in sorted(l, key=lambda q: q[:2])], {i: (sc[i].get("go") or {}).get("what") or (sc[i].get("then") or {}).get("what") or sc[i].get("see") or "" for i in range(len(sc))},
                 {i for i in range(len(sc)) if living.stays(sc[i])}, on, most, ask)
    for i, x in got.items():
        s, d, n = sc[i], T[i][1] - T[i][0], x["n"]
        z = s.get("then") or {}
        v = next((q[0] - T[i][0] - .1 for q in F["voice"] if q[2] == i), .2)
        t = min(max(.1, v if s.get("who") in (s.get("cast") or []) else d * .12), max(.1, d - n / 22))
        seq = timed(n, d, t, F.get("anime"), living.stays(s) and i not in ends)
        held = sum(m is not None for m in x["heads"][:n]) > .9 * n
        s["act"] = {"film": x["film"], "box": x["box"], "seq": seq, "heads": x["heads"] if held else [], "face": held, "what": z.get("what", "")}
    return sum(x["n"] for x in got.values())


def acts(F, on=lambda t: None, most=300) -> int:
    """the drawings between the two paintings of each action: s["act"] = {"file", "seq"}. -> how many were made"""
    import cv2
    T, sc, made, t0 = C.times(F), F["scenes"], 0, time.time()
    todo = [i for i, s in enumerate(sc) if s.get("then") and s["src"] == "photo" and not s.get("act") and not s.get("fz") and not s.get("lay")]
    KEEP.mkdir(parents=True, exist_ok=True)
    for q, i in enumerate(todo):
        s, z, d = sc[i], sc[i]["then"], T[i][1] - T[i][0]
        a, b = np.asarray(s["file"].convert("RGB")), np.asarray(z["to"].convert("RGB"))
        n = 2 if z.get("mouth") else 3 if z.get("quick") else 5 if z.get("again") else 7
        v = next((x[0] - T[i][0] + .15 for x in F["voice"] if x[2] == i), None) if s.get("talks") else None
        if v is None and not z.get("again") and not z.get("quick"):         # what is told is seen while it is told; what comes after it moves as the line ends
            v = max([d * .30] + [x[0] - T[i][0] + len(x[1]) / CS.RATE - .25 for x in F["voice"] if x[2] == i])
        seq = plan(d, v, n, z.get("again"), z.get("quick"), 12)
        if z.get("mouth"):
            v = next((x for x in F["voice"] if x[2] == i), None)
            seq = chatter(v[1], v[0] - T[i][0], d, n, z["mouth"] == "open") if v else [(0.0, 0)]
        f = KEEP / (hashlib.sha256(a.tobytes() + b.tobytes() + bytes([n])).hexdigest()[:24] + ".act.npz")
        if not f.exists():
            on(f"يرسم الحركة بين التصاور {q + 1}/{len(todo)}")
            x0, y0, x1, y1 = z["box"]
            m = max(24, a.shape[1] // 24)                                # some of what stands around it, so that a movement has room
            x0, y0, x1, y1 = max(0, x0 - m), max(0, y0 - m), min(a.shape[1], x1 + m), min(a.shape[0], y1 + m)
            pa, pb = a[y0:y1, x0:x1], b[y0:y1, x0:x1]
            k = min(1.0, (430_000 / (pa.shape[0] * pa.shape[1])) ** .5)
            u, w = (cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else p for p in (pa, pb))
            l = []
            try:
                if time.time() - t0 > most:
                    raise RuntimeError("no time left")
                for e in ease(n):
                    r = between(u, w, e)
                    l.append(cv2.resize(r, (pa.shape[1], pa.shape[0]), interpolation=cv2.INTER_CUBIC) if k < 1 else r)
            except Exception as e:  # noqa: BLE001 - no engine: the painting changes at once, as in a picture book that is flipped
                log("between:", type(e).__name__, str(e)[:120])
                s["act"] = {"box": [x0, y0, x1, y1], "cels": [pb], "seq": [(t, int(k > n / 2)) for t, k in seq], "face": z.get("face")}
                continue
            # at its edge a drawing is the painting itself: no seam
            hh, ww = pa.shape[:2]
            e = np.minimum(np.minimum(np.arange(hh)[:, None], hh - 1 - np.arange(hh)[:, None]) if y0 or y1 < a.shape[0] else np.full((hh, 1), 9999), np.minimum(np.arange(ww)[None], ww - 1 - np.arange(ww)[None]) if x0 or x1 < a.shape[1] else np.full((1, ww), 9999))
            al = smooth(e / (m * .8)).astype(np.float32)[..., None]
            l = [(p * al + pa * (1 - al)).astype(np.uint8) for p in l] + [pb]
            np.savez_compressed(f.with_suffix(".part.npz"), box=np.array([x0, y0, x1, y1]), cels=np.array(l, np.uint8))
            os.replace(f.with_suffix(".part.npz"), f)
            made += n
        s["act"] = {"file": str(f), "seq": seq, "face": z.get("face")}
    return made


def ready(F, on=lambda t: None, ask=None) -> dict:
    """everything that a film needs before it is shot. -> {"pictures": so many are shown, "faces", "drawings": made for it}"""
    if not on_():
        return {}
    import toon
    toon.ready(F)                                                        # 10.8 which of its drawings stands when, heard in the voices
    r = {"faces": 0, "drawings": sum(len(s["reel"]["pics"]) for s in F["scenes"] if s.get("reel"))}
    for k, go in (("drawings", moves), ("drawings", acts), ("faces", faces)):
        try:
            r[k] += go(F, on, ask=ask) if go is moves else go(F, on)
        except Exception as e:  # noqa: BLE001 - without it the film is the one of yesterday
            log(k + ":", type(e).__name__, str(e)[:160])
    tidy()
    return r


def ease(n) -> list:
    """where the n drawings between two paintings stand: near both ends more of them"""
    return [CG.soft((k + 1) / (n + 1)) for k in range(n)]


# ------------------------------------------------------------------ the painting that lives
class Cel(C.Photo):
    """A shot whose drawing changes. s: {file, depth, focus, face [%], cel: the face's sheet, act: {"t", "d", "file": the second painting} or {"steps": [...]}, life: how much it breathes}"""

    def __init__(self, s, w, h, theme, d, twos=False):
        import cv2
        super().__init__(s["file"], w, h, s.get("depth"), theme, s.get("focus"))
        self.s, self.twos, self.first, self.now = s, twos, self.a, None
        if s.get("flat"):                                                # 10.8 only its mouth changes: nothing else is bent
            self.much = 0.0
        kx, ky, x, y = self.fit
        self.sheets = []
        self.head = None
        self.loud = np.zeros(2, np.float32)
        self.drawings, self.seq, self.part, self.heads = [self.first], [(0.0, 0)], None, []
        for k, go in (("act", self._act), ("cel", self._sheet)):
            if s.get(k):
                try:
                    go(s[k], cv2)
                except Exception as e:  # noqa: BLE001 - drawings that can't be read: this shot stays the painting
                    log(k + ":", type(e).__name__, str(e)[:100])
        if self.head is None and s.get("face") and s.get("human"):
            a, b, c, e = s["face"]
            iw, ih = self._size()
            p = lambda u, v: (u / 100 * iw * kx - x, v / 100 * ih * ky - y)  # noqa: E731
            self.head = (*p((a + c) / 2, b), *p((a + c) / 2, e), *p((a + c) / 2, b * .3 + e * .7))
        if self.head is not None:
            top, chin = np.array(self.head[:2]), np.array(self.head[2:4])
            self.c, self.R, self.chin = (top + chin) / 2, max(20.0, float(np.hypot(*(chin - top)))) * .62, chin
            u, v = int(CG.clamp(self.c[0] * self.gw / w, 0, self.gw - 1)), int(CG.clamp(self.c[1] * self.gh / h, 0, self.gh - 1))
            far = max(1, int(self.R * .4 * self.gw / w))
            near = float(np.median(self.d[max(0, v - far):v + far + 1, max(0, u - far):u + far + 1]))
            # what stands as near as the face, or nearer, goes with the head; the wall behind it doesn't
            self.with_ = cv2.GaussianBlur(smooth((self.d - near + .30) / .18).astype(np.float32), (0, 0), max(1.5, w / 260)) if self.much == 1 else np.ones((self.gh, self.gw), np.float32)
            r = np.random.default_rng(int(abs(self.c[0]) * 7 + self.R * 13) % 9999)
            self.ph = r.uniform(0, 6.28, 6)

    def _size(self):
        f = self.s["file"]
        if hasattr(f, "size") and not isinstance(f, (bytes, str)):
            return f.size
        from PIL import Image
        with Image.open(f) as im:
            return im.size

    def _sheet(self, f, cv2):
        """the mouths and lids of this face, on the page and in the film's light"""
        kx, ky, x, y = self.fit
        with np.load(f, allow_pickle=False) as z:
            z = {k: z[k] for k in z.files}
        bx0, by0, bx1, by1 = [int(v) for v in z["box"]]
        X0, Y0, X1, Y1 = round(bx0 * kx) - x, round(by0 * ky) - y, round(bx1 * kx) - x, round(by1 * ky) - y
        size, q = (X1 - X0, Y1 - Y0), [m for m in self.heads if m is not None]
        if q:                                                            # 10.7 the head goes somewhere: its sheet has room to go with it
            c = np.array([[X0, X1, X0, X1], [Y0, Y0, Y1, Y1], [1, 1, 1, 1]], np.float64)
            m = int(np.ceil(max(np.abs(M @ c - c[:2]).max() for M in q))) + 2
        else:
            m = 0
        wide = lambda v: cv2.copyMakeBorder(v, m, m, m, m, cv2.BORDER_REPLICATE if v.ndim == 3 else cv2.BORDER_CONSTANT) if m else v  # noqa: E731
        X0, Y0, X1, Y1 = X0 - m, Y0 - m, X1 + m, Y1 + m
        cx0, cy0, cx1, cy1 = max(0, X0), max(0, Y0), min(self.w, X1), min(self.h, Y1)
        if cx1 - cx0 < 8 or cy1 - cy0 < 8:
            return
        cut = (slice(cy0 - Y0, cy1 - Y0), slice(cx0 - X0, cx1 - X0))
        fit = lambda v: wide(cv2.resize(v, size, interpolation=cv2.INTER_CUBIC))[cut]  # noqa: E731
        on = lambda ps, ms: [(self.graded(fit(p)).astype(np.float32), smooth(fit(m).astype(np.float32) / 85)[..., None]) for p, m in zip(ps, ms)]  # noqa: E731
        lids = on(z["lids"], z["lm"])
        self.sheets.append({"all": bool((self.s.get("act") or {}).get("face")), "at": (slice(cy0, cy1), slice(cx0, cx1)), "full": {}, "mouths": on(z["mouths"], z["mm"]), "lids": lids, "idx": z["idx"], "lid": [min(int(v), len(lids)) for v in z["eye"]]})
        self.loud = z["loud"]
        self.head = tuple(float(v) for v in np.array([(z["head"][i] * kx - x, z["head"][i + 1] * ky - y) for i in (0, 2, 4)]).ravel())

    def _act(self, act, cv2):
        """the drawings of an action, on the page and in the film's light"""
        if act.get("file"):
            with np.load(act["file"], allow_pickle=False) as z:
                box, cels = z["box"], z["cels"]
        elif act.get("film"):                                            # 10.7 real movement (living.py)
            import living
            box, cels = act["box"], living.pictures(act["film"])
        else:
            box, cels = act["box"], act["cels"]
        kx, ky, x, y = self.fit
        iw, ih = self._size()
        W, H = round(iw * kx), round(ih * ky)
        x0, y0, x1, y1 = [int(v) for v in box]
        X0, Y0, X1, Y1 = round(x0 * kx) - x, round(y0 * ky) - y, min(W, round(x1 * kx)) - x, min(H, round(y1 * ky)) - y
        cx0, cy0, cx1, cy1 = max(0, X0), max(0, Y0), min(self.w, X1), min(self.h, Y1)
        if cx1 - cx0 < 8 or cy1 - cy0 < 8:
            return
        self.part = (slice(cy0, cy1), slice(cx0, cx1))
        for c in cels:                                                   # only the part that changes: a shot has up to 65 of them now
            p = cv2.resize(c, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA if X1 - X0 < c.shape[1] else cv2.INTER_CUBIC)[cy0 - Y0:cy1 - Y0, cx0 - X0:cx1 - X0]
            self.drawings.append(self.graded(p))
        self.seq = [(t, min(k, len(self.drawings) - 1)) for t, k in act["seq"]]
        for m in act.get("heads") or []:                                 # 10.7 where the head stands in each of them, from the painting's own measure to the page's
            if m is None:
                self.heads.append(None)
                continue
            m = np.array(m, np.float64)
            A, o, off = m[:, :2], np.array([x0, y0]), np.array([x, y])
            self.heads.append(np.column_stack([A, A @ off - off + kx * (m[:, 2] + o - A @ o)]))

    @staticmethod
    def _gone(M, at, p, al):
        """a mouth where the head is now"""
        import cv2
        c, size = np.array([at[1].start, at[0].start], np.float64), (p.shape[1], p.shape[0])
        M = np.column_stack([M[:, :2], M[:, :2] @ c + M[:, 2] - c]).astype(np.float32)
        return cv2.warpAffine(p, M, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), cv2.warpAffine(al[..., 0], M, size, flags=cv2.INTER_LINEAR)[..., None]

    def _drawing(self, t):
        n = next(k for a, k in reversed(self.seq) if a <= t + 1e-6)
        k = max(0, int(t * FPS + 1e-6))
        q = next((q for q in self.sheets if n == 0 or q["all"]), None)
        look = (n, int(q["idx"][min(k, len(q["idx"]) - 1)]), q["lid"][min(k, len(q["lid"]) - 1)]) if q else (n, 0, 0)
        if look != self.now:
            a = self.first
            if n:
                a = a.copy()
                a[self.part] = self.drawings[n]
            if q and look[1:] != (0, 0):
                if look not in q["full"]:
                    v, M = a[q["at"]].astype(np.float32), self.heads[n - 1] if 0 < n <= len(self.heads) else None
                    for p, al in ([q["mouths"][look[1] - 1]] if look[1] else []) + ([q["lids"][look[2] - 1]] if look[2] else []):
                        if M is not None:
                            p, al = self._gone(M, q["at"], p, al)
                        v = v * (1 - al) + p * al
                    q["full"][look] = v.clip(0, 255).astype(np.uint8)
                a = a.copy()
                a[q["at"]] = q["full"][look]
            self.a, self.now = a, look
        return n

    def stir(self, x, y, t):
        if self.s.get("flat"):
            return x, y
        t = math.floor(t * 12 + 1e-6) / 12 if self.twos else t
        import cv2
        at = lambda g: cv2.remap(g, ((x + .5) * self.gw / self.w - .5).astype(np.float32), ((y + .5) * self.gh / self.h - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)  # noqa: E731
        if self.head is None:                                            # nobody's face is known: what stands near gives a little in the air, more at its top than at its foot
            if self.much < 1:
                return x, y
            m = smooth((at(self.d) - .42) / .3) * np.clip(1 - y / self.h, 0, 1) * self.w * .0042 * self.s.get("life", 1.0)
            return (x + m * (np.sin(t * 1.25 + x / self.w * 2.2) + .4 * math.sin(t * 2.7))).astype(np.float32), (y + m * .5 * math.sin(t * 1.7)).astype(np.float32)
        R, (cx, cy), p = self.R, self.c, self.ph
        much = self.s.get("life", 1.0)
        k = min(int(t * FPS), len(self.loud) - 1)
        loud = float(self.loud[max(0, k - 2):k + 3].mean())
        deg = much * (.75 * math.sin(t * 1.05 + p[0]) + .45 * math.sin(t * 2.3 + p[1])) + loud * .5 * math.sin(t * 5.1 + p[2])
        a = math.radians(deg)
        q = np.hypot((x - cx) / (R * 1.15), (y - cy) / (R * 1.3))
        up = smooth((1.95 - q) / .95)
        # the head goes with its hair, around the neck
        px, py = self.chin[0], self.chin[1] + R * .35
        ux, uy = x - px, y - py
        dx, dy = (math.cos(a) - 1) * ux + math.sin(a) * uy, -math.sin(a) * ux + (math.cos(a) - 1) * uy
        dy = dy + R * .030 * loud
        # what hangs around it comes a little later
        ring = smooth((q - .72) / .3) * smooth((2.0 - q) / .5)
        dx = dx + ring * R * .016 * much * np.sin(t * 2.0 + p[3] + (y - cy) / R * 1.9)
        # the breath lifts the shoulders
        low = smooth((y - self.chin[1]) / (R * 1.3)) * np.exp(-((x - cx) / (R * 3.2)) ** 2)
        b = low * R * .014 * much * math.sin(t * 1.75 + p[4])
        m = at(self.with_)
        return (x + dx * up * m).astype(np.float32), (y + (dy * up + b) * m).astype(np.float32)

    def at(self, cam, k, by=1.0, t=0.0):
        self._drawing(t)
        return super().at(cam, k, by, t)
