"""🎨 7.0 The painter: the owner says what he wants to see, it writes a drawing program (brush.js), looks at the picture, repairs it, and learns.

  · draws: it picks parts from the library (brush_parts.js, drawn for the owner's four films, and the ones it learned since) and writes the code of what is
    missing. The program runs behind the wall of brush.py, and nowhere else;
  · looks: three moments of the film are painted and looked at; what is wrong goes back to it, with the picture. The best version stays;
  · remembers: each order, its code, its picture and the owner's 👍 👎 in the agent's database (global/painter.json, painter_stills.json): copied to the
    owner's private dataset, and to Telegram (pack(), and the evening copy);
  · learns, in ways that can be measured on a small free server: what the owner liked is shown to it when it draws something near it; the new parts of
    those drawings join the library; a short rule made from its mistakes is tried on an exam, with and without it, and stays only if the pictures get better.
    No model is trained here: that needs graphics cards for days. What changes is what the model is shown, and that is what the exam measures.
Only the owner draws with it: the free share of the AI is small, and what it learns is the owner's taste."""
import base64
import io
import json
import random
import re
import sys
import threading
import time
import zipfile
from pathlib import Path

import brush
import painter_film as PF
import painter_school as PS

MOST, MOST_PARTS, MOST_RULES = 160, 60, 10
GOOD = .78                                              # from this mark on, a drawing isn't repaired any more
_L, _work = threading.RLock(), threading.Lock()
_D = {"d": None, "s": None, "lib": None}
S = {"now": None, "stop": lambda: False}
jobs: dict = {}
laid: dict = {}                                         # the last drawings as they look on the video: here only, never written down

# ------------------------------------------------------------------ the exam: orders that no lesson ever sees
EXAM = [
    ("plane", "طيارة تطلع فوق السحاب وقت الغروب", ["plane|airplane|aeroplane|jet|aircraft|airliner", "cloud", "sunset|sun|dusk|dawn|sunrise|evening"]),
    ("coffee", "فنجان قهوة يطلع منّو البخار", ["coffee|cup|mug|tea|espresso", "steam|smoke|hot|vapor|vapour"]),
    ("horse", "حصان يجري في الصحراء", ["horse|stallion|pony", "desert|dune|sand"]),
    ("boat", "فلوكة تتمايل فوق البحر والشمس تغرب", ["boat|sailboat|ship|dhow|sail", "sea|ocean|water|wave", "sun|sunset|dusk"]),
    ("lighthouse", "منارة تضوي في الليل على البحر", ["lighthouse|beacon", "night|dark|moon|star", "sea|ocean|water|wave|coast"]),
    ("camel", "جمل ماشي في الصحراء", ["camel|dromedary", "desert|dune|sand"]),
    ("rocket", "صاروخ يطلع للفضاء والنار تخرج منّو", ["rocket|spaceship|spacecraft|shuttle", "fire|flame|exhaust|thrust", "space|star|sky|planet"]),
    ("bike", "بسكلات تجري في الشارع", ["bicycle|bike|cyclist", "street|road|city|building"]),
    ("fish", "حوتة تعوم تحت البحر مع الفقاعات", ["fish", "underwater|sea|ocean|water|aquarium", "bubble"]),
    ("bulb", "لمبة تشعل في الظلام", ["bulb|lamp|lightbulb|light", "dark|night|glow|black"]),
    ("palm", "نخلة في الواحة والريح تحرّكها", ["palm", "oasis|water|pond|desert|sand|lake|dune"]),
    ("cat", "قطوس يغمز ويحرّك ذيلو", ["cat|kitten|kitty", "wink|blink|tail|one eye|closed eye"]),
]
# what it practises on by itself: nothing of the exam is here
PRACTICE = ["فراشة تطير فوق نوّارة", "بالونات ملوّنين يطلعو في السماء", "شجرة زيتون والريح تحرّك ورقها", "دار صغيرة والدخان يطلع من المدخنة", "قطار يجري بين الجبال", "كورة تنطّ على الحشيش", "مطرية تحت المطر", "كيكة عيد ميلاد بالشمع",
            "كرهبة تمشي في كيّاس", "عصفور يطير فوق البحر", "ساعة كبيرة والعقارب يدورو", "فانوس رمضان معلّق ويتمايل", "طاحونة هواء تدور", "سلحفاة تمشي على الرمل", "روبو يرفع يدّو ويسلّم", "تلفون يوصلو ميساج", "شمعة تشعل في الظلام",
            "نحلة تدور على نوّارة", "قلب يدقّ", "كاس الفوز والنجوم تطلع", "هدية تتحلّ", "كتاب يتقلّب ورقو", "جرّة زيت وزيتون", "بومة على غصن في الليل", "مركب ورق في الماء", "جبل وثلج يطيح", "قمر وحمامة", "دولفين يقفز من البحر", "عنكبوت ينزل بخيط", "مفتاح يدور في القفل",
            "منطاد هواء فوق الجبال", "فطيمة تمشي بالمطرية", "دجاجة وفلالسها", "كاميرا تصوّر", "بيت شعر في الصحراء بالليل", "مدينة بالليل والنجوم", "إبريق تاي يصبّ في كاس", "درّاجة نارية تجري", "حلزون يمشي على ورقة", "نافورة ماء"]

