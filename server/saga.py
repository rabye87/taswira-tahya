"""10.6 🎞️ A long film, two to thirty minutes, made in one go. A painter who paints every shot would need four hundred paintings for half an hour; the free one gives some eighty a day. No animation
studio does it that way either. They paint each PERSON in the poses he needs, each PLACE once, empty, and lay them over one another on the table: the same people always, because they are the same drawings.

    book        saga_book.py: the plot, a doctor over it, the chapters, read once more
    kit         portraits, sheets of poses, faces from the waist up with their moods, empty places, and the few strong moments that get a picture of their own
    cut         every figure is taken off its grey ground; its face is measured; its mouths and lids are drawn once and used in the whole film
    voices      everybody speaks his lines; each shot lasts as long as it needs
    table       place, shadow, figures, mouths, weather, words: laid over one another for each of the 24 pictures of a second; the figures change twelve times a second, the camera on every one
    sound       a music for each mood, what one hears at each place, the steps and doors
    joined      chapter after chapter, each one a file: when the server stops in between, what is there stays. The whole film, and the same in pieces that Telegram takes

Nothing is asked of anybody in between: the owner sees the plot and the people first, taps, and gets the film."""
import hashlib
import json
import math
import os
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import anim
import cine as C
import cine_gfx as CG
import cine_sound as CS
import makhrej_shots as SH
import saga_book as SB
import soundlab as SL

SIZE = {"9:16": (720, 1280), "16:9": (1280, 720), "1:1": (960, 960), "4:5": (800, 1000)}
FPS, LONG, LEAST = 24, SH.MOST_SECS, 16                                  # what is longer than a painted film can be; so many pictures at least
KINDS = ((.95, .3, 0), (.5, .4, 0), (.3, 1.7, 0), (.38, -2.4, 0), (0, 0, 1))      # the mouths of an animated film: wide open, half, «ee», «oo», pressed shut. The painted one is the sixth
WIDE = {"pass": 1.1, "leap": 1.5, "run": 1.7, "lie": 2.4, "fight": 1.5, "kneel": 1.4, "sit": 1.4, "point": 1.5, "reach": 1.4, "walk": 1.2, "carry": 1.2}
smooth = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))  # noqa: E731
log = lambda *a: print("[saga]", *a, flush=True)  # noqa: E731


def wanted(w) -> bool:
    """is it a long one? A told thing that lasts longer than five minutes: until there each shot is painted for itself (makhrej_shots.py, makhrej_acts.py)"""
    return (w["hard"].get("asked_secs") or 0) > LONG and w["kind"] in ("story", "other", "poem", "explain") and w["hard"]["hand"] != "draw"


# ------------------------------------------------------------------ what the painter is told
SAYS = {**SB.POSES, **SB.MORE}
GROUND = "on one plain flat light grey ground, without any shadow"


def words_poses(c, l, stuff) -> str:
    who = f"The character is {c['look'].rstrip('.')}, exactly as in reference image 1. {stuff.rstrip('.')}. No text, no letters, no frame."
    if len(l) == 1:
        return f"One single figure, whole from head to feet, {GROUND}: {SAYS[l[0]]}. {who}"
    return f"Animation model sheet: the same character {len(l)} times side by side in one row, each one whole from head to feet, with clear empty space between the figures, {GROUND}. From left to right: " + "; ".join(f"{i + 1}. {SAYS[p]}" for i, p in enumerate(l)) + f". All of them stand on one line and are equally large, the legs and the feet of each one are seen whole, and each one wears and carries exactly the same. {who} No lines between the figures."


def words_bust(c, l, stuff) -> str:
    who = f"The character is {c['look'].rstrip('.')}, exactly as in reference image 1. {stuff.rstrip('.')}. No text, no letters, no frame."
    if len(l) == 1:
        return f"One single character from the waist up, large, turned a little to the right, mouth closed, {SB.MOODS[l[0]]}, reaching down to the lower edge of the picture, {GROUND}. {who}"
    return f"Two separate drawings of the same character side by side, each one large, from the waist up, turned a little to the right, mouth closed, both reaching down to the lower edge of the picture, with clear empty space between them, {GROUND}. On the left: {SB.MOODS[l[0]]}. On the right: {SB.MOODS[l[1]]}. {who}"


HOUR = {"day": "bright daylight", "dusk": "dusk, warm low light and long shadows", "night": "night, moonlight and a few warm lamps", "dawn": "early dawn, pale light and mist", "storm": "a storm, dark clouds, wet and grey"}
OPEN = "The same drawing, only now every mouth is wide open, as of somebody who speaks loudly. Everything else stays exactly as it is in reference image 1: the same figures, the same places, the same eyes, clothes, ground and colours."


def words_place(p, light, stuff) -> str:
    return f"Wide empty place, nobody in it, seen from eye level, a clear free ground in front: {p['look'].rstrip('.')}. Light: {HOUR[light]}. Painted background of an animated film. {stuff.rstrip('.')}. No people, no animals, no text, no letters, no frame."


# ------------------------------------------------------------------ the kit
def _name(*a) -> str:
    return hashlib.sha256(json.dumps(a, ensure_ascii=False).encode()).hexdigest()[:20]


def groups(poses) -> list:
    """poses that go on one sheet: as many as have room side by side"""
    out, room = [], 0
    for p in poses:
        k = WIDE.get(p, 1.0)
        if out and room + k <= 4.2 and len(out[-1]) < 4:
            out[-1].append(p)
            room += k
        else:
            out.append([p])
            room = k
    return out


