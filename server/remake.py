"""🔬 5.6 a video is taken apart shot by shot and made again out of code (js/copy.js asks, js/film.js draws).
story: the whole video on sheets of pictures -> its shots; shot: one of them, looked at closely -> layers; check: theirs and ours side by side
-> better layers; words: the same film about something else.
5.8 read: the phone has already cut the video into shots (filmed or drawn) and cropped its writing; one look names every shot, gives
English search words for a free picture in place of each filmed one, describes each drawn one, and writes every crop's words anew.
again: one shot seen from nearer, theirs and ours at the same seconds -> its layers made again."""
import json
import math
import re

STEPS = ("story", "shot", "check", "words", "read", "again")
MAX_SHEET, MAX_JOB = 900_000, 30_000
KINDS = ("text", "glow", "dots", "pile", "panel", "clock", "flip", "burst", "checklist", "beam", "app", "wires", "blob", "agenda", "notes", "phone", "dial", "typing", "bars", "bubble", "pic", "check", "box", "disc", "buddy")
OLD = ("rect", "circle", "ring", "line", "tri", "star", "heart", "emoji")
NUMS = {"x": (-1, 2), "y": (-1, 2), "w": (.02, 3), "h": (.004, 3), "t": (0, 60), "to": (.05, 60), "a": (0, 1), "rot": (-360, 360), "size": (.015, .5), "n": (1, 900), "from": (-1e6, 1e6), "upto": (-1e6, 1e6), "run": (0, 60), "for": (.05, 60),
        "dim": (0, 60), "done": (0, 60), "hi": (0, 12), "bar": (0, 1), "bar2": (0, 1), "px": (-1, 2), "py": (-1, 2), "r": (0, 1), "line": (0, .2),
        "ln": (0, .2), "ax": (-1, 2), "ay": (-1, 2), "aw": (0, 3), "ah": (0, 3)}
GO = ("none", "fade", "pop", "grow", "up", "down", "left", "right", "fromtop", "frombottom", "fromleft", "fromright", "suck", "shrink", "draw", "spin", "wipe")
NAMED = ("acc", "ink", "paper", "white", "card", "bg", "dark")

