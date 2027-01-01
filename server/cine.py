"""🎬 10.0 The montage of the director (makhrej.py): scenes from anywhere (the painter's drawn shots, photos that get a camera and depth, moving pages, the person's own files),
the ways between them, one colour for all, the signs and the captions in places where nothing covers anything (cine_gfx.py), the sound (cine_sound.py) -> one mp4.
The same film can be given back in layers, for the editor of the app: the pictures alone, the signs alone (see-through), each sound alone.

A film F: {ratio, fps, theme, pal, cols, lang, scenes, signs, caps, capstyle}. A scene: {src: draw|photo|page|own, d: seconds, tr: how it comes in, cam, ...}; its place in time is worked out here."""
import io
import json
import math
import random
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cine_gfx as CG

FPS = 30
CAMS = {"hold": (1.05, 1.08, 0, 0, 0, 0), "push": (1.03, 1.20, 0, 0, 0, -.02), "pull": (1.22, 1.03, 0, 0, -.02, 0), "left": (1.13, 1.15, .05, -.05, 0, 0), "right": (1.13, 1.15, -.05, .05, 0, 0),
        "rise": (1.14, 1.12, 0, 0, .05, -.05), "drop": (1.12, 1.14, 0, 0, -.05, .05), "orbit": (1.14, 1.19, -.06, .06, .01, -.02), "follow": (1.12, 1.17, -.06, .06, 0, 0), "shake": (1.12, 1.16, 0, .01, 0, 0)}
GRADE = {   # what each hand does to a photo: contrast, colour, warmth, light
    "news": (1.08, .92, -.02, -.02), "docu": (1.10, .82, .05, -.05), "hype": (1.16, 1.22, .01, 0), "story": (1.02, 1.12, .04, .03), "clean": (1.05, 1.03, 0, .01), "film": (1.0, 1.0, 0, 0)}      # film: painted pictures have their light already


class Photo:
    """a still picture that gets a camera. depth (0 far, 1 near, any size): what is near moves more"""

    def __init__(self, im, w, h, depth=None, theme="clean", focus=None):
        import cv2
        import numpy as np
        from PIL import Image, ImageOps
        self.cv2, self.np, self.w, self.h = cv2, np, w, h
        if isinstance(im, (bytes, str, Path)):
            im = Image.open(io.BytesIO(im) if isinstance(im, bytes) else im)
            im = ImageOps.exif_transpose(im).convert("RGB")
        k = max(w / im.width, h / im.height)
        W, H = max(w, round(im.width * k)), max(h, round(im.height * k))
        fx, fy = focus or (.5, .45)
        x, y = int(CG.clamp(fx * W - w / 2, 0, W - w)), int(CG.clamp(fy * H - h / 2, 0, H - h))
        self.look, self.fit = GRADE.get(theme, GRADE["clean"]), (W / im.width, H / im.height, x, y)      # 10.6 where a point of the painting stands on the page
        self.a = self.graded(np.asarray(im.resize((W, H), Image.LANCZOS))[y:y + h, x:x + w])
        if depth is not None:
            d = np.asarray(depth, np.float32)
            d = (d - d.min()) / max(1e-6, float(d.max() - d.min()))
            kd = max(w / d.shape[1], h / d.shape[0])
            d = cv2.resize(d, (max(w, round(d.shape[1] * kd)), max(h, round(d.shape[0] * kd))))
            yy, xx = int(CG.clamp(fy * d.shape[0] - h / 2, 0, d.shape[0] - h)), int(CG.clamp(fx * d.shape[1] - w / 2, 0, d.shape[1] - w))
            d, self.much = d[yy:yy + h, xx:xx + w], 1.0
        else:                                                           # no depth is known: the lower part is nearer, as it is in most pictures
            d, self.much = np.repeat(np.linspace(.15, .85, h, dtype=np.float32)[:, None], w, 1), .35
        # 10.3 the way of each point is worked out on a grid of half the size: quicker, and smooth. What is near is a little wider than it is, so that its edge moves with it and only the ground behind it stretches
        self.gw, self.gh = max(2, w // 2), max(2, h // 2)
        d = cv2.resize(d, (self.gw, self.gh), interpolation=cv2.INTER_AREA)
        r = max(3, round(w / 110))
        self.d = cv2.GaussianBlur(cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r | 1, r | 1))), (0, 0), max(1, w / 420))
        self.X, self.Y = np.meshgrid((np.arange(self.gw, dtype=np.float32) + .5) * w / self.gw - .5, (np.arange(self.gh, dtype=np.float32) + .5) * h / self.gh - .5)

    def graded(self, a):
        """a picture (h x w x 3, bytes) in the light of the film"""
        np, (c, s, warm, up) = self.np, self.look
        a = a.astype(np.float32) / 255
        g = a @ np.array([.3, .59, .11], np.float32)
        a = g[..., None] + (a - g[..., None]) * s
        a = (a - .5) * c + .5 + up
        a[..., 0] += warm * .5
        a[..., 2] -= warm * .5
        a = np.clip(a, 0, 1)
        a = np.where(a < .06, a * .7 + .018, a)
        return (a * 255).astype(np.uint8)

    def stir(self, x, y, t):
        """where a point of the page is taken from at the moment t: the animator (anim.py) lets things move here"""
        return x, y

    def at(self, cam, k, by=1.0, t=0.0):
        """the picture at k (0 to 1) of its shot"""
        c = CAMS.get(cam, CAMS["push"])
        e = CG.mix(k, CG.soft(k), .5)
        z = 1 + (CG.mix(c[0], c[1], e) - 1) * by
        x, y = CG.mix(c[2], c[3], e) * by * self.w, CG.mix(c[4], c[5], e) * by * self.h
        if cam == "shake":
            x += math.sin(k * 41) * 3
            y += math.sin(k * 53) * 3
        cv2, kx, ky = self.cv2, self.gw / self.w, self.gh / self.h

        def way(q):
            """where a point of the page comes from in the picture, when the thing there has the distance q"""
            q = (q - .5) * .85 * self.much
            zz = z * (1 + q * (z - 1) * .55)
            return (self.X - self.w / 2) / zz + self.w / 2 - x * (1 + q * 1.1), (self.Y - self.h / 2) / zz + self.h / 2 - y * (1 + q * 1.1)
        # which thing stands at a point of the page is only known once it has moved: it is looked up where it comes from. Asked at the point itself (as until 10.2) a face that
        # moves out from under its own distance gets bent. What is near goes first, for it hides what is behind it
        far = max(3, int((abs(x) + abs(y)) * 1.1 * kx + abs(z - 1) * .24 * self.gh)) | 1      # as far as two things can come apart
        there = lambda d, q: cv2.remap(d, (q[0] + .5) * kx - .5, (q[1] + .5) * ky - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)  # noqa: E731
        q = there(cv2.dilate(self.d, cv2.getStructuringElement(cv2.MORPH_RECT, (far, far))) if self.much == 1 else self.d, way(.5))
        for i in range(5):
            was, q = q, there(self.d, way(q))
            q = q if i < 2 else (q + was) * .5                          # at an edge it would go to and fro between two answers
        mx, my = self.stir(*way(cv2.GaussianBlur(q, (0, 0), 1.2)), t)
        big = (self.w, self.h)
        return cv2.remap(self.a, cv2.resize(mx, big, interpolation=cv2.INTER_LINEAR), cv2.resize(my, big, interpolation=cv2.INTER_LINEAR), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)


