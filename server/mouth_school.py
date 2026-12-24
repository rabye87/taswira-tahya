"""🎓 5.9 The mouth goes to school at rest: one setting, one step, on the last video that was made, against itself.

Before, nothing was really learned: the team moved the same setting on every face it knew without looking at any result, and the
coach judged a step by comparing two different videos, where another voice changes the score far more than any setting does. Now:
  · a video somebody waits for is always made with the best settings known, never with a try;
  · when the server rests, a few seconds of that same video are drawn twice, same picture, same voice: once as they were, once with
    ONE setting a step away;
  · both are measured the same way, and Gemini, when it answers, says which one looks more like a person talking without knowing
    which is which;
  · only a step that scores better stays. It is written in the changelog either way, and saved at once.
A face is touched only after three videos of it. What the team would like to change is tried here first, like any other step.
Settings only (numbers inside their limits), never code."""
import json
import os
import random
import shutil
import tempfile
import threading
import time

NEED = 3                                     # videos of a face before anything of it is tried
SECS = float(os.environ.get("MOUTH_SCHOOL_SECS", "5"))
STILL_SECS = 2.4                             # the slower engine of a still picture: minutes for each second
DAY = int(os.environ.get("MOUTH_SCHOOL_DAY", "6"))
MORE = 0.12                                  # the same video twice: a small step up already counts
_L = threading.RLock()


# ------------------------------------------------------------------ what is remembered (global/school.json)
def _file(db):
    return os.path.join(db.folder, "global", "school.json")


def load(db):
    try:
        with open(_file(db), encoding="utf-8") as f:
            d = json.load(f)
        assert isinstance(d, dict)
    except (FileNotFoundError, ValueError, AssertionError):
        d = {}
    return {"day": "", "n": 0, "kept": 0, "wishes": [], "faces": {}, "log": [], **d}


