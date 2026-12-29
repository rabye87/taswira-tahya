"""🎬 10.0 Ten ways to set words, all in the one typeface: how big, how heavy, where they stand, what they stand on and how they come. A film has one of them for all its
words (makhrej_idea.py chooses, never the one of the films before it), so two films don't look like the same template. And six pages for the scenes that have no picture."""
import math
import random

from cine_gfx import arabic, back, between, clamp, light, out, soft

KINDS = ("giant", "thin", "tape", "hollow", "typed", "side", "scatter", "stamp", "block", "card")


def _clean(t):
    return str(t or "").strip()


def _shadow(G, cv, L, x, y, c, hot, al, how, v, step=.06, a=.6):
    G.words(cv, L, x, y, c, hot, al, how=how, v=v, step=step, shade=a)


def draw(G, cv, s, v, d) -> bool:
    """a title, a line, the last words, a place -> drawn in the lettering of this film. False: this one stays with the theme"""
    k, f = s["k"], globals().get("_" + str(G.letter))
    if not f or k not in ("title", "text", "end", "place") or not _clean(s.get("v")):
        return False
    small = k == "place" or k == "text" and s.get("size", 1) <= 1 and len(_clean(s["v"])) > 26
    size = (.5 if k == "place" else .74 if small else 1) * (s.get("size", 1) if s.get("size", 1) < 1 else min(1.25, s.get("size", 1)))
    ink, hot = s.get("c") or G.ink, s["hc"] if s.get("hc") else G.main if light(G.main) > .32 else G.pop if light(G.pop) > .32 else G.pale
    base = {"title": "mid", "text": "mid", "end": "mid", "place": "low"}[k]
    f(G, cv, {**s, "at": s.get("at") or base}, v, d, size, ink, hot)
    if s.get("sub") and k in ("end", "title"):
        u, b = G.u, G.blocks[-1] if G.blocks else (0, G.h * .5, G.w, G.h * .6)
        S = G.lay(s["sub"], 46 * u, 700, G.w * .74, 2)
        q = out((v - .7) / .4)
        if q > 0 and b[3] + 30 * u + S["h"] < G.h * .95:
            if k == "end":
                G.box(cv, G.w / 2 - S["w"] / 2 - 40 * u, b[3] + 26 * u, (S["w"] + 80 * u), S["h"] + 26 * u, G.main, q, 8 * u, .3, count=False)
            G.words(cv, S, G.w / 2, b[3] + 38 * u, (G.dark if light(G.main) > .5 else "#ffffff") if k == "end" else ink, a=q, shade=0 if k == "end" else .7)
    return True


def _cover(G, x0, y0, x1, y1):
    G.blocks.append((x0, y0, x1, y1))


def _giant(G, cv, s, v, d, z, ink, hot):
    """each word on its own line, as wide as the page allows, tight"""
    u, W = G.u, G.w * (.88 if G.tall else .6)
    ws = [w for w in s["v"].split() if w.strip("*")]
    if len(ws) > 4:                                                      # more words: two or three to a line
        n = math.ceil(len(ws) / 3)
        ws = [" ".join(ws[i:i + n]) for i in range(0, len(ws), n)]
    rows = []
    for w in ws:
        L = G.lay(w.replace("*", ""), 330 * u * z, 1000, W, 1, least=.2, lead=1.12)
        rows.append((L, "*" in w))
    h = sum(r[0]["h"] for r in rows)
    most = G.h * .5
    if h > most:
        rows = [(G.lay(w.replace("*", ""), r["px"] * most / h, 1000, W, 1, least=.2, lead=1.12), q) for w, (r, q) in zip(ws, rows)]
        h = sum(r[0]["h"] for r in rows)
    y = G.place(s, h, "mid")
    top, big = y, max(range(len(rows)), key=lambda i: rows[i][0]["px"]) if not any(q for _, q in rows) else -1
    for i, (L, q) in enumerate(rows):
        k = out((v - i * .12) / .45)
        cv.save()
        cv.translate((1 - k) * G.w * (.5 if i % 2 else -.5), 0)
        G.words(cv, L, G.w / 2, y, hot if q or i == big and len(rows) > 1 else ink, hot, a=clamp(k * 1.5), shade=.45)
        cv.restore()
        y += L["h"]
    m = max(r[0]["w"] for r in rows)
    _cover(G, G.w / 2 - m / 2, top, G.w / 2 + m / 2, y)


