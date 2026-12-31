"""10.7 🎬 The maker of real movement, in a process of its own (living.py starts it). From one painting, or from two (how it begins, how it ends), it draws every picture of a few seconds:
the arm really goes up, the wolf really opens his jaw. The model is LTX-Video 2B (distilled); it was made for large graphics cards, and here it runs on two small cores and little memory,
because nothing is ever here twice and nothing stays longer than it is needed:

    words      the reader of the words (T5, 9.5 GB) is never loaded: one floor of its 24 is read, used for the words of all shots at once, and forgotten
    drawing    each of the 28 floors is read, made of small numbers (8 bit) and only then the next one: 2 GB where it was 8
    developing the drawings become pictures, one shot after the other, each shot kept as soon as it is ready

    living_child.py job.json      rows of JSON: {"words": n}, {"drawn": name}, {"done": name, "file": …}, {"no": name, "why": …}
A job that was stopped goes on where it was: what is in its folder isn't made again."""
import gc
import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

STILL = .3
SIG = [1.0, .9875, .975, .9094, .725, 0.0]                               # five steps; the model was taught to need no more than eight
T0 = time.time()


def tell(**k):
    print(json.dumps({**k, "t": round(time.time() - T0, 1)}), flush=True)


class Store:
    """one file of weights, read piece by piece from the disk"""

    def __init__(self, path):
        with open(path, "rb") as f:
            n = struct.unpack("<Q", f.read(8))[0]
            if n > 50_000_000:
                raise ValueError("not a file of weights")
            self.head = {k: v for k, v in json.loads(f.read(n)).items() if k != "__metadata__"}
        self.map, self.at = np.memmap(path, np.uint8, "r"), 8 + n

    def names(self, start):
        return [k for k in self.head if k.startswith(start)]

    def get(self, k) -> torch.Tensor:
        h = self.head[k]
        a, b = h["data_offsets"]
        t = {"BF16": torch.bfloat16, "F32": torch.float32, "F16": torch.float16}[h["dtype"]]
        return torch.frombuffer(bytearray(self.map[self.at + a:self.at + b]), dtype=t).reshape(h["shape"]).float()


# ------------------------------------------------------------------ the words
def _norm(x, w):
    return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + 1e-6) * w


def _near(n):
    """T5's 32 steps of nearness, for every word to every other"""
    d = torch.arange(n)[None] - torch.arange(n)[:, None]
    far, near = 128, 8
    b = (d > 0).long() * 16
    d = d.abs()
    big = near + (torch.log(d.clamp(min=1).float() / near) / math.log(far / near) * (16 - near)).long()
    return b + torch.where(d < near, d, big.clamp(max=15))


def read_words(file, speller, texts, most=128) -> list:
    """[text] -> [(1, most, 4096) and its mask]: exactly what T5EncoderModel gives, without ever having it"""
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(speller)
    tok.no_padding()
    tok.no_truncation()
    ids = [(tok.encode(t, add_special_tokens=False).ids[:most - 1]) + [1] for t in texts]
    S = Store(file)
    voc = S.head["shared.weight"]
    a = S.at + voc["data_offsets"][0]
    row = voc["shape"][1] * 2
    X = [torch.stack([torch.frombuffer(bytearray(S.map[a + i * row:a + (i + 1) * row]), dtype=torch.bfloat16).float() for i in l])[None] for l in ids]
    bias = S.get("encoder.block.0.layer.0.SelfAttention.relative_attention_bias.weight")
    for k in range(24):
        p = f"encoder.block.{k}.layer."
        w = {n: S.get(p + n + ".weight") for n in ("0.SelfAttention.q", "0.SelfAttention.k", "0.SelfAttention.v", "0.SelfAttention.o", "0.layer_norm", "1.DenseReluDense.wi_0", "1.DenseReluDense.wi_1", "1.DenseReluDense.wo",
                                                   "1.layer_norm")}
        for j, x in enumerate(X):
            n = x.shape[1]
            h = _norm(x, w["0.layer_norm"])
            q, key, v = (F.linear(h, w["0.SelfAttention." + c]).view(1, n, 64, 64).transpose(1, 2) for c in "qkv")
            s = q @ key.transpose(2, 3) + bias[_near(n)].permute(2, 0, 1)[None]
            x = x + F.linear((torch.softmax(s, -1) @ v).transpose(1, 2).reshape(1, n, -1), w["0.SelfAttention.o"])
            h = _norm(x, w["1.layer_norm"])
            X[j] = x + F.linear(F.gelu(F.linear(h, w["1.DenseReluDense.wi_0"]), approximate="tanh") * F.linear(h, w["1.DenseReluDense.wi_1"]), w["1.DenseReluDense.wo"])
        del w
    last = S.get("encoder.final_layer_norm.weight")
    out = []
    for x in X:
        z, m = torch.zeros(1, most, x.shape[-1]), torch.zeros(1, most, dtype=torch.long)
        z[:, :x.shape[1]], m[:, :x.shape[1]] = _norm(x, last), 1
        out.append((z, m))
    return out


