"""Lip sync by code that learns from its own database.

The lower face is cut into a mesh of thousands of small pieces (an 88 x 72 grid of cells, driven by about 110 face
points). For every frame of the new voice the engine:
  1. turns the sound around that frame into a mouth shape (how open, how wide, where the chin is), with a mapping
     learned from every piece of video in the database where a known voice and a known mouth went together;
  2. picks from the database the frames of THIS face whose mouth is closest to that shape, keeping neighbouring
     frames together so the mouth moves like a real one (no flicker);
  3. moves the pieces of the mesh so the picked mouth lands exactly on the wanted shape and on the face as it is in
     the frame, matches the colour, and blends it in.

The database grows with every job: frames of the person's own video, and every LatentSync piece that came out in
sync (the "teacher"). Pieces that came out bad, and videos rated bad, are kept out or weighed down. The more a face
has been seen, the better the engine gets on it; a face it has never seen gets only what its own video shows.
"""
import io
import json
import os
import threading
import time
import zlib

import cv2
import numpy as np

import lipsync as L

# ------------------------------------------------------------------ face points (MediaPipe 478)
LIP_OUT = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
LIP_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]
LOW_LIP = [146, 91, 181, 84, 17, 314, 405, 321, 375, 95, 88, 178, 87, 14, 317, 402, 318, 324]
JAW = [132, 58, 172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 288, 361]
NOSE = [64, 98, 240, 97, 2, 326, 460, 327, 294, 1, 4, 5, 195, 197, 6, 168]
CHEEK = [205, 425, 207, 427, 187, 411, 50, 280, 36, 266, 203, 423, 206, 426, 216, 436, 212, 432, 202, 422,
         210, 430, 214, 434, 192, 416, 138, 367, 57, 287, 43, 273, 106, 335, 204, 424, 194, 418, 32, 262]
OVAL_LOW = [234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 288, 361, 323, 454]
KEEP = sorted(set(LIP_OUT + LIP_IN + JAW + NOSE + CHEEK + OVAL_LOW))
KI = {p: i for i, p in enumerate(KEEP)}

# canonical space: eyes level, 128 px apart, above the crop; the crop holds nose tip to below the chin
IOD, CW, CH, EY = 128.0, 352, 288, -40.0
CX = CW / 2.0
GRID = (88, 72)          # mesh cells across, down: 6336 pieces

AUDIO_DIM = 101
VERSION = 1


def log(*a):
    print("[mesh]", *a, flush=True)


# ------------------------------------------------------------------ geometry
def align(l):
    """2x3 matrix frame -> canonical (similarity from the eye corners, which a blink does not move)."""
    el = (l[33] + l[133]) / 2.0
    er = (l[362] + l[263]) / 2.0
    v = er - el
    s = IOD / max(1e-6, float(np.hypot(*v)))
    a = np.arctan2(v[1], v[0])
    c, si = np.cos(-a) * s, np.sin(-a) * s
    mid = (el + er) / 2.0
    R = np.array([[c, -si], [si, c]])
    t = np.array([CX, EY]) - R @ mid
    return np.hstack([R, t[:, None]]).astype(np.float64)


def apply(M, p):
    return p @ M[:, :2].T + M[:, 2]


def describe(c):
    """Mouth shape of canonical points c (KEEP order): inner gap, outer gap, width, chin, corners, in eye distances."""
    g = lambda i: c[KI[i]]
    nose = g(2)
    return np.array([(g(14)[1] - g(13)[1]) / IOD, (g(17)[1] - g(0)[1]) / IOD, (g(291)[0] - g(61)[0]) / IOD,
                     (g(152)[1] - nose[1]) / IOD, ((g(61)[1] + g(291)[1]) / 2 - nose[1]) / IOD], np.float32)


DW = np.array([3.0, 1.5, 1.2, 1.5, 0.8], np.float32)     # what matters most when two mouths are compared


# ------------------------------------------------------------------ sound
_BANK = None


def audio_feats(x, fps, n):
    """Per video frame: the voice around it (0.2 s before to 0.2 s after) as 5 time steps x 20 bands, levelled per
    voice so a loud mic and a quiet one look alike, plus the loudness."""
    global _BANK
    import scipy.signal
    if _BANK is None:
        _BANK = L.mel_bank()
    a = np.clip(x / (np.percentile(np.abs(x), 99.7) + 1e-9), -1, 1)
    a = scipy.signal.lfilter([1.0, -0.97], [1.0], a)
    spec = _BANK @ np.abs(scipy.signal.stft(a, nperseg=800, nfft=800, noverlap=600)[2])     # 80 x T at 80 / s
    spec = np.log10(np.maximum(1e-5, spec))
    spec = spec.reshape(20, 4, -1).mean(1)
    loud = spec.max(0)
    spec = spec - np.median(spec[:, loud > np.percentile(loud, 40)], axis=1, keepdims=True) if spec.shape[1] > 4 else spec
    T = spec.shape[1]
    e = L.voice_energy(x, fps, n)
    out = np.zeros((n, AUDIO_DIM), np.float32)
    for k in range(n):
        c = k * 80.0 / fps
        cols = []
        for o in (-12, -6, 0, 6, 12):
            j0 = int(round(c + o - 3)), int(round(c + o + 3))
            j0 = max(0, min(T - 1, j0[0])), max(1, min(T, j0[1]))
            cols.append(spec[:, j0[0]:max(j0[0] + 1, j0[1])].mean(1))
        out[k, :100] = np.concatenate(cols)
        out[k, 100] = e[k]
    return out


