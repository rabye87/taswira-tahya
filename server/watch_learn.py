"""👀 The agent watches and learns: films and documentaries that are free for anyone to use (public domain, from the
Internet Archive), and the owner's own videos.

From a film it keeps NUMBERS ONLY: for every frame where a person on screen is visibly the one speaking, the sound
around that frame (as in mesh_lipsync.audio_feats) and how the mouth is shaped (opening, width, chin, corners, as a
change from that person's closed mouth, in eye distances). No picture, no face, no voice is kept; the clip it looked
at is deleted as soon as it is read. It never opens YouTube or any streaming service: only Internet Archive items
whose own licence says public domain.

From the owner's own video (sent to the bot with the word «تعلّم») it also keeps the frames of his face, so the code
engine can draw that face's mouth.

All of it feeds mesh_lipsync's sound -> mouth mapping, which the code engine uses for every face.
"""
import json
import os
import random
import re
import shutil
import tempfile
import threading
import time
import urllib.parse
import urllib.request

import numpy as np

import lipsync as L
import mesh_lipsync as ML

IA = "https://archive.org"
# feature films and old TV series: people talking on camera (narrated documentaries teach nothing: no one on screen
# is the one speaking)
QUERY = ("mediatype:movies AND (collection:feature_films OR collection:classic_tv OR collection:film_noir "
         "OR collection:SciFi_Horror OR collection:Comedy_Films) AND licenseurl:*publicdomain*")
TRIES = 3               # places looked at in one film
FORMATS = ("512Kb MPEG4", "h.264", "h.264 IA", "MPEG4")
WINDOW = 30.0           # seconds looked at, at one place in a film
FPS = 12.5              # frames looked at per second (enough for a mouth, light on the CPU)
PER_DAY = int(os.environ.get("AGENT_WATCH_PER_DAY", "300"))     # places looked at a day (3 a film)
PAUSE = float(os.environ.get("AGENT_WATCH_PAUSE", "45"))
SPEAKS = 0.28           # mouth-voice match over 3 s above which the face on screen is taken as the one speaking
UA = "taswira-agent/1.0 (learns mouth movements from public-domain films)"


def log(*a):
    print("[watch]", *a, flush=True)


def _get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _seconds(v):
    if v is None:
        return 0.0
    s = str(v)
    if ":" in s:
        p = [float(x) for x in s.split(":")]
        while len(p) < 3:
            p.insert(0, 0.0)
        return p[0] * 3600 + p[1] * 60 + p[2]
    try:
        return float(s)
    except ValueError:
        return 0.0


def public_domain(meta):
    lic = str((meta or {}).get("licenseurl") or "").lower()
    return "publicdomain" in lic


