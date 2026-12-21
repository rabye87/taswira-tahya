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

Hugging Face Spaces can't reach api.telegram.org, so this server never calls Telegram. A small Cloudflare Worker
(telegram-bridge.js, free) does: Telegram sends each chat message to the Worker, the Worker hands it to this server
(/hook/...) and runs the answers it gets back, and once a minute it asks for finished videos and progress. The Worker
holds the same BOT_TOKEN (a Worker secret); both prove themselves with a key made from it.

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
            "agent": bool(GEMINI_KEY), "chat": BOT_CHAT and bridge_ok(), "telegram": bridge_ok(), "note": bot_state["note"]}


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
    webm = data[:4] == b"\x1aE\xdf\xa3"
    sweep()
    jid = secrets.token_urlsafe(12)
    d = WORK / jid
    d.mkdir()
    out = d / ("out.webm" if webm else "out.mp4")
    out.write_bytes(data)
    jobs[jid] = {"id": jid, "user": uid, "chat": uid, "state": "done", "progress": 1.0, "dir": str(d), "out": str(out),
                 "created": now, "finished": now, "tg": True, "caption": caption[:1000], "upload": True}
    if not queue_video(jobs[jid]):
        raise HTTPException(503, "the bot bridge is not set up")
    q.append(now)
    return {"ok": True, "queued": True, "id": jid}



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
        if GEMINI_KEY:
            step(job, "🤖 العون الذكي يتفرّج في الفيديو")
        r = review(out, Path(job["dir"]) / "photo.in") if GEMINI_KEY else {}
        if "score" in r:  # the look becomes its result
            job["now"] = f"🤖 العون عطاه ⭐ {r['score']:.0f}/10" + (f": {r['note']}" if r.get("note") else "")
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
            c += f"\n🔁 العون عمل {r['tries']} نسخ وخلّالك الأحلى"
    return c


def worker():
    while True:
        jid = todo.get()
        job = jobs.get(jid)
        if not job or job.get("cancel"):
            continue
        job.update(state="working", started=time.time(), progress=0.0)
        step(job, "🎧 نحضّر الصوت")
        try:
            job["out"] = str(make_best(job))
            if job.get("tg"):
                step(job, "📤 نبعثلك الفيديو")
                queue_video(job)
            job.update(state="done", progress=1.0, finished=time.time())
        except Exception as e:  # noqa: BLE001
            job.update(state="failed", error=str(e)[:300] if not job.get("cancel") else "cancelled", finished=time.time())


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
    webm = str(job["out"]).endswith(".webm")
    job["sending"], job["queued_at"] = True, time.time()
    outbox.append({"method": "sendDocument" if webm else "sendVideo", "ack": f"sent:{jid}",
                   "params": {"chat_id": job.get("chat") or job["user"], "caption": caption_for(job)[:1000],
                              ("document" if webm else "video"): f"/dl/{jid}/{dl_sig(jid)}",
                              **({} if webm else {"supports_streaming": True})}})
    return True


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
                 "tg": bool(tg), "caption": caption[:1000], "chat": chat, "status_msg": status_msg, "id": jid,
                 "log": ["📥 وصلت التصويرة والصوت"]}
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
    webm = str(j["out"]).endswith(".webm")
    return FileResponse(j["out"], media_type="video/webm" if webm else "video/mp4", filename="taswira.webm" if webm else "taswira.mp4")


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
# message sent straight to the chat (nothing runs on the phone). One message in the chat shows, step by step, what the
# server is doing and how far it is, like a progress list, and is updated every minute.
# This server never calls Telegram (Hugging Face blocks it): the Cloudflare bridge (telegram-bridge.js) brings each
# message here (/hook/update, /hook/file), runs the answers, and every minute takes finished videos and progress
# (/hook/outbox). Only private chats; the same people as the app.
# ---------------------------------------------------------------------------------------------------------------
APP_URL = os.environ.get("APP_URL", "https://rabye87.github.io/taswira-tahya/").strip()
BOT_CHAT = os.environ.get("BOT_CHAT", "on").strip().lower() != "off"
pending: dict = {}                                    # user -> {"photo": bytes, "t": time}
wanted: dict = {}                                     # (user, kind) -> time a file was asked of the bridge
seen_updates: deque = deque(maxlen=300)               # Telegram may send an update twice
outbox: deque = deque()                               # Telegram calls waiting for the bridge
shown: dict = {}                                      # job -> progress text last put in the chat
bot_state = {"seen": 0.0, "note": ""}                 # seen: last time the bridge called

