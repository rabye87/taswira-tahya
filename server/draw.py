"""🎨 5.4 pictures from words, on this server's own CPU: no GPU, no other account, nothing paid.
  model    LCM Dreamshaper v7 (MIT), Intel's int8 copy for OpenVINO (Apache-2.0), pinned; about 1 GB, fetched once
  photos   9.7 SDXL-Lightning in 2 steps (OpenRAIL++), its int8 copy for OpenVINO, pinned; about 4.5 GB, fetched once: pictures that look like photographs, and the
           same invented face at every age. It takes over when this machine has the room for it; the small one stays for the others
  the GPU  9.8 a free one, when the owner has it (cloud.py): it paints first, in seconds; what it can't do is painted here
  lines    9.9.1 two: what the GPU can paint never stands behind a slow picture, and a slow picture that is not ready yet is taken over by the GPU when it is back
  checker  Falconsai's picture classifier (Apache-2.0), ONNX: an indecent picture is never given back, whoever painted it
The words arrive in English (the agent writes them, helper.py); refused() stops what must not be drawn before any work."""
import contextlib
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


SIZES = {"9:16": (448, 640), "16:9": (704, 448), "1:1": (576, 576), "4:5": (512, 640)}
ROOT = Path(os.environ.get("DRAW_DIR") or Path(os.environ.get("AMPIXA_TH_CACHE") or Path.home() / ".cache") / "draw")
THREADS = max(1, min(int(os.environ.get("DRAW_THREADS", "2")), len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else 2))
S = {"m": None, "stage": ""}
# 9.7 the painter of photographs: its sizes, and whether this machine has the memory (while it paints it needs about 7 GB) and the disk for it
XL_SIZES, XL = {"9:16": (576, 1024), "16:9": (1024, 576), "1:1": (832, 832), "4:5": (704, 896)}, ROOT / "xl"


