"""🏋️ 6.5 The training ground: the agent practises alone when nobody needs the server, is measured, and keeps only what makes it better.

Two classes, by turns:
  · understanding (gym_drills.py): orders in Tunisian over a small made-up project, with a rule in code that says if the answer is right.
    An order that is done wrong twice gets a lesson: one short rule and the right answer. The lesson stays only if the order is then right,
    the exam's wording of it (which no lesson ever sees) is right too, and orders that were right before still are.
    What the owner corrected in the app («غالط») is practised too: what was said must give the same as what was meant.
  · drawing (gym_draw.py): a thing that moves, made of plain shapes. Code measures it, and somebody who isn't told what it is looks at it and says
    what it shows. Sound, recognised and better than the one before: it stays, the app has it in «موشن» and the agent uses it. The best ones are shown
    to the agent when it draws the next thing. The owner can ask for a thing.
Who practises: Gemma first (a free share of its own that nobody else needs); Gemini only with what is left at the end of its day, or when the owner
taps «درّبو توّا», and then not much. Before and after are always asked of the same one. An order from the app stops the lesson at once.
Everything is in one file of the agent's database (global/gym.json), so it is still there after the server starts again."""
import base64
import copy
import json
import random
import re
import threading
import time
from pathlib import Path

import gym_draw as D
from gym_drills import DRILLS, ROOM, SKILLS

DAY = {"Gemma": 260, "Gemini": 40}                       # questions a day at most
HAND = 45                                               # questions of Gemini that the owner's own taps may add
MOST_RULES, MOST_DRAWN = 40, 60
S = {"now": None, "stop": lambda: False, "pace": 5.0, "last": 0.0}
_L, _class = threading.RLock(), threading.Lock()
_D = {"d": None, "first": None}

