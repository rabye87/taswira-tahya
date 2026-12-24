"""🎬 The studio's agents: the app's editor (studio.html) sends what is on the timeline, small pictures of it and its sound;
Gemini watches, listens and answers with edits. The answer is data: only the known edits below, checked and clamped, get
back to the phone, which does them one by one in front of the person. Nothing here touches files or runs anything."""
import base64
import json
import math
import re
import time
from collections import defaultdict, deque

import httpx

LOOKS = ("none", "warm", "cinema", "cool", "bw", "vivid")
ZOOMS = ("none", "in", "out")
TRANS = ("none", "fade", "white", "zoom", "blur", "shake")
MUSIC = ("calm", "hype", "trap", "cinema", "darb")
SFX = ("whoosh", "pop", "ding", "boom", "click", "rise")
ANIM = ("pop", "words", "type", "none", "one")
MOVE = ("bounce", "shake", "pulse", "none")
STYLES = ("bold", "gold", "box", "neon", "clean")
LANGS = ("", "tn", "ar", "fr", "en", "it", "de", "es", "tr")
POS = ("top", "mid", "low")
RATIOS = ("9:16", "1:1", "16:9", "4:5")
TOOLS = ("upscale", "hands", "talk", "lips", "move")
ACTS = ("wave", "gest", "clap", "dance", "turn", "near", "far", "side")
GONE = ("texts", "music", "sfx", "stickers", "sounds", "fx")
FX = ("shake", "pulse", "flash", "glitch", "vhs", "film", "rain", "lightning", "snow", "confetti", "hearts", "petals", "stars", "sparks", "fire", "smoke", "leak", "focus", "bars", "mirror", "split", "invert")
FIND = ("sound", "music", "photo", "video")
MAX_PICS, MAX_PIC, MAX_SOUND, MAX_PROJECT = 16, 120_000, 3_000_000, 24_000
used: dict = defaultdict(deque)

OPS = """{"op":"cut","a":s,"b":s} removes that stretch | {"op":"text","t":s,"d":s,"text":"...","pos":"top|mid|low","style":"bold|gold|box|neon","anim":"pop|words|type|none"} (words: each word lights up as it is said, best for captions of 2 to 6 words)
| {"op":"music","kind":"calm|hype|trap|cinema|darb"} (one piece under everything, it goes down under speech by itself; darb = darbouka) | {"op":"beat"} (clips end on its beat)
| {"op":"sfx","t":s,"kind":"whoosh|pop|ding|boom|click|rise"} | {"op":"sticker","t":s,"d":s,"e":"one emoji","x":0-1,"y":0-1,"anim":"bounce|shake|pulse|none"} (never over a face; few)
| {"op":"zoom","clip":id,"kind":"in|out|none"} | {"op":"look","clip":id or "all","look":"none|warm|cinema|cool|bw|vivid"}
| {"op":"speed","clip":id,"x":0.5-2} | {"op":"volume","id":clip or audio id,"v":0-2} | {"op":"trans","clip":id,"kind":"none|fade|white|zoom|blur|shake"} (how that clip begins)
| {"op":"length","clip":id,"d":seconds} (pictures only) | {"op":"move","clip":id,"to":index} | {"op":"ratio","r":"9:16|1:1|16:9|4:5"}
| {"op":"fx","t":s,"d":s,"kind":"shake|pulse|flash|glitch|vhs|film|rain|lightning|snow|confetti|hearts|petals|stars|sparks|fire|smoke|leak|focus|bars|mirror|split|invert"} (an effect over the picture: leak = warm light, focus = dark
edges, bars = cinema bars, pulse = zoom on a beat, split = four pictures; shake, flash, glitch about 1 s; rain, snow, film and such as long as asked)
| {"op":"find","what":"sound|music|photo|video","q":"1 to 3 plain English words","t":s,"d":s,"as":"over|clip"} (looks in free libraries and adds what it finds: any real sound
(applause, car horn, thunder...), a longer piece of music, a photo or a short video of something. as, for a photo: over the picture, or clip = its own full-screen piece)
| {"op":"skill","id":"one of the project's skills"} (a ready recipe: instead of doing the same by hand, when its name is asked) | {"op":"learn","name":"...","ask":"..."} (the person
says to remember a way of editing under a name)
| {"op":"remove","what":"texts|music|sfx|stickers|sounds|fx"} (all of them; sounds = the voices and songs added)
| {"op":"tool","clip":id,"tool":"upscale|hands|talk|lips|move","move":"wave|gest|clap|dance|turn|near|far|side"} (better quality; a picture talks with
its hands to the voice added; a picture talks; a video's lips follow the added voice; a picture makes that movement, no voice. Slow, on the
server, and it starts at once: only when asked)"""
OPS_44 = """
| {"op":"drop","id":"id of a clip, text, sticker, photo, effect or sound"} takes away just that one | {"op":"set","id":"id of a text, sticker, photo, effect or sound","t":s,"d":s,"text":"...",
"pos":"top|mid|low","style":"bold|gold|box|neon","size":0.5-2 for a text or 0.1-1 of the width for a sticker or photo,"s":0.1-1 strength of an effect} changes what is already there: only
the fields to change | {"op":"adjust","clip":id or "all","b":0.5-1.5,"c":0.5-1.5,"s":0.5-1.5} light, contrast, colour strength (1 = as now)"""
OPS_46 = """
| {"op":"captions","to":"" or "tn|ar|fr|en|it|de|es|tr"} writes everything that is said, word by word at its exact time (another agent hears it; to = translated into that
language, "" = as it is said). Always use this one for captions, subtitles or a translation of the speech, never "text", and nobody has to listen first. "text" is only for a title or
words the person gave. Also style "clean" and anim "one" (one big word at a time). The captions already there are the texts with cap: a style, pos, size or anim set on one is set on all"""
BACK = ("none", "blur", "dark", "bw", "white", "black", "sunset", "ocean", "violet", "green")
VOICE = ("none", "clean", "deep", "high", "kid", "robot", "phone", "echo", "hall", "giant")
OPS_47 = """
| {"op":"bg","clip":id or "all","kind":"none|blur|dark|bw|white|black|sunset|ocean|violet|green"} what is behind the person (cut out by the phone) | {"op":"track","clip":id or "all","on":true}
the camera follows the face and fills the picture (also turns a wide video into a tall one) | {"op":"clean"} takes the noise out of the voices and evens them | {"op":"voice","kind":"none|deep|high|kid|
robot|phone|echo|hall|giant"} changes how the voices sound (none = as recorded; add "id" of a clip or sound for just that one) | {"op":"auto"} the whole edit at once (silence, clean voice, camera, colours,
music, captions): only when asked to do everything alone. In set, "behind":true puts a text, sticker or photo behind the person"""
PROMPT = """You are a team of professional video editors (director, sound, writer, colour) working inside a phone editor like CapCut.
You see pictures of the timeline in order (their times: {times}) and hear its sound. The project as JSON:
{project}
The person asks (Tunisian Arabic): «{ask}»
Do what is asked, no more than needed; for an open request ("make it professional") make a tight, tasteful edit: cut silences and
dead time, light punch-ins, one consistent look, few transitions, captions only of words really said (exact words, same language,
Arabic script for Tunisian), a short title only if it helps. Never invent facts or words.
All times are seconds on the timeline AS IT IS NOW, before any of your edits. Clip ids and audio ids come from the project.
If the project has "memory", it is what this person told you to remember: follow it unless they ask otherwise now; "focus" = what was touched last («ها», «هاذي» mean it), "done" = the last orders.
Things on the picture at the same moment get different places, the texts of one video share one style and colour, and a sound never covers the speech.
Answer JSON: {{"say": "one or two short sentences in Tunisian Arabic (Arabic letters): what you did", "ops": [at most 60 of:
{ops}], each with "why": 3 to 8 words in Tunisian Arabic}}"""


