"""9.4 🗣️ ten more free voices, women and men, on this server's CPU: Supertonic 3 (Supertone Inc., OpenRAIL-M licence), run with onnxruntime alone.
Ten words take about a second. The files come from Hugging Face once, at one commit, each checked (weights.py). Each voice belongs to nobody the
app imitates, and the licence asks that a made voice is not passed off as a real person's: the app says so where the voices are chosen.
Until they are here, or if one fails, reader.py reads with its first voice."""
import io
import json
import re
import threading
import time
import wave
from unicodedata import normalize

import numpy as np

NAMES = ("F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5")
STEPS, MOST = 8, 700
_lock, _bring = threading.Lock(), threading.Lock()
_at = {}
_ready = threading.Event()

ONES = "صفر واحد اثنين ثلاثة أربعة خمسة ستة سبعة ثمانية تسعة عشرة احداش اثناش ثلطاش أربعطاش خمسطاش سطاش سبعطاش ثمنطاش تسعطاش".split()
TENS = "عشرة عشرين ثلاثين أربعين خمسين ستين سبعين ثمانين تسعين".split()
HUNDREDS = "مية ميتين ثلاثمية أربعمية خمسمية ستمية سبعمية ثمنمية تسعمية".split()


def number(n: int) -> str:
    """a number as it is said in Tunis: 25 -> خمسة وعشرين"""
    if n < 20:
        return ONES[n]
    if n < 100:
        return (ONES[n % 10] + " و" if n % 10 else "") + TENS[n // 10 - 1]
    if n < 1000:
        return HUNDREDS[n // 100 - 1] + (" و" + number(n % 100) if n % 100 else "")
    if n < 1_000_000:
        k, r = divmod(n, 1000)
        head = "ألف" if k == 1 else "ألفين" if k == 2 else number(k) + (" آلاف" if k < 11 else " ألف")
        return head + (" و" + number(r) if r else "")
    k, r = divmod(n, 1_000_000)
    head = "مليون" if k == 1 else number(k) + " مليون"
    return head + (" و" + number(r) if r else "")


def spoken(text: str) -> str:
    """an Arabic line as the voice should read it: numbers and signs in words"""
    text = text.translate({0x660 + i: str(i) for i in range(10)})
    text = re.sub(r"\d[\d ]{6,}\d|\b0\d{5,}\b|\b\d{8,}\b", lambda m: " ".join(ONES[int(c)] for c in m[0] if c.isdigit()), text)
    text = re.sub(r"(?<=\d)[ ,٬](?=\d{3}\b)", "", text)
    text = re.sub(r"(\d+)[.,٫](\d+)", lambda m: number(int(m[1])) + " فاصل " + number(int(m[2][:3])), text)
    text = re.sub(r"(\d+)\s*%|%\s*(\d+)|(\d+)\s*٪", lambda m: number(int(m[1] or m[2] or m[3])) + " بالمية", text)
    return re.sub(r"\d+", lambda m: number(int(m[0][:9])), text)


KNOWS = frozenset("en ko ja ar bg cs da de el es et fi fr hi hr hu id it lt lv nl pl pt ro ru sk sl sv tr uk vi".split())       # the 31 languages of these voices
TAG = re.compile(r"<(laugh|breath|sigh)>", re.I)                          # 10.4 what an actor does between two words; the voices know these three


def pieces(text: str, hint: str = "") -> list:
    """(language, line) for each part: the voice reads best a sentence at a time. 10.4 in the line's own language, one of 31. hint: the language of the film it stands in"""
    import tongues
    text = TAG.sub(lambda m: f" \ue000{m[1].lower()}\ue001 ", text)
    text = re.sub(r"[^\w\s.,!?؟،؛:'’\-%٪\u064b-\u0652\u0900-\u097f¿¡。、！？「」…$€£°&+/\ue000\ue001]", " ", text).replace("_", " ")
    text = re.sub(r"\s+", " ", text).strip()[:MOST]
    if not re.search(r"\w", text):
        return []
    k = tongues.of(re.sub("\ue000[a-z]+\ue001", " ", text), hint)
    if k == "ar":
        text = spoken(text)
    elif k not in KNOWS:                                                 # Chinese, Hebrew, Thai...: these voices would only make noise of it
        raise RuntimeError(f"no voice for {k or 'this'}")
    text = text.replace("\ue000", "<").replace("\ue001", ">")
    out = []
    for s in re.split(r"(?<=[.!?؟।])\s+|(?<=[。！？])", text):
        while len(s) > 160:
            c = max(s.rfind(x, 40, 160) for x in "،,؛;、 ")
            c = c if c > 0 else 160
            out.append((k, s[:c + 1].strip()))
            s = s[c + 1:].strip()
        if re.search(r"\w", TAG.sub("", s)):
            out.append((k, s if s[-1] in ".!?؟।。！？" else s + "."))
    return out


def _load():
    import os

    import onnxruntime as ort
    import open_agent as OA
    import weights
    d = weights.bring("voices", os.path.join(OA.folder(), "voices10"))
    o = ort.SessionOptions()
    o.intra_op_num_threads, o.log_severity_level = 2, 3
    run = {k: ort.InferenceSession(str(d / "onnx" / (k + ".onnx")), o, providers=["CPUExecutionProvider"])
           for k in ("duration_predictor", "text_encoder", "vector_estimator", "vocoder")}
    conf = json.loads((d / "onnx/tts.json").read_text())
    by = conf["ttl"]["chunk_compress_factor"]
    who = {}
    for n in NAMES:
        j = json.loads((d / f"voice_styles/{n}.json").read_text())
        who[n] = [np.array(j[k]["data"], np.float32).reshape(j[k]["dims"]) for k in ("style_ttl", "style_dp")]
    _at.update(run=run, letters=json.loads((d / "onnx/unicode_indexer.json").read_text()), rate=conf["ae"]["sample_rate"],
               chunk=conf["ae"]["base_chunk_size"] * by, dim=conf["ttl"]["latent_dim"] * by, who=who)


def warm() -> bool:
    """the files are brought and opened, once; False when that cannot be done now"""
    if _ready.is_set():
        return True
    with _bring:
        if not _ready.is_set():
            try:
                _load()
                _ready.set()
                print("voices: ten ready", flush=True)
            except Exception as e:  # noqa: BLE001
                _at["again"] = time.monotonic() + 600
                print("voices:", str(e)[:200], flush=True)
                return False
    return True


def soon(wait: float = 0) -> bool:
    """begins bringing them, if nobody does; True when they are here after at most so many seconds. After a failure nobody waits for ten minutes"""
    end = time.monotonic() + wait
    if not _ready.is_set() and not _bring.locked() and time.monotonic() > _at.get("again", 0):
        threading.Thread(target=warm, daemon=True).start()
    while not _ready.is_set() and time.monotonic() < end and time.monotonic() > _at.get("again", 0):
        _ready.wait(.2)
    return _ready.is_set()


def _one(lang: str, text: str, style: list, speed: float) -> np.ndarray:
    run, letters = _at["run"], _at["letters"]
    ids = [letters[ord(c)] if ord(c) < len(letters) else -1 for c in f"<{lang}>{normalize('NFKD', text)}</{lang}>"]
    ids = np.array([[i for i in ids if i >= 0]], np.int64)
    mask, (look, pace) = np.ones((1, 1, ids.shape[1]), np.float32), style
    secs = float(run["duration_predictor"].run(None, {"text_ids": ids, "style_dp": pace, "text_mask": mask})[0].max()) / speed
    secs = min(40.0, max(.3, secs))
    words = run["text_encoder"].run(None, {"text_ids": ids, "style_ttl": look, "text_mask": mask})[0]
    n = int((secs * _at["rate"] + _at["chunk"] - 1) // _at["chunk"])
    x = np.random.default_rng(1).standard_normal((1, _at["dim"], n)).astype(np.float32)
    whole, total = np.ones((1, 1, n), np.float32), np.array([STEPS], np.float32)
    for i in range(STEPS):
        x = run["vector_estimator"].run(None, {"noisy_latent": x, "text_emb": words, "style_ttl": look, "text_mask": mask, "latent_mask": whole,
                                               "current_step": np.array([i], np.float32), "total_step": total})[0]
    return run["vocoder"].run(None, {"latent": x})[0].ravel()[:int(secs * _at["rate"])]


def say(text: str, voice: str, speed: float = 1.0, lang: str = "") -> bytes:
    """-> a 44 kHz mono wav; ValueError when there is nothing to read, RuntimeError when the voices are not here"""
    parts = pieces(text, lang)
    if not parts:
        raise ValueError("nothing to read")
    if not soon(18):                    # the first time they are brought (some 400 MB): this line is read by the first voice meanwhile
        raise RuntimeError("voices not ready")
    rate, got = _at["rate"], []
    with _lock:
        for k, t in parts:
            got += [_one(k, t, _at["who"][voice], min(1.4, max(.7, speed * 1.05))), np.zeros(int(rate * .12), np.float32)]
    s = np.concatenate(got[:-1])
    top = float(np.abs(s).max()) if len(s) else 0
    if top < 1e-3:
        raise RuntimeError("the voice said nothing")
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((s / top * .88 * 32767).astype("<i2").tobytes())
    return b.getvalue()
