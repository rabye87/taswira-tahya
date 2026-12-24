"""4.9 🗣️ a written line read aloud, on this server's CPU, free: Piper (open, runs apart as a package) with three open voices:
Arabic (ClArTTS, CC BY 4.0), French (SIWIS, CC BY 4.0), English (LJSpeech, public domain). A line of ten words takes under a second.
The voice files come from Hugging Face once, at a fixed commit, and are checked before use. The Arabic voice reads formal Arabic."""
import hashlib
import io
import os
import re
import subprocess
import sys
import threading
import urllib.request
import wave

import numpy as np

AT = "https://huggingface.co/rhasspy/piper-voices/resolve/97f2183611472245675bc257b5849a85ad0e853e/"
VOICES = {
    "ar": ("ar/ar_JO/clartts/medium/ar_JO-clartts-medium", "51b34b7b88800a6c76ec6e7ea9a6f968b7c8a76803ca7cf4410b0fc801bc8a09", "45a33261eefcb92547bda8a2dd3b3071dc3be1b55a9bdaed266a0dd2deb189bd"),
    "fr": ("fr/fr_FR/siwis/medium/fr_FR-siwis-medium", "b1d946fd68d0347155fa59bce0a018924abbef3c1561181db45ca463d83963ef", "3b3efdbcdcae930c40d8255527170ec5c87bf05e510b67f53d75fd028df40f43"),
    "en": ("en/en_US/ljspeech/medium/en_US-ljspeech-medium", "6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22", "141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860"),
}
RATE, MOST = 22050, 600
_lock, _voices = threading.Lock(), {}
EN = set("the you and is are my your this that of to in on for with we it hello hi welcome thanks thank good morning love have what how new today everyone subscribe follow like".split())


def _fetch(url, path, sha):
    if os.path.exists(path):
        return
    part = path + ".part"
    h = hashlib.sha256()
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "media-finder/1.0"}), timeout=120) as r, open(part, "wb") as f:
        while b := r.read(1 << 20):
            h.update(b)
            f.write(b)
    if h.hexdigest() != sha:
        os.remove(part)
        raise RuntimeError("voice file is not the expected one")
    os.replace(part, path)


def _engine():
    try:
        import piper_tts as piper
    except ImportError:
        try:
            import piper
        except ImportError:
            r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "piper-tts==1.9.2", "pathvalidate>=3,<4"],
                               capture_output=True, text=True, timeout=600)
            if r.returncode:
                raise RuntimeError("pip: " + (r.stderr or r.stdout)[-200:])
            import importlib
            importlib.invalidate_caches()
            return _engine()
    return piper


def voice(lang):
    if lang not in _voices:
        import open_agent as OA
        d = os.path.join(OA.folder(), "voices")
        os.makedirs(d, exist_ok=True)
        p, model, conf = VOICES[lang]
        f = os.path.join(d, os.path.basename(p) + ".onnx")
        _fetch(AT + p + ".onnx.json", f + ".json", conf)
        _fetch(AT + p + ".onnx", f, model)
        _voices[lang] = _engine().PiperVoice.load(f)
        print("reader: voice ready:", lang, flush=True)
    return _voices[lang]


def runs(text):
    """the text in pieces of one language each: Arabic letters to the Arabic voice, Latin ones to the French or English one"""
    text = re.sub(r"[^\w\s.,!?؟،؛:'’\-%\u064b-\u0652]", " ", text)
    text = re.sub(r"\s+", " ", text.replace("_", " ")).strip()[:MOST]
    latin = re.findall(r"[a-zA-ZÀ-ÿ']+", text.lower())
    other = "en" if latin and not re.search(r"[à-ÿ]", text.lower()) and sum(w in EN for w in latin) >= max(1, len(latin) / 5) else "fr"
    out = []
    for w in text.split():
        k = "ar" if re.search(r"[\u0600-\u06ff]", w) else other if re.search(r"[A-Za-zÀ-ÿ]", w) else ""
        if out and (not k or not out[-1][0] or out[-1][0] == k):
            out[-1] = (out[-1][0] or k, out[-1][1] + " " + w)
        else:
            out.append((k, w))
    return [(k or "ar", t) for k, t in out if re.search(r"\w", t)]


def say(text, speed=1.0):
    """-> a 22 kHz mono wav; ValueError when there is nothing to read"""
    parts = runs(text)
    if not parts:
        raise ValueError("nothing to read")
    got = []
    with _lock:
        conf = _engine().SynthesisConfig(length_scale=1 / min(1.6, max(0.6, speed)))
        for k, t in parts:
            for c in voice(k).synthesize(t, syn_config=conf):
                got.append(np.frombuffer(c.audio_int16_bytes, dtype="<i2"))
    s = np.concatenate(got).astype(np.float32)
    loud = np.flatnonzero(np.abs(s) > 200)
    if not len(loud):
        raise RuntimeError("the voice said nothing")
    s = s[max(0, loud[0] - 1100): loud[-1] + 3300]
    s = np.clip(s * min(4, 28000 / max(1, np.abs(s).max())), -32767, 32767).astype("<i2")
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(s.tobytes())
    return b.getvalue()
