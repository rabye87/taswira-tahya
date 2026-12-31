"""🎼 10.0 The director's sound: music that is composed for the very film (its length, its cuts, where it is talked), effects, places (sea, wind, rain, night...), and the mix.
Everything is computed here, note by note: nobody's rights to ask for, nothing to download. 10.4 It is the last way now: the film's music is made and its sounds are real ones (soundlab.py); this is
what is left when neither can be had, and the desk where all of it is mixed.

    music(kind, secs, cuts) -> stereo   ·   effect(name) -> stereo   ·   place(name, secs) -> stereo   ·   mix(secs, voice, music, effects, places) -> stereo   ·   loud(x) -> LUFS"""
import re
import wave

import numpy as np

RATE = 44100
KINDS = {"news": "a news programme: a pulse, urgent and clean", "cinema": "slow wide strings and a low drum, big feelings", "calm": "soft keys and pads, quiet", "hype": "a fast beat with a bass, energy, adverts, sport",
         "warm": "an oud and a darbouka, Maghreb and Orient, markets, coffee, tradition", "cute": "a light marimba and claps, children, fun, animals", "epic": "drums and brass-like chords that rise, history, battles", "sad": "a lonely piano, loss, memory",
         "tech": "a clean electronic pulse, science, apps, the future", "mystery": "low drones and drops, secrets, crime, space"}
EFFECTS = "whoosh hit boom rise pop ding click tick sting swish thud sparkle camera".split()
PLACES = "sea wind rain night fire city birds gulls crowd engine water storm heartbeat clock horse steps forest space train market".split()
_note: dict = {}
hz = lambda n: 440 * 2 ** ((n - 69) / 12)  # noqa: E731


def _sos(kind, f, order=2):
    from scipy.signal import butter
    f = np.clip(np.atleast_1d(f) / (RATE / 2), 1e-4, .98)
    return butter(order, f if len(f) > 1 else f[0], kind, output="sos")


def filt(x, kind, f, order=2):
    from scipy.signal import sosfilt
    return sosfilt(_sos(kind, f, order), x, axis=0).astype(np.float32) if len(x) else x


def noise(n, seed=1):
    return np.random.default_rng(seed).standard_normal(int(n)).astype(np.float32) * .33


def env(n, a=.005, r=.3, hold=0.0, curve=5.0):
    t = np.arange(int(n), dtype=np.float32) / RATE
    e = np.minimum(1, t / max(1e-4, a))
    late = np.maximum(0, t - a - hold)
    return e * np.exp(-late / max(1e-3, r) * (curve / 5))


def room(x, secs=1.6, wet=.25, seed=3, dark=4200):
    """x (mono or stereo) in a hall -> stereo"""
    from scipy.signal import fftconvolve
    x = np.stack([x, x], 1) if x.ndim == 1 else x
    n = int(secs * RATE)
    t = np.arange(n) / RATE
    out = np.empty((len(x) + n - 1, 2), np.float32)
    for c in (0, 1):
        h = np.random.default_rng(seed + c).standard_normal(n) * np.exp(-t * 6.2 / secs)
        h[:int(.012 * RATE)] *= .2
        h = filt(h, "low", dark)
        out[:, c] = fftconvolve(x[:, c], h / np.sqrt((h ** 2).sum()))
    out *= wet
    out[:len(x)] += x * (1 - wet * .4)
    return out


