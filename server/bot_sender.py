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
  GEMINI_API_KEY optional secret. Turns on the AI agent: it watches each video and makes it again when it isn't good.
  TEAM           optional. "off" stops the two agents that need no key (the eye and the measurer, on by default).
  AGENT_TRIES    optional. Most versions the agents make of one video (default 2; each one costs minutes of CPU).
  APP_URL        optional. The app's address for the bot's buttons. Default https://rabye87.github.io/taswira-tahya/
  BOT_CHAT       optional. "off" stops the bot from answering in Telegram (it still sends the app's videos).
  LIPSYNC        optional. "off" turns off «👄 يحكي فيديو» (a video + a voice -> the same video speaking the voice).
  LIPSYNC_SEC    optional. Longest voice for «يحكي فيديو», in seconds (default 60; 3.8's fast engine: ~6-8 min a minute).
  LIPSYNC_QUALITY optional. "best" (default: sharp mouth, ~2.5 s of CPU per frame) or "fast" (~0.7 s per frame).

Hugging Face Spaces can't reach api.telegram.org, so this server never calls Telegram. A small Cloudflare Worker
(telegram-bridge.js, free) does: Telegram sends each chat message to the Worker, the Worker hands it to this server
(/hook/...) and runs the answers it gets back, and once a minute it asks for finished videos and progress. The Worker
holds the same BOT_TOKEN (a Worker secret); both prove themselves with a key made from it.

The engine is Ampixa talkinghead (Apache-2.0), pinned to the reviewed source commit. On a ZeroGPU Space each video is
made on Hugging Face's GPU; when that can't be had it is made on the CPU with the ONNX Runtime renderer. One at a time.
"""
import asyncio
import hashlib
import hmac
import json
import os
import sys
import queue
import re
import secrets
import shutil
import subprocess
import tempfile
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qsl


# huggingface_hub loads its parts lazily, and two threads loading them at once break it (circular import). The
# server's threads (models, agent database, kept videos) all use it, so it is loaded once here, before any starts.
try:
    import huggingface_hub  # noqa: F401
    from huggingface_hub import (CommitOperationAdd, CommitOperationDelete, HfApi,  # noqa: F401
                                 hf_hub_download, snapshot_download)
except Exception as _e:  # noqa: BLE001
    print("huggingface_hub not loaded:", _e, flush=True)
import guard
import sessions
import updates
import media as MD                                     # 6.12: what a sent file really is, and every ffmpeg command
from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ALLOWED_USERS = {int(x) for x in os.environ.get("ALLOWED_USERS", "").replace(" ", "").split(",") if x.isdigit()}
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "https://rabye87.github.io").strip()
# 3.2 open to everyone: anyone may use the tools (from Telegram, or from the app in any browser with no account);
# what is the owner's stays the owner's: the team of agents, its proposals, the reports and the database copy, the
# learning, the kept videos. The owner is OWNER_ID (a Space secret, Telegram ids, comma separated) or ALLOWED_USERS.
OWNER_IDS = {int(x) for x in os.environ.get("OWNER_ID", "").replace(" ", "").split(",") if x.isdigit()} | ALLOWED_USERS
PUBLIC = os.environ.get("PUBLIC", "on").strip().lower() != "off"
EDITION = "10.8.1"                     # the app asks for it: an older server is brought up to date by its owner's tap


def is_owner(uid) -> bool:
    return isinstance(uid, int) and uid in OWNER_IDS
MAX_BYTES = 50 * 1024 * 1024        # Telegram bots can send videos up to 50 MB
MAX_AGE = 24 * 3600                 # a long «أحلى نتيجة» job can finish hours after the app was opened
PER_HOUR = 30                       # sends per person per hour
LINKS = (6, 15)                     # 6.2 outside Telegram: files an hour from one phone, and from one place
LINKS_ROOM = 3 * 1024 ** 3          # and all of them together, as long as they are kept

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(guard.Gate)                # 6.12: sizes and headers; inside the next one, so that its refusals can be read by the app
app.add_middleware(CORSMiddleware, allow_origins=[ALLOWED_ORIGIN], allow_methods=["POST", "GET", "DELETE"], allow_headers=["*"], expose_headers=["X-Found", "X-Lift"])
recent = defaultdict(deque)


def same(a: str, b: str) -> bool:
    """Two secrets compared in the same time whatever they are (other letters too)."""
    return hmac.compare_digest(str(a).encode("utf-8", "replace"), str(b).encode("utf-8", "replace"))


def check_init_data(init_data: str) -> dict:
    """Telegram's check for Mini App data: HMAC-SHA256 with the key derived from the bot token."""
    pairs = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=False))
    got = pairs.pop("hash", "")
    if not got:
        raise HTTPException(401, "no signature")
    check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    want = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not same(want, got):
        raise HTTPException(401, "bad signature")
    at = pairs.get("auth_date", "")
    if not at.isdigit() or not -300 < time.time() - int(at) <= MAX_AGE:
        raise HTTPException(401, "expired, open the app again")
    try:
        user = json.loads(pairs.get("user", "{}"))
    except ValueError:
        raise HTTPException(401, "no user")
    if not isinstance(user, dict) or not isinstance(user.get("id"), int) or isinstance(user["id"], bool) or user["id"] <= 0:
        raise HTTPException(401, "no user")
    if is_owner(user["id"]) and sessions.too_old(int(at)):
        raise HTTPException(401, "expired, open the app again")
    return user


def db_state():
    """The agent's database, only when it is already open (the health check never opens it)."""
    ag = sys.modules.get("lipsync_agent")
    db = getattr(ag, "_DB", None) if ag else None
    if db is None:
        return "not opened yet"
    try:
        st = db.stats()
        return {"copy": st["remote"], "faces": len(st["faces"]),
                "frames": sum(f["frames"] for f in st["faces"].values())}
    except Exception as e:  # noqa: BLE001
        return "error: " + type(e).__name__


def watch_state():
    wl = sys.modules.get("watch_learn")
    if not wl or getattr(wl, "_W", None) is None:
        return _watcher.get("state", "off")
    try:
        return dict(wl._W.summary(), state=_watcher["t"].state if _watcher.get("t") else "off")
    except Exception as e:  # noqa: BLE001
        return "error: " + type(e).__name__


_watcher = {"state": "off"}


def vault_state():
    v = sys.modules.get("vault")
    return v.state() if v and v.S["started"] else "not opened yet"


@app.get("/favicon.ico")
def favicon():
    from fastapi import Response
    return Response(status_code=204)


@app.get("/")
def health():
    """3.2: the public page says only what the app needs (which tools are on); the owner's numbers are in /me."""
    return {"edition": EDITION, "ok": bool(BOT_TOKEN), "engine": bool(BOT_TOKEN) and engine_ok(), "service": "taswira-tahya server",
            "agent": bool(GEMINI_KEY), "mate": bool(GEMINI_KEY) and mate_on(), "lipsync": bool(BOT_TOKEN) and lipsync_ok(), "enhance": bool(BOT_TOKEN) and enhance_ok(),
            "captions": bool(BOT_TOKEN) and cap_ok(), "voice": bool(BOT_TOKEN) and voice_ok(), "alive": alive_on() and _alive["ready"], "team": TEAM, "chat": BOT_CHAT and bridge_ok(), "telegram": bridge_ok()}


_alive = {"ready": False}


def alive_on() -> bool:
    return os.environ.get("ALIVE", "on").strip().lower() != "off"


def start_alive():
    """🌊 8.0 the three small models that see depth come once, in the background, long after the start."""
    try:
        import alive
        if not alive.ready():
            time.sleep(float(os.environ.get("ALIVE_WAIT", "45")))
            alive.fetch()
        _alive["ready"] = alive.ready()
        print("[alive]", "ready" if _alive["ready"] else "not whole", flush=True)
    except Exception as e:  # noqa: BLE001
        print("[alive] not ready:", type(e).__name__, str(e)[:160], flush=True)
    try:                                                                              # 10.2 then the two that cut a subject out (cutout.py)
        import cutout
        cutout.fetch()
        print("[cutout] ready", flush=True)
    except Exception as e:  # noqa: BLE001
        print("[cutout] not ready:", type(e).__name__, str(e)[:160], flush=True)


def mate_on() -> bool:
    return os.environ.get("MATE", "on").strip().lower() != "off"


def surf_state() -> dict:
    try:
        import surf
        return surf.state()
    except Exception as e:  # noqa: BLE001
        return {"browser": "failed", "why": type(e).__name__}


def owner_state() -> dict:
    import cloud
    return {"gate": {"proxies": guard.net["hops"], "how": guard.net["how"], "seen": guard.net["seen"]}, "running": updates.running()[:10], "surf": surf_state(), "db": db_state(), "watch": watch_state(), "vault": vault_state(), "cloud": cloud.state(), "note": bot_state["note"]}


def _guest_key() -> bytes:
    return hashlib.sha256(b"taswira-guest:" + BOT_TOKEN.encode()).digest()


def guest_token(gid: str) -> str:
    return gid + "." + hmac.new(_guest_key(), gid.encode(), hashlib.sha256).hexdigest()[:32]


def owner_uid(tok: str) -> int:
    """6.12: the owner's app in a browser: a session that ends and can be closed (sessions.py), not a key for ever."""
    uid = sessions.who(tok)
    if uid == "wait":
        raise HTTPException(503, "the server is waking up, try again in a minute")
    if is_owner(uid):
        return uid
    raise HTTPException(401, "this session is over, send /app to the bot")


@app.post("/owner/session")
def owner_session(request: Request, code: str = Form(...)):
    """The word of the «/app» link, once, for a session."""
    wrong_origin(request)
    if not BOT_TOKEN:
        raise HTTPException(503, "BOT_TOKEN secret is not set")
    if tries.full("code", 60, 600):
        raise HTTPException(429, "too many tries, wait a few minutes")
    s = sessions.open_with(code)
    if not s or not is_owner(sessions.who(s["token"])):
        tries.add("code")
        raise HTTPException(401 if sessions.S["ready"] else 503, "this link was used or is too old, send /app to the bot")
    return s


@app.delete("/owner/session")
def owner_session_end(request: Request, x_init_data: str = Header("")):
    check_request(request, x_init_data)
    return {"ok": x_init_data.startswith("owner:") and sessions.close(x_init_data[6:])}


def sessions_start():
    """The open sessions are in the private memory. On the same disk they are there at once; on a new machine, after the copy came down."""
    if FAKE_RENDER and not os.environ.get("OWNER_SESSIONS"):
        return sessions.load(WORK / "owner.json")
    import lipsync
    import lipsync_agent as agent
    here = Path(lipsync.MODELS) / "agentdb" / "global" / "owner.json"
    if here.exists():
        sessions.load(here, lambda: agent.db_push([], "owner sessions"))
    sessions.load(Path(agent.memory().folder) / "global" / "owner.json", lambda: agent.db_push([], "owner sessions"))


def guest_uid(tok: str) -> int:
    """A person using the app outside Telegram: a signed random id the server gave that phone. Negative numbers, so it
    can never be taken for a Telegram account (the owner's or anyone's)."""
    gid, _, sig = (tok or "").partition(".")
    if not re.fullmatch(r"[A-Za-z0-9_-]{16,40}", gid) or not same(sig, guest_token(gid).partition(".")[2]):
        raise HTTPException(401, "bad guest pass")
    return -(int(hashlib.sha256(gid.encode()).hexdigest()[:13], 16) + 1)


place_of: dict = {}                                   # guest -> (the place it last worked from, when): limits per place too (guard.py)
tries = guard.Often()


@app.get("/net/{word}")
def net_probe(word: str, request: Request):
    """The server's own call to itself, through the front door: it learns how many proxies write in X-Forwarded-For (guard.py)."""
    if not guard.heard(word, guard.forwarded(request)):
        raise HTTPException(404, "not here")
    return {"ok": True}


@app.post("/guest")
def guest_new(request: Request):
    """3.2: a pass for the app outside Telegram, made once per phone; no name, no number, nothing stored about it."""
    wrong_origin(request)
    if not BOT_TOKEN or not PUBLIC:
        raise HTTPException(503, "the app is not open to everyone on this server")
    if guard.take("pass", True, guard.place(request)):
        raise HTTPException(429, "too many new passes from here today")
    return {"token": guest_token(secrets.token_urlsafe(18))}


@app.get("/me")
def me(request: Request, x_init_data: str = Header("")):
    """Who the app is talking to, and what this server lets them do."""
    uid = check_request(request, x_init_data)
    lim = limits(uid)
    q = made[uid]
    while q and time.time() - q[0] > 86400:
        q.popleft()
    return {"owner": is_owner(uid), "guest": uid < 0, "left_today": max(0, lim["day"] - len(q)), "per_day": lim["day"],
            "lipsync_sec": lim["lipsync_sec"], "enh_sec": lim["enh_sec"], "team": is_owner(uid),
            "voice": is_owner(uid) and voice_ref(uid) is not None,
            **({"server": owner_state()} if is_owner(uid) else {})}


def limits(uid) -> dict:
    if is_owner(uid):
        return {"day": 1000, "busy": 3, "lipsync_sec": LIPSYNC_SEC, "enh_sec": float(os.environ.get("ENH_MAX_SEC", "30"))}
    if isinstance(uid, int) and uid < 0:
        return {"day": 4, "busy": 1, "lipsync_sec": 15.0, "enh_sec": 10.0}
    return {"day": 6, "busy": 1, "lipsync_sec": 15.0, "enh_sec": 10.0}


def wrong_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin and origin != ALLOWED_ORIGIN:
        raise HTTPException(403, "wrong origin")


async def ai_turn(request: Request, uid: int, name, most: int, guests: int) -> None:
    """6.12 One question to the AI: the person's own number of the day; for the others also a free seat (given back when the answer is sent),
    their place's number and everybody's together."""
    import studio
    owner = is_owner(uid)
    if studio.full(name, most if owner else guests, owner):
        raise HTTPException(429, "too many today")
    if not owner:
        await guard.seat(request, uid)
        if guard.take("ai", uid < 0, (place_of.get(uid) or ("",))[0]):
            raise HTTPException(429, "too many today")
    if not studio.allowed(name, owner, most, guests):          # looked at again: others of the same second waited for their seat too
        raise HTTPException(429, "too many today")


_door = threading.RLock()


class Full(Exception):
    """This person has no room for one more video now. why: "busy" or "day"."""

    def __init__(self, why: str):
        super().__init__("عندك فيديو يتعمل توّا. استنّى يكمل." if why == "busy" else "عملت برشا فيديوات اليوم. نكمّلو غدوة.")
        self.why = why


@app.exception_handler(Full)
def no_room(request: Request, e: Full):
    return JSONResponse({"detail": "two videos are already waiting" if e.why == "busy" else "too many videos today"}, status_code=429)


def register(jid: str, job: dict) -> None:
    """One more video of this person, written down and counted in one move: their own number of the day, and for the others the place's and
    everybody's (guard.py). The room is looked at again here, one at a time: many requests of the same second don't pass together."""
    uid = job["user"]
    with _door:
        why = limit_reason(uid)
        if not why:
            jobs[jid] = job
            made[uid].append(job["created"])
            if not is_owner(uid):
                guard.take("job", uid < 0, (place_of.get(uid) or ("",))[0])
    if why:
        shutil.rmtree(job["dir"], ignore_errors=True)
        raise Full(why)


def check_request(request: Request, init_data: str) -> int:
    """Same gate for every route: right origin, then the bot's signed Mini App data (Telegram) or the server's own
    signed guest pass (the app in any browser), then an allowed person."""
    wrong_origin(request)
    if not BOT_TOKEN:
        raise HTTPException(503, "BOT_TOKEN secret is not set")
    if (init_data or "").startswith("owner:"):
        return owner_uid(init_data[6:])
    if (init_data or "").startswith("guest:"):
        if not PUBLIC or ALLOWED_USERS:
            raise HTTPException(403, "not allowed")
        uid = guest_uid(init_data[6:])
        place_of[uid] = (guard.place(request), time.time())
        return uid
    uid = check_init_data(init_data)["id"]
    if ALLOWED_USERS and uid not in ALLOWED_USERS:
        raise HTTPException(403, "not allowed")
    return uid


_sent_same = {}     # (person, video hash) -> (id, when), so one video is sent to the chat once


FILES_OUT = {".mp4": "video/mp4", ".webm": "video/webm", ".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".m4a": "audio/mp4", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".ogg": "audio/ogg"}


def file_kind(b: bytes) -> str:
    """what a file is, by its first bytes ("" when it is none of FILES_OUT)"""
    if b[4:8] == b"ftyp":
        return ".m4a" if b[8:12] in (b"M4A ", b"M4B ") else ".mp4"
    for k, v in ((b"\x1aE\xdf\xa3", ".webm"), (b"\xff\xd8\xff", ".jpg"), (b"\x89PNG\r\n\x1a\n", ".png"), (b"OggS", ".ogg"), (b"ID3", ".mp3"), (b"\xff\xfb", ".mp3"), (b"\xff\xf3", ".mp3")):
        if b.startswith(k):
            return v
    return {b"WEBP": ".webp", b"WAVE": ".wav"}.get(b[8:12], "") if b[:4] == b"RIFF" else ""


@app.post("/send")
async def send(request: Request, init_data: str = Form(...), video: UploadFile = File(...), caption: str = Form(""), link: str = Form("")):
    """Keeps a finished file for six hours: it goes to the person's chat, and its address is lent to the phone.
    6.2 link="1": only the address, for another device. No chat and no copy in the dataset, so it works outside Telegram too."""
    uid = check_request(request, init_data)
    only = link == "1"
    if uid < 0 and not only:
        raise HTTPException(403, "Telegram only: open the app from Rabyebot to get videos in the chat")
    now = time.time()
    qs = [(recent[uid], PER_HOUR)] if uid > 0 else [(recent[uid], LINKS[0]), (recent["place:" + (guard.place(request) or "unknown")], LINKS[1])]
    for q, most in qs:
        while q and now - q[0] > 3600:
            q.popleft()
        if len(q) >= most:
            raise HTTPException(429, "too many, try later")
    data = await video.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "video over 50 MB")
    kind = file_kind(data)                      # 5.9: pictures and sounds too: Telegram's window can't save what the app made
    if not kind:
        raise HTTPException(415, "not a video, a picture or a sound")
    if uid < 0 and kind not in (".mp4", ".webm"):
        raise HTTPException(415, "not a video")
    # 3.3.1: the app could ask twice for the same video (two checks at once); the chat gets it once
    digest = hashlib.sha256(data).hexdigest()
    for k, o in list(_sent_same.items()):
        if now - o[1] > 900:
            _sent_same.pop(k, None)
    seen = _sent_same.get((uid, digest, only))
    if seen and seen[0] in jobs:
        return {"ok": True, "queued": not only, "id": seen[0], "again": True, "dl": f"/dl/{seen[0]}/{dl_sig(seen[0])}"}
    sweep()
    if uid < 0 and len(data) + sum(j.get("bytes", 0) for j in jobs.values() if j.get("link") and j["user"] < 0) > LINKS_ROOM:
        raise HTTPException(507, "no room for more files now")
    if any(len(q) >= most for q, most in qs):              # looked at again: others of the same second were being read too (from here on nothing waits)
        raise HTTPException(429, "too many, try later")
    jid = secrets.token_urlsafe(12)
    d = WORK / jid
    d.mkdir()
    out = d / ("out" + kind)
    out.write_bytes(data)
    jobs[jid] = {"id": jid, "user": uid, "chat": uid, "state": "done", "progress": 1.0, "dir": str(d), "out": str(out),
                 "created": now, "finished": now, "tg": not only, "caption": caption[:1000], "upload": True,
                 **({"link": True, "hidden": True, "bytes": len(data)} if only else {})}
    if kind in (".mp4", ".webm") and not only and is_owner(uid):         # 6.12: only the owner's own videos are kept in the owner's private list
        keep_video(jobs[jid])
    sent = not only and queue_video(jobs[jid])            # 5.9: without the bridge the phone can still download it from here
    for q, _ in qs:
        q.append(now)
    _sent_same[(uid, digest, only)] = (jid, now)
    return {"ok": True, "queued": sent, "id": jid, "dl": f"/dl/{jid}/{dl_sig(jid)}"}



# ---------------------------------------------------------------------------------------------------------------
# 🖥️ video engine: photo + voice -> talking video, on this server's CPU, one at a time
# ---------------------------------------------------------------------------------------------------------------
ENGINE = os.environ.get("ENGINE", "on").strip().lower() != "off"
MAX_AUDIO_SEC = float(os.environ.get("MAX_AUDIO_SEC", "12"))
FAKE_RENDER = os.environ.get("FAKE_RENDER", "")       # only for local tests: a finished video to return
MAX_IN = 15 * 1024 * 1024                             # photo or voice
LIPSYNC = os.environ.get("LIPSYNC", "on").strip().lower() != "off"
LIPSYNC_SEC = float(os.environ.get("LIPSYNC_SEC", "60"))   # 3.8: the fast engine does a minute in minutes
LIPSYNC_QUALITY = "fast" if os.environ.get("LIPSYNC_QUALITY", "best").strip().lower() == "fast" else "best"
MAX_VIDEO = 40 * 1024 * 1024                          # a video from the app (the chat's limit is the bridge's 15 MB)
os.environ.setdefault("LIPSYNC_FPS", "25")            # each frame costs CPU: 25 a second is enough for a phone
os.environ.setdefault("LIPSYNC_MAX_SECONDS", str(LIPSYNC_SEC + 0.3))
import open_agent as _OA                              # 3.4.1: the CPUs the Space really has, not the machine's
os.environ.setdefault("LIPSYNC_THREADS", str(_OA.cpus()))
os.environ.setdefault("NL_THREADS", str(_OA.cpus()))
os.environ.setdefault("OPENCV_FOR_THREADS_NUM", str(_OA.cpus()))   # 3.8.1: OpenCV in the scripts this server starts
try:                                                  # 3.8.1: OpenCV made 16 threads for 2 CPUs and they stalled each other
    import cv2 as _cv2
    _cv2.setNumThreads(_OA.cpus())
except Exception:  # noqa: BLE001
    pass
print("cpus:", os.cpu_count(), "machine,", _OA.cpus(), "for this server", flush=True)
KEEP_S = 6 * 3600                                     # finished videos are deleted after six hours
PER_DAY = 20                                          # videos per person per day
WORK = Path(tempfile.gettempdir()) / "taswira-engine"
WORK.mkdir(mode=0o700, exist_ok=True)
guard.keep_in(WORK)

jobs: dict = {}


class _Todo:
    """The one queue of the CPU. 3.2: the owner's work goes ahead of everyone else's; the rest in the order it came."""
    def __init__(self):
        self.q = queue.PriorityQueue()
        self.n = 0

    def put(self, jid: str):
        self.n += 1
        self.q.put((0 if is_owner((jobs.get(jid) or {}).get("user")) else 1, self.n, jid))

    def get(self) -> str:
        return self.q.get()[2]


todo = _Todo()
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


def own_threads() -> None:
    """6.12 The talking-photo engine asks onnxruntime for one set of threads for the whole program; from then on every other model here
    (the lips, «حسّن», the ear of «كتابة») was refused until the server started again. It gets its own threads, like the others."""
    try:
        import ampixa_talkinghead.onnx_runtime as R
        if not R._GLOBAL_POOL_SHARED:
            R._GLOBAL_POOL_READY = True
    except Exception as e:  # noqa: BLE001
        print("[engine] threads:", type(e).__name__, flush=True)


def files_in(d: Path, *files) -> None:
    """6.12 What was sent, on the disk for one job, each file looked at before any work: (name, bytes, what it may be, its longest seconds).
    One that is not what it should be: nothing stays, and MD.Bad says why."""
    d.mkdir(mode=0o700)
    try:
        for name, data, group, most in files:
            (d / name).write_bytes(data)
            MD.check(d / name, group, most)
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise


@app.exception_handler(MD.Bad)
def bad_file(request: Request, e: MD.Bad):
    return JSONResponse({"detail": str(e)}, status_code=e.code)


LONGEST = 1800.0                                      # no video or voice of half an hour is worked on here (each tool then takes its own first seconds)


def lipsync_ok() -> bool:
    """«👄 يحكي فيديو»: LatentSync on the owner's HF GPU minutes (HF_TOKEN), else the CPU engine (onnxruntime,
    mediapipe, opencv, scipy; no GPU, no daily limit), which also takes over when the GPU minutes run out."""
    if not LIPSYNC:
        return False
    if FAKE_RENDER:
        return True
    if _engine.get("lipsync") is None:
        try:
            import lipsync  # noqa: F401
            _engine["lipsync"] = True
        except Exception as e:  # noqa: BLE001
            _engine["lipsync"], _engine["lipsync_error"] = False, str(e)[:200]
    return _engine["lipsync"]


def lipsync_prefetch():
    if FAKE_RENDER or not lipsync_ok():
        return
    try:
        import lipsync
        lipsync.ensure_models()
        _engine["lipsync_ready"] = True
        if os.environ.get("NEURAL", "on").strip().lower() != "off":
            import neural_lipsync               # 2.23: the neural engine's models too (~390 MB, once)
            neural_lipsync.prefetch()
    except Exception as e:  # noqa: BLE001
        _engine["lipsync_error"] = str(e)[:200]


