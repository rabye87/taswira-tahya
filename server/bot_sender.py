"""تصويرة تحيا · the person's own server: Rabyebot sends finished videos, and the video engine makes talking videos
when the free GPU of Hugging Face is used up (on this Space's CPU: slower, but no daily limit).

Runs as a free Hugging Face Space (Docker). The bot's key never leaves this server: it is read from the Space secret
BOT_TOKEN. Every request must carry the Telegram Mini App initData, signed by Telegram for this bot, so only people
who opened the app inside Rabyebot can use it, and each video goes only to the person who made it.

Secrets / variables (Space settings):
  BOT_TOKEN      required. The token BotFather gave for Rabyebot.
  ALLOWED_USERS  optional. Telegram user ids allowed to use it, comma separated. Empty = anyone who opens the app in the bot.
  ALLOWED_ORIGIN optional. Default https://rabye87.github.io
  ENGINE         optional. "off" turns the video engine off (the bot still sends).
  MAX_AUDIO_SEC  optional. Longest voice the engine takes, in seconds (default 12; each second costs minutes of CPU).

The engine is Ampixa talkinghead (Apache-2.0), pinned to the reviewed source commit. On a ZeroGPU Space each video is
made on Hugging Face's GPU; when that can't be had it is made on the CPU with the ONNX Runtime renderer. One at a time.
"""
import hashlib
import hmac
import json
import os
import queue
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from urllib.parse import parse_qsl

import httpx
from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ALLOWED_USERS = {int(x) for x in os.environ.get("ALLOWED_USERS", "").replace(" ", "").split(",") if x.isdigit()}
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "https://rabye87.github.io").strip()
TELEGRAM_API = os.environ.get("TELEGRAM_API", "https://api.telegram.org")  # only changed for local tests
MAX_BYTES = 50 * 1024 * 1024        # Telegram bots can send videos up to 50 MB
MAX_AGE = 24 * 3600                 # a long «أحلى نتيجة» job can finish hours after the app was opened
PER_HOUR = 30                       # sends per person per hour

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(CORSMiddleware, allow_origins=[ALLOWED_ORIGIN], allow_methods=["POST", "GET", "DELETE"], allow_headers=["*"])
recent = defaultdict(deque)


def check_init_data(init_data: str) -> dict:
    """Telegram's check for Mini App data: HMAC-SHA256 with the key derived from the bot token."""
    pairs = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=False))
    got = pairs.pop("hash", "")
    if not got:
        raise HTTPException(401, "no signature")
    check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    want = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(want, got):
        raise HTTPException(401, "bad signature")
    if time.time() - int(pairs.get("auth_date", "0") or 0) > MAX_AGE:
        raise HTTPException(401, "expired, open the app again")
    try:
        user = json.loads(pairs.get("user", "{}"))
    except ValueError:
        raise HTTPException(401, "no user")
    if not isinstance(user.get("id"), int):
        raise HTTPException(401, "no user")
    return user


@app.get("/")
def health():
    return {"ok": bool(BOT_TOKEN), "engine": bool(BOT_TOKEN) and engine_ok(), "service": "taswira-tahya server"}


def check_request(request: Request, init_data: str) -> int:
    """Same gate for every route: right origin, the bot's signed Mini App data, an allowed person."""
    origin = request.headers.get("origin")
    if origin and origin != ALLOWED_ORIGIN:
        raise HTTPException(403, "wrong origin")
    if not BOT_TOKEN:
        raise HTTPException(503, "BOT_TOKEN secret is not set")
    uid = check_init_data(init_data)["id"]
    if ALLOWED_USERS and uid not in ALLOWED_USERS:
        raise HTTPException(403, "not allowed")
    return uid