# ------------------------------------------------------------------ instruments: one note, made once
def tone(kind, n, secs, bright=1.0):
    k = (kind, n, round(secs, 2), round(bright, 1))
    if k in _note:
        return _note[k]
    if len(_note) > 500:
        _note.clear()
    f, N = hz(n), int(secs * RATE)
    t = np.arange(N, dtype=np.float32) / RATE
    if kind == "keys":                                                  # a soft piano
        x = sum(np.sin(2 * np.pi * f * h * (1 + .0004 * h * h) * t) * np.exp(-t * (1.1 + .75 * h) * (f / 260) ** .35) / h ** (1.45 / bright) for h in range(1, 9))
        x = x * np.minimum(1, t / .004) + filt(noise(N, n), "band", (300, 1600)) * np.exp(-t * 70) * .12
    elif kind == "pad":
        x = np.zeros(N, np.float32)
        for i, d in enumerate((-.11, -.05, 0, .06, .12)):
            ph = (t * f * 2 ** (d / 12) + i * .37) % 1
            x += (2 * ph - 1).astype(np.float32)
        x = filt(x / 3.2, "low", min(9000, f * 3.2 * bright + 260), 2)
        x *= np.minimum(1, t / min(.9, secs * .3)) * np.minimum(1, (secs - t) / min(.9, secs * .3))
    elif kind == "string":
        v = np.sin(2 * np.pi * 5.2 * t) * .0035 * np.minimum(1, t / .5)
        x = sum(((np.cumsum(f * 2 ** (d / 12) * (1 + v)) / RATE + d * 9) % 1 * 2 - 1) for d in (-.07, 0, .08)).astype(np.float32) / 2.4
        x = filt(filt(x, "low", min(8000, f * 5 * bright + 500)), "high", 110)
        x *= np.minimum(1, t / min(.28, secs * .3)) * np.minimum(1, (secs - t) / min(.35, secs * .35))
    elif kind == "oud":                                                 # a string that is plucked: a loop of noise that gets softer
        from scipy.signal import lfilter
        p = max(8, int(round(RATE / f)))
        b = filt(noise(p, n * 7), "low", 5200 * bright)
        x = np.zeros(N, np.float32)
        x[:p] = b[:N]
        a = np.zeros(p + 2)
        a[0], a[p], a[p + 1] = 1, -.4975, -.4975
        x = lfilter([1], a, x).astype(np.float32)
        x = filt(x, "low", 4200) + filt(x, "band", (180, 420)) * .7
        x *= np.minimum(1, (secs - t) / .08) * 2.2
    elif kind == "marimba":
        x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 5) + .35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 18) + .1 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 40))
    elif kind == "bass":
        ph = (t * f) % 1
        x = filt((2 * ph - 1) * .5 + np.sin(2 * np.pi * f * t) * .8, "low", 420 * bright)
        x *= np.minimum(1, t / .006) * np.minimum(1, (secs - t) / .03) * np.exp(-t * 1.2)
    elif kind == "pluck":
        ph = (t * f) % 1
        x = np.sign(ph - .5) * .35 + (2 * ph - 1) * .4
        x = filt(x * np.exp(-t * 9), "low", min(9000, f * 5 * bright))
    elif kind == "brass":
        x = sum(((t * f * 2 ** (d / 12) + d * 7) % 1 * 2 - 1) for d in (-.06, .05)).astype(np.float32) * .5
        a = np.minimum(1, t / .09)
        x = (filt(x, "low", f * 2.5 + 200) * (1 - a) + filt(x, "low", min(9000, f * 6 * bright)) * a) * a * np.minimum(1, (secs - t) / .15)
    elif kind == "bell":
        x = sum(np.sin(2 * np.pi * f * r * t) * np.exp(-t * q) * g for r, q, g in ((1, 1.6, 1), (2.76, 2.6, .5), (5.4, 4.5, .25), (8.9, 8, .12)))
    else:
        x = np.sin(2 * np.pi * f * t) * env(N, .01, secs * .4)
    x = np.asarray(x, np.float32)
    x *= .5 / max(1e-6, float(np.abs(x).max()))
    _note[k] = x
    return x


def drum(kind):
    if ("d", kind) in _note:
        return _note["d", kind]
    N = int(RATE * {"boom": 2.4, "taiko": 1.4, "crash": 2.2}.get(kind, .5))
    t = np.arange(N, dtype=np.float32) / RATE
    if kind == "kick":
        x = np.sin(2 * np.pi * (46 * t + 26 * (1 - np.exp(-t * 34)) / 8)) * np.exp(-t * 9) + filt(noise(N), "high", 2500) * np.exp(-t * 260) * .5
    elif kind == "snare":
        x = filt(noise(N, 2), "band", (900, 8500)) * np.exp(-t * 19) * 1.7 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 26) * .6
    elif kind == "clap":
        e = sum(np.exp(-np.maximum(0, t - o) * 90) * (t >= o) for o in (0, .011, .023)) + np.exp(-np.maximum(0, t - .03) * 17) * (t >= .03)
        x = filt(noise(N, 5), "band", (900, 4200)) * e * 1.4
    elif kind == "hat":
        x = filt(noise(N, 3), "high", 7600) * np.exp(-t * 62)
    elif kind == "open":
        x = filt(noise(N, 3), "high", 7000) * np.exp(-t * 11)
    elif kind == "shaker":
        x = filt(noise(N, 9), "band", (4200, 11000)) * np.minimum(1, t / .02) * np.exp(-t * 34)
    elif kind == "dum":
        x = np.sin(2 * np.pi * (88 * t + 5 * (1 - np.exp(-t * 40)) / 5)) * np.exp(-t * 10) + filt(noise(N, 4), "low", 700) * np.exp(-t * 60) * .5
    elif kind == "tek":
        x = filt(noise(N, 6), "band", (1700, 6200)) * np.exp(-t * 60) * 1.5 + np.sin(2 * np.pi * 760 * t) * np.exp(-t * 60) * .5
    elif kind == "ka":
        x = filt(noise(N, 7), "band", (1200, 4000)) * np.exp(-t * 85) * 1.2 + np.sin(2 * np.pi * 540 * t) * np.exp(-t * 80) * .3
    elif kind == "taiko":
        x = np.sin(2 * np.pi * (62 * t + 5 * (1 - np.exp(-t * 20)) / 4)) * np.exp(-t * 4.2) + filt(noise(N, 8), "low", 900) * np.exp(-t * 30) * .7
    elif kind == "boom":
        x = np.sin(2 * np.pi * (36 * t + 34 * (1 - np.exp(-t * 9)) / 8)) * np.exp(-t * 2.1) + filt(noise(N, 8), "low", 380) * np.exp(-t * 7) * .9
    elif kind == "crash":
        x = filt(noise(N, 11), "high", 3200) * np.exp(-t * 2.4)
    else:                                                               # tick
        x = np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 130) + filt(noise(N, 2), "high", 5000) * np.exp(-t * 300) * .4
    x = np.asarray(x, np.float32)
    _note["d", kind] = x * (.8 / max(1e-6, float(np.abs(x).max())))
    return _note["d", kind]


