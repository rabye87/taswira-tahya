"""10.4 🎹 The composer's own room: one process that makes music and sounds from words, listens to them, and ends (its memory goes with it).
soundlab.py starts it with one job file; nothing else calls it. It opens only the files that soundlab.py has checked (weights.py), reaches no network,
and writes only into the folder of the job.

The maker is Stable Audio 3 small (Stability AI, Stability AI Community License; "Powered by Stability AI"), its files for an ordinary processor. The words
are read by T5Gemma (Google, Gemma terms). The ear is CLAP (LAION, Apache-2.0): it says how near a sound is to some words.
The order of the inputs and the times of the eight steps follow Stability AI's own small player (MIT, github.com/Stability-AI/stable-audio-3, optimized/tflite)."""
import json
import math
import os
import sys
import time
import wave

import numpy as np

RATE, GRAIN = 44100, 4096                  # the sounds of one step of the maker
LONGEST = 118                              # seconds in one go


def tell(**x):
    print(json.dumps(x), flush=True)


# ------------------------------------------------------------------ the maker
def times(n=8):
    t = np.linspace(1, 0, n + 1)
    a = 1 / (1 + np.exp(2.0 + t * -8.2))
    a[0], a[-1] = 1, 0
    return a.astype(np.float32)


class Words:
    """what is asked, as the maker reads it"""

    def __init__(self, files, threads):
        from tokenizers import Tokenizer
        from ai_edge_litert.interpreter import Interpreter
        self.cut = Tokenizer.from_file(files["letters"])
        self.net = Interpreter(model_path=files["words"], num_threads=threads)
        self.net.allocate_tensors()
        self.ins = [d["index"] for d in sorted(self.net.get_input_details(), key=lambda d: d["name"])]
        self.out = self.net.get_output_details()[0]["index"]

    def __call__(self, text):
        k = self.cut.encode(text).ids[:256]
        ids, mask = np.zeros((1, 256), np.int32), np.zeros((1, 256), np.int32)
        ids[0, :len(k)], mask[0, :len(k)] = k, 1
        self.net.set_tensor(self.ins[0], ids)
        self.net.set_tensor(self.ins[1], mask)
        self.net.invoke()
        return self.net.get_tensor(self.out).copy().astype(np.float32), mask.astype(np.float32)


def opened(path, threads):
    from ai_edge_litert.compiled_model import CompiledModel, Options
    from ai_edge_litert.cpu_options import CpuOptions
    m = CompiledModel.from_file(path, options=Options(cpu_options=CpuOptions(num_threads=threads, xnnpack_weight_cache_path=path + ".xnnwc")))
    keys = {m.get_signature_by_index(i)["key"]: i for i in range(m.get_num_signatures())}
    return m, keys, sorted(int(k[1:]) for k in keys if k[0] == "s" and k[1:].isdigit())


class Maker:
    def __init__(self, path, threads):
        from ai_edge_litert.interpreter import Interpreter
        self.m, self.keys, self.sizes = opened(path, threads)
        self.at, self.wide = {}, 0
        for j, d in enumerate(Interpreter(model_path=path).get_input_details()):         # which input is which: by its shape
            s = [int(x) for x in d["shape"]]
            n = "mask" if len(s) == 4 else "heard" if s == [1, 256] else "time" if len(s) == 2 else "keep" if len(s) == 3 and s[1] == 257 else "text" if len(s) == 3 and s[2] == 768 else "x" if len(s) == 3 else "secs"
            self.at[n] = j
            self.wide = s[1] if n == "time" else self.wide
        g = self.keys["gcond"]
        self.g, self.gi, self.go = g, self.m.create_input_buffers(g), self.m.create_output_buffers(g)
        self.open = {}

    def __call__(self, text, mask, secs, seed):
        n = math.ceil(secs * RATE / GRAIN)
        n += n % 2
        size = next(s for s in self.sizes if s >= n)
        k = self.keys[f"s{size}"]
        if k not in self.open:
            self.open[k] = self.m.create_input_buffers(k), self.m.create_output_buffers(k)
        a, b = self.open[k]
        put = lambda name, v: a[self.at[name]].write(np.ascontiguousarray(v, np.float32))  # noqa: E731
        far = np.zeros((1, 1, 1, 64 + size), np.float32)
        far[..., 64 + n:] = -1e9
        put("secs", np.array([secs]))
        put("keep", np.zeros((1, 257, size), np.float32))
        put("mask", far)
        put("text", text.reshape(1, 256, 768))
        put("heard", mask.reshape(1, 256))
        rng, t = np.random.default_rng(seed), times()
        x = rng.standard_normal((1, 256, n)).astype(np.float32)
        more = [rng.standard_normal((1, 256, n)).astype(np.float32) for _ in t[1:]]
        for i in range(len(t) - 1):
            self.gi[0].write(np.array([secs], np.float32))
            self.gi[1].write(np.array([t[i]], np.float32))
            self.m.run_by_index(self.g, self.gi, self.go)
            put("time", np.asarray(self.go[0].read(self.wide, np.float32)).reshape(1, -1))
            full = np.zeros((1, 256, size), np.float32)
            full[:, :, :n] = x
            put("x", full)
            self.m.run_by_index(k, a, b)
            v = np.asarray(b[0].read(256 * size, np.float32)).reshape(1, 256, size)[:, :, :n]
            clean = x - t[i] * v
            x = (1 - t[i + 1]) * clean + t[i + 1] * more[i] if t[i + 1] > 0 else clean
        return x


