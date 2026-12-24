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
ANIM = ("pop", "words", "type", "none")
MOVE = ("bounce", "shake", "pulse", "none")
STYLES = ("bold", "gold", "box", "neon")
POS = ("top", "mid", "low")
RATIOS = ("9:16", "1:1", "16:9", "4:5")
TOOLS = ("upscale", "hands", "talk", "lips")
MAX_PICS, MAX_PIC, MAX_SOUND, MAX_PROJECT = 16, 120_000, 3_000_000, 24_000
used: dict = defaultdict(deque)

PROMPT = """You are a team of professional video editors (director, sound, writer, colour) working inside a phone editor like CapCut.
You see pictures of the timeline in order (their times: {times}) and hear its sound. The project as JSON:
{project}
The person asks (Tunisian Arabic): «{ask}»
Do what is asked, no more than needed; for an open request ("make it professional") make a tight, tasteful edit: cut silences and
dead time, light punch-ins, one consistent look, few transitions, captions only of words really said (exact words, same language,
Arabic script for Tunisian), a short title only if it helps. Never invent facts or words.
All times are seconds on the timeline AS IT IS NOW, before any of your edits. Clip ids and audio ids come from the project.
Answer JSON: {{"say": "one or two short sentences in Tunisian Arabic (Arabic letters): what you did", "ops": [at most 60 of:
{{"op":"cut","a":s,"b":s}} removes that stretch | {{"op":"text","t":s,"d":s,"text":"...","pos":"top|mid|low","style":"bold|gold|box|neon","anim":"pop|words|type|none"}} (words: each word lights up as it is said, best for captions of 2 to 6 words)
| {{"op":"music","kind":"calm|hype|trap|cinema|darb"}} (one piece under everything, it goes down under speech by itself; darb = darbouka) | {{"op":"beat"}} (clips end on its beat)
| {{"op":"sfx","t":s,"kind":"whoosh|pop|ding|boom|click|rise"}} | {{"op":"sticker","t":s,"d":s,"e":"one emoji","x":0-1,"y":0-1,"anim":"bounce|shake|pulse|none"}} (never over a face; few)
| {{"op":"zoom","clip":id,"kind":"in|out|none"}} | {{"op":"look","clip":id or "all","look":"none|warm|cinema|cool|bw|vivid"}}
| {{"op":"speed","clip":id,"x":0.5-2}} | {{"op":"volume","id":clip or audio id,"v":0-2}} | {{"op":"trans","clip":id,"kind":"none|fade|white|zoom|blur|shake"}} (how that clip begins)
| {{"op":"length","clip":id,"d":seconds}} (pictures only) | {{"op":"move","clip":id,"to":index}} | {{"op":"ratio","r":"9:16|1:1|16:9|4:5"}}
| {{"op":"tool","clip":id,"tool":"upscale|hands|talk|lips"}} (upscale; a picture talks with its hands; a picture talks; a video's lips follow the added
voice: slow, the person confirms them; only when asked)], each with "why": 3 to 8 words in Tunisian Arabic}}"""


def _n(v, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError
    return round(min(hi, max(lo, float(v))), 3)


def clean(ops, project) -> list:
    clips = {c["id"]: c for c in project["clips"]}
    sounds = {a["id"] for a in project.get("audio", [])}
    dur, out = project["dur"], []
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
                     "pos": o.get("pos") if o.get("pos") in POS else "low", "style": o.get("style") if o.get("style") in STYLES else "bold", "anim": o.get("anim") if o.get("anim") in ANIM else "pop"}
                if not r["text"]:
                    continue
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
            else:
                continue
            out.append({"op": k, **r, "why": str(o.get("why", ""))[:80]})
        except (KeyError, TypeError, ValueError):
            continue
        if len(out) >= 60:
            break
    return out


def read_project(text: str) -> dict:
    if len(text) > MAX_PROJECT:
        raise ValueError("project too big")
    p = json.loads(text)
    ids = [c["id"] for c in p["clips"]]
    if not ids or len(ids) > 80 or not all(isinstance(i, str) and re.fullmatch(r"\w{1,24}", i) for i in ids):
        raise ValueError("bad project")
    p["dur"] = _n(p["dur"], 0, 3600)
    p["audio"] = [a for a in p.get("audio", []) if isinstance(a, dict) and isinstance(a.get("id"), str)][:30]
    return p


def allowed(uid, owner: bool) -> bool:
    q, now = used[uid], time.time()
    while q and now - q[0] > 86400:
        q.popleft()
    if len(q) >= (200 if owner else 8):
        return False
    q.append(now)
    return True


def plan(api: str, key: str, models, project: dict, ask: str, pics: list, times: list, sound: bytes) -> dict:
    parts = [{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(p).decode()}} for p in pics]
    if sound:
        parts.append({"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(sound).decode()}})
    parts.append({"text": PROMPT.format(times=times, project=json.dumps(project, ensure_ascii=False), ask=ask.replace("»", ""))})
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
