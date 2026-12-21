# Hugging Face Space entry (Gradio SDK): free accounts can't use Docker Spaces, so the Space runs this file.
# It starts the same server as the Dockerfile: Rabyebot sending + the video engine on the Space's CPU.
# The server's files come from the GitHub repo at one fixed commit, each checked against its SHA-256 before use;
# if any can't be fetched or doesn't match, the files already on the Space are kept. To update: change COMMIT and FILES.
import hashlib
import os
import urllib.request
from pathlib import Path

COMMIT = "ac23df0"
REPO = "https://raw.githubusercontent.com/rabye87/taswira-tahya"
FILES = {
    "bot_sender.py": "94fac52f83beb11c1f788995eec2b668d8dd08f5fedb81cc7d8cf5a6ef78d345",
    "lipsync.py": "88f5ca97076cfbf051a3c91229b9af7070bb176bc1bc93696beea8d3b678e8d2",
    "latentsync_remote.py": "3d77ea82d16abc660eb65c6881906e8ac8d0a8e6254e162723b1317b9b1be40a",
    "lipsync_agent.py": "b8549a9ac25cd0e80d74b0bf0cbb8febd9ea3d8f5d76834cefb35e84ae57c72d",
    "watch.html": "4cc3adbf15ce1e20657b7dec192e6bcb34e5ec9541025cd2fd05b4490d994712",
}


def fetch_server_files():
    here = Path(__file__).resolve().parent
    got = {}
    try:
        for name, sha in FILES.items():
            local = here / name
            if local.exists() and hashlib.sha256(local.read_bytes()).hexdigest() == sha:
                continue
            with urllib.request.urlopen(f"{REPO}/{COMMIT}/server/{name}", timeout=60) as r:
                data = r.read()
            if hashlib.sha256(data).hexdigest() != sha:
                raise ValueError(name + ": SHA-256 does not match")
            got[name] = data
    except Exception as e:  # noqa: BLE001
        print("server files: kept the ones on the Space:", e, flush=True)
        return
    for name, data in got.items():
        tmp = here / (name + ".part")
        tmp.write_bytes(data)
        os.replace(tmp, here / name)
    print(f"server files: commit {COMMIT}, {len(got)} updated", flush=True)


fetch_server_files()

import uvicorn  # noqa: E402

from bot_sender import app  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