def media_seconds(path: Path) -> float:
    """Length of a voice file, from ffmpeg's own report (the Space has ffmpeg; ffprobe is not needed)."""
    try:
        import re
        import lipsync
        t = MD.run([lipsync.FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True, timeout=30).stderr
        m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    except Exception:  # noqa: BLE001
        return 0.0


# 👐 a photo speaks with its hands (owner only): motion/ draws arms, head and body on the voice by code, Gemini chooses the
# gestures, then the lip sync engine does the mouth. After each video the hands take a lesson with the same photo and voice:
# Gemini compares the best known with a new try, and only what is better is kept (global/motion.json, in the database).
HANDS_WORDS = {"يديه", "يديها", "يدين", "اليدين", "يدي", "بيديه", "hands", "/hands", "👐"}
hands_wait: dict = {}                         # uid -> when «يديه» was asked, before its photo
_hands_school = threading.Lock()


def hands_wanted(text: str) -> bool:
    return bool(HANDS_WORDS & set(re.sub("[\u064b-\u0652]", "", text or "").lower().split()))


def motion():
    import sys
    here = Path(__file__).resolve().parent
    p = str(next((d for d in (here / "motion", here.parent / "motion") if (d / "learn.py").exists()), here / "motion"))
    if p not in sys.path:
        sys.path.insert(0, p)
    import gem
    import learn
    learn.ASK = lambda key, parts, temp, light: gem.ask(parts, temp=temp, light=light, wait=180, total=420, k=key, patient=130)    # 5.9: whoever answers today
    return learn


def motion_file() -> str:
    import lipsync_agent as agent
    p = Path(agent.memory().folder) / "global" / "motion.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return str(p)


def draw_hands(job: dict):
    d = Path(job["dir"])
    mv = job.get("kind") == "move"             # 4.2: a chosen movement, or a video's body, with no voice
    step(job, "🎬 نحرّكو تصويرتك بالكود" if mv else "👐 نرسمو حركة اليدين على صوتك")
    live = d / "stages" / "live"
    live.mkdir(parents=True, exist_ok=True)

    def show(i, n, frame):                    # what is being drawn, for the studio and the stages page
        import cv2
        if job.get("cancel"):
            raise RuntimeError("cancelled")
        job["progress"] = max(job.get("progress", 0.0), (0.95 if mv else 0.3) * i / n)
        h = 480 / frame.shape[0]
        cv2.imwrite(str(live / "now.part.jpg"), cv2.resize(frame, None, fx=h, fy=h), [cv2.IMWRITE_JPEG_QUALITY, 75])
        os.replace(live / "now.part.jpg", live / f"{i:05d}.jpg")
        (live / "state.part").write_text(json.dumps({"kind": "hands", "k": i, "n": n}))
        os.replace(live / "state.part", live / "state.json")
    if mv:
        motion()
        import moves
        vid = d / "motion.in"
        moves.act(str(d / "photo.in"), str(d / "move.mp4"), kind=job.get("move"), video=str(vid) if vid.exists() else None,
                  secs=min(job.get("secs", 5), limits(job["user"])["lipsync_sec"]), say=lambda t: step(job, t), watch=show,
                  gem=motion().Gemini(GEMINI_KEY) if GEMINI_KEY and is_owner(job["user"]) else None)     # only the owner's photo goes to Gemini
        return d / "move.mp4"
    motion().perform(str(d / "photo.in"), str(d / "voice.in"), motion_file(), str(d / "hands.mp4"),
                     key=GEMINI_KEY if is_owner(job["user"]) else "",       # only the owner's photo goes to Gemini
                     secs=limits(job["user"])["lipsync_sec"], say=lambda t: step(job, t), watch=show)
    os.replace(d / "hands.mp4", d / "video.in")


def hands_lesson(job: dict):
    """In the background, once no video is being made."""
    if not GEMINI_KEY:
        return
    d = Path(tempfile.mkdtemp(prefix="hands_"))
    for n in ("photo.in", "voice.in"):
        shutil.copy(Path(job["dir"]) / n, d / n)
    try:
        school_keep(d / "photo.in", d / "voice.in")
    except Exception as e:  # noqa: BLE001
        print("[school] not kept:", str(e)[:120], flush=True)

    def go():
        try:
            import light
            import lipsync_agent as agent
            light.low()
            with _hands_school:
                while not server_idle():
                    time.sleep(15)
                f = motion_file()
                before = len(motion().load(f)["log"])
                m = motion().lessons(str(d / "photo.in"), str(d / "voice.in"), f, GEMINI_KEY, rounds=2, secs=8, say=lambda t: print("[hands]", t, flush=True))
                shutil.rmtree(Path(m["last_video"]).parent, ignore_errors=True)
                agent.db_push([], "hands lesson")
            new = m["log"][before:]
            if new and job.get("chat"):
                tell(job["chat"], "🧠 اليدين عملت درس مع Gemini:\n" + "\n".join(
                    ("✅ تحسّنت: " if x["kept"] else "↩️ المحاولة ما كانتش خير: ") + x["why"] for x in new)
                    + f"\n📚 تعرف توّا {len(m['gestures'])} حركات.")
        except Exception as e:  # noqa: BLE001
            print("[hands] lesson failed:", str(e)[:200], flush=True)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    threading.Thread(target=go, daemon=True).start()


# 🎓 4.2: the hands go to school by themselves. When the server rests they take lessons on the owner's last photos and
# voices (at most 3 kept, small, in his private database), invent gestures, and keep only what Gemini finds better.
# Nobody is asked: it is data (angles, sizes, times), never code. HANDS_SCHOOL=off stops it.
SCHOOL_DAY = int(os.environ.get("SCHOOL_LESSONS", "12"))        # lessons a day, 3 to 4 Gemini requests each


def school_dir() -> Path:
    d = Path(motion_file()).parent / "school"
    d.mkdir(parents=True, exist_ok=True)
    return d


def school_state(new=None) -> dict:
    p = school_dir() / "state.json"
    if new is not None:
        p.with_suffix(".part").write_text(json.dumps(new))
        os.replace(p.with_suffix(".part"), p)
        return new
    try:
        s = json.loads(p.read_text())
        assert isinstance(s, dict)
    except Exception:  # noqa: BLE001
        s = {}
    return {"day": "", "n": 0, "wins": 0, "next": 0, "gap": 1200, "at": 0, **s}


def school_keep(photo: Path, voice: Path):
    import cv2
    im = cv2.imread(str(photo))
    if im is None:
        return
    s, d = school_state(), school_dir()
    i, k = int(s["at"]) % 3, min(1.0, 900 / max(im.shape[:2]))
    MD.run(["ffmpeg", "-v", "error", "-y", "-i", str(voice), "-t", "9", "-ac", "1", "-ar", "16000", str(d / "new.wav")],
                   check=True, stdin=subprocess.DEVNULL, timeout=60)
    cv2.imwrite(str(d / "new.jpg"), cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
    os.replace(d / "new.wav", d / f"{i}.wav")
    os.replace(d / "new.jpg", d / f"{i}.jpg")
    school_state({**s, "at": i + 1, "next": min(s["next"], time.time() + 1200), "gap": 1200})


def school_step(now=None):
    """One lesson if it is time and nobody needs the server. Returns the number of improvements, or None."""
    now = now or time.time()
    s, today = school_state(), time.strftime("%Y-%m-%d", time.gmtime(now))
    if s["day"] != today:
        if s["day"] and s["wins"]:
            for c in report_chats()[:1]:
                tell(c, f"🎓 اليدين تعلّمت وحدها: {s['n']} دروس، {s['wins']} تحسينات تحفظو. تعرف توّا {len(motion().load(motion_file())['gestures'])} حركات.")
        s.update(day=today, n=0, wins=0)
        school_state(s)
    have = [i for i in range(3) if (school_dir() / f"{i}.jpg").exists() and (school_dir() / f"{i}.wav").exists()]
    if not have or not GEMINI_KEY or now < s["next"] or s["n"] >= SCHOOL_DAY or not server_idle():
        return None
    i, wins, later = have[s["n"] % len(have)], 0, None
    if not _hands_school.acquire(blocking=False):
        return None
    try:
        f = motion_file()
        before = len(motion().load(f)["log"])
        m = motion().lessons(str(school_dir() / f"{i}.jpg"), str(school_dir() / f"{i}.wav"), f, GEMINI_KEY, rounds=2, secs=8,
                             say=lambda t: print("[school]", t, flush=True))
        shutil.rmtree(Path(m["last_video"]).parent, ignore_errors=True)
        wins = sum(bool(x["kept"]) for x in m["log"][before:])
        gap = 1200 if wins else min(4 * 3600, s["gap"] * 1.6)      # quick while it helps, slower when nothing gets better
    except motion().NoArms as e:                                   # 4.4: crossed or hidden arms teach the hands nothing
        print("[school] photo dropped:", str(e)[:120], flush=True)
        for x in ("jpg", "wav"):
            (school_dir() / f"{i}.{x}").unlink(missing_ok=True)
        gap = 60
    except Exception as e:  # noqa: BLE001
        import gem
        print("[school] lesson failed:", str(e)[:200], flush=True)
        gap, later = 3 * 3600, gem.used_up(GEMINI_KEY) and gem.midnight() + 600     # used up: it is no lesson, it is taken when the free share is back
    finally:
        _hands_school.release()
    s = school_state()                                             # a new photo may have come meanwhile
    if later:
        school_state({**s, "next": later})
        return None
    school_state({**s, "n": s["n"] + 1, "wins": s["wins"] + wins, "gap": gap, "next": time.time() + gap})
    if wins:
        import lipsync_agent as agent
        agent.db_push([], "hands school")
    return wins


_mouth = {"school": None}


def mouth_lessons():
    if _mouth["school"] is None:
        import mouth_school
        _mouth["school"] = mouth_school.School()
    return _mouth["school"]


def mouth_step():
    """🎓 5.9 A lesson of the mouth when nobody needs the server and the hands are not in class."""
    if _mouth["school"] is None or not _hands_school.acquire(blocking=False):
        return None
    try:
        import lipsync_agent as agent
        line = mouth_lessons().step(agent, server_idle)
    finally:
        _hands_school.release()
    if line:
        print("[mouth]", line[:300], flush=True)
    return line


def share_news():
    """Gemini's free share of the day is used up: the owner hears it once, with the hour when it comes back."""
    import gem
    t = gem.news()
    if t:
        for c in report_chats()[:1]:
            tell(c, t)


def school_loop():
    time.sleep(420)
    try:
        import light
        light.low()
    except Exception:  # noqa: BLE001
        pass
    while True:
        try:
            share_news()
            if not mouth_step():
                school_step()
        except Exception as e:  # noqa: BLE001
            print("[school]", str(e)[:160], flush=True)
        time.sleep(300)


def run_lipsync(job: dict) -> Path:
    """Video + voice -> the same video, the mouth redrawn from the voice. The 🤖 agent (lipsync_agent.py) chooses the
    engine (LatentSync on the owner's GPU minutes, else the CPU engine), measures, fixes and learns; a «lipsync_fix»
    job applies what the owner asked in the chat to the video made before. Every stage goes to the stages page."""
    d = Path(job["dir"])
    out = d / "out.mp4"
    if FAKE_RENDER:
        for k in range(5):
            time.sleep(0.4)
            job["progress"] = (k + 1) / 5
        shutil.copy(FAKE_RENDER, out)
        job["review"] = {"score": 8, "note": "fake", "tries": 1}
        return out
    import lipsync_agent as agent
    names = {"prepare": "🎬 نحضّرو الفيديو على طول الصوت", "track": "🙂 نلقاو الوجه في كل صورة",
             "models": "🧠 نحضّرو الموديل", "render": "👄 نرسمو الفم مع الصوت", "mux": "🎧 نركّبو الصوت"}
    seen = set()

    def progress(stage, frac, note=""):
        if job.get("cancel"):
            raise RuntimeError("cancelled")
        job["progress"] = max(job.get("progress", 0.0), min(0.97, float(frac)))
        if stage in names and stage not in seen and not job.get("agent_said"):
            seen.add(stage)
            step(job, names[stage])
            job["now_pct"] = stage == "render"

    def note(text):
        job["agent_said"] = True          # the agent names its own steps from here on
        step(job, text)
        job["now_pct"] = text.startswith("👄")

    st = agent.Stages(d / "stages")
    if job.get("kind") == "lipsync_fix":
        parent = jobs.get(job.get("parent", ""), {})
        rep_ = agent.refine(job["id"], str(Path(job["parent_dir"]) / "agent"), job["acts"], str(out), str(d / "agent"),
                            progress=progress, note=note, cpu_quality=LIPSYNC_QUALITY, stages=st,
                            said=job.get("said", ""))
        job["video_dir"] = parent.get("video_dir") or job["parent_dir"]
    else:
        voice = d / "voice.in"
        most = limits(job["user"])["lipsync_sec"]
        if media_seconds(voice) > most + 0.5:
            job["caption"] = (job.get("caption") or "") + f"\n✂️ الصوت طويل: خذينا أول {int(most)} ثانية"
            if most < LIPSYNC_SEC:                       # 3.2: everyone but the owner: shorter, so the free CPU is shared
                cut = d / "voice_cut.wav"
                MD.run([L_ffmpeg(), "-v", "error", "-y", "-i", str(voice), "-t", f"{most:.2f}", "-ac", "1",
                                "-ar", "16000", str(cut)], check=True, timeout=120)
                voice = cut
        rep_ = agent.make(job["id"], str(d / "video.in"), str(voice), str(out), str(d / "agent"), progress=progress,
                          note=note, cpu_quality=LIPSYNC_QUALITY, stages=st,
                          preview=(lambda path: send_preview(job, path)) if job.get("tg") else None,
                          weight=job.get("weight") or mouth_pref(job["user"]))
        if is_owner(job["user"]) and not job.get("hands"):   # drawn hands come from a photo: its mouth teaches nothing
            learn_job_video(d / "video.in", job["id"])       # the agent learns only from the owner's own videos
        if is_owner(job["user"]) and rep_.get("fid") and not rep_.get("old") and rep_.get("engine") in ("cpu", "code"):
            mouth_lessons().made(rep_["fid"], rep_["engine"], str(d / "agent"), rep_.get("keys"))     # 5.9: a few seconds of it are a lesson, at rest
    job["qc"] = rep_
    job["review"] = {"score": rep_["score"], "note": rep_["note"], "tries": rep_.get("tries", 1)}
    if rep_.get("engine") == "cpu" and agent.gpu.available():
        job["caption"] = (job.get("caption") or "") + "\n🖥️ تعمل بالـ CPU (دقايق الـ GPU كملت ولا الـ CPU طلع أحسن)"
    if rep_.get("engine") == "code":
        job["caption"] = (job.get("caption") or "") + "\n🧩 تعمل بالمحرّك متاع الـ agent (تعلّمو من الخدمات اللي قبل)"
    if rep_.get("old"):
        job["caption"] = (job.get("caption") or "") + "\n⚠️ المحرّك الجديد ما كمّلش، تعمل بالقديم: الفم فيه أبسط. تنجّم تعاود تبعثو من بعد."
    job["caption"] = (job.get("caption") or "") + "\n💬 موش عاجبك حاجة؟ اكتبلي ولا قلّي بصوتك شنوّة نصلّح"
    last_lipsync[job["user"]] = job["id"]
    return out


ENH_SEC = float(os.environ.get("ENH_MAX_SEC", "30"))
ENH_WORDS = {"حسن", "حسنو", "حسنها", "حسنه", "حسنلي", "4k", "2k", "hd", "جودة", "جوده", "enhance", "upscale", "/enhance", "/hd",
             "لون", "لونو", "لونها", "تلوين", "/color", "watermark", "واترمارك", "/watermark"}
COLOR_WORDS = {"لون", "لونو", "لونها", "تلوين", "/color"}
WM_WORDS = {"watermark", "واترمارك", "/watermark", "علامة", "اللوغو", "لوغو", "logo"}
ENH_LOOK = {"سينما": "cinema", "cinema": "cinema", "دافي": "warm", "warm": "warm"}


def enh_wanted(cap: str) -> bool:
    """«حسّن» asked in so many words (a word of its own: «أحسن» is not an ask)."""
    c = re.sub("[\u064b-\u0652\u0640]", "", cap or "").lower()
    return any(t in ENH_WORDS for t in re.findall(r"[/\w]+", c))


def enh_opts(cap: str) -> dict:
    c = re.sub("[\u064b-\u0652]", "", cap or "").lower()
    words = set(re.findall(r"[/\w]+", c))
    size = "2k" if "2k" in c else "hd" if re.search(r"\bhd\b|1080", c) else "orig" if words & COLOR_WORDS and "4k" not in c \
        else "4k"
    look = next((v for k, v in ENH_LOOK.items() if k in c), "natural")
    corner = next((z for k, z in (("فوق يمين", "tr"), ("فوق يسار", "tl"), ("تحت يمين", "br"), ("تحت يسار", "bl"),
                                  ("تحت", "bc")) if k in c), "auto")
    return {"size": size, "look": look, "wm": corner if words & WM_WORDS else None}


def create_enh_job(uid: int, data: bytes, photo: bool, size="4k", look="natural", tg=False, chat=None, caption="",
                   parent=None, wm=None) -> str:
    """✨ 3.1 «حسّن»: a photo or a video, up to 4K, graded, the face and the compression fixed."""
    jid = secrets.token_urlsafe(12)
    d = WORK / jid
    files_in(d, ("photo.in", data, MD.PHOTO, 0) if photo else ("video.in", data, MD.VIDEO, LONGEST))
    now = time.time()
    register(jid, {"user": uid, "state": "queued", "progress": 0.0, "dir": str(d), "created": now, "seed": 1, "head": None,
                 "tg": bool(tg), "caption": caption[:1000], "chat": chat, "status_msg": None, "id": jid, "kind": "enhance",
                 "photo": photo, "size": size if size in ("4k", "2k", "hd", "orig") else "4k", "wm": wm,
                 "look": look if look in ("natural", "cinema", "warm") else "natural", "parent": parent,
                 "log": ["📥 وصلت التصويرة" if photo else "📥 وصل الفيديو"]})
    todo.put(jid)
    return jid


def run_enhance(job: dict) -> Path:
    import enhance as E
    import lipsync_agent as agent
    d = Path(job["dir"])
    photo = job.get("photo")
    src = d / ("photo.in" if photo else "video.in")
    out = d / ("out.jpg" if photo else "out.mp4")
    st = agent.Stages(d / "stages")
    size, look = job.get("size", "4k"), job.get("look", "natural")
    LOOK_AR = {"natural": "طبيعي", "cinema": "سينما", "warm": "دافي"}
    names = {"prepare": ("prep", "🧹 ننظّفو الضغط والنويز", "نقراو الفيديو في قياس الخدمة، ونفسخو المربّعات متاع الضغط والنويز"),
             "track": ("face", "🙂 نلقاو الوجه في كل تصويرة", "باش نصلّحوه وحدو (GFPGAN)، ونخلّيو نصّو من الوجه الأصلي"),
             "face": ("face", "🙂 نصلّحو الوجه", "GFPGAN يعاود يرسمو، ونخلّيو نصّو من الوجه الأصلي"),
             "upscale": ("up", "🔎 نكبّرو", "Clear Reality x4 يرسم التصويرة أكبر بأربعة مرّات"),
             "render": ("up", "🔎 نصلّحو ونكبّرو كل تصويرة", f"الوجه، الضوء المحلّي، وClear Reality x4 · {size.upper()}"),
             "grade": ("grade", "🎨 نلوّنو", f"توازن الأبيض، الأسود والأبيض، الضوء، curve كيف السينما، والبشرة ما تتمسّش · look {LOOK_AR[look]}"),
             "mux": ("mux", "🎧 نركّبو الصوت كيف ما كان", "")}
    seen = set()

    def progress(stage, frac, note=""):
        if job.get("cancel"):
            raise RuntimeError("cancelled")
        job["progress"] = max(job.get("progress", 0.0), min(0.97, float(frac)))
        if stage in names:
            key, title, text = names[stage]
            if stage not in seen:
                seen.add(stage)
                step(job, title)
                job["now_pct"] = stage == "render"
            st.set(key, title, (text + (" · " + note if note and stage != "render" else "")).strip(" ·"))
    if photo:
        r = E.photo(str(src), str(out), size=size, look=look, progress=progress, live=str(d / "stages" / "live"))
        st.set("done", "✨ التصويرة حاضرة", f"{r['w']}x{r['h']}" + (" · الوجه تصلّح" if r["face"] else ""), state="done")
    else:
        most = min(ENH_SEC, limits(job["user"])["enh_sec"] * (2 if size != "4k" else 1))
        if media_seconds(src) > most + 0.5:
            job["caption"] = (job.get("caption") or "") + f"\n✂️ الفيديو طويل: حسّنّا أول {int(most)} ثانية"
        wm = job.get("wm") if is_owner(job["user"]) else None
        r = E.video(str(src), str(out), size=size, look=look, progress=progress, live=str(d / "stages" / "live"), max_sec=most,
                    wm=wm)
        if wm:
            job["caption"] = (job.get("caption") or "") + ("\n🧽 الـ watermark تفسخ" if r.get("mark") else
                              "\n🧽 ما لقيتش watermark ثابت: جرّب تختار الركن متاعو")
        st.set("done", "✨ الفيديو حاضر", f"{r['w']}x{r['h']} · {r['mb']} MB · {r['per_frame']} ث لكل تصويرة"
               + (f" · الوجه تصلّح {r['face_runs']} مرّة" if r.get("face") else ""), state="done")
    st.close()
    job["enh"] = r
    job["caption"] = (job.get("caption") or "✨ حسّن · تصويرة تحيا") + f"\n📐 {r['w']}x{r['h']} · 🎨 {LOOK_AR[look]}"
    return out


# ✍️ 3.5 Arabic captions and 🎞️ motion graphics (captions.py)
CAP_SEC = float(os.environ.get("CAP_MAX_SEC", "60"))
CAP_WORDS = ("كتابة", "كتابه", "اكتب", "اكتبلي", "ترجمة", "ترجمه", "سوتيتر", "سوتيتراج", "subtitle", "caption", "/captions",
             "/cap", "موشن", "motion")
last_cap: dict = {}                                   # user -> their last captions job (what «كتابة:» corrects)


def cap_wanted(cap: str) -> bool:
    c = re.sub("[\u064b-\u0652]", "", cap or "").lower()
    return any(w in c for w in CAP_WORDS)


def cap_opts(cap: str) -> dict:
    c = re.sub("[\u064b-\u0652]", "", cap or "")
    lc = c.lower()
    style = "box" if re.search(r"صندوق|box|خلفية", lc) else "clean" if re.search(r"بسيط|clean|عادي", lc) else "tiktok"
    m = re.search(r"عنوان\s*[:：]\s*([^\n]{1,60})", c)
    return {"style": style, "zoom": bool(re.search(r"موشن|motion|zoom|زوم", lc)), "title": m.group(1).strip() if m else ""}


def cap_ok() -> bool:
    try:
        import captions  # noqa: F401
        return lipsync_ok()
    except Exception:  # noqa: BLE001
        return False


def create_cap_job(uid: int, data: bytes, style="tiktok", zoom=False, title="", tg=False, chat=None, caption="",
                   lines=None, segs=None, parent=None) -> str:
    jid = secrets.token_urlsafe(12)
    d = WORK / jid
    files_in(d, ("video.in", data, MD.VIDEO, LONGEST))
    now = time.time()
    register(jid, {"user": uid, "state": "queued", "progress": 0.0, "dir": str(d), "created": now, "seed": 1, "head": None,
                 "tg": bool(tg), "caption": caption[:1000], "chat": chat, "status_msg": None, "id": jid, "kind": "captions",
                 "style": style if style in ("tiktok", "clean", "box") else "tiktok", "zoom": bool(zoom),
                 "title": (title or "")[:60], "lines": lines, "segs": segs, "parent": parent,
                 "log": ["📥 وصل الفيديو" if lines is None else "✍️ وصلت الكتابة المصلّحة"]})
    last_cap[uid] = jid
    todo.put(jid)
    return jid


def run_captions(job: dict) -> Path:
    import captions as C
    import lipsync_agent as agent
    d = Path(job["dir"])
    src, out = d / "video.in", d / "out.mp4"
    st = agent.Stages(d / "stages")
    names = {"hear": ("hear", "👂 نسمعو الكلام", "موديل مفتوح (Whisper) يكتب كل كلمة ووقتها"),
             "fix": ("fix", "🇹🇳 نصلّحو الكلمات بالتونسي", "Gemini يسمع نفس الصوت ويصلّح اللي غلط فيه"),
             "draw": ("draw", "✍️ نكتبو على الفيديو", "خطّ Cairo، كلمات قليلة في كل مرّة، والكلمة اللي تتقال بالذهبي"
                      + (" · 🎞️ zoom في كل جملة" if job.get("zoom") else "") + (" · 🏷️ عنوان في الأول" if job.get("title") else ""))}
    seen = set()

    def progress(stage, frac):
        if job.get("cancel"):
            raise RuntimeError("cancelled")
        job["progress"] = max(job.get("progress", 0.0), min(0.97, float(frac)))
        if stage in names:
            key, title, text = names[stage]
            if stage not in seen:
                seen.add(stage)
                step(job, title)
                job["now_pct"] = stage == "draw"
                st.set(key, title, text)
    most = CAP_SEC if is_owner(job["user"]) else min(CAP_SEC, 20.0)
    if media_seconds(src) > most + 0.5:
        job["caption"] = (job.get("caption") or "") + f"\n✂️ الفيديو طويل: كتبنا أول {int(most)} ثانية"
    r, segs = C.make(src, out, d, style=job.get("style", "tiktok"), zoom=job.get("zoom"), title=job.get("title", ""),
                     progress=progress, lines=job.get("lines"), segs=job.get("segs"), max_sec=most, live=str(d / "stages" / "live"))
    job["caps"] = [x["t"] for x in segs]
    job["cap_segs"] = segs
    HOW = {"whisper+gemini": "Whisper + Gemini صلّح التونسي", "whisper": "Whisper", "gemini": "Gemini",
           "his words": "كلامك المصلّح", "none": "ما سمعتش كلام", "no sound": "الفيديو ما فيهش صوت", "given": "الكلمات القدم"}
    st.set("done", "✍️ الفيديو حاضر", f"{r['lines']} سطر · {HOW.get(r['how'], r['how'])} · {r['w']}x{r['h']} · {r.get('clip_s', '?')} ث فيديو في {r.get('total_s', r['sec'])} ث",
           state="done")
    st.close()
    job["cap"] = r
    words = "\n".join("• " + t for t in job["caps"][:12])
    job["caption"] = ((job.get("caption") or "✅ ✍️ كتابة · تصويرة تحيا")
                      + (f"\n\n{words}" if words else "\n\n⚠️ ما سمعتش كلام في الفيديو")
                      + ("\n\n✏️ باش تصلّح: ابعث «كتابة:» والسطور مصلّحة، كل سطر في سطر." if words else ""))
    return out


# 🎙️ 3.6 «صوتي» (voice.py): any voice in the owner's own voice. His only: a voice is as personal as a face.
def voice_ok() -> bool:
    if os.environ.get("VOICE", "on") == "off":
        return False
    try:
        import voice  # noqa: F401
        return lipsync_ok()
    except Exception:  # noqa: BLE001
        return False


def voice_ref(uid: int):
    p = _av_dir(uid) / "voice_ref.in"
    return p if p.exists() and p.stat().st_size > 1000 else None


def want_my_voice(jid: str, uid: int, on) -> None:
    """A talking video made with the owner's voice: the voice given is turned into his first (the worker does it)."""
    if on and is_owner(uid) and voice_ref(uid) is not None and voice_ok():
        jobs[jid]["myvoice"] = True
        jobs[jid]["log"].append("🎙️ الصوت يتحوّل لصوتك قبل")


def to_my_voice(job: dict):
    """Before a talking video: voice.in -> the same words in the owner's voice (the original kept as voice.orig)."""
    import voice as VC
    d = Path(job["dir"])
    step(job, "🎙️ نحوّلو الصوت لصوتك")
    src = d / "voice.in"
    out = d / "myvoice.wav"
    r = VC.convert(src, out, voice_ref(job["user"]))
    os.replace(src, d / "voice.orig")
    os.replace(out, src)
    job["caption"] = (job.get("caption") or "") + "\n🎙️ بصوتك"
    return r


def create_voice_job(uid: int, data: bytes, tg=False, chat=None, caption="") -> str:
    jid = secrets.token_urlsafe(12)
    d = WORK / jid
    files_in(d, ("media.in", data, MD.VOICE, LONGEST))
    now = time.time()
    register(jid, {"user": uid, "state": "queued", "progress": 0.0, "dir": str(d), "created": now, "seed": 1, "head": None,
                 "tg": bool(tg), "caption": caption[:1000], "chat": chat, "status_msg": None, "id": jid, "kind": "voice",
                 "log": ["📥 وصل"]})
    todo.put(jid)
    return jid


def run_voice(job: dict) -> Path:
    import voice as VC
    import lipsync_agent as agent
    d = Path(job["dir"])
    st = agent.Stages(d / "stages")
    import lipsync as LS
    src = d / "media.in"
    job["video_in"] = LS.video_info(str(src)) is not None    # a phone's m4a is an mp4 too: only a picture makes it a video
    if media_seconds(src) > 60.5:
        job["caption"] = (job.get("caption") or "") + "\n✂️ طويل: حوّلنا أول دقيقة"
        L_cut = d / "cut.wav"
        MD.run([L_ffmpeg(), "-v", "error", "-y", "-i", str(src), "-vn", "-t", "60", str(L_cut)], check=True, timeout=300)
        src = L_cut
    step(job, "🎙️ نحوّلو الصوت لصوتك")
    st.set("voice", "🎙️ نحوّلو الصوت لصوتك", "OpenVoice (مفتوح المصدر): نفس الكلام ونفس الإيقاع، بلون صوتك انت")
    wav = d / "myvoice.wav"

    def prog(f):
        if job.get("cancel"):
            raise RuntimeError("cancelled")
        job["progress"] = min(0.9, f * 0.9)
    r = VC.convert(src, wav, voice_ref(job["user"]), progress=prog)
    if job.get("video_in"):                               # a video: the same picture, his voice in place of the sound
        out = d / "out.mp4"
        MD.run([L_ffmpeg(), "-v", "error", "-y", "-i", str(d / "media.in"), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)],
                       check=True, timeout=600)
    else:
        out = d / "out.m4a"
        MD.run([L_ffmpeg(), "-v", "error", "-y", "-i", str(wav), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
                        str(out)], check=True, timeout=600)
    st.set("done", "🎙️ حاضر بصوتك", f"{r['dur']} ث صوت · {r['sec']} ث خدمة", state="done")
    st.close()
    job["caption"] = (job.get("caption") or "✅ 🎙️ بصوتك · تصويرة تحيا")
    return out


def watch_sig(jid: str) -> str:
    """6.12: these links end by themselves, a week at most (guard.sign); the app gets a new one each time it asks."""
    return guard.sign("watch", jid)


def talk_key(jid: str, uid) -> str:
    """6.12 The watch link only shows. Talking to the team there is the owner's: it needs this second word, which only the owner's chat and
    app get, in the part of the address after # (never sent to a server; the page takes it off the address)."""
    return guard.sign("team", jid) if is_owner(uid) else ""


def watch_url(jid: str) -> str:
    host = os.environ.get("SPACE_HOST", "").strip()           # Hugging Face sets it: <owner>-<space>.hf.space
    key = talk_key(jid, (jobs.get(jid) or {}).get("user"))
    return f"https://{host}/watch/{jid}/{watch_sig(jid)}" + ("#t=" + key if key else "") if host and BOT_TOKEN else ""


def watch_button(jid: str):
    u = watch_url(jid)
    return {"inline_keyboard": [[{"text": "👀 شوف الـ agent يخدم (المراحل)", "url": u}]]} if u else None


RATE_KEYS = {"👍 ممتاز": 9, "😐 متوسّط": 6, "👎 خايب": 3}
ENH_KEY = "✨ حسّنو 4K"
enh_req: dict = {}                                     # user -> the size and look asked with the file on its way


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
    own_threads()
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
    MD.run([ffmpeg(), "-loglevel", "error", "-y", "-i", str(d / "voice.in"), "-t", str(MAX_AUDIO_SEC),
                    "-ac", "1", "-ar", "16000", str(wav)], check=True, capture_output=True, timeout=120)
    out = d / f"out{job.get('try', 1)}.mp4"
    tries = job.get("tries", 1)
    step(job, "🎬 نخدم الفيديو" + (f" · نسخة {job.get('try', 1)} من {tries}" if tries > 1 else ""))
    job["now_pct"] = True
    if FAKE_RENDER:
        for i in range(10):
            time.sleep(0.4)
            job["progress"] = job.get("p0", 0) + job.get("pw", 1) * (i + 1) / 10
            if job.get("cancel"):
                raise RuntimeError("cancelled")
        shutil.copy(FAKE_RENDER, out)
        job["where"] = "fake"
        return out
    head, seed = job.get("head_now", job.get("head") or 1.0), job.get("seed_now", job.get("seed", 1))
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
    own_threads()
    from ampixa_talkinghead import Avatar

    class Counted(Avatar):
        def _render_video(self, n, keypoints, out_path, audio=None):
            count = [0]

            def kp(i, src):
                if job.get("cancel"):
                    raise RuntimeError("cancelled")
                count[0] += 1
                job["progress"] = job.get("p0", 0) + job.get("pw", 1) * (0.1 + 0.9 * count[0] / max(1, n))
                return keypoints(i, src)
            return super()._render_video(n, kp, out_path, audio)

    job["progress"] = 0.02
    job["where"] = "cpu"
    av = Counted(str(d / "photo.in"), renderer="onnx-cpu")
    job["progress"] = 0.1
    av.speak(str(wav), str(out), head_motion=head, gestures="auto", seed=seed)
    return out


# ---------------------------------------------------------------------------------------------------------------
# 🤖 the AI agent: watches each video next to the photo (Google Gemini), and when it isn't natural makes it again
# with a fix for what it saw (calmer head, livelier head, or another take). The best version wins. It learns which
# head motion gets accepted and starts the next video from there. Off without the GEMINI_API_KEY secret.
# ---------------------------------------------------------------------------------------------------------------
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_API = os.environ.get("GEMINI_API", "https://generativelanguage.googleapis.com/v1beta/models")
AGENT_TRIES = max(1, min(4, int(os.environ.get("AGENT_TRIES", "2"))))
GOOD = 7.5                                            # out of 10: accepted
learned = {"heads": deque(maxlen=20), "fixes": defaultdict(lambda: [0, 0.0])}  # accepted head motions; fix -> [n, gain]

REVIEW_PROMPT = """You review a talking-photo video. Image 1 is the ORIGINAL photo; images 2-5 are frames of the video
made from it, in order. Judge: identity (same person?), artifacts (warping, blur, melted teeth or eyes, flicker),
mouth (speaking mouth shapes), motion (head moves like a real person speaking: not frozen, not shaking).
Choose ONE action: "accept" (natural enough), "calmer" (head moves too much or shakes),
"livelier" (too stiff, looks frozen), "retake" (broken or identity lost: make it again).
Answer ONLY JSON: {"score":0-10,"identity":0-10,"artifacts":0-10,"mouth":0-10,"motion":0-10,
"action":"accept|calmer|livelier|retake","note":"one short sentence in Tunisian Arabic, Arabic script"}"""


def frames_b64(video: Path, photo: Path, n: int = 4) -> list:
    """The photo and n frames spread over the video, small JPEGs in base64."""
    import base64
    d = video.parent / f"frames_{video.stem}"
    d.mkdir(exist_ok=True)
    out = []
    MD.run([ffmpeg(), "-loglevel", "error", "-y", "-i", str(photo), "-vf", "scale=384:-2", str(d / "p.jpg")],
                   check=True, capture_output=True, timeout=60)
    out.append(base64.b64encode((d / "p.jpg").read_bytes()).decode())
    probe = MD.run([ffmpeg(), "-i", str(video)], capture_output=True, text=True, timeout=60).stderr
    dur = 4.0
    for line in probe.splitlines():
        if "Duration:" in line:
            try:
                h, m, sec = line.split("Duration:")[1].split(",")[0].strip().split(":")
                dur = int(h) * 3600 + int(m) * 60 + float(sec)
            except ValueError:
                pass
    for i in range(n):
        t = dur * (i + 0.5) / n
        f = d / f"f{i}.jpg"
        MD.run([ffmpeg(), "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=384:-2", str(f)], check=True, capture_output=True, timeout=60)
        if f.exists():
            out.append(base64.b64encode(f.read_bytes()).decode())
    shutil.rmtree(d, ignore_errors=True)
    return out


def review(video: Path, photo: Path) -> dict:
    """The agent's look at one video. {} when it can't look (no key, no answer)."""
    if not GEMINI_KEY:
        return {}
    try:
        imgs = frames_b64(video, photo)
    except Exception as e:  # noqa: BLE001
        return {"error": "frames: " + type(e).__name__}
    parts = [{"text": REVIEW_PROMPT}] + [{"inline_data": {"mime_type": "image/jpeg", "data": b}} for b in imgs]
    import gem
    try:
        j = gem.ask(parts, 800, wait=90, total=150, k=GEMINI_KEY)
        return {"score": max(0.0, min(10.0, float(j.get("score", 5)))), "note": str(j.get("note", ""))[:200], "motion": j.get("motion"), "mouth": j.get("mouth"),
                "action": j.get("action") if j.get("action") in ("accept", "calmer", "livelier", "retake") else "accept"}
    except gem.Refused as e:
        return {"error": f"gemini {str(e)[-3:]}"}                            # the key itself is refused
    except Exception:  # noqa: BLE001
        return {"error": "gemini no answer"}


# ---------------------------------------------------------------------------------------------------------------
# 👁️📏 the team: two agents that need no key and run on this server, one look each at every video (TEAM=off: none).
#   👁️ the eye: Google's face model (MediaPipe face landmarker, the one the engine already uses) on every frame:
#      the face is still there, the mouth opens with the voice, the face keeps the photo's shape.
#   📏 the measurer: plain numbers (OpenCV): head shake, a frozen head, the mouth opening with the voice,
#      the face staying sharp and itself.
# Each answers like the Gemini agent (score 0-10, accept / calmer / livelier / retake, a short note). The worst problem
# either one saw decides the fix. With the GEMINI_API_KEY secret, Gemini looks too and has the last word.
# ---------------------------------------------------------------------------------------------------------------
TEAM = os.environ.get("TEAM", "on").strip().lower() != "off"


def _frames(video: Path, most: int = 180, width: int = 320):
    """Frames spread over the video (BGR, width px), their times, and the frames per second kept."""
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    every = max(1, int(np.ceil(n / most))) if n > 0 else 1
    frames, times, i = [], [], 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i % every == 0:
            h, w = f.shape[:2]
            frames.append(cv2.resize(f, (width, max(2, int(h * width / w))), interpolation=cv2.INTER_AREA))
            times.append(i / fps)
        i += 1
    cap.release()
    return frames, np.array(times), fps / every


def _voice(video: Path, times):
    """How loud the voice is at each frame time (0..1), or None when the video has no voice."""
    import numpy as np
    raw = MD.run([ffmpeg(), "-loglevel", "error", "-i", str(video), "-vn", "-af", "aresample=async=1:first_pts=0",
                          "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, timeout=60).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    if a.size < 16000 * 0.5:
        return None
    env = []
    for t in times:
        c = int(t * 16000)
        w = a[max(0, c - 640): c + 640]
        env.append(float(np.sqrt(np.mean(w * w))) if w.size else 0.0)
    env = np.array(env)
    return env if env.max() > 0.01 else None


def _sync(mouth, voice, most_lag: int = 3) -> float:
    """Best correlation between the mouth and the voice, allowing a small delay either way (-1..1)."""
    import numpy as np
    m = np.asarray(mouth, np.float64)
    v = np.asarray(voice, np.float64)
    best = -1.0
    for lag in range(-most_lag, most_lag + 1):
        a, b = (m[lag:], v[:len(v) - lag]) if lag >= 0 else (m[:lag], v[-lag:])
        if len(a) < 8 or a.std() < 1e-9 or b.std() < 1e-9:
            continue
        best = max(best, float(np.corrcoef(a, b)[0, 1]))
    return best


def _scale(x, bad, good):
    """x from bad (0) to good (10), straight line, kept in 0..10."""
    return max(0.0, min(10.0, 10.0 * (x - bad) / (good - bad)))


def _face_box(frame):
    """(x, y, w, h) of the biggest face in a frame, or the usual place of a face in a portrait."""
    import cv2
    g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = cas.detectMultiScale(g, 1.1, 5, minSize=(g.shape[1] // 8, g.shape[1] // 8))
    if len(faces):
        return tuple(int(v) for v in max(faces, key=lambda f: f[2] * f[3])), True
    h, w = g.shape
    return (int(w * 0.25), int(h * 0.15), int(w * 0.5), int(w * 0.5)), False


def measure(video: Path) -> dict:
    """📏 the measurer: numbers only. {} when it can't measure."""
    import cv2
    import numpy as np
    frames, times, fps = _frames(video)
    if len(frames) < 8:
        return {}
    gray = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32) for f in frames]
    H, W = gray[0].shape
    (fx, fy, fw, fh), found = _face_box(frames[0])
    # the head: where the face is in each frame (phase correlation of the face area, frame to frame)
    x0, y0 = max(0, fx - fw // 8), max(0, fy - fh // 8)
    x1, y1 = min(W, fx + fw + fw // 8), min(H, fy + fh + fh // 8)
    win = cv2.createHanningWindow((x1 - x0, y1 - y0), cv2.CV_32F)
    pos = [np.zeros(2)]
    for a, b in zip(gray, gray[1:]):
        (dx, dy), _ = cv2.phaseCorrelate(a[y0:y1, x0:x1], b[y0:y1, x0:x1], win)
        pos.append(pos[-1] + np.array([dx, dy]))
    pos = np.array(pos) / fw                                       # in face widths
    per_s = max(1.0, fps)
    moved = float(np.percentile(np.linalg.norm(pos - np.median(pos, 0), axis=1), 90))
    shake = float(np.median(np.linalg.norm(pos[2:] - 2 * pos[1:-1] + pos[:-2], axis=1))) * per_s
    # the mouth area, following the head; and the face without the mouth (eyes, nose) to see it stays itself
    mx0, mx1 = fx + int(fw * 0.3), fx + int(fw * 0.7)
    my0, my1 = fy + int(fh * 0.66), min(H, fy + int(fh * 0.9))
    ux0, ux1, uy0, uy1 = fx + int(fw * 0.15), fx + int(fw * 0.85), fy + int(fh * 0.15), fy + int(fh * 0.55)
    mouth, same, sharp = [], [], []
    ref_up = gray[0][uy0:uy1, ux0:ux1]
    sharp0 = cv2.Laplacian(gray[0][fy:fy + fh, fx:fx + fw], cv2.CV_32F).var() + 1e-6
    for g, p in zip(gray, pos * fw):
        M = np.float32([[1, 0, -p[0]], [0, 1, -p[1]]])            # undo the head's move
        g2 = cv2.warpAffine(g, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        mouth.append(g2[my0:my1, mx0:mx1])
        up = g2[uy0:uy1, ux0:ux1]
        a, b = up - up.mean(), ref_up - ref_up.mean()
        same.append(float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6)))
        sharp.append(cv2.Laplacian(g2[fy:fy + fh, fx:fx + fw], cv2.CV_32F).var() / sharp0)
    voice = _voice(video, times)
    # the mouth's opening: how much of it is dark (the open mouth), and how far it is from its look when the voice
    # is quietest (a closed mouth); each one followed against the voice
    quiet = mouth[int(np.argmin(voice))] if voice is not None else mouth[0]
    dark_line = np.percentile(quiet, 25)
    dark = np.array([float((m < dark_line).mean()) for m in mouth])
    away = np.array([float(np.abs(m - quiet).mean()) for m in mouth])
    sync = (_sync(dark, voice) + _sync(away, voice)) / 2 if voice is not None else None
    same_low = float(np.percentile(same, 5))
    sharp_mid = float(np.median(sharp))
    talk = float(away.std() / (quiet.mean() + 1e-6))

    s_art = min(_scale(same_low, 0.45, 0.85), _scale(sharp_mid, 0.25, 0.7))
    s_mov = min(_scale(moved, 0.0, 0.008), _scale(-shake, -0.6, -0.15), _scale(-moved, -0.35, -0.15))
    s_mouth = None if sync is None else min(_scale(sync, 0.25, 0.7), _scale(talk, 0.0, 0.02))
    parts = [s_art, s_mov] + ([s_mouth] if s_mouth is not None else [])
    score = round(min(sum(parts) / len(parts), min(parts) + 3), 1)
    if s_art < 5:
        act, note = "retake", "الوجه تبدّل ولا تغبّش في بعض اللقطات"
    elif shake > 0.6 or moved > 0.35:
        act, note = "calmer", "الراس يترعش ولا يتحرّك برشا"
    elif s_mouth is not None and s_mouth < 5:
        act, note = "retake", "الفم ما يمشيش مع الصوت"
    elif moved < 0.004:
        act, note = "livelier", "الراس واقف كيف التصويرة"
    else:
        act, note = "accept", "الحركة والفم والوجه يمشيو مع بعضهم"
    return {"who": "measurer", "score": score, "action": act, "note": note,
            "n": {"sync": None if sync is None else round(sync, 2), "talk": round(talk, 4),
                  "moved": round(moved, 4), "shake": round(shake, 3), "same": round(same_low, 3),
                  "sharp": round(sharp_mid, 3), "face": found, "frames": len(frames)}}


# 👁️ the eye ------------------------------------------------------------------------------------------------------
_eye = {"fl": None}
KEEP = [33, 133, 362, 263, 1, 168, 6, 10, 234, 454, 70, 300]       # eyes, nose, forehead, cheeks, brows: not the mouth


def _look(rgb):
    """MediaPipe's look at one picture: (478x3 landmarks, {blendshape: score}) or (None, {})."""
    import mediapipe as mp
    import numpy as np
    if _eye["fl"] is None:
        own_threads()
        from ampixa_talkinghead.detector import FaceLandmarks
        _eye["fl"] = FaceLandmarks()
    res = _eye["fl"].landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    if not res.face_landmarks:
        return None, {}
    lm = np.array([[p.x, p.y, p.z] for p in res.face_landmarks[0]], np.float32)
    bs = {c.category_name: float(c.score) for c in (res.face_blendshapes[0] if res.face_blendshapes else [])}
    return lm, bs


def _shape(lm, wh):
    """The face's shape from steady points, without place, size and turn (so only the shape is compared)."""
    import numpy as np
    p = lm[KEEP, :2] * np.array(wh, np.float32)
    p = p - p.mean(0)
    return p / (np.linalg.norm(p) + 1e-9)


def _shape_gap(a, b) -> float:
    """How far two face shapes are after the best turn (Procrustes), 0 = the same."""
    import numpy as np
    u, _, vt = np.linalg.svd(a.T @ b)
    return float(np.linalg.norm(a @ (u @ vt) - b))


def eye(video: Path, photo: Path, look=None) -> dict:
    """👁️ the eye: {} when the face model can't be had."""
    import cv2
    import numpy as np
    look = look or _look
    frames, times, fps = _frames(video, most=120, width=384)
    if len(frames) < 8:
        return {}
    ph = cv2.imread(str(photo))
    if ph is None:
        return {}
    ph = cv2.resize(ph, (640, max(2, int(ph.shape[0] * 640 / ph.shape[1]))), interpolation=cv2.INTER_AREA)
    lm0, _ = look(cv2.cvtColor(ph, cv2.COLOR_BGR2RGB))
    ref = _shape(lm0, (ph.shape[1], ph.shape[0])) if lm0 is not None else None
    jaw, blink, gaps, seen = [], [], [], 0
    for f in frames:
        lm, bs = look(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
        if lm is None:
            jaw.append(np.nan)
            continue
        seen += 1
        jaw.append(bs.get("jawOpen", 0.0))
        blink.append((bs.get("eyeBlinkLeft", 0.0) + bs.get("eyeBlinkRight", 0.0)) / 2)
        if ref is not None:
            gaps.append(_shape_gap(ref, _shape(lm, (f.shape[1], f.shape[0]))))
    found = seen / len(frames)
    jaw = np.array(jaw, np.float64)
    if np.isnan(jaw).all():
        return {"who": "eye", "score": 2.0, "action": "retake", "note": "ما لقيتش الوجه في الفيديو",
                "n": {"found": 0.0}}
    jaw = np.where(np.isnan(jaw), np.nanmedian(jaw), jaw)
    voice = _voice(video, times)
    sync = _sync(jaw, voice) if voice is not None else None
    jaw_range = float(np.percentile(jaw, 90) - np.percentile(jaw, 10))
    gap = float(np.percentile(gaps, 95)) if gaps else None
    blinked = bool(blink) and max(blink) > 0.35
    s_found = _scale(found, 0.6, 0.95)
    s_same = 10.0 if gap is None else _scale(-gap, -0.12, -0.04)
    s_mouth = None if sync is None else min(_scale(sync, 0.25, 0.7), _scale(jaw_range, 0.0, 0.06))
    parts = [s_found, s_same] + ([s_mouth] if s_mouth is not None else [])
    score = sum(parts) / len(parts)
    if times[-1] > 4 and not blinked:
        score -= 0.5
    score = round(max(0.0, min(min(parts) + 3, score)), 1)
    if s_found < 5:
        act, note = "retake", "الوجه يضيع في بعض اللقطات"
    elif s_same < 5:
        act, note = "retake", "الوجه ما عادش يشبه التصويرة"
    elif s_mouth is not None and s_mouth < 5:
        act, note = "retake", "الفم ما يتحلّش مع الكلام" if jaw_range < 0.02 else "الفم ما يمشيش مع الصوت"
    else:
        act, note = "accept", "الوجه هو هو والفم يحكي مع الصوت" + ("" if blinked or times[-1] <= 4 else "، أما ما يرمشش")
    return {"who": "eye", "score": score, "action": act, "note": note,
            "n": {"found": round(found, 2), "sync": None if sync is None else round(sync, 2),
                  "jaw": round(jaw_range, 3), "gap": None if gap is None else round(gap, 3), "blink": blinked}}


def team_review(video: Path, photo: Path) -> dict:
    """The team's word on one video: each agent's look, then one score and one action for the next step."""
    looks = []
    for who, fn in (("eye", lambda: eye(video, photo)), ("measurer", lambda: measure(video))):
        try:
            r = fn()
        except Exception as e:  # noqa: BLE001  one agent failing never stops the video
            r = {"who": who, "error": type(e).__name__ + ": " + str(e)[:120]}
        looks.append(r)
    ok = [r for r in looks if "score" in r]
    if not ok:
        return {"looks": looks}
    score = round(sum(r["score"] for r in ok) / len(ok), 1)
    # the worst problem either agent saw decides the fix: broken > shaking > frozen
    order = {"retake": 0, "calmer": 1, "livelier": 2, "accept": 3}
    worst = min(ok, key=lambda r: (order[r["action"]], r["score"]))
    act = worst["action"]
    if act != "accept" and worst["score"] >= 7:                     # a small doubt from one agent: keep it
        act = "accept"
    return {"score": score, "action": act, "note": worst["note"], "looks": looks}


def start_head() -> float:
    """Head motion to start from: what the agent accepted before, or the engine's default."""
    h = list(learned["heads"])
    return round(sum(h) / len(h), 2) if len(h) >= 2 else 1.0


def next_fix(r: dict, head: float, seed: int):
    act = r.get("action")
    # learned: when a fix didn't help before (on average), use a new take instead
    n, gain = learned["fixes"][act]
    if act in ("calmer", "livelier") and n >= 2 and gain / n <= 0:
        act = "retake"
    if act == "calmer":
        return act, max(0.3, round(head * 0.6, 2)), seed
    if act == "livelier":
        return act, min(1.5, round(head * 1.35, 2)), seed
    return "retake", head, seed + 7


def look_at(job: dict, out: Path) -> dict:
    """Everyone's look at one version, each shown in the chat; one word back: score, action, note."""
    photo = Path(job["dir"]) / "photo.in"
    t, g = {}, {}
    if TEAM:
        step(job, "👁️📏 الفريق يتفرّج في الفيديو")
        t = team_review(out, photo)
        lines = [f"{'👁️ العين' if x['who'] == 'eye' else '📏 المقياس'}: "
                 + (f"⭐ {x['score']:.0f}/10 · {x['note']}" if "score" in x else "ما نجمتش نتفرّج المرّة هاذي")
                 for x in t.get("looks", []) if x]
        for i, line in enumerate(lines):
            if i == 0:
                job["now"] = line
            else:
                step(job, line)
    if GEMINI_KEY:
        step(job, "🤖 الأستاذ Gemini يتفرّج في الفيديو")
        g = review(out, photo)
        if "score" in g:
            job["now"] = f"🤖 الأستاذ Gemini: ⭐ {g['score']:.0f}/10" + (f" · {g['note']}" if g.get("note") else "")
    if "score" in g:                                      # Gemini has the last word, the team's numbers count too
        r = dict(g)
        if "score" in t:
            r["score"] = round((g["score"] + t["score"]) / 2, 1)
            if t["action"] == "retake" and t["score"] < 5 and g["action"] == "accept":
                r["action"], r["note"] = "retake", t["note"]
        return r
    if "score" in t:
        return {k: t[k] for k in ("score", "action", "note")}
    return g


def make_best(job: dict) -> Path:
    """One video, or several when the agents ask for a fix; the best one wins."""
    head = job.get("head") if job.get("head") is not None else start_head()
    seed = job.get("seed", 1)
    agents = TEAM or bool(GEMINI_KEY)
    tries = AGENT_TRIES if agents else 1
    job["tries"] = tries
    best, best_r, last_fix, last_score = None, {}, None, None
    for t in range(1, tries + 1):
        job.update(**{"try": t, "head_now": head, "seed_now": seed, "p0": (t - 1) / tries, "pw": 1 / tries})
        out = render(job)
        r = look_at(job, out) if agents else {}
        if last_fix and "score" in r and last_score is not None:
            f = learned["fixes"][last_fix]
            f[0] += 1
            f[1] += r["score"] - last_score
        if best is None or r.get("score", 0) > best_r.get("score", -1):
            best, best_r = out, r
        if "score" not in r or r["score"] >= GOOD or r["action"] == "accept" or t == tries:
            break
        if job.get("cancel"):
            raise RuntimeError("cancelled")
        last_fix, head, seed = next_fix(r, head, seed)
        last_score = r["score"]
        job["fixing"] = last_fix
        step(job, "🔧 نعاودو بتصليح: " + {"calmer": "راس أهدى", "livelier": "حركة أكثر"}.get(last_fix, "نسخة جديدة"))
    if best_r.get("score", 0) >= GOOD or best_r.get("action") == "accept":
        learned["heads"].append(job.get("head_now", head))
    if best_r:
        job["review"] = {k: best_r[k] for k in ("score", "note", "action", "error") if k in best_r}
        job["review"]["tries"] = job.get("try", 1)
    final = Path(job["dir"]) / "out.mp4"
    shutil.copy(best, final)
    return final


def caption_for(job: dict) -> str:
    c = job.get("caption") or "✅ 🗣️ تصويرة تحيا"
    r = job.get("review") or {}
    if "score" in r:
        c += f"\n🤖 ⭐ {r['score']:.0f}/10 · {r.get('note', '')}"
        if r.get("tries", 1) > 1:
            c += f"\n🔁 الفريق عمل {r['tries']} نسخ وخلّالك الأحلى"
    if os.environ.get("VAULT", "on").strip().lower() != "off" and os.environ.get("HF_TOKEN", "").strip():
        c += "\n📂 تحفظ في خدماتك، ما يتفسخش: /videos"
    return c


def worker():
    while True:
        jid = todo.get()
        job = jobs.get(jid)
        if not job or job.get("cancel"):
            continue
        job.update(state="working", started=time.time(), progress=0.0)
        step(job, "📼 نقراو الفيديو والصوت" if job.get("kind") == "lipsync" else "🤖 الـ agent يحضّر التصليح"
                   if job.get("kind") == "lipsync_fix" else "✨ نحضّرو التحسين" if job.get("kind") == "enhance"
                   else "✍️ نحضّرو الكتابة" if job.get("kind") == "captions"
                   else "🎬 نقراو التصويرة" if job.get("kind") == "move"
                   else "🎙️ نحضّرو صوتك" if job.get("kind") == "voice" else "🎧 نحضّر الصوت")
        try:
            if job.get("myvoice"):
                to_my_voice(job)
            if job.get("hands"):
                draw_hands(job)
            job["out"] = str(draw_hands(job) if job.get("kind") == "move" else run_lipsync(job) if job.get("kind") in ("lipsync", "lipsync_fix") else
                             run_voice(job) if job.get("kind") == "voice" else
                             run_enhance(job) if job.get("kind") == "enhance" else
                             run_captions(job) if job.get("kind") == "captions" else make_best(job))
            if not is_owner(job["user"]) and job.get("kind") in ("lipsync", "lipsync_fix", "talk", "move", None):
                step(job, "🏷️ نزيدو العلامة الصغيرة «AI»")
                mark_ai(job)                                     # 3.2: other people's talking videos say they are AI
            if is_owner(job["user"]) and not job.get("tg"):     # 3.3: the owner's videos always reach his chat
                job["tg"], job["chat"] = True, job.get("chat") or job["user"]
            if job.get("tg"):
                step(job, "📤 نبعثلك التصويرة" if job.get("photo") else "📤 نبعثلك الفيديو")
                queue_video(job)
            job.update(state="done", progress=1.0, finished=time.time())
            if not (job.get("kind") == "enhance" and job.get("photo")) and is_owner(job["user"]):
                keep_video(job)                                  # only the owner's are kept in his private dataset
            if job.get("kind") == "lipsync" and is_owner(job["user"]):
                threading.Thread(target=agents_review, args=(job,), daemon=True).start()
            if job.get("hands") and is_owner(job["user"]):
                hands_lesson(job)
            if job.get("team_talk"):
                stages_note(job, "team", "🧠🤖 الفريق تناقش على كلامك", job["team_talk"])
        except Exception as e:  # noqa: BLE001
            job.update(state="failed", error=str(e)[:300] if not job.get("cancel") else "cancelled", finished=time.time())


def stages_note(job: dict, key: str, title: str, talk: list):
    """The agents' talk as one more card on the job's stages page."""
    try:
        import agents_team
        p = Path(job["dir"]) / "stages" / "stages.json"
        st = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"items": [], "timeline": {}}
        st["items"] = [i for i in st.get("items", []) if i.get("key") != key] + [
            {"key": key, "title": title, "text": agents_team.talk_text(talk, most=8), "state": "done", "t": round(time.time())}]
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".part")
        tmp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, p)
    except Exception as e:  # noqa: BLE001
        print("[team] stages note:", str(e)[:120], flush=True)


def agents_review(job: dict):
    """🧠🤖 2.22: the two agents look at a finished video (numbers + frames), talk, and fix it once when both agree."""
    try:
        import agents_team
        import lipsync_agent as agent
        if not (agent.GEMINI_KEY or agents_team.OA.ready()):
            return
        while not server_idle():
            time.sleep(15)
        qc = job.get("qc") or {}
        dur = float(media_seconds(Path(job["out"])) or 10)
        v = agents_team.judge(job["out"], qc.get("measure") or {}, dur)
        if not v:
            return
        job["team"] = v
        stages_note(job, "team", f"🧠🤖 الفريق تفرّج وتناقش: {v['score']}/10", v["talk"])
        try:
            import contractors
            contractors.video_talk(agent.memory(), job["id"], v["talk"])
            contractors.log_event(agent.memory(), "👀", f"تفرّجو في فيديو ({v['score']}/10)"
                                  + (": اتّفقو يصلّحو " + agent.describe(v["actions"])
                                     if v["actions"] and v["score"] < 6.5 and v["decided"] != "differ" else
                                     ": ما اتّفقوش، خلّاوه" if v["decided"] == "differ" else ": باهي، ما يلزمو شي"))
        except Exception:  # noqa: BLE001
            pass
        msg = "🧠🤖 الفريق تفرّج في الفيديو وتناقش:\n" + agents_team.talk_text(v["talk"])
        fix = v["actions"] and v["score"] < 6.5 and v["decided"] != "differ" and not limit_reason(job["user"])
        if fix:
            msg += "\n\n🔧 اتّفقو: " + agent.describe(v["actions"]) + ". نبعثلك نسخة مصلّحة وحدها."
        tell(job["chat"], msg)
        if fix:
            jid = create_fix_job(job["user"], job["chat"], job, v["actions"], "الفريق: " + agent.describe(v["actions"]))
            jobs[jid]["team_talk"] = v["talk"]
    except Exception as e:  # noqa: BLE001
        print("[team] review:", str(e)[:160], flush=True)


def step(job: dict, text: str):
    """What the server is doing now, for the chat's progress message (the step before it is marked done)."""
    if job.get("now"):
        job.setdefault("log", []).append(job["now"])
    job["now"] = text


def queue_video(job: dict) -> bool:
    """The bridge sends the finished video to Telegram by its link (Telegram downloads it from this server)."""
    if not bridge_ok():
        job["send_error"] = "unreachable: the bot bridge is not set up"
        return False
    jid = job["id"]
    webm = not str(job["out"]).endswith(".mp4")          # a 4K photo (and 3.6 a voice) go as a file
    job["sending"], job["queued_at"] = True, time.time()
    outbox.append({"method": "sendDocument" if webm else "sendVideo", "ack": f"sent:{jid}",
                   "params": {"chat_id": job.get("chat") or job["user"], "caption": caption_for(job)[:1000],
                              ("document" if webm else "video"): f"/dl/{jid}/{dl_sig(jid)}",
                              **({} if webm else {"supports_streaming": True}),
                              **({"reply_markup": {"keyboard": [[{"text": k} for k in RATE_KEYS], [{"text": ENH_KEY}]], "resize_keyboard": True,
                                                   "one_time_keyboard": True, "input_field_placeholder": "قلّي شنوّة نصلّح…"}}
                                 if str(job.get("kind", "")).startswith("lipsync") else {})}})
    return True


# 👀 2.23.1 the quick preview: the first seconds of a CPU video, finished with every layer, while the rest is drawn
PV_KEYS = {"✅ كمّل": "go", "🔁 فم أكبر": "bigger", "🔁 فم أصغر": "smaller", "⛔ وقّف": "stop"}
preview_of: dict = {}                                  # user -> the job whose preview they were sent last


def send_preview(job: dict, path: str):
    job["preview"] = path
    preview_of[job["user"]] = job["id"]
    if not bridge_ok():
        return
    outbox.append({"method": "sendVideo", "params": {
        "chat_id": job.get("chat") or job["user"], "video": f"/pv/{job['id']}/{guard.sign('pv', job['id'])}",
        "supports_streaming": True,
        "caption": "👀 معاينة: أول ثواني من الفيديو، بالطبقات الكل. الباقي قاعد يترسم.\n"
                   "عجبك؟ ✅ كمّل. الفم صغير ولا كبير؟ 🔁 يعاود من اللول بفم أكبر ولا أصغر. ⛔ وقّف.",
        "reply_markup": {"keyboard": [[{"text": "✅ كمّل"}, {"text": "⛔ وقّف"}], [{"text": "🔁 فم أكبر"}, {"text": "🔁 فم أصغر"}]],
                         "resize_keyboard": True, "one_time_keyboard": True}}})


@app.get("/pv/{jid}/{sig}")
def preview_file(jid: str, sig: str):
    j = jobs.get(jid)
    if not BOT_TOKEN or not j or not j.get("preview") or not guard.signed("pv", jid, sig) \
            or not Path(j["preview"]).exists():
        raise HTTPException(404, "no such preview")
    return FileResponse(j["preview"], media_type="video/mp4", filename="maaina.mp4")


def _prefs_file() -> Path:
    import lipsync_agent as agent
    d = Path(agent.memory().folder) / "global"
    d.mkdir(parents=True, exist_ok=True)
    return d / "prefs.json"


def mouth_pref(uid: int):
    """2.25: the mouth size he chose last time (🔁 bigger / smaller, then ✅ keep going): every new video starts from it."""
    try:
        return json.loads(_prefs_file().read_text()).get(str(uid), {}).get("weight")
    except Exception:  # noqa: BLE001
        return None


def set_mouth_pref(uid: int, w: float):
    try:
        f = _prefs_file()
        d = json.loads(f.read_text()) if f.exists() else {}
        d.setdefault(str(uid), {})["weight"] = round(float(w), 2)
        tmp = f.with_suffix(".part")
        tmp.write_text(json.dumps(d))
        os.replace(tmp, f)
        import contractors
        import lipsync_agent as agent
        contractors.log_event(agent.memory(), "🧠", f"تعلّم فتحة الفم اللي تحبها ({w:.2f}) من زرّ المعاينة")
    except Exception as e:  # noqa: BLE001
        print("[prefs]", str(e)[:120], flush=True)


def preview_answer(uid: int, cid: int, text: str, acts: list) -> bool:
    """The owner's word on a preview: carry on, stop, or start again with a bigger or smaller mouth."""
    what = PV_KEYS.get(text)
    j = jobs.get(preview_of.get(uid, ""))
    if not what or not j:
        return False
    if j["state"] not in ("queued", "working"):
        say(acts, cid, "الفيديو هذا كمل ولا تبطّل قبل.", {"remove_keyboard": True})
        return True
    if what == "go":
        w0 = float(j.get("weight") or mouth_pref(uid) or 1.5)
        learned = j.get("weight") is not None and abs(w0 - float(mouth_pref(uid) or 1.5)) > 0.01
        if learned:
            set_mouth_pref(uid, w0)
        say(acts, cid, "👍 باهي، يكمل. نبعثهولك كي يوفى."
            + ("\n🧠 تعلّمت فتحة الفم هاذي: الفيديوات الجاية يبداو منها." if learned else ""), {"remove_keyboard": True})
        return True
    j["cancel"] = True
    if what == "stop":
        say(acts, cid, "⛔ وقّفتو. ابعث فيديو وصوت جديد وقت ما تحب.", {"remove_keyboard": True})
        return True
    d = Path(j["dir"])
    w = float(j.get("weight") or mouth_pref(uid) or 1.5) + (0.35 if what == "bigger" else -0.35)
    w = max(0.8, min(2.4, w))
    try:
        jid = create_job(uid, (d / "video.in").read_bytes(), (d / "voice.in").read_bytes(), tg=True,
                         caption=j.get("caption", ""), chat=cid, kind="lipsync")
        jobs[jid]["weight"] = w
        say(acts, cid, f"🔁 وقّفت اللي قبل ونعاود من اللول بفم {'أكبر' if what == 'bigger' else 'أصغر'}. "
                       "المعاينة الجديدة تجيك بعد شويّة.", {"remove_keyboard": True})
    except Exception as e:  # noqa: BLE001
        say(acts, cid, "⚠️ ما نجّمتش نعاودو: " + str(e)[:80], {"remove_keyboard": True})
    return True


threading.Thread(target=worker, daemon=True).start()
if LIPSYNC and os.environ.get("HANDS_SCHOOL", "on").lower() != "off":
    threading.Thread(target=school_loop, daemon=True).start()
threading.Thread(target=prefetch, daemon=True).start()


def broke_before(commit) -> int:
    """9.9 is this the engineer's release that the server left by itself? → its number"""
    m = sys.modules.get("coder")
    return m.bad_release(commit) if m else 0


def take_update(back="") -> str:
    """6.12 The owner's tap: the last published commit is named by its number, all its files are brought and checked, then it is approved
    (updates.py), and app.py runs that one. '' when all is well, else what to tell. With an older app.py in the Space: as before.
    9.9 back: the number of the version that ran just before a release of the engineer's (coder_bot._return). He had approved it then; it is checked like a new one."""
    if not updates.pinned():
        return ""
    try:
        new = back or updates.latest()
        bad = not back and broke_before(new)
        if bad:
            return f"✋ النسخة الأخيرة فيها التصليحة {bad} اللي عملت غلطة، وعلى خاطرها رجع السرفار وحدو. اضغط «↩️ رجّع التصليحة {bad}» أول، ومبعد /update."
        want = updates.check(new)
        folder = None
        if os.environ.get("HF_TOKEN", "").strip():
            try:
                import lipsync_agent as agent
                folder = agent.memory().folder
            except Exception as e:  # noqa: BLE001
                print("[update] no private copy of the approval:", type(e).__name__, flush=True)
        updates.approve(new, want, folder)
        if folder:
            agent.memory().push([], "the server went back to the version before" if back else "the owner approved an update")
        return ""
    except Exception as e:  # noqa: BLE001
        print("[update] refused:", type(e).__name__, str(e)[:160], flush=True)
        return "⚠️ النسخة الجديدة ما تثبّتناش منها، ما بدّلنا شي: السرفار يكمّل بالنسخة متاعو. عاود جرّب بعد شويّة."


OLD_DOOR = ("🔐 حاجة وحدة تتعمل مرّة برك، باش التحديثات تولّي مضمونة: بدّل ملف app.py في الـ Space بالملف الجديد. "
            "الخطوات مكتوبين في SECURITY_DEPLOYMENT_GUIDE.md.")


def restart():
    """Runs the Space's app.py again from the start: it runs the one version that was approved (or pinned), each file checked."""
    import sys
    if (Path(__file__).resolve().parent / "app.py").exists():
        os.execv(sys.executable, [sys.executable, str(Path(__file__).resolve().parent / "app.py")])


NEWER = "🔄 حدّث السرفار"


@app.post("/owner/update")
def owner_update(request: Request, init_data: str = Form(...)):
    """5.8 the owner's tap in the app: the server takes the latest files and starts again"""
    if not is_owner(check_request(request, init_data)):
        raise HTTPException(403, "only the owner")
    if not server_idle():
        raise HTTPException(409, "a video is being made")
    why = take_update()
    if why:
        raise HTTPException(502, "the new version could not be checked, nothing was changed")
    threading.Timer(2, restart).start()
    return {"ok": True}


def news_loop():
    """5.8 when newer files are published, the owner is told once in the bot, with the button that takes them. The server never changes its own code alone."""
    told = ""
    while True:
        time.sleep(1500)
        try:
            new = updates.latest()
            _, at, files = updates.read(new)
            if updates.changed(files) and at != told and not broke_before(new):
                told = at
                for o in OWNER_IDS:
                    outbox.append({"method": "sendMessage", "params": {"chat_id": o, "text": f"🔄 فمّا نسخة جديدة للسرفار (رقمها {at[:10]}). اضغط الزرّ لوطى ويتحدّث وحدو (دقيقتين).",
                                                                       "reply_markup": {"keyboard": [[{"text": NEWER}]], "resize_keyboard": True, "one_time_keyboard": True}}})
        except Exception as e:  # noqa: BLE001
            print("[news]", type(e).__name__, flush=True)


if (Path(__file__).resolve().parent / "app.py").exists() and os.environ.get("NEWS", "on") != "off":
    threading.Thread(target=news_loop, daemon=True).start()


def server_idle() -> bool:
    """No video waiting or being made: the agent may watch films then."""
    p, d = sys.modules.get("painter"), sys.modules.get("makhrej_bot")        # 7.0 a drawing or its film counts too: /update waits for it. 10.0 the director's too
    return not any(j["state"] in ("queued", "working") for j in list(jobs.values())) and not (p and p.busy()) and not (d and d.busy())


def watch_idle() -> bool:
    """3.4.1: the films wait while the team talks too, so the agents' brains get the whole CPU and answer fast."""
    try:
        import contractors
        if contractors.busy():
            return False
    except Exception:  # noqa: BLE001
        pass
    m = sys.modules.get("mate")                          # 6.9 the owner's agent is looking something up: its browser gets the CPU
    if m and m.busy():
        return False
    return server_idle()


def start_watcher():
    """👀 the agent watches public-domain films when the server is free (AGENT_WATCH=0 turns it off)."""
    import light
    if not LIPSYNC or os.environ.get("AGENT_WATCH", "0" if light.LIGHT else "1") == "0":
        _watcher["state"] = "off (light)"
        return
    light.low()
    try:
        import watch_learn
        _watcher["t"] = watch_learn.Watcher(watch_idle)
        _watcher["t"].start()
        _watcher["state"] = "started"
    except Exception as e:  # noqa: BLE001
        _watcher["state"] = "failed: " + str(e)[:80]


threading.Thread(target=start_watcher, daemon=True).start()


def start_captions():
    """✍️ 3.5: the captions' open model gets ready in the background when the server is free."""
    try:
        import light
        light.low()
        import captions
        captions.warm(watch_idle)
    except Exception as e:  # noqa: BLE001
        print("captions: not started:", str(e)[:120], flush=True)


if os.environ.get("CAPTIONS_WARM", "1") != "0":
    threading.Thread(target=start_captions, daemon=True).start()


def start_sayers():
    """🗣️ 9.4: the ten voices are brought when the server is free, so that the first line doesn't wait for them."""
    try:
        import light
        light.low()
        import voices
        time.sleep(90)
        while not watch_idle():
            time.sleep(20)
        voices.warm()
    except Exception as e:  # noqa: BLE001
        print("voices: not started:", str(e)[:120], flush=True)


if os.environ.get("SAYERS_WARM", "1") != "0":
    threading.Thread(target=start_sayers, daemon=True).start()


def start_voice():
    """🎙️ 3.6: torch and the voice model get ready in the background when the server is free."""
    try:
        import light
        light.low()
        import voice
        voice.warm(watch_idle)
    except Exception as e:  # noqa: BLE001
        print("voice: not started:", str(e)[:120], flush=True)


if os.environ.get("VOICE_WARM", "1") != "0" and os.environ.get("VOICE", "on") != "off":
    threading.Thread(target=start_voice, daemon=True).start()


def tell(chat: int, text: str):
    """A message to the chat outside a request (the bridge sends it)."""
    outbox.append({"method": "sendMessage", "params": {"chat_id": chat, "text": text}})


def brain(chat: int):
    try:
        import watch_learn
        tell(chat, watch_learn.brain_text())
    except Exception as e:  # noqa: BLE001
        tell(chat, "⚠️ ما نجّمتش نقرا شنوّة تعلّم توّا: " + str(e)[:80])


# ---------------------------------------------------------------------------------------------------------------
# 🧠 every evening the bot shows its owner what the agent learned, with a picture and a copy of its database
# (brain_report.py). The owner is ALLOWED_USERS when set, else whoever last asked /brain or /report.
# ---------------------------------------------------------------------------------------------------------------
REPORT = os.environ.get("AGENT_REPORT", "on").strip().lower() != "off"
REPORT_HOUR = int(os.environ.get("REPORT_HOUR", "21"))
report_files: dict = {}                       # name -> path, served by /dl/r/{name}/{sig} for the bridge


def _schedule():
    import brain_report
    import lipsync_agent as agent
    return brain_report.Schedule(agent.memory().folder)


def report_owner(uid: int):
    try:
        if not OWNER_IDS and not PUBLIC:                 # 3.2: open to everyone, so nobody becomes owner by asking
            _schedule().set_owner(uid)
    except Exception as e:  # noqa: BLE001
        print("[report] owner not saved:", e, flush=True)


def report_chats():
    if OWNER_IDS:
        return sorted(OWNER_IDS)
    if PUBLIC:
        return []
    o = _schedule().owner()
    return [o] if isinstance(o, int) else []


def report_link(path: Path) -> str:
    name = path.name
    report_files[name] = str(path)
    return f"/dl/r/{name}/{guard.sign('report', name)}"


@app.api_route("/dl/r/{name}/{sig}", methods=["GET", "HEAD"])
def report_file(name: str, sig: str):
    p = report_files.get(name)
    if not BOT_TOKEN or not p or not guard.signed("report", name, sig) or not Path(p).exists():
        raise HTTPException(404, "no such file")
    return FileResponse(p, media_type={".png": "image/png", ".mp4": "video/mp4"}.get(Path(name).suffix, "application/zip"), filename=name)


def send_report(chat: int, asked: bool = False) -> bool:
    """Puts the report, its picture and the database copy in the outbox for the bridge."""
    try:
        import brain_report
        import lipsync_agent as agent
        import watch_learn
        db = agent.memory()
        w = watch_learn.watched(db)
        st = db.stats()
        v = sys.modules.get("vault")
        vs = v.state() if v and v.S["started"] else None
        stamp = brain_report.now().strftime("%Y-%m-%d")
        sch = _schedule()
        copy = asked or sch.copy_due(brain_report.folder_size(db.folder))
        import self_tune
        day_ago = time.time() - 86400
        changes = (self_tune.lines(self_tune.recent(db, since=day_ago, n=8)), self_tune.count(db, since=day_ago),
                   self_tune.count(db))
        more = ""
        try:
            import shelf
            more = "\n\n" + shelf.line()
        except Exception as e:  # noqa: BLE001
            print("[report] no library line:", type(e).__name__, flush=True)
        tell(chat, brain_report.text(w.summary(), w.log, st, vs, copy, changes) + more)
        png = brain_report.chart(w.log, brain_report.OUT / f"agent-{stamp}.png") if brain_report.OUT.mkdir(
            parents=True, exist_ok=True) is None else None
        outbox.append({"method": "sendDocument", "params": {"chat_id": chat, "document": report_link(Path(png)),
                                                            "caption": "📊 شنوّة تعلّم كل نهار، الجمعة هاذي"}})
        if not copy:
            return True
        with db.lock:
            parts, size = brain_report.db_zip(db.folder, stamp)
            sch.copied(brain_report.folder_size(db.folder))
        import chatdb
        acks = chatdb.brain(chat, stamp, parts)
        for i, p in enumerate(parts):
            cap = f"💾 الداتابيز متاع الـ agent · {stamp} · {size / 1e6:.1f} MB"
            if len(parts) > 1:
                cap += f" · جزء {i + 1} من {len(parts)}"
            outbox.append({"method": "sendDocument", "ack": acks[i], "params": {"chat_id": chat, "document": report_link(p),
                                                                                "caption": cap}})
        return True
    except Exception as e:  # noqa: BLE001
        print("[report] not sent:", e, flush=True)
        if asked:
            tell(chat, "⚠️ ما نجّمتش نعمل التقرير توّا: " + str(e)[:100])
        return False


# 💾 a copy of the database sent back to the bot is put in place again (owner only). A copy in several parts waits for all
# of them. Before anything is replaced, the server sends its own copy as it is now, so this can be taken back too.
db_in: dict = {}                              # uid -> {"stamp", "n", "parts": {i: bytes}, "names": deque, "t"}


def db_part(uid: int, doc: dict, caption: str):
    """Remembers which part is on its way; None when this file isn't a copy of the database."""
    import brain_report
    g = brain_report.COPY.fullmatch(doc.get("file_name") or "")
    if not g:
        return None
    n = re.search(r"من (\d+)", caption or "")
    one = g.group(2) is None
    w = db_in.get(uid)
    if not w or w["stamp"] != g.group(1) or one or time.time() - w["t"] > 3600:
        w = db_in[uid] = {"stamp": g.group(1), "n": 1 if one else 0, "parts": {}, "names": deque(), "t": time.time()}
    if n and not one:
        w["n"] = min(200, int(n.group(1)))
    w["names"].append(1 if one else int(g.group(2)))
    w["t"] = time.time()
    return w


def db_back(uid: int, cid: int, data: bytes, acts: list):
    w = db_in.get(uid)
    if not w or not w["names"]:
        return
    w["parts"][w["names"].popleft()] = data
    if not w["n"]:
        say(acts, cid, "💾 الجزء وصل. ابعث الأجزاء الأخرين بـ forward كيما هوما (بالكتابة اللي تحتهم).")
        return
    left = [i for i in range(1, w["n"] + 1) if i not in w["parts"]]
    if left:
        say(acts, cid, "💾 وصل. مازال الأجزاء: " + "، ".join(map(str, left)))
        return
    db_in.pop(uid, None)
    say(acts, cid, "💾 وصلت النسخة كاملة، نثبّتو فيها ونرجّعوها...")
    threading.Thread(target=db_put_back, args=(cid, b"".join(w["parts"][i] for i in sorted(w["parts"])), w["stamp"]), daemon=True).start()


def db_put_back(chat: int, data: bytes, stamp: str):
    try:
        import brain_report
        import lipsync_agent as agent
        import watch_learn
        try:
            files = brain_report.db_check(data)
        except Exception:  # noqa: BLE001
            tell(chat, "⚠️ الملف هذا موش نسخة صحيحة من الداتابيز. ما بدّلنا شي.")
            return
        while not server_idle():
            time.sleep(10)
        db = agent.memory()
        if db.index():                        # the server isn't empty: its own copy goes out first
            keep = report_files_dir() / f"before-{int(time.time())}"
            keep.mkdir(parents=True, exist_ok=True)
            with db.lock:
                parts, size = brain_report.db_zip(db.folder, brain_report.now().strftime("%Y-%m-%d"))
                parts = [Path(shutil.copy(p, keep / p.name)) for p in parts]
            for i, p in enumerate(parts):
                cap = f"💾 اللي كان في السرفار قبل الترجيع · {size / 1e6:.1f} MB" + (f" · جزء {i + 1} من {len(parts)}" if len(parts) > 1 else "")
                outbox.append({"method": "sendDocument", "params": {"chat_id": chat, "document": report_link(p), "caption": cap}})
        with db.lock:
            n = brain_report.db_restore(db.folder, files)
            db.faces.clear()
        watch_learn.forget()
        if "painter" in sys.modules:
            sys.modules["painter"].forget()
        if "makhrej" in sys.modules:
            sys.modules["makhrej"].forget()
        agent.db_push(list(db.index()), "database brought back from Telegram")
        tell(chat, f"✅ رجعت الداتا متاع {stamp}: {n} وجوه وكل اللي تعلّمو الـ agent.")
    except Exception as e:  # noqa: BLE001
        print("[report] not restored:", e, flush=True)
        tell(chat, "⚠️ ما نجّمتش نرجّع الداتا: " + str(e)[:100])


def report_files_dir() -> Path:
    import brain_report
    return brain_report.OUT


def reporter():
    """Every 10 minutes: once a day after REPORT_HOUR (Tunis time), the report goes to the owner."""
    time.sleep(180)
    while True:
        try:
            import brain_report  # noqa: F401
            import lipsync_agent as agent
            sch = _schedule()
            chats = report_chats()
            if chats and bridge_ok() and sch.due(REPORT_HOUR):
                if all(send_report(c) for c in chats):
                    sch.done()
                    agent.db_push([], "daily report sent")
        except Exception as e:  # noqa: BLE001
            print("[report] loop:", e, flush=True)
        time.sleep(600)


if REPORT and LIPSYNC:
    threading.Thread(target=reporter, daemon=True).start()


# ---------------------------------------------------------------------------------------------------------------
# 🗄️ 8.1 the person's own chat is the database (chatdb.py): the app sends its projects and files, the bridge puts them in the chat and brings them back
# ---------------------------------------------------------------------------------------------------------------
def chat_send(uid: int, act: dict, key: str):
    """An action for the bridge; a file of ours becomes its signed address"""
    p = act.get("params") or {}
    if isinstance(p.get("document"), Path):
        p["document"] = report_link(p["document"])
    if isinstance((p.get("media") or {}).get("media"), Path):
        p["media"]["media"] = report_link(p["media"]["media"])
    if key:
        for a in [a for a in list(outbox) if a.get("ack") and a["ack"] == act.get("ack")]:      # the same thing asked twice goes once
            try:
                outbox.remove(a)
            except ValueError:
                pass
    outbox.append(act)
    poke()


_poked = [0.0]


def poke():
    """The new bridge comes at once when it is called; else it comes by itself every minute"""
    import chatdb
    at = chatdb.bridge["at"]
    if not at or chatdb.bridge["v"] >= 4 or time.time() - _poked[0] < 6:            # 9.9.1 bridge 4 stands here already (hook_outbox)
        return
    _poked[0] = time.time()

    def go():
        time.sleep(1.5)
        try:
            import httpx
            r = httpx.post(at + "/poke", headers={"x-hook-key": hook_key()}, timeout=20)
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}")
            _poked[0] = 0.0
        except Exception as e:  # noqa: BLE001
            _poked[0] = time.time() + 600            # it can't be reached from here: every minute then. 9.9.1 its address stays: the quick painter was forgotten with it
            print("[chatdb] the bridge isn't reached from here:", type(e).__name__, flush=True)
    threading.Thread(target=go, daemon=True).start()


def bridge_said(request: Request):
    """What the bridge says of itself on every call (its key was checked): its version and its own address"""
    import chatdb
    v = request.headers.get("x-bridge", "1")
    chatdb.bridge["v"], chatdb.bridge["heard"] = int(v) if re.fullmatch(r"\d{1,2}", v) else 1, time.time()
    at = request.headers.get("x-bridge-at", "")
    if re.fullmatch(r"https://[a-z0-9.-]{3,120}\.workers\.dev", at):
        chatdb.bridge["at"], chatdb.bridge["ai"] = at, request.headers.get("x-bridge-ai") == "1"
    elif chatdb.bridge["v"] >= 4:                    # 9.9.1 it comes for the questions itself: its address isn't needed
        chatdb.bridge["ai"] = request.headers.get("x-bridge-ai") == "1"


def chat_person(request: Request, init_data: str) -> int:
    uid = check_request(request, init_data)
    if uid < 0:
        raise HTTPException(403, "open the app from the bot")
    return uid


def _brain_home():
    """The private copy on Hugging Face couldn't be read and this disk is empty: what the agent learned comes back from the owner's chat"""
    time.sleep(90)
    try:
        import chatdb
        import lipsync_agent as agent
        db = agent.memory()
        if db.pulled or db.index() or not report_chats():
            return
        data = chatdb.brain_back(report_chats()[0])
        if data and not db.index():
            db_put_back(report_chats()[0], data, "")
    except Exception as e:  # noqa: BLE001
        print("[chatdb] the learned data wasn't brought back:", type(e).__name__, flush=True)


@app.post("/db/open")
async def db_open(request: Request, init_data: str = Form(...), index: str = Form("")):
    """The phone shows the index that it keeps in the person's own Telegram; what is new in it is learned, and the whole list is given back"""
    import chatdb
    from starlette.concurrency import run_in_threadpool
    uid = chat_person(request, init_data)

    def go():
        d = chatdb.unseal(uid, index) if index else None
        if d:
            chatdb.merge(uid, d)
        elif not chatdb.index(uid)["items"]:
            chatdb.look(uid)
        return {"on": bridge_ok(), "reads": chatdb.bridge["v"] >= 2, "n": chatdb.index(uid)["n"], "items": chatdb.view(uid), "index": chatdb.seal(uid),
                "bad": next((p["bad"] for p in chatdb.index(uid)["packs"].values() if p.get("bad")), "")}
    return JSONResponse(await run_in_threadpool(go), headers={"Cache-Control": "no-store"})


@app.post("/db/put")
async def db_put(request: Request, init_data: str = Form(...), id: str = Form(...), kind: str = Form(...), name: str = Form(""), i: int = Form(0), n: int = Form(1),
                 sha: str = Form(...), about: str = Form("{}"), last: int = Form(0), file: UploadFile = File(...)):
    import chatdb
    from starlette.concurrency import run_in_threadpool
    uid = chat_person(request, init_data)
    if not bridge_ok():
        raise HTTPException(503, "the bot's bridge is away")
    if kind not in ("p", "m"):                           # 10.7 "w" is what the server itself keeps (filmbase.py)
        raise HTTPException(400, "bad piece")
    data = await file.read(chatdb.PIECE + 4097)
    try:
        r = await run_in_threadpool(lambda: chatdb.put(uid, id, kind, name, i, n, sha, data, json.loads(about[:9000]), is_owner(uid)))
    except OverflowError as e:
        raise HTTPException(429, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e)[:60])
    if last:
        chatdb.go(uid)
    return r


