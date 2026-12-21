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

The engine is Ampixa talkinghead (Apache-2.0), pinned to the reviewed source commit in the Dockerfile, running its
ONNX Runtime CPU renderer: the same networks the app runs on the phone's GPU. One video at a time.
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
KEEP_S = 3600                                         # finished videos are deleted after an hour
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
        return out
    from ampixa_talkinghead import Avatar

    class Counted(Avatar):
        # counts rendered frames so the app can show how far the video is
        def _render_video(self, n, keypoints, out_path, audio=None):
            done = [0]

            def kp(i, src):
                if job.get("cancel"):
                    raise RuntimeError("cancelled")
                done[0] += 1
                job["progress"] = 0.1 + 0.9 * done[0] / max(1, n)
                return keypoints(i, src)
            return super()._render_video(n, kp, out_path, audio)

    job["progress"] = 0.02
    av = Counted(str(d / "photo.in"), renderer="onnx-cpu")
    job["progress"] = 0.1
    av.speak(str(wav), str(out), head_motion=job.get("head", 1.0), gestures="auto", seed=job.get("seed", 1))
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


threading.Thread(target=worker, daemon=True).start()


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
                       voice: UploadFile = File(...), seed: int = Form(1), head: float = Form(1.0)):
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
                 "seed": max(0, min(10**6, seed)), "head": max(0.0, min(1.5, head))}
    q.append(now)
    todo.put(jid)
    return {"id": jid}


@app.get("/render/{jid}")
def render_status(jid: str, request: Request, x_init_data: str = Header("")):
    j = own(jid, check_request(request, x_init_data))
    ahead = sum(1 for k, o in jobs.items() if o["state"] == "queued" and o["created"] < j["created"])
    took = (j.get("finished") or time.time()) - j.get("started", time.time())
    return {"state": j["state"], "progress": round(j["progress"], 3), "ahead": ahead,
            "seconds": round(took), "error": j.get("error")}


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
