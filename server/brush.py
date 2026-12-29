"""🖌️ 7.0 Runs a drawing program (brush.js + what the agent wrote) and paints it, in a process that is shut from inside by the kernel.

    python -I brush.py          a job on stdin: {"code", "times": [...] or "fps", "scale", "max"}; frames on stdout

What the agent writes is JavaScript that nobody has read. It runs like this, always, and never with less:
  · QuickJS: a small engine that has the language only: no files, no network, no timers, no modules. Memory has a limit;
  · in a process of its own, started with an empty environment (no key is in it) and no open file but its two pipes;
  · before the first line of the program is read, the process shuts itself (seccomp): from then on the kernel refuses every call but memory, the clock and
    its own pipes. No file opens, nothing connects, nothing starts, for good. A test tries it first (walls()): if one door opens, the program isn't run;
  · with an end: seconds of processor (setrlimit) and of clock (the one who started it stops it).
The library's own parts go the same way."""
import colorsys
import ctypes
import io
import json
import math
import os
import platform
import re
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIG = 1080 * 1920 * 40                                  # pixels of all the canvases together (9.5: a film keeps the skies and the things of all its shots)
W = 1080


class Bad(RuntimeError):
    """The program is wrong: the text says how, for the one who wrote it."""


# ------------------------------------------------------------------ the wall
OPEN = {"x86_64": (0xC000003E, {"read": 0, "write": 1, "close": 3, "lseek": 8, "mmap": 9, "mprotect": 10, "munmap": 11, "brk": 12, "rt_sigaction": 13, "rt_sigprocmask": 14, "rt_sigreturn": 15,
                               "sched_yield": 24, "mremap": 25, "madvise": 28, "getpid": 39, "exit": 60, "sigaltstack": 131, "gettid": 186, "futex": 202, "clock_gettime": 228,
                               "clock_nanosleep": 230, "exit_group": 231, "getrandom": 318, "gettimeofday": 96, "nanosleep": 35, "getrusage": 98, "membarrier": 324, "rseq": 334}),
        "aarch64": (0xC00000B7, {"read": 63, "write": 64, "close": 57, "lseek": 62, "mmap": 222, "mprotect": 226, "munmap": 215, "brk": 214, "rt_sigaction": 134, "rt_sigprocmask": 135,
                                 "rt_sigreturn": 139, "sched_yield": 124, "mremap": 216, "madvise": 233, "getpid": 172, "exit": 93, "sigaltstack": 132, "gettid": 178, "futex": 98,
                                 "clock_gettime": 113, "clock_nanosleep": 115, "exit_group": 94, "getrandom": 278, "gettimeofday": 169, "nanosleep": 101, "getrusage": 165, "membarrier": 283, "rseq": 293})}


def shut():
    """Only the calls above, for ever; every other one answers «not permitted»."""
    if platform.machine() not in OPEN:
        raise OSError("no list of calls for " + platform.machine())
    arch, ok = OPEN[platform.machine()]
    p = [(0x20, 0, 0, 4), (0x15, 1, 0, arch), (0x06, 0, 0, 0x80000000), (0x20, 0, 0, 0)]
    for n in sorted(ok.values()):
        p += [(0x15, 0, 1, n), (0x06, 0, 0, 0x7FFF0000)]
    p.append((0x06, 0, 0, 0x00050001))
    raw = b"".join(struct.pack("=HBBI", *x) for x in p)
    buf, lib = ctypes.create_string_buffer(raw, len(raw)), ctypes.CDLL(None, use_errno=True)
    prog = struct.pack("HxxxxxxP", len(p), ctypes.addressof(buf))
    if lib.prctl(38, 1, 0, 0, 0) or lib.syscall(317 if platform.machine() == "x86_64" else 277, 1, 1, ctypes.c_char_p(prog)):      # for every thread at once
        raise OSError("the wall can't be built: " + os.strerror(ctypes.get_errno()))


def walls() -> list:
    """What still opens from inside, after shut(): it has to be nothing."""
    tries = {"a file": lambda: os.open("/etc/passwd", os.O_RDONLY), "a folder": lambda: os.listdir("/"), "the program itself": lambda: open(__file__).read(), "writing": lambda: os.open("/tmp/x", os.O_CREAT | os.O_WRONLY),
             "the network": lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM), "names": lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM), "a local door": lambda: socket.socket(socket.AF_UNIX, socket.SOCK_STREAM),
             "another program": lambda: os.posix_spawn("/bin/true", ["true"], {}), "a child": lambda: os.waitpid(os.fork() or os._exit(0), 0), "stopping another": lambda: os.kill(os.getppid(), 0)}
    out = []
    for n, f in tries.items():
        try:
            f()
            out.append(n)
        except OSError:
            pass
    return out


