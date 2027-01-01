"""📖 11.0 A film that has time, and that a stranger understands. Until now a painted film was told in one go and lasted a minute at most: nine scenes were pressed into it, people came and
went without a name, and nobody knew why anything happened. What is longer than FROM seconds is written here instead, and what makers of films have always done is done here as well:

  1 the story     scene by scene: who wants what, what stands in the way, what comes of it; each scene says what one must have understood when it is over
  2 the holes     somebody who hears it for the first time asks what he didn't understand, and the answers are built in before a single picture exists
  3 the scenes    each one is written by itself, shot by shot, with the whole film in view; its first shot takes us from the last place to this one
  4 the stranger  gets only what one sees and hears, no names and no plan, and says where he was lost; those sentences are written again. Short films go to him too
  5 the cards     whoever is new has his name under him once, a new place says where we are
  6 the pages     four different shots are painted on one page, as in a comic, and cut apart: four times as many pictures from the same free painter

A film that is asked for without a length gets the one that its story needs."""
import re

import cine_sound as CS
import makhrej_shots as SH

FROM = 70                                                                # from so many seconds on a film is written scene by scene
SCENE = 17.0                                                             # one scene takes about so many seconds
AT = ("Upper left", "Upper right", "Lower left", "Lower right")
_s, _id, counted = SH._s, SH._id, SH.counted

# ------------------------------------------------------------------ how long it has to be
_SCENE_N = re.compile(r"(?:(?:ال)?مشهد|scene|sc[èe]ne|لقطة|shot|plan|تابلو)\s*(?:n[°o]\s*|رقم\s*|#\s*)?(\d{1,2})\b|(?:^|\n)\s*(\d{1,2})\s*[.):\-–—]\s+\S", re.I)
_FIRST = ("الأول", "الاول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن", "التاسع", "العاشر")


def scenes_in(order) -> int:
    """how many scenes the order counts by itself: «Scene 1 ... Scene 9», «المشهد الثالث», a numbered list. 0 when it counts none"""
    import makhrej as M
    t = M.digits(str(order))
    l = {int(a or b) for a, b in _SCENE_N.findall(t)} | {max(1, i) for i, x in enumerate(_FIRST) if re.search(rf"(?:ال)?مشهد\s+{x}\b", t)}
    n = 0
    while n + 1 in l:
        n += 1
    return n if n > 2 else 0


def length(w, g=None) -> float:
    """the seconds of a painted film: what he asked for, or what its story needs so that one can follow it"""
    if w["hard"]["secs"]:
        return w["hard"]["secs"]
    k, n = w["kind"], scenes_in(w["order"])
    if n and k not in ("ad", "sport"):
        return float(min(240, max(FROM, round(n * SCENE))))
    if k in ("story", "other") and len(w["order"].split()) > 110:        # he has thought a lot about it: it isn't told in a breath
        return 150.0
    short = (g or {}).get("secs") or 0
    return float({"story": 110, "explain": 75, "other": 60, "poem": 40}.get(k) or short or 24)


def short_of(w) -> str:
    """he asked for a length in which nobody can follow so many scenes: what to say so that it gets better, or nothing"""
    n, s = scenes_in(w["order"]), w["hard"].get("asked_secs") or 0
    if not n or not s or n * 11 <= s or w["kind"] in ("ad", "sport"):
        return ""
    m = max(2, min(5, round(n * SCENE / 60)))
    return f"القصّة فيها {n} مشاهد، و{s:g} ثانية شويّة عليها باش تتفهم. قول «بدّل: خلّيه {m} دقايق»."