def _thin(G, cv, s, v, d, z, ink, hot):
    u = G.u
    L = G.lay(s["v"], 132 * u * z, 300, G.w * .8, 4, lead=1.42)
    y = G.place(s, L["h"], "mid")
    w = min(L["w"], 420 * u) * out((v - .2) / 1.2)
    cv.drawRect(G.sk.Rect.MakeXYWH(G.w / 2 - w / 2, y + L["h"] + 26 * u, w, 2.5 * u), G.paint(hot))
    G.words(cv, L, G.w / 2, y, ink, hot, how="fade", v=v, step=.16, shade=.55)
    _cover(G, G.w / 2 - L["w"] / 2, y, G.w / 2 + L["w"] / 2, y + L["h"] + 30 * u)


def _tape(G, cv, s, v, d, z, ink, hot):
    u, r = G.u, random.Random(len(s["v"]) * 7 + 3)
    L = G.lay(s["v"], 118 * u * z, 900, G.w * .76, 4, lead=1.62)
    y, n = G.place(s, L["h"], "mid"), 0
    top, cols = y, [G.main, G.pale, G.pop]
    for row, tw in L["rows"]:
        k, c = out((v - n * .16) / .34), cols[n % 3]
        yy = y + n * L["lead"]
        a = (r.random() - .5) * 5
        cv.save()
        cv.translate(G.w / 2, yy + L["lead"] / 2)
        cv.rotate(a)
        w = (tw + 74 * u) * k
        side = 1 if arabic(s["v"]) else -1
        G.box(cv, side * (tw / 2 + 37 * u) - (w if side > 0 else 0), -L["lead"] * .43, w, L["lead"] * .86, c, 1, 3 * u, .35, count=False)
        if k > .5:
            one = {**L, "rows": [(row, tw)], "h": L["lead"]}
            G.words(cv, one, 0, -L["px"] * .66, G.dark if light(c) > .42 else "#ffffff", G.dark if light(c) > .42 else "#ffffff", a=clamp(k * 2 - 1))
        cv.restore()
        n += 1
    m = max(q[1] for q in L["rows"]) + 80 * u
    _cover(G, G.w / 2 - m / 2, top, G.w / 2 + m / 2, top + L["h"])


def _hollow(G, cv, s, v, d, z, ink, hot):
    """the line of the letters alone; the word that counts is full"""
    u, sk = G.u, G.sk
    t = s["v"] if "*" in s["v"] else (lambda w: " ".join(w[:-1] + ["*" + w[-1] + "*"]))(s["v"].split())
    L = G.lay(t, 176 * u * z, 1000, G.w * .86, 4, lead=1.24)
    y = G.place(s, L["h"], "mid")
    e = max(2, 5 * u * z)
    for n, (row, tw) in enumerate(L["rows"]):
        x0, base = G.w / 2 - tw / 2, y + L["lead"] * n + L["px"] * .98
        for i, w, wx, ww, st in row:
            k = out((v - i * .1) / .5)
            if k <= 0:
                continue
            px, py = x0 + wx, base + (1 - k) * L["px"] * .5
            im, ox, oy, _ = G.word(w, 1000, L["px"])
            big, ex, ey, _ = G.word(w, 1000, L["px"], e)
            opt = sk.SamplingOptions(sk.FilterMode.kLinear)
            q = G.paint("#000000", k * .5)
            q.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, max(1, L["px"] * .07)))
            if st:
                cv.drawImage(big, px + ex, py + ey, opt, q)
                cv.drawImage(im, px + ox, py + oy, opt, G.paint(hot, k))
                continue
            area = sk.Rect.MakeXYWH(px - L["px"], py - L["px"] * 1.6, ww + 2 * L["px"], L["px"] * 2.6)
            cv.saveLayer(area, None)
            cv.drawImage(big, px + ex, py + ey, opt, G.paint(ink, k))
            hole = G.paint("#000000", 1)
            hole.setBlendMode(sk.BlendMode.kDstOut)
            cv.drawImage(im, px + ox, py + oy, opt, hole)
            cv.restore()
    _cover(G, G.w / 2 - L["w"] / 2, y, G.w / 2 + L["w"] / 2, y + L["h"])