@app.post("/send")
async def send(request: Request, init_data: str = Form(...), video: UploadFile = File(...), caption: str = Form("")):
    uid = check_request(request, init_data)
    q = recent[uid]
    now = time.time()
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= PER_HOUR:
        raise HTTPException(429, "too many, try later")
    data = await video.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "video over 50 MB")
    if not data[4:8] == b"ftyp" and not data[:4] == b"\x1aE\xdf\xa3":
        raise HTTPException(415, "not an mp4 / webm video")
    name = "taswira.webm" if data[:4] == b"\x1aE\xdf\xa3" else "taswira.mp4"
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(f"{TELEGRAM_API}/bot{BOT_TOKEN}/sendVideo",
                              data={"chat_id": str(uid), "caption": caption[:1000], "supports_streaming": "true"},
                              files={"video": (name, data, "video/mp4" if name.endswith("mp4") else "video/webm")})
    try:
        j = r.json()
    except ValueError:
        j = {}
    if not j.get("ok"):
        # never echo the token: Telegram's description is safe, the URL is not
        raise HTTPException(502, f"telegram: {j.get('description', r.status_code)}")
    q.append(now)
    return {"ok": True}



# ---------------------------------------------------------------------------------------------------------------
# 🖥️ video engine: photo + voice -> talking video, on this server's CPU, one at a time
# ---------------------------------------------------------------------------------------------------------------
ENGINE = os.environ.get("ENGINE", "on").strip().lower() != "off"
MAX_AUDIO_SEC = float(os.environ.get("MAX_AUDIO_SEC", "12"))
FAKE_RENDER = os.environ.get("FAKE_RENDER", "")       # only for local tests: a finished video to return
MAX_IN = 15 * 1024 * 1024                             # photo or voice
KEEP_S = 6 * 3600                                     # finished videos are deleted after six hours
PER_DAY = 20                                          # videos per person per day
WORK = Path(tempfile.gettempdir()) / "taswira-engine"
WORK.mkdir(exist_ok=True)

jobs: dict = {}
todo: "queue.Queue[str]" = queue.Queue()
made = defaultdict(deque)
_engine = {"ok": None}


def engine_ok() -> bool:
    if not ENGINE:
        return False
    if FAKE_RENDER:
        return True
    if _engine["ok"] is None:
        try:
            import ampixa_talkinghead  # noqa: F401
            _engine["ok"] = True
        except Exception:
            _engine["ok"] = False
    return _engine["ok"]


def ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg") or "ffmpeg"


# ZeroGPU (the free hardware of Hugging Face Spaces): the video is made on Hugging Face's GPU inside this function.
# When the GPU can't be had (its daily limit, or it is busy), the same video is made on this server's CPU instead.
try:
    import spaces  # only on Hugging Face Spaces
except Exception:  # noqa: BLE001
    spaces = None
GPU_SECONDS = int(os.environ.get("GPU_SECONDS", "90"))


def _speak(photo: str, wav: str, out: str, head: float, seed: int, renderer: str) -> str:
    from ampixa_talkinghead import Avatar
    Avatar(photo, renderer=renderer).speak(wav, out, head_motion=head, gestures="auto", seed=seed)
    return out


if spaces is not None:
    @spaces.GPU(duration=GPU_SECONDS)
    def speak_gpu(photo: str, wav: str, out: str, head: float, seed: int) -> str:
        return _speak(photo, wav, out, head, seed, "auto")
else:
    speak_gpu = None


def prefetch():
    """Download the engine's model files once, in the background, so no GPU time is spent downloading."""
    if FAKE_RENDER or not engine_ok():
        return
    try:
        from ampixa_talkinghead import weights
        from huggingface_hub import snapshot_download
        local = Path(os.environ.get("AMPIXA_TH_CACHE", Path.home() / ".cache" / "ampixa_talkinghead" / "weights"))
        snapshot_download(weights.HF_REPO, revision=weights.HF_REVISION, local_dir=local,
                          allow_patterns=["MANIFEST.json", "common/*", "realtime/*", "web/*"])
        _engine["ready"] = True
    except Exception as e:  # noqa: BLE001
        _engine["prefetch_error"] = str(e)[:200]