PARTS = """x, y = the middle of a layer, in parts of the picture (0 to 1). w, h, size = in parts of the picture's SHORT side (in 9:16 the full height is 1.78). t, to = seconds from the start of THIS shot. Colours: "#rrggbb", or acc (the colour that stands out), ink (writing), paper
(cream), white, card (dark panel), bg, dark.
Every layer: {"k":kind,"x","y","w","h","t","to","in","out","a":0-1,"rot":degrees,"c","c2","ink","keys":[{"t":seconds from the layer's own start,"x","y","s":scale,"rot","a"}]}; keys = it moves through these moments with easing. in = none|fade|pop|grow|up|down|left|right (a short
way) | fromtop|frombottom|fromleft|fromright (from outside the picture); out = the same, or suck (pulled into the middle and gone) | shrink. The first layer is the furthest back.
Kinds, with what is their own:
text: "text" (*stars* around the words in the second colour), "size" 0.04-0.2, "al":"right|left|mid" (Arabic: right), "how":"rise|fade|type|still" (word by word), "line":true underline that draws itself
glow: a soft big light (w 0.8-2) | dots: "n" small specks floating | beam: a thin line of light across | blob: a living round shape | burst: "n" 100-800 sparks flying out of x,y as far as w/2, "line":true adds shock rings
pile: cards fly in from everywhere and pile up: "items":["title|small line",...], "n" how many cards 5-40, "run" seconds they take to come, "big":"one word on a big card on top", "dim": second when all but the big one goes dark
panel: a card with a coloured edge: "tag" small label, "text", "sub", "bar":0-1 a progress line and "bar2" where it gets to in "run" seconds, c = edge, c2 = inside, ink
clock: the hour that runs: "from":9,"upto":21 (24 h numbers), "run" when it starts, "for" how long, "ap":true for AM/PM, "size", "al" | flip: a calendar leaf: "text":"WEEK","from":1,"upto":3,"run","for"
checklist: a sheet whose boxes get ticked one by one: "items" (or "n" plain grey lines), "text" = title of the piece under it, "run" | app: a dark app screen: "text" title, "items" or "n" grey rows
wires: "items" 2-5 names as points one under the other at x (spread over h), lines draw themselves from them to the place px,py | agenda: a day calendar: "text" title,"items" hours,"sub" the coloured event,"from" which row
notes: "n" 1-9 notifications around the picture: "items":["title|small line"], "dim" second when they fade away | bubble: a chat message "text", "me":true for the person's own
phone: a phone's frame (w 0.7,h 1.45) with "text" as its title; put the other layers over it | dial: a round counter: "from","upto" in % ,"text":"45:00" or "%" (counts), "tag" small label above,"done": second when it closes and turns into a tick
typing: a field that types "text" by itself, "tag" a label that pops when done, "for" | bars: "items":["Mon 40",...],"hi": how many are bright | check: a big tick | pic: the client's own logo or picture (w 0.2-0.5), "line":true to make it shine
box: a flat card or frame (r = roundness 0-1, "ln" = edge width, c = fill, c2 = edge) | disc: a flat round shape (c, c2 edge, "ln") | buddy: a simple drawn character (c body, c2 detail, "fig":true the whole body, else head and shoulders)
Any layer may have "sh":true (a soft shadow under it) and "ax","ay","aw","ah" (a point or a small area the layer points or looks at, same units as x, y, w, h).
Plain shapes too: rect (r = roundness 0-1), circle, ring, line, tri, star, heart (c, c2, "line" = outline width), emoji ("text","size")."""
STORY = """You take apart how a video was made, like a motion designer who will build the same kind of video again from nothing. You see {n} sheets: small pictures of the whole video in order, each with its second in yellow. {snd}
Measured by the phone (facts): {facts}
Find its shots: a shot is one idea on the screen (a hard cut, or everything changing by movement, begins a new one). 2 to {few} shots, at the exact seconds, no holes, the first at 0. Look closely at HOW things move: from where, one by one or together, how fast, what overshoots, what turns into what, where the
light is, how the camera moves, where the eye goes.
{about}
Answer JSON: {{"title":"2 to 4 words, Tunisian Arabic: the name of this kind of video","say":"two short sentences in Tunisian Arabic (Arabic letters): what makes this video strong","music":"calm|hype|trap|cinema|darb (the nearest to what is heard)","bg":"#rrggbb of the page behind","pal":{{"acc":"#rrggbb","ink":"#rrggbb",
"paper":"#rrggbb","card":"#rrggbb"}},"learned":[3 to 6 short Tunisian Arabic lines: a trick of movement used here and at which second],"shots":[{{"t":s,"to":s,"name":"2 to 4 words, Tunisian Arabic","see":"English, 30 to 60 words: every element, its place and size, its colour, and exactly how and when it moves","parts":["the
nearest of: {kinds}"],"words":"the main words of this shot in the new video"}}]}}"""
ABOUT = """The new video is about: «{about}». All the words are written anew for it, in Tunisian Arabic (Arabic letters) unless it says otherwise, as short as the original's; invent no prices, numbers, addresses or promises."""
KEEP = """The new video keeps the meaning of the original's words, said in short Tunisian Arabic (Arabic letters); names of brands, people and sites are replaced by «إسم مشروعك»."""
SHOT = """You are a motion designer. A video is being built again by code, shot by shot. You see pictures of shot {no} of the original, in order (4 on a row), each with its second of the whole video in yellow; this shot runs from {t} to {to} s, so subtract {t} to get this shot's own seconds (it lasts {d} s).
The whole video: {shots}
This shot, as described before: {shot}
{about}
Format {ratio}. Colours: {palette}.
Build this shot again with layers, as close as you can to the original: the same things at the same places and sizes, arriving in the same way at the same seconds, the same light, the same emptiness. Something that is there from the shot before begins with "in":"none"; something that leaves leaves as in the original. Never put writing over
writing. Everything written stays long enough to be read.
{parts}
Example (cards rain on a task, then all goes dark but one): {{"layers":[{{"k":"clock","x":0.5,"y":0.075,"w":0.86,"al":"right","size":0.078,"from":9,"upto":21,"run":2.4,"for":2.8,"t":0}},{{"k":"panel","x":0.5,"y":0.5,"w":0.64,"h":0.9,"text":"منتاج فيديو","size":0.085,"bar":0.02,"bar2":0.09,"t":0.12,"to":6.9,"out":"suck"}},{{"k":"pile","x":0.5,"y":0.5,
"w":0.84,"h":0.96,"n":30,"run":2.2,"t":1.05,"to":7,"dim":4.3,"big":"مستعجل!","out":"suck","items":["قصّ الأول|2 ثواني زايدين","ترجمة"]}}]}}
Answer JSON: {{"layers":[2 to 16 layers],"cam":[only if the whole picture moves: {{"t","x":0.5,"y":0.5,"s":1,"rot":0}}]}}"""
CHECK = """You are a strict art director. The upper row (ORIGINAL) is a shot of a video, the lower row (OURS) is the same shot built again by code, at the same seconds. Ours has other words on purpose: don't correct the words or the language, only what is seen: places, sizes, colours, light, what is missing or too much, when and how things move.
This shot: {shot}. It lasts {d} s; the seconds written on the pictures are those of the whole video, this shot begins at {t}.
Our layers now: {layers}
Our camera: {cam}
{parts}
Give the whole list of layers again, corrected so that the lower row looks like the upper one (keep what is good exactly as it is, keep our words). Answer JSON: {{"wrong":[at most 5 short English lines],"layers":[...],"cam":[...]}}"""
WORDS = """These are all the words written in a short animated advert, in the order they come (n = number, k = where: text, sub, tag, big, item = one of a list, «title · small line» when it has one):
{texts}
Write them again so that the same advert is about: «{about}»
Keep the story (the problem, the turn, how it works, the name, the call), the «·», the *stars*, and nearly the same length: longer words don't fit. Tunisian Arabic in Arabic letters unless the subject asks for another language; exact names as given; invent no prices, figures, addresses or promises. Bars and hours keep their numbers.
Answer JSON: {{"say":"one short sentence, Tunisian Arabic","texts":[{{"n":number,"v":"..."}}]}}"""

