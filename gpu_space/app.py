# The owner's GPU Space (ZeroGPU, private): draws the faces for the taswira-tahya server. Its code (draw.py) comes from the
# GitHub repo at one fixed commit, checked against its SHA-256 before it is used; set COMMIT and SHA to update.
import hashlib
import os
import tempfile
import time
import urllib.request

import gradio as gr
import spaces

COMMIT = "COMMIT_HERE"
SHA = "SHA_HERE"
here = os.path.dirname(os.path.abspath(__file__))
src = urllib.request.urlopen(f"https://raw.githubusercontent.com/rabye87/taswira-tahya/{COMMIT}/gpu_space/draw.py",
                             timeout=60).read()
if hashlib.sha256(src).hexdigest() != SHA:
    raise SystemExit("draw.py: SHA-256 does not match")
open(os.path.join(here, "draw.py"), "wb").write(src)
import draw as D  # noqa: E402

FE, GEN = D.load("cuda")


def _secs(path):
    try:
        n = len(D.read_batch(path)[0])
    except Exception:  # noqa: BLE001
        n = 100
    return int(min(120, 15 + n * 0.25))


@spaces.GPU(duration=_secs)
def _gpu(path):
    t = time.time()
    x, xs, xt = D.read_batch(path)
    out = D.draw(FE, GEN, x, xs, xt)
    return out, round(time.time() - t, 2)


def draw_faces(batch):
    """batch.npz (x, xs, xt) -> faces.zip (one JPEG per frame) and the GPU seconds."""
    out, secs = _gpu(batch)
    f = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    f.write(D.pack(out))
    f.close()
    return f.name, secs


demo = gr.Interface(draw_faces, gr.File(type="filepath"), [gr.File(), gr.Number()], api_name="draw",
                    title="taswira GPU", description="Private drawing service for the taswira-tahya server.")
demo.queue(max_size=8).launch(ssr_mode=False)