# what it learns to draw: (name, English, how it moves, what somebody who sees it may call it, other words for it in an order)
THINGS = [
    ("صاروخ", "a rocket with a window, wings and fire", "it goes up and down a little, the fire beats, smoke under it", "rocket,spaceship,space shuttle,missile", "روكات"),
    ("كرهبة", "a car seen from the side", "it drives in place: the wheels turn, the body goes up and down a little", "car,automobile,taxi,vehicle,van", "سيارة طاكسي طوموبيل"),
    ("طيارة", "an airplane seen from the side", "it flies slowly from one side to the other, a little up and down", "plane,airplane,aeroplane,jet,aircraft", "طائرة افيون"),
    ("عصفور", "a bird seen from the side", "it flies in place: the wing beats up and down", "bird,duck,chick,parrot", "طير حمامة"),
    ("حوتة", "a fish seen from the side", "it swims in place, the tail moves left and right, bubbles go up", "fish,goldfish", "سمكة حوت"),
    ("قطوس", "the face of a cat, with ears, eyes and whiskers", "it blinks and the ears move a little", "cat,kitten,kitty", "قطة قط"),
    ("شمس", "a sun with rays", "the rays turn slowly, the disc beats", "sun,sunshine", "شميسة"),
    ("شجرة", "a tree with a trunk and round leaves", "the leaves swing in the wind", "tree", "زيتونة شجر"),
    ("نخلة", "a palm tree on the sand", "the leaves swing in the wind", "palm,palm tree,tree,island", "نخل"),
    ("دار", "a house with a roof, a door, windows and a chimney", "smoke comes out of the chimney, a window lights up", "house,home,cottage,building", "بيت منزل فيلا"),
    ("نوارة", "a flower with petals, a stem and leaves", "it grows and swings", "flower,daisy,sunflower,rose", "وردة زهرة ورد"),
    ("فراشة", "a butterfly", "the wings beat", "butterfly,moth", "فراش"),
    ("منقالة", "a round clock with a frame, marks and two hands", "the hands turn", "clock,watch,timer", "ساعة"),
    ("قهوة", "a cup of coffee on a saucer", "steam goes up", "coffee,cup,mug,tea,hot drink", "فنجان كابوسان"),
    ("كيكة", "a birthday cake with candles", "the flames of the candles move", "cake,birthday,birthday cake", "قاطو تورتة"),
    ("كادو", "a gift box with a ribbon", "it shakes, then the lid goes up a little", "gift,present,gift box", "هدية هديّة"),
    ("تليفون", "a mobile phone with a screen and a small notification", "it vibrates, the notification pops up", "phone,smartphone,mobile,cell phone,mobile phone", "بورطابل هاتف جوال"),
    ("كاميرا", "a photo camera with a lens", "the flash lights up, the lens turns", "camera,photo camera", "اباراي"),
    ("كورة", "a football in a goal or on the grass", "it bounces up and down", "football,soccer,ball,soccer ball,goal", "بالون فوتبول"),
    ("كاس", "a golden trophy cup with two handles and a foot", "a star shines above it, it beats", "trophy,cup,award,prize,winner", "تروفي"),
    ("فلوس", "gold coins one on the other", "coins fall on the pile one after the other", "coin,money,coins,gold,cash", "دينار دينارات"),
    ("ساشي", "a shopping bag with handles", "it swings, a small heart pops out", "bag,shopping bag,shopping,purse", "شكارة"),
    ("لمبة", "a light bulb", "it lights up, rays come around it", "bulb,light bulb,lamp,idea,light", "امبولة"),
    ("كتاب", "an open book", "a page turns", "book,notebook", "كراسة"),
    ("بالونة", "three balloons on strings", "they float up and down", "balloon,balloons", "بالونات"),
    ("مطرية", "an open umbrella with rain drops", "the drops fall, the umbrella swings", "umbrella,rain", "شمسية"),
    ("روبو", "the head and the body of a friendly robot", "the arms move, the eyes blink", "robot,android", "روبوت"),
    ("ترينو", "a train engine seen from the side", "the wheels turn, smoke comes out", "train,locomotive,engine", "قطار مترو"),
    ("بسكلات", "a bicycle seen from the side", "the wheels turn", "bicycle,bike", "دراجة بيسكلات"),
    ("فلوكة", "a sailing boat on the sea", "it rocks on the waves", "boat,sailboat,ship,sailing boat,sail", "مركب باخرة بابور"),
    ("قلاص", "an ice cream cone with two scoops", "it swings a little, a drop falls", "ice cream,ice cream cone,cone,gelato", "آيسكريم"),
    ("بيتزا", "a slice of pizza", "the cheese drips, steam goes up", "pizza,slice,pizza slice", "بيزا"),
    ("تاج", "a golden crown with jewels", "it shines, small stars pop up", "crown", "كورونة"),
    ("مفتاح", "a key and a lock", "the key turns", "key,lock,padlock", "قفل"),
    ("قلم", "a pencil that draws a line", "it writes a line from one side to the other", "pencil,pen,crayon", "ستيلو"),
    ("قيثارة", "a guitar", "it swings, notes go up", "guitar,ukulele,violin", "قيتارة"),
    ("ميكرو", "a microphone on a stand", "waves of sound come out of it", "microphone,mic", "ميكروفون"),
    ("شبكة", "a rising bar chart with an arrow", "the bars grow one after the other, the arrow goes up", "chart,graph,bar chart,growth,bars", "منحنى"),
    ("سيبة", "a target with an arrow in the middle", "the arrow arrives and the target shakes", "target,dart,bullseye,archery", "تارقت"),
    ("جرس", "a notification bell", "it rings left and right, a red dot pops up", "bell,notification", "ناقوس"),
    ("شنطة", "a travel suitcase with wheels and a tag", "it rolls a little and stops", "suitcase,luggage,bag,briefcase,travel", "فاليجة"),
]

