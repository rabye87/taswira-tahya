"""🎞️ 9.5 The painter takes its time: a film is thought out, drawn, looked at and repaired shot by shot (painter.py asks for it).

  plan      three or four shots that tell something, each seen in another way (far, near, from low), one light that changes, and a look that the last films didn't have
  draws     what the library lacks is drawn first, by itself and large, and looked at until it is that thing
  shoots    all the shots in one program, in the language of brush_look.js: camera, distance, light, air, the way from one to the next
  looks     each shot is painted at three moments and looked at by itself; what is wrong goes back with its picture, and only that shot is written again
  the end   the whole film side by side once more: the weakest shot gets one more chance

A look can also come from a picture that the owner sends (learn_look): its colours are counted here, its hand is described by the AI, and the picture itself
isn't kept: a style is learned, not somebody's drawing."""
import base64
import io
import re

import brush
import painter_school as PS

LOOKS = {   # name: (what the owner reads, what the planner reads, the words of an order that ask for it)
    "cinema": ("سينما", "soft light, haze, glow, depth of field: real places, big feelings, products", r"سينما|cinema|واقعي|realis"),
    "layers": ("طبقات وظلّ", "flat layers of one family of colours, dark near and light far, silhouettes: deserts, mountains, forests, calm, epic", r"سيلويت|silhouette|طبقات|minimal"),
    "gouache": ("قواش", "thick matte brush strokes of a children's book: tales, animals, villages, food", r"قواش|gouache|زيتي|كتاب أطفال|حكاي[ةه] أطفال"),
    "papercut": ("ورق مقصوص", "cut coloured paper with real shadows, moved by hand: joyful, crafts, stories, the sea", r"ورق|paper ?cut|كولاج|collage"),
    "riso": ("طباعة ريزو", "two inks printed in dots on rough paper: music, coffee, youth, events", r"ريزو|riso|نقاط|طباع[ةه]"),
    "ink": ("حبر", "black ink washes on old paper with one red: history, horses, legends, storms", r"حبر|\bink\b|sumi|ياباني|japon"),
    "neon": ("نيون", "glowing lines in the dark: night, city, motorbikes, music, technology", r"نيون|neon|cyber|مضو[يّ]"),
    "poster": ("أفيش قديم", "an old travel poster in five flat grainy colours: places, travel, sport, cars", r"أفيش|افيش|poster|affiche|vintage|قديم"),
    "watercolor": ("مائي", "wet watercolour that runs on white paper: soft, romantic, flowers, childhood, rain", r"مائي|water ?colou?r|aquarelle|ألوان ماء"),
    "chalk": ("طباشير", "chalk lines on a board: to explain, school, menus, plans, science", r"طباشير|chalk|سبّ?ور[ةه]|craie|blueprint"),
    "clay": ("عجين", "soft modelled clay with round shadows: toys, food, funny characters, animals", r"عجين|طين|\bclay\b|p[aâ]te|بلاستيسين")}
MOODS = "sunset dawn day golden night storm sea(under water) space studio(a warm empty set for a product) room(dark warm inside)"
CAMS = "push(slowly closer) pull(slowly away) left right rise drop follow(goes along with who moves) orbit hold shake"
CUTS = "fade whip iris wipe zoom flash ink up cut"
AIRS = "dust motes snow rain sparks leaves petals sand fireflies birds bubbles none"

