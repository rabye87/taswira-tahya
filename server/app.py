# Hugging Face Space entry (Gradio SDK): free accounts can't use Docker Spaces, so the Space runs this file.
# It starts the same server as the Dockerfile: Rabyebot sending + the video engine on the Space's CPU.
# The server's files come from the GitHub repo at one fixed commit, each checked against its SHA-256 before use;
# if any can't be fetched or doesn't match, the files already on the Space are kept. To update: change COMMIT and FILES.
import hashlib
import os
import urllib.request
from pathlib import Path

COMMIT = "b931668"
REPO = "https://raw.githubusercontent.com/rabye87/taswira-tahya"
FILES = {
    "bot_sender.py": "3e3de9307f806906e4fbbbfab19b4cfbe9dcfd59d8dce21c95d2523058633b3f",
    "lipsync.py": "88f5ca97076cfbf051a3c91229b9af7070bb176bc1bc93696beea8d3b678e8d2",
    "latentsync_remote.py": "3d77ea82d16abc660eb65c6881906e8ac8d0a8e6254e162723b1317b9b1be40a",
    "lipsync_agent.py": "34f624adf86883e6f7113bf9b133bbe1460030b3ff26cf256b1387f8e0bbe245",
    "mesh_lipsync.py": "ad3e16a455ba12ab4dfa5acc78c1e8bc1b395385c93dafa31d0af8648ae46647",
    "watch_learn.py": "b00838c9e523ea5388aa90c097ec9ba01169f1b4f0d22a42d72d7073f4cfdfdc",
    "vault.py": "3eb85483a8448f6586ff8609edb03a05085bfe430a98303bd7f208c187acf845",
    "brain_report.py": "b00ac1dd49f3bcdcf5eb39fe694ea9899476ef274bb9469bf45ce1691962de88",
    "self_tune.py": "95410fb174c5aa6e6a76004d67010ef8b778654797e08ea3bbae1dea058025cd",
    "Cairo-Bold.ttf": "cad8564334938a5867e2b8200e9b882067811bc09e26314f2d3aa95ccfe54015",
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