ASK = """You are a motion designer who draws with plain shapes only. Draw: {what}. Its movement: {how}.
The page is a square: x and y go from 0 to 1 (0.5, 0.5 is the middle, y grows downwards), w and h are in the same unit. It lasts 5 seconds.
Answer JSON {{"layers":[6 to 20 shapes, the first one is the furthest back]}}; a shape = {{"k":"rect|circle|ring|line|tri|star|heart","x":its centre,"y":its centre,"w":,"h":,"c":"#rrggbb","c2":"#rrggbb" (optional, shades into it),
"r":0-0.5 (rect: round corners),"rot":degrees,"a":0-1,"line":0.005-0.04 (outline only),"t":when it comes (0 to 0.8 s),"in":"pop|up|down|left|right|fade|draw|spin|none","loop":"spin|float|pulse|swing|none",
"keys":[{{"t":seconds from the start,"x":,"y":,"s":scale,"rot":degrees,"a":}}]}} (keys move that shape through these moments; tri points up, turn it with rot; line is flat, w long).
What makes it good:
1. Think first of the 3 or 4 big forms by which everybody recognises it from far, in their right proportions. Then the details that tell what it is (windows, eyes, handle).
2. It fills 60 to 80% of the page, in the middle. The parts overlap a little, none hangs in the air. What is in front comes later in the list.
3. Everything is in before 1 second.
4. It moves all the time from second 1 to second 5. Parts that belong together have keys with the same times and move by the same distance, so it stays whole. Loops (spin, swing, pulse, float) need no keys; a wheel needs a spoke (line) to show that it turns.
5. 3 to 5 colours, with a darker one for the shadow side and a lighter one for the light. The background is a middle blue-grey. No words and no emoji.{like}{again}"""
LOOK = """These are three moments of one short animation made of plain shapes. You are not told what it is meant to be. Look at it like somebody who scrolls past it.
Answer JSON {"is":"the one thing it shows, 1 to 3 plain English words","or":"your second guess","clean":0 to 10 (10 = a professional icon: right proportions, parts in their place, nice colours; 5 = one sees what it is, but it is clumsy; 0 = a heap of shapes),
"wrong":"what is wrong with the forms, at most 20 words, with the place"}"""
WANT = """Somebody asks a drawing app (plain shapes, moving) for: «{text}» (Tunisian Arabic, French or English).
Answer JSON {{"ok": true if it is one thing, animal, plant, object, food, vehicle, building or symbol that can be drawn from plain shapes; false for a real person, anything sexual, hateful or cruel, a brand's logo, or no thing at all,
"name":"its name, 1 or 2 words in Tunisian Arabic letters","what":"what it is and its main parts, at most 14 English words","how":"its movement, at most 14 English words: what they asked, else what fits","same":["1 to 5 plain English words that a person who sees it could call it"]}}"""
TEACH = """

A strict teacher looked at your answer to this very order: {wrong}
It is wrong. What is right: {right}.
Answer the same JSON again, right this time, and add "rule": "one general rule for every order of this kind, whatever the project: plain English, at most 28 words, no ids, no names or numbers of this project"."""


class Away(Exception):
    """Somebody needs the server, or the one who practises has nothing left: the lesson stops, nothing is learned from half of it."""


# ------------------------------------------------------------------ what is kept
def _file() -> Path:
    import lipsync_agent
    return Path(lipsync_agent.memory().folder) / "global" / "gym.json"


def load() -> dict:
    with _L:
        if _D["d"] is None:
            try:
                d = json.loads(_file().read_text(encoding="utf-8"))
                d = d if isinstance(d, dict) else {}
            except Exception:  # noqa: BLE001
                d = {}
            _D["d"] = {"rules": [], "marks": {}, "drawn": [], "tries": {}, "want": [], "log": [], "days": [], "day": "", "asked": {}, "turn": 0, "drop": [], "stamp": 0, **d}
        return _D["d"]


def save(push=False, note="training"):
    with _L:
        p, d = _file(), load()
        p.parent.mkdir(parents=True, exist_ok=True)
        t = p.with_suffix(".new")
        t.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        t.replace(p)
    if push:
        try:
            import lipsync_agent
            lipsync_agent.db_push([], note)
        except Exception:  # noqa: BLE001
            pass


def first() -> list:
    """the drawings that come with the app (server/drawings.json)"""
    if _D["first"] is None:
        try:
            _D["first"] = [{**x, "layers": D.tidy(x["layers"], start=False)} for x in json.loads((Path(__file__).parent / "drawings.json").read_text(encoding="utf-8"))]
        except Exception:  # noqa: BLE001
            _D["first"] = []
    return _D["first"]


def drawn() -> list:
    """every drawing it knows, its own ones first: a better one of its own takes the place of the one that came with the app"""
    d = load()
    mine = [x for x in d["drawn"]]
    return mine + [x for x in first() if x["name"] not in {y["name"] for y in mine} and x["name"] not in d["drop"]]


def flat(t) -> str:
    t = re.sub(r"[\u064B-\u0652\u0640]", "", str(t or "").lower())
    for a, b in (("[أإآٱ]", "ا"), ("ى", "ي"), ("ة", "ه"), ("[ؤ]", "و"), ("[ئ]", "ي"), ("ڨ", "ق"), (r"[^\w%]+", " ")):
        t = re.sub(a, b, t)
    return t.strip()


def bag(t) -> set:
    return {re.sub(r"^(?:و?ال|لل|بال)(?=\w{3})", "", w) for w in flat(t).split() if len(w) > 1}