# ------------------------------------------------------------------ reading speech: numbers only
def speaking_numbers(clip, x, min_face=48.0, info=None):
    """Frames of a clip where the face on screen is the one speaking: (A sound, Y mouth change, seconds kept).
    A 4-second stretch counts only when the face is found in most of it, faces the camera, is big enough, and its
    mouth opening follows the voice."""
    n, fps = clip["n"], clip["fps"]
    A = ML.audio_feats(x, fps, n)
    D = clip["D"]
    ok = np.array([clip["M"][k] is not None for k in range(n)])
    size = np.array([np.linalg.norm(clip["L"][k][454] - clip["L"][k][234]) if ok[k] else 0.0 for k in range(n)])
    keepA, keepY = [], []
    step = int(round(3 * fps))
    info = info if info is not None else {}
    info.setdefault("face", 0.0)
    info["face"] = max(info["face"], round(float((ok & (size >= min_face)).mean()), 2))
    info.setdefault("best", -1.0)
    info.setdefault("tested", 0)
    cuts = sorted(set(list(clip.get("cuts") or [0, n]) + [n]))
    kept = 0
    for a, b in zip(cuts[:-1], cuts[1:]):
        for s in range(a, b - step + 1, step // 2):
            idx = np.arange(s, s + step)
            good = ok[idx] & (size[idx] >= min_face) & (np.abs(clip["yaw"][idx]) < 0.35)
            if good.mean() < 0.75:
                continue
            gi = idx[good]
            gap = D[gi, 0]
            e = A[gi, 100]
            if e.mean() < 0.15 or np.std(gap) < 0.008 or np.std(e) < 1e-3:
                continue
            best = max(float(np.corrcoef(np.roll(e, sh), gap)[0, 1]) for sh in (-2, -1, 0, 1, 2))
            info["tested"] += 1
            info["best"] = round(max(info["best"], best), 2)
            if best < SPEAKS:
                continue
            neutral = np.percentile(D[gi], 8, axis=0)
            neutral[1:] = np.median(D[gi][gap <= np.percentile(gap, 25)][:, 1:], axis=0)
            keepA.append(A[gi])
            keepY.append(D[gi] - neutral)
            kept += len(gi) / fps
    if not keepA:
        return None, None, 0.0
    A, Y = np.concatenate(keepA), np.concatenate(keepY)
    _, first = np.unique(np.round(A[:, :20], 2), axis=0, return_index=True)   # overlapping stretches: once each
    first = np.sort(first)
    return A[first], Y[first], len(first) / fps


# ------------------------------------------------------------------ the store of what was watched
class Watched:
    """global/watch.npz (sound + mouth numbers) and global/watched.json (what was looked at, with its licence)."""

    def __init__(self, db):
        self.db = db
        self.dir = os.path.join(db.folder, "global")
        os.makedirs(self.dir, exist_ok=True)
        self.lock = threading.Lock()
        self.A = np.zeros((0, ML.AUDIO_DIM), np.float16)
        self.Y = np.zeros((0, 5), np.float16)
        self.src = np.zeros(0, np.int32)
        self.log = {"items": {}, "own": [], "seconds": 0.0, "days": {}}
        try:
            z = np.load(os.path.join(self.dir, "watch.npz"))
            self.A, self.Y, self.src = z["A"], z["Y"], z["src"]
        except (FileNotFoundError, KeyError, ValueError):
            pass
        try:
            with open(os.path.join(self.dir, "watched.json")) as f:
                self.log.update(json.load(f))
        except (FileNotFoundError, ValueError):
            pass

    def add(self, A, Y, tag, seconds):
        with self.lock:
            sid = len(self.log["items"]) + len(self.log["own"]) + 1
            self.A = np.concatenate([self.A, A.astype(np.float16)])
            self.Y = np.concatenate([self.Y, Y.astype(np.float16)])
            self.src = np.concatenate([self.src, np.full(len(A), sid, np.int32)])
            self.log["seconds"] = float(self.log.get("seconds", 0)) + float(seconds)
            if len(self.A) > 60000:          # keep it light: the newest 60 000 frames (~6 MB)
                cut = len(self.A) - 60000
                self.A, self.Y, self.src = self.A[cut:], self.Y[cut:], self.src[cut:]
            self.save()

    def save(self):
        tmp = os.path.join(self.dir, "watch.npz.part")
        with open(tmp, "wb") as f:
            np.savez(f, A=self.A, Y=self.Y, src=self.src)
        os.replace(tmp, os.path.join(self.dir, "watch.npz"))
        with open(os.path.join(self.dir, "watched.json"), "w") as f:
            json.dump(self.log, f, ensure_ascii=False)

    def today(self):
        return int(self.log["days"].get(time.strftime("%Y-%m-%d"), 0))

    def count_today(self):
        d = time.strftime("%Y-%m-%d")
        self.log["days"] = {d: self.today() + 1}

    def summary(self):
        items = self.log.get("items", {})
        used = [v for v in items.values() if v.get("kept", 0) > 0]
        own = self.log.get("own", [])
        ids = {o["jid"] for o in own if o.get("jid")}
        try:                       # every video of his that left mouth images in a face, «تعلّم» or a lip sync job
            for fid in self.db.index():
                ids.update(j for j in self.db.face(fid).meta.get("jobs", []) if j)
        except Exception:  # noqa: BLE001
            pass
        jobs = len([j for j in ids if not str(j).startswith("own")])
        return {"films_looked": len(items), "films_learned": len(used),
                "speech_minutes": round(float(self.log.get("seconds", 0)) / 60, 1), "frames": int(len(self.A)),
                "own_videos": len(ids) + len([o for o in own if not o.get("jid")]), "own_jobs": jobs,
                "own_speech_s": round(sum(float(o.get("seconds", 0)) for o in own), 1)}


_W = None
_wlock = threading.Lock()


def watched(db=None):
    global _W
    with _wlock:
        if _W is None:
            _W = Watched(db or ML_DB())
        return _W


def forget():
    """The database on disk was replaced: read it again next time."""
    global _W
    with _wlock:
        _W = None


def ML_DB():
    import lipsync_agent
    return lipsync_agent.memory()


# ------------------------------------------------------------------ films from the Internet Archive
class Library:
    def __init__(self):
        self.ids, self.page = [], random.randint(1, 20)

    def next_id(self, seen):
        for _ in range(4):
            if not self.ids:
                q = urllib.parse.quote(QUERY)
                url = (f"{IA}/advancedsearch.php?q={q}&fl%5B%5D=identifier&rows=100&page={self.page}"
                       f"&sort%5B%5D=downloads+desc&output=json")
                try:
                    docs = json.loads(_get(url))["response"]["docs"]
                except Exception as e:  # noqa: BLE001
                    log("search failed", e)
                    return None
                self.page = self.page + 1 if docs else 1
                self.ids = [d["identifier"] for d in docs if d.get("identifier") and d["identifier"] not in seen]
                random.shuffle(self.ids)
            while self.ids:
                i = self.ids.pop()
                if i not in seen:
                    return i
        return None


def pick_file(meta):
    files = [f for f in meta.get("files", []) if f.get("format") in FORMATS and f.get("name", "").lower().endswith(
        (".mp4", ".m4v"))]
    if not files:
        return None, 0.0
    files.sort(key=lambda f: (FORMATS.index(f["format"]), int(f.get("size") or 1e12)))
    f = files[0]
    return f["name"], _seconds(f.get("length"))


def watch_one(db, lib, tmp_root):
    """Look at TRIES places in one public-domain film; keep the numbers of whoever speaks on screen."""
    w = watched(db)
    iid = lib.next_id(set(w.log["items"]))
    if not iid:
        return None
    try:
        meta = json.loads(_get(f"{IA}/metadata/{urllib.parse.quote(iid)}"))
    except Exception as e:  # noqa: BLE001
        log("metadata failed", iid, e)
        return None
    md = meta.get("metadata") or {}
    entry = {"title": str(md.get("title") or iid)[:120], "license": str(md.get("licenseurl") or ""),
             "t": time.time(), "kept": 0.0}
    if not public_domain(md):          # the item's own licence must say public domain, whatever the search said
        entry["skipped"] = "licence"
        w.log["items"][iid] = entry
        w.save()
        return entry
    name, length = pick_file(meta)
    if not name or length < 60:
        entry["skipped"] = "no video"
        w.log["items"][iid] = entry
        w.save()
        return entry
    url = f"{IA}/download/{urllib.parse.quote(iid)}/{urllib.parse.quote(name)}"
    tmp = tempfile.mkdtemp(dir=tmp_root)
    entry["windows"], entry["at"] = 0, []
    try:
        # TRIES places spread over the film; only the 30 seconds looked at are fetched (HTTP range), then deleted
        span = max(0.0, length - WINDOW)
        starts = [span * (0.1 + 0.75 * (i + random.random()) / TRIES) for i in range(TRIES)]
        for start in starts:
            v, a = os.path.join(tmp, "v.mp4"), os.path.join(tmp, "a.wav")
            try:
                L.run([L.FF, "-v", "error", "-y", "-rw_timeout", "30000000", "-ss", f"{start:.1f}", "-i", url, "-t",
                       str(WINDOW), "-an", "-vf", f"fps={FPS},scale=-2:480", "-c:v", "libx264", "-preset", "veryfast",
                       "-crf", "23", v], net=True)
                L.run([L.FF, "-v", "error", "-y", "-rw_timeout", "30000000", "-ss", f"{start:.1f}", "-i", url, "-t",
                       str(WINDOW), "-vn", "-ac", "1", "-ar", "16000", a], net=True)
                clip = ML.read_clip(v, FPS)
                x = L.load_voice(a)
                A, Y, secs = speaking_numbers(clip, x, info=entry.setdefault("seen", {}))
                entry["windows"] += 1
                entry["at"].append(round(start))
                if A is not None:
                    entry["kept"] = round(entry["kept"] + secs, 1)
                    w.add(A, Y, iid, secs)
            except Exception as e:  # noqa: BLE001
                entry["skipped"] = "error: " + str(e)[:100]
            finally:
                for f in (v, a):
                    if os.path.exists(f):
                        os.remove(f)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    w.log["items"][iid] = entry
    w.save()
    return entry


class Watcher(threading.Thread):
    """Runs on the server: when no video is being made, it looks at one film every PAUSE seconds, up to PER_DAY a
    day. idle() says whether the server is free."""

    def __init__(self, idle, on_learned=None):
        super().__init__(daemon=True)
        self.idle, self.on_learned = idle, on_learned
        self.state = "starting"

    def run(self):
        time.sleep(120)                      # let the server settle after a restart
        db = ML_DB()
        lib = Library()
        tmp_root = tempfile.mkdtemp(prefix="watch_")
        pushed = time.time()
        while True:
            try:
                w = watched(db)
                if w.today() >= PER_DAY:
                    self.state = "done for today"
                    time.sleep(600)
                    continue
                if not self.idle():
                    self.state = "waiting: a video is being made"
                    time.sleep(30)
                    continue
                self.state = "watching"
                e = watch_one(db, lib, tmp_root)
                if e is not None:
                    for _ in range(max(1, int(e.get("windows") or 0))):
                        w.count_today()
                    w.save()
                    log(e.get("title"), e.get("kept"), e.get("seen", ""), e.get("skipped", ""))
                if time.time() - pushed > 1800:      # the copy on Hugging Face, every half hour at most
                    db.push([], "watched films")
                    pushed = time.time()
                self.state = "resting"
                time.sleep(PAUSE)
            except Exception as e:  # noqa: BLE001
                self.state = "error: " + str(e)[:80]
                time.sleep(300)


# ------------------------------------------------------------------ the owner's own video
def learn_own(video, jid="own", kind="learn"):
    """A video the owner sent to be learned from («تعلّم»), or the video of one of his lip sync jobs (kind "job"):
    its face goes into the face's mouth images, and where its own sound goes with the mouth, the sound + mouth numbers.
    Returns a report for the chat."""
    db = ML_DB()
    info = L.video_info(video)
    if not info or not info.get("audio"):
        return {"ok": False, "why": "no_sound"}
    fps = 25.0
    n = int(round(min(info["dur"], 120.0) * fps))
    tmp = tempfile.mkdtemp()
    try:
        tl = os.path.join(tmp, "v.mp4")
        L.run([L.FF, "-v", "error", "-y", "-i", video, "-t", f"{n / fps:.2f}", "-an", "-vf", f"fps={fps},scale=-2:'min(1280,ih)'",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", tl])
        clip = ML.read_clip(tl, fps, n)
        x = L.load_voice(video)
        A, Y, secs = speaking_numbers(clip, x[: int(n / fps * 16000)])
        fid = ML.face_for(db, clip)
        added = 0
        if fid and secs > 0:
            ML.learn_clip(db, fid, clip, x[: int(n / fps * 16000)], src=2, weight=1.0, job=jid)
            added = len(db.face(fid))
        elif fid and kind != "job":          # a job's face images were kept while the job was made
            ML.learn_clip(db, fid, clip, None, src=0, weight=1.0, job=jid, step=2)
        w = watched(db)
        if A is not None:
            w.add(A, Y, jid, secs)
        if A is not None or fid:          # 2.21.2: every video he gave counts, also when only his face was learned
            w.log["own"].append({"t": time.time(), "seconds": round(secs, 1) if A is not None else 0.0, "jid": jid,
                                 "kind": kind, "frames": added})
            w.save()
        if fid:
            with db.lock:
                db.face(fid).save()
            db.push([fid], "learned from the owner's video")
        return {"ok": True, "speech_s": round(secs, 1), "face": bool(fid), "frames": added,
                "dur": round(n / fps, 1)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _n(n, one, two, few, many):
    return one if n == 1 else two if n == 2 else f"{n} {few}" if 3 <= n <= 10 else f"{n} {many}"


def brain_text():
    """What the agent knows, for the chat (Tunisian Arabic)."""
    db = ML_DB()
    w = watched(db).summary()
    st = db.stats()
    faces = st["faces"]
    frames = sum(f["frames"] for f in faces.values())
    ag = [f["agree"] for f in faces.values() if f.get("agree") is not None]
    lines = ["🧠 شنوّة تعلّم الـ agent:",
             f"👀 تفرّج على {_n(w['films_looked'], 'فيلم واحد', 'زوز أفلام', 'أفلام', 'فيلم')} ووثائقيات ملك عام"
             f"، ولقى ناس يحكيو قدّام الكاميرا في {w['films_learned']} منهم",
             f"🗣️ {w['speech_minutes']} دقيقة كلام: {w['frames']} حركة فم مع الصوت (أرقام برك، بلا صور)",
             f"🙂 يعرف {_n(len(faces), 'وجه واحد', 'زوز وجوه', 'وجوه', 'وجه')}، فيهم {frames} صورة فم",
             f"🎬 فيديواتك اللي تعلّم منها: {w['own_videos']}"
             + (f" (منهم {w['own_jobs']} خدمة lip sync)" if w.get("own_jobs") else "")
             + (f"، فيهم {w['own_speech_s']:.0f} ثانية كلامك مع فمّك" if w.get("own_speech_s", 0) >= 1 else "")]
    if ag:
        lines.append(f"🧩 المحرّك بالكود قريب من LatentSync بـ {max(0, round(float(np.mean(ag)) * 100))}%")
    try:
        import self_tune
        last = self_tune.lines(self_tune.recent(db, n=5))
        if last:
            lines.append("🛠️ آخر ما بدّل في المحرّك متاعو:")
            lines.extend("• " + t for t in last)
    except Exception:  # noqa: BLE001
        pass
    lines.append("💾 الداتا محفوظة في Hugging Face" if st["remote"] == "on" else
                 "💾 الداتا في السرفار برك (تتمسح كي يتعاود يقوم)")
    return "\n".join(lines)
