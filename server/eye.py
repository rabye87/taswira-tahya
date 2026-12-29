"""👁️ 9.7 a small eye: does this picture show what these words say? It reads both and says how near they are; no AI service is asked, nothing leaves this server.
  model    CLIP ViT-B/32 (OpenAI, MIT), Xenova's int8 copy in ONNX, pinned; about 150 MB, fetched once
Used for the pictures of a film: a photograph found in a library, or one that was painted here, is only taken when it does show its scene (draw.py, finder.py)."""
import io
import os
import re
import threading
import unicodedata
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get("EYE_DIR") or Path(os.environ.get("AMPIXA_TH_CACHE") or Path.home() / ".cache") / "eye")
_lock, _m = threading.Lock(), {}
MEAN, STD = np.array([.48145466, .4578275, .40821073], np.float32), np.array([.26862954, .26130258, .27577711], np.float32)
# what a picture must not look like more than its own words
NOT = ("a page of text, a screenshot or a poster with writing", "a diagram, a map or a logo", "a deformed body with strange hands", "a cartoon or a drawing", "a random blurry photo of nothing")


class Words:
    """CLIP's own way of cutting a sentence in pieces (BPE), small and with no package"""
    def __init__(self, vocab: Path, merges: Path):
        import json
        self.v = json.loads(vocab.read_text(encoding="utf-8"))
        m = [tuple(x.split()) for x in merges.read_text(encoding="utf-8").split("\n")[1:] if len(x.split()) == 2]
        self.rank = {x: i for i, x in enumerate(m)}
        plain = [*range(33, 127), *range(161, 173), *range(174, 256)]
        self.b = {b: chr(b) for b in plain}
        self.b.update({b: chr(256 + i) for i, b in enumerate(b for b in range(256) if b not in self.b)})

    def ids(self, text: str) -> list:
        out = []
        for w in re.findall(r"'s|'t|'re|'ve|'m|'ll|'d|[^\W\d_]+|\d|[^\s\w]+|_+", re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).lower().strip()):
            p = [self.b[x] for x in w.encode("utf-8")]
            p[-1] += "</w>"
            while len(p) > 1:
                r, i = min((self.rank.get((p[i], p[i + 1]), 1 << 30), i) for i in range(len(p) - 1))
                if r == 1 << 30:
                    break
                p[i:i + 2] = [p[i] + p[i + 1]]
            out += [self.v.get(x, 49407) for x in p]
        return out


def load():
    with _lock:
        if not _m:
            import onnxruntime as ort
            import weights
            weights.bring("eye", ROOT)
            o = ort.SessionOptions()
            o.intra_op_num_threads = 2
            _m.update(tok=Words(ROOT / "vocab.json", ROOT / "merges.txt"), **{k: ort.InferenceSession(str(ROOT / f"onnx/{k}_model_quantized.onnx"), o, providers=["CPUExecutionProvider"]) for k in ("text", "vision")})
        return _m


def _norm(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-6)


def says(texts) -> np.ndarray:
    m, out = load(), []
    for t in texts:
        ids = [49406] + m["tok"].ids(t)[:75] + [49407]
        got = m["text"].run(["text_embeds"], {"input_ids": np.array([ids], np.int64), **({"attention_mask": np.ones((1, len(ids)), np.int64)} if any(i.name == "attention_mask" for i in m["text"].get_inputs()) else {})})
        out.append(got[0][0])
    return _norm(np.stack(out))


def shows(pics) -> np.ndarray:
    from PIL import Image
    m, l = load(), []
    for b in pics:
        im = b if isinstance(b, Image.Image) else Image.open(io.BytesIO(b))
        im.draft("RGB", (640, 640))
        im = im.convert("RGB")
        s = 224 / min(im.size)
        im = im.resize((max(224, round(im.width * s)), max(224, round(im.height * s))), Image.BICUBIC)
        # a tall picture is looked at whole: its upper part and its middle
        cuts = [(0, 0)] if im.width == im.height else [((im.width - 224) // 2, (im.height - 224) // 2), ((im.width - 224) // 4, (im.height - 224) // 6)]
        l.append(np.mean([_norm(m["vision"].run(["image_embeds"], {"pixel_values": ((np.asarray(im.crop((x, y, x + 224, y + 224)), np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)[None]})[0])[0] for x, y in cuts], 0))
    return _norm(np.stack(l))


def fit(pics, words: str) -> list:
    """for each picture: (how near it is to the words, 0..1 that it is them and none of the wrong things)"""
    t = says([words[:300], *NOT])
    c = shows(pics) @ t.T
    e = np.exp(100 * (c - c.max(1, keepdims=True)))
    return [(round(float(a[0]), 4), round(float(p[0] / p.sum()), 3)) for a, p in zip(c, e)]


GOOD = (.245, .5)                                       # measured on 60 pictures: what shows its words is above, what shows something else is under


def good(f) -> bool:
    return f[0] >= GOOD[0] and f[1] >= GOOD[1]