def times(F) -> list:
    """[(from, to, how long it comes in)] of each scene; two scenes share the way between them"""
    t, out = 0.0, []
    for i, s in enumerate(F["scenes"]):
        k = min(CG.LEN.get(s.get("tr", "fade"), .5), .5 if s.get("tr") != "manga" else 9, s["d"] * .4, F["scenes"][i - 1]["d"] * .4) if i else 0.0
        a = t - k
        out.append((a, a + s["d"] + (k if i else 0), k))
        t = a + s["d"] + (k if i else 0)
    return out


def length(F) -> float:
    return times(F)[-1][1]


SHOWN = ("ratio", "theme", "pal", "lang", "cols", "five", "letters", "page")


def page_for(F, s, w, h, deep, z):
    """the word that stands inside a photo with a camera (fazat.Deep), in the letters of the film"""
    if not s.get("word"):
        return None
    import cine_print
    return deep.write(cine_print.Print(gfx(F, w / CG.RATIO[F["ratio"]][0]), {**s, "lay": "real"}, w, h), z["cam"], z.get("a", 1.0))


# ------------------------------------------------------------------ the pictures of one scene
def picture(F, s, w, h, G, d, n, at=None):
    """yields the n pictures of a scene that lasts d seconds (at: only these moments), each w x h RGB"""
    import numpy as np
    from PIL import Image
    ks = at if at is not None else [i / max(1, n) * d for i in range(n)]
    if s.get("fz") and s["src"] == "photo":                               # 10.1 a camera that goes through the photo, and what happens in it (fazat.py)
        import fazat
        z = s["fz"]
        m = fazat.Deep(s["file"], w, h, s.get("depth"), focus=s.get("focus"), work=540)
        p = page_for(F, s, w, h, m, z)
        for t in ks:
            yield m.film(z, t, d, [G.main, G.pop, G.deep] if G else None, p)
    elif s["src"] == "draw":
        import brush
        own = float(s.get("own") or d)                                  # it was drawn for so many seconds: its movements are stretched to its place
        g = brush.frames(s["code"], wall=3000, times=[min(own - .03, t * own / d) for t in ks], scale=min(1.0, w / 1080 if h >= w else w / 1080), max=40)
        m = next(g)
        for b in g:
            a = np.frombuffer(b, np.uint8).reshape(m["hh"], m["w"], 3)
            if a.shape[:2] != (h, w):
                import cv2
                a = cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC if a.shape[1] < w else cv2.INTER_AREA)
            if s.get("fz"):                                              # a drawing that wears a look
                import fazat
                a = fazat.scaled(s["fz"]["look"], a, None, None, .5, 0.0, s["fz"].get("k", .6), [G.main, G.pop, G.deep] if G else None, (0, 0, 1, 1), 540)
            yield a
    elif s["src"] == "photo" and s.get("lay"):                            # 10.0 the photo as a designed page (cine_print.py)
        import cine_print
        import skia
        p = cine_print.Print(G, s, w, h)
        buf = np.zeros((h, w, 4), np.uint8)
        sf = skia.Surface(buf, colorType=skia.kRGBA_8888_ColorType)
        for t in ks:
            p.at(sf.getCanvas(), t, d)
            yield buf[..., :3].copy()
    elif s["src"] == "photo":
        if s.get("reel") or s.get("flat") and not s.get("cel"):          # 10.8 clean drawings one after the other (toon.py)
            import toon
            p = toon.Flip(s, w, h, F.get("grade") or F["theme"], d)
        elif s.get("cel") or s.get("act") or s.get("life"):              # 10.6 a painting that lives (anim.py)
            import anim
            p = anim.Cel(s, w, h, F.get("grade") or F["theme"], d, twos=bool(F.get("anime")))
        else:
            p = Photo(s["file"], w, h, s.get("depth"), F.get("grade") or F["theme"], s.get("focus"))
        for t in ks:
            yield p.at(s.get("cam") or "push", t / d, s.get("by", 1.0), t)
    elif s["src"] == "own":
        yield from video(s, w, h, ks, F["theme"])
    else:
        import skia
        buf = np.zeros((h, w, 4), np.uint8)
        sf = skia.Surface(buf, colorType=skia.kRGBA_8888_ColorType)
        for t in ks:
            cv = sf.getCanvas()
            if s.get("open"):
                G.opener(cv, s["open"], t, d)
            else:
                G.page(cv, "", t + s.get("from", 0), d, s.get("seed", 1))
            yield buf[..., :3].copy()
    del Image