OPS_48 = """
| {"op":"turn","clip":id,"by":90|-90|180,"flip":true} turns a clip by quarters and/or mirrors it | {"op":"freeze","t":s,"d":s} the picture stops there for a while | {"op":"reverse","clip":id} the clip runs backwards
(silent, 20 s at most) | track may have "near":true = close to the face. In set, "color":"#rrggbb" for a text"""


OPS_49 = """
| {"op":"read","id":text id} a free voice reads a written text aloud (no id = all of them) | {"op":"read","text":"...","t":s} reads a sentence that is not written | {"op":"nudge","s":-0.25} all captions a little earlier (negative) or later"""


OPS_50 = """
| captions may also have "pos":"top|mid|low", "color":"#rrggbb", "size":0.5-2, "style":"bold|gold|box|neon|clean" (only when asked); text may have "color":"#rrggbb"; auto may have "to" like captions
| {"op":"copy","clip":id} the same clip once more"""


OPS_51 = """
| {"op":"wear","clip":id or "all","kind":"none|white|black|red|blue|sky|green|yellow|orange|pink|violet|grey|beige|brown","all":true for the whole outfit, not only the top} the colour of the clothes (another garment
is not possible: say so and offer a colour) | bg may be {"op":"bg","kind":"photo","q":"two or three English words","said":"the same in Tunisian"}: a free picture of that place goes behind the person"""
WEAR = ("none", "white", "black", "red", "blue", "sky", "green", "yellow", "orange", "pink", "violet", "grey", "beige", "brown")


OPS_52 = """
| {"op":"motion","t":s,"d":s,"kind":"title|lower|list|count|ring|chart|arrow|circle|follow|progress|wipe|intro|outro|quote", "text":"...","sub":"small second line","items":["..."],"from":0,"to":100,"unit":"%","color":"#rrggbb","x":0-1,"y":0-1,"s":0.5-1.5} motion
graphics drawn over the video: title = big animated title, lower = name and job bar, list = points one after the other (items), count = number that counts up to «to» (text = what it counts), ring = a percentage (to), chart = bars (items like "coffee 62"),
arrow / circle = points at the place x,y of the picture, follow = follow button that gets tapped, progress = time bar for the whole video, wipe = coloured shapes over a cut (t = 0.5 s before the cut, d 1), intro / outro = full page opening / end card, quote = a saying. *stars* around a
word of text colour it. One accent colour for the whole video. Not over a face, not two at the same place and time, readable time (2.5 s or more).
| {"op":"motion","kind":"free","name":"short Tunisian name","t":s,"d":s,"layers":[up to 24]} your own animation, when the kinds above don't fit: layer = {"k":"rect|circle|ring|line|tri|star|heart|text|emoji","x":0-1,"y":0-1 (its centre),"w","h":parts of the picture's
short side,"c":"#rrggbb","c2":second colour of a gradient,"r":0-1 roundness,"a":0-1,"rot":degrees,"line":0-0.1 (outline only),"text":"...","size":0.04-0.4,"t":when it comes (s, from the start of the animation),"to":when it leaves,"in":"pop|up|down|left|right|fade|draw|spin|wipe|none",
"out":same,"loop":"spin|float|pulse|swing|shake|none","keys":[{"t":s,"x","y","s":scale,"rot","a"}] (moves with easing through these moments)}. Work like a motion designer: one idea, 5 to 14 layers, things come 0.1 to 0.3 s after each other, two or three colours, text large and never
covered, empty space around; build objects from shapes. «taste» in the project = a design this person kept.
| {"op":"scene","kind":"night|sun|sea|rose|paper|leaf","d":s,"to":index} a full page with a moving background (for a video made only of animation, or a card between clips; motion goes over it; its time must be known: it is added at «to», else at the end) | remove may have "what":"motion";
set works on motions too (id, t, d, text, x, y, color, size)"""
MOTION = ("title", "lower", "list", "count", "ring", "chart", "arrow", "circle", "follow", "progress", "wipe", "intro", "outro", "quote", "free")
WALLS = ("night", "sun", "sea", "rose", "paper", "leaf")


