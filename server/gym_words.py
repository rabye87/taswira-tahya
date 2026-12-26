"""🧠 6.13 The third class of the training ground (gym.py): sentences. People say the same order in a hundred ways; the phone does a sentence that it knows at once, with
no AI and no waiting (js/known.js). server/orders.json has the plain orders that the phone's rules carry out, and some ways to say each.

One lesson, three questions, up to forty new sentences:
  1. somebody writes how different people in Tunisia would say some of the orders (the ones with the fewest sentences first);
  2. somebody who isn't told which order it was written for reads each sentence and says which of all the orders it is, or none;
  3. the same again with the orders in another sequence (by the other AI when it has something left of its free share).
A sentence is kept only when both readings name the order that it was written for. What the owner said in the app and only the AI understood is read in the same way.
The sentences of the exam (orders.json «exam») are never shown to anybody and never kept, so the exam stays honest. The phone tries what comes on that exam and refuses a list that makes it worse."""
import json
import random
import re
from pathlib import Path

MOST, EACH, READ = 60, 9, 40                             # sentences for one order; new ones asked for each order; sentences read in one question
_O = {"d": None}

WRITE = """You know how people in Tunisia really talk (Derja), young and old, in the city and in the country. They speak to a video editor app on their phone.
For each order below write {n} other ways that people would say exactly that, no more and no less. Each one 2 to 8 words, Tunisian Arabic in Arabic letters (now and then a French word written in Arabic letters),
as different from each other as you can: other words, a complaint («...ما يتسمعش»), a wish («نحبّ...»), what is wrong now, slang; one or two with a typing mistake. The sentence must be clear by itself: it names or clearly means the thing it is about
(the music, the person's voice, the written text, the colours, the whole video...). No numbers, except # where the order has #. No names, no words to write on the video, never two orders in one, no question.
{orders}
Answer JSON {{"1": ["...", ...], "2": [...], ...}}"""
READS = """These are all the orders that a video editor app knows by heart:
{orders}
People in Tunisia said the sentences below. For each sentence: the number of the order that does exactly what the person wants, no more and no less; 0 when none of them does, when it fits two of them, when it asks for more than one thing, when it is a question, or when it isn't clear what it is about.
Read every word: «ما يتسمعش» is too quiet, «يصدع» is too loud, the person's voice is not the music, the written text is not the speech. When in doubt, 0.
{said}
Answer JSON with all {n} of them: {{"1": the number of the order for sentence 1, "2": ..., ...}}"""


def book() -> dict:
    if _O["d"] is None:
        _O["d"] = json.loads((Path(__file__).parent / "orders.json").read_text(encoding="utf-8"))
    return _O["d"]


def key(t) -> str:
    """one spelling for one sentence, to see if it is there already"""
    import gym
    return re.sub(r"\d+", "#", gym.flat(str(t).replace("#", "3")))


def clean(t, slot: bool) -> str:
    """a sentence that may be kept, or "" """
    t = re.sub(r"\s+", " ", re.sub(r"[«»\"“”*_`<>{}\[\]\\|]", "", str(t))).strip(" .،,!؛-")
    n = t.count("#")
    if not 4 <= len(t) <= 70 or not 1 < len(t.split()) <= 9 or not re.search(r"[\u0621-\u064A]{2}", t) or re.search(r"[؟?:/@]|https?|\d", t) or n != int(slot):
        return ""
    return t


def held() -> dict:
    """the class's own part of what the training ground keeps"""
    import gym
    d = gym.load()
    w = d.setdefault("words", {})
    for k, v in (("l", {}), ("wait", []), ("heard", []), ("off", []), ("n", {}), ("stamp", 0), ("mine", {})):
        w.setdefault(k, v)
    return w


def count() -> int:
    return sum(len(v) for v in held()["l"].values())


def total() -> int:
    return count() + sum(len(o["w"]) + 1 for o in book()["orders"])


def _taken() -> set:
    w, b = held(), book()
    return ({key(s) for o in b["orders"] for s in [o["c"], *o["w"]]} | {key(s) for s in b["other"]} | {key(s) for _, s in b["exam"]} | {key(s) for v in w["l"].values() for s in v}
            | {key(s) for s in w["off"]} | {key(x["s"]) for x in w["wait"]})


def heard(text: str):
    """What the owner said in the editor and only the AI understood: read in the next lesson, so that the phone knows it next time. Nobody else's words are kept."""
    import gym
    t = re.sub(r"\d+", "#", str(text))
    t = clean(t, "#" in t)
    if not t:
        return
    w = held()
    if key(t) not in _taken() and t not in w["heard"]:
        with gym._L:
            w["heard"] = (w["heard"] + [t])[-60:]


def _list(orders) -> str:
    return "\n".join(f"{i}. {o['c']} = {o['en']}" for i, o in enumerate(orders, 1))