PLAN = """You are the director of a short drawn film for a phone (it stands: 9:16). A painter will make it with code from drawn parts.
The order (Tunisian Arabic, Arabic, French or English): «{order}»{wish}
Plan {n}. Think like a film director: each shot shows the subject in ANOTHER way and in another size, something happens, the light or the place changes, and the last shot is the picture that stays in mind.
The kinds of shots: wide (the place is huge, the subject is small in it) · medium (the whole subject, large, it acts) · close (one detail fills the page: a head, a hand, the cup, a wheel, w 1.4 to 2.6) · low (from the ground, things before the camera, the subject stands high against the sky) · hero (the last one: simple, strong, centred).
Looks (the art direction of the whole film): {looks}
Moods (the light): {moods}. Cameras: {cams}. Cuts between the shots: {cuts}. Air: {airs}.
The library of parts that exist already: {parts}
Answer one JSON:
{{"see":"the main subject in English, then every other thing that must be seen","looks":["the 3 looks that fit this order best, best first"],"title":"{title}",
"shots":[{{"secs":3 to 4.5,"kind":"wide|medium|close|low|hero","mood":"...","cam":"...","cut":"how it comes in","air":"...","what":"one or two plain sentences in English: what stands where, what moves, what is before the camera and what is far","parts":["names from the library, 3 to 7"]}}],
"new":[{{"name":"one_word","what":"a thing that the order needs and the library doesn't have, seen from the side: its form, colours and what moves in it"}}]}}
"new" has at most 2 things (an animal, an object, a building; never sand, dust, light, smoke, sky: the look makes them), and is empty when the library is enough: nothing of the library is drawn again."""
CALLS = """The calls:
film({look:"...", pal:0})   once, first
shot({d:3.6, mood:"sunset", cam:"push", tr:"fade", air:"dust", sun:[.6,.4]})   starts a shot. sun: where the light stands (x, y from 0 to 1); tr: how the shot comes in; by:0-2 how strong the camera moves (1 is right); clouds:0-1
put("part", {x:.5, y:.5, w:.6, ...})   Later = nearer. x,y = its CENTRE from 0 to 1 (y grows downwards); w = its width, 1 = the page's width. More, all optional:
   z: how far it stands: .05 the sky, .3 mountains, .6 behind, 1 the subject, 1.4 before the camera (it moves more, and is out of focus). It has a good one by itself
   keys:[{t:0,x:.2,s:1},{t:3,x:.7}] (it moves through these moments: x, y, s = scale, rot, a = opacity), even:true (constant speed), t:second when it comes, in:"pop|fade|up|down|left|right|grow|none",
   loop:"float|swing|pulse|spin", every:seconds, rot:degrees, flip:true, c:{main:"#hex"}, tint:"#hex", blend:"screen", on:true (your own part that stands on the ground)
say("words", {x:.5, y:.16, size:.12, t:.5, how:"rise|pop|type|fade"})   *these* words take the accent colour
What stands on a dune, hills, a street, a table or floats on the sea finds its ground by itself: give it the y where its middle should be. Light, haze, shadows, reflections, glow and grain are added by the look: never draw them."""
SHOOT = """You are a motion designer who makes films with code: one JavaScript program, everything is drawn.
{calls}
Your parts for this film (width x height, what it is):
{lib}
How a good shot is made:
1. Depth: 5 to 9 things in three distances. Far: the sky's light (sun or moon, w .4 to 1.1), mountains, clouds or a skyline. Middle: the ground (w 1.3 to 1.5) and the subject. Near: something cut by the edge of the page before the camera (a dark dune at y .95, grass at y .97, a palm at x .02 with w .8, a second sea at y 1.0, a rock).
2. The subject is found in half a second: it is the largest thing of its distance, stands against the light, and has free space around it. Its size follows the shot: wide .16-.3, medium .7-1, close 1.4-2.6 (only a piece of it is on the page: who walks to the right has the head at the right end of the drawing, so x = .5 - .38*w shows the head, with y lower than usual), low .9-1.2, hero .8-1.1.
3. Not everything in the middle: the subject on one third, the light on the other one. The horizon (the top of the ground) at .55 to .72, lower in a low shot.
4. All of it lives: who walks, drives, flies or sails has keys on x with even:true; two or three small things move by themselves (birds, a flag, steam, a second small one far away).
5. The shots don't look alike: other size, other side, other light, other camera.
An example of the way it is written, for «موتور يجري في الليل ومبعد يوقف قدّام البحر»:
```js
film({look:"neon", pal:0});
shot({d:3.4, mood:"night", cam:"follow", air:"none", sun:[.72,.2]});
put("moon", {x:.72, y:.2, w:.4}); put("skyline", {x:.5, y:.52, w:1.3, night:true}); put("street", {x:.5, y:.72, w:1.4});
put("motorbike", {x:.4, y:.7, w:.34, rider:true, lamp:true, keys:[{t:0,x:.1},{t:3.4,x:.72}], even:true}); put("grass", {x:.5, y:.99, w:1.3});
shot({d:2.8, mood:"night", cam:"shake", tr:"whip", sun:[.9,.2]});
put("skyline", {x:.5, y:.5, w:1.9, night:true, z:.5, keys:[{t:0,x:.8},{t:2.8,x:.2}], even:true}); put("street", {x:.5, y:.86, w:1.6}); put("motorbike", {x:.62, y:.6, w:1.9, rider:true, lamp:true});
shot({d:4, mood:"dawn", cam:"pull", tr:"fade", air:"birds", sun:[.3,.42]});
put("sun", {x:.3, y:.42, w:.7}); put("cloud", {x:.7, y:.2, w:.8, kind:"dawn", keys:[{t:0,x:.75},{t:4,x:.62}], even:true}); put("mountains", {x:.5, y:.5, w:1.3, seed:4}); put("sea", {x:.5, y:.72, w:1.3}); put("dune", {x:.5, y:.92, w:1.5, seed:2}); put("motorbike", {x:.6, y:.74, w:.62}); put("person", {x:.22, y:.74, w:.2, pace:"stand", flip:false}); put("rock", {x:-.02, y:.97, w:.6, z:1.4});
```
{more}"""
FILM = """{head}
The order: «{order}»{wish}
The director's plan. Follow it, and make each shot richer than it is written:
{plan}
The first line of the program is a comment: // see: {see}
film() is: film({film}). {words}
{own}Answer with the whole program only, in one ```js block. If the order asks for something sexual, hateful or cruel, or for a real person's face, answer only: // no"""
FIX = """{head}
The order: «{order}»{wish}
This is shot {k} of {n} of your film ({plan}):
```js
{code}
```
The picture shows it at three moments. What is wrong with it:
{wrong}
Write this one shot again, better: begin with its shot({{...}}) and then its put(...) lines. Keep what is good. Answer with these lines only, in one ```js block: no film(), no other shot."""
OWN = """You draw one thing with code, for a film. You write one JavaScript function on a canvas; no picture files exist.
part("{name}", W, H, (g, t, o) => {{ ... }});   g = the usual 2D canvas context, transparent, W x H pixels (choose what fits the thing, 700 to 1500), t = seconds
Help inside: lin(g,x0,y0,x1,y1,[0,"#a"],[1,"#b"]) and rad(g,x,y,r0,r1,[0,"#a"],[1,"#b"]) give gradients for fillStyle; blob(g,[[x,y],...],fill) paints a soft closed form through points; smooth(g,[[x,y],...]) only makes its path; limb(g,[x,y],[x,y],w1,w2,fill) a leg, arm, neck or branch that gets thinner;
joint([x,y],degrees,length) the end of a limb (0 = down, + = to the right); ball(g,x,y,r,"#c") a lit ball; glow(g,x,y,r,"#c"); wave(t,seconds,amount,phase) a swing; mix, clamp, rng(seed), TAU, mixc("#a","#b",k), hexa("#a",alpha); new Path2D("M... C...").
The thing: {name}: {what}
How it is made beautiful:
1. Think of the real thing seen from the side that everybody knows it by. Its outline alone, filled in black, must already be that thing: right proportions first, drawn with curves (blob, or a Path2D with C), not with boxes.
2. Fill the canvas: the thing goes from edge to edge, its foot at the bottom.
3. From back to front: what is behind and darker, the big body, what lies on it, then small things: at least 20 forms.
4. Every form has a gradient: light from the upper left, a darker lower right side; one or two bright lights; lines a little darker than the form, never black.
5. 3 to 5 colours that go together. What can move moves with t (wave).
Answer with the part(...) only, in one ```js block, 25 to 70 lines."""
REDRAW = "\nYou drew it like this:\n```js\n{code}\n```\nThe picture shows it. What is wrong:\n{wrong}\nDraw it again, better, and keep what is good."
CRITIC = """The picture shows three moments of one shot of a drawn film. The whole order was: «{order}». This shot should show: {what}
The whole film is painted in few colours on purpose ({look}): never ask for other colours, judge form, light and dark, size, place and movement.
You are a strict art director; most first tries deserve 5 or 6. Look for: a thing that floats, is cut off in a bad place or stands on nothing; a subject that is lost, too small or hidden; an empty part of the page; things on top of each other that make no sense; everything in the middle; nothing that moves.
Answer one JSON: {{"missing":["what this shot should show and nobody could recognise"],"clean":0 to 10 (10 = it could be in a film festival; 7 = good; 5 = clumsy),"wrong":["up to 3 worst mistakes, each at most 18 words: which thing, where, and what to do (bigger, lower, to the left, take it away, add ... before the camera)"]}}"""
CRITIC_OWN = """The picture shows one drawn thing at two moments. It should be: {what}. You are a strict art director.
Answer one JSON: {{"is":"what it looks like, 1 to 4 words","clean":0 to 10 (10 = a professional illustrator drew it; 7 = good; 5 = one sees what it is, but it is clumsy; 2 = hard to recognise),"wrong":["up to 3 worst mistakes, each at most 16 words: which piece, and what to do: proportions, not joined, missing piece, too plain, no light and shade"]}}"""
WHOLE = """The picture shows a short drawn film, its {n} shots from left to right. The order was: «{order}».
Which shot is the weakest: the one that a film festival would cut out? Answer one JSON: {{"weakest":1 to {n},"why":["up to 3 things to repair in it, each at most 18 words: which thing, where, what to do"],"clean":0 to 10 for the whole film (10 = a professional studio made it, 7 = good, 5 = clumsy)}}"""
BEAT = """
The rhythm of this film was measured in a real film. Tell your story in it: {l}."""
EYE = """The picture was sent by somebody who likes its STYLE. Don't tell what it shows: tell how it is made, so that quite different pictures can be made in the same hand.
Answer one JSON: {{"base":"the nearest of these ways of painting: {bases}","name":"2 or 3 words in Arabic for this style","line":"its lines, at most 8 words","light":"its light, at most 8 words","layout":"how its page is filled, at most 12 words","mood":"one of: sunset dawn day golden night storm sea space studio room"}}"""