# ------------------------------------------------------------------ the story
STORY = """You tell a story as a film of {secs:g} seconds to somebody who has never heard of it, who sees it once and can't ask. First only what happens, scene by scene; the single pictures come later. The order:
<<<
{order}
>>>
Its wishes, numbered:
{details}
{facts}{idea}{help}The film has {n} scenes. One scene = one place, one time, one thing that happens. {own}
1. The first scene shows who it is about, by name, in an ordinary moment, and what he wants more than anything. The second or third one brings the trouble.
2. Each scene happens BECAUSE of the one before: between two scenes one can say «so» or «but», never only «and then».
3. Whoever or whatever is new is explained in the scene in which it comes: somebody says its name, and what it is to the hero. A magic thing has ONE rule, and somebody says it in one plain sentence before it is needed: what it does and what it costs.
4. At most {cast} people in the whole film. One wish, one trouble, one decision. What nobody could follow in this time is left out, unless the order asks for it.
5. The hard decision comes at four fifths: one sees who decides and hears why. The last scene shows how it ended for everybody we met, and what has changed since the first.
{kind}
ONE JSON: {{"title":"1 to 5 words, {lang}","cast":[{{"id":"one English word","name":"how the others call him, {lang}","is":"who he is, 1 to 4 words, {lang}, as «the watchmaker» or «her little brother»","look":"15 to 30 words in English: what it is, age, face, hair or fur, clothes with their colours, one odd detail, fully dressed, as one sees him the first time","voice":"one of {voices}"}}],
"places":[{{"id":"one English word","name":"1 to 4 words as they stand on a card, {lang}","look":"the place in 10 to 20 words, English"}}],"music":"{music}","tune":"how the music of this film sounds: instruments, tempo, feeling, what changes at the turn, 12 to 30 words in English, no name of anybody","end":"the last words on the screen, at most 6 words, {lang}, they land the point",
"scenes":[{{"place":"id","light":"the time of day and where the light comes from, English","when":"how it follows the scene before, {lang}: «the same minute», «one hour later», «ten years before»","who":["id"],"what":"what happens, step by step, as one sees it, 25 to 50 words, English","so":"because of what in the scene before, at most 14 words, English","know":"the ONE thing that one must have understood when this scene is over, one plain sentence, English","lines":["id: what he says, {lang}"],"does":[numbers of the wishes]}}]}}
lines = 1 to 4 sentences that they say to each other here, 3 to 12 words each, the way one really talks; words that the order gives are taken letter by letter."""
OWN = "The order counts its own scenes: all of them come, in its order, with its own words. What joins two of them so that one can follow belongs into them. "
HOLES = """Somebody wants to film this story. You hear it for the first time, you know nothing else, and you are honest about what you don't understand:
{l}
Where does a viewer get lost? Who is that, and what is he to the others? What is this thing, where does it come from, what does it do? Why does he do that now, and not the simple thing? What did it cost him? How did they get from there to here?
ONE JSON: {{"holes":[{{"scene":number,"question":"at most 16 words","add":"one plain sentence in English: what has to be seen or said in this scene so that nobody asks that"}}]}}, the worst first, at most 6, an empty list when all of it is clear."""
SHOTS = """You write one scene of a film, shot by shot, in exact English pictures. The whole film in short, so that you know where you are:
{all}

Now scene {i} of {n}. What happens: {what}
Why: {so}. When: {when}. Where: {place}. Light: {light}.
When it is over one has understood: {know}
What they say here, word for word, each in a shot of its own in which one sees the face of the one who talks: {lines}
{before}
Who is in the film, use these ids: {cast}
The places, use these ids: {places}
Exactly {k} shots. {first}
How it gets good. Obey every line:
{craft}
{kind}
10. Somebody who only listens understands it, and somebody who only looks understands it. The narrator calls people by their names, and says in plain words what has to be understood. A thing that matters is shown from near and named in the same shot.
11. Every "see" stands alone: who is there (by the id), where he stands, what he does now. Two shots side by side never show the same.
All "say" of this scene together have {words} words, {lang}. At most one shot has an empty "say". No sentence comes twice.
The form, from ANOTHER film: {model}
who = narrator or an id. {how}{sounds}
ONE JSON: {{"shots":[{k} shots in this form]}}. Then stop."""
STRANGER = """You have seen a film, once. This is all that you saw and heard, shot by shot. You know nobody in it, you have read nothing about it:
{l}
ONE JSON: {{"story":"what happened, told again in 4 to 8 sentences, English; where you only guess, write GUESS","lost":[{{"shot":number,"question":"what you didn't understand there: who is that, where are we now, why does he do it, what is this thing, what has changed; at most 16 words"}}]}}: what hindered you most comes first, at most 8; an empty list when all of it was clear."""
AUTHOR = """You wrote this film. What it has to tell:
{plot}

A stranger has seen it, and this is what he asks:
{asks}

Its sentences, with the one who says them and what one sees meanwhile:
{l}

Answer him inside the film: write some of the narrator's sentences again, so that the next stranger doesn't ask. Say the name, say who it is, say where and when we are, say why. Plainly and warmly, as one tells it to a friend; it never sounds like a manual, and nothing that comes later is given away. The answer stands in the shot that he asks about, or in the one before it. At most {most} sentences change, each has at most {per} words. What the people of the film say themselves isn't touched, and words between « » in the order stay: {quotes}. Everything is {lang}.
ONE JSON: {{"lines":[{{"n":number,"say":"the new sentence"}}]}}"""