def render(job: dict):
    d = Path(job["dir"])
    wav = d / "voice.wav"
    # any voice format -> 16 kHz mono wav, cut to the longest length the server takes
    subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-i", str(d / "voice.in"), "-t", str(MAX_AUDIO_SEC),
                    "-ac", "1", "-ar", "16000", str(wav)], check=True, capture_output=True, timeout=120)
    out = d / "out.mp4"
    if FAKE_RENDER:
        for i in range(10):
            time.sleep(0.4)
            job["progress"] = (i + 1) / 10
            if job.get("cancel"):
                raise RuntimeError("cancelled")
        shutil.copy(FAKE_RENDER, out)
        job["where"] = "fake"
        return out
    head, seed = job.get("head", 1.0), job.get("seed", 1)
    # 1. Hugging Face's GPU (fast). Progress is an estimate: the GPU works in another process.
    if speak_gpu is not None and os.environ.get("SPACES_ZERO_GPU") and os.environ.get("USE_GPU", "on") != "off":
        done = threading.Event()

        def tick():
            t0 = time.time()
            while not done.wait(2):
                job["progress"] = min(0.9, 0.05 + 0.85 * (time.time() - t0) / GPU_SECONDS)
        threading.Thread(target=tick, daemon=True).start()
        try:
            speak_gpu(str(d / "photo.in"), str(wav), str(out), head, seed)
            if out.exists() and out.stat().st_size > 1000:
                job["where"] = "gpu"
                return out
        except Exception as e:  # noqa: BLE001  (daily GPU limit, GPU busy, ...): carry on with the CPU
            job["gpu_error"] = str(e)[:200]
        finally:
            done.set()
        if job.get("cancel"):
            raise RuntimeError("cancelled")
    # 2. this server's CPU (slow, no limit), counting frames for the progress
    from ampixa_talkinghead import Avatar

    class Counted(Avatar):
        def _render_video(self, n, keypoints, out_path, audio=None):
            count = [0]

            def kp(i, src):
                if job.get("cancel"):
                    raise RuntimeError("cancelled")
                count[0] += 1
                job["progress"] = 0.1 + 0.9 * count[0] / max(1, n)
                return keypoints(i, src)
            return super()._render_video(n, kp, out_path, audio)

    job["progress"] = 0.02
    job["where"] = "cpu"
    av = Counted(str(d / "photo.in"), renderer="onnx-cpu")
    job["progress"] = 0.1
    av.speak(str(wav), str(out), head_motion=head, gestures="auto", seed=seed)
    return out


def worker():
    while True:
        jid = todo.get()
        job = jobs.get(jid)
        if not job or job.get("cancel"):
            continue
        job.update(state="working", started=time.time(), progress=0.0)
        try:
            job["out"] = str(render(job))
            job.update(state="done", progress=1.0, finished=time.time())
        except Exception as e:  # noqa: BLE001
            job.update(state="failed", error=str(e)[:300] if not job.get("cancel") else "cancelled", finished=time.time())
            continue
        if job.get("tg"):
            send_done(job)


def send_done(job: dict):
    """Rabyebot sends the finished video to the person who made it, so the app can be closed while the server works."""
    out = Path(job["out"])
    if not BOT_TOKEN:
        job["send_error"] = "no bot key"
        return
    if out.stat().st_size > MAX_BYTES:
        job["send_error"] = "video over 50 MB"
        return
    try:
        with httpx.Client(timeout=180) as client:
            r = client.post(f"{TELEGRAM_API}/bot{BOT_TOKEN}/sendVideo",
                            data={"chat_id": str(job["user"]), "caption": job.get("caption", "")[:1000], "supports_streaming": "true"},
                            files={"video": ("taswira.mp4", out.read_bytes(), "video/mp4")})
        j = r.json()
        if j.get("ok"):
            job["sent"] = True
        else:  # never keep the URL (it has the key): Telegram's description is safe
            job["send_error"] = str(j.get("description", r.status_code))[:200]
    except Exception as e:  # noqa: BLE001
        job["send_error"] = type(e).__name__


