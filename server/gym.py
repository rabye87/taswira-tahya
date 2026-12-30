"""🏋️ 6.5 The training ground: the agent practises alone when nobody needs the server, is measured, and keeps only what makes it better.

Four classes, by turns:
  · understanding (gym_drills.py): orders in Tunisian over a small made-up project, with a rule in code that says if the answer is right.
    An order that is done wrong twice gets a lesson: one short rule and the right answer. The lesson stays only if the order is then right,
    the exam's wording of it (which no lesson ever sees) is right too, and orders that were right before still are.
    What the owner corrected in the app («غالط») is practised first: what was said must give the same as what was meant.
    6.13 several orders go in one question, so the same free share teaches several times more; only what comes out wrong is asked again alone, like the app asks.
  · sentences (gym_words.py): other ways to say the plain orders, each one proven by two readings. The phone does them at once from then on.
  · drawing (gym_draw.py): a thing that moves, made of plain shapes. Code measures it, and somebody who isn't told what it is looks at it and says
    what it shows. Sound, recognised and better than the one before: it stays, the app has it in «موشن» and the agent uses it. The best ones are shown
    to the agent when it draws the next thing. The owner can ask for a thing.
  · motion graphics (gym_motion.py, 10.2): an animated graphic for a need (an offer, a score, a thank-you); code measures it like an art director, it repairs its own
    work, and what it gets wrong most often is said to it before the next one.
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

DAY = {"Gemma": 260, "Gemini": 40}                       # questions a day at most, to begin with
LEAST, MANY = 150, 900                                   # 6.13 Gemma's share of a day grows by a quarter after a day in which it was used up and nothing was refused, and shrinks after one with many refusals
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
A strict teacher looked at earlier answers to these very orders:
{lines}
Answer each of them again, right this time, and add to each one "rule": "one general rule for every order of this kind, whatever the project: plain English, at most 28 words, no ids, no names or numbers of this project"."""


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
            import crew                                                     # 6.13 how often the quick AI was right (crew.patient) is kept here, so it is known again after a restart
            old = d.get("agree") if isinstance(d.get("agree"), dict) else {}
            crew.S["agree"] = _D["d"]["agree"] = {**{k: [int(bool(x)) for x in v][-40:] for k, v in old.items() if isinstance(v, list)}, **(crew.S.get("agree") or {})}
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
def told(text: str, owner: bool, rules=None, most=9) -> str:
    """the lessons nearest to this order, for the agent's question"""
    try:
        l = rules if rules is not None else [r for r in load()["rules"] if owner or not r.get("mine")]
    except Exception:  # noqa: BLE001
        return ""
    w = bag(text)
    near = lambda r: len(w & bag(r["said"])) / max(1, len(bag(r["said"])))  # noqa: E731
    res = []
    for r in sorted(l, key=lambda r: (-near(r), -r.get("at", 0)))[:most]:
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
        return next(({"name": x["name"], "layers": x["layers"]} for x in load().get("motions", []) + drawn() if flat(x["name"]) == q or q in {flat(w) for w in x.get("words") or []}), None) if q else None
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------ who practises
def who(hand=False):
    import crew
    import gem
    import lipsync_agent as AG
    d = _today()
    if d["asked"].get("Gemma", 0) < share() and crew.gemma_models(AG.GEMINI_API, AG.GEMINI_KEY):
        return "Gemma"
    late = gem.midnight() - time.time() < 5 * 3600
    if d["asked"].get("Gemini", 0) < (DAY["Gemini"] if late else 0) + (HAND if hand else 0) and not gem.used_up(AG.GEMINI_KEY):
        return "Gemini"
    return None


def share() -> int:
    return max(LEAST, min(MANY, int(load().get("share") or DAY["Gemma"])))


def second():
    """who reads the new sentences the second time: Gemini when it has something left (one question for forty sentences), else the same again"""
    import gem
    import lipsync_agent as AG
    return "Gemini" if _today()["asked"].get("Gemini", 0) < 15 and not gem.used_up(AG.GEMINI_KEY) else None


def timed(sec):
    """how long the AI took for a person's order, today"""
    d = _today()
    with _L:
        q = d.setdefault("sec", [0, 0.0])
        q[0], q[1] = q[0] + 1, round(q[1] + float(sec or 0), 1)


def sec():
    """the AI's seconds for an order in the middle: of today, else of the last day that had some; None when nobody asked"""
    d = load()
    n, s = d.get("sec") or (0, 0)
    return round(s / n, 1) if n else next((x["sec"] for x in reversed(d["days"]) if x.get("sec")), None)