# ------------------------------------------------------------------ database
class Face:
    """Everything the engine knows about one face: frames (crop + points + shape), and the sound that went with
    them when it is known."""

    def __init__(self, fid, folder):
        self.fid, self.folder = fid, folder
        self.meta = {"fid": fid, "version": VERSION, "made": time.time(), "jobs": [], "teacher_pieces": 0,
                     "self_frames": 0, "agree": [], "code_ratings": [], "neutral": None, "sig": None}
        self.P = np.zeros((0, len(KEEP), 2), np.float16)
        self.D = np.zeros((0, 5), np.float32)
        self.A = np.zeros((0, AUDIO_DIM), np.float16)
        self.has_a = np.zeros(0, bool)
        self.w = np.zeros(0, np.float32)
        self.src = np.zeros(0, np.int8)            # 0 its own video, 1 LatentSync piece in sync, 2 its own speech
        self.seq = np.zeros(0, np.int64)           # consecutive frames of one clip have consecutive numbers
        self.job = []
        self.crops = []                            # JPEG bytes, canonical lower face
        self.dirty = False

    # ---------------------------------------------------------- storage
    def save(self):
        os.makedirs(self.folder, exist_ok=True)
        blob = b"".join(self.crops)
        off = np.cumsum([0] + [len(c) for c in self.crops]).astype(np.int64)
        tmp = os.path.join(self.folder, "bank.npz.part")
        with open(tmp, "wb") as f:
            np.savez(f, P=self.P, D=self.D, A=self.A, has_a=self.has_a, w=self.w, src=self.src, seq=self.seq,
                     job=np.array(self.job, dtype="U32"), off=off, blob=np.frombuffer(blob, np.uint8))
        os.replace(tmp, os.path.join(self.folder, "bank.npz"))
        meta = dict(self.meta)
        meta["frames"] = len(self.crops)
        tmp = os.path.join(self.folder, "meta.json.part")
        with open(tmp, "w") as f:
            json.dump(meta, f, ensure_ascii=False)
        os.replace(tmp, os.path.join(self.folder, "meta.json"))
        self.dirty = False

    @classmethod
    def load(cls, fid, folder):
        f = cls(fid, folder)
        try:
            with open(os.path.join(folder, "meta.json")) as fh:
                f.meta.update(json.load(fh))
            z = np.load(os.path.join(folder, "bank.npz"))
            f.P, f.D, f.A, f.has_a, f.w, f.src, f.seq = (z["P"], z["D"], z["A"], z["has_a"], z["w"], z["src"],
                                                         z["seq"])
            f.job = list(z["job"])
            off, blob = z["off"], z["blob"].tobytes()
            f.crops = [blob[off[i]:off[i + 1]] for i in range(len(off) - 1)]
        except FileNotFoundError:
            pass
        return f

    def __len__(self):
        return len(self.crops)

    def add(self, P, D, A, crops, src, weight, job):
        n = len(crops)
        if not n:
            return 0
        start = int(self.seq.max()) + 10 if len(self.seq) else 0
        self.P = np.concatenate([self.P, P.astype(np.float16)])
        self.D = np.concatenate([self.D, D.astype(np.float32)])
        has = A is not None
        self.A = np.concatenate([self.A, (A if has else np.zeros((n, AUDIO_DIM))).astype(np.float16)])
        self.has_a = np.concatenate([self.has_a, np.full(n, has)])
        self.w = np.concatenate([self.w, np.full(n, float(weight), np.float32)])
        self.src = np.concatenate([self.src, np.full(n, src, np.int8)])
        self.seq = np.concatenate([self.seq, start + np.arange(n)])
        self.job += [job] * n
        self.crops += crops
        self.dirty = True
        self.trim()
        return n

    def trim(self, cap=4000):
        """Keep the database small and varied: when full, drop the frames most like their neighbours (a still
        mouth repeated many times teaches nothing), weak ones first."""
        n = len(self.crops)
        if n <= cap:
            return
        d = np.r_[np.inf, np.linalg.norm(np.diff(self.D * DW, axis=0), axis=1)]
        score = d * (0.3 + self.w) * np.where(self.src >= 1, 1.5, 1.0)
        keep = np.sort(np.argsort(-score)[:cap])
        self._take(keep)

    def _take(self, keep):
        self.P, self.D, self.A, self.has_a = self.P[keep], self.D[keep], self.A[keep], self.has_a[keep]
        self.w, self.src, self.seq = self.w[keep], self.src[keep], self.seq[keep]
        self.job = [self.job[i] for i in keep]
        self.crops = [self.crops[i] for i in keep]
        self.dirty = True

    def weigh_job(self, job, factor):
        """A rating or a complaint on a job changes how much its frames count; very bad ones leave the database."""
        m = np.array([j == job for j in self.job], bool)
        if not m.any():
            return 0
        self.w[m] *= factor
        gone = (self.w < 0.15) & m
        if gone.any():
            self._take(np.where(~gone)[0])
        self.dirty = True
        return int(m.sum())

    # ---------------------------------------------------------- what it knows
    def neutral(self):
        if self.meta.get("neutral") is not None:
            return np.array(self.meta["neutral"], np.float32)
        if not len(self.D):
            return None
        closed = self.D[self.D[:, 0] <= np.percentile(self.D[:, 0], 15)]
        return np.median(closed, axis=0)

    def range_open(self):
        """How wide a mouth this face has been seen with (inner gap, eye distances)."""
        return float(np.percentile(self.D[:, 0], 97)) if len(self.D) else 0.0

    def summary(self):
        ag = self.meta.get("agree") or []
        return {"frames": len(self), "teacher_frames": int((self.src == 1).sum()), "own_speech_frames": int((self.src == 2).sum()),
                "voice_frames": int(self.has_a.sum()), "teacher_pieces": self.meta.get("teacher_pieces", 0),
                "open_max": round(self.range_open(), 3),
                "agree": round(float(np.mean(ag[-6:])), 3) if ag else None, "jobs": len(self.meta.get("jobs", []))}


