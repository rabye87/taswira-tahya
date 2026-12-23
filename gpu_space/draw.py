"""3.3 GPU drawing (runs on the owner's own ZeroGPU Space, private, free with HF PRO).

The CPU server sends, for each frame to draw: the 256x256 face crop (RGB, uint8) and the LivePortrait source/target
keypoints it already worked out. Here the feature extractor and the generator (the two slow models, 97% of the CPU time)
run on the GPU, and each drawn 512x512 face comes back as a JPEG. Same models and same math as the CPU engine: the ONNX
files are the reviewed facefusion-assets downloads (SHA-256 checked), turned into PyTorch once at start.
"""
import hashlib
import io
import os
import time
import urllib.request
import zipfile

import cv2
import numpy as np
import onnx
import torch
from onnx import TensorProto, numpy_helper

FF = "https://github.com/facefusion/facefusion-assets/releases/download/models-3.0.0/"
FILES = {"feature_extractor": "980d26afc9af6d1b6c946329df08b89a4a8582c9bb668d9475f5254e69434d15",
         "generator": "db9274114fed504226c5921fc736b9558505e68682e7448631aea7b62cb3048a"}
DIR = os.environ.get("MODELS", "/tmp/lp")
JPEG_Q = int(os.environ.get("JPEG_Q", "95"))


def _get(name, sha):
    os.makedirs(DIR, exist_ok=True)
    path = os.path.join(DIR, f"live_portrait_{name}.onnx")
    if not (os.path.exists(path) and hashlib.sha256(open(path, "rb").read()).hexdigest() == sha):
        with urllib.request.urlopen(FF + f"live_portrait_{name}.onnx", timeout=300) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != sha:
            raise RuntimeError(name + ": SHA-256 does not match")
        open(path + ".part", "wb").write(data)
        os.replace(path + ".part", path)
    return path


def _fp32(m):
    """The generator mixes fp16 and fp32: made plain fp32 (same math)."""
    g = m.graph
    for i, t in enumerate(g.initializer):
        if t.data_type == TensorProto.FLOAT16:
            g.initializer[i].CopyFrom(numpy_helper.from_array(numpy_helper.to_array(t).astype(np.float32), t.name))
    for n in g.node:
        for a in n.attribute:
            if n.op_type == "Cast" and a.name == "to" and a.i == TensorProto.FLOAT16:
                a.i = TensorProto.FLOAT
            if a.type == onnx.AttributeProto.TENSOR and a.t.data_type == TensorProto.FLOAT16:
                a.t.CopyFrom(numpy_helper.from_array(numpy_helper.to_array(a.t).astype(np.float32), a.t.name))
    for vi in list(g.value_info) + list(g.input) + list(g.output):
        if vi.type.tensor_type.elem_type == TensorProto.FLOAT16:
            vi.type.tensor_type.elem_type = TensorProto.FLOAT
    return m


def _convert(m):
    import onnx2torch.node_converters.gather as G
    import onnx2torch.utils.indices as I
    from onnx2torch import convert
    orig = I.upcast_indices

    def up(ix):        # the generator's own index maths comes out as float in torch: same numbers, as integers
        return orig(ix.long() if ix.is_floating_point() else ix)
    I.upcast_indices = G.upcast_indices = up
    return convert(m).eval()


def load(device="cuda"):
    t = time.time()
    fe = _convert(onnx.load(_get("feature_extractor", FILES["feature_extractor"])))
    gen = _convert(_fp32(onnx.load(_get("generator", FILES["generator"]))))
    for p in list(fe.parameters()) + list(gen.parameters()):
        p.requires_grad_(False)
    print(f"models ready in {time.time() - t:.0f} s", flush=True)
    return fe.to(device), gen.to(device)


def read_batch(path):
    d = np.load(path)
    return d["x"], d["xs"].astype(np.float32), d["xt"].astype(np.float32)


def draw(fe, gen, x, xs, xt, device="cuda"):
    """x (N,256,256,3) uint8 RGB, xs/xt (N,1,21,3) -> (N,512,512,3) uint8 BGR, as the CPU engine makes it."""
    out = np.empty((len(x), 512, 512, 3), np.uint8)
    with torch.no_grad():
        for i in range(len(x)):
            xi = torch.from_numpy(x[i]).to(device).permute(2, 0, 1)[None].float() / 255.0
            fv = fe(xi)
            g = gen(fv, torch.from_numpy(xs[i]).to(device), torch.from_numpy(xt[i]).to(device))[0]
            g = (g.clamp(0, 1) * 255).permute(1, 2, 0).flip(-1)        # RGB -> BGR
            out[i] = g.round().to(torch.uint8).cpu().numpy()
    return out


def pack(out):
    """The drawn faces as JPEGs (4:4:4) in one zip."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for i, g in enumerate(out):
            ok, b = cv2.imencode(".jpg", g, [cv2.IMWRITE_JPEG_QUALITY, JPEG_Q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
                                             cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
            z.writestr(f"{i:05d}.jpg", b.tobytes())
    return buf.getvalue()