def pace(text: str) -> bool:
    """what the owner's phone measured today (js/daily.js): numbers only"""
    try:
        q = json.loads(text[:2000])
        r = {k: q[k] for k in ("ok", "said", "n", "atOnce", "sec", "smart", "more", "moreP", "smartAll", "quick", "secWas", "quickAll") if isinstance(q.get(k), (int, float)) and not isinstance(q.get(k), bool) and abs(q[k]) < 1e6}
        day = str(q.get("d") or "")
        first = q.get("first") if isinstance(q.get("first"), dict) else {}
    except (ValueError, TypeError, AttributeError):
        return False
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
        return False
    if isinstance(first.get("ok"), (int, float)):
        r["was"] = first["ok"]
    with _L:
        load()["pace"] = {**r, "day": day, "at": int(time.time())}
    save()
    return True


def _today() -> dict:
    d, t = load(), time.strftime("%Y-%m-%d", time.gmtime())
    if d["day"] != t:
        if d["day"]:
            used, no = d["asked"].get("Gemma", 0), d["asked"].get("no", 0)
            if used >= share() * .9 and no < used * .05:
                d["share"] = min(MANY, int(share() * 1.25))
            elif used and no > used * .15:
                d["share"] = max(LEAST, int(share() * .7))
            d["days"] = ([x for x in d["days"] if x["day"] != d["day"]] + [{"day": d["day"], "exam": exam()[0], "drawn": len(d["drawn"]), "rules": len(d["rules"]), "level": level(), "said": said(), **({"sec": round(d["sec"][1] / d["sec"][0], 1), "n": d["sec"][0]} if d.get("sec", [0])[0] else {})}])[-60:]
        d.update(day=t, asked={}, sec=[0, 0.0])
    return d


def ask(parts, name, n=3500, read=None) -> dict:
    """one question, not too fast: the free share of a minute is small. read: see gem.ask"""
    more = {"read": read} if read else {}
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
            a = crew._gemma(parts, n, 90 if not read else 150, **more) if name == "Gemma" else gem.ask(parts, n, temp=.2, light=True, quick=True, wait=45 if not read else 90, k=AG.GEMINI_KEY, **more)
        except gem.Out:
            raise Away("the free share is used up")
        except Exception:  # noqa: BLE001  no answer, or no JSON in it
            a = None
        if isinstance(a, dict):
            S["pace"] = max(4.0, S["pace"] * .95)
            return a
        if name == "Gemma" and crew.S["off"] > time.time():                  # too fast for the free share: slower from now on
            d["asked"]["no"] = d["asked"].get("no", 0) + 1
            S["pace"] = min(40.0, S["pace"] * 1.7)
        elif turn:
            return {}                                                       # twice nothing that can be read: a wrong answer
    raise Away("no answer")


# ------------------------------------------------------------------ the class of understanding
def mine() -> list:
    import helper
    return [x for x in helper.lessons() if x.get("said") and x.get("meant") and flat(x["said"]) != flat(x["meant"])][:25]


def solve(text, name, rules, extra=None, owner=False) -> dict:
    """the agent's own way of answering (helper.answer), over the made-up project -> what the app would do"""
    import helper
    st = {**copy.deepcopy(ROOM), **copy.deepcopy(extra or {})}
    try:
        return helper.answer(lambda parts, n: (ask(parts, name) or None, name, 0), "studio", text, st, [], b"", owner, book=told(text, owner, rules))
    except RuntimeError:
        return {"say": "", "ops": []}


BATCH = """Here {n} different people each write one order. Each of them has the project above, as it is there; none of them knows of the others.
{l}"""
EACHONE = """

Do this for each of the {n} orders by itself, as if it were the only one, always from the project as it is above. Answer one JSON for all of them: {{"answers": [{n} objects like the JSON described above, in their sequence, each with "n": the number of its order]}}. Leave "parts" and "prompt" out, keep "order" and "say" short.{more}"""