def short_library(lib: str) -> str:
    """the names with a few words each: enough to choose from"""
    out = []
    for l in lib.split("\n"):
        m = re.match(r"(\w+) \(\d+x\d+\): (.*)", l)
        if m:
            k = re.search(r'kind:"([^"]+)"', m[2])
            out.append(f"{m[1]} ({k[1].replace('|', ', ')})" if m[1] in ("animal", "bird", "fish", "car") and k else m[1] if m[1] in _KNOWN else m[1] + " = " + " ".join(re.sub(r"\(.*?\)|[:;].*", "", m[2]).split()[:8]).rstrip(","))
    return ", ".join(out)


_KNOWN = set("sun moon cloud stars plane globe horse dune sea hills street mountains skyline palm tree grass rock lighthouse table rocket motorbike ball balloon house boat coffee steam bubbles fire person mosque houses".split())
_SIGNS = {"label", "arrow", "ring", "underline", "chart", "trend", "steps", "bubble", "badge", "notice", "burst", "counter", "stamp", "card", "strip"}
_FRONT = {"ink": "inksun horse rider sword slash scroll pen eye crowd stain", "paper": "cup branch mosque houses map disc strip stamp"}


def details(lib: str, names) -> str:
    """the whole line of the parts that were chosen, and of those that nearly every shot needs"""
    want = set(names) | {"sun", "moon", "cloud", "dune", "sea", "mountains", "grass", "rock"}
    return "\n".join(l for l in lib.split("\n") if l.split(" ", 1)[0] in want)