def size(secs, lang, talks=True) -> dict:
    """how many scenes, shots and words"""
    z = SH.size(secs, lang, talks)
    return {**z, "scenes": max(4, min(16, round(secs / SCENE)))}


def shares(n, k) -> list:
    """n shots on k scenes, in fours: that is how many one page has. The second one, the turn and the end get more first"""
    l, like = [4] * k, [1, round(k * .8) - 1, k - 1, round(k * .5), *range(k)]
    for i in like * 3:
        if sum(l) + 4 > n + 1:
            break
        if 0 <= i < k and l[i] == min(l[j] for j in like if 0 <= j < k):
            l[i] += 4
    return l


def _lines(x) -> list:
    """["nour: «...»"] -> [(who, what)]"""
    out = []
    for q in x if isinstance(x, list) else [x] if x else []:
        m = re.match(r"\s*([^\W\d_][\w' -]{0,30}?)\s*:\s*(.+)", _s(q, 260))
        if m:
            out.append((_id(m[1]), m[2].strip(" «»\"“”")))
    return out


def story(w, f, g, ask, M, secs, z, on, keep=None) -> dict | None:
    """the order -> {title, cast, places, scenes ...}, with the holes of the story closed"""
    import makhrej_idea as MI
    import makhrej_tales as MT
    on("نكتبو القصّة مشهد بمشهد: شكون، شنوّة يحبّ، وعلاش")
    own, lang = scenes_in(w["order"]), M.tongue(w)
    at = w["hard"]["spans"] if len(w["hard"]["spans"]) > 2 else []
    own = len(at) or own
    n = max(3, min(16, own)) if own else z["scenes"]
    facts = f"The facts. Nothing else is said as true:\n{f['text'][:3000]}\n" if f["text"] else ""
    idea = f"The film has its idea already, carry it out: {g['idea']}\n" + (f"The first sentence that is heard, exactly: «{g['hook']}»\n" if g.get("hook") else "") + (f"\"end\", exactly: «{g['last']}»\n" if g.get("last") else "") if g.get("idea") else ""
    if keep:                                                             # only its length changes: the same people in the same places
        idea += "The film exists already and only its length changes: the same story, and exactly these people and places, letter by letter: " + str({q: keep.get(q) for q in ("title", "cast", "places", "end")})[:3600] + "\n"
    help_ = MT.help_(w)
    q = STORY.format(secs=secs, order=w["order"][:6000], details="\n".join(f"{x['id']}. {x['what']}" + (f" («{x['q']}»)" if x["k"] in ("text", "say") and x["q"] and x["q"] not in x["what"] else "") for x in w["details"] if x["k"] not in ("camera", "cut", "time", "length", "shape")), facts=facts, idea=idea,
                     help=help_ + "\n" if help_ else "", n=f"{n}" + (" (" + ", ".join(f"scene {i + 1} from {x:g} to {y:g} s" for i, (x, y) in enumerate(at[:16])) + ")" if at else ""), own=OWN if own else "", cast=SH.MOST_CAST, kind=SH.KIND.get(w["kind"], SH.KIND["other"]), lang=lang, voices=", ".join(MI.VOICES), music="|".join(CS.KINDS))
    a = None
    for _ in range(2):
        a = ask([{"text": q}], 2200 + 330 * n, None)
        l = [x for x in (a.get("scenes") if isinstance(a, dict) and isinstance(a.get("scenes"), list) else []) if isinstance(x, dict) and counted(x.get("what")) > 6]
        if len(l) >= max(3, n * .6) and isinstance(a.get("cast"), list) and a["cast"]:
            break
    else:
        return None
    a["scenes"] = l[:16]
    on("واحد ما يعرفش القصّة يقراها ويقول شنوّة ما فهمش")
    h = ask([{"text": HOLES.format(l=plot(a["scenes"]))}], 900, None)
    for x in (h.get("holes") if isinstance(h, dict) and isinstance(h.get("holes"), list) else [])[:6]:
        i = int(x["scene"]) - 1 if isinstance(x, dict) and str(x.get("scene")).isdigit() else -1
        if 0 <= i < len(l) and counted(x.get("add")) > 3:
            l[i]["know"] = _s(l[i].get("know"), 240).rstrip(".") + ". " + _s(x["add"], 200)
    return a