def solve_many(items, name, rules, owner=False, more="") -> list:
    """6.13 several orders [(text, changes of the project or None)] in one question -> for each: what the app would do, None when it wasn't answered; and the answers as they came"""
    import helper
    if len(items) == 1 and not more:
        return [solve(items[0][0], name, rules, items[0][1], owner)], {}
    l = "\n".join(f"{i}. «{q.replace('»', '')}»" + (f" (for this one, in the project: {json.dumps(x, ensure_ascii=False)})" if x else "") for i, (q, x) in enumerate(items, 1))
    st = copy.deepcopy(ROOM)
    q, _, v = helper.question("studio", items[0][0], st, [], b"", owner, book=told(" ".join(x[0] for x in items), owner, rules, 16), who=BATCH.format(n=len(items), l=l))
    a = ask([{"text": q + EACHONE.format(n=len(items), more=more)}], name, 1200 + 700 * len(items)).get("answers")
    if len(items) > 3:                                                      # a long answer that can't be read: fewer in one question from now on
        d = load()
        d["many"] = max(1, d.get("many", 4) - 1) if not a else min(4, d.get("many", 4) + 1)
    got = {}
    for k, x in enumerate(a if isinstance(a, list) else [], 1):
        if isinstance(x, dict):
            n = x.get("n") if isinstance(x.get("n"), int) else k
            got.setdefault(n, x)
    res = []
    for i, (_, x) in enumerate(items, 1):
        try:
            res.append(helper.outcome(got.get(i), name, 0, True, "studio", {**copy.deepcopy(ROOM), **copy.deepcopy(x or {})}, b"", owner, v))
        except Exception:  # noqa: BLE001  not answered, or nothing that can be read
            res.append(None)
    return res, got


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
    import gym_motion
    return res + [q for q in [gym_motion.skill()] if q]                      # 10.2 how many of its first tries at a motion graphic could be shown as they were


def _mark(i, p, e, name):
    d = load()
    o = d["marks"].get(i) or {"n": 0, "less": 0}
    d["marks"][i] = {**o, "p": int(p), "e": int(e), "n": o["n"] + 1, "by": name, "at": int(time.time())}


def said() -> int:
    """how many sentences are done at once on the phone"""
    try:
        import gym_words
        return gym_words.total()
    except Exception:  # noqa: BLE001
        return 0


def tested(quizzes, name, rules, seen=None) -> list:
    """[(drill, 2 = the practising wording or 3 = the exam's)] -> is each right? All in one question; what comes out wrong is asked once more by itself, just like the app asks:
    an answer isn't the same every time, so wrong counts when it is wrong twice. seen: gets the answers"""
    if not quizzes:
        return []
    ex = lambda g: g[7] if len(g) > 7 else None  # noqa: E731
    r, _ = solve_many([(g[w], ex(g)) for g, w in quizzes], name, rules)
    res = []
    for (g, w), x in zip(quizzes, r):
        ok = x is not None and right(g, x)
        if not ok:
            x = solve(g[w], name, rules, ex(g))
            ok = right(g, x)
        if seen is not None:
            seen[g[0], w] = x
        res.append(ok)
    return res


def _pick(k) -> list:
    """what is asked now: the ones that were never asked, one or two that went wrong some hours ago, else the ones that were asked longest ago"""
    m = load()["marks"]
    old = [x for x in DRILLS if x[0] in m]
    bad = sorted((x for x in old if not (m[x[0]]["p"] and m[x[0]]["e"]) and m[x[0]].get("less", 0) < 4 and time.time() - m[x[0]].get("taught", 0) > 5 * 3600), key=lambda x: m[x[0]].get("less", 0))
    new = [x for x in DRILLS if x[0] not in m]
    random.shuffle(new)
    l = bad[:2] + new[:k - len(bad[:2])]
    l += [x for x in bad[2:] if x not in l][:k - len(l)]
    return l + sorted((x for x in old if x not in l), key=lambda x: m[x[0]]["at"])[:k - len(l)]