# ------------------------------------------------------------------ the look
def asked_look(order: str) -> str:
    return next((n for n, (_, _, r) in LOOKS.items() if re.search(r, order, re.I)), "")


def choose(plan_looks, order, d, want="", see="") -> tuple:
    """-> (look, its colours' number, the learned style or None). want: a look or a learned style that the owner tapped. Never the one of the last films, unless he asks"""
    styles = {s["id"]: s for s in d.get("styles") or []}
    if want in styles:
        return styles[want]["base"], 0, styles[want]
    if want in LOOKS:
        return want, d.get("n", 0) % 5, None
    named = asked_look(order)
    last = [x.get("look") for x in d.get("drawn", [])[-12:] if x.get("look")]
    if named:
        return named, last.count(named) + d.get("n", 0) % 3, None
    said = [l for l in plan_looks if l in LOOKS] + [l for l in LOOKS if l not in plan_looks]
    liked = {l: sum(x.get("rate", 0) for x in d.get("drawn", []) if x.get("look") == l) for l in LOOKS}
    fresh = [l for l in said if l not in last[-4:] and liked[l] > -2] or said
    first = [l for l in fresh if l in plan_looks] or fresh
    # a style that he sent takes its turn, one film in three, while it is new; one that was learned from an open picture too, the one that suits the order best
    new = [s for s in styles.values() if s["id"] not in last and sum(x.get("rate", 0) for x in d.get("drawn", []) if x.get("look") == s["id"]) >= 0]
    his, open_ = [s for s in new if not s.get("from")], [s for s in new if s.get("from")]
    if his and d.get("n", 0) % 3 == 2:
        return his[-1]["base"], 0, his[-1]
    if open_ and (d.get("n", 0) % 3 == 1 or d.get("n", 0) % 3 == 2):
        s = max(open_, key=lambda s: (PS.fits(s, order + " " + see) + (s["base"] in plan_looks), s.get("at", 0)))
        return s["base"], 0, s
    return max(first[:3], key=lambda l: (liked[l], -first.index(l))), d.get("n", 0) % 5, None


def film_words(look, pal, style, p=None) -> str:
    more = f', ratio:"{p["ratio"]}"' if p else ""
    if style:
        post = "".join(f", {k}:{v}" for k, v in (style.get("post") or {}).items())
        return f'{{look:"{look}", cols:[{", ".join(chr(34) + c + chr(34) for c in style["cols"])}]' + (f", post:{{{post[2:]}}}" if post else "") + more + "}"
    return f'{{look:"{look}", pal:{pal}{more}}}'


def with_look(code: str, words: str) -> str:
    """the program's film() is the one that was decided, whatever it wrote"""
    m = re.search(r"\bfilm\s*\(\s*\{", code)
    if not m:
        return f"film({words});\n" + code
    i, deep = m.end() - 1, 0
    for j in range(i, len(code)):
        deep += (code[j] == "{") - (code[j] == "}")
        if not deep:
            break
    return code[:m.start()] + "film(" + words + code[j + 1:]


# ------------------------------------------------------------------ the shots of a program
def shots(code: str) -> tuple:
    """-> (what stands before the first shot, [the text of each shot])"""
    at = [m.start() for m in re.finditer(r"^[ \t]*shot\s*\(", code, re.M)]
    if not at:
        return code, []
    return code[:at[0]], [code[a:b].rstrip() + "\n" for a, b in zip(at, at[1:] + [len(code)])]


def joined(head, parts) -> str:
    return head.rstrip() + "\n" + "".join(parts)


def _list(v, n=3, most=170):
    return [re.sub(r"\s+", " ", str(x)).strip()[:most] for x in v if re.search(r"\w", str(x)) and not re.fullmatch(r"\W*(?:nothing|none|n/?a|no)\W*", str(x), re.I)][:n] if isinstance(v, list) else []


def moments(info, k, n=3) -> list:
    a, b = info["cuts"][k]
    a += min(.5, (b - a) * .15) if k else 0
    b -= min(.5, (b - a) * .15) if k < len(info["cuts"]) - 1 else 0
    return [a + (b - a) * u for u in ((.18, .5, .84) if n == 3 else (.55,))]


def faults(info, k, pics) -> list:
    """what the numbers and the names of the parts find wrong in one shot"""
    import numpy as np
    out, names = [], info["shots"][k]["n"]
    a = [np.asarray(p.convert("L").resize((54, 96)), np.float32) for p in pics]
    if len(a) > 1 and max(float(np.abs(x - y).mean()) for x, y in zip(a, a[1:])) < 1.1:
        out.append("almost nothing moves: give the subject keys on x with even:true, and the camera a move")
    if len([n for n in names if not n.startswith("«")]) < 4:
        out.append("too few things: a light in the sky, something far, a ground and something dark before the camera")
    if float(np.mean([x.std() for x in a])) < 9:
        out.append("the page is almost empty or has no contrast: a larger subject against a lighter sky")
    return out