# what goes to the copy beside the faces. team.json was missing: after every start the team had forgotten that it had already
# made a change, and made the same one again; speed.json is what the drawing code learned about reusing a face's motion
GLOBAL = (*(f"global/school/{i}.{e}" for i in range(3) for e in ("jpg", "wav")), "global/school/state.json", "index.json", "report.json",
          *(f"global/{n}" for n in ("watch.npz", "watched.json", "changelog.json", "prefs.json", "coach.json", "school.json", "team.json", "learned.json", "speed.json", "motion.json",
                                    "orders.json", "grown.json", "gym.json", "painter.json", "painter_stills.json", "library.json", "owner.json", "update.json", "avatar/avatar.bin", "avatar/kind.txt")))


class DB:
    """The agent's database on disk (a folder), shared by all faces, with an optional copy on Hugging Face so it
    outlives a restart of the server."""

    def __init__(self, folder, repo=None, token=None):
        self.folder, self.repo, self.token = folder, repo, token
        self.lock, self.sending = threading.RLock(), threading.Lock()
        self.faces = {}
        self.remote = "off"
        self.pulled, self.todo, self.fails, self.timer = False, set(), 0, None      # the copy was read; the faces still to send
        os.makedirs(os.path.join(folder, "faces"), exist_ok=True)

    # ---------------------------------------------------------- Hugging Face copy
    def pull(self, waits=(0, 3, 10, 25)):
        if not (self.repo and self.token):
            return False
        for w in waits:                                   # Hugging Face may be waking up too: without the copy, all is forgotten
            time.sleep(w)
            try:
                from huggingface_hub import HfApi, snapshot_download
                api = HfApi(token=self.token)
                api.create_repo(self.repo, repo_type="dataset", private=True, exist_ok=True)
                fids, newer = self._unsent()
                snapshot_download(self.repo, repo_type="dataset", local_dir=self.folder, token=self.token)
                for rel, b in newer.items():              # an update starts the program again on the same disk: what was not sent yet stays
                    p = os.path.join(self.folder, rel)
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p + ".part", "wb") as f:
                        f.write(b)
                    os.replace(p + ".part", p)
                self.todo |= set(fids)
                self.remote, self.pulled = "on", True
                return True
            except Exception as e:  # noqa: BLE001
                self.remote = f"error: {type(e).__name__}"
                log("pull failed", e)
        return False

    def _unsent(self):
        """The faces, and every file that goes to the copy, that were changed here and never reached it."""
        try:
            with open(os.path.join(self.folder, "unsent.json")) as f:
                fids = [x for x in json.load(f) if isinstance(x, str)]
        except (FileNotFoundError, ValueError, TypeError):
            return [], {}
        out = {}
        for rel in (*GLOBAL, *(f"faces/{x}/{n}" for x in fids for n in ("bank.npz", "meta.json"))):
            p = os.path.join(self.folder, rel)
            if os.path.exists(p):
                with open(p, "rb") as f:
                    out[rel] = f.read()
        return fids, out

    def _mark(self, on):
        p = os.path.join(self.folder, "unsent.json")
        try:
            if on:
                with open(p + ".part", "w") as f:
                    json.dump(sorted(self.todo), f)
                os.replace(p + ".part", p)
            elif os.path.exists(p):
                os.remove(p)
        except OSError as e:
            log("mark", e)

    def push(self, fids, note="agent learned"):
        """Sends what changed. 5.9: what could not be sent waits and goes with the next one, and is tried again by itself.
        Before, one failure (two sendings at the same moment were enough) stopped every later one until the server started
        again, and then all that was learned since was gone. A copy that was never read is never written over."""
        if not (self.repo and self.token):
            return False
        with self.lock:
            self.todo |= set(fids)
            self._mark(True)
        with self.sending:                                # one at a time: two commits together refuse each other
            if not self.pulled and (self.faces or not self.pull(waits=(0,))):
                return False
            with self.lock:
                now = sorted(self.todo)
            try:
                from huggingface_hub import HfApi, CommitOperationAdd
                api = HfApi(token=self.token)
                ops = []
                for fid in now:
                    d = os.path.join(self.folder, "faces", fid)
                    for name in ("bank.npz", "meta.json"):
                        p = os.path.join(d, name)
                        if os.path.exists(p):
                            ops.append(CommitOperationAdd(f"faces/{fid}/{name}", p))
                for rel in GLOBAL:
                    p = os.path.join(self.folder, rel)
                    if os.path.exists(p):
                        ops.append(CommitOperationAdd(rel, p))
                if ops:
                    api.create_commit(self.repo, ops, commit_message=note, repo_type="dataset")
                with self.lock:
                    self.todo -= set(now)
                    self._mark(bool(self.todo))
                    if self.timer is not None and self.timer is not threading.current_thread():
                        self.timer.cancel()              # nothing waits any more
                    self.timer = None
                self.remote, self.fails = "on", 0
                return True
            except Exception as e:  # noqa: BLE001
                self.remote, self.fails = f"error: {type(e).__name__}", self.fails + 1
                log("push failed", e)
                self.again(note)
                return False

    def again(self, note):
        """The next try by itself: in half a minute, then later and later (at most every half hour)."""
        with self.lock:
            if self.timer is not None and self.timer.is_alive() and self.timer is not threading.current_thread():
                return
            self.timer = threading.Timer(min(1800, 30 * 2 ** min(self.fails, 6)), self.push, args=([], note))
            self.timer.daemon = True
            self.timer.start()

    # ---------------------------------------------------------- faces
    def index(self):
        try:
            with open(os.path.join(self.folder, "index.json")) as f:
                return json.load(f)
        except (FileNotFoundError, ValueError):
            return {}

    def write_index(self, idx):
        with open(os.path.join(self.folder, "index.json"), "w") as f:
            json.dump(idx, f)

    def face(self, fid):
        with self.lock:
            if fid not in self.faces:
                self.faces[fid] = Face.load(fid, os.path.join(self.folder, "faces", fid))
            return self.faces[fid]

    def find(self, sig, look):
        """The known face this one is, or None. Two tests must agree: the shape of the face (eyes, nose, brows,
        cheeks) and how the lower face looks, aligned."""
        best, bd = None, 9.0
        for fid, info in self.index().items():
            d = float(np.linalg.norm(np.array(info["sig"], np.float32) - sig))
            if d < bd:
                best, bd = fid, d
        if best is None or bd > 0.09:
            return None, bd
        ref = self.index()[best].get("look")
        if ref is not None:
            r = np.frombuffer(zlib.decompress(bytes.fromhex(ref)), np.uint8).reshape(36, 44).astype(np.float32)
            a, b = r - r.mean(), look - look.mean()
            ncc = float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))
            if ncc < 0.55:
                return None, bd
        return best, bd

    def register(self, sig, look):
        with self.lock:
            idx = self.index()
            fid = "f%03d" % (len(idx) + 1)
            while fid in idx:
                fid = "f%03d" % (int(fid[1:]) + 1)
            idx[fid] = {"sig": [round(float(v), 4) for v in sig], "made": time.time(),
                        "look": zlib.compress(np.clip(look, 0, 255).astype(np.uint8).tobytes()).hex()}
            self.write_index(idx)
            return fid

    def stats(self):
        out = {"remote": self.remote, "faces": {}}
        for fid in self.index():
            out["faces"][fid] = self.face(fid).summary()
        return out