def plot(l) -> str:
    return "\n".join(f"{i + 1}. [{_s(x.get('place'), 30)}; {_s(x.get('when'), 60)}] {_s(x['what'], 420)}" + (f" Why: {_s(x['so'], 120)}." if _s(x.get("so")) else "") + "".join(f" {_s(q, 160)}" for q in (x.get("lines") if isinstance(x.get("lines"), list) else [])) for i, x in enumerate(l))


def write(w, f, g, ask, d, M, on, secs, keep=None) -> dict | None:
    """the order -> the book of a longer film (as makhrej_shots.write gives it), or None: then it is told in one go as before"""
    talks = w["hard"]["voice"] != "none" and g.get("talks", 1) != 0
    z = size(secs, w["lang"], talks)
    a = story(w, f, g, ask, M, secs, z, on, keep)
    if not a:
        return None
    l, lang = a["scenes"], M.tongue(w)
    k, at = shares(z["n"], len(l)), w["hard"]["spans"]
    if len(at) == len(l):                                                # he gave each scene its time
        k = [max(2, min(12, round((b_ - a_) / SH.PACE))) for a_, b_ in at]
    frame = SH.tidy({**a, "shots": [{"place": x.get("place"), "see": x["what"], "say": f"x{i}", "cast": x.get("who")} for i, x in enumerate(l)]}, w)
    if not frame:
        return None
    cast, places = frame["cast"], frame["places"]
    if not _s(a.get("end")):
        a["end"] = next((q for q in reversed(w["hard"]["quotes"]) if len(q.split()) < 8), "")
    short, model = "\n".join(f"{i + 1}. {_s(x['what'], 170)}" for i, x in enumerate(l)), "{" + SH.MODEL[SH.MODEL.index('"shots"'):SH.MODEL.rindex('"end"')].strip().rstrip(",") + "}"
    who, out, gaps = "; ".join(f"{c['id']}" + (f" ({c['name']}{', ' + c['is'] if c.get('is') else ''})" if c.get("name") else "") + f": {c['look']}" for c in cast), [], 0
    for i, x in enumerate(l):
        on(f"نكتبو المشهد {i + 1} من {len(l)}")
        said = _lines(x.get("lines"))
        per = (round(z["words"][0] * k[i] / sum(k)), round(z["words"][1] * k[i] / sum(k)))
        first = ("It is the first scene: the first picture and the first sentence make one ask something, and after two shots one knows who this is, by name, and what he wants." if not i else
                 f"Shot 1 shows from far where we are now, and the narrator takes us there from the scene before: where, when ({_s(x.get('when'), 60) or 'right after it'}) and why.") + (" It is the last scene: one sees how it ended for each of them; the very last shot is quiet, and nothing comes after it." if i == len(l) - 1 else "")
        place = next((p for p in places if p["id"] == _id(x.get("place"))), places[0] if places else {"id": "", "look": ""})
        q = SHOTS.format(all=short, i=i + 1, n=len(l), what=_s(x["what"], 460).rstrip("."), so=_s(x.get("so"), 140) or "it is the beginning", when=_s(x.get("when"), 80) or "right after it", place=f"{place['id']}, {place['look']}", light=_s(x.get("light"), 120) or "as it fits", know=_s(x.get("know"), 460) or "what has happened",
                         lines="; ".join(f"{b} says: «{t}»" for b, t in said) or "nobody has a fixed sentence", before=f"The last picture was: {_s(out[-1].get('see'), 200)}. The last sentence was: «{_s(out[-1].get('say'), 160)}»" if out else "", cast=who, places="; ".join(f"{p['id']}: {p['look']}" for p in places),
                         k=k[i], first=first, craft=SH.CRAFT, kind=SH.KIND.get(w["kind"], SH.KIND["other"]), words=f"{per[0]} to {per[1]}" if talks else "no", lang=lang, model=model, how=SH.HOW, sounds=SH.HEARD)
        got = []
        for _ in range(2):
            r = ask([{"text": q}], 300 * k[i] + 400, None)
            got = [s for s in (r.get("shots") if isinstance(r, dict) and isinstance(r.get("shots"), list) else []) if isinstance(s, dict) and counted(s.get("see")) > 4][:k[i]]
            if len(got) >= max(2, k[i] * .6):
                break
        if len(got) < 2:                                                 # nobody wrote it: what happens is seen, and what they say is heard
            gaps += 1
            got = [{"see": _s(x["what"], 300), "cast": x.get("who"), "frame": ("wide", "medium", "close", "over")[j % 4], "who": b, "say": t} for j, (b, t) in enumerate(said or [("narrator", "")])]
            if gaps > len(l) / 3:
                return None
        for j, s in enumerate(got):
            s["place"], s["light"] = _id(s.get("place")) if _id(s.get("place")) in [p["id"] for p in places] and _id(s.get("place")) != place["id"] and re.search(rf"\b{re.escape(_id(s.get('place')).replace('_', ' '))}\b", str(s.get("see")).lower()) else place["id"], _s(x.get("light"), 120) or s.get("light")
            s["does"], s["act"], s["own"] = [], i + 1, any(M._norm(t) == M._norm(s.get("say")) for _, t in said) or None
        for n in [int(v) for v in x.get("does") or [] if str(v).isdigit()] if isinstance(x.get("does"), list) else []:      # which shot of the scene carries out the wish: the words say it
            b = M._bag(next((q["what"] for q in w["details"] if q["id"] == n), ""))
            if b:
                j = max(range(len(got)), key=lambda j: len(b & M._bag(f"{got[j].get('see')} {got[j].get('say')}")))
                got[j]["does"].append(n)
        out += got
    have = {n for s in out for n in s["does"]}
    for q in w["details"]:                                               # a wish that no scene took is looked for everywhere
        if q["id"] not in have and q["k"] not in M.GLOBAL | {"camera", "cut", "time"}:
            b = M._bag(q["what"])
            j = max(range(len(out)), key=lambda j: len(b & M._bag(f"{out[j].get('see')} {out[j].get('say')} {out[j].get('light')}")))
            if len(b & M._bag(f"{out[j].get('see')} {out[j].get('say')} {out[j].get('light')}")) >= .5 * max(1, len(b)):
                out[j]["does"].append(q["id"])
    b = SH.tidy({**a, "cast": [*cast], "places": places, "shots": out}, w, g)
    if not b or len(b["shots"]) < max(6, .5 * sum(k)):
        return None
    b.pop("guess", None)
    b = SH.doctored(b, w, secs, ask, M, plot(l), on)
    b = clear(b, w, ask, M, on, plot(l))
    b["acts"] = [{"when": _s(x.get("when"), 40)} for x in l]
    return b