READ = """You look at a video that will be made again for another subject. Picture 1: small pictures of the whole video in order, each with its second in yellow. {crops}
Measured by the phone (facts): {facts}
The phone has already cut it into shots: {shots}
(k = filmed: a real camera picture, which will be replaced by a free picture from the internet; k = drawn: graphics, which will be drawn again by code.)
Its writing, cropped (n = the number on the crop, shot = the shot it is in, t = its second, v = what the phone could read, maybe empty): {texts}
{about}
Answer JSON: {{"title":"2 to 4 words, Tunisian Arabic: the name of this kind of video","say":"two short sentences in Tunisian Arabic (Arabic letters): what makes this video strong","learned":[3 to 6 short Tunisian Arabic lines: a trick used here and at which second],
"shots":[for EVERY shot above: {{"n":its n,"name":"2 to 4 words, Tunisian Arabic","q":"filmed shots only: 3 to 6 English words to search a free photo or clip that would take its place in the new video","see":"drawn shots only: English, 30 to 60 words: every element, its place and size, its colour, and exactly how and when it moves"}}],
"texts":[for EVERY crop: {{"n":its n,"was":"what is written on the crop, as it is","v":"the words that take its place in the new video, as short as the original"}}]}}"""
AGAIN = """You are a motion designer. A shot of a video is being built again by code. The upper pictures (ORIGINAL) are this shot seen from nearer, the lower ones (OURS) are our build at the same seconds; the seconds on the pictures are those of the whole video, this shot runs from {t} to {to} s
(it lasts {d} s, subtract {t} for its own seconds).
This shot: {shot}
{about}
Format {ratio}. Colours: {palette}.
Our layers now: {layers}
Make the layers again so that ours looks like the original: the same things at the same places and sizes, arriving in the same way at the same seconds, the same light. Keep our words. Never put writing over writing.
{parts}
Answer JSON: {{"layers":[2 to 16 layers],"cam":[only if the whole picture moves: {{"t","x":0.5,"y":0.5,"s":1,"rot":0}}]}}"""


def _n(v):
    x = _num(v, 0, 400)
    return int(x) if x is not None else None


def read_ok(d, shots, texts) -> dict:
    """the answer of «read», only for the shots and crops the phone sent"""
    kind = {n: k for n, k in shots}
    out = []
    for q in d.get("shots") if isinstance(d.get("shots"), list) else []:
        n = _n(q.get("n")) if isinstance(q, dict) else None
        if n not in kind or any(x["n"] == n for x in out):
            continue
        r = {"n": n, "name": _line(q.get("name"), 40)}
        if kind[n] == "filmed":
            r["q"] = re.sub(r"[^A-Za-z0-9 ,'-]", "", _line(q.get("q"), 80)).strip()
        else:
            r["see"] = _line(q.get("see"), 700)
        out.append(r)
    known = {n for n, _ in texts}
    tx = []
    for q in d.get("texts") if isinstance(d.get("texts"), list) else []:
        n = _n(q.get("n")) if isinstance(q, dict) else None
        v = _line(q.get("v"), 300) if isinstance(q, dict) else ""
        if n in known and v and not any(x["n"] == n for x in tx):
            tx.append({"n": n, "v": v, **({"was": _line(q.get("was"), 300)} if _line(q.get("was"), 300) else {})})
    return {"title": _line(d.get("title"), 40), "say": _line(d.get("say"), 400),
            "learned": [x for x in (_line(i, 140) for i in (d.get("learned") if isinstance(d.get("learned"), list) else [])) if x][:6],
            "shots": sorted(out, key=lambda x: x["n"]), "texts": sorted(tx, key=lambda x: x["n"])}


