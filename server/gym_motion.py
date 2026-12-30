"""🎞️ 10.2 The class of motion graphics in the training ground (gym.py). Alone, when nobody needs the server, the agent designs a small animated graphic for a real need
(an offer, a new product, a score, a thank-you); code measures it like a strict art director: can the words be read, does something cover them, do things come one after the
other, is there one big thing and one small, does everything stay on the page. What is wrong is said in words, it repairs its own work, and only a better one than before stays.
What it gets wrong most often is written over its next work, so the same mistake comes less and less: `habits()`. The same measure and `mend()` also pass over every free
animation that the agent makes for somebody's video (studio.py), so what was learned here serves everywhere. No picture and no word of anybody is kept."""
import json
import random
import re
import time

import gym_draw as D

LONG, MOST, GOOD = 4.0, 40, 82          # seconds of one; how many are kept; the mark from which it may be shown
TEXTS = ("text", "emoji")
# name in the app, other words for it, the need, what is written
BRIEFS = [
    ("عرض خاص", "برومو تخفيض", "a sale badge that lands with energy", ["عرض خاص", "-30%"]), ("وصل جديد", "جديد نوفو", "a new product has arrived: fresh, elegant", ["وصل جديد", "اكتشفو"]),
    ("حلّينا", "افتتاح محل", "the opening of a shop, a small feast", ["حلّينا!", "مرحبا بيكم"]), ("شكراً", "يعيشكم شكر", "a warm thank-you at the end of a video", ["شكراً", "نشوفوكم قريب"]),
    ("نتيجة الماتش", "سكور كورة", "the score of a football match, two sides and the numbers between them", ["2", "1", "انتهى الماتش"]), ("عدد المتابعين", "فولورز", "a number of followers reached, a celebration", ["10 آلاف", "متابع"]),
    ("نصيحة", "معلومة سريعة", "a tip card with a light bulb made of shapes", ["نصيحة", "اشرب الماء"]), ("سؤال", "كويز", "a question put to the viewer, with a big question mark", ["؟", "إنت شنوّة رايك؟"]),
    ("خبر عاجل", "نيوز عاجل", "a breaking-news banner, sober, no logo", ["عاجل", "الخبر هوني"]), ("درجة الحرارة", "طقس ميتيو", "the weather: a sun made of shapes and the temperature", ["32°", "مشمس"]),
    ("الخطوة الأولى", "خطوة مرحلة", "step one of a recipe or a tutorial", ["1", "حضّر المقادير"]), ("قبل وبعد", "مقارنة", "two halves: before and after", ["قبل", "بعد"]),
    ("توصيل بلاش", "ليفريزون", "free delivery: a parcel or a small van made of shapes that drives in", ["توصيل بلاش", "لباب الدار"]), ("احجز توّا", "موعد رنديفو", "book now: a button that asks to be tapped", ["احجز توّا", "البلايص محدودة"]),
    ("رمضان مبارك", "رمضان", "a crescent moon and lanterns made of shapes, calm and golden", ["رمضان", "مبارك"]), ("عيد ميلاد", "بيرثداي", "a birthday: balloons and confetti made of shapes", ["عيد ميلاد", "سعيد"]),
    ("نهاية الأسبوع", "ويكاند", "the weekend starts, joyful", ["ويكاند", "نرتاحو"]), ("الأكثر مبيعاً", "بيست سيلر", "a best-seller medal with a star", ["رقم 1", "الأكثر مبيعاً"]),
    ("آخر فرصة", "محدود", "the last hours of an offer, urgent, a ring that empties", ["آخر فرصة", "اليوم برك"]), ("شوف الفوق", "اسحب سوايب", "swipe up: arrows that rise one after the other", ["اسحب لفوق"]),
    ("نجاح", "تم صحيح", "a big check mark that is drawn in a circle, done!", ["تمّ!", "كل شي مريقل"]), ("قلوب", "لايكات حب", "hearts that rise, likes pour in", ["نحبّوكم"]),
    ("فكرة", "إيديا", "an idea is born: lines of light around a circle", ["فكرة!", "جرّبها اليوم"]), ("الحلقة الجاية", "يتبع", "to be continued: the next episode", ["يتبع...", "الحلقة 2"]),
]
ASK = """You are the motion designer of a good studio. Design ONE animated graphic that goes over a video: {what}. It is {d:g} seconds long, on a square page (x and y from 0 to 1, sizes are shares of its side).
Written on it, exactly these words: {texts}.
Answer with JSON only: {{"layers":[...]}}, 7 to 16 layers, the ones behind first. One layer: {{"k":"rect|circle|ring|line|tri|star|heart|text","x","y" (its centre),"w","h","c":"#rrggbb","c2":second colour of a gradient or none,"r":0-1 roundness of a rect,"rot":degrees,"line":0-0.05 (outline only),"text","size":0.05-0.3 (text only),"t":second when it comes,"in":"pop|up|down|left|right|fade|draw|spin|wipe","out":"fade|pop|up|down|wipe","loop":"spin|float|pulse|swing|none","keys":[{{"t":second after it came,"x","y","s":scale,"rot","a"}}]}}
How a good one is made: one idea that is seen at once; one text very big (size 0.14 to 0.28) and the other clearly smaller (0.06 to 0.09); a shape behind the words, dark behind light or light behind dark; everything between 0.06 and 0.94; two or three colours; the shape comes first, then the big word, then the small one, then the details, 0.1 to 0.25 s after each other, all there before second 1.5; then something keeps moving a little.{habits}{like}{again}"""
SAY = {      # a fault -> what is said about it
    "none": "nothing that can be drawn came back: answer with the JSON only", "few": "too few layers: build it from 7 to 16", "many": "too many layers: 16 at most", "words": "the words that were asked for are not all written: {x}", "small": "a text is too small to be read on a phone (size under 0.05)",
    "main": "no text is really big: give the main word a size of 0.14 to 0.28", "rank": "the texts have nearly the same size: the main one must be at least twice the other", "cover": "two texts stand on each other: {x}", "hidden": "a shape that comes later covers the text {x}: put the text after it in the list",
    "pale": "the text {x} has nearly the colour of what is behind it", "bare": "the words stand on nothing: put a shape behind the main word", "out": "something goes over the edge of the page: {x}", "once": "everything comes at the same moment: 0.1 to 0.25 s after each other", "late": "it is complete too late: everything must be there before second 1.5",
    "brief": "a text can't be read in the time it stays: {x}", "dead": "nothing moves after it came: a small loop or keys on two or three layers", "colours": "too many colours: two or three", "grey": "no colour that catches the eye: one strong accent"}