def _has(v):
    return v is not None and not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v)


def motion_ok(layers) -> list:
    """the layers of a free animation, only what can be drawn (the same limits as design() in js/motion.js)"""
    out = []
    ins, loops = ("pop", "up", "down", "left", "right", "fade", "draw", "spin", "wipe", "none"), ("spin", "float", "pulse", "swing", "shake", "none")
    for l in layers if isinstance(layers, list) else []:
        if not isinstance(l, dict) or l.get("k") not in ("rect", "circle", "ring", "line", "tri", "star", "heart", "text", "emoji") or len(out) >= 24:
            continue
        r = {"k": l["k"]}
        for n, lo, hi in (("x", -.5, 1.5), ("y", -.5, 1.5), ("w", .005, 3), ("h", .005, 3), ("r", 0, 1), ("a", 0, 1), ("rot", -720, 720), ("line", 0, .2), ("size", .015, .8), ("t", 0, 60), ("to", 0, 60)):
            if _has(l.get(n)):
                r[n] = _n(l[n], lo, hi)
        for n in ("c", "c2"):
            if re.fullmatch(r"#[0-9a-fA-F]{6}", str(l.get(n) or "")):
                r[n] = l[n]
        for n, ok in (("in", ins), ("out", ins), ("loop", loops)):
            if l.get(n) in ok:
                r[n] = l[n]
        if l["k"] in ("text", "emoji"):
            r["text"] = re.sub(r"\s+", " ", str(l.get("text") or "")).strip()[:120]
            if not r["text"]:
                continue
        ks = [{n: _n(q[n], lo, hi) for n, lo, hi in (("t", 0, 60), ("x", -.5, 1.5), ("y", -.5, 1.5), ("s", 0, 8), ("rot", -1440, 1440), ("a", 0, 1)) if _has(q.get(n))} for q in (l.get("keys") or [])[:12] if isinstance(q, dict) and _has(q.get("t"))] if isinstance(l.get("keys"), list) else []
        if ks:
            r["keys"] = ks
        out.append(r)
    return out


def _words(o, r):
    for n, most in (("text", 160), ("sub", 120), ("unit", 6)):
        v = re.sub(r"\s+", " ", str(o.get(n) or "")).strip()[:most]
        if v:
            r[n] = v
    if isinstance(o.get("items"), list):
        r["items"] = [i for i in (re.sub(r"\s+", " ", str(x)).strip()[:80] for x in o["items"][:6]) if i]
    for n in ("from", "to"):
        if _has(o.get(n)):
            r[n] = _n(o[n], -1e9, 1e9)
    if re.fullmatch(r"#[0-9a-fA-F]{6}", str(o.get("color") or "")):
        r["color"] = o["color"]
    return r


def _look(o, r, size=True):
    """the look asked for a text, only what is valid"""
    if re.fullmatch(r"#[0-9a-fA-F]{6}", str(o.get("color") or "")):
        r["color"] = o["color"]
    if size:
        if o.get("pos") in POS:
            r["pos"] = o["pos"]
        if o.get("style") in STYLES:
            r["style"] = o["style"]
        if isinstance(o.get("size"), (int, float)):
            r["size"] = _n(o["size"], 0.5, 2)


OPS_54 = """
| {"op":"draw","text":"what the picture shows, in the person's own words","as":"clip|over|back","t":s,"d":s} a NEW picture painted from words by the app's own painter (about half a minute): only when they ask to draw, generate or imagine a picture (ولّد، ارسم، تخيّل); clip = a clip of the timeline, over = a small picture on top,
back = behind the person. A real photo of something is «find» | {"op":"move_style","id":text or motion id or "all","name":"exactly one of moves"} how a text or animation enters or moves (the ones this phone learnt: «moves» in the JSON)"""


def ops_for(project) -> str:
    return OPS + (OPS_44 if project.get("v", 0) >= 44 else "") + (OPS_46 if project.get("v", 0) >= 46 else "") + (OPS_47 if project.get("v", 0) >= 47 else "") + (OPS_48 if project.get("v", 0) >= 48 else "") + (OPS_49 if project.get("v", 0) >= 49 else "") + (OPS_50 if project.get("v", 0) >= 50 else "") + (OPS_51 if project.get("v", 0) >= 51 else "") + (OPS_52 if project.get("v", 0) >= 52 else "") + (OPS_54 if project.get("v", 0) >= 54 else "")        # an older page doesn't know them