def understanding(name, drill=None) -> str:
    """Some orders: asked together, marked, and taught when they are wrong. -> what is said about it (Tunisian), "" when there is nothing to say"""
    d, m = load(), load()["marks"]
    l = [drill] if drill else _pick(max(1, min(4, d.get("many") or 4)))
    now(f"تمرين «{l[0][2]}»" + (f" و{len(l) - 1} أخرين" if len(l) > 1 else ""))
    rules = [r for r in d["rules"] if not r.get("mine")]
    seen = {}
    ok = tested([(x, w) for x in l for w in (2, 3)], name, rules, seen)
    marks = {x[0]: (ok[2 * i], ok[2 * i + 1]) for i, x in enumerate(l)}
    for x in l:
        _mark(x[0], *marks[x[0]], name)
    bad = [x for x in l if not all(marks[x[0]])]
    if not bad:
        save()
        return ""
    # ---- taught together: what they answered, what is right, and the rule in their own words
    now("غلط في " + "، ".join(f"«{x[2]}»" for x in bad[:2]) + "، نعلّموه")
    ex = lambda g: g[7] if len(g) > 7 else None  # noqa: E731
    was = [seen[x[0], 2] for x in bad]
    lines = "\n".join(f"{i}. it was answered {json.dumps({'ops': _ops(r), 'say': r['say']}, ensure_ascii=False)[:700]}" + (f". What is right: {x[4]}" if not right(x, r) else ", which is right; another wording of it went wrong") for i, (x, r) in enumerate(zip(bad, was), 1))
    res, raw = solve_many([(x[2], ex(x)) for x in bad], name, rules, more=TEACH.format(lines=lines))
    news, spare = {}, {}
    for i, x in enumerate(bad, 1):
        q = _mark_taught(x[0]) and (raw.get(i) or {})
        fine, rule = res[i - 1] is not None and right(x, res[i - 1]), re.sub(r"\s+", " ", str(q.get("rule") or "")).strip()
        new = lambda text: {"id": x[0], "t": f"«{x[2]}»: {x[5]}", "skill": x[1], "rule": text, "said": x[2], "ops": _ops(res[i - 1]) if fine else [], "at": int(time.time())}  # noqa: B023,E731
        spare[x[0]] = new(x[4])
        news[x[0]] = new(rule[:220]) if fine and len(rule) > 12 else spare[x[0]]          # its own words for it first, then the teacher's
    rest = [r for r in rules if r["id"] not in news]
    # ---- does it help? The orders and the exam's wordings (which no lesson ever sees), with the new lessons there
    kept, trying = {}, dict(news)
    for turn in range(2):
        if not trying:
            break
        now("نقيسو الدروس الجديدة" if len(trying) > 1 else f"نقيسو الدرس متاع «{next(iter(trying.values()))['said']}»")
        ask_ = [x for x in bad if x[0] in trying]
        ok = tested([(x, w) for x in ask_ for w in (2, 3)], name, rest + list(kept.values()) + list(trying.values()))
        for i, x in enumerate(ask_):
            if ok[2 * i] and ok[2 * i + 1]:
                kept[x[0]] = trying[x[0]]
        trying = {k: spare[k] for k in trying if k not in kept and trying[k]["rule"] != spare[k]["rule"]} if turn == 0 else {}
    # ---- does it spoil something? Orders that were right before
    if kept:
        skills = {x["skill"] for x in kept.values()}
        guards = [x for x in DRILLS if x[0] not in news and m.get(x[0], {}).get("p")]
        random.shuffle(guards)
        guards.sort(key=lambda x: x[1] not in skills)
        guards = guards[:5] + guards[-3:] if len(guards) > 8 else guards
        for g, fine in zip(guards, tested([(g, 2) for g in guards], name, rest + list(kept.values()))):
            if fine or not right(g, solve(g[2], name, rest, ex(g))):
                continue
            for k in list(kept):                                             # right without the lessons and wrong with them: which one is it?
                if len(kept) == 1 or not right(g, solve(g[2], name, rest + [kept[k]], ex(g))):
                    del kept[k]
    with _L:
        d["rules"] = ([x for x in d["rules"] if x["id"] not in kept] + list(kept.values()))[-MOST_RULES:]
    for x in bad:
        if x[0] in kept:
            _mark(x[0], 1, 1, name)
        _log("rule", f"«{x[2]}»: {x[5]}" if x[0] in kept else f"«{x[2]}»: الدرس ما نفعش، ما خلّيناهش", x[0] in kept)
    save(push=bool(kept), note="a lesson of the training")
    return "تعلّم: " + "؛ ".join(f"كي تقول «{x[2]}» {x[5]}" for x in bad if x[0] in kept) if kept else ""


def _mark_taught(i) -> bool:
    q = load()["marks"][i]
    q.update(less=q.get("less", 0) + 1, taught=int(time.time()))
    return True


def todo() -> list:
    """what the owner corrected and wasn't practised yet"""
    m = load()["marks"]
    return [x for x in mine() if m.get("mine:" + flat(x["said"])[:60], {}).get("ok") is None][:6]