def _num(v, lo, hi):
    return round(min(hi, max(lo, float(v))), 3) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def _line(v, n):
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()[:n]


def _hex(v):
    return v.lower() if isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v) else None


def keys_ok(l) -> list:
    out = []
    for q in l if isinstance(l, list) else []:
        t = _num(q.get("t"), 0, 60) if isinstance(q, dict) else None
        if t is None or len(out) > 11:
            continue
        r = {"t": t}
        for n, lo, hi in (("x", -2, 3), ("y", -2, 3), ("s", .02, 8), ("rot", -720, 720), ("a", 0, 1)):
            v = _num(q.get(n), lo, hi)
            if v is not None:
                r[n] = v
        out.append(r)
    return sorted(out, key=lambda q: q["t"])


def film_ok(layers) -> list:
    """only what can be drawn (the same limits as cast() in js/film.js)"""
    out = []
    for l in layers if isinstance(layers, list) else []:
        if not isinstance(l, dict) or l.get("k") not in KINDS + OLD or len(out) >= 26:
            continue
        r = {"k": l["k"]}
        for n, (lo, hi) in NUMS.items():
            v = _num(l.get(n), lo, hi)
            if v is not None:
                r[n] = v
        for n in ("c", "c2", "ink"):
            v = l.get(n)
            if v in NAMED or _hex(v):
                r[n] = v if v in NAMED else _hex(v)
        for n in ("text", "sub", "tag", "big"):
            v = _line(l.get(n), 160 if n == "text" else 60)
            if v:
                r[n] = v
        if isinstance(l.get("items"), list):
            r["items"] = [x for x in (_line(i, 60) for i in l["items"]) if x][:24]
        for n in ("in", "out"):
            if l.get(n) in GO:
                r[n] = l[n]
        if l.get("al") in ("right", "left", "mid"):
            r["al"] = l["al"]
        if l.get("how") in ("rise", "fade", "type", "still"):
            r["how"] = l["how"]
        for n in ("line", "me", "ap", "sh", "fig"):
            if l.get(n) is True:
                r[n] = True
        if keys_ok(l.get("keys")):
            r["keys"] = keys_ok(l["keys"])
        if r["k"] in ("text", "emoji", "bubble", "typing") and not r.get("text"):
            continue
        out.append(r)
    return out


def shots_ok(l, secs) -> list:
    out = []
    for q in l if isinstance(l, list) else []:
        t = _num(q.get("t"), 0, secs) if isinstance(q, dict) else None
        if t is None or len(out) > 11:
            continue
        to = _num(q.get("to"), 0, secs)
        out.append({"t": t, "to": to if to and to > t else secs, "name": _line(q.get("name"), 40), "see": _line(q.get("see"), 700), "words": _line(q.get("words"), 120), "parts": [p for p in q.get("parts") or [] if p in KINDS][:8] if isinstance(q.get("parts"), list) else []})
    return sorted(out, key=lambda q: q["t"])


def _js(v, n=9000):
    return json.dumps(v, ensure_ascii=False)[:n]


def _about(job):
    a = _line(job.get("about"), 500).replace("»", "")
    return ABOUT.format(about=a) if a else KEEP