# ------------------------------------------------------------------ what it gives to the agent
def told(text: str, owner: bool, rules=None) -> str:
    """the lessons nearest to this order, for the agent's question"""
    try:
        l = rules if rules is not None else [r for r in load()["rules"] if owner or not r.get("mine")]
    except Exception:  # noqa: BLE001
        return ""
    w = bag(text)
    near = lambda r: len(w & bag(r["said"])) / max(1, len(bag(r["said"])))  # noqa: E731
    res = []
    for r in sorted(l, key=lambda r: (-near(r), -r.get("at", 0)))[:9]:
        ops = json.dumps(r.get("ops") or [], ensure_ascii=False)
        res.append(f"{r['rule']} E.g. «{r['said']}»" + (f" was rightly {ops}" if 2 < len(ops) < 260 else ""))
    return ("\nWhat you learned in your training, each one tested (the ids are of another project): " + " | ".join(res)) if res else ""


def by_heart() -> str:
    """the names of the drawings, for the list of edits (studio.ops_for)"""
    try:
        n = [x["name"] for x in drawn()]
    except Exception:  # noqa: BLE001
        return ""
    return ('\n| {"op":"motion","kind":"free","name":one of these: ' + ", ".join(n[:70]) + ', "t":s,"d":s,"x":0-1,"y":0-1 (its centre),"s":0.4-1.5 (its size)} with no layers: a moving drawing that you know by heart and draw well. When one of these things is asked for as a drawing, '
            "an animation or a motion, use it like this, never draw it again from shapes") if n else ""


def known(name: str):
    """the layers of a drawing it knows, by its name"""
    q = flat(name)
    try:
        return next(({"name": x["name"], "layers": x["layers"]} for x in drawn() if flat(x["name"]) == q or q in {flat(w) for w in x.get("words") or []}), None) if q else None
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ who practises
def who(hand=False):
    import crew
    import gem
    import lipsync_agent as AG
    d = _today()
    if d["asked"].get("Gemma", 0) < DAY["Gemma"] and crew.gemma_models(AG.GEMINI_API, AG.GEMINI_KEY):
        return "Gemma"
    late = gem.midnight() - time.time() < 5 * 3600
    if d["asked"].get("Gemini", 0) < (DAY["Gemini"] if late else 0) + (HAND if hand else 0) and not gem.used_up(AG.GEMINI_KEY):
        return "Gemini"
    return None


def _today() -> dict:
    d, t = load(), time.strftime("%Y-%m-%d", time.gmtime())
    if d["day"] != t:
        if d["day"]:
            d["days"] = ([x for x in d["days"] if x["day"] != d["day"]] + [{"day": d["day"], "exam": exam()[0], "drawn": len(d["drawn"]), "rules": len(d["rules"]), "level": level()}])[-60:]
        d.update(day=t, asked={})
    return d


def ask(parts, name, n=3500) -> dict:
    """one question, not too fast: the free share of a minute is small"""
    import crew
    import gem
    import lipsync_agent as AG
    d = _today()
    for turn in range(3):
        until = max(S["last"] + S["pace"], crew.S["off"] if name == "Gemma" else 0)
        while time.time() < until:
            if S["stop"]():
                raise Away("somebody needs the server")
            time.sleep(min(.5, max(.02, until - time.time())))
        if S["stop"]():
            raise Away("somebody needs the server")
        S["last"] = time.time()
        d["asked"][name] = d["asked"].get(name, 0) + 1
        try:
            a = crew._gemma(parts, n, 90) if name == "Gemma" else gem.ask(parts, n, temp=.2, light=True, quick=True, wait=45, k=AG.GEMINI_KEY)
        except gem.Out:
            raise Away("the free share is used up")
        except Exception:  # noqa: BLE001  no answer, or no JSON in it
            a = None
        if isinstance(a, dict):
            S["pace"] = max(4.0, S["pace"] * .95)
            return a
        if name == "Gemma" and crew.S["off"] > time.time():                  # too fast for the free share: slower from now on
            S["pace"] = min(40.0, S["pace"] * 1.7)
        elif turn:
            return {}                                                       # twice nothing that can be read: a wrong answer
    raise Away("no answer")


# ------------------------------------------------------------------ the class of understanding
def mine() -> list:
    import helper
    return [x for x in helper.lessons() if x.get("said") and x.get("meant") and flat(x["said"]) != flat(x["meant"])][:25]


def solve(text, name, rules, extra=None, owner=False, teach="") -> tuple:
    """the agent's own way of answering (helper.answer), over the made-up project -> (what the app would do, the answer as it came)"""
    import helper
    box = {}

    def g(parts, n):
        box["d"] = ask(parts[:-1] + [{"text": parts[-1]["text"] + teach}], name)
        return box["d"] or None, name, 0
    st = {**copy.deepcopy(ROOM), **copy.deepcopy(extra or {})}
    try:
        r = helper.answer(g, "studio", text, st, [], b"", owner, book=told(text, owner, rules))
    except RuntimeError:
        r = {"say": "", "ops": []}
    return r, box.get("d") or {}