def corrected(name) -> str:
    """What the owner corrected, all of it at once: said now, it must give the same as what was meant."""
    d, l = load(), todo()
    if not l:
        return ""
    now(f"نتدرّبو على اللي صلّحتو إنت: «{l[0]['said'][:60]}»")
    at = lambda x: "mine:" + flat(x["said"])[:60]  # noqa: E731
    key = lambda r: sorted((o["op"], str(o.get("kind") or o.get("what") or o.get("id") or o.get("clip") or ""), str(o.get("text") or "")[:20]) for o in r["ops"])  # noqa: E731
    want, _ = solve_many([(x["meant"], None) for x in l], name, [])
    for x, w in zip(l, want):
        if w is not None and not w["ops"]:                                  # its meaning isn't an edit of this small project: nothing to compare
            d["marks"][at(x)] = {"ok": -1, "at": int(time.time())}
    l = [(x, w) for x, w in zip(l, want) if w is not None and w["ops"]]
    good = {}

    def same(some, rules):
        r, _ = solve_many([(x["said"], None) for x, _ in some], name, rules, owner=True) if some else ([], None)
        for (x, w), a in zip(some, r):
            if a is not None and key(a) == key(w):
                good[at(x)] = True
    rules, new = list(d["rules"]), {}
    same(l, rules)
    for x, w in l:
        if at(x) not in good:
            new[at(x)] = {"id": at(x), "t": f"كي تقول «{x['said'][:70]}» تقصد «{x['meant'][:90]}»", "skill": "talk", "mine": True, "rule": f"When this person says «{x['said'][:120]}» they mean «{x['meant'][:160]}».", "said": x["said"][:120], "ops": _ops(w), "at": int(time.time())}
    same([q for q in l if at(q[0]) in new], [r for r in rules if r["id"] not in new] + list(new.values()))
    keep = {k: v for k, v in new.items() if k in good}
    with _L:
        d["rules"] = ([r for r in d["rules"] if r["id"] not in keep] + list(keep.values()))[-MOST_RULES:]
    for x, _ in l:
        d["marks"][at(x)] = {"ok": int(at(x) in good), "at": int(time.time())}
        if at(x) in keep:
            _log("rule", keep[at(x)]["t"], True)
    save(push=bool(good), note="what the owner corrected")
    done = [x["said"][:60] for x, _ in l if at(x) in good]
    return "فهم اللي صلّحتو إنت: " + "، ".join(f"«{x}»" for x in done) if done else ""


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
        before = sum(d["asked"].values())
        if sort in (None, "fix") and todo():                                # what the owner corrected comes before everything
            return {"say": corrected(name)}
        if sort == "fix":
            return {"say": ""}
        if sort == "draw" or (sort is None and (any(w["state"] == "waiting" for w in d["want"]) or d["turn"] % 4 == 0)):
            return {"say": drawing(name)}
        if sort == "motion" or (sort is None and d["turn"] % 4 == 2):       # 10.2 motion graphics: it designs, is measured, repairs, learns from what it gets wrong
            import gym_motion
            return {"say": gym_motion.lesson(name)}
        if d["turn"] % 2 or sort == "words":
            import gym_words
            s, n = gym_words.lesson(name, second()), sum(d["asked"].values())
            if s or sort == "words" or n > before:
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
    found = any(x["name"] == i for x in drawn() + d.get("motions", [])) or any(r["id"] == i for r in d["rules"])
    if not found:
        return False
    with _L:
        if any(x["name"] == i for x in drawn() + d.get("motions", [])):
            d["motions"] = [x for x in d.get("motions", []) if x["name"] != i]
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
    r = {"stamp": stamp, **({} if since == stamp else {"drawn": [{"name": x["name"], "words": x.get("words") or [], "d": x.get("d", D.LONG), "layers": x["layers"], **({"own": True} if x.get("at") else {}), **({"m": 1} if x.get("m") else {})} for x in d.get("motions", []) + drawn()]})}
    if not owner:
        return r
    ok, n, of_ = exam()
    return {**r, "level": level(), "exam": ok, "asked": n, "all": of_, "skills": by_skill(), "rules": [{"id": x["id"], "t": x["t"], "mine": bool(x.get("mine"))} for x in reversed(d["rules"])], "log": d["log"][:12], "days": d["days"][-14:],
            "want": [{"name": w["name"], "state": w["state"]} for w in d["want"]][-8:], "now": S["now"], "today": sum(v for k, v in _today()["asked"].items() if k != "no"), "share": share(), "said": said(), "sec": sec(), "pace": d.get("pace"), "busy": _class.locked()}
