# Hugging Face Space entry (Gradio SDK): free accounts can't use Docker Spaces, so the Space runs this file.
# It starts the same server as the Dockerfile: Rabyebot sending + the video engine on the Space's CPU.
# The server's files come from the GitHub repo at one fixed commit, each checked against its SHA-256 before use;
# if any can't be fetched or doesn't match, the files already on the Space are kept. To update: change COMMIT and FILES.
import hashlib
import os
import urllib.request
from pathlib import Path

COMMIT = "6a69f9b"
REPO = "https://raw.githubusercontent.com/rabye87/taswira-tahya"
FILES = {
    "bot_sender.py": "9ed8d57712fd2bb042bd2a775e9c9a18805c725f017ec5d9e72cf29e7034396d",
    "lipsync.py": "88f5ca97076cfbf051a3c91229b9af7070bb176bc1bc93696beea8d3b678e8d2",
    "latentsync_remote.py": "3d77ea82d16abc660eb65c6881906e8ac8d0a8e6254e162723b1317b9b1be40a",
    "lipsync_agent.py": "eef5fae1ef67e3f32bff27febc7c28bf9e31ff22f3d43e260bc9f0fba32253ea",
    "mesh_lipsync.py": "e32d6cb82285c4ca962f20595bd130cde900ce9d70688d4d89ad4f01ffaee022",
    "watch_learn.py": "448022e1af0ef3fa92187e37121f75bedb19c4f7688592f8c0c5b389d9dff28f",
    "vault.py": "3eb85483a8448f6586ff8609edb03a05085bfe430a98303bd7f208c187acf845",
    "brain_report.py": "b00ac1dd49f3bcdcf5eb39fe694ea9899476ef274bb9469bf45ce1691962de88",
    "self_tune.py": "95410fb174c5aa6e6a76004d67010ef8b778654797e08ea3bbae1dea058025cd",
    "open_agent.py": "0c4cc107fafa563d049a620d53fcf7a1f5ddec45e6194e93a04dc0167be7fa24",
    "agents_team.py": "09815e95a171e9201a0a1757929ed17002661a5553e81f92d770eaa86257f569",
    "contractors.py": "ec56073f40085eba6ed6ddaf34a032913ab8550f45669e16ca8ac708a1065331",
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
