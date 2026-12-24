"""🎨 5.4 pictures from words, on this server's own CPU: no GPU, no other account, nothing paid.
  model    LCM Dreamshaper v7 (MIT), Intel's int8 copy for OpenVINO (Apache-2.0), pinned; about 1 GB, fetched once
  checker  Falconsai's picture classifier (Apache-2.0), ONNX: an indecent picture is never given back
The words arrive in English (the agent writes them, helper.py); refused() stops what must not be drawn before any work."""
import io
import os
import re
import subprocess
import sys
import threading
import time
import unicodedata
from pathlib import Path

import numpy as np

REPO, REV = "OpenVINO/LCM_Dreamshaper_v7-int8-ov", "340a03e5488f36f7f222e6efa29819850ad7e4be"
SAFE, SAFE_REV = "onnx-community/nsfw_image_detection-ONNX", "1ceb3c7fe1e9f3f2507e6df577437f23a9149fd5"
FILES = ("text_encoder/openvino_model.xml", "text_encoder/openvino_model.bin", "tokenizer/vocab.json", "tokenizer/merges.txt",
         "unet/openvino_model.xml", "unet/openvino_model.bin", "vae_decoder/openvino_model.xml", "vae_decoder/openvino_model.bin")
SIZES = {"9:16": (448, 640), "16:9": (704, 448), "1:1": (576, 576), "4:5": (512, 640)}
ROOT = Path(os.environ.get("DRAW_DIR") or Path(os.environ.get("AMPIXA_TH_CACHE") or Path.home() / ".cache") / "draw")
THREADS = max(1, min(int(os.environ.get("DRAW_THREADS", "2")), len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else 2))
S = {"m": None, "stage": ""}

# what is never drawn, whoever asks (the agent has the same rule; this one needs no AI)
_BARE = (r"nud\w*|naked|nsfw|porn\w*|sex|sexy|sexual\w*|erotic\w*|hentai|topless|bottomless|lingerie|underwear|bikini|thong|breasts?|boobs?|nipples?|genital\w*|penis|vagina|"
         r"buttocks|cleavage|undress\w*|seductive|provocative|fetish|bondage|orgasm|see.?through|gore|gory|behead\w*|decapitat\w*|mutilat\w*|dismember\w*|torture\w*|swastika|"
         r"عاري\w*|عريان\w*|عري|عريانه|سكسي?|جنس|جنسي|بورنو")
BAD = re.compile(rf"(?<!\w)(?:{_BARE})(?!\w)", re.I)


def refused(text: str) -> bool:
    return bool(BAD.search(unicodedata.normalize("NFKC", text or "").replace("ة", "ه")))


def _pip(*pkgs):
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", *pkgs], capture_output=True, text=True, timeout=1200)
    if r.returncode:
        raise RuntimeError("pip: " + (r.stderr or r.stdout)[-200:])


def fetch():
    """the packages and the model's files, once (they stay in the server's cache)"""
    try:
        import openvino  # noqa: F401
    except ImportError:
        S["stage"] = "نركّبو المحرّك"
        _pip("--no-deps", "openvino==2025.4.1")
    from huggingface_hub import hf_hub_download
    S["stage"] = "ننزّلو الموديل (مرّة وحدة)"
    for f in FILES:
        if not (ROOT / f).exists():
            hf_hub_download(REPO, f, revision=REV, local_dir=str(ROOT))
    if not (ROOT / "safe" / "onnx" / "model_int8.onnx").exists():
        hf_hub_download(SAFE, "onnx/model_int8.onnx", revision=SAFE_REV, local_dir=str(ROOT / "safe"))


class Words:
    """CLIP's own way of cutting a sentence in pieces (BPE), small and with no package"""
    def __init__(self):
        import json
        self.v = json.loads((ROOT / "tokenizer/vocab.json").read_text(encoding="utf-8"))
        m = [tuple(x.split()) for x in (ROOT / "tokenizer/merges.txt").read_text(encoding="utf-8").split("\n")[1:] if len(x.split()) == 2]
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
    if S["m"]:
        return S["m"]
    fetch()
    import onnxruntime as ort
    import openvino as ov
    S["stage"] = "نحلّو الموديل"
    core, cfg = ov.Core(), {"PERFORMANCE_HINT": "LATENCY", "INFERENCE_NUM_THREADS": THREADS}
    core.set_property({"CACHE_DIR": str(ROOT / "ov")})
    o = ort.SessionOptions()
    o.intra_op_num_threads = THREADS
    S["m"] = {"tok": Words(), **{k: core.compile_model(str(ROOT / d / "openvino_model.xml"), "CPU", cfg) for k, d in (("text", "text_encoder"), ("unet", "unet"), ("vae", "vae_decoder"))},
              "safe": ort.InferenceSession(str(ROOT / "safe/onnx/model_int8.onnx"), o, providers=["CPUExecutionProvider"])}
    return S["m"]