# ------------------------------------------------------------------ the stranger
def head(look) -> str:
    """«a slim young woman with short black hair, a green cloak» -> «slim young woman»"""
    t = re.split(r"\s+(?:with|wearing|in|who|made of|whose|dressed)\b|[,;:(]", _s(look, 260))[0].strip(" .")
    return " ".join(re.sub(r"^(?:an?|the|one)\s+", "", t, flags=re.I).split()[:7]) or "figure"


def unnamed(b, t) -> str:
    """the same sentence for somebody who doesn't know the names"""
    for c in b["cast"]:
        t = re.sub(rf"\b(?:the )?{re.escape(c['id'])}\b|\b(?:the )?{re.escape(c['id'].replace('_', ' '))}\b", "the " + head(c["look"]), t, flags=re.I)
    return t


def clear(b, w, ask, M, on, plot_="", turns=2) -> dict:
    """a stranger sees the film, and what he didn't understand is said in it"""
    sh = b["shots"]
    if w["hard"]["voice"] == "none" or not any(s["say"] for s in sh):
        return b
    who = lambda s: "a voice that tells" if s["who"] == "narrator" else "the " + next((head(c["look"]) for c in b["cast"] if c["id"] == s["who"]), "voice")  # noqa: E731
    for turn in range(turns):
        on("واحد غريب يتفرّج في القصّة ويقول وين ضاع")
        r = ask([{"text": STRANGER.format(l="\n".join(f"{i + 1}. one sees: {_s(unnamed(b, s['see']), 230)} | {who(s)}: «{s['say']}»" if s["say"] else f"{i + 1}. one sees: {_s(unnamed(b, s['see']), 230)}" for i, s in enumerate(sh)))}], 1100, None)
        asks = [(int(x["shot"]), _s(x.get("question"), 140)) for x in (r.get("lost") if isinstance(r, dict) and isinstance(r.get("lost"), list) else []) if isinstance(x, dict) and str(x.get("shot")).isdigit() and 1 <= int(x["shot"]) <= len(sh) and counted(x.get("question")) > 2][:8]
        b["lost"] = [*b.get("lost", []), len(asks)]
        if len(asks) < (1 if not turn else 3):
            break
        on(f"نوضّحو {len(asks)} حوايج في القصّة")
        quotes = [q for q in w["hard"]["quotes"] if len(q.split()) > 1]
        a = ask([{"text": AUTHOR.format(plot=plot_ or "\n".join(f"{i + 1}. {_s(s['see'], 160)}" for i, s in enumerate(sh)), asks="\n".join(f"- shot {i}: {q}" for i, q in asks), l="\n".join(f"{i + 1}. {s['who']}: «{s['say']}» (one sees: {_s(s['see'], 100)})" for i, s in enumerate(sh)), most=min(10, len(asks) + 2), per=18,
                                        quotes=" | ".join(quotes[:12]) or "none", lang=M.tongue(w))}], 120 * len(asks) + 500, None)
        n = 0
        for x in a.get("lines") if isinstance(a, dict) and isinstance(a.get("lines"), list) else []:
            i = int(x["n"]) - 1 if isinstance(x, dict) and str(x.get("n")).isdigit() else -1
            t = re.sub(r"[*#«»\"“”]", "", _s(x.get("say"), 320)).strip() if isinstance(x, dict) else ""
            if not 0 <= i < len(sh) or sh[i]["who"] != "narrator" or not 3 <= counted(t) <= 24 or any(M._norm(q) in M._norm(sh[i]["say"]) and M._norm(q) not in M._norm(t) for q in quotes):
                continue
            if any(M._norm(t) == M._norm(s["say"]) for s in sh):
                continue
            sh[i]["say"], n = t, n + 1
        if not n:
            break
    return b