def video(s, w, h, ks, theme):
    """a piece of the person's own video, filling the page"""
    import numpy as np
    from media import ff
    r = subprocess.Popen([ff(), "-loglevel", "error", "-ss", f"{s.get('in', 0):.2f}", "-i", str(s["file"]), "-t", f"{max(ks) + .5:.2f}", "-an", "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    last, i = None, -1
    try:
        for t in ks:
            want = int(t * FPS + 1e-6)
            while i < want:
                b = r.stdout.read(w * h * 3)
                if len(b) < w * h * 3:
                    break
                last, i = np.frombuffer(b, np.uint8).reshape(h, w, 3), i + 1
            if last is None:
                raise RuntimeError("this video can't be read")
            yield last
    finally:
        r.kill()
        r.wait()


# ------------------------------------------------------------------ where everything stands
WEIGHT = {"opener": 0, "title": 1, "end": 1, "stat": 1, "chart": 1, "list": 1, "steps": 1, "quote": 1, "compare": 1, "headline": 1, "ticker": 1, "bug": 1, "text": 2, "lower": 3, "place": 3, "label": 3, "date": 3, "source": 4}


def _blocks(G, s) -> list:
    """what a sign covers once it stands there"""
    import skia
    r = skia.PictureRecorder()
    cv = r.beginRecording(skia.Rect.MakeWH(G.w, G.h))
    G.blocks = []
    G.sign(cv, s, s["t"] + min(s["d"] * .62, max(1.6, s["d"] - .5)))
    r.finishRecordingAsPicture()
    b, G.blocks = G.blocks, []
    if not b:
        return []
    return [(min(q[0] for q in b), min(q[1] for q in b), max(q[2] for q in b), max(q[3] for q in b))]


def _hit(a, b, gap=0.0) -> float:
    x, y = min(a[2], b[2]) - max(a[0], b[0]) + gap, min(a[3], b[3]) - max(a[1], b[1]) + gap
    return max(0, x) * max(0, y)


def settle(F, G) -> list:
    """No word stands on another one: the small signs and the captions move to where there is room. -> what could not be settled"""
    left, S = [], sorted(F["signs"], key=lambda s: (WEIGHT.get(s["k"], 2), s["t"]))
    done = [((q[0] * G.w, q[1] * G.h, q[2] * G.w, q[3] * G.h), {"t": a, "d": b - a, "k": "face"}) for a, b, q in F.get("faces") or []]      # 10.3 nobody's face is written over
    gap = 14 * G.u
    for s in S:
        b = _blocks(G, s)
        near = [q for q, o in done if o["t"] < s["t"] + s["d"] - .15 and s["t"] < o["t"] + o["d"] - .15]
        if b and near and s["k"] not in ("ticker", "bug", "headline") and any(_hit(b[0], q, gap) for q in near):
            was, best = s.get("at"), None
            for at in ("top", .24, .33, .42, "mid", .58, .66, .74, "low"):
                s["at"] = at
                c = _blocks(G, s)
                bad = sum(_hit(c[0], q, gap) for q in near) if c else 0
                if best is None or bad < best[0]:
                    best = (bad, at, c)
                if not bad:
                    break
            s["at"], b = best[1], best[2]
            if best[0] > 0:                                             # two big things at the same time: the later one waits, or the first one leaves earlier
                o = next((o for q, o in done if _hit(b[0], q, gap) and o["t"] < s["t"] + s["d"] and s["t"] < o["t"] + o["d"]), None)
                if o and o["k"] == "face":                               # a close-up fills the page: the place where it covers least
                    pass
                elif o and s["t"] > o["t"] + 1.4 and o["k"] not in ("ticker", "bug", "headline"):
                    o["d"] = s["t"] - o["t"]
                    s["at"] = was
                    b = _blocks(G, s)
                elif o and o["t"] + o["d"] < s["t"] + s["d"] - 1.4 and o["k"] not in ("ticker", "bug", "headline"):
                    end = s["t"] + s["d"]
                    s["t"] = o["t"] + o["d"]
                    s["d"], s["at"] = end - s["t"], was
                    b = _blocks(G, s)
                else:
                    left.append(f"{s['k']} «{str(s.get('v'))[:30]}» stands on {o['k'] if o else 'another sign'}")
            if was is None and s.get("at") is None:
                s.pop("at", None)
        done += [(q, s) for q in b]
    import skia
    base = F.get("base") or (.70 if G.tall else .80)
    spots = [base, base - .06, base + .06, .60, .54, .30, .22, .15, .46] if not F.get("base") else [base, base + .05, base - .06, base - .12, base - .19, base - .27, .14]      # in a film the line has its place: it doesn't jump about
    for g in F.get("caps") or []:
        t0, t1 = g["w"][0][0], g["w"][-1][1]
        near = [(q, .25 if o["k"] == "face" else 1) for q, o in done if o["t"] < t1 and t0 < o["t"] + o["d"] - .25]
        best = None
        for y in ([g["y"]] if g.get("fixed") else spots):
            r = skia.PictureRecorder()
            G.blocks = []
            G.caption(r.beginRecording(skia.Rect.MakeWH(G.w, G.h)), g["w"], t0 + .3, F.get("capstyle") or "", y * G.h)
            r.finishRecordingAsPicture()
            b, G.blocks = G.blocks, []
            bad = sum(_hit(b[-1], q, gap) * v for q, v in near) if b else 0
            words = sum(_hit(b[-1], q, gap) for q, v in near if v == 1) if b else 0
            bad += 1e9 if b and (b[-1][1] < G.h * .05 or b[-1][3] > G.h * .97) else 0
            if best is None or bad < best[0]:
                best = (bad, y, words)
            if not bad:
                break
        g["y"] = best[1]
        if best[2] > (G.w * G.h) * .002:
            g["off"] = True                                             # a page full of words that says it already
    # the line stays where it is while one talks, it doesn't jump at each word
    caps = [g for g in F.get("caps") or [] if not g.get("off")]
    for a, b in zip(caps, caps[1:]):
        if b["w"][0][0] - a["w"][-1][1] < .6 and a["y"] != b["y"] and not b.get("fixed"):
            near = [q for q, o in done if o["t"] < b["w"][-1][1] and b["w"][0][0] < o["t"] + o["d"] - .25]
            r = skia.PictureRecorder()
            G.blocks = []
            G.caption(r.beginRecording(skia.Rect.MakeWH(G.w, G.h)), b["w"], b["w"][0][0] + .3, F.get("capstyle") or "", a["y"] * G.h)
            r.finishRecordingAsPicture()
            q, G.blocks = G.blocks, []
            if q and not sum(_hit(q[-1], x, gap) for x in near):
                b["y"] = a["y"]
    return left


# ------------------------------------------------------------------ one moment of the film
def legible(F, G):
    """Words without a panel are measured against the very picture that is behind them; the picture gets darker (only there) until they can be read"""
    import numpy as np
    todo = [s for s in F["signs"] if (s["k"] in ("end", "text") or s["k"] == "title" and F["theme"] != "news") and not s.get("panel")]
    if not todo:
        return
    lum = lambda c: float(np.dot(np.where(np.asarray(c) / 255 <= .03928, np.asarray(c) / 255 / 12.92, ((np.asarray(c) / 255 + .055) / 1.055) ** 2.4), [.2126, .7152, .0722]))  # noqa: E731
    bare = {**F, "signs": [], "caps": []}
    pics = stills(bare, [s["t"] + min(s["d"] * .5, 2) for s in todo], .2)
    for s, im in zip(todo, pics):
        b = _blocks(G, s)
        if not b:
            continue
        x0, y0, x1, y1 = b[0][0] / G.w, b[0][1] / G.h, b[0][2] / G.w, b[0][3] / G.h
        a = np.asarray(im.convert("RGB")).astype(float)
        a = a[max(0, int(y0 * a.shape[0])):max(1, int(y1 * a.shape[0]) + 1), max(0, int(x0 * a.shape[1])):max(1, int(x1 * a.shape[1]) + 1)].reshape(-1, 3)
        if not len(a):
            continue
        ink, back = lum(CG.rgb(s.get("c") or G.ink)), a[np.argsort(a.sum(1))][int(len(a) * .85)]        # the bright part of what is behind
        deep = np.array(CG.rgb(G.deep), float)
        if not s.get("c") and F.get("letters") in ("giant", "thin", "hollow", "side", "scatter"):                          # a bright page or a bright sky: ink on paper, and no shade over the picture
            low, dark = a[np.argsort(a.sum(1))][int(len(a) * .15)], CG.between(G.deep, "#000000", .25)
            if (lum(low) + .05) / (lum(CG.rgb(dark)) + .05) > 4.6 and (lum(low) + .05) / (ink + .05) < 4:
                s["c"], s["hc"] = dark, next((c for c in (G.main, G.pop) if (lum(low) + .05) / (lum(CG.rgb(c)) + .05) > 2.6), dark)
                continue
        if ink < .2:                                                     # dark letters: they get a pale panel instead
            s["panel"] = "#ffffff"
            continue
        deep = a.mean(0) * .16                                           # the shade has the hue of the picture itself: it looks like light that falls away, not like a bar
        k = 0.0
        while k < .8 and (ink + .05) / (lum(back * (1 - k) + deep * k) + .05) < 3.4:
            k += .05
        s["dim_c"] = "#%02x%02x%02x" % tuple(int(CG.clamp(q, 0, 255)) for q in deep)
        s["dim"], s["at_box"] = round(k, 2), (x0, max(0, y0), x1, min(1, y1))


def _over(cv, F, G, t, what="all"):
    G.blocks = []
    for s in sorted(F["signs"], key=lambda s: -WEIGHT.get(s["k"], 2)):
        G.sign(cv, s, t)
    for g in F.get("caps") or []:
        if not g.get("off") and g["w"][0][0] <= t < g["w"][-1][1] + .02:
            G.caption(cv, g["w"], t, F.get("capstyle") or "", g["y"] * G.h)


def _rain(cv, G, t, k):
    """rain that is seen in any style: three depths of slanted strokes, the near ones longer and quicker"""
    r = random.Random(4)
    for z, n, long, quick, a in ((1.0, 60, .045, 1.5, .20), (1.7, 34, .075, 2.1, .28), (2.8, 12, .12, 2.9, .30)):
        p = G.paint("#eaf0ff", a * max(0, k))
        p.setStyle(G.sk.Paint.kStroke_Style)
        p.setStrokeWidth(1.7 * z * G.u)
        p.setStrokeCap(G.sk.Paint.kRound_Cap)
        for _ in range(n):
            y = (r.random() + t * quick * (.9 + .2 * r.random())) % 1.25 - .12
            x = r.random() * 1.25 - .05 - y * .10
            cv.drawLine(x * G.w, y * G.h, x * G.w - long * .12 * G.h, (y + long) * G.h, p)


def _motes(cv, G, t, k):
    """dust in the light, so that a painted picture breathes: near ones big and soft, far ones small"""
    r = random.Random(9)
    for i in range(34):
        z, x, y, s = r.random(), r.random(), r.random(), r.random()
        x = (x + math.sin(t * .3 + i) * .02 + t * .006 * (s - .5)) % 1
        y = (y - t * (.008 + .02 * z)) % 1.1 - .05
        p = G.paint("#fff3d6", max(0, k) * (.10 + .22 * (1 - z)) * (.6 + .4 * math.sin(t * (1 + s) + i * 2)))
        q = (2 + 9 * z * z) * G.u
        p.setMaskFilter(G.sk.MaskFilter.MakeBlur(G.sk.kNormal_BlurStyle, max(.6, q * .45)))
        cv.drawCircle(x * G.w, y * G.h, q, p)


def _drift(cv, G, t, k, kind):
    """10.3 what hangs in the air of a painted picture: snow, sparks of a fire, fireflies, leaves, thin fog. Near ones are big and soft"""
    r, sk = random.Random(5), G.sk
    if kind == "fog":
        for i in range(5):
            z, y = .5 + r.random(), .38 + .13 * i
            x = (r.random() + t * .012 * z * (1 if i % 2 else -1)) % 1.6 - .3
            q = (.34 + .18 * r.random()) * G.w
            p = sk.Paint()
            p.setShader(sk.GradientShader.MakeRadial((0, 0), q, [sk.Color(226, 232, 238, int(38 * max(0, k))), sk.Color(226, 232, 238, 0)]))
            cv.save()
            cv.translate(x * G.w, y * G.h)
            cv.scale(1.9, .55)
            cv.drawCircle(0, 0, q, p)
            cv.restore()
        return
    n = {"snow": 90, "sparks": 26, "fireflies": 22, "leaves": 16}.get(kind, 0)
    for i in range(n):
        z, x, y, s = r.random(), r.random(), r.random(), r.random()
        if kind == "snow":
            x, y = (x + math.sin(t * .7 + i) * .012 + t * .01) % 1.05, (y + t * (.05 + .10 * z)) % 1.1 - .05
            p, q = G.paint("#ffffff", max(0, k) * (.75 - .35 * z)), (2 + 8 * z * z) * G.u
        elif kind == "sparks":
            v = (y + t * (.10 + .12 * s)) % 1
            x, y = (.5 + (x - .5) * (.5 + .7 * v) + math.sin(t * 2 + i) * .012) % 1, 1.02 - v
            p, q = G.paint("#ffb45a", max(0, k) * (1 - v) ** 1.4 * .9), (1.4 + 2.6 * z) * G.u
        elif kind == "fireflies":
            x, y = (x + math.sin(t * .5 + i * 1.7) * .03) % 1, (y + math.cos(t * .37 + i) * .02) % 1
            p, q = G.paint("#f6f2a0", max(0, k) * max(0, math.sin(t * (.8 + s) + i * 2.1)) * .9), (2.4 + 3 * z) * G.u
        else:
            x, y = (x + t * .05 * (.6 + s) + math.sin(t * 1.3 + i) * .02) % 1.1 - .05, (y + t * (.05 + .06 * z)) % 1.1 - .05
            p, q = G.paint(("#b5622a", "#d79a3a", "#7d3f22")[i % 3], max(0, k) * .8), (5 + 11 * z) * G.u
            cv.save()
            cv.translate(x * G.w, y * G.h)
            cv.rotate(t * 70 * (s - .3) + i * 40)
            cv.scale(1, .3 + .6 * abs(math.sin(t * 2 + i)))
            p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, max(.5, z * z * 4 * G.u)))
            cv.drawOval(sk.Rect.MakeXYWH(-q, -q * .45, 2 * q, .9 * q), p)
            cv.restore()
            continue
        p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, max(.6, q * (.9 if kind == "fireflies" else .35))))
        cv.drawCircle(x * G.w, y * G.h, q, p)