# ------------------------------------------------------------------ the painter (inside)
class Painter:
    def __init__(self, scale):
        import numpy as np
        import skia
        from PIL import Image, ImageDraw, ImageFont
        self.np, self.sk, self.scale, self.Image, self.Draw, self.Font = np, skia, scale, Image, ImageDraw, ImageFont
        self.fonts, self.face, self.words = {}, (HERE / "Cairo.ttf").read_bytes(), {}
        self.s, self.arr, self.live, self.size = {}, {}, {}, {}           # canvases by number: surface, pixels
        self.noise, self.page, self.tint, self.new = {}, None, None, []
        r = np.random.default_rng(7)
        self.dust = (r.random((1500, 1500), np.float32) + r.random((1500, 1500), np.float32) - 1)
        import brush_look
        self.look = brush_look.Look(self)
        self.measure("سلام Aa1", "900 40px Cairo")                        # the letters' engine opens its files now, before the wall
        self.glyphs("سلام", 800, 40)

    # --- letters
    def font(self, weight, px):
        weight, px = int(max(200, min(1000, round(weight / 50) * 50))), max(4, min(900, round(px)))
        f = self.fonts.get((weight, px))
        if not f:
            if len(self.fonts) > 60:
                self.fonts.clear()
            f = self.Font.truetype(io.BytesIO(self.face), px, layout_engine=self.Font.Layout.RAQM)
            f.set_variation_by_axes([0, weight] if f.get_variation_axes()[0]["name"] in (b"Slant", "Slant") else [weight, 0])
            self.fonts[weight, px] = f
        return f

    @staticmethod
    def css(font):
        z = re.search(r"([\d.]+)px", font)
        w = re.search(r"\b([1-9]00)\b", font)
        return (int(w[1]) if w else 700 if "bold" in font else 500), float(z[1]) if z else 40.0

    def measure(self, s, font):
        w, z = self.css(font)
        return float(self.font(w, 100).getlength(s) * z / 100) if s else 0.0

    def glyphs(self, s, weight, px, line=0):
        """the letters as an alpha picture, and where its corner is from the pen (left, baseline)"""
        k = (s, weight, round(px), round(line))
        if k not in self.words:
            if len(self.words) > 300:
                self.words.clear()
            f = self.font(weight, px)
            b = f.getbbox(s, anchor="ls", stroke_width=round(line))
            m = self.Image.new("L", (max(1, math.ceil(b[2] - b[0]) + 4), max(1, math.ceil(b[3] - b[1]) + 4)))
            self.Draw.Draw(m).text((2 - b[0], 2 - b[1]), s, 255, font=f, anchor="ls", stroke_width=round(line))
            a = self.np.asarray(m)
            self.words[k] = (self.sk.Image.fromarray(self.np.ascontiguousarray(a), colorType=self.sk.ColorType.kAlpha_8_ColorType), b[0] - 2, b[1] - 2, f.getlength(s))
        return self.words[k]

    # --- paint
    def color(self, c):
        c = c.strip().lower()
        m = re.fullmatch(r"#([0-9a-f]{3,8})", c)
        if m:
            h = m[1]
            h = "".join(x * 2 for x in h) if len(h) in (3, 4) else h
            h += "ff" if len(h) == 6 else ""
            if len(h) == 8:
                return self.sk.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16))
        m = re.fullmatch(r"(rgb|hsl)a?\((.*)\)", c)
        if m:
            v = [x for x in re.split(r"[\s,/]+", m[2]) if x]
            try:
                a = (float(v[3].rstrip("%")) / (100 if v[3].endswith("%") else 1)) if len(v) > 3 else 1
                if m[1] == "rgb":
                    q = [float(x.rstrip("%")) * (2.55 if x.endswith("%") else 1) for x in v[:3]]
                else:
                    q = [x * 255 for x in colorsys.hls_to_rgb(float(v[0].replace("deg", "")) / 360 % 1, float(v[2].rstrip("%")) / 100, float(v[1].rstrip("%")) / 100)]
                return self.sk.Color(*[int(max(0, min(255, x))) for x in q], int(max(0, min(1, a)) * 255))
            except (ValueError, IndexError):
                pass
        return {"transparent": 0, "none": 0}.get(c, self.sk.Color(*NAMES.get(c, (0, 0, 0))))

    MODE = {"source-over": "kSrcOver", "destination-out": "kDstOut", "destination-in": "kDstIn", "source-in": "kSrcIn", "source-atop": "kSrcATop", "destination-over": "kDstOver", "lighter": "kPlus", "multiply": "kMultiply", "screen": "kScreen", "overlay": "kOverlay",
            "darken": "kDarken", "lighten": "kLighten", "color-dodge": "kColorDodge", "color-burn": "kColorBurn", "hard-light": "kHardLight", "soft-light": "kSoftLight", "difference": "kDifference", "exclusion": "kExclusion", "hue": "kHue", "saturation": "kSaturation",
            "color": "kColor", "luminosity": "kLuminosity", "source-out": "kSrcOut", "destination-atop": "kDstATop", "xor": "kXor", "copy": "kSrc"}
    WHOLE = {"source-in", "source-out", "destination-in", "destination-atop", "copy"}

    def paint(self, p, m, stroke=None):
        sk = self.sk
        style, alpha, mode, shadow = p
        q = sk.Paint(AntiAlias=True)
        if isinstance(style, list):
            k, a, st = style
            st = sorted(st, key=lambda x: x[0]) or [[0, "#000"]]
            if len(st) == 1:
                st = st * 2
            cs, ps = [self.color(c) for _, c in st], [x for x, _ in st]
            if k == "l":
                q.setShader(sk.GradientShader.MakeLinear([(a[0], a[1]), (a[2] + (1e-3 if a[0] == a[2] and a[1] == a[3] else 0), a[3])], cs, ps))
            elif k == "r":
                q.setShader(sk.GradientShader.MakeTwoPointConical((a[0], a[1]), max(0, a[2]), (a[3], a[4]), max(1e-3, a[5]), cs, ps))
            else:
                q.setShader(sk.GradientShader.MakeSweep(a[1], a[2], cs, ps))
            q.setAlphaf(alpha)
        else:
            c = self.color(style)
            q.setColor(c)
            q.setAlphaf(sk.ColorGetA(c) / 255 * alpha)
        q.setBlendMode(getattr(sk.BlendMode, self.MODE.get(mode, "kSrcOver")))
        if shadow:
            c, z = self.color(shadow[0]), max(1e-6, math.sqrt(abs(m[0] * m[3] - m[1] * m[2])))
            if sk.ColorGetA(c):
                d, b = m[0] * m[3] - m[1] * m[2] or 1e-6, min(300, shadow[1]) / 2 / z
                dx, dy = (m[3] * shadow[2] - m[2] * shadow[3]) / d, (m[0] * shadow[3] - m[1] * shadow[2]) / d
                q.setImageFilter(sk.ImageFilters.DropShadow(dx, dy, b, b, c))
        if stroke:
            w, cap, join, miter, dash, off = stroke
            q.setStyle(sk.Paint.kStroke_Style)
            q.setStrokeWidth(w)
            q.setStrokeCap({"round": sk.Paint.kRound_Cap, "square": sk.Paint.kSquare_Cap}.get(cap, sk.Paint.kButt_Cap))
            q.setStrokeJoin({"round": sk.Paint.kRound_Join, "bevel": sk.Paint.kBevel_Join}.get(join, sk.Paint.kMiter_Join))
            q.setStrokeMiter(miter)
            if dash and sum(dash) > .01:
                q.setPathEffect(sk.DashPathEffect.Make([max(.001, x) for x in (dash * 2 if len(dash) % 2 else dash)], off))
        return q

    def mat(self, m):
        return self.sk.Matrix.MakeAll(m[0], m[2], m[4], m[1], m[3], m[5], 0, 0, 1)

    def path(self, cmds, now, rule=0):
        sk = self.sk
        res, cur, m = sk.Path(), sk.Path(), None

        def close():
            if cur.countVerbs():
                if m is not None and m != now:
                    inv = sk.Matrix()
                    if self.mat(now).invert(inv):
                        cur.transform(sk.Matrix.Concat(inv, self.mat(m)))
                    res.addPath(cur, sk.Path.AddPathMode.kExtend_AddPathMode if res.countVerbs() and not cur.isRect() and self.joined else sk.Path.AddPathMode.kAppend_AddPathMode)
                else:
                    res.addPath(cur, sk.Path.AddPathMode.kExtend_AddPathMode if res.countVerbs() and self.joined else sk.Path.AddPathMode.kAppend_AddPathMode)
                cur.rewind()
        self.joined = False
        for c in cmds:
            k, a = c[0], c[1:]
            if k == "m":
                close()
                m, self.joined = a, True
            elif k == "M":
                self.joined = self.joined and cur.countVerbs() > 0
                cur.moveTo(*a)
            elif k == "L":
                cur.lineTo(*a)
            elif k == "C":
                cur.cubicTo(*a)
            elif k == "Q":
                cur.quadTo(*a)
            elif k == "Z":
                cur.close()
            elif k == "R":
                self.joined = False
                x, y, w, h = a
                cur.addPoly([sk.Point(x, y), sk.Point(x + w, y), sk.Point(x + w, y + h), sk.Point(x, y + h)], True)
            elif k == "O":
                self.joined = False
                x, y, w, h, r = a
                rr = sk.RRect()
                rr.setRectRadii(sk.Rect.MakeXYWH(min(x, x + w), min(y, y + h), abs(w), abs(h)), [sk.Point(max(0, v), max(0, v)) for v in r])
                cur.addRRect(rr)
            elif k == "E":
                x, y, rx, ry, rot, s, e, ccw = a
                sw = e - s
                tau = math.tau
                sw = (-tau if sw <= -tau else sw - tau if sw > 0 and sw % tau else sw if sw <= 0 else -tau) if ccw else (tau if sw >= tau else sw % tau if sw < 0 else sw)
                box, one = sk.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry), sk.Path() if rot else cur
                if rot:
                    one = sk.Path()
                d, w = math.degrees(s), math.degrees(sw)
                if abs(w) >= 359.99:
                    one.arcTo(box, d, w / 2, False)
                    one.arcTo(box, d + w / 2, w / 2, False)
                else:
                    one.arcTo(box, d, w, False)
                if rot:
                    one.transform(sk.Matrix().setRotate(math.degrees(rot), x, y))
                    cur.addPath(one, sk.Path.AddPathMode.kExtend_AddPathMode if cur.countVerbs() else sk.Path.AddPathMode.kAppend_AddPathMode)
            elif k == "T":
                cur.arcTo(sk.Point(a[0], a[1]), sk.Point(a[2], a[3]), a[4])
        close()
        res.setFillType(sk.PathFillType.kEvenOdd if rule else sk.PathFillType.kWinding)
        return res

    def draw(self, cv, mode, q, f):
        """some modes change the whole canvas, not only what is drawn"""
        if mode in self.WHOLE:
            lay = self.sk.Paint()
            lay.setBlendMode(q.getBlendMode())
            q.setBlendMode(self.sk.BlendMode.kSrcOver)
            cv.saveLayer(None, lay)
            f(q)
            cv.restore()
        else:
            f(q)

    # --- canvases
    def make(self, i, w, h):
        if sum(a * b for a, b in self.size.values()) + w * h > BIG:
            raise Bad("too many or too big canvases")
        a = self.np.zeros((h, w, 4), self.np.uint8)
        self.arr[i], self.size[i] = a, (w, h)
        self.s[i] = self.sk.Surface.MakeRasterDirect(self.sk.ImageInfo.Make(w, h, self.sk.kRGBA_8888_ColorType, self.sk.kPremul_AlphaType), a, w * 4)
        self.live[i] = None
        self.new.append(i)

    def drop(self, i):
        for d in (self.s, self.arr, self.live, self.size):
            d.pop(i, None)

    def image(self, i):
        if self.live.get(i) is None:
            self.live[i] = self.s[i].makeImageSnapshot().withDefaultMipmaps()
        return self.live[i]

    def start_page(self, h):
        """the page is painted at the size that is asked for, everything else at its own"""
        w, hh = round(W * self.scale), round(h * self.scale)
        if self.size.get(1) != (w, hh):
            self.drop(1)
            self.make(1, w, hh)
        self.arr[1][:] = 0

    def run(self, ops):
        sk, on, cv = self.sk, None, None
        for o in ops:
            k = o[0]
            if k == "n":
                if o[1] != 1:
                    self.make(o[1], o[2], o[3])
                continue
            if k == "@":
                on, cv = o[1], self.s[o[1]].getCanvas()
                base = self.scale if on == 1 else 1
                self.live[on] = None
                continue
            if k == "fx":
                self.effect(o[1], o[2], o[3:])
                self.live[o[1]] = None
                continue
            self.live[on] = None
            z = lambda m: self.mat([v * base for v in m]) if base != 1 else self.mat(m)  # noqa: B023,E731
            if k == "s":
                cv.save()
            elif k == "r":
                if cv.getSaveCount() > 1:
                    cv.restore()
            elif k == "f":
                cv.setMatrix(z(o[3]))
                p = self.path(o[1], o[3], o[2])
                self.draw(cv, o[4][2], self.paint(o[4], o[3]), lambda q: cv.drawPath(p, q))  # noqa: B023
            elif k == "k":
                cv.setMatrix(z(o[2]))
                p = self.path(o[1], o[2])
                self.draw(cv, o[3][2], self.paint(o[3], o[2], o[4]), lambda q: cv.drawPath(p, q))  # noqa: B023
            elif k == "c":
                cv.setMatrix(z(o[3]))
                cv.clipPath(self.path(o[1], o[3], o[2]), sk.ClipOp.kIntersect, True)
            elif k == "x":
                cv.setMatrix(z(o[5]))
                cv.drawRect(sk.Rect.MakeXYWH(*o[1:5]), sk.Paint(BlendMode=sk.BlendMode.kClear))
            elif k == "i":
                if o[1] not in self.s or o[1] == on:
                    raise Bad("a canvas that is not there any more was drawn: make it with still(...), or again at each moment")
                cv.setMatrix(z(o[10]))
                q = self.paint(["#000", *o[11][1:]], o[10])
                if self.tint:
                    q.setColorFilter(self.tint)
                    self.tint = None
                im, src, dst = self.image(o[1]), sk.Rect.MakeXYWH(*o[2:6]), sk.Rect.MakeXYWH(*o[6:10])
                self.draw(cv, o[11][2], q, lambda q: cv.drawImageRect(im, src, dst, sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear), q))  # noqa: B023
            elif k == "ti":
                self.tint = self.recolour(o[1], o[2])
            elif k == "t":
                self.letters(cv, z, o)
            elif k == "say":
                self.say(cv, z, o[1:])
            elif k == "it":                                             # 9.5 a thing in its light, clouds, the look of the whole picture: brush_look.py
                self.look.item(cv, o[1:])
            elif k == "fade":
                cv.saveLayerAlpha(None, int(255 * o[1]))
            elif k == "soft":
                cv.setMatrix(z([1, 0, 0, 1, 0, 0]))
                cv.saveLayer(None, sk.Paint(ImageFilter=sk.ImageFilters.Blur(o[1], o[1]), BlendMode=sk.BlendMode.kScreen, Alphaf=o[2]))
            elif k == "sky":
                self.look.sky(o[1], o[2:])
                self.live[o[1]] = None
            elif k == "post":
                self.look.post(o[1], o[2], o[3])
            elif k == "last":
                self.look.lay(self.arr[1], o[1], o[2])
                self.live[1] = None

    def recolour(self, tint, hue):
        sk = self.sk
        if tint:
            c = self.color(tint)
            r, g, b = sk.ColorGetR(c) / 255, sk.ColorGetG(c) / 255, sk.ColorGetB(c) / 255
            l = (.3, .59, .11)
            lift = lambda v: [x * (v * .9 + .35) for x in l] + [0, 0]  # noqa: E731
            return sk.ColorFilters.Matrix([*lift(r), *lift(g), *lift(b), 0, 0, 0, 1, 0])
        a = math.radians(hue)
        c, s = math.cos(a), math.sin(a)
        m = [.213 + c * .787 - s * .213, .715 - c * .715 - s * .715, .072 - c * .072 + s * .928, 0, 0, .213 - c * .213 + s * .143, .715 + c * .285 + s * .14, .072 - c * .072 - s * .283, 0, 0,
             .213 - c * .213 - s * .787, .715 - c * .715 + s * .715, .072 + c * .928 + s * .072, 0, 0, 0, 0, 0, 1, 0]
        return sk.ColorFilters.Matrix(m)

    def letters(self, cv, z, o):
        _, s, x, y, m, p, font, al, base, dirn, line = o
        w, px = self.css(font)
        k = max(.05, math.hypot(m[0], m[1]) * (self.scale if cv is self.s[1].getCanvas() else 1))
        k = min(k, 700 / max(1, px))
        im, bx, by, adv = self.glyphs(s, w, px * k, line * k / 2)
        adv /= k
        al = {"start": "right" if dirn == "rtl" else "left", "end": "left" if dirn == "rtl" else "right"}.get(al, al)
        x -= adv if al == "right" else adv / 2 if al == "center" else 0
        y += {"middle": .34 * px, "top": .95 * px, "hanging": .85 * px, "bottom": -.3 * px}.get(base, 0)
        cv.setMatrix(z(m))
        cv.save()
        cv.translate(x, y)
        cv.scale(1 / k, 1 / k)
        q = self.paint(p, m)
        if q.getShader():                                               # the colours are told in the drawing's own measure
            q.setShader(q.getShader().makeWithLocalMatrix(sk_scale(self.sk, k, -x, -y)))
        cv.drawImage(im, bx, by, self.sk.SamplingOptions(self.sk.FilterMode.kLinear), q)
        cv.restore()

    def say(self, cv, z, o):
        """Words of the film: Cairo, in lines that fit, *one part* in the second colour, each word in its turn"""
        text, x, y, size, most, c, c2, weight, how, u, a, rot, m = o
        sk, words, hot = self.sk, [], False
        for part in re.split(r"(\*)", text):
            if part == "*":
                hot = not hot
                continue
            words += [(w, hot) for w in part.split()]
        words = [w for w in words if w[0]]
        if not words:
            return
        rtl = bool(re.search(r"[\u0590-\u08ff]", text))
        if rtl:                                                         # words of another direction that follow each other stay in their order
            res = []
            for w, h in words:
                if res and not re.search(r"[\u0590-\u08ff]", w + res[-1][0]) and res[-1][1] == h:
                    res[-1] = (res[-1][0] + " " + w, h)
                else:
                    res.append((w, h))
            words = res
        gap, wide = .26, lambda w, s: self.measure(w, f"{int(weight)} {s}px")  # noqa: E731
        size = min(size, size * most / max(1, max(wide(w, size) for w, _ in words)))
        lines = [[]]
        for w in words:
            now = sum(wide(q[0], size) for q in lines[-1]) + gap * size * len(lines[-1])
            if lines[-1] and now + wide(w[0], size) > most:
                lines.append([])
            lines[-1].append(w)
        step, k, n = size * 1.32, 0, len(words)
        cv.setMatrix(z(m))
        cv.save()
        cv.rotate(rot, x, y)
        for i, l in enumerate(lines):
            ws = [wide(q[0], size) for q in l]
            tot = sum(ws) + gap * size * (len(l) - 1)
            px, py = (x + tot / 2 if rtl else x - tot / 2), y + (i - (len(lines) - 1) / 2) * step + size * .34
            for (w, h), wd in zip(l, ws):
                left = px - wd if rtl else px
                v = u - (0 if how == "fade" else k * min(.12, .7 / n))
                p = 1 if how == "none" else max(0.0, min(1.0, v / (.55 if how != "type" else .06)))
                e = 1 - (1 - p) ** 4
                if p > 0:
                    r = self.scale * max(.05, math.hypot(m[0], m[1]))
                    im, bx, by, _ = self.glyphs(w, int(weight), size * r)
                    q = sk.Paint(AntiAlias=True)
                    col = self.color(c2 if h else c)
                    q.setColor(col)
                    q.setAlphaf(a * (e if how in ("rise", "fade") else min(1, p * 3)) * sk.ColorGetA(col) / 255)
                    cv.save()
                    cv.translate(left + wd / 2, py - size * .3)
                    if how == "pop":
                        b = 1 + 2.4 * (p - 1) ** 3 + 1.4 * (p - 1) ** 2
                        cv.scale(max(.01, b), max(.01, b))
                    cv.translate(-wd / 2, size * .3 + ((1 - e) * size * .55 if how == "rise" else 0))
                    cv.scale(1 / r, 1 / r)
                    cv.drawImage(im, bx, by, sk.SamplingOptions(sk.FilterMode.kLinear), q)
                    cv.restore()
                px += -(wd + gap * size) if rtl else wd + gap * size
                k += 1
        cv.restore()

    # --- what is done to the pixels of a canvas
    def field(self, seed):
        """smooth noise, the same one as in the films"""
        np = self.np
        if seed not in self.noise:
            with np.errstate(over="ignore"):
                n = 256 * 256
                s = (np.uint32(seed) + np.arange(1, n + 1, dtype=np.uint32) * np.uint32(0x6D2B79F5))
                t = (s ^ (s >> np.uint32(15))) * (np.uint32(1) | s)
                t = (t + (t ^ (t >> np.uint32(7))) * (np.uint32(61) | t)) ^ t
                self.noise[seed] = ((t ^ (t >> np.uint32(14))) / 4294967296).astype(np.float32).reshape(256, 256)
        v = self.noise[seed]

        def f(x, y):
            xi, yi = np.floor(x), np.floor(y)
            a, b = x - xi, y - yi
            u, w = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
            X, Y = xi.astype(np.int64) & 255, yi.astype(np.int64) & 255
            X1, Y1 = (X + 1) & 255, (Y + 1) & 255
            return (v[Y, X] * (1 - u) + v[Y, X1] * u) * (1 - w) + (v[Y1, X] * (1 - u) + v[Y1, X1] * u) * w

        def many(x, y, o=4):
            s, a, t = 0, .5, 0
            for _ in range(o):
                s, t = s + a * f(x, y), t + a
                a, x, y = a * .5, x * 2 + 17.3, y * 2 + 9.1
            return s / t
        return many

    def effect(self, i, name, a):
        np = self.np
        d = self.arr[i]
        h, w = d.shape[:2]
        self.s[i].flushAndSubmit() if hasattr(self.s[i], "flushAndSubmit") else None
        if name == "grain":
            amt, seed = min(60, a[0]), int(a[1])
            oy, ox = (seed * 131) % 400, (seed * 57) % 400
            n = np.tile(self.dust, (h // 1100 + 1, w // 1100 + 1))[oy:oy + h, ox:ox + w] if h > 1100 or w > 1100 else self.dust[oy:oy + h, ox:ox + w]
            al = d[..., 3]
            q = (n * amt * (al / 255.0)).astype(np.int16)[..., None]
            d[..., :3] = np.clip(d[..., :3].astype(np.int16) + q, 0, al[..., None])
            return
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        hexc = lambda c: np.array([int(c[j:j + 2], 16) for j in (1, 3, 5)], np.float32)  # noqa: E731
        if name == "rough":
            amp, f, seed = a[0], max(2, a[1]), a[2]
            X = (xs + (self.field(11)(xs / f + seed, ys / f, 2) - .5) * 2 * amp).astype(np.int64)
            Y = (ys + (self.field(23)(xs / f, ys / f + seed, 2) - .5) * 2 * amp).astype(np.int64)
            ok = (X >= 0) & (Y >= 0) & (X < w) & (Y < h)
            n = np.zeros_like(d)
            n[ok] = d[Y[ok], X[ok]]
            d[:] = n
        elif name == "paper":
            c, seed = np.array(a[0], np.float32), int(a[1])
            e = np.maximum(np.abs(xs / w - .5), np.abs(ys / h - .5)) * 2
            v = (self.field(11)(xs / 260 + seed, ys / 260, 4) - .5) * 34 + (self.field(23)(xs / 9, ys / 34 + seed, 2) - .5) * 12 + np.tile(self.dust, (h // 1500 + 1, w // 1500 + 1))[:h, :w] * 9 - np.maximum(0, e - .55) ** 2 * 150
            d[..., :3] = np.clip(c + v[..., None] * np.array([1, 1.05, 1.25], np.float32), 0, 255)
            d[..., 3] = 255
        elif name == "blot":
            col, seed, edge, soft, rim, sx, sy, wash = a
            r = np.hypot((xs / w - .5) * sx, (ys / h - .5) * sy) * 2
            n = self.field(11)(xs / w * 5 + seed * 7, ys / h * 5 * h / w + seed * 3, 5) - .5
            m = 1 - edge * .5 - r + n * edge * 1.6
            q = self.field(23)(xs / w * 7 + seed, ys / h * 7 * h / w, 4)
            al = np.clip(m / max(.001, soft), 0, 1) * np.clip(1 - wash * (.35 + .9 * q) + rim * wash * np.exp(-np.maximum(m, 0) / .03), 0, 1)
            d[..., :3] = hexc(col) * al[..., None]
            d[..., 3] = al * 255
        elif name == "print":                                           # a grey picture -> printed dots
            cell, ink, pap = max(4, a[0]), a[1], a[2]
            al = d[..., 3:4] / 255.0
            g = (d[..., :3] / np.maximum(al, 1e-3) * np.array([.3, .59, .11])).sum(-1) / 255
            sk = self.sk
            o = np.zeros_like(d)
            cv = sk.Surface.MakeRasterDirect(sk.ImageInfo.MakeN32Premul(w, h) if False else sk.ImageInfo.Make(w, h, sk.kRGBA_8888_ColorType, sk.kPremul_AlphaType), o, w * 4).getCanvas()
            cv.clear(self.color(pap))
            q, c = sk.Paint(AntiAlias=True, Color=self.color(ink)), math.cos(math.pi / 4)
            n = math.ceil(math.hypot(w, h) / cell)
            I, J = np.mgrid[-n:n, -n:n]
            X, Y = (I - J) * c * cell + w / 2, (I + J) * c * cell + h / 2
            ok = (X >= 0) & (Y >= 0) & (X < w) & (Y < h)
            X, Y = X[ok], Y[ok]
            xi, yi = X.astype(int), Y.astype(int)
            R = cell * .74 * np.sqrt(np.clip((1 - g[yi, xi]) * 1.05, 0, 1)) * (d[yi, xi, 3] >= 128)
            for x, y, r in zip(X.tolist(), Y.tolist(), R.tolist()):
                if r > .6:
                    cv.drawCircle(x, y, r, q)
            d[:] = (o * al).astype(np.uint8)
        elif name == "cut":                                             # cut out with scissors: a white edge and a shadow
            edge, col, sk = min(40, a[0]), a[1], self.sk
            src = sk.Image.fromarray(d.copy(), colorType=sk.kRGBA_8888_ColorType)
            d[:] = 0
            cv = self.s[i].getCanvas()
            cv.save()
            cv.resetMatrix()
            c = self.color(col)
            q = sk.Paint(ImageFilter=sk.ImageFilters.DropShadow(9, 14, 11, 11, sk.Color(20, 12, 4, 128)))
            cv.saveLayer(None, q)
            e = sk.Paint(ColorFilter=sk.ColorFilters.Blend(c, sk.BlendMode.kSrcIn))
            for j in range(28):
                cv.drawImage(src, math.cos(j / 28 * math.tau) * edge, math.sin(j / 28 * math.tau) * edge, sk.SamplingOptions(), e)
            cv.restore()
            cv.drawImage(src, 0, 0)
            cv.restore()


def sk_scale(sk, k, x, y):
    m = sk.Matrix.Scale(k, k)
    m.preTranslate(x, y)
    return m


NAMES = {"white": (255, 255, 255), "black": (0, 0, 0), "red": (255, 0, 0), "green": (0, 128, 0), "blue": (0, 0, 255), "yellow": (255, 255, 0), "orange": (255, 165, 0), "gold": (255, 215, 0), "gray": (128, 128, 128), "grey": (128, 128, 128),
         "brown": (165, 42, 42), "pink": (255, 192, 203), "purple": (128, 0, 128), "navy": (0, 0, 128), "teal": (0, 128, 128), "silver": (192, 192, 192), "cyan": (0, 255, 255), "magenta": (255, 0, 255), "lime": (0, 255, 0), "maroon": (128, 0, 0),
         "olive": (128, 128, 0), "beige": (245, 245, 220), "ivory": (255, 255, 240), "tan": (210, 180, 140), "crimson": (220, 20, 60), "coral": (255, 127, 80), "salmon": (250, 128, 114), "khaki": (240, 230, 140), "skyblue": (135, 206, 235),
         "lightblue": (173, 216, 230), "darkblue": (0, 0, 139), "darkgreen": (0, 100, 0), "lightgray": (211, 211, 211), "darkgray": (169, 169, 169), "whitesmoke": (245, 245, 245), "tomato": (255, 99, 71), "chocolate": (210, 105, 30), "sienna": (160, 82, 45)}


def told(e, before) -> str:
    """The engine's words, with the line of the agent's own program."""
    t = str(e).strip()
    where = re.search(r"program:(\d+)", t)
    return re.sub(r"\s+", " ", t.split("\n")[0])[:300] + (f" (line {where[1]} of your program)" if where else "")


def inside():
    """The process that is shut: reads its job, answers in blocks: a letter, a length, the bytes. e: an error; m: what the film is; f: a frame (RGB; RGBA when it is clear, the colours already multiplied)"""
    import resource
    job = json.loads(sys.stdin.buffer.read())
    out = sys.stdout.buffer

    def tell(k, b):
        out.write(k + struct.pack(">I", len(b)))
        out.write(b)
        out.flush()
    import quickjs
    P = Painter(max(.1, min(1.0, float(job.get("scale") or .5))))
    lib = (HERE / "brush.js").read_text(encoding="utf-8") + "\n" + (HERE / "brush_parts.js").read_text(encoding="utf-8") + "\n" + (HERE / "brush_look.js").read_text(encoding="utf-8")
    c = quickjs.Context()
    c.set_memory_limit(420 << 20)
    c.set_max_stack_size(1 << 20)
    c.add_callable("__measure", P.measure)
    c.eval(lib)
    clear = job.get("clear") is True                                    # 7.1 over a video: no ground, and each point says how much it covers
    if clear:
        c.eval("CLEAR = true")
    cpu = int(job.get("cpu") or 60)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_AS, (6 << 30, 6 << 30))
    shut()
    hole = walls()
    if hole:
        tell(b"w", ("the wall has a hole: " + ", ".join(hole)).encode())
        return
    if job.get("test"):
        tell(b"m", b"{}")
        return
    try:
        try:
            c.eval("'use strict';" + job["code"], ) if not hasattr(c, "eval_named") else None
            info = json.loads(c.eval("JSON.stringify({d:length(),ratio:F.ratio,h:H,look:F.look||'',cuts:F.look?plan().map(p=>[p.a,p.b]):[],shots:F.shots.map(s=>({d:s.d,n:s.l.map(l=>l.say?'«'+l.say+'»':l.n)})),own:Object.keys(PARTS).filter(k=>PARTS[k].own)})"))
        except quickjs.JSException as e:
            raise Bad(told(e, 0))
        if not info["shots"]:
            raise Bad("nothing was put in the film: use film(), put() and say()")
        d = min(float(info["d"]), float(job.get("max") or 40))
        times = job.get("times")
        if times == "auto":                                             # the moments that tell the most
            n = int(job.get("n") or 3)
            times = [d * (i + .62) / n for i in range(n)]
        times = [max(0.0, min(d - .02, float(t))) for t in times] if times else [i / job["fps"] for i in range(int(d * job["fps"]))]
        P.start_page(info["h"])
        w, h = P.size[1]
        tell(b"m", json.dumps({**info, "d": d, "w": w, "hh": h, "n": len(times), "times": times}, ensure_ascii=False).encode())
        import numpy as np
        keep, same = {1}, None
        for t in times:
            try:
                text = c.eval(f"frame({t:.4f})")
                if same and text == same[0]:                            # 9.5 a picture that is held: it is painted once
                    tell(b"f", same[1])
                    continue
                ops, k = json.loads(text)
            except quickjs.JSException as e:
                raise Bad(told(e, 0) + f" (at second {t:.1f})")
            keep |= set(k)
            P.start_page(info["h"])
            P.new = []
            P.run(ops)
            for i in [i for i in P.new if i not in keep]:
                P.drop(i)
            a = P.arr[1]
            same = (text, np.ascontiguousarray(a if clear else a[..., :3]).tobytes())
            tell(b"f", same[1])
    except Bad as e:
        tell(b"e", str(e).encode())
    except (KeyError, ValueError, TypeError, IndexError, OverflowError, ZeroDivisionError, RuntimeError, MemoryError) as e:
        tell(b"e", f"the canvas can't draw this: {type(e).__name__} {e}"[:300].encode())


# ------------------------------------------------------------------ from outside
def _start(job, wall):
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    more = os.environ.get("BRUSH_PATH", "").split(os.pathsep) + [p for p in sys.path if "site-packages" in p or "dist-packages" in p]      # -I leaves the user's own packages out: pkgs.py may have put them there
    code = f"import sys; sys.path[:0] = {[str(HERE)]!r}; sys.path += {[p for p in more if p]!r}; import brush; brush.inside()"
    err = tempfile.TemporaryFile()                                      # noqa: SIM115
    p = subprocess.Popen([sys.executable, "-I", "-B", "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, env=env, cwd="/", close_fds=True, start_new_session=True)
    timer = threading.Timer(wall, p.kill)
    timer.start()
    p.stdin.write(json.dumps(job).encode())
    p.stdin.close()
    return p, timer, err


def frames(code: str, wall=60, **job):
    """The program's film -> first what it is (a dict), then each frame as RGB bytes. Bad: the program is wrong; RuntimeError: it can't be run here"""
    if len(code) > 60000:
        raise Bad("the program is too long")
    p, timer, err = _start({"code": code, "cpu": max(5, int(wall)), **job}, wall)
    want, got = 1, 0
    try:
        while True:
            head = p.stdout.read(5)
            if len(head) < 5:
                break
            k, n = head[:1], struct.unpack(">I", head[1:])[0]
            if n > 40_000_000:
                raise RuntimeError("a block that is too big")
            b = p.stdout.read(n)
            if len(b) < n:
                break
            if k == b"w":
                raise RuntimeError(b.decode())
            if k == b"e":
                raise Bad(b.decode("utf-8", "replace"))
            if k == b"m":
                m = json.loads(b)
                want = m.get("n", 0)
                yield m
            else:
                got += 1
                yield b
        if got < want:
            timer.cancel()
            p.wait(5)
            err.seek(0)
            why = err.read()[-300:].decode("utf-8", "replace").strip()
            if p.returncode in (-9, -24, -14):
                raise Bad("it never finishes, or it is far too slow: fewer shapes in each moment, no endless loop, and what doesn't move in still(...)")
            raise RuntimeError("the painter stopped: " + (why.split("\n")[-1] or str(p.returncode)))
    finally:
        timer.cancel()
        if p.poll() is None:
            p.kill()
        p.wait()
        p.stdout.close()
        err.close()


def missing() -> bool:
    """what the painter needs isn't installed yet (pkgs.py, group painter)"""
    from importlib.util import find_spec
    return not (find_spec("quickjs") and find_spec("skia"))


def ready(again=False) -> str:
    """"" when programs can be run here, else why not. Tried once, with the real wall."""
    global _ready
    if _ready is None or again:
        try:
            list(frames("", wall=40, test=True))
            _ready = ""
        except Exception as e:  # noqa: BLE001
            _ready = str(e)[:200] or type(e).__name__
    return _ready


_ready = None


def stills(code: str, times="auto", n=3, scale=.5, wall=45):
    """-> (what the film is, [PIL pictures])"""
    from PIL import Image
    g = frames(code, wall=wall, times=times, n=n, scale=scale)
    m = next(g)
    return m, [Image.frombytes("RGB", (m["w"], m["hh"]), b) for b in g]


def clear_stills(code: str, times="auto", n=3, scale=.5, wall=45):
    """-> (what the film is, [arrays of RGBA, multiplied]): what goes over a video"""
    import numpy as np
    g = frames(code, wall=wall, times=times, n=n, scale=scale, clear=True)
    m = next(g)
    return m, [np.frombuffer(b, np.uint8).reshape(m["hh"], m["w"], 4) for b in g]


def over(a, under):
    """a clear picture laid on a picture of the video -> PIL. The video fills the page as it does in the app: what is too wide is cut at both sides"""
    import numpy as np
    from PIL import Image, ImageOps
    u = np.asarray(ImageOps.fit(under.convert("RGB"), (a.shape[1], a.shape[0]), Image.BILINEAR), np.float32)
    return Image.fromarray(np.clip(a[..., :3] + u * (1 - a[..., 3:4].astype(np.float32) / 255), 0, 255).astype(np.uint8))


def sheet(pics, high=960, pad=12, bg=(14, 14, 18)):
    """the moments side by side, in one picture"""
    from PIL import Image
    pics = [p.resize((round(p.width * high / p.height), high), Image.LANCZOS) if p.height != high else p for p in pics]
    o = Image.new("RGB", (sum(p.width for p in pics) + pad * (len(pics) + 1), high + 2 * pad), bg)
    x = pad
    for p in pics:
        o.paste(p, (x, pad))
        x += p.width + pad
    return o


def movie(code: str, out, fps=30, scale=1.0, wall=1500, ffmpeg="ffmpeg", on=lambda k: None, clear=False):
    """The film as an mp4 (H.264, no sound). clear: for the top of a video. No phone knows a see-through mp4, so the picture is twice as wide: on the left the
    colours on black, on the right what is left of the video under them (white: all of it). The app multiplies by the right half, then adds the left one (js/pip.js)"""
    g = frames(code, wall=wall, fps=fps, scale=scale, clear=clear)
    m = next(g)
    if clear:
        import numpy as np
        w, h, one = m["w"] & ~1, m["hh"] & ~1, m["w"]
        both = np.empty((h, w * 2, 3), np.uint8)

        def pair(g=g, hh=m["hh"]):
            for b in g:
                a = np.frombuffer(b, np.uint8).reshape(hh, one, 4)[:h, :w]
                both[:, :w], both[:, w:] = a[..., :3], 255 - a[..., 3:4]
                yield both.tobytes()
        g, m = pair(), {**m, "w": w * 2, "hh": h}
    rate = int(min(12000, 17e6 * 8 / 1000 / max(1, m["n"] / fps)))              # never over what Telegram takes from an address (20 MB)
    p = subprocess.Popen([ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{m['w']}x{m['hh']}", "-r", str(fps), "-i", "pipe:0", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-maxrate", f"{rate}k", "-bufsize", f"{rate * 2}k",
                          "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2:out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-threads", "2", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i, b in enumerate(g, 1):
            p.stdin.write(b)
            if i % 10 == 0:
                on(i / m["n"])
        p.stdin.close()
        if p.wait(120):
            raise RuntimeError("ffmpeg: " + p.stderr.read()[-200:].decode("utf-8", "replace"))
    except BaseException:
        p.kill()
        p.wait()
        Path(out).unlink(missing_ok=True)
        raise
    return m
