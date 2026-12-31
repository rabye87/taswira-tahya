"""🎛️ 10.0 The motion graphics of the director (makhrej.py): titles, name bars, headlines, a ticker, numbers that count, charts, lists, quotes, words that light up as they are
said, an opening and an end, moving pages, and the ways from one scene to the next. Painted with Skia on the picture itself, one moment at a time.

Nothing here is written by an AI: it only chooses what is shown, when, and the words. So nothing overlaps, every line fits its place and is read from the right side.
Letters: Cairo only. Five hands (THEMES); each film gets its colours from its own subject.

    G = Gfx(w, h, theme, cols, lang);  G.sign(canvas, sign, t)  ·  G.page(canvas, kind, t, d)  ·  G.cut(canvas, a, b, how, k)  ·  G.caption(canvas, words, t, style)
A sign: {"k": its kind, "t": from, "d": how long, "v": words, "sub", "n", "unit", "items", "at", "c", "size"}"""
import functools
import io
import math
import random
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAU = math.tau
clamp = lambda v, a=0.0, b=1.0: a if v < a else b if v > b else v  # noqa: E731
mix = lambda a, b, k: a + (b - a) * k  # noqa: E731
out = lambda k: 1 - (1 - clamp(k)) ** 4  # noqa: E731
soft = lambda k: (lambda q: q * q * (3 - 2 * q))(clamp(k))  # noqa: E731
back = lambda k: 1 + 2.2 * (clamp(k) - 1) ** 3 + 1.2 * (clamp(k) - 1) ** 2  # noqa: E731
inout = lambda k: (lambda q: 4 * q ** 3 if q < .5 else 1 - (2 - 2 * q) ** 3 / 2)(clamp(k))  # noqa: E731

# deep: the page and the panels; main: what is seen first; pop: the second colour; ink: letters on deep; pale: a light panel; dark: letters on pale
PALS = {"news": [("#07152e", "#e3122c", "#29b6f6", "#ffffff", "#f3f6fb", "#0b1a33"), ("#071f24", "#f2a900", "#19c2b0", "#ffffff", "#f4f7f4", "#0b2529"), ("#160b2e", "#ff3d71", "#7c8cff", "#ffffff", "#f6f3fb", "#1b0f33"), ("#0d1b12", "#19b35a", "#ffd34d", "#ffffff", "#f3f8f2", "#0f2416")],
        "docu": [("#14100c", "#e2b265", "#8fb7b0", "#fbf3e4", "#f4ead8", "#241b12"), ("#0c1418", "#d9c08a", "#6fa7bf", "#f5f1e8", "#efeade", "#142026"), ("#170d12", "#e0936a", "#b9a7d6", "#fbf0ea", "#f5e8e0", "#28161d")],
        "hype": [("#0c0c10", "#ffd400", "#ff3b5c", "#ffffff", "#ffd400", "#0c0c10"), ("#120725", "#ff4fd8", "#36e2ff", "#ffffff", "#36e2ff", "#120725"), ("#061a14", "#c6ff3d", "#ff7a29", "#ffffff", "#c6ff3d", "#061a14"), ("#1b0808", "#ff5a1f", "#ffe14d", "#ffffff", "#ffe14d", "#1b0808")],
        "story": [("#2b1f4b", "#ffb74d", "#ff8fa3", "#fffaf0", "#fff4df", "#3a2a5e"), ("#153a4a", "#ffd166", "#5fd3bc", "#fffdf5", "#fff6e0", "#17424f"), ("#4a1f33", "#ffcf6e", "#8ad0ff", "#fff8f0", "#ffefe0", "#55253c")],
        "clean": [("#0e1726", "#4f8cff", "#35d0a5", "#ffffff", "#ffffff", "#0e1726"), ("#10131a", "#8b7bff", "#ff9d5c", "#ffffff", "#ffffff", "#151824"), ("#0b1f1c", "#2fd6a3", "#ffc857", "#ffffff", "#ffffff", "#0d2622")]}
THEMES = tuple(PALS)
RATIO = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
SIGNS = "title headline lower ticker bug stat chart list quote compare steps place source text end label date".split()
CUTS = "cut fade whip zoom wipe slide flash iris blur stinger leak manga".split()
WORD = {"ar": {"news": "أخبار", "source": "المصدر", "follow": "تابعنا"}, "fr": {"news": "INFO", "source": "Source", "follow": "Abonnez-vous"}, "en": {"news": "NEWS", "source": "Source", "follow": "Follow us"}}


def rgb(c):
    c = str(c).lstrip("#")
    c = "".join(x * 2 for x in c) if len(c) == 3 else c
    try:
        return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except (ValueError, IndexError):
        return 136, 136, 136


def light(c) -> float:
    r, g, b = rgb(c)
    return (r * .3 + g * .59 + b * .11) / 255


def between(a, b, k):
    a, b = rgb(a), rgb(b)
    return "#%02x%02x%02x" % tuple(round(mix(x, y, k)) for x, y in zip(a, b))


def arabic(t) -> bool:
    return bool(re.search(r"[؀-ۿ]", t or ""))


