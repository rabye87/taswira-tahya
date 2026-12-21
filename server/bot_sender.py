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
  AGENT_TRIES    optional. Most versions the agent makes of one video (default 2; each one costs minutes of CPU).
  APP_URL        optional. The app's address for the bot's buttons. Default https://rabye87.github.io/taswira-tahya/
  BOT_CHAT       optional. "off" stops the bot from answering in Telegram (it still sends the app's videos).
  TELEGRAM_API   optional. Address of a relay to Telegram's Bot API (telegram-relay.js on Cloudflare), for hosts that
                 block api.telegram.org, as Hugging Face Spaces do.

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
from typing import Optional
from urllib.parse import parse_qsl

import httpx
from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ALLOWED_USERS = {int(x) for x in os.environ.get("ALLOWED_USERS", "").replace(" ", "").split(",") if x.isdigit()}
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "https://rabye87.github.io").strip()
TELEGRAM_API = os.environ.get("TELEGRAM_API", "https://api.telegram.org").rstrip("/")  # a relay when the host blocks Telegram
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
    return {"ok": bool(BOT_TOKEN), "engine": bool(BOT_TOKEN) and engine_ok(), "service": "taswira-tahya server",
            "agent": bool(GEMINI_KEY), "chat": bot_state["polling"], "telegram": bot_state.get("reach"), "note": bot_state["note"]}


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
    out = d / f"out{job.get('try', 1)}.mp4"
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
_gem = {"model": None}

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
    subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-i", str(photo), "-vf", "scale=384:-2", str(d / "p.jpg")],
                   check=True, capture_output=True, timeout=60)
    out.append(base64.b64encode((d / "p.jpg").read_bytes()).decode())
    probe = subprocess.run([ffmpeg(), "-i", str(video)], capture_output=True, text=True, timeout=60).stderr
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
        subprocess.run([ffmpeg(), "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=384:-2", str(f)], check=True, capture_output=True, timeout=60)
        if f.exists():
            out.append(base64.b64encode(f.read_bytes()).decode())
    shutil.rmtree(d, ignore_errors=True)
    return out


def gemini_models(client) -> list:
    names = ["gemini-flash-latest", "gemini-2.5-flash"]
    try:
        r = client.get(f"{GEMINI_API}?pageSize=200", headers={"x-goog-api-key": GEMINI_KEY})
        for m in r.json().get("models", []):
            n = m.get("name", "").replace("models/", "")
            if "flash" in n and not any(x in n for x in ("image", "tts", "audio", "live", "embed")) \
                    and "generateContent" in m.get("supportedGenerationMethods", []) and n not in names:
                names.append(n)
    except Exception:  # noqa: BLE001
        pass
    return names


def review(video: Path, photo: Path) -> dict:
    """The agent's look at one video. {} when it can't look (no key, no answer)."""
    if not GEMINI_KEY:
        return {}
    try:
        imgs = frames_b64(video, photo)
    except Exception as e:  # noqa: BLE001
        return {"error": "frames: " + type(e).__name__}
    parts = [{"text": REVIEW_PROMPT}] + [{"inline_data": {"mime_type": "image/jpeg", "data": b}} for b in imgs]
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 800, "responseMimeType": "application/json"}}
    with httpx.Client(timeout=90) as client:
        models = [_gem["model"]] if _gem["model"] else gemini_models(client)
        for model in models:
            try:
                r = client.post(f"{GEMINI_API}/{model}:generateContent", headers={"x-goog-api-key": GEMINI_KEY}, json=body)
                if r.status_code in (400, 401, 403):
                    return {"error": f"gemini {r.status_code}"}  # the key itself is refused: don't try every model
                if r.status_code != 200:
                    continue
                text = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
                text = text[text.find("{"): text.rfind("}") + 1]
                j = json.loads(text)
                _gem["model"] = model
                act = j.get("action") if j.get("action") in ("accept", "calmer", "livelier", "retake") else "accept"
                return {"score": max(0.0, min(10.0, float(j.get("score", 5)))), "action": act,
                        "note": str(j.get("note", ""))[:200], "motion": j.get("motion"), "mouth": j.get("mouth")}
            except Exception:  # noqa: BLE001
                continue
    _gem["model"] = None
    return {"error": "gemini no answer"}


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


