"""تصويرة تحيا · bot sender: the app sends the finished video here, and Rabyebot sends it to the person in Telegram.

Runs as a free Hugging Face Space (Docker). The bot's key never leaves this server: it is read from the Space secret
BOT_TOKEN. Every request must carry the Telegram Mini App initData, signed by Telegram for this bot, so only people
who opened the app inside Rabyebot can use it, and each video goes only to the person who made it.

Secrets / variables (Space settings):
  BOT_TOKEN      required. The token BotFather gave for Rabyebot.
  ALLOWED_USERS  optional. Telegram user ids allowed to use it, comma separated. Empty = anyone who opens the app in the bot.
  ALLOWED_ORIGIN optional. Default https://rabye87.github.io
"""
import hashlib
import hmac
import json
import os
import time
from collections import defaultdict, deque
from urllib.parse import parse_qsl

import httpx
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ALLOWED_USERS = {int(x) for x in os.environ.get("ALLOWED_USERS", "").replace(" ", "").split(",") if x.isdigit()}
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "https://rabye87.github.io").strip()
TELEGRAM_API = os.environ.get("TELEGRAM_API", "https://api.telegram.org")  # only changed for local tests
MAX_BYTES = 50 * 1024 * 1024        # Telegram bots can send videos up to 50 MB
MAX_AGE = 24 * 3600                 # a long «أحلى نتيجة» job can finish hours after the app was opened
PER_HOUR = 30                       # sends per person per hour

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(CORSMiddleware, allow_origins=[ALLOWED_ORIGIN], allow_methods=["POST", "GET"], allow_headers=["*"])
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
    return {"ok": bool(BOT_TOKEN), "service": "taswira-tahya bot sender"}


@app.post("/send")
async def send(request: Request, init_data: str = Form(...), video: UploadFile = File(...), caption: str = Form("")):
    origin = request.headers.get("origin")
    if origin and origin != ALLOWED_ORIGIN:
        raise HTTPException(403, "wrong origin")
    if not BOT_TOKEN:
        raise HTTPException(503, "BOT_TOKEN secret is not set")
    user = check_init_data(init_data)
    uid = user["id"]
    if ALLOWED_USERS and uid not in ALLOWED_USERS:
        raise HTTPException(403, "not allowed")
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
