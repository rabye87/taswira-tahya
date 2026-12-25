"""📂 The person's videos, kept for good.

Every finished video, with the photo or video and the voice it was made from, goes to a private dataset on the
person's own Hugging Face account (<owner>/taswira-videos, or VAULT_REPO). Only that account can see it. The server
itself forgets videos after a few hours and on every restart; this copy stays until the person deletes it in the app.

Layout in the dataset:
  index.json                      {"<telegram id>": {"<job id>": {meta}}}
  <telegram id>/<job id>/out.mp4  the video (out.webm for a webm sent from the app)
  <telegram id>/<job id>/thumb.jpg
  <telegram id>/<job id>/in.*     what it was made from (photo.in / video.in, voice.in), for «عاود»
"""
import json
import os
import queue
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import media

ROOT = Path(tempfile.gettempdir()) / "taswira-vault"
STAGE = ROOT / "stage"            # files waiting to go up
CACHE = ROOT / "cache"            # files brought back down to be watched or made again
CACHE_MAX = 1_500_000_000         # bytes kept in the cache before the oldest go

_lock = threading.RLock()
_q: "queue.Queue" = queue.Queue()
S = {"repo": None, "remote": "off", "index": {}, "started": False, "error": ""}

TITLES = {"lipsync": "👄 يحكي فيديو", "lipsync_fix": "🔧 نسخة مصلّحة", "talk": "🗣️ تصويرة تحكي", "upload": "📤 من التطبيق", "enhance": "✨ حسّن 4K", "captions": "✍️ كتابة"}


def log(*a):
    print("[vault]", *a, flush=True)


def _token():
    return os.environ.get("HF_TOKEN", "").strip() or None


def _api():
    from huggingface_hub import HfApi
    return HfApi(token=_token())


def start():
    """Opens the dataset (made private the first time) and reads its index. Safe to call more than once: when it
    couldn't be opened, the next call tries again (at most once a minute)."""
    with _lock:
        if S["started"] and (S["repo"] or time.time() - S.get("tried", 0) < 60):
            return
        S["started"], S["tried"] = True, time.time()
    for d in (STAGE, CACHE):
        d.mkdir(parents=True, exist_ok=True)
    if not _token():
        S["remote"] = "off: no HF_TOKEN"
    else:
        try:
            api = _api()
            repo = os.environ.get("VAULT_REPO", "").strip() or api.whoami()["name"] + "/taswira-videos"
            api.create_repo(repo, repo_type="dataset", private=True, exist_ok=True)
            S["repo"] = repo
            try:
                from huggingface_hub import hf_hub_download
                p = hf_hub_download(repo, "index.json", repo_type="dataset", token=_token(), local_dir=str(CACHE),
                                    force_download=True)
                S["index"] = json.loads(Path(p).read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001  (a new dataset has no index yet)
                if "404" not in str(e) and "EntryNotFound" not in type(e).__name__:
                    log("index not read:", type(e).__name__, str(e)[:120])
                S["index"] = {}
            S["remote"] = "on"
        except Exception as e:  # noqa: BLE001
            S["remote"] = "error: " + type(e).__name__
            S["error"] = str(e)[:200]
            log("can't open the dataset:", e)
    with _lock:
        if not S.get("uploader"):
            S["uploader"] = True
            threading.Thread(target=_uploader, daemon=True).start()


def state():
    n = sum(len(v) for v in S["index"].values())
    return {"copy": S["remote"], "videos": n, "waiting": _q.qsize()}


def items(uid: int):
    with _lock:
        return dict(S["index"].get(str(uid), {}))


def find(jid: str):
    """(telegram id, meta) of a kept video, from its job id alone; (None, None) when it isn't kept."""
    with _lock:
        for uid, vids in S["index"].items():
            if jid in vids:
                return int(uid), dict(vids[jid])
    return None, None


def has(uid: int, jid: str) -> bool:
    return jid in S["index"].get(str(uid), {})


def _thumb(video: Path, out: Path):
    try:
        import lipsync
        ff = lipsync.FF
    except Exception:  # noqa: BLE001
        ff = "ffmpeg"
    for at in ("0.8", "0"):
        media.run([ff, "-v", "error", "-y", "-ss", at, "-i", str(video), "-frames:v", "1", "-vf",
                        "scale=360:-2", "-q:v", "4", str(out)], capture_output=True, timeout=60)
        if out.exists() and out.stat().st_size > 0:
            return True
    return False


def _seconds(video: Path) -> float:
    try:
        import re
        import lipsync
        t = media.run([lipsync.FF, "-hide_banner", "-i", str(video)], capture_output=True, text=True, timeout=30).stderr
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
        return round(int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)), 1) if m else 0.0
    except Exception:  # noqa: BLE001
        return 0.0