def _finish(cv, F, G, t, dur):
    """over the pictures, under the signs: a shade where words stand, soft edges, in from black and out to black"""
    sk, w, h = G.sk, G.w, G.h
    for (a, b, _), x in zip(times(F), F["scenes"]):
        if x.get("rain") and a <= t < b:
            _rain(cv, G, t, min(1, (t - a) / .5, (b - t) / .4))
        elif x.get("air") and a <= t < b:
            j = 1 if F.get("painted") and x.get("tr") == "cut" else min(1, (t - a) / .5)
            k = min(j, 1 if F.get("painted") else (b - t) / .4)
            _motes(cv, G, t, k) if x["air"] in (True, "motes") else _drift(cv, G, t, k, x["air"])
        if x.get("glow") and a <= t < b:                                 # a flame never stands still, nor does its light
            v = .5 + .22 * math.sin(t * 9.1) + .16 * math.sin(t * 14.7 + 1) + .12 * math.sin(t * 23.3 + 2)
            q = G.paint("#ffb765", .02 + .07 * v)
            q.setBlendMode(sk.BlendMode.kSoftLight)
            cv.drawRect(sk.Rect.MakeWH(w, h), q)
    dark = 0.0
    for s in F["signs"]:                                                # words without a panel of their own ask for a calmer picture
        if s.get("hc"):                                                 # dark letters on a bright picture: it stays bright
            continue
        if s["t"] <= t < s["t"] + s["d"] and (s["k"] == "end" or s["k"] == "title" and F["theme"] != "news" or s["k"] == "text" and not s.get("panel")):
            v, o = CG.soft((t - s["t"]) / .4), CG.soft((s["t"] + s["d"] - t) / .4)
            if "dim" in s:                                              # only behind the words, and only as much as they need (legible)
                k, (_, y0, _, y1) = min(v, o) * s["dim"], s["at_box"]
                y0, y1, m = y0 * h, y1 * h, max(.13 * h, (y1 - y0) * h)
                c = [sk.Color(*CG.rgb(s["dim_c"]), int(255 * a)) for a in (0, k, k, 0)]
                q = sk.Paint()
                q.setShader(sk.GradientShader.MakeLinear([(0, y0 - m), (0, y1 + m)], c, [0, m / (y1 - y0 + 2 * m), 1 - m / (y1 - y0 + 2 * m), 1]))
                cv.drawRect(sk.Rect.MakeLTRB(0, y0 - m, w, y1 + m), q)
                dark = max(dark, min(v, o) * (.3 if s["k"] == "end" else .08))
                continue
            dark = max(dark, min(v, o) * (.62 if s["k"] == "end" else .40 if s["k"] == "title" else .26))
    if dark:
        cv.drawRect(sk.Rect.MakeWH(w, h), G.paint(G.deep, dark))
    if F["theme"] in ("docu", "clean") and not F.get("painted") and any(not g.get("off") for g in F.get("caps") or []) and not any(x.get("lay") for x in F["scenes"]):
        cv.drawRect(sk.Rect.MakeXYWH(0, h * .52, w, h * .48), G.grad("#000000", "#000000", 0, h * .52, 0, h, 0, .5))
    if F.get("painted"):                                                 # a little less light at the edges, a little calm under the line that is read
        p = sk.Paint()
        p.setShader(sk.GradientShader.MakeRadial((w / 2, h * .46), math.hypot(w, h) * .56, [sk.Color(0, 0, 0, 0), sk.Color(0, 0, 0, 0), sk.Color(0, 0, 0, 74)], [0, .58, 1]))
        cv.drawRect(sk.Rect.MakeWH(w, h), p)
        if any(not g.get("off") and g["w"][0][0] - .3 <= t < g["w"][-1][1] + .3 for g in F.get("caps") or []):
            cv.drawRect(sk.Rect.MakeXYWH(0, h * .62, w, h * .38), G.grad("#000000", "#000000", 0, h * .62, 0, h, 0, .42))
    elif F["theme"] in ("docu", "hype", "news") and not (F.get("page") and any(a <= t < b and x["src"] == "page" for (a, b, _), x in zip(times(F), F["scenes"]))):
        p = sk.Paint()
        p.setShader(sk.GradientShader.MakeRadial((w / 2, h / 2), math.hypot(w, h) * .56, [sk.Color(0, 0, 0, 0), sk.Color(0, 0, 0, 0), sk.Color(0, 0, 0, 105)], [0, .55, 1]))
        cv.drawRect(sk.Rect.MakeWH(w, h), p)
    k = max(1 - t / .25 if F["theme"] != "hype" and not F["scenes"][0].get("lay") else 0, 1 - (dur - t) / F.get("out", .5))
    if k > 0:
        cv.drawRect(sk.Rect.MakeWH(w, h), G.paint("#000000", CG.clamp(k)))


