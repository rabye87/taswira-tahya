# Hugging Face Space entry (Gradio SDK): free accounts can't use Docker Spaces, so the Space runs this file.
# It starts the same server as the Dockerfile: Rabyebot sending + the video engine on the Space's CPU.
# The server's files come from the GitHub repo at one fixed commit, each checked against its SHA-256 before use;
# if any can't be fetched or doesn't match, the files already on the Space are kept. To update: change COMMIT and FILES.
import hashlib
import os
import urllib.request
from pathlib import Path

COMMIT = "afac2e4"
REPO = "https://raw.githubusercontent.com/rabye87/taswira-tahya"
FILES = {
    "bot_sender.py": "99715fa42c8a96ff6e15f44d145b98d2f245160ec4e3238c3ce04439d74fba56",
    "lipsync.py": "0bae022db77734555a545fb58825a8c39840f08e37a3d3fbed02aceb8227a35e",
    "latentsync_remote.py": "3d77ea82d16abc660eb65c6881906e8ac8d0a8e6254e162723b1317b9b1be40a",
    "lipsync_agent.py": "65556cb54049b7616bd4ad24f947846bb127b5f33b819e6a620a8f9d8f025cc5",
    "mesh_lipsync.py": "88e857d6599d397c0507ee458d04bef93a66cd03219fee708d885f8bb466e912",
    "watch_learn.py": "f009d594a05c137d93946a65e34bcfa78157195ec63b3b219eed1c8ea129af74",
    "vault.py": "1ed81e5630e913bc5d49895974598f2790d303ea72617875dc7b5b1e118492d8",
    "brain_report.py": "c4e5e523e2c8a354f70b40eca0c6f45e1c576fd485ccc682e57516b94dc17744",
    "self_tune.py": "95410fb174c5aa6e6a76004d67010ef8b778654797e08ea3bbae1dea058025cd",
    "director_agent.py": "47738f4874f8fda1f79744f65b019d424ebff6d0db7d1fc4d4e4c8a510b805e8",
    "open_agent.py": "88c8f096512248217944febd0606f4a8cafba0d35e5aa0f46585da9621619627",
    "agents_team.py": "dce5ffb05e5a6d17378d9a132d3f45745d7de94591cbd1503fed83cc8d7ba03d",
    "contractors.py": "ff732800531e937e2c27fbecc085a5b6cae2bcade7b7c4a8ec6bc71b7640e890",
    "neural_lipsync.py": "2eef647b2293c79f6fcd50e9e7df629920aa6c896f659246fda69d508e66da2e",
    "nl_phones.py": "e0527187bc65642f7ab1fca9b89fccb21da9292f53f6e2d52cf9afc12f97041f",
    "nl_lp.py": "a6218592cf96987368655718793ecf1d76df5e73a51eec86d9923e1b309fffaf",
    "nl_render.py": "18947957afd9c1bf1813bcec528f2614a4dc17933fc82c4a8fafe378b43efdfc",
    "nl_finish.py": "51f78297ed9352e204df309d2211b8e4a2ed2a04ef3470cc68013e81b01495e9",
    "nl_bank.py": "3ecae007fdc22157f231b311e060f4dab9cda17e883a130583dd6c0870bcd0a0",
    "nl_fast.py": "1b91f9de367bcbbf27230fad56320a44c3ff2d1be420e19311423fc2348a81c0",
    "nl_warp.py": "90631e054ee4b548e6b63adc79ac68af71f78b36f9d6f17ba3ad652f4ad36797",
    "enhance.py": "25991f9b163701bcfd40cd4e34b8036b59e34d4a1dfaa46609807f9538610903",
    "nl_lmk.py": "bcb8d6b1e67ea5e97491b28ba6ec68f65e2a64120f3c636aef440b9c71b21d37",
    "nl_model3.npz": "21bc58738e578a1db1a3f1f58e2de025d5ad6f7e40cceabda49099bbc6d34be8",
    "nl_moves.npz": "0c0f0785fbbaae708ac4910f6aa5add3c6a374974e78d75f3c9f5e46fe423154",
    "Cairo-Bold.ttf": "cad8564334938a5867e2b8200e9b882067811bc09e26314f2d3aa95ccfe54015",
    "gpu_draw.py": "9e3c0f507c0e2fa06fe7f87821e68ccd091d85e6ebf5ce10a81be5f2116ea537",
    "captions.py": "db2c5a2a2b96fe6178ee8c00e32729a2a0c98f25d0c24139aee1ab4b5f26be95",
    "light.py": "cc587bb5e2f1cca6491679c0963dccb50692799fa6b4dd310a49d5cd607d9843",
    "voice.py": "d30dcefc62fdc3536a81ba07d5697290e0b015f0c6e90d9eeda7a8df46c9377f",
    "ov_commons.py": "4a2a2a8b11151def219c3c70b4b16f391bbaee28c1db3d222ef0f3acd5b8feca",
    "ov_transforms.py": "5b34769dfb6e3a3f49a1163ce8d9aad93a29f8fed68b88b2905b10ccc4157c20",
    "ov_attentions.py": "2771f357a8986521c1ea12107f6fa7b5a9da45c4641a7ff328e63fbf9ee628c4",
    "ov_modules.py": "a74d78bf5fa69470d43e069e4a85f7fa7a7c52b6e9ab3905a57b4427e352054b",
    "ov_models.py": "1cd4bb00448cefafab898c79ebcf53bcca040a4e5593b12093a690d10544bc76",
    "OPENVOICE_LICENSE.txt": "bb3541f421e6273d3a3e3dd5bdba2bd3b79a3c2eadca65cde9c62c2467903ac0",
    "coach.py": "d45f8f5ff9eb5528a658d4fcab47ea2fbbfac6e146c53d3e9588e593421783a9",
    "watch.html": "08361f2e0a49fcb4b20d5f52fdfb738f965ce3f9a1a7c1c03f3af5ea44ce3ba1",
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