# ------------------------------------------------------------------ the maker
NAMES = (("patchify_proj", "proj_in"), ("adaln_single", "time_embed"), ("q_norm", "norm_q"), ("k_norm", "norm_k"))
BASE = "model.diffusion_model."


def maker(file):
    from diffusers import LTXVideoTransformer3DModel
    from torch.ao.quantization import per_channel_dynamic_qconfig, quantize_dynamic
    torch.backends.quantized.engine = "x86"
    S = Store(file)
    with torch.device("meta"):
        m = LTXVideoTransformer3DModel(in_channels=128, out_channels=128, patch_size=1, patch_size_t=1, num_attention_heads=32, attention_head_dim=64, cross_attention_dim=2048, num_layers=28, activation_fn="gelu-approximate",
                                       qk_norm="rms_norm_across_heads", norm_elementwise_affine=False, norm_eps=1e-6, caption_channels=4096, attention_bias=True, attention_out_bias=True)

    def fill(part, start, names):
        d = {}
        for n in names:
            k = n[len(start):]
            for a, b in NAMES:
                k = k.replace(a, b)
            d[k] = S.get(n)
        return part.load_state_dict(d, strict=False, assign=True)

    blocks = BASE + "transformer_blocks."
    fill(m, BASE, [n for n in S.names(BASE) if not n.startswith(blocks)])
    for i, b in enumerate(m.transformer_blocks):
        left = fill(b, f"{blocks}{i}.", S.names(f"{blocks}{i}."))
        if left.missing_keys or left.unexpected_keys:
            raise RuntimeError("the maker isn't the expected one")
        quantize_dynamic(b, {n: per_channel_dynamic_qconfig for n, l in b.named_modules() if isinstance(l, nn.Linear)}, dtype=torch.qint8, inplace=True)
        gc.collect()
    if any(p.is_meta for p in m.parameters()):
        raise RuntimeError("the maker isn't whole")
    m.rope = type(m.rope)(dim=2048, base_num_frames=20, base_height=2048, base_width=2048, patch_size=1, patch_size_t=1, theta=10000.0)
    return m.eval()


def developer(file, conf, half):
    """the part that turns pictures into drawings (half = "encoder") or back ("decoder")"""
    from diffusers import AutoencoderKLLTXVideo
    from diffusers.loaders.single_file_utils import convert_ltx_vae_checkpoint_to_diffusers
    S = Store(file)
    d = convert_ltx_vae_checkpoint_to_diffusers({n: S.get(n) for n in S.names("vae.")})
    with torch.device("meta"):
        v = AutoencoderKLLTXVideo.from_config(json.load(open(conf, encoding="utf-8")))
    left = v.load_state_dict(d, strict=False, assign=True)
    if [k for k in left.missing_keys if k.startswith((half, "latents_"))]:
        raise RuntimeError("the developer isn't whole")
    setattr(v, {"encoder": "decoder", "decoder": "encoder"}[half], None)
    return v.eval()


def picture(f, w, h):
    from PIL import Image
    im = Image.open(f).convert("RGB")
    k = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))), Image.Resampling.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return torch.from_numpy(np.asarray(im.crop((x, y, x + w, y + h))).copy()).float().permute(2, 0, 1)[None, :, None] / 127.5 - 1


def places(f, h, w, fps, at=None):
    t, y, x = torch.stack(torch.meshgrid(torch.arange(f), torch.arange(h), torch.arange(w), indexing="ij")).float().flatten(1)
    t = (t * 8 - 7).clamp(min=0) if at is None else t * 0 + at
    return torch.stack([t / fps, y * 32, x * 32])[None]


pack = lambda z: z.flatten(2).transpose(1, 2)                            # noqa: E731


def draw(m, j, words, mask, first, last):
    f, h, w = (j["n"] - 1) // 8 + 1, j["h"] // 32, j["w"] // 32
    g = torch.Generator().manual_seed(int(j.get("seed", 5)))
    noise = torch.randn(1, 128, f, h, w, generator=g)
    given, known = torch.zeros_like(noise), torch.zeros(1, 1, f, h, w)
    given[:, :, 0], known[:, :, 0] = first[:, :, 0], 1.0
    z, c, at = pack(noise * (1 - known) + given * known), pack(known)[..., 0], places(f, h, w, j["fps"])
    if last is not None:                                                 # the last painting stands beside the film, at its own time
        q = pack(last)
        z, c = torch.cat([q, z], 1), torch.cat([torch.full((1, q.shape[1]), 1.0), c], 1)
        at = torch.cat([places(1, h, w, j["fps"], j["n"] - 1 + int(j.get("after", 0))), at], 2)
    extra = z.shape[1] - f * h * w
    for a, b in zip(SIG, SIG[1:]):
        t = torch.minimum(torch.tensor([[a * 1000.0]]), (1 - c) * 1000)
        o = m(hidden_states=z, encoder_hidden_states=words, timestep=t, encoder_attention_mask=mask, video_coords=at, return_dict=False)[0]
        z = torch.where(a - 1e-6 < 1 - c[..., None], z + (b - a) * o, z)
    return z[:, extra:].transpose(1, 2).reshape(1, 128, f, h, w)