def gfx(F, scale=1.0):
    w, h = CG.RATIO[F["ratio"]]
    w, h = round(w * scale / 2) * 2, round(h * scale / 2) * 2
    G = CG.Gfx(w, h, F["theme"], F.get("pal", 0), F.get("lang", "ar"), F.get("cols"), F.get("five"))
    G.letter, G.paper = F.get("letters") or "", F.get("page") or ""
    return G


def stills(F, at, scale=.5) -> list:
    """the film at these moments, whole, without making it -> [PIL pictures]"""
    import numpy as np
    import skia
    from PIL import Image
    G, T, res = gfx(F, scale), times(F), []
    dur = T[-1][1]
    for t in at:
        t = CG.clamp(t, 0, dur - .02)
        on = [i for i, (a, b, _) in enumerate(T) if a <= t < b] or [len(T) - 1]
        ims = []
        for i in on[-2:]:
            a, b, _ = T[i]
            ims.append(skia.Image.fromarray(np.dstack([next(picture(F, F["scenes"][i], G.w, G.h, G, b - a, 1, [t - a])), np.full((G.h, G.w), 255, np.uint8)]), colorType=skia.kRGBA_8888_ColorType))
        buf = np.zeros((G.h, G.w, 4), np.uint8)
        cv = skia.Surface(buf, colorType=skia.kRGBA_8888_ColorType).getCanvas()
        if len(ims) > 1:
            i = on[-1]
            G.cut(cv, ims[0], ims[1], F["scenes"][i].get("tr", "fade"), (t - T[i][0]) / max(.01, T[i][2]))
        else:
            cv.drawImage(ims[0], 0, 0)
        _finish(cv, F, G, t, dur)
        _over(cv, F, G, t)
        res.append(Image.fromarray(buf[..., :3].copy()))
    return res