class Gfx:
    def __init__(self, w, h, theme="clean", pal=0, lang="ar", cols=None, five=None):
        import numpy as np
        import skia
        from PIL import Image, ImageDraw, ImageFont
        self.np, self.sk, self.I, self.D, self.F = np, skia, Image, ImageDraw, ImageFont
        self.w, self.h, self.theme, self.lang = w, h, theme if theme in PALS else "clean", lang if lang in WORD else "en"
        self.u, self.tall = min(w, h) / 1080, h > w * 1.1
        p = list(PALS[self.theme][pal % len(PALS[self.theme])])
        if cols:                                                        # the colours that the order names lead; the letters stay readable
            c = [x for x in cols if re.fullmatch(r"#[0-9a-fA-F]{6}", str(x))]
            if c:
                p[1] = max(c, key=lambda x: abs(light(x) - light(p[0])))
                rest = [x for x in c if x != p[1]]
                if rest:
                    p[2] = rest[0]
                    d = min(c, key=light)
                    if light(d) >= .22 or light(d) >= .10 and self.theme == "story":      # none of them is dark: the page is the darkest one's own shadow
                        d = between(d, "#000000", .62)
                    p[0], p[5] = d, d
                    if self.theme == "story":                            # its cards are pale: the big thing on them has to be seen, the page behind is warm
                        l = sorted(c, key=light)
                        p[1], p[2] = l[0], max(l[1:], key=lambda x: max(rgb(x)) - min(rgb(x)))
                        p[4] = l[-1] if light(l[-1]) > .7 else p[4]
        if five and len(five) == 5:                                     # a palette of its own, from the night to the paper (makhrej_idea.py)
            p = [five[0], five[2], five[3], five[4], five[4], five[0]]
        self.deep, self.main, self.pop, self.ink, self.pale, self.dark = p
        self.face = (HERE / "Cairo.ttf").read_bytes()
        self.fonts, self.glyph, self.keep = {}, {}, {}
        self.clear = False                                              # True: nothing is under it (its own layer in the montage)
        self.letter = self.paper = ""                                   # the lettering and the pages of this film (cine_letters.py)
        self.blocks = []                                                # what this moment covers: (x0, y0, x1, y1), for the check

    # ---------------------------------------------------------------- letters
    def font(self, weight, px):
        k = (int(clamp(round(weight / 100) * 100, 200, 1000)), int(max(6, round(px))))
        if k not in self.fonts:
            f = self.F.truetype(io.BytesIO(self.face), k[1], layout_engine=self.F.Layout.RAQM)
            f.set_variation_by_axes([0, k[0]] if b"lant" in bytes(str(f.get_variation_axes()[0]["name"]), "utf8") else [k[0], 0])
            self.fonts[k] = f
        return self.fonts[k]

    def word(self, s, weight, px, line=0):
        k = (s, int(weight), int(round(px)), int(round(line)))
        if k not in self.glyph:
            if len(self.glyph) > 900:
                self.glyph.clear()
            f = self.font(weight, px)
            way = {"direction": "rtl" if arabic(s) else "ltr"}
            b = f.getbbox(s, anchor="ls", stroke_width=k[3], **way)
            im = self.I.new("L", (max(1, math.ceil(b[2] - b[0]) + 4), max(1, math.ceil(b[3] - b[1]) + 4)))
            self.D.Draw(im).text((2 - b[0], 2 - b[1]), s, 255, font=f, anchor="ls", stroke_width=k[3], **way)
            a = self.np.ascontiguousarray(self.np.asarray(im))
            self.glyph[k] = (self.sk.Image.fromarray(a, colorType=self.sk.ColorType.kAlpha_8_ColorType), b[0] - 2, b[1] - 2, f.getlength(s, **way))
        return self.glyph[k]

    def lay(self, text, px, weight=800, most=None, lines=2, least=.45, gap=.27, lead=1.32) -> dict:
        """the words in their lines, each with its place, from left to right as they are seen; smaller until all of it fits"""
        key = ("lay", text, round(px), weight, round(most or 0), lines)
        if key in self.keep:
            return self.keep[key]
        from captions import visual
        most = most or self.w * .86
        raw = re.sub(r"\s+", " ", str(text)).strip()
        toks, on = [], False
        for w in raw.split(" "):
            a = w.startswith("*")
            on = on or a
            c = w.replace("*", "")
            if c:
                toks.append((c, on))
            if w.rstrip(".,!?؟،:؛»").endswith("*") and (not a or len(w.replace("*", "")) > 0):
                on = False
        toks = toks or [(" ", False)]
        size = px
        while True:
            sp, ws = size * gap, [self.word(w, weight, size)[3] for w, _ in toks]
            rows, row, wide = [], [], 0
            for i, x in enumerate(ws):
                if row and wide + sp + x > most:
                    rows.append(row)
                    row, wide = [], 0
                wide += (sp if row else 0) + x
                row.append(i)
            rows.append(row)
            if (len(rows) <= lines and max(ws) <= most) or size < px * least:
                break
            size *= .94
        if len(rows) == 2 and len(toks) > 3:                            # two lines of the same width read better than a long one and a word
            tot = lambda r: sum(ws[i] for i in r) + sp * (len(r) - 1)  # noqa: E731
            best = min(range(1, len(toks)), key=lambda c: max(tot(range(c)), tot(range(c, len(toks)))) + (0 if tot(range(c)) >= tot(range(c, len(toks))) else sp))
            rows = [list(range(best)), list(range(best, len(toks)))]
        res = []
        for r in rows:
            tw, x, l = sum(ws[i] for i in r) + sp * (len(r) - 1), 0, []
            for j in visual([toks[i][0] for i in r]):
                i = r[j]
                l.append((i, toks[i][0], x, ws[i], toks[i][1]))
                x += ws[i] + sp
            res.append((l, tw))
        self.keep[key] = {"rows": res, "px": size, "w": max(q[1] for q in res), "h": size * lead * len(res), "lead": size * lead, "weight": weight, "n": len(toks)}
        return self.keep[key]

    def words(self, cv, L, x, y, col, hot=None, align="c", a=1.0, how=None, shade=0.0, stroke=None, v=9.0, step=.07, grow=1.0, hit=None):
        """L at x (c: its middle, r: its right end, l: its left), y = the top of the first line. how: rise fade pop slide mask; hit: the number of the word that is lit now"""
        sk, S = self.sk, L["px"]
        for n, (row, tw) in enumerate(L["rows"]):
            x0 = x - tw / 2 if align == "c" else x - tw if align == "r" else x
            base = y + L["lead"] * n + S * .98
            for i, w, wx, ww, st in row:
                k = 1.0 if how is None else out((v - i * step) / .55)
                if k <= 0:
                    continue
                dy, s, al = 0, grow, a
                if how == "rise":
                    dy, al = (1 - k) * S * .55, a * clamp(k * 1.4)
                elif how == "pop":
                    s, al = grow * max(.01, back((v - i * step) / .42)), a * clamp(k * 3)
                elif how == "fade":
                    al = a * k
                im, ox, oy, _ = self.word(w, L["weight"], S)
                c = (hot or self.main) if st or hit == i else col
                px, py = x0 + wx, base + dy
                cv.save()
                if how == "mask":                                       # each line comes up from behind an edge
                    cv.clipRect(sk.Rect.MakeXYWH(x0 - S, base - S * 1.05, tw + 2 * S, S * 1.45))
                    py = base + (1 - k) * S * 1.3
                if s != 1:
                    cv.translate(px + ww / 2, py - S * .3)
                    cv.scale(s, s)
                    cv.translate(-(px + ww / 2), -(py - S * .3))
                if stroke:
                    e, ex, ey, _ = self.word(w, L["weight"], S, stroke[1])
                    cv.drawImage(e, px + ex, py + ey, sk.SamplingOptions(sk.FilterMode.kLinear), self.paint(stroke[0], al))
                if shade and light(c) > .3:
                    q = self.paint("#000000", al * shade)
                    q.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, max(1, S * .09)))
                    cv.drawImage(im, px + ox, py + oy + S * .05, sk.SamplingOptions(sk.FilterMode.kLinear), q)
                cv.drawImage(im, px + ox, py + oy, sk.SamplingOptions(sk.FilterMode.kLinear), self.paint(c, al))
                cv.restore()

    # ---------------------------------------------------------------- forms
    def paint(self, c, a=1.0, **k):
        r, g, b = rgb(c)
        return self.sk.Paint(Color=self.sk.Color(r, g, b, int(255 * clamp(a))), AntiAlias=True, **k)

    def grad(self, a, b, x0, y0, x1, y1, al=1.0, bl=None):
        sk, one = self.sk, lambda c, q: self.sk.Color(*rgb(c), int(255 * clamp(q)))  # noqa: E731
        p = sk.Paint(AntiAlias=True)
        p.setShader(sk.GradientShader.MakeLinear([(x0, y0), (x1, y1)], [one(a, al), one(b, al if bl is None else bl)]))
        return p

    def halo(self, x, y, r, c, al):
        sk = self.sk
        p = sk.Paint(AntiAlias=True)
        p.setShader(sk.GradientShader.MakeRadial((x, y), max(1, r), [sk.Color(*rgb(c), int(255 * clamp(al))), sk.Color(*rgb(c), 0)]))
        return p

    def box(self, cv, x, y, w, h, c, a=1.0, r=0.0, shadow=0.0, glass=False, line=None, count=True):
        sk = self.sk
        if w <= 0 or h <= 0:
            return
        q = sk.RRect.MakeRectXY(sk.Rect.MakeXYWH(x, y, w, h), r, r)
        if shadow:
            p = self.paint("#000000", shadow * a)
            p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, 22 * self.u))
            cv.save()
            cv.translate(0, 12 * self.u)
            cv.drawRRect(q, p)
            cv.restore()
        if glass and not self.clear:                                    # what is behind is seen through it, out of focus
            cv.save()
            cv.clipRRect(q, True)
            area, no, haze = sk.Rect.MakeXYWH(x, y, w, h), sk.Paint(), sk.ImageFilters.Blur(16 * self.u, 16 * self.u, sk.TileMode.kClamp)
            rec = sk.Canvas.SaveLayerRec(area, no, haze, 0)              # it only points at these: they have to live as long as it does
            cv.saveLayer(rec)
            cv.restore()
            cv.restore()
        elif glass:
            a = min(1, a * 1.25)
        cv.drawRRect(q, self.paint(c, a) if isinstance(c, str) else c)
        if line:
            cv.drawRRect(q, self.paint(line[0], line[1] * a, Style=sk.Paint.kStroke_Style, StrokeWidth=line[2] * self.u))
        if count and a > .3:
            self.blocks.append((x, y, x + w, y + h))

    def slant(self, cv, x, y, w, h, c, a=1.0, by=.35):
        if w <= 0:
            return
        s, p = h * by, self.sk.Path()
        p.moveTo(x + s, y)
        p.lineTo(x + w + s, y)
        p.lineTo(x + w, y + h)
        p.lineTo(x, y + h)
        p.close()
        cv.drawPath(p, self.paint(c, a) if isinstance(c, str) else c)

    def place(self, s, h, base="low") -> float:
        """the top of a sign that is h high: high, in the middle, low; never under what a phone app covers"""
        at = s.get("at") or base
        if isinstance(at, (int, float)):
            return clamp(at * self.h - h / 2, self.h * .06, self.h * .94 - h)
        lo, hi = (.80, .11) if self.tall else (.90, .10)
        return self.h * lo - h if at == "low" else self.h * hi if at == "top" else self.h * (.5 if at == "mid" else .3) - h / 2

    # ---------------------------------------------------------------- the signs
    def sign(self, cv, s, t):
        v, d = t - s["t"], s["d"]
        if v < 0 or v >= d:
            return
        f = getattr(self, "s_" + s["k"], None)
        if not f:
            return
        if self.letter:
            import cine_letters
            plain = f
            f = lambda cv, s, v, d: cine_letters.draw(self, cv, s, v, d) or plain(cv, s, v, d)  # noqa: E731
        off = s.get("stay") or clamp((d - v) / .3)
        cv.save()
        try:
            if off is not True and off < 1:
                cv.saveLayer(None, self.paint("#000000", soft(off)))
                f(cv, s, v, d)
                cv.restore()
            else:
                f(cv, s, v, d)
        finally:
            cv.restore()

    def s_title(self, cv, s, v, d):
        u, W, T = self.u, self.w, self.theme
        big = {"hype": 178, "news": 122, "docu": 118, "story": 138, "clean": 126}[T] * (1 if self.tall else 1.05) * s.get("size", 1)
        L = self.lay(s["v"], big * u, 1000 if T == "hype" else 900 if T != "docu" else 700, W * (.86 if self.tall else .74), 3, lead=1.24)
        S = s.get("sub") and self.lay(s["sub"], 46 * u, 500, W * .8, 2)
        K = s.get("kick") and self.lay(s["kick"], 40 * u, 800, W * .7, 1)
        h = L["h"] + (S["h"] + 26 * u if S else 0) + (K["h"] + 34 * u if K else 0)
        y = self.place(s, h, "mid")
        c = self.w / 2
        if T == "news":
            m = 60 * u
            x0, wide = m, W - 2 * m
            if not self.tall:
                wide = max(L["w"], S["w"] if S else 0) + 130 * u
                x0 = c - wide / 2
            k = out(v / .55)
            self.box(cv, x0 + wide * (1 - k), y - 34 * u, wide * k, h + 74 * u, self.deep, .86, 6 * u, .4, glass=True)
            self.box(cv, x0 + wide - 12 * u, y - 34 * u, 12 * u, (h + 74 * u) * out((v - .15) / .5), self.main, 1, 0, count=False)
            q = y
            if K:
                kw = K["w"] + 44 * u
                self.box(cv, x0 + wide - 44 * u - kw * out((v - .25) / .4), q, kw * out((v - .25) / .4), K["h"], self.main, 1, 4 * u, count=False)
                if v > .4:
                    self.words(cv, K, x0 + wide - 66 * u, q - 2 * u, "#ffffff", align="r", how="fade", v=v - .4, step=.02)
                q += K["h"] + 34 * u
            al = "r" if arabic(s["v"]) else "l"
            ax = x0 + wide - 44 * u if al == "r" else x0 + 40 * u
            self.words(cv, L, ax, q, self.ink, self.pop, al, how="mask", v=v - .3, step=.045)
            if S:
                self.words(cv, S, ax, q + L["h"] + 20 * u, between(self.ink, self.deep, .2), align=al, how="fade", v=v - .75, step=.03)
            return
        if T == "hype":
            q = y + (K["h"] + 34 * u if K else 0)
            if K:
                k = back((v - .05) / .4)
                self.slant(cv, c - (K["w"] / 2 + 34 * u) * k, y, (K["w"] + 50 * u) * k, K["h"], self.pop)
                self.words(cv, K, c + 6 * u, y - 2 * u, self.dark if light(self.pop) > .55 else "#ffffff", how="pop", v=v - .15)
            self.words(cv, L, c, q, self.ink, self.main, how="pop", v=v - .1, step=.1, shade=.6, grow=1 + .02 * v / max(1, d))
            if S:
                self.box(cv, c - S["w"] / 2 - 30 * u, q + L["h"] + 18 * u, (S["w"] + 60 * u) * out((v - .55) / .4), S["h"] + 14 * u, self.main, 1, 0, count=False)
                self.words(cv, S, c, q + L["h"] + 20 * u, self.dark if light(self.main) > .5 else "#ffffff", how="fade", v=v - .7)
            self.blocks.append((c - L["w"] / 2, q, c + L["w"] / 2, q + h))
            return
        q = y
        if K:
            self.words(cv, K, c, q, self.main, how="fade", v=v, step=.05, shade=.5)
            q += K["h"]
            z = 150 * u * out((v - .1) / .8)
            cv.drawRect(self.sk.Rect.MakeXYWH(c - z / 2, q + 10 * u, z, 3 * u), self.paint(self.main))
            q += 34 * u
        how = {"docu": "fade", "story": "pop", "clean": "rise"}[T]
        self.words(cv, L, c, q, self.ink, self.main, how=how, v=v - .15, step=.12 if T == "docu" else .07, shade=.65, grow=1 + (.035 * v / max(1, d) if T == "docu" else 0))
        if S:
            self.words(cv, S, c, q + L["h"] + 18 * u, between(self.ink, self.main, .22), how="fade", v=v - .8, step=.03, shade=.6)
        if T == "docu" and not K:
            z = 170 * u * out((v - .5) / .9)
            cv.drawRect(self.sk.Rect.MakeXYWH(c - z / 2, y - 26 * u, z, 3 * u), self.paint(self.main))
        self.blocks.append((c - L["w"] / 2, y, c + L["w"] / 2, y + h))

    def _bar(self):
        """where the headline of a news page stands: (x, y of its bottom, width)"""
        u = self.u
        return (44 * u, self.h * .845, self.w - 88 * u) if self.tall else (70 * u, self.h * .905, self.w - 140 * u)

    def s_headline(self, cv, s, v, d):
        """the news line: a small tag, a pale panel, the words in two lines at most"""
        u, (x, bot, wide) = self.u, self._bar()
        L = self.lay(s["v"], (54 if self.tall else 50) * u, 800, wide - 76 * u, 2, lead=1.34)
        tag = s.get("tag") or WORD[self.lang]["news"]
        K, h = self.lay(tag, 34 * u, 900, wide * .6, 1), L["h"] + 34 * u
        y, k, rt = bot - h, out(v / .5), arabic(s["v"])
        self.box(cv, x + (wide * (1 - k) if rt else 0), y, wide * k, h, self.pale, .97, 0, .35)
        kw, kh = K["w"] + 48 * u, 56 * u
        kx = x + wide - kw if rt else x
        o = out((v - .18) / .4)
        cv.save()
        cv.clipRect(self.sk.Rect.MakeXYWH(kx, y - kh, kw, kh))
        self.box(cv, kx, y - kh * o, kw, kh, self.main, 1, 0)
        self.words(cv, K, kx + kw / 2, y - kh * o + (kh - K["h"]) / 2 - 1 * u, "#ffffff" if light(self.main) < .62 else self.dark)
        cv.restore()
        z = 10 * u
        self.box(cv, x + wide - z if rt else x, y, z, h * out((v - .1) / .5), self.main, 1, 0, count=False)
        self.words(cv, L, x + wide - 40 * u if rt else x + 40 * u, y + 13 * u, self.dark, self.main, "r" if rt else "l", how="mask", v=v - .25, step=.03)

    def s_ticker(self, cv, s, v, d):
        """the line that never stops. Arabic runs to the right, as it is read"""
        u, (x, bot, wide) = self.u, self._bar()
        h = (54 if self.tall else 52) * u
        y = bot + (h + 4 * u) * (1 - 1) + 6 * u
        o = out(v / .5)
        x, wide = 0, self.w
        cv.save()
        cv.translate(0, (1 - o) * h * 1.6)
        self.box(cv, x, y, wide, h, self.deep, .95)
        cv.drawRect(self.sk.Rect.MakeXYWH(0, y, wide, 3 * u), self.paint(self.main))
        key = ("tick", tuple(s["items"]))
        if key not in self.keep:
            px, l, at = 31 * u, [], 0
            from captions import visual
            for t in s["items"]:
                ws = t.split()
                order = [ws[i] for i in visual(ws)]
                for w in order:
                    g = self.word(w, 600, px)
                    l.append((g, at))
                    at += g[3] + px * .28
                at += 70 * u
                l.append((None, at - 38 * u))
            self.keep[key] = (l, at)
        l, tot = self.keep[key]
        rt = arabic(s["items"][0])
        go, sp = (v * 95 * u) % tot, self.sk.SamplingOptions(self.sk.FilterMode.kLinear)
        start = (go - tot) if rt else -go
        if rt and False:
            start = 0
        while start < self.w:
            for g, at in l:
                px = start + at
                if -600 * u < px < self.w + 20 * u:
                    if g is None:
                        cv.save()
                        cv.translate(px, y + h * .52)
                        cv.rotate(45)
                        cv.drawRect(self.sk.Rect.MakeXYWH(-6 * u, -6 * u, 12 * u, 12 * u), self.paint(self.main))
                        cv.restore()
                    else:
                        cv.drawImage(g[0], px + g[1], y + h * .70 + g[2], sp, self.paint("#ffffff"))
            start += tot
        cv.restore()

    def s_bug(self, cv, s, v, d):
        """the name of the show in its corner, with what goes under it (a date, a place)"""
        u = self.u
        K = self.lay(s["v"], 38 * u, 1000, self.w * .5, 1)
        S = s.get("sub") and self.lay(s["sub"], 25 * u, 600, self.w * .4, 1)
        h, wide = 62 * u, max(K["w"] + 46 * u, S["w"] + 36 * u if S else 0)
        x, y = self.w - wide - 44 * u, self.h * (.052 if self.tall else .06)
        o = out((v - .1) / .5)
        cv.save()
        cv.clipRect(self.sk.Rect.MakeXYWH(x, y, wide, h + (44 * u if S else 0)))
        self.box(cv, x + wide * (1 - o), y, wide, h, self.main)
        self.words(cv, K, x + wide / 2 + wide * (1 - o), y + (h - K["h"]) / 2 - 1 * u, "#ffffff" if light(self.main) < .62 else self.dark)
        if S:
            e = out((v - .35) / .4)
            self.box(cv, x, y + h - 44 * u * (1 - e), wide, 42 * u, self.deep, .92)
            self.words(cv, S, x + wide / 2, y + h - 44 * u * (1 - e) + (42 * u - S["h"]) / 2, "#ffffff")
        cv.restore()

    def s_lower(self, cv, s, v, d):
        """who or what this is: two lines, low, at the side where one begins to read"""
        u, T, rt = self.u, self.theme, arabic(s["v"])
        L = self.lay(s["v"], 58 * u, 900, self.w * .62, 1)
        S = s.get("sub") and self.lay(s["sub"], 36 * u, 600, self.w * .62, 1)
        h, wide = L["h"] + (S["h"] if S else 0) + 30 * u, max(L["w"], S["w"] if S else 0) + 80 * u
        y = self.place(s, h) if T != "news" else self.place(s, h) - (210 * u if self.tall else 150 * u)
        x, k = (self.w - wide - 50 * u) if rt else 50 * u, out(v / .5)
        r = {"story": 34, "clean": 26}.get(T, 0) * u
        cv.save()
        cv.clipRect(self.sk.Rect.MakeXYWH(x + (wide * (1 - k) if rt else 0) - 30 * u, y - 30 * u, wide * k + 60 * u, h + 70 * u))
        if T == "hype":
            self.slant(cv, x, y, wide - 20 * u, L["h"] + 12 * u, self.main)
            fc, sc = self.dark if light(self.main) > .5 else "#ffffff", "#ffffff"
            self.box(cv, x + 10 * u, y + L["h"] + 12 * u, (S["w"] + 40 * u) if S else 0, (S["h"] + 6 * u) if S else 0, self.deep)
        elif T == "docu":
            fc, sc = self.ink, self.main
            cv.drawRect(self.sk.Rect.MakeXYWH(x + wide - 5 * u if rt else x, y, 5 * u, h), self.paint(self.main))
            cv.drawRect(self.sk.Rect.MakeXYWH(x - 30 * u, y - 20 * u, wide + 60 * u, h + 40 * u), self.grad("#000000", "#000000", x + wide if rt else x, 0, x if rt else x + wide, 0, .55, 0))
        else:
            self.box(cv, x, y, wide, h, self.pale if T != "clean" else self.deep, .94 if T != "clean" else .62, r, .35, glass=T == "clean")
            z = 9 * u
            if T != "story":
                self.box(cv, x + wide - z if rt else x, y + r / 2, z, h - r, self.main, 1, z / 2, count=False)
            fc, sc = (self.dark, self.main if light(self.main) < .55 else between(self.dark, self.pale, .3)) if T != "clean" else (self.ink, self.pop)
        ax, al = (x + wide - 34 * u, "r") if rt else (x + 34 * u, "l")
        self.words(cv, L, ax, y + 10 * u, fc, align=al, how="rise", v=v - .18, step=.04, shade=.5 if T == "docu" else 0)
        if S:
            self.words(cv, S, ax, y + L["h"] + 14 * u, sc, align=al, how="fade", v=v - .4, step=.03)
        self.blocks.append((x, y, x + wide, y + h))
        cv.restore()

    def card(self, cv, y, h, v, wide=None):
        """the panel that holds a number, a list, a chart -> (x, width, the colour of its letters, of its small letters)"""
        u, T, k = self.u, self.theme, out(v / .5)
        wide = wide or (self.w * .86 if self.tall else min(self.w * .6, 1150 * u))
        x = (self.w - wide) / 2
        dy = (1 - k) * 70 * u
        cv.translate(0, dy)
        if T in ("story", "hype"):
            c = self.pale if T == "story" else self.deep
            self.box(cv, x, y, wide, h, c, .96 * k, (46 if T == "story" else 0) * u, .4)
            if T == "hype":
                self.box(cv, x, y, wide, 14 * u, self.main, k, 0, count=False)
            return x, wide, self.dark if T == "story" else "#ffffff", between(self.dark, self.pale, .35) if T == "story" else "#d8d8de"
        self.box(cv, x, y, wide, h, self.deep, (.80 if T == "news" else .66) * k, {"clean": 40, "docu": 0, "news": 6}[T] * u, .4, glass=True, line=(self.ink, .16, 2))
        if T == "news":
            self.box(cv, x, y, wide, 10 * u, self.main, k, 0, count=False)
        return x, wide, self.ink, between(self.ink, self.deep, .28)

    @staticmethod
    def number(n, u=1.0, places=None):
        p = places if places is not None else (0 if abs(n - round(n)) < 1e-6 else 1 if abs(n * 10 - round(n * 10)) < 1e-6 else 2)
        return f"{n * u:,.{p}f}"

    def s_stat(self, cv, s, v, d):
        u = self.u
        lab = self.lay(s.get("v") or "", 46 * u, 700, self.w * (.72 if self.tall else .5), 2)
        n, un = float(s.get("n") or 0), str(s.get("unit") or "")
        pc = un.strip() in ("%", "٪", "بالمية", "بالمائة", "percent")
        big = 230 * u
        while self.word(self.number(n), 1000, big)[3] > self.w * (.62 if self.tall else .4):
            big *= .92
        h = big * 1.12 + lab["h"] + 90 * u
        x, wide, ink, dim = self.card(cv, self.place(s, h, "mid"), h, v)
        y = self.place(s, h, "mid")
        k = 1 - (1 - clamp((v - .2) / min(1.5, d * .5))) ** 3
        t = self.number(n, k, 0 if n == round(n) else len(str(s.get("n")).split(".")[-1]) if "." in str(s.get("n")) else None)
        g, m = self.word(t, 1000, big), self.word("%" if pc else un, 800, big * (.55 if pc else .26)) if un else None
        gw = g[3] + (m[3] + 18 * u if m else 0)
        x0, base, sp = self.w / 2 - gw / 2, y + 40 * u + big * .82, self.sk.SamplingOptions(self.sk.FilterMode.kLinear)
        rt = arabic(un)                                                 # «1200 دينار»: the unit stands to the left of its number
        nx = x0 + (m[3] + 18 * u if m and rt else 0)
        cv.drawImage(g[0], nx + g[1], base + g[2], sp, self.paint(self.main if light(self.main) > .3 or self.theme == "story" else self.ink))
        if m:
            cv.drawImage(m[0], (x0 if rt else x0 + g[3] + 18 * u) + m[1], base + m[2], sp, self.paint(ink, clamp((v - .5) / .4)))
        self.words(cv, lab, self.w / 2, y + 48 * u + big, ink, self.pop, how="fade", v=v - .45, step=.04)
        if pc:
            z = wide - 110 * u
            self.box(cv, x + 55 * u, y + h - 30 * u, z, 10 * u, dim, .28, 5 * u, count=False)
            self.box(cv, x + 55 * u, y + h - 30 * u, z * clamp(n / 100) * k, 10 * u, self.pop, 1, 5 * u, count=False)

    def _rows(self, s, most=6):
        """«name: 12» or {"v","n"} -> [(name, number)]"""
        res = []
        for q in (s.get("items") or [])[:most]:
            if isinstance(q, dict):
                a, b = str(q.get("v") or q.get("name") or ""), q.get("n") if q.get("n") is not None else q.get("value")
            else:
                g = re.match(r"\s*(.*?)\s*[:：=]\s*([-\d.,]+)\s*%?\s*$", str(q))
                a, b = (g[1], g[2]) if g else (str(q), None)
            try:
                b = float(str(b).replace(",", "")) if b is not None else None
            except ValueError:
                b = None
            res.append((a.strip(), b))
        return res

    def s_chart(self, cv, s, v, d):
        u, rows = self.u, [r for r in self._rows(s, 7) if r[1] is not None]
        if len(rows) < 2:
            return
        ttl = s.get("v") and self.lay(s["v"], 50 * u, 800, self.w * (.74 if self.tall else .52), 2)
        plot = (640 if self.tall else 470) * u
        h = plot + (ttl["h"] + 30 * u if ttl else 0) + 170 * u
        y = self.place(s, h, "mid")
        x, wide, ink, dim = self.card(cv, y, h, v)
        q = y + 42 * u
        if ttl:
            self.words(cv, ttl, self.w / 2, q - 8 * u, ink, self.pop, how="fade", v=v - .2, step=.03)
            q += ttl["h"] + 26 * u
        top, n, un = max(abs(r[1]) for r in rows) or 1, len(rows), str(s.get("unit") or "")
        rt = self.lang == "ar"
        inner, x0 = wide - 100 * u, x + 50 * u
        base, slot = q + plot, inner / n
        for i in range(4):
            cv.drawRect(self.sk.Rect.MakeXYWH(x0, base - plot * .82 * i / 3, inner, 2 * u), self.paint(dim, .5 if not i else .16))
        pts = []
        for i, (a, b) in enumerate(rows):
            k = out((v - .35 - i * .13) / .8)
            cx = x0 + slot * ((n - 1 - i if rt else i) + .5)
            bh = plot * .82 * abs(b) / top * k
            hot = b == max(r[1] for r in rows)
            pts.append((cx, base - plot * .82 * abs(b) / top))
            if s.get("kind") != "line":
                bw = min(slot * .56, 130 * u)
                c = self.main if hot else self.pop
                self.box(cv, cx - bw / 2, base - bh, bw, bh, self.grad(between(c, "#ffffff", .18), c, 0, base - bh, 0, base), 1, 10 * u if self.theme in ("clean", "story") else 0, count=False)
            if k > .05:
                g = self.lay(self.number(b, k, 0 if b == round(b) else 1) + ("%" if un in ("%", "٪") else ""), 42 * u, 900, slot * 1.1, 1)
                self.words(cv, g, cx, base - (bh if s.get("kind") != "line" else plot * .82 * abs(b) / top) - g["h"] - 8 * u, ink, a=clamp(k * 2))
            m = self.lay(a, 32 * u, 600, slot * .94, 2, least=.5, lead=1.2)
            self.words(cv, m, cx, base + 14 * u, dim, a=clamp(k * 2))
        if s.get("kind") == "line":
            p, seen = self.sk.Path(), clamp((v - .35) / 1.3)
            pts.sort(reverse=rt)
            p.moveTo(*pts[0])
            for a, b in zip(pts, pts[1:]):
                p.cubicTo((a[0] + b[0]) / 2, a[1], (a[0] + b[0]) / 2, b[1], b[0], b[1])
            cv.save()
            cv.clipRect(self.sk.Rect.MakeXYWH(x + wide - wide * seen if rt else x, q - 50 * u, wide * seen, plot + 80 * u))
            cv.drawPath(p, self.paint(self.main, 1, Style=self.sk.Paint.kStroke_Style, StrokeWidth=9 * u, StrokeCap=self.sk.Paint.kRound_Cap))
            cv.restore()
            for i, (a, b) in enumerate(pts):
                k = back((v - .35 - 1.3 * i / max(1, n - 1)) / .35)
                if k > 0:
                    cv.drawCircle(a, b, 13 * u * k, self.paint(self.ink))
                    cv.drawCircle(a, b, 8 * u * k, self.paint(self.main))
        if un and un not in ("%", "٪"):
            self.words(cv, self.lay(un, 28 * u, 600, wide * .5, 1), x + wide - 50 * u if rt else x + 50 * u, y + h - 48 * u, dim, align="r" if rt else "l")

    def s_list(self, cv, s, v, d):
        u, items = self.u, [str(q.get("v") if isinstance(q, dict) else q) for q in (s.get("items") or [])][:6]
        if not items:
            return
        wide = self.w * .86 if self.tall else min(self.w * .62, 1200 * u)
        ttl = s.get("v") and self.lay(s["v"], 56 * u, 900, wide - 100 * u, 2)
        big = 1.6 if s["k"] == "list" and len(items) < 5 and max(map(len, items)) < 19 and self.tall else 1.3 if len(items) < 5 and max(map(len, items)) < 30 else 1      # a short menu is read from far
        rows = [self.lay(t, 44 * u * big, 700, wide - 210 * u, 2, lead=1.3) for t in items]
        hs = [max(82 * u * big, r["h"] + 16 * u) for r in rows]
        h = sum(hs) + 16 * u * (len(rows) - 1) + 90 * u + (ttl["h"] + 24 * u if ttl else 0)
        y = self.place(s, h, "mid")
        x, wide, ink, dim = self.card(cv, y, h, v, wide)
        q = y + 42 * u
        if ttl:
            self.words(cv, ttl, self.w / 2, q - 6 * u, ink, self.main, how="rise", v=v - .15, step=.04)
            q += ttl["h"] + 24 * u
        when = s.get("when") or [.45 + i * max(.35, min(1.1, (d - 1.6) / max(1, len(rows)))) for i in range(len(rows))]
        for i, (r, z) in enumerate(zip(rows, hs)):
            k, rt = out((v - when[i]) / .45), arabic(items[i])
            if k > 0:
                cx = x + wide - 88 * u if rt else x + 88 * u
                cv.save()
                cv.translate((1 - k) * (70 * u if rt else -70 * u), 0)
                m = self.word(str(i + 1), 1000, 36 * u)
                e = 32 * u * back((v - when[i]) / .4)
                if s["k"] == "list":                                    # steps have numbers, a menu has none
                    cv.drawCircle(cx, q + z / 2, max(0, e * .42), self.paint(self.main, k))
                    self.words(cv, r, cx - 56 * u if rt else cx + 56 * u, q + (z - r["h"]) / 2, ink, self.main, "r" if rt else "l", a=k)
                    cv.restore()
                    q += z + 16 * u
                    continue
                if self.theme in ("news", "hype"):
                    self.box(cv, cx - e, q + z / 2 - e, 2 * e, 2 * e, self.main, k, 0, count=False)
                else:
                    cv.drawCircle(cx, q + z / 2, max(0, e), self.paint(self.main, k))
                cv.drawImage(m[0], cx - m[3] / 2 + m[1], q + z / 2 + 13 * u + m[2], self.sk.SamplingOptions(self.sk.FilterMode.kLinear), self.paint("#ffffff" if light(self.main) < .6 else self.dark, k))
                self.words(cv, r, cx - 56 * u if rt else cx + 56 * u, q + (z - r["h"]) / 2, ink, self.main, "r" if rt else "l", a=k)
                cv.restore()
            q += z + 16 * u

    s_steps = s_list

    def s_quote(self, cv, s, v, d):
        u = self.u
        wide = self.w * .86 if self.tall else min(self.w * .66, 1260 * u)
        L = self.lay(s["v"], 62 * u, 700, wide - 120 * u, 5, lead=1.42)
        S = s.get("sub") and self.lay(s["sub"], 38 * u, 700, wide - 140 * u, 1)
        h = L["h"] + 150 * u + (S["h"] + 20 * u if S else 0)
        y = self.place(s, h, "mid")
        x, wide, ink, dim = self.card(cv, y, h, v, wide)
        rt = arabic(s["v"])
        for i in (0, 1):                                                # the two marks
            cx = (x + wide - 78 * u - i * 46 * u) if rt else x + 78 * u + i * 46 * u
            e = 17 * u * back((v - .1 - i * .08) / .4)
            if e > 0:
                cv.drawCircle(cx, y + 62 * u, e, self.paint(self.main))
                p = self.sk.Path()
                p.moveTo(cx + 17 * u, y + 62 * u)
                p.quadTo(cx + 17 * u, y + 98 * u, cx - 10 * u, y + 104 * u)
                p.quadTo(cx + 2 * u, y + 88 * u, cx, y + 70 * u)
                p.close()
                cv.drawPath(p, self.paint(self.main))
        self.words(cv, L, self.w / 2, y + 100 * u, ink, self.main, how="fade", v=v - .3, step=min(.12, max(.03, (d * .5) / L["n"])))
        if S:
            self.words(cv, S, self.w / 2, y + 112 * u + L["h"], self.main if self.theme != "story" else dim, how="fade", v=v - .3 - d * .3, step=.03)

    def s_compare(self, cv, s, v, d):
        """two things side by side: items = [this, that], v = what is compared"""
        u, it = self.u, self._rows(s, 2)
        if len(it) < 2:
            return
        ttl = s.get("v") and self.lay(s["v"], 54 * u, 900, self.w * .8, 2)
        h, wide = 430 * u, (self.w * .86 if self.tall else min(self.w * .66, 1200 * u))
        top = ttl["h"] + 30 * u if ttl else 0
        y, x = self.place(s, h + top, "mid"), (self.w - wide) / 2
        if ttl:
            self.words(cv, ttl, self.w / 2, y, self.ink, self.main, how="rise", v=v, shade=.7)
        y += top
        for i, (a, b) in enumerate(it):
            k = out((v - .2 - i * .15) / .5)
            w = (wide - 24 * u) / 2
            side = (1 - i) if self.lang == "ar" else i
            q = x + side * (w + 24 * u) + (1 - k) * (200 * u if side else -200 * u)
            c = self.main if not i else self.pop
            self.box(cv, q, y, w, h, self.deep, .82 * k, {"clean": 36, "story": 40}.get(self.theme, 0) * u, .35, glass=True)
            self.box(cv, q, y, w, 14 * u, c, k, 0, count=False)
            if b is not None:
                n = self.lay(self.number(b, clamp(k)) + str(s.get("unit") or ""), 118 * u, 1000, w * .86, 1)
                self.words(cv, n, q + w / 2, y + 60 * u, c if light(c) > .3 else self.ink, a=k)
            m = self.lay(a, 46 * u if b is not None else 60 * u, 800, w * .84, 4 if b is None else 2)
            self.words(cv, m, q + w / 2, y + (245 * u if b is not None else (h - m["h"]) / 2), self.ink, a=k)

    def s_place(self, cv, s, v, d):
        """a place or a date, small, high: a pin and a word"""
        u = self.u
        L = self.lay(s["v"], 42 * u, 800, self.w * .6, 1)
        h, wide = 78 * u, L["w"] + 118 * u
        rt = arabic(s["v"])
        y = self.place(s, h, "top") + (90 * u if self.theme == "news" and (s.get("at") or "top") == "top" else 0)
        x, k = (self.w - wide - 50 * u) if rt else 50 * u, out(v / .45)
        cv.save()
        cv.translate((1 - k) * (wide + 60 * u) * (1 if rt else -1), 0)
        self.box(cv, x, y, wide, h, self.deep, .78, 0 if self.theme in ("news", "hype", "docu") else 39 * u, .3, glass=True)
        cx, cy = (x + wide - 46 * u) if rt else x + 46 * u, y + h * .42
        cv.drawCircle(cx, cy, 15 * u, self.paint(self.main))
        p = self.sk.Path()
        p.moveTo(cx - 13 * u, cy + 7 * u)
        p.lineTo(cx, cy + 28 * u)
        p.lineTo(cx + 13 * u, cy + 7 * u)
        p.close()
        cv.drawPath(p, self.paint(self.main))
        cv.drawCircle(cx, cy, 5.5 * u, self.paint(self.deep))
        self.words(cv, L, cx - 34 * u if rt else cx + 34 * u, y + (h - L["h"]) / 2, self.ink, align="r" if rt else "l")
        cv.restore()

    def s_source(self, cv, s, v, d):
        u = self.u
        L = self.lay(f"{WORD[self.lang]['source']}: {s['v']}", 26 * u, 600, self.w * .7, 1)
        y = self.h * (.118 if self.tall else .135) + (24 * u if self.theme == "news" else 0)
        self.words(cv, L, 46 * u, y, self.ink, align="l", how="fade", v=v, step=.02, shade=.8, a=.9)

    def s_text(self, cv, s, v, d):
        """words that the order puts at a place, in a colour, at a size of its own"""
        u, T = self.u, self.theme
        L = self.lay(s["v"], 84 * u * s.get("size", 1), 900, self.w * .86, 3, lead=1.28)
        c, y = s.get("c") or self.ink, self.place(s, L["h"], "mid")
        x, al = {"left": (60 * u, "l"), "right": (self.w - 60 * u, "r")}.get(s.get("side"), (self.w / 2, "c"))
        if s.get("panel"):
            x0 = x - L["w"] / 2 if al == "c" else x if al == "l" else x - L["w"]
            self.box(cv, x0 - 34 * u, y - 12 * u, (L["w"] + 68 * u) * out(v / .35), L["h"] + 30 * u, s["panel"] if str(s["panel"]).startswith("#") else self.deep, .9, 14 * u if T in ("clean", "story") else 0, .3)
        self.words(cv, L, x, y, c, s.get("hot") or (self.main if between(c, c, 0) != between(self.main, self.main, 0) else self.pop), al, how={"hype": "pop", "docu": "fade", "story": "pop"}.get(T, "rise"), v=v, step=.07, shade=.7, stroke=("#000000", 5 * u) if s.get("edge") else None)
        self.blocks.append((x - L["w"] / 2 if al == "c" else x if al == "l" else x - L["w"], y, x + L["w"] / 2 if al == "c" else x + L["w"] if al == "l" else x, y + L["h"]))

    def s_label(self, cv, s, v, d):
        self.s_place(cv, s, v, d)

    s_date = s_place

    def s_end(self, cv, s, v, d):
        """the last page: a name or a line, and what to do now"""
        u, c, T = self.u, self.w / 2, self.theme
        L = self.lay(s["v"], (120 if T != "docu" else 104) * u * s.get("size", 1), 900 if T != "hype" else 1000, self.w * .84, 3, lead=1.26)
        S = s.get("sub") and self.lay(s["sub"], 48 * u, 800, self.w * .7, 1)
        h = L["h"] + (S["h"] + 86 * u if S else 0)
        y = self.place(s, h, "mid")
        z = 260 * u * out(v / .8)
        if s.get("size", 1) == 1:
            cv.drawRect(self.sk.Rect.MakeXYWH(c - z / 2, y - 34 * u, z, 6 * u), self.paint(self.main))
        self.words(cv, L, c, y, self.ink, self.main, how="mask" if T in ("news", "clean") else "pop" if T in ("hype", "story") else "fade", v=v - .15, step=.08, shade=.6)
        if S:
            k = back((v - .6) / .45) * (1 + .025 * math.sin(max(0, v - 1) * 4))
            if k > 0:
                w, q = (S["w"] + 96 * u), y + L["h"] + 40 * u
                cv.save()
                cv.translate(c, q + 45 * u)
                cv.scale(max(.01, k), max(.01, k))
                self.box(cv, -w / 2, -46 * u, w, 92 * u, self.main, 1, 46 * u if T in ("clean", "story") else 0, .35, count=False)
                self.words(cv, S, 0, -S["h"] / 2 - 2 * u, "#ffffff" if light(self.main) < .58 else self.dark)
                cv.restore()
        self.blocks.append((c - L["w"] / 2, y, c + L["w"] / 2, y + h))

    # ---------------------------------------------------------------- the words that are said
    def caption(self, cv, group, t, style="", y=None):
        """group: [(from, to, word)]: one line or two; the word that is said now is lit"""
        u, T = self.u, self.theme
        style = style or {"news": "bar", "docu": "clean", "hype": "big", "story": "round", "clean": "bar"}[T]
        px = {"big": 88, "round": 66, "bar": 54, "clean": 52, "film": 74, "tiktok": 76}.get(style, 60) * (1 if self.tall else .86) * u
        L = self.lay(" ".join(w for _, _, w in group), px, 1000 if style in ("big", "tiktok") else 800, self.w * (.84 if self.tall else .66), 2, lead=1.3)
        now = max([i for i, q in enumerate(group) if t >= q[0] - .03] + [-1])
        y = (y if y is not None else self.h * (.70 if self.tall else .80)) - L["h"] / 2
        v = t - group[0][0]
        x = self.w / 2
        if style in ("bar", "round"):
            self.box(cv, x - L["w"] / 2 - 30 * u, y - 8 * u, L["w"] + 60 * u, L["h"] + 22 * u, self.deep if style == "bar" else self.pale, .72 if style == "bar" else .94, (12 if style == "bar" else 34) * u, .2, glass=style == "bar")
        ink = self.dark if style == "round" else "#ffffff"
        hot = self.main if style != "round" else (self.main if light(self.main) < .55 else self.pop if light(self.pop) < .6 else "#d9480f")
        if style == "bar" and light(hot) < .34:
            hot = self.pop
        if style == "film":                                              # over a painted picture: large, with a dark line around it, and the word that is said now is a warm one
            hot = "#ffdf94"
        self.words(cv, L, x, y, ink, hot, hit=now if style != "clean" else None, shade=.75 if style in ("clean", "big", "tiktok") else .95 if style == "film" else 0, stroke=("#000000", (5 if style == "film" else 8) * u) if style in ("big", "tiktok", "film") else None,
                   grow=1 if style not in ("big",) else mix(.86, 1, back(v / .22)), a=1 if style in ("big", "tiktok") else clamp(v / .12 + .4))
        self.blocks.append((x - L["w"] / 2, y, x + L["w"] / 2, y + L["h"]))

    # ---------------------------------------------------------------- moving pages, when there is no picture behind the words
    def page(self, cv, kind, t, d=5.0, seed=1):
        if self.paper:
            import cine_letters
            if cine_letters.page(self, cv, self.paper, t, seed):
                return
        sk, u, W, H, T = self.sk, self.u, self.w, self.h, self.theme
        c = W / 2
        r = random.Random(seed)
        if T in ("news", "clean", "docu"):
            top = between(self.deep, self.pop if T == "clean" else self.main if T == "docu" else "#2a63b8", .16 if T != "news" else .30)
            cv.drawRect(sk.Rect.MakeWH(W, H), self.grad(top, between(self.deep, "#000000", .35), 0, 0, W * .3, H))
        elif T == "hype":
            cv.drawRect(sk.Rect.MakeWH(W, H), self.paint(self.deep))
        else:
            cv.drawRect(sk.Rect.MakeWH(W, H), self.grad(between(self.deep, self.pop, .35), self.deep, 0, 0, 0, H))
        if T == "news":
            for i in range(7):                                          # bars of light that slide
                x = ((r.random() + t * (.02 + .03 * r.random())) % 1.3 - .15) * W
                w = (30 + 180 * r.random()) * u
                self.slant(cv, x, -10, w, H + 20, self.grad(self.pop, self.pop, 0, 0, 0, H, .0, .10 + .06 * r.random()), 1, .3)
            self.globe(cv, W * (.5 if self.tall else .76), H * (.40 if self.tall else .5), min(W, H) * (.46 if self.tall else .52), t)
            for i in range(3):
                y = H * (.2 + .3 * i) + math.sin(t * .4 + i) * 20 * u
                cv.drawRect(sk.Rect.MakeXYWH(0, y, W, 2 * u), self.paint(self.pop, .12))
        elif T == "clean":
            for i in range(4):
                a = t * (.10 + .05 * i) + i * 1.9
                x, y, z = c + math.cos(a) * W * .42, H * .5 + math.sin(a * 1.3) * H * .36, max(W, H) * (.34 + .06 * i)
                cv.drawRect(sk.Rect.MakeWH(W, H), self.halo(x, y, z, [self.main, self.pop][i % 2], .34))
            g, o = 90 * u, (t * 14 * u) % (90 * u)
            p = self.paint("#ffffff", .05)
            for i in range(int(W / g) + 2):
                for j in range(int(H / g) + 2):
                    cv.drawCircle(i * g + o - g / 2, j * g + o * .5, 2.4 * u, p)
        elif T == "docu":
            cv.drawRect(sk.Rect.MakeWH(W, H), self.halo(c, H * .42, max(W, H) * .55, self.main, .16 + .03 * math.sin(t)))
            for i in range(46):
                z, x, y = r.random(), (r.random() + t * .012 * (r.random() - .3)) % 1 * W, (r.random() - t * .02 * r.random()) % 1 * H
                cv.drawCircle(x, y, (1 + 3.2 * z) * u, self.paint(self.main, .10 + .35 * z * (.5 + .5 * math.sin(t * 1.6 + i))))
        elif T == "hype":
            for i in range(9):
                k = ((i / 9 + t * .06) % 1)
                self.slant(cv, (k * 1.7 - .45) * W, -10, W * .085, H + 20, self.main if i % 3 else self.pop, .95 if i % 3 == 0 else .10, .5)
            for i in range(5):
                z = ((t * .35 + i / 5) % 1)
                cv.drawCircle(c, H * .45, z * W * .9, self.paint(self.main, .20 * (1 - z), Style=sk.Paint.kStroke_Style, StrokeWidth=10 * u))
        else:
            for i in range(16):
                x, y, z = r.random() * W, ((r.random() - t * .03 * (.4 + r.random())) % 1.2 - .1) * H, (30 + 120 * r.random()) * u
                cv.drawCircle(x + math.sin(t * .6 + i) * 20 * u, y, z, self.paint([self.main, self.pop, "#ffffff"][i % 3], .13))

    def globe(self, cv, x, y, r, t, a=1.0):
        """a world of lines that turns"""
        sk = self.sk
        cv.save()
        cv.drawCircle(x, y, r * 1.5, self.halo(x, y, r * 1.5, self.pop, .20 * a))
        cv.drawCircle(x, y, r, self.paint(between(self.deep, self.pop, .12), .55 * a))
        p = self.paint(self.pop, .30 * a, Style=sk.Paint.kStroke_Style, StrokeWidth=2.2 * self.u)
        cv.drawCircle(x, y, r, self.paint(self.pop, .55 * a, Style=sk.Paint.kStroke_Style, StrokeWidth=3 * self.u))
        cv.translate(x, y)
        cv.rotate(-18)
        for i in range(10):
            q = math.cos((i / 10 + t * .025) * math.pi)
            cv.drawOval(sk.Rect.MakeXYWH(-abs(q) * r, -r, 2 * abs(q) * r, 2 * r), p)
        for i in range(1, 8):
            f = math.cos(i / 8 * math.pi)
            z = math.sin(i / 8 * math.pi) * r
            cv.drawLine(-z, f * r, z, f * r, p)
        g = random.Random(4)
        for i in range(26):                                             # places that answer each other
            la, lo = math.asin(g.random() * 1.7 - .85), g.random() * TAU + t * .16
            X, Y, Z = math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)
            if Z > 0:
                b = .4 + .6 * (.5 + .5 * math.sin(t * 2 + i))
                cv.drawCircle(X * r, Y * r, (3 + 4 * b) * self.u, self.paint(self.main if i % 4 == 0 else self.ink, b * a * Z))
        cv.restore()
        for i, (z, sp) in enumerate(((1.14, .5), (1.26, -.35))):
            cv.save()
            cv.translate(x, y)
            cv.rotate(t * sp * 60)
            cv.drawArc(sk.Rect.MakeXYWH(-r * z, -r * z, 2 * r * z, 2 * r * z), 0, 110 + 60 * i, False, self.paint(self.main if i else self.ink, .7 * a, Style=sk.Paint.kStroke_Style, StrokeWidth=5 * self.u))
            cv.restore()

    def opener(self, cv, s, t, d):
        """the first two or three seconds of a news page: the world, the name, and the bars that open the first scene"""
        u, W, H, c = self.u, self.w, self.h, self.w / 2
        self.page(cv, "", t * 2.2 + 3, d)
        z = 1 + .5 * (1 - out(t / 1.1))
        cv.save()
        cv.translate(c, H * .42)
        cv.scale(z, z)
        cv.rotate(-14 * (1 - out(t / 1.1)))
        self.globe(cv, 0, 0, min(W, H) * .40, t * 5)
        cv.restore()
        L = self.lay(s["v"], (170 if self.tall else 150) * u, 1000, W * .84, 2, lead=1.2)
        y, k = H * .42 - L["h"] / 2, out((t - .3) / .45)
        self.slant(cv, c - (L["w"] / 2 + 60 * u) * k, y - 6 * u, (L["w"] + 60 * u) * k, L["h"] + 44 * u, self.main, .96, .22)
        self.words(cv, L, c, y, "#ffffff" if light(self.main) < .62 else self.dark, how="mask", v=t - .5, step=.09)
        x = ((t - .95) / .7) * W * 1.4 - W * .2                          # a light that crosses the name
        if 0 < t - .95 < .7:
            cv.save()
            cv.clipRect(self.sk.Rect.MakeXYWH(c - L["w"] / 2 - 60 * u, y - 6 * u, L["w"] + 140 * u, L["h"] + 44 * u))
            self.slant(cv, x, y - 6 * u, 90 * u, L["h"] + 44 * u, "#ffffff", .5, .6)
            cv.restore()
        if s.get("sub"):
            S = self.lay(s["sub"], 46 * u, 700, W * .7, 1)
            e = out((t - .8) / .4)
            self.slant(cv, c - (S["w"] / 2 + 34 * u) * e, y + L["h"] + 46 * u, (S["w"] + 50 * u) * e, S["h"] + 14 * u, self.deep, .95, .22)
            self.words(cv, S, c + 8 * u, y + L["h"] + 50 * u, "#ffffff", how="fade", v=t - 1)
        self.blocks.append((c - L["w"] / 2, y, c + L["w"] / 2, y + L["h"]))

    # ---------------------------------------------------------------- from one scene to the next
    def cut(self, cv, a, b, how, k):
        """a, b: skia pictures of the two scenes at this moment; k: 0 to 1"""
        sk, W, H = self.sk, self.w, self.h
        sp, full, e = sk.SamplingOptions(sk.FilterMode.kLinear), sk.Rect.MakeWH(W, H), inout(k)
        def draw(im, al=1.0, x=0.0, y=0.0, z=1.0, blur=None):
            cv.save()
            cv.translate(W / 2 + x, H / 2 + y)
            cv.scale(z, z)
            p = sk.Paint(Alphaf=clamp(al))
            if blur and max(blur) > .6:
                p.setImageFilter(sk.ImageFilters.Blur(blur[0], blur[1], sk.TileMode.kClamp))
            cv.drawImageRect(im, sk.Rect.MakeXYWH(-W / 2, -H / 2, W, H), sp, p)
            cv.restore()
        bell = math.sin(clamp(k) * math.pi)
        if how == "whip":
            o = e * W
            draw(a, 1, -o, blur=(70 * bell * self.u, 0))
            draw(b, 1, W - o, blur=(70 * bell * self.u, 0))
        elif how == "slide":
            draw(a, 1, -e * W * .3)
            cv.save()
            cv.clipRect(sk.Rect.MakeXYWH(W * (1 - e), 0, W, H))
            draw(b, 1, W * (1 - e))
            cv.restore()
        elif how == "zoom":
            draw(a, 1, z=1 + e * .9, blur=(26 * bell * self.u,) * 2)
            draw(b, soft((k - .35) / .4), z=1.35 - .35 * out(k), blur=(18 * bell * self.u,) * 2)
        elif how == "blur":
            draw(a, 1, blur=(38 * bell * self.u,) * 2, z=1.04)
            draw(b, soft((k - .25) / .5), blur=(38 * bell * self.u,) * 2, z=1.04)
        elif how == "flash":
            draw(a if k < .4 else b)
            cv.drawRect(full, self.paint("#fff8ec", bell ** 1.4))
        elif how == "iris":
            draw(a)
            cv.save()
            p = sk.Path()
            p.addCircle(W / 2, H * .46, e * math.hypot(W, H) * .62)
            cv.clipPath(p, True)
            draw(b)
            cv.restore()
        elif how == "leak":
            draw(a)
            draw(b, soft(k))
            x = mix(-.4, 1.4, k) * W
            q = self.halo(x, H * .4, W * .9, self.main, .75 * bell)
            q.setBlendMode(sk.BlendMode.kScreen)
            cv.drawRect(full, q)
        elif how in ("wipe", "stinger"):
            draw(a)
            n = 3 if how == "stinger" else 2
            edge = mix(-.75, 1.35, e) * W
            cv.save()
            p = sk.Path()
            s = H * .22
            p.moveTo(-W, 0)
            p.lineTo(edge - W * .1 + s, 0)
            p.lineTo(edge - W * .1, H)
            p.lineTo(-W, H)
            p.close()
            cv.clipPath(p, True)
            draw(b)
            cv.restore()
            for i in range(n):                                          # the coloured bars hide the edge
                self.slant(cv, edge - W * .12 - i * W * .10 + W * .1, 0, W * .11, H, [self.main, self.deep, self.pop][i], 1, .22)
        elif how == "cut":
            draw(a if k < .5 else b)
        elif how == "manga":
            self.manga(cv, a, b, k)
        else:
            draw(a)
            draw(b, soft(k))

    def manga(self, cv, a, b, k):
        """10.6 both pictures are panels of one drawn page: the eye steps back until the page is seen, in ink and dots, goes over to the next panel and into it, and the colour comes back"""
        sk, W, H = self.sk, self.w, self.h
        e, m = inout(k), clamp(math.sin(clamp(k) * math.pi) * 1.7)
        gap, tilt = .045 * W, .05 * H
        # the page: this panel, the next one below it to the left (the way a manga is read), and pieces of both around them
        rows = [((0, 0), a, 1.0, (.5, .5)), ((-W * .62 - gap, H + gap + tilt), b, 1.0, (.5, .5)), ((-W - gap, tilt * .4), a, 1.9, (.42, .34)), ((W * .38 + gap, H + gap + tilt), a, 1.6, (.6, .62)), ((W + gap, -tilt * .4), b, 1.8, (.5, .38)), ((-W * 1.62 - gap * 2, H + gap + tilt), b, 2.0, (.6, .5))]
        (x0, y0), (x1, y1) = rows[0][0], rows[1][0]
        z = 1 / (1 + .78 * math.sin(clamp(k) * math.pi) ** 1.2)
        cv.save()
        cv.clear(sk.Color(248, 246, 240))
        cv.translate(W / 2, H / 2)
        cv.scale(z, z)
        cv.rotate(-2.2 * math.sin(clamp(k) * math.pi))
        cv.translate(-W / 2 - mix(x0, x1, e), -H / 2 - mix(y0, y1, e))
        g = [.3 * m * 1.25, .59 * m * 1.25, .11 * m * 1.25]
        f = sk.ColorFilters.Matrix([(1 - m) + g[0], g[1], g[2], 0, -.10 * m, g[0], (1 - m) + g[1], g[2], 0, -.10 * m, g[0], g[1], (1 - m) + g[2], 0, -.10 * m, 0, 0, 0, 1, 0])
        for n, ((x, y), im, near, (fx, fy)) in enumerate(rows):
            if n > 1 and m < .05:
                continue
            q = tilt * m * (.5 if n < 2 else .35) * (1 if n % 2 else -1)
            p = sk.Path()
            p.moveTo(x, y)
            p.lineTo(x + W, y + q)
            p.lineTo(x + W, y + H)
            p.lineTo(x, y + H + q)
            p.close()
            cv.save()
            cv.clipPath(p, True)
            sw, sh = im.width() / near, im.height() / near
            src = sk.Rect.MakeXYWH(clamp(im.width() * fx - sw / 2, 0, im.width() - sw), clamp(im.height() * fy - sh / 2, 0, im.height() - sh), sw, sh)
            cv.drawImageRect(im, src, sk.Rect.MakeXYWH(x, min(y, y + q) - 1, W, H + abs(q) + 2), sk.SamplingOptions(sk.FilterMode.kLinear), sk.Paint(ColorFilter=f))
            if m > .02:
                cv.drawPaint(sk.Paint(Shader=self.dots(), BlendMode=sk.BlendMode.kMultiply, Alphaf=.42 * m))
            cv.restore()
            if m > .02:
                cv.drawPath(p, sk.Paint(AntiAlias=True, Color=sk.Color(18, 16, 20), Style=sk.Paint.kStroke_Style, StrokeWidth=max(1.0, 7 * self.u * m)))
        cv.restore()

    def dots(self):
        """the grey of a printed manga: small dots in slanting rows"""
        if getattr(self, "_dots", None) is None:
            import numpy as np
            sk, n = self.sk, max(6, round(9 * self.u))
            y, x = np.mgrid[0:n * 2, 0:n * 2].astype(np.float32)
            d = np.minimum(np.hypot((x - n * .5) % (2 * n) - 0, (y - n * .5) % (2 * n)), np.hypot((x - n * 1.5) % (2 * n), (y - n * 1.5) % (2 * n)))
            for cx, cy in ((n * .5, n * .5), (n * 1.5, n * 1.5)):
                d = np.minimum(d, np.hypot(x - cx, y - cy))
            v = (255 * np.clip((d - n * .30) / 1.2 + .15, 0, 1)).astype(np.uint8)
            t = np.dstack([v, v, v, np.full_like(v, 255)])
            self._dots = sk.Image.fromarray(np.ascontiguousarray(t), colorType=sk.kRGBA_8888_ColorType).makeShader(sk.TileMode.kRepeat, sk.TileMode.kRepeat, sk.SamplingOptions(sk.FilterMode.kLinear))
        return self._dots


LEN = {"cut": 0.0, "fade": .5, "whip": .36, "zoom": .5, "wipe": .6, "slide": .5, "flash": .34, "iris": .6, "blur": .6, "stinger": .8, "leak": .7, "manga": 1.15}


@functools.lru_cache(1)
def ready() -> str:
    """"" when it can paint here, else why not"""
    try:
        Gfx(64, 64)
        return ""
    except Exception as e:  # noqa: BLE001
        return f"{type(e).__name__}: {e}"[:200]