class Track:
    def __init__(self, secs):
        self.n = int(secs * RATE)
        self.a = np.zeros((self.n + RATE * 4, 2), np.float32)

    def put(self, x, t, v=1.0, pan=0.0):
        i = int(t * RATE)
        if i < 0 or i >= len(self.a) or v <= 0:
            return
        x = x[:len(self.a) - i]
        if x.ndim == 1:
            self.a[i:i + len(x), 0] += x * v * min(1, 1 - pan)
            self.a[i:i + len(x), 1] += x * v * min(1, 1 + pan)
        else:
            self.a[i:i + len(x)] += x * v


# ------------------------------------------------------------------ the music
SCORE = {   # speed, the chords (a bar each)
    "news": (112, [[50, 57, 62, 65], [46, 53, 58, 65], [48, 55, 60, 64], [45, 52, 57, 61]]), "cinema": (72, [[45, 52, 57, 60, 64], [41, 48, 57, 60, 65], [48, 55, 60, 64, 67], [43, 50, 59, 62, 67]]),
    "calm": (76, [[48, 55, 60, 64, 71], [45, 52, 60, 64, 67], [41, 48, 57, 60, 64], [43, 50, 59, 62, 69]]), "hype": (124, [[45, 57, 60, 64], [41, 53, 57, 60], [48, 55, 60, 64], [43, 55, 59, 62]]),
    "warm": (96, [[50, 57, 62], [50, 57, 62], [43, 50, 55], [45, 52, 57]]), "cute": (112, [[48, 60, 64, 67], [45, 57, 60, 64], [41, 57, 60, 65], [43, 59, 62, 67]]),
    "epic": (92, [[45, 52, 57, 60], [41, 48, 53, 57], [43, 50, 55, 59], [45, 52, 57, 64]]), "sad": (66, [[45, 52, 57, 60], [41, 48, 57, 60], [48, 55, 60, 64], [40, 47, 56, 59]]),
    "tech": (110, [[45, 57, 60, 64], [45, 57, 62, 65], [41, 53, 57, 60], [43, 55, 59, 62]]), "mystery": (70, [[38, 45, 50, 53], [38, 46, 50, 55], [37, 44, 49, 52], [38, 45, 50, 53]])}
HIJAZ = [50, 51, 54, 55, 57, 58, 60, 62, 63, 66, 67, 69]


