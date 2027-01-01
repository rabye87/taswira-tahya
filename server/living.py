"""10.7 🎬 Real movement. Until 10.6 a drawing was bent, or changed into the next one: one saw it. Now every picture of a shot is drawn (living_child.py): from the painting, and from the
second painting where there is one, the maker finds the way between them as a body goes it. It runs on this server's own two cores: no graphics card, no share of a day that runs out.

    shots(F, …)      which shots, in what order, how long, with which words
    around(…)        the maker sees a small picture (288 x 512). So it is shown who acts, from near, not the whole place: a face that would be 40 points has 60
    grown(…)         back to the size of the painting: enlarged, and wherever the movement can be followed the painter's own strokes are laid over it again. The light stays the painting's
    head             a speaker's face stays the face that was painted: it goes where the head goes, and the mouths of his words (anim_face.py) are laid on it, at the same place

What is made is kept (one small film for each shot), by what it was made of: a film that was stopped, or that is made again with one new shot, only makes what is missing.
A shot that can't be made in time stays what it was in 10.6."""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
KEEP = Path(tempfile.gettempdir()) / "taswira-living"
MOST = int(os.environ.get("LIVING_MOST", "4500"))                        # seconds for the movement of one film
FPS, AREA = 24, 288 * 512
SEEN, LOST = 40, 24                                                      # a face of so many pixels in the maker's picture keeps its eyes; under the second number nobody has a face any more
AFTER = 72                                                               # pictures. At its end, everything would stand still; without it, people slide away and their faces become others
LONG = (33, 41, 49, 57, 65, 73)                                          # so many pictures may a clip have
log = lambda *a: print("[living]", *a, flush=True)  # noqa: E731
_L, _S = threading.Lock(), {"busy": False, "bad": 0.0, "why": ""}
_one = threading.Lock()                                                  # two makers at once don't fit into the memory


def on_() -> bool:
    """10.8 only when it is asked for (LIVING=on): what it makes melts the faces of small figures, and the owner wants clean drawings one after the other (toon.py)"""
    return os.environ.get("LIVING", "off") == "on"


def models() -> Path:
    import open_agent as OA
    return Path(OA.folder()) / "living"


def ready() -> bool:
    return on_() and (models() / "ready").exists()