class Sounder:
    """the maker's notes -> sound, a window at a time; the windows lie over each other, no seam is heard"""

    def __init__(self, path, threads):
        self.m, self.keys, self.sizes = opened(path, threads)
        self.open = {}

    def _run(self, x, size):
        n, k = x.shape[2], self.keys[f"s{size}"]
        if n < size:
            x = np.concatenate([x, np.repeat(x[:, :, -1:], size - n, 2)], 2)
        if k not in self.open:
            self.open[k] = self.m.create_input_buffers(k), self.m.create_output_buffers(k)
        a, b = self.open[k]
        a[0].write(np.ascontiguousarray(x, np.float32))
        self.m.run_by_index(k, a, b)
        return np.asarray(b[0].read(2 * size * GRAIN, np.float32)).reshape(2, size * GRAIN)[:, :n * GRAIN]

    def __call__(self, x):
        n, lap = x.shape[2], 16
        fit = [s for s in self.sizes if s == n or s < n and s > 2 * lap]
        if not fit or n <= max(fit):
            return self._run(x, n if n in self.sizes else next((s for s in self.sizes if s >= n), self.sizes[-1])) if n in self.sizes or not fit else self._tiles(x, max(fit), lap)
        return self._tiles(x, max(fit), lap)

    def _tiles(self, x, c, lap):
        n, out = x.shape[2], np.zeros((2, x.shape[2] * GRAIN), np.float32)
        starts = [*range(0, n - c, c - 2 * lap), n - c]
        for q, s in enumerate(starts):
            y = self._run(x[:, :, s:s + c], c)
            lo, hi = 0 if not q else lap // 2, c if s + c >= n else c - lap // 2
            out[:, (s + lo) * GRAIN:(s + hi) * GRAIN] = y[:, lo * GRAIN:hi * GRAIN]
        return out