# ------------------------------------------------------------------ the cards
def cards(p, w) -> int:
    """his name under somebody when one sees him for the first time, the place where a scene opens somewhere else: a film that lasts doesn't let one guess. -> how many"""
    sc, n, was, met, last, due = p["scenes"], 0, None, set(), -9, ""
    if w["hard"].get("caps") == "none" or any(d["k"] == "avoid" and re.search(r"text|title|name|كتاب|عنوان|أسماء", (d["what"] + d["q"]).lower()) for d in w["details"]):
        return 0
    names = {c["id"]: c for c in p["cast"] if c.get("name") and len(c["name"]) <= 22 and sum(c["id"] in s["cast"] for s in sc) > 1}
    where = {x["id"]: x.get("name", "") for x in p["places"]}
    for i, s in enumerate(sc):
        if s["place"] != was:                                            # right after a name there is no room for it: then it stands in the next shot there
            due = where.get(s["place"], "") if i and len(where.get(s["place"], "")) <= 30 else ""
        was = s["place"]
        if s.get("near") or s["signs"]:
            continue
        one = next((c for c in s["cast"] if c in names and c not in met), None)
        if one and (len(s["cast"]) == 1 or s["who"] == one) and s["frame"] not in ("wide", "detail", "high") and i - last > 1:
            s["signs"], last, n = [{"k": "lower", "v": names[one]["name"], "sub": names[one].get("is", "")}], i, n + 1
            met.add(one)
        elif due and i - last > 1:
            s["signs"], last, n, due = [{"k": "place", "v": due}], i, n + 1, ""
    return n


