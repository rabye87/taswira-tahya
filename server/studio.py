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


def ops_for(project) -> str:
    return OPS + (OPS_44 if project.get("v", 0) >= 44 else "") + (OPS_46 if project.get("v", 0) >= 46 else "") + (OPS_47 if project.get("v", 0) >= 47 else "") + (OPS_48 if project.get("v", 0) >= 48 else "") + (OPS_49 if project.get("v", 0) >= 49 else "") + (OPS_50 if project.get("v", 0) >= 50 else "") + (OPS_51 if project.get("v", 0) >= 51 else "")        # an older page doesn't know them


def _n(v, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError
    return round(min(hi, max(lo, float(v))), 3)


def clean(ops, project) -> list:
    clips = {c["id"]: c for c in project["clips"]}
    sounds = {a["id"] for a in project.get("audio", [])}
    things = sounds | {x["id"] for k in ("texts", "stickers", "effects", "photos") for x in project.get(k) or [] if isinstance(x, dict) and isinstance(x.get("id"), str)}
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
                if o["what"] not in GONE:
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


EARS, EYES = ("read", "nudge", "clean", "voice", "cut", "text", "captions", "sfx", "volume", "music", "beat", "find", "remove", "drop", "set"), ("bg", "wear", "copy", "track", "turn", "freeze", "reverse", "adjust", "zoom", "look", "trans", "fx", "sticker", "speed", "length", "move", "ratio")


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


def plan(api: str, key: str, models, project: dict, ask: str, pics: list, times: list, sound: bytes) -> dict:
    parts = [{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(p).decode()}} for p in pics]
    if sound:
        parts.append({"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(sound).decode()}})
    parts.append({"text": PROMPT.format(ops=ops_for(project), times=times, project=json.dumps(project, ensure_ascii=False), ask=ask.replace("»", ""))})
    body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4}}
    why = "no model"
    with httpx.Client(timeout=120) as c:
        for m in models(c)[:4]:
            try:
                r = c.post(f"{api}/{m}:generateContent", headers={"x-goog-api-key": key}, json=body)
                if r.status_code != 200:
                    why = f"HTTP {r.status_code}"
                    continue
                t = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought"))
                d = json.loads(re.sub(r"^```(?:json)?|```$", "", t.strip()))
                return {"say": str(d.get("say", ""))[:300], "ops": clean(d.get("ops"), project)}
            except (KeyError, IndexError, ValueError, AttributeError, httpx.HTTPError) as e:
                why = type(e).__name__
    raise RuntimeError(why)