def _free_gb() -> float:
    """the memory that is really free for this program, in GB"""
    num = lambda p: int(t) if (t := Path(p).read_text().strip()).isdigit() else 1 << 62
    try:
        room = [int(re.search(r"MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text())[1]) / 1e6]
    except (OSError, TypeError, ValueError):
        return 0.0
    # in a container the machine's number says nothing: its own limit does (the new and the old way of Linux to write it)
    for most, used, stat, idle in (("memory.max", "memory.current", "memory.stat", "inactive_file"), ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes", "memory/memory.stat", "total_inactive_file")):
        try:
            top, base = num(f"/sys/fs/cgroup/{most}"), Path("/sys/fs/cgroup")
            if top < 1 << 50:
                cache = re.search(rf"^{idle} (\d+)", (base / stat).read_text(), re.M)
                room.append((top - num(base / used) + (int(cache[1]) if cache else 0)) / 1e9)
        except OSError:
            pass
    # no limit to be seen on a big shared machine: a free Space has 16 GB, whatever the machine says
    if len(room) == 1 and room[0] > 20:
        try:
            room.append(16 - int(re.search(r"VmRSS:\s+(\d+)", Path("/proc/self/status").read_text())[1]) / 1e6 - 3)
        except (OSError, TypeError, ValueError):
            return 0.0
    return min(room)


def photos() -> bool:
    """can this server paint photographs?"""
    import shutil
    if os.environ.get("DRAW_XL", "auto") in ("0", "off"):
        return False
    here = (XL / "unet/openvino_model.bin").is_file()
    try:
        disk = here or shutil.disk_usage(ROOT if ROOT.is_dir() else Path.home()).free > 11e9
    except OSError:
        disk = here
    return disk and _free_gb() > 7.5

# what is never drawn, whoever asks (the agent has the same rule; this one needs no AI)
_BARE = (r"nud\w*|naked|nsfw|porn\w*|sex|sexy|sexual\w*|erotic\w*|hentai|topless|bottomless|lingerie|underwear|bikini|thong|breasts?|boobs?|nipples?|genital\w*|penis|vagina|"
         r"buttocks|cleavage|undress\w*|seductive|provocative|fetish|bondage|orgasm|see.?through|gore|gory|behead\w*|decapitat\w*|mutilat\w*|dismember\w*|torture\w*|swastika|"
         r"عاري\w*|عريان\w*|عري|عريانه|سكسي?|جنس|جنسي|بورنو")
BAD = re.compile(rf"(?<!\w)(?:{_BARE})(?!\w)", re.I)


def refused(text: str) -> bool:
    return bool(BAD.search(unicodedata.normalize("NFKC", text or "").replace("ة", "ه")))



def fetch():
    """the packages and the model's files, once (they stay in the server's cache)"""
    try:
        import openvino  # noqa: F401
    except ImportError:
        S["stage"] = "نركّبو المحرّك"
        import pkgs
        pkgs.install("openvino")
    import weights
    S["stage"] = "ننزّلو الموديل (مرّة وحدة)"
    weights.bring("draw", ROOT)
    weights.bring("safe", ROOT / "safe")


def load():
    if S["m"] and S["m"].get("kind") != "xl":
        return S["m"]
    S["m"] = None
    fetch()
    import onnxruntime as ort
    import openvino as ov
    from eye import Words
    S["stage"] = "نحلّو الموديل"
    core, cfg = ov.Core(), {"PERFORMANCE_HINT": "LATENCY", "INFERENCE_NUM_THREADS": THREADS}
    core.set_property({"CACHE_DIR": str(ROOT / "ov")})
    o = ort.SessionOptions()
    o.intra_op_num_threads = THREADS
    S["m"] = {"tok": Words(ROOT / "tokenizer/vocab.json", ROOT / "tokenizer/merges.txt"), **{k: core.compile_model(str(ROOT / d / "openvino_model.xml"), "CPU", cfg) for k, d in (("text", "text_encoder"), ("unet", "unet"), ("vae", "vae_decoder"))},
              "safe": ort.InferenceSession(str(ROOT / "safe/onnx/model_int8.onnx"), o, providers=["CPUExecutionProvider"])}
    return S["m"]


def load_xl():
    """the painter of photographs; one painter at a time stays in memory"""
    if (S["m"] or {}).get("kind") == "xl":
        return S["m"]
    try:
        import openvino  # noqa: F401
    except ImportError:
        S["stage"] = "نركّبو المحرّك"
        import pkgs
        pkgs.install("openvino")
    import weights
    S["stage"] = "ننزّلو رسّام التصاور الحقيقية (مرّة وحدة)"
    weights.bring("drawxl", XL)
    weights.bring("safe", ROOT / "safe")
    import onnxruntime as ort
    import openvino as ov
    from eye import Words as Cut
    S["m"], S["stage"] = None, "نحلّو الموديل"
    core, cfg = ov.Core(), {"PERFORMANCE_HINT": "LATENCY", "INFERENCE_NUM_THREADS": THREADS}
    core.set_property({"CACHE_DIR": str(XL / "ov")})
    o = ort.SessionOptions()
    o.intra_op_num_threads = THREADS
    S["m"] = {"kind": "xl", "tok": Cut(XL / "tokenizer/vocab.json", XL / "tokenizer/merges.txt"), "safe": ort.InferenceSession(str(ROOT / "safe/onnx/model_int8.onnx"), o, providers=["CPUExecutionProvider"]),
              **{k: core.compile_model(str(XL / d / "openvino_model.xml"), "CPU", cfg) for k, d in (("text", "text_encoder"), ("text2", "text_encoder_2"), ("unet", "unet"), ("vae", "vae_decoder"), ("enc", "vae_encoder"))}}
    return S["m"]


def _said(m, words):
    """the words as SDXL reads them: two readers, the last layer but one of each"""
    ids = m["tok"].ids(words[:600])[:75]
    a = np.array([[49406] + ids + [49407] * (76 - len(ids))], np.int64)
    b = np.array([[49406] + ids + [49407] + [0] * (75 - len(ids))], np.int64)
    n1, n2 = ({o.get_any_name(): v for o, v in m[k](x).items()} for k, x in (("text", a), ("text2", b)))
    last = lambda n: n[sorted((k for k in n if k.startswith("hidden_states")), key=lambda k: int(k.split(".")[1]))[-2]]
    return np.concatenate([last(n1), last(n2)], -1), n2["text_embeds"]


def photo(words: str, ratio="9:16", seed=None, on=lambda p, t: None, like=None) -> bytes:
    """9.7 English words -> a photograph (JPEG). like: another picture that was painted here: the same face, place and light, changed only by the new words (an older face)"""
    from PIL import Image, ImageFilter
    if refused(words):
        raise ValueError("refused")
    on(.02, S["stage"] or "نحضّرو")
    m = load_xl()
    S["stage"] = ""
    W, H = XL_SIZES.get(ratio, XL_SIZES["9:16"])
    rng = np.random.default_rng(seed)
    on(.08, "نقراو الطلب")
    emb, pool = _said(m, words)
    ac = np.cumprod(1 - np.linspace(.00085 ** .5, .012 ** .5, 1000, dtype=np.float64) ** 2)
    ts = (999, 499)                                    # the two moments that this model was taught
    s = [*(((1 - ac[t]) / ac[t]) ** .5 for t in ts), 0.0]
    x = rng.standard_normal((1, 4, H // 8, W // 8)) * s[0]
    if like:
        im = np.asarray(Image.open(io.BytesIO(like)).convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 127.5 - 1
        x = x + m["enc"](im.transpose(2, 0, 1)[None])[0][:, :4] * .13025
    ids = np.array([[H, W, 0, 0, H, W]], np.float32)
    for i, t in enumerate(ts):
        on(.12 + .33 * i, "نرسمو")
        e = m["unet"]({"sample": (x / (s[i] ** 2 + 1) ** .5).astype(np.float32), "timestep": np.array([float(t)], np.float32), "encoder_hidden_states": emb, "text_embeds": pool, "time_ids": ids})[0]
        x = x + e * (s[i + 1] - s[i])
    on(.78, "نكمّلو الألوان")
    y = m["vae"]((x / .13025).astype(np.float32))[0][0].transpose(1, 2, 0)
    img = Image.fromarray((np.clip(y / 2 + .5, 0, 1) * 255).round().astype(np.uint8))
    if indecent(img) > .6:
        raise ValueError("refused")
    k = 1080 / min(W, H) if min(W, H) < 800 else 1.35
    img = img.resize((round(W * k), round(H * k)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.8, 55, 2))
    b = io.BytesIO()
    img.save(b, "JPEG", quality=92)
    return b.getvalue()


def painted(words: str, ratio="9:16", seed=None, on=lambda p, t: None, like=None, plain="") -> bytes:
    """the best that this machine can: a photograph when it has the room, else the small painter; what doesn't show its words is painted once more, and the better one is kept"""
    if not photos() and (S["m"] or {}).get("kind") != "xl":
        return picture(words, ratio, seed, on=on)
    seed, best = int(np.random.default_rng(seed).integers(1 << 31)) if seed is None else int(seed), None
    for k in range(1 if like else 2):
        try:
            b = photo(words, ratio, seed + 101 * k, on=lambda p, t, k=k: on(p if not k else .5 + p / 2, t if not k else "نعاودو باش تطلع خير"), like=like)
        except ValueError:                                 # the words were fine, the picture that came out was not: never shown; another one is painted, and looked at just the same
            if refused(words) or k or like:
                if best:
                    break
                raise
            continue
        try:
            import eye
            f = eye.fit([b], plain or words)[0]
        except Exception as e:  # noqa: BLE001 - without the eye the picture is taken as it is
            print("eye:", str(e)[:120], file=sys.stderr, flush=True)
            return b
        if best is None or f > best[0]:
            best = (f, b)
        if eye.good(f):
            break
    return best[1]


def _checker():
    """the checker alone, with no painter beside it"""
    if not S.get("safe"):
        import onnxruntime as ort
        import weights
        weights.bring("safe", ROOT / "safe")
        o = ort.SessionOptions()
        o.intra_op_num_threads = THREADS
        S["safe"] = ort.InferenceSession(str(ROOT / "safe/onnx/model_int8.onnx"), o, providers=["CPUExecutionProvider"])
    return S["safe"]


def seen(raw: bytes, plain: str) -> tuple:
    """9.8 a picture that came from the free GPU is looked at here before anybody sees it -> (JPEG, how well it shows its words, is that enough?). ValueError: it must not be shown"""
    from PIL import Image, ImageFilter
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    if indecent(img) > .6:
        raise ValueError("refused")
    k = 1080 / min(img.size)
    if k > 1:
        img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.4, 40, 2))
    b = io.BytesIO()
    img.save(b, "JPEG", quality=92)
    try:
        import eye
        f = eye.fit([b.getvalue()], plain)[0]
        return b.getvalue(), [float(v) for v in f], bool(eye.good(f))
    except Exception as e:  # noqa: BLE001 - without the eye the picture is taken as it is
        print("eye:", str(e)[:120], file=sys.stderr, flush=True)
        return b.getvalue(), [0.0, 0.0], True


def indecent(img) -> float:
    x = np.asarray(img.convert("RGB").resize((224, 224), 2), np.float32) / 127.5 - 1
    s = (S["m"] or {}).get("safe") or _checker()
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


SET = """You are the director of photography of a short film. Its person is invented: {h}. For each numbered moment of the scenario write ONE English description for a picture generator, 18 to 42 words:
one clear, concrete, filmable picture: who (always the invented person with exactly the words given for the moment, when somebody is needed), doing what, where, which light, from where it is seen. The same person, the same hair and eyes, everywhere.
No feelings without a picture, no writing in the picture, no split screen, not more than three people, no close-up of fingers unless it is asked. Everybody is fully and modestly dressed; children only in ordinary, safe, happy moments.
ok is false for: nudity, anything sexual, cruelty, anything hurtful about children, a named real person (a celebrity, a politician, someone they know), a false document.
The moments (number, what the scenario says, the person at that moment, a first try that you may keep or make better):
{l}
Answer JSON {{"l": [{{"i": number, "ok": true or false, "en": "the description", "plain": "the same in 5 to 12 simple words, without style or light", "q": "2 or 3 words to find such a photograph in a library"}}]}}"""


FACE = "close-up portrait of {}, looking at the camera, plain dark background, soft window light, 35mm film photograph, natural skin texture, shallow depth of field"


def face(sex: str, age: int) -> str:
    """the invented person of a film at an age, in this server's own words (the same as js/cast.js): the faces that melt in one another are only ever this person's"""
    f, n = sex == "f", max(4, min(int(age), 95))
    kid, one, hair = ("girl", "woman", "long dark wavy") if f else ("boy", "man", "short dark curly")
    if n <= 11:
        return FACE.format(f"a happy {n} year old {kid} with {hair} hair and brown eyes, child face, dark blue sweater")
    if n <= 18:
        return FACE.format(f"a {n} year old teenage {kid} with {hair} hair and brown eyes, smooth skin, dark blue sweater")
    if n <= 35:
        return FACE.format(f"a {n} year old {one} with {hair} hair and brown eyes, dark blue sweater")
    if n <= 52:
        return FACE.format(f"a {n} year old {one} with {hair} hair with some grey, brown eyes, {'' if f else 'short beard, '}first wrinkles, dark blue sweater")
    grey = "grey" if n <= 68 else "white"
    return FACE.format(f"{'a' if n <= 68 else 'a very old'} {n} year old {one} with {'long' if f else 'short'} {grey} {'wavy' if f else 'curly'} hair, brown eyes, {'' if f else grey + ' beard, '}{'' if n <= 68 else 'deep '}wrinkles, dark blue sweater")


def describe_set(gem, items: list, hero: str) -> list:
    """9.7 all the moments of a film at once -> [{i, en, plain, q}] ({i, no: 1} for what must not be drawn)"""
    clean = lambda t, n: re.sub(r"\s+", " ", str(t or "")).replace("»", "").replace("«", "").strip()[:n]
    rows = [(i, clean(x.get("t"), 200), clean(x.get("who"), 160), clean(x.get("en"), 320)) for i, x in enumerate(items)]
    if any(refused(" ".join(r[1:])) for r in rows) or refused(hero):
        raise ValueError("refused")
    d = gem([{"text": SET.format(h=clean(hero, 160) or "nobody in particular: choose the people that each moment needs", l="\n".join(f"{i}. «{t}» | {w or '-'} | {e or '-'}" for i, t, w, e in rows))}], 220 * len(rows) + 200)[0]
    got, out = {x.get("i"): x for x in (d or {}).get("l") or [] if isinstance(x, dict)}, []
    for i, *_ in rows:
        x = got.get(i) or {}
        en, plain = clean(x.get("en"), 420), clean(x.get("plain"), 160)
        out.append({"i": i, "no": 1} if x.get("ok") is False or refused(en + " " + plain) else {"i": i, "en": en, "plain": plain, "q": re.sub(r"[^A-Za-z0-9 -]", " ", clean(x.get("q"), 50)).strip()})
    if not any(x.get("en") for x in out):
        raise RuntimeError("no answer")
    return out


# ------------------------------------------------------------------ the jobs: the model lives in its own process, so all its memory goes back when it rests
jobs, line, P = {}, threading.Condition(), {"p": None, "used": 0.0, "on": False}
_EYES = threading.Lock()
E = {"p": None, "used": 0.0}                           # 9.9.1 the eyes are a process of their own: they look at the GPU's pictures while the painter paints


def _worker(W):
    import json
    env = {**os.environ, "OMP_NUM_THREADS": str(THREADS)}
    p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "worker"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env, bufsize=1)
    W["p"] = p
    return p, json


def _stop(W=P):
    p, W["p"] = W["p"], None
    if p and p.poll() is None:
        p.kill()
        p.wait()


def _tell(j, most, **ask) -> dict:
    """one thing asked of the painter's own process -> what it says when it is done. most: seconds"""
    W = E if "look" in ask else P
    with _EYES if W is E else contextlib.nullcontext():                 # 10.3 four shots of a film come at the same time: they are looked at one after the other
        return _told(W, j, most, ask)


def _told(W, j, most, ask) -> dict:
    p, json = (W["p"], __import__("json")) if W["p"] and W["p"].poll() is None else _worker(W)
    timer = threading.Timer(most, _stop, (W,))
    timer.start()
    try:
        p.stdin.write(json.dumps(ask) + "\n")
        p.stdin.flush()
        for row in p.stdout:
            if not row.startswith("@@"):
                continue
            d = json.loads(row[2:])
            if "p" in d:
                if W is P and j["state"] != "work" and d["p"] >= .1:          # the GPU was faster
                    _stop()
                    break
                j["p"], j["stage"] = d["p"], d["stage"]
            elif d.get("ok"):
                return d
            else:
                raise (ValueError if d.get("err") == "refused" else RuntimeError)(d.get("err") or "failed")
        raise RuntimeError("the painter stopped")
    finally:
        timer.cancel()


# 9.8 the free GPU paints first (cloud.py). It is shown the person of the film, so every moment has the same face; what it paints is looked at here like everything else
first = {}                                             # a film (its plan) -> the portrait of its invented person, made once
AGED, THERE = "The same person as in the picture, the same pose, the same frame and the same light, now: ", "The same person as in the picture, in a completely new scene, with other clothes: "


def _gpu(j, words, plain, seed, shown, tries=2) -> bytes:
    """words -> a picture that was looked at; the better one of two (tries) when the first doesn't show its words. ValueError: nothing that may be shown; cloud.Out: it can't now"""
    import cloud
    best = None
    for k in range(tries):
        j["p"], j["stage"] = .15 + .4 * k, "الرسّام السريع يرسم"
        try:
            Path(j["out"]).write_bytes(cloud.paint(words, j["ratio"], seed + 101 * k, shown, bool(j.get("own"))))
        except RuntimeError:                               # the second one can't be had: the first is good enough
            if best:
                break
            raise
        try:
            d = _tell(j, 900, look=j["out"], plain=plain)
        except ValueError:
            continue
        if best is None or d["fit"] > best[0]:
            best = (d["fit"], Path(j["out"]).read_bytes())
        if d["good"]:
            break
    if not best:
        raise ValueError("refused")
    return best[1]


def _may(j) -> bool:
    """can the free GPU paint this one now?"""
    import cloud
    if j.get("gpu") is False:                              # it was asked, and it can't paint this one
        return False
    others = [x for x in list(jobs.values()) if x.get("set") == j["set"] and x.get("face") and x["n"] != j["n"]] if j.get("face") else []
    if any(x.get("jpg") and x.get("by") != "gpu" for x in others):                              # the ages of a face come from one hand: all of them there, or all of them here
        return False
    return cloud.on(bool(j.get("own")), 2 + sum(x["state"] == "wait" for x in others))


def _quick(j) -> bool:
    """is it painted by the free GPU? False: the painter of this server does it"""
    import cloud
    sid, film, age = j.get("set"), j.get("film") or j.get("set"), j.get("age")
    if refused(j["en"]):
        raise ValueError("refused")
    if not _may(j):
        return False
    j["tries"] = j.get("tries", 0) + 1
    if j["tries"] > 3:
        j["gpu"] = False
    try:
        seed, shown, words = j["seed"] if j.get("seed") is not None else int(time.time() * 1000) % (1 << 30), None, j["en"]
        if sid and age and (j.get("face") or age > 5):
            faces = [x for x in list(jobs.values()) if (x.get("film") or x.get("set")) == film and x["uid"] == j["uid"] and x.get("face") and x.get("jpg") and x.get("by") == "gpu"]
            if faces and not j.get("face"):
                shown = min(faces, key=lambda x: abs(x["age"] - age))["jpg"]
            else:
                if film not in first:
                    b = _gpu(j, face(j.get("sex", "m"), 25), "portrait of a person looking at the camera", seed, None)
                    while len(first) >= 6:
                        first.pop(next(iter(first)))
                    first[film] = b
                shown = first[film]
            if j.get("face") and 21 <= age <= 29:
                j.update(by="gpu", jpg=shown)
                return True
            words = (AGED if j.get("face") else THERE) + words
        j.update(by="gpu", jpg=_gpu(j, words, j.get("plain") or j["en"], seed + j.get("n", 0) * 7, shown))
        return True
    except cloud.Out as e:
        print("draw: the free GPU can't now:", str(e)[:80], flush=True)
    except RuntimeError as e:
        j["gpu"] = False
        print("draw: the free GPU:", str(e)[:160], flush=True)
    return False


def _slow(j) -> bytes:
    """the painter of this server"""
    try:
        base = jobs.get(j.get("like") or "", {}).get("jpg")
        if j.get("like") and not base:
            raise RuntimeError("the first face isn't there")
        if base:
            Path(j["out"] + ".like").write_bytes(base)
        # the first time it fetches up to 5 GB; never longer than that
        _tell(j, 2700, words=j["en"], ratio=j["ratio"], seed=j["seed"], out=j["out"], plain=j.get("plain", ""), like=j["out"] + ".like" if base else "")
        return Path(j["out"]).read_bytes()
    finally:
        Path(j["out"]).unlink(missing_ok=True)
        Path(j["out"] + ".like").unlink(missing_ok=True)


NEVER, HALF = "هذي ما نجّموش نرسموها.", "الرسّام وقف في النصّ. عاود بعد شويّة."


def _next(fast: bool):
    """the next picture of a line. A single one is asked for by somebody who looks at the screen: before the films, and before those that nobody looks at any more"""
    import cloud
    now = time.time()
    w = sorted((x for x in jobs.values() if x["state"] == "wait"), key=lambda x: (bool(x.get("set")), now - x.get("seen", x["t"]) > 90))
    if fast:
        return next((x for x in w if _may(x)), None) or next((x for x in jobs.values() if x["state"] == "work" and x.get("by") == "cpu" and _may(x)), None)
    return next((x for x in w if not _may(x) and not cloud.soon(bool(x.get("own")))), None)


def _rests(W):
    """nothing to do in this line: when something waits it looks again soon, and a process that nobody needs gives its memory back"""
    busy = any(x["state"] in ("wait", "work") for x in jobs.values())
    line.wait(3 if busy else 60)
    if W["p"] and time.time() - W["used"] > 420 and not any(x["state"] in ("wait", "work") for x in jobs.values()):
        _stop(W)


def _fast_one() -> bool:
    """one picture of the GPU's line"""
    with line:
        j = _next(True)
        if not j:
            return False
        over = j["state"] == "work"                        # the slow painter has it: who is ready first gives it
        k = {**j, "out": j["out"] + ".q"} if over else j
        k["state"] = "work"
    ok, why = False, ""
    try:
        ok = _quick(k)
    except ValueError:
        ok, why = True, NEVER
    except Exception as e:  # noqa: BLE001
        k["gpu"] = False
        print("draw: the quick line:", str(e)[:200], flush=True)
    finally:
        Path(k["out"]).unlink(missing_ok=True)
    with line:
        E["used"] = time.time()
        j.update({x: k[x] for x in ("gpu", "tries") if x in k})
        if ok and j["state"] == "work":
            j.update(**({"why": why} if why else {"jpg": k["jpg"], "by": "gpu"}), end=time.time())
            j["state"] = "error" if why else "done"
            if over and j["p"] >= .1:                      # it paints already: it can stop. (While it still fetches its files it goes on with that, and stops then: _tell)
                _stop()
        elif not ok and not over:
            j.update(state="wait", p=0.0, stage="في الصف")
        line.notify_all()
    return True


def _slow_one() -> bool:
    """one picture of this server's own painter"""
    with line:
        j = _next(False)
        if not j:
            return False
        j.update(state="work", by="cpu")
    try:
        end = {"jpg": _slow(j), "state": "done"}
    except ValueError:
        end = {"why": NEVER, "state": "error"}
    except Exception as e:  # noqa: BLE001
        end = {"why": HALF, "state": "error"}
        if j["state"] == "work":
            print("draw:", str(e)[:200], flush=True)
            _stop()
    with line:
        P["used"] = time.time()
        if j["state"] == "work":
            j["end"] = time.time()
            for a, b in end.items():
                j[a] = b
        line.notify_all()
    return True


def _loop(one, W):
    while True:
        if not one():
            with line:
                _rests(W)


def _open():
    if not P["on"]:
        P["on"] = True
        for one, W in ((_fast_one, E), (_slow_one, P)):
            threading.Thread(target=_loop, args=(one, W), daemon=True).start()


def start(uid, en: str, ratio: str, seed=None, own=False) -> str:
    import secrets
    import tempfile
    with line:
        for k in [k for k, x in jobs.items() if x.get("end") and time.time() - x["end"] > 1800]:
            jobs.pop(k)
        if sum(x["state"] in ("wait", "work") and not x.get("set") for x in jobs.values()) >= 6 or sum(x["uid"] == uid and x["state"] in ("wait", "work") and not x.get("set") for x in jobs.values()) >= 3:
            raise RuntimeError("busy")
        i = secrets.token_urlsafe(12)
        jobs[i] = {"uid": uid, "en": en, "ratio": ratio if ratio in SIZES else "9:16", "seed": seed, "state": "wait", "p": 0.0, "stage": "في الصف", "own": own, "t": time.time(), "out": str(Path(tempfile.gettempdir()) / f"draw_{i}.jpg")}
        _open()
        line.notify_all()
    return i


plans = {}                                             # the words of a film that were read and are not painted yet: the phone tries the free generators with them first, and asks for the rest


def keep_plan(uid, l: list, ratio: str, own=False) -> str:
    import secrets
    for k in [k for k, x in plans.items() if time.time() - x["t"] > 21600 or x["uid"] == uid]:
        plans.pop(k)
    while len(plans) >= 60:
        plans.pop(min(plans, key=lambda k: plans[k]["t"]))
    k = secrets.token_urlsafe(12)
    plans[k] = {"uid": uid, "own": own, "l": l, "ratio": ratio if ratio in SIZES else "9:16", "t": time.time()}
    return k


def paint_plan(uid, key: str, which: list) -> tuple:
    """-> (the set's id, {number of the moment: its place in the set})"""
    p = plans.get(key)
    if not p or p["uid"] != uid:
        raise KeyError(key)
    l, w = p["l"], {n for n in which if isinstance(n, int) and 0 <= n < len(p["l"])}
    w |= {l[n]["like"] for n in w if l[n] and isinstance(l[n].get("like"), int) and l[n]["like"] < n}                      # a face at another age is made from the first one
    keep = [n for n in sorted(w, key=lambda n: (not (l[n] or {}).get("face"), n)) if l[n] and l[n].get("en")]          # the faces first: the free GPU is shown them for the other moments
    if not keep:
        raise ValueError("refused")
    new = {n: i for i, n in enumerate(keep)}
    return start_set(uid, [{**l[n], "like": new.get(l[n].get("like"))} for n in keep], p["ratio"], p.get("own", False), key), new


def start_set(uid, items: list, ratio: str, own=False, film=None) -> str:
    """9.7 the pictures of a film, one after the other. items: [{en, plain, like: the number of an earlier one}] -> the set's id"""
    import secrets
    import tempfile
    with line:
        for k in [k for k, x in jobs.items() if x.get("end") and time.time() - x["end"] > (10800 if x.get("set") else 1800)]:
            jobs.pop(k)
        open_ = {x["set"]: x["uid"] for x in jobs.values() if x.get("set") and x["state"] in ("wait", "work")}
        for k in [k for k, x in jobs.items() if x.get("set") and x["uid"] == uid and x["state"] == "wait"]:                    # a new film of the same person: what waits of the old one is let go
            jobs.pop(k)
        if len([1 for u in open_.values() if u != uid]) >= 3:
            raise RuntimeError("busy")
        sid, ids, seed = secrets.token_urlsafe(12), [], secrets.randbelow(1 << 30)
        for n, x in enumerate(items):
            i = secrets.token_urlsafe(12)
            ids.append(i)
            jobs[i] = {"uid": uid, "set": sid, "n": n, "en": x["en"], "plain": x.get("plain", ""), **{k: x[k] for k in ("face", "age", "sex") if x.get(k)}, "own": own, "film": film, "ratio": ratio if ratio in SIZES else "9:16", "seed": seed, "state": "wait", "p": 0.0, "stage": "في الصف", "t": time.time() + n / 1000,
                       "like": ids[x["like"]] if isinstance(x.get("like"), int) and 0 <= x["like"] < n else None, "out": str(Path(tempfile.gettempdir()) / f"draw_{i}.jpg")}
        _open()
        line.notify_all()
    return sid


def look_set(uid, sid: str) -> dict:
    l = sorted((x for x in list(jobs.items()) if x[1].get("set") == sid and x[1]["uid"] == uid), key=lambda x: x[1]["n"])
    if not l:
        raise KeyError(sid)
    now = next((x for _, x in l if x["state"] == "work"), None)
    return {"l": [{"n": x["n"], "id": i, "state": x["state"]} for i, x in l], "stage": now["stage"] if now else "", "p": round(now["p"], 2) if now else 0, "ahead": 0 if now else sum(x["state"] in ("wait", "work") and x.get("set") != sid for x in jobs.values())}


def drop_set(uid, sid: str) -> int:
    with line:
        l = [k for k, x in jobs.items() if x.get("set") == sid and x["uid"] == uid and x["state"] == "wait"]
        for k in l:
            jobs.pop(k)
    return len(l)


def look(uid, i: str) -> dict:
    j = jobs.get(i)
    if not j or j["uid"] != uid:
        raise KeyError(i)
    j["seen"] = time.time()
    before = [x for x in list(jobs.values()) if x is not j and (x["state"] == "work" or x["state"] == "wait" and x["t"] < j["t"] and not x.get("set"))] if j["state"] == "wait" else []       # the films wait for the single pictures
    return {"state": j["state"], "p": round(j["p"], 2), "stage": j["stage"], "ahead": len(before), "why": j.get("why", ""), "en": j["en"], "secs": round((j.get("end") or time.time()) - j["t"])}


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
            if o.get("look"):                              # 9.8 only looked at: no painter is loaded for it
                b, fit, good = seen(Path(o["look"]).read_bytes(), o.get("plain", ""))
                Path(o["look"]).write_bytes(b)
                tell(ok=True, fit=fit, good=good)
                go.set()
                continue
            Path(o["out"]).write_bytes(painted(o["words"], o["ratio"], o["seed"], on=lambda p, t: tell(p=p, stage=t), like=Path(o["like"]).read_bytes() if o.get("like") else None, plain=o.get("plain", "")))
            tell(ok=True)
        except Exception as e:  # noqa: BLE001
            print("draw worker:", repr(e)[:300], file=sys.stderr, flush=True)
            tell(ok=False, err=str(e)[:160] or "failed")
        go.set()