# ------------------------------------------------------------------ reading a clip
SIG_PTS = [33, 133, 362, 263, 70, 105, 107, 336, 334, 300, 1, 2, 98, 327, 168, 6, 234, 454, 10, 151]


def signature(C):
    """Shape of the upper face in canonical space (it does not move when speaking)."""
    s = C[:, SIG_PTS, :].reshape(len(C), -1)
    return (np.median(s, axis=0) / IOD).astype(np.float32)


def look_of(crop):
    g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    return cv2.resize(g[60:240, 66:286], (44, 36), interpolation=cv2.INTER_AREA).astype(np.float32)


def read_clip(path, fps=None, n=None, every=1):
    """Track a clip; per usable frame: canonical points (KEEP), all canonical points, crop, shape, matrix."""
    info = L.video_info(path)
    fps = fps or info["fps"]
    if n is None:
        n = int(round(info["dur"] * fps))
    lm, ok, cuts = L.track(path, fps, n)
    out = {"fps": fps, "n": n, "ok": ok, "cuts": cuts, "M": [None] * n, "C": np.full((n, 478, 2), np.nan, np.float32),
           "crops": [None] * n, "D": np.full((n, 5), np.nan, np.float32), "yaw": np.zeros(n, np.float32)}
    for k, f in enumerate(L.frames(path)):
        if k >= n:
            break
        if not ok[k] or k % every:
            continue
        M = align(lm[k])
        C = apply(M, lm[k])
        out["M"][k] = M
        out["C"][k] = C
        out["crops"][k] = cv2.warpAffine(f, M, (CW, CH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out["D"][k] = describe(C[KEEP])
        out["yaw"][k] = L.yaw(lm[k])
    out["L"] = lm
    return out


def jpeg(img):
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 94])[1].tobytes()