@app.get("/db/get/{iid}/{i}")
def db_get(iid: str, i: int, request: Request, x_init_data: str = Header("")):
    """One piece of one thing, from the person's chat. 202: the bridge is bringing it, ask again; 409: the person forwards that file to the bot"""
    import chatdb
    data, why = chatdb.piece(chat_person(request, x_init_data), iid, i)
    if data is not None:
        return Response(data, media_type="application/octet-stream", headers={"Cache-Control": "no-store"})
    if why == "none":
        raise HTTPException(404, "not in the chat")
    return JSONResponse({"wait": True} if why == "wait" else why, status_code=202 if why == "wait" else 409)


@app.post("/db/gone")
def db_gone(request: Request, init_data: str = Form(...), ids: str = Form(...)):
    import chatdb
    try:
        l = json.loads(ids[:20000])
    except ValueError:
        l = []
    return {"n": chatdb.forget(chat_person(request, init_data), l if isinstance(l, list) else [])}


@app.post("/hook/db")
async def hook_db(request: Request, ack: str, ok: int = 1, x_hook_key: str = Header("")):
    """A file of the chat that this server asked for, brought by the bridge"""
    check_hook(x_hook_key)
    bridge_said(request)
    import chatdb
    from starlette.concurrency import run_in_threadpool
    m = re.fullmatch(r"(dbpack|dbindex):(\d{1,20}):([0-9a-fx]{1,16})", ack)
    if not m:
        return {"ok": False}
    uid, data = int(m[2]), await request.body() if ok else b""
    if m[1] == "dbindex":
        return {"ok": await run_in_threadpool(chatdb.index_back, uid, data)}
    n = await run_in_threadpool(chatdb.arrived, uid, data, request.headers.get("x-file-id", "")[:300]) if data else 0
    if not n:
        chatdb.not_brought(uid, m[3])
    return {"ok": bool(n)}


