"""3.3: the faces drawn on the owner's own GPU Space (ZeroGPU, private, free with HF PRO), the CPU engine as the fallback.

nl_render works out, on this CPU, what each frame needs (the face crop and the LivePortrait keypoints: 0.1 s a frame);
the two slow models (97% of the CPU time) run there, ~100 frames per call. Any error: the frames left are drawn here."""
import io
import os
import tempfile
import time
import zipfile

import cv2
import numpy as np

SPACE = os.environ.get("GPU_SPACE", "Rabye/taswira-gpu")
TOKEN = os.environ.get("HF_TOKEN", "")
CHUNK = int(os.environ.get("GPU_CHUNK", "100"))
_c = {}


OUT = os.path.join(tempfile.gettempdir(), "taswira_gpu_out")


def wanted() -> bool:
    """4.2: off (no GPU, his choice) unless GPU_DRAW=on. Then: on when the server has the owner's token and the GPU did not fail in the last 30 minutes (quota out, asleep)."""
    if os.environ.get("GPU_DRAW", "off") != "on" or not (SPACE and TOKEN):
        return False
    try:
        return time.time() - os.path.getmtime(OUT) > 1800
    except OSError:
        return True


def _client():
    if "c" not in _c:
        import inspect
        from gradio_client import Client
        kw = {"verbose": False} if "verbose" in inspect.signature(Client).parameters else {}
        params = inspect.signature(Client).parameters
        kw["token" if "token" in params else "hf_token"] = TOKEN
        _c["c"] = Client(SPACE, **kw)
    return _c["c"]


def draw(x, xs, xt, log=print):
    """x (N,256,256,3) uint8 RGB, xs/xt (N,1,21,3) -> list of (512,512,3) uint8 BGR, or None where it failed."""
    from gradio_client import handle_file
    out = [None] * len(x)
    for a in range(0, len(x), CHUNK):
        b = min(len(x), a + CHUNK)
        t = time.time()
        try:
            with tempfile.TemporaryDirectory() as td:
                p = os.path.join(td, "batch.npz")
                np.savez(p, x=x[a:b], xs=xs[a:b], xt=xt[a:b])
                res = _client().predict(handle_file(p), api_name="/draw")
                zpath, secs = res if isinstance(res, (list, tuple)) else (res, None)
                zpath = zpath.get("path") if isinstance(zpath, dict) else zpath
                with zipfile.ZipFile(zpath) as z:
                    names = sorted(z.namelist())
                    for i, n in enumerate(names[: b - a]):
                        out[a + i] = cv2.imdecode(np.frombuffer(z.read(n), np.uint8), cv2.IMREAD_COLOR)
            log(f"GPU {b}/{len(x)} frames, {time.time() - t:.1f} s (GPU {secs} s)")
        except Exception as e:  # noqa: BLE001  quota out, Space asleep or down: the CPU draws what is left
            log(f"GPU off: {str(e)[:160]}")
            try:
                open(OUT, "w").write(str(e)[:300])
            except OSError:
                pass
            break
    return out