def right(drill, r) -> bool:
    try:
        return bool(drill[6](r))
    except Exception:  # noqa: BLE001
        return False


def _ops(r):
    return [{k: v for k, v in o.items() if k != "why"} for o in r["ops"]]


def exam() -> tuple:
    """(how much of the exam is right, 0 to 1; how many of its questions were asked; how many there are)"""
    m = load()["marks"]
    l = [m[x[0]] for x in DRILLS if x[0] in m]
    return (round(sum(x["e"] for x in l) / len(l), 3) if l else 0.0), len(l), len(DRILLS)


def by_skill() -> list:
    m, res = load()["marks"], []
    for k, n in SKILLS.items():
        l = [m[x[0]]["e"] for x in DRILLS if x[1] == k and x[0] in m]
        res.append({"k": k, "n": n, "ok": sum(l), "of": len(l), "all": sum(1 for x in DRILLS if x[1] == k)})
    return res


def _mark(i, p, e, name):
    d = load()
    o = d["marks"].get(i) or {"n": 0, "less": 0}
    d["marks"][i] = {**o, "p": int(p), "e": int(e), "n": o["n"] + 1, "by": name, "at": int(time.time())}


def _twice(f):
    """an answer isn't the same every time: wrong counts when it is wrong twice"""
    return f() or f()


def understanding(name, drill=None) -> str:
    """One order: asked, marked, and taught when it is wrong. -> what is said about it (Tunisian), "" when there is nothing to say"""
    d, m = load(), load()["marks"]
    if drill is None:
        old = [x for x in DRILLS if x[0] in m]
        bad = [x for x in old if not (m[x[0]]["p"] and m[x[0]]["e"]) and m[x[0]].get("less", 0) < 4 and time.time() - m[x[0]].get("taught", 0) > 5 * 3600]
        new = [x for x in DRILLS if x[0] not in m]
        turn = d["turn"] % 3
        drill = (bad[0] if bad and turn == 0 else None) or (random.choice(new) if new else None) or (min(bad, key=lambda x: m[x[0]].get("less", 0)) if bad else None) or min(old, key=lambda x: m[x[0]]["at"])
    i, skill, say, quiz, good, tn = drill[:6]
    extra = drill[7] if len(drill) > 7 else None
    now(f"تمرين «{say}»")
    rules = [r for r in d["rules"] if not r.get("mine")]
    first_try = {}

    def practise():
        first_try["r"] = solve(say, name, rules, extra)[0]
        return right(drill, first_try["r"])
    p = _twice(practise)
    e = _twice(lambda: right(drill, solve(quiz, name, rules, extra)[0]))
    _mark(i, p, e, name)
    if p and e:
        save()
        return ""
    now(f"غلط في «{say}»، نعلّموه")
    was = first_try["r"]
    r, raw = (was, {}) if p else solve(say, name, rules, extra, teach=TEACH.format(wrong=json.dumps({"ops": _ops(was), "say": was["say"]}, ensure_ascii=False)[:900], right=good))
    fine = right(drill, r)
    rule = re.sub(r"\s+", " ", str(raw.get("rule") or "")).strip()
    kept = False
    d["marks"][i].update(less=d["marks"][i].get("less", 0) + 1, taught=int(time.time()))
    for text in ([rule[:220]] if fine and len(rule) > 12 else []) + [good]:           # its own words for it first, then the teacher's
        new = {"id": i, "t": f"«{say}»: {tn}", "skill": skill, "rule": text, "said": say, "ops": _ops(r) if fine else [], "at": int(time.time())}
        rest = [x for x in rules if x["id"] != i]
        now(f"نقيسو الدرس متاع «{say}»")
        if not right(drill, solve(say, name, rest + [new], extra)[0]) or not right(drill, solve(quiz, name, rest + [new], extra)[0]):
            continue
        guards = [x for x in DRILLS if x[0] != i and m.get(x[0], {}).get("p")]
        random.shuffle(guards)
        guards.sort(key=lambda x: x[1] != skill)
        hurt = False
        for g in guards[:3] + guards[-2:] if len(guards) > 5 else guards:
            ex = g[7] if len(g) > 7 else None
            if not right(g, solve(g[2], name, rest + [new], ex)[0]) and right(g, solve(g[2], name, rest, ex)[0]):
                hurt = True                                                 # right without the lesson and wrong with it
                break
        if hurt:
            continue
        with _L:
            d["rules"] = ([x for x in d["rules"] if x["id"] != i] + [new])[-MOST_RULES:]
        _mark(i, 1, 1, name)
        kept = True
        break
    _log("rule", f"«{say}»: {tn}" if kept else f"«{say}»: الدرس ما نفعش، ما خلّيناهش", kept)
    save(push=kept, note="a lesson of the training")
    return f"تعلّم: كي تقول «{say}» {tn}" if kept else ""