def lively(z) -> float:
    """how much of what is in the picture has become something else on the way, seen in its numbers, before anything is developed: under .25 nobody moves, over .8 hardly anything stays"""
    a, b = z[0, :, 1:2], z[0, :, 2:]
    c = 1 - (a * b).sum(0) / ((a * a).sum(0) * (b * b).sum(0)).sqrt().clamp(min=1e-6)
    return float(torch.quantile(c.amax(0).flatten(), .9))


def main(job):
    torch.set_num_threads(int(job.get("threads", 2)))
    box, jobs = job["box"], job["shots"]
    P = lambda j, e: os.path.join(box, j["key"] + e)                    # noqa: E731
    todo = [j for j in jobs if not os.path.exists(P(j, ".mp4"))]
    raw = [j for j in todo if not os.path.exists(P(j, ".npy"))]
    with torch.inference_mode():
        if raw:
            E = {}
            for j in raw:
                E[j["words"]] = os.path.join(box, "w" + hashlib.sha256(j["words"].encode()).hexdigest()[:24] + ".npz")
            new = [t for t, f in E.items() if not os.path.exists(f)]
            for t, (z, m) in zip(new, read_words(job["reader"], job["speller"], new) if new else []):
                np.savez(E[t] + ".half.npz", z=z.half().numpy(), m=m.numpy())
                os.replace(E[t] + ".half.npz", E[t])
            tell(words=len(new))
            v = developer(job["maker"], job["conf"], "encoder")
            mean, std = (getattr(v, n).view(1, -1, 1, 1, 1).clone() for n in ("latents_mean", "latents_std"))
            see = lambda f, j: (v.encode(picture(f, j["w"], j["h"])).latent_dist.mode() - mean) / std  # noqa: E731
            C = {j["key"]: (see(j["first"], j), see(j["last"], j) if j.get("last") else None) for j in raw}
            del v, see
            gc.collect()
            m = maker(job["maker"])
            tell(maker=1)
            for j in raw:
                if job.get("end") and time.time() > job["end"]:
                    tell(no=j["key"], why="time")
                    continue
                q = np.load(E[j["words"]], allow_pickle=False)
                z = draw(m, j, torch.from_numpy(q["z"]).float(), torch.from_numpy(q["m"]), *C[j["key"]])
                if j.get("after") and lively(z) < STILL:                 # everybody stands still: once more, with nothing that holds them
                    x = draw(m, j, torch.from_numpy(q["z"]).float(), torch.from_numpy(q["m"]), C[j["key"]][0], None) if j.get("free") and not (job.get("end") and time.time() > job["end"]) else None
                    tell(again=j["key"], was=round(lively(z), 2), now=None if x is None else round(lively(x), 2))
                    if x is None or lively(x) < STILL:                   # nobody wants to move here: a living drawing breathes and blinks, this wouldn't
                        tell(no=j["key"], why="still")
                        continue
                    z = x
                np.save(P(j, ".half.npy"), z.half().numpy())
                os.replace(P(j, ".half.npy"), P(j, ".npy"))
                tell(drawn=j["key"])
            del m, C
            gc.collect()
        v = developer(job["maker"], job["conf"], "decoder")
        mean, std = (getattr(v, n).view(1, -1, 1, 1, 1) for n in ("latents_mean", "latents_std"))
        for j in todo:
            if not os.path.exists(P(j, ".npy")):
                continue
            z = torch.from_numpy(np.load(P(j, ".npy"), allow_pickle=False)).float() * std + mean
            z = .975 * z + .025 * torch.randn(z.shape, generator=torch.Generator().manual_seed(5))
            x = v.decode(z, torch.tensor([.05]), return_dict=False)[0][0].permute(1, 2, 3, 0).numpy() / 2 + .5
            x = (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)
            h, w = x.shape[1:3]
            q = subprocess.run([job["ff"], "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(j["fps"]), "-i", "-", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", P(j, ".half.mp4")], input=x.tobytes())
            if q.returncode:
                tell(no=j["key"], why="film")
                continue
            os.replace(P(j, ".half.mp4"), P(j, ".mp4"))
            tell(done=j["key"], file=P(j, ".mp4"))


if __name__ == "__main__":
    main(json.load(open(sys.argv[1], encoding="utf-8")))
