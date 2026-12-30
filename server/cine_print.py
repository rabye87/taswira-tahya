"""Photos as a designer uses them: the thing is cut out of its picture, a word stands behind it, and the page has the colours of this film. 10.0
  P = Print(G, scene, w, h);  P.at(canvas, t, d)        one scene, any moment of it
  ways of a page: cut torn strips tile frame duo half mono real      a style (STYLES) is the family of pages that one film uses
The cut comes from the depth that the app's photos carry (library/deep): what is near is the thing, what is far is behind it. A photo without depth gets a page that needs none."""
import math
import random

from cine_gfx import back, between, clamp, light, mix, out, rgb, soft

STYLES = {"collage": ("cut", "torn", "tile", "frame"), "duotone": ("duo", "cut", "strips"), "halftone": ("half", "tile", "torn"), "mono": ("mono", "strips", "cut"), "pop": ("tile", "cut", "half"), "photo": ("real", "strips", "frame")}
NEEDS = {"cut": 1, "tile": 2}                                                  # these are nothing without a thing that was cut out


def pages(style, photos, n=0) -> list:
    """one page for each photo (2: a whole thing that can be cut out, 1: one that goes out of its photo, 0: nothing to cut), never the same one twice in a row"""
    fam, l = STYLES.get(style, STYLES["photo"]), []
    for i, cut in enumerate(photos):
        c = [x for x in fam if cut >= NEEDS.get(x, 0) and (not l or x != l[-1]) and (x != "tile" or 0 < i < len(photos) - 1 and "tile" not in l)] or [x for x in ("strips", "torn", "frame") if not l or x != l[-1]]
        least = min(l.count(x) for x in c)
        c = [x for x in c if l.count(x) == least]
        l.append(c[(n + i) % len(c)])
    return l