def corrected(name) -> str:
    """What the owner corrected: said now, it must give the same as what was meant."""
    d = load()
    l = [x for x in mine() if d["marks"].get("mine:" + flat(x["said"])[:60], {}).get("ok") is None]
    if not l:
        return ""
    x = l[0]
    i = "mine:" + flat(x["said"])[:60]
    now(f"نتدرّبو على اللي صلّحتو إنت: «{x['said'][:60]}»")
    key = lambda r: sorted((o["op"], str(o.get("kind") or o.get("what") or o.get("id") or o.get("clip") or ""), str(o.get("text") or "")[:20]) for o in r["ops"])  # noqa: E731
    want, _ = solve(x["meant"], name, [])
    if not want["ops"]:                                                     # its meaning isn't an edit of this small project: nothing to compare
        d["marks"][i] = {"ok": -1, "at": int(time.time())}
        save()
        return ""
    said = lambda rules: key(solve(x["said"], name, rules, owner=True)[0]) == key(want)  # noqa: E731
    rules, good = [r for r in d["rules"]], said([r for r in d["rules"]])
    if not good:
        new = {"id": i, "t": f"كي تقول «{x['said'][:70]}» تقصد «{x['meant'][:90]}»", "skill": "talk", "mine": True, "rule": f"When this person says «{x['said'][:120]}» they mean «{x['meant'][:160]}».", "said": x["said"][:120], "ops": _ops(want), "at": int(time.time())}
        good = said([r for r in rules if r["id"] != i] + [new])
        if good:
            with _L:
                d["rules"] = ([r for r in d["rules"] if r["id"] != i] + [new])[-MOST_RULES:]
            _log("rule", new["t"], True)
    d["marks"][i] = {"ok": int(good), "at": int(time.time())}
    save(push=good, note="an order that the owner corrected")
    return f"فهم طلب صلّحتو إنت: «{x['said'][:60]}»" if good else ""


# ------------------------------------------------------------------ the class of drawing
def judged(layers, same, name) -> dict:
    """what code measures, and what somebody sees who isn't told what it is. fit: may it be shown to people?"""
    score, wrong, fine = D.measure(layers)
    if not fine:
        return {"score": round(score * .3, 3), "fit": False, "wrong": wrong, "is": ""}
    d = ask([{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(D.strip(layers)).decode()}}, {"text": LOOK}], name, 1500)
    if not d:
        return {"score": 0.0, "fit": False, "wrong": ["nobody could look at it"], "is": ""}
    low = lambda t: " " + re.sub(r"[^a-z ]", " ", str(t or "").lower()) + " "  # noqa: E731
    hit = lambda t: any(re.search(rf"\b{re.escape(s.strip().lower())}s?\b", low(t)) for s in same if s.strip())  # noqa: E731
    seen = 1.0 if hit(d.get("is")) else .6 if hit(d.get("or")) else 0.0
    c = d.get("clean")
    clean = D.clamp(float(c), 0, 10) if isinstance(c, (int, float)) and not isinstance(c, bool) else 0.0
    if not seen:
        wrong = [f"somebody who was not told what it is saw «{str(d.get('is'))[:40]}»: the forms that make it recognisable are missing or have wrong proportions"] + wrong
    if str(d.get("wrong") or "").strip() and clean < 9:
        wrong = wrong + [str(d["wrong"]).strip()[:200]]
    return {"score": round(seen * .5 + clean / 10 * .35 + score * .15, 3), "fit": seen > 0 and clean >= 5, "wrong": wrong, "is": str(d.get("is") or "")[:40], "clean": clean}