# ------------------------------------------------------------------ the whole film
def _enc(ff, out, w, h, fps, sound=None, crf=18, preset="veryfast", more=()):
    return subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba" if not more else "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "pipe:0", *(["-i", str(sound), "-c:a", "aac", "-b:a", "192k", "-shortest"] if sound else ["-an"]),
                             "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", str(out)],
                            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def slow(s) -> bool:
    """a scene that takes long: it is made once, before the film is put together"""
    return s["src"] == "draw" or s["src"] == "photo" and bool((s.get("fz") or {}).get("fx") or (s.get("fz") or {}).get("look"))


def shoot(F, folder, ff="ffmpeg", scale=1.0, workers=2, on=lambda k: None, only=None):
    """Each drawn scene is painted once into its own file (the slow part), two at a time; the others are made while the film is put together"""
    G, T, folder = gfx(F, scale), times(F), Path(folder)
    todo = [i for i, s in enumerate(F["scenes"]) if slow(s) and (only is None or i in only)]
    done, lock = [0], threading.Lock()
    total = sum(int((T[i][1] - T[i][0]) * F.get("fps", FPS)) for i in todo) or 1

    def tick():
        with lock:
            done[0] += 1
            if done[0] % 10 == 0:
                on(min(1, done[0] / total))

    def one(i):
        a, b, _ = T[i]
        n = int(round((b - a) * F.get("fps", FPS))) + 1
        f = folder / f"s{i}.mp4"
        p = _enc(ff, f, G.w, G.h, F.get("fps", FPS), crf=12, preset="ultrafast", more=("rgb",))
        s, d = F["scenes"][i], b - a
        if s["src"] == "photo":                                          # what happens to a photo is worked out by all the processors
            import fazat
            it = fazat.frames(s["file"], s.get("depth"), G.w, G.h, s["fz"], [k / n * d for k in range(n)], d, [G.main, G.pop, G.deep], folder, s.get("focus"), workers=max(1, workers),
                               say={"F": {k: F.get(k) for k in SHOWN}, "s": {"word": s["word"], "seed": s.get("seed", 1), "style": s.get("style", "")}} if s.get("word") else None)
        else:
            it = picture(F, s, G.w, G.h, G, d, n)
        at = 0
        try:
            for x in it:
                p.stdin.write(x.tobytes())
                at += 1
                tick()
        except RuntimeError as e:                                        # the helpers can't: the rest is made here, slower
            print("[director]", e, flush=True)
            for x in picture(F, s, G.w, G.h, G, d, n, at=[k / n * d for k in range(at, n)]):
                p.stdin.write(x.tobytes())
                tick()
        p.stdin.close()
        if p.wait():
            raise RuntimeError("scene: " + p.stderr.read()[-150:].decode(errors="replace"))
        F["scenes"][i]["made"] = str(f)
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, [i for i in todo if F["scenes"][i]["src"] == "draw"]))
    for i in todo:
        if F["scenes"][i]["src"] != "draw":
            one(i)