def movement(code, d, P) -> float:
    """How alive a film is, 0 to 1, by numbers and not by taste: does it cut from one view to another, does the camera go somewhere (and not always the same way), does something move"""
    import numpy as np
    try:
        info = brush.stills(P.whole(code, d), times=[.1], scale=.15)[0]
        n = len(info.get("cuts") or []) or 1
        cams = re.findall(r"\bcam\s*:\s*[\"'](\w+)", code)[:n]
        t = [q for k in range(n) for q in (moments(info, k, 3)[:2] if info.get("cuts") else [info["d"] * .3, info["d"] * .5])]
        a = [np.asarray(p.convert("L").resize((54, 96)), np.float32) for p in brush.stills(P.whole(code, d), times=t, scale=.2, wall=90)[1]]
    except (brush.Bad, KeyError, IndexError):
        return 0.0
    life = [min(1.0, float(np.abs(x - y).mean()) / 4) for x, y in zip(a[::2], a[1::2])]
    return round(.3 * min(1, n / 3) + .25 * sum(c != "hold" for c in cams) / n + .15 * (min(1, len(set(cams)) / min(n, 3)) if n > 1 else 0) + .3 * float(np.mean(life)), 3)


# ------------------------------------------------------------------ the work
_KINDS = {**{k: "animal" for k in "camel donkey cow sheep goat gazelle dog cat fox wolf lion bear elephant rabbit mouse".split()}, **{k: "bird" for k in "gull falcon dove flamingo parrot crow birds seagull eagle".split()}, **{k: "fish" for k in "shark tuna goldfish".split()},
          "taxi": "car", "van": "car", "bus": "car", "truck": "car", "man": "person", "woman": "person", "city": "skyline", "waves": "sea", "ocean": "sea", "mountain": "mountains", "clouds": "cloud", "dunes": "dune", "cup": "coffee", "tent": "tent"}
AIRY = re.compile(r"particle|beam|dust|sand|smoke|fog|mist|\blight\b|\bray|glow|shadow|sky|spark|wind|haze|reflection|background", re.I)


def _kind(q) -> str:
    """«camel» or «animal (camel)» -> the part it is"""
    w = re.findall(r"\w+", q.lower())
    return _KINDS.get(w[0], w[0]) if w else ""


def plan(order, ask, wish, lib, n, words, beat=()) -> dict | None:
    """the director's plan, put in order; None when there is none. beat: the lengths and camera moves of a real film (painter_school.py)"""
    looks = "; ".join(f"{k} = {v[1]}" for k, v in LOOKS.items())
    a = ask([{"text": PLAN.format(order=order, wish=wish, n="ONE shot" if n == 1 else f"{n} shots, 11 to 14 seconds in all", looks=looks, moods=MOODS, cams=CAMS, cuts=CUTS, airs=AIRS, parts=short_library(lib),
                                  title="the words that the order asks for, in its language" if words else "") + (BEAT.format(l="; ".join(f"shot {i + 1}: {b['secs']} seconds" + (f", camera {b['cam']}" + (" strongly" if b["by"] > 1.2 else " gently" if b["by"] < .6 else "") if b["cam"] not in ("hold", "shake") else "") for i, b in enumerate(beat))) if beat else "")}], 1800, None)
    if not isinstance(a, dict) or not isinstance(a.get("shots"), list):
        return None
    s = []
    for x in a["shots"][:n]:
        if isinstance(x, dict) and x.get("what"):
            secs = x.get("secs") if isinstance(x.get("secs"), (int, float)) and not isinstance(x.get("secs"), bool) else 3.6
            pick = lambda k, l, other: next((w for w in re.findall(r"\w+", str(x.get(k) or "").lower()) if w in l), other)  # noqa: B023,E731
            s.append({"secs": round(max(2.4, min(5, secs)), 1), "kind": pick("kind", ("wide", "medium", "close", "low", "hero"), "medium"), "mood": pick("mood", re.findall(r"\b[a-z]+(?=\(|\s|$)", MOODS), "sunset"), "cam": pick("cam", re.findall(r"\b[a-z]+(?=\(|\s|$)", CAMS), "push"),
                      "cut": pick("cut", CUTS.split(), "fade"), "air": pick("air", AIRS.split(), "dust"), "what": re.sub(r"\s+", " ", str(x["what"]))[:400], "parts": list(dict.fromkeys(_kind(q) for q in x.get("parts") or [] if isinstance(q, str)))[:9]})
    if not s:
        return None
    for x, b in zip(s, beat):                                                  # its rhythm is the film's that it learned from; what the director shows stays his
        x["secs"] = b["secs"]
        if b["cam"] == "shake":                                                # a hand that holds the camera belongs to what is near and fast, never to a calm wide view
            if x["kind"] == "close":
                x["cam"], x["by"] = "shake", min(1.0, b["by"])
        elif b["cam"] != "hold":
            x["by"] = b["by"]
            if x["cam"] in ("hold", "push", "pull"):
                x["cam"] = b["cam"]
    if beat and sum(x["secs"] for x in s) < 8:                                 # a film, not a flash
        k = 8 / sum(x["secs"] for x in s)
        for x in s:
            x["secs"] = round(min(5, x["secs"] * k), 1)
    new = [{"name": re.sub(r"\W+", "_", str(x.get("name"))).strip("_").lower()[:24], "what": re.sub(r"\s+", " ", str(x.get("what")))[:300]} for x in a.get("new") or [] if isinstance(x, dict) and x.get("name") and x.get("what") and not AIRY.search(str(x["name"]))][:2] if isinstance(a.get("new"), list) else []
    return {"see": re.sub(r"\s+", " ", str(a.get("see") or order))[:200], "looks": [str(x).split("=")[0].strip().lower() for x in a.get("looks") or [] if isinstance(x, str)], "title": re.sub(r"\s+", " ", str(a.get("title") or ""))[:60] if words else "", "shots": s, "new": new}


