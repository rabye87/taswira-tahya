"""10.6 📖 The book of a long film (saga.py): two to thirty minutes that hold together. Nobody writes thirty minutes in one breath, no brain and no human. It is done as a writers' room does it:

    the ground      what the film is about, who wants what and why he can't have it, who lies, what everything turns on. The people with their looks, the places, and the plot: chapter after
                    chapter, each one BECAUSE of the last («therefore», «but», never «and then»), what is planted here and pays off there
    the doctor      reads the ground as a stranger and finds the holes; they are closed before a single line is written
    the chapters    one after the other, each written with the whole ground before it, with what everybody knows by now, and with the last lines that were spoken
    the keeper      code, no brain: is everybody who speaks there, is he where he can be, does a sentence come twice, is it as long as it has to be, does what was planted pay off?
    the reader      reads the whole book once more, only for what doesn't fit together, and those lines are written again

Everything is JSON, in the language of the film; what the painter needs is English. No brain at hand: RuntimeError, nothing half is given out."""
import json
import re
import time

import makhrej_shots as SH

MOST = 1800                                                               # half an hour
CHAPTER = 150                                                             # a chapter lasts about so many seconds
# How somebody can stand there. Each is painted once for a character, and used in every shot that needs it. (what the painter is told, seen from which size)
POSES = {"stand": "stands relaxed and faces us, arms down", "side": "stands and looks to the right, seen from the side", "walk": "walks to the right with a long step, seen from the side", "run": "runs to the right as fast as possible, seen from the side", "point": "points to the right with one stretched arm",
         "sit": "sits on the ground and leans on one hand", "kneel": "kneels on one knee and bends over something on the ground", "lie": "lies stretched out on the ground, asleep", "back": "stands with the back to us and looks away into the distance", "reach": "stretches both arms forward to somebody",
         "cower": "crouches and holds both arms over the head, terrified", "fight": "stands wide, fists raised, ready to fight", "carry": "carries a heavy load in both arms", "cheer": "throws both arms up in joy"}
STEP = {"walk": "pass", "run": "leap"}                                    # who walks needs a second drawing: the legs one after the other
MORE = {"pass": "walks to the right, the legs just passing each other, one foot lifted, seen from the side, the arms close to the body", "leap": "runs to the right, both feet in the air, the knees bent, seen from the side"}
MOODS = {"calm": "a calm, attentive face", "happy": "a warm, happy smile", "sad": "a sad face, the eyes lowered a little", "angry": "an angry face, brows drawn together", "afraid": "a frightened face, eyes wide open", "sly": "a sly half smile, one brow raised", "surprised": "a surprised face, brows high"}
SIZES = ("wide", "full", "medium", "close", "two", "key")

GROUND = """You are the head writer of an animated film of {mins} minutes that people watch to the end. The order:
<<<
{order}
>>>
{details}First the ground on which everything stands. Think long, then write.

A film holds when somebody wants something that matters, when something real stands against it, and when every event comes from the one before: «therefore» or «but», never «and then». The middle turns everything around: what he believed was wrong. Near the end all seems lost, by his own fault. At the end he pays a price and is somebody else than at the beginning. What decides the end was shown long before, small and unnoticed. The one who stands against him has a good reason too. Nothing is explained that can be shown.

ONE JSON:
{{"title":"1 to 5 words, {lang}","about":"the one question behind it, one sentence","cast":[{{"id":"one English word","look":"15 to 30 words in English: what it is, age, face, hair or fur, clothes with their colours, one odd detail","tall":how tall he stands in metres,"voice":"one of {voices}","wants":"","fears":"","hides":"what nobody knows of him","talks":"how he speaks: short, proud, with questions ..."}}],
"places":[{{"id":"one English word","look":"the empty place in 15 to 25 words in English: what stands where, material, light"}}],
"chapters":[{{"name":"2 to 5 words, {lang}","where":["ids of places"],"who":["ids"],"begins":"what the situation is","does":"what he tries","against":"what goes wrong and why","turns":"what is different at the end, the thing that forces the next chapter","plants":"a small thing that matters later, or empty","pays":"what planted thing comes back here, or empty","mood":"one word"}}],
"music":"one of {music}","tune":"instruments, tempo and feeling of the whole film, 12 to 30 words in English, no names","end":"the last words on the screen, at most 6 words, {lang}"}}
cast = {cast_n} at most, only those who are needed; everybody fully dressed, each one another silhouette and another colour. places = {places_n} at most, each used more than once. chapters = exactly {n}. {kind}"""

