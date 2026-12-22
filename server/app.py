# Hugging Face Space entry (Gradio SDK): free accounts can't use Docker Spaces, so the Space runs this file.
# It starts the same server as the Dockerfile: Rabyebot sending + the video engine on the Space's CPU.
# The server's files come from the GitHub repo at one fixed commit, each checked against its SHA-256 before use;
# if any can't be fetched or doesn't match, the files already on the Space are kept. To update: change COMMIT and FILES.
import hashlib
import os
import urllib.request
from pathlib import Path

COMMIT = "43ed17b"
REPO = "https://raw.githubusercontent.com/rabye87/taswira-tahya"
FILES = {
    "bot_sender.py": "6783dbf9ba62b96effe67d02b384251c7c82f74b7990056ab8a495f049639b57",
    "lipsync.py": "88f5ca97076cfbf051a3c91229b9af7070bb176bc1bc93696beea8d3b678e8d2",
    "latentsync_remote.py": "3d77ea82d16abc660eb65c6881906e8ac8d0a8e6254e162723b1317b9b1be40a",
    "lipsync_agent.py": "470d0e7d190801a5c82e15e9b4a319bbec7c0bb9898420d09566f450da65a3e9",
    "mesh_lipsync.py": "e32d6cb82285c4ca962f20595bd130cde900ce9d70688d4d89ad4f01ffaee022",
    "watch_learn.py": "448022e1af0ef3fa92187e37121f75bedb19c4f7688592f8c0c5b389d9dff28f",
    "vault.py": "a58287743d95c01b5a75c1be469e9bdcd96858cc89033700a70c806d82341591",
    "brain_report.py": "b00ac1dd49f3bcdcf5eb39fe694ea9899476ef274bb9469bf45ce1691962de88",
    "self_tune.py": "95410fb174c5aa6e6a76004d67010ef8b778654797e08ea3bbae1dea058025cd",
    "open_agent.py": "0c4cc107fafa563d049a620d53fcf7a1f5ddec45e6194e93a04dc0167be7fa24",
    "agents_team.py": "09815e95a171e9201a0a1757929ed17002661a5553e81f92d770eaa86257f569",
    "contractors.py": "0c2a22df03e936c0d552ec4638edde2cc856cac87184507065c831aa68174569",
    "neural_lipsync.py": "5ae72773bc7c30ec734371eed4706101e7644f2b3eee4024217f746f3d3bc019",
    "nl_phones.py": "e0527187bc65642f7ab1fca9b89fccb21da9292f53f6e2d52cf9afc12f97041f",
    "nl_lp.py": "a6218592cf96987368655718793ecf1d76df5e73a51eec86d9923e1b309fffaf",
    "nl_render.py": "2393caacdb015aa134af0cc5a62006da96019cc2123c817fb331f13b335acf8e",
    "nl_finish.py": "51f78297ed9352e204df309d2211b8e4a2ed2a04ef3470cc68013e81b01495e9",
    "nl_bank.py": "3ecae007fdc22157f231b311e060f4dab9cda17e883a130583dd6c0870bcd0a0",
    "nl_warp.py": "90631e054ee4b548e6b63adc79ac68af71f78b36f9d6f17ba3ad652f4ad36797",
    "nl_lmk.py": "bcb8d6b1e67ea5e97491b28ba6ec68f65e2a64120f3c636aef440b9c71b21d37",
    "nl_model3.npz": "21bc58738e578a1db1a3f1f58e2de025d5ad6f7e40cceabda49099bbc6d34be8",
    "nl_moves.npz": "0c0f0785fbbaae708ac4910f6aa5add3c6a374974e78d75f3c9f5e46fe423154",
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
