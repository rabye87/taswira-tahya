# Hugging Face Space entry (Gradio SDK): free accounts can't use Docker Spaces, so the Space runs this file.
# It starts the same server as the Dockerfile: Rabyebot sending + the video engine on the Space's CPU.
# The server's files come from the GitHub repo at one fixed commit, each checked against its SHA-256 before use;
# if any can't be fetched or doesn't match, the files already on the Space are kept. To update: change COMMIT and FILES.
import hashlib
import os
import urllib.request
from pathlib import Path

COMMIT = "dc5aea9"
REPO = "https://raw.githubusercontent.com/rabye87/taswira-tahya"
FILES = {
    "bot_sender.py": "700fa920e3a7caaa5ea97dc315dee7eb5b10f3df1977b383d9c9162916e3c940",
    "lipsync.py": "88f5ca97076cfbf051a3c91229b9af7070bb176bc1bc93696beea8d3b678e8d2",
    "latentsync_remote.py": "3d77ea82d16abc660eb65c6881906e8ac8d0a8e6254e162723b1317b9b1be40a",
    "lipsync_agent.py": "096d3b81ef773a2964525a264e758c698154eb31af5470bde6651d1bcbba92c9",
    "mesh_lipsync.py": "685308fcce1b3f24942bf16c282715f7acb8d5fa204934430ea3dce9155a072c",
    "watch_learn.py": "22f1b917f986dc18782d44d4ab3d8eb619d0530ad0ed581f8928ed33481d2512",
    "vault.py": "3eb85483a8448f6586ff8609edb03a05085bfe430a98303bd7f208c187acf845",
    "brain_report.py": "a779bef30b983f05e3f3b421c42048b714573774e9db4cc25c1f8e91c3b3913a",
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