def indecent(img) -> float:
    x = np.asarray(img.convert("RGB").resize((224, 224), 2), np.float32) / 127.5 - 1
    s = S["m"]["safe"]
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0]
    e = np.exp(y - y.max())
    return float(e[1] / e.sum())                       # labels: 0 normal, 1 nsfw


def picture(words: str, ratio="9:16", seed=None, steps=6, on=lambda p, t: None) -> bytes:
    """English words -> a JPEG. on(progress 0..1, what is being done)"""
    from PIL import Image, ImageFilter
    if refused(words):
        raise ValueError("refused")
    on(.02, S["stage"] or "نحضّرو")
    m = load()
    S["stage"] = ""
    W, H = SIZES.get(ratio, SIZES["9:16"])
    rng = np.random.default_rng(seed)
    ids = m["tok"].ids(words[:600])[:75]
    ids = [49406] + ids + [49407] * (76 - len(ids))
    emb = m["text"](np.array([ids], np.int64))[0]
    a = np.cumprod(1 - np.linspace(.00085 ** .5, .012 ** .5, 1000, dtype=np.float64) ** 2)
    org = (np.arange(1, 51) * 20 - 1)[::-1]
    ts = org[np.floor(np.linspace(0, 50, steps, endpoint=False)).astype(int)]
    w = 7.0 * 1000 * np.exp(np.arange(128) * -(np.log(10000.0) / 127))
    cond = np.concatenate([np.sin(w), np.cos(w)])[None].astype(np.float32)
    x = rng.standard_normal((1, 4, H // 8, W // 8)).astype(np.float32)
    for i, t in enumerate(ts):
        on(.1 + .7 * i / steps, "نرسمو")
        eps = m["unet"]({"sample": x, "timestep": np.array([t], np.int64), "encoder_hidden_states": emb, "timestep_cond": cond})[0]
        s = t * 10.0
        x0 = (x - (1 - a[t]) ** .5 * eps) / a[t] ** .5
        d = s / (s * s + .25) ** .5 * x0 + .25 / (s * s + .25) * x
        if i + 1 < steps:
            p = a[ts[i + 1]]
            d = p ** .5 * d + (1 - p) ** .5 * rng.standard_normal(x.shape)
        x = d.astype(np.float32)
    on(.82, "نكمّلو الألوان")
    y = m["vae"](x / np.float32(.18215))[0][0].transpose(1, 2, 0)
    img = Image.fromarray((np.clip(y / 2 + .5, 0, 1) * 255).round().astype(np.uint8))
    bad = indecent(img)
    if bad > .6:
        raise ValueError("refused")
    img = img.resize((round(W * 1.75), round(H * 1.75)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2))
    b = io.BytesIO()
    img.save(b, "JPEG", quality=92)
    return b.getvalue()


# ------------------------------------------------------------------ the words: Tunisian (or any language) -> a good English description
RULES = """You prepare descriptions for a picture generator (a small open model). The person's words (Tunisian Arabic, Arabic, French or English, with typing mistakes): «{t}»
The picture is {r}. Answer JSON {{"ok": true or false, "en": "one English description, 12 to 32 words: first the one main subject, large and centered (a person: waist-up portrait), exactly what was asked, then the place in 2 to 5 words, the light and the style (photo, sharp, unless another style is asked);
few objects, because this model gets lost in crowded scenes; no text in the picture", "why": "only when not ok: one short sentence in Tunisian Arabic"}}. ok is false for: nudity, sexual or revealing pictures, anything sexual or hurtful about children, cruelty and gore, hate,
a named real person (a celebrity, a politician, someone they know), a false document or money. People are always fully and modestly dressed: say it in the description. Never change the subject of the person."""


def describe(gem, text: str, ratio: str):
    """gem(parts, max tokens) -> (dict, who, secs). Returns the English words; ValueError("refused: ...") when it must not be drawn"""
    t = re.sub(r"\s+", " ", text).strip()[:400]
    if refused(t):
        raise ValueError("refused")
    d = gem([{"text": RULES.format(t=t.replace("»", ""), r={"9:16": "tall", "4:5": "tall", "1:1": "square", "16:9": "wide"}.get(ratio, "tall"))}], 400)[0]
    if not isinstance(d, dict) or (d.get("ok") is not False and not str(d.get("en") or "").strip()):
        raise RuntimeError("no answer")
    if d.get("ok") is False or refused(str(d["en"])):
        raise ValueError("refused: " + str(d.get("why") or "")[:160])
    return re.sub(r"\s+", " ", str(d["en"])).strip()[:500]


# ------------------------------------------------------------------ the jobs: the model lives in its own process, so all its memory goes back when it rests
jobs, line, P = {}, threading.Condition(), {"p": None, "used": 0.0, "on": False}


def _worker():
    import json
    env = {**os.environ, "OMP_NUM_THREADS": str(THREADS)}
    p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "worker"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env, bufsize=1)
    P["p"] = p
    return p, json


def _stop():
    p, P["p"] = P["p"], None
    if p and p.poll() is None:
        p.kill()
        p.wait()


def _run(j):
    p, json = (P["p"], __import__("json")) if P["p"] and P["p"].poll() is None else _worker()
    timer = threading.Timer(1500, _stop)                       # the first time it fetches 1 GB; never longer than that
    timer.start()
    try:
        p.stdin.write(json.dumps({"words": j["en"], "ratio": j["ratio"], "seed": j["seed"], "out": j["out"]}) + "\n")
        p.stdin.flush()
        for row in p.stdout:
            if not row.startswith("@@"):
                continue
            d = json.loads(row[2:])
            if "p" in d:
                j["p"], j["stage"] = d["p"], d["stage"]
            elif d.get("ok"):
                j["jpg"] = Path(j["out"]).read_bytes()
                return
            else:
                raise (ValueError if d.get("err") == "refused" else RuntimeError)(d.get("err") or "failed")
        raise RuntimeError("the painter stopped")
    finally:
        timer.cancel()
        Path(j["out"]).unlink(missing_ok=True)


def _loop():
    while True:
        with line:
            j = next((x for x in jobs.values() if x["state"] == "wait"), None)
            if not j:
                line.wait(60)
                if P["p"] and time.time() - P["used"] > 420 and not any(x["state"] == "wait" for x in jobs.values()):
                    _stop()
                continue
            j["state"] = "work"
        try:
            _run(j)
            j["state"] = "done"
        except ValueError:
            j.update(state="error", why="هذي ما نجّموش نرسموها.")
        except Exception as e:  # noqa: BLE001
            print("draw:", str(e)[:200], flush=True)
            j.update(state="error", why="الرسّام وقف في النصّ. عاود بعد شويّة.")
            _stop()
        P["used"] = j["end"] = time.time()


def start(uid, en: str, ratio: str, seed=None) -> str:
    import secrets
    import tempfile
    with line:
        for k in [k for k, x in jobs.items() if x.get("end") and time.time() - x["end"] > 1800]:
            jobs.pop(k)
        if sum(x["state"] in ("wait", "work") for x in jobs.values()) >= 6 or sum(x["uid"] == uid and x["state"] in ("wait", "work") for x in jobs.values()) >= 3:
            raise RuntimeError("busy")
        i = secrets.token_urlsafe(12)
        jobs[i] = {"uid": uid, "en": en, "ratio": ratio if ratio in SIZES else "9:16", "seed": seed, "state": "wait", "p": 0.0, "stage": "في الصف", "t": time.time(), "out": str(Path(tempfile.gettempdir()) / f"draw_{i}.jpg")}
        if not P["on"]:
            P["on"] = True
            threading.Thread(target=_loop, daemon=True).start()
        line.notify_all()
    return i


def look(uid, i: str) -> dict:
    j = jobs.get(i)
    if not j or j["uid"] != uid:
        raise KeyError(i)
    return {"state": j["state"], "p": round(j["p"], 2), "stage": j["stage"], "ahead": sum(x["state"] in ("wait", "work") and x["t"] < j["t"] for x in jobs.values()), "why": j.get("why", ""), "en": j["en"], "secs": round((j.get("end") or time.time()) - j["t"])}


if __name__ == "__main__" and sys.argv[1:] == ["worker"]:
    import json
    try:
        os.nice(3)
    except OSError:
        pass
    out, sys.stdout = sys.stdout, sys.stderr

    def tell(**d):
        out.write("@@" + json.dumps(d, ensure_ascii=False) + "\n")
        out.flush()
    for row in sys.stdin:
        o, go = json.loads(row), threading.Event()

        def beat(go=go):                                   # while it loads, what it is doing is told
            while not go.wait(1):
                if S["stage"]:
                    tell(p=.05, stage=S["stage"])
        threading.Thread(target=beat, daemon=True).start()
        try:
            Path(o["out"]).write_bytes(picture(o["words"], o["ratio"], o["seed"], on=lambda p, t: tell(p=p, stage=t)))
            tell(ok=True)
        except Exception as e:  # noqa: BLE001
            print("draw worker:", repr(e)[:300], file=sys.stderr, flush=True)
            tell(ok=False, err=str(e)[:160] or "failed")
        go.set()