def _n(v, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError
    return round(min(hi, max(lo, float(v))), 3)


def clean(ops, project) -> list:
    clips = {c["id"]: c for c in project["clips"]}
    sounds = {a["id"] for a in project.get("audio", [])}
    things = sounds | {x["id"] for k in ("texts", "stickers", "effects", "photos", "motions") for x in project.get(k) or [] if isinstance(x, dict) and isinstance(x.get("id"), str)}
    dur, out = project["dur"], []
    if project.get("v", 0) >= 46 and isinstance(ops, list):       # captions written by ear have the wrong words and times: they are heard properly instead
        mine = [o for o in ops if isinstance(o, dict) and o.get("op") == "text" and o.get("anim") == "words"]
        if len(mine) > 1:
            ops = [o for o in ops if not any(o is q for q in mine)] + [{"op": "captions", "to": "", "why": "الكلام في وقتو"}]
    for o in ops if isinstance(ops, list) else []:
        try:
            k = o["op"]
            if k == "cut":
                r = {"a": _n(o["a"], 0, dur), "b": _n(o["b"], 0, dur)}
                if r["b"] - r["a"] < 0.08:
                    continue
            elif k == "text":
                t = _n(o["t"], 0, max(0, dur - 0.2))
                r = {"t": t, "d": _n(o["d"], 0.3, max(0.3, dur - t)), "text": re.sub(r"\s+", " ", str(o["text"])).strip()[:120],
                     "pos": "low" if o.get("anim") == "words" and o.get("pos") == "mid" else o.get("pos") if o.get("pos") in POS else "low", "style": o.get("style") if o.get("style") in STYLES else "bold", "anim": o.get("anim") if o.get("anim") in ANIM else "pop"}
                if not r["text"]:
                    continue
                if project.get("v", 0) >= 50:
                    _look(o, r, size=False)
            elif k == "volume":
                if o["id"] not in clips and o["id"] not in sounds:
                    continue
                r = {"id": o["id"], "v": _n(o["v"], 0, 2)}
            elif k == "music":
                if o["kind"] not in MUSIC:
                    continue
                r = {"kind": o["kind"]}
            elif k == "beat":
                r = {}
            elif k == "motion":
                if project.get("v", 0) < 52 or o.get("kind") not in MOTION:
                    continue
                m, t = o["kind"], _n(o.get("t", 0), 0, max(0, dur - 0.4))
                r = _words(o, {"kind": m, "t": 0.0 if m == "progress" else t, "d": dur if m == "progress" else _n(o.get("d", 3.5), 0.5, max(0.5, dur - t))})
                for n, lo, hi in (("x", 0.05, 0.95), ("y", 0.05, 0.95), ("s", 0.4, 1.8)):
                    if _has(o.get(n)):
                        r[n] = _n(o[n], lo, hi)
                if m == "free":
                    r["layers"], r["name"] = motion_ok(o.get("layers")), re.sub(r"\s+", " ", str(o.get("name") or "")).strip()[:30] or "تصميم"
                    if not r["layers"]:
                        continue
                elif (m in ("title", "lower", "quote", "intro") and not r.get("text")) or (m in ("list", "chart") and not r.get("items")) or (m in ("count", "ring") and "to" not in r):
                    continue
            elif k == "draw":
                q = re.sub(r"\s+", " ", str(o.get("text") or "")).strip()[:300]
                if project.get("v", 0) < 54 or len(q) < 2:
                    continue
                r = {"text": q, "as": o.get("as") if o.get("as") in ("clip", "over", "back") else "clip", **({"t": _n(o["t"], 0, dur)} if _has(o.get("t")) else {}), **({"d": _n(o["d"], 0.5, 60)} if _has(o.get("d")) else {})}
            elif k == "move_style":
                ids = {x.get("id") for n in ("texts", "motions") for x in project.get(n) or [] if isinstance(x, dict)}
                if project.get("v", 0) < 54 or o.get("name") not in (project.get("moves") or []) or (o.get("id") != "all" and o.get("id") not in ids):
                    continue
                r = {"id": o["id"], "name": o["name"]}
            elif k == "scene":
                if project.get("v", 0) < 52 or o.get("kind") not in WALLS:
                    continue
                r = {"kind": o["kind"], "d": _n(o.get("d", 5), 1, 60), **({"to": int(_n(o["to"], 0, len(clips)))} if _has(o.get("to")) else {})}
            elif k == "wear":
                if project.get("v", 0) < 51 or o.get("kind") not in WEAR:
                    continue
                r = {"kind": o["kind"], **({"clip": o["clip"]} if o.get("clip") in clips else {}), **({"all": True} if o.get("all") is True else {})}
            elif k == "bg" and o.get("kind") == "photo":
                q = re.sub(r"[^A-Za-z0-9 -]", " ", str(o.get("q") or "")).strip()[:60]
                if project.get("v", 0) < 51 or not q:
                    continue
                r = {"kind": "photo", "q": q, "said": str(o.get("said") or "")[:30], **({"clip": o["clip"]} if o.get("clip") in clips else {})}
            elif k == "copy":
                if project.get("v", 0) < 50 or o["clip"] not in clips:
                    continue
                r = {"clip": o["clip"]}
            elif k in ("read", "nudge"):
                if project.get("v", 0) < 49:
                    continue
                if k == "nudge":
                    r = {"s": _n(o["s"], -2, 2)}
                elif o.get("id"):
                    if o["id"] not in {x.get("id") for x in project.get("texts", [])}:
                        continue
                    r = {"id": o["id"]}
                elif str(o.get("text") or "").strip():
                    r = {"text": str(o["text"]).strip()[:400], "t": _n(o.get("t", 0), 0, dur)}
                else:
                    r = {}
            elif k in ("turn", "freeze", "reverse"):
                if project.get("v", 0) < 48:
                    continue
                if k == "freeze":
                    r = {"t": _n(o["t"], 0, dur), "d": _n(o.get("d", 2), 0.5, 10)}
                else:
                    if o["clip"] not in clips:
                        continue
                    r = {"clip": o["clip"]}
                    if k == "turn":
                        if o.get("by") in (90, -90, 180):
                            r["by"] = o["by"]
                        if o.get("flip") is True:
                            r["flip"] = True
                        if len(r) < 2:
                            continue
            elif k in ("bg", "track", "clean", "voice", "auto"):
                if project.get("v", 0) < 47:
                    continue
                r = {}
                if k in ("bg", "track") and o.get("clip") in clips:
                    r["clip"] = o["clip"]
                if k in ("clean", "voice") and (o.get("id") in clips or o.get("id") in sounds):
                    r["id"] = o["id"]
                if k == "track" and o.get("near") is True:
                    r["near"] = True
                if k in ("track", "clean") and o.get("on") is False:
                    r["on"] = False
                if k == "auto" and project.get("v", 0) >= 50 and o.get("to") in LANGS:
                    r["to"] = o["to"]
                if k in ("bg", "voice"):
                    if o["kind"] not in (BACK if k == "bg" else VOICE):
                        continue
                    r["kind"] = o["kind"]
            elif k == "captions":
                if project.get("v", 0) < 46 or any(x["op"] == "captions" for x in out):
                    continue
                r = {"to": o.get("to") if o.get("to") in LANGS else ""}
                if project.get("v", 0) >= 50:
                    _look(o, r)
            elif k == "fx":
                if o["kind"] not in FX:
                    continue
                t = _n(o["t"], 0, max(0, dur - 0.2))
                r = {"t": t, "d": _n(o.get("d", 2), 0.2, max(0.2, dur - t)), "kind": o["kind"]}
            elif k == "find":
                q = re.sub(r"[^A-Za-z0-9 -]", " ", str(o["q"])).strip()[:60]
                if o["what"] not in FIND or not q:
                    continue
                r = {"what": o["what"], "q": q, "t": _n(o.get("t", 0), 0, dur), "d": _n(o.get("d", 3), 0.5, 30), "as": "clip" if o.get("as") == "clip" or o["what"] == "video" else "over"}
            elif k == "skill":
                r = {"id": re.sub(r"\W", "", str(o["id"]))[:24]}
            elif k == "learn":
                r = {"name": str(o["name"]).strip()[:40], "ask": str(o["ask"]).strip()[:400]}
                if not r["name"] or not r["ask"]:
                    continue
            elif k == "remove":
                if o["what"] not in GONE and not (o["what"] == "motion" and project.get("v", 0) >= 52):
                    continue
                r = {"what": o["what"]}
            elif k == "drop":
                if o["id"] not in things and o["id"] not in clips or (o["id"] in clips and len(clips) < 2):
                    continue
                r = {"id": o["id"]}
            elif k == "set":
                if o["id"] not in things:
                    continue
                r = {"id": o["id"]}
                for key, lo, hi in (("t", 0, dur), ("d", 0.2, max(0.2, dur)), ("size", 0.1, 2), ("s", 0.1, 1)):
                    if o.get(key) is not None:
                        r[key] = _n(o[key], lo, hi)
                for key, allowed in (("pos", POS), ("style", STYLES), ("anim", ANIM)):
                    if o.get(key) in allowed:
                        r[key] = o[key]
                if str(o.get("text") or "").strip() and o["id"] in {x.get("id") for x in project.get("texts", [])}:
                    r["text"] = re.sub(r"\s+", " ", str(o["text"])).strip()[:120]
                if re.fullmatch(r"#[0-9a-fA-F]{6}", str(o.get("color") or "")):
                    r["color"] = o["color"]
                if o["id"] in {x.get("id") for x in project.get("motions") or [] if isinstance(x, dict)}:
                    r.pop("s", None)
                    _words(o, r)
                    for key in ("x", "y"):
                        if _has(o.get(key)):
                            r[key] = _n(o[key], 0.05, 0.95)
                if isinstance(o.get("behind"), bool):
                    r["behind"] = o["behind"]
                if len(r) < 2:
                    continue
            elif k == "adjust":
                if o["clip"] != "all" and o["clip"] not in clips:
                    continue
                r = {"clip": o["clip"], **{q: _n(o[q], 0.5, 1.5) for q in ("b", "c", "s") if o.get(q) is not None}}
                if len(r) < 2:
                    continue
            elif k == "sfx":
                if o["kind"] not in SFX:
                    continue
                r = {"t": _n(o["t"], 0, dur), "kind": o["kind"]}
            elif k == "sticker":
                e = str(o["e"]).strip()
                if not e or len(e) > 8 or any(ch.isalnum() or ch in "<>&\"'" for ch in e):
                    continue
                t = _n(o["t"], 0, max(0, dur - 0.3))
                r = {"t": t, "d": _n(o["d"], 0.3, max(0.3, dur - t)), "e": e, "x": _n(o.get("x", 0.5), 0.08, 0.92), "y": _n(o.get("y", 0.25), 0.08, 0.92),
                     "anim": o.get("anim") if o.get("anim") in MOVE else "bounce"}
            elif k == "ratio":
                if o["r"] not in RATIOS:
                    continue
                r = {"r": o["r"]}
            elif k in ("zoom", "look", "speed", "trans", "length", "move", "tool"):
                if o["clip"] not in clips and not (k == "look" and o["clip"] == "all"):
                    continue
                r = {"clip": o["clip"]}
                if k == "speed":
                    r["x"] = _n(o["x"], 0.5, 2)
                elif k == "length":
                    if clips[o["clip"]].get("type") != "image":
                        continue
                    r["d"] = _n(o["d"], 0.5, 30)
                elif k == "move":
                    r["to"] = int(_n(o["to"], 0, len(clips) - 1))
                else:
                    key, allowed = {"zoom": ("kind", ZOOMS), "trans": ("kind", TRANS), "look": ("look", LOOKS), "tool": ("tool", TOOLS)}[k]
                    if o[key] not in allowed:
                        continue
                    r[key] = o[key]
                    if r.get("tool") == "move":
                        r["move"] = o.get("move") if o.get("move") in ACTS else "wave"
            else:
                continue
            out.append({"op": k, **r, "why": str(o.get("why", ""))[:80]})
        except (KeyError, TypeError, ValueError):
            continue
        if len(out) >= 60:
            break
    return out


def read_project(text: str, empty: bool = False) -> dict:
    if len(text) > MAX_PROJECT:
        raise ValueError("project too big")
    p = json.loads(text)
    ids = [c["id"] for c in p["clips"]]
    if not (ids or empty) or len(ids) > 80 or not all(isinstance(i, str) and re.fullmatch(r"\w{1,24}", i) for i in ids):
        raise ValueError("bad project")
    p["dur"] = _n(p["dur"], 0, 3600)
    p["audio"] = [a for a in p.get("audio", []) if isinstance(a, dict) and isinstance(a.get("id"), str)][:30]
    return p


def allowed(uid, owner: bool, most: int = 200, guests: int = 8) -> bool:
    q, now = used[uid], time.time()
    while q and now - q[0] > 86400:
        q.popleft()
    if len(q) >= (most if owner else guests):
        return False
    q.append(now)
    return True


EARS, EYES = ("read", "nudge", "clean", "voice", "cut", "text", "captions", "sfx", "volume", "music", "beat", "find", "remove", "drop", "set"), ("bg", "wear", "copy", "track", "turn", "freeze", "reverse", "adjust", "zoom", "look", "trans", "fx", "sticker", "speed", "length", "move", "ratio", "motion", "scene")


def half(gem, who: str, project: dict, ask: str, pics: list, times: list, sound: bytes) -> dict:
    """⚡ 4.3 one half of the work, quickly: «ears» only listens (words, cuts, sounds), «eyes» only looks (camera, colours, effects)."""
    me = EARS if who == "ears" else EYES
    parts = [{"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(sound).decode()}}] if who == "ears" else \
            [{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(p).decode()}} for p in pics]
    rule = f"\nA colleague does the other half at the same time: you {'only hear the sound' if who == 'ears' else 'only see the pictures'}, and use only these ops: {', '.join(me)}."
    d = gem(parts + [{"text": PROMPT.format(ops=ops_for(project), times=times, project=json.dumps(project, ensure_ascii=False), ask=ask.replace("»", "")) + rule}], 7000)
    if not isinstance(d, dict):
        raise RuntimeError("no answer")
    return {"say": str(d.get("say", ""))[:300], "ops": [o for o in clean(d.get("ops"), project) if o["op"] in me]}


def _parts(pics, sound):
    return [{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(p).decode()}} for p in pics] + ([{"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(sound).decode()}}] if sound else [])


THINK, _best = ({"thinkingLevel": "low"}, {"thinkingBudget": 1024}, None), {}


def _call(api, key, models, parts, temp=0.4, wait=75, patient=0) -> dict:
    """5.4 one careful question answered in JSON, as quickly as it can be: a little thinking only (left alone, Gemini thinks for half a
    minute), the model and the setting that worked are asked first the next time, and a busy model is left at once for the next one.
    5.8 patient: when every model says «too many this minute», wait as long as it asks (at most so many seconds) and try once more"""
    late = time.time() + patient
    while True:
        try:
            return _once(api, key, models, parts, temp, wait)
        except Full as e:
            if e.secs is None or time.time() + e.secs > late:
                raise
            time.sleep(e.secs + .5)


class Full(RuntimeError):
    """every model is used up; secs: how long until there is room again, None when it is for the day"""
    def __init__(self, secs=None):
        super().__init__("HTTP 429" + (" for today" if secs is None else ""))
        self.secs = secs


def _room(r):
    """what a 429 says: seconds to wait, or None when the day's share is gone"""
    try:
        d = r.json()["error"].get("details") or []
        if any("PerDay" in str(v.get("quotaId", "")) for x in d for v in x.get("violations") or []):
            return None
        w = next((x["retryDelay"] for x in d if x.get("retryDelay")), "20s")
        return min(65.0, max(1.0, float(str(w).rstrip("s"))))
    except (KeyError, ValueError, TypeError, AttributeError):
        return 20.0


def _once(api, key, models, parts, temp, wait) -> dict:
    why, end, full = "no model", time.time() + wait * 1.6, []
    with httpx.Client(timeout=wait) as c:
        names = models(c)[:4]
        for m in ([_best["m"]] if _best.get("m") in names else []) + [m for m in names if m != _best.get("m")]:
            for think in ([_best[m]] if m in _best else THINK):
                if time.time() > end:
                    raise RuntimeError(why)
                try:
                    r = c.post(f"{api}/{m}:generateContent", headers={"x-goog-api-key": key}, json={"contents": [{"role": "user", "parts": parts}], "generationConfig": {
                        "responseMimeType": "application/json", "temperature": temp, **({"thinkingConfig": think} if think else {})}})
                    if r.status_code == 400:                    # this model doesn't know this way of saying how long to think
                        why = "HTTP 400"
                        _best.pop(m, None)
                        continue
                    if r.status_code != 200:
                        why = f"HTTP {r.status_code}"
                        if r.status_code == 429:
                            full.append(_room(r))
                        break
                    d = json.loads(re.sub(r"^```(?:json)?|```$", "", "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought")).strip()))
                    if isinstance(d, dict):
                        _best["m"], _best[m] = m, think
                        return d
                    why = "not an object"
                except (KeyError, IndexError, ValueError, AttributeError, httpx.HTTPError) as e:
                    why = type(e).__name__
                break
    if full and why == "HTTP 429":
        raise Full(min((x for x in full if x is not None), default=None))
    raise RuntimeError(why)


def _json(api, key, models, parts, temp=0.4) -> dict:
    return _call(api, key, models, parts, temp)


# ------------------------------------------------------------------ 📋 5.2 a long brief: understood whole, done in steps, then checked
STEPS = {"cut": ("cut", "move", "speed", "length", "copy", "freeze", "reverse", "turn", "ratio", "drop", "scene", "find"), "sound": ("clean", "voice", "music", "beat", "volume", "sfx", "read", "find", "drop", "set"),
         "picture": ("bg", "wear", "track", "adjust", "look", "zoom", "trans", "fx", "find", "draw", "sticker", "drop", "set"), "words": ("captions", "text", "motion", "move_style", "nudge", "set", "drop", "remove")}
NEVER = ("learn", "skill", "auto", "tool")
BRIEF = """You lead a professional video editing team that works inside a phone editor like CapCut. A client gives you material (pictures of the timeline in order, at {times} s, and its sound) and a brief. Nothing is edited yet: first understand
the WHOLE brief, slowly, sentence by sentence. The timeline as JSON (audio with music true = the client's own song: it is used, no other music):
{project}
The brief (Tunisian Arabic, French, English or a mix; it may be long, unordered or repeat itself):
«{ask}»
{past}The tools the team has afterwards: {ops}
Answer JSON: {{"title": "2 to 5 words, Tunisian Arabic", "say": "one or two short sentences in Tunisian Arabic (Arabic letters): how you understood the brief",
"items": [every single thing the brief asks for, one by one, none left out, none invented, at most 20: {{"do": "concrete, at most 14 words, Tunisian Arabic; keep exact names, numbers, texts and times of the brief", "step": "cut|sound|picture|words"}}],
"cannot": ["things asked that the tools can't do: what and why, Tunisian Arabic"], "facts": {{"ratio": "9:16|1:1|16:9|4:5 or empty when not asked", "secs": total length asked in seconds or 0, "captions": true or false, "music": true or false}},
"style": "one line in English: the taste of this client seen in the brief (rhythm, look, colours, fonts, words), for next time"}}
step: cut = what stays, order, length, speed, format; sound = voice, music, beats, sound effects; picture = colours, camera, transitions, effects, background, clothes; words = captions, titles, motion graphics. A brief with few details: add the two or three items a professional
would surely do for that kind of video, and no more."""
STEP = """
This is one step of a bigger job. The whole brief of the client: «{ask}»
The checklist made from it: {items}
Steps already done (their edits are in the project above): {done}. Now do ONLY the step «{step}», completely: the items {mine}. Use only these ops: {me}. The other items belong to other steps: leave them.
Before you answer, go through each item of this step and make sure an op does it, with the exact texts, numbers and times of the brief."""
REVIEW = """You are the strict reviewer of a video editing team. The edit is finished: you see pictures of the RESULT in order (times {times} s) and hear its sound. Its timeline as JSON:
{project}
The client's brief: «{ask}»
The checklist: {items}
Measured by the phone (these are facts): {checks}
Go through the checklist one by one, honestly, by what is really in the pictures, the sound and the timeline: an item is ok only if it is truly there. Look also for mistakes of the work: a text over a face or over another text, a wrong or misspelt word, a title too short to read,
an empty or black picture, music over the voice, two things at once, a cut in the middle of a word. Tell each of them in "found", with its time.
Then give the edits that repair what isn't right, and only those (never do again what is already there; to change a thing use set or drop with its id). Times are those of the timeline as it is now.
Answer JSON: {{"items": [{{"n": number of the item, "ok": true or false, "why": "at most 10 words, Tunisian Arabic, only when not ok"}}], "found": [at most 6 real mistakes nobody asked about, seen or heard by you: {{"t": s, "what": "at most 12 words, Tunisian Arabic"}}], "say": "one or two short sentences in Tunisian Arabic: an honest verdict", "ops": [at most 25 of: {ops}, each with "why": 3 to 8 words in Tunisian Arabic]}}"""


def _listed(b) -> list:
    out = []
    for x in b if isinstance(b, list) else []:
        if isinstance(x, dict) and str(x.get("do") or "").strip() and len(out) < 20:
            out.append({"do": re.sub(r"\s+", " ", str(x["do"])).strip()[:160], "step": x.get("step") if x.get("step") in STEPS else "picture"})
    return out


def big(api, key, models, who: str, project: dict, ask: str, pics: list, times: list, sound: bytes) -> dict:
    """who: «brief» reads everything and writes the checklist, «step» does one part of it, «review» looks at the result and repairs"""
    job = project.pop("brief", None)
    job, ask = job if isinstance(job, dict) else {}, ask.replace("»", "")
    pj, items = json.dumps(project, ensure_ascii=False), _listed(job.get("items"))
    line = lambda l: "; ".join(f"{i + 1}. {x['do']} ({x['step']})" for i, x in enumerate(l))  # noqa: E731
    if who == "brief":
        past = [re.sub(r"\s+", " ", str(x))[:160] for x in job.get("past") or []][:4] if isinstance(job.get("past"), list) else []
        d = _json(api, key, models, _parts(pics, sound) + [{"text": BRIEF.format(times=times, project=pj, ask=ask, ops=ops_for(project), past=("Tastes of this client from earlier briefs (use them only where this brief says nothing): " + " | ".join(past) + "\n") if past else "")}], 0.2)
        f = d.get("facts") if isinstance(d.get("facts"), dict) else {}
        got = _listed(d.get("items"))
        if not got:
            raise RuntimeError("no list")
        return {"title": str(d.get("title") or "")[:60], "say": str(d.get("say") or "")[:400], "items": got, "cannot": [str(x)[:160] for x in d.get("cannot") or []][:5] if isinstance(d.get("cannot"), list) else [],
                "facts": {"ratio": f.get("ratio") if f.get("ratio") in RATIOS else "", "secs": _n(f["secs"], 0, 3600) if _has(f.get("secs")) else 0, "captions": f.get("captions") is True, "music": f.get("music") is True}, "style": re.sub(r"\s+", " ", str(d.get("style") or ""))[:160]}
    if who == "step":
        step = job.get("step") if job.get("step") in STEPS else "picture"
        mine = ", ".join(str(i + 1) for i, x in enumerate(items) if x["step"] == step)
        done = [x for x in job.get("done") or [] if x in STEPS] if isinstance(job.get("done"), list) else []
        q = PROMPT.format(ops=ops_for(project), times=times, project=pj, ask=f"step «{step}» of the brief below") + STEP.format(ask=ask, items=line(items), done=", ".join(done) or "none", step=step, mine=mine or "of this kind", me=", ".join(STEPS[step]))
        d = _json(api, key, models, _parts(pics, sound) + [{"text": q}], 0.3)
        return {"say": str(d.get("say") or "")[:300], "ops": [o for o in clean(d.get("ops"), project) if o["op"] in STEPS[step]]}
    checks = [str(x)[:200] for x in job.get("checks") or []][:12] if isinstance(job.get("checks"), list) else []
    d = _json(api, key, models, _parts(pics, sound) + [{"text": REVIEW.format(times=times, project=pj, ask=ask, items=line(items), checks="; ".join(checks) or "nothing wrong", ops=ops_for(project))}], 0.2)
    seen = {}
    for x in d.get("items") if isinstance(d.get("items"), list) else []:
        if isinstance(x, dict) and _has(x.get("n")) and 1 <= int(x["n"]) <= len(items) and isinstance(x.get("ok"), bool):
            seen[int(x["n"])] = {"n": int(x["n"]), "ok": x["ok"], **({"why": str(x["why"])[:120]} if x.get("why") and not x["ok"] else {})}
    found = [{"t": _n(x["t"], 0, 36000) if _has(x.get("t")) else 0, "what": re.sub(r"\s+", " ", str(x["what"])).strip()[:140]} for x in (d.get("found") if isinstance(d.get("found"), list) else []) if isinstance(x, dict) and str(x.get("what") or "").strip()][:6]
    return {"say": str(d.get("say") or "")[:400], "found": found, "items": [seen[i] for i in sorted(seen)], "ops": [o for o in clean(d.get("ops"), project) if o["op"] not in NEVER][:25]}


def plan(api: str, key: str, models, project: dict, ask: str, pics: list, times: list, sound: bytes) -> dict:
    parts = [{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(p).decode()}} for p in pics]
    if sound:
        parts.append({"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(sound).decode()}})
    parts.append({"text": PROMPT.format(ops=ops_for(project), times=times, project=json.dumps(project, ensure_ascii=False), ask=ask.replace("»", ""))})
    d = _call(api, key, models, parts)
    return {"say": str(d.get("say", ""))[:300], "ops": clean(d.get("ops"), project)}