TXT_START = ("👋 مرحبا بيك في «تصويرة تحيا»!\n\n"
             "نردّ أي تصويرة وجه تحكي بصوتك:\n"
             "1️⃣ ابعثلي تصويرة وجه واضحة 📸\n"
             "2️⃣ ومبعد رسالة صوتية 🎤 (حتى {sec} ثانية)\n"
             "3️⃣ نخدم الفيديو في السرفار، ونكتبلك هوني شنوّة نعمل ووين وصلت بالنسبة المئوية، ونبعثهولك كي يكمل.\n"
             "تنجم تسكّر Telegram وأنا نخدم.\n\n"
             "ولا حلّ التطبيق الكامل من البوطون اللوطة 👇")
TXT_HELP = ("🧭 كيفاش:\n"
            "📸 ابعث تصويرة الوجه (قدّام، ضوء باهي، فم مسكّر)\n"
            "🎤 ومبعد رسالة صوتية حتى {sec} ثانية\n"
            "⏳ الفيديو ياخذ دقايق، ونكتبلك كل خطوة والنسبة المئوية\n"
            "🤖 العون الذكي يتفرّج فيه ويعاودو كي ما يطلعش طبيعي\n\n"
            "/new فيديو جديد · /help المعاونة")


def hook_key() -> str:
    """The key the bridge shows on every call: made from the bot key, so only someone who has it can call /hook."""
    return hmac.new(BOT_TOKEN.encode(), b"taswira-hook", hashlib.sha256).hexdigest()


def bridge_ok() -> bool:
    return bool(BOT_TOKEN) and time.time() - bot_state["seen"] < 180


def check_hook(key: str):
    if not BOT_TOKEN or not hmac.compare_digest(key or "", hook_key()):
        raise HTTPException(403, "not allowed")
    bot_state["seen"] = time.time()


def app_button(text="🎬 حلّ التطبيق"):
    return {"inline_keyboard": [[{"text": text, "web_app": {"url": APP_URL}}]]}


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
    if text.startswith("/start"):
        pending.pop(uid, None)
        say(acts, cid, TXT_START.format(sec=sec) + f"\n\n🆔 رقمك في Telegram: {uid}", app_button())
        return None
    if text.startswith("/help"):
        say(acts, cid, TXT_HELP.format(sec=sec), app_button())
        return None
    if text.startswith("/new"):
        pending.pop(uid, None)
        say(acts, cid, "📸 ابعثلي تصويرة الوجه.")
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
        say(acts, cid, "📥 التصويرة وصلت، نثبّت فيها...")
        wanted[(uid, "photo")] = time.time()
        return {"file_id": photo["file_id"], "kind": "photo", "uid": uid, "chat": cid}
    doc = m.get("document") or {}
    audio = m.get("voice") or m.get("audio") or (doc if doc.get("mime_type", "").startswith("audio/") else None)
    if audio:
        p = pending.get(uid)
        if not p or time.time() - p["t"] > 6 * 3600:
            say(acts, cid, "📸 ابعثلي تصويرة الوجه قبل، ومبعد الرسالة الصوتية.")
            return None
        if not engine_ok():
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
    if m.get("video_note") or m.get("video"):
        say(acts, cid, "🎤 ابعث رسالة صوتية عادية (موش فيديو).")
        return None
    say(acts, cid, TXT_HELP.format(sec=sec), app_button())
    return None


