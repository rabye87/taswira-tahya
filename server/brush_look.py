"""🎞️ 9.5 What makes a drawing a film: light on each thing, distance, and a treatment of the whole picture (its «look»). brush.py paints with it, behind the same wall.

brush_look.js says what stands where and how the light falls; here it is painted. A look isn't a filter on top of the same drawing: it changes the colours,
the edges, the paper, how things cast shadows and how many times a second they move. Every look has its own few colours, and the owner's own pictures
can give it others (style.py).
Everything works on the painter's arrays, with numpy and Skia alone: nothing is read or opened here."""
import math


def hexc(np, c):
    return np.array([int(c[j:j + 2], 16) for j in (1, 3, 5)], np.float32)


class Look:
    def __init__(self, P):
        self.P, self.np, self.sk, self.keep = P, P.np, P.sk, {}

    # ------------------------------------------------------------- small tools
    def ramp(self, cols, n=256, steps=0):
        """a table of n colours through cols, dark to light; steps: only so many of them"""
        np = self.np
        k = ("ramp", tuple(cols), n, steps)
        if k not in self.keep:
            c = np.array([hexc(np, x) for x in cols])
            u = np.linspace(0, 1, n)
            if steps:
                u = np.minimum(np.floor(u * steps), steps - 1) / max(1, steps - 1)
            self.keep[k] = np.stack([np.interp(u, np.linspace(0, 1, len(c)), c[:, j]) for j in range(3)], 1).astype(np.float32)
        return self.keep[k]

    def once(self, key, make):
        if key not in self.keep:
            if len(self.keep) > 90:
                self.keep.clear()
            self.keep[key] = make()
        return self.keep[key]

    def soft(self, a, s):
        """a picture (h, w, 4 of bytes, or h, w of 0-1) made soft by s points"""
        np, sk = self.np, self.sk
        one = a.ndim == 2
        b = np.ascontiguousarray((np.clip(a, 0, 1) * 255).astype(np.uint8)) if one else np.ascontiguousarray(a)
        h, w = b.shape[:2]
        k = max(1, int(s // 5))                                                  # a wide blur is made small, and grown again
        W, H = max(2, w // k), max(2, h // k)
        ct = sk.kGray_8_ColorType if one else sk.kRGBA_8888_ColorType
        im = sk.Image.fromarray(b, colorType=ct)
        o = np.zeros((H, W, 4), np.uint8)
        cv = sk.Surface.MakeRasterDirect(sk.ImageInfo.Make(W, H, sk.kRGBA_8888_ColorType, sk.kPremul_AlphaType), o, W * 4).getCanvas()
        cv.drawImageRect(im, sk.Rect.MakeWH(w, h), sk.Rect.MakeWH(W, H), sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kNone) if k < 3 else sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kNearest), sk.Paint(ImageFilter=sk.ImageFilters.Blur(s / k, s / k, sk.TileMode.kClamp)))
        if k > 1:
            q = np.zeros((h, w, 4), np.uint8)
            sk.Surface.MakeRasterDirect(sk.ImageInfo.Make(w, h, sk.kRGBA_8888_ColorType, sk.kPremul_AlphaType), q, w * 4).getCanvas().drawImageRect(sk.Image.fromarray(o, colorType=sk.kRGBA_8888_ColorType), sk.Rect.MakeWH(W, H), sk.Rect.MakeWH(w, h), sk.SamplingOptions(sk.FilterMode.kLinear), sk.Paint())
            o = q
        return o[..., 0].astype(np.float32) / 255 if one else o

    def noise(self, h, w, f, seed=0, o=4, sx=1.0, sy=1.0):
        """smooth clouds of noise 0-1; f: the size of a cloud in points of a page that is 1080 wide"""
        np = self.np

        def make():
            k = 1 if f < 24 else 3                                               # what is wide needn't be reckoned at every point
            hh, ww = h // k + 2, w // k + 2
            z = 1080 / w * k
            ys, xs = np.mgrid[0:hh, 0:ww].astype(np.float32)
            v = self.P.field(11 + seed % 5)(xs * z / f * sx + seed * 3.7 + 1, ys * z / f * sy + seed * 1.9 + 1, o).astype(np.float32)
            return v if k == 1 and v.shape == (h, w) else self.grow(v, h, w, k)
        return self.once(("noise", h, w, f, seed, o, sx, sy), make)

    def grow(self, v, h, w, k):
        np = self.np
        if k == 1:
            return v[:h, :w]
        y, x = np.arange(h) / k, np.arange(w) / k
        yi, xi = y.astype(int), x.astype(int)
        fy, fx = (y - yi)[:, None].astype(np.float32), (x - xi)[None].astype(np.float32)
        a = v[yi][:, xi] * (1 - fx) + v[yi][:, xi + 1] * fx
        b = v[yi + 1][:, xi] * (1 - fx) + v[yi + 1][:, xi + 1] * fx
        return a * (1 - fy) + b * fy

    def dust(self, h, w, i=0):
        """fine grain, -1 to 1, another one for each i"""
        np, d = self.np, self.P.dust
        oy, ox = (i * 397) % 700, (i * 211) % 700
        return np.tile(d, (h // 1500 + 2, w // 1500 + 2))[oy:oy + h, ox:ox + w]

    def grey(self, a):
        return (a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114).astype(self.np.float32) / 255

    # ------------------------------------------------------------- one thing in the light
    def item(self, cv, o):
        """a drawn thing, put on the page with its distance, its light and its shadow. o: [canvas, matrix, w, h, alpha, blend, spec]"""
        sk, P = self.sk, self.P
        cid, m, w, h, alpha, mode, s = o
        if cid not in P.s:
            return
        im, b = P.image(cid), P.scale
        src, dst = sk.Rect.MakeWH(im.width(), im.height()), sk.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
        smooth = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear)
        M, page = P.mat([v * b for v in m]), P.mat([b, 0, 0, b, 0, 0])
        box = P.mat(m).mapRect(sk.Rect.MakeXYWH(-w / 2, -h / 2, w, h + (s.get("down") or 0)))
        far = 40 + 3 * (s.get("blur") or 0) + 3 * (s.get("drop") or [0, 0])[1] + 2 * (s.get("edge") or [0])[0]
        box.outset(far, far)
        whole = sk.Rect.MakeWH(1080, self.P.size[1][1] / b)
        if not box.intersect(whole):
            return
        cv.save()
        cv.setMatrix(page)
        if s.get("cast"):                                                        # its shadow on the ground, away from the light
            c, k, lean, long, foot, soft = s["cast"]
            cv.save()
            cv.saveLayer(None, sk.Paint(Alphaf=k * alpha, ImageFilter=sk.ImageFilters.Blur(soft, soft * .5), BlendMode=sk.BlendMode.kMultiply))
            cv.setMatrix(M)
            fy = -h / 2 + h * foot
            cv.concat(sk.Matrix.MakeAll(1, -lean, lean * fy, 0, -long, fy + long * fy, 0, 0, 1))
            cv.drawImageRect(im, src, dst, smooth, sk.Paint(ColorFilter=sk.ColorFilters.Blend(P.color(c), sk.BlendMode.kSrcIn)))
            cv.restore()
            cv.restore()
        if s.get("water"):                                                       # the same thing upside down in the water, broken by the waves
            k, foot, t = s["water"][:3]
            fy, n = -h / 2 + h * foot, 26
            wet = sk.ColorFilters.Matrix([.55, 0, 0, 0, 0, 0, .62, 0, 0, 0, 0, 0, .75, 0, 0, 0, 0, 0, 1, 0])
            if s.get("flat"):                                                    # in a film of one family of colours the water has them too
                z = P.color(s["flat"][0])
                wet = sk.ColorFilters.Matrix([v * u * .7 for u in (sk.ColorGetR(z) / 255, sk.ColorGetG(z) / 255, sk.ColorGetB(z) / 255) for v in (.45, .8, .2, 0, 0)] + [0, 0, 0, 1, 0])
            for i in range(n):
                y0, y1 = i / n, (i + 1) / n
                dy = h * foot
                sy0 = im.height() * (foot - foot * y1)
                r = sk.Rect.MakeLTRB(0, sy0, im.width(), im.height() * (foot - foot * y0))
                dx = math.sin(t * 2.1 + i * .9) * w * .012 * (1 + y0 * 3)
                cv.save()
                cv.setMatrix(M)
                cv.translate(dx, fy)
                cv.scale(1, -.62)
                cv.drawImageRect(im, r, sk.Rect.MakeLTRB(-w / 2, -dy * y1, w / 2, -dy * y0 + .6), smooth, sk.Paint(Alphaf=k * (1 - y0) * alpha, ColorFilter=wet))
                cv.restore()
        f = None
        if s.get("edge"):                                                        # cut out with scissors: the paper's own edge
            e, col = s["edge"]
            f = sk.ImageFilters.Merge([sk.ImageFilters.ColorFilter(sk.ColorFilters.Blend(P.color(col), sk.BlendMode.kSrcIn), sk.ImageFilters.Dilate(e, e)), sk.ImageFilters.Offset(0, 0)])
        if s.get("clay"):                                                        # modelled in clay: the form is taken from the outline, the lamp is up on the left
            k, big = s["clay"]
            body = sk.ImageFilters.Blur(big, big)
            lit = sk.ImageFilters.DistantLitDiffuse(sk.Point3(-.45, -.62, .64), sk.Color(255, 250, 240), big * 1.1, 1.18 * k, body)
            spot = sk.ImageFilters.DistantLitSpecular(sk.Point3(-.45, -.62, .64), sk.Color(255, 255, 255), big * 1.0, .42 * k, 22, body)
            f = sk.ImageFilters.Arithmetic(0, 1, .55, 0, True, sk.ImageFilters.Xfermode(sk.BlendMode.kModulate, sk.ImageFilters.Offset(0, 0), lit), sk.ImageFilters.Xfermode(sk.BlendMode.kSrcIn, sk.ImageFilters.Offset(0, 0), spot))
        if s.get("drop"):
            d, soft, col, a = s["drop"]
            c = P.color(col)
            f = sk.ImageFilters.DropShadow(d * .55, d, soft, soft, sk.ColorSetA(c, int(255 * a)), f)
        if s.get("blur"):
            f = sk.ImageFilters.Blur(s["blur"], s["blur"], sk.TileMode.kDecal, f)
        lay = sk.Paint(Alphaf=alpha)
        lay.setBlendMode(getattr(sk.BlendMode, P.MODE.get(mode, "kSrcOver")))
        if f is not None:
            lay.setImageFilter(f)
        cv.saveLayer(box, lay)
        cv.setMatrix(M)
        q, fs = sk.Paint(AntiAlias=True), []
        if s.get("tint"):
            fs.append(P.recolour(s["tint"], 0))
        if s.get("flat"):                                                        # one tone, with a little of its own light and dark
            c, k = s["flat"]
            r, g, l = (x / 255 for x in (sk.ColorGetR(P.color(c)), sk.ColorGetG(P.color(c)), sk.ColorGetB(P.color(c))))
            row = lambda v: [.3 * k * v, .59 * k * v, .11 * k * v, 0, v * (1 - k * .45)]  # noqa: E731
            fs.append(sk.ColorFilters.Matrix([*row(r), *row(g), *row(l), 0, 0, 0, 1, 0]))
        if s.get("tone"):                                                        # brighter or darker, more or less colour
            e, sat = s["tone"]
            a_ = [(1 - sat) * v for v in (.3, .59, .11)]
            fs.append(sk.ColorFilters.Matrix([(a_[0] + sat) * e, a_[1] * e, a_[2] * e, 0, 0, a_[0] * e, (a_[1] + sat) * e, a_[2] * e, 0, 0, a_[0] * e, a_[1] * e, (a_[2] + sat) * e, 0, 0, 0, 0, 0, 1, 0]))
        if s.get("haze"):                                                        # the air between: what is far takes the colour of the sky
            c, k = s["haze"]
            z = P.color(c)
            fs.append(sk.ColorFilters.Matrix([1 - k, 0, 0, 0, sk.ColorGetR(z) / 255 * k, 0, 1 - k, 0, 0, sk.ColorGetG(z) / 255 * k, 0, 0, 1 - k, 0, sk.ColorGetB(z) / 255 * k, 0, 0, 0, 1, 0]))
        for x in fs:
            q.setColorFilter(x if q.getColorFilter() is None else sk.ColorFilters.Compose(x, q.getColorFilter()))
        cv.drawImageRect(im, src, dst, smooth, q)
        r = sk.Rect.MakeXYWH(-w / 2 - 2, -h / 2 - 2, w + 4, h + 4)
        if s.get("down"):
            n = min(.62, max(.02, s["down"] / h))                                # the same ground again, turned over: no seam
            cv.save()
            cv.translate(0, h - 1)
            cv.scale(1, -max(1, s["down"] / h / n))
            cv.drawImageRect(im, sk.Rect.MakeLTRB(0, im.height() * (1 - n), im.width(), im.height()), sk.Rect.MakeXYWH(-w / 2, h * .5 - h * n, w, h * n), smooth, q)
            cv.restore()
            r = sk.Rect.MakeXYWH(-w / 2 - 2, -h / 2 - 2, w + 4, h + s["down"] + 4)
        if s.get("shade"):                                                       # the side that is away from the light
            c, k, lx, ly = s["shade"]
            z = P.color(c)
            p = sk.Paint(BlendMode=sk.BlendMode.kSrcATop)
            p.setShader(sk.GradientShader.MakeLinear([(lx * w * .5, ly * h * .5), (-lx * w * .5, -ly * h * .5)], [sk.ColorSetA(z, int(255 * k * .12)), sk.ColorSetA(z, int(255 * k))]))
            cv.drawRect(r, p)
        if s.get("rim"):                                                         # the light that runs along its edge
            c, k, dx, dy = s["rim"]
            cv.saveLayer(r, sk.Paint(BlendMode=sk.BlendMode.kSrcATop, Alphaf=k))
            cv.drawImageRect(im, src, dst, smooth, sk.Paint(ColorFilter=sk.ColorFilters.Blend(P.color(c), sk.BlendMode.kSrcIn)))
            cv.drawImageRect(im, src, sk.Rect.MakeXYWH(-w / 2 - dx, -h / 2 - dy, w, h), smooth, sk.Paint(BlendMode=sk.BlendMode.kDstOut))
            cv.restore()
        if s.get("water") and s["water"][3:] == [1]:                             # a rock comes out of the water, it doesn't lie on it
            y0 = -h / 2 + h * s["water"][1]
            z = sk.Paint(BlendMode=sk.BlendMode.kDstIn)
            z.setShader(sk.GradientShader.MakeLinear([(0, y0 - min(h * .16, w * .07)), (0, y0)], [sk.ColorSetARGB(255, 0, 0, 0), sk.ColorSetARGB(0, 0, 0, 0)]))
            cv.drawRect(r, z)
        cv.restore()
        cv.restore()

    # ------------------------------------------------------------- the sky
    def sky(self, i, a):
        """clouds that the light goes through, on a canvas of its own: [light, shade, how much of the sky, seed, sun x, y (0-1), long]"""
        np = self.np
        light, shade, cover, seed, sx, sy, long = a
        d = self.P.arr[i]
        h, w = d.shape[:2]
        n = self.noise(h, w, 520, int(seed), 5, 1 / max(.3, long), 1.0) * .8 + self.noise(h, w, 170, int(seed) + 3, 5, 1 / max(.3, long), 1.0) * .2
        q = np.sort(n[::8, ::8], axis=None)
        lo, hi = float(q[int(q.size * .03)]), float(q[int(q.size * .97)])
        n = (n - lo) / max(1e-4, hi - lo)
        ys = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        k = np.clip((n - (1 - cover)) / .34, 0, 1) * np.clip((1 - ys) * 3.2, 0, 1)
        k = k * k * (3 - 2 * k)
        q = max(3, int(w / 60))
        up = np.clip((n - np.roll(n, (q if sy < .6 else -q, 0), (0, 1))) * 5 + .55, 0, 1)            # the side that looks at the sun is lit
        xs = np.linspace(0, 1, w, dtype=np.float32)[None]
        near = np.exp(-((xs - sx) ** 2 + ((ys - sy) * h / w) ** 2) / .30)
        g = np.clip(up * .75 + near * .5 - k * .22, 0, 1)[..., None]
        c = hexc(np, shade) * (1 - g) + hexc(np, light) * g
        al = (k * .92)[..., None]
        d[..., :3] = c * al
        d[..., 3:] = al * 255

    # ------------------------------------------------------------- the whole picture
    def post(self, name, o, t):
        a = self.P.arr[1]
        s = self.P.s[1]
        s.flushAndSubmit() if hasattr(s, "flushAndSubmit") else None
        a[..., 3] = 255
        getattr(self, "p_" + name, lambda *_: None)(a, o, t)
        self.P.live[1] = None

    def lay(self, a, o, t):
        """grain and dark corners, the last thing on every picture"""
        np = self.np
        h, w = a.shape[:2]
        k = o.get("vig", .25)

        def corners():
            ys, xs = np.linspace(-1, 1, h, dtype=np.float32)[:, None], np.linspace(-1, 1, w, dtype=np.float32)[None]
            return np.clip(1 - k * np.clip((xs ** 2 * .75 + ys ** 2 * .85 - .35), 0, 1.3), 0, 1)
        v, g = self.once(("vig", h, w, k), corners), o.get("grain", 7)
        a[..., :3] = np.clip(a[..., :3] * v[..., None] + (self.dust(h, w, int(t * o.get("gfps", 24))) * g)[..., None], 0, 255)

    def bloom(self, a, k, from_=.62, wide=34, c=None):
        """what is bright shines over its edges"""
        np = self.np
        if k <= 0:
            return
        sc = a.shape[1] / 1080
        x = a[::2, ::2].astype(np.float32)
        l = x[..., :3].max(-1) / 255
        m = np.clip((l - from_) / (1 - from_), 0, 1)[..., None]
        y = np.zeros(x.shape, np.uint8)
        y[..., :3] = x[..., :3] * m * (1 if c is None else hexc(np, c) / 255)
        y[..., 3] = 255
        y = np.ascontiguousarray(y)
        b = self.soft(y, wide * sc / 2)[..., :3].astype(np.float32) * .7 + self.soft(y, wide * sc * 1.7)[..., :3].astype(np.float32) * .6
        b = np.repeat(np.repeat(b, 2, 0), 2, 1)[:a.shape[0], :a.shape[1]] * (k / 255)
        n = b.shape
        f = a[:n[0], :n[1], :3].astype(np.float32)
        a[:n[0], :n[1], :3] = np.clip(255 - (255 - f) * (1 - np.clip(b, 0, 1)), 0, 255)

    def rough(self, a, amp, f, i):
        """the edges are not quite straight: a hand did it"""
        np = self.np
        h, w = a.shape[:2]
        z = w / 1080

        def where():
            u, v = self.noise(h, w, f, i * 2 + 1, 2) - .5, self.noise(h, w, f, i * 2 + 2, 2) - .5
            ys, xs = np.mgrid[0:h, 0:w]
            return (np.clip(ys + (u * 2 * amp * z), 0, h - 1).astype(np.int32) * w + np.clip(xs + (v * 2 * amp * z), 0, w - 1).astype(np.int32)).ravel()
        ix = self.once(("rough", h, w, amp, f, i), where)
        a[:] = a.reshape(-1, 4)[ix].reshape(h, w, 4)

    def lines(self, g, s=1.4, k=1.6, tau=.97, eps=.0, phi=22):
        """the lines that a pen would draw: 1 = paper, 0 = ink"""
        np = self.np
        z = g.shape[1] / 1080
        d = self.soft(g, max(.6, s * z)) - tau * self.soft(g, max(1.0, s * k * z))
        return np.where(d >= eps, 1, 1 + np.tanh(phi * (d - eps))).astype(np.float32)

    def oil(self, a, r):
        """each point takes the colour of its calmest neighbours: strokes of a flat brush"""
        np = self.np
        k = 2 if a.shape[1] > 620 else 1
        x = a[::k, ::k, :3].astype(np.float32)
        r = max(2, round(r * a.shape[1] / 1080 / k))
        h, w = x.shape[:2]
        l = x @ np.array([.299, .587, .114], np.float32)
        p = np.pad(np.concatenate([x, l[..., None], (l * l)[..., None]], -1), ((r + 1, r), (r + 1, r), (0, 0)), "edge").astype(np.float64).cumsum(0).cumsum(1)
        n, best, out = (r + 1) ** 2, None, None

        def box(y0, x0):
            return (p[y0 + r + 1:y0 + r + 1 + h, x0 + r + 1:x0 + r + 1 + w] - p[y0:y0 + h, x0 + r + 1:x0 + r + 1 + w] - p[y0 + r + 1:y0 + r + 1 + h, x0:x0 + w] + p[y0:y0 + h, x0:x0 + w]) / n
        for y0, x0 in ((0, 0), (0, r), (r, 0), (r, r)):
            q = box(y0, x0).astype(np.float32)
            v = q[..., 4] - q[..., 3] ** 2
            if best is None:
                best, out = v, q[..., :3].copy()
            else:
                m = v < best
                best[m], out[m] = v[m], q[..., :3][m]
        if k > 1:
            out = np.repeat(np.repeat(out, k, 0), k, 1)[:a.shape[0], :a.shape[1]]
            y = np.zeros((*out.shape[:2], 4), np.uint8)
            y[..., :3], y[..., 3] = out, 255
            out = self.soft(y, .9)[..., :3]
        a[..., :3] = out[:a.shape[0], :a.shape[1]]

    def warm(self, a, cols, k, keep=0.0, steps=0, gain=1.0, dither=0.0, lo=0.0, hi=1.0):
        """the picture in the look's own colours, dark to light. k: how much; keep: the strongest colours stay by so much"""
        np = self.np
        g = self.grey(a)
        if lo or hi != 1:
            g = np.clip((g - lo) / (hi - lo), 0, 1)
        if gain != 1:
            g = np.clip(g, 0, 1) ** gain
        if dither:
            g = g + self.dust(*g.shape, 3) * dither
        r = self.ramp(cols, 256, steps)[np.clip(g * 255, 0, 255).astype(np.uint8)]
        f = a[..., :3].astype(np.float32)
        if keep:
            c = (f.max(-1) - f.min(-1)) / 255
            k = k * (1 - keep * np.clip((c - .45) / .3, 0, 1))[..., None]
        a[..., :3] = np.clip(f * (1 - k) + r * k, 0, 255)

    def vivid(self, a, sat, gain=1.0):
        np = self.np
        f = a[..., :3].astype(np.float32)
        l = f.mean(-1, keepdims=True)
        a[..., :3] = np.clip((l + (f - l) * sat) * gain, 0, 255)

    def paper(self, h, w, amt=26, seed=1):
        np = self.np
        return self.once(("paper", h, w, amt, seed), lambda: (1 + ((self.noise(h, w, 7, seed, 2) - .5) * .9 + (self.noise(h, w, 260, seed + 1, 3) - .5) * .7 + self.dust(h, w, seed) * .22) * amt / 128).astype(np.float32)[..., None])

    # --- the looks
    def p_cinema(self, a, o, t):
        np = self.np
        self.bloom(a, o.get("bloom", .7) * max(.12, min(1, 1.75 - 2.1 * float(self.grey(a[::16, ::16]).mean()))), .6, 40)      # a bright day needs little
        f = a[..., :3].astype(np.float32) / 255
        f = f + (f * f * (3 - 2 * f) - f) * .45                                  # deeper blacks, softer lights; cool in the dark, warm in the light
        l = f.mean(-1, keepdims=True)
        f = f + (1 - l) ** 2 * hexc(np, o.get("dark", "#10203a")) / 255 * .10 + l ** 2 * (hexc(np, o.get("light", "#ffd9a0")) / 255 - .8) * .10
        a[..., :3] = np.clip(f * 255, 0, 255)

    def p_layers(self, a, o, t):
        self.bloom(a, o.get("bloom", .55), .66, 54)

    def p_gouache(self, a, o, t):
        np = self.np
        i = int(t * 6) % 4
        self.vivid(a, 1.28, 1.06)
        self.warm(a, o["cols"], o.get("k", .5), .8)
        self.rough(a, 5, 34, i)
        self.oil(a, 9)
        h, w = a.shape[:2]
        n = self.noise(h, w, 26, 5, 3, .35, 1.6) - .5                            # the hairs of the brush
        a[..., :3] = np.clip((a[..., :3] * (1 + n[..., None] * .22)) * self.paper(h, w, 16, 2), 0, 255)

    def p_papercut(self, a, o, t):
        np = self.np
        h, w = a.shape[:2]
        self.warm(a, o["cols"], o.get("k", .45), .5)
        a[..., :3] = np.clip(a[..., :3] * self.paper(h, w, 13, 1 + int(t * 6) % 3), 0, 255)

    def screen(self, h, w, deg, cell):
        np = self.np

        def make():
            z = 1080 / w
            ys, xs = np.mgrid[0:h, 0:w].astype(np.float32) * z
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            u, v = (xs * c + ys * s) / cell * math.pi, (-xs * s + ys * c) / cell * math.pi
            return (.5 + (np.cos(u) * np.cos(v)) * .5).astype(np.float32)
        return self.once(("screen", h, w, deg, cell), make)

    def p_riso(self, a, o, t):
        np = self.np
        h, w = a.shape[:2]
        pap, dark, hot = (hexc(np, c) / 255 for c in o["cols"][:3])
        f = a[..., :3].astype(np.float32) / 255
        g = self.grey(a)
        warm = np.clip((f[..., 0] - f[..., 2]) * 1.7 + .12, 0, 1)
        cell, z = o.get("cell", 7.5), w / 1080
        l = self.lines(self.soft(g, 1.0 * z), 2.0, 1.6, .96, .0, 18)
        A = np.clip((np.clip((1 - g) * 1.3 - .28 - warm * .25, 0, 1) - self.screen(h, w, 22, cell)) * 5 * max(.5, z) + .5, 0, 1)
        B = np.clip((np.clip(warm * 1.05 * np.clip(1.25 - np.abs(g - .55) * 1.1, 0, 1) + (g < .28) * .3, 0, 1) - self.screen(h, w, 67, cell)) * 5 * max(.5, z) + .5, 0, 1)
        A = np.maximum(A, (1 - l) * .9)
        i = int(t * 6) % 3
        B = np.roll(B, (round((3 + i) * z), round((-5 + i) * z)), (0, 1))       # the second colour never falls quite on the first
        wear = 1 - np.clip(self.noise(h, w, 9, 3, 2) * 2.2 - 1.45, 0, 1) * .8
        out = pap * (1 - (B * wear)[..., None] * (1 - hot)) * (1 - (A * wear)[..., None] * (1 - dark))
        a[..., :3] = np.clip(out * 255 * self.paper(h, w, 12, 2), 0, 255)

    def p_ink(self, a, o, t):
        np = self.np
        h, w = a.shape[:2]
        i = int(t * 5) % 4
        self.rough(a, 7, 30, i)
        f, g = a[..., :3].astype(np.float32), self.grey(a)
        warm = np.clip(((f[..., 0] - np.maximum(f[..., 1] * .72 + f[..., 2] * .28, 0)) / 255 - .20) / .16, 0, 1)
        n = self.noise(h, w, 90, 4, 4)
        soft = self.soft(g, 5 * w / 1080)
        wash = np.clip((soft - .13) / .50 + (n - .5) * .26, 0, 1)
        q = wash * 3.2
        q = np.floor(q) + np.clip((q - np.floor(q)) * 3.4 - 1.2, 0, 1)                           # three waters of ink, each with its own edge
        wash = np.clip(q / 3.2, .06, 1) * .6 + wash * .4
        l = self.lines(g, 2.0, 1.6, .965, .01, 24)
        v = np.clip(wash * (.35 + .65 * l), 0, 1)
        pap, ink, hot = (hexc(np, c) for c in o["cols"][:3])
        c = ink + (pap - ink) * v[..., None]
        k = (warm * np.clip(g * 1.6, .25, 1) * (.72 + .5 * n))[..., None] * .95
        a[..., :3] = np.clip((c * (1 - k) + hot * (.55 + .45 * v[..., None]) * k) * self.paper(h, w, 26, 3), 0, 255)

    def p_neon(self, a, o, t):
        np = self.np
        h, w = a.shape[:2]
        z = w / 1080
        f, g = a[..., :3].astype(np.float32) / 255, self.grey(a)
        s = self.soft(g, 1.6 * z)
        e = np.hypot(s - np.roll(s, 2, 1), s - np.roll(s, 2, 0))
        e = np.clip(e * 15 / max(.6, z) ** .5 - .12, 0, 1)
        e[:4], e[:, :4] = 0, 0
        c1, c2, c3, base = (hexc(np, c) / 255 for c in o["cols"][:4])
        warm = np.clip((f[..., 0] - f[..., 2]) * 2 + .5, 0, 1)[..., None]
        ys = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        tube = (c1 * warm + c2 * (1 - warm)) * (1 - ys * .35) + c3 * ys * .35
        blink = 1 - .10 * (math.sin(t * 9) > .93)
        body = base * (.5 + .9 * g[..., None]) + f * .16 * g[..., None]
        hot = np.clip((g - .72) / .28, 0, 1)[..., None]
        out = np.clip(body + tube * e[..., None] * 1.5 * blink + (tube * .5 + .5) * hot * .75, 0, 1)
        a[..., :3] = out * 255
        self.bloom(a, 1.05, .36, 26)
        a[..., :3] = np.clip(a[..., :3] * self.once(("scan", h), lambda: (1 - .07 * (np.arange(h) // max(1, round(2 * z)) % 2))[:, None, None].astype(np.float32)), 0, 255)

    def p_poster(self, a, o, t):
        np = self.np
        h, w = a.shape[:2]
        g = self.grey(a)
        l = self.lines(self.soft(g, 1.2 * w / 1080), 2.2, 1.6, .955, .0, 14)
        self.warm(a, o["cols"], o.get("k", .92), .25, len(o["cols"]), .92, .055, .04, .96)
        ink = hexc(np, o["cols"][0])
        k = ((1 - l) * o.get("line", .55))[..., None]
        a[..., :3] = np.clip((a[..., :3] * (1 - k) + ink * k) * self.paper(h, w, 13, 4), 0, 255)
        m = o.get("frame", 34)
        if m:                                                                    # a printed poster has a margin
            z = w / 1080
            b, c = round(m * z), hexc(np, o["cols"][-1])
            a[:b, :, :3] = a[-b:, :, :3] = c
            a[:, :b, :3] = a[:, -b:, :3] = c

    def p_watercolor(self, a, o, t):
        np = self.np
        h, w = a.shape[:2]
        z, i = w / 1080, int(t * 4) % 3
        self.vivid(a, 1.55, 1.05)
        self.warm(a, o["cols"], o.get("k", .35), .7)
        self.rough(a, 9, 60, i)
        self.rough(a, 4, 14, i + 5)
        f = a[..., :3].astype(np.float32) / 255
        y = np.zeros(a.shape, np.uint8)
        y[..., :3], y[..., 3] = a[..., :3], 255
        s = self.soft(np.ascontiguousarray(y), 5 * z)[..., :3].astype(np.float32) / 255
        e = np.clip(np.abs(f - s).max(-1) * 2.6, 0, .6)[..., None]              # the colour gathers at the edge of a wash
        n = self.noise(h, w, 120, 2, 5)[..., None]
        thin = .10 + .40 * n
        c = s * .55 + f * .45
        c = 1 - (1 - c) * (1.0 - thin * .75)                                    # the paper shines through
        c = c * (1 - e * .55) * (1 - (self.noise(h, w, 8, 6, 2)[..., None] - .5) * .16)
        pap = hexc(np, o["cols"][-1]) / 255

        def edge():
            ys, xs = np.linspace(0, 1, h, dtype=np.float32)[:, None], np.linspace(0, 1, w, dtype=np.float32)[None]
            d = np.minimum(np.minimum(xs, 1 - xs) * w, np.minimum(ys, 1 - ys) * h) / w
            return d + (self.noise(h, w, 150, 7, 5) - .5) * .16 + (self.noise(h, w, 22, 8, 3) - .5) * .03
        k = np.clip((self.once(("wedge", h, w), edge) - .045) / .02, 0, 1)
        r = o.get("run", 9)
        if r < 1.3:                                                              # it runs over the wet paper from the middle
            def run():
                ys, xs = np.linspace(-1, 1, h, dtype=np.float32)[:, None], np.linspace(-1, 1, w, dtype=np.float32)[None]
                return np.hypot(xs, ys) * .8 + (self.noise(h, w, 170, 9, 5) - .5) * 1.1
            k = k * np.clip((r / 1.3 * 2.0 - self.once(("run", h, w), run)) / .12, 0, 1)
        k = k[..., None]
        a[..., :3] = np.clip((c * k + pap * (1 - k)) * 255 * self.paper(h, w, 24, 5), 0, 255)

    def p_chalk(self, a, o, t):
        np = self.np
        h, w = a.shape[:2]
        i = int(t * 6) % 3
        self.rough(a, 4, 22, i)
        f, g = a[..., :3].astype(np.float32) / 255, self.grey(a)
        base, line, hot = (hexc(np, c) / 255 for c in o["cols"][:3])
        l = 1 - self.lines(g, 1.9, 1.7, .965, .006, 34)
        l = np.clip(l * 1.7, 0, 1)
        n = np.clip(self.noise(h, w, 6, i + 1, 2) * 2.6 - .45, 0, 1)            # the chalk breaks on the board
        warm = np.clip((f[..., 0] - f[..., 2]) * 2.2 - .15, 0, 1)[..., None]
        z = w / 1080
        ys, xs = np.mgrid[0:h, 0:w]
        hatch = ((xs + ys) / z % 15 < 3.4) if o.get("hatch", True) else np.zeros((h, w), bool)
        fill = (np.clip((g - .42) * 1.3, 0, 1) * hatch * .5 + np.clip(g - .30, 0, 1) * .30)
        k = np.clip(l * (.45 + .75 * n) + fill * n, 0, 1)[..., None]
        out = base * (1 + (self.noise(h, w, 300, 3, 4)[..., None] - .5) * .5) * (1 - k) + (line * (1 - warm) + hot * warm) * k
        if o.get("grid"):
            q = ((xs / z % 60 < 1.4) | (ys / z % 60 < 1.4))[..., None]
            out = out + q * line * .10
        a[..., :3] = np.clip(out * 255, 0, 255)

    def p_clay(self, a, o, t):
        self.warm(a, o["cols"], o.get("k", .25), .7)
        self.bloom(a, .25, .75, 40)