# ------------------------------------------------------------------ the ear
def _mel(n=1024, m=64, lo=50.0, hi=14000.0, sr=48000):
    up = lambda h: np.where(h < 1000, h * 3 / 200, 15 + np.log(np.maximum(h, 1) / 1000) / (np.log(6.4) / 27))  # noqa: E731
    back = lambda x: np.where(x < 15, x * 200 / 3, 1000 * np.exp(np.log(6.4) / 27 * (x - 15)))  # noqa: E731
    p, f = back(np.linspace(up(np.array(lo)), up(np.array(hi)), m + 2)), np.linspace(0, sr / 2, n // 2 + 1)
    d, s = np.diff(p), p[:, None] - f[None]
    return (np.maximum(0, np.minimum(-s[:-2] / d[:-1, None], s[2:] / d[1:, None])) * (2 / (p[2:] - p[:-2]))[:, None]).astype(np.float32)


class Ear:
    def __init__(self, files):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        o = ort.SessionOptions()
        o.intra_op_num_threads, o.log_severity_level = 2, 3
        self.t = Tokenizer.from_file(files["ear_letters"])
        self.a, self.x = (ort.InferenceSession(files[k], o, providers=["CPUExecutionProvider"]) for k in ("ear", "ear_words"))
        self.mel, self.known = _mel(), {}

    def text(self, q):
        if q not in self.known:
            i = np.array([self.t.encode(q).ids[:77]], np.int64)
            f = {"input_ids": i, "attention_mask": np.ones_like(i)}
            r = self.x.run(None, {k.name: f[k.name] for k in self.x.get_inputs()})[0][0]
            self.known[q] = r / np.linalg.norm(r)
        return self.known[q]

    def sound(self, x):
        """x: stereo at 44100 -> what it is, as numbers"""
        from scipy.signal import resample_poly
        x = resample_poly(x.mean(1), 160, 147).astype(np.float32)
        x = x / max(1e-6, float(np.abs(x).max())) * .7
        N, got = 480000, []
        for k in range(0, max(1, len(x) - N // 2), N):
            y = x[k:k + N]
            if len(y) < N:
                y = np.tile(y, max(1, N // max(1, len(y))))
                y = np.pad(y, (0, N - len(y)))
            y = np.pad(y, 512, mode="reflect")
            f = np.lib.stride_tricks.sliding_window_view(y, 1024)[::480] * np.hanning(1025)[:-1]
            p = np.abs(np.fft.rfft(f, axis=1)) ** 2 @ self.mel.T
            r = self.a.run(None, {self.a.get_inputs()[0].name: (10 * np.log10(np.maximum(1e-10, p))).astype(np.float32)[None, None, :1001]})[0][0]
            got.append(r / np.linalg.norm(r))
        r = np.mean(got, 0)
        return r / np.linalg.norm(r)

    def near(self, x, words, others):
        """how much more x sounds like the words than like the other things: over 0 it is nearer to them than to every other one"""
        a = self.sound(x)
        return float(a @ self.text(words)), float(a @ self.text(words) - max(a @ self.text(o) for o in others))


OTHERS = ("white noise hiss", "people talking", "music", "silence", "a car engine", "birds singing", "a door", "footsteps", "water", "glass breaking", "a dog barking", "applause", "wind", "a bell ringing", "an explosion", "a machine humming")
POOR = ("static noise", "a man speaking", "a broken distorted recording", "a single electronic beep")


# ------------------------------------------------------------------ is it whole?
def faults(x) -> str:
    """what is wrong with a piece of music, measured; empty when it is whole. x: stereo"""
    m = x.mean(1)
    h = RATE // 10
    e = np.sqrt(np.maximum(1e-12, (m[:len(m) // h * h].reshape(-1, h) ** 2).mean(1)))
    if e.max() < .01:
        return "silent"
    on = e > e.max() * .02
    body = on[:max(1, int(len(on) * .9))]
    run = best = 0
    for v in body:
        run = 0 if v else run + 1
        best = max(best, run)
    if best > 25:
        return "a hole of silence"
    p = np.abs(np.fft.rfft(m[len(m) // 4:len(m) // 4 + 2 ** 18] * np.hanning(len(m[len(m) // 4:len(m) // 4 + 2 ** 18])))) ** 2 + 1e-12
    p = p[int(len(p) * .003):int(len(p) * .4)]
    if np.exp(np.log(p).mean()) / p.mean() > .35:
        return "only noise"
    if (np.abs(x) > .995).mean() > .01:
        return "torn"
    return ""


def lapped(a, b, n):
    """b begins while a goes out, over n samples"""
    n = min(n, len(a), len(b))
    k = np.linspace(0, np.pi / 2, n, dtype=np.float32)[:, None]
    return np.concatenate([a[:len(a) - n], a[len(a) - n:] * np.cos(k) + b[:n] * np.sin(k), b[n:]])


def mended(x):
    """10.6 a slow, held back piece likes to stop for a few seconds; under a film that sounds as if it were broken. The hole is taken out, what plays before and after it goes into one another,
    and what is missing then at the end is played once more from its beginning, before the piece. None when more than half of it is silent"""
    h = RATE // 10
    e = np.sqrt(np.maximum(1e-12, (x.mean(1)[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)))
    on, l, i = e > e.max() * .02, [], 0
    while i < len(on):
        j = i
        while j < len(on) and on[j] == on[i]:
            j += 1
        if on[i] or j - i <= 10:                                         # a breath of a second stays
            if l and l[-1][1] == i:
                l[-1][1] = j
            else:
                l.append([i, j])
        i = j
    l = [x[a * h:b * h] for a, b in l if b - a >= 40]
    if sum(map(len, l)) < len(x) * .5:
        return None
    y = l[0]
    for q in l[1:]:
        y = lapped(y, q, int(1.2 * RATE))
    n, lap = len(x) - len(y), int(2 * RATE)
    return y if n <= 0 else lapped(y[:n + lap], y, lap)[:len(x)]


def read(path):
    with wave.open(path) as w:
        n, r = w.getnchannels(), w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32).reshape(-1, n) / 32768
    x = x[:, :2] if n > 1 else np.repeat(x, 2, 1)
    if r != RATE:
        from scipy.signal import resample_poly
        g = math.gcd(r, RATE)
        x = resample_poly(x, RATE // g, r // g, axis=0).astype(np.float32)
    return x


def write(x, path):
    with wave.open(path + ".part", "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    os.replace(path + ".part", path)


def main(job):
    files, th, end = job["files"], int(job.get("threads", 2)), time.monotonic() + float(job.get("most", 600))
    left = lambda: end - time.monotonic()  # noqa: E731
    ear = Ear(files) if "ear" in files else None
    fx, music = job.get("fx") or [], job.get("music") or []
    for j in fx:                                                         # 1 the real recordings: which one is the thing?
        best = None
        for p in j.get("have") or []:
            try:
                x = read(p)
                s, more = ear.near(x, j["say"], [o for o in OTHERS if not set(o.split()) & set(j["say"].lower().split())]) if ear else (.3, .1)
            except Exception:  # noqa: BLE001  a file that can't be read is no candidate
                continue
            best = max(best or (-9, 0, ""), (s + more, s, p))
        if best and best[1] >= .2 and best[0] >= .24:
            j["done"] = True
            tell(out=j["out"], use=best[2], score=round(best[1], 3))
        elif best:
            j["second"] = best
    want = [j for j in fx if not j.get("done")]
    if not want and not music:
        return
    if "words" in files:
        w = Words(files, th)
        for j in [*music, *want]:
            j["read"] = w(j["ask"] if "ask" in j else j["say"])
        del w
    out = None
    for name, l in (("music", music), ("fx", want)):
        if not l or name not in files:
            continue
        mk = Maker(files[name], th)
        for j in l:
            if left() < 20:
                break
            t0, best = time.monotonic(), None
            out = out or Sounder(files["sound"], th)
            for k in range(2):
                secs = min(LONGEST, max(3.0 if name == "fx" else 12.0, float(j["secs"])))
                x = out(mk(*j["read"], secs, int(j.get("seed", 1)) + 101 * k)).T[:int(secs * RATE)]
                x = x / max(1.0, float(np.abs(x).max()))
                if name == "music":
                    bad = faults(x)
                    if bad == "a hole of silence":
                        y = mended(x)
                        x, bad = (x, bad) if y is None else (y, faults(y))
                    s, more = ear.near(x, j["say"], POOR) if ear else (.3, .1)
                    good = not bad and s >= .2 and more > 0
                else:
                    top = float(np.abs(x).max())
                    bad = "silent" if top < .004 else ""
                    s, more = ear.near(x, j["say"], [o for o in OTHERS if not set(o.split()) & set(j["say"].lower().split())]) if ear else (.3, .1)
                    good = not bad and s >= .2
                m = (not bad, s + min(0, more), x, s, bad)
                best = m if best is None or m[:2] > best[:2] else best
                if good or left() < (time.monotonic() - t0) / (k + 1) * 1.3 + 15:
                    break
            if best[0] and name == "fx" and j.get("second") and j["second"][1] > best[3] + .02:
                tell(out=j["out"], use=j["second"][2], score=round(j["second"][1], 3))
            elif best[0]:
                write(best[2], j["out"])
                tell(out=j["out"], made=True, score=round(best[3], 3), takes=k + 1, took=round(time.monotonic() - t0, 1))
            else:
                tell(out=j["out"], bad=best[4])
        del mk


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        main(json.load(f))