def one_thing(x, ask, P, on, tries=2) -> str:
    """a thing that the library lacks, drawn by itself until it is that thing -> its part(...), or nothing"""
    best, wrong, jpg, last = ("", -1.0), "", None, ""
    base = OWN.format(name=x["name"], what=x["what"])
    for k in range(tries):
        on(f"يرسم حاجة جديدة: {x['name']}" if not k else f"يصلّح فيها: {x['name']}", None)
        a = ask([{"text": base + (REDRAW.format(code=last[:7000], wrong=wrong) if last else "")}] + ([P._img(jpg)] if jpg else []), 6000, lambda t: {"code": m[0]} if (m := re.findall(r"```(?:js|javascript)?\s*\n(.*?)(?:```|\Z)", t, re.S) or re.findall(r"(part\s*\(.*)", t, re.S)) else None)
        if not a:
            break
        cut = P.cut_parts(a["code"])
        if not cut:
            continue
        last = re.sub(r"(part\s*\(\s*)([\"'`])[^\"'`]+\2", lambda m: f'{m[1]}"{x["name"]}"', cut[-1][3], count=1)
        try:
            _, p = brush.stills(f'{last}\nfilm({{look:"cinema",ratio:"1:1"}});shot({{d:3,mood:"studio",cam:"hold",air:"none"}});put("{x["name"]}",{{x:.5,y:.5,w:.84}});', n=2, scale=.4)
            _, q = brush.stills('film({look:"cinema",ratio:"1:1"});shot({d:3,mood:"studio",cam:"hold",air:"none"});say(".",{a:0});', n=2, scale=.4)
        except brush.Bad as e:
            wrong, jpg = f"- it doesn't run: {e}", None
            continue
        import numpy as np
        there = float((np.abs(np.asarray(p[0], np.int16) - np.asarray(q[0], np.int16)).max(-1) > 16).mean())
        jpg = P.picture(p, 520)
        on(f"يتفرّج فيها: {x['name']}", jpg)
        c = ask([P._img(jpg), {"text": CRITIC_OWN.format(what=x["what"])}], 600, None) or {}
        mark = P._num(c.get("clean")) / 10 - (.5 if there < .06 else 0)
        if mark > best[1]:
            best = (last, mark)
        if mark >= .75:
            break
        wrong = "\n".join("- " + w for w in _list(c.get("wrong")) or ["too plain: more forms, more light and shade"]) + ("\n- it is much too small on its canvas: fill it" if there < .12 else "")
    return best[0] if best[1] >= .35 else ""