# ------------------------------------------------------------------ the pages
PAGE = "One sheet with four different pictures from one animated film, two above and two below, all of the same size, edge to edge, no gap, no border. Each picture is one shot of its own, seen from another place and another distance, with only those in it that are named for it. {cells} Everybody keeps his own face, hair and clothes of his reference image in every picture, nobody wears the clothes of somebody else. {where}{stuff}. Every picture is finished and clean, {low} every person has two arms and two hands. No text, no letters, no numbers, no speech balloons."
CAST = "One sheet with four separate pictures, two above and two below, all of the same size, edge to edge, no gap, no border. In each picture one single character, seen whole from head to feet, from the front, relaxed, looking at us, alone on a plain light grey ground. {cells} Nobody is in two pictures. {stuff}. No text, no letters, no numbers."


def called(c, n) -> str:
    """how somebody is named inside a page, so that his clothes don't go to his neighbour: «the old man of reference image 2 (a long white beard, round glasses, a red cap)»"""
    h = head(c["look"])
    rest = _s(c["look"], 260)
    rest = re.sub(r"^\W*(?:with|wearing|in|made of)?\s*", "", rest[rest.lower().find(h.lower()) + len(h):]).strip(" ,.;")
    return f"the {h} of reference image {n}" + (f" ({' '.join(rest.split()[:22]).rstrip(',;')})" if rest else "")


def cell(p, s, refs, fix="", alone=True) -> str:
    """one shot of a page in the painter's words"""
    t, seen = _s(s["see"], 420), set()
    for c in p["cast"]:
        if c["id"] not in s["cast"]:
            continue
        def one(m, c=c):
            first = c["id"] not in seen
            seen.add(c["id"])
            return (called(c, refs.index(c["id"]) + 1) if first and c["id"] in refs else "the " + head(c["look"])) + (m[1] or "")
        t = re.sub(rf"\b(?:the )?(?:{re.escape(c['id'])}|{re.escape(c['id'].replace('_', ' '))})('s|’s)?\b", one, t, flags=re.I)
    more = [called(c, refs.index(c["id"]) + 1) if c["id"] in refs else "the " + head(c["look"]) for c in p["cast"] if c["id"] in s["cast"] and c["id"] not in seen]
    place = "" if alone else next((x["look"].rstrip(".") for x in p["places"] if x["id"] == s["place"]), "")
    return f"{SH.FRAMES[s['frame']][0]}: {t.rstrip('. ')}." + (f" With {' and '.join(more)}." if more else "") + (f" {_s(fix, 200).rstrip('.')}." if fix else "") + (f" It is here: {place}, {s['light'].rstrip('.')}." if place else "")