def drawing(name, thing=None, tries=3) -> str:
    """One thing: drawn, looked at, drawn again knowing what was wrong; the best one stays if it is better than the one there was."""
    d = load()
    want = thing is None and next((w for w in d["want"] if w.get("state") == "waiting"), None)
    if want:
        thing = (want["name"], want["what"], want["how"], ",".join(want["same"]), want["text"])
    if thing is None:
        have = {x["name"]: x for x in drawn()}
        t = d["tries"]
        thing = min(THINGS, key=lambda x: (t.get(x[0], 0) + (2 if x[0] in have else 0) + (3 if x[0] in d["drop"] else 0), random.random()))
    tn, what, how, same, words = thing
    old = next((x for x in d["drawn"] if x["name"] == tn), None) or next((x for x in first() if x["name"] == tn and tn not in d["drop"]), None)
    d["tries"][tn] = d["tries"].get(tn, 0) + 1
    good = sorted((x for x in drawn() if x["name"] != tn), key=lambda x: -len(bag(x.get("what", "")) & bag(what)) - x.get("score", 0))[:1]
    like = "\nA drawing of yours that came out well, to see how it is done (" + good[0].get("what", good[0]["name"]) + "): " + json.dumps(_plain(good[0]["layers"]), separators=(",", ":"))[:2600] if good else ""
    best, again = None, ""
    for k in range(tries):
        now(f"يرسم في «{tn}»" + (f"، المحاولة {k + 1}" if k else ""), pic=best and best["layers"])
        a = ask([{"text": ASK.format(what=what, how=how, like=like, again=again)}], name, 6000)
        layers = D.tidy(a.get("layers"))
        now(f"واحد ما يعرفش شنوّة يتفرّج في «{tn}»", pic=layers or None)
        j = judged(layers, same.split(","), name)
        if layers and (best is None or j["score"] > best["score"]):
            best = {**j, "layers": layers}
        if j["fit"] and j["score"] >= .88:
            break
        again = f"\nYou drew it before like this: {json.dumps(_plain((best or {}).get('layers') or layers), separators=(',', ':'))[:3800]}\nWhat was wrong with it: {'; '.join((best or j)['wrong'][:4])}. Draw it again, better: keep what was good, repair this."
    kept = bool(best and best["fit"] and best["score"] > (old or {}).get("score", 0) + .02)
    if kept:
        new = {"name": tn, "what": what, "words": [w for w in re.split(r"[\s،,]+", words) if len(w) > 1][:6], "d": D.LONG, "layers": best["layers"], "score": best["score"], "at": int(time.time())}
        with _L:
            d["drawn"] = ([new] + [x for x in d["drawn"] if x["name"] != tn])
            if len(d["drawn"]) > MOST_DRAWN:
                d["drawn"] = sorted(d["drawn"], key=lambda x: -x["score"])[:MOST_DRAWN]
            d["drop"] = [x for x in d["drop"] if x != tn]
            d["stamp"] = int(time.time() * 1000)
    if want:
        want["n"] = want.get("n", 0) + 1
        if kept or (old and not kept):
            want["state"] = "done"
        elif want["n"] >= 3:
            want["state"] = "hard"
    _log("draw", f"رسم «{tn}»" + ("" if not old else " خير من قبل") if kept else f"«{tn}»: الرسمة ما طلعتش باهية، يعاودها", kept)
    save(push=kept, note="a drawing of the training")
    return (f"تعلّم يرسم «{tn}» وتتحرّك" if not old else f"ولّى يرسم «{tn}» خير") if kept else ""


def _plain(layers):
    """keys told from the start of the drawing, as they are asked for"""
    return [{**l, **({"keys": [{**q, "t": round(q["t"] + l["t"], 2)} for q in l["keys"]]} if l.get("keys") else {})} for l in layers]