def keep(job: dict):
    """Called when a video is finished: copies its files aside at once (the server may sweep the job later) and
    sends them up in the background."""
    start()
    if not S["repo"]:
        log("dataset not open, video not kept:", job.get("id"), S["remote"])
        return False
    try:
        jid, uid = job["id"], int(job["user"])
        out = Path(job["out"])
        d = STAGE / str(uid) / jid
        d.mkdir(parents=True, exist_ok=True)
        name = "out.webm" if out.suffix == ".webm" else "out.mp4"
        shutil.copy(out, d / name)
        ins = []
        src = Path(job.get("parent_dir") or job["dir"])
        for f in ("photo.in", "video.in", "voice.in"):
            if (src / f).exists():
                shutil.copy(src / f, d / f)
                ins.append(f)
        has_thumb = _thumb(d / name, d / "thumb.jpg")
        st_dir = Path(job["dir"]) / "stages"          # 2.23: the stages page stays watchable after a restart
        has_stages = False
        if st_dir.is_dir() and (st_dir / "stages.json").exists():
            shutil.rmtree(st_dir / "live", ignore_errors=True)   # 2.28: the frames shown while drawing, not kept
            shutil.make_archive(str(d / "stages"), "zip", str(st_dir))
            has_stages = True
        r = job.get("review") or {}
        kind = job.get("kind") or ("upload" if job.get("upload") else "talk")
        meta = {"id": jid, "kind": kind, "title": TITLES.get(kind, "🎬 فيديو"), "file": name, "thumb": has_thumb,
                "inputs": ins, "created": job.get("created"), "finished": job.get("finished") or time.time(),
                "seconds": _seconds(d / name), "mb": round((d / name).stat().st_size / 1e6, 1),
                "score": r.get("score"), "note": (r.get("note") or "")[:200], "said": (job.get("said") or "")[:200],
                "engine": job.get("engine_used") or job.get("where") or "", "stages": has_stages}
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        _q.put(("add", uid, jid))
        return True
    except Exception as e:  # noqa: BLE001
        log("keep failed:", e)
        return False


def remove(uid: int, jid: str) -> bool:
    with _lock:
        mine = S["index"].get(str(uid), {})
        if jid not in mine:
            return False
        mine.pop(jid)
    shutil.rmtree(CACHE / str(uid) / jid, ignore_errors=True)
    _q.put(("del", uid, jid))
    return True


def _write_index() -> Path:
    p = ROOT / "index.json"
    with _lock:
        p.write_text(json.dumps(S["index"], ensure_ascii=False), encoding="utf-8")
    return p


def _uploader():
    while True:
        what, uid, jid = _q.get()
        for attempt in range(5):
            try:
                from huggingface_hub import CommitOperationAdd, CommitOperationDelete
                if not S["repo"]:
                    start()
                    if not S["repo"]:
                        raise RuntimeError("the dataset isn't open: " + S["remote"])
                api = _api()
                d = STAGE / str(uid) / jid
                if what == "add":
                    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
                    ops = [CommitOperationAdd(f"{uid}/{jid}/{f.name}", str(f)) for f in d.iterdir()
                           if f.name != "meta.json"]
                    with _lock:
                        S["index"].setdefault(str(uid), {})[jid] = meta
                    ops.append(CommitOperationAdd("index.json", str(_write_index())))
                    api.create_commit(S["repo"], ops, commit_message=f"keep video {jid}", repo_type="dataset")
                    # the cache now holds it, so it can be watched again without bringing it back down
                    c = CACHE / str(uid) / jid
                    c.parent.mkdir(parents=True, exist_ok=True)
                    shutil.rmtree(c, ignore_errors=True)
                    shutil.move(str(d), str(c))
                else:
                    ops = [CommitOperationDelete(f"{uid}/{jid}/"),
                           CommitOperationAdd("index.json", str(_write_index()))]
                    try:
                        api.create_commit(S["repo"], ops, commit_message=f"delete video {jid}", repo_type="dataset")
                    except Exception as e:  # noqa: BLE001  (the folder may never have gone up)
                        if "not found" not in str(e).lower() and "404" not in str(e):
                            raise
                        api.create_commit(S["repo"], ops[1:], commit_message=f"delete video {jid}", repo_type="dataset")
                    shutil.rmtree(d, ignore_errors=True)
                S["remote"] = "on"
                break
            except Exception as e:  # noqa: BLE001
                S["remote"] = "error: " + type(e).__name__
                S["error"] = str(e)[:200]
                log(what, jid, "failed, try", attempt + 1, e)
                time.sleep(20 * (attempt + 1))
        _trim_cache()


def local(uid: int, jid: str, name: str):
    """A kept file on this server's disk, brought down from the dataset when it isn't here."""
    if name not in ("out.mp4", "out.webm", "thumb.jpg", "photo.in", "video.in", "voice.in", "stages.zip"):
        return None
    for base in (STAGE, CACHE):
        p = base / str(uid) / jid / name
        if p.exists():
            return p
    if not S["repo"] or not has(uid, jid):
        return None
    try:
        from huggingface_hub import hf_hub_download
        p = hf_hub_download(S["repo"], f"{uid}/{jid}/{name}", repo_type="dataset", token=_token(), local_dir=str(CACHE))
        return Path(p)
    except Exception as e:  # noqa: BLE001
        log("bring down failed:", jid, name, type(e).__name__)
        return None


def _trim_cache():
    try:
        files = sorted((f for f in CACHE.rglob("*") if f.is_file() and f.name != "index.json"),
                       key=lambda f: f.stat().st_atime)
        total = sum(f.stat().st_size for f in files)
        while files and total > CACHE_MAX:
            f = files.pop(0)
            total -= f.stat().st_size
            f.unlink(missing_ok=True)
    except Exception:  # noqa: BLE001
        pass