def on_file(uid: int, cid: int, kind: str, data: bytes, acts: list):
    """A photo or voice the bridge brought from Telegram, for a message answered just before."""
    if time.time() - wanted.pop((uid, kind), 0) > 600:
        return
    if not data or len(data) > MAX_IN:
        say(acts, cid, "⚠️ ما نجّمتش نهبّط الملف من Telegram. ابعثو مرّة أخرى.")
        return
    if kind == "photo":
        if not is_image(data):
            say(acts, cid, "⚠️ التصويرة لازمها jpg ولا png.")
            return
        pending[uid] = {"photo": data, "t": time.time()}
        say(acts, cid, f"✅ التصويرة جاهزة.\n🎤 توّا ابعثلي رسالة صوتية (حتى {int(MAX_AUDIO_SEC)} ثانية).")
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
    jid = create_job(uid, p["photo"], data, seed=int(time.time()) % 1000, tg=True, chat=cid,
                     caption="✅ 🗣️ يحكي · 🖥️ تعمل على سرفارك · تصويرة تحيا")
    jobs[jid]["status_wait"] = True
    shown[jid] = progress_text(jobs[jid])
    say(acts, cid, shown[jid], ack=f"status:{jid}")


def progress_text(j: dict) -> str:
    """The chat's progress message: the share done, a bar, the steps done (✓), the step now (✱), the step left (○)."""
    if j["state"] == "failed":
        head = "✖️ تبطّل" if j.get("error") == "cancelled" else "❌ ما كمّلش"
        pct = None
    elif j["state"] == "done" and j.get("sent"):
        head, pct = "✅ كمل! الفيديو تحت 👇", 100
    elif j["state"] == "done" and j.get("send_error"):
        head, pct = "⚠️ الفيديو كمل، أما Telegram ما قبلش يبعثو. ابعث /new وعاود.", 100
    else:
        pct = min(99, int(j["progress"] * 100)) if j["state"] == "working" else (99 if j["state"] == "done" else 0)
        head = f"🎬 تصويرة تحيا · {pct}%"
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
        if j.get("now_pct") and j["state"] == "working" and now.startswith("🎬"):
            now += f" … {pct}%"
        lines.append("✱ " + now)
    if not (j["state"] in ("done", "failed") and (j.get("sent") or j.get("send_error") or j["state"] == "failed")):
        if not (j.get("now") or "").startswith("📤"):
            lines.append("○ 📤 نبعثلك الفيديو")
    t0 = j.get("started") or j["created"]
    mins = round(((j.get("finished") or time.time()) - t0) / 60)
    lines += ["", f"⏱️ {mins} دق" + (" · تنجم تسكّر Telegram" if j["state"] in ("queued", "working") else "")]
    return "\n".join(lines)[:4000]


@app.post("/hook/update")
async def hook_update(request: Request, x_hook_key: str = Header("")):
    check_hook(x_hook_key)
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
    return {"actions": acts, "fetch": fetch}


@app.post("/hook/file")
async def hook_file(request: Request, kind: str, uid: int, chat: int, ok: int = 1, x_hook_key: str = Header("")):
    check_hook(x_hook_key)
    acts: list = []
    if kind not in ("photo", "voice"):
        return {"actions": acts}
    data = await request.body() if ok else b""
    try:
        on_file(uid, chat, kind, data[:MAX_IN + 1], acts)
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


@app.get("/hook/outbox")
def hook_outbox(x_hook_key: str = Header("")):
    """Every minute: finished videos to send, and the progress messages to bring up to date."""
    check_hook(x_hook_key)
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
            acts.append({"method": "editMessageText", "params": {"chat_id": j["chat"], "message_id": j["status_msg"], "text": t}})
        if j["state"] == "failed" or (j["state"] == "done" and (j.get("sent") or j.get("send_error"))):
            j["status_msg"] = None
            shown.pop(jid, None)
    return {"actions": acts}


@app.post("/hook/setup")
def hook_setup(x_hook_key: str = Header("")):
    """The bot's commands and its menu button that opens the app; the bridge sets them when it starts."""
    check_hook(x_hook_key)
    return {"actions": [
        {"method": "setMyCommands", "params": {"commands": [{"command": "start", "description": "ابدا"},
                                                            {"command": "new", "description": "فيديو جديد"},
                                                            {"command": "help", "description": "كيفاش"}]}},
        {"method": "setChatMenuButton", "params": {"menu_button": {"type": "web_app", "text": "🎬 تصويرة تحيا",
                                                                    "web_app": {"url": APP_URL}}}}]}