def make(order, ask, P, wish="", d=None, p=None, on=lambda t, j=None: None, tries=2, want="", n=None) -> dict | None:
    """An order -> a film: {code, see, jpg, mark, wrong, n, runs, look}. None when no plan came: painter.py then draws as before. P: painter.py"""
    d = d if d is not None else P.load()
    lib = P.library() + "".join(f"\n{q['name']} ({q['w']}x{q['h']}): {q['en']}" for q in P.book(order, d)["parts"])
    words = bool(P.WORDS.search(order + wish))
    n = 1 if p else n or 3
    on("يخطّط في المشاهد", None)
    beat = PS.rhythm(d, n) if not p else []
    pl = plan(order, ask, wish, lib, n, words, beat)
    if not pl:
        return None
    look, pal, style = choose(pl["looks"], order + " " + wish, d, want, pl["see"])
    film = film_words(look, pal, style, p)
    if p:
        pl["shots"][0]["secs"] = p["secs"]
    own, names = "", {l.split(" ", 1)[0] for l in lib.split("\n")}
    for x in pl["new"] if tries > 1 else []:
        if x["name"] in names or x["name"] in P._SAME or not x["name"] or _kind(x["name"].replace("_", " ")) in names:
            continue
        c = one_thing(x, ask, P, on)
        if c:
            own += c + "\n"
            w, h = P.cut_parts(c)[0][1:3]
            lib += f"\n{x['name']} ({w}x{h}): {x['what'][:160]} (you drew it for this film)"
            names.add(x["name"])
            for s in pl["shots"]:
                if x["name"] in s["what"].lower().replace(" ", "_") or x is pl["new"][0]:
                    s["parts"].append(x["name"])
    chosen = {q for s in pl["shots"] for q in s["parts"]} & names
    like = P.book(order, d)["like"]
    more = f"A film of yours that the owner liked, for «{like[0]['order'][:120]}»:\n```js\n{like[0]['code'][:3000]}\n```" if like and like[0].get("look") else ""
    rules = "".join("\n- " + r["rule"] for r in (d.get("rules") or [])[-4:])
    head = SHOOT.replace("{calls}", CALLS).replace("{lib}", details(lib, chosen)).replace("{more}", more + (f"\nWhat you learned from your mistakes:{rules}" if rules else "") + (f"\nThe style that the owner showed: lines: {style.get('line', '')}; light: {style.get('light', '')}; the page: {style.get('layout', '')}." if style else ""))
    tell = lambda i, s: f'shot {i + 1}: {s["kind"]}, {s["secs"]} seconds, mood "{s["mood"]}", cam "{s["cam"]}"' + (f', by {s["by"]}' if s.get("by") else "") + (f', tr "{s["cut"]}"' if i else "") + f', air "{s["air"]}". {s["what"]} Parts: {", ".join(q for q in s["parts"] if q in names)}'  # noqa: E731
    say_ = f'The words «{pl["title"]}» come with say() in one shot, where the page is calm, the only words of the film.' if pl["title"] else "No say(): nobody asked for words."
    body = FILM.replace("{head}", head).replace("{order}", order).replace("{wish}", wish).replace("{plan}", "\n".join(tell(i, s) for i, s in enumerate(pl["shots"]))).replace("{see}", pl["see"]).replace("{film}", film).replace("{words}", say_).replace("{own}", f"These parts exist already, put them like the others and don't write them: {', '.join(m[0] for m in P.cut_parts(own))}. " if own else "")
    code, info, why = "", None, ""
    for k in range(3):
        on("يصوّر المشاهد" if not k else "يصلّح في الكود", None)
        a = ask([{"text": body + (f"\nYour last program didn't run: {why}" if why else "")}], 6000, P.program)
        if not a:
            break
        if a.get("no"):
            raise P.No()
        c = clean(a["code"], P, film, own, pl, words)
        try:
            info = brush.stills(P.whole(c, d), times=[.1], scale=.2)[0]
        except brush.Bad as e:
            why = str(e)
            continue
        if info.get("look") and info["shots"]:
            code = c
            break
        why = "it needs film({...}) and then shot({...}) with its put(...) lines"
    if not code:
        return None
    marks, wrongs, seen, top = {}, {}, {}, shots(code)
    m = len(top[1])

    def view(k, c):
        """one shot at three moments, its mark and what is wrong"""
        i, pics = brush.stills(P.whole(c, d), times=moments(brush.stills(P.whole(c, d), times=[.1], scale=.15)[0], k), scale=.4, wall=90)
        jpg = P.picture(pics, 620)
        on(f"يتفرّج في المشهد {k + 1}", jpg)
        s = pl["shots"][min(k, len(pl["shots"]) - 1)]
        c = ask([P._img(jpg), {"text": CRITIC.format(order=order, what=s["what"], look=(LOOKS[look][1].split(":")[0] if look in LOOKS else look) + (", its colours " + " ".join(style["cols"]) if style else ""))}], 700, None) or {}
        f = faults(i, k, pics)
        miss = _list(c.get("missing"))
        return max(0.0, P._num(c.get("clean")) / 10 - .12 * len(miss) - .12 * len(f)), f + [f"nobody can recognise: {x}" for x in miss] + _list(c.get("wrong")), jpg

    def again(k, wrong, jpg):
        """the same shot once more; it stays only when it is better"""
        nonlocal top
        on(f"يصلّح المشهد {k + 1}", None)
        s = pl["shots"][min(k, len(pl["shots"]) - 1)]
        a = ask([{"text": FIX.format(head="{head}", order=order, wish=wish, k=k + 1, n=m, plan=tell(k, s).split(". ", 1)[-1][:400], code=top[1][k][:4000], wrong="\n".join("- " + w for w in wrong[:5])).replace("{head}", head)}, P._img(jpg)], 3500, P.program)
        if not a or a.get("no"):
            return False
        c = a["code"] if words else P.no_words(a["code"])
        c, _ = P.shelf_first(c)
        new = shots(c)[1]
        if not new:
            return False
        try:
            t = (top[0], top[1][:k] + [new[0]] + top[1][k + 1:])
            v = view(k, joined(*t))
        except (brush.Bad, IndexError):
            return False
        won = v[0] > marks[k] + .04 or v[0] >= marks[k] - .13 and P.better(order, jpg, v[2], ask) > 0        # the marks are coarse: near ones are put side by side
        if won:
            top, marks[k], wrongs[k], seen[k] = t, *v
            return True
        return False
    for k in range(m):
        try:
            marks[k], wrongs[k], seen[k] = view(k, joined(*top))
        except brush.Bad as e:
            marks[k], wrongs[k], seen[k] = 0.0, [f"it doesn't run: {e}"], b""
    for _ in range(tries - 1):
        for k in range(m):
            if marks[k] < .78 and seen[k]:
                again(k, wrongs[k] or ["it is plain: more depth, something before the camera, a stronger light"], seen[k])
    code = joined(*top)
    info, pics = brush.stills(P.whole(code, d), times=[.1], scale=.15)
    pics = brush.stills(P.whole(code, d), times=[moments(info, k, 1)[0] for k in range(m)] if m > 2 else [t for k in range(m) for t in moments(info, k)][:: 2 if m == 2 else 1], scale=.5, wall=120)[1]
    jpg = P.picture(pics)
    if m > 2 and tries > 1:                                                    # the whole film, side by side
        on("يتفرّج في الفيلم الكل", jpg)
        c = ask([P._img(jpg), {"text": WHOLE.format(n=m, order=order)}], 500, None) or {}
        k = c.get("weakest")
        if isinstance(k, int) and 1 <= k <= m and seen.get(k - 1) and marks[k - 1] < .86 and again(k - 1, _list(c.get("why")) + wrongs[k - 1], seen[k - 1]):
            code = joined(*top)
            info = brush.stills(P.whole(code, d), times=[.1], scale=.15)[0]
            jpg = P.picture(brush.stills(P.whole(code, d), times=[moments(info, q, 1)[0] for q in range(m)], scale=.5, wall=120)[1])
    return {"code": code, "see": pl["see"], "jpg": jpg, "mark": round(sum(marks.values()) / max(1, m), 3), "wrong": [w for k in sorted(marks, key=lambda k: marks[k]) for w in wrongs[k]][:3], "missing": [], "n": 1, "runs": True, "plain": None, "look": style["id"] if style else look, "film": beat[0]["of"] if beat else ""}