# ---------------------------------------------------------------------------------------------------------------
# 📚 4.5 the library that grows and is kept in Telegram (shelf.py)
# ---------------------------------------------------------------------------------------------------------------
lib_wait: dict = {}                            # owner -> when /library was asked: the next file goes in the library
lib_name: dict = {}                            # owner -> the name written with the file on its way
LIB = re.compile(r"مكتب[ةه]|/library|library", re.I)


def lib_gem(parts, n):
    import agents_team
    return agents_team._gemini(parts, n, fast=True, wait=30)


def lib_media(m: dict):
    f = m.get("audio") or m.get("voice") or m.get("video") or m.get("video_note") or m.get("document") or (m.get("photo") or [None])[-1]
    return f if f and (f.get("file_size") or 0) <= MAX_IN else None


def lib_message(uid: int, cid: int, m: dict, text: str, acts: list) -> bool:
    """A file for the library: said in its caption, or sent just after /library; or one of our packs coming back."""
    import shelf
    cap = m.get("caption") or ""
    f = m.get("audio") or m.get("voice") or m.get("video") or m.get("video_note") or m.get("document") or m.get("photo")
    if not f:
        return False
    ours = shelf.COPY.fullmatch((m.get("document") or {}).get("file_name") or "")
    if not (ours or LIB.search(cap) or time.time() - lib_wait.get(uid, 0) < 900):
        return False
    if not ours and re.match(r"agent-db-", (m.get("document") or {}).get("file_name") or ""):
        return False
    if not lib_media(m):
        say(acts, cid, "⚠️ الملف أكبر من 15 MB. ابعث واحد أصغر.")
        return True
    if not LIB.search(cap):
        lib_wait[uid] = time.time()             # several files one after the other
    x = m.get("audio") or m.get("document") or {}
    lib_name[uid] = " ".join(re.sub(r"(زيد\S*|حط\S*|في|لل?)?\s*(ال|لل)?(مكتب[ةه]|/?library)\s*[:：]?", " ", cap, flags=re.I).split())[:40] or (x.get("title") or re.sub(r"\.\w+$", "", x.get("file_name") or ""))[:40]
    return True


def lib_file(chat: int, data: bytes, name: str):
    try:
        import shelf
        if data[:4] == b"PK\x03\x04":
            n = shelf.restore(data)
            tell(chat, f"✅ رجعو {n} حاجة للمكتبة." if n else "👌 اللي في الملف هذا الكل موجود في المكتبة.")
            return
        _, x, new = shelf.add(data, name, "me", lib_gem if GEMINI_KEY else None)
        tell(chat, (f"✅ «{x['name']}» دخل للمكتبة. تلقاه في التطبيق: المكتبة ← الجديد." if new else f"👌 «{x['name']}» موجود من قبل في المكتبة."))
    except Exception as e:  # noqa: BLE001
        print("[library] file:", type(e).__name__, str(e)[:120], flush=True)
        tell(chat, "⚠️ ما نجّمناش نزيدوه. ابعث صوت (mp3)، تصويرة ولا فيديو.")


def lib_status(chat: int, text: str):
    import shelf
    try:
        w = text.split(None, 1)[1].strip() if len(text.split(None, 1)) > 1 else ""
        if w in ("وقف", "وقّف", "stop"):
            shelf.change(lambda d: d["tg"].__setitem__("off", True))
            return tell(chat, "⏸️ وقّفنا تبعيث المكتبة هوني. ترجّعها بـ: /library كمل")
        if w in ("كمل", "كمّل", "go"):
            shelf.change(lambda d: d["tg"].__setitem__("off", False))
            return tell(chat, "▶️ باهي، نكمّلو نبعثو المكتبة.")
        tell(chat, shelf.line() + "\n\n📥 ابعثلي توّا صوت، تصويرة ولا فيديو، ونحطّوه في المكتبة متاعك."
                                  "\n↩️ باش ترجّع حاجة ضاعت: اعمل forward لملف المكتبة هوني.\n⏸️ باش ما عادش نبعثو الملفات: /library وقف")
    except Exception as e:  # noqa: BLE001
        print("[library] status:", type(e).__name__, flush=True)
        tell(chat, "⚠️ المكتبة ما جاوبتش. عاود بعد شويّة.")


def lib_send(path: Path, caption: str, key: str):
    for c in report_chats()[:1]:
        outbox.append({"method": "sendDocument", "ack": "lib:" + key, "params": {"chat_id": c, "document": report_link(path), "caption": caption[:900], "disable_notification": True}})


if os.environ.get("LIBRARY", "on") != "off" and LIPSYNC:
    def _lib_loop():
        import shelf
        shelf.loop(watch_idle, lambda: bool(BOT_TOKEN and bridge_ok() and report_chats()), lib_send, lib_gem if GEMINI_KEY else None)
    threading.Thread(target=_lib_loop, daemon=True).start()


@app.get("/library")
def library(request: Request, x_init_data: str = Header("")):
    import shelf
    return shelf.listing(is_owner(check_request(request, x_init_data)), lambda i: guard.sign("lib", i))


@app.get("/library/f/{name}/{sig}")
def library_file(name: str, sig: str):
    import shelf
    i, _, ext = name.partition(".")
    if not BOT_TOKEN or not shelf.ID.fullmatch(i) or ext not in shelf.KINDS or not guard.signed("lib", i, sig) or i not in shelf.read()["items"]:
        raise HTTPException(404, "no such file")
    p = shelf.local(i, ext)
    if not p:
        raise HTTPException(404, "no such file")
    return FileResponse(p, media_type=shelf.KINDS[ext], headers={"Cache-Control": "private, max-age=604800"})


@app.post("/library/add")
async def library_add(request: Request, init_data: str = Form(...), file: UploadFile = File(...), name: str = Form(""), found: str = Form("")):
    """The owner's own file, or («found») what a search brought for his video, with its author and licence."""
    import shelf
    from starlette.concurrency import run_in_threadpool
    if not is_owner(check_request(request, init_data)):
        raise HTTPException(403, "the owner adds")
    data = await file.read(shelf.MOST + 1)
    if len(data) > shelf.MOST:
        raise HTTPException(413, "too big")
    try:
        about = json.loads(found) if found else {}
        more = {"author": about.get("by"), "license": about.get("license"), "page": about.get("page"), "src": about.get("id"), "tags": about.get("tags")} if about else {}
        i, x, new = await run_in_threadpool(lambda: shelf.add(data, name[:60], "found" if about else "me", lib_gem if GEMINI_KEY else None, **more))
    except Exception:  # noqa: BLE001
        raise HTTPException(415, "not a sound, photo or video")
    return {"id": i, "name": x["name"], "new": new}


@app.post("/library/do")
async def library_do(request: Request, init_data: str = Form(...), what: str = Form(...), a: str = Form(""), b: str = Form("")):
    """The owner's: delete an item or a skill, keep a taught skill, note what was looked for and not found."""
    import shelf
    from starlette.concurrency import run_in_threadpool
    if not is_owner(check_request(request, init_data)):
        return {"ok": False}
    f = {"del": lambda: shelf.remove(a[:20]), "skill": lambda: bool(shelf.skill(a, b)), "wish": lambda: shelf.wish(a[:80], b[:60]) is None,
         "look": lambda: shelf.looked(a[:80], b[:60]) is None, "watch": lambda: shelf.looked(a[:80], b[:60], "video") is None}.get(what)
    if not f:
        raise HTTPException(422, "what?")
    return {"ok": bool(await run_in_threadpool(f))}


# ---------------------------------------------------------------------------------------------------------------
# 🧠🤖🏗️ 2.22: the open agent (an open model on this server, no key) sets itself up when the server is free; the two
# agents talk over his words and every video (agents_team.py) and meet once a day as contractors (contractors.py).
# ---------------------------------------------------------------------------------------------------------------
def team_meeting(chat: int, asked: bool = False):
    try:
        import light
        light.low()
        import contractors
        import lipsync_agent as agent
        if asked:
            while not server_idle():
                time.sleep(15)
        talk, props = contractors.meeting(agent.memory(), step=(lambda t: tell(chat, t)) if asked else None)
        done = contractors.auto(agent.memory(), props, team_video_fix(chat))
        props = props if asked else [p for p in props if p["state"] in ("auto", "waiting")]
        for t in done:
            print("[team] did:", t[:160], flush=True)
        if asked or props:              # 3.3: a meeting of their own says nothing in the chat unless it has a proposal
            outbox.append({"method": "sendMessage", "params": {"chat_id": chat, "text": contractors.message(talk, props)[:3900],
                                                               "reply_markup": contractors.keyboard(props)}})
        agent.db_push([], "contractors met")
    except Exception as e:  # noqa: BLE001
        print("[team] meeting:", str(e)[:160], flush=True)
        if asked:
            tell(chat, "⚠️ المقاولين ما تلاقاوش توّا: " + str(e)[:100])


def team_loop():
    time.sleep(300)
    while True:
        try:
            import contractors
            import lipsync_agent as agent
            chats = report_chats()
            if chats and server_idle() and contractors.due(agent.memory()):
                team_meeting(chats[0])          # one meeting (the talk is the same for everyone who reads it)
        except Exception as e:  # noqa: BLE001
            print("[team] loop:", str(e)[:120], flush=True)
        time.sleep(900)


if LIPSYNC:
    try:
        import open_agent
        open_agent.start(server_idle)
        import director_agent
        director_agent.start(server_idle)
    except Exception as e:  # noqa: BLE001
        print("[team] open agent not started:", str(e)[:120], flush=True)
    threading.Thread(target=team_loop, daemon=True).start()


def learn_job_video(src: Path, jid: str):
    """2.21.2: the video of every lip sync job teaches the agent too (his face, and his own voice with his own mouth
    where the video has them), in the background once no video is being made."""
    try:
        d = Path(tempfile.mkdtemp(prefix="learnjob_"))
        f = d / "in.mp4"
        shutil.copy(src, f)
    except Exception:  # noqa: BLE001
        return

    def go():
        try:
            import light
            light.low()
            import watch_learn
            while not server_idle():
                time.sleep(15)
            watch_learn.learn_own(str(f), jid, kind="job")
        except Exception as e:  # noqa: BLE001
            print("learn from job video failed:", str(e)[:160], flush=True)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    threading.Thread(target=go, daemon=True).start()


def learn_video(chat: int, data: bytes):
    """The owner's video sent with «تعلّم»: the agent learns from it when no video is being made."""
    try:
        import light
        light.low()
        import watch_learn
        d = Path(tempfile.mkdtemp(prefix="learn_"))
        f = d / "in.mp4"
        f.write_bytes(data)
        while not server_idle():
            time.sleep(10)
        r = watch_learn.learn_own(str(f), "own" + secrets.token_hex(4))
        try:                                                 # 👐 his gestures too, as numbers
            with _hands_school:
                new, gap = motion().watch(str(f), most=40)
                if new:
                    mem = motion().load(motion_file())
                    motion().add_gestures(mem, new)
                    if gap:
                        mem["knobs"]["gap"] = gap
                    motion().save(mem, motion_file())
                    import lipsync_agent as agent
                    agent.db_push([], "gestures from a video")
                    tell(chat, f"👐 تعلّمت زادة {len(new)} حركات يدين من الفيديو.")
        except Exception as e:  # noqa: BLE001
            print("[hands] not learned:", str(e)[:200], flush=True)
        shutil.rmtree(d, ignore_errors=True)
        if not r.get("ok"):
            tell(chat, "⚠️ الفيديو ما فيهش صوت، ما نجّمتش نتعلّم منو.")
        elif r["speech_s"] < 1:
            tell(chat, "🧠 قريت الفيديو، أما الصوت ما يمشيش مع الفم اللي في الفيديو (يمكن صوت من برّا ولا موسيقى)."
                       + ("\nخزّنت صور الوجه برك." if r["face"] else ""))
        else:
            sec = lambda v: f"{v:.0f} " + ("ثواني" if 3 <= round(v) <= 10 else "ثانية")
            tell(chat, f"🧠 تعلّمت من الفيديو متاعك: {sec(r['speech_s'])} كلام من {sec(r['dur'])}."
                       + ("\nوجهك في الداتا: " + str(r["frames"]) + " صورة فم." if r["face"] else "")
                       + "\n/brain باش تشوف شنوّة تعلّم الكل.")
    except Exception as e:  # noqa: BLE001
        tell(chat, "⚠️ ما نجّمتش نتعلّم من الفيديو: " + str(e)[:100])
threading.Thread(target=lipsync_prefetch, daemon=True).start()


def sweep():
    now = time.time()
    for jid, j in list(jobs.items()):
        if j["state"] in ("done", "failed") and now - j.get("finished", now) > KEEP_S:
            shutil.rmtree(j["dir"], ignore_errors=True)
            jobs.pop(jid, None)


def drop(jid: str) -> None:
    """The files of one job, off this disk now; unless a fix that is still being made reads them (sweep comes back)."""
    j = jobs.get(jid)
    if j and j["state"] in ("done", "failed") and not any(o.get("parent_dir") == j["dir"] and o["state"] in ("queued", "working") for o in list(jobs.values())):
        shutil.rmtree(j["dir"], ignore_errors=True)
        jobs.pop(jid, None)


def tidy(now=None) -> int:
    """6.12 What people sent goes by itself, whether somebody comes or not: every five minutes (tidy_loop). Finished work after six hours, what
    was deleted by its person at once, folders that a restart left behind after six hours, another person's avatar after a week without use.
    The owner's own avatar and kept videos are in the owner's private dataset: not touched here."""
    now, n = now or time.time(), 0
    sweep()
    for jid, j in list(jobs.items()):
        if j.get("gone"):
            drop(jid)
    mine = {Path(j["dir"]).name for j in list(jobs.values())}

    def last(d: Path) -> float:
        try:
            return max([d.stat().st_mtime] + [f.stat().st_mtime for f in d.iterdir()])
        except OSError:
            return now
    for d, most in [(d, KEEP_S) for d in WORK.iterdir() if re.fullmatch(r"[A-Za-z0-9_-]{16}", d.name) and d.name not in mine] + \
                   [(d, 7 * 86400) for d in ((WORK / "avatars").iterdir() if (WORK / "avatars").exists() else [])]:
        if d.is_dir() and not d.is_symlink() and now - last(d) > most:
            shutil.rmtree(d, ignore_errors=True)
            n += 1
    for t, age in ((recent, 3600), (made, 86400)):
        guard.forget(t, age)
    studio = sys.modules.get("studio")
    if studio:
        guard.forget(studio.used, 86400)
    for t, age, when in ((pending, KEEP_S, lambda v: v["t"]), (copies, KEEP_S, lambda v: v[1]), (wanted, 900, lambda v: v), (place_of, 86400, lambda v: v[1])):
        for k, v in list(t.items()):
            if now - when(v) > age:
                t.pop(k, None)
    return n


def tidy_loop():
    while True:
        time.sleep(300)
        try:
            tidy()
        except Exception as e:  # noqa: BLE001
            print("[tidy]", type(e).__name__, str(e)[:120], flush=True)


threading.Thread(target=tidy_loop, daemon=True).start()


def own(jid: str, uid: int) -> dict:
    j = jobs.get(jid)
    if not j or j["user"] != uid:
        raise HTTPException(404, "no such video")
    return j


@app.post("/render")
async def render_start(request: Request, init_data: str = Form(...), photo: UploadFile = File(...),
                       voice: UploadFile = File(...), seed: int = Form(1), head: Optional[float] = Form(None),
                       tg: int = Form(0), caption: str = Form(""), consent: int = Form(0), myvoice: int = Form(0)):
    uid = check_request(request, init_data)
    need_consent(uid, consent)
    if not engine_ok():
        raise HTTPException(503, "the video engine is off on this server")
    sweep()
    why = limit_reason(uid)
    if why:
        raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
    img = await photo.read(MAX_IN + 1)
    aud = await voice.read(MAX_IN + 1)
    if len(img) > MAX_IN or len(aud) > MAX_IN:
        raise HTTPException(413, "file over 15 MB")
    if not (img[:3] == b"\xff\xd8\xff" or img[:8] == b"\x89PNG\r\n\x1a\n" or (img[:4] == b"RIFF" and img[8:12] == b"WEBP")):
        raise HTTPException(415, "the photo must be jpg, png or webp")
    jid = await run_in_threadpool(create_job, uid, img, aud, seed=seed, head=head, tg=bool(tg) and uid > 0, caption=caption)
    want_my_voice(jid, uid, myvoice)
    return {"id": jid}


def is_video(b: bytes) -> bool:
    return b[4:8] == b"ftyp" or b[:4] == b"\x1aE\xdf\xa3"   # mp4 / mov / 3gp, or webm / mkv


def lipsync_talk(uid: int, cid: int, text: Optional[str], audio: Optional[bytes], acts: list) -> bool:
    """The owner talks about the last «يحكي فيديو»: a rating, or what to fix (in Darija, written or spoken).
    True when the message was about it."""
    lj = jobs.get(last_lipsync.get(uid, ""))
    if not lj or lj["state"] != "done" or time.time() - lj.get("finished", 0) > 3 * 3600:
        return False
    import lipsync_agent as agent
    if text in RATE_KEYS:
        agent.rate(lj["id"], RATE_KEYS[text])
        say(acts, cid, "🙏 يعطيك الصحة، نتعلّم منها." if RATE_KEYS[text] >= 8 else
            "🙏 فهمت. قلّي شنوّة بالضبط موش عاجبك ونصلّحو: الفم يتأخّر ولا يسبق، مضبّب، ولا جزء معيّن (اللول، النص، اللخر)؟",
            {"remove_keyboard": True})
        return True
    info = agent.job_info(str(Path(lj["dir"]) / "agent")) or {}
    u = agent.understand(text, audio, "audio/ogg", float(info.get("dur") or media_seconds(Path(lj["dir"]) / "out.mp4") or 10),
                         info.get("engine", "gpu"))
    if u.get("rating"):
        agent.rate(lj["id"], u["rating"])
    talk = ""
    if u.get("talk"):
        import agents_team
        talk = agents_team.talk_text(u["talk"]) + "\n\n"
    if not u["actions"]:
        if text is not None and not u.get("rating") and not audio and len(text) < 3:
            return False
        say(acts, cid, talk + "🤖 " + u["reply"])
        return True
    why = limit_reason(uid)
    if why:
        say(acts, cid, "⏳ عندك فيديوات يتعملو توّا. استنّى يكملو ومبعد قلّي.")
        return True
    jid = create_fix_job(uid, cid, lj, u["actions"], text or "(رسالة صوتية)")
    jobs[jid]["status_wait"] = True
    jobs[jid]["team_talk"] = u.get("talk") or []
    shown[jid] = progress_text(jobs[jid])
    say(acts, cid, talk + "🤖 " + u["reply"])
    say(acts, cid, shown[jid], watch_button(jid), ack=f"status:{jid}")
    return True


def create_fix_job(uid: int, cid: int, parent: dict, acts_: list, said: str) -> str:
    jid = secrets.token_urlsafe(12)
    d = WORK / jid
    d.mkdir()
    now = time.time()
    register(jid, {"user": uid, "state": "queued", "progress": 0.0, "dir": str(d), "created": now, "seed": 1, "head": None,
                 "tg": True, "caption": "✅ 👄 يحكي فيديو · 🔧 نسخة مصلّحة · تصويرة تحيا", "chat": cid, "status_msg": None,
                 "id": jid, "kind": "lipsync_fix", "parent": parent["id"], "parent_dir": parent["dir"], "acts": acts_,
                 "said": said[:300], "log": ["💬 وصل كلامك"]})
    parent["finished"] = now + 3 * 3600            # keep the video it fixes as long as the fix needs it
    todo.put(jid)
    return jid


def kept_job(jid: str):
    """2.23: a video made before the server restarted: its stages and video come back from the kept copy."""
    try:
        import vault
        import zipfile
        uid, meta = vault.find(jid)
        if uid is None or not meta.get("stages"):
            return None
        base = vault.CACHE / str(uid) / jid / "seen"
        if not (base / "stages" / "stages.json").exists():
            z = vault.local(uid, jid, "stages.zip")
            if not z:
                return None
            with zipfile.ZipFile(z) as zf:
                for n in zf.namelist():           # only the page's own files, never a path out of the folder
                    if re.fullmatch(r"(stages\.json|[a-z0-9_]{1,40}\.jpg)", n):
                        (base / "stages").mkdir(parents=True, exist_ok=True)
                        (base / "stages" / n).write_bytes(zf.read(n))
        out = vault.local(uid, jid, meta.get("file") or "out.mp4")
        return {"id": jid, "user": uid, "dir": str(base), "state": "done", "progress": 1.0, "now": None,
                "error": None, "out": str(out) if out else None, "review": {"score": meta.get("score")}}
    except Exception as e:  # noqa: BLE001
        print("[watch] kept job:", str(e)[:160], flush=True)
        return None


GONE_PAGE = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>تصويرة تحيا</title></head>
<body style="font-family:sans-serif;background:#111;color:#eee;padding:28px;line-height:1.7">
<h2>📂 المراحل متاع الفيديو هذا ما عادش موجودين</h2>
<p>الفيديو تعمل قبل ما السرفار يتجدّد، والمراحل متاعو ما تحفظوش وقتها.</p>
<p>الفيديو روحو مازال في الشات مع Rabyebot. الفيديوات الجديدة المراحل متاعهم يقعدو حتى بعد التجديد.</p>
</body></html>"""


ENDED_PAGE = GONE_PAGE.replace("المراحل متاع الفيديو هذا ما عادش موجودين", "الرابط هذا وفى").replace("الفيديو تعمل قبل ما السرفار يتجدّد، والمراحل متاعو ما تحفظوش وقتها.", "كل رابط يعيش أسبوع بالكثير، باش ما يقعدش محلول ديما.").replace(
    "الفيديو روحو مازال في الشات مع Rabyebot. الفيديوات الجديدة المراحل متاعهم يقعدو حتى بعد التجديد.", "حلّ التطبيق، «خدماتي»: الفيديو متاعك تلقاه غادي. وتلقاه في الشات مع Rabyebot زادة.")


def watched(jid: str, sig: str) -> dict:
    """The video of a watch link that is whole and still in its time."""
    j = (jobs.get(jid) or kept_job(jid)) if BOT_TOKEN and guard.signed("watch", jid, sig) else None
    if not j:
        raise HTTPException(404, "no such video")
    return j


@app.get("/watch/{jid}/{sig}")
def watch_page(jid: str, sig: str):
    nonce = secrets.token_urlsafe(18)
    if not BOT_TOKEN or not guard.signed("watch", jid, sig):
        return HTMLResponse(ENDED_PAGE, status_code=404, headers=guard.page_rules(nonce))
    if jid not in jobs and not kept_job(jid):
        return HTMLResponse(GONE_PAGE, status_code=404, headers=guard.page_rules(nonce))
    return HTMLResponse((Path(__file__).parent / "watch.html").read_text(encoding="utf-8").replace("<script>", f'<script nonce="{nonce}">', 1), headers=guard.page_rules(nonce))


@app.get("/watch/{jid}/{sig}/stages.json")
def watch_stages(jid: str, sig: str):
    j = watched(jid, sig)
    try:
        st = json.loads((Path(j["dir"]) / "stages" / "stages.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        st = {"items": [], "timeline": {}}
    st.update(state=j["state"], progress=round(j.get("progress", 0.0), 3), now=j.get("now"), error=j.get("error"),
              video=j["state"] == "done", score=(j.get("review") or {}).get("score"),
              title=JOB_TITLE.get(j.get("kind", ""), "🎬 فيديو"), tg=bool(j.get("tg")))   # 3.8.1: the page names its own job
    try:          # 2.28: the frames drawn so far (the page plays them as they come)
        st["live"] = json.loads((Path(j["dir"]) / "stages" / "live" / "state.json").read_text())
    except Exception:  # noqa: BLE001
        pass
    return JSONResponse(st, headers={"Cache-Control": "no-store"})


@app.get("/watch/{jid}/{sig}/live/{k}.jpg")
def watch_live(jid: str, sig: str, k: int):
    j = watched(jid, sig)
    if not 0 <= k < 100000:
        raise HTTPException(404, "no such picture")
    f = Path(j["dir"]) / "stages" / "live" / f"{k:05d}.jpg"
    if not f.exists():
        raise HTTPException(404, "no such picture")
    return FileResponse(f, media_type="image/jpeg", headers={"Cache-Control": "max-age=86400"})


@app.get("/watch/{jid}/{sig}/img/{name}")
def watch_img(jid: str, sig: str, name: str):
    j = watched(jid, sig)
    if not re.fullmatch(r"[a-z0-9_]{1,40}\.jpg", name):
        raise HTTPException(404, "no such picture")
    f = Path(j["dir"]) / "stages" / name
    if not f.exists():
        raise HTTPException(404, "no such picture")
    return FileResponse(f, media_type="image/jpeg")


@app.get("/watch/{jid}/{sig}/video")
def watch_video(jid: str, sig: str):
    j = watched(jid, sig)
    if j["state"] != "done" or not j.get("out"):
        raise HTTPException(404, "no such video")
    return FileResponse(j["out"], media_type="video/mp4")


# ---------------------------------------------------------------------------------------------------------------
# 💬 2.24: the dialogue box. He writes to the four agents (🎬 the director, 🧠 the open agent, 🤖 Gemini, 📏 the
# measurer) from the app (🏗️ الفريق) or from a video's stages page; they talk it over, each turn shows as it comes,
# and what they decide they do themselves (4.2); only new code waits for his «✅ موافق».
# ---------------------------------------------------------------------------------------------------------------
def video_facts(j: dict) -> dict:
    m = (j.get("qc") or {}).get("measure") or {}
    out = {"jid": j["id"], "score": (j.get("review") or {}).get("score"), "out": j.get("out")}
    out.update({k: m.get(k) for k in ("sync", "lag", "pause_ratio") if m.get(k) is not None})
    try:
        out["dur"] = float(media_seconds(Path(j["out"])) or 10) if j.get("out") else 10.0
    except Exception:  # noqa: BLE001
        out["dur"] = 10.0
    return out


def team_video_fix(uid: int):
    """What «✅ موافق» on a video proposal does: the video is made again with the fix (his own video only)."""
    def go(p):
        import lipsync_agent as agent
        j = jobs.get(p.get("jid"))
        if not j or j.get("user") != uid or j["state"] != "done" or not j.get("dir"):
            return None
        why = limit_reason(uid)
        if why:
            return "⚠️ فما زوز فيديوات يستنّاو، ولا كمّلت فيديوات اليوم. عاود «✅ موافق» بعد شويّة."
        jid = create_fix_job(uid, j.get("chat") or uid, j, p["actions"], "الفريق: " + agent.describe(p["actions"]))
        jobs[jid]["team_talk"] = [("team", "نطبّقو الاقتراح " + str(p["n"]))]
        return "✅ بدينا نعاودو الفيديو: " + agent.describe(p["actions"]) + ". يوصلك في Telegram."
    return go


def team_talk_run(uid: int, text: str, video: Optional[dict], chat: Optional[int]):
    """Runs one talk in the background. From the chat (chat given): each turn is sent there as it comes."""
    try:
        import contractors
        import lipsync_agent as agent
        step = None
        if chat:
            step = lambda who, t: tell(chat, contractors.WHO.get(who, "•") + " " + t)  # noqa: E731
        talk, props = contractors.discuss(agent.memory(), text, video, step=step, idle=server_idle)
        contractors.auto(agent.memory(), props, team_video_fix(uid))
        if chat and props:
            outbox.append({"method": "sendMessage", "params": {
                "chat_id": chat, "text": contractors.message([], props, head="📋 اقتراحات الفريق:")[:3900],
                "reply_markup": contractors.keyboard(props)}})
        agent.db_push([], "team talked")
    except RuntimeError:
        if chat:
            tell(chat, "⏳ الفريق قاعد يتناقش توّا على حاجة أخرى. عاود ابعثلهم بعد دقيقة.")
    except Exception as e:  # noqa: BLE001
        print("[team] talk:", str(e)[:160], flush=True)
        if chat:
            tell(chat, "⚠️ الفريق ما نجّمش يتناقش توّا: " + str(e)[:100])


def team_start(uid: int, text: str, video: Optional[dict] = None, chat: Optional[int] = None):
    import contractors
    text = (text or "").strip()
    if not text:
        raise HTTPException(400, "write something to the team")
    if contractors.busy():
        raise HTTPException(409, "the team is talking about something else now")
    threading.Thread(target=team_talk_run, args=(uid, text[:600], video, chat), daemon=True).start()


def team_answer(uid: int, n: int, yes: int):
    import contractors
    import lipsync_agent as agent
    return {"reply": contractors.decide(agent.memory(), int(n), bool(yes), team_video_fix(uid))}


def team_view(video: Optional[str] = None):
    import contractors
    import lipsync_agent as agent
    d = contractors.chat_state(agent.memory(), video)
    # 3.4: what the engine learned and changed on its own, so the chat bar can remind him of the progress
    try:
        import self_tune
        d["progress"] = [{"t": e.get("t", 0), "text": e["text"]} for e in self_tune.recent(agent.memory(), n=12)
                         if e.get("text")]
    except Exception:  # noqa: BLE001
        d["progress"] = []
    return JSONResponse(d, headers={"Cache-Control": "no-store"})


@app.get("/team/chat")
def team_chat_get(request: Request, x_init_data: str = Header("")):
    owner_only(check_request(request, x_init_data))
    return team_view()


def owner_only(uid) -> int:
    if not is_owner(uid):
        raise HTTPException(403, "this part is the owner's")
    return uid


@app.post("/team/chat")
def team_chat_post(request: Request, init_data: str = Form(...), text: str = Form(...)):
    uid = owner_only(check_request(request, init_data))
    team_start(uid, text)
    return {"ok": True}


@app.post("/team/meet")
def team_meet_now(request: Request, init_data: str = Form(...)):
    """3.3: «جلسة توّا» in the dialogue box: the team meets now, and he watches them talk."""
    uid = owner_only(check_request(request, init_data))
    import contractors
    if contractors.busy():
        raise HTTPException(409, "busy")
    threading.Thread(target=team_meeting, args=(uid,), daemon=True).start()
    return {"ok": True}


@app.post("/team/answer")
def team_chat_answer(request: Request, init_data: str = Form(...), n: int = Form(...), yes: int = Form(...)):
    uid = owner_only(check_request(request, init_data))
    return team_answer(uid, n, yes)


def watch_job(jid: str, sig: str, key: str) -> dict:
    """6.12 The team of a watch page: the link alone shows the video; to read and answer the team, the owner's own word (talk_key) is needed too."""
    j = watched(jid, sig)
    if not is_owner(j["user"]) or not guard.signed("team", jid, key):
        raise HTTPException(403, "this part is the owner's")
    return j