def _typed(G, cv, s, v, d, z, ink, hot):
    """on a sheet of paper, one letter after the other"""
    u, t = G.u, s["v"].replace("*", "")
    L = G.lay(t, 92 * u * z, 600, G.w * .68, 5, lead=1.5)
    w, h = L["w"] + 130 * u, L["h"] + 110 * u
    y = G.place(s, h, "mid")
    k = out(v / .4)
    cv.save()
    cv.translate(G.w / 2, y + h / 2 + (1 - k) * 80 * u)
    cv.rotate(-1.6)
    G.box(cv, -w / 2, -h / 2, w, h, G.pale if light(G.pale) > .6 else "#f7f1e3", k, 2 * u, .45, count=False)
    c, side = G.dark if light(G.dark) < .4 else "#1b1b22", "r" if arabic(t) else "l"
    m = light(G.main)
    cv.drawRect(G.sk.Rect.MakeXYWH(-w / 2, -h / 2, 14 * u, h) if side == "l" else G.sk.Rect.MakeXYWH(w / 2 - 14 * u, -h / 2, 14 * u, h), G.paint(G.main if m < .75 else G.pop, k))
    total = max(.6, min(d * .55, len(t) * .055))
    seen, x = int(len(t) * clamp((v - .3) / total)), L["w"] / 2 if side == "r" else -L["w"] / 2
    left = seen
    for n, (row, tw) in enumerate(L["rows"]):
        yy = -h / 2 + 50 * u + n * L["lead"]
        words, pen = sorted(row), x
        for i, wd, wx, ww, st in words:
            if left <= 0:
                break
            part = wd[:left]
            im, ox, oy, adv = G.word(part, 600, L["px"])
            px = pen - adv if side == "r" else pen
            cv.drawImage(im, px + ox, yy + L["px"] * .98 + oy, G.sk.SamplingOptions(G.sk.FilterMode.kLinear), G.paint(c, k))
            step = (adv if part != wd else ww) + L["px"] * .27
            end = px if side == "r" else px + adv
            pen += -step if side == "r" else step
            left -= len(wd) + 1
            if left <= 0 and (v * 2.2) % 1 < .6 or left <= 0 and seen < len(t):
                cv.drawRect(G.sk.Rect.MakeXYWH(end - (12 * u if side == "r" else -6 * u), yy + L["px"] * .22, 6 * u, L["px"] * .95), G.paint(G.main if m < .75 else G.pop))
    cv.restore()
    _cover(G, G.w / 2 - w / 2, y, G.w / 2 + w / 2, y + h)


def _side(G, cv, s, v, d, z, ink, hot):
    """at the edge, beside a thick line"""
    u, rt = G.u, arabic(s["v"])
    L = G.lay(s["v"], 128 * u * z, 900, G.w * (.74 if G.tall else .5), 4, lead=1.24)
    y = G.place(s, L["h"], "mid")
    m, k = 74 * u, out(v / .5)
    x = G.w - m if rt else m
    cv.drawRect(G.sk.Rect.MakeXYWH(x - (14 * u if rt else 0), y - 6 * u, 14 * u, (L["h"] + 26 * u) * k), G.paint(hot))
    for n, (row, tw) in enumerate(L["rows"]):
        q = out((v - .15 - n * .12) / .5)
        if q <= 0:
            continue
        one = {**L, "rows": [(row, tw)], "h": L["lead"]}
        cv.save()
        cv.translate((1 - q) * (160 * u if rt else -160 * u), 0)
        G.words(cv, one, x + (-46 * u if rt else 46 * u), y + n * L["lead"], ink, hot, "r" if rt else "l", a=q, shade=.7)
        cv.restore()
    _cover(G, (x - 50 * u - L["w"]) if rt else x, y, x if rt else x + 50 * u + L["w"], y + L["h"])


