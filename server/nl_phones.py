"""🔤 Hear the sounds of any language (universal phone recognizer, no torch): MFCC in numpy + the recognizer as ONNX.
The recognizer is allosaurus' uni2005 model (Xinjian Li et al., CMU; GPL-3.0), exported to ONNX unchanged.
phones(wav16k_samples) -> [(seconds, ipa_phone), ...], the same as allosaurus' own `recognize(..., timestamp=True)`."""
import numpy as np
from scipy.fftpack import dct
from scipy.signal import resample_poly

SR, WIN, HOP, NCEP, NFILT, LOW, HIGH = 8000, 0.025, 0.01, 40, 40, 40, 3800
_S = {}


def _fbanks(nfft):
    if nfft in _S:
        return _S[nfft]
    m = lambda hz: 1127 * np.log(1 + hz / 700.0)
    lo, hi = m(LOW), m(HIGH)
    dm = (hi - lo) / (NFILT + 1)
    fb = np.zeros((NFILT, nfft // 2 + 1))
    mels = m(np.arange(nfft // 2) * SR / nfft)
    for j in range(NFILT):
        l_, c_, r_ = lo + j * dm, lo + (j + 1) * dm, lo + (j + 2) * dm
        up = (mels > l_) & (mels < c_)
        dn = (mels >= c_) & (mels < r_)
        fb[j, :nfft // 2][up] = (mels[up] - l_) / (c_ - l_)
        fb[j, :nfft // 2][dn] = (r_ - mels[dn]) / (r_ - c_)
    _S[nfft] = fb
    return fb


def features(x16):
    """16 kHz float samples (-1..1) -> the recognizer's input (frames/3, 120)."""
    x = resample_poly(np.asarray(x16, np.float64) * 32768.0, 1, 2)
    fl, fs = int(round(WIN * SR)), int(round(HOP * SR))
    n = 1 if len(x) <= fl else 1 + (len(x) - fl) // fs
    x = np.pad(x, (0, max(0, (n - 1) * fs + fl - len(x))))
    idx = np.arange(fl)[None] + fs * np.arange(n)[:, None]
    fr = x[idx].astype(np.float32).astype(np.float64)
    fr -= fr.mean(1, keepdims=True)
    fr = np.concatenate([(1 - 0.97) * fr[:, :1], fr[:, 1:] - 0.97 * fr[:, :-1]], 1)
    win = (0.5 - 0.5 * np.cos(2 * np.pi / (fl - 1) * np.arange(fl))) ** 0.85
    fr *= win
    nfft = 1 << (fl - 1).bit_length()
    ps = np.abs(np.fft.rfft(fr, nfft)) ** 2
    fe = ps @ _fbanks(nfft).T
    fe = np.where(fe == 0, np.finfo(float).eps, fe)
    c = dct(np.log(fe), type=2, axis=1, norm="ortho")[:, :NCEP]
    c *= 1 + 11.0 * np.sin(np.pi * np.arange(NCEP) / 22)
    c = c.astype(np.float32)
    mu = c.mean(0)
    sd = np.sqrt(np.maximum((c * c).mean(0) - mu * mu, 1e-12))
    c = (c - mu) / sd
    c = np.concatenate([np.roll(c, 1, 0), c, np.roll(c, -1, 0)], 1)[::3]
    return c.astype(np.float32)


class Recognizer:
    def __init__(self, onnx_path, phone_txt):
        import onnxruntime as ort
        so = ort.SessionOptions()
        so.log_severity_level = 3
        so.intra_op_num_threads = 2
        self.s = ort.InferenceSession(onnx_path, so, providers=["CPUExecutionProvider"])
        self.units = {}
        for line in open(phone_txt, encoding="utf-8"):
            p, i = line.split()
            self.units[int(i)] = p
        self.ins = [i.name for i in self.s.get_inputs()]

    def logits(self, x16):
        f = features(x16)[None]
        feed = {self.ins[0]: f}
        if len(self.ins) > 1:
            feed[self.ins[1]] = np.array([f.shape[1]], np.int32 if "int32" in self.s.get_inputs()[1].type else np.int64)
        return self.s.run(None, feed)[0][0]

    def phones(self, x16):
        lg = self.logits(x16)
        out, cur = [], -1
        for i, row in enumerate(lg):
            a = int(np.argmax(row))
            if a != cur and a != 0:
                out.append((round(0.03 * i, 3), self.units.get(a, "?")))
                cur = a
        return out