def _lum(c):
    return .3 * int(c[1:3], 16) + .59 * int(c[3:5], 16) + .11 * int(c[5:7], 16)


PAGE = {"9:16": (1, .5625), "4:5": (1, .8), "16:9": (.5625, 1), "1:1": (1, 1)}      # what the short side is of the width and of the height


def _whole(layers) -> list:
    """what is not said has the usual value of js/motion.js"""
    return [{"x": .5, "y": .5, "w": .3, "h": .3, "c": "#ffffff", "t": 0, **({"size": .08} if l["k"] in TEXTS else {}), **l} for l in layers]


def _place(l, t, d, pg=(1, 1)):
    """[x0,y0,x1,y1] of a layer at a second of the animation, or None when it isn't there. A text wraps like set() of js/motion.js"""
    u = t - l.get("t", 0)
    if u < 0 or t >= min(l.get("to") or d, d):
        return None
    x, y, s = D._key(l, "x", u, l["x"]), D._key(l, "y", u, l["y"]), D._key(l, "s", u, 1)
    if l["k"] in TEXTS:
        z, room = l["size"], max(l["w"] if l["w"] > .3 else .86 / pg[0], .1)
        long, words = len(l["text"]) * z * .47, max((len(w) for w in l["text"].split()), default=1) * z * .47
        n = min(5, max(1, -(-long // room)))
        w, h = min(room, max(long / n, words)), n * z * 1.2
    else:
        w, h = l["w"], l["w"] if l["k"] in ("ring", "star", "heart") else l["h"]
    w, h = w * s * pg[0], h * s * pg[1]
    return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]


def _meet(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return w * h / max(1e-6, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))) if w > 0 and h > 0 else 0


def _behind(layers, i, t, d, pg=(1, 1)):
    """the colour of the last filled shape under the middle of a text, or None"""
    b = _place(layers[i], t, d, pg)
    x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    for l in reversed(layers[:i]):
        q = None if l["k"] in TEXTS or l["k"] in ("ring", "line") or l.get("line") or l.get("a", 1) < .5 else _place(l, t, d, pg)
        if q and q[0] <= x <= q[2] and q[1] <= y <= q[3]:
            return l["c"]
    return None


def measure(layers, d=LONG, texts=None, pg=(1, 1)) -> tuple:
    """(0 to 100, [(fault, said about it)])"""
    if not layers:
        return 0, [("none", SAY["none"])]
    layers, bad, off = _whole(layers), [], 0

    def fault(k, cost, x=""):
        nonlocal off
        if k not in [q[0] for q in bad]:
            off += cost
            bad.append((k, SAY[k].format(x=x)))
    tx = [i for i, l in enumerate(layers) if l["k"] == "text"]
    full = min(d - .5, max(l.get("t", 0) for l in layers) + .7)
    P = [_place(l, full, d, pg) for l in layers]
    if len(layers) < 6:
        fault("few", 15)
    if len(layers) > 20:
        fault("many", 8)
    bare = lambda s: re.sub(r"[^\w%؟!+-]", "", re.sub(r"[\u064b-\u0652\u0640]", "", s))  # noqa: E731
    if texts:
        there = bare("".join(layers[i]["text"] for i in tx))
        miss = [t for t in texts if bare(t) not in there]
        if miss:
            fault("words", 30, "، ".join(miss))
    sizes = sorted((layers[i]["size"] * D._key(layers[i], "s", full - layers[i].get("t", 0), 1) for i in tx), reverse=True)
    if sizes and sizes[-1] < .048:
        fault("small", 18)
    if not sizes or sizes[0] < .12:
        fault("main", 15)
    if len(sizes) > 1 and sizes[0] < sizes[-1] * 1.45 and (texts is None or len(set(map(len, texts))) > 1):
        fault("rank", 8)
    for a, i in enumerate(tx):
        l = layers[i]
        if not P[i]:
            continue
        for j in tx[a + 1:]:
            if P[j] and _meet(P[i], P[j]) > .12:
                fault("cover", 25, f"«{l['text']}» and «{layers[j]['text']}»")
        for j in range(i + 1, len(layers)):
            q = layers[j]
            if q["k"] not in TEXTS and P[j] and not q.get("line") and q["k"] not in ("ring", "line") and q.get("a", 1) > .4 and _meet(P[i], P[j]) > .25:
                fault("hidden", 25, f"«{l['text']}»")
        back = _behind(layers, i, full, d, pg)
        if back and abs(_lum(back) - _lum(l["c"])) < 80:
            fault("pale", 18, f"«{l['text']}»")
        if back is None and l["size"] >= sizes[0] * .95:
            fault("bare", 10)
        if P[i][0] < .02 or P[i][1] < .02 or P[i][2] > .98 or P[i][3] > .98:
            fault("out", 14, f"«{l['text']}»")
        if min(l.get("to") or d, d) - l.get("t", 0) < .7 + .33 * len(l["text"].split()):
            fault("brief", 14, f"«{l['text']}»")
    for l, b in zip(layers, P):
        if b and l["k"] not in TEXTS and max(b[2] - b[0], b[3] - b[1]) < .9 and (b[0] < -.06 or b[1] < -.06 or b[2] > 1.06 or b[3] > 1.06):
            fault("out", 8, l["k"])
    ts = sorted(round(l.get("t", 0), 2) for l in layers)
    if len(set(ts)) < min(4, len(ts)):
        fault("once", 14)
    if ts[max(0, int(len(ts) * .8) - 1)] > 1.8:
        fault("late", 10)
    if sum(1 for l in layers if l.get("loop", "none") != "none" or len(l.get("keys") or []) > 1) < 1:
        fault("dead", 12)
    cols = {l["c"] for l in layers}
    if len(cols) > 6:
        fault("colours", 8)
    if not any(max(int(c[i:i + 2], 16) for i in (1, 3, 5)) - min(int(c[i:i + 2], 16) for i in (1, 3, 5)) > 90 for c in cols):
        fault("grey", 6)
    return max(0, 100 - off), bad


def mend(layers, d=LONG, pg=(1, 1)) -> tuple:
    """what code can repair without changing the idea -> (the layers, [what was repaired])"""
    L, did = _whole(layers), []
    end = lambda l: min(l.get("to") or d, d)  # noqa: E731
    for l in L:
        if l["k"] == "text":
            if l["size"] < .05:
                l["size"] = .05
                did.append("small")
            need = .7 + .33 * len(l["text"].split())
            if end(l) - l.get("t", 0) < need:
                l["t"] = round(max(0.0, min(l.get("t", 0), d - need)), 2)
                l.pop("to", None)
                did.append("brief")
    for i, l in enumerate(L):
        if l["k"] != "text" or l.get("keys"):
            continue
        t = min(d - .1, l.get("t", 0) + .7)
        b = _place(l, t, d, pg)
        if not b:
            continue
        if b[3] - b[1] > .9:
            l["size"] = round(l["size"] * .85 / (b[3] - b[1]), 3)
            b = _place(l, t, d, pg)
        dx, dy = max(0, .04 - b[0]) - max(0, b[2] - .96), max(0, .04 - b[1]) - max(0, b[3] - .96)
        if abs(dx) > .005 or abs(dy) > .005:
            l["x"], l["y"] = round(l["x"] + dx, 3), round(l["y"] + dy, 3)
            did.append("out")
    tx = [l for l in L if l["k"] == "text" and not l.get("keys")]
    for a, l in enumerate(tx):                                             # two texts on each other: the smaller one goes under (or over) the bigger one, where there is room
        for q in tx[a + 1:]:
            t = max(l.get("t", 0), q.get("t", 0)) + .7
            A, B = _place(l, t, d, pg), _place(q, t, d, pg)
            if not A or not B or _meet(A, B) <= .12:
                continue
            big, small = (l, q) if l["size"] >= q["size"] else (q, l)
            G, S = _place(big, t, d, pg), _place(small, t, d, pg)
            hh = S[3] - S[1]
            low, up = G[3] + hh / 2 - big["size"] * .05 * pg[1], G[1] - hh / 2 + big["size"] * .05 * pg[1]
            y = low if small["y"] >= big["y"] and low + hh / 2 < .97 or up - hh / 2 < .03 else up
            if .03 < y - hh / 2 and y + hh / 2 < .97:
                small["y"] = round(y, 3)
                did.append("cover")
    for i, l in enumerate(L):                                              # a text goes in front of what covers it
        if l["k"] == "text":
            t = min(d - .1, l.get("t", 0) + .7)
            b = _place(l, t, d, pg)
            j = max((k for k in range(i + 1, len(L)) if b and L[k]["k"] not in TEXTS and not L[k].get("line") and L[k]["k"] not in ("ring", "line") and L[k].get("a", 1) > .4 and (q := _place(L[k], t, d, pg)) and _meet(b, q) > .25), default=None)
            if j is not None:
                l["_z"] = j + .5
                did.append("hidden")
    L = [l for _, l in sorted(((l.pop("_z", i), l) for i, l in enumerate(L)), key=lambda q: q[0])]
    for i, l in enumerate(L):
        if l["k"] == "text":
            back = _behind(L, i, min(d - .1, l.get("t", 0) + .7), d, pg) if _place(l, min(d - .1, l.get("t", 0) + .7), d, pg) else None
            if back and abs(_lum(back) - _lum(l["c"])) < 80:
                l["c"] = "#14171d" if _lum(back) > 140 else "#ffffff"
                l.pop("c2", None)
                did.append("pale")
    if len(L) > 3 and len({round(l.get("t", 0), 2) for l in L}) == 1:
        for i, l in enumerate(L):
            l["t"] = round(l.get("t", 0) + min(1.2, .12 * i), 2)
        did.append("once")
    return L, sorted(set(did))


# ------------------------------------------------------------------ the class itself
def _d():
    import gym
    d = gym.load()
    d.setdefault("motions", [])
    d.setdefault("mfaults", {})
    d.setdefault("mmarks", [])
    return d


def habits() -> str:
    """what it gets wrong most often, said before it starts"""
    f = sorted(((n, k) for k, n in _d()["mfaults"].items() if n >= 1.5 and k in SAY), reverse=True)[:4]
    return "\nYou often make these mistakes, not this time: " + "; ".join(re.sub(r":? ?«?\{x\}»?", "", SAY[k]) for _, k in f) + "." if f else ""


def _remember(bad):
    """a mistake weighs one when it is made, and a little less with every work without it"""
    f, now = _d()["mfaults"], {k for k, _ in bad}
    for k in set(f) | now:
        f[k] = round(f.get(k, 0) * .85 + (k in now), 2)
        if f[k] < .1:
            del f[k]


def lesson(name, brief=None, tries=3) -> str:
    import gym
    import studio
    d = _d()
    have = {x["name"]: x for x in d["motions"]}
    if brief is None:
        n = d.setdefault("mtries", {})
        brief = min(BRIEFS, key=lambda b: (n.get(b[0], 0) + (3 if b[0] in d["drop"] else 0) - (1 if b[0] in have and have[b[0]]["score"] < 95 else 0), random.random()))
        n[brief[0]] = n.get(brief[0], 0) + 1
    nm, words, what, texts = brief
    good = max((x for x in d["motions"] if x["name"] != nm), key=lambda x: (x["score"], random.random()), default=None)
    like = f"\nOne of yours that came out well ({good['what']}), to see how it is done, make another composition: " + json.dumps(good["layers"], ensure_ascii=False, separators=(",", ":"))[:2600] if good else ""
    best, again = None, ""
    for k in range(tries):
        gym.now(f"يصمّم موشن «{nm}»" + (f"، يصلّح في غلطاتو، المرّة {k + 1}" if k else ""), pic=best and best["layers"])
        a = gym.ask([{"text": ASK.format(what=what, d=LONG, texts="، ".join(f"«{t}»" for t in texts), habits=habits(), like=like if not k else "", again=again)}], name, 6000)
        raw = studio.motion_ok(a.get("layers"))
        first, bad0 = measure(raw, LONG, texts)
        _remember(bad0)
        layers, did = mend(raw, LONG) if raw else ([], [])
        score, bad = measure(layers, LONG, texts)
        if k == 0:
            d["mmarks"] = (d["mmarks"] + [first])[-60:]
        if layers and (best is None or score > best["score"]):
            best = {"layers": layers, "score": score, "bad": bad}
        if best and best["score"] >= 95:
            break
        again = f"\nYou made it before like this: {json.dumps(raw, ensure_ascii=False, separators=(',', ':'))[:3600]}\nWhat is wrong with it: {'; '.join(s for _, s in (bad0 or bad)[:5])}. Repair this and keep what was good." if raw else "\nYour last answer could not be read. JSON only."
    old = have.get(nm)
    kept = bool(best and best["score"] >= GOOD and best["score"] > (old or {}).get("score", 0))
    if kept:
        new = {"name": nm, "what": what, "words": words.split(), "d": LONG, "layers": best["layers"], "score": best["score"], "at": int(time.time()), "m": 1}
        d["motions"] = sorted([new] + [x for x in d["motions"] if x["name"] != nm], key=lambda x: -x["at"])[:MOST]
        d["drop"] = [x for x in d["drop"] if x != nm]
        d["stamp"] = int(time.time() * 1000)
    gym._log("motion", f"موشن «{nm}»" + (" خير من قبل" if old else "") if kept else f"«{nm}»: الموشن ما طلعش باهي، يعاودو", kept)
    gym.save(push=kept, note="motion graphics of the training")
    return (f"تعلّم موشن جديد: «{nm}»" if not old else f"ولّى يعمل موشن «{nm}» خير") if kept else ""


def skill() -> dict | None:
    """how good his first tries are now, for the owner's page: of the last twelve, how many could be shown as they were"""
    m = _d()["mmarks"][-12:]
    return {"n": "الموشن", "ok": sum(x >= GOOD for x in m), "of": len(m)} if m else None