def _scatter(G, cv, s, v, d, z, ink, hot):
    """one word huge, the others small before and after it"""
    u, ws = G.u, [w for w in s["v"].split() if w.strip("*")]
    b = next((i for i, w in enumerate(ws) if "*" in w), None)
    if b is None:
        b = max(range(len(ws)), key=lambda i: (len(ws[i]), i))
    rt = arabic(s["v"])
    parts = [(" ".join(ws[:b]), 0), (ws[b].replace("*", ""), 1), (" ".join(ws[b + 1:]), 0)]
    rows = [(G.lay(t.replace("*", ""), (300 if q else 82) * u * z, 1000 if q else 500, G.w * (.9 if q else .8), 1 if q else 2, least=.3, lead=1.24 if q else 1.3), q) for t, q in parts if t]
    h = sum(r[0]["h"] for r in rows)
    y = top = G.place(s, h, "mid")
    m = max(r[0]["w"] for r in rows)
    e = G.w / 2 + (m / 2 if rt else -m / 2)
    seen = False
    for i, (L, q) in enumerate(rows):
        k = back((v - (.05 if q else .35 + i * .15)) / .45)
        if k > .01:
            cv.save()
            side = "c" if q else ("r" if rt else "l") if not seen else ("l" if rt else "r")
            x = G.w / 2 if q else e if not seen else G.w - e
            cv.translate(x, y + L["h"] / 2)
            cv.scale(max(.01, k), max(.01, k))
            G.words(cv, L, 0, -L["h"] / 2, hot if q else ink, hot, side, shade=.6)
            cv.restore()
        seen = seen or bool(q)
        y += L["h"]
    _cover(G, G.w / 2 - m / 2, top, G.w / 2 + m / 2, y)


def _stamp(G, cv, s, v, d, z, ink, hot):
    u = G.u
    L = G.lay(s["v"].replace("*", ""), 128 * u * z, 1000, G.w * .7, 3, lead=1.2)
    w, h = L["w"] + 110 * u, L["h"] + 70 * u
    y = G.place(s, h, "mid")
    k = clamp((v - .08) / .16)
    if k <= 0:
        return
    big, shake = 1 + (1 - soft(k)) * 1.5, math.sin(v * 70) * 7 * u * max(0, 1 - (v - .22) / .2) if v > .22 else 0
    cv.save()
    cv.translate(G.w / 2 + shake, y + h / 2)
    cv.rotate(-6)
    cv.scale(big, big)
    c = hot
    G.box(cv, -w / 2, -h / 2, w, h, G.deep, .78 * k, 16 * u, .3, count=False)
    for g, e in ((0, 9), (18, 3)):
        cv.drawRRect(G.sk.RRect.MakeRectXY(G.sk.Rect.MakeXYWH(-w / 2 + g * u, -h / 2 + g * u, w - 2 * g * u, h - 2 * g * u), 14 * u, 14 * u), G.paint(c, k, Style=G.sk.Paint.kStroke_Style, StrokeWidth=e * u))
    G.words(cv, L, 0, -L["h"] / 2 - 4 * u, c, c, a=k)
    cv.restore()
    _cover(G, G.w / 2 - w / 2, y - 20 * u, G.w / 2 + w / 2, y + h + 20 * u)


def _block(G, cv, s, v, d, z, ink, hot):
    """a deep coloured shadow, like the letters of a shop"""
    u = G.u
    L = G.lay(s["v"], 172 * u * z, 1000, G.w * .84, 4, lead=1.26)
    y = G.place(s, L["h"], "mid")
    c2 = G.main if light(G.main) < .6 else G.pop
    k = out((v - .2) / .7)
    deep = int(13 * k)
    for i in range(deep, 0, -1):
        G.words(cv, L, G.w / 2 + i * 1.5 * u, y + i * 1.5 * u, between(c2, "#000000", .5 if i == deep else .12), between(c2, "#000000", .5 if i == deep else .12), a=clamp(v / .25), how="pop", v=v, step=.07)
    G.words(cv, L, G.w / 2, y, ink, hot, how="pop", v=v, step=.07, stroke=(between(c2, "#000000", .55), 4 * u))
    _cover(G, G.w / 2 - L["w"] / 2, y, G.w / 2 + L["w"] / 2 + 20 * u, y + L["h"] + 20 * u)