def music(kind, secs, cuts=(), seed=1, take=0) -> np.ndarray:
    """A piece as long as the film: it begins small, grows with the scenes, breathes before the end and closes on its first chord with the last picture"""
    kind = kind if kind in SCORE else "calm"
    bpm, ch = SCORE[kind]
    tone = globals()["tone"]
    if take:                                                            # another film, another piece: its key, its speed, the way of its chords, who plays the melody
        z = np.random.default_rng(take * 7919)
        up, swap, plain = int(z.integers(-4, 6)), {"keys": str(z.choice(["keys", "keys", "bell", "marimba", "oud"])), "marimba": str(z.choice(["marimba", "bell", "pluck", "keys"])), "pluck": str(z.choice(["pluck", "pluck", "marimba", "keys"]))}, tone
        bpm, ch = bpm * float(z.uniform(.9, 1.13)), [ch[0]] + [ch[1:][i] for i in z.permutation(len(ch) - 1)]
        tone = lambda k, n, s, b=1.0: plain(swap.get(k, k), n + up, s, b)  # noqa: E731
    b0 = 60 / bpm
    bars = max(2, round(secs / (b0 * 4)))
    b = secs / (bars * 4) if .88 < secs / (bars * 4) / b0 < 1.14 else b0     # the last bar ends with the film
    bars = int(np.ceil(secs / (b * 4)))
    T, D, r = Track(secs), Track(secs), np.random.default_rng(seed)
    first = next((c for c in cuts if c > 1.2), secs * .15)
    drop = max(b * 4, round(first / (b * 4)) * b * 4)                    # all of it is there from the first or the second scene on
    rest = secs - b * 4 * (1.5 if bars > 5 else .75)                    # and the drums leave before the end
    full = lambda t: drop - .01 <= t < rest  # noqa: E731
    for q in range(bars):
        t0, c = q * b * 4, ch[q % len(ch)] if q < bars - 1 else ch[0]
        L, on = b * 4, full(t0)
        if kind in ("news", "tech"):
            for i, n in enumerate(c[1:]):
                T.put(tone("pad", n, L * 1.04, .9), t0, .16 if on else .2, (i - 1) * .4)
            for i in range(16):
                n = c[1:][i % (len(c) - 1)] + (12 if kind == "news" else 24 if i % 4 == 3 else 12)
                T.put(tone("pluck" if kind == "tech" else "string", n, b * (.3 if kind == "tech" else .25), 1.1), t0 + i * b / 4, (.17 if i % 4 else .25) * (1 if on else .55), .35 * (-1) ** i)
            for i in range(8 if on else 2):
                T.put(tone("bass", c[0] - 12 if c[0] > 44 else c[0], b * .45), t0 + i * b / 2 * (1 if on else 4), .34 if on else .28)
            if on:
                for i in range(4):
                    D.put(drum("kick" if kind == "tech" else "taiko" if i in (0, 3) else "tick"), t0 + i * b, .5 if kind == "tech" else (.55, .2, .2, .38)[i])
                    D.put(drum("hat"), t0 + (i + .5) * b, .13)
                    if kind == "tech" and i % 2:
                        D.put(drum("clap"), t0 + i * b, .2)
                if kind == "news":
                    for i in (0, 3, 6, 8, 11, 14):
                        D.put(drum("tick"), t0 + i * b / 4, .13)
        elif kind in ("cinema", "epic", "mystery", "sad"):
            for i, n in enumerate(c):
                T.put(tone("string" if kind != "mystery" else "pad", n, L * 1.12, .8 + .5 * on), t0, (.17 if on else .11) * (1.25 if kind == "epic" and on else 1), (i - 1.5) * .3)
            if kind in ("cinema", "sad"):
                for i in range(8):
                    n = (c[1:] + [c[2] + 12, c[1] + 12, c[-1]])[(i * 2 + q) % (len(c) + 2)]
                    if kind == "cinema" or i in (0, 3, 4, 6):
                        T.put(tone("keys", n + 12, b * 2.6, .9), t0 + i * b / 2 + r.normal(0, .006), (.20 if i % 4 == 0 else .13), .25 * (-1) ** i)
            if kind == "epic":
                for i in range(8):
                    T.put(tone("string", c[1 + i % 3], b * .42, 1.2), t0 + i * b / 2, .16 if on else .1)
                if on:
                    for i, v in ((0, .75), (1.5, .4), (2, .6), (3, .45), (3.5, .5)):
                        D.put(drum("taiko"), t0 + i * b, v)
                    if q % 2 == 0:
                        for n in c[1:]:
                            T.put(tone("brass", n, L * .9), t0, .11)
            elif on and kind == "cinema":
                D.put(drum("taiko"), t0, .42)
                D.put(drum("taiko"), t0 + 2.5 * b, .22)
            if kind == "mystery":
                T.put(tone("bell", c[2] + 24, 3.0), t0 + b * (1 + q % 2), .1, .5 * (-1) ** q)
                T.put(tone("bass", c[0], L, .5), t0, .3)
        elif kind == "calm":
            for i, n in enumerate(c):
                T.put(tone("pad", n, L * 1.08, .6), t0, .10, (i - 2) * .25)
            for i in range(8):
                n = c[1:][(i * 3 + q) % (len(c) - 1)] + 12
                if i % 2 == 0 or on and r.random() < .6:
                    T.put(tone("keys", n, b * 2.4, .8), t0 + i * b / 2 + r.normal(0, .008), .24 if i % 4 == 0 else .15, .3 * (-1) ** i)
            T.put(tone("keys", c[0], L, .7), t0, .28)
            if on:
                for i in range(8):
                    D.put(drum("shaker"), t0 + i * b / 2, .05 if i % 2 else .08)
        elif kind == "hype":
            for i, n in enumerate(c[1:]):
                for s in (0, .75, 1.5, 2.5, 3.25):
                    T.put(tone("pluck", n + 12, b * .7, 1.2), t0 + s * b, .13 if on else .1, (i - 1) * .5)
                T.put(tone("pad", n, L, .8), t0, .09)
            for s, d in ((0, .7), (.75, .5), (1.5, .7), (2.5, .45), (3, .6), (3.5, .4)):
                T.put(tone("bass", c[0] - 12, b * d, 1.3), t0 + s * b, .42 if on else .2)
            if on:
                for i in range(4):
                    D.put(drum("kick"), t0 + i * b, .7)
                    D.put(drum("open"), t0 + (i + .5) * b, .14)
                    if i % 2:
                        D.put(drum("clap"), t0 + i * b, .38)
                    for z in (.25, .75):
                        D.put(drum("hat"), t0 + (i + z) * b, .10)
            elif t0 + L >= drop - .01 and t0 < drop:
                for i in range(16):
                    D.put(drum("snare"), t0 + i * b / 4, .05 + .22 * i / 16)
        elif kind == "warm":
            T.put(tone("pad", c[0], L * 1.05, .5), t0, .13)
            T.put(tone("pad", c[1], L * 1.05, .5), t0, .10)
            T.put(tone("oud", c[0] - 12, b * 3), t0, .42)
            i = int(r.integers(2, 7)) if q % 4 else 4
            for s in ((0, .5, 1, 1.5, 2, 2.5, 3, 3.5) if q % 2 else (0, 1, 1.5, 2, 3)):
                i = int(np.clip(i + r.choice([-1, 1, 1, -2, 2, 0], p=[.3, .3, .1, .1, .1, .1]), 0, len(HIJAZ) - 1))
                n = HIJAZ[i] if s else (c[2] if c[2] in HIJAZ else 62)
                T.put(tone("oud", n, b * 1.6), t0 + s * b + r.normal(0, .007), .40 if s % 1 == 0 else .28, .15)
                if s % 1 == .5 and r.random() < .3:                      # a quick answer on the same string
                    T.put(tone("oud", n, b * .5), t0 + (s + .25) * b, .2, .15)
            if on or q:
                for s, k, v in ((0, "dum", .62), (.5, "tek", .34), (1.5, "tek", .40), (2, "dum", .55), (3, "tek", .42), (.75, "ka", .15), (1, "ka", .18), (2.5, "ka", .2), (2.75, "ka", .14), (3.5, "ka", .2), (3.75, "ka", .14)):
                    D.put(drum(k), t0 + s * b, v * (1 if on else .5), .1 if k != "dum" else 0)
        else:                                                           # cute
            for s in (0, 1, 2, 3):
                for n in c[1:]:
                    T.put(tone("oud", n + 12, b * .7, 1.4), t0 + (s + .5) * b, .12)
                T.put(tone("bass", c[0] - (12 if s % 2 else 0), b * .6, 1.2), t0 + s * b, .3)
            for i in range(8):
                if r.random() < .75:
                    T.put(tone("marimba", c[1:][(i * 2 + q) % 3] + (24 if i % 3 == 0 else 12), b * 1.5), t0 + i * b / 2, .26, .3 * (-1) ** i)
            if on:
                for i in range(4):
                    D.put(drum("kick"), t0 + i * b, .34 if i % 2 == 0 else 0)
                    if i % 2:
                        D.put(drum("clap"), t0 + i * b, .24)
                    D.put(drum("shaker"), t0 + (i + .5) * b, .14)
    for n in ch[0][:4]:                                                 # its last chord
        T.put(tone("string" if kind in ("news", "epic", "cinema") else "oud" if kind == "warm" else "keys", n + (12 if n < 48 else 0), 3.2), max(0, secs - 1.5), .16)
    D.put(drum("boom") if kind in ("news", "epic", "hype", "cinema", "tech") else drum("dum"), max(0, secs - 1.5), .4)
    if kind in ("hype", "news", "epic", "tech") and drop < secs * .7:
        D.put(drum("crash"), drop, .13)
    x = room(T.a, {"news": 1.2, "hype": .9, "tech": 1.1, "warm": 1.3, "cute": .9}.get(kind, 2.4), {"cinema": .38, "calm": .34, "sad": .4, "mystery": .5, "epic": .34}.get(kind, .2))[:len(D.a)]
    x = x + room(D.a, .7, .10, 8)[:len(x)]
    x = filt(x[:T.n], "high", 32)
    fade = min(1.3, secs * .1)
    k = np.ones(T.n, np.float32)
    k[-int(fade * RATE):] = np.cos(np.linspace(0, np.pi / 2, int(fade * RATE))) ** 1.3
    x *= k[:, None]
    return np.tanh(x / max(1e-6, np.percentile(np.abs(x), 99.7)) * .8) * .8