def _made(s, w, h, n, ff):
    import numpy as np
    r = subprocess.Popen([ff, "-loglevel", "error", "-i", s["made"], "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    last = None
    try:
        for _ in range(n):
            b = r.stdout.read(w * h * 3)
            last = np.frombuffer(b, np.uint8).reshape(h, w, 3) if len(b) == w * h * 3 else last
            yield last
    finally:
        r.kill()
        r.wait()


def render(F, out, sound=None, ff="ffmpeg", scale=1.0, on=lambda k: None, layer="") -> dict:
    """-> the film. layer: "" all of it; "pictures" without signs and captions; "signs" only them, see-through: twice as wide, the colours on the left, what is left of the video on the right (js/pip.js knows it)"""
    import numpy as np
    import skia
    G, T, fps = gfx(F, scale), times(F), F.get("fps", FPS)
    dur, w, h = T[-1][1], G.w, G.h
    N = int(round(dur * fps))
    G.clear = layer == "signs"
    p = _enc(ff, out, w * 2 if G.clear else w, h, fps, sound, crf=20 if any(x.get("lay") for x in F["scenes"]) else 18, more=("rgb",) if G.clear else ())
    gens = {}
    buf = np.zeros((h, w, 4), np.uint8)
    sf = skia.Surface(buf, colorType=skia.kRGBA_8888_ColorType)
    both = np.empty((h, w * 2, 3), np.uint8)
    pad = np.full((h, w, 1), 255, np.uint8)

    def now(i, t):
        if i not in gens:
            a, b, _ = T[i]
            s, n = F["scenes"][i], int(round((b - a) * fps)) + 2
            gens[i] = _made(s, w, h, n, ff) if s.get("made") else picture(F, s, w, h, G, b - a, n)
        return skia.Image.fromarray(np.concatenate([next(gens[i]), pad], 2), colorType=skia.kRGBA_8888_ColorType)
    try:
        for f in range(N):
            t, cv = f / fps, sf.getCanvas()
            if G.clear:
                cv.clear(skia.ColorTRANSPARENT)
                _over(cv, F, G, t)
                both[:, :w], both[:, w:] = buf[..., :3], 255 - buf[..., 3:4]
                p.stdin.write(both.tobytes())
            else:
                ids = [i for i, (a, b, _) in enumerate(T) if a - 1e-6 <= t < b - 1e-6] or [len(T) - 1]
                for i in [i for i in gens if i < ids[0]]:
                    gens.pop(i).close()
                ims = [now(i, t) for i in ids[-2:]]
                if len(ims) > 1:
                    i = ids[-1]
                    G.cut(cv, ims[0], ims[1], F["scenes"][i].get("tr", "fade"), (t - T[i][0]) / max(.01, T[i][2]))
                else:
                    cv.drawImage(ims[0], 0, 0)
                _finish(cv, F, G, t, dur)
                if layer != "pictures":
                    _over(cv, F, G, t)
                p.stdin.write(buf.tobytes())
            if f % 10 == 0:
                on(f / N)
        p.stdin.close()
        if p.wait():
            raise RuntimeError("film: " + p.stderr.read()[-200:].decode(errors="replace"))
    except BrokenPipeError as e:
        raise RuntimeError("film: " + p.stderr.read()[-200:].decode(errors="replace")) from e
    finally:
        for g in gens.values():
            g.close()
        if p.poll() is None:
            p.kill()
    return {"d": round(dur, 2), "w": w, "h": h, "n": N}


def probe(path, ff="ffmpeg") -> dict:
    """the finished file as it is: how long, how big, how loud -> what a person would get"""
    r = subprocess.run([ff, "-hide_banner", "-i", str(path), "-map", "0:v:0", "-f", "null", "-"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600).stderr
    import re
    d, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r), re.search(r"Video:.*?(\d{3,4})x(\d{3,4})", r)
    return {"d": int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else 0, "w": int(s[1]) if s else 0, "h": int(s[2]) if s else 0, "sound": "Audio:" in r, "size": Path(path).stat().st_size}


CHAT = 19 * 1000 * 1000              # what Telegram takes from an address


def small(path, ff="ffmpeg", most=CHAT) -> Path:
    """the same film for the chat: as it is when Telegram takes it, else a copy that fits"""
    path = Path(path)
    if path.stat().st_size <= most:
        return path
    out, d = path.with_name("chat.mp4"), max(1, probe(path, ff)["d"])
    for k in (.93, .75):
        v = int(most * 8 * k / d / 1000 - 135)
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(path), "-c:v", "libx264", "-preset", "fast", "-b:v", f"{v}k", "-maxrate", f"{int(v * 1.25)}k", "-bufsize", f"{v * 2}k", "-pix_fmt", "yuv420p", *(["-vf", "scale=-2:'if(gt(ih,iw),1280,720)'"] if v < 1700 else []),
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)], check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=900)
        if out.stat().st_size <= most:
            return out
    raise RuntimeError("too big for the chat")


def save(F, path):
    Path(path).write_text(json.dumps(F, ensure_ascii=False, default=lambda o: None), encoding="utf-8")