def make_best(job: dict) -> Path:
    """One video, or several when the agent asks for a fix; the best one wins."""
    head = job.get("head") if job.get("head") is not None else start_head()
    seed = job.get("seed", 1)
    tries = AGENT_TRIES if GEMINI_KEY else 1
    job["tries"] = tries
    best, best_r, last_fix, last_score = None, {}, None, None
    for t in range(1, tries + 1):
        job.update(**{"try": t, "head_now": head, "seed_now": seed, "p0": (t - 1) / tries, "pw": 1 / tries})
        out = render(job)
        r = review(out, Path(job["dir"]) / "photo.in") if GEMINI_KEY else {}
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
            c += f"\n🔁 العون عمل {r['tries']} نسخ وخلّالك الأحلى"
    return c


def worker():
    while True:
        jid = todo.get()
        job = jobs.get(jid)
        if not job or job.get("cancel"):
            continue
        job.update(state="working", started=time.time(), progress=0.0)
        try:
            job["out"] = str(make_best(job))
            job["sending"] = bool(job.get("tg"))
            job.update(state="done", progress=1.0, finished=time.time())
        except Exception as e:  # noqa: BLE001
            job.update(state="failed", error=str(e)[:300] if not job.get("cancel") else "cancelled", finished=time.time())
            continue
        if job.get("tg"):
            try:
                send_done(job)
            finally:
                job["sending"] = False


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
                            data={"chat_id": str(job.get("chat") or job["user"]), "caption": caption_for(job)[:1000], "supports_streaming": "true"},
                            files={"video": ("taswira.mp4", out.read_bytes(), "video/mp4")})
        j = r.json()
        if j.get("ok"):
            job["sent"] = True
        else:  # never keep the URL (it has the key): Telegram's description is safe
            job["send_error"] = str(j.get("description", r.status_code))[:200]
    except httpx.HTTPError:
        bot_state["reach"] = False
        job["send_error"] = "telegram unreachable"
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
                       voice: UploadFile = File(...), seed: int = Form(1), head: Optional[float] = Form(None),
                       tg: int = Form(0), caption: str = Form("")):
    uid = check_request(request, init_data)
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
    return {"id": create_job(uid, img, aud, seed=seed, head=head, tg=bool(tg), caption=caption)}


def limit_reason(uid: int) -> str:
    """Why this person can't start a video now ('' = they can)."""
    if sum(1 for j in jobs.values() if j["user"] == uid and j["state"] in ("queued", "working")) >= 2:
        return "busy"
    q = made[uid]
    now = time.time()
    while q and now - q[0] > 86400:
        q.popleft()
    return "day" if len(q) >= PER_DAY else ""


def create_job(uid: int, img: bytes, aud: bytes, seed=1, head=None, tg=False, caption="", chat=None, status_msg=None) -> str:
    jid = secrets.token_urlsafe(12)
    d = WORK / jid
    d.mkdir()
    (d / "photo.in").write_bytes(img)
    (d / "voice.in").write_bytes(aud)
    now = time.time()
    jobs[jid] = {"user": uid, "state": "queued", "progress": 0.0, "dir": str(d), "created": now,
                 "seed": max(0, min(10**6, int(seed))), "head": None if head is None else max(0.0, min(1.5, float(head))),
                 "tg": bool(tg), "caption": caption[:1000], "chat": chat, "status_msg": status_msg}
    made[uid].append(now)
    todo.put(jid)
    return jid