# ------------------------------------------------------------------ effects and places
def effect(name) -> np.ndarray:
    k = ("e", name)
    if k in _note:
        return _note[k]
    N = int(RATE * {"whoosh": .75, "swish": .42, "rise": 1.6, "sting": 2.6, "sparkle": 1.4}.get(name, 1.2))
    t = np.arange(N, dtype=np.float32) / RATE
    if name in ("whoosh", "swish"):
        e = np.clip(np.sin(np.pi * np.clip(t / t[-1], 0, 1)), 0, 1) ** 2.2
        x = noise(N, 21)
        lo, hi = filt(x, "band", (250, 1400)), filt(x, "band", (1400, 6500))
        m = np.clip(t / t[-1] * 1.4, 0, 1)
        y = (lo * (1 - m) + hi * m * .8) * e * 2.2
        p = np.linspace(-.8, .8, N)
        x = np.stack([y * (1 - p) / 1.8, y * (1 + p) / 1.8], 1)
    elif name == "rise":
        x = filt(noise(N, 5), "band", (900, 7000)) * (t / t[-1]) ** 2.4 * 1.4 + np.sin(2 * np.pi * (180 * t + 260 * t ** 2)) * (t / t[-1]) ** 3 * .25
        x[-400:] *= np.linspace(1, 0, 400)
    elif name == "sting":                                               # the signature of a news page
        T = Track(2.6)
        for i, (n, s) in enumerate(((62, 0), (62, .16), (69, .32), (74, .62))):
            for d, v in ((0, .5), (-12, .4), (7 if i == 3 else 0, .2)):
                T.put(tone("brass", n + d, .13 if i < 3 else 1.5, 1.2), s, v)
            T.put(drum("taiko"), s, .5 if i < 3 else 1)
        T.put(drum("crash"), .62, .3)
        x = room(T.a[:N], 1.5, .3)[:N]
    elif name in ("hit", "boom", "thud"):
        d = drum("boom")
        x = room(d[:N] * 1.0 + np.pad(drum("snare") * (.35 if name == "hit" else 0), (0, max(0, N - len(drum("snare")))))[:N], 1.4, .3)[:N]
    elif name == "pop":
        x = np.sin(2 * np.pi * (420 * t + 34 * (1 - np.exp(-t * 60)))) * np.exp(-t * 36)
    elif name == "ding":
        x = tone("bell", 86, 1.2)
    elif name == "sparkle":
        T = Track(1.4)
        for i, n in enumerate((84, 88, 91, 96, 100, 103)):
            T.put(tone("bell", n, .9), i * .07, .35, .5 * (-1) ** i)
        x = T.a[:N]
    elif name == "camera":
        x = filt(noise(N, 3), "high", 2500) * (np.exp(-t * 90) + np.exp(-np.maximum(0, t - .11) * 70) * (t > .11) * .8)
    elif name == "click":
        x = filt(noise(N, 4), "band", (1500, 6000)) * np.exp(-t * 320)
    else:
        x = np.pad(drum("tick"), (0, max(0, N - len(drum("tick")))))[:N]
    x = np.stack([x, x], 1) if x.ndim == 1 else x
    x = np.asarray(x, np.float32) * (.7 / max(1e-6, float(np.abs(x).max())))
    _note[k] = x
    return x