@app.get("/watch/{jid}/{sig}/team")
def watch_team_get(jid: str, sig: str, x_team_key: str = Header("")):
    watch_job(jid, sig, x_team_key)
    return team_view(jid)


@app.post("/watch/{jid}/{sig}/team")
def watch_team_post(jid: str, sig: str, text: str = Form(...), x_team_key: str = Header("")):
    j = watch_job(jid, sig, x_team_key)
    team_start(j["user"], text, video_facts(j) if j.get("out") else {"jid": jid, "dur": 10.0})
    return {"ok": True}


@app.post("/watch/{jid}/{sig}/team/answer")
def watch_team_answer(jid: str, sig: str, n: int = Form(...), yes: int = Form(...), x_team_key: str = Header("")):
    j = watch_job(jid, sig, x_team_key)
    return team_answer(j["user"], n, yes)


@app.post("/lipsync")
async def lipsync_start(request: Request, init_data: str = Form(...), video: UploadFile = File(...),
                        voice: UploadFile = File(...), tg: int = Form(0), caption: str = Form(""), consent: int = Form(0),
                        myvoice: int = Form(0)):
    uid = check_request(request, init_data)
    need_consent(uid, consent)
    if not lipsync_ok():
        raise HTTPException(503, "«يحكي فيديو» is off on this server")
    sweep()
    why = limit_reason(uid)
    if why:
        raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
    vid = await video.read(MAX_VIDEO + 1)
    aud = await voice.read(MAX_IN + 1)
    if len(vid) > MAX_VIDEO or len(aud) > MAX_IN:
        raise HTTPException(413, "video over 40 MB or voice over 15 MB")
    if not is_video(vid):
        raise HTTPException(415, "the video must be mp4, mov or webm")
    jid = await run_in_threadpool(create_job, uid, vid, aud, tg=bool(tg) and uid > 0, caption=caption, kind="lipsync")
    want_my_voice(jid, uid, myvoice)
    return {"id": jid}


@app.post("/hands")
async def hands_start(request: Request, init_data: str = Form(...), photo: UploadFile = File(...), voice: UploadFile = File(...),
                      tg: int = Form(0), caption: str = Form(""), consent: int = Form(0)):
    """👐 the photo itself moves (its own pixels, no model that makes people up): hands and body on the voice, then the lips."""
    uid = check_request(request, init_data)
    need_consent(uid, consent)
    if not lipsync_ok():
        raise HTTPException(503, "«يحكي بيديه» is off on this server")
    sweep()
    why = limit_reason(uid)
    if why:
        raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
    img, aud = await photo.read(MAX_IN + 1), await voice.read(MAX_IN + 1)
    if len(img) > MAX_IN or len(aud) > MAX_IN:
        raise HTTPException(413, "photo or voice over 15 MB")
    if not is_image(img):
        raise HTTPException(415, "the photo must be jpg or png")
    return {"id": await run_in_threadpool(create_job, uid, img, aud, tg=bool(tg) and uid > 0, caption=caption, kind="lipsync", hands=True)}


@app.post("/move")
async def move_start(request: Request, init_data: str = Form(...), photo: UploadFile = File(...), video: Optional[UploadFile] = File(None),
                     move: str = Form(""), secs: float = Form(5), tg: int = Form(0), caption: str = Form(""), consent: int = Form(0)):
    """🎬 4.2: the photo makes a chosen movement, or the movements of the body in a video. By code, on the CPU (motion/moves.py)."""
    uid = check_request(request, init_data)
    need_consent(uid, consent)
    if not lipsync_ok():
        raise HTTPException(503, "off on this server")
    motion()
    import moves
    if not video and move not in moves.MOVES:
        raise HTTPException(400, "unknown movement")
    sweep()
    why = limit_reason(uid)
    if why:
        raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
    img, vid = await photo.read(MAX_IN + 1), (await video.read(MAX_VIDEO + 1)) if video else None
    if len(img) > MAX_IN or len(vid or b"") > MAX_VIDEO:
        raise HTTPException(413, "the photo or the video is too big")
    if not is_image(img):
        raise HTTPException(415, "the photo must be jpg or png")
    if vid and not is_video(vid):
        raise HTTPException(415, "the video must be mp4, mov or webm")
    return {"id": await run_in_threadpool(create_job, uid, img, b"", tg=bool(tg) and uid > 0, caption=caption, kind="move", move=move, driver=vid,
                             secs=secs if 2 <= secs <= 30 else 5)}


@app.post("/studio/plan")
async def studio_plan(request: Request, init_data: str = Form(...), ask: str = Form(...), project: str = Form(...),
                      times: str = Form("[]"), who: str = Form(""), pics: Optional[list[UploadFile]] = File(None), sound: Optional[UploadFile] = File(None)):
    """🎬 the studio's agents (studio.py): what is on the timeline -> the edits to make."""
    import studio
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not GEMINI_KEY:
        raise HTTPException(503, "the agents need Gemini")
    try:
        p = studio.read_project(project, empty=who == "film")
        ts = [studio._n(t, 0, 3600) for t in json.loads(times)][:studio.MAX_PICS]
    except Exception:  # noqa: BLE001
        raise HTTPException(422, "bad project")
    shots = [await f.read(studio.MAX_PIC + 1) for f in (pics or [])[:studio.MAX_PICS]]
    snd = await sound.read(studio.MAX_SOUND + 1) if sound else b""
    if any(len(s) > studio.MAX_PIC or not is_image(s) for s in shots) or len(snd) > studio.MAX_SOUND or (snd and snd[:4] != b"RIFF"):
        raise HTTPException(413, "too big")
    await ai_turn(request, uid, uid, 300, 16 if who else 8)
    try:
        if who == "film":                                               # 🎬 6.11 one sentence: the script of a whole video
            import agents_team
            return await run_in_threadpool(studio.film, lambda parts, n: agents_team._gemini(parts, n, fast=True, wait=22), p, ask[:6000])
        if who in ("brief", "step", "review"):                          # 5.2 a long brief: understood, done in steps, checked
            return await run_in_threadpool(studio.big, GEMINI_KEY, who, p, ask[:6000], shots, ts, snd)
        if (who == "ears" and snd) or (who == "eyes" and shots):          # 4.3 half the work each, at the same time
            import agents_team
            return await run_in_threadpool(studio.half, lambda parts, n: agents_team._gemini(parts, n, fast=True, wait=40), who, p, ask[:500], shots, ts, snd)
        return await run_in_threadpool(studio.plan, GEMINI_KEY, p, ask[:500], shots, ts, snd)
    except RuntimeError as e:
        raise HTTPException(502, "Gemini: " + str(e)[:80])


@app.post("/studio/see")
async def studio_see(request: Request, init_data: str = Form(...), dur: float = Form(0), times: str = Form("[]"), pics: list[UploadFile] = File(...), sound: Optional[UploadFile] = File(None)):
    """👀 6.4 one file of the timeline is watched once -> what is in it, for the agent that talks (kept on the phone only)"""
    import studio
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not GEMINI_KEY:
        raise HTTPException(503, "the agents need Gemini")
    try:
        ts = [round(studio._n(t, 0, 3600), 1) for t in json.loads(times)][:12]
    except Exception:  # noqa: BLE001
        raise HTTPException(422, "bad times")
    shots = [await f.read(studio.MAX_PIC + 1) for f in pics[:12]]
    snd = await sound.read(studio.MAX_SOUND + 1) if sound else b""
    if not shots or any(len(s) > studio.MAX_PIC or not is_image(s) for s in shots) or len(snd) > studio.MAX_SOUND or (snd and snd[:4] != b"RIFF"):
        raise HTTPException(413, "too big")
    await ai_turn(request, uid, ("see", uid), 150, 10)
    try:
        return await run_in_threadpool(studio.see, GEMINI_KEY, shots, ts, snd, studio._n(dur, 0, 3600))
    except studio.Full as e:
        raise HTTPException(503, "Gemini is used up for today" if e.secs is None else "Gemini is busy")
    except RuntimeError as e:
        raise HTTPException(502, "Gemini: " + str(e)[:80])


@app.post("/studio/remake")
async def studio_remake(request: Request, init_data: str = Form(...), step: str = Form(...), job: str = Form(...), pics: Optional[list[UploadFile]] = File(None), sound: Optional[UploadFile] = File(None)):
    """🔬 5.6 a video is taken apart and made again out of code (remake.py)"""
    import remake
    import studio
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not GEMINI_KEY:
        raise HTTPException(503, "this needs Gemini")
    try:
        j = json.loads(job) if len(job) <= remake.MAX_JOB else None
    except ValueError:
        j = None
    if step not in remake.STEPS or not isinstance(j, dict):
        raise HTTPException(422, "bad job")
    shots = [await f.read(remake.MAX_SHEET + 1) for f in (pics or [])[:4]]
    snd = await sound.read(studio.MAX_SOUND + 1) if sound else b""
    if any(len(s) > remake.MAX_SHEET or not is_image(s) for s in shots) or len(snd) > studio.MAX_SOUND or (snd and snd[:4] != b"RIFF"):
        raise HTTPException(413, "too big")
    await ai_turn(request, uid, ("remake", uid), 300, 26)
    try:
        return await run_in_threadpool(remake.run, lambda parts, temp: studio._call(GEMINI_KEY, parts, temp, wait=60, patient=66), step, j, studio._parts(shots, snd), bool(snd))
    except ValueError as e:
        raise HTTPException(422, str(e)[:60])
    except studio.Full as e:
        raise HTTPException(503, "Gemini is used up for today" if e.secs is None else "Gemini is busy")
    except RuntimeError as e:
        raise HTTPException(502, "Gemini: " + str(e)[:80])


@app.post("/draw")
async def draw_now(request: Request, init_data: str = Form(...), text: str = Form(...), ratio: str = Form("9:16")):
    """🎨 5.4 a picture from words (draw.py), made on this CPU -> the job's id"""
    import crew
    import draw
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not GEMINI_KEY:
        raise HTTPException(503, "the painter needs Gemini to read the words")
    if not 2 <= len(text.strip()) <= 600:
        raise HTTPException(422, "say what to draw")
    await ai_turn(request, uid, ("draw", uid), 200, 12)
    try:
        en = await run_in_threadpool(draw.describe, lambda parts, n: crew.ask(parts, n, good=lambda d: d.get("ok") is False or bool(d.get("en"))), text, ratio)
        return {"id": draw.start(uid, en, ratio, own=is_owner(uid))}
    except ValueError as e:
        return {"no": str(e).partition(": ")[2] or "هذي ما نجّموش نرسموها."}
    except RuntimeError as e:
        raise HTTPException(503 if str(e) == "busy" else 502, "the painter: " + str(e)[:60])


@app.post("/draw/set")
async def draw_set(request: Request, init_data: str = Form(...), items: str = Form(...), ratio: str = Form("9:16"), hero: str = Form("")):
    """🎬 9.7 the pictures of a film (draw.py): all its moments are read once by the agents and said in words that a painter can use. Nothing is painted yet.
    items: [{t, who, en}] or {face: [sex, age], like: n} -> {plan, l: [{i, no | en, plain, q}]}"""
    import crew
    import draw
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    try:
        l = [x for x in json.loads(items[:40000]) if isinstance(x, dict)][:36]
    except ValueError:
        raise HTTPException(422, "bad items")
    if not l:
        raise HTTPException(422, "nothing to draw")
    said = [(n, x) for n, x in enumerate(l) if not x.get("face")]
    if said and not GEMINI_KEY:
        raise HTTPException(503, "the painter needs Gemini to read the words")
    await ai_turn(request, uid, ("drawset", uid), 30, 3)
    try:
        out, words = [{} for _ in l], (await run_in_threadpool(draw.describe_set, lambda parts, n: crew.ask(parts, n, wait=40, good=lambda d: isinstance(d.get("l"), list)), [x for _, x in said], hero[:200])) if said else []
    except ValueError as e:
        return {"no": str(e).partition(": ")[2] or "هذي ما نجّموش نرسموها."}
    except RuntimeError as e:
        raise HTTPException(502, "the painter: " + str(e)[:60])
    sex, own = "f" if re.search(r"\b(?:wo\w+n|girl|female)\b", hero) else "m", is_owner(uid)
    for (n, x), w in zip(said, words):
        age = re.search(r"\b(\d{1,2}) year", str(x.get("who") or "")) if hero else None          # 9.8 the invented person of the film is in this one, at this age: the free GPU is shown their face
        out[n] = {**w, **({"age": max(1, int(age[1])), "sex": sex} if age and w.get("en") else {})}
    for n, x in enumerate(l):
        f = x.get("face")
        if isinstance(f, list) and len(f) == 2 and str(f[1]).isdigit():
            out[n] = {"en": draw.face(str(f[0]), int(f[1])), "plain": "portrait of a person looking at the camera", "face": 1, "age": max(1, int(f[1])), "sex": str(f[0]), **({"like": x["like"]} if isinstance(x.get("like"), int) and 0 <= x["like"] < n else {})}
    import cloud
    return {"plan": draw.keep_plan(uid, out, ratio, own), "fast": cloud.on(own, len(out) + 2) or cloud.soon(own), "l": [{"i": n, "no": 1} if not w.get("en") else {"i": n, "en": w["en"], "plain": w.get("plain", ""), "q": w.get("q", "")} for n, w in enumerate(out)], "photos": draw.photos()}


@app.post("/draw/set/{key}/paint")
async def draw_set_paint(key: str, request: Request, init_data: str = Form(...), which: str = Form("[]")):
    """🎬 9.7 what the free generators didn't give, painted here one after the other -> {set, at: {moment: place}}"""
    import draw
    uid = check_request(request, init_data)
    try:
        w = [x for x in json.loads(which[:2000]) if isinstance(x, int)][:36]
    except (ValueError, TypeError):
        raise HTTPException(422, "bad list")
    if (draw.plans.get(key) or {}).get("uid") == uid:
        await ai_turn(request, uid, ("drawpaint", uid), 40, 4)
    try:
        sid, at = draw.paint_plan(uid, key, w)
        return {"set": sid, "at": at}
    except KeyError:
        raise HTTPException(404, "no such film")
    except ValueError:
        raise HTTPException(422, "nothing to draw")
    except RuntimeError:
        raise HTTPException(503, "the painter: busy")


@app.get("/draw/set/{sid}")
def draw_set_look(sid: str, request: Request, x_init_data: str = Header("")):
    import draw
    try:
        return draw.look_set(check_request(request, x_init_data), sid)
    except KeyError:
        raise HTTPException(404, "no such film")


@app.post("/draw/set/{sid}/stop")
def draw_set_stop(sid: str, request: Request, init_data: str = Form(...)):
    import draw
    return {"dropped": draw.drop_set(check_request(request, init_data), sid)}


@app.get("/draw/{jid}")
def draw_look(jid: str, request: Request, x_init_data: str = Header("")):
    import draw
    try:
        return draw.look(check_request(request, x_init_data), jid)
    except KeyError:
        raise HTTPException(404, "no such picture")


@app.get("/draw/{jid}/jpg")
def draw_jpg(jid: str, request: Request, x_init_data: str = Header("")):
    import draw
    uid, j = check_request(request, x_init_data), draw.jobs.get(jid)
    if not j or j["uid"] != uid or not j.get("jpg"):
        raise HTTPException(404, "no such picture")
    return Response(j["jpg"], media_type="image/jpeg")


@app.post("/studio/alive")
async def studio_alive(request: Request, init_data: str = Form(...), photo: UploadFile = File(...)):
    """🌊 8.0 a photo -> how near everything in it is, what in it moves by itself, and what stands behind the near things (alive.py). No key, nothing kept."""
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not alive_on() or not _alive["ready"]:
        raise HTTPException(503, "the eye is still coming")
    import alive
    import media
    data = await photo.read(MAX_IN + 1)
    if len(data) > MAX_IN:
        raise HTTPException(413, "too big")
    try:
        media.kind(data, media.PHOTO)
    except media.Bad as e:
        raise HTTPException(e.code, str(e)[:80])
    await ai_turn(request, uid, ("alive", uid), 300, 40)
    try:
        return await run_in_threadpool(alive.make, data)
    except media.Bad as e:
        raise HTTPException(e.code, str(e)[:80])
    except alive.Busy:
        raise HTTPException(503, "busy")
    except Exception as e:  # noqa: BLE001
        print("alive:", type(e).__name__, str(e)[:200], flush=True)
        raise HTTPException(502, "the photo could not be read")


@app.post("/studio/behind")
async def studio_behind(request: Request, init_data: str = Form(...), photo: UploadFile = File(...), mask: UploadFile = File(...)):
    """✨ 10.1 a photo and the place of its subject (white) -> the photo without it, for what makes somebody vanish, melt or fly (js/fazat.js). Nothing kept."""
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not alive_on() or not _alive["ready"]:
        raise HTTPException(503, "the eye is still coming")
    import alive
    import media
    data, hole = await photo.read(MAX_IN + 1), await mask.read(3_000_001)
    if len(data) > MAX_IN or len(hole) > 3_000_000:
        raise HTTPException(413, "too big")
    try:
        media.kind(data, media.PHOTO)
        media.kind(hole, media.PHOTO)
    except media.Bad as e:
        raise HTTPException(e.code, str(e)[:80])
    await ai_turn(request, uid, ("alive", uid), 300, 40)
    try:
        return Response(await run_in_threadpool(alive.without, data, hole), media_type="image/jpeg", headers={"Cache-Control": "no-store"})
    except media.Bad as e:
        raise HTTPException(e.code, str(e)[:80])
    except alive.Busy:
        raise HTTPException(503, "busy")
    except Exception as e:  # noqa: BLE001
        print("behind:", type(e).__name__, str(e)[:200], flush=True)
        raise HTTPException(502, "the photo could not be read")


@app.post("/studio/lift")
async def studio_lift(request: Request, init_data: str = Form(...), photo: UploadFile = File(...)):
    """✂️ 10.2 a photo -> the thing in it without what is around it (cutout.py): a WebP that can be seen through; where it stood is in X-Lift. Nothing kept."""
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    import alive  # noqa: F401 - it reads the photo
    import cutout
    import media
    if not alive_on() or not cutout.ready():
        raise HTTPException(503, "the scissors are still coming")
    data = await photo.read(MAX_IN + 1)
    if len(data) > MAX_IN:
        raise HTTPException(413, "too big")
    try:
        media.kind(data, media.PHOTO)
    except media.Bad as e:
        raise HTTPException(e.code, str(e)[:80])
    await ai_turn(request, uid, ("alive", uid), 300, 40)
    try:
        b, about = await run_in_threadpool(cutout.lift, data)
        return Response(b, media_type="image/webp", headers={"X-Lift": json.dumps(about), "Cache-Control": "no-store"})
    except cutout.Nothing:
        raise HTTPException(422, "no subject")
    except media.Bad as e:
        raise HTTPException(e.code, str(e)[:80])
    except cutout.Busy:
        raise HTTPException(503, "busy")
    except Exception as e:  # noqa: BLE001
        print("lift:", type(e).__name__, str(e)[:200], flush=True)
        raise HTTPException(502, "the photo could not be read")


@app.post("/make")
async def make_start(request: Request, init_data: str = Form(...), kind: str = Form(...), text: str = Form(""), ratio: str = Form("9:16"), secs: float = Form(0), voice: int = Form(0),
                     photo: Optional[UploadFile] = File(None), mask: Optional[UploadFile] = File(None)):
    """🧑‍🎨 10.2 the workshop of the editor's talk (atelier.py): a picture, its repair, a change in it, something out of it, a piece of music, a picture that moves -> the job's id"""
    import atelier
    import media
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if kind not in atelier.KINDS:
        raise HTTPException(422, "what kind?")
    if kind in ("picture", "edit", "music") and not 2 <= len(text.strip()) <= 1200:
        raise HTTPException(422, "say what to make")
    if kind in ("picture", "edit", "video", "repair") and not GEMINI_KEY:
        raise HTTPException(503, "this needs Gemini to read the words")
    files = {}
    for name, f, most in (("photo", photo, MAX_IN), ("mask", mask, 3_000_000)):
        if f is None:
            continue
        b = await f.read(most + 1)
        if len(b) > most:
            raise HTTPException(413, "too big")
        try:
            media.kind(b, media.PHOTO)
        except media.Bad as e:
            raise HTTPException(e.code, str(e)[:80])
        files[name] = b
    if kind in ("edit", "erase", "repair", "video") and "photo" not in files:
        raise HTTPException(422, "which picture?")
    if kind == "erase" and (not alive_on() or not _alive["ready"]):
        raise HTTPException(503, "the eye is still coming")
    await ai_turn(request, uid, ("make", uid), 300, 15)
    en = ""
    try:
        if kind == "picture":
            import crew
            import draw
            en = await run_in_threadpool(draw.describe, lambda parts, n: crew.ask(parts, n, good=lambda d: d.get("ok") is False or bool(d.get("en"))), text, ratio)
        return {"id": atelier.start(uid, kind, text, ratio=ratio if ratio in atelier_sizes() else "9:16", secs=max(0.0, min(secs, 240.0)), own=is_owner(uid), en=en, voice=bool(voice), **files)}
    except ValueError as e:
        return {"no": str(e).partition(": ")[2] or "هذي ما نجّموش نعملوها."}
    except RuntimeError as e:
        raise HTTPException(503 if str(e) == "busy" else 502, "the workshop: " + str(e)[:60])


def atelier_sizes():
    import mcp_client
    return mcp_client.SIZES


@app.get("/make/{jid}")
def make_look(jid: str, request: Request, x_init_data: str = Header("")):
    import atelier
    try:
        return atelier.look(check_request(request, x_init_data), jid)
    except KeyError:
        raise HTTPException(404, "no such job")