def _write(name) -> list:
    """question 1 -> [{s: sentence, c: the order it was written for}]"""
    import gym
    w, b = held(), book()
    have = lambda o: len(w["l"].get(o["c"], [])) + len(o["w"])  # noqa: E731
    l = sorted((o for o in b["orders"] if have(o) < MOST), key=lambda o: (w["n"].get(o["c"], 0), have(o), random.random()))[:5]
    if not l:
        return []
    known = lambda o: "، ".join("«" + s + "»" for s in random.sample(o["w"] + w["l"].get(o["c"], []), min(7, have(o))))  # noqa: E731
    a = gym.ask([{"text": WRITE.format(n=EACH, orders="\n".join(f"{i}. {o['c']} = {o['en']}. Not these, they are known: {known(o)}" for i, o in enumerate(l, 1)))}], name, 3000)
    out, seen = [], _taken()
    for i, o in enumerate(l, 1):
        w["n"][o["c"]] = w["n"].get(o["c"], 0) + 1
        for s in (a.get(str(i)) if isinstance(a.get(str(i)), list) else [])[:EACH + 3]:
            s = clean(s, "#" in o["c"]) if isinstance(s, str) else ""
            if s and key(s) not in seen:
                seen.add(key(s))
                out.append({"s": s, "c": o["c"]})
    return out


def _read(said, name) -> list:
    """questions 2 and 3: which order is each sentence? None = none of them"""
    import gym
    l = book()["orders"][:]
    random.shuffle(l)
    a = gym.ask([{"text": READS.format(orders=_list(l), said="\n".join(f"{i}) {s.replace('#', '3')}" for i, s in enumerate(said, 1)), n=len(said))}], name, 1500)
    pick = lambda x: l[int(x) - 1]["c"] if isinstance(x, (int, float)) and not isinstance(x, bool) and 0 < int(x) <= len(l) else None  # noqa: E731
    return [pick(a.get(str(i))) for i in range(1, len(said) + 1)]


def lesson(name, other=None) -> str:
    """-> what is said about it (Tunisian), "" when nothing was learned. other: who reads the second time, when it can"""
    import gym
    w = held()
    gym.now("يتعلّم جمل تونسية جديدة")
    new = _write(name) if len(w["wait"]) < READ - 8 else []
    with gym._L:
        w["wait"] = w["wait"] + new
    mine = w["heard"][:10]
    now = [{"s": s, "c": None} for s in mine] + random.sample(w["wait"], min(len(w["wait"]), READ - len(mine)))
    if not now:
        gym.save()
        return ""
    random.shuffle(now)
    gym.now(f"يتثبّت من {len(now)} جملة")
    one = _read([x["s"] for x in now], name)
    left = [(x, c) for x, c in zip(now, one) if c and c == (x["c"] or c)]
    two = _read([x["s"] for x, _ in left], other or name) if left else []
    slot = lambda s, c: ("#" in s) == ("#" in c)  # noqa: E731
    good = [(x, c) for (x, c), d in zip(left, two) if c == d and slot(x["s"], c)]
    done = {x["s"] for x in now}
    with gym._L:
        for x, c in good:
            l = w["l"].setdefault(c, [])
            if key(x["s"]) not in {key(s) for s in l}:
                l.append(x["s"])
                del l[:-MOST]
                if x["c"] is None:
                    w["mine"][key(x["s"])] = 1                   # said by the owner: only the owner's phone gets it
        w["wait"] = [x for x in w["wait"] if x["s"] not in done]
        w["heard"] = [s for s in w["heard"] if s not in done]
        if good:
            w["stamp"] += 1
    if good:
        gym._log("rule", f"تعلّم {len(good)} جملة جديدة، كيما «{good[0][0]['s'].replace('#', '3')}»", True)
    gym.save(push=len(good) > 0, note="new sentences of the training")
    return f"تعلّم {len(good)} جملة تونسية جديدة" if good else ""


def drop(text: str) -> bool:
    """«غالط» of the owner: that sentence is nobody's any more, and it isn't learned again"""
    import gym
    w, k = held(), key(text)
    with gym._L:
        hit = [(c, s) for c, l in w["l"].items() for s in l if key(s) == k]
        for c, s in hit:
            w["l"][c].remove(s)
        w["heard"] = [s for s in w["heard"] if key(s) != k]
        w["off"] = (w["off"] + [re.sub(r"\s+", " ", str(text))[:80]])[-300:]
        if hit:
            w["stamp"] += 1
    gym.save(push=bool(hit), note="a sentence taken out by the owner")
    return bool(hit)


def view(owner: bool, since: int = 0) -> dict:
    """for the phones: the sentences, only when there are others than the ones that are there"""
    w = held()
    stamp = w["stamp"] * 2 + int(owner)
    return {"wstamp": stamp} if since == stamp or not w["stamp"] else {"wstamp": stamp, "words": {c: [s for s in l if owner or not w["mine"].get(key(s))] for c, l in w["l"].items() if l}}