def run(ask, step: str, job: dict, parts: list, sound: bool) -> dict:
    """ask(parts, temperature) -> dict. parts: the sheets (and the sound), ready to send"""
    facts = job.get("facts") if isinstance(job.get("facts"), dict) else {}
    if step == "words":
        texts = [(int(x["n"]), _line(x.get("k"), 8), _line(x.get("v"), 700)) for x in job.get("texts") or [] if isinstance(x, dict) and _num(x.get("n"), 0, 400) is not None][:120]
        about = _line(job.get("about"), 500).replace("»", "")
        if not texts or not about:
            raise ValueError("nothing to write")
        d = ask([{"text": WORDS.format(texts="\n".join(f"{n} ({k}): {v}" for n, k, v in texts), about=about)}], .5)
        known = {n for n, _, _ in texts}
        return {"say": _line(d.get("say"), 300), "texts": [{"n": int(x["n"]), "v": _line(x["v"], 700)} for x in d.get("texts") or [] if isinstance(x, dict) and _num(x.get("n"), 0, 400) is not None and int(x["n"]) in known and _line(x.get("v"), 700)]}
    if not parts:
        raise ValueError("no pictures")
    if step == "read":
        secs = _num(facts.get("secs"), .5, 120) or 10
        shots = []
        for q in job.get("shots") or []:
            n, t = (_n(q.get("n")), _num(q.get("t"), 0, secs)) if isinstance(q, dict) else (None, None)
            if n is not None and t is not None and not any(x[0] == n for x in shots) and len(shots) < 24:
                to = _num(q.get("to"), 0, secs)
                shots.append((n, "filmed" if q.get("k") == "filmed" else "drawn", t, to if to and to > t else secs))
        texts = []
        for q in job.get("texts") or []:
            n = _n(q.get("n")) if isinstance(q, dict) else None
            if n is not None and not any(x[0] == n for x in texts) and len(texts) < 60:
                texts.append((n, {"n": n, "k": _line(q.get("k"), 8), "shot": _n(q.get("shot")), "t": _num(q.get("t"), 0, secs), "v": _line(q.get("v"), 300)}))
        if not shots:
            raise ValueError("no shots")
        pics = len(parts) - bool(sound)
        q = READ.format(crops="Picture 2: the writing of the video, each crop numbered «#n» in yellow." if pics > 1 and texts else "",
                        facts=_js({k: facts.get(k) for k in ("secs", "ratio", "cuts", "hits", "palette") if k in facts}, 4000),
                        shots=_js([{"n": n, "t": t, "to": to, "k": k} for n, k, t, to in shots], 4000),
                        texts=_js([x for _, x in texts], 7000) if texts else "none", about=_about(job))
        d = ask(parts + [{"text": q}], .3)
        r = read_ok(d, [(n, k) for n, k, _, _ in shots], texts)
        if not r["shots"]:
            raise RuntimeError("no shots")
        return r
    if step == "story":
        secs = _num(facts.get("secs"), .5, 60) or 10
        d = ask(parts + [{"text": STORY.format(n=len(parts) - bool(sound), snd="You also hear its sound: the hits of the picture land on the hits of the sound." if sound else "It has no sound.", facts=_js(facts, 5000), few=9, about=_about(job), kinds=", ".join(KINDS))}], .2)
        shots, pal = shots_ok(d.get("shots"), secs), d.get("pal") if isinstance(d.get("pal"), dict) else {}
        if not shots:
            raise RuntimeError("no shots")
        return {"title": _line(d.get("title"), 40), "say": _line(d.get("say"), 400), "music": d.get("music") if d.get("music") in ("calm", "hype", "trap", "cinema", "darb") else "calm", **({"bg": _hex(d["bg"])} if _hex(d.get("bg")) else {}),
                "pal": {k: _hex(pal[k]) for k in ("acc", "ink", "paper", "card") if _hex(pal.get(k))}, "learned": [x for x in (_line(i, 140) for i in (d.get("learned") if isinstance(d.get("learned"), list) else [])) if x][:6], "shots": shots}
    shot = shots_ok([job.get("shot")], 60)
    if not shot:
        raise ValueError("no shot")
    s, pal = shot[0], {k: v for k, v in (facts.get("palette") or {}).items() if k in NAMED and _hex(v)} if isinstance(facts.get("palette"), dict) else {}
    d_ = round(s["to"] - s["t"], 2)
    if step == "again":
        q = AGAIN.format(t=s["t"], to=s["to"], d=d_, shot=_js({k: s.get(k) for k in ("name", "see")}), about=_about(job), ratio=_line(facts.get("ratio"), 5) or "9:16",
                         palette=_js(pal), layers=_js(film_ok(job.get("layers")), 14000), parts=PARTS)
        d = ask(parts + [{"text": q}], .25)
    elif step == "shot":
        q = SHOT.format(no=int(_num(job.get("n"), 1, 20) or 1), t=s["t"], to=s["to"], d=d_, shots=_js([{k: x.get(k) for k in ("n", "t", "to", "see")} for x in job.get("shots") or [] if isinstance(x, dict)][:12], 7000), shot=_js(s), about=_about(job), ratio=_line(facts.get("ratio"), 5) or "9:16", palette=_js(pal), parts=PARTS)
        d = ask(parts + [{"text": q}], .3)
    else:
        d = ask(parts + [{"text": CHECK.format(shot=_js(s), d=d_, t=s["t"], layers=_js(film_ok(job.get("layers")), 14000), cam=_js(keys_ok(job.get("cam"))), parts=PARTS)}], .2)
    got = film_ok(d.get("layers"))
    if not got:
        raise RuntimeError("no layers")
    return {"layers": got, "cam": keys_ok(d.get("cam")), **({"wrong": [_line(x, 160) for x in d.get("wrong") or []][:5]} if step == "check" and isinstance(d.get("wrong"), list) else {})}