def save(db, d):
    d["log"], d["wishes"] = d["log"][-80:], d["wishes"][-12:]
    os.makedirs(os.path.dirname(_file(db)), exist_ok=True)
    with open(_file(db) + ".part", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(_file(db) + ".part", _file(db))


def videos(face) -> int:
    return len(face.meta.get("jobs") or [])


def wish(db, key, way, by="", n=None):
    """Somebody (the team) thinks a setting should move: the next lesson tries it first. The same wish waits only once."""
    with _L:
        d = load(db)
        if any(w["key"] == key and w["way"] == way for w in d["wishes"]):
            return False
        d["wishes"].append({"key": key, "way": 1 if way > 0 else -1, "by": by, "n": n, "t": time.time()})
        save(db, d)
    return True


def unwish(db, n) -> bool:
    with _L:
        d = load(db)
        left = [w for w in d["wishes"] if w.get("n") != n]
        gone = len(left) < len(d["wishes"])
        d["wishes"] = left
        save(db, d)
    return gone


# ------------------------------------------------------------------ the next step
# the two engines name the same thing differently
SAME = {"cpu": {"gain": "gain", "sharp": "fix"}, "code": {"gain": "gain", "sharp": "sharp", "sync": "sync"}}


def _tools(engine):
    """(keys that can move, the settings now, how to keep a new one, the step and the limits, the words)"""
    import coach
    import self_tune
    if engine == "cpu":
        return {"keys": list(coach.ORDER), "now": lambda db, f: coach.best(db, f.fid), "keep": lambda db, f, k, v: coach.settle(db, f.fid, k, v),
                "step": {k: v[3] for k, v in coach.KNOBS.items()}, "lim": {k: v[2] for k, v in coach.KNOBS.items()}, "say": coach.SAY}
    return {"keys": ["gain", "sharp", "sync"], "now": lambda db, f: self_tune.get(f), "keep": lambda db, f, k, v: self_tune.settle(db, f, k, v),
            "step": self_tune.STEP, "lim": self_tune.LIMITS, "say": self_tune.SAY}


def next_step(db, face, engine, only=None, sees=True):
    """What to try on this face now: a wish that fits first, then one setting after the other, each time the way that has not just failed.
    sees: Gemini answers today; without it only what the measures can hear and count is tried, not how clear the lips look."""
    t, d = _tools(engine), load(db)
    now, s = t["now"](db, face), d["faces"].get(face.fid, {})
    keys = [k for k in t["keys"] if (only is None or k in only) and (sees or k not in ("fix", "sharp", "bank"))]

    def step(k, way):
        lo, hi = t["lim"][k]
        v = max(lo, min(hi, now[k] + way * t["step"][k]))
        return int(round(v)) if isinstance(t["step"][k], int) else round(v, 3)
    for w in d["wishes"]:
        k = SAME[engine].get(w["key"])
        if k in keys and step(k, w["way"]) != now[k]:
            return {"key": k, "way": w["way"], "before": now[k], "after": step(k, w["way"]), "wish": w}
    turn = int(s.get("turn", 0))
    for i in range(len(keys)):
        k = keys[(turn + i) % len(keys)]
        for way in (s.get("ways", {}).get(k, 1), -s.get("ways", {}).get(k, 1)):
            if step(k, way) != now[k]:
                return {"key": k, "way": way, "before": now[k], "after": step(k, way), "wish": None}
    return None


def better(a, b, look=None):
    """a, b: the two measures (timing_fine 1-10, face_pct); look: Gemini's two marks (a, b) or None. -> (is b better?, score a, score b)"""
    ta, tb = float(a.get("timing_fine") or 1), float(b.get("timing_fine") or 1)
    if (b.get("face_pct") or 0) < (a.get("face_pct") or 0) - 0.1:
        return False, round(ta, 2), round(tb, 2)                      # the face is lost on some pictures
    if not look:
        return tb > ta + MORE, round(ta, 2), round(tb, 2)
    sa, sb = (ta + look[0]) / 2, (tb + look[1]) / 2
    return sb > sa + MORE and look[1] >= look[0] - 0.5 and tb >= ta - 0.8, round(sa, 2), round(sb, 2)


# ------------------------------------------------------------------ Gemini compares, without knowing which is which
LOOK = """Two versions, A and B, of the same few seconds of a talking person; only the mouth was drawn differently. The pictures come in pairs, the same moment of each version: {order}.
Judge like a strict dubbing supervisor: does the mouth look like a real person speaking (size of the opening, lips, teeth, inner mouth), clean, not blurred, not melting, not exaggerated?
Answer JSON: {{"a": 0-10, "b": 0-10, "why": "one short sentence in Tunisian Arabic (Arabic letters)"}}"""


def ask_eyes(AG, a, b, x, fps):
    """-> ((mark of a, mark of b), why) or (None, "")"""
    import gem
    import numpy as np
    n = len(AG.L.voice_energy(x, fps, int(len(x) / 16000 * fps)))
    e = AG.L.voice_energy(x, fps, n)
    ks = sorted(int(k) for k in np.argsort(-e)[:max(4, n // 3)][:: max(1, max(4, n // 3) // 4)][:4])
    flip = random.random() < 0.5
    first, second = AG.frames_at(b if flip else a, ks), AG.frames_at(a if flip else b, ks)
    parts = []
    for p, q in zip(first, second):
        for name, im in (("A", p), ("B", q)):
            parts += [{"text": name + ":"}, {"inline_data": {"mime_type": "image/jpeg", "data": AG._jpg(im)}}]
    if len(parts) < 8:
        return None, ""
    r = gem.ask([{"text": LOOK.format(order=", ".join("A B" for _ in first))}, *parts], 400, light=True, wait=60, k=AG.GEMINI_KEY)
    m = [max(0.0, min(10.0, float(r[k]))) for k in ("a", "b")]
    return ((m[1], m[0]) if flip else (m[0], m[1])), str(r.get("why", ""))[:160]


# ------------------------------------------------------------------ one lesson
def window(x, secs, fps=25.0):
    """Where the voice speaks most, on a whole picture."""
    import numpy as np
    import lipsync as L
    n = int(len(x) / 16000 * fps)
    w = int(secs * fps)
    if n <= w:
        return 0.0, n / fps
    e = (L.voice_energy(x, fps, n) > 0.2).astype(float)
    s = np.convolve(e, np.ones(w), "valid")
    k = int(np.argmax(s))
    return k / fps, secs


def lesson(AG, db, job, go=lambda: True):
    """job: {fid, engine, dir}: the folder of a video made by that engine. Returns the line for the changelog, or None when there was
    nothing to try. go() turns false when somebody needs the server: the lesson stops at once and is taken another time."""
    import self_tune
    c = AG.job_info(job["dir"])
    if not c or not c.get("fid"):
        return None
    face, engine = db.face(c["fid"]), "code" if c["engine"] == "code" else "cpu"
    if videos(face) < NEED:
        return None
    only = job.get("keys") if engine == "cpu" else None                 # what that way of drawing listens to: a still picture knows one setting only
    still = only is not None and "fix" not in only
    try:
        import gem
        sees = bool(AG.GEMINI_KEY) and gem.used_up(AG.GEMINI_KEY) is None
    except Exception:  # noqa: BLE001
        sees = False
    st = next_step(db, face, engine, only, sees)
    if st is None:
        return None
    tools, tmp = _tools(engine), tempfile.mkdtemp(prefix="mouth_")

    def stop(*a, **k):
        if not go():
            raise InterruptedError("somebody needs the server")
    try:
        x = AG.L.load_voice(c["voice"])
        t0, secs = window(x, STILL_SECS if still else SECS)
        src, wav = os.path.join(tmp, "src.mp4"), os.path.join(tmp, "v.wav")
        AG.L.run([AG.L.FF, "-v", "error", "-y", "-i", c.get("tl") or c["video"], "-ss", f"{t0:.3f}", "-t", f"{secs:.3f}", "-an", "-c:v", "libx264", "-preset", "veryfast",
                  "-crf", "12", "-pix_fmt", "yuv420p", src])
        AG.L.run([AG.L.FF, "-v", "error", "-y", "-i", c["voice"], "-ss", f"{t0:.3f}", "-t", f"{secs:.3f}", "-ac", "1", "-ar", "16000", wav])
        xs, now, made = AG.L.load_voice(wav), tools["now"](db, face), []
        for name, v in (("a", now), ("b", {**now, st["key"]: st["after"]})):
            stop()
            out = os.path.join(tmp, name + ".mp4")
            if engine == "cpu":
                import coach
                AG.cpu_engine(src, wav, out, os.path.join(tmp, name), tune=coach.env(v), progress=stop, note=stop, strict=True)
            else:
                AG.ML.render(db, face.fid, src, wav, out, 25.0, offset=-int(c.get("offset") or 0) + int(v["sync"]), gain=float(v["gain"]), sharp=float(v["sharp"]))
            made.append((out, AG.measure(out, xs, 25.0)))
        look, why = None, ""
        if sees:
            try:
                look, why = ask_eyes(AG, made[0][0], made[1][0], xs, 25.0)
            except Exception as e:  # noqa: BLE001  the measures alone decide
                print("[mouth] Gemini did not compare:", str(e)[:120], flush=True)
        if look is None and st["key"] in ("fix", "sharp", "bank"):
            return None                                               # how clear lips look can't be measured without eyes
        up, sa, sb = better(made[0][1], made[1][1], look)
        with _L:
            d = load(db)
            s = d["faces"].setdefault(face.fid, {})
            s["turn"] = int(s.get("turn", 0)) + (0 if up else 1)      # what helped is tried one step further next time
            s.setdefault("ways", {})[st["key"]] = st["way"] if up else -st["way"]
            if st["wish"]:
                d["wishes"] = [w for w in d["wishes"] if w != st["wish"]]
            d["n"], d["kept"] = d["n"] + 1, d["kept"] + int(up)
            d["log"].append({"t": round(time.time()), "fid": face.fid, "engine": engine, "key": st["key"], "before": st["before"], "after": st["after"],
                             "was": sa, "try": sb, "kept": up, "n": (st["wish"] or {}).get("n")})
            save(db, d)
        if up:
            tools["keep"](db, face, st["key"], st["after"])
        name = tools["say"][st["key"]][0 if st["after"] > st["before"] else 1]
        line = (f"🎓 {self_tune.face_name(face.fid)}: عاودنا {secs:.0f} ثواني من نفس الفيديو بـ «{name}». "
                + (f"السكور طلع من {sa:.2f} لـ {sb:.2f}: خلّيناها ✅" if up else f"ما طلعتش أحسن ({sb:.2f} وقبل {sa:.2f}): ما بدّلنا شي ↩️") + (f" {why}" if why else ""))
        self_tune.write(db, {"kind": "school", "fid": face.fid, "key": st["key"] if up else None, "before": st["before"], "after": st["after"], "text": line})
        return line
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class School:
    """The last videos made here, and one lesson after the other when nobody needs the server."""

    def __init__(self, most=3):
        self.jobs, self.most, self.next = [], most, 0.0

    def made(self, fid, engine, folder, keys=None):
        with _L:
            self.jobs = [j for j in self.jobs if j["dir"] != folder][-self.most + 1:] + [{"fid": fid, "engine": engine, "dir": folder, "keys": keys, "left": 4}]

    def step(self, AG, idle, now=None):
        """-> the line of the lesson, or None"""
        now = now or time.time()
        with _L:
            js = [j for j in self.jobs if j["left"] > 0 and os.path.isdir(j["dir"])]
            self.jobs = js
        if not js or now < self.next or not idle():
            return None
        db = AG.memory()
        today = time.strftime("%Y-%m-%d", time.gmtime(now))
        with _L:
            d = load(db)
            if d["day"] != today:
                d.update(day=today, n=0, kept=0)
                save(db, d)
        if d["n"] >= DAY:
            return None
        j = js[-1]
        j["left"] -= 1
        self.next = now + 900
        try:
            line = lesson(AG, db, j, idle)
        except InterruptedError:
            j["left"] += 1
            return None
        if line:
            AG.db_push([j["fid"]], "mouth lesson")
        return line