threading.Thread(target=worker, daemon=True).start()
threading.Thread(target=prefetch, daemon=True).start()


def sweep():
    now = time.time()
    for jid, j in list(jobs.items()):
        if j["state"] in ("done", "failed") and now - j.get("finished", now) > KEEP_S:
            shutil.rmtree(j["dir"], ignore_errors=True)
            jobs.pop(jid, None)


def own(jid: str, uid: int) -> dict:
    j = jobs.get(jid)
    if not j or j["user"] != uid:
        raise HTTPException(404, "no such video")
    return j


@app.post("/render")
async def render_start(request: Request, init_data: str = Form(...), photo: UploadFile = File(...),
                       voice: UploadFile = File(...), seed: int = Form(1), head: float = Form(1.0),
                       tg: int = Form(0), caption: str = Form("")):
    uid = check_request(request, init_data)
    if not engine_ok():
        raise HTTPException(503, "the video engine is off on this server")
    sweep()
    if sum(1 for j in jobs.values() if j["user"] == uid and j["state"] in ("queued", "working")) >= 2:
        raise HTTPException(429, "two videos are already waiting")
    q = made[uid]
    now = time.time()
    while q and now - q[0] > 86400:
        q.popleft()
    if len(q) >= PER_DAY:
        raise HTTPException(429, "too many videos today")
    img = await photo.read(MAX_IN + 1)
    aud = await voice.read(MAX_IN + 1)
    if len(img) > MAX_IN or len(aud) > MAX_IN:
        raise HTTPException(413, "file over 15 MB")
    if not (img[:3] == b"\xff\xd8\xff" or img[:8] == b"\x89PNG\r\n\x1a\n" or (img[:4] == b"RIFF" and img[8:12] == b"WEBP")):
        raise HTTPException(415, "the photo must be jpg, png or webp")
    jid = secrets.token_urlsafe(12)
    d = WORK / jid
    d.mkdir()
    (d / "photo.in").write_bytes(img)
    (d / "voice.in").write_bytes(aud)
    jobs[jid] = {"user": uid, "state": "queued", "progress": 0.0, "dir": str(d), "created": now,
                 "seed": max(0, min(10**6, seed)), "head": max(0.0, min(1.5, head)),
                 "tg": bool(tg), "caption": caption[:1000]}
    q.append(now)
    todo.put(jid)
    return {"id": jid}


@app.get("/render/{jid}")
def render_status(jid: str, request: Request, x_init_data: str = Header("")):
    j = own(jid, check_request(request, x_init_data))
    ahead = sum(1 for k, o in jobs.items() if o["state"] == "queued" and o["created"] < j["created"])
    took = (j.get("finished") or time.time()) - j.get("started", time.time())
    return {"state": j["state"], "progress": round(j["progress"], 3), "ahead": ahead,
            "seconds": round(took), "error": j.get("error"), "where": j.get("where"),
            "sent": bool(j.get("sent")), "send_error": j.get("send_error")}


@app.get("/render/{jid}/video")
def render_video(jid: str, request: Request, x_init_data: str = Header("")):
    j = own(jid, check_request(request, x_init_data))
    if j["state"] != "done":
        raise HTTPException(409, "not ready")
    return FileResponse(j["out"], media_type="video/mp4", filename="taswira.mp4")


@app.delete("/render/{jid}")
def render_cancel(jid: str, request: Request, x_init_data: str = Header("")):
    j = own(jid, check_request(request, x_init_data))
    j["cancel"] = True
    if j["state"] == "queued":
        j.update(state="failed", error="cancelled", finished=time.time())
    return {"ok": True}