@app.get("/render/{jid}")
def render_status(jid: str, request: Request, x_init_data: str = Header("")):
    j = own(jid, check_request(request, x_init_data))
    ahead = sum(1 for k, o in jobs.items() if o["state"] == "queued" and o["created"] < j["created"])
    took = (j.get("finished") or time.time()) - j.get("started", time.time())
    return {"state": j["state"], "progress": round(j["progress"], 3), "ahead": ahead,
            "seconds": round(took), "error": j.get("error"), "where": j.get("where"),
            "sent": bool(j.get("sent")), "send_error": j.get("send_error"), "review": j.get("review"), "try": j.get("try", 1), "sending": bool(j.get("sending")),
            "tries": j.get("tries", 1), "dl": f"/dl/{jid}/{dl_sig(jid)}" if j["state"] == "done" else None}


def dl_sig(jid: str) -> str:
    """A link the phone's Telegram can download the video from without the app's headers (Telegram.WebApp.downloadFile).
    Unguessable, made from the bot key; it works as long as the server keeps the video (six hours)."""
    key = hashlib.sha256(b"taswira-dl:" + BOT_TOKEN.encode()).digest()
    return hmac.new(key, jid.encode(), hashlib.sha256).hexdigest()[:32]


@app.get("/dl/{jid}/{sig}")
def download(jid: str, sig: str):
    j = jobs.get(jid)
    if not BOT_TOKEN or not j or j["state"] != "done" or not hmac.compare_digest(sig, dl_sig(jid)):
        raise HTTPException(404, "no such video")
    return FileResponse(j["out"], media_type="video/mp4", filename="taswira.mp4")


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



# ---------------------------------------------------------------------------------------------------------------
# 💬 Rabyebot in Telegram: answers, has a button that opens the app, and makes a video from a photo and a voice
# message sent straight to the chat (nothing runs on the phone). It shows how far the video is by editing one message.
# Long polling, so nothing has to be set up at Telegram. Only private chats; the same people as the app.
# ---------------------------------------------------------------------------------------------------------------
APP_URL = os.environ.get("APP_URL", "https://rabye87.github.io/taswira-tahya/").strip()
BOT_CHAT = os.environ.get("BOT_CHAT", "on").strip().lower() != "off"
pending: dict = {}                                    # user -> {"photo": bytes, "t": time}
bot_state = {"polling": False, "note": "", "reach": None}  # reach: could the last call get to Telegram

TXT_START = ("👋 مرحبا بيك في «تصويرة تحيا»!\n\n"
             "نردّ أي تصويرة وجه تحكي بصوتك:\n"
             "1️⃣ ابعثلي تصويرة وجه واضحة 📸\n"
             "2️⃣ ومبعد رسالة صوتية 🎤 (حتى {sec} ثانية)\n"
             "3️⃣ نخدم الفيديو في السرفار ونبعثهولك هوني. تنجم تسكّر Telegram وأنا نخدم.\n\n"
             "ولا حلّ التطبيق الكامل من البوطون اللوطة 👇")
TXT_HELP = ("🧭 كيفاش:\n"
            "📸 ابعث تصويرة الوجه (قدّام، ضوء باهي، فم مسكّر)\n"
            "🎤 ومبعد رسالة صوتية حتى {sec} ثانية\n"
            "⏳ الفيديو ياخذ دقايق، ونوريك وين وصل\n"
            "🤖 العون الذكي يتفرّج فيه ويعاودو كي ما يطلعش طبيعي\n\n"
            "/new فيديو جديد · /help المعاونة")


def tg_call(method: str, data: Optional[dict] = None, files=None, timeout: float = 30):
    """One call to the Bot API. Never logs the URL (it has the key)."""
    try:
        with httpx.Client(timeout=timeout) as client:
            if files:
                r = client.post(f"{TELEGRAM_API}/bot{BOT_TOKEN}/{method}", data=data or {}, files=files)
            else:
                r = client.post(f"{TELEGRAM_API}/bot{BOT_TOKEN}/{method}", json=data or {})
    except httpx.HTTPError as e:
        bot_state["reach"] = False; bot_state["note"] = f"{method}: {type(e).__name__}"
        return {"ok": False, "description": "unreachable: " + type(e).__name__}
    bot_state["reach"] = True
    try:
        return r.json()
    except ValueError:
        return {"ok": False, "description": f"HTTP {r.status_code}"}