def want(text: str) -> dict:
    """The owner asks for a thing to be learned."""
    text = re.sub(r"\s+", " ", str(text)).strip()[:80]
    if len(text) < 2:
        return {"ok": False, "say": "اكتب شنوّة تحبّو يتعلّم يرسم."}
    d = load()
    if sum(w["state"] == "waiting" for w in d["want"]) >= 8:
        return {"ok": False, "say": "عندو 8 رسمات يستنّاو. خلّيه يكمّلهم."}
    q = flat(re.sub(r"^\s*(?:ارسم|علمو|علّمو|يرسم|نحب|حب)\s+", "", text))
    t = next((x for x in THINGS if flat(x[0]) == q or q in {flat(w) for w in x[4].split()}), None)
    if t:
        w = {"name": t[0], "what": t[1], "how": t[2], "same": t[3].split(","), "text": t[4]}
    else:
        import gem
        import lipsync_agent as AG
        a = None
        try:
            a = gem.ask([{"text": WANT.format(text=text.replace("»", ""))}], 1200, temp=.1, light=True, quick=True, wait=25, k=AG.GEMINI_KEY)
        except Exception:  # noqa: BLE001
            try:
                import crew
                a = crew._gemma([{"text": WANT.format(text=text.replace("»", ""))}], 1200, 40)
            except Exception:  # noqa: BLE001
                a = None
        if not isinstance(a, dict):
            return {"ok": False, "say": "الحصّة المجانية كملت توّا. عاود بعد شويّة."}
        same = [str(x)[:30] for x in a.get("same") or [] if str(x).strip()][:5] if isinstance(a.get("same"), list) else []
        if a.get("ok") is not True or not same or not str(a.get("name") or "").strip():
            return {"ok": False, "say": "هذي ما يتعلّمهاش. قلّو على حاجة: ماكلة، حيوان، كرهبة، بناية..."}
        w = {"name": re.sub(r"\s+", " ", str(a["name"])).strip()[:24], "what": str(a.get("what") or same[0])[:160], "how": str(a.get("how") or "it moves a little")[:160], "same": same, "text": text}
    with _L:
        d["want"] = [x for x in d["want"] if x["name"] != w["name"]][-20:] + [{**w, "state": "waiting", "n": 0, "at": int(time.time())}]
        d["drop"] = [x for x in d["drop"] if x != w["name"]]
    save()
    return {"ok": True, "say": f"باهي، يبدا يتعلّم «{w['name']}»."}


# ------------------------------------------------------------------ one lesson at a time
def _log(kind, t, kept):
    d = load()
    d["log"] = ([{"at": int(time.time()), "kind": kind, "t": t, "ok": bool(kept)}] + d["log"])[:30]


def now(text, pic=None):
    S["now"] = {"t": text, "at": int(time.time()), **({"pic": pic} if pic else {})} if text else None


def step(stop=lambda: False, hand=False, sort=None) -> dict:
    """One lesson, if somebody can practise. -> {"say": what was learned or "", "why": why there was no lesson}"""
    if not _class.acquire(blocking=False):
        return {"say": "", "why": "busy"}
    S["stop"] = stop
    try:
        name = who(hand)
        if not name:
            return {"say": "", "why": "share"}
        d = load()
        d["turn"] += 1
        if sort == "draw" or (sort is None and (any(w["state"] == "waiting" for w in d["want"]) or d["turn"] % 3 == 0)):
            return {"say": drawing(name)}
        if sort is None and d["turn"] % 4 == 1:
            s = corrected(name)
            if s:
                return {"say": s}
        return {"say": understanding(name)}
    except Away as e:
        save()
        return {"say": "", "why": "away", "text": str(e)}
    finally:
        now("")
        S["stop"] = lambda: False
        _class.release()


def level() -> int:
    """1 to 10: seven tenths of it is the exam, the rest is what it can draw"""
    ok, n, of_ = exam()
    return 1 + int(9.0001 * (.7 * ok * n / of_ + .3 * min(1, len(load()["drawn"]) / 30)))


def drop(i: str) -> bool:
    """The owner takes out something that was learned; it isn't learned again by itself."""
    d = load()
    found = any(x["name"] == i for x in drawn()) or any(r["id"] == i for r in d["rules"])
    if not found:
        return False
    with _L:
        if any(x["name"] == i for x in drawn()):
            d["drawn"] = [x for x in d["drawn"] if x["name"] != i]
            d["drop"] = d["drop"] + [i]
            d["stamp"] = int(time.time() * 1000)
        else:
            d["rules"] = [r for r in d["rules"] if r["id"] != i]
            if i in d["marks"]:
                d["marks"][i]["less"] = 9
    save(push=True, note="taken out by the owner")
    return True


def view(owner: bool, since: int = -1) -> dict:
    """What the app shows. since: the stamp of the drawings that the phone has (they are sent only when there are others)"""
    d = load()
    stamp = d["stamp"] + 1
    r = {"stamp": stamp, **({} if since == stamp else {"drawn": [{"name": x["name"], "words": x.get("words") or [], "d": x.get("d", D.LONG), "layers": x["layers"], **({"own": True} if x.get("at") else {})} for x in drawn()]})}
    if not owner:
        return r
    ok, n, of_ = exam()
    return {**r, "level": level(), "exam": ok, "asked": n, "all": of_, "skills": by_skill(), "rules": [{"id": x["id"], "t": x["t"], "mine": bool(x.get("mine"))} for x in reversed(d["rules"])], "log": d["log"][:12], "days": d["days"][-14:],
            "want": [{"name": w["name"], "state": w["state"]} for w in d["want"]][-8:], "now": S["now"], "today": sum(_today()["asked"].values()), "busy": _class.locked()}