@app.get("/make/{jid}/file")
def make_file(jid: str, request: Request, x_init_data: str = Header("")):
    import atelier
    try:
        b, t = atelier.file(check_request(request, x_init_data), jid)
    except KeyError:
        raise HTTPException(404, "no such file")
    return Response(b, media_type=t, headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@app.post("/make/{jid}/stop")
def make_stop(jid: str, request: Request, init_data: str = Form(...)):
    import atelier
    atelier.stop(check_request(request, init_data), jid)
    return {"ok": True}


@app.get("/mcp/makers")
def mcp_list(request: Request, x_init_data: str = Header("")):
    """🔌 10.2 the makers that speak MCP, for the owner's page: what each makes, does it rest, and why"""
    import mcp_client
    if not is_owner(check_request(request, x_init_data)):
        raise HTTPException(403, "the owner's")
    return {"l": mcp_client.state(), "key": bool(mcp_client.TOKEN())}


@app.post("/mcp/makers")
def mcp_do(request: Request, init_data: str = Form(...), act: str = Form("add"), where: str = Form(...)):
    """the owner adds a free maker (a Space of Hugging Face, or an https MCP server), or takes one away"""
    import mcp_client
    if not is_owner(check_request(request, init_data)):
        raise HTTPException(403, "the owner's")
    if act == "drop":
        return {"ok": mcp_client.drop(where)}
    try:
        return {"ok": True, "one": mcp_client.add(where[:300])}
    except (ValueError, mcp_client.Off) as e:
        return {"ok": False, "why": str(e)[:160]}


@app.post("/studio/invent")
async def studio_invent(request: Request, init_data: str = Form(...), text: str = Form(""), kind: str = Form("fx"), like: str = Form("[]"), code: str = Form(""), why: str = Form("")):
    """🧪 8.0 an effect, a passage or a colour that doesn't exist: written by the AI as a small program for the phone (forge.py). Nothing of it runs here."""
    import forge
    import painter
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not GEMINI_KEY:
        raise HTTPException(503, "it needs Gemini")
    try:
        liked = [x for x in json.loads(like[:2000]) if isinstance(x, str)][:6]
    except Exception:  # noqa: BLE001
        raise HTTPException(422, "bad list")
    if kind not in forge.KINDS or len(code) > 6000:
        raise HTTPException(422, "what?")
    await ai_turn(request, uid, ("invent", uid), 120, 6)
    if code:
        x = await run_in_threadpool(forge.again, painter._owner_ask, text[:300], kind, code, why[:500])
        return {"items": [x] if x else []}
    l = await run_in_threadpool(forge.invent, painter._owner_ask, text[:300], kind, liked)
    if not l:
        raise HTTPException(502, "nobody answered")
    return {"items": l}


@app.post("/studio/cut")
async def studio_cut(request: Request, init_data: str = Form(...), text: str = Form(""), lines: str = Form(""), dur: float = Form(0), clips: int = Form(0)):
    """✂️ 9.5 what is said in the video, sentence by sentence: which ones stay and in what order, for what the person asked (cutter.py). The phone cuts."""
    import cutter
    import painter
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not GEMINI_KEY:
        raise HTTPException(503, "it needs Gemini")
    try:
        said = cutter.lines(lines)
    except Exception:  # noqa: BLE001
        raise HTTPException(422, "bad lines")
    if not text.strip() or len(text) > 600 or not 0 <= dur <= 36000 or not 0 <= clips <= 6:
        raise HTTPException(422, "what?")
    await ai_turn(request, uid, ("cut", uid), 120, 6)
    r = await run_in_threadpool(cutter.cut, painter._owner_ask, text, said, dur, clips)
    if not r:
        raise HTTPException(502, "nobody answered")
    return r


@app.get("/grown")
def grown_list(request: Request, x_init_data: str = Header("")):
    """🌱 8.1 what the server invented by itself, the newest first: programs that the phone reads, tries and measures before it keeps them"""
    import forge
    import lipsync_agent
    mine = is_owner(check_request(request, x_init_data))
    return {"items": [{k: v for k, v in x.items() if k != "for" or mine} for x in forge.grown(lipsync_agent.memory())["l"][:12]]}


@app.post("/wish")
async def owner_wish(request: Request, init_data: str = Form(...), text: str = Form(...), near: str = Form("")):
    """🧱 8.0 the owner asked for something that isn't there yet: it goes on the team's list, and is counted when it comes back"""
    import forge
    import lipsync_agent
    from starlette.concurrency import run_in_threadpool
    owner_only(check_request(request, init_data))
    return await run_in_threadpool(forge.wish, lipsync_agent.memory(), text, near)


@app.post("/studio/words")
async def studio_words(request: Request, init_data: str = Form(...), to: str = Form(""), sound: UploadFile = File(...)):
    """✍️ 4.6 what is said in the timeline's sound, word by word with its time (captions.py); to = a language to translate it into"""
    import captions
    import studio
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not GEMINI_KEY:
        raise HTTPException(503, "captions need Gemini")
    snd = await sound.read(studio.MAX_SOUND + 1)
    if len(snd) > studio.MAX_SOUND or snd[:4] != b"RIFF":
        raise HTTPException(413, "too big")
    await ai_turn(request, uid, ("words", uid), 200, 12)

    def go():
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "s.wav"
            p.write_bytes(snd)
            return captions.studio_words(p, (len(snd) - 44) / 32000, to if to in captions.NAMES else "")
    try:
        return await run_in_threadpool(go)
    except RuntimeError as e:
        raise HTTPException(502, "captions: " + str(e)[:60])


@app.post("/studio/say")
async def studio_say(request: Request, init_data: str = Form(...), text: str = Form(...), speed: float = Form(1.0), voice: str = Form("")):
    """🗣️ 4.9 a written line read aloud (reader.py) -> a wav; no key needed. 9.4 voice: one of the ten of voices.py, else the first one reads"""
    import reader
    import voices
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    await ai_turn(request, uid, ("say", uid), 400, 40)
    try:
        speed = speed if 0.6 <= speed <= 1.6 else 1.0
        snd = b""
        if voice in voices.NAMES:
            try:
                snd = await run_in_threadpool(voices.say, text[:voices.MOST], voice, speed)
            except ValueError:
                raise
            except Exception as e:  # noqa: BLE001
                print("voices:", str(e)[:200], flush=True)
        snd = snd or await run_in_threadpool(reader.say, text[:reader.MOST], speed)
    except ValueError:
        raise HTTPException(400, "nothing to read")
    except Exception as e:  # noqa: BLE001
        print("reader:", str(e)[:200], flush=True)
        raise HTTPException(502, "the voice is not ready")
    return Response(snd, media_type="audio/wav")


@app.post("/agent")
async def agent_now(request: Request, init_data: str = Form(...), place: str = Form("home"), text: str = Form(""), state: str = Form("{}"),
                    hist: str = Form("[]"), voice: Optional[UploadFile] = File(None)):
    """💬 4.3 the popup agent (helper.py): one line or a few spoken words -> a quick answer and what to do."""
    import crew
    import helper
    import studio
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not GEMINI_KEY:
        raise HTTPException(503, "the agent needs Gemini")
    text = text.strip()[:600]
    try:
        st = studio.read_project(state, empty=True) if place == "studio" else helper.read_state(state)
        hs = json.loads(hist[:12_000]) if len(hist) <= 12_000 else []
    except Exception:  # noqa: BLE001
        raise HTTPException(422, "bad state")
    snd = await voice.read(1_200_001) if voice else b""       # 30 s of 16 kHz mono
    if len(snd) > 1_200_000 or (snd and snd[:4] != b"RIFF"):
        raise HTTPException(413, "too big")
    if not text and not snd:
        raise HTTPException(422, "empty")
    await ai_turn(request, uid, ("chat", uid), 500, 40)
    try:
        r = await run_in_threadpool(helper.answer, lambda parts, n: crew.ask(parts, n, good=helper.good), "studio" if place == "studio" else "home",
                                       text, st, hs if isinstance(hs, list) else [], snd, is_owner(uid),
                                       lambda parts, n, same, odd, heavy, soon: crew.sure(parts, n, good=helper.good, same=same, odd=odd, heavy=heavy, soon=soon))
    except RuntimeError:
        raise HTTPException(502, "Gemini did not answer")
    try:                                                                    # 6.13 how long it took; and what the owner said and the phone didn't know is learned
        import gym
        import gym_words
        gym.timed(r.get("sec"))
        if place == "studio" and is_owner(uid) and r.get("ops") and len(r["ops"]) < 4:
            gym_words.heard(r.get("heard") or text)
    except Exception as e:  # noqa: BLE001
        print("[gym]", str(e)[:120], flush=True)
    return r


@app.post("/agent/lesson")
async def agent_lesson(request: Request, init_data: str = Form(...), said: str = Form(...), did: str = Form(""), meant: str = Form(...)):
    """🎓 4.4 an order that was done wrong, and what it meant: only the owner teaches the server."""
    import helper
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if not is_owner(uid):
        return {"kept": 0}
    n = await run_in_threadpool(helper.remember, said, did, meant)
    import gym
    if n and GEMINI_KEY and os.environ.get("GYM", "on").lower() != "off" and not gym._class.locked():      # 6.13 practised now, not when its turn comes
        threading.Thread(target=gym_hand, args=("fix",), daemon=True).start()
    return {"kept": n}


# ------------------------------------------------------------------ 🧑‍🚀 6.9 the owner's own agent, with its browser (mate.py, surf.py)
def _mate_run(uid: int, rid: str):
    import mate
    r = mate.runs.get(rid)
    if not r or r.uid != uid:
        raise HTTPException(404, "no such work")
    return r


@app.get("/mate")
def mate_me(request: Request, x_init_data: str = Header("")):
    owner_only(check_request(request, x_init_data))
    import mate
    d = mate.me()
    return JSONResponse({"name": d["name"], "notes": [n["t"] for n in d["notes"]], "surf": surf_state()}, headers={"Cache-Control": "no-store"})


@app.post("/mate")
async def mate_start(request: Request, init_data: str = Form(...), text: str = Form(""), state: str = Form("{}"), hist: str = Form("[]"), voice: Optional[UploadFile] = File(None)):
    """One thing said to it, written or spoken -> the number of the work; the phone then asks how it goes."""
    import mate
    import studio
    uid = owner_only(check_request(request, init_data))
    if not GEMINI_KEY or not mate_on():
        raise HTTPException(503, "the agent needs Gemini")
    text = text.strip()[:2000]
    try:
        st, hs = json.loads(state) if len(state) <= 30_000 else {}, json.loads(hist) if len(hist) <= 12_000 else []
        if not isinstance(st, dict):
            raise ValueError
    except Exception:  # noqa: BLE001
        raise HTTPException(422, "bad state")
    snd = await voice.read(1_200_001) if voice else b""
    if len(snd) > 1_200_000 or (snd and snd[:4] != b"RIFF"):
        raise HTTPException(413, "too big")
    if not text and not snd:
        raise HTTPException(422, "empty")
    if not studio.allowed(("chat", uid), True, 500, 40):
        raise HTTPException(429, "too many today")
    try:
        return {"id": mate.start(uid, text, st, hs if isinstance(hs, list) else [], snd).id}
    except RuntimeError:
        raise HTTPException(409, "it is still working on something")


@app.post("/mate/set")
def mate_set(request: Request, init_data: str = Form(...), what: str = Form(...), text: str = Form("")):
    owner_only(check_request(request, init_data))
    import mate
    if what == "name":
        return {"name": mate.rename(text)}
    if what == "forget":
        return {"ok": mate.forget(text)}
    if what == "note":
        return {"new": mate.note([text])[0]}
    raise HTTPException(422, "what?")


@app.get("/mate/{rid}")
def mate_look(rid: str, request: Request, x_init_data: str = Header("")):
    return JSONResponse(_mate_run(owner_only(check_request(request, x_init_data)), rid).view(), headers={"Cache-Control": "no-store"})


@app.get("/mate/{rid}/shot")
def mate_shot(rid: str, request: Request, x_init_data: str = Header("")):
    r = _mate_run(owner_only(check_request(request, x_init_data)), rid)
    if not r.shot:
        raise HTTPException(404, "no picture")
    return Response(r.shot, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.post("/mate/{rid}/stop")
def mate_stop(rid: str, request: Request, init_data: str = Form(...)):
    _mate_run(owner_only(check_request(request, init_data)), rid).halt = True
    return {"ok": True}


def mate_ready():
    """The browser is brought once, in a quiet moment, so that the first question doesn't wait for it."""
    time.sleep(100)
    while not server_idle():
        time.sleep(30)
    try:
        import surf
        surf.get()
        print("[mate] the browser is here", flush=True)
    except Exception as e:  # noqa: BLE001
        print("[mate] no browser yet:", str(e)[:120], flush=True)


if GEMINI_KEY and OWNER_IDS and mate_on() and os.environ.get("SPACE_HOST"):
    threading.Thread(target=mate_ready, daemon=True).start()


# ------------------------------------------------------------------ 🏋️ 6.5 the training ground (gym.py)
_gym = {"hand": None, "told": ""}


def gym_quiet(since=240) -> bool:
    """nobody waits for the server and nobody has asked the agents for some minutes"""
    import studio
    return server_idle() and time.time() - studio.last["t"] > since


def gym_say(r: dict):
    """What was learned is told in the bot once a day; a thing that the owner asked for, at once."""
    import gym
    d, t = gym.load(), time.strftime("%Y-%m-%d", time.gmtime())
    gym._today()
    for w in d["want"]:
        if w["state"] in ("done", "hard") and not w.get("told"):
            w["told"] = True
            for c in report_chats()[:1]:
                tell(c, f"🏋️ ساحة التدريب: تعلّم يرسم «{w['name']}» وتتحرّك. تلقاها في المونتاج، في «موشن»." if w["state"] == "done" else f"🏋️ ساحة التدريب: «{w['name']}» صعيبة عليه، جرّبها 3 مرّات وما طلعتش باهية. قلّو على حاجة أبسط.")
            gym.save()
    if d.get("told") != t and d["days"]:
        d["told"] = t
        gym.save()
        say = gym_day(d)
        for c in report_chats()[:1] if say else []:
            tell(c, say)


def gym_day(d: dict) -> str:
    """6.13 once a day: is it cleverer and quicker than the day before, in numbers that were measured. Nothing is said about what wasn't."""
    import gym
    y, w, p = d["days"][-1], d["days"][-2] if len(d["days"]) > 1 else {}, d.get("pace") or {}
    p = p if time.time() - p.get("at", 0) < 2 * 86400 else {}
    per = lambda v: f" ({'+' if v > 0 else ''}{round(v)}%)" if v else ""  # noqa: E731
    more = y.get("said", 0) - w["said"] if w.get("said") else 0
    new = [x["t"] for x in d["log"] if x["ok"] and time.time() - x["at"] < 90000]
    if not (new or more or p.get("n")):
        return ""
    l = ["📈 تصويرة تحيا، كل يوم أقوى:"]
    if p.get("ok") is not None:
        l.append(f"🧠 أذكى: من 100 جملة جديدة، تلفونك يفهم {round(p['ok'])} طول{per(p.get('smart'))}." + (f" قبل ما يبدا يتعلّم كانو {round(p['was'])}." if p.get("was") else ""))
    if y.get("said"):
        l.append(f"📚 يحفظ {y['said']} جملة تونسية" + (f"، زاد {more}{per(more / w['said'] * 100)}." if more > 0 else "."))
    if p.get("sec") is not None and p.get("n"):
        l.append(f"⚡ أسرع: {p['n']} طلبات، تستنّى {p['sec']} ثواني في المعدّل" + (f"، قبلها كانت {p['secWas']}" if p.get("secWas") is not None else "") + (f": {'أسرع' if p['quick'] > 0 else 'أبطى'} بـ {abs(round(p['quick']))}%." if p.get("quick") else "."))
    l.append(f"🏋️ الامتحان: {round(y['exam'] * 100)}%" + (f" (كان {round(w['exam'] * 100)}%)" if w and round(w["exam"] * 100) != round(y["exam"] * 100) else "") + f"، المستوى {gym.level()} من 10.")
    return "\n".join(l) + ("\n\nاللي تعلّمو:\n" + "\n".join("• " + x for x in new[:5]) if new else "")


# 7.0 🎨 the painter (painter.py): the owner says what to draw, it writes the code of the drawing; that code runs behind the wall of brush.py and nowhere else
def painter_on() -> bool:
    return bool(GEMINI_KEY) and os.environ.get("PAINTER", "on").strip().lower() != "off"


whole = threading.Event()                              # set on the last line of this file: a thread started above must not run ahead of it


def start_painter():
    whole.wait(120)
    try:
        import brush
        import painter_bot
        painter_bot.wire(tell=tell, out=outbox, link=report_link, dir=report_files_dir, ffmpeg=ffmpeg())
        if brush.missing():
            import pkgs
            pkgs.install("painter")
        why = brush.ready(again=True)
        print("[painter]", why or "ready, behind its wall", flush=True)
        for c in report_chats()[:1]:
            painter_bot.hello(c, why)
    except Exception as e:  # noqa: BLE001
        print("[painter] not started:", type(e).__name__, str(e)[:160], flush=True)
        for c in report_chats()[:1]:
            tell(c, "🎨 الرسّام ما نجّمش يبدا في السرفار: " + str(e)[:120])


if painter_on():
    threading.Thread(target=start_painter, daemon=True).start()
if alive_on() and BOT_TOKEN and os.environ.get("FAKE_RENDER") != "1":
    threading.Thread(target=start_alive, daemon=True).start()


def painter_owner(request: Request, init_data: str) -> int:
    """7.0 the painter's sheet in the app (js/painter.js) is the owner's, like everything of the painter"""
    uid = owner_only(check_request(request, init_data))
    if not painter_on():
        raise HTTPException(503, "the painter needs Gemini")
    return uid


@app.get("/painter")
def painter_view(request: Request, x_init_data: str = Header("")):
    import painter_bot
    return painter_bot.view(painter_owner(request, x_init_data))


@app.post("/painter")
def painter_do(request: Request, init_data: str = Form(...), act: str = Form(...), text: str = Form(""), id: str = Form(""), place: str = Form(""), look: str = Form("")):
    import painter_bot
    import studio
    uid = painter_owner(request, init_data)
    if act in ("draw", "change", "again", "film", "ideas", "look", "learn") and not studio.allowed(("painter", uid), True, 80):
        raise HTTPException(429, "too many today")
    try:
        return painter_bot.do(uid, act, text[:400], id[:30], place, look[:20])
    except KeyError:
        raise HTTPException(404, "no such drawing")
    except ValueError:
        raise HTTPException(422, "what?")


@app.get("/painter/{i}/{what}")
def painter_file(i: str, what: str, request: Request, x_init_data: str = Header("")):
    """The stills of a drawing (or of one that is being drawn), and its film: only the names that painter.py gave"""
    import painter_bot
    painter_owner(request, x_init_data)
    got = painter_bot.file(i, what)
    if not got:
        raise HTTPException(404, "no such file")
    if isinstance(got, bytes):
        return Response(got, media_type="image/jpeg", headers={"Cache-Control": "no-store"})
    return FileResponse(got, media_type="video/mp4", headers={"Cache-Control": "no-store"})


# 10.0 🎬 the director (makhrej.py): one sentence or a whole page of wishes -> a finished video, made with the painter, the photos, the voices and its own montage
def director_on() -> bool:
    return painter_on() and os.environ.get("DIRECTOR", "on").strip().lower() != "off"


def director_voice(text, who, speed, lang=""):
    """a line of the script -> a wav: the ten voices first, else the one that reads"""
    import reader
    import voices
    text = re.sub(r"[*_#]+", "", text)
    try:
        return voices.say(text[:voices.MOST], {"M": "M2", "F": "F2"}.get(who, who if who in voices.NAMES else "F2"), max(.7, min(1.6, speed)), lang)
    except ValueError:
        raise
    except Exception as e:  # noqa: BLE001
        print("[director] voices:", str(e)[:160], flush=True)
    return reader.say(text[:reader.MOST], speed)


def director_facts(q):
    """what the web says about it, with its sources: Google's search through the free key, else Wikipedia"""
    import mate
    g = mate.grounded(q)
    if g:
        return g
    for x in mate.wiki(q)[:2]:
        a = mate.article(x["u"])
        if a and len(a.get("text") or "") > 300:
            return {"text": a["text"][:4000], "l": [{"t": "ويكيبيديا: " + x["t"], "u": x["u"]}]}
    return None


_houses = threading.Lock()
HOUSES_GIVE = 10                     # so many pictures the free houses outside are counted for, a day: some days it is more, some days nothing comes


def start_director():
    whole.wait(120)
    try:
        import makhrej
        import makhrej_bot
        import painter

        def quick(words, ratio, style=""):
            """what no free photo shows, painted by the owner's free GPU and looked at like every picture (draw.py)"""
            import cloud
            import draw
            if draw.refused(words) or not cloud.on(True, 2):
                return None
            with tempfile.TemporaryDirectory() as t:
                return draw._gpu({"out": t + "/p.jpg", "ratio": ratio if ratio in cloud.SIZES else "9:16", "own": True}, f"{style} {words}" if style else "a photograph of " + words, words, int(time.time()) % (1 << 30), None)
        def ready(n):
            import cloud
            return cloud.on(True, n)
        quick.ready = ready

        def shot(words, ratio, refs, seed, plain):
            """10.3 one shot of a painted film: the portraits of those who are in it are shown to the painter (makhrej_shots.py). Four of these may be asked at once"""
            import cloud
            import draw
            if draw.refused(plain) or draw.refused(words):
                return None
            ratio = ratio if ratio in cloud.SIZES else "9:16"
            if cloud.on(True, 1):
                try:
                    with tempfile.TemporaryDirectory() as t:
                        return draw._gpu({"out": t + "/p.jpg", "ratio": ratio, "own": True}, words, plain[:200], seed, refs or None, 1)
                except cloud.Out as e:
                    print("[director] the bridge:", str(e)[:80], flush=True)
            return house(words, ratio, refs, seed, plain)

        def four(words, ratio, refs, seed, plain):
            """10.8 one sheet with four drawings of a shot (toon.py), as the painter gave it: each of the four is looked at like every picture"""
            import io

            import cloud
            import draw
            from PIL import Image
            ratio = ratio if ratio in cloud.SIZES else "9:16"
            if draw.refused(plain) or draw.refused(words) or not cloud.on(True, 1):
                return None
            try:
                b = cloud.paint(words, ratio, seed, refs or None, True)
            except cloud.Out as e:
                print("[director] the bridge:", str(e)[:80], flush=True)
                return None
            im = Image.open(io.BytesIO(b)).convert("RGB")
            w, h = im.width // 2, im.height // 2
            if any(draw.indecent(x) > .6 for x in (im, *(im.crop((a, c, a + w, c + h)) for c in (0, h) for a in (0, w)))):
                return None
            return b

        def house(words, ratio, refs, seed, plain):
            """the same shot by a free house outside (mcp_client.py), when today's share of the bridge is used up: the portraits go there side by side, as one picture"""
            import draw
            import makhrej_shots
            import mcp_client
            if not mcp_client.TOKEN():
                return None
            with _houses:                                                # one after the other: they give each account one place in the row
                if not mcp_client.makers("edit" if refs else "picture"):
                    return None
                one = None
                if refs:
                    one = makhrej_shots.sheet([makhrej_shots._image(b) for b in refs], [""] * len(refs), 640) if len(refs) > 1 else refs[0]
                    words = re.sub(r"reference image (\d)", lambda m: "the reference picture" + (f" (figure {m[1]} from the left)" if len(refs) > 1 else ""), words)
                try:
                    b, _ = mcp_client.make("edit" if refs else "picture", words, ratio, seed=seed, image=one, most=100)
                except (mcp_client.Off, ValueError) as e:
                    print("[director] the houses:", str(e)[:80], flush=True)
                    return None
            return draw.seen(b, plain[:200])[0]

        def left():
            import cloud
            import mcp_client
            n = int(cloud.left(True) // (cloud.PICTURE + 2 * cloud.SHOWN)) if cloud.on(True, 1) else 0
            return n + (HOUSES_GIVE if mcp_client.TOKEN() and mcp_client.makers("edit") and mcp_client.makers("picture") else 0)
        quick.shot, quick.sheet, quick.left = shot, four, left

        def move(words, jpg, ratio, secs):
            """10.3 a painted shot that really moves, by the free houses that turn a picture into film (mcp_client.py): only with the owner's own free key, a few a day. Looked at like every picture"""
            import cv2
            import draw
            import media
            import mcp_client
            from PIL import Image
            if not mcp_client.TOKEN() or draw.refused(words):
                return None
            b, _ = mcp_client.make("video", words, ratio, secs=secs, image=jpg, most=170)
            with tempfile.TemporaryDirectory() as t:
                p = Path(t, "v.mp4")
                p.write_bytes(b)
                media.check(p, media.VIDEO, 30)
                c = cv2.VideoCapture(str(p))
                n, seen_ = int(c.get(7)), 0
                for k in (0, n // 2, max(0, n - 2)):
                    c.set(1, k)
                    ok, f = c.read()
                    if ok:
                        if draw.indecent(Image.fromarray(f[:, :, ::-1])) > .6:
                            return None
                        seen_ += 1
                c.release()
            return b if seen_ else None
        makhrej.MOVE = move
        makhrej.GPU = quick

        def found(q):
            import agents_team                                           # 10.3 it was missing here: the eye that picks the right photo never looked
            import finder
            return finder.find("photo", q, [], (lambda parts, n: agents_team._gemini(parts, n, fast=True, wait=10)) if GEMINI_KEY else None)
        makhrej_bot.wire(tell=tell, out=outbox, link=report_link, dir=report_files_dir, ffmpeg=ffmpeg(), ask=painter._owner_ask, say=director_voice, facts=director_facts, find=found, workers=max(1, min(3, os.cpu_count() or 1)))
        import filmbase                                                      # 10.7 films are kept in the owner's own Telegram chat, and go on after a restart
        filmbase.person = lambda: (report_chats() or [None])[0] if bridge_ok() else None
        filmbase.again(makhrej_bot.back)
    except Exception as e:  # noqa: BLE001
        print("[director] not started:", type(e).__name__, str(e)[:160], flush=True)


if director_on():
    threading.Thread(target=start_director, daemon=True).start()


def director_owner(request: Request, init_data: str) -> int:
    uid = owner_only(check_request(request, init_data))
    if not director_on():
        raise HTTPException(503, "the director needs Gemini")
    return uid


@app.get("/director")
def director_view(request: Request, x_init_data: str = Header("")):
    import makhrej_bot
    return makhrej_bot.view(director_owner(request, x_init_data))


@app.post("/director")
def director_do(request: Request, init_data: str = Form(...), act: str = Form(...), text: str = Form(""), id: str = Form("")):
    import makhrej_bot
    import studio
    uid = director_owner(request, init_data)
    if act in ("make", "again", "change", "film", "layers") and not studio.allowed(("director", uid), True, 40):
        raise HTTPException(429, "too many today")
    try:
        return makhrej_bot.do(uid, act, text[:6000], id[:20])
    except KeyError:
        raise HTTPException(404, "no such film")
    except ValueError:
        raise HTTPException(422, "what?")


@app.get("/director/{i}/{what}")
def director_file(i: str, what: str, request: Request, x_init_data: str = Header("")):
    """The scenes of a film, the film, or one of its layers: only the names that makhrej_bot.py gave"""
    import makhrej_bot
    director_owner(request, x_init_data)
    got = makhrej_bot.file(i[:20], what[:20])
    if not got:
        raise HTTPException(404, "no such file")
    if isinstance(got, bytes):
        return Response(got, media_type="image/jpeg", headers={"Cache-Control": "no-store"})
    return FileResponse(got, media_type="audio/wav" if got.suffix == ".wav" else "video/mp4", headers={"Cache-Control": "no-store"})


# 8.2 👷 the engineer (coder.py): it hears this server's errors, repairs the code in a cage, and waits for the owner's word (coder_bot.py, ship.py)
def coder_on() -> bool:
    return bool(GEMINI_KEY) and bool(OWNER_IDS) and os.environ.get("CODER", "on").strip().lower() != "off"


def start_coder():
    import bench
    import coder
    import coder_bot
    import faults
    faults.listen(coder.heard)

    def log(icon, text):
        import contractors
        import lipsync_agent as agent
        contractors.log_event(agent.memory(), icon, text)
    coder_bot.wire(tell=tell, out=outbox, link=report_link, dir=report_files_dir, update=take_update, **{"return": take_update if updates.pinned() else None}, restart=restart, commit=updates.running, idle=server_idle, log=log, free=gym_quiet)
    print("[engineer]", bench.walls() or "ready, behind its walls", flush=True)
    for c in report_chats()[:1]:
        coder_bot.hello(c)
    import contractors
    contractors.HANDS = coder_bot.build
    time.sleep(420)
    while True:
        try:
            if gym_quiet() and not coder.busy():
                for c in report_chats()[:1]:
                    coder_bot.turn(c)
        except Exception as e:  # noqa: BLE001
            print("[engineer]", type(e).__name__, str(e)[:160], flush=True)
        time.sleep(300)


def coder_owner(request: Request, init_data: str) -> int:
    """8.2 the engineer's sheet in the app (js/engineer.js) is the owner's alone"""
    uid = owner_only(check_request(request, init_data))
    if not coder_on():
        raise HTTPException(503, "the engineer needs Gemini's key")
    return uid


@app.get("/engineer")
def coder_view(request: Request, x_init_data: str = Header("")):
    import coder_bot
    coder_owner(request, x_init_data)
    return coder_bot.view()


@app.post("/engineer")
def coder_do(request: Request, init_data: str = Form(...), act: str = Form(...), text: str = Form(""), id: str = Form("")):
    import coder_bot
    import studio
    uid = coder_owner(request, init_data)
    if act in ("order", "try", "again", "answer", "study", "look", "idea") and not studio.allowed(("coder", uid), True, 40):
        raise HTTPException(429, "too many today")
    try:
        return coder_bot.do(uid, act, text[:60000 if act == "answer" else 600], id[:20])
    except KeyError:
        raise HTTPException(404, "no such thing")
    except ValueError:
        raise HTTPException(422, "what?")


def lessons_may() -> bool:
    """9.9 the lessons and the engineer ask the same free models: while he works, they rest, so that his work gets the share of the minute"""
    m = sys.modules.get("coder")
    return gym_quiet() and not (m and m.busy() and m.S["now"] != "school")


def painter_lesson(turn: int) -> dict:
    """Every second lesson is the painter's; and once in the evening its copy goes to the owner's chat."""
    if not painter_on():
        return {}
    import brush
    import painter
    import painter_bot
    for c in report_chats()[:1] if bridge_ok() else []:
        painter_bot.evening(c)
    return painter.step(lambda: not lessons_may() or painter.busy()) if turn % 2 and not brush.ready() else {}


def gym_loop():
    time.sleep(500)
    turn = 0
    while True:
        wait = 150
        try:
            import gym
            if lessons_may():
                turn += 1
                p = painter_lesson(turn)
                if not p or p.get("why") == "wall":
                    r = gym.step(lambda: not lessons_may())
                    gym_say(r)
                else:
                    r = p
                wait = 1800 if r.get("why") == "share" else 45
        except Exception as e:  # noqa: BLE001
            print("[gym]", str(e)[:200], flush=True)
            wait = 900
        time.sleep(wait)


def gym_hand(sort):
    """The owner's tap: one lesson now, also when the app was used a moment ago."""
    import gym
    began = time.time()
    try:
        import studio
        for _ in range(1 if sort else 4):                              # an order that was right teaches nothing: up to four lessons for one tap
            r = gym.step((lambda: not server_idle()) if sort == "fix" else (lambda: not server_idle() or studio.last["t"] > began), hand=True, sort=sort)
            if r.get("say") or r.get("why"):
                break
    except Exception as e:  # noqa: BLE001
        print("[gym]", str(e)[:200], flush=True)
        r = {"say": "", "why": "error"}
    if sort == "fix":
        return
    _gym["hand"] = {"at": int(time.time()), "say": r.get("say") or ("" if r.get("why") else "تدرّب: ما تعلّمش حاجة جديدة المرّة هذي" if sort != "draw" else "الرسمة ما طلعتش باهية، يعاودها وحدو"), "why": r.get("why") or ""}
    try:
        gym_say(r)
    except Exception as e:  # noqa: BLE001
        print("[gym]", str(e)[:200], flush=True)


if GEMINI_KEY and os.environ.get("GYM", "on").lower() != "off":
    threading.Thread(target=gym_loop, daemon=True).start()


@app.get("/gym/words")
def gym_words_view(request: Request, since: int = 0, x_init_data: str = Header("")):
    """🧠 6.13 the sentences that the phone does at once (gym_words.py); only when there are others than the ones that it has"""
    import gym_words
    return gym_words.view(is_owner(check_request(request, x_init_data)), since)


@app.get("/gym")
def gym_view(request: Request, since: int = -1, x_init_data: str = Header("")):
    """The drawings it knows, for everybody; the level, the marks and what was learned, for the owner."""
    import gym
    uid = check_request(request, x_init_data)
    return {**gym.view(is_owner(uid), since), **({"hand": _gym["hand"]} if is_owner(uid) else {})}


@app.post("/gym")
async def gym_do(request: Request, init_data: str = Form(...), act: str = Form(...), text: str = Form("")):
    import gym
    from starlette.concurrency import run_in_threadpool
    if not is_owner(check_request(request, init_data)):
        raise HTTPException(403, "only the owner")
    if act == "drop" and text.startswith("said:"):
        import gym_words
        return {"ok": await run_in_threadpool(gym_words.drop, text[5:125])}
    if act == "drop":
        return {"ok": await run_in_threadpool(gym.drop, text[:120])}
    if act == "pace":
        return {"ok": await run_in_threadpool(gym.pace, text)}
    if not GEMINI_KEY:
        raise HTTPException(503, "the agent needs Gemini")
    if act == "want":
        r = await run_in_threadpool(gym.want, text)
        if not r["ok"]:
            return r
    elif act not in ("train", "draw"):
        raise HTTPException(422, "what?")
    else:
        r = {"ok": True, "say": ""}
    if not gym._class.locked():
        _gym["hand"] = None
        threading.Thread(target=gym_hand, args=("draw" if act != "train" else None,), daemon=True).start()
    return r


@app.post("/studio/take")
def studio_take(request: Request, init_data: str = Form(...), url: str = Form(...)):
    """🧺 6.9 the file that a link of the owner's gives, for the timeline (finder.take)."""
    import finder
    import studio
    import surf
    uid = owner_only(check_request(request, init_data))
    if not studio.allowed(("find", uid), True, 150, 15):
        raise HTTPException(429, "too many today")
    try:
        got = finder.take(url[:2000])
    except PermissionError:
        raise HTTPException(451, "this site doesn't let its files be taken")
    except ValueError:
        raise HTTPException(413, "too big")
    except surf.No as e:
        raise HTTPException(404, str(e)[:80])
    except Exception as e:  # noqa: BLE001
        raise HTTPException(404, "the site: " + type(e).__name__)
    if not got:
        raise HTTPException(415, "no picture, video or sound there")
    return Response(got[0], media_type=got[1], headers={"X-Found": finder.header(got[2])})


@app.post("/studio/find")
async def studio_find(request: Request, init_data: str = Form(...), what: str = Form(...), q: str = Form(...), skip: str = Form("[]"), want: str = Form("")):
    """🔎 4.3 a free photo or video for the timeline (finder.py)."""
    import agents_team
    import finder
    from starlette.concurrency import run_in_threadpool
    uid = check_request(request, init_data)
    if what not in ("photo", "video") or not q.strip():
        raise HTTPException(422, "bad search")
    await ai_turn(request, uid, ("find", uid), 150, 15)                      # before anything is asked: the words themselves may go to Gemini
    gem = (lambda parts, n: agents_team._gemini(parts, n, fast=True, wait=10)) if GEMINI_KEY else None
    q = re.sub(r"[^A-Za-z0-9 -]", " ", await run_in_threadpool(finder.english, q[:300], gem)).strip()[:60]
    if not q:
        raise HTTPException(422, "bad search")
    try:
        sk = [str(x) for x in json.loads(skip)][:50]
    except Exception:  # noqa: BLE001
        sk = []
    try:
        got = await run_in_threadpool(finder.find, what, q, sk, gem, re.sub(r"[^\x20-\x7e]", " ", want[:200]).strip() if what == "photo" else "")
    except RuntimeError as e:
        raise HTTPException(502, "library: " + str(e)[:60])
    if not got:
        raise HTTPException(410, "nothing found")
    return Response(got[0], media_type=got[1], headers={"X-Found": finder.header(got[2])})


@app.post("/enhance")
async def enhance_start(request: Request, init_data: str = Form(...), media: UploadFile = File(...), tg: int = Form(0),
                        size: str = Form("4k"), look: str = Form("natural"), caption: str = Form(""), wm: str = Form("")):
    """✨ 3.1 the app's «حسّن»: one photo or one video, made up to 4K on this server. 3.3: size «orig» = colours only;
    wm (the owner only: his own videos, the marks of the AI tools he used) takes a watermark off."""
    uid = check_request(request, init_data)
    wm = wm if wm in ("auto", "tl", "tr", "bl", "br", "bc") else None
    if wm and not is_owner(uid):
        raise HTTPException(403, "the watermark remover is the owner's")
    if not enhance_ok():
        raise HTTPException(503, "«حسّن» is off on this server")
    sweep()
    why = limit_reason(uid)
    if why:
        raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
    data = await media.read(MAX_VIDEO + 1)
    if len(data) > MAX_VIDEO:
        raise HTTPException(413, "over 40 MB")
    photo = is_image(data)
    if not photo and not is_video(data):
        raise HTTPException(415, "a jpg/png photo or an mp4/mov/webm video")
    return {"id": await run_in_threadpool(create_enh_job, uid, data, photo, size=size, look=look, tg=bool(tg) and uid > 0, caption=caption,
                                 wm=None if photo else wm)}


@app.post("/captions")
async def captions_start(request: Request, init_data: str = Form(...), media: UploadFile = File(...), tg: int = Form(0),
                         style: str = Form("tiktok"), zoom: int = Form(0), title: str = Form(""), caption: str = Form("")):
    """✍️ 3.5 the app's «كتابة»: the words heard, corrected in Tunisian and written on the video; 🎞️ zoom and a title."""
    uid = check_request(request, init_data)
    if not cap_ok():
        raise HTTPException(503, "«كتابة» is off on this server")
    sweep()
    why = limit_reason(uid)
    if why:
        raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
    data = await media.read(MAX_VIDEO + 1)
    if len(data) > MAX_VIDEO:
        raise HTTPException(413, "over 40 MB")
    if not is_video(data):
        raise HTTPException(415, "an mp4/mov/webm video")
    return {"id": await run_in_threadpool(create_cap_job, uid, data, style=style, zoom=bool(zoom), title=title, tg=bool(tg) and uid > 0,
                                 chat=uid if tg and uid > 0 else None, caption=caption)}


@app.post("/captions/{jid}/again")
def captions_again(jid: str, request: Request, init_data: str = Form(...), lines: str = Form(...), tg: int = Form(0),
                   style: str = Form(""), zoom: int = Form(-1), title: Optional[str] = Form(None)):
    """✏️ His corrected lines on the same video: only drawn again (the voice is not heard again), so it is quick."""
    uid = check_request(request, init_data)
    j = own(jid, uid)
    if j.get("kind") != "captions" or not j.get("cap_segs"):
        raise HTTPException(409, "this is not a captions video, or it isn't finished")
    try:
        got = json.loads(lines)
        assert isinstance(got, list)
    except Exception:  # noqa: BLE001
        got = [x for x in str(lines).splitlines()]
    src = Path(j["dir"]) / "video.in"
    if not src.exists():
        raise HTTPException(410, "the video was cleared from the server: send it again")
    why = limit_reason(uid)
    if why:
        raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
    new = create_cap_job(uid, src.read_bytes(), style=style or j.get("style", "tiktok"),
                         zoom=j.get("zoom") if zoom < 0 else bool(zoom), title=j.get("title", "") if title is None else title,
                         tg=bool(tg) and uid > 0, chat=uid if tg and uid > 0 else None,
                         caption="✅ ✍️ كتابة مصلّحة · تصويرة تحيا", lines=got, segs=j["cap_segs"], parent=jid)
    return {"id": new}


@app.post("/voice/ref")
async def voice_ref_set(request: Request, init_data: str = Form(...), media: UploadFile = File(...)):
    """🎙️ 3.6: the owner's reference: 10 to 60 seconds of him talking normally, once."""
    uid = owner_only(check_request(request, init_data))
    data = await media.read(MAX_IN + 1)
    if len(data) > MAX_IN or len(data) < 2000:
        raise HTTPException(413, "the recording must be under 15 MB")
    new = _av_dir(uid) / "voice_ref.new"                  # 6.12: looked at first; a bad file no longer takes the good one's place
    try:
        new.write_bytes(data)
        await run_in_threadpool(MD.check, new, MD.VOICE, LONGEST)
        sec = media_seconds(new)
        if sec and sec < 5:
            raise HTTPException(422, "too short: at least 10 seconds")
        os.replace(new, _av_dir(uid) / "voice_ref.in")
    finally:
        new.unlink(missing_ok=True)
    try:
        import lipsync_agent as agent
        agent.db_push([], "voice reference saved")
    except Exception:  # noqa: BLE001
        pass
    return {"ok": True, "seconds": round(sec or 0, 1)}


@app.post("/voice")
async def voice_start(request: Request, init_data: str = Form(...), media: UploadFile = File(...), tg: int = Form(0),
                      caption: str = Form("")):
    """🎙️ 3.6 «صوتي»: a voice (or a video's sound) in the owner's voice."""
    uid = owner_only(check_request(request, init_data))
    if not voice_ok():
        raise HTTPException(503, "«صوتي» is off on this server")
    if voice_ref(uid) is None:
        raise HTTPException(409, "record your reference voice first")
    why = limit_reason(uid)
    if why:
        raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
    data = await media.read(MAX_VIDEO + 1)
    if len(data) > MAX_VIDEO:
        raise HTTPException(413, "over 40 MB")
    return {"id": await run_in_threadpool(create_voice_job, uid, data, tg=bool(tg), chat=uid if tg else None, caption=caption)}


CONSENT_KEY = "✅ الوجه متاعي ولا عندي الإذن"
CONSENT_TXT = ("✋ قبل ما نبداو: تنجم تخدم كان بوجهك انت، ولا بوجه واحد عطاك الإذن. ما تستعملوش باش تخلّي حد يقول حاجة "
               "ما قالهاش. الفيديوات اللي يحكي فيها وجه تخرج بعلامة صغيرة «AI».")
consented: set = set()


def need_consent(uid, consent):
    """3.2: a face is made to say new words only by someone who says it is theirs or that they have the permission."""
    if is_owner(uid) or consent or uid in consented:
        consented.add(uid) if consent else None
        return
    raise HTTPException(428, "consent needed")


def enhance_ok() -> bool:
    try:
        import enhance  # noqa: F401
        return lipsync_ok()
    except Exception:  # noqa: BLE001
        return False


def limit_reason(uid: int) -> str:
    """Why this person can't start a video now ('' = they can). 3.2: the owner has room; everyone else shares the free
    CPU fairly: one at a time, a few a day, and guests a few a day per place too (a new pass doesn't give more)."""
    lim, now = limits(uid), time.time()
    with _door:
        on = [j["user"] for j in list(jobs.values()) if j["state"] in ("queued", "working") and not j.get("cancel")]
        if on.count(uid) >= lim["busy"]:
            return "busy"
        q = made[uid]
        while q and now - q[0] > 86400:
            q.popleft()
        if len(q) >= lim["day"]:
            return "day"
        if not is_owner(uid):
            if guard.days.full(guard.wants("job", uid < 0, (place_of.get(uid) or ("",))[0])):
                return "day"
            if sum(1 for u in on if not is_owner(u)) >= guard.QUEUE:
                return "busy"
    return ""


def create_job(uid: int, img: bytes, aud: bytes, seed=1, head=None, tg=False, caption="", chat=None, status_msg=None,
               kind="talk", hands=False, move=None, driver=None, secs=5) -> str:
    jid = secrets.token_urlsafe(12)
    d = WORK / jid
    files_in(d, ("video.in", img, MD.VIDEO, LONGEST) if kind == "lipsync" and not hands else ("photo.in", img, MD.PHOTO, 0),
             *([("voice.in", aud, MD.VOICE, LONGEST)] if aud or kind != "move" else []), *([("motion.in", driver, MD.VIDEO, LONGEST)] if driver else []))
    now = time.time()
    register(jid, {"move": move, "secs": secs, "user": uid, "state": "queued", "progress": 0.0, "dir": str(d), "created": now,
                 "seed": max(0, min(10**6, int(seed))), "head": None if head is None else max(0.0, min(1.5, float(head))),
                 "tg": bool(tg), "caption": caption[:1000], "chat": chat, "status_msg": status_msg, "id": jid,
                 "kind": kind, "hands": hands, "log": ["📥 وصل الفيديو والصوت" if kind == "lipsync" and not hands else "📥 وصلت التصويرة" if kind == "move" else "📥 وصلت التصويرة والصوت"]})
    todo.put(jid)
    return jid


def _kept(jid: str, uid: int):
    """3.3.1: after a restart the jobs in memory are gone, but a finished video kept in «خدماتي» is still there."""
    if jid in jobs or uid <= 0:
        return None
    try:
        import vault
        if not vault.has(uid, jid):
            return None
        meta = vault.items(uid).get(jid) or {}
        return meta
    except Exception:  # noqa: BLE001
        return None


@app.get("/render/{jid}")
def render_status(jid: str, request: Request, x_init_data: str = Header("")):
    uid = check_request(request, x_init_data)
    kept = _kept(jid, uid)
    if kept is not None:
        return {"state": "done", "progress": 1.0, "ahead": 0, "seconds": 0, "error": None, "where": "kept",
                "sent": True, "send_error": None, "review": None, "try": 1, "sending": False, "tries": 1,
                "dl": None, "watch": None, "kept": True}
    j = own(jid, uid)
    ahead = sum(1 for k, o in jobs.items() if o["state"] == "queued" and o["created"] < j["created"])
    took = (j.get("finished") or time.time()) - j.get("started", time.time())
    return {"state": j["state"], "progress": round(j["progress"], 3), "ahead": ahead,
            "seconds": round(took), "error": j.get("error"), "where": j.get("where"),
            "sent": bool(j.get("sent")), "send_error": j.get("send_error"), "review": j.get("review"), "try": j.get("try", 1), "sending": bool(j.get("sending")),
            "tries": j.get("tries", 1), "dl": f"/dl/{jid}/{dl_sig(jid)}" if j["state"] == "done" else None,
            "watch": f"/watch/{jid}/{watch_sig(jid)}" if str(j.get("kind", "")).startswith("lipsync") or j.get("kind") == "move"
            or (j.get("kind") == "enhance" and not j.get("photo")) or j.get("kind") == "captions" else None,
            "watch_key": talk_key(jid, uid) or None, "caps": j.get("caps") if j.get("kind") == "captions" else None,
            "now": j.get("now"), "steps": list(j.get("log") or [])[-8:]}


def dl_sig(jid: str) -> str:
    """A link the phone's Telegram can download the video from without the app's headers (Telegram.WebApp.downloadFile).
    Unguessable, made from the bot key; it ends by itself (guard.py), and the video itself goes after six hours."""
    return guard.sign("dl", jid)


@app.api_route("/dl/{jid}/{sig}", methods=["GET", "HEAD"])      # 5.9: Telegram may ask first what it is
def download(jid: str, sig: str):
    j = jobs.get(jid)
    if not BOT_TOKEN or not j or j["state"] != "done" or not guard.signed("dl", jid, sig):
        raise HTTPException(404, "no such video")
    if j.get("link") and time.time() - j["finished"] > KEEP_S:      # to the hour, also when nobody came to tidy up
        raise HTTPException(404, "this address has ended")
    ext = Path(j["out"]).suffix
    return FileResponse(j["out"], media_type=FILES_OUT.get(ext, "video/mp4"), headers={"Access-Control-Allow-Origin": "https://web.telegram.org"}, filename={".jpg": "taswira-4k.jpg", ".m4a": "taswira-sawti.m4a"}.get(ext, "taswira" + (ext or ".mp4")))


@app.get("/render/{jid}/video")
def render_video(jid: str, request: Request, x_init_data: str = Header("")):
    uid = check_request(request, x_init_data)
    kept = _kept(jid, uid)
    if kept is not None:
        import vault
        name = kept.get("file") or "out.mp4"
        p = vault.local(uid, jid, name)
        if not p:
            raise HTTPException(404, "no such video")
        return FileResponse(p, media_type="video/webm" if name.endswith(".webm") else "video/mp4", filename="taswira.mp4")
    j = own(jid, uid)
    if j["state"] != "done":
        raise HTTPException(409, "not ready")
    if str(j["out"]).endswith(".jpg"):
        return FileResponse(j["out"], media_type="image/jpeg", filename="taswira-4k.jpg")
    if str(j["out"]).endswith(".m4a"):
        return FileResponse(j["out"], media_type="audio/mp4", filename="taswira-sawti.m4a")
    return FileResponse(j["out"], media_type="video/mp4", filename="taswira.mp4")


@app.delete("/render/{jid}")
def render_cancel(jid: str, request: Request, x_init_data: str = Header("")):
    j = own(jid, check_request(request, x_init_data))
    j["cancel"] = True
    if j["state"] == "queued":
        j.update(state="failed", error="cancelled", finished=time.time())
    return {"ok": True}


# ---------------------------------------------------------------------------------------------------------------
# 📂 «خدماتي»: every finished video is kept in a private dataset on the person's Hugging Face account (vault.py),
# so it outlives the server's six hours and its restarts. The app lists them with the videos being made now, and can
# watch, download, make again or delete each one. Only the person who made a video sees it.
# ---------------------------------------------------------------------------------------------------------------
def mark_ai(job: dict):
    """3.2: a small «AI» in the corner and a note in the file, on talking videos made for anyone but the owner, so a
    video made from someone's face can't pass for a real recording."""
    try:
        out = Path(job["out"])
        if out.suffix != ".mp4" or not out.exists():
            return
        font = Path(__file__).parent / "Cairo-Bold.ttf"
        tmp = out.with_name("marked.mp4")
        vf = (f"drawtext=fontfile='{font}':text='AI':fontcolor=white@0.85:fontsize=h/22:box=1:boxcolor=black@0.35:"
              "boxborderw=8:x=w*0.04:y=h-th-h*0.04")
        MD.run([L_ffmpeg(), "-v", "error", "-y", "-i", str(out), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-metadata", "comment=AI-generated with Taswira Tahya",
                        "-movflags", "+faststart", str(tmp)], check=True, timeout=900)
        os.replace(tmp, out)
    except Exception as e:  # noqa: BLE001
        print("[mark] not marked:", str(e)[:160], flush=True)


def L_ffmpeg() -> str:
    try:
        import lipsync
        return lipsync.FF
    except Exception:  # noqa: BLE001
        return "ffmpeg"


def keep_video(job: dict):
    """Only the owner's own: whoever calls this, another person's video never goes into the owner's dataset."""
    if os.environ.get("VAULT", "on").strip().lower() == "off" or not job.get("out") or not is_owner(job.get("user")):
        return

    def go():
        try:
            import vault
            vault.keep(job)
        except Exception as e:  # noqa: BLE001
            print("[vault] not kept:", e, flush=True)
    threading.Thread(target=go, daemon=True).start()


def start_vault():
    if os.environ.get("VAULT", "on").strip().lower() == "off":
        return
    try:
        import vault
        vault.start()
    except Exception as e:  # noqa: BLE001
        print("[vault] not started:", e, flush=True)


threading.Thread(target=start_vault, daemon=True).start()


def gate_start():
    """6.12 The owner's open sessions come back, and the server learns how many proxies stand before it (guard.py)."""
    try:
        sessions_start()
    except Exception as e:  # noqa: BLE001
        print("[sessions] not read:", type(e).__name__, str(e)[:100], flush=True)
        sessions.load(WORK / "owner.json")
    if os.environ.get("SPACE_HOST", "").strip() and not FAKE_RENDER:
        guard.probe(os.environ["SPACE_HOST"].strip())


threading.Thread(target=gate_start, daemon=True).start()


def vault_sig(uid: int, jid: str) -> str:
    return guard.sign("vault", f"{uid}:{jid}")


def vault_links(uid: int, jid: str, meta: dict) -> dict:
    base = f"/v/{uid}/{jid}/{vault_sig(uid, jid)}"
    return {"video": base + "/video", "thumb": base + "/thumb" if meta.get("thumb") else None}


JOB_TITLE = {"lipsync": "👄 يحكي فيديو", "lipsync_fix": "🔧 نسخة مصلّحة", "talk": "🗣️ تصويرة تحكي", "upload": "📤 من التطبيق",
             "move": "🎬 تصويرة تتحرّك", "captions": "✍️ كتابة وموشن", "voice": "🎙️ صوتي", "enhance": "✨ حسّن 4K"}


@app.get("/mine")
def mine(request: Request, x_init_data: str = Header("")):
    uid = check_request(request, x_init_data)
    import vault
    kept = []
    if is_owner(uid):
        vault.start()
    for jid, m in (sorted(vault.items(uid).items(), key=lambda kv: -(kv[1].get("finished") or 0)) if is_owner(uid) else []):
        kept.append(dict(m, **vault_links(uid, jid, m), **({"watch": watch_url(jid)} if m.get("stages") else {})))
    now = []
    for jid, j in sorted(jobs.items(), key=lambda kv: -kv[1].get("created", 0)):
        if j["user"] != uid or (is_owner(uid) and vault.has(uid, jid)) or j.get("hidden"):
            continue
        if j["state"] == "failed" and (j.get("error") == "cancelled" or time.time() - j.get("finished", 0) > KEEP_S):
            continue
        kind = j.get("kind") or ("upload" if j.get("upload") else "talk")
        ahead = sum(1 for o in jobs.values() if o["state"] == "queued" and o["created"] < j["created"])
        now.append({"id": jid, "kind": kind, "title": JOB_TITLE.get(kind, "🎬 فيديو"), "state": j["state"],
                    "progress": round(j.get("progress", 0.0), 3), "step": j.get("now") or "", "ahead": ahead,
                    "created": j.get("created"), "error": j.get("error"), "saving": j["state"] == "done",
                    "score": (j.get("review") or {}).get("score"),
                    "watch": watch_url(jid) if kind.startswith("lipsync") else None,
                    "dl": f"/dl/{jid}/{dl_sig(jid)}" if j["state"] == "done" else None})
    return JSONResponse({"now": now, "kept": kept, "vault": vault.state() if is_owner(uid) else "owner only"},
                        headers={"Cache-Control": "no-store"})


@app.get("/v/{uid}/{jid}/{sig}/{what}")
def vault_file(uid: int, jid: str, sig: str, what: str):
    if not BOT_TOKEN or what not in ("video", "thumb") or not guard.signed("vault", f"{uid}:{jid}", sig):
        raise HTTPException(404, "no such video")
    import vault
    m = vault.items(uid).get(jid)
    if not m:
        raise HTTPException(404, "no such video")
    name = m.get("file", "out.mp4") if what == "video" else "thumb.jpg"
    f = vault.local(uid, jid, name)
    if not f:
        raise HTTPException(503, "the video can't be brought from your dataset now, try again")
    if what == "thumb":
        return FileResponse(f, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})
    webm = name.endswith(".webm")
    return FileResponse(f, media_type="video/webm" if webm else "video/mp4",
                        filename=f"taswira-{jid[:6]}.{'webm' if webm else 'mp4'}")


@app.delete("/mine/{jid}")
def mine_delete(jid: str, request: Request, x_init_data: str = Header("")):
    uid = check_request(request, x_init_data)
    import vault
    gone = vault.remove(uid, jid)
    j = jobs.get(jid)
    if j and j["user"] == uid:
        if j["state"] in ("queued", "working"):
            j["cancel"] = True
            if j["state"] == "queued":
                j.update(state="failed", error="cancelled", finished=time.time())
        j["hidden"] = j["gone"] = True          # 6.12: its files too, now (or as soon as the engine lets go of them)
        drop(jid)
        gone = True
    if not gone:
        raise HTTPException(404, "no such video")
    return {"ok": True}


@app.post("/mine/{jid}/again")
def mine_again(jid: str, request: Request, init_data: str = Form(...), tg: int = Form(0)):
    """Makes a kept video again from the same photo or video and voice (a new try; the old one stays)."""
    uid = check_request(request, init_data)
    import vault
    m = vault.items(uid).get(jid)
    j = jobs.get(jid) if jobs.get(jid, {}).get("user") == uid else None
    kind = (m or {}).get("kind") or (j or {}).get("kind") or "talk"
    if kind == "upload":
        raise HTTPException(409, "this video was made on the phone, it can't be made again here")
    if kind == "captions":                                   # 3.5: heard and written again from the same video
        if not cap_ok():
            raise HTTPException(503, "«كتابة» is off on this server")
        why = limit_reason(uid)
        if why:
            raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
        src = (Path(j["dir"]) / "video.in") if j and (Path(j["dir"]) / "video.in").exists() else (vault.local(uid, jid, "video.in") if m else None)
        if not src:
            raise HTTPException(410, "what this video was made from wasn't kept")
        return {"id": create_cap_job(uid, Path(src).read_bytes(), style=(j or m or {}).get("style", "tiktok"),
                                     zoom=bool((j or {}).get("zoom")), title=(j or {}).get("title", ""),
                                     tg=bool(tg) and uid > 0, chat=uid if tg else None)}
    lip = kind.startswith("lipsync")
    if lip and not lipsync_ok() or not lip and not engine_ok():
        raise HTTPException(503, "the video engine is off on this server")
    why = limit_reason(uid)
    if why:
        raise HTTPException(429, "two videos are already waiting" if why == "busy" else "too many videos today")
    src_name = "video.in" if lip else "photo.in"

    def bring(name):
        if j:
            d = Path(j.get("parent_dir") or j["dir"])
            if (d / name).exists():
                return (d / name).read_bytes()
        f = vault.local(uid, jid, name) if m else None
        return f.read_bytes() if f else None
    a, v = bring(src_name), bring("voice.in")
    if not a or not v:
        raise HTTPException(410, "what this video was made from wasn't kept")
    new = create_job(uid, a, v, seed=secrets.randbelow(10**6), tg=bool(tg) and uid > 0, chat=uid if tg else None,
                     kind="lipsync" if lip else "talk")
    jobs[new]["log"].append("🔁 نعاودو من نفس الفيديو والصوت" if lip else "🔁 نعاودو من نفس التصويرة والصوت")
    if lip:
        last_lipsync[uid] = new
    return {"id": new}



# ---------------------------------------------------------------------------------------------------------------
# 💬 Rabyebot in Telegram: answers, has a button that opens the app, and makes a video from a photo and a voice
# message sent straight to the chat (nothing runs on the phone). One message in the chat shows, step by step, what the
# server is doing and how far it is, like a progress list, and is updated every minute.
# This server never calls Telegram (Hugging Face blocks it): the Cloudflare bridge (telegram-bridge.js) brings each
# message here (/hook/update, /hook/file), runs the answers, and every minute takes finished videos and progress
# (/hook/outbox). Only private chats; the same people as the app.
# ---------------------------------------------------------------------------------------------------------------
APP_URL = os.environ.get("APP_URL", "https://rabye87.github.io/taswira-tahya/").strip()
BOT_CHAT = os.environ.get("BOT_CHAT", "on").strip().lower() != "off"
pending: dict = {}                                    # user -> {"photo": bytes, "t": time} or {"video": bytes, "t": time}
last_lipsync: dict = {}                               # user -> their last «يحكي فيديو» job (what a chat fix applies to)
wanted: dict = {}                                     # (user, kind) -> time a file was asked of the bridge
seen_updates: deque = deque(maxlen=300)               # Telegram may send an update twice
outbox: deque = deque()                               # Telegram calls waiting for the bridge
shown: dict = {}                                      # job -> progress text last put in the chat
bot_state = {"seen": 0.0, "note": ""}                 # seen: last time the bridge called

TXT_START = ("👋 مرحبا بيك في «تصويرة تحيا»!\n\n"
             "نردّ أي تصويرة وجه تحكي بصوتك:\n"
             "1️⃣ ابعثلي تصويرة وجه واضحة 📸\n"
             "2️⃣ ومبعد رسالة صوتية 🎤 (حتى {sec} ثانية)\n"
             "3️⃣ نخدم الفيديو في السرفار، ونكتبلك هوني شنوّة نعمل ووين وصلت بالنسبة المئوية، ونبعثهولك كي يكمل.\n\n"
             "👄 وإلا ابعثلي فيديو فيه وجه، ومبعد صوت: نركّبو الصوت على الفيديو والفم يمشي معاه.\n"
             "🔬 وإلا ابعثلي أي فيديو عجبك واضغط «قلّد الفيديو هذا»: نصنعلك واحد كيفو.\n"
             "تنجم تسكّر Telegram وأنا نخدم.\n\n"
             "🎨 ولا اكتب «رسّام: ...» وقلّي شنوّة نرسملك بالكود.\n\n"
             "ولا حلّ التطبيق الكامل من البوطون اللوطة 👇")
TXT_PUBLIC = ("👋 مرحبا بيك في «تصويرة تحيا»! بلاش، وما يلزمك حتى حساب.\n\n"
              "🗣️ تصويرة تحكي: ابعث تصويرة وجه 📸، ومبعد رسالة صوتية 🎤 (حتى {sec} ثانية)\n"
              "👄 فيديو يحكي بصوت جديد: ابعث فيديو فيه وجه 🎬، ومبعد الصوت\n"
              "🔬 قلّد فيديو: ابعث أي فيديو عجبك واضغط «قلّد الفيديو هذا»، نصنعلك واحد كيفو\n"
              "✨ حسّن: ابعث تصويرة ولا فيديو واكتب معاه «حسّن»، يطلع حتى 4K وملوّن\n"
              "🎨 تلوين برك: اكتب «لوّن» (ولا «لوّن سينما»، «لوّن دافي»)\n"
              "🧑 avatar: ابعث تصويرتك ولا فيديو قصير مع كلمة «avatar» مرّة وحدة، ومبعد كل صوت يحكي بيه\n\n"
              "⏳ نكتبلك كل خطوة ونبعثلك النتيجة هوني. تنجم تسكّر Telegram وأنا نخدم.\n"
              "🔒 اللي تبعثو يتفسخ وحدو من السرفار بعد 6 سوايع (الـ avatar بعد أسبوع)، وحتى واحد آخر ما يشوفو. باش نسمعو ونراجعو نستعملو Gemini متاع Google.\n\n"
              "ولا حلّ التطبيق من البوطون اللوطة 👇")
TXT_HELP = ("🧭 كيفاش:\n"
            "📸 ابعث تصويرة الوجه (قدّام، ضوء باهي، فم مسكّر)\n"
            "🎤 ومبعد رسالة صوتية حتى {sec} ثانية\n"
            "👄 ولا: ابعث فيديو (حتى 15 MB) ومبعد الصوت، والفم يمشي مع الصوت\n"
            "🔬 ولا: ابعث أي فيديو عجبك واضغط «قلّد الفيديو هذا»، نصنعلك واحد كيفو\n"
            "⏳ الفيديو ياخذ دقايق، ونكتبلك كل خطوة والنسبة المئوية\n"
            "👁️📏 فريق العونين يتفرّج في كل فيديو ويعاودو كي ما يطلعش طبيعي\n"
            "✨ ابعث تصويرة ولا فيديو واكتب معاه «حسّن»: يطلع حتى 4K، ملوّن، والوجه مصلّح\n"            "🎨 «لوّن»: التلوين برك بنفس الحجم · 🧽 «حسّن واترمارك» (ولا «… تحت يمين»): يفسخ العلامة من فيديوك\n"
            "🧑 تصويرتك ولا فيديو مع «avatar»: يتحفظ في الداتا المسكّرة متاعك، و«/avatar» قبل أي صوت\n"
            "🎨 «رسّام: جمل في الصحراء»: يرسم بالكود، يوريك اللقطات، ومبعد الفيديو. «رسّام» وحدها: وين وصل\n"
            "🔑 «/app»: الرابط متاعك باش التطبيق يعرفك برّا Telegram زادة\n"
            "🧠 ابعث فيديو تحكي فيه واكتب معاه «تعلّم»: الـ agent يتعلّم منو\n"
            "📂 كل فيديو يكمل يتحفظ في بلاصة مسكّرة متاعك، ما يتفسخش\n\n"
            "📊 كل ليلة على 9 نبعثلك شنوّة تعلّم الـ agent ونسخة من الداتابيز متاعو\n"
            "👐 اكتب «يديه»، ابعث تصويرة ومبعد الصوت: يحكي ويحرّك يديه، ومع كل فيديو يتعلّم\n"
            "💾 باش ترجّع الداتا: ابعث النسخة (agent-db) هوني بـ forward، كل الأجزاء\n"
            "🎬🧠🤖📏 أربعة agents (المخرج، الـ agent المفتوح، Gemini والقيّاس) يتناقشو على كلامك وعلى كل فيديو\n"
            "💬 احكي معاهم: «/team كلامك» هوني، ولا 🏗️ الفريق في التطبيق، ولا تحت المراحل متاع كل فيديو\n"
            "🏗️ كل نهار يتلاقاو كيف المقاولين ويحسّنو وحدهم. يستنّاوك كان في الكود الجديد\n\n"
            "/new فيديو جديد · /copy قلّد فيديو · /enhance حسّن 4K · /captions كتابة وموشن · /voice صوتي · /videos خدماتي · /brain شنوّة تعلّم · /report التقرير توّا · /team المقاولين · /work الورشة · /help المعاونة")


def hook_key() -> str:
    """The key the bridge shows on every call: made from the bot key, so only someone who has it can call /hook."""
    return hmac.new(BOT_TOKEN.encode(), b"taswira-hook", hashlib.sha256).hexdigest()


def hook_key2() -> str:
    """The same for Telegram's own server (telegram/): another key, which that project gets by itself, once (/hook/link)."""
    return hmac.new(BOT_TOKEN.encode(), b"taswira-hook-telegram", hashlib.sha256).hexdigest()


_link = {"h": "", "end": 0.0, "bad": 0}                 # the word that opens /hook/link: its SHA-256, until when, how many wrong ones came


def link_word() -> str:
    w = secrets.token_urlsafe(32)
    _link.update(h=hashlib.sha256(w.encode()).hexdigest(), end=time.time() + 3600, bad=0)
    return w


def _cloud_key():
    import cloud
    cloud.KEY = hook_key if BOT_TOKEN else None


_cloud_key()


def bridge_ok() -> bool:
    return bool(BOT_TOKEN) and time.time() - bot_state["seen"] < 180


def check_hook(key: str):
    if not BOT_TOKEN or not (same(key or "", hook_key()) or same(key or "", hook_key2())):
        raise HTTPException(403, "not allowed")
    bot_state["seen"] = time.time()


def mine_url() -> str:
    return APP_URL + ("&" if "?" in APP_URL else "?") + "open=mine"


def app_button(text="🎬 حلّ التطبيق"):
    return {"inline_keyboard": [[{"text": text, "web_app": {"url": APP_URL}}]]}


# 5.8 🔬 a video sent to the bot can be copied: its button opens the app, which takes that same video from here and starts by itself
COPY_ASK = re.compile(r"(?:^|\s)و?[يتن]?قلد|هندس[هة] عكسي|(?:اعمل|اصنع|اخدم|نحب|هات)(?:لي|ي)? (?:(?:فيديو|فيدو|فديو|اشهار|كليب|فيلم|حاج[هة]|واحد) ){0,2}(?:كيفو|(?:كيف|كيما|مثل) ?(?:هذا|هاذا|هكا|ال))|(?:^|\s)(?:copy|copie|remake)(?:\s|$)")
copies: dict = {}                                     # (user, its mark) -> (a video sent here, its time): the button of a video opens that very one


def plain_ar(t: str) -> str:
    return re.sub("[أإآ]", "ا", re.sub("[\u064b-\u0652\u0640]", "", t or "")).strip().lower()


def keep_copy(uid: int, data: bytes) -> str:
    mark = hashlib.sha256(data).hexdigest()[:12]
    copies.pop((uid, mark), None)
    copies[(uid, mark)] = (data, time.time())
    for k in [k for k, (_, t) in list(copies.items()) if time.time() - t > 6 * 3600] + list(copies)[:-10]:
        copies.pop(k, None)
    return mark


def last_copy(uid: int) -> str:
    return next((k[1] for k, (_, t) in reversed(list(copies.items())) if k[0] == uid and time.time() - t < 6 * 3600), "")


def copy_button(text="🔬 قلّد الفيديو هذا", mark=""):
    page = re.sub(r"[^/]+\.html$", "", APP_URL.split("?")[0].split("#")[0]).rstrip("/") + "/studio.html?open=copy"
    return {"inline_keyboard": [[{"text": text, "web_app": {"url": page + (f"&v={mark}" if mark else "")}}]]}


@app.post("/copy/video")
def copy_video(request: Request, init_data: str = Form(...), v: str = Form("")):
    """A video that this person sent to the bot, for their own app only. Never another one in its place."""
    uid = check_request(request, init_data)
    got = copies.get((uid, v or last_copy(uid)))
    if not got or time.time() - got[1] > 6 * 3600:
        raise HTTPException(410, "no video")
    return Response(got[0], media_type="video/mp4", headers={"Cache-Control": "no-store"})


def say(acts: list, chat: int, text: str, markup=None, ack: Optional[str] = None):
    d = {"chat_id": chat, "text": text}
    if markup:
        d["reply_markup"] = markup
    a = {"method": "sendMessage", "params": d}
    if ack:
        a["ack"] = ack
    acts.append(a)


def is_image(b: bytes) -> bool:
    return b[:3] == b"\xff\xd8\xff" or b[:8] == b"\x89PNG\r\n\x1a\n" or (b[:4] == b"RIFF" and b[8:12] == b"WEBP")


cap_req: dict = {}                                     # user -> the captions style asked with the video on its way
vc_wait: dict = {}                                     # owner -> ("ref" | "go", time) after «صوتي مرجع» / «صوتي»


def cap_go(uid: int, cid: int, data: bytes, opts: dict, acts: list, parent=None, lines=None, segs=None):
    sweep()
    why = limit_reason(uid)
    if why:
        say(acts, cid, "⏳ عندك جوج خدمات يتعملو توّا. استنّى يكملو." if why == "busy" else "⏳ عملت برشا خدمات اليوم. نكمّلو غدوة.")
        return
    jid = create_cap_job(uid, data, style=opts.get("style", "tiktok"), zoom=opts.get("zoom", False),
                         title=opts.get("title", ""), tg=True, chat=cid, parent=parent, lines=lines, segs=segs,
                         caption="✅ ✍️ كتابة" + (" · 🎞️ موشن" if opts.get("zoom") else "") + " · 🖥️ تعملت على سرفارك · تصويرة تحيا")
    jobs[jid]["status_wait"] = True
    shown[jid] = progress_text(jobs[jid])
    say(acts, cid, shown[jid], watch_button(jid), ack=f"status:{jid}")


def cap_chat(uid: int, cid: int, text: str, acts: list) -> bool:
    """«كتابة:» + lines: his corrected words on the last captions video. «كتابة» alone: on the video just made."""
    body = re.sub(r"^\s*(✍️\s*)?(كتابة|كتابه|اكتب|/captions|/cap)\s*[:：]?", "", text, count=1).strip()
    cj = jobs.get(last_cap.get(uid, ""))
    if body and "\n" in text and cj and cj.get("cap_segs") and (Path(cj["dir"]) / "video.in").exists():
        lines = [x.strip(" •-") for x in body.splitlines() if x.strip(" •-")]
        cap_go(uid, cid, (Path(cj["dir"]) / "video.in").read_bytes(), {"style": cj.get("style"), "zoom": cj.get("zoom"),
               "title": cj.get("title", "")}, acts, parent=cj["id"], lines=lines, segs=cj["cap_segs"])
        return True
    lj = jobs.get(last_lipsync.get(uid, ""))
    if lj and lj["state"] == "done" and lj.get("out") and Path(lj["out"]).exists() and time.time() - lj.get("finished", 0) < 6 * 3600:
        cap_go(uid, cid, Path(lj["out"]).read_bytes(), cap_opts(text), acts, parent=lj["id"])
        return True
    say(acts, cid, "✍️ ابعثلي فيديو واكتب معاه «كتابة»: نسمعو الكلام ونكتبوه عليه بالتونسي.\n"
                   "🎞️ زيد «موشن» باش يعمل zoom في كل جملة، و«عنوان: ...» باش يحطّ عنوان في الأول.\n"
                   "🎨 «صندوق» = الكتابة على خلفية، «بسيط» = بلا ألوان.")
    return True


def enh_go(uid: int, cid: int, data: bytes, photo: bool, opts: dict, acts: list, parent=None):
    sweep()
    why = limit_reason(uid)
    if why:
        say(acts, cid, "⏳ عندك جوج خدمات يتعملو توّا. استنّى يكملو." if why == "busy" else "⏳ عملت برشا خدمات اليوم. نكمّلو غدوة.")
        return
    size = opts.get("size", "4k")
    wm = opts.get("wm") if is_owner(uid) and not photo else None
    jid = create_enh_job(uid, data, photo, size=size, look=opts.get("look", "natural"), tg=True, chat=cid, parent=parent,
                         caption=("✅ 🎨 تلوين" if size == "orig" else "✅ ✨ حسّن " + size.upper())
                         + (" · 🧽 بلا watermark" if wm else "") + " · 🖥️ تعمل على سرفارك · تصويرة تحيا", wm=wm)
    jobs[jid]["status_wait"] = True
    shown[jid] = progress_text(jobs[jid])
    say(acts, cid, shown[jid], None if photo else watch_button(jid), ack=f"status:{jid}")


def enh_chat(uid: int, cid: int, text: str, acts: list):
    """✨ «حسّن» by its button or its word: the video just made, else how to send one."""
    if not enhance_ok():
        say(acts, cid, "⚠️ «حسّن» موش خدّام توّا في السرفار.")
        return
    lj = jobs.get(last_lipsync.get(uid, ""))
    if text != "/enhance" and not text.startswith("/hd") and lj and lj["state"] == "done" and lj.get("out") \
            and Path(lj["out"]).exists() and time.time() - lj.get("finished", 0) < 6 * 3600:
        enh_go(uid, cid, Path(lj["out"]).read_bytes(), False, enh_opts(text), acts, parent=lj["id"])
        return
    say(acts, cid, "✨ «حسّن»: ابعثلي تصويرة ولا فيديو (حتى 15 MB) واكتب معاه «حسّن».\n"
                   "نطلّعوه حتى 4K، نلوّنوه تلوين احترافي، ونصلّحو الوجه والضغط والنويز.\n"
                   "🎨 تحب look آخر؟ زيد «سينما» ولا «دافي» في الكلام. «2K» ولا «HD» أسرع.\n"
                   f"⏱️ الفيديو 4K ياخذ حوالي دقيقتين ونص لكل ثانية (حتى {int(ENH_SEC)} ثانية). الـ 2K قريب النص.")


AV_WORDS = ("avatar", "افاتار", "أفاتار", "/avatar")


def _av_dir(uid: int) -> Path:
    """3.3 🧑 the avatar: the owner's is kept in his private database (it comes back after a restart); anyone else's
    only on this server, until it restarts or for a week without use (tidy)."""
    if is_owner(uid):
        import lipsync_agent as agent
        d = Path(agent.memory().folder) / "global" / "avatar"
    else:
        d = WORK / "avatars" / str(abs(uid))
    d.mkdir(parents=True, exist_ok=True)
    return d


def avatar_get(uid: int):
    try:
        d = _av_dir(uid)
        kind = (d / "kind.txt").read_text().strip()
        if kind in ("photo", "video") and (d / "avatar.bin").exists():
            os.utime(d / "avatar.bin")
            return kind, (d / "avatar.bin").read_bytes()
    except Exception:  # noqa: BLE001
        pass
    return None


def avatar_set(uid: int, kind: str, data: bytes):
    d = _av_dir(uid)
    (d / "avatar.bin").write_bytes(data)
    (d / "kind.txt").write_text(kind)
    if is_owner(uid):
        try:
            import lipsync_agent as agent
            agent.db_push([], "avatar saved")
        except Exception:  # noqa: BLE001
            pass


def on_message(m: dict, acts: list) -> Optional[dict]:
    """Answers one chat message. Returns the file the bridge should bring, when the message carries one."""
    chat = m.get("chat") or {}
    if chat.get("type") != "private":
        return None
    uid, cid = (m.get("from") or {}).get("id"), chat.get("id")
    if not isinstance(uid, int) or not isinstance(cid, int):
        return None
    if ALLOWED_USERS and uid not in ALLOWED_USERS:
        say(acts, cid, "🔒 البوت هذا خاص.")
        return None
    sec = int(MAX_AUDIO_SEC)
    text = (m.get("text") or "").strip()
    if is_owner(uid) and lib_message(uid, cid, m, text, acts):
        f = lib_media(m)
        if not f:
            return None
        wanted[(uid, "libfile")] = time.time()
        return {"file_id": f["file_id"], "kind": "libfile", "uid": uid, "chat": cid}
    if text.startswith("/start"):
        pending.pop(uid, None)
        if is_owner(uid):
            say(acts, cid, TXT_START.format(sec=sec) + f"\n\n🆔 رقمك في Telegram: {uid}", app_button())
        else:
            say(acts, cid, TXT_PUBLIC.format(sec=sec), app_button())
            if uid not in consented:
                say(acts, cid, CONSENT_TXT, {"keyboard": [[{"text": CONSENT_KEY}]], "resize_keyboard": True, "one_time_keyboard": True})
        return None
    if text.startswith("/avatar") or text in ("🧑", "avatar", "افاتار", "أفاتار"):
        av = avatar_get(uid)
        if not av:
            say(acts, cid, "🧑 الـ avatar: ابعثلي تصويرتك ولا فيديو قصير ليك، واكتب معاه «avatar». يتحفظ، ومبعد كل صوت تبعثو يحكي بيه.")
            return None
        if not is_owner(uid) and uid not in consented:
            say(acts, cid, CONSENT_TXT, {"keyboard": [[{"text": CONSENT_KEY}]], "resize_keyboard": True, "one_time_keyboard": True})
            return None
        pending[uid] = {av[0]: av[1], "t": time.time()}
        say(acts, cid, "🧑 الـ avatar حاضر. ابعثلي الصوت (رسالة صوتية ولا ملف)، ويحكي بيه.")
        return None
    if text.startswith("/help"):
        say(acts, cid, (TXT_HELP if is_owner(uid) else TXT_PUBLIC).format(sec=sec), app_button())
        return None
    if is_owner(uid) and (text.startswith("/app") or text in ("🔑", "التطبيق برا", "التطبيق برّا")):
        url = APP_URL.split("#")[0] + "#k=c." + sessions.code(uid)        # in the fragment: never sent to any server
        say(acts, cid, "🔑 هذا الرابط متاعك انت وحدك: حلّو في Chrome ولا أي متصفّح، والتطبيق يعرفك كمولى برّا Telegram زادة "
                       "(الفريق، الحدود متاعك، وكل فيديو يوصلك هوني). ما تبعثوش لحد.\n\n"
                       "⏱️ يخدم مرّة وحدة وفي ربع ساعة. تحب متصفّح آخر؟ عاود ابعث /app. تحب تسكّر كل الأجهزة؟ ابعث /logout.",
            {"inline_keyboard": [[{"text": "🔑 حلّ التطبيق", "url": url}]]})
        return None
    if is_owner(uid) and cid == uid and text.startswith("/telegram"):       # the move to Telegram's free server (telegram/tgcloud/lib/space.js)
        acts.append({"method": "setMyCommands", "params": {"scope": {"type": "chat", "chat_id": cid}, "language_code": "eo", "commands": [{"command": "link", "description": link_word()}]}})
        say(acts, cid, "✈️ حاضر. البوت مستعدّ يتنقل لسرفار Telegram. عندنا ساعة، قول لـ Claude: «بعثت /telegram».")
        return None
    if is_owner(uid) and text.startswith("/logout"):
        n = sessions.close_all()
        say(acts, cid, f"🔒 سكّرنا التطبيق في الأجهزة الكل ({n}). اللي كان محلول في Telegram: سكّرو وعاود حلّو. باش تدخل من متصفّح، ابعث /app.")
        return None
    if is_owner(uid) and text and director_on():                       # 10.0 🎬 «مخرج: ...», «اخلقلي فيديو على ...», its keys, and «بدّل: ...» when a film was the last thing shown
        import makhrej_bot
        if (makhrej_bot.ORDER.match(text) or len(text) >= 90 or not COPY_ASK.search(plain_ar(text))) and makhrej_bot.on_text(cid, text, lambda t, markup=None: say(acts, cid, t, markup)):
            return None
    if is_owner(uid) and text and painter_on():                        # 7.0 🎨 «رسّام: ...», its four keys, «بدّل: ...»
        import painter_bot
        if painter_bot.on_text(cid, text, lambda t, markup=None: say(acts, cid, t, markup)):
            return None
    if is_owner(uid) and text and coder_on():                          # 7.2 👷 «مهندس: ...», his keys under a repair
        import coder_bot
        if coder_bot.on_text(cid, text, lambda t, markup=None: say(acts, cid, t, markup)):
            return None
    if is_owner(uid) and (text.startswith("/library") or text in ("📚", "مكتبة", "المكتبة")):
        lib_wait[uid] = time.time()
        threading.Thread(target=lib_status, args=(cid, text), daemon=True).start()
        return None
    if is_owner(uid) and (text.startswith("/brain") or text in ("🧠", "شنوة تعلمت", "شنوّة تعلّمت")):
        threading.Thread(target=brain, args=(cid,), daemon=True).start()
        threading.Thread(target=report_owner, args=(uid,), daemon=True).start()
        return None
    if is_owner(uid) and (text.startswith("/report") or text in ("تقرير", "📊")):
        threading.Thread(target=report_owner, args=(uid,), daemon=True).start()
        threading.Thread(target=send_report, args=(cid, True), daemon=True).start()
        return None
    if is_owner(uid) and (text.startswith("/work") or text in ("الورشة", "🏗️ الورشة", "ورشة")):
        try:
            import contractors
            import lipsync_agent as agent
            say(acts, cid, contractors.workshop(agent.memory())[:3900])
        except Exception as e:  # noqa: BLE001
            say(acts, cid, "⚠️ ما نجّمتش نحلّ الورشة: " + str(e)[:80])
        return None
    words = re.sub(r"^(/team(@\w+)?|للفريق|لفريق|يا فريق|فريق)\s*[:،,]?\s*", "", text) if re.match(
        r"^(/team(@\w+)?\s+\S|للفريق|لفريق|يا فريق|فريق\s*[:،,])", text) else ""
    if words and is_owner(uid):
        try:
            team_start(uid, words, chat=cid)
            say(acts, cid, "💬 وصل كلامك للفريق: 🎬 المخرج، 🧠 الـ agent المفتوح، 🤖 Gemini و📏 القيّاس. نكتبلك كل واحد شنوّة قال.")
        except HTTPException:
            say(acts, cid, "⏳ الفريق قاعد يتناقش توّا على حاجة أخرى. عاود ابعثلهم بعد دقيقة.")
        return None
    if is_owner(uid) and (text.startswith("/team") or text in ("🏗️", "المقاولين")):
        threading.Thread(target=team_meeting, args=(cid, True), daemon=True).start()
        threading.Thread(target=report_owner, args=(uid,), daemon=True).start()
        say(acts, cid, "🏗️ نعيّط للمقاولين: نكتبلك كل مرحلة كيف تصير (شنوّة قراو، شنوّة قال كل واحد، شنوّة اقترحو).\n"
                           "📒 الورشة الكل (اللي عملوه وحلّوه): /work")
        return None
    if is_owner(uid) and text and (text.startswith("✅") or text.startswith("❌") or text.startswith("موافق") or text.startswith("لا ")):
        try:
            import contractors
            import lipsync_agent as agent
            r = contractors.answer(agent.memory(), text, team_video_fix(uid))
        except Exception as e:  # noqa: BLE001
            r = "⚠️ ما نجّمتش نقرا الاقتراحات: " + str(e)[:80]
        if r:
            say(acts, cid, r, {"remove_keyboard": True})
            return None
    if text.startswith("/videos") or text in ("📂", "خدماتي", "فيديواتي", "فيديوهاتي"):
        say(acts, cid, "📂 كل الفيديوات اللي عملتهم محفوظين في بلاصة مسكّرة في حساب Hugging Face متاعك، ما يتفسخو كان كي "
                       "تفسخهم انت. حلّهم من هوني: تتفرّج، تنزّل، تعاود، ولا تفسخ.",
            {"inline_keyboard": [[{"text": "📂 خدماتي", "web_app": {"url": mine_url()}}]]})
        return None
    if is_owner(uid) and (text.startswith("/learn")):
        say(acts, cid, "🧠 ابعثلي فيديو تحكي فيه (حتى 15 MB) واكتب معاه في الكلام «تعلّم».\n"
                       "الـ agent يتعلّم منو كيفاش الصوت يحلّ الفم، ويحفظ وجهك باش يرسمو خير.\n"
                       "👀 وزيد يتفرّج وحدو على أفلام ووثائقيات ملك عام كي السرفار فارغ.")
        return None
    if text.startswith("/copy") or (text and len(text) < 90 and COPY_ASK.search(plain_ar(text)) and not re.search("حرك|صوت|بدن", plain_ar(text))):
        mark = last_copy(uid)
        say(acts, cid, "🔬 اضغط الزرّ: التطبيق يتحلّ ويبدا يقلّد في آخر فيديو بعثتو." if mark else
            "🔬 ابعثلي الفيديو هوني، ولا اضغط الزرّ واختارو من تليفونك.", copy_button(mark=mark) if mark else copy_button("🔬 قلّد فيديو"))
        return None
    if text.startswith("/new"):
        pending.pop(uid, None)
        say(acts, cid, "📸 ابعثلي تصويرة الوجه.")
        return None
    if text in PV_KEYS and preview_answer(uid, cid, text, acts):
        return None
    if is_owner(uid) and voice_ok() and (text.startswith("/voice") or re.match(r"^\s*(🎙️\s*)?صوتي", text or "")):
        ref = "مرجع" in text or "/voiceref" in text
        vc_wait[uid] = ("ref" if ref else "go", time.time())
        say(acts, cid, "🎙️ ابعثلي توّا رسالة صوتية من 20 ثانية تحكي فيها عادي، في بلاصة هادية. هذي تولّي المرجع متاع صوتك." if ref
            else ("🎙️ ابعثلي الصوت (ولا الفيديو) اللي تحبّو يولّي بصوتك." if voice_ref(uid) else
                  "🎙️ قبل كل شي سجّل صوتك مرّة: ابعث «صوتي مرجع» ومبعد رسالة صوتية من 20 ثانية."))
        if not ref and not voice_ref(uid):
            vc_wait.pop(uid, None)
        return None
    if cap_ok() and (text.startswith("/captions") or text.startswith("/cap") or re.match(r"^\s*(✍️\s*)?(كتابة|كتابه)\s*[:：]", text)
                     or (text and len(text.split()) <= 4 and cap_wanted(text) and not enh_wanted(text))):
        cap_chat(uid, cid, text, acts)
        return None
    if text.startswith("/enhance") or text.startswith("/hd") or text == ENH_KEY or (
            text and len(text.split()) <= 4 and enh_wanted(text)):
        enh_chat(uid, cid, text, acts)
        return None
    if text == CONSENT_KEY:
        consented.add(uid)
        say(acts, cid, "🙏 مرسي. توّا ابعثلي تصويرة الوجه ولا فيديو، ومبعد الصوت.", {"remove_keyboard": True})
        return None
    if is_owner(uid) and (text.startswith("/update") or text.startswith(NEWER)):
        if not server_idle():
            say(acts, cid, "⏳ فمّا فيديو يتعمل توّا. كي يكمل ابعث /update.")
        else:
            say(acts, cid, "🔄 نجيب آخر نسخة، نتثبّت من كل ملف، ونعاود نحلّ. استنّى دقيقتين ومبعد ابعث /start." + ("" if updates.pinned() else "\n\n" + OLD_DOOR))

            def go():
                time.sleep(3)
                why = take_update()
                return tell(cid, why) if why else restart()
            threading.Thread(target=go, daemon=True).start()
        return None
    if is_owner(uid) and text and len(text) < 20 and hands_wanted(text):
        p = pending.get(uid)
        if p and "photo" in p and time.time() - p["t"] < 6 * 3600:
            p["hands"] = True
            say(acts, cid, "👐 باهي، يحكي بيديه. 🎤 توّا ابعثلي الصوت.")
        else:
            hands_wait[uid] = time.time()
            say(acts, cid, "👐 ابعثلي تصويرة اليدين فيها هابطين وباينين (من الوسط لفوق ولا البدن الكل)، ومبعد الصوت.")
        return None
    if is_owner(uid) and text and not text.startswith("/") and lipsync_talk(uid, cid, text, None, acts):
        return None
    photo = None
    if m.get("photo"):
        photo = max(m["photo"], key=lambda p: p.get("file_size") or p.get("width", 0))
    elif (m.get("document") or {}).get("mime_type", "").startswith("image/"):
        photo = m["document"]
    if photo:
        if (photo.get("file_size") or 0) > MAX_IN:
            say(acts, cid, "⚠️ التصويرة كبيرة برشا (أكثر من 15 MB).")
            return None
        if any(w in (m.get("caption") or "").lower() for w in AV_WORDS):
            say(acts, cid, "📥 التصويرة وصلت، نحفظوها avatar...")
            wanted[(uid, "avphoto")] = time.time()
            return {"file_id": photo["file_id"], "kind": "avphoto", "uid": uid, "chat": cid}
        if enh_wanted(m.get("caption") or ""):
            if not enhance_ok():
                say(acts, cid, "⚠️ «حسّن» موش خدّام توّا في السرفار.")
                return None
            enh_req[uid] = enh_opts(m.get("caption") or "")
            say(acts, cid, "📥 التصويرة وصلت، نحسّنوها...")
            wanted[(uid, "enhphoto")] = time.time()
            return {"file_id": photo["file_id"], "kind": "enhphoto", "uid": uid, "chat": cid}
        pending.pop(uid, None)
        if is_owner(uid) and hands_wanted(m.get("caption") or ""):
            hands_wait[uid] = time.time()
        say(acts, cid, "📥 التصويرة وصلت، نثبّت فيها...")
        wanted[(uid, "photo")] = time.time()
        return {"file_id": photo["file_id"], "kind": "photo", "uid": uid, "chat": cid}
    doc = m.get("document") or {}
    if re.fullmatch(r"taswira-data-[0-9a-f]{16}\.zip", doc.get("file_name") or "") and (doc.get("file_size") or 0) <= MAX_IN:
        wanted[(uid, "dbpack")] = time.time()                # 8.1 a pack of the person's own data comes back
        return {"file_id": doc["file_id"], "kind": "dbpack", "uid": uid, "chat": cid}
    if is_owner(uid) and doc.get("file_name"):
        if painter_on() and re.fullmatch(r"rassam-\d{4}-\d\d-\d\d[\w() -]{0,12}\.zip", doc["file_name"]):
            if (doc.get("file_size") or 0) > MAX_IN:
                say(acts, cid, "⚠️ الملف أكبر من 15 MB والجسر ما يهبّطوش.")
                return None
            say(acts, cid, "💾 نسخة الرسّام وصلت، نثبّتو فيها ونرجّعوها...")
            wanted[(uid, "rasfile")] = time.time()
            return {"file_id": doc["file_id"], "kind": "rasfile", "uid": uid, "chat": cid}
        if (doc.get("file_size") or 0) <= MAX_IN and db_part(uid, doc, m.get("caption") or ""):
            wanted[(uid, "dbfile")] = time.time()
            return {"file_id": doc["file_id"], "kind": "dbfile", "uid": uid, "chat": cid}
        if doc["file_name"].startswith("agent-db-"):
            say(acts, cid, "⚠️ النسخة هاذي أكبر من 15 MB والجسر ما يهبّطهاش. النسخ الجدد يتقصّو أصغر.")
            return None
    audio = m.get("voice") or m.get("audio") or (doc if doc.get("mime_type", "").startswith("audio/") else None)
    w = vc_wait.get(uid)
    if (audio or m.get("video") or m.get("video_note")) and w and time.time() - w[1] < 900 and is_owner(uid):
        vc_wait.pop(uid, None)
        f = audio or m.get("video") or m.get("video_note")
        if (f.get("file_size") or 0) > MAX_IN:
            say(acts, cid, "⚠️ الملف كبير برشا (أكثر من 15 MB).")
            return None
        kind = "vcref" if w[0] == "ref" else "vcgo"
        say(acts, cid, "📥 وصل، نحفظوه مرجع صوتك..." if kind == "vcref" else "📥 وصل، نحوّلوه لصوتك...")
        wanted[(uid, kind)] = time.time()
        return {"file_id": f["file_id"], "kind": kind, "uid": uid, "chat": cid}
    if audio:
        p = pending.get(uid)
        lj = jobs.get(last_lipsync.get(uid, ""))
        if is_owner(uid) and (not p or time.time() - p["t"] > 6 * 3600) and lj and lj["state"] == "done"                 and time.time() - lj.get("finished", 0) < 3 * 3600:
            say(acts, cid, "🎧 سمعتك، نفهم شنوّة تحب نصلّح...")
            wanted[(uid, "talk")] = time.time()
            return {"file_id": audio["file_id"], "kind": "talk", "uid": uid, "chat": cid}
        if not p or time.time() - p["t"] > 6 * 3600:
            av = avatar_get(uid)                             # 3.3 🧑 nothing waiting: the saved avatar speaks
            if not av:
                say(acts, cid, "📸 ابعثلي تصويرة الوجه (ولا 🎬 فيديو) قبل، ومبعد الصوت.\n🧑 ولا خلّي avatar مرّة وحدة: تصويرتك مع كلمة «avatar».")
                return None
            p = pending[uid] = {av[0]: av[1], "t": time.time()}
        if not is_owner(uid) and uid not in consented:
            say(acts, cid, CONSENT_TXT, {"keyboard": [[{"text": CONSENT_KEY}]], "resize_keyboard": True, "one_time_keyboard": True})
            return None
        if "video" in p and not lipsync_ok():
            say(acts, cid, "⚠️ «يحكي فيديو» موش خدّام توّا في السرفار.")
            return None
        if "photo" in p and not engine_ok():
            say(acts, cid, "⚠️ محرّك الفيديو موش خدّام توّا في السرفار.")
            return None
        why = limit_reason(uid)
        if why:
            say(acts, cid, "⏳ عندك جوج فيديوات يتعملو توّا. استنّى يكملو." if why == "busy" else "⏳ عملت برشا فيديوات اليوم. نكمّلو غدوة.")
            return None
        if (audio.get("file_size") or 0) > MAX_IN:
            say(acts, cid, "⚠️ الصوت كبير برشا (أكثر من 15 MB).")
            return None
        wanted[(uid, "voice")] = time.time()
        return {"file_id": audio["file_id"], "kind": "voice", "uid": uid, "chat": cid}
    vid = m.get("video") or m.get("video_note") or (doc if doc.get("mime_type", "").startswith("video/") else None)
    if vid:
        if (vid.get("file_size") or 0) > MAX_IN:
            say(acts, cid, "⚠️ الفيديو أكبر من 15 MB، ما نجّمش نهبّطو من هوني.\n🔬 تحبّ تقلّدو؟ اضغط الزرّ واختارو من تليفونك، أي حجم.\n👄 تحبّو يحكي؟ قصّو وابعثو مرّة أخرى.",
                copy_button("🔬 قلّد فيديو"))
            return None
        cap = re.sub("[\u064b-\u0652]", "", (m.get("caption") or "")).lower()
        if COPY_ASK.search(plain_ar(m.get("caption") or "")):
            say(acts, cid, "📥 الفيديو وصل، نهبّطو فيه...")
            wanted[(uid, "copyvid")] = time.time()
            return {"file_id": vid["file_id"], "kind": "copyvid", "uid": uid, "chat": cid}
        if any(w in cap for w in AV_WORDS):
            say(acts, cid, "📥 الفيديو وصل، نحفظوه avatar...")
            wanted[(uid, "avvideo")] = time.time()
            return {"file_id": vid["file_id"], "kind": "avvideo", "uid": uid, "chat": cid}
        if cap_wanted(cap) and cap_ok():
            cap_req[uid] = cap_opts(m.get("caption") or "")
            say(acts, cid, "📥 الفيديو وصل، نسمعو الكلام ونكتبوه...")
            wanted[(uid, "capvid")] = time.time()
            return {"file_id": vid["file_id"], "kind": "capvid", "uid": uid, "chat": cid}
        if enh_wanted(cap):
            enh_req[uid] = enh_opts(cap)
            say(acts, cid, "📥 الفيديو وصل، نحسّنوه...")
            wanted[(uid, "enhvid")] = time.time()
            return {"file_id": vid["file_id"], "kind": "enhvid", "uid": uid, "chat": cid}
        if ("تعلم" in cap or "learn" in cap) and is_owner(uid):
            say(acts, cid, "🧠 الفيديو وصل، الـ agent باش يتعلّم منو ونقلّك كي يكمل.")
            wanted[(uid, "learnvid")] = time.time()
            return {"file_id": vid["file_id"], "kind": "learnvid", "uid": uid, "chat": cid}
        pending.pop(uid, None)
        say(acts, cid, "📥 الفيديو وصل، نثبّت فيه...")
        kind = "video" if lipsync_ok() else "copyvid"
        wanted[(uid, kind)] = time.time()
        return {"file_id": vid["file_id"], "kind": kind, "uid": uid, "chat": cid}
    if is_owner(uid) and text and not text.startswith("/") and GEMINI_KEY and mate_on():      # 6.9 anything else the owner writes is for their own agent
        import mate
        import studio
        if not studio.allowed(("chat", uid), True, 500, 40):
            say(acts, cid, "⏳ حكينا برشا اليوم. نكمّلو غدوة.")
            return None
        try:
            acts.append({"mate": mate.start(uid, text[:2000], {"place": "Telegram chat", "owner": True}, chat=cid).id})
        except RuntimeError:
            say(acts, cid, "⏳ مازلت نخدم في الطلب اللي قبل. نبعثلك جوابو ومبعد عاود ابعثلي هذا.")
        return None
    say(acts, cid, (TXT_HELP if is_owner(uid) else TXT_PUBLIC).format(sec=sec), app_button())
    return None


def on_file(uid: int, cid: int, kind: str, data: bytes, acts: list):
    """A photo or voice the bridge brought from Telegram, for a message answered just before."""
    if time.time() - wanted.pop((uid, kind), 0) > 600:
        return
    if not data or len(data) > MAX_IN:
        say(acts, cid, "⚠️ ما نجّمتش نهبّط الملف من Telegram. ابعثو مرّة أخرى.")
        return
    if kind == "dbpack":
        import chatdb
        n = chatdb.arrived(uid, data)
        say(acts, cid, f"✅ رجعو {n} حاجات. عاود حلّ المشروع في التطبيق." if n else "⚠️ حلّ التطبيق قبل (من الزرّ لوطى)، ومبعد عاود ابعث الملف هذا.", None if n else app_button())
        return
    if kind == "dbfile":
        if is_owner(uid):
            db_back(uid, cid, data, acts)
        return
    if kind == "rasfile":
        if is_owner(uid) and painter_on():
            import painter_bot
            threading.Thread(target=painter_bot.back, args=(cid, data), daemon=True).start()
        return
    if kind == "libfile":
        if is_owner(uid):
            say(acts, cid, "📥 وصل، نحطّوه في المكتبة...")
            threading.Thread(target=lib_file, args=(cid, data, lib_name.pop(uid, "")), daemon=True).start()
        return
    if kind == "talk":
        lipsync_talk(uid, cid, None, data, acts)
        return
    if kind in ("avphoto", "avvideo"):
        photo = kind == "avphoto"
        if not (is_image(data) if photo else is_video(data)):
            say(acts, cid, "⚠️ التصويرة لازمها jpg ولا png." if photo else "⚠️ الفيديو لازمو mp4 ولا mov.")
            return
        avatar_set(uid, "photo" if photo else "video", data)
        pending[uid] = {("photo" if photo else "video"): data, "t": time.time()}
        say(acts, cid, "✅ الـ avatar تحفظ" + (" في الداتا المسكّرة متاعك" if is_owner(uid) else "") +
            ".\n🎤 توّا ابعثلي أي صوت ويحكي بيه. ومن بعد، كل مرّة اكتب /avatar قبل الصوت.")
        if not is_owner(uid) and uid not in consented:
            say(acts, cid, CONSENT_TXT, {"keyboard": [[{"text": CONSENT_KEY}]], "resize_keyboard": True, "one_time_keyboard": True})
        return
    if kind in ("enhphoto", "enhvid"):
        photo = kind == "enhphoto"
        if not (is_image(data) if photo else is_video(data)):
            say(acts, cid, "⚠️ التصويرة لازمها jpg ولا png." if photo else "⚠️ الفيديو لازمو mp4 ولا mov.")
            return
        enh_go(uid, cid, data, photo, enh_req.pop(uid, {}), acts)
        return
    if kind == "vcref":
        (_av_dir(uid) / "voice_ref.in").write_bytes(data)
        say(acts, cid, "✅ صوتك تحفظ مرجع. توّا ابعث «صوتي» ومبعد أي صوت ولا فيديو، ويرجعلك بصوتك.")
        return
    if kind == "vcgo":
        if voice_ref(uid) is None:
            say(acts, cid, "🎙️ سجّل صوتك قبل: ابعث «صوتي مرجع».")
            return
        jid = create_voice_job(uid, data, tg=True, chat=cid, caption="✅ 🎙️ بصوتك · 🖥️ تعمل على سرفارك · تصويرة تحيا")
        jobs[jid]["status_wait"] = True
        shown[jid] = progress_text(jobs[jid])
        say(acts, cid, shown[jid], None, ack=f"status:{jid}")
        return
    if kind == "capvid":
        if not is_video(data):
            say(acts, cid, "⚠️ الفيديو لازمو mp4 ولا mov.")
            return
        cap_go(uid, cid, data, cap_req.pop(uid, {}), acts)
        return
    if kind == "learnvid":
        if not is_video(data):
            say(acts, cid, "⚠️ الفيديو لازمو mp4 ولا mov.")
            return
        threading.Thread(target=learn_video, args=(cid, data), daemon=True).start()
        return
    if kind in ("video", "copyvid"):
        if not is_video(data):
            say(acts, cid, "⚠️ الفيديو لازمو mp4 ولا mov.")
            return
        mark = keep_copy(uid, data)
        if kind == "copyvid":
            say(acts, cid, "✅ الفيديو وصل.\n🔬 اضغط الزرّ لوطى: التطبيق يتحلّ ويبدا يقلّد فيه وحدو.", copy_button(mark=mark))
            return
        pending[uid] = {"video": data, "t": time.time()}
        say(acts, cid, f"✅ الفيديو وصل. شنوّة نعملو بيه؟\n🔬 نعمل فيديو كيفو: اضغط الزرّ لوطى.\n👄 يحكي بصوت آخر: ابعثلي الصوت توّا (حتى {int(LIPSYNC_SEC)} ثانية).", copy_button(mark=mark))
        return
    if kind == "photo":
        if not is_image(data):
            say(acts, cid, "⚠️ التصويرة لازمها jpg ولا png.")
            return
        pending[uid] = {"photo": data, "t": time.time()}
        if is_owner(uid) and time.time() - hands_wait.pop(uid, 0) < 1800:
            pending[uid]["hands"] = True
            say(acts, cid, "✅ التصويرة جاهزة، ويحكي بيديه 👐\n🎤 توّا ابعثلي الصوت.")
            return
        say(acts, cid, ("👐 تحبّو يحكي بيديه؟ اكتب «يديه» قبل الصوت.\n" if is_owner(uid) else "") + f"✅ التصويرة جاهزة.\n🎤 توّا ابعثلي رسالة صوتية (حتى {int(MAX_AUDIO_SEC)} ثانية).")
        return
    p = pending.get(uid)
    if not p:
        say(acts, cid, "📸 ابعثلي تصويرة الوجه قبل، ومبعد الرسالة الصوتية.")
        return
    sweep()
    why = limit_reason(uid)
    if why:
        say(acts, cid, "⏳ عندك جوج فيديوات يتعملو توّا. استنّى يكملو." if why == "busy" else "⏳ عملت برشا فيديوات اليوم. نكمّلو غدوة.")
        return
    pending.pop(uid, None)
    if p.get("hands") and lipsync_ok():
        jid = create_job(uid, p["photo"], data, tg=True, chat=cid, kind="lipsync", hands=True,
                         caption="✅ 👐 يحكي بيديه · 🖥️ تعمل على سرفارك · تصويرة تحيا")
    elif "video" in p:
        jid = create_job(uid, p["video"], data, tg=True, chat=cid, kind="lipsync",
                         caption="✅ 👄 يحكي فيديو · 🖥️ تعمل على سرفارك · تصويرة تحيا")
    else:
        jid = create_job(uid, p["photo"], data, seed=int(time.time()) % 1000, tg=True, chat=cid,
                         caption="✅ 🗣️ يحكي · 🖥️ تعمل على سرفارك · تصويرة تحيا")
    jobs[jid]["status_wait"] = True
    shown[jid] = progress_text(jobs[jid])
    say(acts, cid, shown[jid], watch_button(jid) if jobs[jid]["kind"] == "lipsync" else None, ack=f"status:{jid}")


def progress_text(j: dict) -> str:
    """The chat's progress message: the share done, a bar, the steps done (✓), the step now (✱), the step left (○)."""
    if j["state"] == "failed":
        head = "✖️ تبطّل" if j.get("error") == "cancelled" else "❌ ما كمّلش"
        pct = None
    elif j["state"] == "done" and j.get("sent"):
        head, pct = ("✅ كملت! التصويرة تحت 👇" if j.get("photo") else "✅ كمل! الفيديو تحت 👇"), 100
    elif j["state"] == "done" and j.get("send_error"):
        head, pct = ("⚠️ التصويرة كملت، أما Telegram ما قبلش يبعثها. ابعثها مرّة أخرى." if j.get("photo") else
                     "⚠️ الفيديو كمل، أما Telegram ما قبلش يبعثو. ابعث /new وعاود."), 100
    else:
        pct = min(99, int(j["progress"] * 100)) if j["state"] == "working" else (99 if j["state"] == "done" else 0)
        head = f"{'👄 يحكي فيديو' if str(j.get('kind', '')).startswith('lipsync') else '✨ حسّن ' + j.get('size', '4k').upper() if j.get('kind') == 'enhance' else '✍️ كتابة' if j.get('kind') == 'captions' else '🎙️ صوتي' if j.get('kind') == 'voice' else '🎬 تصويرة تحيا'} · {pct}%"
    lines = [head]
    if pct is not None:
        full = pct // 10
        lines.append("▓" * full + "░" * (10 - full))
    lines.append("")
    lines += ["✓ " + x for x in j.get("log", [])]
    if j["state"] == "queued":
        ahead = sum(1 for o in jobs.values() if o["state"] == "queued" and o["created"] < j["created"])
        lines.append("✱ " + (f"⏳ في الصف ({ahead} قبلك)" if ahead else "⏳ نحضّرو..."))
    elif j["state"] == "failed":
        if j.get("now"):
            lines.append("✖ " + j["now"])
        if j.get("error") != "cancelled":
            lines.append("سبب: " + str(j.get("error", ""))[:120])
    elif j["state"] == "done" and (j.get("sent") or j.get("send_error")):
        if j.get("now"):
            lines.append(("✓ " if j.get("sent") else "✖ ") + j["now"])
    elif j.get("now"):
        now = j["now"]
        if j.get("now_pct") and j["state"] == "working" and (now.startswith("🎬") or now.startswith("👄")):
            now += f" … {pct}%"
        lines.append("✱ " + now)
    if not (j["state"] in ("done", "failed") and (j.get("sent") or j.get("send_error") or j["state"] == "failed")):
        if not (j.get("now") or "").startswith("📤"):
            lines.append("○ 📤 نبعثلك التصويرة" if j.get("photo") else "○ 📤 نبعثلك الفيديو")
    t0 = j.get("started") or j["created"]
    mins = round(((j.get("finished") or time.time()) - t0) / 60)
    lines += ["", f"⏱️ {mins} دق" + (" · تنجم تسكّر Telegram" if j["state"] in ("queued", "working") else "")]
    return "\n".join(lines)[:4000]


@app.post("/hook/update")
async def hook_update(request: Request, x_hook_key: str = Header("")):
    check_hook(x_hook_key)
    bridge_said(request)
    acts: list = []
    try:
        u = await request.json()
    except ValueError:
        return {"actions": acts}
    uid_ = u.get("update_id")
    if not BOT_CHAT or uid_ in seen_updates:
        return {"actions": acts}
    seen_updates.append(uid_)
    fetch = None
    if isinstance(u.get("message"), dict):
        try:
            fetch = on_message(u["message"], acts)
        except Exception as e:  # noqa: BLE001
            bot_state["note"] = "message: " + type(e).__name__
    for i, a in enumerate(acts):
        if "mate" in a:
            import mate
            from starlette.concurrency import run_in_threadpool
            acts[i] = await run_in_threadpool(mate.reply, mate.runs[a["mate"]])
    return {"actions": acts, "fetch": fetch}


@app.post("/hook/file")
async def hook_file(request: Request, kind: str, uid: int, chat: int, ok: int = 1, x_hook_key: str = Header("")):
    check_hook(x_hook_key)
    acts: list = []
    if kind not in ("photo", "voice", "video", "talk", "avphoto", "avvideo", "enhphoto", "enhvid", "learnvid", "capvid", "copyvid",
                    "vcref", "vcgo", "dbfile", "dbpack", "libfile", "rasfile"):
        return {"actions": acts}
    data = await request.body() if ok else b""
    try:
        await run_in_threadpool(on_file, uid, chat, kind, data[:MAX_IN + 1], acts)
    except Full as e:
        say(acts, chat, "⏳ " + str(e))
    except MD.Bad as e:
        bot_state["note"] = "file refused: " + str(e)
        say(acts, chat, "⚠️ الملف هذا ما ينجّمش يتقرا (خاسر ولا موش من النوع اللي نخدمو بيه). ابعث تصويرة jpg/png، فيديو mp4/mov، ولا صوت mp3/m4a/ogg/wav.")
    except Exception as e:  # noqa: BLE001
        bot_state["note"] = "file: " + type(e).__name__
    return {"actions": acts}


@app.post("/hook/ack")
async def hook_ack(request: Request, x_hook_key: str = Header("")):
    """What Telegram answered to a call the bridge made for this server."""
    check_hook(x_hook_key)
    try:
        a = await request.json()
    except ValueError:
        return {"ok": True}
    what, _, jid = str(a.get("ack", "")).partition(":")
    if what in ("db", "dbpin", "dblook"):                # 8.1 the person's data in their chat
        import chatdb
        from starlette.concurrency import run_in_threadpool
        u, _, key = jid.partition(":")
        if u.isdigit():
            f = {"db": lambda: chatdb.acked(int(u), key, bool(a.get("ok")), a), "dbpin": lambda: chatdb.pinned(int(u), key, bool(a.get("ok")), a), "dblook": lambda: chatdb.looked(int(u), a)}[what]
            await run_in_threadpool(f)
        return {"ok": True}
    if what == "lib":                                    # 4.5 a pack of the library is in Telegram (or was refused)
        import shelf
        from starlette.concurrency import run_in_threadpool
        await run_in_threadpool(shelf.acked, jid, bool(a.get("ok")))
        return {"ok": True}
    j = jobs.get(jid)
    if not j:
        return {"ok": True}
    if what == "status":
        j["status_wait"] = False
        if a.get("ok") and isinstance(a.get("message_id"), int):
            j["status_msg"] = a["message_id"]
    elif what == "sent":
        j["sending"] = False
        if a.get("ok"):
            j["sent"] = True
        else:  # Telegram's description is safe to keep; it never has the key
            j["send_error"] = str(a.get("description") or "telegram refused")[:200]
    return {"ok": True}


@app.post("/hook/link")
async def hook_link(request: Request):
    """Telegram's own server asks for its key, with the word that only the bot could read. Once, within the hour; five wrong words and it is over."""
    try:
        w = (await request.json()).get("word")
    except (ValueError, AttributeError):
        w = None
    ok = bool(BOT_TOKEN) and isinstance(w, str) and len(w) < 100 and time.time() < _link["end"] and _link["bad"] < 5 and same(hashlib.sha256(w.encode()).hexdigest(), _link["h"])
    if not ok:
        _link["bad"] += 1
        raise HTTPException(403, "not allowed")
    _link.update(h="", end=0.0)
    return {"key": hook_key2()}


@app.get("/hook/outbox")
async def hook_outbox(request: Request, wait: int = 0, x_hook_key: str = Header("")):
    """Every minute: finished videos to send, and the progress messages to bring up to date. 9.9.1 wait (bridge 4): it stands here until there is
    something, at most that many seconds, so a message goes at once and a question for the free GPU is taken at once (cloud.py)"""
    from starlette.concurrency import run_in_threadpool
    import cloud
    check_hook(x_hook_key)
    bridge_said(request)
    acts, till = await run_in_threadpool(_outbox_now), time.monotonic() + max(0, min(wait, 25))
    asks = cloud.waiting() if wait > 0 else []
    while not acts and not asks and time.monotonic() < till:
        await asyncio.sleep(.35)
        if await request.is_disconnected():                # nobody is there to take anything
            return {"actions": []}
        asks = cloud.waiting()
        if outbox:
            acts = await run_in_threadpool(_outbox_now)
    return {"actions": acts, **({"ask": asks, "held": True} if wait > 0 else {})}


@app.get("/hook/ask/{aid}")
def hook_ask(aid: str, x_hook_key: str = Header("")):
    """9.9.1 one question for the free GPU, as it must be asked; it is given once"""
    import cloud
    check_hook(x_hook_key)
    q = cloud.take(aid)
    if not q:
        raise HTTPException(404, "no such question")
    return Response(q[1], media_type=q[0])


@app.post("/hook/answer/{aid}")
async def hook_answer(aid: str, request: Request, status: int = 200, x_hook_key: str = Header("")):
    import cloud
    check_hook(x_hook_key)
    return {"ok": cloud.back(aid, status if 200 <= status <= 599 else 502, await request.body())}


def _outbox_now() -> list:
    """what goes to Telegram now"""
    sweep()
    acts = []
    while outbox and len(acts) < 10:
        acts.append(outbox.popleft())
    for jid, j in list(jobs.items()):
        if j.get("sending") and time.time() - j.get("queued_at", time.time()) > 900:
            j["sending"], j["send_error"] = False, "telegram didn't answer"
        if not j.get("status_msg") or not j.get("chat") or len(acts) >= 18:
            continue
        t = progress_text(j)
        if shown.get(jid) != t:
            shown[jid] = t
            ed = {"chat_id": j["chat"], "message_id": j["status_msg"], "text": t}
            if str(j.get("kind", "")).startswith("lipsync") and watch_button(jid):
                ed["reply_markup"] = watch_button(jid)      # an edit without it would take the button away
            acts.append({"method": "editMessageText", "params": ed})
        if j["state"] == "failed" or (j["state"] == "done" and (j.get("sent") or j.get("send_error"))):
            j["status_msg"] = None
            shown.pop(jid, None)
    return acts


COMMANDS = [{"command": "start", "description": "ابدا"},
            {"command": "new", "description": "فيديو جديد"},
            {"command": "copy", "description": "🔬 قلّد فيديو عجبك"},
            {"command": "hands", "description": "👐 تصويرة تحكي بيديها"},
            {"command": "videos", "description": "📂 خدماتي وفيديواتي"},
            {"command": "report", "description": "📊 شنوّة تعلّم الـ agent + نسخة الداتابيز"},
            {"command": "team", "description": "🏗️ اجتماع المقاولين توّا، مرحلة بمرحلة"},
            {"command": "work", "description": "📒 الورشة: شنوّة عملو، حكاو وحلّو"},
            {"command": "library", "description": "📚 المكتبة: زيد ملف وشوف قدّاش كبرت"},
            {"command": "help", "description": "كيفاش"}]


def owner_commands() -> list:
    """7.1 The owner's own list, in his chat alone: the painter first. The others don't see what they can't use"""
    more = [{"command": "draw", "description": "🎨 الرسّام: قلّو شنوّة يرسم بالكود"}] if painter_on() else []
    more += [{"command": "fix", "description": "👷 المهندس: شنوّة خسر وشنوّة تصلّح"}] if coder_on() else []
    return [{"method": "setMyCommands", "params": {"commands": more + COMMANDS, "scope": {"type": "chat", "chat_id": o}}} for o in sorted(OWNER_IDS)]


# the bridge asks for its set-up only when its page is opened: a new command must not wait for that
if BOT_TOKEN and BOT_CHAT:
    outbox.extend(owner_commands())


@app.post("/hook/setup")
def hook_setup(request: Request, x_hook_key: str = Header("")):
    """The bot's commands and its menu button that opens the app; the bridge sets them when it starts."""
    check_hook(x_hook_key)
    bridge_said(request)
    return {"actions": [
        {"method": "setMyCommands", "params": {"commands": COMMANDS}}, *owner_commands(),
        {"method": "setChatMenuButton", "params": {"menu_button": {"type": "web_app", "text": "🎬 تصويرة تحيا",
                                                                    "web_app": {"url": APP_URL}}}}]}


if coder_on():                                                     # 👷 8.2 the engineer: only once everything it is wired to exists
    threading.Thread(target=start_coder, daemon=True).start()
if GEMINI_KEY and os.environ.get("GROW", "on") != "off":            # 🌱 8.1 new effects, passages and colours, a little every night
    def _grow_loop():
        import forge
        import lipsync_agent
        import painter
        forge.loop(lipsync_agent.memory, painter._owner_ask, lib_gem, watch_idle, lambda: lipsync_agent.db_push([], "it grew by itself"))
    threading.Thread(target=_grow_loop, daemon=True).start()
if BOT_TOKEN and os.environ.get("CHATDB", "on") != "off":          # 8.1
    import chatdb as _cd
    _cd.send = chat_send
    threading.Thread(target=_cd.loop, args=(bridge_ok,), daemon=True).start()
    threading.Thread(target=_brain_home, daemon=True).start()
whole.set()