def paint(r, folder, M, on, only=None) -> dict:
    """the pictures of the kit, each one kept as a file as soon as it is there: {name: (what, a, b, file)}. only: these jobs and no others"""
    b, p, d = r["book"], r["plan"], Path(folder) / "kit"
    d.mkdir(parents=True, exist_ok=True)
    idx = d / "index.json"
    have = json.loads(idx.read_text(encoding="utf-8")) if idx.exists() else {}
    cast, places = {c["id"]: c for c in b["cast"]}, {q["id"]: q for q in b["places"]}
    room = M.GPU.left()
    k = SB.kit(b, room + len(p["faces"]) + len(have))
    jobs = [("poses", i, l) for i, x in k["poses"].items() for q in x for l in groups(q)] + [("bust", i, l) for i, x in k["busts"].items() for l in x] + [("place", q, li) for q, li in k["places"]] + [("key", i, "") for i in k["keys"]]
    jobs = only if only is not None else jobs
    kinds, seen, turn = ("place", "bust", "poses", "key"), {}, {}
    for j in jobs:                                                       # should it end early, three of each kind are there before the fourth of any
        seen[j[0]] = seen.get(j[0], -1) + 1
        turn[_name(*j)] = (seen[j[0]] // 3, kinds.index(j[0]))
    jobs = sorted((j for j in jobs if _name(*j) not in have), key=lambda j: turn[_name(*j)])
    jobs = jobs[:max(0, room - (3 + room // 10 if room > 24 else 0))]    # a few stay for the mouths of the animals and for what went wrong
    done, n, lock = [0], len(jobs), threading.Lock()

    def one(j):
        what, a, l = j
        if M.GPU.left() < 1:
            return None
        seed = p["seed"] + int(_name(*j)[:4], 16) % 9000
        if what in ("poses", "bust"):
            q = SH._paint(M, (words_poses if what == "poses" else words_bust)(cast[a], l, p["stuff"]), "1:1", [p["faces"][a]] if a in p["faces"] else [], seed, cast[a]["look"])
        elif what == "place":
            q = SH._paint(M, words_place(places[a], l, p["stuff"]), "16:9" if p["ratio"] == "16:9" else "1:1", [], seed, places[a]["look"])
        else:
            s = b["shots"][a]
            x = {"frame": "medium", "see": s["see"], "cast": [h["id"] for h in s["on"]], "place": s["place"], "light": HOUR[s["light"]]}
            q = SH._paint(M, SH.described(p, x), p["ratio"], [p["faces"][h["id"]] for h in s["on"] if h["id"] in p["faces"]][:3], seed, s["see"])
        f = _name(*j) + ".jpg"
        if q:
            (d / f).write_bytes(q)
        with lock:                                                       # several are painted at once, one at a time writes down what is there
            done[0] += 1
            on(f"يرسم الشخصيات والبلايص طبقات: {done[0]} من {n}", q)
            if q:
                have[_name(*j)] = [what, a, l, f]
                new = idx.with_suffix(".new")
                new.write_text(json.dumps(have, ensure_ascii=False), encoding="utf-8")
                new.replace(idx)
        return q
    with ThreadPoolExecutor(SH.AT_ONCE) as ex:
        list(ex.map(one, jobs))
    if not any(x[0] == "place" for x in have.values()):
        raise RuntimeError("no pictures left")
    return have


def figures(im, n) -> list:
    """the figures on a sheet, from left to right: [(RGBA, (x, y))]. im: RGB"""
    import cutout
    a = cutout.alpha(im[:, :, ::-1], careful=False)
    m = (a > .5).astype(np.uint8)
    import cv2
    k, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)))
    l = sorted((i for i in range(1, k) if st[i, 4] > .012 * m.size), key=lambda i: -st[i, 4])[:n]
    boxes = [tuple(int(v) for v in st[i, :4]) for i in l]
    if boxes and len(boxes) < n:                                         # two of them touch: cut where the least of them stands
        boxes.sort(key=lambda b: -b[2])
        x, y, w, h = boxes[0]
        if w > h * .55 * (n - len(boxes) + 1):
            c = m[y:y + h, x:x + w].sum(0).astype(np.float32)
            parts = n - len(boxes) + 1
            cuts = [0]
            for q in range(1, parts):
                e, r_ = int(w * q / parts), int(w / parts * .3)
                cuts.append(max(0, e - r_) + int(np.argmin(c[max(0, e - r_):e + r_])))
            cuts.append(w)
            boxes = boxes[1:] + [(x + u, y, v - u, h) for u, v in zip(cuts, cuts[1:]) if v - u > 12]
    out = []
    for x, y, w, h in sorted(boxes):
        g = 14
        x0, y0, x1, y1 = max(0, x - g), max(0, y - g), min(im.shape[1], x + w + g), min(im.shape[0], y + h + g)
        c = im[y0:y1, x0:x1]
        al = a[y0:y1, x0:x1]
        try:                                                             # once more from near: its edge is finer
            al = cutout.alpha(c[:, :, ::-1], careful=False)
        except cutout.Nothing:
            pass
        _, lab_, st_, _ = cv2.connectedComponentsWithStats((al > .35).astype(np.uint8))
        size = st_[1:, 4]
        if not len(size):
            continue
        big = [1 + int(i) for i in np.flatnonzero(size > .3 * size.max())]      # from near one sees that these are two: only a shadow on the ground had held them together
        near = [min(big, key=lambda b: abs(st_[b, 0] + st_[b, 2] / 2 - st_[i, 0] - st_[i, 2] / 2)) if i else 0 for i in range(len(st_))]
        for b_ in big:
            mine = np.isin(lab_, [b_] + [i for i in range(1, len(st_)) if near[i] == b_ and st_[i, 4] >= .12 * st_[b_, 4] and i not in big])      # a hand of the neighbour isn't his
            z = np.where(cv2.dilate(mine.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0, al, 0)
            ys, xs = np.flatnonzero(mine.any(1)), np.flatnonzero(mine.any(0))
            u0, v0, u1, v1 = max(0, xs[0] - 6), max(0, ys[0] - 6), min(z.shape[1], xs[-1] + 7), min(z.shape[0], ys[-1] + 7)
            z, q = z[v0:v1, u0:u1], c[v0:v1, u0:u1]
            out.append((np.dstack([cutout._clean(q[:, :, ::-1], z)[:, :, ::-1], (z * 255 + .5).astype(np.uint8)]), (x0 + int(u0), y0 + int(v0))))
    return sorted(sorted(out, key=lambda o: -int((o[0][..., 3] > 90).sum()))[:n], key=lambda o: o[1][0])


def whole(got, l) -> list:
    """which figures of a sheet stand on their feet: they were ordered on one line, so whose picture ends high above it has no legs"""
    if len(got) < 2:
        return [True] * len(got)
    feet, tall = [at[1] + x.shape[0] for x, at in got], max(x.shape[0] for x, _ in got)
    return [q == "leap" or f > max(feet) - .11 * tall for q, f in zip(l if len(l) == len(got) else [""] * len(got), feet)]


class Fig:
    """one drawing of somebody: its picture, where its face is, the mouths it can have"""
    face = sheet = open = half = cycle = None

    def __init__(self, a, looks="front"):
        self.a, self.looks = a, looks
        ys = np.where((a[..., 3] > 60).any(1))[0]
        xs = np.where((a[..., 3] > 60).any(0))[0]
        self.top, self.foot, self.x0, self.x1 = int(ys[0]), int(ys[-1]) + 1, int(xs[0]), int(xs[-1]) + 1

    def on_ground(self):
        """as a picture on plain grey, for the engines that look at it"""
        al = self.a[..., 3:4].astype(np.float32) / 255
        return (self.a[..., :3] * al + 205 * (1 - al)).astype(np.uint8)

    def rgb(self, mouth, lid):
        """its colours with this mouth and these lids"""
        if self.open is not None:
            return self.open if mouth == 2 else self.half if mouth == 1 and self.half is not None else self.a[..., :3]
        z = self.sheet
        if not z or not (mouth or lid):
            return self.a[..., :3]
        v = self.a[..., :3].copy()                                       # not kept here: a shot keeps the ones it uses, forty figures with all their mouths would fill the server
        x0, y0, x1, y1 = z["box"]
        q = v[y0:y1, x0:x1].astype(np.float32)
        for p, m in ([(z["mouths"][mouth - 1], z["mm"][mouth - 1])] if mouth and mouth <= len(z["mouths"]) else []) + ([(z["lids"][lid - 1], z["lm"][lid - 1])] if lid and lid <= len(z["lids"]) else []):
            al = smooth(m.astype(np.float32) / 85)[..., None]
            q = q * (1 - al) + p * al
        v[y0:y1, x0:x1] = q.clip(0, 255).astype(np.uint8)
        return v


EYE = """These are {n} figures that were cut out of the drawings for an animated film, each with its number above it. Look at each one closely.
They were ordered like this: {l}
is = what it really {what}, one of: {names}.
looks = where he looks or goes: right, left, front (to us) or back (we see his back).
good = false when he has an arm, a hand or a leg too many or too few, when a part of him is cut off at a side, when two figures hang together, or when he isn't the one that was ordered.
ONE JSON: {{"figures":[{{"n":number,"is":"","looks":"right","good":true}}]}}"""
MIRROR = {"right": "left", "left": "right"}


def looked(l, what, r, ask, on) -> list:
    """somebody looks at the figures before they play: [(who, pose, wanted looks, picture, where, sheet)] -> the same, each one named as what it is; what is broken goes"""
    names = SB.MOODS if what == "bust" else SAYS
    look = {c["id"]: c["look"] for c in r["plan"]["cast"]}
    out = []
    from PIL import Image
    for k in range(0, len(l), 10):
        part = l[k:k + 10]
        a = None
        if ask:
            on("يتفرّج في الشخصيات اللي تقصّت، وحدة وحدة")
            ims = [Image.fromarray(Fig(x[3]).on_ground()) for x in part]
            q = EYE.format(n=len(part), what="shows in the face" if what == "bust" else "does", names="; ".join(f"{i} ({w})" for i, w in names.items()), l="; ".join(f"{i + 1}. {x[0]} ({look[x[0]][:70]}): {x[1] or 'not known'}" for i, x in enumerate(part)))
            import makhrej as M
            try:
                a = ask([M._img(SH.sheet(ims, [str(i + 1) for i in range(len(ims))], 520, 5)), {"text": q}], 1200, None)
            except Exception as e:  # noqa: BLE001
                log("eye:", type(e).__name__, str(e)[:80])
        got = {}
        for x in a.get("figures") if isinstance(a, dict) and isinstance(a.get("figures"), list) else []:
            if isinstance(x, dict) and str(x.get("n")).isdigit():
                got[int(x["n"]) - 1] = x
        for i, x in enumerate(part):
            g = got.get(i)
            if g is None:
                out += [x] if x[1] else []                               # nobody looked: what was ordered, where it is certain which one it is
            elif g.get("good") is not False:
                w = str(g.get("looks")).lower()
                out.append((x[0], g["is"] if g.get("is") in names else x[1], w if w in ("right", "left", "front", "back") else x[2], *x[3:]))
    return [x for x in out if x[1]]


def _keep(K, f):
    """the table as plain arrays and one line of JSON: nothing in this file can do anything when it is opened"""
    z, m = {}, {"sig": K["sig"], "figs": [], "busts": [], "places": [], "keys": []}

    def put(v):
        z[f"a{len(z)}"] = np.asarray(v)
        return f"a{len(z) - 1}"
    for what in ("figs", "busts"):
        for (i, p), g in K[what].items():
            m[what].append({"id": i, "pose": p, "a": put(g.a), "looks": g.looks, "face": g.face and [float(v) for v in g.face], "side": float(getattr(g, "side", None) or 0), "open": None if g.open is None else put(g.open), "half": None if g.half is None else put(g.half),
                            "cycle": g.cycle and [put(v) for v in g.cycle], "sheet": g.sheet and {**{k: put(g.sheet[k]) for k in ("mouths", "mm", "lids", "lm")}, "box": [int(v) for v in g.sheet["box"]]}})
    m["places"] = [[a, l, put(v)] for (a, l), v in K["places"].items()]
    m["keys"] = [[int(i), put(v["file"].convert("RGB"))] for i, v in K["keys"].items()]
    half = f.with_name("table.half.npz")
    np.savez(half, meta=np.frombuffer(json.dumps(m).encode(), np.uint8), **z)
    half.replace(f)


def _kept(f, sig):
    """the table as it was kept, if it is the one of these paintings"""
    from PIL import Image
    if not f.exists():
        return None
    try:
        with np.load(f, allow_pickle=False) as z:
            m = json.loads(z["meta"].tobytes())
            if m["sig"] != sig:
                return None
            K = {"sig": sig, "figs": {}, "busts": {}, "places": {(a, l): z[v] for a, l, v in m["places"]}, "keys": {i: {"file": Image.fromarray(z[v])} for i, v in m["keys"]}}
            for what in ("figs", "busts"):
                for q in m[what]:
                    K[what][(q["id"], q["pose"])] = g = Fig(z[q["a"]], q["looks"])
                    g.face, g.side = q["face"], q["side"]
                    g.open, g.half = (None if q[k] is None else z[q[k]] for k in ("open", "half"))
                    g.cycle = q["cycle"] and [z[v] for v in q["cycle"]]
                    g.sheet = q["sheet"] and {**{k: z[q["sheet"][k]] for k in ("mouths", "mm", "lids", "lm")}, "box": q["sheet"]["box"]}
            return K
    except Exception as e:  # noqa: BLE001 - half a file: it is made again
        log("table:", type(e).__name__, str(e)[:80])
        return None


def cut(r, folder, have, M, on, ask=None) -> dict:
    """the pictures of the kit -> what lies on the table: {"figs": {(id, pose): Fig}, "busts": {(id, mood): Fig}, "places": {(place, light): picture}, "keys": {shot: picture}}"""
    f = Path(folder) / "kit" / "table.npz"
    sig = _name(sorted(have))
    K = _kept(f, sig)
    if K:
        return K
    d, K = Path(folder) / "kit", {"sig": sig, "figs": {}, "busts": {}, "places": {}, "keys": {}}
    sheets = [x for x in have.values() if x[0] in ("poses", "bust")]
    for i, b in r["plan"]["faces"].items():
        try:
            l = figures(np.asarray(SH._image(b).convert("RGB")), 1)
            if l:
                K["figs"][(i, "stand")] = Fig(l[0][0])
        except Exception as e:  # noqa: BLE001
            log("portrait", i, type(e).__name__, str(e)[:80])
    again = {}

    def table(sheets):
        found = {"poses": [], "bust": []}
        for n, (what, a, l, name) in enumerate(sheets):
            on(f"يقصّ الشخصيات من الورقة: {n + 1} من {len(sheets)}")
            im = np.asarray(SH.trimmed(SH._image((d / name).read_bytes())).convert("RGB"))
            try:
                got = figures(im, len(l))
            except Exception as e:  # noqa: BLE001 - this sheet can't be used: another pose is taken for it
                log("sheet", a, l, type(e).__name__, str(e)[:80])
                continue
            sure = len(got) == len(l)
            for i, ((x, at), ok) in enumerate(zip(got, whole(got, l) if what == "poses" else [True] * len(got))):      # as many as were ordered: from left to right they are who they should be
                q = l[i] if sure else ""
                if ok:
                    found[what].append((a, q, "right" if what == "bust" or q in ("side", "walk", "pass", "run", "leap", "point", "reach", "carry") else "front", x, at, (name, im)))
        for what, l in found.items():
            for a, q, way, x, at, (name, im) in looked(l, what, r, ask, on) if l else []:
                Z = K["figs" if what == "poses" else "busts"]
                if (a, q) in Z and q != "stand":
                    continue
                Z[(a, q)] = g = Fig(x, way)
                if what == "bust":
                    again.setdefault(name, []).append((g, at, im))
    table(sheets)
    lost = {(what, a, q) for what, a, l, _ in sheets for q in l if (a, q) not in K["figs" if what == "poses" else "busts"]}
    if lost and M.GPU.left() > 6:                                        # what was painted without legs or can't be cut out is painted once more, alone, what is seen most first
        often = {}
        for s in r["book"]["shots"]:
            for h in s["on"]:
                for k in (("poses", h["id"], h["pose"]), ("bust", h["id"], h["mood"])):
                    often[k] = often.get(k, 0) + 1
        jobs = [(what, a, [q]) for what, a, q in sorted(lost, key=lambda k: (-often.get(k, 0), k))][:min(8, M.GPU.left() - 3)]
        was = set(have)
        have.update(paint(r, folder, M, on, jobs))
        table([x for k, x in have.items() if k not in was])
        K["sig"] = _name(sorted(have))
    for what, a, l, name in have.values():
        if what == "place":
            K["places"][(a, l)] = np.asarray(SH.whole(SH.trimmed(SH._image((d / name).read_bytes())))[0].convert("RGB"))
        elif what == "key":
            im, two = SH.whole(SH.trimmed(SH._image((d / name).read_bytes())))
            K["keys"][a] = {"file": SH.half(im) if two else im}
    steps(K, on)
    _faces(K, folder, on)
    _beasts(r, K, again, M, on)
    _keep(K, f)
    return K


def steps(K, on):
    """10.6 who walks: the two drawings of his steps, and between them the one that nobody painted (the in-between engine). Four drawings go round: long step, between, passing, between"""
    import cv2
    for (i, p), g in list(K["figs"].items()):
        o = K["figs"].get((i, SB.STEP.get(p, "")))
        if o is None:
            continue
        try:
            H = g.foot - g.top
            k = H / max(1, o.foot - o.top)
            if not .7 < k < 1.45:                                        # the two were not drawn at one size
                continue
            mid = lambda f, q=1.0: (lambda a: float((a.sum(0) * np.arange(a.shape[1])).sum() / max(1.0, a.sum())) * q)(f.a[f.top:f.top + int((f.foot - f.top) * .45), :, 3].astype(np.float32))  # noqa: E731 - where the upper body is: it stays, the legs go
            w = int(max(g.a.shape[1], o.a.shape[1] * k) * 1.25) // 2 * 2
            h = int(H * 1.10)

            def put(f, q):
                m = np.float32([[q, 0, w / 2 - mid(f, q)], [0, q, h - 6 - f.foot * q]])
                x = f.a[..., :4].astype(np.float32)
                x[..., :3] *= x[..., 3:4] / 255
                x = cv2.warpAffine(x, m, (w, h), flags=cv2.INTER_AREA if q < 1 else cv2.INTER_LINEAR)
                return x[..., :3] + 205 * (1 - x[..., 3:4] / 255), x[..., 3]
            if o.looks == MIRROR.get(g.looks):
                o = Fig(np.ascontiguousarray(o.a[:, ::-1]), g.looks)
            (a, x), (b, y) = put(g, 1.0), put(o, k)
            three = lambda v: np.repeat(v[..., None], 3, 2).clip(0, 255).astype(np.uint8)  # noqa: E731
            c = anim.between(a.clip(0, 255).astype(np.uint8), b.clip(0, 255).astype(np.uint8), .5).astype(np.float32)
            z = anim.between(three(x), three(y), .5).astype(np.float32).mean(2)
            z = np.clip((z - 60) * 255 / 150, 0, 255)

            def back(v, q):
                e = np.maximum(q[..., None] / 255, .02)
                return np.dstack([np.clip((v - 205 * (1 - e)) / e, 0, 255), q]).astype(np.uint8)
            K["figs"][(i, p)] = Fig(back(a, x), g.looks)
            K["figs"][(i, p)].cycle = [K["figs"][(i, p)].a, back(c, z), back(b, y), back(c, z)]
        except Exception as e:  # noqa: BLE001 - he walks with one drawing
            log("steps", i, p, type(e).__name__, str(e)[:80])


def _faces(K, folder, on):
    """the faces are measured, and each one gets its mouths and lids, once for the whole film"""
    import lipsync as L
    import neural_lipsync as N
    from PIL import Image
    l = [("busts", k, g) for k, g in K["busts"].items()] + [("figs", k, g) for k, g in K["figs"].items() if k[1] in ("stand", "point", "sit", "reach", "carry", "fight", "cheer")]
    if not l or not anim.on_():
        return
    d = Path(folder) / "kit" / "faces"
    d.mkdir(parents=True, exist_ok=True)
    try:
        L.ensure_models()
        name = []                                                        # kept under what is on the picture: after a repair another figure may have this number
        for i, (w, _, g) in enumerate(l):
            Image.fromarray(g.on_ground()).save(d / f"{i}.png", compress_level=1)
            name.append(hashlib.sha256(g.a.tobytes() + w.encode()).hexdigest()[:20])
        for x in anim._child(N, str(d), {"find": True, "shots": [{"i": i, "file": str(d / f"{i}.png"), "face": []} for i in range(len(l))]}, 240):
            g = l[x["i"]][2]
            if x["faces"]:
                g.face, g.side = x["faces"][0]
        # what is seen large comes first
        todo = sorted((i for i, (w, _, g) in enumerate(l) if g.face and g.side < .62), key=lambda i: (l[i][0] != "busts", i))
        if not todo:
            return
        N.ensure_models()
        shots = [{"i": i, "file": str(d / f"{i}.png"), "face": l[i][2].face, "wav": "", "at": 0, "secs": .2, "kinds": KINDS if l[i][0] == "busts" else KINDS[:2], "out": str(d / f"{name[i]}.npz")} for i in todo]
        n = 0
        for x in anim._child(N, str(d), {"shots": [s for s in shots if not os.path.exists(s["out"])], "most": 2700}, 2900):
            n += 1
            on(f"يرسم الأفمام والعينين متاع كل شخصية: {n} من {len(shots)}")
            log(json.dumps(x))
        for s in shots:
            if os.path.exists(s["out"]):
                with np.load(s["out"], allow_pickle=False) as z:
                    l[s["i"]][2].sheet = {**{k: z[k] for k in ("mouths", "mm", "lids", "lm")}, "box": [int(v) for v in z["box"]]}
    except Exception as e:  # noqa: BLE001 - without mouths it is a film with a teller
        log("faces:", type(e).__name__, str(e)[:160])


def _beasts(r, K, again, M, on):
    """who has a muzzle or a beak is painted once more with an open mouth: the engine knows only human faces"""
    talk = {s["who"] for s in r["book"]["shots"]}
    who = {id(g): k[0] for k, g in K["busts"].items()}
    l = [(n, x) for n, x in again.items() if any(g.sheet is None and who.get(id(g)) in talk for g, _, _ in x)]
    if not l or M is None or not M.GPU:
        return
    on("يرسم الفمّ المحلول متاع الحيوانات")

    def one(x):
        im = x[1][0][2]
        from PIL import Image
        b = SH._paint(M, OPEN, "1:1", [SH._bytes(Image.fromarray(im), 93)], 4711, "the same character with an open mouth") if M.GPU.left() > 0 else None
        if not b:
            return
        p, al = anim.same_place(im, np.asarray(SH.trimmed(SH._image(b)).convert("RGB")))
        for g, (x0, y0), _ in x[1]:
            h, w = g.a.shape[:2]
            m = al[y0:y0 + h, x0:x0 + w]
            if g.sheet is None and .002 < float((m > .3).mean()) < .3:
                g.open = p[y0:y0 + h, x0:x0 + w].copy()
                try:
                    g.half = anim.between(g.a[..., :3], g.open, .5)
                except Exception as e:  # noqa: BLE001
                    log("between:", type(e).__name__, str(e)[:80])
    with ThreadPoolExecutor(SH.AT_ONCE) as ex:
        list(ex.map(one, l))


# ------------------------------------------------------------------ the voices
def speak(r, folder, say, on) -> dict:
    """every line -> its sound, kept as files: {shot: samples}"""
    import actor
    b, p, d = r["book"], r["plan"], Path(folder) / "voice"
    d.mkdir(parents=True, exist_ok=True)
    who = SH.voices_of({"cast": b["cast"], "scenes": b["shots"]}, r["w"], r.get("design") or {})
    p["voices"] = who
    say = actor.tongued(say, r["w"]["lang"]) if say else None
    l = [i for i, s in enumerate(b["shots"]) if s["say"]]
    out, done = {}, [0]

    def one(i):
        s = b["shots"][i]
        v, k = who.get(s["who"]) or who["narrator"]
        f = d / f"{_name(s['say'], v, k)}.npy"
        if not f.exists():
            if not say:
                return
            try:
                x = SH.pitched(CS.read(say(s["say"], v, 1.0 / k)), k)
            except ValueError:
                return
            q = np.flatnonzero(np.abs(x) > .012)
            x = x[max(0, q[0] - 300):q[-1] + 1200] if len(q) else x
            np.save(f, (np.clip(x, -1, 1) * 32767).astype(np.int16))
        out[i] = np.load(f, allow_pickle=False)
        done[0] += 1
        if done[0] % 4 == 0:
            on(f"كل شخصية تحكي بصوتها: {done[0]} من {len(l)} جملة")
    for i in l:
        one(i)
    return out


def heard(r, K, folder, V, on) -> dict:
    """which mouth is there at each picture of a line, for those whose faces have mouths: {shot: numbers}"""
    import neural_lipsync as N
    from scipy.signal import resample_poly
    b, out = r["book"], {}
    can = {k[0] for k, g in {**K["busts"], **K["figs"]}.items() if g.sheet}
    d = Path(folder) / "voice"
    todo = []
    for i, x in V.items():
        if b["shots"][i]["who"] in can:
            f = d / f"{hashlib.sha256(x.tobytes()).hexdigest()[:20]}"
            if not f.with_suffix(".lip.npy").exists():
                np.save(f.with_suffix(".16.npy"), resample_poly(x.astype(np.float32) / 32768, 160, 441).astype(np.float32))
                todo.append({"i": i, "wav": str(f.with_suffix(".16.npy")), "secs": len(x) / CS.RATE, "out": str(f.with_suffix(".lip.npy"))})
            out[i] = f.with_suffix(".lip.npy")
    if todo:
        on("يسمع كل جملة ويختار الفمّ متاع كل حرف")
        try:
            for x in anim._child(N, str(d), {"lines": todo, "kinds": KINDS}, 1500):
                if x["i"] % 40 == 0:
                    on(f"يسمع كل جملة ويختار الفمّ متاع كل حرف: {x['i']} من {len(b['shots'])}")
        except Exception as e:  # noqa: BLE001
            log("lips:", type(e).__name__, str(e)[:120])
        for x in todo:
            Path(x["wav"]).unlink(missing_ok=True)
    return {i: np.load(f, allow_pickle=False) for i, f in out.items() if f.exists()}


def louds(x) -> np.ndarray:
    """how loud a line is at each twelfth of a second, 0 to 1"""
    h = CS.RATE // 12
    e = np.array([math.sqrt(float((x[k * h:(k + 1) * h].astype(np.float32) ** 2).mean()) + 1e-9) for k in range(max(1, len(x) // h))])
    return np.clip(e / max(1.0, float(np.percentile(e, 92))), 0, 1)


def times(b, V, secs) -> None:
    """how long each shot lasts: s["d"], when its voice begins: s["v0"]. The chapters begin with their name"""
    sh = b["shots"]
    here = lambda i: (sh[i]["place"], sh[i]["light"], sh[i]["chapter"])  # noqa: E731
    lead, tail = [], []
    for i, s in enumerate(sh):
        first, last = not i or here(i) != here(i - 1), i == len(sh) - 1 or here(i) != here(i + 1)
        lead.append(.55 if first else .12 if sh[i - 1]["who"] == s["who"] else .2)
        tail.append((.95 if last else .22) + (.35 if s["size"] == "key" else 0))
        s["first"] = first
    need = [max(1.4, len(V[i]) / CS.RATE + lead[i] + tail[i]) if i in V else (3.2 if sh[i]["size"] in ("key", "wide") else 2.2) for i in range(len(sh))]
    room = secs - sum(need) - (CARD * len(b["chapters"]) if len(b["chapters"]) > 1 else 0) - TITLE - END
    add = [0.0] * len(sh)
    if room > 0:                                                         # what is left is breath: where a scene opens and closes, and in the strong pictures
        by = [(3 if s["size"] in ("key", "wide") else 1) + (2 if s["first"] else 0) for s in sh]
        add = [min(1.6 if s["size"] in ("key", "wide") else .7, room * q / sum(by)) for s, q in zip(sh, by)]
    for i, s in enumerate(sh):
        s["d"] = round((need[i] + add[i]) * FPS) / FPS
        s["v0"] = lead[i] + add[i] * .3


CARD, TITLE, END = 2.4, 3.4, 3.2


# ------------------------------------------------------------------ the table
def tone(im, light, was):
    """a place at another hour than the one it was painted at"""
    if light == was:
        return im
    k = {"day": (1.0, 1.0, 1.0, 0), "dusk": (1.02, .80, .68, 0), "night": (.34, .44, .72, -4), "dawn": (.92, .88, .95, 8), "storm": (.55, .62, .70, 0)}
    a, b = np.array(k[was][:3]), np.array(k[light][:3])
    x = im.astype(np.float32) * np.clip(b / a, .3, 2.2)
    g = x.mean(2, keepdims=True)
    x = g + (x - g) * (.8 if light in ("night", "storm") else 1)
    return x.clip(0, 255).astype(np.uint8)


class Shot:
    """one shot on the table: frame(t) -> its picture at that moment, h x w x 3"""

    def __init__(self, K, s, W, H, side, lips, x, seed, twos=True, tall=None):
        import cv2
        self.cv2, self.s, self.W, self.H, self.d, self.twos = cv2, s, W, H, s["d"], twos
        self.lips, self.loud, self.v0 = lips, louds(x) if x is not None else None, s.get("v0", 0)
        self.r = np.random.default_rng(seed)
        self.tall, self.m = H > W, tall or {}
        self.cam = ("push", "left", "push", "right", "pull")[seed % 5] if s["size"] != "close" else "push"
        self.key = None
        if s["size"] == "key" and s.get("n") in K["keys"]:
            q = K["keys"][s["n"]]
            import toon
            if q.get("reel") or toon.on_():                              # 10.8 its clean drawings, one after the other; or the painting alone under the camera, never bent
                z = q.get("reel")
                self.key = toon.Flip({"file": q["file"], "reel": {**z, "seq": toon.order(z, self.d, (x, self.v0) if x is not None else None, seed)} if z else None}, W, H, "film", self.d)
                return
            if "depth" not in q:
                q["depth"] = SH.distance(q["file"])
            self.key = anim.Cel({"file": q["file"], "depth": q["depth"], "life": 1.0, "act": q.get("act")}, W, H, "film", self.d, twos=twos)
            return
        size = s["size"] if s["size"] != "key" else "full"
        figs = self._who(K, s, size, side)
        self.size = size = "full" if size in ("medium", "close", "two") and figs and all(g[1] for g in figs) and not any(self._head(g[0]) for g in figs) else size
        self._place(K, s, size, side)
        self.figs = [self._stand(g, full, i, len(figs), size, side) for i, (g, full) in enumerate(figs)][::-1]      # who speaks lies on top
        self.air = "rain" if s["light"] == "storm" else next((a for q, a in ((r"snow|ثلج", "snow"), (r"firefl|\bnight\b.*(?:forest|garden|field)", "fireflies"), (r"forest|garden|attic|barn|desert|dust|old|field|hill", "dust")) if re.search(q, (s.get("where") or "") + " " + s["see"], re.I)), "")
        n = {"rain": 190, "snow": 120, "fireflies": 16, "dust": 26}.get(self.air, 0)
        self.p = self.r.uniform(0, 1, (n, 4)).astype(np.float32)

    # who stands here, in which drawing
    def _who(self, K, s, size, side):
        out = []
        on = s["on"][:1] if size in ("medium", "close") else s["on"]
        for h in on:
            g, full = None, True
            if size in ("medium", "close", "two"):
                l = [K["busts"][k] for k in K["busts"] if k[0] == h["id"]]
                g = K["busts"].get((h["id"], h["mood"])) or next((x for x in l if x.sheet or x.open is not None), l[0] if l else None)
                full = g is None
            if g is None:
                p = "walk" if h["moves"] and h["pose"] not in ("run", "carry") else h["pose"]
                near = {"walk": ("side", "run"), "run": ("walk", "side"), "side": ("walk",), "point": ("reach", "stand"), "reach": ("point",), "kneel": ("sit", "cower"), "cower": ("kneel", "sit"), "sit": ("kneel",), "lie": ("sit",), "cheer": ("stand",), "fight": ("stand",), "carry": ("walk",), "back": ("side",), "stand": ("side",)}
                g = next((K["figs"][(h["id"], q)] for q in (p, *near.get(p, ()), "stand", *SB.POSES) if (h["id"], q) in K["figs"]), None)
            if g is not None:
                out.append((g, full))
        return out

    def _head(self, g):
        return g.face is not None

    def _place(self, K, s, size, side):
        cv2, W, H = self.cv2, self.W, self.H
        im = K["places"].get((s["place"], s["light"]))
        if im is None:
            k = next((k for k in K["places"] if k[0] == s["place"]), None) or next(iter(K["places"]))
            im = tone(K["places"][k], s["light"], k[1])
        z = {"wide": 1.0, "full": 1.18, "two": 1.45, "medium": 1.6, "close": 2.1}[size]
        k = max(W / im.shape[1], H / im.shape[0]) * z * 1.10
        cx = {0: .36, 1: .64}.get(side.get(s["on"][0]["id"], 0) if s["on"] else 0, .5) if size not in ("wide", "full") else .5
        cy = .5 if size == "wide" else .56 if size == "full" else .46
        big = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)
        w, h = int(W * 1.12), int(H * 1.12)
        x, y = int(np.clip(cx * big.shape[1] - w / 2, 0, max(0, big.shape[1] - w))), int(np.clip(cy * big.shape[0] - h / 2, 0, max(0, big.shape[0] - h)))
        big = big[y:y + h, x:x + w]
        blur = {"wide": 0, "full": .0011, "two": .0035, "medium": .0045, "close": .009}[size] * max(W, H)
        self.bg = cv2.GaussianBlur(big, (0, 0), blur) if blur > .5 else big
        m = self.bg[h // 4:h * 3 // 4].reshape(-1, 3).mean(0)
        g = float(m.mean())
        self.lit = np.clip((m / max(1, g)) ** .55 * np.clip((g / 112) ** .45, .5, 1.1), .4, 1.25).astype(np.float32)      # the figures stand in the light of the place
        t = self.bg.astype(np.float32).mean(2)
        self.dark = float(np.percentile(t[::4, ::4], 3))
        self.sun = 1 if t[:, w // 2:].mean() > t[:, :w // 2].mean() else -1
        self.shine = np.clip(m * 1.5 + 40, 0, 255).astype(np.float32)

    def _stand(self, g, full, i, n, size, side):
        """where it stands and how large, its drawing made ready at that size"""
        cv2, W, H, s = self.cv2, self.W, self.H, self.s
        h = s["on"][i]
        tall = g.foot - g.top
        face = (g.face[3] - g.face[1]) / 100 * g.a.shape[0] if g.face else tall * (.17 if full else .42)
        sd = side.get(h["id"], i % 2)
        if size in ("wide", "full"):
            t = {"wide": .33 if self.tall else .52, "full": .60 if self.tall else .84}[size] * H
            m = [self.m.get(q["id"], 1.7) for q in s["on"]]
            t *= max(.34, (self.m.get(h["id"], 1.7) / max(m)) ** .85) * (.86 if n == 1 and m[0] < 1.4 and size == "full" else 1)      # a child beside a man is a child
            low = {"sit": .62, "kneel": .66, "cower": .6, "lie": .30, "run": .92, "fight": .95}.get(h["pose"], 1.0)
            k = t * low / tall if full else t * .6 / tall
            if h["pose"] == "lie":
                k = min(k, t * .95 / max(1, g.x1 - g.x0))
            foot = {"wide": .80, "full": .90}[size] * H + i * .012 * H * (1 if size == "wide" else 1.4)
            xs = {1: (.5,), 2: (.30, .72), 3: (.20, .80, .5)}[min(3, n)] if size == "wide" or not self.tall else {1: (.5,), 2: (.28, .73), 3: (.18, .82, .5)}[min(3, n)]
            x = xs[i] if n > 1 and sd == i % 2 else xs[(1, 0, 2)[i]] if n > 1 else {0: .42, 1: .58}[sd] if h["moves"] else .5
        else:
            f = {"medium": .165 if self.tall else .30, "close": .285 if self.tall else .50, "two": .118 if self.tall else .25}[size] * H * (1 if not i else .94)
            k = min(f / max(8, face), (1.35 if size != "two" else .74) * W / max(1, g.x1 - g.x0) if self.tall else 9)
            k = max(k, (.52 if size != "two" else .40) * H / tall * (1 if not full else .0))
            foot = H * 1.02 if (g.foot - g.top) * k > H * .45 and not full else H * .98
            if size == "close" or full:                                  # the eyes stand on the upper third
                eye = ((g.face[1] * .62 + g.face[3] * .38) / 100 * g.a.shape[0] if g.face else g.top + face * .5)
                foot = max(H * (.40 if self.tall else .44) + (g.foot - eye) * k, H * 1.02)
            if size == "two" and not full:                               # and looks up at him
                m = [self.m.get(q["id"], 1.7) for q in s["on"]]
                foot += H * .16 * (1 - max(.4, self.m.get(h["id"], 1.7) / max(m)))
            x = {"two": (.27, .74)[sd] if self.tall else (.30, .70)[sd], "medium": (.45, .55)[sd] if self.tall else (.38, .62)[sd], "close": .5}[size]
        flip = g.looks == ("right" if sd == 1 else "left")               # who stands on the left looks to the right, and goes there
        up = 1.08
        q = lambda v: cv2.resize(v, None, fx=k * up, fy=k * up, interpolation=cv2.INTER_AREA if k * up < 1 else cv2.INTER_CUBIC)  # noqa: E731
        al = q(g.a[..., 3])
        w_ = al.shape[1]
        ink = g.a[::3, ::3][g.a[::3, ::3, 3] > 200][:, :3].mean(1)
        ink = float(np.percentile(ink, 3)) if len(ink) > 50 else 0.0      # its black is as black as that of the place: each sheet is painted with an ink of its own
        ink = max(0.0, min(60.0, (ink - self.dark) * .85))
        rim = np.clip(al.astype(np.float32) - np.roll(al, -self.sun * (-1 if flip else 1) * max(2, W // 240), 1), 0, 255) / 255
        rim = cv2.GaussianBlur(rim, (0, 0), 1.2)[..., None] * .42
        return {"g": g, "q": q, "al": al, "ink": ink, "rim": rim, "flip": flip, "k": 1 / up, "x": x * W, "foot": foot, "ax": ((g.x0 + g.x1) / 2) * k * up, "ay": g.foot * k * up, "h": tall * k, "w": w_, "id": h["id"], "moves": h["moves"], "pose": h["pose"], "talks": h["id"] == s["who"], "size": size,
                "ph": self.r.uniform(0, 6.28, 4), "blink": anim_blinks(self.d, self.r), "made": {}, "full": full, "dir": -1 if sd == 1 else 1}

    def _drawing(self, f, mouth, lid):
        """this figure with this mouth and these lids (or at this moment of its step: lid = -1), in the light of the place, ready to be laid down (its colours times how much it covers)"""
        if (mouth, lid) not in f["made"]:
            step = f["g"].cycle[mouth] if lid < 0 else None
            al = f["q"](step[..., 3]) if lid < 0 else f["al"]
            v = f["q"](step[..., :3] if lid < 0 else f["g"].rgb(mouth, lid)).astype(np.float32)
            v = np.maximum(0, v - f["ink"]) * (255 / (255 - f["ink"])) * self.lit
            v = v * (1 - f["rim"]) + self.shine * f["rim"] if lid >= 0 else v
            a = al[..., None].astype(np.float32) / 255
            o = np.dstack([v * a, al]).clip(0, 255).astype(np.uint8)
            f["made"][(mouth, lid)] = np.ascontiguousarray(o[:, ::-1]) if f["flip"] else o
        return f["made"][(mouth, lid)]

    def camera(self, t):
        """-> (zoom, dx, dy) of what lies at the depth of the figures"""
        k, W = CG.soft(min(1, t / max(.1, self.d))), self.W
        z, x = {"push": (1 + .055 * k, 0), "pull": (1.055 - .055 * k, 0), "left": (1.03, (.5 - k) * .055 * W), "right": (1.03, (k - .5) * .055 * W)}[self.cam]
        return z, x + .0022 * W * math.sin(t * .9), .0018 * W * math.sin(t * .7 + 1)

    def frame(self, t):
        cv2, W, H = self.cv2, self.W, self.H
        if self.key is not None:
            return self.key.at(self.cam, min(1, t / self.d), 1.0, t)
        z, x, y = self.camera(t)
        zb = 1 + (z - 1) * .45                                           # what is far moves less
        bw, bh = self.bg.shape[1], self.bg.shape[0]
        m = np.float32([[zb, 0, W / 2 - bw / 2 * zb + x * .42], [0, zb, H / 2 - bh / 2 * zb + y * .4]])
        out = cv2.warpAffine(self.bg, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        u = math.floor(t * 12 + 1e-6) / 12 if self.twos else t
        for f in self.figs:
            self._lay(out, f, u, z, x, y)
        return self._weather(out, t)

    def _lay(self, out, f, t, z, x, y):
        cv2, W, H, p = self.cv2, self.W, self.H, f["ph"]
        v = t - self.v0
        loud = float(self.loud[int(v * 12)]) if f["talks"] and self.loud is not None and 0 <= v < len(self.loud) / 12 else 0.0
        mouth = 0
        if f["g"].sheet and loud > 0 and self.lips is not None:
            mouth = int(self.lips[min(int(v * 25), len(self.lips) - 1)])
            mouth = mouth if mouth <= len(f["g"].sheet["mouths"]) else 0 if mouth == 5 else 2
        elif f["g"].open is not None and loud > .12:
            mouth = 2 if loud > .5 + .12 * (int(t * 12) % 2) else 1
        lid = int(f["blink"][min(int(t * 12), len(f["blink"]) - 1)]) if f["g"].sheet else 0
        near = f["size"] not in ("wide", "full")
        go = f["moves"] and not near
        im = self._drawing(f, int(t * 12 / (1 if f["pose"] == "run" else 2)) % 4, -1) if go and f["g"].cycle else self._drawing(f, mouth, lid)
        deg = (.55 if near else .35) * math.sin(t * 1.1 + p[0]) + (loud * .9 * math.sin(t * 5.3 + p[1]) if f["talks"] else 0)
        sy = 1 + (.0055 if near else .007) * math.sin(t * 1.75 + p[2]) + loud * .006
        dx = dy = 0.0
        if go:
            fast = 1.9 if f["pose"] == "run" else 1.0
            way = min(.62 * W, self.d * .15 * f["h"] * 1.9 * fast)
            dx = f["dir"] * way * (t / self.d - .5)
            step = abs(math.sin(t * math.pi * 2.0 * (1.35 if fast > 1 else 1)))
            dy, deg = -step * .018 * f["h"] * fast, deg + 1.4 * fast * math.sin(t * math.pi * 2.0)
        if f["pose"] in ("cheer", "fight") and not near:
            dy -= abs(math.sin(t * 6)) * .02 * f["h"]
        if f["pose"] == "cower" and not near:
            dx += math.sin(t * 38) * .003 * f["h"]
        k = f["k"] * z
        ax, ay = (f["w"] - f["ax"] if f["flip"] else f["ax"]), f["ay"]
        X, Y = W / 2 + (f["x"] - W / 2) * z + x + dx, H / 2 + (f["foot"] - H / 2) * z + y + dy
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        m = np.float32([[c * k, s * k * sy, 0], [-s * k, c * k * sy, 0]])
        m[:, 2] = (X - m[0, 0] * ax - m[0, 1] * ay, Y - m[1, 0] * ax - m[1, 1] * ay)
        if not near:                                                     # his shadow holds him on the ground
            sw, sh = f["h"] * (.24 if f["pose"] != "lie" else .8) * z, f["h"] * .035 * z
            x0, x1, y0, y1 = int(max(0, X - sw * 1.6)), int(min(W, X + sw * 1.6)), int(max(0, Y - dy - sh * 2.4)), int(min(H, Y - dy + sh * 2.4))
            if x1 - x0 > 4 and y1 - y0 > 2:
                yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
                q = smooth(1.5 - np.hypot((xx - X) / sw, (yy - (Y - dy)) / sh))[..., None] * .46
                out[y0:y1, x0:x1] = (out[y0:y1, x0:x1] * (1 - q)).astype(np.uint8)
        hh, ww = im.shape[:2]
        q = m @ np.float32([[0, ww, ww, 0], [0, 0, hh, hh], [1, 1, 1, 1]])
        x0, y0, x1, y1 = max(0, int(q[0].min())), max(0, int(q[1].min())), min(W, int(q[0].max()) + 2), min(H, int(q[1].max()) + 2)
        if x1 - x0 < 2 or y1 - y0 < 2:
            return
        m[:, 2] -= (x0, y0)
        g = cv2.warpAffine(im, m, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        a = cv2.cvtColor(255 - g[..., 3], cv2.COLOR_GRAY2RGB)
        d = out[y0:y1, x0:x1]
        d[:] = cv2.add(cv2.multiply(d, a, scale=1 / 255), g[..., :3])

    def _weather(self, out, t):
        cv2, W, H, p = self.cv2, self.W, self.H, self.p
        if not len(p):
            return out
        if self.air == "rain":
            L = np.zeros((H, W), np.uint8)
            for a, b, c, _ in p:
                y = ((b + t * (1.5 + c)) % 1.1 - .05) * H
                x = (a * 1.2 - .1) * W - y * .10
                cv2.line(L, (int(x), int(y)), (int(x - H * .004), int(y + H * (.022 + .02 * c))), int(70 + 70 * c), 1, cv2.LINE_AA)
            return cv2.add(out, cv2.cvtColor(L, cv2.COLOR_GRAY2RGB))
        L = np.zeros((H // 2, W // 2, 3), np.uint8)
        for a, b, c, e in p:
            if self.air == "snow":
                x, y, r, v = a + .02 * math.sin(t * (1 + c) + e * 6), (b + t * (.05 + .06 * c)) % 1, 1 + 2.4 * c, (205, 212, 225)
            elif self.air == "fireflies":
                x, y, r = a + .03 * math.sin(t * .6 * (1 + c) + e * 6), .35 + .6 * b + .02 * math.sin(t * .9 + c * 6), 1.6 + 1.4 * c
                g = max(0, math.sin(t * (1 + c) + e * 6))
                v = (int(235 * g), int(215 * g), int(110 * g))
            else:
                x, y, r, v = a + .012 * math.sin(t * .4 + e * 6) + t * .004, (b - t * (.006 + .01 * c)) % 1, .8 + 1.2 * c, (62, 56, 44)
            cv2.circle(L, (int(x * W / 2), int(y * H / 2)), int(r * W / 720) + 1, v, -1, cv2.LINE_AA)
        L = cv2.GaussianBlur(L, (0, 0), 1.3 if self.air != "fireflies" else 2.4)
        return cv2.add(out, cv2.resize(L, (W, H), interpolation=cv2.INTER_LINEAR))


def anim_blinks(d, r) -> list:
    """when the eyes shut, for each twelfth of a second"""
    n = int(d * 12) + 2
    out, k = [0] * n, int(r.uniform(.4, 2.2) * 12)
    while k < n - 3:
        out[k:k + 3] = [1, 2, 1]
        k += int(r.uniform(2.2, 4.8) * 12)
    return out[:n]


# ------------------------------------------------------------------ one chapter
def sides(sh) -> list:
    """who stands on which side, as long as the scene lasts: nobody jumps over the line"""
    out, now, was = [], {}, None
    for s in sh:
        k = (s["place"], s["light"])
        if k != was:
            now, was = {}, k
        for h in s["on"]:
            if h["id"] not in now:
                now[h["id"]] = 0 if list(now.values()).count(0) <= list(now.values()).count(1) else 1
        out.append(dict(now))
    return out


def chapter(r, K, k, V, L, folder, ff, on, only=None) -> dict:
    """a chapter as its own file, without sound: {"file", "d", "voice": [(when, samples)], "T": [(from, to)], "shots"}"""
    import makhrej as M
    import skia
    b, p = r["book"], r["plan"]
    W, H = SIZE[p["ratio"]]
    sh = [(i, s) for i, s in enumerate(b["shots"]) if s["chapter"] == k]
    where = {q["id"]: q["look"] for q in b["places"]}
    G = C.gfx({"ratio": p["ratio"], "theme": "story", "pal": 0, "cols": [], "lang": r["w"]["lang"]}, W / CG.RATIO[p["ratio"]][0])
    last_ = len(b["chapters"])
    first, last = not k, k == last_ - 1
    head = (TITLE if first else 0) + (CARD if last_ > 1 else 0)
    T, t = [], head
    for _, s in sh:
        T.append((t, t + s["d"]))
        t += s["d"]
    dur = t + (END if last else 0)
    f = Path(folder) / f"c{k:02d}.mp4"
    voice = [(T[n][0] + s["v0"], V[i]) for n, (i, s) in enumerate(sh) if i in V]
    out = {"file": str(f), "d": dur, "voice": voice, "T": T, "shots": sh, "head": head}
    if f.exists() and abs(probe(f, ff)["d"] - dur) < .2:
        return out
    caps = [g for n, (i, s) in enumerate(sh) if i in V for g in M.grouped(M.words_at(s["say"], V[i].astype(np.float32) / 32768, T[n][0] + s["v0"]))]
    side = sides([s for _, s in sh])
    half = f.with_suffix(".half.mp4")
    pr = C._enc(ff, half, W, H, FPS, crf=24, preset="veryfast")
    buf = np.zeros((H, W, 4), np.uint8)
    buf[..., 3] = 255
    sf = skia.Surface(buf, colorType=skia.kRGBA_8888_ColorType)
    cv = sf.getCanvas()
    pic = lambda a: skia.Image.fromarray(np.dstack([a, np.full((H, W, 1), 255, np.uint8)]), colorType=skia.kRGBA_8888_ColorType)  # noqa: E731
    total, c = int(round(dur * FPS)), 0
    made, was, now = None, None, -1
    fade = "manga" if p["medium"] in ("anime", "comic") else "fade"
    cards = Shot(K, {**sh[0][1], "size": "wide", "on": [], "d": head + 1, "where": ""}, W, H, {}, None, None, 7) if head else None
    try:
        for q in range(total):
            t = q / FPS
            if t < head:
                a = cards.frame(t)
                j = 0
            else:
                j = next((n for n, (x, y) in enumerate(T) if t < y - 1e-6), len(T) - 1)
                if j != now:
                    i, s = sh[j]
                    was = a if s["first"] and now >= 0 else None
                    made, now = Shot(K, {**s, "n": i, "where": where.get(s["place"], "")}, W, H, side[j], L.get(i), V.get(i), i + 3, True, {c["id"]: c.get("tall") or SB.tall(None, c["look"]) for c in b["cast"]}), j
                a = made.frame(min(t, T[-1][1] + END) - T[j][0]) if t < T[-1][1] else made.frame(made.d - .001 + (t - T[-1][1]) * .0)
            buf[..., :3] = a
            if now >= 0 and was is not None and t - T[now][0] < (.55 if fade == "fade" else 1.05):
                G.cut(cv, pic(was), pic(a), fade, (t - T[now][0]) / (.55 if fade == "fade" else 1.05))
            if t < head:
                _card(G, cv, r, k, t, first, W, H, skia)
            if last and t > T[-1][1]:
                _over(cv, W, H, min(.62, (t - T[-1][1]) * 1.2), skia)
                G.sign(cv, {"k": "end", "v": b["end"] or b["title"], "d": END, "t": 0}, t - T[-1][1])
            while c < len(caps) and t > caps[c]["w"][-1][1] + .25 if caps else False:
                c += 1
            if c < len(caps) and caps[c]["w"][0][0] - .05 <= t and t >= head:
                G.caption(cv, caps[c]["w"], t, "film", None)
            sf.flushAndSubmit()
            pr.stdin.write(buf.tobytes())
            if q % 36 == 0:
                on(q / total)
    finally:
        pr.stdin.close()
    if pr.wait():
        raise RuntimeError("chapter: " + pr.stderr.read()[-200:].decode(errors="replace"))
    half.replace(f)
    return out


def _over(cv, W, H, a, skia):
    cv.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=skia.ColorSetARGB(int(255 * a), 8, 8, 12)))


def _card(G, cv, r, k, t, first, W, H, skia):
    """the name of the film, then the name of the chapter"""
    b = r["book"]
    if first and t < TITLE:
        _over(cv, W, H, .30, skia)
        G.sign(cv, {"k": "title", "v": b["title"], "sub": "", "d": TITLE, "t": 0}, t)
        return
    u = t - (TITLE if first else 0)
    a = min(1, u / .3, max(0, (CARD - u) / .4))
    _over(cv, W, H, .55 * max(a, .25), skia)
    if len(b["chapters"]) > 1:
        G.sign(cv, {"k": "text", "v": b["chapters"][k]["name"], "d": CARD, "t": 0, "at": "mid"}, u)


# ------------------------------------------------------------------ the sound of a chapter
def moods(b) -> list:
    """which music each chapter has: the film's own colour, darker or lighter as its chapter wants it. Two chapters side by side don't have the same piece"""
    out = []
    for k, c in enumerate(b["chapters"]):
        t = " ".join((c.get("mood") or "", c.get("turns") or "", c.get("against") or "")).lower()
        m = next((v for q, v in ((r"terror|fear|afraid|dread|dark|myster|secret|tense|threat|حزم|خوف", "mystery"), (r"sad|grief|loss|lonely|despair|mourn|regret|حزن", "sad"), (r"fight|battle|chase|storm|rage|war|race|escape|triumph", "epic"), (r"funny|playful|joy|cheer|mischie|light", "cute"), (r"calm|peace|tender|quiet|hope|warm|love", "calm")) if re.search(q, t.split(".")[0])), "")
        out.append(m if m in SL.MOODS else b.get("music") if b.get("music") in SL.MOODS and (not out or out[-1] != b.get("music")) else "cinema")
    return out


TURN = {"mystery": "darker and tense, low pulse, held back", "sad": "slow, alone, one instrument carries it", "epic": "driving drums, urgent, rising", "cute": "light and playful, plucked strings", "calm": "soft and close, wide and warm", "cinema": "the main theme, full"}


def sounds(r, k, ch, folder, on) -> Path:
    """the desk: voices, a music for this chapter, what one hears where it plays -> a wav beside its pictures"""
    b, f = r["book"], Path(ch["file"]).with_suffix(".wav")
    if f.exists():
        return f
    m = moods(b)[k]
    where = {q["id"]: q["look"] for q in b["places"]}
    sc = [{"see": s["see"], "where": where.get(s["place"], "") + (" at night" if s["light"] == "night" else ""), "sounds": [s["sound"]] if s["sound"] else [], "scene": (s["place"], s["light"])} for _, s in ch["shots"]]
    seen, hs = set(), []
    for h in SL.heard(sc, ch["T"]):
        if h["air"] or h["say"] in seen or len(seen) < 7:                # half an hour has room for many sounds, a chapter for seven
            seen |= set() if h["air"] else {h["say"]}
            hs.append(h)
    tune = (b.get("tune") or "").rstrip(". ")
    F = {"dur": ch["d"], "music": m, "tune": f"{tune}, {TURN.get(m, '')}".strip(", ") if tune else "", "kind": r["w"]["kind"], "take": k, "heard": hs, "sfx": [], "cuts": []}
    x = SL.score(F, on)
    y = CS.mix(ch["d"], [(t, v.astype(np.float32) / 32768) for t, v in ch["voice"]], x["music"], x["sfx"], x["places"])
    half = f.with_name(f.stem + ".half.wav")
    CS.write(y, half)
    half.replace(f)
    r.setdefault("music_from", []).append(x["from"])
    return f


# ------------------------------------------------------------------ all of it
def prepare(w, g, order, ask, on, d, M, base=None, wish="", step=lambda k: None) -> dict:
    """the plot, the script, the people and the places: what the owner sees before he taps. -> as makhrej.prepare() gives it, with "book" beside it"""
    secs = float(min(SB.MOST, w["hard"]["asked_secs"]))
    left = M.GPU.left() if M.GPU and getattr(M.GPU, "shot", None) else 0
    if left < LEAST:
        raise RuntimeError("no pictures left")
    SH.engines(w)
    old = base if base and base.get("book") else None
    b = SB.changed(old["book"], w, wish, ask, on) if old and wish else SB.book(w, secs, max(3, min(22, round(left * .22))), ask, M.tunis, on)
    first = last = SB.carried(b, w, ask, M.GLOBAL | {"text", "camera", "cut", "time"})
    lost = [x["what"] for x in last if not x["ok"]]
    if lost:                                                             # a wish that isn't in the script is written into it
        on(f"{len(lost)} تفاصيل طلبتهم ماهمش في السيناريو: يزيدهم")
        try:
            c = SB.changed(b, w, "These wishes of mine are missing in the film. Put each one into the chapter where it belongs: " + "; ".join(lost[:8]), ask, on)
            z = SB.carried(c, w, ask, M.GLOBAL | {"text", "camera", "cut", "time"})
            if sum(x["ok"] for x in z) > sum(x["ok"] for x in last):
                b, last = c, z
        except RuntimeError:
            pass
    step("plan")
    ratio = w["hard"]["ratio"] or ("16:9" if secs > 170 else "9:16")
    medium, stuff = (old["plan"]["medium"], old["plan"]["stuff"]) if old else SH.style(w, d)
    if medium in ("film", "clay", "felt", "diorama") and not old and not re.search(SH.STYLES[medium][1], w["order"], re.I):      # figures that are laid on a place are drawn, not photographed
        medium = "storybook"
        stuff = SH.STYLES[medium][0]
    p = {"cast": b["cast"], "places": b["places"], "scenes": [{"cast": [h["id"] for h in s["on"]], "who": s["who"], "say": s["say"], "see": s["see"]} for s in b["shots"]], "title": b["title"], "end": b["end"], "ratio": ratio, "medium": medium, "stuff": stuff, "design": g,
         "seed": old["plan"]["seed"] if old else int(time.time()) % 9000 + 100, "painted": True, "saga": True, "music": b["music"], "look": medium}
    for c in p["cast"]:
        c.setdefault("voice", "")
    SH.paint_cast(p, M, on, old["plan"] if old else None)
    step("people")
    r = {"w": w, "plan": p, "book": b, "design": g, "order": order}
    return {"plan": p, "raw": None, "book": b, "F": {"dur": secs, "ratio": ratio, "painted": True, "scenes": [], "signs": []}, "voices": {}, "first": first, "last": last, "board": board(r)}


def board(r) -> bytes:
    """the people of the film side by side"""
    p = r["plan"]
    l = [(c["id"], p["faces"][c["id"]]) for c in p["cast"] if c["id"] in p["faces"]]
    return SH.sheet([SH._image(b).convert("RGB") for _, b in l], [i.replace("_", " ") for i, _ in l], 520, 3)


def told(r) -> str:
    """what the owner reads before he taps: the plot, not the technique"""
    b = r["book"]
    m = r["F"]["dur"] / 60
    l = [f"🎞️ «{b['title']}» · {m:.0f} دقيقة" if m >= 2 else f"🎞️ «{b['title']}» · {r['F']['dur']:.0f} ثانية", f"{len(b['chapters'])} فصول · {len(b['shots'])} لقطة · {len(b['cast'])} شخصيات · {len(b['places'])} بلايص"]
    l += [f"{i + 1}. {c['name']}" for i, c in enumerate(b["chapters"])]
    return "\n".join(l + ["", f"كي تضغط «ركّب الفيديو» نرسمو ونحرّكو كل شي وحدنا. ياخو تقريب {hours(r['F']['dur'])}، وتنجّم تسكّر التطبيق: نبعثهولك كي يكمل."])


def hours(secs) -> str:
    """how long it takes on the free server, said generously: as this server did it the last time, else twice of what two cores needed when it was tried (README 10.6)"""
    m = 25 + secs / 60 * NEEDS[-1] + spare(secs) / 60
    return f"{round(m / 5) * 5} دقيقة" if m < 55 else "ساعة" if m < 75 else "ساعة ونصّ" if m < 105 else "ساعتين" if m < 135 else "ساعتين ونصّ" if m < 165 else "3 سوايع"


def spare(secs) -> float:
    """10.7 so many seconds may go to movement that is really drawn: the eight or ten strongest pictures of a story, fewer when it is so long that it would take more than three hours"""
    import living
    import toon
    if toon.on_():                                                       # 10.8 four drawings for each of the great pictures: cut, made fine, laid over each other
        return 420
    return max(600, min(2400, (175 - 25 - secs / 60 * NEEDS[-1]) * 60)) if living.on_() else 0


NEEDS = [4.4]                                                            # minutes of work for one minute of film; every film that is made in one go says it anew


def flipped(r, K, on, ask, M, folder) -> int:
    """10.8 the great pictures of the story move drawing after drawing (toon.py), as many of them as today's paint allows. What was made once is found again after a second tap. -> how many drawings"""
    sh, d = r["book"]["shots"], Path(folder) / "reels" if folder else None
    l = [i for i in K["keys"] if i < len(sh) and not K["keys"][i].get("reel")]
    for i in l:
        if d and (d / f"{i}.npz").exists():
            with np.load(d / f"{i}.npz", allow_pickle=False) as z:
                K["keys"][i]["reel"] = {**json.loads(z["how"].tobytes()), "pics": [z[f"p{k}"].tobytes() for k in range(len(z.files) - 1)]}
    todo = {}
    for i in l:
        s, who = sh[i], [h["id"] for h in sh[i]["on"]]
        if not K["keys"][i].get("reel"):
            todo[i] = {"file": K["keys"][i]["file"], "see": s["see"], "cast": who, "who": s["who"], "secs": s["d"], "speaks": bool(s.get("say") and s["who"] in who), "mouth": False}
    if todo and ask and M and M.GPU and getattr(M.GPU, "shot", None):
        for i, x in SH.reels(todo, r["plan"], ask, on, M, min(26, M.GPU.left() - 1)).items():
            K["keys"][i]["reel"] = x
            if d:
                d.mkdir(parents=True, exist_ok=True)
                f = d / f"{i}.part.npz"
                np.savez(f, how=np.frombuffer(json.dumps({k: v for k, v in x.items() if k != "pics"}).encode(), np.uint8), **{f"p{k}": np.frombuffer(b, np.uint8) for k, b in enumerate(x["pics"])})
                f.replace(d / f"{i}.npz")
    return sum(len(q["reel"]["pics"]) for q in K["keys"].values() if q.get("reel"))


def alive(r, K, on, ask=None, M=None, folder=None) -> int:
    """10.7 the great pictures of the story don't only breathe: every picture of their movement is drawn (living.py). The longest ones first"""
    import living
    import toon
    if toon.on_():
        return flipped(r, K, on, ask, M, folder)
    if not K["keys"] or not living.on_() or not living.wait(on):
        return 0
    sh, todo, go, f = r["book"]["shots"], [], {}, Path(folder) / "go.json" if folder else None
    l = [i for i in K["keys"] if i < len(sh)]
    if f and f.exists():                                                 # said once: a second tap finds the same words, and so what is drawn already
        go = {int(k): v for k, v in json.loads(f.read_text(encoding="utf-8")).items()}
    elif ask and l:
        on("يكتب لكل مشهد كبير شنوّة يتحرّك فيه بالضبط")
        try:
            go = SH.told_moves([(i, K["keys"][i]["file"], sh[i]["see"].replace("_", " ")) for i in l], ask, M)
        except Exception as e:  # noqa: BLE001 - then the maker sees only what is in the picture
            print("[saga] nobody said what moves:", type(e).__name__, str(e)[:120], flush=True)
        if f and go:
            f.write_text(json.dumps(go, ensure_ascii=False), encoding="utf-8")
    for i in sorted(l, key=lambda i: -sh[i]["d"]):
        s, q = {"see": sh[i]["see"], "go": go.get(i)}, go.get(i) or {}
        im = K["keys"][i]["file"]
        todo.append({"i": i, "first": im, "last": None, "d": sh[i]["d"], "face": None, "box": [q["box"][k] / 100 * im.size[k % 2] for k in range(4)] if q.get("box") else None, "room": .04, "small": round(q.get("face", 0) / 100 * im.height), "words": living.words_for(s, r["plan"].get("medium") or ""), "seed": 5})
    stays = {i for i in l if living.stays({"see": sh[i]["see"], "go": go.get(i)})}
    got = anim.chosen(todo, {i: (go.get(i) or {}).get("what") or sh[i]["see"].replace("_", " ") for i in l}, stays, on, spare(r["book"]["secs"]), ask if M else None)
    for i, x in got.items():
        K["keys"][i]["act"] = {"film": x["film"], "box": x["box"], "seq": anim.timed(x["n"], sh[i]["d"], .1, r["plan"].get("medium") in ("anime", "comic"), i in stays), "heads": [], "face": False}
    return sum(x["n"] for x in got.values())


def finish(r, folder, say, M, ff="ffmpeg", on=lambda t, j=None: None, workers=1, ask=None) -> dict:
    """The film itself, chapter after chapter. Whatever is there already (the server stopped, a second tap) isn't made again"""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    import filmbase                                                      # 10.7 its paintings, voices and chapters stand in the owner's Telegram chat too: they come back when this server has slept
    base = "s-" + re.sub(r"\W", "", str(r.get("id") or ""))
    if not (folder / "kit").exists() and filmbase.there(base + "-"):
        on("يرجّع في الخدمة المخزونة في Telegram")
        filmbase.folder_back(base, folder)
    b, t0, took, fresh = r["book"], time.time(), {}, not (folder / "c00.mp4").exists()
    mark = lambda k: took.__setitem__(k, round(time.time() - t0))  # noqa: E731
    have = paint(r, folder, M, on)
    filmbase.folder(base, folder)
    mark("painted")
    with ThreadPoolExecutor(1) as ex:                                    # who speaks waits for the net, who cuts waits for the processor: side by side
        v = ex.submit(speak, r, folder, say, on)
        K = cut(r, folder, have, M, on, ask)
        mark("cut")
        V = v.result()
    mark("voices")
    L = heard(r, K, folder, V, on)
    filmbase.folder(base, folder)
    mark("lips")
    times(b, V, b["secs"])                                               # as it was ordered, not as the last film became: a second tap finds its chapters again
    try:
        drawn = alive(r, K, on, ask, M, folder)
    except Exception as e:  # noqa: BLE001 - the pictures breathe, as they did
        log("movement:", type(e).__name__, str(e)[:160])
        drawn = 0
    mark("moved")
    n, chs = len(b["chapters"]), []
    with ThreadPoolExecutor(1) as ex:                                    # the music of a chapter is made while its pictures are
        snd = []
        for k in range(n):
            at = lambda q, k=k: on(f"يصوّر الفصل {k + 1} من {n}: «{b['chapters'][k]['name']}» {round(q * 100)}%")  # noqa: E731
            ch = chapter(r, K, k, V, L, folder, ff, at)
            chs.append(ch)
            filmbase.folder(base, folder)
            snd.append(ex.submit(sounds, r, k, ch, folder, lambda t, j=None: None))
        mark("filmed")
        for k, x in enumerate(snd):
            on(f"الموسيقى والأصوات: {k + 1} من {n}")
            x.result()
    mark("sound")
    on("يلمّ الفصول في فيلم واحد")
    pr = joined(r, chs, folder, ff)
    mark("joined")
    r["took"] = took
    if fresh:
        NEEDS.append(min(6.0, max(2.0, (took["joined"] - took["moved"]) / 60 / max(1, pr["d"] / 60) * 1.15)))
    r["alive"] = {"pictures": round(sum(c["d"] for c in chs) * FPS), "drawings": drawn, "paintings": len(have) + len(r["plan"]["faces"]), "mouths": sum(len(g.sheet["mouths"]) for g in [*K["figs"].values(), *K["busts"].values()] if g.sheet)}
    r["F"]["dur"] = pr["d"]
    log(json.dumps({"secs": pr["d"], "took": took, **r["alive"], "music": r.get("music_from")}, ensure_ascii=False))
    return pr


def probe(path, ff="ffmpeg") -> dict:
    """how long and how large, read from the head of the file: half an hour isn't decoded for it"""
    t = subprocess.run([ff, "-hide_banner", "-i", str(path)], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60).stderr
    d, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t), re.search(r"Video:.*?(\d{3,4})x(\d{3,4})", t)
    return {"d": int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else 0, "w": int(s[1]) if s else 0, "h": int(s[2]) if s else 0, "sound": "Audio:" in t}


def _mux(ff, vids, wavs, out, folder, name):
    """pictures one after the other as they are, the sound in one piece under them"""
    a, z = folder / f"{name}.v.txt", folder / f"{name}.a.txt"
    a.write_text("".join(f"file '{Path(v).name}'\n" for v in vids), encoding="utf-8")
    z.write_text("".join(f"file '{Path(v).name}'\n" for v in wavs), encoding="utf-8")
    half = out.with_name(out.stem + ".half.mp4")
    subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(a), "-f", "concat", "-safe", "0", "-i", str(z), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(half)], check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=1800, cwd=str(folder))
    half.replace(out)
    a.unlink(missing_ok=True)
    z.unlink(missing_ok=True)


def joined(r, chs, folder, ff) -> dict:
    """the whole film, and the same in pieces small enough for the chat, never cut inside a chapter unless one alone is too big"""
    out = folder / "film.mp4"
    vids, wavs = [c["file"] for c in chs], [str(Path(c["file"]).with_suffix(".wav")) for c in chs]
    _mux(ff, vids, wavs, out, folder, "all")
    pr = probe(out, ff)
    r["probe"], r["file"], r["parts"] = pr, str(out), []
    if out.stat().st_size > C.CHAT:
        now, size, groups_ = [], 0, []
        for i, v in enumerate(vids):
            n = Path(v).stat().st_size + chs[i]["d"] * 16500
            if now and size + n > C.CHAT * .97:
                groups_.append(now)
                now, size = [], 0
            now.append(i)
            size += n
        groups_.append(now)
        for k, l in enumerate(groups_):
            f = folder / f"part{k + 1:02d}.mp4"
            _mux(ff, [vids[i] for i in l], [wavs[i] for i in l], f, folder, f"p{k}")
            if f.stat().st_size > C.CHAT:
                C.small(f, ff).replace(f)                                # it always writes to the same name: the next one would take its place
            r["parts"].append(str(f))
    return pr