def unjpeg(b):
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)


# ------------------------------------------------------------------ learning
def face_for(db, clip, make=True):
    good = [k for k in range(clip["n"]) if clip["M"][k] is not None]
    if len(good) < 3:
        return None
    sig = signature(clip["C"][good])
    mid = good[len(good) // 2]
    look = look_of(clip["crops"][mid])
    fid, d = db.find(sig, look)
    if fid is None and make:
        fid = db.register(sig, look)
        log("new face", fid, "nearest", round(d, 3))
    return fid


def learn_clip(db, fid, clip, voice_x=None, src=0, weight=1.0, job="", step=1):
    """Put a clip's frames into the face's database. voice_x: the sound that goes with these frames (16 kHz),
    when it is known and the face really says it."""
    face = db.face(fid)
    ks = [k for k in range(0, clip["n"], step) if clip["M"][k] is not None]
    if not ks:
        return 0
    A = audio_feats(voice_x, clip["fps"], clip["n"])[ks] if voice_x is not None else None
    P = clip["C"][ks][:, KEEP]
    D = clip["D"][ks]
    crops = [jpeg(clip["crops"][k]) for k in ks]
    with db.lock:
        added = face.add(P, D, A, crops, src, weight, job)
        if job and job not in face.meta["jobs"]:
            face.meta["jobs"].append(job)
        if src == 1:
            face.meta["teacher_pieces"] = int(face.meta.get("teacher_pieces", 0)) + 1
        else:
            face.meta["self_frames"] = int(face.meta.get("self_frames", 0)) + added
        face.meta["neutral"] = None
        nt = face.neutral()
        face.meta["neutral"] = [float(v) for v in nt] if nt is not None else None
    return added


class Mapper:
    """Sound -> mouth shape (change from the closed mouth), a ridge regression on every frame of every face that
    has a known voice; the face's own frames count three times. Retrained when asked; small and quick."""

    def __init__(self, db, fid=None, hold_job=None):
        Xs, Ys, Ws = [], [], []
        for f in db.index():
            face = db.face(f)
            m = face.has_a & (face.w > 0.2)
            if hold_job:
                m &= np.array([j != hold_job for j in face.job], bool)
            if not m.any():
                continue
            nt = face.neutral()
            Xs.append(face.A[m].astype(np.float32))
            Ys.append(face.D[m] - nt)
            Ws.append(face.w[m] * (3.0 if f == fid else 1.0))
        try:     # what the agent learned by watching films and the owner's videos (numbers only)
            z = np.load(os.path.join(db.folder, "global", "watch.npz"))
            if len(z["A"]):
                Xs.append(z["A"].astype(np.float32))
                Ys.append(z["Y"].astype(np.float32))
                Ws.append(np.full(len(z["A"]), 0.6, np.float32))
                self.watched = int(len(z["A"]))
        except (FileNotFoundError, KeyError, ValueError):
            pass
        self.n = int(sum(len(x) for x in Xs))
        self.share = 0.0
        self.watched = getattr(self, "watched", 0)
        if self.n < 60:
            self.W = None
            return
        X, Y, w = np.concatenate(Xs), np.concatenate(Ys), np.concatenate(Ws)
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-3
        Z = np.hstack([(X - self.mu) / self.sd, np.ones((len(X), 1))])
        lam = 30.0 + 2000.0 / max(1.0, self.n / 100.0)
        Wz = Z * w[:, None]
        self.W = np.linalg.solve(Z.T @ Wz + lam * np.eye(Z.shape[1]), Wz.T @ Y)

    def prior(self, A, energy, open_to=0.11):
        """What is known about speech before any data: the mouth opens with the voiced sound, closes in the gaps
        (m, b, p and pauses), widens on bright sounds (i, e) and rounds on dark ones (o, u)."""
        from scipy.ndimage import gaussian_filter1d
        e = gaussian_filter1d(np.clip(energy, 0, 1.4), 0.7)
        # syllables: the voiced bands now against the last half second, so the mouth opens and closes with each
        # syllable even when the voice never drops to silence
        env = A[:, 42:52].mean(1)
        local = env - gaussian_filter1d(env, 6.0, mode="nearest")
        z = lambda v: (v - np.median(v)) / (np.std(v) + 1e-6)
        drive = 0.45 * z(env) + 0.9 * z(local)
        o = 1.0 / (1.0 + np.exp(-1.6 * (drive - 0.1)))
        o = gaussian_filter1d(o, 0.6) * np.clip(e / 0.25, 0, 1)
        o = np.clip(o / (np.percentile(o[e > 0.15], 90) + 1e-6) if (e > 0.15).sum() > 5 else o, 0, 1.15)
        y = np.zeros((len(A), 5), np.float32)
        y[:, 0] = open_to * o
        y[:, 1] = 0.8 * y[:, 0]
        mid = A[:, 40:60]
        bright = mid[:, 9:15].mean(1) - mid[:, 2:7].mean(1)
        y[:, 2] = 0.05 * np.tanh(bright / 1.5) * (e > 0.15)
        y[:, 3] = 0.45 * y[:, 0]
        return y

    def __call__(self, A, energy, open_to=0.11):
        """Blend: the prior first, what was learned takes over as the database grows."""
        base = self.prior(A, energy, open_to)
        if self.W is None:
            return base
        Z = np.hstack([(A - self.mu) / self.sd, np.ones((len(A), 1))])
        learned = (Z @ self.W).astype(np.float32)
        a = min(0.85, self.n / (self.n + 3000.0))
        self.share = a
        return (1 - a) * base + a * learned


def agreement(db, fid, clip, voice_x, job):
    """How close the engine's mouth comes to the teacher's on a piece it has not learned from: correlation of the
    mouth opening over time (1 = moves exactly the same)."""
    mp = Mapper(db, fid, hold_job=job)
    if mp.W is None:
        return None
    ks = [k for k in range(clip["n"]) if clip["M"][k] is not None]
    if len(ks) < 10:
        return None
    A = audio_feats(voice_x, clip["fps"], clip["n"])[ks]
    pred = mp(A, A[:, 100])[:, 0]  # prior + learned, as rendered
    real = clip["D"][ks][:, 0]
    if np.std(real) < 1e-4 or np.std(pred) < 1e-4:
        return None
    return float(np.corrcoef(pred, real)[0, 1])


# ------------------------------------------------------------------ drawing
_GRID_CACHE = {}


def _grid():
    if "g" not in _GRID_CACHE:
        gx, gy = np.meshgrid(np.linspace(0, CW - 1, GRID[0] + 1), np.linspace(0, CH - 1, GRID[1] + 1))
        border = [(x, y) for x in np.linspace(0, CW - 1, 9) for y in (0, CH - 1)] + \
                 [(x, y) for y in np.linspace(0, CH - 1, 8)[1:-1] for x in (0, CW - 1)]
        _GRID_CACHE["g"] = (np.stack([gx.ravel(), gy.ravel()], 1), np.array(border, np.float64))
    return _GRID_CACHE["g"]


def mesh_warp(img, src, dst):
    """Move the pieces: every mesh vertex follows the face points around it (thin-plate spline from dst back to
    src), then each of the 6336 cells is filled from where its corners came from."""
    from scipy.interpolate import RBFInterpolator
    verts, border = _grid()
    S = np.vstack([src, border])
    T = np.vstack([dst, border])
    f = RBFInterpolator(T, S - T, kernel="thin_plate_spline", smoothing=1.0)
    disp = f(verts).reshape(GRID[1] + 1, GRID[0] + 1, 2)
    mx = cv2.resize((verts[:, 0].reshape(GRID[1] + 1, GRID[0] + 1) + disp[..., 0]).astype(np.float32), (CW, CH),
                    interpolation=cv2.INTER_LINEAR)
    my = cv2.resize((verts[:, 1].reshape(GRID[1] + 1, GRID[0] + 1) + disp[..., 1]).astype(np.float32), (CW, CH),
                    interpolation=cv2.INTER_LINEAR)
    return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def lower_mask(C_now, C_tgt):
    """Where the new lower face goes: under the nose, inside the face outline (now or wanted, whichever is lower),
    a little past the chin; soft edges."""
    m = np.zeros((CH, CW), np.float32)
    pts = []
    for C in (C_now, C_tgt):
        oval = C[[KI[i] for i in OVAL_LOW]]
        pts.append(oval)
    oval = np.vstack(pts)
    top = min(C_now[KI[2]][1], C_tgt[KI[2]][1]) + 4
    hull = cv2.convexHull(np.vstack([oval, oval + [0, 0.10 * IOD]]).astype(np.float32))
    cv2.fillConvexPoly(m, hull.astype(np.int32), 1.0)
    m[:int(max(0, top)), :] = 0
    # leave the cheeks' outer edge to the frame itself (hair, beard edge, background)
    cv2.rectangle(m, (0, 0), (int(C_now[KI[234]][0]) + 6, CH), 0, -1)
    cv2.rectangle(m, (int(C_now[KI[454]][0]) - 6, 0), (CW, CH), 0, -1)
    k = int(0.09 * IOD) | 1
    m = cv2.GaussianBlur(cv2.erode(m, np.ones((5, 5), np.uint8)), (k * 2 + 1, k * 2 + 1), 0)
    return m


def colour_to(src, ref, mask):
    w = (mask > 0.3)
    if w.sum() < 50:
        return src
    a = cv2.cvtColor(src, cv2.COLOR_BGR2LAB).astype(np.float32)
    b = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).astype(np.float32)
    for c in range(3):
        ma, sa = a[..., c][w].mean(), a[..., c][w].std() + 1e-3
        mb, sb = b[..., c][w].mean(), b[..., c][w].std() + 1e-3
        a[..., c] = (a[..., c] - ma) * np.clip(sb / sa, 0.85, 1.18) + mb
    return cv2.cvtColor(a.clip(0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def clearer(img, M, k=1.0):
    """The database keeps each mouth at a fixed size (eyes 128 px apart). When the face in the video is bigger, the
    mouth gets stretched and soft; this gives back edge detail (lips, teeth) in proportion to the stretch, gently,
    so skin doesn't turn grainy. k: the face's own clearness, which the agent tunes (self_tune.py)."""
    s = float(np.sqrt(abs(np.linalg.det(np.asarray(M, np.float64)[:, :2]))))   # database px per video px
    amount = float(np.clip(0.3 + (1.0 / max(s, 1e-3) - 1.0) * 0.6, 0.3, 0.9)) * float(np.clip(k, 0.3, 1.6))
    f = img.astype(np.float32)
    soft = cv2.GaussianBlur(f, (0, 0), 1.1)
    edge = f - soft
    edge = np.clip(edge, -24, 24)                                  # no halos around the lips
    return np.clip(f + amount * edge, 0, 255).astype(np.uint8)


def mouth_inside(img, C, gap_px):
    """When the mouth must open wider than any frame the database has, the space between the lips is painted dark,
    with the upper teeth showing under the upper lip."""
    if gap_px < 3:
        return img
    poly = C[[KI[i] for i in LIP_IN]].astype(np.int32)
    m = np.zeros(img.shape[:2], np.uint8)
    cv2.fillPoly(m, [poly], 255)
    inside = img.copy()
    inside[:] = (28, 22, 34)
    up = C[[KI[i] for i in (78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308)]]
    teeth = np.vstack([up, up[::-1] + [0, min(0.22 * gap_px + 2, 9)]]).astype(np.int32)
    cv2.fillPoly(inside, [teeth], (200, 205, 212))
    inside = cv2.GaussianBlur(inside, (5, 5), 0)
    mm = cv2.GaussianBlur(m, (5, 5), 0).astype(np.float32)[..., None] / 255.0
    return (img * (1 - mm) + inside * mm).astype(np.uint8)


def choose(face, want, yaw_now, top=14):
    """Pick a database frame for every output frame: close to the wanted shape and the head's turn, and moving on
    to the next frame of the same clip when that still fits (a real mouth moving, not a slideshow)."""
    n = len(want)
    D = face.D * DW
    Wn = want * DW
    seq = face.seq
    pos = {int(s): i for i, s in enumerate(seq)}
    cand, cost = [], []
    yaw_b = np.zeros(len(face))  # yaw is not stored; the canonical points already remove most of the pose
    for k in range(n):
        d = np.linalg.norm(D - Wn[k], axis=1) + 0.15 / (0.3 + face.w)
        idx = np.argpartition(d, min(top, len(d) - 1))[:top]
        cand.append(idx)
        cost.append(d[idx])
    # Viterbi: a jump to another frame costs, the next frame of the same clip is free
    J = 0.06
    best = cost[0].copy()
    back = []
    for k in range(1, n):
        prev, cur = cand[k - 1], cand[k]
        nxt = seq[prev][:, None] + 1 == seq[cur][None, :]
        same = prev[:, None] == cur[None, :]
        trans = np.where(nxt, 0.0, np.where(same, 0.02, J))
        tot = best[:, None] + trans
        b = tot.argmin(0)
        back.append(b)
        best = tot[b, np.arange(len(cur))] + cost[k]
    path = [int(best.argmin())]
    for b in reversed(back):
        path.append(int(b[path[-1]]))
    path.reverse()
    return [int(cand[k][path[k]]) for k in range(n)]


def render(db, fid, timeline, voice, out, fps, offset=0, gain=1.35, progress=None, pieces=None, clip=None, sharp=True):
    """Draw the new mouth on every frame of `timeline` (a silent clip as long as the voice) and write `out` with the
    voice. offset: frames to delay the mouth (+) or the voice (-). gain: how much the mouth moves (1 = learned).
    sharp: give back the detail the database picture loses when the face in the video is bigger than it."""
    x = L.load_voice(voice)
    info = L.video_info(timeline)
    n = int(round(info["dur"] * fps))
    clip = clip or read_clip(timeline, fps, n)
    face = db.face(fid)
    if len(face) < 20:
        raise RuntimeError("database too small for this face")
    A = audio_feats(x, fps, n)
    mp = Mapper(db, fid)
    open_to = float(np.clip(np.percentile(face.D[:, 0], 97) - face.neutral()[0], 0.07, 0.16))
    delta = mp(A, A[:, 100], open_to) * gain
    from scipy.ndimage import gaussian_filter1d
    delta = gaussian_filter1d(delta, 0.8, axis=0, mode="nearest")
    if offset:
        delta = np.roll(delta, int(offset), axis=0)
        if offset > 0:
            delta[:offset] = 0
        else:
            delta[offset:] = 0
    nt = face.neutral()
    want = nt + delta
    want[:, 0] = np.maximum(want[:, 0], nt[0] * 0.6)
    max_open = face.range_open()
    if max_open > 0:      # 2.21: no wider than real pictures of this mouth show; a painted inside looks fake
        want[:, 0] = np.minimum(want[:, 0], max_open * 1.08)
    pick = choose(face, want, clip["yaw"])

    W, H = info["w"], info["h"]
    tmpv = out + ".v.mp4"
    import media
    proc = media.popen(
        [L.FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", tmpv], stdin=-1)
    t0 = time.time()
    for k, frame in enumerate(L.frames(timeline)):
        if k >= n:
            break
        M = clip["M"][k]
        if M is not None:
            r = pick[k]
            src_c = face.P[r].astype(np.float64)
            now = clip["C"][k][KEEP].astype(np.float64)
            dst = src_c.copy()
            # stick the picked lower face to the face as it is now (nose and upper cheeks)
            anchor = [KI[i] for i in NOSE]
            dst += (now[anchor] - src_c[anchor]).mean(0)
            # then move the pieces so the mouth is exactly as wide open as the sound asks
            g_have, g_want = float(face.D[r][0]), float(want[k][0])
            dy = (g_want - g_have) * IOD
            low = [KI[i] for i in LOW_LIP]
            dst[low, 1] += dy * 0.85
            jaw = [KI[i] for i in JAW]
            cw = np.array([0.15, 0.3, 0.45, 0.6, 0.75, 0.85, 0.95, 1.0, 1.0, 1.0, 0.95, 0.85, 0.75, 0.6, 0.45, 0.3, 0.15])
            dst[jaw, 1] += dy * 0.55 * cw
            for i in (205, 425, 207, 427, 187, 411, 50, 280, 36, 266, 203, 423, 206, 426, 216, 436, 212, 432, 202, 422,
                      210, 430, 214, 434, 192, 416, 138, 367):
                dst[KI[i]] = now[KI[i]] if i in (205, 425, 50, 280, 36, 266, 203, 423, 187, 411) else dst[KI[i]]
            crop = unjpeg(face.crops[r])
            moved = mesh_warp(crop, src_c, dst)
            now_crop = cv2.warpAffine(frame, M, (CW, CH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            m = lower_mask(now, dst)
            moved = colour_to(moved, now_crop, m)
            if sharp:
                moved = clearer(moved, M, 1.0 if sharp is True else float(sharp))
            Mi = cv2.invertAffineTransform(M)
            back = cv2.warpAffine(moved, Mi, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            mb = cv2.warpAffine(m, Mi, (W, H), flags=cv2.INTER_LINEAR)[..., None]
            frame = (frame * (1 - mb) + back * mb).astype(np.uint8)
        proc.stdin.write(frame.tobytes())
        if progress and k % 25 == 0:
            progress(k / max(1, n), time.time() - t0)
    proc.stdin.close()
    proc.wait()
    L.run([L.FF, "-v", "error", "-y", "-i", tmpv, "-i", voice, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
           "-c:a", "aac", "-b:a", "160k", "-shortest", out])
    os.remove(tmpv)
    return {"frames": n, "picked_unique": len(set(pick)), "mapper_frames": mp.n, "learned_share": round(mp.share, 2),
            "seconds": round(time.time() - t0, 1)}