def _card(G, cv, s, v, d, z, ink, hot):
    """the card of a silent film: it takes the whole picture"""
    u, k = G.u, clamp(v / .18)
    cv.drawRect(G.sk.Rect.MakeWH(G.w, G.h), G.paint(between(G.deep, "#000000", .45), k))
    m = 56 * u
    for g, e in ((0, 4), (16, 1.6)):
        cv.drawRect(G.sk.Rect.MakeXYWH(m + g * u, m * 1.6 + g * u, G.w - 2 * m - 2 * g * u, G.h - 3.2 * m - 2 * g * u), G.paint(hot, .9 * k, Style=G.sk.Paint.kStroke_Style, StrokeWidth=e * u))
    for x in (m, G.w - m):
        for y in (m * 1.6, G.h - m * 1.6):
            cv.save()
            cv.translate(x, y)
            cv.rotate(45)
            cv.drawRect(G.sk.Rect.MakeXYWH(-17 * u, -17 * u, 34 * u, 34 * u), G.paint(hot, k))
            cv.restore()
    L = G.lay(s["v"], 124 * u * z, 700, G.w * .72, 5, lead=1.46)
    y = G.h / 2 - L["h"] / 2
    G.words(cv, L, G.w / 2, y, ink, hot, how="fade", v=v - .12, step=.09)
    w = 170 * u * out((v - .4) / .8)
    for q in (y - 70 * u, y + L["h"] + 60 * u):
        cv.drawRect(G.sk.Rect.MakeXYWH(G.w / 2 - w / 2, q, w, 3 * u), G.paint(hot, k))
    r = random.Random(int(v * 12))
    for _ in range(5):                                                   # dust and a scratch, as on old film
        x = r.random() * G.w
        cv.drawRect(G.sk.Rect.MakeXYWH(x, r.random() * G.h, 2 * u, 2 * u + r.random() * 26 * u), G.paint("#ffffff", .16 * k))
    _cover(G, m, m * 1.6, G.w - m, G.h - m * 1.6)


# ------------------------------------------------------------------ pages without a picture
def page(G, cv, kind, t, seed=1) -> bool:
    f = globals().get("_p_" + str(kind))
    if not f:
        return False
    f(G, cv, t, random.Random(seed * 13 + 5))
    return True


def _p_shapes(G, cv, t, r):
    """a few big plain forms, moving slowly"""
    W, H, sk = G.w, G.h, G.sk
    cv.drawRect(sk.Rect.MakeWH(W, H), G.paint(G.deep))
    for i in range(6):
        c, x, y, z = (G.main, G.pop, between(G.deep, G.pop, .35), between(G.deep, G.main, .35), G.pale)[r.randrange(5)], r.random() * W, (i + r.random()) / 6 * H, (.14 + r.random() * .22) * max(W, H * .6)
        cv.save()
        cv.translate(x + math.sin(t * .35 + i) * W * .05, y + math.cos(t * .3 + i * 2) * H * .02)
        cv.rotate(r.random() * 360 + t * (6 if i % 2 else -5))
        p = G.paint(c, .92 if i % 2 else .5)
        q = r.randrange(4)
        if q == 0:
            cv.drawCircle(0, 0, z / 2, p)
        elif q == 1:
            cv.drawRect(sk.Rect.MakeXYWH(-z / 2, -z / 2, z, z), p)
        elif q == 2:
            cv.drawArc(sk.Rect.MakeXYWH(-z / 2, -z / 2, z, z), 0, 180, True, p)
        else:
            h = sk.Path()
            h.moveTo(0, -z / 2)
            h.lineTo(z / 2, z / 2)
            h.lineTo(-z / 2, z / 2)
            h.close()
            cv.drawPath(h, p)
        cv.restore()
    cv.drawRect(sk.Rect.MakeWH(W, H), G.paint(G.deep, .34))


