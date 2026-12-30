"""📏 10.3 Every film is an exam. What came out is measured, by code where code can and by the strict eye that saw each shot (makhrej_shots.look), and the owner reads the mark
in percent: nothing is promised, it is what was measured. What was weakest in the last films is said to the writer before the next one: so it gets better by its own mistakes.
No network, no AI of its own."""
import re

import cine as C
import cine_sound as CS

GOAL = 70
PARTS = {   # name: (how it is called for him, how much it counts)
    "order": ("طلباتك تطبّقو", 25), "tell": ("الصورة تقول نفس الجملة", 20), "beauty": ("جمال التصاور", 15), "same": ("الشخصيات يقعدو هوما هوما", 10), "clean": ("الرسم بلا غلطات", 10),
    "full": ("ما فمّاش سكات فارغ", 8), "read": ("الكتابة تتقرا وما تغطّيش الوجوه", 6), "cut": ("اللقطات متنوّعة وما تطوّلش", 6)}
FAULTS = {   # what the eye wrote: (which words mean it, what the writer is told)
    "copy": (r"second|two (?:of|copies)|twice|duplicat|copy|copies|extra (?:figure|person|character|wolf|girl)", "the painter doubles a figure when a sentence names it twice: name each figure once in a \"see\", and never a crowd"),
    "limbs": (r"arm|leg|hand|finger|limb|paw", "hands and legs go wrong: hands do one simple thing or are hidden, bodies are cut by the frame, nobody holds two things"),
    "letters": (r"letter|text|word|writing|sign\b|caption", "letters appear in the pictures: no book, screen, newspaper, poster or shop sign in a \"see\""),
    "face": (r"face|eye|melt|mouth|head", "small faces melt: whoever feels something is seen from near, one face in a close shot"),
    "float": (r"float|hover|stand on nothing|size|scale|proportion", "things float: say on what each figure stands and what it touches")}


def _over(F) -> int:
    """lines that stand on a face"""
    n = 0
    for g in F.get("caps") or []:
        if g.get("off"):
            continue
        t, y = g["w"][0][0], g.get("y") or .8
        n += any(a <= t < b and q[1] + .02 < y < q[3] - .02 for a, b, q in F.get("faces") or [])
    return n


def film(p, w, F, last) -> dict:
    """a finished plan -> {"all": 0..100, "parts": {name: 0..100}, "faults": {name: how often}}"""
    sc, out, faults = p["scenes"], {}, {}
    part = lambda k, v: out.__setitem__(k, round(100 * max(0.0, min(1.0, v))))  # noqa: E731
    if last:
        part("order", sum(x["ok"] for x in last) / len(last))
    seen = [s["seen"] for s in sc if s.get("seen") and not s.get("near")]
    if len(seen) > 1:
        part("tell", sum({"yes": 1, "partly": .5}.get(x["shows"], 0) for x in seen) / len(seen))
        part("beauty", sum(x["mark"] for x in seen) / len(seen) / 10)
        part("clean", sum(not x["flaw"] for x in seen) / len(seen))
        who = [s["seen"] for s in sc if s.get("seen") and s.get("cast") and not s.get("near")]
        if who:
            part("same", sum(x["same"] != "no" for x in who) / len(who))
        for x in seen:
            for k, (r, _) in FAULTS.items():
                if x["flaw"] and re.search(r, x["flaw"], re.I):
                    faults[k] = faults.get(k, 0) + 1
                    break
    else:
        l = [x["ok"] for x in last if x.get("how") == "seen"]
        if l:
            part("tell", sum(l) / len(l))
    if w["hard"]["voice"] != "none" and F.get("voice"):
        part("full", sum(len(x) for _, x, _ in F["voice"]) / CS.RATE / max(1, F["dur"]) / .62)
    caps = [g for g in F.get("caps") or []]
    if caps:
        part("read", 1 - (sum(bool(g.get("off")) for g in caps) + _over(F)) / len(caps) - .2 * len(F.get("left") or []))
    T = C.times(F)
    if len(T) > 2:
        way = [(s.get("frame"), bool(s.get("near"))) if s.get("frame") else (s.get("src"), s.get("cam")) for s in sc]
        part("cut", .6 * sum(a != b for a, b in zip(way, way[1:])) / max(1, len(way) - 1) + .4 * sum(b - a < 6.5 for a, b, _ in T) / len(T))
    k = sum(PARTS[q][1] for q in out)
    return {"all": round(sum(v * PARTS[q][1] for q, v in out.items()) / k) if k else 0, "parts": out, "faults": faults}


def level(d, n=5) -> dict | None:
    """the last films together, and whether they get better: {"now", "before", "weak", "n"}"""
    l = [x["marks"] for x in d.get("films", []) if isinstance(x.get("marks"), dict) and x["marks"].get("all")]
    if not l:
        return None
    mean = lambda q: round(sum(x["all"] for x in q) / len(q))  # noqa: E731
    now = l[-n:]
    parts = {k: [x["parts"][k] for x in now if k in x["parts"]] for k in PARTS}
    parts = {k: round(sum(v) / len(v)) for k, v in parts.items() if v}
    weak = min(parts, key=lambda k: (parts[k], -PARTS[k][1]))
    return {"now": mean(now), "before": mean(l[-2 * n:-n]) if len(l) > n else None, "goal": GOAL, "n": len(l), "weak": PARTS[weak][0] if parts[weak] < 85 else "", "weak_k": weak, "parts": [{"k": k, "t": PARTS[k][0], "v": v} for k, v in parts.items()]}


SAID = {"order": "wishes of the order were lost: go through their numbers one by one before you answer, each one is seen or heard in a shot",
        "tell": "pictures often showed something else than their sentence: write the \"see\" from the sentence, the deed itself, never what lies beside it",
        "beauty": "pictures were ordinary: one strong light, something dark and near at the edge, a clear shape before a calm ground",
        "same": "characters changed: at most two figures in a shot, their looks have few and strong marks (one colour, one odd thing)",
        "full": "the film was silent for long: every shot has its sentence, only one or two may be without",
        "cut": "the framing stayed the same for too long: wide, close, detail, over in turn, and long sentences are split"}


def lessons(d) -> list:
    """what the last films were weakest in, in words for the writer: at most three"""
    q = level(d, 4)
    if not q:
        return []
    out = [SAID[x["k"]] for x in sorted(q["parts"], key=lambda x: x["v"]) if x["v"] < 72 and x["k"] in SAID][:2]
    n = {}
    for x in d["films"][-4:]:
        for k, v in ((x.get("marks") or {}).get("faults") or {}).items():
            n[k] = n.get(k, 0) + v
    if n and max(n.values()) > 1:
        out.append(FAULTS[max(n, key=n.get)][1])
    return out


def told(m) -> str:
    """one line for him"""
    if not m or not m.get("parts"):
        return ""
    k = min(m["parts"], key=m["parts"].get)
    return f"📏 علامة الفيلم: {m['all']}%" + (f". أضعف حاجة: {PARTS[k][0]} ({m['parts'][k]}%)" if m["parts"][k] < 80 else "")