def app_button(text="🎬 حلّ التطبيق"):
    return {"inline_keyboard": [[{"text": text, "web_app": {"url": APP_URL}}]]}


def say(chat: int, text: str, markup=None) -> Optional[int]:
    d = {"chat_id": chat, "text": text}
    if markup:
        d["reply_markup"] = markup
    j = tg_call("sendMessage", d)
    return (j.get("result") or {}).get("message_id")


def tg_file(file_id: str, limit: int = MAX_IN) -> bytes:
    """Downloads a file someone sent to the bot (Telegram lets bots download up to 20 MB)."""
    j = tg_call("getFile", {"file_id": file_id})
    path = (j.get("result") or {}).get("file_path")
    if not path or (j["result"].get("file_size") or 0) > limit:
        raise ValueError("file")
    with httpx.Client(timeout=120) as client:
        r = client.get(f"{TELEGRAM_API}/file/bot{BOT_TOKEN}/{path}")
    if r.status_code != 200 or len(r.content) > limit:
        raise ValueError("file")
    return r.content


def is_image(b: bytes) -> bool:
    return b[:3] == b"\xff\xd8\xff" or b[:8] == b"\x89PNG\r\n\x1a\n" or (b[:4] == b"RIFF" and b[8:12] == b"WEBP")


def on_message(m: dict):
    chat = m.get("chat") or {}
    if chat.get("type") != "private":
        return
    uid, cid = (m.get("from") or {}).get("id"), chat.get("id")
    if not isinstance(uid, int):
        return
    if ALLOWED_USERS and uid not in ALLOWED_USERS:
        say(cid, "🔒 البوت هذا خاص.")
        return
    sec = int(MAX_AUDIO_SEC)
    text = (m.get("text") or "").strip()
    if text.startswith("/start"):
        pending.pop(uid, None)
        say(cid, TXT_START.format(sec=sec) + f"\n\n🆔 رقمك في Telegram: {uid}", app_button())
        return
    if text.startswith("/help"):
        say(cid, TXT_HELP.format(sec=sec), app_button())
        return
    if text.startswith("/new"):
        pending.pop(uid, None)
        say(cid, "📸 ابعثلي تصويرة الوجه.")
        return
    photo_id = None
    if m.get("photo"):
        photo_id = max(m["photo"], key=lambda p: p.get("file_size") or p.get("width", 0))["file_id"]
    elif (m.get("document") or {}).get("mime_type", "").startswith("image/"):
        photo_id = m["document"]["file_id"]
    if photo_id:
        try:
            img = tg_file(photo_id)
        except ValueError:
            say(cid, "⚠️ ما نجّمتش نهبّط التصويرة. ابعثها مرّة أخرى (أقل من 15 MB).")
            return
        if not is_image(img):
            say(cid, "⚠️ التصويرة لازمها jpg ولا png.")
            return
        pending[uid] = {"photo": img, "t": time.time()}
        say(cid, f"✅ التصويرة وصلت.\n🎤 توّا ابعثلي رسالة صوتية (حتى {sec} ثانية).")
        return
    audio = m.get("voice") or m.get("audio") or ((m.get("document") or {}) if (m.get("document") or {}).get("mime_type", "").startswith("audio/") else None)
    if audio:
        p = pending.get(uid)
        if not p or time.time() - p["t"] > 6 * 3600:
            say(cid, "📸 ابعثلي تصويرة الوجه قبل، ومبعد الرسالة الصوتية.")
            return
        if not engine_ok():
            say(cid, "⚠️ محرّك الفيديو موش خدّام توّا في السرفار.")
            return
        sweep()
        why = limit_reason(uid)
        if why:
            say(cid, "⏳ عندك جوج فيديوات يتعملو توّا. استنّى يكملو." if why == "busy" else "⏳ عملت برشا فيديوات اليوم. نكمّلو غدوة.")
            return
        try:
            aud = tg_file(audio["file_id"])
        except ValueError:
            say(cid, "⚠️ ما نجّمتش نهبّط الصوت. ابعثو مرّة أخرى.")
            return
        pending.pop(uid, None)
        mid = say(cid, "🎬 بديت نخدم الفيديو...\n⏳ ياخذ دقايق. تنجم تسكّر Telegram، نبعثهولك هوني كي يكمل.")
        create_job(uid, p["photo"], aud, seed=int(time.time()) % 1000, tg=True, chat=cid, status_msg=mid,
                   caption="✅ 🗣️ يحكي · 🖥️ تعمل على سرفارك · تصويرة تحيا")
        return
    if m.get("video_note") or m.get("video"):
        say(cid, "🎤 ابعث رسالة صوتية عادية (موش فيديو).")
        return
    say(cid, TXT_HELP.format(sec=sec), app_button())