def _p_paper(G, cv, t, r):
    """squared paper with a fold and a coffee ring"""
    W, H, u, sk = G.w, G.h, G.u, G.sk
    base = G.pale if light(G.pale) > .6 else "#f4eddc"
    cv.drawRect(sk.Rect.MakeWH(W, H), G.paint(between(base, G.main, .05)))
    p, g, o = G.paint(G.dark if light(G.dark) < .5 else "#223", .10), 72 * u, (t * 5 * u) % (72 * u)
    for i in range(int(W / g) + 2):
        cv.drawRect(sk.Rect.MakeXYWH(i * g - o, 0, 2 * u, H), p)
    for i in range(int(H / g) + 2):
        cv.drawRect(sk.Rect.MakeXYWH(0, i * g - o, W, 2 * u), p)
    cv.drawRect(sk.Rect.MakeWH(W, H), G.grad(G.main, G.main, 0, 0, W, H, .0, .16))
    for i in range(2):
        cv.drawCircle(W * (.2 + .6 * r.random()), H * (.12 + .74 * r.random()), (150 + 90 * r.random()) * u, G.paint(G.main if light(G.main) < .7 else G.pop, .22, Style=sk.Paint.kStroke_Style, StrokeWidth=(9 + 8 * r.random()) * u))


def _p_rays(G, cv, t, r):
    W, H, sk = G.w, G.h, G.sk
    cv.drawRect(sk.Rect.MakeWH(W, H), G.paint(G.main))
    n, c, R = 14, (W * .5, H * .46), math.hypot(W, H)
    dark = between(G.main, G.deep, .38)
    for i in range(n):
        a = i / n * math.tau + t * .09
        p = sk.Path()
        p.moveTo(*c)
        p.lineTo(c[0] + math.cos(a) * R, c[1] + math.sin(a) * R)
        p.lineTo(c[0] + math.cos(a + math.pi / n) * R, c[1] + math.sin(a + math.pi / n) * R)
        p.close()
        cv.drawPath(p, G.paint(dark))
    cv.drawRect(sk.Rect.MakeWH(W, H), G.halo(c[0], c[1], R * .5, G.deep, .55))


def _p_waves(G, cv, t, r):
    W, H, sk = G.w, G.h, G.sk
    cv.drawRect(sk.Rect.MakeWH(W, H), G.grad(between(G.deep, G.pop, .28), G.deep, 0, 0, 0, H))
    for i in range(7):
        p, y0, a = sk.Path(), H * (.28 + i * .11), H * (.018 + .004 * i)
        p.moveTo(0, H)
        for j in range(41):
            x = j / 40 * W
            p.lineTo(x, y0 + math.sin(j / 40 * 7 + t * (.5 + i * .09) + i * 1.3) * a)
        p.lineTo(W, H)
        p.close()
        cv.drawPath(p, G.paint(between(G.main if i % 3 else G.pop, G.deep, .35 + i * .08), .8))


def _p_halftone(G, cv, t, r):
    """a printed page: dots that get bigger towards a corner"""
    W, H, sk, u = G.w, G.h, G.sk, G.u
    cv.drawRect(sk.Rect.MakeWH(W, H), G.paint(G.deep))
    g, cx, cy = 54 * u, W * (.5 + .4 * math.cos(t * .3)), H * (.5 + .36 * math.sin(t * .24))
    for i in range(int(W / g) + 2):
        for j in range(int(H / g) + 2):
            x, y = i * g + (g / 2 if j % 2 else 0), j * g
            z = clamp(1.05 - math.hypot(x - cx, y - cy) / (H * .62)) * g * .62
            if z > 1:
                cv.drawCircle(x, y, z, G.paint(G.main, .85))


def _p_stripes(G, cv, t, r):
    W, H, sk = G.w, G.h, G.sk
    l = [G.deep, between(G.deep, G.main, .5), G.main, G.pop, between(G.pop, G.pale, .5)]
    h = H / 10
    for i in range(12):
        y = (i * h + t * 26 * G.u) % (H + 2 * h) - h
        cv.drawRect(sk.Rect.MakeXYWH(0, y, W, h + 1), G.paint(l[i % 5]))
    cv.drawRect(sk.Rect.MakeWH(W, H), G.paint(G.deep, .45))