# ------------------------------------------------------------------ what it is told
HOW = """You are a motion designer who draws with code. You write one JavaScript program that makes a short film from drawn parts. No picture files exist: everything is drawn.
The calls:
film({d:6, bg:"night", ratio:"9:16", ink:"#ffffff", accent:"#ffb35c", cam:[{t:0,s:1.08,x:.5,y:.5},{t:6,s:1}]})   starts it. d: seconds. bg: one of BACKS, or ["#top","#middle","#bottom"]. cam: a slow camera (optional)
shot({d:4, bg:...})   starts another shot after it (only when the order needs more than one)
put("part", {x:.5, y:.5, w:.6, ...})   puts a part. Later = in front. x,y = its CENTRE from 0 to 1 of the page (y grows downwards); w = its width, 1 = the page's width. More, all optional:
   rot:degrees, a:0-1, flip:true, t:second when it comes, in:"pop|fade|up|down|left|right|grow|none", keys:[{t:0,x:.2,y:.6,s:1,rot:0,a:1},{t:3,x:.7}] (it moves through these moments; s = scale), even:true (constant speed),
   loop:"float|swing|pulse|spin", every:seconds of a loop, by:strength, c:{main:"#hex"} (its colours), tint:"#hex" (one colour for all of it), blend:"screen"
say("words", {x:.5, y:.14, size:.1, t:.5, c:"#fff", how:"rise|pop|type|fade"})   a title, only when the order asks for words; *these* words take the accent colour
part("name", W, H, (g, t, o) => { ... })   a new part of your own, drawn on a canvas of W x H pixels (transparent), g = the usual 2D canvas context, t = seconds. Then put("name", ...). Write it before you put it.
Help inside a part: lin(g,x0,y0,x1,y1,[0,"#a"],[1,"#b"]) and rad(g,x,y,r0,r1,[0,"#a"],[1,"#b"]) give gradients for fillStyle; smooth(g,[[x,y],...]) adds a soft closed outline through points (after g.beginPath());
blob(g,[[x,y],...],fill) paints it; limb(g,[x,y],[x,y],w1,w2,fill) a leg, arm, neck or branch that gets thinner; joint([x,y],degrees,length) the end of a limb (0 = down, + = to the right); ball(g,x,y,r,"#c") a lit ball; glow(g,x,y,r,"#c");
wave(t,seconds,amount,phase) a swing; clamp, mix, ease(k), rng(seed), TAU, mixc("#a","#b",k), hexa("#a",alpha); new Path2D("M..."); still("key",W,H,g=>{...}) keeps a drawing that doesn't move, for g.drawImage.
BACKS: dawn sunset day night space sea desert forest paper ink news yellow dark cream brown
THE LIBRARY (width x height, what it is). These are beautiful: use them for everything they fit, and write your own part only for what is missing:
{lib}
How a good film is made:
1. Read the order (Tunisian Arabic, Arabic, French or English). The first line of the program is a comment: // see: the main subject in English, then every other thing that must be seen (the place, the light, what happens)
2. The main subject is large: w .6 to 1, near the middle. Behind it the place fills the page from side to side: a sky, then sea, dunes, hills, street or your own ground at the bottom (w 1.1 to 1.5), clouds, sun, moon, stars. Nothing big stays empty.
3. What the library has is never drawn again: a plane, a cup, an animal, a bird, a fish, a person, a car, clouds, the sea are put from the library, with their kind and colours. Your own part is only for what is missing there: think of the real thing from the side that everybody knows it by. Big forms first, in the right proportions, then what makes it that thing and no other (a windmill: a tower that gets thinner, a cap, four long sails), then details (door, windows, ropes, stripes).
   Use most of its canvas. Every form has a gradient, light from above and a darker lower side; add a few details in a third colour. At least 12 forms. Legs reach the ground, wheels touch the road, a boat sits in the water.
4. Everything lives: the subject moves all the time (keys, loop, or t inside your part: wheels turn with t, legs step with wave(t,...), a tail swings), the background drifts slowly.
5. 3 to 5 colours that go together. The subject stands out from what is behind it: light on dark or dark on light.
6. Short: 15 to 60 lines, few remarks.
{more}"""
SAMPLE = """An example of the way it is written, for «سلحفاة تمشي على الرمل»:
```js
// see: a turtle, sand, day, it walks
film({d:6, bg:["#3d8fc9","#a8dcf0","#fff1cf"]});
put("sun", {x:.78, y:.2, w:.5, loop:"pulse", every:4});
put("cloud", {x:.3, y:.27, w:.7, kind:"day", keys:[{t:0,x:.22},{t:6,x:.42}], even:true});
put("dune", {x:.5, y:.72, w:1.4, kind:"day"});
part("turtle", 1000, 640, (g, t) => {
  const step = i => wave(t, 1.6, 16, i * .5);
  for (const [x, i] of [[330, 0], [690, 1]]) { const k = joint([x, 420], step(i), 120); limb(g, [x, 400], k, 52, 40, "#4f7f3a"); }
  limb(g, [760, 380], [880, 270 + wave(t, 1.6, 10)], 48, 42, lin(g, 760, 260, 900, 420, [0, "#a9cf6b"], [1, "#4f7f3a"]));
  ball(g, 905, 250 + wave(t, 1.6, 10), 74, "#8fbf55");
  g.fillStyle = "#1c2a14"; g.beginPath(); g.arc(932, 236 + wave(t, 1.6, 10), 11, 0, TAU); g.fill();
  blob(g, [[190, 420], [260, 250], [430, 140], [600, 150], [760, 260], [820, 420]], rad(g, 440, 180, 30, 480, [0, "#d9a55a"], [.55, "#9a6430"], [1, "#4c2c14"]));
  g.strokeStyle = "rgba(60,32,12,.55)"; g.lineWidth = 9; for (const [x, y, r] of [[400, 290, 74], [560, 270, 80], [690, 340, 58], [280, 370, 52]]) { g.beginPath(); for (let i = 0; i < 6; i++) g.lineTo(x + Math.cos(i / 6 * TAU) * r, y + Math.sin(i / 6 * TAU) * r * .8); g.closePath(); g.stroke(); }
  g.fillStyle = lin(g, 0, 400, 0, 450, [0, "#e8c987"], [1, "#a9793f"]); g.beginPath(); g.roundRect(180, 402, 652, 44, 22); g.fill();
  for (const [x, i] of [[250, 1], [610, 0]]) { const k = joint([x, 420], step(i), 128); limb(g, [x, 410], k, 58, 46, "#6fa348"); }
});
put("turtle", {x:.48, y:.62, w:.78, keys:[{t:0,x:.34},{t:6,x:.6}], even:true});
put("dune", {x:.4, y:.93, w:1.5, kind:"red", seed:2});
```"""
ASK = """{how}
The order: «{order}»{wish}
Answer with the whole program only, in one ```js block. If the order asks for something sexual, hateful or cruel, or for a real person's face, answer only: // no"""
AGAIN = """{how}
The order: «{order}»{wish}
You wrote this program:
```js
{code}
```
{wrong}
Write the whole program again, better: keep what is good, repair what is wrong{redo}. Answer with the program only, in one ```js block."""
OVER = """How good motion graphics over a video are made. This time the page is SEE-THROUGH: your drawing is laid on top of somebody's real video. The picture you get shows three moments of that video, where your drawing will be.
1. The first line of the program is a comment: // see: the main thing in English, then every other thing of yours that must be seen
2. The program starts with film({film}) and has one shot. No bg, no cam. Never a sky, a ground, a sea, stars or anything that fills the page: the video is the place.
3. Look at the video first: where are the faces, the hands, the product, the words that are written already? Nothing of yours covers them. Use the places that are free: beside the head, over the head, the lower third (y .68 to .86). Everything stays inside x .06-.94 and y .08-.9. What shows something really is on it: read its place and its size in the picture (each of the three moments goes from 0 to 1). An arrow starts in a free place and its to:[x,y] is the edge of the thing; a ring has the centre of the thing and is a quarter wider than it.
4. Only what the order asks for: nothing that is in the video already (its cup, its steam, its people) is drawn again, and there is no decoration of your own. Few things, well made: 1 to 4. One main thing that is seen at once on a phone (w .45 to .9), the others support it. Take the signs from the library: label, arrow, ring, underline, chart, trend, steps, bubble, burst, badge, notice, counter, stamp, card, and every object, animal or person of it when the order asks for one.
5. It lives: nothing is there from the start. Things come one after the other in the first half (t:.1, t:.6 ...; in:"pop", "up", "left", "right"), then move a little (loop). They leave by themselves at the end.
6. It is read at once: strong colours against this video; words only on a panel (card, strip, label) or large and heavy with one behind them. The words come from the order or from what is said in the video, in the same language, at most 5 at a time. Never invent a name, a number or a price.
7. Short: 5 to 40 lines.
{more}
An example, for «وريهم السوم 49 دينار ودايرة على الحذاء», the shoe is at the lower left of the picture:
```js
// see: a round price sticker, a hand drawn ring around the shoe
film({d:4, ratio:"9:16"});
put("ring", {x:.32, y:.66, w:.5, t:.2, in:"none", c:{main:"#ffd23f"}});
put("burst", {x:.72, y:.3, w:.62, t:.9, in:"none"});
put("badge", {x:.72, y:.3, w:.44, t:.9, in:"none", text:"49", sub:"دينار", loop:"pulse", every:2.4});
```"""
SCENE = """
This film goes in the middle of somebody's video, between two of its pictures, as a scene of its own. It starts with film({film, bg:...}) and has one shot; it must look like it belongs there: colours that go with the video. The picture shows the video at that place."""
SAID = "\nWhat is said in the video at this moment: «{words}»"
CRITIC_OVER = """The picture shows three moments of a video with drawn motion graphics laid over it. The order was: «{order}». The designer wanted to show: {see}. Judge the drawn things only, not the video.
Judge like a strict art director. Answer one JSON: {{"missing":["what the order asks for and nobody could recognise"],"clean":0 to 10 (10 = a professional motion designer made it; 7 = good; 5 = clumsy; 2 = hard to read),
"wrong":["up to 3 worst mistakes, each at most 16 words: which thing, where, and what to do: covers a face, points at nothing, cut off at the edge, too small to read, too much at once, colour lost in the video"]}}"""
IDEAS = """The picture shows three moments of a video that somebody is editing on a phone (at second {t} of {all}).{said}{about}
You are a motion designer. Give 3 different ideas of drawn motion graphics to lay over this very moment, that make it clearer or stronger: a name bar, an arrow or a ring on the thing that matters, a chart or a counter for a number that was said, a list whose lines come one by one, a sticker, a bubble, a drawn object. Only from what you see and hear: no invented names, numbers or prices.
Write each idea as an order to the designer, in Tunisian Arabic in Arabic letters, at most 12 words, clear about what and where. Answer one JSON: {{"ideas":["...","...","..."]}}"""
CRITIC = """The picture shows three moments (early, middle, late) of a short drawn animation. The order was: «{order}». The painter wanted to show: {see}.
Judge like a strict art director. Answer one JSON: {{"missing":["what the order asks for and nobody could recognise in the picture"],"clean":0 to 10 (10 = a professional made it; 7 = good; 5 = clumsy; 2 = hard to recognise),
"wrong":["up to 3 worst mistakes of the drawing, each at most 16 words: which thing, where, and what to do: too small, floating, legs not joined, hidden behind, wrong proportions, empty place, nothing moves"]}}"""
JUDGE = """These are three moments of one short animation (early, middle, late), side by side. Nobody tells you what it is meant to be. Look at it like somebody who scrolls past it on a phone.
Answer one JSON: {"main":"the main subject, 1 to 3 plain English words","also":["up to 6 other things you clearly see, 1 to 3 words each: other objects, the place, the time of day, what comes out of or happens to the main subject"],"moves":"what changes between the three moments, at most 12 words",
"clean":0 to 10 (10 = a professional motion designer made it: right proportions, parts in their place, nice colours, light and depth, the frame is filled; 7 = good; 5 = one sees what it is, but it is clumsy or empty; 2 = hard to recognise; 0 = a heap of shapes or an empty page)}"""
PAIR = """Two pictures, 1 and then 2. Each shows three moments of a short animation that was drawn for the same order: «{order}».
Which one would a strict art director choose? What counts: the subject is the right thing with right proportions, nothing floats or is cut off, light and depth and detail, a whole scene, and nice to look at.
Answer one JSON: {{"why":"at most 20 words","better":1 or 2, or 0 when they are really as good}}"""
ANEW = "Draw it again from the beginning, in another way: another composition, another light, better shapes."
RULE = """A painter who draws with code got these remarks on its drawings:
{l}
Write one rule for its next drawings that would have avoided the mistake that comes back most: plain English, at most 30 words, about how to draw, with numbers where they help, no names of these drawings. Answer one JSON: {{"rule":"..."}}"""


class Away(Exception):
    """Somebody needs the server, or the free share is used up: the lesson stops, nothing is learned from half of it."""


class No(Exception):
    """This isn't drawn."""


# ------------------------------------------------------------------ what is kept
def _dir() -> Path:
    import lipsync_agent
    return Path(lipsync_agent.memory().folder) / "global"