# ------------------------------------------------------------------ the thing in the picture
def cut_out(im, depth):
    """picture + depth -> (how much each point belongs to the thing 0..1, its box 0..1, which edges it touches) or None when nothing stands out"""
    import cv2
    import numpy as np
    if depth is None:
        return None
    a = np.asarray(im)
    d = np.asarray(depth, np.float32)
    d = cv2.resize(d, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)
    d = np.clip((d - d.min()) / max(1e-6, float(d.max() - d.min())), 0, 1)
    t, _ = cv2.threshold((d * 255).astype(np.uint8), 0, 255, cv2.THRESH_OTSU)
    m = (d * 255 > t).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
    if n < 2:
        return None
    big = st[1:, 4].max()
    m = np.isin(lab, [i for i in range(1, n) if st[i, 4] > big * .12]).astype(np.uint8)
    one = big / max(1, int(m.sum())) > .66                               # one thing, not a shelf of them
    n, lab, st, _ = cv2.connectedComponentsWithStats(1 - m, connectivity=4)
    m[np.isin(lab, [i for i in range(1, n) if st[i, 4] < m.size * .004])] = 1        # small holes belong to it
    share = float(m.mean())
    if not .06 < share < .72:
        return None
    e = 6 / 255
    near = np.clip((d - t / 255 + e) / (2 * e), 0, 1) * cv2.dilate(m, np.ones((5, 5), np.uint8))
    near = cv2.GaussianBlur(np.maximum(near, cv2.erode(m, np.ones((7, 7), np.uint8)).astype(np.float32)).astype(np.float32), (0, 0), 1.2)
    ys, xs = np.where(m)
    H, W = m.shape
    box = (xs.min() / W, ys.min() / H, (xs.max() + 1) / W, (ys.max() + 1) / H)
    k = max(3, W // 200)
    edge = "".join(c for c, q in (("l", m[:, :k].mean() > .06), ("r", m[:, -k:].mean() > .06), ("t", m[:k].mean() > .06), ("b", m[-k:].mean() > .06)) if q) + ("" if one and (m[int(H * .1):, int(W * .3):int(W * .7)].mean(0) > .06).mean() > .6 else "x")
    far = d * 255 <= t
    if not far.any():
        return None
    gap = float(d[m > 0].mean() - d[far].mean())                          # a floor that slowly comes nearer is not a thing
    return (near, box, edge, share) if gap > .22 and share < .62 else None


def whole(cut) -> int:
    return 0 if not cut or set(cut[2]) & {"t", "x"} else 2 if len(set(cut[2]) - {"b"}) == 0 and cut[3] < .45 else 1


def _lut(cols):
    import numpy as np
    n, l = len(cols) - 1, []
    for i in range(256):
        k = i / 255 * n
        j = min(n - 1, int(k))
        l.append([mix(a, b, k - j) for a, b in zip(rgb(cols[j]), rgb(cols[j + 1]))])
    return np.array(l, np.uint8)


def _lum(a):
    """light of the picture, stretched so that dull photos print well too"""
    import numpy as np
    g = a[..., :3].astype(np.float32) @ np.array([.3, .59, .11], np.float32)
    lo, hi = np.percentile(g[::4, ::4], (2, 98))
    return np.clip((g - lo) / max(30, hi - lo), 0, 1)


class Print:
    def __init__(self, G, s, w, h):
        import numpy as np
        self.G, self.s, self.w, self.h, self.sk, self.np = G, s, w, h, G.sk, np
        self.r = random.Random(int(s.get("seed", 1)) * 31 + 7)
        self.seed, self.k = int(s.get("seed", 1)), s.get("lay") or "real"
        self.word = s.get("word") or None
        im = s["file"]
        if not hasattr(im, "convert"):
            import io

            from PIL import Image
            im = Image.open(io.BytesIO(im) if isinstance(im, bytes) else im)
        self.im = im.convert("RGB")
        self.cut = cut_out(self.im, s.get("depth"))
        if self.k in NEEDS and whole(self.cut) < NEEDS[self.k]:
            self.k = "torn"
        deep, dim, main, pop, pale = G.deep, between(G.deep, G.main, .35), G.main, G.pop, G.pale if light(G.pale) > .6 else "#f6efe0"
        self.c = {"deep": deep, "dim": dim, "main": main, "pop": pop, "pale": pale}
        order = [main, pale, deep, pop] if light(main) > .2 else [pop, pale, main, deep]
        self.pages = [self.inks(order[(self.seed + i) % 4]) for i in (0, 2)]      # the page changes its colour at every cut, and once more in a long scene
        self.pg, self.ink, self.shape = self.pages[0]
        self.L = self.lines()
        getattr(self, "_set_" + self.k)()

    def inks(self, pg):
        rest = sorted((x for x in (self.c["deep"], self.c["main"], self.c["pop"], self.c["pale"]) if x != pg), key=lambda x: -abs(light(x) - light(pg)))
        far = lambda a, b: abs(light(a) - light(b))  # noqa: E731
        best = max(((ink, sh) for sh in rest for ink in (between(self.c["deep"], "#000000", .2), self.c["pale"]) if far(sh, pg) > .12), key=lambda x: min(far(x[0], pg), far(x[0], x[1])) + .25 * far(x[1], pg), default=(rest[0], rest[0]))
        return pg, best[0], best[1]      # the word is read on the page and on the form

    # ---------------- helpers
    def img(self, a):
        """RGB or RGBA (straight) -> a picture for the canvas"""
        np, sk = self.np, self.sk
        if a.shape[2] == 3:
            a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
        return sk.Image.fromarray(np.ascontiguousarray(a.astype(np.uint8)), colorType=sk.kRGBA_8888_ColorType, alphaType=sk.kUnpremul_AlphaType) if hasattr(sk.Image, "fromarray") else sk.Image(np.ascontiguousarray(a.astype(np.uint8)))

    def full(self, fy=.5):
        """the photo and its cut, over the whole page and a little more: room for the camera"""
        import cv2
        w, h, k = self.w, self.h, 1.0
        k = max(w / self.im.width, h / self.im.height)
        W, H = max(w, round(self.im.width * k)), max(h, round(self.im.height * k))
        fx = .5
        if self.cut:
            b = self.cut[1]
            fx = (b[0] + b[2]) / 2
        x, y = int(clamp(fx * W - w / 2, 0, W - w)), int(clamp(fy * H - h / 2, 0, H - h))
        from PIL import Image
        a = self.np.asarray(self.im.resize((W, H), Image.LANCZOS))[y:y + h, x:x + w]
        m = cv2.resize(self.cut[0], (W, H), interpolation=cv2.INTER_LINEAR)[y:y + h, x:x + w] if self.cut else None
        return a, m

    def thing(self, line=9):
        """the thing alone: its picture with a paper edge, its flat shadow, its size, the edges it touches"""
        import cv2
        np = self.np
        a, (m, b, edge, _) = np.asarray(self.im), self.cut
        H, W = m.shape
        p = 26
        x0, y0, x1, y1 = int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H)
        a, m = a[y0:y1, x0:x1], m[y0:y1, x0:x1]
        most = 1.25 * max(self.w, self.h * .62) / max(a.shape[0], a.shape[1])
        if most < 1:
            q = (max(1, int(a.shape[1] * most)), max(1, int(a.shape[0] * most)))
            a, m = cv2.resize(a, q, interpolation=cv2.INTER_AREA), cv2.resize(m, q, interpolation=cv2.INTER_AREA)
        a, m = cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_REPLICATE), cv2.copyMakeBorder(m, p, p, p, p, cv2.BORDER_CONSTANT)
        n = max(3, int(line * self.w / 1080 * 1.6)) | 1
        rim = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))), (0, 0), 1.1)
        c = np.array(rgb(self.c["pale"] if abs(light(self.pg) - light(self.c["pale"])) > .1 else "#ffffff"), np.float32)
        g = np.clip((a.astype(np.float32) - 128) * 1.08 + 132, 0, 255)
        o = g * m[..., None] + c * (1 - m[..., None])
        self.T = self.img(np.dstack([o, rim * 255]))
        dark = np.zeros((*rim.shape, 4), np.uint8)
        dark[..., :3], dark[..., 3] = rgb(between(self.c["deep"], "#000000", .3)), rim * 255
        self.S, self.tw, self.th, self.pad, self.edge = self.img(dark), a.shape[1], a.shape[0], p, edge
        self.mt = m

    def draw(self, cv, im, x, y, z=1.0, rot=0.0, a=1.0, flip=False):
        """im with its middle at x, y"""
        sk = self.sk
        cv.save()
        cv.translate(x, y)
        cv.rotate(rot)
        cv.scale(-z if flip else z, z)
        p = sk.Paint(AntiAlias=True, Alphaf=clamp(a))
        cv.drawImage(im, -im.width() / 2, -im.height() / 2, sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear) if z < .75 else sk.SamplingOptions(sk.FilterMode.kLinear), p)
        cv.restore()

    def lines(self):
        """the word of this moment: one to three lines, as wide as the page"""
        if not self.word:
            return None
        import re
        t = re.sub(r"[*\n]", " ", str(self.word.get("v") or "")).split()
        if not t:
            return None
        n = 1 if len(t) == 1 else 2 if len(t) < 5 else 3
        rows, k = [], math.ceil(len(t) / n)
        rows = [" ".join(t[i:i + k]) for i in range(0, len(t), k)]
        G, W = self.G, self.w * (.90 if self.G.tall else .62)
        self.how = m = G.letter if G.letter in ("thin", "hollow", "tape", "block", "stamp", "side", "typed", "scatter") else "giant"      # the lettering of this film, here too
        fat = {"thin": 500, "side": 700, "typed": 600}.get(m, 1000)
        W *= {"tape": .84, "typed": .80, "stamp": .80, "scatter": .94}.get(m, 1)
        L = [G.lay(x, (430 if len(rows) == 1 else 330) * G.u, fat, W * (.95 if float(self.s.get("d") or 0) > 3.1 else 1), 1, least=.16, lead=1.08) for x in rows]
        H = sum(x["h"] for x in L)
        most = self.h * (.34 if self.G.tall else .46)
        if H > most:
            L = [G.lay(x, q["px"] * most / H, fat, W, 1, least=.16, lead=1.08) for x, q in zip(rows, L)]
        return {"rows": L, "h": sum(x["h"] for x in L), "last": L[-1]["h"]}

    def say(self, cv, y, t, ink, hot=None, a=1.0):
        """the word, line after line; the last line in the other colour"""
        if not self.L:
            return
        G, n = self.G, len(self.L["rows"])
        for i, L in enumerate(self.L["rows"]):
            k = out((t - .12 - .10 * i) / .38)
            if k > 0:
                cv.save()
                how = self.seed % 3
                if how == 0:
                    cv.translate((1 - k) * self.w * (.7 if i % 2 else -.7), 0)
                elif how == 1:
                    cv.clipRect(self.sk.Rect.MakeXYWH(0, y - L["px"] * .25, self.w, L["h"] * 1.62))
                    cv.translate(0, (1 - k) * L["h"] * 1.7)
                else:
                    z = mix(1.6, 1, k)
                    cv.translate(self.w / 2, y + L["h"] / 2)
                    cv.scale(z, z)
                    cv.translate(-self.w / 2, -(y + L["h"] / 2))
                self.line(cv, L, y, hot if hot and i == n - 1 and n > 1 else ink, a * clamp(k * 1.6), i, n, t)
                cv.restore()
            y += L["h"]

    def line(self, cv, L, y, ink, a, i, n, t):
        """one line of the word, in the lettering of this film"""
        G, m, u, x = self.G, self.how, self.G.u, self.w / 2
        turn = {"tape": (-2.6, 2.0, -1.4)[i % 3], "scatter": (-5, 4, -3)[i % 3], "stamp": -5}.get(m, 0)
        if turn:
            cv.translate(x, y + L["h"] / 2)
            cv.rotate(turn)
            cv.translate(-x, -(y + L["h"] / 2))
        if m == "tape":
            c = [self.c["pop"], self.c["pale"], self.c["main"]][(i + self.seed) % 3]
            cv.drawRect(self.sk.Rect.MakeXYWH(x - L["w"] / 2 - 34 * u, y + L["px"] * .10, L["w"] + 68 * u, L["h"] * 1.12), G.paint(c, a))
            ink = "#101010" if light(c) > .42 else "#ffffff"
        if m == "typed":                                                 # a strip of paper out of a typewriter
            cv.drawRect(self.sk.Rect.MakeXYWH(x - L["w"] / 2 - 26 * u + 8 * u, y + L["px"] * .14 + 10 * u, L["w"] + 52 * u, L["h"] * 1.08), G.paint("#000000", .28 * a))
            cv.drawRect(self.sk.Rect.MakeXYWH(x - L["w"] / 2 - 26 * u, y + L["px"] * .14, L["w"] + 52 * u, L["h"] * 1.08), G.paint("#fdfbf4", a))
            ink = "#141414"
        if m == "stamp":
            p = G.paint(ink, a, Style=self.sk.Paint.kStroke_Style, StrokeWidth=11 * u)
            cv.drawRect(self.sk.Rect.MakeXYWH(x - L["w"] / 2 - 30 * u, y + L["px"] * .12, L["w"] + 60 * u, L["h"] * 1.12), p) if n == 1 else None
        if m == "block":
            c = self.c["main"] if abs(light(self.c["main"]) - light(ink)) > .3 else self.c["pop"] if abs(light(self.c["pop"]) - light(ink)) > .3 else between(ink, "#808080", .6)
            for q in range(5, 0, -1):
                G.words(cv, L, x + q * 3.4 * u, y + q * 3.4 * u, c, c, a=a)
        if m == "hollow" and i < n - 1:
            sk, row = self.sk, L["rows"][0]
            e = max(2, 12 * u)
            cv.saveLayer(None, None)
            for _, w, wx, _, _ in row[0]:
                q, base = x - row[1] / 2 + wx, y + L["px"] * .98
                big, ex, ey, _ = G.word(w, L["weight"], L["px"], e)
                im, ox, oy, _ = G.word(w, L["weight"], L["px"])
                cv.drawImage(big, q + ex, base + ey, sk.SamplingOptions(sk.FilterMode.kLinear), G.paint(ink, a))
                cv.drawImage(im, q + ox, base + oy, sk.SamplingOptions(sk.FilterMode.kLinear), sk.Paint(BlendMode=sk.BlendMode.kDstOut))
            cv.restore()
            return
        G.words(cv, L, x, y, ink, ink, a=a)

    def ground(self, cv, t, x, y):
        """the page behind the thing: its colour and one big form"""
        sk, W, H = self.sk, self.w, self.h
        cv.drawRect(sk.Rect.MakeWH(W, H), self.G.paint(self.pg))
        how, k = (self.seed + len(str(self.G.letter))) % 5, back(clamp(t / .5))
        c, R = self.shape, min(W, H * .62) * .46
        if how == 0:
            cv.drawCircle(x, y, R * k, self.G.paint(c))
        elif how == 1:
            for i in range(12):
                a = i / 12 * math.tau + t * .12
                p = sk.Path()
                p.moveTo(x, y)
                for q in (0, math.pi / 12):
                    p.lineTo(x + math.cos(a + q) * max(W, H), y + math.sin(a + q) * max(W, H))
                p.close()
                cv.drawPath(p, self.G.paint(c, .34))
            cv.drawCircle(x, y, R * .8 * k, self.G.paint(c))
        elif how == 2:
            g = 54 * self.G.u
            for i in range(int(H / g) + 2):
                for j in range(int(W / g) + 2):
                    z = clamp(1.15 - math.hypot(j * g - x, i * g - y) / (max(W, H) * .6)) * g * .46
                    if z > 1:
                        cv.drawCircle(j * g + (g / 2 if i % 2 else 0), i * g, z * k, self.G.paint(c, .8))
        elif how == 3:
            z = R * 2 * k
            cv.save()
            cv.translate(x, y)
            cv.rotate(-7 + t * 1.2)
            cv.drawRect(sk.Rect.MakeXYWH(-z / 2, -z * .62, z, z * 1.24), self.G.paint(c))
            cv.restore()
        else:
            g = 120 * self.G.u
            for i in range(-1, int(H / g) + 2):
                cv.drawRect(sk.Rect.MakeXYWH(0, i * g + (t * 26 * self.G.u) % (2 * g) - g if i % 2 else -9 * g, W, g), self.G.paint(c, .55))

    def marks(self, cv, x, y, t, c):
        """three quick strokes of a pen beside the thing"""
        q = clamp((t - .55) / .3)
        if q <= 0:
            return
        u, side = self.G.u, 1 if self.seed % 2 else -1
        p = self.G.paint(c, 1, Style=self.sk.Paint.kStroke_Style, StrokeWidth=13 * u)
        p.setStrokeCap(self.sk.Paint.kRound_Cap)
        for i, a in enumerate((-.35, 0, .35)):
            a = -math.pi / 2 + side * .75 + a
            r0, r1 = 26 * u, (26 + (78 if i == 1 else 58) * q) * u
            cv.drawLine(x + math.cos(a) * r0, y + math.sin(a) * r0, x + math.cos(a) * r1, y + math.sin(a) * r1, p)

    def grain(self, cv, t, a=.075):
        """the paper: the same small noise, moved four times a second (more would only make the file heavy)"""
        np, sk = self.np, self.sk
        if not hasattr(self, "_g"):
            n = np.random.default_rng(3).integers(0, 256, (256, 256), np.uint8)
            self._g = self.img(np.dstack([n, n, n, np.full_like(n, 255)])).makeShader(sk.TileMode.kRepeat, sk.TileMode.kRepeat)
        p = sk.Paint(Alphaf=a, BlendMode=sk.BlendMode.kOverlay)
        r = random.Random(int(t * 4))
        p.setShader(self._g)
        cv.save()
        x, y = r.random() * 256, r.random() * 256
        cv.translate(-x, -y)
        cv.drawRect(sk.Rect.MakeWH(self.w + 256, self.h + 256), p)
        cv.restore()

    def over(self, most):
        """how much of the last line the thing may stand on: less when it is wide at its top, for the word has to be read"""
        m = self.mt
        n = max(1, int(m.shape[0] * .16))
        wide = float((m[:n].max(0) > .5).mean()) * min(self.w * .84, self.tw * 2.4)
        return most * clamp(1.5 - 2.6 * wide / max(1, self.L["rows"][-1]["w"]), -.12, 1) if self.L else 0

    # ---------------- cut: the thing on a coloured page, the word behind it
    def _set_cut(self):
        self.thing()

    def _cut(self, cv, t, d):
        W, H, G, e = self.w, self.h, self.G, self.edge
        wy = H * (.09 if G.tall else .07)
        top = wy + (self.L["h"] - self.L["last"] * self.over(.30) if self.L else 0)
        room = H * (.95 if "b" not in e else 1.0) - top
        both = "l" in e and "r" in e
        tw, th = self.tw - 2 * self.pad, self.th - 2 * self.pad
        wide = W * (1.0 if both else .94 if "l" in e or "r" in e else .84)
        z = min(room / th, wide / tw)
        if both:
            z = max(z, W * 1.04 / tw)                                    # it went out of its photo on both sides: it goes out of the page too
        z = min(z, 2.4)
        hh, ww, edge = self.th * z, self.tw * z, (self.pad + 14) * z
        x = W / 2 if ("l" in e) == ("r" in e) else (ww / 2 - edge if "l" in e else W - ww / 2 + edge)
        y = max(H - hh / 2 + edge, top - self.pad * z + hh / 2) if "b" in e else top - self.pad * z + max(0, (room - th * z) * .45) + hh / 2
        k = back(clamp(t / .5))
        self.ground(cv, t, W / 2 if not self.L else x, min(y, H * .60))
        self.say(cv, wy, t, self.ink)
        by, rot = (1 - k) * H * .5, 0 if set(e) & set("lrb") else math.sin(t * 1.1 + self.seed) * 1.6 + (1 - k) * -14
        s = z * (1 + .035 * soft(t / max(.1, d)))
        if "b" in e:                                                     # it stands on the edge of the page and never leaves it
            y, by = y - hh * (s / z - 1) / 2 + 2, max(0, by)
        self.draw(cv, self.S, x + 20 * G.u, y + by + 24 * G.u, s, rot, .30)
        self.draw(cv, self.T, x, y + by, s, rot)
        if not e:
            self.marks(cv, x + (ww * .46 if self.seed % 2 else -ww * .46), y - hh * .40, t, self.ink)
        self.grain(cv, t)

    # ---------------- tile: the same thing six times, each on its own colour
    def _set_tile(self):
        self.thing()
        np, g = self.np, self._gray()
        c, m = self.c, self.mt
        rim = self.np.asarray(self.T.toarray(colorType=self.sk.kRGBA_8888_ColorType))[..., 3]
        self.V = [self.T]
        for a in ((c["deep"], c["main"], c["pale"]), (c["deep"], c["pop"], "#ffffff"), (c["dim"], c["pale"], "#ffffff")):
            o = _lut(a)[(g * 255).astype(np.uint8)].astype(np.float32) * m[..., None] + np.array(rgb(c["pale"]), np.float32) * (1 - m[..., None])
            self.V.append(self.img(np.dstack([o, rim])))

    def _gray(self):
        return _lum(self.np.asarray(self.T.toarray(colorType=self.sk.kRGBA_8888_ColorType)))

    def _tile(self, cv, t, d):
        W, H, sk = self.w, self.h, self.sk
        nx, ny = (2, 3) if self.G.tall else (4, 2)
        cw, ch, cols = W / nx, H / ny, [self.c["main"], self.c["pale"], self.c["pop"], self.c["deep"], self.c["pop"], self.c["main"]]
        cv.drawRect(sk.Rect.MakeWH(W, H), self.G.paint(self.c["deep"]))
        beat = int(max(0, t - .7) / .55)
        for i in range(nx * ny):
            x, y = i % nx, i // nx
            k = out((t - .07 * ((i * 5) % (nx * ny))) / .32)
            if k <= 0:
                continue
            c = cols[(i + self.seed + beat) % 6]
            cv.save()
            cv.clipRect(sk.Rect.MakeXYWH(x * cw, y * ch + (1 - k) * ch, cw + 1, ch + 1))
            cv.drawRect(sk.Rect.MakeXYWH(x * cw, y * ch, cw + 1, ch + 1), self.G.paint(c))
            v = self.V[(i + beat) % 4]
            z = min(cw * .86 / self.tw, ch * .80 / self.th) * (1.12 if (i + beat) % 4 == 0 else 1)
            cx, cy = (x + .5) * cw, (y + .5) * ch + (1 - k) * ch * .6
            self.draw(cv, self.S, cx + 10 * self.G.u, cy + 13 * self.G.u, z, 0, .28)
            self.draw(cv, v, cx, cy, z, math.sin(t * 1.6 + i) * 3, flip=bool((i + beat // 2) % 2))
            cv.restore()
        if self.L:                                                      # the word on a band of paper across the middle
            h = self.L["h"] * .62 + 110 * self.G.u
            k = out((t - .45) / .35)
            cv.save()
            cv.translate(W / 2, H * .5)
            cv.rotate(-4)
            cv.scale(k, 1)
            cv.drawRect(sk.Rect.MakeXYWH(-W * .62, -h / 2, W * 1.24, h), self.G.paint(self.c["pale"]))
            cv.scale(.62, .62)
            cv.translate(-W / 2, -self.L["h"] / 2)
            self.say(cv, 0, t - .4, between(self.c["deep"], "#000000", .2), self.c["main"] if light(self.c["main"]) < .6 else None)
            cv.restore()
        self.grain(cv, t)

    # ---------------- duo, mono, real: the whole photo in two inks, without colour but for the thing, or as it is; the camera goes through it
    def _set_duo(self):
        a, m = self.full(.55)
        c = self.c
        g = _lum(a)
        tone = [(c["deep"], c["main"], c["pale"]), (between(c["deep"], "#000000", .4), c["pop"], c["pale"]), (c["deep"], between(c["main"], c["pop"], .5), "#ffffff")][self.seed % 3]
        self.deepen(_lut(tone)[(g * 255).astype(self.np.uint8)], m)

    def _set_mono(self):
        np = self.np
        a, m = self.full(.55)
        g = _lum(a)
        g = np.clip((g - .5) * 1.2 + .47, 0, 1)
        o = _lut((between(self.c["deep"], "#000000", .7), between(self.c["dim"], "#777777", .8), "#f2f0ec"))[(g * 255).astype(np.uint8)]
        if m is not None and self.seed % 2:                              # every second time the thing keeps its colour
            o = (o * (1 - m[..., None]) + np.clip(a.astype(np.float32) * 1.08, 0, 255) * m[..., None]).astype(np.uint8)
        self.deepen(o, m)

    def _set_real(self):
        np = self.np
        a, m = self.full(.55)
        x = a.astype(np.float32) / 255
        x = np.clip((x - .5) * 1.10 + .49, 0, 1) ** np.array([.96, 1.0, 1.06], np.float32)
        self.deepen((x * 255).astype(np.uint8), m)

    def deepen(self, a, m, grown=False):
        self.m = m
        W, H = self.w, self.h
        self.behind = False
        y = H * .08
        np = self.np
        if self.L and m is not None:
            import cv2
            m = m if grown else cv2.warpAffine(m, np.float32([[1.25, 0, -.125 * W], [0, 1.25, -.14 * H]]), (W, H))      # where the camera will have brought it
            rows = np.where(m[:, int(W * .2):int(W * .8)].mean(1) > .10)[0]
            top = rows[0] if len(rows) else H
            half = max(x["w"] for x in self.L["rows"]) / 2
            hid = lambda y: float(m[int(max(0, y + self.L["h"] - self.L["last"] * .95)):int(y + self.L["h"] * .98), int(max(0, W / 2 - half)):int(W / 2 + half)].reshape(-1).mean())  # noqa: E731
            worst = lambda y: max(float(q.mean()) if q.size else 0.0 for q in np.array_split(m[int(max(0, y + self.L["h"] - self.L["last"] * .7)):int(y + self.L["h"] * .98), int(max(0, W / 2 - half)):int(W / 2 + half)], 18, axis=1))  # noqa: E731
            y = top - self.L["h"] + self.L["last"] * .42
            while (hid(y) > .12 or worst(y) > .15) and y > H * .07:                          # most of the word stays in sight
                y -= H * .008
            y = min(y, H * .40, H * (.64 if self.G.tall else .74) - self.L["h"])
            self.behind = y > H * .06 and hid(y) <= .14 and worst(y) <= .30
            if not self.behind:
                y = H * .07
        self.y = y
        if self.L:                                                      # the word needs a calm place: it is made darker or lighter there, whichever is nearer
            q = a[int(max(0, y)):int(y + self.L["h"]), int(W * .1):int(W * .9)]
            q = q[::4, ::4].astype(self.np.float32) @ self.np.array([.3, .59, .11], self.np.float32) / 255
            g = float(q.mean())
            lo, hi = (float(x) for x in self.np.percentile(self.np.array([b.mean() for r in self.np.array_split(q, 5) for b in self.np.array_split(r, 5, axis=1)]), (8, 92)))      # its darkest and its brightest corner
            need = clamp(1 - .40 / max(.05, hi) if g < .6 else (.62 - lo) / max(.05, 1 - lo), 0, .82)
            self.wc = self.c["pale"] if g < .6 else between(self.c["deep"], "#000000", .25)
            yy = (self.np.arange(H, dtype=self.np.float32) - y) / max(1, self.L["h"])
            k = self.np.clip(self.np.minimum((yy + .6) / .6, (1.5 - yy) / .5), 0, 1)[:, None, None] * max(need, .46 if .3 < g < .72 else .26)
            to = self.np.array(rgb(between(self.c["deep"], "#000000", .3) if g < .6 else "#ffffff"), self.np.float32)
            self.calm = k, to
            a = (a * (1 - k) + to * k).astype(self.np.uint8)
        self.A = self.img(a)
        self.F = self.img(self.np.dstack([a, m * 255])) if m is not None else None

    def layer(self, t):
        """only the word at t, see-through -> (its picture, from which row, to which row) for fazat.Deep"""
        np, sk = self.np, self.sk
        if getattr(self, "_buf", None) is None:
            self._buf = np.zeros((self.h, self.w, 4), np.uint8)
            self._sf = sk.Surface(self._buf, colorType=sk.kRGBA_8888_ColorType)
        cv = self._sf.getCanvas()
        cv.clear(sk.ColorTRANSPARENT)
        self.say(cv, self.y, t, self.wc)
        self._sf.flushAndSubmit()
        rows = np.where(self._buf[..., 3].any(1))[0]
        return (self._buf[rows[0]:rows[-1] + 1], int(rows[0]), int(rows[-1]) + 1) if len(rows) else None

    def walk(self, t, d, near=0.0):
        """the camera: what is near moves more than what is far"""
        k = soft(t / max(.1, d)) * .5 + clamp(t / max(.1, d)) * .5
        cam = self.s.get("cam") or "push"
        z, x, y = {"pull": (1.16 - .10 * k, 0, 0), "left": (1.12, .03 - .06 * k, 0), "right": (1.12, -.03 + .06 * k, 0), "rise": (1.12, 0, .03 - .06 * k), "orbit": (1.10 + .05 * k, .025 - .05 * k, 0)}.get(cam, (1.05 + .11 * k, 0, -.012 * k))
        return z + near * (z - 1) * .55, x * (1 + near * .9), y * (1 + near * .9)

    def deep(self, cv, t, d):
        W, H = self.w, self.h
        z, x, y = self.walk(t, d)
        self.draw(cv, self.A, W / 2 + x * W, H / 2 + y * H, z)
        if self.L and self.behind and self.F:
            self.say(cv, self.y, t, self.wc)
        if self.F:
            z, x, y = self.walk(t, d, 1.0)
            self.draw(cv, self.F, W / 2 + x * W, H / 2 + y * H, z)
        if self.L and not (self.behind and self.F):
            self.say(cv, self.y, t, self.wc)
        self.grain(cv, t, .09 if self.k != "real" else .04)
    _duo = _mono = _real = deep

    # ---------------- half: printed in dots on paper, the thing in its own colours
    def _set_half(self):
        np = self.np
        a, m = self.full(.55)
        g = _lum(a)
        H, W = g.shape
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        q = max(7, 17 * self.w / 1080) if self.G.tall else max(7, 17 * self.h / 1080)
        ang = math.radians(28 + 17 * (self.seed % 3))
        u, v = (xx * math.cos(ang) + yy * math.sin(ang)) * math.tau / q, (yy * math.cos(ang) - xx * math.sin(ang)) * math.tau / q
        k = np.clip(((np.cos(u) + np.cos(v)) / 4 + .5 - g * 1.02) * 5 + .5, 0, 1)[..., None]
        dark = self.seed % 2 == 0
        paper = np.array(rgb(self.c["pale"] if dark else self.c["main"] if light(self.c["main"]) > .3 else self.c["pop"]), np.float32)
        ink = np.array(rgb(self.c["main"] if dark and light(self.c["main"]) < .62 else self.c["deep"]), np.float32)
        o = paper * (1 - k) + ink * k
        if m is not None:
            o = o * (1 - m[..., None]) + np.clip((a.astype(np.float32) - 128) * 1.12 + 134, 0, 255) * m[..., None]
        self.deepen(o.astype(np.uint8), m)
    _half = deep

    # ---------------- strips: the photo comes in slats
    def _set_strips(self):
        (self._set_duo if self.s.get("style") == "duotone" else self._set_mono if self.s.get("style") == "mono" else self._set_real)()

    def _strips(self, cv, t, d):
        W, H, n = self.w, self.h, 5 if self.G.tall else 8
        if t > .95:
            return self.deep(cv, t, d)
        cv.drawRect(self.sk.Rect.MakeWH(W, H), self.G.paint(self.pg))
        z, x, y = self.walk(t, d)
        for i in range(n):
            k = out((t - .07 * i) / .5)
            cv.save()
            cv.clipRect(self.sk.Rect.MakeXYWH(i * W / n, 0, W / n + 1, H))
            cv.translate(0, (1 - k) * H * (1 if i % 2 else -1))
            self.draw(cv, self.A, W / 2 + x * W, H / 2 + y * H, z)
            cv.restore()
        if self.L:
            self.say(cv, self.y, t - .15, self.wc)
        self.grain(cv, t, .1)

    # ---------------- torn: a band of the photo between torn edges
    def _set_torn(self):
        self.band = (min(.5, .115 + self.L["h"] / self.h), .90) if self.L else (.16, .84)
        r, n = self.r, 26
        self.e = [[(r.random() - .5) * .022 for _ in range(n + 1)] for _ in range(4)]
        np = self.np
        a, _ = self.full(.55)
        self.mid = (self.cut[1][1] + self.cut[1][3]) / 2 if self.cut else .5      # the thing stands in the middle of the band
        if self.s.get("style") in ("halftone", "mono", "duotone"):
            a = _lut((self.c["deep"], self.c["main"] if light(self.c["main"]) < .75 else self.c["pop"], self.c["pale"]))[(_lum(a) * 255).astype(np.uint8)]
        self.A = self.img(a)

    def _torn(self, cv, t, d):
        W, H, sk = self.w, self.h, self.sk
        self.ground(cv, t, W * .5, H * .3)
        if self.L:
            self.say(cv, H * .075, t, self.ink)
        k = out(t / .5)
        y0, y1 = self.band

        def edge(a, b, grow):
            p, n = sk.Path(), len(a) - 1
            for i in range(n + 1):
                q = (-W * .06 + i / n * W * 1.12, (y0 - grow + a[i]) * H)
                p.lineTo(*q) if i else p.moveTo(*q)
            for i in range(n, -1, -1):
                p.lineTo(-W * .06 + i / n * W * 1.12, (y1 + grow + b[i]) * H)
            p.close()
            return p
        cv.save()
        cv.translate(W / 2 + (1 - k) * W * (1.2 if self.seed % 2 else -1.2), H / 2)
        cv.rotate(-3.2 if self.seed % 2 else 2.6)
        cv.translate(-W / 2, -H / 2)
        s = self.G.paint("#000000", .32)
        s.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 18 * self.G.u))
        cv.save()
        cv.translate(0, 14 * self.G.u)
        cv.drawPath(edge(self.e[2], self.e[3], .012), s)
        cv.restore()
        cv.drawPath(edge(self.e[2], self.e[3], .012), self.G.paint("#fbf8f0"))
        cv.clipPath(edge(self.e[0], self.e[1], 0), True)
        z, x, y = self.walk(t, d)
        z = max(z, 1.12)
        room = max(0, H * z / 2 - H * (y1 - y0 + .05) / 2)
        self.draw(cv, self.A, W / 2 + x * W * 1.6, H * (y0 + y1) / 2 + clamp((.5 - self.mid) * H * z, -room, room) + y * H * .3, z)
        cv.restore()
        self.grain(cv, t)

    # ---------------- frame: a print on the table, held by tape
    def _set_frame(self):
        self.mid = (self.cut[1][1] + self.cut[1][3]) / 2 if self.cut else .5
        a, _ = self.full(.5)
        self.A = self.img(a)

    def _frame(self, cv, t, d):
        W, H, sk, u = self.w, self.h, self.sk, self.G.u
        self.ground(cv, t, W * .5, H * .56)
        wy = H * .075
        self.say(cv, wy, t, self.ink)
        top = wy + (self.L["h"] - self.L["last"] * -.10 if self.L else H * .06)
        fh = min(H * .97 - top - 70 * u, W * .80 * 1.32 if self.G.tall else H)
        fw = fh / 1.32 if self.G.tall else fh * 1.3
        k = back(clamp(t / .45))
        cv.save()
        cv.translate(W / 2, top + fh / 2 + 30 * u)
        cv.rotate((-4.5 if self.seed % 2 else 3.8) + (1 - k) * 18 + math.sin(t * .9) * .5)
        cv.scale(mix(1.5, 1, k), mix(1.5, 1, k))
        s = self.G.paint("#000000", .35)
        s.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 26 * u))
        cv.drawRect(sk.Rect.MakeXYWH(-fw / 2 + 8 * u, -fh / 2 + 26 * u, fw, fh), s)
        cv.drawRect(sk.Rect.MakeXYWH(-fw / 2, -fh / 2, fw, fh), self.G.paint("#fcfaf4"))
        b = 26 * u
        cv.save()
        cv.clipRect(sk.Rect.MakeXYWH(-fw / 2 + b, -fh / 2 + b, fw - 2 * b, fh - b * 4.4))
        z, x, y = self.walk(t, d)
        q = max(fw / W, fh / H) * z
        room = max(0, H * q / 2 - (fh - b * 4.4) / 2)
        self.draw(cv, self.A, x * W, -b * 1.6 + clamp((.5 - self.mid) * H * q, -room, room), q)
        cv.restore()
        cv.rotate(-3)
        cv.drawRect(sk.Rect.MakeXYWH(-90 * u, -fh / 2 - 34 * u, 180 * u, 62 * u), self.G.paint(self.shape if self.shape != "#fcfaf4" else self.c["pop"], .82))
        cv.restore()
        self.grain(cv, t)

    def at(self, cv, t, d):
        at = d * .56                                                    # a long scene gets a second blow: nearer, and the page in another colour
        q = back(clamp((t - at) / .28)) if d > 3.1 and t > at else 0
        self.pg, self.ink, self.shape = self.pages[1 if q and self.k in ("cut", "torn", "frame") else 0]
        cv.save()
        if q:
            z = mix(1, 1.10, q)
            cv.translate(self.w / 2, self.h * .56)
            cv.scale(z, z)
            cv.translate(-self.w / 2, -self.h * .56)
        getattr(self, "_" + self.k)(cv, t, d)
        cv.restore()