def place(name, secs, seed=4) -> np.ndarray:
    """the sound of a place, as long as it is needed, never the same twice in a row"""
    N = int(secs * RATE)
    t, r = np.arange(N, dtype=np.float32) / RATE, np.random.default_rng(seed)
    two = lambda f, s: np.stack([filt(noise(N, s), "band", f), filt(noise(N, s + 50), "band", f)], 1)  # noqa: E731
    slow = lambda every, s, p=1.0: np.clip(.5 + .5 * np.sin(2 * np.pi * (t / every + s) + .8 * np.sin(2 * np.pi * t / (every * 2.7) + s * 3)), 0, 1) ** p  # noqa: E731
    if name in ("sea", "water", "gulls", "boat"):
        x = two((120, 900), 1) * (.35 + slow(7.5, .1, 2)[:, None]) + two((1200, 6000), 2) * (slow(7.5, .02, 4)[:, None] * .55 + .05)
        if name == "water":
            x = two((350, 2600), 3) * (.7 + .3 * slow(1.3, .4)[:, None])
        for _ in range(int(secs / (2.2 if name == "gulls" else 5)) + 1 if name != "water" else 0):
            s, n = r.random() * max(.1, secs - 1), int(.38 * RATE)
            q = np.arange(n) / RATE
            for j in range(int(r.integers(2, 5))):
                f = 1500 + 500 * r.random()
                y = np.sin(2 * np.pi * np.cumsum(f * (1 - .5 * (q / q[-1]) ** 1.5) * (1 + .02 * np.sin(2 * np.pi * 38 * q))) / RATE) * np.clip(np.sin(np.pi * q / q[-1]), 0, 1) ** 1.4 * .11 * (.4 + .6 * r.random())
                i = int((s + j * .42) * RATE)
                m = min(n, N - i)
                if m > 0:
                    x[i:i + m] += y[:m, None] * [.6 + .4 * r.random(), .7]
    elif name in ("wind", "desert"):
        x = two((90, 420), 5) * (.4 + slow(5.2, .3, 1.6)[:, None]) * 1.4 + two((500, 1100), 6) * slow(3.7, .1, 3)[:, None] * .5
    elif name in ("rain", "storm"):
        x = two((900, 9500), 7) * .8 + two((200, 800), 8) * .4
        for _ in range(int(secs * 26)):
            i = int(r.random() * (N - 900))
            x[max(0, i):i + 800] += (filt(noise(800, int(r.integers(1e6))), "band", (1800, 6000)) * np.exp(-np.arange(800) / 90))[:, None] * r.random() * .7
        if name == "storm":
            for s in np.arange(1.2, secs, 6.5):
                n = min(int(4 * RATE), N - int(s * RATE))
                if n > 2000:
                    q = np.arange(n) / RATE
                    x[int(s * RATE):int(s * RATE) + n] += (filt(noise(n, int(s * 9)), "low", 160) * np.exp(-q * 1.0) * (1 + .6 * np.sin(q * 9)) * 5)[:, None]
    elif name in ("night", "forest"):
        x = two((150, 700), 9) * .16
        for j, (f, e) in enumerate(((4300, 13), (4700, 11), (3900, 16))):
            y = np.sin(2 * np.pi * f * t) * (np.sin(2 * np.pi * e * t) > .2) * (np.sin(2 * np.pi * t / (1.1 + j * .37) + j) > .1) * .05
            x += (filt(y.astype(np.float32), "band", (3000, 6500)))[:, None] * [1 - .5 * (j == 1), 1 - .5 * (j == 0)]
        if name == "forest":
            x = two((300, 2000), 9) * .25 * (.5 + slow(6, .2)[:, None]) + place("birds", secs, seed) * .8
    elif name == "birds":
        x = two((300, 1800), 10) * .08
        for _ in range(int(secs * 1.6) + 1):
            i, f = int(r.random() * max(1, N - RATE)), 2600 + 2400 * r.random()
            for j in range(int(r.integers(2, 7))):
                n = int((.05 + .05 * r.random()) * RATE)
                q = np.arange(n) / n
                y = np.sin(2 * np.pi * np.cumsum(f * (1 + .22 * np.sin(np.pi * q * r.integers(1, 3)))) / RATE) * np.sin(np.pi * q) ** 2 * .16
                a = i + int(j * .11 * RATE)
                if a + n < N:
                    x[a:a + n] += y[:, None] * [r.random(), r.random()]
    elif name == "fire":
        x = two((80, 500), 12) * (.5 + .5 * slow(1.7, .1)[:, None])
        for _ in range(int(secs * 14)):
            i, n = int(r.random() * max(1, N - 1500)), int(r.integers(150, 1200))
            x[i:i + n] += (filt(noise(n, int(r.integers(1e6))), "high", 1400) * np.exp(-np.arange(n) / (n * .16)))[:len(x[i:i + n]), None] * r.random() ** 2 * 2.4
    elif name in ("city", "market", "crowd"):
        x = two((60, 420), 13) * (.7 + .3 * slow(6, .1)[:, None])
        if name != "city":                                              # many voices that nobody understands
            for j in range(16):
                f = 105 + 130 * r.random()
                g = filt((((t * f * (1 + .05 * np.sin(2 * np.pi * t * (.3 + r.random()) + j))) % 1) * 2 - 1).astype(np.float32), "band", (400 + 500 * r.random(), 1500 + 900 * r.random()))
                e = np.clip(np.sin(2 * np.pi * t * (2.2 + 2.5 * r.random()) + j) * np.sin(2 * np.pi * t * (.21 + .3 * r.random()) + j * 2), 0, 1)
                x += (g * e * .13)[:, None] * [r.random(), r.random()]
        else:
            for _ in range(int(secs / 6) + 1):
                i, n = int(r.random() * N), int(.25 * RATE)
                n = min(n, N - i)
                q = np.arange(max(0, n)) / RATE
                x[i:i + n] += ((np.sign(np.sin(2 * np.pi * 420 * q)) + np.sign(np.sin(2 * np.pi * 520 * q))) * .012 * (r.random() > .4))[:, None]
    elif name in ("engine", "train"):
        f = 46 if name == "engine" else 34
        x = filt(((t * f * (1 + .1 * slow(3, .2))) % 1 * 2 - 1).astype(np.float32), "low", 420)[:, None] * [1, .92] * .8 + two((100, 700), 14) * .3
        if name == "train":
            for s in np.arange(0, secs, .92):
                for o in (0, .16):
                    i = int((s + o) * RATE)
                    d = drum("ka")[:max(0, N - i)]
                    x[i:i + len(d)] += d[:, None] * .5
    elif name in ("heartbeat", "clock", "horse", "steps"):
        x = np.zeros((N, 2), np.float32)
        beats = {"heartbeat": (1.0, ((0, "dum", 1), (.28, "dum", .7))), "clock": (1.0, ((0, "tick", .6), (.5, "tick", .4))), "horse": (.62, ((0, "ka", .8), (.15, "ka", .6), (.30, "ka", .9))), "steps": (1.05, ((0, "ka", .4), (.52, "ka", .32)))}[name]
        for s in np.arange(0, secs, beats[0]):
            for o, k, v in beats[1]:
                i = int((s + o) * RATE)
                d = drum(k)[:max(0, N - i)]
                x[i:i + len(d)] += filt(d, "low", 900 if name in ("horse", "steps") else 6000)[:, None] * v * (1.6 if name != "clock" else 1)
    else:                                                               # space, and what has no sound of its own
        x = two((40, 220), 15) * 1.2 + (np.sin(2 * np.pi * 55 * t) * .12 + np.sin(2 * np.pi * 82.6 * t) * .08 * slow(9, .1))[:, None]
    f = min(int(.5 * RATE), N // 3)
    w = np.ones(N, np.float32)
    w[:f], w[-f:] = np.linspace(0, 1, f), np.linspace(1, 0, f)
    x = np.asarray(x, np.float32) * w[:, None]
    return x * (.5 / max(1e-6, float(np.percentile(np.abs(x), 99.5))))


# ------------------------------------------------------------------ the mix
def loud(x) -> float:
    """how loud it is heard, in LUFS (the measure that TikTok and YouTube use)"""
    from scipy.signal import lfilter
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    w = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0)
    w = lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], w, axis=0)
    n, h = int(.4 * RATE), int(.1 * RATE)
    p = np.array([(w[i:i + n] ** 2).mean(0).sum() for i in range(0, max(1, len(w) - n), h)]) + 1e-12
    g = p[-.691 + 10 * np.log10(p) > -70]
    if not len(g):
        return -70.0
    g = g[g > g.mean() * .1]
    return float(-.691 + 10 * np.log10(g.mean()))