DOCTOR = """You are the strictest script doctor there is. You read the ground of a film of {mins} minutes for the first time:
{ground}
The order was: «{order}»
Where does it not hold? Something that happens without a cause; somebody who does what he would never do; a thing that is planted and never comes back, or comes back and was never planted; two chapters that do the same; a middle in which nothing turns; an end that falls from the sky; something from the order that is missing; a name or a fact that changes.
ONE JSON: {{"holes":[{{"chapter":number or 0,"what":"at most 20 words","close":"exactly how it is closed, at most 35 words"}}]}}, the worst first, at most 7."""

CLOSE = """Here is the ground of a film, and what a strict doctor found in it.
{ground}
Holes:
{holes}
Close every one of them. ONE JSON with the same form, whole: the same number of chapters, the same ids; what was good stays word for word."""

WRITE = """You write one chapter of an animated film. The whole film:
{ground}

What has happened until now: {past}
The last lines that were heard: {last}

Now chapter {k} of {n}: «{name}». {chapter}
It lasts {secs} seconds: all "say" together have {words} words, in {least} to {most} shots. {lang_rule}

Rules, all of them:
- Every shot shows something that goes on. Who speaks is seen, unless the narrator speaks. The narrator says only what a picture can't: a thought, a reason, years that pass. At least two thirds is talk between the people.
- People don't say what they feel; they talk about something else and one hears it. Short sentences, each one speaks his own way. They answer each other.
- The chapter opens in the middle of something, and ends on what forces one to see the next.
- No sentence comes twice, no shot is like the one before.
{model}
place = an id of the places. light = day|dusk|night|dawn|storm, it stays while the scene lasts. size = wide (small figures in the whole place) | full (from head to feet) | medium (from the waist up) | close (only the face) | two (both who talk, from the waist up) | key (a picture of its own for a moment that is not just standing or walking: two who hug, a thing in close-up, a crash. At most {keys} in this chapter, the strongest moments only).
who_is_there = the ids that are seen, at most 3, the one who speaks first. pose = one of {poses}. mood = one of {moods}. moves = true when he goes through the picture.
see = 12 to 30 words in English, what is seen; for key shots exactly and richly. who = narrator or an id. say = what is heard, in the language of the film. how = how the actor says it, 2 to 8 English words. sound = one sound that belongs here, 2 to 5 English words, or empty.
ONE JSON: {{"shots":[...],"knows":"what the viewer and the people know now that they didn't before, 2 sentences, English"}}"""
MODEL = """The form, from ANOTHER film: {"place":"harbour","light":"night","size":"medium","who_is_there":[{"id":"keeper","pose":"point","mood":"afraid","moves":false}],"see":"keeper points at the black water behind the boats, his other hand grips the rail","who":"keeper","say":"That isn't my boat.","how":"low, his voice breaks","sound":"waves against a quay"}"""

READER = """This is the whole script of a film, line after line, with its number. Read it as somebody who has waited for it for a year.
{l}
What doesn't fit together? Somebody knows what he can't know, a thing is in two places, somebody dead speaks, a name changes, an answer that doesn't answer, a sentence that nobody would say aloud, a hole between two lines. Only what a viewer would really notice.
ONE JSON: {{"lines":[{{"n":number,"why":"at most 12 words","say":"the line written again, same language, same speaker, about as long"}}]}}, at most {most}; an empty list when it is good."""


