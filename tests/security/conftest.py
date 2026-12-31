"""The attack tests of 6.12. Everything runs on this machine with invented keys and an empty folder: no real server, no real person's data,
no call to Telegram, Gemini or Hugging Face.        python -m pytest tests/security -q        (needs what server/requirements.txt brings, pytest, ffmpeg)"""
import hashlib
import hmac
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlencode

import pytest

ROOT = Path(__file__).resolve().parents[2]
OWNER, ALICE, BOB = 7, 1001, 1002
TOKEN = "123456:TEST-not-a-real-token-000000000000000"
_home = tempfile.mkdtemp(prefix="sec-")
tempfile.tempdir = _home
for k in ("HF_TOKEN", "SPACE_ID", "SPACE_HOST", "TRUSTED_PROXY_HOPS", "TRUSTED_PROXIES", "SERVER_COMMIT", "SERVER_MANIFEST_SHA256", "SURF_LOCAL", "SURF_ALLOW_UNSANDBOXED"):
    os.environ.pop(k, None)
os.environ.update(no_proxy="127.0.0.1,localhost", NO_PROXY="127.0.0.1,localhost", BOT_TOKEN=TOKEN, OWNER_ID=str(OWNER), GEMINI_API_KEY="", SOUNDLAB="off", HOME=_home, AGENT_REPORT="off", FAKE_RENDER="1", HF_HUB_OFFLINE="1", TEAM="off", VAULT="off", OPEN_AGENT="off", LIPSYNC="off", VOICE="off", CAPTIONS_WARM="0", SAYERS_WARM="0", LIVING="off", HUMAN="off", FILMBASE="off")
sys.path.insert(0, str(ROOT / "server"))


@pytest.fixture(scope="session")
def B():
    import bot_sender
    import sessions
    if not sessions.S["ready"]:
        sessions.load(Path(_home) / "owner.json")
    return bot_sender


@pytest.fixture(autouse=True)
def fresh(request):
    """Every test starts with nothing counted, nobody logged in, and the proxy not measured."""
    if "B" in request.fixturenames:
        B = request.getfixturevalue("B")
        import guard
        import sessions
        guard.days.n.clear()
        guard.net.update(hops=1, how="test", token="", seen=None)
        guard._ai.clear()
        sessions.S.update(sessions={}, since=0)
        sessions._codes.clear()
        for t in (B.made, B.recent, B.jobs):
            t.clear()
    yield


@pytest.fixture
def web(B):
    from fastapi.testclient import TestClient

    def make(peer="10.0.0.5"):                                 # the machine that opens the connection: Hugging Face's proxy, on a private address
        return TestClient(B.app, client=(peer, 4000), raise_server_exceptions=False)
    return make


@pytest.fixture
def api(web):
    return web()


def signed(uid, at=None, token=TOKEN, **more):
    d = {"auth_date": str(int(time.time() if at is None else at)), "query_id": "q", "user": json.dumps({"id": uid, "first_name": "t"}), **more}
    k = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(k, "\n".join(f"{a}={d[a]}" for a in sorted(d)).encode(), hashlib.sha256).hexdigest()
    return urlencode(d)


def job(B, uid, state="done", **more):
    """A finished video of somebody, without making one."""
    import secrets
    jid = secrets.token_urlsafe(12)
    d = B.WORK / jid
    d.mkdir(parents=True, exist_ok=True)
    (d / "out.mp4").write_bytes(b"\0\0\0\x18ftypisom" + jid.encode() + b"\0" * 3000)
    now = time.time()
    B.jobs[jid] = {"id": jid, "user": uid, "state": state, "progress": 1.0, "dir": str(d), "out": str(d / "out.mp4"), "created": now, "started": now, "finished": now, "kind": "lipsync", "tg": False, "log": [], **more}
    return jid


def make(tmp, name, *args):
    p = tmp / name
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, str(p)], check=True, stdin=subprocess.DEVNULL)
    return p


TONE = ("-f", "lavfi", "-i", "sine=440:d=1")
PIC = ("-f", "lavfi", "-i", "testsrc=s=160x160:d=1:r=10")


def pytest_sessionfinish(session, exitstatus):
    import shutil
    shutil.rmtree(_home, ignore_errors=True)