def poll():
    """Asks Telegram for new messages (long polling) and answers them, one at a time."""
    if not BOT_TOKEN or not BOT_CHAT:
        return
    wait = 10
    while True:  # Telegram may be out of reach (some hosts block it): try again, slower each time
        info = tg_call("getWebhookInfo")
        if info.get("ok"):
            break
        bot_state["note"] = "telegram out of reach, trying again"
        time.sleep(wait)
        wait = min(600, wait * 2)
    if (info.get("result") or {}).get("url"):
        bot_state["note"] = "webhook set elsewhere: the bot doesn't answer chats here"
        return
    tg_call("setMyCommands", {"commands": [{"command": "start", "description": "ابدا"},
                                           {"command": "new", "description": "فيديو جديد"},
                                           {"command": "help", "description": "كيفاش"}]})
    tg_call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "🎬 تصويرة تحيا", "web_app": {"url": APP_URL}}})
    bot_state["polling"] = True
    offset, fails = None, 0
    while True:
        try:
            d = {"timeout": 20, "allowed_updates": ["message"]}  # short: proxies on the way may cut long waits
            if offset is not None:
                d["offset"] = offset
            j = tg_call("getUpdates", d, timeout=35)
            if not j.get("ok"):
                fails += 1
                time.sleep(min(60, 5 * fails))
                continue
            fails = 0
            for u in j.get("result", []):
                offset = u["update_id"] + 1
                if u.get("message"):
                    try:
                        on_message(u["message"])
                    except Exception as e:  # noqa: BLE001
                        bot_state["note"] = "message: " + type(e).__name__
        except Exception:  # noqa: BLE001
            fails += 1
            time.sleep(min(60, 5 * fails))


def notify():
    """Edits the chat's progress message every half minute while a video made from the chat works."""
    shown = {}
    while True:
        time.sleep(30)
        for jid, j in list(jobs.items()):
            if not j.get("status_msg") or not j.get("chat"):
                continue
            if j["state"] == "queued":
                ahead = sum(1 for o in jobs.values() if o["state"] == "queued" and o["created"] < j["created"])
                t = f"⏳ في الصف ({ahead} قبلك)" if ahead else "⏳ نحضّرو..."
            elif j["state"] == "working":
                mins = round((time.time() - j.get("started", time.time())) / 60)
                t = f"🎬 نخدم الفيديو... {round(j['progress'] * 100)}% · {mins} دق"
                if j.get("tries", 1) > 1:
                    t += f"\n🤖 نسخة {j.get('try', 1)} من {j['tries']}" + (" · العون طلب تصليح" if j.get("fixing") else "")
            elif j["state"] == "done" and j.get("sending"):
                continue
            elif j["state"] == "done":
                t = "✅ كمل! الفيديو تحت 👇" if j.get("sent") else "⚠️ الفيديو كمل، أما Telegram ما قبلش يبعثو. ابعث /new وعاود."
            else:
                t = "❌ ما كمّلش: " + str(j.get("error", ""))[:120] if j.get("error") != "cancelled" else "✖️ تبطّل"
            if shown.get(jid) != t:
                shown[jid] = t
                tg_call("editMessageText", {"chat_id": j["chat"], "message_id": j["status_msg"], "text": t})
            if j["state"] in ("done", "failed"):
                j["status_msg"] = None


threading.Thread(target=poll, daemon=True).start()
threading.Thread(target=notify, daemon=True).start()