def _s(v, n=300):
    return re.sub(r"\s+", " ", v if isinstance(v, str) else "").strip()[:n]


def tall(v, look) -> float:
    """how tall somebody stands, in metres: a child beside a man, a mouse beside a cat"""
    try:
        v = float(v)
        if v > 3.5 and 20 < v < 400:                                     # said in centimetres
            v /= 100
        if .02 <= v <= 12:
            return v
    except (TypeError, ValueError):
        pass
    m = re.search(r"\b(\w+)[- ]year", look)
    if re.search(r"\b(?:girl|boy|child|kid|toddler)\b", look, re.I) and not re.search(r"\b(?:1[5-9]|teen)", look):
        return 1.0 if m and m[1] in ("four", "five", "4", "5", "three", "3") else 1.3
    return next((h for q, h in ((r"giant|dragon|troll", 3.2), (r"mouse|bird|frog|squirrel|hedgehog|fairy", .25), (r"\b(?:cat|rabbit|fox|hare|hen)\b", .45), (r"\b(?:dog|wolf|goat|sheep)\b", .9), (r"horse|bear|lion|camel", 1.8), (r"woman|grandmother|queen|mother", 1.62)) if re.search(q, look, re.I)), 1.75)


def _id(v):
    return re.sub(r"[^a-z0-9]+", "_", str(v or "").lower()).strip("_")[:24]


def parts(secs) -> list:
    """how long each chapter is"""
    n = max(1, round(secs / CHAPTER))
    return [secs / n] * n


def tongue(w) -> str:
    return {"tn": "Tunisian Arabic (Darija) in Arabic letters, as people talk in Tunis"}.get("tn" if w.get("tn") else "", None) or {"ar": "Arabic", "fr": "French", "en": "English", "es": "Spanish", "de": "German", "it": "Italian", "tr": "Turkish"}.get(w["lang"], w["lang"])


def pace(w) -> float:
    """words a second that are really spoken in this language, with the breath between the lines"""
    return {"ar": 1.75, "fr": 2.25, "en": 2.2, "es": 2.3, "de": 1.95, "it": 2.2, "tr": 1.7, "ja": 3.4, "zh": 3.6}.get(w["lang"], 2.0)


# ------------------------------------------------------------------ the ground
def ground_tidy(a, n) -> dict | None:
    if not isinstance(a, dict) or not isinstance(a.get("chapters"), list) or not isinstance(a.get("cast"), list):
        return None
    import makhrej_idea as MI
    cast, places = [], []
    for x in a["cast"]:
        i = _id(x.get("id")) if isinstance(x, dict) else ""
        if i and i not in ("narrator", "nobody") and i not in [c["id"] for c in cast] and len(_s(x.get("look"))) > 10:
            cast.append({"id": i, "look": _s(x["look"], 280), "voice": next((v for v in MI.VOICES if v in str(x.get("voice"))), ""), "tall": tall(x.get("tall"), str(x["look"])), **{k: _s(x.get(k), 160) for k in ("wants", "fears", "hides", "talks")}})
    for x in a.get("places") if isinstance(a.get("places"), list) else []:
        i = _id(x.get("id")) if isinstance(x, dict) else ""
        if i and i not in [p["id"] for p in places]:
            places.append({"id": i, "look": _s(x.get("look"), 240) or i.replace("_", " ")})
    ids, where, ch = {c["id"] for c in cast}, {p["id"] for p in places}, []
    for x in a["chapters"][:n]:
        if not isinstance(x, dict):
            continue
        ch.append({**{k: _s(x.get(k), 60 if k in ("name", "mood") else 320) for k in ("name", "begins", "does", "against", "turns", "plants", "pays", "mood")},
                   "where": [i for i in map(_id, x.get("where") if isinstance(x.get("where"), list) else []) if i in where], "who": [i for i in map(_id, x.get("who") if isinstance(x.get("who"), list) else []) if i in ids]})
    if not cast or not places or len(ch) < n or any(len(c["does"] + c["turns"]) < 20 for c in ch):
        return None
    return {"title": re.sub(r"[*«»\"“”]", "", _s(a.get("title"), 60)), "about": _s(a.get("about"), 240), "cast": cast, "places": places, "chapters": ch, "music": _s(a.get("music"), 20).lower(), "tune": _s(a.get("tune"), 260), "end": re.sub(r"[*«»\"“”]", "", _s(a.get("end"), 80))}