def clean(code, P, film, own, pl, words) -> str:
    """the program as it has to be: its film() is the decided one, the library's things are not drawn again, no words that nobody asked for, the shots as long as planned"""
    c = code if words else P.no_words(code)
    c, _ = P.shelf_first(c)
    for name, *_, text in P.cut_parts(own):                                     # it wrote again what it had drawn: the one that was looked at stays
        for q in P.cut_parts(c):
            if q[0] == name:
                c = c.replace(q[3].rstrip(";"), "", 1)
    c = re.sub(r"^[ \t]*;[ \t]*$", "", c, flags=re.M)
    c = with_look(c, film)
    see = re.search(r"//\s*see\s*:.*", c)
    if own:
        i = re.search(r"\bfilm\s*\(", c).start()
        c = c[:i] + own + c[i:]
    return c if see else f"// see: {pl['see']}\n" + c


# ------------------------------------------------------------------ a look learned from a picture
def colours(im, n=6) -> list:
    """the few colours that a picture lives on, dark to light. Counted, not guessed"""
    import numpy as np
    a = np.asarray(im.convert("RGB").resize((96, 96)), np.float32).reshape(-1, 3)
    l = a @ np.array([.3, .59, .11], np.float32)
    c = a[np.argsort(l)][np.linspace(0, len(a) - 1, n * 2 + 1).astype(int)[1::2]].copy()
    w = np.array([.6, 1.0, .5], np.float32)
    for _ in range(14):
        k = (((a[:, None] - c[None]) * w) ** 2).sum(-1).argmin(1)
        for j in range(n):
            if (k == j).any():
                c[j] = a[k == j].mean(0)
    sat = c.max(1, keepdims=True) - c.min(1, keepdims=True)
    m = c.mean(1, keepdims=True)
    c = np.clip(m + (c - m) * np.where(sat > 24, 1.12, 1), 0, 255)              # a mean is always a little greyer than what the eye saw
    c = c[np.argsort(c @ np.array([.3, .59, .11], np.float32))]
    return ["#" + "".join(f"{int(v):02x}" for v in x) for x in c]


def grain(im) -> float:
    """how rough its surface is: 0 smooth, 1 like sand"""
    import numpy as np
    a = np.asarray(im.convert("L").resize((512, max(64, round(512 * im.height / im.width)))), np.float32)
    d = np.abs(a[1:-1, 1:-1] * 4 - a[:-2, 1:-1] - a[2:, 1:-1] - a[1:-1, :-2] - a[1:-1, 2:])
    return float(min(1.0, np.median(d) / 26))


def learn_look(jpg: bytes, ask, d) -> dict:
    """The owner's picture -> a style: {id, name, base, cols, post, line, light, layout, mood}. The picture isn't kept. ValueError: not a picture; RuntimeError: nobody could look at it"""
    from PIL import Image
    import time
    if len(jpg) > 6_000_000:
        raise ValueError("too big")
    try:
        im = Image.open(io.BytesIO(jpg), formats=("JPEG", "PNG", "WEBP"))
        if im.width * im.height > 40_000_000:
            raise ValueError("too big")
        im = im.convert("RGB")
    except (OSError, SyntaxError) as e:
        raise ValueError("not a picture") from e
    im.thumbnail((900, 900))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=85)
    a = ask([{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}}, {"text": EYE.format(bases="; ".join(f"{k} = {v[1].split(':')[0]}" for k, v in LOOKS.items()))}], 500, None)
    if not isinstance(a, dict):
        raise RuntimeError("no answer")
    base = next((w for w in re.findall(r"\w+", str(a.get("base") or "").lower()) if w in LOOKS), "poster")
    c, g = colours(im), grain(im)
    if base in ("riso", "ink", "chalk", "neon"):                                # these take their colours by name: paper, dark, accent
        by = sorted(c, key=lambda x: -(max(int(x[i:i + 2], 16) for i in (1, 3, 5)) - min(int(x[i:i + 2], 16) for i in (1, 3, 5))))
        c = {"riso": [c[-1], c[0], by[0]], "ink": [c[-1], c[0], by[0]], "chalk": [c[0], c[-1], by[0]], "neon": [by[0], by[1], by[2], c[0]]}[base]
    elif base == "cinema":
        c = [c[0], c[-2]]
    text = lambda k, n: re.sub(r"[^\w\s,\-؀-ۿ]", " ", re.sub(r"\s+", " ", str(a.get(k) or ""))).strip()[:n]  # noqa: E731
    i = 1 + max([int(s["id"][1:]) for s in d.get("styles") or [] if re.fullmatch(r"s\d+", s["id"])] + [0])
    return {"id": f"s{i}", "name": text("name", 30) or f"ستيل {i}", "base": base, "cols": c, "post": {"grain": round(3 + 14 * g, 1)}, "line": text("line", 80), "light": text("light", 80), "layout": text("layout", 120), "mood": text("mood", 12), "at": int(time.time())}