def pages(sc, todo) -> list:
    """which shots are painted together: four of one place and one light where there are four; what is left over goes together in the order of the film. At most four people on one page, the painter looks at no more"""
    out, rest, by = [], [], {}
    who = lambda l: {c for i in l for c in sc[i]["cast"][:3]}  # noqa: E731

    def fill(l, left):
        now = []
        for i in l:
            if len(who([*now, i])) > 4:
                left.append(now)
                now = []
            now.append(i)
            if len(now) == 4:
                out.append(now)
                now = []
        if now:
            left.append(now)
    for i in todo:
        by.setdefault((sc[i]["place"], sc[i]["light"]), []).append(i)
    for l in by.values():
        fill(l, rest)
    last = []
    fill(sorted(i for l in rest for i in l), last)
    return sorted(out + last, key=min)


def page(p, l, fix=None) -> tuple:
    """(the words for the painter, who has to be shown to him, which shot is where)"""
    sc, fix = p["scenes"], fix or {}
    at = (l * 4)[:4]                                                     # two or three shots: some are painted twice, and the better one stays
    refs = [c["id"] for c in p["cast"] if c["id"] in p["faces"] and any(c["id"] in sc[i]["cast"] for i in l)][:4]
    alone = len({(sc[i]["place"], sc[i]["light"]) for i in l}) == 1
    look = next((x["look"].rstrip(".") for x in p["places"] if x["id"] == sc[l[0]]["place"]), "")
    low = {"9:16": "the faces are in its upper two thirds,", "4:5": "the faces are in its upper two thirds,"}.get(p["ratio"], "its lowest fifth is calm,")
    return PAGE.format(cells=" ".join(f"{a}: {cell(p, sc[i], refs, fix.get(i, ''), alone)}" for a, i in zip(AT, at)), where=f"Place: {look}. Light: {sc[l[0]]['light'].rstrip('.') or 'as it fits'}. " if alone and look else "", stuff=p["stuff"].rstrip("."), low=low), refs, at


def paint_pages(p, M, on, todo, fix=None, seed=0) -> tuple:
    """({shot: its small picture}, {shot: a second one}). Four shots for the price of one picture"""
    from concurrent.futures import ThreadPoolExecutor

    import toon
    from PIL import Image
    l, sc, done, out, spare = pages(p["scenes"], todo), p["scenes"], [0], {}, {}

    def one(x):
        words, refs, at = page(p, x, fix)
        for k in (0, 1):
            b = SH._sheet(M, words, p["ratio"], [p["faces"][i] for i in refs], p["seed"] + 17 * (x[0] + 1) + seed + 401 * k, "; ".join(sc[i]["see"].replace("_", " ") for i in x))
            if not b:
                return None
            im = SH._image(b)
            if toon.four(im):
                done[0] += len(x)
                on(f"نرسمو اللقطات: {done[0]} من {len(todo)}", b)
                return at, [Image.fromarray(q) for q in toon.cells(im)]
            print("[director] a page that isn't one:", x, flush=True)
        return None
    with ThreadPoolExecutor(SH.AT_ONCE) as ex:
        for r in ex.map(one, l):
            for i, im in zip(*r) if r else ():
                (spare if i in out else out)[i] = im
    return out, spare


def portraits(p, todo, M) -> dict:
    """three or four characters on one page -> {id: JPEG}; empty when it didn't become one"""
    import toon
    from PIL import Image
    l = (todo * 4)[:4]
    b = SH._sheet(M, CAST.format(cells=" ".join(f"{a}: {c['look'].rstrip('.')}." for a, c in zip(AT, l)), stuff=p["stuff"].rstrip(".")), "1:1", [], p["seed"], "; ".join(c["look"] for c in todo))
    im = SH._image(b) if b else None
    if im is None or not (toon.four(im) or toon.free(im)):
        return {}
    return {c["id"]: SH._bytes(Image.fromarray(q), 94) for c, q in reversed(list(zip(l, toon.cells(im))))}