def shown(g, k=None) -> str:
    """the ground as it is put before a brain. k: the chapter that is written now has everything, the others only what they lead to"""
    l = [f"«{g['title']}». {g['about']}", "Who:"]
    l += [f"- {c['id']} ({c['tall']:g} m): {c['look']}. Wants: {c['wants']}. Fears: {c['fears']}. Hides: {c['hides']}. Talks: {c['talks']}" for c in g["cast"]]
    l += ["Where:"] + [f"- {p['id']}: {p['look']}" for p in g["places"]] + ["The plot:"]
    for i, c in enumerate(g["chapters"]):
        if k is None or abs(i - k) < 2:
            l.append(f"{i + 1}. {c['name']} ({', '.join(c['where'])}; {', '.join(c['who'])}): {c['begins']} He tries: {c['does']} Against it: {c['against']} It turns: {c['turns']}" + (f" Planted: {c['plants']}" if c["plants"] else "") + (f" Pays off: {c['pays']}" if c["pays"] else ""))
        else:
            l.append(f"{i + 1}. {c['name']}: {c['turns']}" + (f" (planted: {c['plants']})" if c["plants"] and i < k else ""))
    return "\n".join(l)


def ground(w, secs, ask, on, tries=3) -> dict:
    """the people, the places, the plot, read by a doctor and closed"""
    import makhrej_idea as MI
    n = len(parts(secs))
    details = "Its wishes, ALL of them are carried out:\n" + "\n".join(f"{d['id']}. {d['what']}" for d in w["details"][:30]) + "\n" if w["details"] else ""
    q = GROUND.format(mins=f"{secs / 60:.3g}", order=w["order"][:5000], details=details, lang=tongue(w), voices=", ".join(MI.VOICES), music=", ".join(sorted({x for l in MI.MUSIC.values() for x in l} - {"news"})), cast_n=min(6, 3 + n // 2), places_n=min(12, 3 + n), n=n,
                      kind="A true thing is told as it is, nothing is invented about real people." if w["kind"] in ("explain", "news") else "")
    g = None
    on("يكتب في الحبكة: شكون، شنوّة يحبّ، وشنوّة واقف قدّامو")
    for _ in range(tries):
        g = ground_tidy(ask([{"text": q}], 8000, None), n)
        if g:
            break
    if not g:
        raise RuntimeError("no plan")
    on("دكتور السيناريو يقرا الحبكة ويلوّج على الثقب")
    a = ask([{"text": DOCTOR.format(mins=f"{secs / 60:.3g}", ground=shown(g), order=w["order"][:2500])}], 2500, None)
    holes = [x for x in (a.get("holes") if isinstance(a, dict) and isinstance(a.get("holes"), list) else []) if isinstance(x, dict) and _s(x.get("what")) and _s(x.get("close"))][:7]
    if holes:
        on(f"يسكّر في {len(holes)} ثقب في الحبكة")
        b = ground_tidy(ask([{"text": CLOSE.format(ground=json.dumps(g, ensure_ascii=False), holes="\n".join(f"- chapter {x.get('chapter') or 'all'}: {_s(x['what'], 200)} -> {_s(x['close'], 300)}" for x in holes))}], 8000, None), n)
        if b and {c["id"] for c in g["cast"]} <= {c["id"] for c in b["cast"]}:
            g = b
    g["holes"] = [_s(x["what"], 160) for x in holes]
    return g


def patient(ask, most=4, wait=40):
    """the free brains rest for a minute now and then: a book isn't thrown away for it"""
    def go(parts, n, read):
        for k in range(most):
            a = ask(parts, n, read)
            if a:
                return a
            if k < most - 1:
                time.sleep(wait)
        return None
    return go


_half: dict = {}                                                         # a book that was begun: when all brains are used up for today it goes on tomorrow where it stopped


# ------------------------------------------------------------------ the chapters
def shots_tidy(a, g) -> list:
    """what came back for a chapter, put in order: only who exists, only what can be drawn"""
    ids, where, out = [c["id"] for c in g["cast"]], [p["id"] for p in g["places"]], []
    for x in a.get("shots") if isinstance(a, dict) and isinstance(a.get("shots"), list) else []:
        if not isinstance(x, dict) or not (_s(x.get("say")) or _s(x.get("see"))):
            continue
        here = []
        for q in x.get("who_is_there") if isinstance(x.get("who_is_there"), list) else []:
            q = q if isinstance(q, dict) else {"id": q}
            i = _id(q.get("id"))
            if i in ids and i not in [h["id"] for h in here]:
                here.append({"id": i, "pose": next((p for p in POSES if p == _id(q.get("pose"))), "stand"), "mood": next((m for m in MOODS if m == _id(q.get("mood"))), "calm"), "moves": q.get("moves") is True})
        who, size = _id(x.get("who")), _id(x.get("size"))
        who = who if who in ids else "narrator"
        size = size if size in SIZES else "medium"
        if who != "narrator" and who not in [h["id"] for h in here] and size != "key":      # who speaks is seen
            here = [{"id": who, "pose": "stand", "mood": here[0]["mood"] if here else "calm", "moves": False}, *here]
        here.sort(key=lambda h: h["id"] != who)
        size = "wide" if not here and size != "key" else "two" if size == "medium" and len(here) == 2 and who == "narrator" else size
        out.append({"place": _id(x.get("place")) if _id(x.get("place")) in where else out[-1]["place"] if out else where[0], "light": next((v for v in ("day", "dusk", "night", "dawn", "storm") if v in _s(x.get("light")).lower()), out[-1]["light"] if out else "day"), "size": size, "on": here[:3],
                    "see": _s(x.get("see"), 320), "who": who, "say": re.sub(r"[*#«»\"“”]", "", _s(x.get("say"), 400)).strip(), "how": re.sub(r"[^\w ,.'’-]", " ", _s(x.get("how"), 70)).strip(), "sound": _s(x.get("sound"), 50)})
    return out


def faults(sh, want, said, keys, w) -> list:
    """what code alone finds wrong in a chapter"""
    import makhrej as M
    n, l = sum(SH.counted(s["say"]) for s in sh), []
    if len(sh) < 4:
        return ["far too few shots"]
    if n < want * .72:
        l.append(f"it has {n} words and needs {round(want)}: more happens between them, more is answered")
    if n > want * 1.35:
        l.append(f"it has {n} words, at most {round(want * 1.15)}: cut what one sees anyway")
    d = [s["say"] for i, s in enumerate(sh) if s["say"] and (M._norm(s["say"]) in said or M._norm(s["say"]) in [M._norm(q["say"]) for q in sh[:i]]) and SH.counted(s["say"]) > 3]
    if d:
        l.append("these sentences come twice: " + " / ".join(d[:4]))
    if w["kind"] in ("story", "other") and sum(s["who"] != "narrator" for s in sh if s["say"]) < .4 * sum(bool(s["say"]) for s in sh):
        l.append("the narrator talks too much: the people talk to each other")
    if sum(s["size"] == "key" for s in sh) > keys + 1:
        l.append(f"only {keys} key shots")
    import tongues
    lang = "ar" if w.get("tn") else w["lang"]
    other = [s["say"] for s in sh if SH.counted(s["say"]) > 4 and tongues.of(s["say"], lang) not in ("", lang)]
    if len(other) > len(sh) * .15:
        l.append(f"everything that is heard is {tongue(w)}: " + " / ".join(other[:3]))
    return l


def chapter(w, g, k, secs, past, last, said, keys, ask, tries=3) -> tuple:
    """-> (shots, what one knows now)"""
    want, best = secs * pace(w), None
    c, n = g["chapters"][k], len(g["chapters"])
    q = WRITE.format(ground=shown(g, k), past=past or "nothing yet, this is the beginning", last=last or "none", k=k + 1, n=n, name=c["name"], chapter=" ".join(f"{a} {c[b]}" for a, b in (("Now:", "begins"), ("He tries:", "does"), ("Against it:", "against"), ("At its end:", "turns"), ("Plant here, small and by the way:", "plants"), ("Here comes back:", "pays")) if c[b]),
                     secs=round(secs), words=f"{round(want * .9)} to {round(want * 1.1)}", least=round(secs / 6), most=round(secs / 3.6), lang_rule=f"Everything that is heard is {tongue(w)}.", model=MODEL, keys=keys, poses=", ".join(POSES), moods=", ".join(MOODS))
    more = ""
    for _ in range(tries):
        a = ask([{"text": q + more}], 8000, None)
        sh = shots_tidy(a, g)
        f = faults(sh, want, said, keys, w)
        if sh and (best is None or len(f) < len(best[0])):
            best = (f, sh, _s(a.get("knows"), 400))
        if not f:
            break
        more = "\n\nYou wrote it once, and this was wrong with it:\n" + "\n".join("- " + x for x in f) + "\nWrite the whole chapter again, right."
    if not best or len(best[1]) < 4:
        raise RuntimeError("no plan")
    k_ = 0
    for s in best[1]:                                                    # more key shots than the painter gives: they become ordinary ones
        k_ += s["size"] == "key"
        if s["size"] == "key" and k_ > keys:
            s["size"] = "full" if s["on"] else "wide"
    return best[1], best[2]


def book(w, secs, keys, ask, say_tn, on) -> dict:
    """the whole of it: the ground, every chapter, and read once more. keys: so many pictures of their own the painter can give"""
    import makhrej as M
    key, ask = (w["order"], secs), patient(ask)
    h = _half.get(key)
    if h is None:
        _half.clear()
        h = _half[key] = {"g": ground(w, secs, ask, on), "past": "", "last": "", "said": set(), "out": [], "k": 0}
    g, past, last, said, out, ls = h["g"], h["past"], h["last"], h["said"], h["out"], parts(secs)
    for k, d in list(enumerate(ls))[h["k"]:]:
        on(f"يكتب الفصل {k + 1} من {len(ls)}: «{g['chapters'][k]['name']}»")
        sh, knows = chapter(w, g, k, d, past, last, said, max(1, round(keys / len(ls))), ask)
        for s in sh:
            s["chapter"] = k
            said.add(M._norm(s["say"]))
        out += sh
        past = (past + f" {k + 1}. " + (knows or g["chapters"][k]["turns"]))[-2600:]
        last = " / ".join(f"{s['who']}: {s['say']}" for s in sh[-4:] if s["say"])[:700]
        h.update(past=past, last=last, k=k + 1)
    on("يقرا القصة الكل من الأول للآخر ويلوّج على اللي ما يركبش")
    again = 0
    for at in range(0, len(out), 130):                                   # as much as a brain keeps in its head
        a0 = max(0, at - 12)
        a = ask([{"text": READER.format(l="\n".join(f"{i + 1}. [{out[i]['place']}] {out[i]['who']}: {out[i]['say'] or '(' + out[i]['see'][:80] + ')'}" for i in range(a0, min(len(out), at + 130))), most=12)}], 3000, None)
        for x in a.get("lines") if isinstance(a, dict) and isinstance(a.get("lines"), list) else []:
            try:
                i = int(x["n"]) - 1
            except (TypeError, ValueError, KeyError):
                continue
            t = re.sub(r"[*#«»\"“”]", "", _s(x.get("say"), 400)).strip()
            if a0 <= i < len(out) and out[i]["say"] and t and .4 < SH.counted(t) / max(1, SH.counted(out[i]["say"])) < 2.2 and M._norm(t) not in said:
                out[i]["say"] = t
                again += 1
    if w.get("tn"):
        for s in out:
            s["say"] = say_tn(s["say"]) if s["say"] else ""
    _half.pop(key, None)
    return {**g, "shots": out, "again": again, "secs": secs}


CARRIED = """The order for a film, detail by detail:
{details}

And the film, line after line:
{l}

Is each detail in it? yes = one sees or hears it exactly as it was wanted; partly; no.
ONE JSON: {{"details":[{{"id":number,"is":"yes|partly|no","why":"at most 10 words"}}]}}"""


def carried(b, w, ask, skip) -> list:
    """every wish of the order against the finished script -> [{id, what, q, k, ok, how, why}]. skip: the kinds that aren't in a script (length, shape, music ...): they are carried out by the machine"""
    l = [d for d in w["details"] if d["k"] not in skip]
    text = "\n".join(f"{i + 1}. [{s['place']}, {s['light']}] {s['see'][:110]} | {s['who']}: {s['say']}" for i, s in enumerate(b["shots"]))
    a = ask([{"text": CARRIED.format(details="\n".join(f"{d['id']}. {d['what']}" for d in l), l=("Title: " + b["title"] + "\n" + "\n".join(f"- {c['id']}: {c['look']}" for c in b["cast"]) + "\n" + text)[:90000])}], 2500, None) if l else None
    got = {}
    for x in a.get("details") if isinstance(a, dict) and isinstance(a.get("details"), list) else []:
        if isinstance(x, dict) and str(x.get("id")).isdigit():
            got[int(x["id"])] = ({"yes": 1, "partly": .5, "no": 0}.get(str(x.get("is")).lower(), .5), _s(x.get("why"), 120))
    return [{"id": d["id"], "what": d["what"], "q": d.get("q", ""), "k": d["k"], **({"ok": 1, "how": "measured", "why": ""} if d["k"] in skip else {"ok": got[d["id"]][0], "how": "seen", "why": got[d["id"]][1]} if d["id"] in got else {"ok": .5, "how": "unsure", "why": ""})} for d in w["details"]]


ALTER = """The owner has read the plot of his film and wants something else:
<<<
{wish}
>>>
The film as it is:
{ground}
Change what he says and everything that follows from it, and nothing else: the ids stay, the number of chapters stays ({n}), what he doesn't speak of stays word for word.
ONE JSON: {{"ground":{{the whole ground with its changes, in the same form as this one: {form}}},"again":[the numbers of the chapters whose script has to be written again]}}"""


def changed(b, w, wish, ask, on) -> dict:
    """the owner's wish in a book that is there: only the chapters it touches are written again"""
    import makhrej as M
    ask = patient(ask)
    on("يبدّل اللي قلت عليه في الحبكة")
    n = len(b["chapters"])
    form = json.dumps({k: b[k] for k in ("title", "about", "cast", "places", "chapters", "music", "tune", "end")}, ensure_ascii=False)
    a = ask([{"text": ALTER.format(wish=wish[:1500], ground=shown(b), n=n, form=form)}], 8000, None)
    g = ground_tidy(a.get("ground"), n) if isinstance(a, dict) else None
    if not g:
        raise RuntimeError("no plan")
    ids, where = {c["id"] for c in g["cast"]}, {p["id"] for p in g["places"]}
    again = {int(k) - 1 for k in a.get("again") or [] if str(k).isdigit() and 0 < int(k) <= n}
    again |= {s["chapter"] for s in b["shots"] if s["place"] not in where or any(h["id"] not in ids for h in s["on"]) or s["who"] not in ids | {"narrator"}}      # who or what is gone can't be in the old script
    ls, past, last, said, out = parts(b["secs"]), "", "", set(), []
    keys = max(1, round(sum(s["size"] == "key" for s in b["shots"]) / n))
    for k in range(n):
        if k in again:
            on(f"يعاود يكتب الفصل {k + 1}: «{g['chapters'][k]['name']}»")
            sh, _ = chapter(w, g, k, ls[k], past, last, said, keys, ask)
            for s in sh:
                s["chapter"] = k
                s["say"] = M.tunis(s["say"]) if w.get("tn") and s["say"] else s["say"]
        else:
            sh = [s for s in b["shots"] if s["chapter"] == k]
        said |= {M._norm(s["say"]) for s in sh}
        out += sh
        past = (past + f" {k + 1}. " + g["chapters"][k]["turns"])[-2600:]
        last = " / ".join(f"{s['who']}: {s['say']}" for s in sh[-4:] if s["say"])[:700]
    return {**g, "shots": out, "again": len(again), "secs": b["secs"]}


def kit(b, room) -> dict:
    """what has to be painted for a book, the most needed first, never more than room: {"faces": portraits, "poses": {id: [pose]}, "busts": {id: [mood]}, "places": [(place, light)], "keys": [shot]}"""
    poses, busts, places, keys = {}, {}, {}, []
    for i, s in enumerate(b["shots"]):
        if s["size"] == "key":
            keys.append(i)
            continue
        places[(s["place"], s["light"])] = places.get((s["place"], s["light"]), 0) + 1
        for h in s["on"]:
            if s["size"] in ("medium", "close", "two"):
                busts.setdefault(h["id"], {})
                busts[h["id"]][h["mood"]] = busts[h["id"]].get(h["mood"], 0) + (2 if s["who"] == h["id"] else 1)
            else:
                p = "walk" if h["moves"] and h["pose"] not in ("run", "carry") else h["pose"]
                poses.setdefault(h["id"], {})
                poses[h["id"]][p] = poses[h["id"]].get(p, 0) + 1
    ids = [c["id"] for c in b["cast"] if c["id"] in poses or c["id"] in busts]
    left = room - len(ids)                                               # each one has his portrait
    order = []                                                           # (how much it is needed, what): sheets hold four poses or two faces
    for i in ids:
        l = sorted(poses.get(i, {}), key=lambda p: -poses[i][p])
        l = [q for p in l for q in ((p, STEP[p]) if p in STEP else (p,))]
        for k in range(0, len(l), 4):
            order.append((sum(poses[i].get(p, 0) for p in l[k:k + 4]) * (1.5 if not k else .8), "poses", i, l[k:k + 4]))
        m = sorted(busts.get(i, {}), key=lambda q: -busts[i][q])
        for k in range(0, len(m), 2):
            order.append((sum(busts[i][q] for q in m[k:k + 2]) * (2.2 if not k else 1), "busts", i, m[k:k + 2]))
    seen = set()
    for (p, li), n in sorted(places.items(), key=lambda x: -x[1]):
        order.append((n * (3 if p not in seen else .6), "place", p, li))      # the same place at another hour can be coloured
        seen.add(p)
    order += [(1.4, "key", i, None) for i in keys]
    order.sort(key=lambda x: -x[0])
    out = {"faces": ids, "poses": {}, "busts": {}, "places": [], "keys": []}
    for _, what, a, l in order[:max(0, left)]:
        if what == "place":
            out["places"].append((a, l))
        elif what == "key":
            out["keys"].append(a)
        else:
            out[what].setdefault(a, []).append(l)
    out["n"] = len(ids) + min(len(order), max(0, left))
    out["asked"] = len(ids) + len(order)
    return out
