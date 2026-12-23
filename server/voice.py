"""3.6 🎙️ «صوتي»: any voice turned into the owner's own voice, free, on this server's CPU.

OpenVoice V2's tone colour converter (MIT, MyShell; the model code is vendored as ov_*.py, the weights come from
myshell-ai/OpenVoiceV2 on Hugging Face): it keeps the words, the rhythm and the accent of the voice it is given and
changes only its colour to the colour of a short recording of the owner (his reference, recorded once).
The owner's only, like the watermark remover: a voice is as personal as a face."""
import hashlib
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

import lipsync as L

REPO = os.environ.get("VOICE_REPO", "myshell-ai/OpenVoiceV2")
TAU = float(os.environ.get("VOICE_TAU", "0.3"))
_s = {"state": "off", "error": "", "m": None, "hps": None, "lock": threading.Lock(), "se": {}}


def _pip(*args):
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", *args], capture_output=True, text=True, timeout=2400)
    if r.returncode:
        raise RuntimeError("pip: " + (r.stderr or r.stdout)[-200:])
    import importlib
    importlib.invalidate_caches()


def _model():
    """The converter, loaded once (torch installed the first time: the CPU build, ~200 MB)."""
    with _s["lock"]:
        if _s["m"] is not None:
            return _s["m"], _s["hps"]
        try:
            try:
                import torch  # noqa: F401
            except ImportError:
                _s["state"] = "installing"
                _pip("torch", "--index-url", "https://download.pytorch.org/whl/cpu")
            import torch
            import open_agent as OA
            torch.set_num_threads(OA.cpus())
            from huggingface_hub import hf_hub_download
            _s["state"] = "downloading"
            folder = os.path.join(OA.folder(), "openvoice")
            cfg = hf_hub_download(REPO, "converter/config.json", local_dir=folder)
            ckpt = hf_hub_download(REPO, "converter/checkpoint.pth", local_dir=folder)
            import json
            import ov_models

            class H(dict):
                __getattr__ = dict.get

            def hp(d):
                return H({k: hp(v) if isinstance(v, dict) else v for k, v in d.items()})
            hps = hp(json.load(open(cfg, encoding="utf-8")))
            m = ov_models.SynthesizerTrn(len(hps.get("symbols") or []), hps.data.filter_length // 2 + 1,
                                         n_speakers=hps.data.n_speakers, **hps.model)
            sd = torch.load(ckpt, map_location="cpu", weights_only=False)
            miss, extra = m.load_state_dict(sd["model"], strict=False)
            m.eval()
            _s["m"], _s["hps"], _s["state"] = m, hps, "ready"
            print("voice: converter ready", "missing", len(miss), "unexpected", len(extra), flush=True)
        except Exception as e:  # noqa: BLE001
            _s["state"], _s["error"] = "error", str(e)[:200]
            print("voice: off:", _s["error"], flush=True)
        return _s["m"], _s["hps"]


def _wav(path, sr):
    pcm = L.run([L.FF, "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"])
    x = np.frombuffer(pcm, np.float32).copy()
    if len(x) < sr // 2:
        raise ValueError("the voice is too short")
    peak = float(np.abs(x).max() or 1.0)
    return x / max(1.0, peak)                            # never over 1 (the model was trained on -1..1)


def _spec(y, hps):
    """The same linear spectrogram as OpenVoice's spectrogram_torch (written with torch's complex STFT)."""
    import torch
    d = hps.data
    n, hop, win = d.filter_length, d.hop_length, d.win_length
    t = torch.from_numpy(y).float().unsqueeze(0)
    t = torch.nn.functional.pad(t.unsqueeze(1), (int((n - hop) / 2), int((n - hop) / 2)), mode="reflect").squeeze(1)
    s = torch.stft(t, n, hop_length=hop, win_length=win, window=torch.hann_window(win), center=False,
                   normalized=False, onesided=True, return_complex=True)
    return torch.sqrt(s.real.pow(2) + s.imag.pow(2) + 1e-6)


def _se(m, hps, y):
    import torch
    with torch.no_grad():
        return m.ref_enc(_spec(y, hps).transpose(1, 2)).unsqueeze(-1)


def ref_se(ref_path):
    """The owner's voice colour, from his reference recording (kept next to it, worked out once)."""
    m, hps = _model()
    if m is None:
        raise RuntimeError("the voice model is not ready: " + _s["error"])
    ref_path = Path(ref_path)
    h = hashlib.sha256(ref_path.read_bytes()).hexdigest()[:16]
    cache = ref_path.with_name(f"voice_se_{h}.npy")
    if cache.exists():
        import torch
        return torch.from_numpy(np.load(cache))
    y = _wav(ref_path, hps.data.sampling_rate)
    se = _se(m, hps, y[: hps.data.sampling_rate * 60])
    np.save(cache, se.numpy())
    return se


def convert(src, out, ref_path, tau=None, progress=None):
    """Any voice (an audio or a video file) -> out (.wav), in the colour of the owner's reference. Returns a report."""
    import torch
    t0 = time.time()
    m, hps = _model()
    if m is None:
        raise RuntimeError("the voice model is not ready: " + _s["error"])
    sr = hps.data.sampling_rate
    tgt = ref_se(ref_path)
    y = _wav(src, sr)
    src_se = _se(m, hps, y)
    if progress:
        progress(0.3)
    outs = []
    step = sr * 20                                       # 20 seconds at a time: the memory stays small on the CPU
    with torch.no_grad():
        for a in range(0, len(y), step):
            part = y[a: a + step]
            if len(part) < sr // 4:
                outs.append(np.zeros_like(part))
                continue
            spec = _spec(part, hps)
            lens = torch.LongTensor([spec.size(-1)])
            o = m.voice_conversion(spec, lens, sid_src=src_se, sid_tgt=tgt, tau=TAU if tau is None else tau)[0][0, 0]
            outs.append(o.cpu().float().numpy())
            if progress:
                progress(0.3 + 0.65 * min(1.0, (a + step) / len(y)))
    z = np.concatenate(outs) if outs else np.zeros(1, np.float32)
    z = z / max(1e-6, float(np.abs(z).max())) * 0.95
    raw = Path(out).with_suffix(".raw.f32")
    z.astype(np.float32).tofile(raw)
    L.run([L.FF, "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", str(raw), "-ar", "44100", str(out)])
    raw.unlink(missing_ok=True)
    return {"sec": round(time.time() - t0, 1), "dur": round(len(y) / sr, 1)}


def warm(idle):
    """Gets torch and the weights in the background when the server is free, so the first «صوتي» doesn't wait."""
    time.sleep(360)
    while not idle():
        time.sleep(30)
    _model()


def state():
    return _s["state"] if _s["state"] != "error" else "error: " + _s["error"]