def _read(name) -> dict:
    try:
        d = json.loads((_dir() / name).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


FRESH = {"styles": [], "films": [], "seen": [], "out": {}, "drawn": [], "parts": [], "rules": [], "faults": [], "marks": {}, "tests": [], "log": [], "turn": 0, "did": [], "n": 0}


def load() -> dict:
    with _L:
        if _D["d"] is None:
            _D["d"] = {**json.loads(json.dumps(FRESH)), **_read("painter.json")}
            _D["s"] = {k: v for k, v in _read("painter_stills.json").items() if isinstance(v, str)}
        return _D["d"]


def save(push=False, note="the painter"):
    with _L:
        d = load()
        if len(d["drawn"]) > MOST:                                      # the oldest that nobody liked go first
            drop = sorted(d["drawn"], key=lambda x: (x.get("rate", 0) > 0, x["at"]))[:len(d["drawn"]) - MOST]
            d["drawn"] = [x for x in d["drawn"] if x not in drop]
        ids = {x["id"] for x in d["drawn"]}
        _D["s"] = {k: v for k, v in _D["s"].items() if k in ids}
        p = _dir()
        p.mkdir(parents=True, exist_ok=True)
        for n, v in (("painter.json", d), ("painter_stills.json", _D["s"])):
            t = p / (n + ".new")
            t.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
            t.replace(p / n)
    if push:
        try:
            import lipsync_agent
            lipsync_agent.db_push([], note)
        except Exception:  # noqa: BLE001
            pass


def one(i):
    return next((x for x in load()["drawn"] if x["id"] == i), None)


def still_of(i) -> bytes:
    load()
    return base64.b64decode(_D["s"].get(i) or "")


# ------------------------------------------------------------------ the library, as it is told
def library() -> str:
    if _D["lib"] is None:
        t = (Path(__file__).parent / "brush_parts.js").read_text(encoding="utf-8")
        _D["lib"] = "\n".join(f"{m[1]} ({m[2]}x{m[3]}): {json.loads(m[4]) if m[4][0] == chr(34) else m[4][1:-1]}" for m in re.finditer(r"""^def\("(\w+)", (\d+), (\d+), ("(?:[^"\\]|\\.)*"|'[^']*'),""", t, re.M))
    return _D["lib"]


def names() -> set:
    return {l.split(" ", 1)[0] for l in library().split("\n")}


def bag(t) -> set:
    import gym
    return {w for w in gym.bag(re.sub(r"[؀-ۿ]*[*\"'`]", " ", str(t))) if len(w) > 2} - {"the", "and", "with", "في", "من", "علي", "متاع", "فوق", "تحت"}


def book(order, d=None, without=(), over=False) -> dict:
    """What it is shown for this order: the parts it learned, the nearest drawing that the owner liked, its rules."""
    d, w = d if d is not None else load(), bag(order)
    near = lambda x: len(w & bag(x["order"] + " " + x.get("see", "")))  # noqa: E731
    liked = [x for x in d["drawn"] if (x.get("rate", 0) > 0 or (x.get("self") and x.get("rate", 0) == 0 and x["mark"] >= .85)) and near(x) and len(x["code"]) < 5200 and bool(x.get("over")) == over]
    liked.sort(key=lambda x: (-(x.get("rate", 0) > 0), -near(x), -x["mark"]))
    parts = sorted((p for p in d["parts"] if p.get("rate", 0) >= 0), key=lambda p: (-len(w & bag(p["en"])), -p.get("rate", 0), -p["at"]))[:18]
    return {"parts": parts, "like": liked[:1], "rules": [r["rule"] for r in d["rules"]]}


def told(b: dict, place=None) -> str:
    lib = library() + "".join(f"\n{p['name']} ({p['w']}x{p['h']}): {p['en']}" for p in b["parts"])
    more = "".join("\n" + str(i) + ". " + r for i, r in enumerate(b["rules"], 6))
    ex = SAMPLE if not b["like"] else f"A film of yours that the owner liked, for «{b['like'][0]['order'][:120]}»:\n```js\n{b['like'][0]['code'][:5200]}\n```"
    if place and place["as"] == "over":
        top = HOW[:HOW.index("How a good film is made:")].replace("BACKS: ", "(not here) BACKS: ")
        more = "" if not b["like"] else f"\nA drawing of yours that the owner liked, for «{b['like'][0]['order'][:120]}»:\n```js\n{b['like'][0]['code'][:3000]}\n```"
        return (top + OVER).replace("{lib}", lib).replace("{more}", more).replace("{film}", _film(place))
    return HOW.replace("{lib}", lib).replace("{more}", more.lstrip("\n") + "\n" + ex) + (SCENE.replace("{film", _film(place)[:-1]) if place else "")


# ------------------------------------------------------------------ the program
def _closed(m) -> str:
    """put("x", {c:{main:"#fff"}); on one line: the brace that was forgotten is put back"""
    bare = re.sub(r"\"[^\"]*\"|'[^']*'|`[^`]*`", "", m[1])
    n = bare.count("{") - bare.count("}")
    return m[1] + "}" * n + ");" if 0 < n < 3 and bare.count("[") == bare.count("]") else m[0]


def program(t: str):
    """the program in an answer; {"no": True} when it says no. A dict, because that is what the ones who ask expect"""
    t = re.sub(r"<think>.*?</think>|<\|channel>.*?<channel\|>", "", t or "", flags=re.S)
    m = re.findall(r"```(?:js|javascript|ts)?\s*\n(.*?)(?:```|\Z)", t, re.S)
    c = max(m, key=len).strip() if m else t.strip()
    c = re.sub(r"(?<=[:,(\[\s])\.(\d)\.(?=\d)", r"\1.", c)                 # .0.8: a slip that is seen often
    c = re.sub(r"^([ \t]*(?:put|say|film|shot)\s*\(.*?)\)\s*;?[ \t]*$", _closed, c, flags=re.M)
    if re.match(r"//\s*no\b", c, re.I) and "film(" not in c:
        return {"no": True}
    return {"code": c[:40000]} if re.search(r"\b(?:film|put)\s*\(", c) else None


def sees(code: str) -> str:
    m = re.search(r"//\s*see\s*:\s*(.+)", code)
    return re.sub(r"\s+", " ", m[1]).strip()[:200] if m else ""


def cut_parts(code: str) -> list:
    """the parts that a program wrote itself: [(name, w, h, their whole text)]"""
    res = []
    for m in re.finditer(r"\bpart\s*\(\s*([\"'`])([^\"'`]{1,40})\1", code):
        i, deep, q = m.start() + code[m.start():].index("("), 0, ""
        j = i
        while j < len(code):
            c = code[j]
            if q:
                if c == "\\":
                    j += 1
                elif c == q:
                    q = ""
            elif c in "\"'`":
                q = c
            elif c == "/" and code[j + 1:j + 2] == "/":
                j = code.find("\n", j)
                if j < 0:
                    break
            elif c in "([{":
                deep += 1
            elif c in ")]}":
                deep -= 1
                if not deep:
                    break
            j += 1
        else:
            continue
        s = re.match(r"\s*\(\s*[\"'`][^\"'`]+[\"'`]\s*,\s*(\d+)\s*,\s*(\d+)", code[i:])
        if s and not deep:
            res.append((m[2], int(s[1]), int(s[2]), code[m.start():j + 1] + ";"))
    return res


# a program that draws again, and worse, what the library has: its put() takes the library's part instead
SAME = {"plane": "plane airplane aeroplane airliner jet jetliner aircraft", "car": "car automobile", "car:taxi": "taxi cab", "car:bus": "bus", "car:truck": "truck lorry", "car:van": "van", "person": "person man woman boy girl human walker",
        "fish": "fish goldfish", "fish:clown": "clownfish", "fish:shark": "shark", "bird": "bird seagull gull", "bird:falcon": "falcon eagle hawk", "bird:dove": "dove pigeon", "bird:flamingo": "flamingo", "bird:parrot": "parrot", "bird:crow": "crow raven",
        "sun": "sun", "moon": "moon crescent", "cloud": "cloud clouds", "stars": "stars starfield", "sea": "sea ocean waves water", "dune": "dune dunes desert sand", "hills": "hills hill mountains", "street": "street road city skyline buildings", "coffee": "cup mug coffee coffeecup",
        "steam": "steam", "bubbles": "bubbles bubble", "globe": "globe earth", "record": "record vinyl", "contrail": "contrail contrails", "beam": "beam lightbeam", **{f"animal:{k}": k for k in "camel donkey horse cow sheep goat gazelle dog cat fox wolf lion bear elephant rabbit mouse".split()}, "animal:cat": "cat kitten kitty", "animal:rabbit": "rabbit bunny hare", "animal:donkey": "donkey mule"}
_SAME = {w: k for k, l in SAME.items() for w in l.split()}
_PLAIN = set("the a my main big small little large white black red blue green yellow brown golden gold old new flying walking running swimming body part one two hero front back far near sunset night day desert".split())


def shelf_first(code: str) -> tuple:
    """-> (the program with the library's parts in the place of its own ones of the same thing, their names)"""
    done = []
    for name, _, _, text in cut_parts(code):
        w = [x for x in re.sub(r"([a-z])([A-Z])", r"\1 \2", name).lower().replace("_", " ").replace("-", " ").split() if not x.isdigit()]
        left = [x for x in w if x not in _PLAIN] or w
        k = name if name in names() else _SAME.get(left[0]) if len(left) == 1 else None
        if not k:
            continue
        lib, _, kind = k.partition(":")
        code = code.replace(text.rstrip(";"), "", 1)
        code = re.sub(r"(\bput\s*\(\s*)([\"'`])" + re.escape(name) + r"\2\s*(,\s*\{)?", lambda m: f'{m[1]}"{lib}"' + (m[3] or "") + (f'kind:"{kind}", ' if kind and m[3] else ""), code)
        done.append(lib + (f" ({kind})" if kind else ""))
    return code, done


WORDS = re.compile(r"[«\"“”']|كتاب|اكتب|يكتب|مكتوب|عنوان|كلم|جمل[ةه]|\b(?:write|written|title|text|words?|[ée]cri\w*|titre|texte|mots?)\b", re.I)


def no_words(code: str) -> str:
    """nobody asked for a title: none"""
    while m := re.search(r"^[ \t]*say\s*\(", code, re.M):
        i, deep, q = m.end() - 1, 0, ""
        for j in range(i, len(code)):
            c = code[j]
            if q:
                q = "" if c == q and code[j - 1] != "\\" else q
            elif c in "\"'`":
                q = c
            else:
                deep += (c in "([{") - (c in ")]}")
                if not deep:
                    break
        code = code[:m.start()] + code[j + 1:].lstrip("; \t")
    return code


# ------------------------------------------------------------------ 7.1 in the middle of somebody's video
def _film(p) -> str:
    return f'{{d:{p["secs"]:g}, ratio:"{p["ratio"]}"}}'


END = "\n//= its place in the video\n"


def fit(code: str, p) -> str:
    """the film is as long and as wide as its place in the video, whatever the program says"""
    code = code.split(END)[0].rstrip()
    return code + END + (f';F.shots.length = Math.min(1, F.shots.length); if (F.shots[0]) F.shots[0].d = {float(p["secs"]):g}; F.ratio = "{p["ratio"]}"; H = RATIO[F.ratio];' if p else "")


def place(kind, secs, ratio, words="", pics=()) -> dict:
    """where a drawing goes: over the video or as a scene of its own, how long, the shape of the video, what is said there, and its pictures (JPEG). ValueError: not that"""
    from PIL import Image
    if kind not in ("over", "scene") or ratio not in ("9:16", "16:9", "1:1", "4:5"):
        raise ValueError(kind)
    got = []
    for b in list(pics)[:3]:
        if len(b) > 400_000:
            raise ValueError("a picture that is too big")
        try:
            im = Image.open(io.BytesIO(b), formats=("JPEG",))
            if max(im.size) > 1500:
                raise ValueError("a picture that is too big")
            got.append(im.convert("RGB"))
        except (OSError, SyntaxError) as e:
            raise ValueError("not a picture") from e
    if kind == "over" and not got:
        raise ValueError("no picture")
    secs = float(secs)
    if not 0 < secs < 1e4:
        raise ValueError("how long?")
    return {"as": kind, "secs": round(max(1.0, min(12.0, secs)), 2), "ratio": ratio, "words": re.sub(r"\s+", " ", str(words)).replace("»", "").strip()[:500], "pics": got}


def _faces(im) -> list:
    """the faces of a picture: [(x, y, w, h)] in parts of it. [] when there is none, or nothing here can tell"""
    try:
        import cv2
        import numpy as np
        g = cv2.cvtColor(np.asarray(im.convert("RGB")), cv2.COLOR_RGB2GRAY)
        m = max(24, g.shape[1] // 9)
        l = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml").detectMultiScale(g, 1.1, 6, minSize=(m, m))
        return [(x / g.shape[1], y / g.shape[0], w / g.shape[1], h / g.shape[0]) for x, y, w, h in sorted(l, key=lambda f: -f[2])[:3]]
    except Exception:  # noqa: BLE001
        return []


def under(p) -> bytes:
    return picture(p["pics"]) if p and p["pics"] else b""


def numbers_over(arr) -> tuple:
    """what goes over a video, by numbers: it is there, it moves, it leaves the video to be seen, nothing is cut by the edge"""
    import numpy as np
    a = [x[..., 3].astype(np.float32) / 255 for x in arr]
    wrong, mark, most, least = [], 1.0, max(float(x.mean()) for x in a), min(float(x.mean()) for x in a)
    if most < .003:
        return .0, ["nothing is seen over the video: put larger things, that come in the first second"]
    if most > .55:
        wrong.append(f"it hides {round(most * 100)}% of the video: no background, fewer and smaller things")
        mark -= .5
    elif least < .0012:
        wrong.append("at one of the three moments nothing is there: let things come in the first second and stay")
        mark -= .2
    if len(a) > 1 and max(float(np.abs(x.astype(np.int16) - y).mean()) for x, y in zip(arr, arr[1:])) < .1:
        wrong.append("almost nothing moves")
        mark -= .3
    x = a[-1]
    cut = [n for n, l in (("left", x[:, 1]), ("right", x[:, -2]), ("top", x[1]), ("bottom", x[-2])) if float((l > .6).mean()) > .008]
    if cut:
        wrong.append(f"something is cut off by the {' and the '.join(cut)} edge: move it inside or make it smaller")
        mark -= .3
    return max(0.0, mark), wrong


_READ = {"label", "badge", "notice", "chart", "steps", "trend", "bubble", "counter", "stamp", "card", "strip"}


def crossing(code: str, ratio: str) -> list:
    """what is put on top of something that has to be read: [(what, on what, its put() in the program)]"""
    size = {m[1]: (int(m[2]), int(m[3])) for m in re.finditer(r"^(\w+) \((\d+)x(\d+)\)", library(), re.M)}
    tall, boxes = {"9:16": 1920, "16:9": 608, "1:1": 1080, "4:5": 1350}[ratio] / 1080, []
    for m in re.finditer(r"""\bput\s*\(\s*["'`](\w+)["'`]\s*,\s*\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}""", code):
        if m[1] not in size or m[1] in ("arrow", "ring", "burst", "glow", "rays") or "keys" in m[2]:
            continue
        v = {k: float(x) for k, x in re.findall(r"\b([xyw])\s*:\s*(-?\d*\.?\d+)", re.sub(r"\{[^{}]*\}", "", m[2]))}
        w = v.get("w", .5) * .86
        boxes.append((m[1], v.get("x", .5), v.get("y", .5), w, w * size[m[1]][1] / size[m[1]][0] / tall, m[0]))
    out = []
    for i, (a, ax, ay, aw, ah, _) in enumerate(boxes):
        for b, bx, by, bw, bh, text in boxes[i + 1:]:
            x, y = min(ax + aw / 2, bx + bw / 2) - max(ax - aw / 2, bx - bw / 2), min(ay + ah / 2, by + bh / 2) - max(ay - ah / 2, by - bh / 2)
            if a in _READ and a not in ("card", "strip") and x > 0 and y > 0 and x * y > .06 * aw * ah:
                out.append((b, a, text))
    return out


def uncover(code: str, ratio: str) -> str:
    """what lies on a sign and isn't one goes away: over a video the words come first (if the order asked for it, the critic misses it and it comes back beside them)"""
    for b, _, text in crossing(code, ratio):
        i = code.find(text)
        if b not in _READ and i >= 0:
            code = code[:i] + re.sub(r"^\s*\)[ \t]*;?[ \t]*\n?", "", code[i + len(text):])
    return code


def look_over(code: str, p, n=3, d=None, scale=.4):
    m, arr = brush.clear_stills(whole(code, d), n=n, scale=scale)
    from PIL import Image
    pics = [brush.over(a, p["pics"][min(i, len(p["pics"]) - 1)]) for i, a in enumerate(arr)]
    grey = Image.new("RGB", (8, 8), "#5b6472")
    num, wrong = numbers_over(arr)
    over = [f"«{b}» lies on «{a}», which can't be read any more: put it beside or above it, or leave it out" for b, a, _ in crossing(code.split(END)[0], p["ratio"])][:2]
    for i, a in enumerate(arr):
        for x, y, w, h in (p.get("faces") or [[]] * 9)[min(i, len(p["pics"]) - 1)]:
            b = a[int(y * a.shape[0]):int((y + h) * a.shape[0]), int(x * a.shape[1]):int((x + w) * a.shape[1]), 3]
            if b.size and float((b > 90).mean()) > .12:
                over = [f"something covers the face at x {x + w / 2:.2f}, y {y + h / 2:.2f}: move it away from it, over the head or under the chin"] + over
                break
        if over and "face" in over[0]:
            break
    return m, pics, max(0.0, num - .4 * bool(over)), over + wrong, picture([brush.over(a, grey) for a in arr])


def ideas(p, at=0.0, all_=0.0, about="", ask=None) -> list:
    """three things to draw over this moment"""
    a = (ask or _owner_ask)([_img(under(p)), {"text": IDEAS.format(t=f"{at:.0f}", all=f"{all_:.0f}", said=SAID.format(words=p["words"]) if p["words"] else "", about=f"\nThe video is about: «{about[:200]}»" if about else "")}], 700, None) or {}
    l = [re.sub(r"\s+", " ", str(x)).strip()[:140] for x in a.get("ideas") or [] if isinstance(x, str)] if isinstance(a.get("ideas"), list) else []
    import draw as DR
    return [x for x in l if x and re.search(r"[\u0600-\u06ff]", x) and not DR.refused(x)][:3]


def whole(code: str, d=None) -> str:
    """the program with the code of the learned parts it uses in front of it"""
    d = d if d is not None else load()
    own = {n for n, *_ in cut_parts(code)}
    used = set(re.findall(r"\bput\s*\(\s*[\"'`]([^\"'`]+)[\"'`]", code)) - own
    return "".join(p["code"] + "\n" for p in d["parts"] if p["name"] in used) + code


def numbers(pics) -> tuple:
    """how the moments do by numbers 0-1, and what the numbers find wrong"""
    import numpy as np
    a = [np.asarray(p.convert("RGB").resize((90, 160)), np.float32) for p in pics]
    wrong, mark = [], 1.0
    moved = max(float(np.abs(x - y).mean()) for x, y in zip(a, a[1:])) if len(a) > 1 else 9
    if moved < 1.2:
        wrong.append("almost nothing moves between the three moments")
        mark -= .5
    flat = float(np.mean([np.abs(np.diff(x.mean(-1), axis=1)).mean() for x in a]))
    if flat < 1.0:
        wrong.append("the page is almost empty")
        mark -= .5
    # the longest quiet stretch from the bottom, and from the top: a third of the page with nothing on it
    line = [np.ptp(np.asarray(p.convert("RGB").resize((30, 160)), np.float32).mean(-1), axis=1) for p in pics]
    quiet = lambda l: next((i for i, v in enumerate(l) if v > 16), len(l)) / len(l)  # noqa: E731
    low, high = min(quiet(l[::-1]) for l in line), min(quiet(l) for l in line)
    if low > .3:
        wrong.append(f"the lowest {round(low * 100)}% of the page is empty: put the ground of the place there (sea, dune, hills, street, more clouds), or lower the subject")
        mark -= .3
    elif high > .5:
        wrong.append(f"the highest {round(high * 100)}% of the page is empty: a sun, a moon, stars, clouds or birds there, or a larger subject")
        mark -= .2
    return max(0.0, mark), wrong


def look(code: str, n=3, d=None, scale=.4):
    """-> (what the film is, the moments, how it does by numbers 0-1, what the numbers find wrong). brush.Bad when it can't be painted"""
    m, pics = brush.stills(whole(code, d), n=n, scale=scale)
    return (m, pics, *numbers(pics))


def picture(pics, high=640, q=84) -> bytes:
    b = io.BytesIO()
    brush.sheet(pics, high, 8).save(b, "JPEG", quality=q)
    return b.getvalue()


def _img(jpg):
    return {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(jpg).decode()}}


def _num(v):
    return max(0.0, min(10.0, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def draw(order: str, ask, tries=3, wish="", code="", b=None, on=lambda t, jpg=None: None, d=None, p=None, want="") -> dict:
    """One order -> the best of a few versions: {code, see, jpg, mark 0-1, wrong, n}. ask(parts, tokens, read) -> dict or None.
    code: a drawing that is there already, to be changed by the wish. p: its place in a video (place())."""
    over = bool(p) and p["as"] == "over"
    filmed = bool(code) and bool(re.search(r"\bfilm\s*\(\s*\{[^}]*\blook\s*:", code))
    if not over and (not code or (filmed and wish == ANEW)):                 # 9.5 a film: planned, shot, looked at shot by shot (painter_film.py)
        r = PF.make(order.replace("»", "")[:400], ask, sys.modules[__name__], wish=SAID.format(words=p["words"]) if p and p["words"] else "", d=d, p=p, on=on, tries=max(1, min(3, tries)), want=want)
        if r:
            if p:
                r["code"] = fit(r["code"], p)
            return r
    how = told(b if b is not None else book(order, d, over=over), p)
    code, video = code.split(END)[0], under(p)
    ord_, wish = order.replace("»", "")[:400], f"\nWhat the owner says about it now, it comes before everything else: «{wish.replace('»', '')[:400]}»" if wish else ""
    if over:
        p["faces"] = [_faces(im) for im in p["pics"]]
        f = [f"moment {i + 1}: x {x + w / 2:.2f}, y {y + h / 2:.2f}, {w:.2f} wide" for i, l in enumerate(p["faces"]) for x, y, w, h in l]
        wish += "\nFaces that nothing may cover: " + "; ".join(f) if f else ""
    if p and p["words"]:
        wish += SAID.format(words=p["words"])
    best, last, wrong, jpg, bads = None, code, "" if not code else "The owner looked at it and wants a change (above).", None, 0
    for k in range(tries + 2):
        if k - bads >= tries or bads > 3:
            break
        on("يكتب الكود" if not last else "يصلّح في الرسمة", None)
        if filmed and not over:
            how = PF.SHOOT.replace("{calls}", PF.CALLS).replace("{lib}", library()).replace("{more}", "")
        t = ASK.replace("{how}", how).replace("{order}", ord_).replace("{wish}", wish) if not last else AGAIN.replace("{how}", how).replace("{order}", ord_).replace("{wish}", wish).replace("{code}", last[:9000]).replace("{wrong}", wrong).replace("{redo}", "; change only what is asked" if code and k == 0 else "")
        a = ask([{"text": t}] + ([_img(jpg), {"text": "This is its picture now: the three moments."}] if jpg else []) + ([_img(video), {"text": "And this is the video at that place, without your drawing."}] if video else []), 7000, program)      # the long part that is always the same comes first: it is read once
        if not a:
            if best or k - bads > 0:
                break
            bads += 1
            continue
        if a.get("no"):
            raise No()
        if filmed and not over:                                              # its look stays, unless he asks for another one
            film0 = re.search(r"\bfilm\s*\(\s*(\{.*?\})\s*\)", code, re.S)
            new = PF.asked_look(wish)
            a["code"] = PF.with_look(a["code"], f'{{look:"{new}", pal:{len(wish) % 3}}}' if new else film0[1] if film0 else '{look:"cinema"}')
        last, _ = shelf_first(a["code"] if over or WORDS.search(order + wish) else no_words(a["code"]))
        plain = None
        if over:
            last = uncover(last, p["ratio"])
        try:
            if over:
                _, pics, num, faults, plain = look_over(fit(last, p), p, d=d)
            else:
                _, pics, num, faults = look(fit(last, p) if p else last, d=d)
        except brush.Bad as e:
            bads += 1
            wrong, jpg = f"It doesn't run: {e}. Repair that first.", None
            if best is None:
                best = {"code": last, "see": sees(last), "jpg": b"", "mark": 0.0, "wrong": [str(e)], "n": k + 1, "runs": False, "plain": None}
            continue
        jpg = picture(pics)
        on("يتفرّج في الرسمة", jpg)
        c = ask([_img(jpg), {"text": (CRITIC_OVER if over else CRITIC).format(order=ord_, see=sees(last) or ord_)}], 900, None) or {}
        miss = [str(x)[:80] for x in c.get("missing") or [] if not re.fullmatch(r"\W*(?:nothing|none|n/?a|no)?\W*", str(x), re.I)][:4] if isinstance(c.get("missing"), list) else []
        faults = faults + [str(x)[:160] for x in c.get("wrong") or []][:3] if isinstance(c.get("wrong"), list) else faults
        mark = round(max(0.0, _num(c.get("clean")) / 10 * .7 + .15 * num + .15 - .15 * len(miss)), 3)
        if best is None or not best.get("runs") or mark > best["mark"]:
            best = {"code": last, "see": sees(last), "jpg": jpg, "mark": mark, "wrong": faults, "missing": miss, "n": k + 1, "runs": True, "plain": plain}
        if mark >= GOOD or (code and k == 0 and mark >= .6):
            break
        l = [f"nobody can recognise: {x}" for x in miss] + faults
        wrong = "The picture shows what it looks like now. What is wrong with it:\n- " + "\n- ".join(l or ["it looks poor: more detail, better proportions, more depth"])
    if best is None:
        raise RuntimeError("no answer")
    if p:
        best["code"] = fit(best["code"], p)
    return best


# ------------------------------------------------------------------ the marks: somebody who isn't told what it is
def judged(jpg: bytes, must: list, num: float, ask) -> dict:
    a = ask([_img(jpg), {"text": JUDGE}], 900, None) if jpg else None
    if not isinstance(a, dict):
        return {"mark": 0.0, "seen": 0.0, "clean": 0.0, "is": ""}
    text = " " + re.sub(r"[^a-z ]", " ", " ".join([str(a.get("main")), " ".join(map(str, a.get("also") or [])) if isinstance(a.get("also"), list) else "", str(a.get("moves"))]).lower()) + " "
    hit = [any(re.search(rf"\b{re.escape(w)}(?:e?s)?\b", text) for w in g.split("|")) for g in must]
    seen = (hit[0] * 2 + sum(hit[1:])) / (len(hit) + 1)                  # the subject counts twice
    clean = _num(a.get("clean"))
    return {"mark": round(.5 * seen + .35 * clean / 10 + .15 * num, 3), "seen": round(seen, 2), "clean": clean, "is": str(a.get("main"))[:40]}


def better(order, a: bytes, b: bytes, ask) -> int:
    """is b better than a: 1, a better: -1, not sure: 0. Asked twice, the second time with the pictures changed over: who answers may prefer the first one"""
    if not a or not b:
        return bool(b) - bool(a)
    v = []
    for x, y, sign in ((a, b, 1), (b, a, -1)):
        r = ask([{"text": PAIR.format(order=order)}, _img(x), _img(y)], 300, None) or {}
        v.append({1: -1, 2: 1}.get(r.get("better") if isinstance(r.get("better"), int) else 0, 0) * sign)
    return v[0] if v[0] == v[1] else 0


def tried(order, must, ask, d, tries=1) -> dict:
    """one order of the exam, with what is in d"""
    r = draw(order, ask, tries=tries, d=d)
    num = 0.0
    if r["runs"]:
        num = look(r["code"], d=d)[2]
    return {**judged(r["jpg"], must, num, ask), "code": r["code"], "jpg": r["jpg"], "wrong": r["wrong"], "move": PF.movement(r["code"], d, sys.modules[__name__]) if r["runs"] else 0.0}


# ------------------------------------------------------------------ what is learned from a drawing
def learn_parts(x: dict, rate: int) -> list:
    """The new parts of a drawing join the library, if each one can stand by itself."""
    d, new = load(), []
    for n, w, h, code in cut_parts(x["code"]):
        name = re.sub(r"\W+", "", n.replace(" ", "_"))[:30] or "thing"
        if name in names() or not (60 <= w <= 2000 and 60 <= h <= 2400) or len(code) > 6500 or len(code) < 300:
            continue
        if name != n:
            code = re.sub(r"(part\s*\(\s*)([\"'`])[^\"'`]+\2", lambda m: f'{m[1]}"{name}"', code, count=1)
        try:
            import numpy as np
            _, p = brush.stills(f'{code}\nfilm({{d:3,bg:["#7f8fa8","#7f8fa8"],ratio:"1:1"}});put("{name}",{{x:.5,y:.5,w:.8}});', n=2, scale=.3)
            _, q = brush.stills('film({d:3,bg:["#7f8fa8","#7f8fa8"],ratio:"1:1"});say(".",{a:0});', n=1, scale=.3)
            there = float((np.abs(np.asarray(p[0], np.int16) - np.asarray(q[0], np.int16)).max(-1) > 14).mean())
        except (brush.Bad, RuntimeError):
            continue
        if there < .05:
            continue
        en = (x.get("see") or x["order"]).split(",")[0].strip()[:90]
        new.append({"name": name, "w": w, "h": h, "code": code, "en": f"{name.replace('_', ' ')}, from the film «{en}»", "rate": rate, "at": int(time.time()), "of": x["id"]})
    with _L:
        ns = {p["name"] for p in new}
        d["parts"] = ([p for p in d["parts"] if p["name"] not in ns] + new)
        d["parts"] = sorted(d["parts"], key=lambda p: (p.get("rate", 0), p["at"]))[-MOST_PARTS:]
    return [p["name"] for p in new]


def look_of(code) -> str:
    m = re.search(r"\bfilm\s*\(\s*\{[^}]*\blook\s*:\s*[\"'](\w+)", code)
    return m[1] if m else ""


def keep(order, r, self=False, rate=0, of=None, p=None) -> dict:
    d = load()
    with _L:
        d["n"] += 1
        i = f"r{d['n']}x{int(time.time()) % 100000}"
        x = {"id": i, "order": order[:300], "see": r["see"], "code": r["code"], "mark": r["mark"], "wrong": (r.get("wrong") or [])[:3], "rate": rate, "at": int(time.time()), **({"self": True} if self else {}), **({"of": of} if of else {}), **({p["as"]: True} if p else {}), **({"look": k} if (k := r.get("look") or look_of(r["code"])) else {}), **({"film": r["film"]} if r.get("film") else {})}
        d["drawn"].append(x)
        if r["jpg"]:                                                    # the pictures of somebody's video aren't kept: only the drawing, on grey
            _D["s"][i] = base64.b64encode(r.get("plain") or r["jpg"]).decode()
        d["faults"] = (d["faults"] + [w for w in r.get("wrong") or [] if len(w) > 8])[-30:]
    return x


def _log(kind, t, ok=True):
    d = load()
    d["log"] = ([{"at": int(time.time()), "kind": kind, "t": t, "ok": bool(ok)}] + d["log"])[:40]


def rate(i: str, up: bool, why="") -> str:
    """The owner's 👍 or 👎."""
    x = one(i)
    if not x:
        return "الرسمة هذي ما عادش موجودة."
    x["rate"] = 1 if up else -1
    if why:
        x["why"] = why[:200]
        load()["faults"] = (load()["faults"] + ["the owner said: " + why[:160]])[-30:]
    if up:
        new = learn_parts(x, 1)
        _log("like", f"عجبتك «{x['order'][:60]}»" + (f"، وزاد للمكتبة: {'، '.join(new)}" if new else ""))
        say = "👍 باهي، نتعلّم منها: كي تطلب حاجة تشبهلها، نبدا من هذي." + (f"\n🧩 زادو للمكتبة: {'، '.join(new)}" if new else "")
    else:
        with _L:
            load()["parts"] = [p for p in load()["parts"] if p.get("of") != i]
        _log("dislike", f"ما عجبتكش «{x['order'][:60]}»", False)
        say = "👎 فهمت، ما عادش نرسم كيفها." + ("" if why else "\nقلّي شنوّة الغالط باش نتعلّم: «بدّل: ...»")
    save(push=True, note="the owner's word on a drawing")
    return say


def said(i, why):
    """what the owner wants changed is remembered as a mistake too: lessons are made from them"""
    x = one(i)
    if x:
        x["why"] = why[:200]
        load()["faults"] = (load()["faults"] + ["the owner said: " + why[:160]])[-30:]
        save()


# ------------------------------------------------------------------ who answers
def _owner_ask(parts, n, read):
    """for the owner's order: the better Gemini, then Gemma. None when nobody has anything left"""
    import crew
    import gem
    import lipsync_agent as AG
    if read or n > 1500:                                                 # 9.5 the plan and the drawing: the strongest free one first (elders.py), it may think as long as it needs
        try:
            import elders
            t, _ = elders.ask("\n".join(q["text"] for q in parts if "text" in q), n, .5, k=AG.GEMINI_KEY, most=2, shots=[base64.b64decode(q["inlineData"]["data"]) for q in parts if "inlineData" in q], skip=[x for x in elders.names(AG.GEMINI_KEY) if "hydrogen" not in x])
            a = read(t) if read else gem.loads(t)
            if a:
                return a
        except Exception as e:  # noqa: BLE001
            print("[painter] the strongest one:", type(e).__name__, str(e)[:80], flush=True)
    try:
        return gem.ask(parts, n + 3000, temp=.4 if read else .1, wait=100, total=170, k=AG.GEMINI_KEY, **({"read": read} if read else {}))
    except Exception as e:  # noqa: BLE001
        print("[painter] Gemini:", str(e)[:80], flush=True)
    try:
        return crew._gemma(parts, n, 150, **({"read": read} if read else {}))
    except Exception as e:  # noqa: BLE001
        print("[painter] Gemma:", str(e)[:80], flush=True)
        return None


def _lesson_ask(name):
    """for its own practice: the training ground's share (gym.py), and it stops when somebody needs the server"""
    import gym

    def ask(parts, n, read):
        try:
            return gym.ask(parts, name, n, **({"read": read} if read else {})) or None
        except gym.Away as e:
            raise Away(str(e))
    return ask


# ------------------------------------------------------------------ the owner's orders
STEPS = {"wait": "⏳ في الصف", "draw": "✍️ يرسم", "ready": "✅ الرسمة حاضرة", "film": "🎬 يعمل في الفيديو", "done": "✅ الفيديو حاضر", "failed": "⚠️ ما كمّلش"}


def busy() -> bool:
    return any(j["state"] in ("wait", "draw", "film") for j in jobs.values())


def _styles(d, s) -> list:
    """the styles with a new one: his own 24 newest, and as many open ones as painter_school.py says; an open one whose films he didn't like goes first"""
    l = (d.get("styles") or []) + [s]
    said = lambda s: sum(x.get("rate", 0) for x in d["drawn"] if x.get("look") == s["id"])  # noqa: E731
    his, open_ = [s for s in l if not s.get("from")][-24:], sorted([s for s in l if s.get("from")], key=lambda s: (said(s), s.get("at", 0)))[-PS.MOST_STYLES:]
    return sorted(his + open_, key=lambda s: s.get("at", 0))


def _today(d) -> dict:
    o = d.setdefault("out", {})
    if o.get("day") != time.strftime("%Y-%m-%d"):
        o.clear()
        o.update(day=time.strftime("%Y-%m-%d"), pic=0, film=0)
    return o


def outside(ask, kind="", many=1) -> list:
    """It goes out and looks, by itself: open museums for the hand, open films for the movement (painter_school.py) -> what it learned, one line each"""
    d, out = load(), []
    for _ in range(many):
        t = _today(d)
        k = kind or ("film" if t["film"] < PS.FILMS_DAY and (t["pic"] % 3 == 2 or t["pic"] >= PS.PICS_DAY) else "pic" if t["pic"] < PS.PICS_DAY else "")
        if not k:
            break
        with _L:
            t[k] += 1
        now("يتفرّج في فيلم مفتوح ويقيس حركتو" if k == "film" else "يتفرّج في لوحة من متحف مفتوح")
        x = PS.film(d) if k == "film" else PS.picture(d, lambda b: PF.learn_look(b, ask, d))
        if not x:
            continue
        with _L:
            if k == "film":
                d["films"] = ((d.get("films") or []) + [x])[-PS.MOST_FILMS:]
            else:
                d["styles"] = _styles(d, x)
        f = x["from"]
        t = f"تعلّم حركة من فيلم مفتوح: «{f['title']}» ({f['where']})، {len(x['shots'])} لقطة" if k == "film" else f"تعلّم ستيل «{x['name']}» من «{f['title']}» ({f['where']})"
        _log("open", t)
        out.append(t)
    save(push=bool(out), note="the painter looked at open work")
    return out


def go_out(done=lambda l: None) -> bool:
    """The owner says: go and learn now. In the background; False when it is out already or draws"""
    if S["now"] or busy() or not _work.acquire(blocking=False):
        return False
    now("خارج يتعلّم")

    def go():
        l = []
        try:
            d = load()
            with _L:
                _today(d).update(pic=0, film=0)                                  # he asked for it himself
            l = outside(_owner_ask, "pic", 3) + outside(_owner_ask, "film", 2)
        except Exception as e:  # noqa: BLE001
            print("[painter]", "outside", type(e).__name__, str(e)[:200], flush=True)
        finally:
            now()
            _work.release()
        done(l)
    threading.Thread(target=go, daemon=True).start()
    return True


def learn_look(jpg: bytes, ask=None) -> dict:
    """a picture that the owner likes -> a style of the painter's (painter_film.py). The picture isn't kept"""
    d = load()
    s = PF.learn_look(jpg, ask or _owner_ask, d)
    with _L:
        d["styles"] = _styles(d, s)
    _log("style", f"تعلّم ستيل جديد من تصويرة: {s['name']}")
    save(push=True, note="a style from the owner's picture")
    return s


def forget_look(i: str) -> bool:
    d = load()
    with _L:
        n = len(d.get("styles") or [])
        d["styles"] = [s for s in d.get("styles") or [] if s["id"] != i]
    if len(d["styles"]) == n:
        return False
    save(push=True, note="a style less")
    return True


def start(order: str, done, of=None, wish="", ask=None, p=None, want="") -> str:
    """The owner's order, in the background. done(job) when it is ready or failed. of + wish: a change of a drawing that is there"""
    import draw as DR
    order = re.sub(r"\s+", " ", order).strip()[:400]
    if DR.refused(order + " " + wish):
        raise No()
    if sum(j["state"] in ("wait", "draw") for j in jobs.values()) >= 2:
        raise RuntimeError("busy")
    if brush.ready():
        raise RuntimeError("wall: " + brush.ready())
    i = f"p{int(time.time() * 1000) % 10 ** 9}"
    for k in [k for k, j in jobs.items() if time.time() - j["t"] > 86400]:
        jobs.pop(k)
    j = jobs[i] = {"id": i, "order": order, "state": "wait", "t": time.time(), "say": STEPS["wait"], "of": of}

    def go():
        with _work:
            j["state"], old = "draw", one(of) if of else None
            try:
                def on(t, jpg=None):
                    j["say"] = "✍️ " + t
                    if jpg:
                        j["jpg"] = jpg
                r = draw(order, ask or _owner_ask, tries=2 if wish else 3, wish=wish, code=old["code"] if old else "", on=on, p=p, want=want)
                if not r["runs"]:
                    raise RuntimeError("the program doesn't run: " + r["wrong"][0][:120])
                x = keep(order, r, of=of, p=p)
                if p:
                    for k in list(laid)[:-11]:
                        laid.pop(k, None)
                    laid[x["id"]] = r["jpg"]
                save(push=True, note="a drawing for the owner")
                j.update(state="ready", say=STEPS["ready"], drawing=x["id"], sec=round(time.time() - j["t"]))
            except No:
                j.update(state="failed", say="هذي ما نرسمهاش.")
            except Exception as e:  # noqa: BLE001
                print("[painter]", type(e).__name__, str(e)[:200], flush=True)
                j.update(state="failed", say="الحصّة المجانية متاع الذكاء كملت توّا، ولا الكود ما خدمش. عاود بعد شويّة." if "no answer" in str(e) else "ما نجّمتش نكمّل الرسمة. عاود اكتبها بطريقة أخرى.")
        done(j)
    threading.Thread(target=go, daemon=True).start()
    return i


def film(i: str, out: Path, done, ffmpeg="ffmpeg", fps=30):
    """The whole film of a drawing, as an mp4. Only after the owner has seen its pictures and asked for it"""
    x = one(i)
    if not x:
        raise KeyError(i)
    j = jobs["v" + i] = {"id": "v" + i, "order": x["order"], "state": "film", "t": time.time(), "say": STEPS["film"], "drawing": i}

    def go():
        with _work:
            try:
                part = Path(out).with_suffix(".part.mp4")                 # a film that broke off is never taken for a whole one
                size = {"clear": True, "scale": 8 / 9 if '"16:9"' in x["code"].split(END)[-1] else 2 / 3} if x.get("over") else {}
                brush.movie(whole(x["code"]), part, fps=fps, ffmpeg=ffmpeg, wall=2700, **size, on=lambda k: j.update(say=f"🎬 يعمل في الفيديو {round(k * 100)}%"))
                part.replace(out)
                j.update(state="done", say=STEPS["done"], file=str(out), sec=round(time.time() - j["t"]))
            except Exception as e:  # noqa: BLE001
                print("[painter] film:", type(e).__name__, str(e)[:200], flush=True)
                j.update(state="failed", say="الفيديو ما خرجش. عاود اضغط بعد شويّة.")
        done(j)
    threading.Thread(target=go, daemon=True).start()


# ------------------------------------------------------------------ the training
def now(t=None):
    S["now"] = {"t": t, "at": int(time.time())} if t else None


def practice(ask) -> str:
    """An order of its own: drawn, looked at by somebody who isn't told; a good one is kept, and shown to the owner for his word"""
    d = load()
    left = [p for p in PRACTICE if p not in d["did"]] or PRACTICE
    if left is PRACTICE:
        d["did"] = []
    order = random.choice(left)
    now(f"يتدرّب وحدو: «{order}»")
    r = draw(order, ask, tries=3)
    d["did"].append(order)
    if not r["runs"]:
        save()
        return ""
    a = ask([_img(r["jpg"]), {"text": JUDGE}], 900, None) or {}
    see = [w for w in bag(r["see"].split(",")[0]) if w.isascii()]
    text = f"{a.get('main')} {a.get('also')}".lower()
    known, clean = any(w.rstrip("s") in text for w in see), _num(a.get("clean"))
    good = known and clean >= 7 and r["mark"] >= .7
    r["mark"] = round(.5 * known + .35 * clean / 10 + .15, 3)
    x = keep(order, r, self=True)
    new = learn_parts(x, 0) if good else []
    if not good:
        d["drawn"].remove(x)
        load(), _D["s"].pop(x["id"], None)
    _log("practice", f"تدرّب على «{order}»" + (f": طلعت باهية{('، وتعلّم: ' + '، '.join(new)) if new else ''}" if good else ": ما طلعتش باهية، ما خلّاهاش"), good)
    save(push=good, note="the painter practised")
    return f"تعلّم يرسم «{order}»" if good else ""


def test(ask, orders, d, note="", pics=None) -> dict:
    """the exam (or some of it) with what is in d -> {order's name: its mark}"""
    res = {}
    for k, (n, o, must) in enumerate(orders):
        now(f"الامتحان{note}: {k + 1} من {len(orders)}")
        r = tried(o, must, ask, d)
        res[n] = {q: v for q, v in r.items() if q in ("mark", "seen", "clean", "is", "move")}
        if pics is not None:
            pics[n] = r["jpg"]
    return res


mean = lambda r, k="mark": round(sum(x.get(k, 0) for x in r.values()) / max(1, len(r)), 3)  # noqa: E731


def lesson(ask, orders=None) -> str:
    """A rule made from the mistakes that come back, tried on the same orders without it and with it. It stays only when the pictures with it are better."""
    d = load()
    if len(d["faults"]) < 6:
        return ""
    now("يكتب درس من غلطاتو")
    a = ask([{"text": RULE.format(l="\n".join("- " + f for f in d["faults"][-24:]))}], 400, None) or {}
    rule = re.sub(r"\s+", " ", str(a.get("rule") or "")).strip()[:240]
    if len(rule) < 20 or rule in {r["rule"] for r in d["rules"]}:
        return ""
    orders = orders or random.sample(EXAM, 6)
    pa, pb = {}, {}
    a = test(ask, orders, d, " قبل الدرس", pa)
    b = test(ask, orders, {**d, "rules": (d["rules"] + [{"rule": rule}])[-MOST_RULES:]}, " بعد الدرس", pb)
    ma, mb = mean(a), mean(b)
    now("يقارن الرسوم قبل الدرس وبعدو")
    v = [better(o, pa[n], pb[n], ask) for n, o, _ in orders]                # marks alone are too kind and too coarse: the pictures are put side by side too
    won = sum(v)
    ok = won >= 2 and mb >= ma - .02
    with _L:
        if ok:
            d["rules"] = (d["rules"] + [{"rule": rule, "at": int(time.time()), "was": ma, "now": mb}])[-MOST_RULES:]
        d["faults"] = d["faults"][-6:]
        d["tests"] = (d["tests"] + [{"at": int(time.time()), "kind": "rule", "rule": rule, "was": ma, "now": mb, "n": len(orders), "won": v.count(1), "lost": v.count(-1), "kept": ok}])[-60:]
    _log("rule", f"درس جديد: من {len(orders)} طلبات، {v.count(1)} طلعو خير بيه و{v.count(-1)} أتعس" + ("، خلّيناه" if ok else "، ما نفعش وما خلّيناهش"), ok)
    save(push=True, note="a lesson of the painter")
    return f"تعلّم درس في الرسم: {v.count(1)} من {len(orders)} طلبات طلعو خير بيه" if ok else ""


def exam(ask) -> dict:
    """the whole exam, once in a while: the same twelve orders, so today can be compared with before"""
    d = load()
    r = test(ask, EXAM, d)
    with _L:
        d["marks"] = {"at": int(time.time()), "mean": mean(r), "all": r, "parts": len(d["parts"]), "rules": len(d["rules"]), "liked": sum(x.get("rate", 0) > 0 for x in d["drawn"])}
        d["tests"] = (d["tests"] + [{"at": int(time.time()), "kind": "exam", "now": mean(r), "move": mean(r, "move"), "n": len(r), "parts": len(d["parts"]), "rules": len(d["rules"])}])[-60:]
    _log("exam", f"الامتحان الكامل: الرسم {round(mean(r) * 100)}، الحركة {round(mean(r, 'move') * 100)}، على 100")
    save(push=True, note="the painter's exam")
    return r


def step(stop=lambda: False, name=None) -> dict:
    """One lesson when nobody needs the server -> {"say": what was learned, or "", "why": why there was none}"""
    import gym
    if brush.ready():
        return {"say": "", "why": "wall"}
    if busy() or not gym._class.acquire(blocking=False):                 # one class at a time: both use the same free share, and the same way to stop
        return {"say": "", "why": "busy"}
    if not _work.acquire(blocking=False):
        gym._class.release()
        return {"say": "", "why": "busy"}
    gym.S["stop"] = stop
    try:
        name = name or gym.who()
        if not name:
            return {"say": "", "why": "share"}
        d, ask = load(), _lesson_ask(name)
        d["turn"] += 1
        last = next((t for t in reversed(d["tests"]) if t["kind"] == "exam"), None)
        grown = not last or (time.time() - last["at"] > 6 * 86400 and (len(d["parts"]), len(d["rules"])) != (last["parts"], last["rules"]))
        if grown and gym.share() - gym._today()["asked"].get(name, 0) > 90:
            exam(ask)
            return {"say": ""}
        if d["turn"] % 3 == 1:                                                   # one turn in three it looks at others' good work, the others it draws
            l = outside(ask)
            if l:
                return {"say": l[0]}
        if d["turn"] % 5 == 0 and len(d["faults"]) >= 6 and gym.share() - gym._today()["asked"].get(name, 0) > 70:
            return {"say": lesson(ask)}
        return {"say": practice(ask)}
    except (Away, No) as e:
        save()
        return {"say": "", "why": "away", "text": str(e)}
    except RuntimeError as e:
        return {"say": "", "why": "error", "text": str(e)[:120]}
    finally:
        gym.S["stop"] = lambda: False
        now()
        _work.release()
        gym._class.release()


# ------------------------------------------------------------------ in Telegram, and back
NAME = re.compile(r"rassam-(\d{4}-\d\d-\d\d)(?:-\d+)?\.zip")


def pack(out: Path, most=13_000_000) -> Path:
    """Everything the painter knows, in one zip for the owner's chat: painter.json brings it back, and each drawing is there to look at. Never bigger than
    what the bot can take back (15 MB): the pictures of the oldest ones that he said nothing about stay out first"""
    d = load()
    with _L, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("painter.json", json.dumps(d, ensure_ascii=False))
        left = most - z.fp.tell()
        for x in sorted(d["drawn"], key=lambda x: (abs(x.get("rate", 0)), x["at"]), reverse=True):
            f, pic = f"drawings/{x['id']}", base64.b64decode(_D["s"].get(x["id"], ""))
            z.writestr(f + ".txt", f"{x['order']}\n{'👍' if x.get('rate', 0) > 0 else '👎' if x.get('rate', 0) < 0 else '-'}  {round(x['mark'] * 100)}/100\n\n{x['code']}\n")
            if pic and len(pic) < left:
                left -= len(pic) + 300
                z.writestr(zipfile.ZipInfo(f + ".jpg"), pic)
    return out


re_name = re.compile(r"\w{1,12}").fullmatch


def unpack(data: bytes) -> dict:
    """A copy that the owner sent back: what isn't here comes in, what is here stays. ValueError when it isn't one. The code in it is still only text: it
    runs behind the wall like any other"""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if len(z.infolist()) > 1000 or sum(i.file_size for i in z.infolist()) > 60 * 1024 * 1024:
            raise ValueError("too big")
        try:
            n = json.loads(z.read("painter.json"))
            text = lambda v, most: isinstance(v, str) and len(v) <= most  # noqa: E731
            num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e11  # noqa: E731
            pick = lambda x, *k: {q: x[q] for q in k if q in x}  # noqa: E731
            place_ = lambda f: {k: PS._t(f.get(k), 300 if k == "page" else 90) for k in ("title", "by", "where", "license", "page")} if isinstance(f, dict) and str(f.get("page")).startswith("https://") else None  # noqa: E731
            dr = [{**pick(x, "id", "order", "see", "code", "mark", "rate", "at"), "wrong": [str(w)[:160] for w in x.get("wrong") or []][:3], **({"look": x["look"]} if text(x.get("look"), 12) and re_name(x["look"]) else {}), **{k: True for k in ("self", "over", "scene") if x.get(k)}, **({"why": x["why"][:200]} if text(x.get("why"), 400) else {})}
                  for x in n["drawn"] if re.fullmatch(r"r\d{1,9}x\d{1,5}", x["id"]) and text(x["order"], 300) and text(x["code"], 40000) and text(x["see"], 200) and num(x["mark"]) and num(x["at"]) and x.get("rate") in (-1, 0, 1)]
            pa = [pick(p, "name", "w", "h", "code", "en", "rate", "at", "of") for p in n["parts"] if re.fullmatch(r"\w{1,30}", p["name"]) and text(p["code"], 6500) and text(p["en"], 200) and all(num(p[k]) for k in ("w", "h", "at")) and p.get("rate", 0) in (-1, 0, 1) and text(p.get("of", ""), 20)]
            st = [{**pick(s, "id", "name", "base", "cols", "at"), **{k: str(s.get(k) or "")[:120] for k in ("line", "light", "layout", "mood", "good")}, **({"from": q} if (q := place_(s.get("from"))) else {}), "post": {"grain": max(0, min(24, float((s.get("post") or {}).get("grain", 6))))}} for s in n.get("styles") or []
                  if re.fullmatch(r"s\d{1,6}", s["id"]) and text(s["name"], 40) and s["base"] in PF.LOOKS and num(s["at"]) and isinstance(s["cols"], list) and 2 <= len(s["cols"]) <= 6 and all(isinstance(c, str) and re.fullmatch(r"#[0-9a-f]{6}", c) for c in s["cols"])]
            fi = [{"id": f["id"], "at": f["at"], "from": q, "shots": [{"d": float(s["d"]), "cam": s["cam"], "by": float(s["by"]), "life": float(s.get("life", 0))} for s in f["shots"][:40] if s["cam"] in PF.CAMS and num(s["d"]) and num(s["by"])]} for f in n.get("films") or [] if re.fullmatch(r"f\d{1,6}", f["id"]) and num(f["at"]) and (q := place_(f.get("from")))]
            ru = [pick(r, "rule", "at", "was", "now") for r in n["rules"] if text(r["rule"], 240) and all(num(r.get(k, 0)) for k in ("at", "was", "now"))]
        except (KeyError, TypeError, AttributeError) as e:
            raise ValueError("not a copy of the painter") from e
        there, pics = set(z.namelist()), {}
        for x in dr:
            f = f"drawings/{x['id']}.jpg"
            if f in there and z.getinfo(f).file_size < 450_000 and (p := z.read(f))[:3] == b"\xff\xd8\xff":
                pics[x["id"]] = base64.b64encode(p).decode()
    d = load()
    with _L:
        have, np_, nr = {x["id"] for x in d["drawn"]}, {p["name"] for p in d["parts"]} | names(), {r["rule"] for r in d["rules"]}
        a, b, c = [x for x in dr if x["id"] not in have], [p for p in pa if p["name"] not in np_], [r for r in ru if r["rule"] not in nr]
        d["drawn"] = sorted(d["drawn"] + a, key=lambda x: x["at"])
        d["parts"] = (b + d["parts"])[-MOST_PARTS:]
        d["rules"] = (c + d["rules"])[-MOST_RULES:]
        d["styles"] = ([s for s in st if s["id"] not in {q["id"] for q in d.get("styles") or []}] + (d.get("styles") or []))[-24 - PS.MOST_STYLES:]
        d["films"] = ([f for f in fi if f["shots"] and f["id"] not in {q["id"] for q in d.get("films") or []}] + (d.get("films") or []))[-PS.MOST_FILMS:]
        d["n"] = max([d["n"]] + [int(x["id"][1:].split("x")[0]) for x in a])
        _D["s"].update({x["id"]: pics[x["id"]] for x in a if x["id"] in pics})
    save(push=True, note="the painter came back from Telegram")
    return {"drawn": len(a), "parts": len(b), "rules": len(c)}


def forget():
    """the files were changed from outside (an old database was put back): read them again"""
    with _L:
        _D.update(d=None, s=None)


def stamp() -> str:
    """changes when there is something new to copy"""
    d = load()
    return f"{d['n']}.{len(d['drawn'])}.{len(d['parts'])}.{len(d['rules'])}.{sum(x.get('rate', 0) for x in d['drawn'])}"


def view(n=24) -> dict:
    d = load()
    ex = [t for t in d["tests"] if t["kind"] == "exam"]
    return {"on": not brush.ready(), "why": brush.ready(), "drawn": [{k: x.get(k) for k in ("id", "order", "mark", "rate", "at", "self", "look")} for x in [x for x in reversed(d["drawn"]) if not x.get("over") and not x.get("scene")][:n]], "looks": [[k, v[0]] for k, v in PF.LOOKS.items()], "styles": [{"id": s["id"], "name": s["name"], "cols": s["cols"][:6], **({"from": s["from"]["title"][:60]} if s.get("from") else {})} for s in (lambda l: [s for s in l if not s.get("from")] + [s for s in l if s.get("from")][:16])(list(reversed(d.get("styles") or [])))], "school": PS.count(d), "all": len(d["drawn"]), "liked": sum(x.get("rate", 0) > 0 for x in d["drawn"]),
            "parts": [p["name"] for p in reversed(d["parts"])], "lib": len(names()), "rules": len(d["rules"]), "exam": [{"at": t["at"], "mark": round(t["now"] * 100), **({"move": round(t["move"] * 100)} if "move" in t else {})} for t in ex][-10:], "tests": [t for t in d["tests"] if t["kind"] == "rule"][-6:], "log": d["log"][:12], "now": S["now"],
            "jobs": [{k: j.get(k) for k in ("id", "order", "state", "say", "drawing", "sec")} for j in sorted(jobs.values(), key=lambda j: -j["t"])[:4]]}