def fits() -> bool:
    """is there room for it: memory and disk"""
    import shutil
    try:
        mem = int(re.search(r"MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) / 1e6
    except (OSError, TypeError):
        mem = 0
    return mem > 11 and (ready() or shutil.disk_usage(tempfile.gettempdir()).free > 22e9)


def wait(on=lambda t: None, most=900) -> bool:
    """the engine is on its way (sixteen gigabytes, once after each start): a film that needs it waits a little, instead of coming without it"""
    soon()
    end = time.time() + most
    while _S["busy"] and time.time() < end:
        on("يجيب في محرّك الحركة (مرّة وحدة برك)")
        time.sleep(5)
    return ready()


def soon() -> None:
    """brings the engine, once, beside everything else"""
    with _L:
        if not on_() or _S["busy"] or ready() or time.time() < _S["bad"] or not fits():
            return
        _S["busy"] = True

    def go():
        try:
            import pkgs
            import weights
            for g in ("torch", "human"):
                pkgs.install(g)
            for n in ("living", "living-words", "living-speller"):
                weights.bring(n, models())
            (models() / "ready").write_text("1", encoding="utf-8")
            log("the engine is here")
        except Exception as e:  # noqa: BLE001 - films stay as they were; asked again later
            _S["bad"], _S["why"] = time.time() + 3600, f"{type(e).__name__} {str(e)[:160]}"
            log("not yet:", _S["why"])
        finally:
            _S["busy"] = False
    threading.Thread(target=go, daemon=True).start()


# ------------------------------------------------------------------ what the maker is shown
def around(box, W, H, more=.14, least=.50, face=0):
    """box [px]: who acts -> (x0, y0, x1, y1) in the painting, and the size of the maker's picture. Not smaller than half of the painting's sides; when it would be nearly all of it, all of it. face [px]: how high the smallest face in it is; a small one gets a larger picture"""
    x0, y0, x1, y1 = box
    m = more * max(x1 - x0, y1 - y0)
    w, h = max(least * W, x1 - x0 + 2 * m), max(least * H, y1 - y0 + 2 * m)
    w, h = max(w, h * .5), max(h, w * .5)
    if w * h > .74 * W * H or w > W or h > H:
        w, h = W, H
    r = w / h

    def shape(most):
        return min(((a, b) for a in range(192, 833, 32) for b in range(192, 833, 32) if a * b <= most * 1.02), key=lambda s: (abs(math.log(s[0] / s[1] / r)) * 6 + (most - s[0] * s[1]) / most))
    q = shape(AREA)
    if face and face * q[1] / h < SEEN:
        q = shape(AREA * min(1.6, (SEEN * h / face / q[1]) ** 2))
    if (w, h) != (W, H) or abs(math.log(q[0] / q[1] / r)) > .004:       # the cut has exactly the maker's shape
        r = q[0] / q[1]
        w, h = (w, w / r) if w / h > r else (h * r, h)
        if w > W or h > H:
            w, h = (W, W / r) if W / H < r else (H * r, H)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a, b = min(max(0, cx - w / 2), W - w), min(max(0, cy - h / 2), H - h)
    return [round(a), round(b), min(W, round(a) + int(round(w))), min(H, round(b) + int(round(h)))], q


STYLE = {"storybook": "Hand-drawn storybook animation", "anime": "Japanese anime", "comic": "Animated comic", "animation": "Animated feature film", "clay": "Clay stop-motion animation", "felt": "Felt puppet animation",
         "watercolor": "Watercolour animation", "diorama": "Miniature animation"}


GO = re.compile(r"\b(walk|run|sprint|leap|jump|bend|fall|fly|flie|swim|climb|chas|lung|break|swing|danc|rid|driv|throw|crawl|step|rush|enter|leav)\w*", re.I)


def stays(s) -> bool:
    """does everybody stay in his place? Then the shot ends where it began, and nobody slides away"""
    g = s.get("go") or {}
    return bool(g["stays"]) if g else not GO.search(str(s.get("see") or ""))


def words_for(s, medium, still=False) -> str:
    """what happens, for the maker: who and what is seen, the one movement, the small life around it"""
    see = re.sub(r"\s+", " ", str(s.get("see") or "").replace("_", " ")).strip().rstrip(".")[:260]
    then = s.get("then") or {}
    act = re.sub(r"\s+", " ", str((s.get("go") or {}).get("what") or then.get("what") or "").replace("_", " ")).strip().rstrip(".")[:330]
    talk = s.get("talks_as")                                             # a beast that speaks: nobody draws its mouth afterwards
    if talk:
        act = (act + ". " if act and not then.get("mouth") else "") + f"The {talk} is talking: the jaw opens and closes with the words, the eyes blink and narrow, the head moves a little"
    if not act:
        act = "Small natural movement: a breath, a slow blink, the head turns slightly, hair and clothes move in the light wind" if stays(s) else "This movement goes on the way a real body does it, the legs and arms step and swing in turn"
    if still:                                                            # who speaks with a painted face: his words are laid on it later
        act += ". The head stays in its place and looks the same way, the lips move with the words"
    see = "" if s.get("go") else see + ". "                              # who wrote what moves has seen the painting; the script only wished for it
    return f"{act}. {see}Smooth natural motion. {STYLE.get(medium, 'Animation')}, bright even light that doesn't change, the camera stands still, the same person from beginning to end."


# ------------------------------------------------------------------ back to the size of the painting
def _run(threads=1):
    import onnxruntime as ort

    import enhance
    so = ort.SessionOptions()
    so.intra_op_num_threads, so.inter_op_num_threads, so.log_severity_level = threads, 1, 3
    return ort.InferenceSession(os.path.join(enhance.L.MODELS, "clear_reality_x4.onnx"), so, providers=["CPUExecutionProvider"])


def _held(p, f, face, cv2):
    """where the painted head stands in this picture: a 2 x 3 matrix from the painting to the picture, or None when it has turned away"""
    x0, y0, x1, y1 = face
    h, w = p.shape[:2]
    m = np.zeros((h, w), np.uint8)
    cv2.ellipse(m, (int((x0 + x1) / 2), int((y0 + y1) / 2)), (max(4, int((x1 - x0) * .62)), max(4, int((y1 - y0) * .62))), 0, 0, 360, 255, -1)
    pts = cv2.goodFeaturesToTrack(p, 90, .008, 2, mask=m)
    if pts is None or len(pts) < 10:
        return None
    n, ok, _ = cv2.calcOpticalFlowPyrLK(p, f, pts, None, winSize=(17, 17), maxLevel=3)
    b, ok2, _ = cv2.calcOpticalFlowPyrLK(f, p, n, None, winSize=(17, 17), maxLevel=3)
    good = (ok[:, 0] == 1) & (ok2[:, 0] == 1) & (np.abs(b - pts).reshape(-1, 2).max(1) < 1.2)
    if good.sum() < 8:
        return None
    M, inl = cv2.estimateAffinePartial2D(pts[good], n[good], method=cv2.RANSAC, ransacReprojThreshold=1.6)
    if M is None or inl.sum() < max(7, .3 * len(pts)):
        return None
    k, a = math.hypot(M[0, 0], M[1, 0]), math.degrees(math.atan2(M[1, 0], M[0, 0]))
    c = M @ np.array([(x0 + x1) / 2, (y0 + y1) / 2, 1])
    far = math.hypot(c[0] - (x0 + x1) / 2, c[1] - (y0 + y1) / 2) / max(1, x1 - x0)
    return M if .88 < k < 1.14 and abs(a) < 14 and far < .8 else None


def _steady(Ms, face):
    """the way of the head, without the trembling of the measuring; a gap is filled"""
    n = len(Ms)
    have = [i for i, m in enumerate(Ms) if m is not None]
    if len(have) < .85 * n:                                              # it turns: then all of it is the maker's, never now this face and now that one
        return [None] * n
    c = np.array([(face[0] + face[2]) / 2, (face[1] + face[3]) / 2])
    P = np.array([[*(Ms[i][:, :2] @ c + Ms[i][:, 2]), Ms[i][0, 0], Ms[i][1, 0]] for i in have])
    Q = np.stack([np.interp(np.arange(n), have, P[:, k]) for k in range(4)], 1)
    from scipy.ndimage import gaussian_filter1d, median_filter
    Q = gaussian_filter1d(median_filter(Q, (5, 1), mode="nearest"), 1.0, axis=0, mode="nearest")
    out = []
    for x, y, a, b in Q:
        A = np.array([[a, -b], [b, a]])
        out.append(np.column_stack([A, np.array([x, y]) - A @ c]))
    return out


def grown(film, first, last, out, face=None, whole=True, ff="ffmpeg", threads=2) -> dict:
    """film: the maker's small mp4. first, last (or None): the cut of the paintings, h x w x 3 RGB, as large as it stands in them. -> {"n", "heads": [2x3 or None]}, and the film in that size at out"""
    import cv2
    cv2.setNumThreads(1)
    H, W = first.shape[:2]
    c, small = cv2.VideoCapture(str(film)), []
    while True:
        ok, f = c.read()
        if not ok:
            break
        small.append(f)
    c.release()
    n = len(small)
    if n < 9:
        raise RuntimeError("no pictures")
    h, w = small[0].shape[:2]
    P = [(cv2.cvtColor(first, cv2.COLOR_RGB2BGR), 0)] + ([(cv2.cvtColor(last, cv2.COLOR_RGB2BGR), n - 1)] if last is not None else [])
    g = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in small]
    low = cv2.GaussianBlur(cv2.resize(P[0][0], (w, h), interpolation=cv2.INTER_AREA), (0, 0), 14).astype(np.float32)
    end = cv2.GaussianBlur(cv2.resize(P[-1][0], (w, h), interpolation=cv2.INTER_AREA), (0, 0), 14).astype(np.float32)
    f0, f1 = (cv2.GaussianBlur(small[i], (0, 0), 14).astype(np.float32) for i in (0, -1))
    heads = [None] * n
    if face:
        k = (w / W, h / H)
        q = [face[0] * k[0], face[1] * k[1], face[2] * k[0], face[3] * k[1]]
        pg = cv2.cvtColor(cv2.resize(P[0][0], (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        heads = _steady([_held(pg, x, q, cv2) for x in g], q)
        heads = [None if m is None else np.array([[m[0, 0], m[0, 1] * k[1] / k[0], m[0, 2] / k[0]], [m[1, 0] * k[0] / k[1], m[1, 1], m[1, 2] / k[1]]]) for m in heads]
        oval = np.zeros((H, W), np.float32)
        cv2.ellipse(oval, (int((face[0] + face[2]) / 2), int((face[1] + face[3]) / 2)), (max(6, int((face[2] - face[0]) * .56)), max(6, int((face[3] - face[1]) * .56))), 0, 0, 360, 1.0, -1)
        oval = cv2.GaussianBlur(oval, (0, 0), max(2.0, (face[2] - face[0]) * .07))
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    GX, GY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    sw, sh = max(8, W // 4), max(8, H // 4)
    edge = None
    if not whole:                                                        # the cut ends inside the painting: at its edge it is the painting
        m = max(16, min(W, H) // 11)
        e = np.minimum(np.minimum(np.arange(H)[:, None], H - 1 - np.arange(H)[:, None]), np.minimum(np.arange(W)[None], W - 1 - np.arange(W)[None])) / m
        e = np.clip(e, 0, 1)
        edge = (e * e * (3 - 2 * e)).astype(np.float32)[..., None]
    here = threading.local()

    def one(t):
        if not hasattr(here, "s"):
            here.s, here.dis = _run(1), cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        x = cv2.cvtColor(small[t], cv2.COLOR_BGR2RGB).astype(np.float32).transpose(2, 0, 1)[None] / 255
        o = here.s.run(None, {here.s.get_inputs()[0].name: x})[0][0].transpose(1, 2, 0)
        base = cv2.resize(cv2.cvtColor(np.clip(o, 0, 1).astype(np.float32) * 255, cv2.COLOR_RGB2BGR), (W, H), interpolation=cv2.INTER_AREA if o.shape[0] > H else cv2.INTER_CUBIC)
        a = t / (n - 1)
        drift = (low - f0) * (1 - a) + (end - f1) * a if last is not None else low - f0      # the maker's light is a little off, the same way all along; where he ends freely nobody knows how it should look
        base += cv2.resize(cv2.GaussianBlur(drift, (0, 0), 8), (W, H))
        num, den = base * .06, np.full((H, W, 1), .06, np.float32)
        sm = cv2.resize(base, (sw, sh), interpolation=cv2.INTER_AREA)
        for p, at in P:
            fl, back = here.dis.calc(g[t], g[at], None), here.dis.calc(g[at], g[t], None)
            r = cv2.remap(small[at], gx + fl[..., 0], gy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            e = np.abs(cv2.GaussianBlur(r, (0, 0), 1.2).astype(np.float32) - cv2.GaussianBlur(small[t], (0, 0), 1.2)).max(2)
            bb = np.dstack([cv2.remap(back[..., q], gx + fl[..., 0], gy + fl[..., 1], cv2.INTER_LINEAR) for q in (0, 1)])
            cyc = np.hypot(*(fl + bb).transpose(2, 0, 1))
            co = np.clip(1 - (e - 9) / 16, 0, 1) * np.clip(1 - (cyc - .7) / 1.5, 0, 1)
            co = cv2.GaussianBlur(cv2.erode(co.astype(np.float32), np.ones((9, 9))), (0, 0), 1.6)
            FL = cv2.resize(fl, (W, H), interpolation=cv2.INTER_CUBIC)
            hi = cv2.remap(p, GX + FL[..., 0] * W / w, GY + FL[..., 1] * H / h, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            cl = cv2.resize(co, (sw, sh))[..., None]
            d = cv2.GaussianBlur((sm - cv2.resize(hi, (sw, sh), interpolation=cv2.INTER_AREA)) * cl, (0, 0), 12) / (cv2.GaussianBlur(cl, (0, 0), 12)[..., None] + .02)
            hi += cv2.resize(d, (W, H))
            cw = (cv2.resize(co, (W, H))[..., None] ** 2) / (1 + abs(t - at) / n)
            num += hi * cw
            den += cw
        o = num / den
        if heads[t] is not None:                                         # the face that was painted, where the head is now
            M = heads[t].astype(np.float32)
            v = cv2.warpAffine(P[0][0], M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            m = cv2.warpAffine(oval, M, (W, H))[..., None]
            q = m > .5
            v += (o * q).sum((0, 1)) / max(1, q.sum()) - (v * q).sum((0, 1)) / max(1, q.sum())
            o = o * (1 - m) + v * m
        if edge is not None:
            o = o * edge + P[0][0] * (1 - edge)
        return np.clip(o + .5, 0, 255).astype(np.uint8)

    W2, H2 = W // 2 * 2, H // 2 * 2
    half = Path(out).with_suffix(".half.mp4")
    q = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W2}x{H2}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "13", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(half)],
                         stdin=subprocess.PIPE)
    with ThreadPoolExecutor(threads) as ex:
        for i in range(0, n, threads * 2):                               # never all the large pictures at once
            for o in ex.map(one, range(i, min(n, i + threads * 2))):
                q.stdin.write(np.ascontiguousarray(o[:H2, :W2]).tobytes())
    q.stdin.close()
    if q.wait():
        raise RuntimeError("the film couldn't be written")
    half.replace(out)
    return {"n": n, "heads": [None if m is None else [[round(float(v), 5) for v in r] for r in m] for m in heads]}


# ------------------------------------------------------------------ the shots of a film
def _child(job, most, on):
    import neural_lipsync as NL
    f = Path(job["box"]) / f"job{os.getpid()}-{threading.get_ident()}.json"
    f.write_text(json.dumps(job), encoding="utf-8")
    env = {k: q for k, q in NL._env().items() if k in ("PATH", "HOME", "LANG", "TMPDIR", "LD_LIBRARY_PATH", "VIRTUAL_ENV", "PYTHONPATH")} | {"OMP_NUM_THREADS": str(job["threads"]), "HF_HUB_OFFLINE": "1"}
    p = subprocess.Popen(["nice", "-n", "5", sys.executable, "-B", str(HERE / "living_child.py"), str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=job["box"], start_new_session=True)
    timer, err = threading.Timer(most, p.kill), []
    timer.start()
    threading.Thread(target=lambda: err.extend(p.stderr.read()[-600:].splitlines()[-2:]), daemon=True).start()
    try:
        for row in p.stdout:
            if row.startswith("{"):
                yield json.loads(row)
    finally:
        timer.cancel()
        if p.poll() is None:
            p.kill()
        if p.wait():
            log("the maker stopped:", p.returncode, " ".join(err)[:300])
        f.unlink(missing_ok=True)


def length(d) -> int:
    """how many pictures for a shot of d seconds: at most a third slower than life, never a standing picture"""
    want = min(LONG[-1], d * FPS / 1.3)
    return next((n for n in LONG if n >= want), LONG[-1])


def decent(film) -> bool:
    """what came out is looked at like every painting of this server (draw.py); when nobody can look, it isn't used"""
    from PIL import Image

    import draw
    l = pictures(film)
    try:
        return bool(l) and all(draw.indecent(Image.fromarray(l[k])) < .6 for k in {len(l) // 4, len(l) // 2, len(l) * 3 // 4, len(l) - 1})
    except Exception as e:  # noqa: BLE001
        log("nobody looked:", type(e).__name__, str(e)[:100])
        return False


def make(todo, on=lambda t: None, most=None, ff=None) -> dict:
    """todo: [{"i", "first": PIL, "last": PIL or None, "box": who acts [px] or None, "face": [px] or None, "words", "d", "small": the height of its smallest face [px], "room": how much is left around the box, "seed", "after": how long after its end the painting stands there again, "free": may it be drawn without that when nobody moves}], the most important first
    -> {i: {"film", "box", "n", "heads"}}: what could be made in the time. Never raises for one shot"""
    if ff is None:
        import media
        ff = media.ff()
    t0, most = time.time(), most or MOST
    KEEP.mkdir(parents=True, exist_ok=True)
    got, jobs = {}, []
    for s in todo:
        a = np.asarray(s["first"].convert("RGB"))
        b = np.asarray(s["last"].convert("RGB").resize(s["first"].size)) if s.get("last") is not None else None
        H, W = a.shape[:2]
        cut, (w, h) = around(s.get("box") or [0, 0, W, H], W, H, s.get("room", .14), face=s.get("small") or 0)
        if s.get("small") and s["small"] * h / (cut[3] - cut[1]) < LOST:
            log("shot", s["i"], "- faces too small to move")
            continue
        x0, y0, x1, y1 = cut
        n = length(s["d"])
        key = hashlib.sha256(b"7" + a.tobytes() + (b.tobytes() if b is not None else b"") + json.dumps([cut, w, h, n, s["words"], s.get("seed", 5), s.get("after", AFTER)]).encode()).hexdigest()[:28]
        q = {"i": s["i"], "key": key, "after": s.get("after", AFTER), "free": s.get("free", True), "cut": cut, "a": a[y0:y1, x0:x1], "b": b[y0:y1, x0:x1] if b is not None else None, "whole": cut == [0, 0, W, H], "face": [s["face"][0] - x0, s["face"][1] - y0, s["face"][2] - x0, s["face"][3] - y0]
             if s.get("face") else None, "job": {"key": key, "n": n, "w": w, "h": h, "fps": FPS, "seed": s.get("seed", 5), "words": s["words"]}}
        done = _kept(key)
        if (KEEP / f"{key}.no").exists():                                # tried already: nobody moved
            continue
        if done:
            got[s["i"]] = {**done, "box": cut}
        else:
            jobs.append(q)
    if jobs:                                                             # what was drawn before this server slept stands in the owner's chat (filmbase.py)
        import filmbase
        l = {k for k, _, _ in filmbase.there("l-")}
        for q in [q for q in jobs if "l-" + q["key"] in l]:
            b = filmbase.bring("l-" + q["key"], 90)
            if b and filmbase.unpack(b, KEEP) and (done := _kept(q["key"])):
                got[q["i"]] = {**done, "box": q["cut"]}
                jobs.remove(q)
    if not jobs or not ready() or not fits():
        return got
    from PIL import Image

    import enhance
    enhance.ensure_models()
    total = len(jobs)
    with _one:
        for q in jobs:
            for k in ("a", "b"):
                if q[k] is not None:
                    f = KEEP / f"{q['key']}.{k}.png"
                    Image.fromarray(q[k]).save(f, compress_level=1)
                    q["job"]["first" if k == "a" else "last"] = str(f)
            if q["b"] is None:                                           # no second painting: the first one stands beside it again, three seconds after its end. So people stay who they are, and are free to move until then
                q["job"].update(last=q["job"]["first"], after=q["after"], free=q["free"])
        m = models()
        job = {"box": str(KEEP), "threads": max(2, min(4, os.cpu_count() or 2)), "reader": str(m / "model.safetensors"), "speller": str(m / "tokenizer.json"), "maker": str(m / "ltxv-2b-0.9.8-distilled.safetensors"),
               "conf": str(HERE / "living.json"), "ff": ff, "end": t0 + most * .6, "shots": [q["job"] for q in jobs]}
        by, made = {q["key"]: q for q in jobs}, 0
        on("نقراو شنوّة يصير في كل مشهد")
        for r in _child(job, most, on):
            if "maker" in r:
                on(f"نرسمو الحركة بالحقّ: {total} مشاهد")
            if "drawn" in r:
                made += 1
                on(f"نرسمو الحركة بالحقّ: {made} من {total}")
            if r.get("why") == "still" and r.get("no") in by:
                (KEEP / f"{r['no']}.no").touch()
            if "done" in r and r["done"] in by:
                q = by[r["done"]]
                try:
                    if not decent(r["file"]):
                        log("shot", q["i"], "isn't shown")
                        continue
                    x = grown(r["file"], q["a"], q["b"], KEEP / f"{q['key']}.film.mp4", q["face"], q["whole"], ff)
                    (KEEP / f"{q['key']}.json").write_text(json.dumps(x), encoding="utf-8")
                    got[q["i"]] = {"film": str(KEEP / f"{q['key']}.film.mp4"), "box": q["cut"], **x}
                    on(f"الحركة تدخل في التصويرة: {len(got)} من {len(todo)}")
                    filmbase.keep("l-" + q["key"], filmbase.pack([KEEP / f"{q['key']}.film.mp4", KEEP / f"{q['key']}.json"], KEEP))
                except Exception as e:  # noqa: BLE001 - this shot stays what it was
                    log("shot", q["i"], type(e).__name__, str(e)[:160])
                finally:
                    for e in (".mp4", ".npy", ".a.png", ".b.png"):
                        (KEEP / (q["key"] + e)).unlink(missing_ok=True)
        for q in jobs:                                                   # the drawn numbers (.npy) stay: a second tap goes on from there
            for e in (".a.png", ".b.png"):
                (KEEP / (q["key"] + e)).unlink(missing_ok=True)
    log(len(got), "of", len(todo), "shots move,", round(time.time() - t0), "s")
    tidy()
    return got


def _kept(key):
    f, j = KEEP / f"{key}.film.mp4", KEEP / f"{key}.json"
    if f.exists() and j.exists():
        try:
            x = json.loads(j.read_text(encoding="utf-8"))
            os.utime(f)
            os.utime(j)
            return {"film": str(f), "n": int(x["n"]), "heads": x["heads"]}
        except (ValueError, KeyError, OSError):
            pass
    return None


def tidy(most=1_500_000_000):
    l = sorted((p for p in KEEP.glob("*") if p.is_file()), key=lambda p: p.stat().st_mtime) if KEEP.exists() else []
    n = sum(p.stat().st_size for p in l)
    for p in l:
        if n <= most:
            break
        n -= p.stat().st_size
        p.unlink(missing_ok=True)


def pictures(film) -> list:
    """all of one shot's pictures, RGB"""
    import cv2
    c, l = cv2.VideoCapture(str(film)), []
    while True:
        ok, f = c.read()
        if not ok:
            break
        l.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    c.release()
    return l