def read(path_or_bytes) -> np.ndarray:
    """a wav -> mono at RATE"""
    import io
    from math import gcd

    from scipy.signal import resample_poly
    with wave.open(io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, bytes) else str(path_or_bytes)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        ch, sr = w.getnchannels(), w.getframerate()
    x = x.reshape(-1, ch).mean(1) if ch > 1 else x
    if sr != RATE:
        g = gcd(sr, RATE)
        x = resample_poly(x, RATE // g, sr // g).astype(np.float32)
    return x


def speech(x) -> np.ndarray:
    """a voice as a studio sends it out: no rumble, even, clear"""
    x = filt(x, "high", 85)
    x = x + filt(x, "band", (2300, 5200)) * .28
    e = np.sqrt(np.maximum(1e-9, filt(x * x, "low", 9, 1)))
    top = np.percentile(e, 95) + 1e-6
    x = x * np.minimum(2.2, (np.maximum(e, top * .08) / top) ** -.35)
    return x * (.7 / max(1e-6, float(np.percentile(np.abs(x), 99.8))))


def under(v, N) -> tuple:
    """where somebody talks: (1 while he talks, 0 in a pause that is long enough for the music to come up), and how loud the talk is"""
    e = filt((np.abs(v).max(1) > .02).astype(np.float32), "low", 6, 1)
    on = e > .12
    h = RATE // 100
    k = on[:len(on) // h * h].reshape(-1, h).any(1)
    edge = np.flatnonzero(np.diff(np.r_[0, k.astype(np.int8), 0]))
    for a, b in zip(edge[1::2], edge[2::2]):                             # a breath is no pause
        if b - a < 70:
            k[a:b] = True
    m = np.repeat(k, h).astype(np.float32)
    m = np.pad(m, (0, max(0, N - len(m))))[:N]
    ahead = int(.18 * RATE)                                              # the music goes down before the word comes, and comes up slowly after it
    m = np.maximum(m, np.r_[m[ahead:], np.zeros(ahead, np.float32)])
    from scipy.ndimage import uniform_filter1d
    m = uniform_filter1d(uniform_filter1d(m, int(.22 * RATE)), int(.30 * RATE))
    return m, loud(v)


def mix(secs, voice=(), music_=None, effects=(), places=(), level=1.0) -> np.ndarray:
    """voice: [(from, mono)] · effects: [(when, name or sound, how loud)] · places: [(from, sound, how loud)] -> stereo at -14 LUFS, no peak over -2 dB, not even between two samples.
    10.4 The music is heard all the time: ten steps (dB) under the talk while somebody talks, with a little room cut out of it where a voice is understood (1 to 4 kHz), and five under it in the pauses"""
    N = int(secs * RATE)
    V, E, P = Track(secs), Track(secs), Track(secs)
    for t, x in voice:
        V.put(speech(x), t, .62)
    for t, x, v in effects:
        E.put(effect(x) if isinstance(x, str) else x, t, v)
    for t, x, v in places:
        P.put(x, t, v)
    v = V.a[:N]
    talks = bool(len(voice)) and float(np.abs(v).max()) > .02
    m, base = under(v, N) if talks else (np.zeros(N, np.float32), -16.0)
    m = m[:, None]
    out = v + E.a[:N] * (.86 - .34 * m) + P.a[:N] * (.80 - .38 * m)
    if music_ is not None:
        x = music_[:N]
        x = np.pad(x, ((0, N - len(x)), (0, 0))) if len(x) < N else x
        g = 10 ** ((base - loud(x)) / 20) if talks else 1.0
        if talks:
            x = x - filt(x, "band", (1000, 4000), 1) * .42 * m
            x = x * (10 ** ((-5 - 5 * m) / 20))
        out = out + x * float(np.clip(g, .05, 6)) * level
    g = 10 ** ((-14 - loud(out)) / 20)
    out = out * min(6, g)
    top = .74                                                            # 10.3 -2.6 dB between the samples too: an mp4 adds a little, and what is over 0 crackles in a phone
    from scipy.signal import resample_poly
    over = np.abs(out).max(1)
    if over.max() > .5:
        over = np.maximum(over, np.abs(resample_poly(out, 4, 1, axis=0)).max(1)[:4 * len(over)].reshape(-1, 4).max(1))
    if (over > top).any():                                              # what is too high is held, without a click
        from scipy.ndimage import maximum_filter1d, uniform_filter1d
        gain = np.minimum(1, top / np.maximum(1e-6, maximum_filter1d(over, 883)))
        out = out * uniform_filter1d(gain, 441)[:, None]
    return np.clip(out, -.95, .95).astype(np.float32)


def write(x, path):
    x = np.stack([x, x], 1) if x.ndim == 1 else x
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return path


NAMES = {   # the words of an order -> an effect or a place
    r"sea|wave|ocean|beach|shore|بحر|موج|شط|شاط|mer\b|vague|plage": "sea", r"gull|نوارس|نورس|mouette": "gulls", r"wind|desert|sand|dune|ريح|صحر|رمل|vent\b|d[ée]sert": "wind", r"\brain|مطر|شتا|pluie": "rain", r"storm|thunder|رعد|عاصف|orage|tonnerre": "storm",
    r"night|cricket|ليل|nuit|grillon": "night", r"fire|flame|نار|حريق|feu\b|flamme": "fire", r"market|souk|سوق|march[ée]": "market", r"city|street|traffic|شارع|مدين|كياس|زحم|ville|rue\b|circulation": "city", r"gull|bird|عصفور|عصافير|طيور|oiseau": "birds",
    r"crowd|people talk|ناس|جمهور|foule|applau|cheer|تصفيق": "crowd", r"engine|motor|car\b|truck|محر|كره|موتور|moteur|voiture": "engine", r"river|fountain|water|pour|ماء|مويه|واد|fontaine|eau\b": "water", r"heart|قلب|c[œo]e?ur": "heartbeat",
    r"clock|tick|ساعة|horloge|montre": "clock", r"horse|hoof|gallop|حصان|خيل|cheval": "horse", r"step|walk|خطو|مشي|pas\b": "steps", r"forest|jungle|غاب|for[êe]t": "forest", r"space|فضاء|espace": "space", r"train|قطار": "train",
    r"whoosh|swoosh|هوا": "whoosh", r"camera|shutter|كاميرا": "camera", r"boom|impact|\bhit|bass drop|ضرب|انفجار|explos": "boom", r"ding|bell|جرس|cloche": "ding", r"\bpop": "pop", r"riser|suspense|build": "rise", r"sparkle|magic|سحر|magie": "sparkle", r"sting|jingle|جينغل|جنريك": "sting", r"click|كليك": "click"}


def named(text) -> str:
    """«the sound of seagulls» -> gulls"""
    return next((n for r, n in NAMES.items() if re.search(r, str(text), re.I)), "")
