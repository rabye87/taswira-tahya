"""🎬 10.3 The painted film: a story, an advert, an explanation told shot by shot like a real film, all of it from one hand. makhrej.py comes here when the owner's
free painter (cloud.py) has pictures left for today; without it the film is made the old way.

  1 the book    who is in it (each with one exact look), where it plays, and the film shot by shot: one sentence, one picture that shows this very sentence. 11.0 What lasts longer than a
                minute is first a story of scenes, which a stranger reads, and then written scene by scene (makhrej_acts.py)
  2 the doctor  reads it like a stranger: a sentence whose picture shows something else, a moment that nobody sees, an ending that gives nothing. The book is repaired
  3 the cast    each one is painted once on a plain ground; this portrait is shown to the painter in every shot in which he is, so he stays himself
  4 the shots   four on one page, in one material: each shot has a picture of its own, and the day's free pictures are enough for that
  5 the eye     looks at every shot beside the portraits: does it show its sentence, is it he, is something wrong? What is weak is painted again and the better one stays
  6 the move    every shot gets four drawings of its movement, a long one eight (toon.py)
  7 the voices  each one his own. The film is as long as what is said: nobody waits in silence, nothing comes after the end

What a good film needs is written down here (CRAFT, KIND, MODEL), so that a small free brain makes one too: nobody else is asked, no paid service, no other AI than the free ones."""
import io
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

import cine as C
import cine_sound as CS
import soundlab as SL

MOST_SHOTS, MOST_CAST, PACE = 100, 6, 3.3                                 # one picture for about so many seconds
MOST_SECS = 300                                                          # 11.0 five minutes painted in one go; what is longer is made by saga.py
AT_ONCE = 4                                                              # the bridge takes four questions at a time
LEAST = 8                                                                # with fewer pictures left today the film is made the old way


class NoPaint(Exception):
    """The free painter can't be had: the film is made the old way."""


# ------------------------------------------------------------------ what it is painted with
# 10.7 «أعطيني» (give me) has the word for clay in it and «النوار» are flowers in Tunis: short words count only when they stand alone, and what may speak of a thing in the story («باب قديم») only beside a word like style
STYLES = {   # name: (what the painter is told, which words of an order mean it)
    "storybook": ("Full-bleed storybook illustration in gouache and coloured pencil, rich shadows, warm rim light, cinematic composition", r"story ?book|picture book|children'?s book|illustrat|fairy ?tale|gouache|قص[ةص] أطفال|رسوم أطفال|حكاي"),
    "animation": ("A frame of a big-studio 3D animated feature film, expressive characters with large eyes, soft global illumination, volumetric light, rich textures, shallow depth of field", r"\b3 ?d\b|pixar|disney|dreamworks|animated (?:film|movie|feature)|cartoon|كرتون|كارتون|dessin anim|أنيميشن"),
    "anime": ("A frame of a hand-drawn anime feature film, painted watercolour backgrounds, clean ink lines, soft cel shading, luminous sky and light", r"anime|ghibli|manga|أنمي|انمي"),
    "film": ("A still from a feature film shot on 35mm, natural light, shallow depth of field, real skin and real materials, fine grain, restrained colour grade", r"cinemat|realis|photo ?real|live.action|\b35 ?mm|movie|سينمائ|واقعي|حقيقي|r[ée]alist"),
    "clay": ("A frame of a stop-motion film, plasticine figures with fingerprints in them, a handmade miniature set, soft studio light, shallow depth of field", r"clay|plasticine|stop.?motion|(?<![\wً-ْ])(?:ب?ال|لل|ب)?طين(?![\wً-ْ])|صلصال|p[âa]te [àa] modeler"),
    "felt": ("A scene made of needle-felted wool, handmade miniature set, macro lens, soft window light", r"\bfelt|wool|(?<![\wً-ْ])(?:ب?ال|لل|ب)?صوف(?![\wً-ْ])|لباد"),
    "diorama": ("A handmade paper diorama photographed as a miniature set, layers of cut card, real soft shadows, warm light from behind", r"paper.?cut|papercraft|diorama|origami|cut paper|ورق"),
    "comic": ("A full-bleed panel of a ligne claire comic, even ink outlines, flat colours, wide clear shapes, dramatic composition", r"comic|bande dessin|\bbd\b|graphic novel|كوميكس|قصص مصور"),
    "flat": ("A flat vector illustration, bold simple shapes, a small harmonious palette, soft gradients, generous empty space, modern editorial design", r"\bflat\b|vector|2 ?d\b|minimal|infographic|فلات|(?:ستيل|ستايل|أسلوب|رسم|تصميم)\s+(?:ال)?بسيط(?![\wً-ْ])"),
    "watercolor": ("A loose watercolour painting on white paper, wet edges, glowing washes, a few exact ink lines, much light", r"water ?colou?r|aquarelle|ألوان مائية|مائي"),
    "oil": ("An oil painting with thick visible strokes, one strong light, deep warm shadows, old-master composition", r"\boil\b|van gogh|impressionis|لوحة زيتية|زيتي|peinture"),
    "noir": ("A black and white film noir still, one hard lamp, long shadows, smoke, wet streets", r"noir|black and white|أبيض و ?أسود|(?:ستيل|ستايل|أسلوب|فيلم|film)\s+(?:ب?ال|لل|ب)?نوار(?![\wً-ْ])"),
    "photo1970": ("A found photograph from the 1970s, faded colour, slight blur, direct flash, real people caught unposed", r"vintage|retro|70s|1970|(?:تصوير[ةه]|تصاور|صور[ةه]?|فيلم|ستيل|ستايل|أسلوب)\s+(?:ال)?قديم[ةه]?(?![\wً-ْ])|ريترو"),
    "ink": ("A black ink drawing with one accent colour, dry brush, strong contrast, much empty paper", r"\bink\b|sketch|charcoal|حبر|sumi")}
FITS = {"story": ("storybook", "animation", "anime"), "ad": ("film", "animation"), "poem": ("anime", "oil", "film"), "sport": ("film", "comic"), "explain": ("flat", "animation", "diorama"), "other": ("film", "animation", "storybook")}
WHOLE = "One single continuous picture that fills the whole frame to its edges. No border, no frame, no split screen, no text, no letters."
PLACE_FOR = {"9:16": "Tall picture: the faces are in the upper two thirds; the lowest quarter is calm, only ground, cloth or shadow.", "4:5": "The faces are in the upper two thirds; the lowest fifth is calm.", "1:1": "The lowest fifth is calm, without faces.", "16:9": "The lowest fifth is calm, without faces."}

FRAMES = {   # framing: (what the painter is told, how the camera goes)
    "wide": ("Wide establishing shot, the figures are small in a large place, something dark and near at the edge gives depth", ("push", "left", "right", "rise")),
    "full": ("Full shot, the figures are seen from head to feet", ("push", "left", "follow")),
    "medium": ("Medium shot at eye level, the figures from the waist up", ("push", "right", "left")),
    "close": ("Close-up, one face fills most of the frame, the eyes are sharp, the background is soft", ("push", "hold", "pull")),
    "over": ("Over-the-shoulder shot, one figure from behind large and dark at the edge, the other one in the light", ("right", "left", "push")),
    "low": ("Low angle shot from near the ground, the figure towers above us", ("rise", "push")),
    "high": ("High angle shot from above, the figure looks small", ("drop", "pull")),
    "detail": ("Extreme close-up of one single thing, everything else is soft", ("push", "hold"))}

# ------------------------------------------------------------------ what a good film needs
CRAFT = """1. One shot = one sentence = one picture of exactly this moment. The picture shows WHO does WHAT, with which face, where. Never a symbol, never only a mood. When the voice says «the wolf took the shortcut», one sees the wolf racing through the thicket, not fog.
2. Somebody who sees the pictures without the sound understands the story: first a cause, then what comes of it. Nobody acts who wasn't seen before, and the decisive moment is SEEN: it never happens between two shots.
3. The first sentence and the first picture make one ask something. After a quarter of the film the trouble is there. The strongest moment comes at four fifths. Then one quiet picture, and the end.
4. The people of the story talk themselves, at least every third sentence, short, each one in his own way. The narrator says only what can't be seen: a reason, a thought, a smell, how long, what nobody knew.
5. Sentences of 4 to 13 words, spoken language, one thing in each. No praise, no empty words («amazing», «journey», «unforgettable»), nothing that would fit another film.
6. The framing changes at every shot: wide so that one knows where, medium for what is done, close when it is felt, detail for the thing that matters, over when two talk, low when somebody is strong, high when somebody is lost. After a question comes the face of the one who hears it.
7. "see" is 18 to 40 words in English: who (by the id), what the body does, the face, where in the frame, what stands in front and behind, the light. At most two figures, three at most. Hands do simple things. No writing in the picture.
8. A place keeps its look and its light as long as the scene lasts. A film of 30 seconds has 2 or 3 places, one of 60 has 3 or 4.
9. The last shot answers the first one, and shows how it ended for each one we care about. Then nothing more comes."""
KIND = {"story": "A story: somebody definite wants one thing, something stands in the way, one decision changes it, and at the end somebody has learned it with his own skin. An old tale keeps its own famous moments and words; each of them gets its shot.",
        "ad": "An advert: the thing itself is in the cast (its exact look). Somebody has a small real trouble, the thing is seen at work, close; one true reason, shown and not praised. The last shot is the thing alone, large, with its name in the end words.",
        "explain": "An explanation: one question that one really has; then step by step, each step seen on a thing of daily life that does the same; one wrong idea is shown and falls; at the end one sentence that can be told again.",
        "poem": "A poem in pictures: few words, each one concrete; the pictures carry one thing through its changes; the first picture comes back at the end and has changed.",
        "sport": "Sport: the body, the sweat, the clock. Short sentences like breaths. It fails once before it works.",
        "other": "It has somebody or something definite in its middle, a trouble, a turn and an end that stays."}
MODEL = """{"title":"The Last Lamp","cast":[{"id":"keeper","look":"a thin seventy year old man with a white beard, a dark blue wool cap, a yellow oilskin coat, a crooked nose","voice":"M5"},{"id":"gull","look":"a plump white seagull with a red scarf, one grey wing and very serious eyes","voice":"F4"}],
"places":[{"id":"tower","look":"the round lamp room of an old lighthouse, brass and glass, a big lamp in the middle, black sea outside"}],"music":"mystery","tune":"slow low strings and a lonely accordion like far fog horns, 66 BPM, uneasy; when the gull speaks a warm clarinet answers, at the end the whole orchestra shines",
"shots":[{"place":"tower","light":"night, only the small flame of a match","frame":"close","cast":["keeper"],"see":"keeper holds a burning match before his face, his eyes are wide with fear, behind him the big lamp is dark","who":"narrator","say":"In forty years the lamp had never gone out.","how":"low, as one tells a secret","sounds":["a match being lit","wind around a tower"],"does":[1]},
{"place":"tower","light":"night, only the small flame of a match","frame":"detail","cast":[],"see":"the glass of the big brass lamp, broken in the middle, a thin line of smoke climbs out of it","who":"keeper","say":"And tonight there is a ship out there.","how":"whispers, breath trembling","sounds":["sea waves on rocks"],"does":[2]},
{"place":"tower","light":"night, moonlight through the window","frame":"over","cast":["gull","keeper"],"see":"from behind the keeper's shoulder: gull stands on the window sill in the moonlight and lifts one wing, sure of itself","who":"gull","say":"You still have me, old man. Lift me up!","how":"proud and cheeky, louder at the end","sounds":["one seagull call"],"does":[3]}],
"end":"Somebody has to shine."}"""

HOW = "how = how the actor says it, 2 to 8 English words: the feeling, the breath, the pace («whispers, afraid to be heard», «laughs, out of breath»). It changes with the story, no two neighbours are the same. "
HEARD = "sounds = at most 2 things that one hears in this picture, each in 2 to 6 exact English words: «a wolf growls low», «dry leaves under feet», «an old door creaks». Short sounds and the air of the place both count; only what one sees there can be heard. "
TUNE = "tune = how the music of this film sounds, 12 to 30 words in English: 2 to 4 instruments that fit the place and the time, the tempo, the feeling at the beginning, what changes at the turn, how it ends. No singer, nobody's name. "
SPINE = """You tell a story to somebody who has never heard it. Not the pictures yet, only what happens, in {n} beats. The order:
<<<
{order}
>>>
Its wishes, numbered:
{details}
{facts}{idea}
Beat 1: who it is about, what they want, and what they lack or were warned of. Then each beat happens BECAUSE of the one before. In beat 2 or 3 the trouble comes. The decisive act is a beat of its own: one sees who does it, and how. The last beat shows how it ended for each one we met.
A tale that people know keeps its own plot, its own order and its own famous lines: nothing is added to it, no new object, no other ending than the known one or the one of the order. {kind}
{help}
ONE JSON: {{"beats":[{{"what":"who does what, where, in English, 10 to 22 words","because":"why it happens, at most 10 words","line":"the one sentence that is said here by somebody of the story, {lang}, or empty","does":[numbers of the wishes]}}]}}"""

BOOK = """You write and direct short films that people watch to the end. You think in pictures. The order:
<<<
{order}
>>>
Its wishes, numbered. ALL of them are carried out:
{details}
{facts}{idea}{beats}What is fixed:
{rules}

How it gets good. Obey every line:
{craft}
{kind}
{learned}
ONE JSON in this form. The example is the beginning of ANOTHER film: take its form and its exactness, nothing of its story:
{model}

title = the words that stand big on the first shot, 1 to 5 words, in the language of the film. end = the last words on the screen, at most 6 words, they land the point; never «the end».
cast = everybody and every thing that must look the same in more than one shot, at most {cast}. id = one English word. look = 15 to 30 words in English: what it is, age, face, hair or fur, clothes with their colours, one odd detail; everybody is fully dressed. It is how he looks when one sees him the FIRST time: a disguise, a wound, what he puts on or takes later stands only in "see". voice = one of {voices}; a thing that never talks has "".
places = at most 4. light = the time of day and where the light comes from.
frame = wide|full|medium|close|over|low|high|detail. who = narrator or an id. say = what is heard here, in the language of the film. {how}
{sounds}music = {music}. {tune}does = the numbers of the wishes that this shot carries out; every number comes up at least once.
"shots" has {least} to {most} shots, and all "say" together have {words} words. Write every shot down, the whole film."""

PIECE = """You write a few shots of a short film, in exact English pictures.
{before}
Now comes this. Write exactly these {n} shots, in this order, one for each line, and nothing that happens later:
{slots}

Who is in it. Use these ids: {cast}
Where it is. Use these ids: {places}. A place keeps its light as long as the scene lasts.
How it gets good. Obey every line:
{craft}
{kind}
Every "see" shows another moment than the shot before it. No "say" is empty, no sentence comes twice. Everything that is heard is {lang}.
The form, from ANOTHER film: {model}
who = narrator or an id. {how}{sounds}
ONE JSON: {{"shots":[{n} shots in this form]}}. Then stop."""
TELLER = """These are all the sentences of a film, in order. Beside each stands what one sees while it is heard.
{l}

The narrator's sentences sound like notes. Write each of them again, the way a good teller says it aloud by the fire: a whole sentence of {per}, with «the girl» or «she» and never the bare «girl», in the past, each one leading to the next. It says what the picture can't show: a reason, a thought, a smell, what nobody knew. Nothing that comes later is given away, no sentence comes twice, no new thing or person comes in. What the others say isn't touched. Everything is {lang}.
ONE JSON: {{"lines":[{{"n":number,"say":"the new sentence"}}]}}, only the narrator's: {who}."""
# how a sentence can begin when it isn't «The girl ...» again: a small brain that is told the first word finds the rest by itself
OPEN = {"en": ["But", "When", "Nobody", "And so", "There", "Only", "By then", "Still"], "fr": ["Mais", "Quand", "Personne", "Alors", "Là", "Seul", "Déjà", "Pourtant"],
        "ar": ["لكن", "وحين", "لا أحد", "وهكذا", "هناك", "وحده", "ومنذ تلك اللحظة", "ومع ذلك"], "tn": ["أما", "وقت اللي", "حتى حد", "وهكّاكة", "غادي", "كان", "من وقتها", "ومع هذا"]}
ONE = """One shot of a film isn't right yet.
Before it one sees: {before}
After it one sees: {after}
The shot: {shot}
What is wrong: {what}
Who is in the film: {cast}
Where: {places}
Write this ONE shot again, in the same form, with all its fields. Only what is wrong changes. "see" is 18 to 40 words in English: who does what, the face, what stands behind; only what IS there.
ONE JSON: the shot."""
CASTING = """A short film is made from this:
{beats}
ONE JSON, nothing else: {{"title":"1 to 5 words, {lang}","cast":[{{"id":"one English word","look":"15 to 30 words in English: what it is, age, face, hair or fur, clothes with their colours, one odd detail","voice":"one of {voices}"}}],"places":[{{"id":"one English word","look":"the place in 10 to 20 words"}}],"music":"{music}","tune":"how the music of this film sounds: instruments, tempo, feeling, what changes at the turn, 12 to 30 words in English, no name of anybody","end":"the last words on the screen, at most 6 words, {lang}"}}
cast = everybody who comes in more than one beat, at most {cast}; how they look when one sees them the first time. places = at most 4."""
# 10.3 somebody plays along and nobody said how he looks: so he looks the same in every shot anyway
ANYBODY = {"grandmother": "a small old woman with white hair in a bun, a kind wrinkled face, a long white nightgown and a grey wool shawl", "grandfather": "a thin old man with a white beard, a brown wool waistcoat and round glasses", "mother": "a woman of forty with brown hair in a bun, a green dress and a white apron",
           "father": "a man of forty-five with a dark beard, a brown leather vest and rolled up sleeves", "girl": "a ten year old girl with a brown braid, a red dress and brown boots", "boy": "a ten year old boy with short black hair, a blue shirt and brown trousers", "woman": "a woman of thirty with black shoulder-long hair, a dark green coat and a grey scarf",
           "man": "a man of thirty-five with short dark hair, a grey coat and a blue scarf", "king": "an old king with a grey beard, a golden crown and a long dark red coat", "queen": "a tall queen with black hair, a silver crown and a dark blue dress", "hunter": "a tall man with a brown beard, a green hat with a feather and a leather coat",
           "wolf": "a big grey wolf with thin legs, yellow eyes and a scar across his nose", "dog": "a brown and white dog with one hanging ear and a red collar", "cat": "a slim black cat with white paws and green eyes"}

DOCTOR = """This is the script of a film of {secs:g} seconds, shot by shot. You see it for the first time and you are strict:
{l}
The order was: «{order}»
{beats}What is wrong with it? Only what a viewer would really notice: a sentence whose picture shows something else; a moment that one must SEE and that no shot shows; somebody who comes or acts without a reason; two shots that show the same; words that nobody says like that; an ending that leaves one with nothing.
ONE JSON: {{"problems":[{{"shot":number,"what":"the problem, at most 16 words","do":"exactly how to change it, at most 24 words"}}]}}, the worst first, at most 5; an empty list when it is good."""
AGAIN = """
You wrote this:
{book}
What is wrong with it:
{miss}
Repair it. ONE JSON {{"shots":[...]}} with only the shots that are new or change, each with all its fields, and "place_in_film": the number of the shot whose place it takes, or a number between two for a new one (4.5 comes after shot 4). A shot that has to go: {{"place_in_film":7,"gone":true}}. "cast", "places", "title", "end" only when they change (then whole). What isn't in your answer stays as it is."""
LONGER = """These sentences of a film leave too much silence. Give each one a little more to say, about the number of words that stands there: a reason, a thought, a detail that one doesn't see. The same language, the same speaker, nothing invented about real facts, spoken and simple.
{l}
ONE JSON: {{"lines":[{{"n":the number,"say":"..."}}]}}"""
EYE = """You are the supervising director of a film: exact, nothing slips through. {cast}The other picture: {n} shots of the film, from left to right, each with its number above it.
{l}
For each shot:
shows = yes|partly|no: does one see what this shot must show, so that a stranger understands it?
same = yes|no: is each character the one of the portraits (kind, face, hair, clothes), and there only once?
flaw = what is painted wrong: a second copy of somebody, an arm or leg too many or missing, a melted face, wrong eyes, letters, a frame around the picture, a thing that floats. Empty when nothing is.
face = where the face of the one who speaks is, or else the most important face, from the forehead to the chin: [left, top, right, bottom] in percent of this shot, or []
mark = 1 to 10, as a picture for the cinema
fix = when something isn't right: what has to be seen instead, one exact sentence in English for the painter. Else empty.
{wishes}ONE JSON: {{"shots":[{{"n":number,"shows":"yes","same":"yes","flaw":"","face":[30,10,70,40],"mark":8,"fix":""{wish}}}]}}"""


# ------------------------------------------------------------------ is it for us?
def wanted(w, M) -> bool:
    """a painted film: not the news and no documentary (a painted picture isn't what happened), not when the order wants real photos, and only with enough pictures left for today"""
    return bool(M.GPU and getattr(M.GPU, "shot", None)) and w["kind"] not in ("news", "docu") and w["hard"]["hand"] != "photo" and M.GPU.left() >= LEAST


def style(w, d=None) -> tuple:
    """what the whole film is painted with -> (name, words for the painter). The order's own words first"""
    l = [x for x in w["details"] if x["k"] in ("style", "colour")]
    t = " ".join(x["what"] + " " + x["q"] for x in l if x["k"] == "style").lower()
    for text in (t, w["order"].lower() if w["hard"]["hand"] != "photo" else ""):
        hit = [(m.start(), k) for k, (_, r) in STYLES.items() for m in [re.search(r, text, re.I)] if m] if text else []
        if hit:
            k = min(hit)[1]
            return k, STYLES[k][0]
    fit = FITS.get(w["kind"], FITS["other"])
    if w["hard"]["hand"] == "draw":
        fit = [k for k in fit if k != "film"] or ["storybook"]
    last = [x.get("medium") for x in (d or {}).get("films", [])[-3:]]
    k = next((x for x in fit if x not in last), fit[0])
    own = "; ".join(x["what"] for x in l)[:160]                          # a style that nobody has a name for: his words go to the painter as they are
    return k, STYLES[k][0] + (f". {own}" if own else "")


# ------------------------------------------------------------------ the book
def _s(v, n=200):
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()[:n]


def _id(v):
    return re.sub(r"[^a-z0-9]+", "_", _s(v, 40).lower()).strip("_")[:24]


def counted(t) -> int:
    return len(re.findall(r"\w+(?:['’]\w+)?", str(t)))


def size(secs, lang, talks=True) -> dict:
    """how many shots and how many words a film of this length has"""
    n = max(4, min(MOST_SHOTS - 2, round(secs / PACE)))
    per = {"ar": 2.05, "fr": 2.6, "en": 2.55}.get(lang, 2.4)
    return {"n": n, "least": max(4, n - 1), "most": min(MOST_SHOTS, n + 3), "words": (round(secs * per * .78), round(secs * per * .93)) if talks else (0, 0)}


def tidy(a, w, g=None) -> dict | None:
    """what came back, put in order: only what exists, only what fits"""
    if not isinstance(a, dict) or not isinstance(a.get("shots"), list):
        return None
    import makhrej_idea as MI
    cast, places = [], []
    for x in a.get("cast") if isinstance(a.get("cast"), list) else []:
        if isinstance(x, dict) and _id(x.get("id")) and _id(x["id"]) != "narrator" and len(_s(x.get("look"))) > 8 and _id(x["id"]) not in [c["id"] for c in cast]:
            cast.append({"id": _id(x["id"]), "look": _s(x["look"], 260), "voice": next((v for v in MI.VOICES if v in str(x.get("voice"))), ""), **{k: re.sub(r"[*#«»\"“”]", "", _s(x[k], 40)) for k in ("name", "is") if isinstance(x.get(k), str) and _s(x[k])}})
    cast = cast[:MOST_CAST]
    for c in cast:                                                       # what he only puts on later isn't how he looks: «wearing the grandmother's cap» gave the wolf away in the first picture
        l = re.split(r"(?<=[,;])\s+", c["look"])
        l = [x for i, x in enumerate(l) if not i or not re.search(r"\bdisguise|\b(?!" + re.escape(c["id"].split("_")[0]) + r")(?:" + "|".join([re.escape(q["id"].replace("_", " ")) for q in cast if q is not c] + list(ANYBODY)) + r")(?:'s|’s|s')\s", x, re.I)]
        c["look"] = re.sub(r"\b(?:face (?:is )?(?:heavily |deeply )?scarred|(?:heavily |deeply )?scarred face)\b", "one thin old scar on the cheek", " ".join(l).rstrip(",; "), flags=re.I)      # «scarred» was painted as fresh wounds
    for x in a.get("places") if isinstance(a.get("places"), list) else []:
        if isinstance(x, dict) and _id(x.get("id")):
            places.append({"id": _id(x["id"]), "look": _s(x.get("look"), 220) or _id(x["id"]).replace("_", " "), **({"name": re.sub(r"[*#«»\"“”]", "", _s(x["name"], 40))} if isinstance(x.get("name"), str) and _s(x["name"]) else {})})
    guess = []                                                           # who plays along and stands in no list
    inn = [[_id(q) for q in x["cast"]] if isinstance(x.get("cast"), list) else [] for x in a["shots"] if isinstance(x, dict)]
    who_ = {_id(x.get("who")) for x in a["shots"] if isinstance(x, dict)}
    for l in inn + [list(who_)] if cast else []:
        for i in l:
            if not (i in who_ or set(i.split("_")) & set(ANYBODY) or sum(i in q for q in inn) > 1):
                continue                                                 # a thing that is there once needs no portrait
            if i and i not in ("narrator", "nobody", "none", "voice", "everybody", "all") and i not in {c["id"] for c in cast} and not any(i in c["id"].split("_") or c["id"] in i.split("_") for c in cast) and len(cast) < MOST_CAST:
                cast.append({"id": i, "look": next((v for k, v in ANYBODY.items() if k in i.split("_")), "one " + i.replace("_", " ")), "voice": ""})
                guess.append(i)
    ids, where, shots, mute = [c["id"] for c in cast], {x["id"] for x in places}, [], w["hard"]["voice"] == "none"
    said = set()
    for x in a["shots"]:
        if not isinstance(x, dict) or not (_s(x.get("see")) or _s(x.get("say"))):
            continue
        same = (re.sub(r"\W+", " ", _s(x.get("see")).lower()), re.sub(r"\W+", " ", _s(x.get("say")).lower()))
        if same in said:                                                 # a small brain that has nothing more to tell begins again from the first shot
            continue
        said.add(same)
        if same[1] and ("say", same[1]) in said and counted(same[1]) > 4:     # another picture with the same sentence: it is heard once
            x = {**x, "say": ""}
        said.add(("say", same[1]))
        see = re.sub(r"\s*\b(?:with|showing) (?:the )?(?:text|words?|letters)\b[^.,;]*", "", _s(x.get("see"), 420), flags=re.I)
        see = re.sub(r"(?:^|,|;)\s*(?:and |but )?(?:no|not|without|nobody|nothing)\s[^,.;]*(?=[,.;]|$)", "", see, flags=re.I).strip(" ,;") or see            # what is NOT there gets painted when a painter hears its name
        inside = [i for i in (_id(q) for q in (x.get("cast") if isinstance(x.get("cast"), list) else [])) if i in ids]
        bare = re.sub(r"\b[\w-]+(?:'s|’s|s')\s+(?!(?:\w+\s+){0,2}(?:hands?|face|eyes?|arms?|fingers?|paws?|mouth|lips|heads?|shoulders?|foot|feet|back|hair|teeth|claws|tail|legs?|knees?|cheeks?|smile|gaze|chest|lap|ears?|neck|nose|figure|body|side)\b)", " ", see, flags=re.I)      # her cap, her chair, her house: she herself isn't in the picture
        named = lambda i, q: re.search(rf"\b{re.escape(i)}(?:'s|’s)?\b", q.lower().replace(" ", "_") if "_" in i else q, re.I)  # noqa: E731,B023
        inside = [i for i in inside if named(i, bare) or not named(i, see)]   # only something of hers is there: she goes out again, even when the brain put her on the list
        inside += [i for i in ids if i not in inside and named(i, bare)]
        who = _id(x.get("who"))
        fr = next((f for f in FRAMES if f in _s(x.get("frame"), 30).lower()), "medium")
        shots.append({"place": _id(x.get("place")) if _id(x.get("place")) in where else shots[-1]["place"] if shots else places[0]["id"] if places else "", "light": _s(x.get("light"), 120) or (shots[-1]["light"] if shots else ""), "frame": fr, "cast": inside[:3],
                      "see": see or _s(x.get("say"), 200), "who": who if who in ids else "narrator", "say": "" if mute else re.sub(r"[*#«»\"“”]", "", _s(x.get("say"), 320)).strip(), "how": re.sub(r"[^\w ,.'’-]", " ", _s(x.get("how"), 70)).strip(), "sounds": [_s(q, 40) for q in (x.get("sounds") if isinstance(x.get("sounds"), list) else [])][:2],
                      "does": [int(q) for q in (x.get("does") if isinstance(x.get("does"), list) else []) if str(q).isdigit()], **({"own": True} if x.get("own") is True else {}), **({"act": x["act"]} if isinstance(x.get("act"), int) else {})})
    if len(shots) < 3:
        return None
    if sum(len(s["does"]) for s in shots) > 2.5 * len(shots):            # «every shot does everything»: then the words themselves are asked
        import makhrej as M
        for s in shots:
            b = M._bag(f"{s['see']} {s['say']} {s['light']} " + " ".join(c["look"] for c in cast if c["id"] in s["cast"]) + " " + " ".join(s["cast"]))
            s["does"] = [d["id"] for d in w["details"] if d["id"] in s["does"] and len(M._bag(d["what"]) & b) >= .45 * max(1, len(M._bag(d["what"])))]
    return {"title": re.sub(r"[*«»\"“”]", "", _s(a.get("title"), 60)), "end": re.sub(r"[*«»\"“”]", "", _s(a.get("end"), 80)), "music": _s(a.get("music"), 20).lower(), "tune": _s(a.get("tune"), 260), "cast": cast, "places": places, "shots": shots[:MOST_SHOTS], "guess": guess}


OURS = re.compile(r"subtitle|caption|sound effect|transition|high quality|professional|\b(?:4k|hd|1080p?)\b", re.I)      # the montage does this by itself


def lacks(b, w, z, M) -> list:
    """what code alone finds wrong in a book"""
    out, sh = [], b["shots"]
    n, got = sum(counted(s["say"]) for s in sh), {i for s in sh for i in s["does"]}
    for d in w["details"]:
        if d["k"] not in M.GLOBAL | {"camera", "cut", "time"} and d["id"] not in got and not OURS.search(d["what"]) and not (d["k"] == "text" and any(M._norm(q) and M._norm(q) in M._norm(d["what"] + " " + d["q"]) and M._norm(q) in M._norm(b["title"] + " " + b["end"]) for q in w["hard"]["quotes"])):
            out.append(f"wish {d['id']} is nowhere: {d['what']}")
    every = M._norm(" ".join(s["say"] for s in sh) + " " + b["title"] + " " + b["end"])
    out += [f"the exact words «{q}» are nowhere: put them into a \"say\"" + (", the title or the end" if len(q.split()) < 7 else "") for q in w["hard"]["quotes"] if M._norm(q) not in every]
    if z["words"][1] and n < z["words"][0] * .86:
        out.append(f"all sentences together have {n} words; the film needs {z['words'][0]} to {z['words'][1]}, else it is silent for seconds: give the shots with few or no words something to say")
    if z["words"][1] and n > z["words"][1] * 1.12:
        out.append(f"all sentences together have {n} words, that doesn't fit into the time: {z['words'][0]} to {z['words'][1]}")
    if len(sh) < z["least"] - 1:
        out.append(f"there are only {len(sh)} shots, there have to be {z['least']} to {z['most']}: show the moments that are missing")
    for i in b.get("guess", ()):
        out.append(f"{i} plays along but isn't in the cast: give the whole \"cast\" again with {i} and how {i} looks")
    for c in b["cast"]:
        if not any(c["id"] in s["cast"] for s in sh):
            out.append(f"{c['id']} is in the cast and in no shot")
    for i in range(2, len(sh)):
        if sh[i]["frame"] == sh[i - 1]["frame"] == sh[i - 2]["frame"]:
            out.append(f"shots {i - 1}, {i} and {i + 1} have the same framing: change the middle one")
            break
    bags = [M._bag(s["see"]) for s in sh]
    for i in range(1, len(sh)):
        if len(bags[i]) > 4 and len(bags[i] & bags[i - 1]) > .85 * max(len(bags[i]), len(bags[i - 1])):
            out.append(f"shots {i} and {i + 1} show the same: shot {i + 1} needs another picture")
    if w["kind"] == "story" and b["cast"] and z["words"][1] and not any(s["who"] != "narrator" for s in sh):
        out.append("nobody of the story talks himself: give at least a third of the sentences to them")
    if not b["end"]:
        out.append("\"end\" is empty: write the last words of the screen")
    return out


def mended(was, a) -> dict:
    """the shots that were written again go into the book that was there; nothing is put after its last shot"""
    out = {**was, **{k: a[k] for k in ("title", "end", "music", "tune") if _s(a.get(k))}, **{k: a[k] for k in ("cast", "places") if isinstance(a.get(k), list) and a[k]}}
    new = [x for x in a.get("shots") or [] if isinstance(x, dict)] if isinstance(a.get("shots"), list) else []
    n = len(was["shots"])
    if len(new) >= max(4, .7 * n) and not any("place_in_film" in x for x in new):       # the whole film again
        return {**out, "shots": new}
    l = {float(i + 1): x for i, x in enumerate(was["shots"])}
    for x in new:
        try:
            q = float(x.get("place_in_film"))
        except (TypeError, ValueError):
            continue
        if x.get("gone"):
            if len(l) > 4:
                l.pop(q, None)
            continue
        if q > n:
            q = n - .5                                                  # after the end there is nothing
        while q % 1 and q in l:
            q += .01
        l[q] = {k: v for k, v in x.items() if k != "place_in_film"}
    return {**out, "shots": [l[k] for k in sorted(l)]}


def cut(b, z) -> dict:
    """a long sentence gets two pictures: the second one is the first one from nearer, on the face. It costs nothing and nobody looks at one picture for too long"""
    out = []
    for s in b["shots"]:
        l = [x for x in re.split(r"(?<=[.!?؟])\s+|(?<=[،,;؛:])\s+", s["say"]) if x]
        if counted(s["say"]) > 14 and len(l) > 1 and len(out) + 1 < MOST_SHOTS:
            k = min(range(1, len(l)), key=lambda i: abs(sum(map(len, l[:i])) - sum(map(len, l[i:]))))
            a, c = " ".join(l[:k]), " ".join(l[k:])
            if min(counted(a), counted(c)) > 3:
                out += [{**s, "say": a}, {**s, "say": c, "near": True, "sounds": []}]
                continue
        out.append(dict(s))
    return {**b, "shots": out}


def slots(told, n) -> list:
    """the beats -> the shots that show them: [{beat, first, who, line, why, frame}]. A sentence that somebody says has its own shot; what is left over goes to the beginning, the strongest moment and the end"""
    l = []
    for x in told:
        lines = []
        for q in re.split(r"\s+/\s+", _s(x.get("line"), 260)):
            m = re.match(r"([^\W\d_][\w' -]{1,30}?)\s*:\s*(.+)", q)
            if q:
                lines.append((_id(m[1]), m[2].strip(" «»\"“”")) if m else ("", q.strip(" «»\"“”")))
        l.append(lines)
    many, m = [max(1, len(x)) for x in l], len(told)
    like = [0, min(m - 1, round(m * .8) - 1), m - 1, *range(m)]
    for i in (like * n)[: max(0, n - sum(many)) * 3 * m]:                # the ones with the fewest shots first
        if sum(many) >= n:
            break
        if many[i] == min(many[k] for k in set(like[:3]) if many[k] < 3) if any(many[k] < 2 for k in like[:3]) and i in like[:3] else many[i] <= min(many) + 1 and many[i] < 3:
            many[i] += 1
    out, turn = [], {"first": ["wide", "medium", "low", "wide", "high"], "said": ["close", "over", "close", "medium"], "more": ["detail", "close", "medium", "high"]}
    for i, x in enumerate(told):
        for j in range(many[i]):
            k = j - (many[i] - len(l[i]))                                 # first where one is, then what is said
            how = "first" if j == 0 else "said" if k >= 0 else "more"
            f = next(q for q in turn[how] if not out or q != out[-1]["frame"])
            turn[how].remove(f)
            turn[how].append(f)
            out.append({"beat": i, "first": j == 0, "who": l[i][k][0] if k >= 0 else "", "line": l[i][k][1] if k >= 0 else "", "why": _s(x.get("because"), 120), "frame": f, "what": _s(x["what"], 220)})
    return out


def apart(told, a, w, z, ask, M) -> dict | None:
    """10.3 the whole film was too much for the brain that answered (it stopped early, or told the same shots again and again). So who and where come first, and then a few shots
    at a time, each with its place in the story and, where somebody talks, with his words"""
    import makhrej_idea as MI
    beats, lang, mute = "\n".join(f"{i + 1}. {_s(x['what'], 220)}" + (f" «{_s(x.get('line'), 160)}»" if _s(x.get("line")) else "") for i, x in enumerate(told)), M.tongue(w), not z["words"][1]
    a = dict(a) if isinstance(a, dict) else {}
    if not (isinstance(a.get("cast"), list) and a["cast"] and isinstance(a.get("places"), list) and a["places"]):
        c = ask([{"text": CASTING.format(beats=beats, lang=lang, voices=", ".join(MI.VOICES), music="|".join(CS.KINDS), cast=4)}], 1200, None)
        if not isinstance(c, dict):
            return None
        a = {**c, **{k: v for k, v in a.items() if v and k != "shots"}}
    if not _s(a.get("end")):                                             # his own last words need no brain
        a["end"] = next((q for q in reversed(w["hard"]["quotes"]) if len(q.split()) < 8 and re.search(r"last|end|final|clos|اللخر|الأخير|النهاية|dernier|fin", " ".join(d["what"] for d in w["details"] if M._norm(q) in M._norm(d["what"] + " " + d["q"])) + " " + w["order"][max(0, w["order"].find(q) - 60):][:60], re.I)), "")
    b = tidy({**a, "shots": [{"see": x["what"], "say": f"x{i}", "cast": [k for k in ANYBODY if re.search(rf"\b{k}\b", x["what"].lower())]} for i, x in enumerate(told)]}, w)
    if not b:
        return None
    sl, ids, out = slots(told, z["n"]), [c["id"] for c in b["cast"]], []
    per = "" if mute else f"{max(5, round(sum(z['words']) / 2 / len(sl)) - 1)} to {max(8, round(sum(z['words']) / 2 / len(sl)) + 4)} words"
    who = lambda q: next((i for i in ids if i == q or set(i.split("_")) & set(q.split("_"))), "") if q else ""  # noqa: E731
    parts = [list(range(k, min(k + 5, len(sl)))) for k in range(0, len(sl), 5)]
    if len(parts) > 1 and len(parts[-1]) < 2:
        parts[-2] += parts.pop()
    for l in parts:
        lines = []
        for j, i in enumerate(l):
            s = sl[i]
            say = "nobody talks" if mute else f"{who(s['who'])} says exactly: «{s['line']}»" if s["line"] and who(s["who"]) else f"one hears exactly: «{s['line']}»" if s["line"] else f"the narrator tells in {per}, in his own words, why this happens: {s['why']}" if s["first"] and s["why"] else f"the narrator tells in {per} {('what one hears or smells here', 'what goes through the head of the one we see', 'what nobody here knows yet')[i % 3]}"
            lines.append(f"{j + 1}. [{s['frame']}] " + (s["what"].rstrip(".") if s["first"] or not j else "The same moment goes on: another face, the hands, or the thing that matters") + f". {say}")
        seen = "This is the beginning of the film: the first shot makes one ask something." if not out else "One has seen so far: " + " ".join(_s(x["what"], 160).rstrip(".") + "." for x in told[:sl[l[0]]["beat"] + 1][-3:]) + f" The last picture was: {_s(out[-1].get('see'), 200)}"
        r = ask([{"text": PIECE.format(before=seen, n=len(l), slots="\n".join(lines), cast="; ".join(f"{c['id']}: {c['look']}" for c in b["cast"]), places="; ".join(f"{x['id']}: {x['look']}" for x in b["places"]), craft=CRAFT, kind=KIND.get(w["kind"], KIND["other"]), lang=lang,
                                       model="{" + MODEL[MODEL.index('"shots"'):MODEL.rindex('"end"')].strip().rstrip(",") + "}", sounds=HEARD, how=HOW)}], 280 * len(l) + 300, None)
        got = [x for x in (r.get("shots") if isinstance(r, dict) and isinstance(r.get("shots"), list) else []) if isinstance(x, dict)][:len(l)]
        for i, x in zip(l, got):                                          # what stands fast is put there by code: the words of the tale, who says them, how it is framed
            s = sl[i]
            x["frame"] = s["frame"]
            if s["line"] and not mute:
                x["own"] = True
                x["say"], x["who"] = s["line"], who(s["who"]) or _id(x.get("who"))
                if who(s["who"]) and isinstance(x.get("cast"), list) and who(s["who"]) not in [_id(q) for q in x["cast"]]:
                    x["cast"] = [*x["cast"][:1], who(s["who"])]
            x["_"], x["does"] = M._bag(f"{s['what'] if s['first'] else ''} {x.get('see')} {x.get('say')} {x.get('place')}"), []
        out += got
    own = [d for d in w["details"] if d["k"] not in M.GLOBAL | {"camera", "cut", "time"}]
    for j, d in enumerate(own if out else []):                           # which shot carries out which wish: the words say it, not the brain that would tick every box
        b_ = M._bag(d["what"])
        fit = [len(b_ & x["_"]) / max(1, len(b_)) for x in out]
        at = (j + .5) / len(own) * len(out)                              # the wishes of an order come in the order of the film: of two that fit as well, the nearer one
        for i, x in enumerate(out):
            if fit[i] >= .7 or fit[i] >= .3 and i == min(range(len(out)), key=lambda k: (-fit[k], abs(k - at))):
                x["does"].append(d["id"])
    for x in out:
        x.pop("_")
    for i in range(1, len(out)):                                         # one shot somewhere else in the middle of a scene is a slip, unless its picture speaks of that place
        at, was, then = _id(out[i].get("place")), _id(out[i - 1].get("place")), _id(out[i + 1].get("place")) if i + 1 < len(out) else ""
        if at != was == then and not any(len(q) > 3 and q in str(out[i].get("see")).lower() for q in at.split("_")):
            out[i]["place"] = out[i - 1]["place"]
        if _id(out[i].get("place")) == was and _s(out[i - 1].get("light")):   # a place keeps its light as long as the scene lasts
            out[i]["light"] = out[i - 1]["light"]
    return {**a, "cast": b["cast"], "places": b["places"], "shots": out} if len(out) > 3 else None


def finished(b, w, z, g, ask, M, beats, on) -> dict:
    """a film that was written in pieces: the narrator's notes become sentences, a stranger reads it, and only the shot that he means is written again"""
    sh, talks = b["shots"], bool(z["words"][1])
    n = [i for i, s in enumerate(sh) if s["who"] == "narrator" and s["say"]]
    per = f"{max(6, round(sum(z['words']) / 2 / len(sh)))} to {max(10, round(sum(z['words']) / 2 / len(sh)) + 5)} words"
    if talks and n:
        have, begun, spare = {M._norm(s["say"]) for s in sh}, [], {}
        ways = OPEN.get("tn" if w.get("tn") else w["lang"], [])
        first = {i: ways[q % len(ways)] if ways else "" for q, i in enumerate(n)}
        tells = lambda i: next((d["what"] for d in w["details"] if d["id"] in sh[i].get("does", ()) and d["k"] in ("scene", "event", "person") and not any(d["id"] in s.get("does", ()) for s in sh[:i])), "")  # noqa: E731
        for k in range(2):                                               # a small brain finds one good sentence and then writes it ten times: what begins like another one is asked for once more
            r = ask([{"text": TELLER.format(l="\n".join(f"{i + 1}. {s['who']}: «{s['say']}» (one sees: {_s(s['see'], 110)})" for i, s in enumerate(sh)), per=per, lang=M.tongue(w), who=", ".join(str(i + 1) for i in n)) + (" These sentences are missing. Their first words stand here already, go on from them: " + " ".join(f"{i + 1}. «{first[i]} ...»" + (f" (it tells that {tells(i)})" if tells(i) else "") + ";" for i in n) if k else "")}], 60 * len(n) + 200, None)
            for x in r.get("lines") if isinstance(r, dict) and isinstance(r.get("lines"), list) else []:
                i = int(x["n"]) - 1 if isinstance(x, dict) and str(x.get("n")).isdigit() else -1
                new = re.sub(r"[*#«»\"“”]", "", _s(x.get("say"), 240)).strip() if i in n else ""
                if new and k and first[i] and M._norm(new).split()[0] != M._norm(first[i]).split()[0] and new[:1].islower():
                    new = f"{first[i]} {new}"                            # only the rest came back
                begin = " ".join(re.findall(r"\w+", new)[:2])             # «The girl, unaware ...», «The girl, trusting ...»: twice in a film, not ten times
                if 4 <= counted(new) <= 18:
                    spare[i] = new
                if 4 <= counted(new) <= 18 and M._norm(new) not in have and begun.count(begin) < 2 and not any(q in sh[i]["say"] for q in w["hard"]["quotes"]):
                    have.add(M._norm(new))
                    begun.append(begin)
                    sh[i]["say"] = new
                    n = [q for q in n if q != i]
            if not n:
                break
        for i in n:                                                      # it begins like others, but it is a sentence: better than a note
            if i in spare and M._norm(spare[i]) not in have:
                sh[i]["say"] = spare[i]
    return doctored(b, w, b.get("secs") or round(z["n"] * PACE), ask, M, beats, on)


def doctored(b, w, secs, ask, M, beats, on) -> dict:
    """a stranger reads the film, and only the shot that he means is written again. A longer one is read in parts"""
    sh, l = b["shots"], read_(b).split("\n")
    for k in range(0, len(sh), 26):
        on("واحد آخر يقرا السيناريو وينقد فيه")
        q = ask([{"text": DOCTOR.format(secs=secs, order=w["order"][:600], beats=beats and "What it has to tell. " + beats + "\n", l="\n".join(l[k:k + 26] + ([l[-1]] if k + 26 >= len(sh) else [])))}], 900, None)
        _mended(q, b, w, ask, M, on)
    return b


def _mended(q, b, w, ask, M, on):
    sh, seen = b["shots"], set()
    for x in (q.get("problems") if isinstance(q, dict) and isinstance(q.get("problems"), list) else [])[:4]:
        i = int(x["shot"]) - 1 if isinstance(x, dict) and str(x.get("shot")).isdigit() else -1
        if not 0 <= i < len(sh) or i in seen or not _s(x.get("what")):
            continue
        seen.add(i)
        if len(seen) == 1:
            on("نصلّحو اللقطات اللي لقى فيهم غلطة")
        s = {k: sh[i][k] for k in ("place", "light", "frame", "cast", "see", "who", "say", "how", "sounds")}
        r = ask([{"text": ONE.format(before=sh[i - 1]["see"] if i else "nothing, it is the first one", after=sh[i + 1]["see"] if i + 1 < len(sh) else "nothing, it is the last one", shot=json.dumps(s, ensure_ascii=False), what=_s(x["what"], 160).rstrip(".") + ". " + _s(x.get("do"), 200),
                                    cast="; ".join(f"{c['id']}: {c['look']}" for c in b["cast"]), places="; ".join(f"{c['id']}: {c['look']}" for c in b["places"]))}], 420, None)
        r = (r.get("shots") or [r])[0] if isinstance(r, dict) and isinstance(r.get("shots", []), list) else None
        y = tidy({**b, "shots": [r, *({"see": f"x{k}", "say": f"y{k}"} for k in range(3))]}, w) if isinstance(r, dict) and counted(r.get("see")) > 7 else None
        if y and y["shots"][0]["see"][:2] != "x0":
            new = y["shots"][0]
            new["cast"] = [k for k in new["cast"] if k in [c["id"] for c in b["cast"]]]
            if len(new["cast"]) > max(2, len(s["cast"])):                 # a repair that brings a crowd in is none
                continue
            alike = lambda q: max(len(M._bag(q) & M._bag(sh[k]["see"])) / max(1, min(len(M._bag(q)), len(M._bag(sh[k]["see"])))) for k in (i - 1, i + 1) if 0 <= k < len(sh))  # noqa: E731,B023
            if alike(new["see"]) > max(.6, alike(s["see"]) + .1):        # now it shows what the shot beside it shows
                continue
            fixed = s["who"] != "narrator" or any(q in s["say"] for q in w["hard"]["quotes"])                      # what somebody of the story says stays his own
            sh[i] = {**sh[i], **{k: new[k] for k in ("place", "light", "see", "cast")}, **({} if fixed or not new["say"] else {"who": new["who"], "say": new["say"], "how": new["how"]})}


def read_(b) -> str:
    """the film as somebody reads it who hasn't seen it"""
    return "\n".join(f"{i + 1}. [{s['frame']}, {s['place']}] one sees: {s['see']} | {s['who']} says: «{s['say']}»" for i, s in enumerate(b["shots"])) + f"\nlast words on the screen: «{b['end']}»"


def write(w, f, g, ask, d, M, on=lambda t, j=None: None, tries=2, was=None, wish="") -> dict | None:
    """the order -> the book of the film"""
    import makhrej_acts as AC
    import makhrej_idea as MI
    import makhrej_tales as MT
    h, lang = w["hard"], w["lang"]
    secs = want = AC.length(w, g)
    if not h["secs"] and not was and M.GPU:                              # 11.0 he gave no length: then only as long as today's pictures carry it, each shot with one of its own and with its movement
        secs = min(want, max(60.0, 5.0 * M.GPU.left()))
    talks = h["voice"] != "none" and g.get("talks", 1) != 0
    z, other = size(secs, lang, talks), False
    if was:                                                              # 11.0 «make it three minutes»: that isn't a change of some shots, the story gets the room it needs, with the same people
        now = len(was["shots"])
        other = bool(h["secs"]) and not 1.5 > z["n"] / max(1, now) > .62
    if (other or not was) and secs >= AC.FROM:        # 11.0 what has time is told scene by scene (makhrej_acts.py)
        b = AC.write(w, f, g, ask, d, M, on, secs, was if other else None)
        if b:
            return bound(b, secs, z, secs < .8 * want)
    rules = [f"- The film lasts {secs:g} seconds" + (": " + ", ".join(f"part {i + 1} from {a:g} to {b:g} s" for i, (a, b) in enumerate(h["spans"])) if h["spans"] else ""),
             f"- Everything that is heard and read is {M.tongue(w)}", "- Nobody talks: every \"say\" is empty, the pictures tell it alone" if not talks else "", f"- {w['tone']}" if w["tone"] else "",
             "- These words are copied letter by letter where they belong: " + " | ".join(h["quotes"][:14]) if h["quotes"] else ""]
    facts = f"The facts. Nothing else is said as true, no other number, name or date:\n{f['text'][:3000]}\n" if f["text"] else "Say as true only what everybody knows: no invented number, name, date or quote.\n" if w["kind"] == "explain" else ""
    idea = ""
    if g.get("idea"):
        idea = f"The film has its idea already. Carry it out, don't fall back into something ordinary:\nHow it is told: {MI.WAYS[g['way']][0]}.\nThe idea: {g['idea']}\n" + (f"The first sentence that is heard, exactly: «{g['hook']}»\n" if g["hook"] and talks else "") + (f"\"end\", exactly: «{g['last']}»\n" if g["last"] else "") + (f"The hero: {g['hero']}\n" if g.get("hero") else "")
    text = lambda beats: BOOK.format(order=w["order"][:5000], details="\n".join(f"{x['id']}. {x['what']}" + (f" («{x['q']}»)" if x["k"] in ("text", "say") and x["q"] and x["q"] not in x["what"] else "") for x in w["details"]), facts=facts, idea=idea, beats=beats, rules="\n".join(r for r in rules if r), craft=CRAFT, kind=KIND.get(w["kind"], KIND["other"]),
                       learned=M.learned(d, w), model=MODEL, cast=MOST_CAST if secs > 60 else 4, voices=", ".join(f"{k} {v}" for k, v in MI.VOICES.items()), how=HOW, sounds=HEARD, tune=TUNE, music="|".join(CS.KINDS), least=z["least"], most=z["most"], words=f"{z['words'][0]} to {z['words'][1]}" if talks else "no")
    best, beats, told = None, "", []
    if not was:                                                          # first what happens, then how it is shown: a small brain that does both at once forgets the middle of the story
        on("نرتّبو الحكاية: شنوّة يصير وعلاش")
        a = ask([{"text": SPINE.format(n=max(5, min(9, round(z["n"] * .55))), order=w["order"][:4000], details="\n".join(f"{x['id']}. {x['what']}" for x in w["details"] if x["k"] not in M.GLOBAL | {"camera", "cut", "time"}), facts=facts, idea=idea, kind=KIND.get(w["kind"], ""), help=MT.help_(w), lang=M.tongue(w))}], 1500, None)
        l = [x for x in (a.get("beats") if isinstance(a, dict) and isinstance(a.get("beats"), list) else []) if isinstance(x, dict) and _s(x.get("what"))][:10]
        if len(l) < 4 and MT.known(w["order"], w["title"]):
            l = [{"what": x[0], "because": x[1], "line": x[2]} for x in MT.known(w["order"], w["title"])[1]]
        if len(l) > 3:
            told = l
            beats = "What happens, beat by beat. Each beat gets one, two or three shots, in this order; none is left out and nothing is added that changes it:\n" + "\n".join(f"{i + 1}. {_s(x['what'], 220)}" + (f" (because {_s(x.get('because'), 90)})" if _s(x.get("because")) else "") + (f" «{_s(x.get('line'), 160)}»" if _s(x.get("line")) else "") for i, x in enumerate(l)) + "\n"
    on("نكتبو الفيلم لقطة بلقطة")
    if was:                                                              # it was shown already: the same film, with his words in it
        best = ([f"The owner saw the film and says: «{wish}». Do exactly that. What he doesn't speak of stays word for word as it is"], was, tidy(was, w))
    for k in range(tries + 1):
        a = ask([{"text": text(beats) + (AGAIN.format(book=json.dumps({**best[1], "shots": [{"n": i + 1, **{q: s[q] for q in ("place", "light", "frame", "cast", "see", "who", "say", "how", "sounds", "does") if q in s}} for i, s in enumerate(best[2]["shots"])]}, ensure_ascii=False)[:9000 if len(best[2]["shots"]) < 24 else 60000], miss="\n".join("- " + m for m in best[0])) if best else "")}], 6000 if not best else 4200, None)
        a = a if isinstance(a, dict) else {}
        if best:
            a = mended({**best[1], "shots": best[2]["shots"]}, a)
        b = tidy(a, w, g)
        if k == 0 and told and (not b or len(b["shots"]) < z["least"] - 2 or sum(counted(s["say"]) for s in b["shots"]) < .66 * z["words"][0]):
            on("نكتبو الفيلم طرف طرف")
            c = apart(told, a, w, z, ask, M)
            y = tidy(c, w, g) if c else None
            if y and (not b or len(lacks(y, w, z, M)) <= len(lacks(b, w, z, M)) or len(y["shots"]) >= z["least"] - 1):
                b = finished(y, w, z, g, ask, M, beats, on)
                best = (lacks(b, w, z, M), {**c, "shots": b["shots"]}, b)
                break                                                    # the same brain doesn't write the whole of it any better a second time
        if not b:
            continue
        miss = lacks(b, w, z, M)
        if best is None or was and k == 0 or len(miss) <= len(best[0]):
            best = (miss, a, b)
        if k < tries and len(miss) < 3 and not (was and k == 0):         # what code can't see: a stranger reads it
            on("واحد آخر يقرا السيناريو وينقد فيه")
            q = ask([{"text": DOCTOR.format(secs=secs, order=w["order"][:600], beats=beats and "What it has to tell. " + beats, l=read_(best[2]))}], 900, None)
            l = [f"shot {x.get('shot')}: {_s(x.get('what'), 160)}. {_s(x.get('do'), 200)}" for x in (q.get("problems") if isinstance(q, dict) and isinstance(q.get("problems"), list) else []) if isinstance(x, dict) and _s(x.get("what"))][:5]
            best = (best[0] + l, *best[1:])
        if not best[0]:
            break
        if k < tries:
            on(f"نصلّحو {len(best[0])} حوايج في السيناريو")
    if not best:
        return None
    b = best[2]
    b.pop("guess", None)
    if not was:
        b = AC.clear(b, w, ask, M, on, beats, 1)                         # 11.0 somebody who knows nothing says where he was lost
    return bound(b, secs, z, secs < .8 * want)


def bound(b, secs, z, brief=False) -> dict:
    b["raw"] = {k: b.get(k, "") for k in ("title", "end", "music", "tune", "cast", "places")} | {"shots": [dict(s) for s in b["shots"]]}
    b["secs"], b["z"], b["brief"] = secs, z, brief
    return cut(b, z)


# ------------------------------------------------------------------ the pictures
def _image(b):
    from PIL import Image
    return Image.open(io.BytesIO(b)).convert("RGB") if isinstance(b, bytes) else b


def _bytes(im, q=92) -> bytes:
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q)
    return b.getvalue()


def trimmed(im):
    """a painter likes to leave a white edge around an illustration, torn or straight: it is cut away"""
    import numpy as np
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    h, w = a.shape[:2]
    paper = (a.min(2) > 214) & (a.max(2) - a.min(2) < 34)
    if paper.mean() > .55:                                               # a drawing on white paper: the paper belongs to it
        return im
    lines = [paper.mean(1), paper.mean(1)[::-1], paper.mean(0), paper.mean(0)[::-1]]
    res = []
    for l, n in zip(lines, (h, h, w, w)):
        k, most = 0, int(n * .09)
        while k < most and l[k] > .5:
            k += 1
        res.append(k if k < most else 0)                                 # it goes on and on: it is the sky, not an edge
    if sum(r > 1 for r in res) < 3:
        foot = next((k for k in range(int(h * .25)) if lines[1][k] < .12), 0)      # the ground runs out into white paper below: only that goes
        if lines[1][:max(1, int(h * .03))].min() > .8 and foot and paper[:h - foot].mean() < .06:
            k = 1 - (foot + h * .01) / h
            return im.crop((int(w * (1 - k) / 2), 0, int(w * (1 + k) / 2), int(h * k))).resize((w, h), 1)
        return im
    m = [r + max(4, round(.012 * n)) for r, n in zip(res, (h, h, w, w))]
    x0, y0, x1, y1 = m[2], m[0], w - m[3], h - m[1]
    k = min((x1 - x0) / w, (y1 - y0) / h)                                # the same shape as before
    cw, ch = int(w * k), int(h * k)
    x, y = x0 + (x1 - x0 - cw) // 2, y0 + (y1 - y0 - ch) // 2
    return im.crop((x, y, x + cw, y + ch)).resize((w, h), 1)


def seam(im) -> tuple:
    """a straight edge right across the picture: (how much of the width it takes, where, a line of one colour?). Measured on 52 painted pictures: whole ones stay under .58, one with a band
    at its foot or with two pictures in it begins at .68"""
    import numpy as np
    a = np.asarray(im.convert("RGB").resize((180, 320), 1)).astype(float)
    e, best = np.abs(a[2:] - a[:-2]).max(2), (0.0, 0.0, False)
    for y in range(24, len(e) - 10):
        near = np.median(np.concatenate([e[max(0, y - 12):y - 3], e[y + 4:y + 13]]), 0)
        f = float((e[y - 1:y + 2].max(0) > 3 * near + 8).mean())
        if f > best[0]:
            r = [k for k in range(y - 1, y + 4) if a[k].std(0).max() < 16 and min(np.abs(a[k] - a[k - 5]).max(1).mean(), np.abs(a[k] - a[min(319, k + 5)]).max(1).mean()) > 34]
            best = (f, (y + 1) / 320, bool(r))
    return best


def whole(im):
    """-> (the picture without a band at its foot, is it two pictures in one?)"""
    f, y, line = seam(im)
    if f < .64:
        turned = seam(im.transpose(2)) if im.width >= im.height else (0, 0, False)
        return im, bool(turned[0] > .8 and turned[2] and .2 < turned[1] < .8)
    if y > .7:                                                           # the calm lower part came out as an empty band: everything above it, in the same shape
        w, h = im.size
        k = y - .012
        return im.crop((int(w * (1 - k) / 2), 0, int(w * (1 + k) / 2), int(h * k))).resize((w, h), 1), False
    return im, f > .8 and line and y > .2                                # an edge in the middle without a line of its own is the sea, or a wall


def half(im):
    """the larger one of two pictures in one"""
    w, h = im.size
    f, y, _ = seam(im)
    a, b = (0, int(h * y) - 4) if y > .5 else (int(h * y) + 6, h)
    k = min(1, (b - a) * w / h / w)
    return im.crop((int(w * (1 - k) / 2), a, int(w * (1 + k) / 2), b)).resize((w, h), 1) if f > .64 else im


def simple(s) -> dict:
    """the same shot with one single action. «The woodcutter breaks the door open, the axe swings, the wolf lunges out, the blade flashes» gets painted as two pictures or with two woodcutters"""
    see = re.split(r"\s*[,;.—–]\s*(?:and |then |while )*|\s+(?:while|then|as)\s+", s["see"].replace("_", " "))
    name = lambda i, q: re.search(rf"\b{re.escape(i.replace('_', ' '))}\b(?!['’]s)", q, re.I)  # noqa: E731
    first = next((q for q in see if len(q.split()) > 2 and any(name(i, q) for i in s["cast"])), see[0])
    rest = [i.replace("_", " ") for i in s["cast"] if not name(i, first)]
    return {**s, "see": first + "".join(f". {i} is there too, close by" for i in rest)}


def described(p, s, fix="") -> str:
    """one shot in the words of the painter: how it is framed, what happens, who they are, where, the light, the material"""
    c = [x for x in p["cast"] if x["id"] in s["cast"]]
    pl = next((x["look"] for x in p["places"] if x["id"] == s["place"]), "")
    names = lambda t: re.sub(r"\b(" + "|".join(map(re.escape, [x["id"].replace("_", " ") for x in c] + [x["id"] for x in c])) + r")\b", lambda m: "the " + m[1].replace("_", " "), t) if c else t  # noqa: E731
    see = re.sub(r"\b(the|a|an) the\b", "the", names(s["see"].replace("_", " ")), flags=re.I)
    look = " ".join(f"The {x['id'].replace('_', ' ')} is {x['look'].rstrip('.')}, exactly as in reference image {i + 1}." for i, x in enumerate(c))
    return " ".join(x for x in (f"{FRAMES[s['frame']][0]}: {see.rstrip('.')}.", f"{_s(fix, 260).rstrip('.')}." if fix else "", look, f"Place: {pl.rstrip('.')}." if pl else "", f"Light: {s['light'].rstrip('.')}." if s["light"] else "", p["stuff"].rstrip(".") + ".", PLACE_FOR.get(p["ratio"], ""), WHOLE) if x)


def portrait(p, c) -> str:
    return f"Character sheet of one single character: {c['look'].rstrip('.')}. Seen whole from head to feet, from the front, relaxed, looking at us, fully dressed if it is a person, alone on a plain light grey ground. {p['stuff']}. No text, no frame."


def _paint(M, words, ratio, refs, seed, plain):
    try:
        return M.GPU.shot(words, ratio, refs, seed, plain)
    except Exception as e:  # noqa: BLE001 - this one picture only; when nobody can paint any more the caller sees it at the count
        print("[director] a shot:", type(e).__name__, str(e)[:80], flush=True)
        return None


def paint_cast(p, M, on, old=None):
    """each character once -> p["faces"]: id -> JPEG. A character whose look didn't change keeps his portrait"""
    p["faces"] = {c["id"]: old["faces"][c["id"]] for c in p["cast"] if old and old.get("stuff") == p["stuff"] and c["id"] in old["faces"] and any(x["id"] == c["id"] and x["look"] == c["look"] for x in old["cast"])}
    todo = [c for c in p["cast"] if c["id"] not in p["faces"] and any(c["id"] in s["cast"] for s in p["scenes"])]
    if not todo:
        return
    on(f"نرسمو الشخصيات ({len(todo)}): كل واحد يقعد هو هو في الفيلم الكل")
    if len(todo) > 2:                                                    # 11.0 four on one page; the painter looks at a portrait in this size anyway
        import makhrej_acts as AC
        for k in range(0, len(todo), 4):
            if len(todo[k:k + 4]) > 2:
                p["faces"].update(AC.portraits(p, todo[k:k + 4], M))
        todo, all_ = [c for c in todo if c["id"] not in p["faces"]], len(todo)
    else:
        all_ = len(todo)
    with ThreadPoolExecutor(AT_ONCE) as ex:
        for c, b in zip(todo, ex.map(lambda c: _paint(M, portrait(p, c), "1:1", [], p["seed"], c["look"]), todo)):
            if b:
                p["faces"][c["id"]] = b
    if len(p["faces"]) < all_ / 2:
        raise NoPaint("the cast")


def paint_shots(p, M, on, which=None, fix=None, seed=0) -> dict:
    """-> {shot: picture}, several at a time"""
    todo, fix, done, out = [i for i in (which if which is not None else range(len(p["scenes"])))], fix or {}, [0], {}

    def one(i):
        s = p["scenes"][i]
        faces = [p["faces"][c["id"]] for c in p["cast"] if c["id"] in s["cast"] and c["id"] in p["faces"]][:3]
        paint = lambda n, s=s: _paint(M, described(p, s, fix.get(i, "")), p["ratio"], faces, p["seed"] + 17 * (i + 1) + seed + n, re.sub(r"_", " ", s["see"]))  # noqa: E731
        b = paint(0)
        im, two = whole(trimmed(_image(b))) if b else (None, False)
        if two:                                                          # two moments of one sentence, painted above each other: only the first one is asked for
            c = paint(7, simple(s))
            im2, two2 = whole(trimmed(_image(c))) if c else (None, True)
            b, im = (c, im2) if im2 is not None and not two2 else (b, half(im))
        done[0] += 1
        on(f"نرسمو اللقطات: {done[0]} من {len(todo)}", b)
        return im
    with ThreadPoolExecutor(AT_ONCE) as ex:
        for i, im in zip(todo, ex.map(one, todo)):
            if im is not None:
                out[i] = im
    return out


PAGE_SIZE = {"9:16": (768, 1360), "16:9": (1360, 768), "1:1": (1024, 1024), "4:5": (912, 1136)}


def large(im, ratio):
    """a picture from a page in the size of the others; its lines are made fine only when it is known that it stays (fine)"""
    return im if im.width >= 600 else im.resize(PAGE_SIZE.get(ratio, PAGE_SIZE["9:16"]), 1)


def fine(im, w, h):
    import numpy as np
    import toon
    from PIL import Image
    return Image.fromarray(np.ascontiguousarray(toon.finer(np.asarray(im.convert("RGB")), w, h)))


def paint_all(p, M, on, todo, fix=None, seed=0) -> tuple:
    """11.0 four shots on a page (makhrej_acts.py), and alone what no page gave. -> ({shot: picture}, {shot: a second one})"""
    import makhrej_acts as AC
    out, second = AC.paint_pages(p, M, on, todo, fix, seed) if len(todo) > 1 else ({}, {})
    lost = [i for i in todo if i not in out]
    if lost:
        out.update(paint_shots(p, M, on, lost[:max(0, M.GPU.left())], fix, seed))
    return out, second


def nearer(im, face, k=.66):
    """the same picture from nearer, on the face"""
    w, h = im.size
    x, y = ((face[0] + face[2]) / 200, (face[1] + face[3]) / 200 + .06) if face else (.5, .42)
    cw, ch = int(w * k), int(h * k)
    a, b = int(max(0, min(w - cw, x * w - cw / 2))), int(max(0, min(h - ch, y * h - ch / 2)))
    return im.crop((a, b, a + cw, b + ch)).resize((w, h), 1), (a / w, b / h, k)


def distance(im):
    """how near each thing in a painted picture is (alive.py), or None"""
    try:
        import alive
        import numpy as np
        with alive._lock:
            return alive._depth(np.asarray(im)[:, :, ::-1])
    except Exception as e:  # noqa: BLE001 - without it the camera moves over the picture instead of into it
        print("[director] depth:", type(e).__name__, str(e)[:80], flush=True)
        return None


# ------------------------------------------------------------------ the eye
def sheet(pics, names, high=600, row=6) -> bytes:
    """pictures side by side, each with its name above it"""
    from PIL import Image, ImageDraw, ImageFont
    ims = [p.resize((round(p.width * high / p.height), high), 1) for p in pics]
    font, rows = ImageFont.load_default(30), [list(range(i, min(i + row, len(ims)))) for i in range(0, len(ims), row)]
    o = Image.new("RGB", (max(sum(ims[i].width + 10 for i in r) for r in rows) + 10, (high + 50) * len(rows)), (18, 18, 22))
    dr = ImageDraw.Draw(o)
    for k, r in enumerate(rows):
        x = 10
        for i in r:
            dr.text((x + 4, k * (high + 50) + 6), str(names[i]), fill=(255, 255, 255), font=font)
            o.paste(ims[i], (x, k * (high + 50) + 44))
            x += ims[i].width + 10
    return _bytes(o, 86)


def look(p, w, ask, which, M, on) -> dict:
    """the shots beside the portraits, four at a time -> {shot: {shows, same, flaw, face, mark, fix, wish, bad}}"""
    out, sc = {}, p["scenes"]
    see = {d["id"]: d for d in w["details"] if d["k"] not in M.GLOBAL}
    for n in range(0, len(which), 4):
        js = which[n:n + 4]
        who = [c["id"] for c in p["cast"] if c["id"] in p["faces"] and any(c["id"] in sc[j]["cast"] for j in js)]
        l, wish = [], False
        for j in js:
            x = [f"{i}. {see[i]['what']}" for i in sc[j]["does"] if i in see][:4]
            wish = wish or bool(x)
            l.append(f"shot {j + 1} must show: {sc[j]['see'].replace('_', ' ')}. In it: {', '.join(sc[j]['cast']) or 'nobody of the portraits'}. Meanwhile one hears{' ' + sc[j]['who'].replace('_', ' ') if sc[j]['who'] in sc[j]['cast'] else ''}: «{sc[j]['say']}»" + (f". Wishes: {'; '.join(x)}" if x else ""))
        parts = ([M._img(sheet([_image(p["faces"][i]) for i in who], who, 420))] if who else []) + [M._img(sheet([sc[j]["file"] for j in js], [f"SHOT {j + 1}" for j in js], 640))]
        on("يتفرّج في كل لقطة ويقارنها بالشخصيات", None)
        a = ask([*parts, {"text": EYE.format(cast="The first picture: the portraits of its characters, with their names. " if who else "", n=len(js), l="\n".join(l), wishes="wish = for each wish that is named at the shot: is it seen? {\"its number\":\"yes|partly|no\"}\n" if wish else "", wish=',"wish":{"3":"yes"}' if wish else "")}], 260 * len(js) + 200, None)
        for x in a.get("shots") if isinstance(a, dict) and isinstance(a.get("shots"), list) else []:
            try:
                j = int(x.get("n")) - 1
                if j not in js:
                    continue
                f = [float(v) for v in x.get("face") or []]
                f = f if len(f) == 4 and 0 <= f[0] < f[2] <= 100 and 0 <= f[1] < f[3] <= 100 else []
                mark = max(1.0, min(10.0, float(x.get("mark") or 6)))
            except (TypeError, ValueError, AttributeError):
                continue
            flaw = _s(x.get("flaw"), 120)
            flaw = "" if re.match(r"^(?:none|no\b|nothing|empty|n/?a|-)", flaw, re.I) else flaw
            sh, sa = _s(x.get("shows"), 8).lower(), _s(x.get("same"), 8).lower()
            out[j] = {"shows": sh, "same": sa, "flaw": flaw, "face": f, "mark": mark, "fix": _s(x.get("fix"), 260), "wish": {int(k): str(v).lower() for k, v in x["wish"].items() if str(k).isdigit()} if isinstance(x.get("wish"), dict) else {},
                      "bad": (4 if sh == "no" else 1.5 if sh == "partly" else 0) + (3 if sa == "no" else 0) + (2.5 if flaw else 0) + max(0, 7 - mark) * .8}
    return out


# ------------------------------------------------------------------ the shots that really move
ACTS = r"\b(?:leap|jump|run|rac|chas|fly|flie|fall|fell|burst|break|smash|throw|swing|climb|danc|gallop|swim|div|blow|storm|pour|roar|explod|turn|open|wav|spin|rid|sail|crash|rush|walk)\w*"
MOVES, WHOLE_WAIT = 3, 420                                                # so many shots, and so many seconds for all of them: the free houses give each account a little per day
STAYS = """A picture of a film was brought to life. First the picture itself, then {n} moments of what came out, from left to right. It should be: {see}
Is it good enough for the film? no, when a face or body melts or changes into somebody else, a second copy appears, arms or legs grow or vanish, or nothing at all moves.
ONE JSON: {{"good":true or false,"what":"what is wrong, at most 10 words, or empty"}}"""


def strongest(sc) -> list:
    """which shots gain most when they really move: something is done in them, they come late in the film, they are long enough to be seen and not too long for a clip"""
    def worth(i):
        s = sc[i]
        k = len(set(re.findall(ACTS, s["see"].lower())))
        return 1.2 * min(3, k) + (1.4 if .6 < i / max(1, len(sc) - 1) < .92 else 0) + (.8 if not i else 0) - (1.5 if s["frame"] == "detail" else 0) - max(0, s["secs"] - 5) * .6 - (2 if s["secs"] < 1.8 else 0)
    l = sorted((i for i in range(len(sc)) if not sc[i].get("near") and re.search(ACTS, sc[i]["see"], re.I)), key=worth, reverse=True)
    return [i for i in l if worth(i) > 1][:MOVES]


def moments(mp4, n=3, first=.35) -> list:
    import cv2
    from PIL import Image
    c = cv2.VideoCapture(str(mp4))
    m, out = int(c.get(7)), []
    for k in range(n):
        c.set(1, int((m - 2) * (first + (1 - first) * k / max(1, n - 1))))
        ok, f = c.read()
        if ok:
            out.append(Image.fromarray(f[:, :, ::-1].copy()))
    c.release()
    return out


def move(p, w, ask, on, M, most=WHOLE_WAIT):
    """the strongest painted shots become real film for a few seconds, when a free house has room. What doesn't hold up is left as the painted picture with its camera"""
    import tempfile
    from pathlib import Path
    if not getattr(M, "MOVE", None):
        return
    sc, end, d = p["scenes"], time.time() + most, Path(tempfile.gettempdir()) / "tahya-clips"
    d.mkdir(exist_ok=True)
    for f in d.glob("*.mp4"):
        if time.time() - f.stat().st_mtime > 2 * 86400:
            f.unlink(missing_ok=True)
    l = [i for i in strongest(sc) if not sc[i].get("clip")][:MOVES - sum(bool(s.get("clip")) for s in sc)]
    for k, i in enumerate(l):
        if time.time() > end - 60:
            break
        s = sc[i]
        on(f"نحرّكو اللقطات القويّة بالحقّ: {k + 1} من {len(l)}")
        who = " ".join(f"The {c['id'].replace('_', ' ')} is {c['look'].split(',')[0]}." for c in p["cast"] if c["id"] in s["cast"])
        try:
            b = M.MOVE(f"{s['see'].replace('_', ' ').rstrip('.')}. {who} {_s(s['light'], 80)}. Natural continuous movement, the camera {({'push': 'moves slowly closer', 'pull': 'moves slowly back', 'left': 'glides to the left', 'right': 'glides to the right', 'rise': 'rises', 'drop': 'sinks', 'follow': 'follows'}).get(s['cam'], 'stands still')}. The drawing style stays exactly the same.", _bytes(s["file"]), p["ratio"], min(5.0, max(2.0, s["secs"])))
        except Exception as e:  # noqa: BLE001 - nobody can now: the film is whole without it
            print("[director] no moving shot:", type(e).__name__, str(e)[:100], flush=True)
            return
        if not b:
            return
        f = d / f"{int(time.time() * 1000):x}{i}.mp4"
        f.write_bytes(b)
        m = moments(f)
        a = ask([M._img(sheet([s["file"], *m], ["THE PICTURE"] + [str(q + 1) for q in range(len(m))], 520)), {"text": STAYS.format(n=len(m), see=s["see"].replace("_", " "))}], 200, None) if len(m) > 1 else {}
        if isinstance(a, dict) and a.get("good") is True:
            s["clip"] = str(f)
        else:
            f.unlink(missing_ok=True)


# ------------------------------------------------------------------ 10.6 the drawing that comes after
LATER = """These are {n} drawings of an animated film, each with its number above it. To each one a second drawing is made that comes right after it: that is how it moves.
{l}
then = 12 to 34 words in English: the ONE movement that has happened a moment later, the one that belongs to what is told, large enough to be seen at once: who, which arm, hand, leg, wing or head, where it was, where it is NOW, and that it isn't in its old place any more: «the girl's arm that pointed up is down now: it hangs at her side, nobody points any more». Only somebody or something that you see in this drawing. Nobody comes in, nobody leaves, the camera and the place stay. What somebody holds or carries stays in that hand; when that hand moves, say where the thing goes with it.
Where it says SPEAKS, only hands, arms or a tail move: the head and the face stay as they are.
Where it says MOUTH, "then" is only his mouth: «the wolf has shut his mouth completely» when it is open in this drawing, «the wolf opens his mouth wide, as one who speaks» when it is shut. Beside it "mouth" = open or shut, how it is NOW in this drawing. When one doesn't see his mouth: worth 0.
again = true when the movement goes to and fro by itself: walking, waving, wings, rowing, hammering, a tail.
quick = true when it is sudden: a jump, a blow, a fright.
worth = 0 to 3: how much the film gains by it. 0 when nothing in this drawing can move.
ONE JSON: {{"shots":[{{"n":number,"then":"","again":false,"quick":false,"mouth":"","worth":2}}]}}"""
NEXT = "The same drawing one moment later. What has changed: {then}. Whoever moved has left the old pose completely; every person has two arms and two hands, no more. Everything else stays exactly as it is in reference image 1: the same camera and distance, the same place, light and colours, the same faces and clothes, everything that somebody holds or carries is still there, the same hand of the painter. One single continuous picture that fills the whole frame. No text, no frame."
PAIRS = """{n} pairs of drawings from an animated film, each with its number. On the left a drawing, on the right the one that comes a moment later. It should have happened: {l}
good = false when somebody has turned into somebody else, is there twice, has an arm, hand or leg too many or too few, when something is melted or cut off, when a thing that he held or carried on the left is gone on the right, or when one sees no movement at all.
First count on the right, person by person: arms, hands, legs. An arm in its old place and the same arm in its new place are three arms: not good.
ONE JSON: {{"pairs":[{{"n":number,"counted":"e.g. girl 2 arms 2 hands 2 legs, wolf 4 legs","good":true}}]}}"""
STEPS = {"anime": 14, "comic": 12}                                       # so many second paintings at most for one film; the others get 9


def later(p, ask, on, M, voices):
    """the shots that gain most by it get a second painting: s["then"] = {"to": the picture, "box", "again", "quick", "face": it stays}. Only as many as the painter still gives today"""
    import anim
    if not anim.on_():
        return
    sc = p["scenes"]
    l = [i for i, s in enumerate(sc) if not s.get("clip") and not s.get("near") and not s.get("then") and s.get("file") is not None and s["secs"] >= 1.6]
    room = min(STEPS.get(p["medium"], 9) - sum(bool(s.get("then")) for s in sc), M.GPU.left() - 2)
    if room < 1 or not l:
        return
    on("يخمّم في الحركة: شنوّة يصير لحظة بعد كل تصويرة")
    asked, beast = {}, {j for j in l if j in voices and sc[j]["say"] and sc[j]["who"] in sc[j]["cast"] and not talks(sc[j])}      # he speaks and the engine knows no such face: his mouth is painted
    for n in range(0, len(l), 8):
        js = l[n:n + 8]
        a = ask([M._img(sheet([sc[j]["file"] for j in js], [str(j + 1) for j in js], 520, 4)), {"text": LATER.format(n=len(js), l="\n".join(f"{j + 1}. {sc[j]['see'].replace('_', ' ')}" + (f" SPEAKS: {sc[j]['who'].replace('_', ' ')}." if talks(sc[j], j in voices) else f" MOUTH: {sc[j]['who'].replace('_', ' ')}." if j in beast else "") for j in js))}], 1500, None)
        for x in a.get("shots") if isinstance(a, dict) and isinstance(a.get("shots"), list) else []:
            try:
                j, worth = int(x.get("n")) - 1, float(x.get("worth") or 0)
            except (TypeError, ValueError, AttributeError):
                continue
            if j in js and len(_s(x.get("then")).split()) > 3 and worth > 0:
                m = _s(x.get("mouth"), 8).lower() if j in beast else ""
                if j in beast and m not in ("open", "shut"):
                    continue
                asked[j] = (worth + (1.5 if m else 0), _s(x["then"], 240).rstrip("."), x.get("again") is True and not m, x.get("quick") is True, m)
    todo = sorted(asked, key=lambda j: (-asked[j][0], -sc[j]["secs"]))[:room]
    if not todo:
        return
    done, turn = [0], 0

    def paint(j):
        b = _paint(M, NEXT.format(then=names_out(p, sc[j], asked[j][1])), p["ratio"], [_bytes(sc[j]["file"], 92)], p["seed"] + 17 * (j + 1) + 5003 + 331 * turn, asked[j][1])
        done[0] += 1
        on(f"نرسمو التصويرة اللي بعدها: {min(done[0], len(todo))} من {len(todo)}", b)
        if not b:
            return None
        s = sc[j]
        im, two = whole(trimmed(_image(b)))
        return None if two else anim.follows(s["file"], im, s.get("face") if talks(s, j in voices) else None)
    lost = todo
    for turn in (0, 1):                                                  # a painter who gave somebody a third arm, or moved nothing, gets one more try
        lost = lost[:max(0, min(4, M.GPU.left() - 2))] if turn else lost
        if not lost:
            break
        with ThreadPoolExecutor(AT_ONCE) as ex:
            got = {j: r for j, r in zip(lost, ex.map(paint, lost)) if r}
        for n in range(0, len(got), 3):                                  # somebody looks at each pair before it moves; what nobody has seen stays still
            js = list(got)[n:n + 3]
            pics = [q for j in js for q in (sc[j]["file"], got[j]["to"])]
            a = ask([M._img(sheet(pics, [f"{j + 1}{q}" for j in js for q in (" ->", "")], 620)), {"text": PAIRS.format(n=len(js), l="; ".join(f"{j + 1}. {asked[j][1]}" for j in js))}], 600, None)
            good = {int(x["n"]) - 1 for x in a["pairs"] if isinstance(x, dict) and str(x.get("n")).isdigit() and x.get("good") is True} if isinstance(a, dict) and isinstance(a.get("pairs"), list) else set()
            for j in js:
                if j in good:
                    sc[j]["then"] = {**got[j], "again": asked[j][2], "quick": asked[j][3], "mouth": asked[j][4], "what": asked[j][1]}
        lost = [j for j in lost if not sc[j].get("then")]


GOES = """These are {n} drawings of an animated film, each with its number above it. Each one becomes a shot of about three seconds that begins with exactly this drawing, and somebody draws every picture of its movement after your words.
{l}
go = 15 to 45 words in English, present tense, as one directs an animator: who moves which part of the body, from where to where, and what follows from it (cloak, hair, branches, water). One movement that a body can really do in three seconds from this pose, the one that belongs to what is told. Only who and what you see in this drawing; nobody and nothing new comes in, nothing turns into something else. Who walks: which way (towards us, to the left, away from us) and that the legs step. What somebody holds stays in his hand, or say where he puts it. Whoever is small in the drawing loses his face when he moves quickly: he moves slowly. A leap, a fall or a fight: only how it begins. No camera, no change of light, no feeling without what one sees of it.
Where it says SPEAKS: the head stays where it is, a hand or the shoulders go with the words. Where it says TALKS: this creature's jaw opens and closes with its words.
stays = true when everybody stays in his place: talks, looks, breathes, waits, sleeps, holds something. false when somebody walks, runs, jumps, bends down, falls, turns round, or something flies, breaks or falls.
box = [left, top, right, bottom] in per cent of the drawing: everybody and everything that moves, whole, from hair to shoes, with the room the movement needs. Not more than that: this part alone is drawn anew, the smaller it is the finer it becomes.
face = the height of the smallest human face in that box whose eyes one sees, from chin to hairline, in per cent of the drawing's height; 0 when there is none.
ONE JSON: {{"shots":[{{"n":number,"go":"","stays":true,"box":[0,0,100,100],"face":0}}]}}"""


def where(x) -> dict:
    """the part of the drawing that moves, and how small a face in it is, both in per cent; what makes no sense isn't in it"""
    num, out = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool), {}  # noqa: E731
    b = x.get("box")
    if isinstance(b, list) and len(b) == 4 and all(map(num, b)):
        b = [min(100.0, max(0.0, float(v))) for v in b]
        if b[2] - b[0] >= 8 and b[3] - b[1] >= 8:
            out["box"] = b
    if num(x.get("face")) and 0 < x["face"] <= 100:
        out["face"] = float(x["face"])
    return out


def told_moves(l, ask, M) -> dict:
    """l: [(number, picture, what one sees and who speaks)] -> {number: {"what", "stays"}}; who gets no answer isn't in it"""
    got = {}
    for n in range(0, len(l), 8):
        part = l[n:n + 8]
        a = ask([M._img(sheet([q[1] for q in part], [str(q[0]) for q in part], 520, 4)), {"text": GOES.format(n=len(part), l="\n".join(f"{q[0]}. {q[2]}" for q in part))}], 1600, None)
        for x in a.get("shots") if isinstance(a, dict) and isinstance(a.get("shots"), list) else []:
            if isinstance(x, dict) and str(x.get("n")).isdigit() and int(x["n"]) in {q[0] for q in part} and 6 < len(_s(x.get("go"), 330).split()) < 70:
                got[int(x["n"])] = {"what": _s(x["go"], 330).rstrip("."), "stays": x.get("stays") is True, **where(x)}
    return got


WATCH = """{n} rows from an animated film. In each row first the drawing, then five moments of the movement that was made out of it, a to e, from left to right in time. What should happen: {l}
The one who drew the movement is good at the beginning, and sometimes loses it on the way. Look at each moment from a to e and stop at the first one with a mistake that a viewer would see at once: a face, a head or a body melts, is smeared or becomes somebody else's; a face has lost its eyes or its mouth; somebody is there twice; he has arms, legs or hands too many or too few; what he held has become something else or hangs in the air; he slides over the ground without a step. A hand that is blurred because it is quick is all right, and so is a movement other than the one that was asked for, if it looks right.
"until" = the letter of the last moment before that mistake, "e" when all five are right, "none" when "a" is wrong already.
ONE JSON: {{"shots":[{{"n":number,"until":"a" | "b" | "c" | "d" | "e" | "none","why":"at most 8 words"}}]}}"""


def watched(l, ask, M) -> dict:
    """somebody looks at every movement before it is in the film. l: [(number, the part of the drawing that moves, its film, what should happen)] -> {number: how much of it is good, 0..1}; what nobody looked at isn't in it"""
    got = {}
    for n in range(0, len(l), 3):
        part, pics, names = l[n:n + 3], [], []
        for i, im, f, _ in part:
            q = moments(f, 5, .2)
            q = [im.resize(q[0].size) if q else im, *q]
            pics, names = pics + (q + [q[0]] * 6)[:6], names + [str(i), *(f"{i} {k}" for k in "abcde")]
        a = ask([M._img(sheet(pics, names, 480, 6)), {"text": WATCH.format(n=len(part), l="; ".join(f"{i}. {t}" for i, _, _, t in part))}], 500, None)
        for x in a.get("shots") if isinstance(a, dict) and isinstance(a.get("shots"), list) else []:
            if isinstance(x, dict) and str(x.get("n")).isdigit() and int(x["n"]) in {q[0] for q in part} and x.get("until") in ("a", "b", "c", "d", "e", "none"):
                got[int(x["n"])] = v = 0.0 if x["until"] == "none" else ("abcde".index(x["until"]) + 1) / 5
                if v < 1:
                    print("[director] this movement is good for", v, "of it:", x["n"], _s(x.get("why"), 80), flush=True)
    return got


def going(p, ask, on, M, voices):
    """10.7 what moves in each shot, told to the one who draws the movement (living.py): s["go"] = {"what", "stays"}. A maker who isn't told lets people slide away backwards"""
    import living
    if not living.on_():
        return
    sc = p["scenes"]
    l = [i for i, s in enumerate(sc) if s.get("cast") and not s.get("clip") and not s.get("near") and not s.get("go") and s.get("file") is not None and s["secs"] >= 1.3]
    if not l:
        return
    on("يكتب لكل مشهد شنوّة يتحرّك فيه بالضبط")

    def line(j):
        s, w = sc[j], sc[j]["who"].replace("_", " ")
        end = names_out(p, s, _s(s["then"]["what"], 240)) if (s.get("then") or {}).get("what") else ""
        return s["see"].replace("_", " ") + (f" At the end: {end}." if end else "") + (f" SPEAKS: {w}." if talks(s, j in voices) else f" TALKS: {w}." if j in voices and s["who"] in s["cast"] else "")
    for n, g in told_moves([(j + 1, sc[j]["file"], line(j)) for j in l], ask, M).items():
        sc[n - 1]["go"] = g


FOURS = """These are {n} drawings of an animated film, each with its number above it. For each of them an animator makes four small drawings, a, b, c, d, which are shown one after another like a flip book: that is how it moves.
{l}
kind = "round" when the movement goes on and on and its fourth drawing leads back to the first: walking, running, waving, flying, rocking, singing, laughing, stroking, breathing in sleep, an animal that listens and sniffs. "once" when something happens: somebody points, jumps, gets up, bends down, turns round, opens a door, hands something over.
a, b, c, d = what one sees in each of the four, 8 to 24 words in English each: who, and where his arms, hands, legs, wings, head, ears, eyes and mouth are in THAT drawing: «the girl's arm is halfway up, the elbow bent, the hand in front of her shoulder». It is the one movement that belongs to what is told, large enough to be seen at once in a small picture, and every drawing is clearly another one than the one before. Only who and what you see in this drawing: nobody comes in, nobody leaves, who turns his back to us stays so, what somebody holds stays in the same hand. Name in each of the four everybody who is in the drawing, and what he holds. Nobody goes far: a jump is three moments in the air, higher, lower, lowest, not from the bed to the floor; the head, one arm, the ears, the face move, the rest stays as in the drawing.
For "once": a = before it happens, b = in the middle of it, c = it has happened. The drawing that you see may be any of the three; of that one say «as in the drawing». Leave d empty.
Where it says SPEAKS and one sees the speaker's mouth in this drawing: kind = "talk" and a to d stay empty, his mouth is drawn shut, half open and open by itself. When one doesn't see his mouth: another kind.
fast = true for walking, running, jumping, a blow, a fright, laughing.
box = [left, top, right, bottom] in per cent of the drawing: everybody who moves, whole, from hair to shoes, with the room that the movement needs.
face = the height of the largest face among those who move, from chin to hairline, in per cent of the drawing's height; 0 when there is none.
worth = 0 to 3: how much the film gains by it. 0 when nobody and nothing in this drawing can move.
ONE JSON: {{"shots":[{{"n":number,"kind":"round" | "once" | "talk","a":"","b":"","c":"","d":"","fast":false,"box":[0,0,100,100],"face":0,"worth":2}}]}}"""
ROWS = """{n} rows from the table of an animator, each with its number. In each row first the drawing of the film, then the four drawings a, b, c, d that were made from it. What should be seen: {l}
Look at each of the four alone, and count in it, person by person and animal by animal: heads, arms, hands, legs.
bad = the letters of those that a viewer must not see: somebody is there twice, or has become somebody else; a face is melted or smeared, has lost an eye or its mouth; arms, hands or legs too many or too few; a body is cut off or belongs to two; a thing that he holds in the other drawings is gone; there is a text, a number or a frame in it; it is another place, or seen from another distance. "" when all four are right. That a movement isn't exactly the one that was asked for is no mistake.
Where somebody speaks his head alone is used from some of them, on the body of a good one: then also head = [left, top, right, bottom] in per cent of ONE small drawing, his whole head with hair, hood, hat and ears; heads = the letters of those in which this head is well drawn, whatever his body looks like. Elsewhere leave both empty.
ONE JSON: {{"rows":[{{"n":number,"counted":"e.g. a 1 girl 2 arms, b 1 girl 2 arms, c 1 girl 2 arms, d 2 girls","bad":"d","head":[],"heads":""}}]}}"""


def told(l, ask, M) -> dict:
    """10.8 l: [(number, picture, what one sees and who speaks)] -> {number: the four drawings of its movement, as toon.words wants them}; who gets no answer isn't in it"""
    got = {}
    for n in range(0, len(l), 8):
        part = l[n:n + 8]
        a = ask([M._img(sheet([q[1] for q in part], [str(q[0]) for q in part], 520, 4)), {"text": FOURS.format(n=len(part), l="\n".join(f"{q[0]}. {q[2]}" for q in part))}], 3200, None)
        for x in a.get("shots") if isinstance(a, dict) and isinstance(a.get("shots"), list) else []:
            if not isinstance(x, dict) or not str(x.get("n")).isdigit() or int(x["n"]) not in {q[0] for q in part}:
                continue
            k, z = x.get("kind"), {q: _s(x.get(q), 200).rstrip(".") for q in "abcd"}
            worth = min(3.0, max(0.0, float(x["worth"]))) if isinstance(x.get("worth"), (int, float)) else 1.0
            speaks = "SPEAKS" in next(q[2] for q in part if q[0] == int(x["n"]))
            if k == "talk" and speaks or k in ("round", "once") and worth > 0 and all(len(z[q].split()) > 2 for q in ("abcd" if k == "round" else "abc")):
                got[int(x["n"])] = {"kind": k, **(z if k != "talk" else {}), "fast": x.get("fast") is True, "worth": worth + (2 if k == "talk" else 0), **where(x)}
            elif worth == 0:
                got[int(x["n"])] = {"kind": "", "worth": 0}
    return got


def _sheet(M, *a):
    """the painter of sheets; an older one paints them like every picture"""
    try:
        return (getattr(M.GPU, "sheet", None) or M.GPU.shot)(*a)
    except Exception as e:  # noqa: BLE001 - this one shot only
        print("[director] a sheet:", type(e).__name__, str(e)[:80], flush=True)
        return None


def right(l, ask, M) -> dict:
    """10.8 somebody looks at every drawing before it is in the film. l: [(number, the drawing of the film, its four drawings, what should be seen)] -> {number: {"have": the letters of the good ones, "head", "heads": of the one who speaks}}; what nobody looked at isn't in it"""
    got = {}
    for n in range(0, len(l), 3):
        part, pics, names = l[n:n + 3], [], []
        for i, im, four, _ in part:
            pics, names = pics + [im.resize(four[0].size), *four], names + [str(i), *(f"{i} {k}" for k in "abcd")]
        q = [M._img(sheet(pics, names, 620, 5)), {"text": ROWS.format(n=len(part), l="; ".join(f"{i}. {t}" for i, _, _, t in part))}]
        for _ in range(2):                                               # a brain that said nothing is asked once more: a sheet costs more than a question
            a = ask(q, 700, None)
            rows = [x for x in a["rows"] if isinstance(x, dict) and str(x.get("n")).isdigit() and isinstance(x.get("bad"), str)] if isinstance(a, dict) and isinstance(a.get("rows"), list) else []
            if rows:
                break
        for x in rows:
            if int(x["n"]) in {q[0] for q in part}:
                b = x.get("head")
                b = [float(v) for v in b] if isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) and 0 <= v <= 100 for v in b) else []
                b = b if b and 5 < b[2] - b[0] < 80 and 4 < b[3] - b[1] < 70 else None
                got[int(x["n"])] = {"have": "".join(k for k in "abcd" if k not in x["bad"].lower()), "head": b, "heads": "".join(k for k in "abcd" if b and k in str(x.get("heads") or "").lower())}
                if x["bad"]:
                    print("[director] drawings left out:", x["n"], x["bad"][:8], _s(x.get("counted"), 90), flush=True)
    return got


def reels(l, p, ask, on, M, room) -> dict:
    """10.8 clean drawings for shots (toon.py). l: {number: {"file": its painting, "see", "cast", "who", "speaks": does he say something here, "mouth": is his mouth known to be seen, "secs"}}
    -> {number: {"pics", "is", "kind", "fast", "part": which part of the painting its drawings show, 0..1}}. What can't be had isn't in it"""
    import toon
    from PIL import Image
    if room < 1 or not l:
        return {}
    on("يخمّم في الحركة: شنوّة يتبدّل في كل تصويرة")
    plain = lambda j: l[j]["see"].replace("_", " ")  # noqa: E731
    who = lambda j: str(l[j]["who"]).replace("_", " ")  # noqa: E731
    z = told([(j + 1, l[j]["file"], plain(j) + (f" SPEAKS: {who(j)}." if l[j]["speaks"] else "")) for j in l], ask, M)
    z = {j: z.get(j + 1) or ({"kind": "talk", "worth": 2} if l[j]["speaks"] and l[j]["mouth"] else {**toon.quiet(["the " + c.replace("_", " ") for c in l[j]["cast"]]), "worth": .5} if l[j]["cast"] else {"kind": "", "worth": 0}) for j in l}
    todo = sorted((j for j in l if z[j]["kind"]), key=lambda j: (-z[j]["worth"], -l[j]["secs"]))[:room]
    for j in todo:
        z[j].update({k: names_out(p, l[j], z[j][k]) for k in "abcd" if z[j].get(k)}, who="the " + who(j))
    done, turn, best = [0], 0, {}

    def paint(j):
        im = l[j]["file"]
        q = (0, 0, *im.size) if l[j].get("whole") else toon.part(*im.size, z[j].get("box"), z[j].get("face") or 0)
        cut = im.crop(q)
        b = _sheet(M, toon.words(z[j]), p["ratio"], [_bytes(cut, 92)], p["seed"] + 17 * (j + 1) + 5003 + 331 * turn, plain(j))
        done[0] += 1
        on(f"نرسمو الحركة: {min(done[0], len(todo))} من {len(todo)}، أربع تصاور لكل مشهد", b)
        if not b:
            return None
        four = _image(b)
        return q, cut, four, [Image.fromarray(x) for x in toon.cells(four)]
    lost = todo
    for turn in (0, 1):                                                  # a sheet with too few good drawings is painted once more
        lost = lost[:max(0, min(8, M.GPU.left() - 2))] if turn else lost
        if not lost:
            break
        with ThreadPoolExecutor(AT_ONCE) as ex:
            got = {j: r for j, r in zip(lost, ex.map(paint, lost)) if r}
        what = lambda j: f"{who(j)} speaks: mouth shut, half open, open, a blink" if z[j]["kind"] == "talk" else plain(j)  # noqa: E731
        ok = right([(j + 1, got[j][1], got[j][3], what(j)) for j in got], ask, M)
        for n, j in enumerate(got):
            on(f"يركّب التصاور فوق بعضها: {n + 1} من {len(got)}")
            q, cut, four, _ = got[j]
            w, h = l[j]["file"].size
            e, kind = ok.get(j + 1) or {"have": "", "head": None, "heads": ""}, z[j]["kind"]
            may = "".join(sorted({*e["have"], *(e["heads"] if kind == "talk" and e["have"] else "")}))
            r = toon.reel(four, w, h, e["have"], kind, e["heads"], e["head"], cut) if toon.enough(kind, may) else None
            if r and toon.enough(kind, r["is"]) and (j not in best or len(r["is"]) > len(best[j]["is"])):
                c, kw, kh = r.pop("cut"), (q[2] - q[0]) / w, (q[3] - q[1]) / h
                best[j] = {**r, "kind": z[j]["kind"], "fast": z[j].get("fast", False), "worth": z[j].get("worth", 1), "did": [str(z[j].get(k) or "") for k in "abc" if k in r["is"]], "part": [q[0] / w + c[0] * kw, q[1] / h + c[1] * kh, q[0] / w + c[2] * kw, q[1] / h + c[3] * kh]}
        for j in lost:                                                   # a large movement of which hardly one drawing came out: the next sheet is the painting itself, and only the faces change
            if z[j]["kind"] in ("round", "once") and j + 1 in ok and len(ok[j + 1]["have"]) < 2 and l[j]["cast"]:
                z[j] = {**z[j], **toon.quiet(["the " + c.replace("_", " ") for c in l[j]["cast"]])}
        # nobody could look at it: nobody will look at the next one either. First those that have nothing, then those that hardly move
        lost = sorted((j for j in lost if not (j in best and toon.rich(z[j]["kind"], best[j]["is"])) and (j not in got or j + 1 in ok)), key=lambda j: (j in best, todo.index(j)))
    return best


def further(got, l, p, ask, on, M, least=2.3) -> int:
    """11.0 a shot lasts three seconds and its movement was over after one. So the strongest ones get a second sheet that goes on from their last drawing: eight drawings, one thing follows from the other.
    As many as the painter still gives today. got: what reels() gave, changed here. -> how many go on"""
    import toon
    todo = sorted((j for j, r in got.items() if r["kind"] in ("once", "round") and l[j]["secs"] >= least), key=lambda j: (-(got[j].get("worth") or 1), -l[j]["secs"]))[:max(0, M.GPU.left() - 3)]
    if not todo:
        return 0
    last = {j: len(got[j]["pics"]) - 1 if got[j]["kind"] == "round" or "d" not in got[j]["is"] else got[j]["is"].index("c") for j in todo}
    went = lambda j: _s(" ".join(got[j].get("did") or []), 300)  # noqa: E731
    l2 = {j: {**l[j], "file": _image(got[j]["pics"][last[j]]), "see": f"{l[j]['see'].rstrip('. ')}. JUST HAPPENED: {went(j) or 'the movement that one sees here'}. This drawing is the end of that; now comes what the same ones do NEXT, one more movement that follows from it, and it isn't that one again", "speaks": False, "mouth": False, "whole": True, "secs": l[j]["secs"] / 2} for j in todo}
    n = 0
    for j, r in reels(l2, p, ask, on, M, len(todo)).items():
        a, q = got[j], r["part"]
        if r["kind"] == "little" and not toon.rich("round", r["is"]) or min(q[2] - q[0], q[3] - q[1]) < .84:
            continue
        pics = []
        for b in a["pics"]:                                              # the first ones are cut as the second ones are: one camera
            im = _image(b)
            w, h = im.size
            pics.append(_bytes(im.crop((round(q[0] * w), round(q[1] * h), round(q[2] * w), round(q[3] * h))).resize((w, h), 1), 95))
        o, kw, kh = a["part"], a["part"][2] - a["part"][0], a["part"][3] - a["part"][1]
        a.update(pics=pics + r["pics"], part=[o[0] + q[0] * kw, o[1] + q[1] * kh, o[0] + q[2] * kw, o[1] + q[3] * kh], then={k: r.get(k) for k in ("is", "kind", "fast", "much", "off")} | {"at": len(pics)})
        n += 1
    return n


def drawn(p, ask, on, M, voices) -> int:
    """10.8 each shot gets its four clean drawings: s["reel"], and its first drawing is the shot's picture from now on. -> how many shots move. Who gets none stays a painting under the camera"""
    import toon
    sc = p["scenes"]
    l = {i: {"file": s["file"], "see": s["see"], "cast": s["cast"], "who": s["who"], "secs": s["secs"], "speaks": bool(i in voices and s.get("say") and s["who"] in s["cast"]), "mouth": talks(s, i in voices)}
         for i, s in enumerate(sc) if not s.get("clip") and not s.get("near") and not s.get("reel") and s.get("file") is not None and s["secs"] >= .9}
    got = reels(l, p, ask, on, M, min(len(l), M.GPU.left() - 2))
    try:
        further(got, l, p, ask, on, M)
    except Exception as e:  # noqa: BLE001 - one movement each is there
        print("[director] the second movement:", type(e).__name__, str(e)[:120], flush=True)
    for j, r in got.items():
        s = sc[j]
        s["face"] = toon.inside(r["part"], s["face"]) if s.get("face") else []
        s["reel"], s["was"], s["file"] = r, s["file"], _image(r["pics"][0])
    return len(got)


def talks(s, heard=True) -> bool:
    """is the one who speaks here seen, and his face?"""
    return bool(heard and s.get("say") and s["who"] in s["cast"] and s.get("face") and s.get("human"))


def names_out(p, s, t) -> str:
    """the painter knows no ids"""
    for i in s["cast"]:
        t = re.sub(rf"\b(?:the )?{re.escape(i)}\b|\b(?:the )?{re.escape(i.replace('_', ' '))}\b", "the " + i.replace("_", " "), t, flags=re.I)
    return t


def fitted(clip, secs) -> str | None:
    """a clip as long as its shot: a little slower or faster, never a standing picture at its end; new pictures between the old ones when it had few"""
    import subprocess
    from pathlib import Path
    from media import ff
    q = C.probe(clip, ff())
    k = secs / max(.1, q["d"] - .05)
    if k > 1.7:
        return None
    o = Path(clip).with_suffix(f".{round(secs * 100)}.mp4")
    if not o.exists():
        r = subprocess.run([ff(), "-y", "-loglevel", "error", "-i", str(clip), "-t", f"{q['d']:.3f}", "-an", "-vf", f"setpts={max(.6, k):.4f}*PTS,minterpolate=fps={C.FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,tpad=stop_mode=clone:stop_duration=1,unsharp=5:5:.5",
                            "-t", f"{secs + .6:.3f}", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", str(o)], capture_output=True, timeout=240)
        if r.returncode or not o.exists():
            o.unlink(missing_ok=True)
            return None
    return str(o)


# ------------------------------------------------------------------ the voices
KID = r"\b(?:girl|boy|child|kid|toddler|little (?:girl|boy|prince|princess)|(?:[4-9]|1[0-2]|four|five|six|seven|eight|nine|ten|eleven|twelve)[ -]years?[ -]old)\b"
BIG = r"\b(?:giant|ogre|monster|dragon|bear|lion|wolf|troll|beast|robot|whale|elephant|huge)\b"
HER = r"\b(?:girl|woman|lady|mother|grandmother|granny|grandma|queen|princess|witch|hen|cow|she|her|daughter|sister|nurse|bride)\b"
HIM = r"\b(?:boy|man|father|grandfather|grandpa|king|prince|wizard|he|his|son|brother|wolf|woodcutter|hunter|soldier|beard|moustache)\b"
SMALL = r"\b(?:mouse|bird|gull|chick|kitten|rabbit|squirrel|fairy|ant|bee|puppy|mosquito|frog|cricket)\b"


def voices_of(p, w, g) -> dict:
    """who talks with which voice: {id: (voice, how high)}. Each one another; a child is higher, a beast deeper"""
    import makhrej_idea as MI
    h = w["hard"]["voice"]
    talk = [c for c in p["cast"] if any(s["who"] == c["id"] and s["say"] for s in p["scenes"])]
    used, out = [], {}
    n = g.get("voice") or ("M2" if w["kind"] in ("sport",) else "F3")
    if h in ("F", "M") and n[0] != h:
        n = {"F": "F3", "M": "M2"}[h]
    out["narrator"] = (n, 1.0)
    used.append(n)
    for c in talk:
        t = c["look"].lower() + " " + c["id"].replace("_", " ")
        kid, big, small = re.search(KID, t), re.search(BIG, t), re.search(SMALL, t)
        her, him = len(re.findall(HER, t)), len(re.findall(HIM, t))
        sex = "F" if her > him or kid and not him else "M" if him > her or big else (c["voice"] or "M")[0]
        old = re.search(r"\b(?:old|elderly|grand\w+|granny|wrinkled|[6-9]\d[ -]year)\b", re.sub(r"years?[ -]old", "", t))
        like = (["F4", "F2"] if sex == "F" else ["F2", "F4"]) if kid else ["F5", "F1"] if sex == "F" and old else ["M5", "M2"] if sex == "M" and (old or big) else ["F1", "F2", "F3", "F4"] if sex == "F" else ["M4", "M1", "M3", "M2"]
        if c["voice"] and c["voice"][0] == sex and not kid and not old:
            like = [c["voice"], *like]
        v = next((x for x in like if x not in used), next((x for x in MI.VOICES if x[0] == like[0][0] and x not in used), like[0]))
        used.append(v)
        out[c["id"]] = (v, 1.14 if kid and sex == "F" else 1.09 if kid else 1.16 if small else .86 if big else 1.0)
    return out


def pitched(x, k):
    """the same voice, higher or deeper"""
    if abs(k - 1) < .01:
        return x
    from scipy.signal import resample_poly
    import numpy as np
    return resample_poly(x, 100, round(100 * k)).astype(np.float32)


def talk(p, w, g, say, ask, on, M) -> dict:
    """each shot's sentence -> its sound; the shot lasts as long as it needs"""
    import numpy as np
    sc, who = p["scenes"], voices_of(p, w, g)
    p["voices"] = who
    n, total, fixed = len(sc), p["secs"], bool(w["hard"]["secs"])
    if say:
        import actor
        say = actor.tongued(say, w["lang"])
    got = {}
    first = lambda i: not i or sc[i]["scene"] != sc[i - 1]["scene"]  # noqa: E731
    last = lambda i: i == n - 1 or sc[i]["scene"] != sc[i + 1]["scene"]  # noqa: E731

    def one(i, speed=1.0):
        v, k = who.get(sc[i]["who"]) or who["narrator"]
        try:
            x = pitched(CS.read(say(sc[i]["say"], v, speed / k)), k)
        except ValueError:
            return
        q = np.flatnonzero(np.abs(x) > .012)
        got[i] = x[max(0, q[0] - 300):q[-1] + 1200] if len(q) else x
    if say and any(s["say"] for s in sc):
        on("كل شخصية تحكي بصوتها")
        for i, s in enumerate(sc):
            if s["say"]:
                one(i)
    lead = lambda i: .55 if not i else .30 if first(i) else .08  # noqa: E731
    tail = lambda i: 2.3 if i == n - 1 else .42 if last(i) else .16  # noqa: E731
    least = lambda i: 3.4 if i == n - 1 else 2.6 if not i else 1.7  # noqa: E731
    need = lambda i: max(least(i), len(got[i]) / CS.RATE + lead(i) + tail(i)) if i in got else (2.4 if i and i < n - 1 else least(i))  # noqa: E731
    whole = lambda: sum(need(i) for i in range(n))  # noqa: E731
    if fixed and got:
        if whole() > total * 1.03:                                       # too much is said: shorter words first, then a quicker voice
            k = (total - sum(lead(i) + tail(i) for i in range(n))) / max(1, sum(len(x) for x in got.values()) / CS.RATE)
            l = [i for i in sorted(got, key=lambda i: -len(got[i])) if sc[i]["who"] == "narrator" or not sc[i].get("own")][:max(3, round(len(got) * .7))]
            a = ask([{"text": M.SHORT.format(l="\n".join(f"{i + 1}. (at most {max(3, int(counted(sc[i]['say']) * max(.5, k * .94)))} words) {sc[i]['say']}" for i in sorted(l)))}], max(1400, 70 * len(l)), None)
            _said_again(a, sc, l, one, w, M, lambda new, old: counted(new) < counted(old))
            k = whole() / total
            for i in list(got) if k > 1.02 else []:
                one(i, min(1.2, 1 + (k - 1) * 1.25))
        elif whole() < total * .9:                                       # too little is said: more words, then a calmer voice; silence comes last
            more = (total * .97 - whole()) * {"ar": 2.05, "fr": 2.6, "en": 2.55}.get(w["lang"], 2.4)
            l = [i for i in sorted(got, key=lambda i: len(got[i])) if sc[i]["who"] == "narrator" or not sc[i].get("own")][:max(3, round(len(got) * .75))]      # the famous words stay as they are
            a = ask([{"text": LONGER.format(l="\n".join(f"{i + 1}. ({sc[i]['who']}, about {counted(sc[i]['say']) + max(2, round(more / len(l)))} words) {sc[i]['say']}" for i in sorted(l)))}], max(1600, 90 * len(l)), None)
            _said_again(a, sc, l, one, w, M, lambda new, old: counted(old) < counted(new) <= counted(old) + more / len(l) * 2 + 4)
            k = whole() / total
            for i in list(got) if k < .93 else []:
                one(i, max(.9, k))
    import actor
    got = actor.instead(got, sc, lambda i: (sc[i]["who"] if sc[i]["who"] in who else "narrator", *(who.get(sc[i]["who"]) or who["narrator"])), w, {c["id"]: c["look"] + " " + c["id"].replace("_", " ") for c in p["cast"]}, on, ask=ask)
    want = [need(i) for i in range(n)]
    if fixed:
        room = total - sum(want)
        if room > 0:                                                     # what is left is breath: most of it where a scene opens and at the end
            by = [(2.0 if not i else 1.6 if i == n - 1 else 1.0 if last(i) or i not in got else .45) for i in range(n)]
            want = [a + room * b / sum(by) for a, b in zip(want, by)]
        elif room < -.03 * total:
            want = [a * total / sum(want) if i not in got else max(len(got[i]) / CS.RATE + .15, a * total / sum(want)) for i, a in enumerate(want)]
    for s, x in zip(sc, want):
        s["secs"] = round(x, 2)
    return {i: (got[i], max(0.02, min(lead(i) + max(0, want[i] - need(i)) * .35, want[i] - len(got[i]) / CS.RATE - .05))) for i in got}


def _said_again(a, sc, l, one, w, M, good):
    for x in a.get("lines") if isinstance(a, dict) and isinstance(a.get("lines"), list) else []:
        if not isinstance(x, dict) or not isinstance(x.get("n"), int) or x["n"] - 1 not in l:
            continue
        i, t = x["n"] - 1, re.sub(r"[*#«»\"“”]", "", _s(x.get("say"), 320)).strip()
        old = sc[i]["say"]
        if t and good(t, old) and M._nums(t) <= M._nums(old) and all(M._norm(q) in M._norm(t) for q in w["hard"]["quotes"] if M._norm(q) in M._norm(old)):
            sc[i]["say"] = t
            one(i)


# ------------------------------------------------------------------ the film
AIR = ((r"snow|ثلج", "snow"), (r"\bfire\b|flames?|embers|bonfire|forge|fireplace", "sparks"), (r"firefl", "fireflies"), (r"mist|fog|haze|smoke", "fog"), (r"autumn|leaves (?:fly|fall|whirl)|windy", "leaves"), (r"dust|sunbeam|rays|dawn|sunset|golden|attic|barn|forest|candle", "motes"))


def staged(b, w, ratio, M) -> dict:
    """the book -> the plan that the montage knows: each shot with its camera, its cut, its scene"""
    sc, n, turns, was = [], 0, {}, None
    for i, s in enumerate(b["shots"]):
        here = (s["place"], s["light"])
        if i and (here != was[:2] or s.get("act") != was[2]):
            n += 1
        was = (*here, s.get("act"))
        ways = FRAMES[s["frame"]][1]
        k = turns.get(s["frame"], 0)
        turns[s["frame"]] = k + (0 if s.get("near") else 1)
        t = (s["see"] + " " + s["light"] + " " + next((x["look"] for x in b["places"] if x["id"] == s["place"]), "")).lower()
        sc.append({**s, "scene": n, "src": "photo", "find": "", "mood": "day", "trick": {}, "head": "", "signs": [], "secs": 3.0, "cam": "push" if s.get("near") else ways[k % len(ways)], "cut": "cut" if i and sc[-1]["scene"] == n else "fade",
                   "air": next((a for r, a in AIR if re.search(r, t)), None), "glow": bool(re.search(r"candle|lantern|torch|\bfire\b|fireplace|oil lamp", t))})
    fast = w["kind"] in ("ad", "sport")
    for i, s in enumerate(sc):
        if i and s["cut"] == "fade" and fast:
            s["cut"] = ("whip", "zoom", "slide")[s["scene"] % 3]
    p = {"scenes": sc, "title": b["title"], "end": b["end"], "cast": b["cast"], "places": b["places"], "secs": b["secs"], "brief": bool(b.get("brief")), "look": "cinema", "ratio": ratio, "music": M.music_of(w, b["music"]), "tune": b.get("tune", ""), "painted": True, "raw": b["raw"], "n": len(sc), "new": []}
    return p


def pages(p) -> int:
    """10.6 a drawn film turns some of its pages as a manga does: its panels slide in, black lines between them. At most three times, only where a new scene begins, never twice in a row"""
    if p["medium"] not in ("anime", "comic"):
        return 0
    l = [i for i, s in enumerate(p["scenes"]) if i and s["cut"] == "fade"]
    l = l[::2][:3]
    for i in l:
        p["scenes"][i]["cut"] = "manga"
    return len(l)


def signs(p, w):
    """a film has few words on the screen: its name on the first shot, the last words on the last one"""
    sc, h = p["scenes"], w["hard"]
    if p["title"] and h.get("caps") != "none" and not any(d["k"] == "avoid" and re.search(r"text|title|كتاب|عنوان", (d["what"] + d["q"]).lower()) for d in w["details"]):
        sc[0]["signs"] = [{"k": "title", "v": p["title"], "at": "top"}]
    if p["end"]:
        sc[-1]["signs"] = [{"k": "end", "v": p["end"], "at": "top"}]


def lines(ws, chars=32) -> list:
    """the words as they stand on the screen: whole parts of a sentence, all about as long, nobody reads a word that stands alone"""
    parts, now = [], []
    for i, x in enumerate(ws):
        now.append(x)
        if re.search(r"[.!?؟،,؛;:]$", x[2]) or i + 1 < len(ws) and ws[i + 1][0] - x[1] > .35:
            parts.append(now)
            now = []
    parts += [now] if now else []
    long = lambda g: sum(len(x[2]) + 1 for x in g) - 1  # noqa: E731
    i = 0
    while i < len(parts) - 1:                                            # a short piece goes with its neighbour, unless a sentence ends between them
        a, b = parts[i], parts[i + 1]
        if min(len(a), len(b)) < 3 and long(a) + long(b) < chars and not re.search(r"[.!?؟]$", a[-1][2]):
            parts[i:i + 2] = [a + b]
        else:
            i += 1
    out = []
    for g in parts:
        n = min(len(g), -(-long(g) // chars))
        while len(g):
            if n < 2:
                out.append(g)
                break
            want, k, c = long(g) / n, 0, 0
            while k < len(g) - 1 and (not k or c + len(g[k][2]) / 2 < want):
                c += len(g[k][2]) + 1
                k += 1
            k = max(1, min(k, len(g) - 1))
            out.append(g[:k])
            g, n = g[k:], n - 1
    for a, b in zip(out, out[1:]):                                       # a line stays until the next one comes
        if b[0][0] - a[-1][1] < .6:
            a[-1] = (a[-1][0], b[0][0], a[-1][2])
    if out:
        a, b, t = out[-1][-1]
        out[-1][-1] = (a, b + .25, t)
    return [{"w": [(a, b, t) for a, b, t in g]} for g in out]


def film(p, w, f, voices, d, M) -> dict:
    """plan + voices + pictures -> the film of cine.py"""
    import toon
    F = M.compose(p, w, f, voices, d)
    T = C.times(F)
    F["grade"], F["painted"], F["out"], F["base"] = "film", True, .9, .77 if p["ratio"] in ("9:16", "4:5") else .84
    F["capstyle"] = "tiktok" if w["kind"] in ("ad", "sport") else "film"
    F["faces"] = []
    F["anime"], F["medium"] = p["medium"] in ("anime", "comic"), p["medium"]
    for i, ((a, b, _), s, x) in enumerate(zip(T, p["scenes"], F["scenes"])):
        q = fitted(s["clip"], x["d"] + .1) if s.get("clip") else None
        if q:
            x.update(src="own", file=q, depth=None)
            x.pop("fz", None)
        x["by"] = max(.42, min(1.0, s["secs"] / 4.5))                    # a short shot goes a short way: no camera races
        x["glow"] = bool(s.get("glow"))
        if not s.get("clip") and x["src"] == "photo" and not x.get("fz") and not x.get("lay"):        # 10.6 the animator's part: who talks, what comes after, and that nobody stands there frozen
            x.update(face=s.get("face") or [], human=bool(s.get("human")), life=1.0, talks=talks(s, i in voices), then=s.get("then"), go=s.get("go"), see=s["see"], who=s["who"], cast=list(s["cast"]))
            if toon.on_():                                               # 10.8 its drawings, one after the other; who has none is a painting under a calm camera
                x.update(flat=True, life=0, reel=dict(s["reel"]) if s.get("reel") else None)
        q = s.get("face")
        if q and s["frame"] == "wide" and not s.get("near") and (q[2] - q[0]) * (q[3] - q[1]) > 1400:      # small figures in a large place, and their faces fill a seventh of it? The eye guessed
            q = None
        if q:
            F["faces"].append((a, b, tuple(v / 100 for v in q)))
            x["focus"] = None
    end = next((g for g in F["signs"] if g["k"] == "end"), None)
    if end:                                                              # the last words come when the voice has said its own
        v = max([t + len(x) / CS.RATE for t, x, _ in F["voice"]] + [0])
        t = min(max(v + .1, T[-1][0] + .4), F["dur"] - 2.0)
        end.update(t=t, d=F["dur"] - t)
        F["sfx"] = [q for q in F["sfx"] if not (q[1] in ("sparkle", "hit") and q[0] > T[-1][0])] + [(t, "sparkle" if w["kind"] == "story" else "hit", .10)]
    tt = next((g for g in F["signs"] if g["k"] == "title"), None)
    if tt:
        tt["t"], tt["d"] = .35, min(3.4, max(2.4, T[min(1, len(T) - 1)][1] - .5 if len(T) > 1 and p["scenes"][0]["secs"] < 2.6 else p["scenes"][0]["secs"] - .2))
        if p["ratio"] in ("9:16", "4:5"):
            tt["at"] = "top"                                             # above the figures; settle() moves it when a face is there
    G = C.gfx(F)
    F["left"] = C.settle(F, G)
    C.legible(F, G)
    return F


def board(p) -> bytes:
    return sheet([s["file"] for s in p["scenes"]], [str(i + 1) for i in range(len(p["scenes"]))], 420, 6 if p["ratio"] in ("9:16", "4:5") else 3)


def engines(w) -> None:
    """10.7 the voice of the street and the maker of movement are brought while the story is still being written"""
    import human
    import living
    if w.get("lang") == "ar":
        human.soon()
    living.soon()


def prepare(w, f, g, order, ask, say, on, d, M, tries=2, base=None, wish="", log=None, step=lambda k: None) -> dict:
    """the whole way of a painted film. NoPaint: the free painter can't be had"""
    old = base["plan"] if base and base["plan"].get("painted") else None
    SL.soon()
    engines(w)
    b = write(w, f, g, ask, d, M, on, tries, old["raw"] if old else None, wish)
    if not b:
        raise RuntimeError("no plan")
    if w["tn"]:
        own = " ".join(w["hard"]["quotes"])
        for s in b["shots"]:
            s["say"] = s["say"] if s["say"] and s["say"] in own else M.tunis(s["say"])
    step("plan")
    p = staged(b, w, w["hard"]["ratio"] or "9:16", M)
    p["medium"], p["stuff"] = (old["medium"], old["stuff"]) if old and not re.search(r"style|look|ستيل|رسم|dessin|3d|anime|cartoon|واقعي", wish, re.I) else style(w, d)
    p["design"], p["take"], p["seed"] = g, int(g.get("n") or 0) + 1 if g else 0, old["seed"] if old else int(time.time()) % 9000 + 100
    if g.get("cols") and not w["hard"]["cols"]:
        p["five"] = g["cols"]
    p["letters"] = "" if p["medium"] in ("storybook", "animation", "anime", "clay", "felt", "diorama", "watercolor") else g.get("letters") if g.get("letters") in ("thin", "giant", "side", "hollow") else ""
    signs(p, w)
    pages(p)
    sc = p["scenes"]
    import makhrej_acts as AC
    if len(sc) * PACE >= AC.FROM:                                        # 11.0 who that is, and where we are now
        AC.cards(p, w)
    kept = {}
    for i, s in enumerate(sc):                                           # what he didn't speak of isn't painted again
        o = next((x for x in old["scenes"] if x.get("file") is not None and not x.get("near") and (x["see"], x["frame"], x["place"], x["light"], x["cast"]) == (s["see"], s["frame"], s["place"], s["light"], s["cast"])), None) if old and old["stuff"] == p["stuff"] and old["ratio"] == p["ratio"] else None
        if o:
            kept[i] = o
    paint_cast(p, M, on, old)
    for i, s in enumerate(sc):                                           # 11.0 the second half of a long sentence gets a picture of its own, from another distance: four of them cost what one did
        if s.get("near") and M.GPU.left() > .9 * len(sc):
            s["near"], s["frame"] = False, "close" if s["cast"] and s["frame"] != "close" else "medium" if s["cast"] else "detail"
    todo = [i for i, s in enumerate(sc) if not s.get("near") and i not in kept]
    can = 4 * max(1, M.GPU.left() // 2)                                  # half of what is left today is for the pictures, the other half for their movement
    if can < len(todo):                                                  # not enough for each shot: two sentences share a picture, seen from another side
        spare = [i for i in todo[1:-1] if sc[i]["scene"] == sc[i - 1]["scene"]][::-1]
        for i in spare[:len(todo) - can]:
            todo.remove(i)
    new, second = paint_all(p, M, on, todo)
    if len(new) + len(kept) < max(3, len(todo) * .5) or old and todo and not new:
        raise NoPaint("the shots")
    for i, s in enumerate(sc):
        if i in new:
            s["file"] = large(new[i], p["ratio"])
        elif i in kept:
            s["file"], s["face"], s["seen"] = kept[i]["file"], kept[i].get("face"), kept[i].get("seen")
            for k in ("clip", "then", "go", "reel", "was"):
                if kept[i].get(k):
                    s[k] = kept[i][k]
    step("pictures")
    # the eye, and once more what is weak
    mine = [i for i in new]
    seen = look(p, w, ask, mine, M, on) if mine else {}
    for i, im in new.items():
        sc[i]["cell"] = im if im.width < 600 else None
    if second:                                                           # a shot that was painted twice: the better one stays
        was = {i: sc[i]["file"] for i in second if i in seen and seen[i]["bad"] >= 1}
        for i in was:
            sc[i]["file"] = large(second[i], p["ratio"])
        now = look(p, w, ask, list(was), M, on) if was else {}
        for i in was:
            if i in now and now[i]["bad"] < seen[i]["bad"]:
                seen[i], sc[i]["cell"] = now[i], second[i]
            else:
                sc[i]["file"] = was[i]
    bad = sorted((i for i, x in seen.items() if x["bad"] >= 2), key=lambda i: -seen[i]["bad"])[:max(0, min(max(6, len(sc) // 4), 4 * M.GPU.left()))]
    first = {i: dict(x) for i, x in seen.items()}
    for turn in range(max(0, min(2, tries))):
        if not bad:
            break
        on(f"نعاودو نرسمو {len(bad)} لقطات ما عجبوناش")
        tight = M.GPU.left() - len(sc) < len(bad)                        # each one alone when there is enough left for the movement, else four on a page again
        again = (paint_all if tight else paint_shots)(p, M, on, bad, {i: (seen[i]["fix"] or f"Clearly seen: {sc[i]['see']}") + (f" Only one {', one '.join(sc[i]['cast'])} in the picture" if sc[i]["cast"] and seen[i]["flaw"] else "") for i in bad}, seed=977 * (turn + 1))
        again = again[0] if tight else again
        was = {i: sc[i]["file"] for i in again}
        for i, im in again.items():
            sc[i]["file"] = large(im, p["ratio"])
        now = look(p, w, ask, list(again), M, on) if again else {}
        for i in again:
            if i in now and now[i]["bad"] < seen[i]["bad"]:
                seen[i], sc[i]["cell"] = now[i], again[i] if again[i].width < 600 else None
            else:
                sc[i]["file"] = was[i]
        bad = [i for i in bad if seen[i]["bad"] >= 4][:max(0, min(3, M.GPU.left()))]
    for i, x in seen.items():
        sc[i]["face"], sc[i]["seen"] = x["face"], x
    for i, s in enumerate(sc):                                           # the ones that share a picture
        if s.get("file") is None:
            j = max((k for k in range(i) if sc[k].get("file") is not None and sc[k]["scene"] == s["scene"]), default=None)
            j = j if j is not None else min((k for k in range(len(sc)) if sc[k].get("file") is not None and not sc[k].get("near")), key=lambda k: abs(k - i))
            s["file"], (x, y, k) = nearer(sc[j]["file"], sc[j].get("face") or [])
            if sc[j].get("cell") is not None:
                s["cell"] = nearer(sc[j]["cell"], sc[j].get("face") or [])[0]
            q = sc[j].get("face")
            s["face"] = [max(0, min(100, (v / 100 - o) / k * 100)) for v, o in zip(q, (x, y, x, y))] if q else []
            s["seen"], s["near"] = sc[j].get("seen"), True
    try:
        import anim
        anim.measure(sc)                                                 # 10.6 where the faces really are
    except Exception as e:  # noqa: BLE001
        print("[director] faces:", type(e).__name__, str(e)[:120], flush=True)
    step("looked")
    import toon
    flip = toon.on_()                                                    # 10.8 clean drawings one after the other, nothing bent: no depth, no second painting that melts into the first, no made film
    if not flip:
        on("نقيسو العمق باش الكاميرا تدخل في التصويرة")
        for s in sc:
            s["depth"] = distance(s["file"])
    voices = talk(p, w, g, say, ask, on, M)
    SL.early({"music": p["music"], "tune": p.get("tune", ""), "kind": w["kind"], "take": p.get("take", 0), "dur": sum(s["secs"] for s in p["scenes"])})      # 10.4 the length is known: the composer begins
    p["mute"] = not voices and any(s["say"] for s in sc)
    step("voice")
    for go in (drawn,) if flip else (lambda *_: move(p, w, ask, on, M), later, going):
        try:
            go(p, ask, on, M, voices)
        except Exception as e:  # noqa: BLE001 - the film is whole without it
            print("[director] movement:", type(e).__name__, str(e)[:160], flush=True)
    for s in sc:                                                         # 11.0 a picture from a page that has no drawings of its own stays in the film: its lines are drawn anew, large
        im = s.pop("cell", None)
        if im is not None and not s.get("reel"):
            s["file"] = fine(im, *s["file"].size)
    step("moved")
    F = film(p, w, f, voices, d, M)
    SL.early(F)
    marks = {}
    for i, s in enumerate(sc):
        for k, v in ((s.get("seen") or {}).get("wish") or {}).items():
            marks[k] = max(marks.get(k, (0, 0))[0], {"yes": 1, "partly": .5}.get(v, 0)), i
    before = {k: max([{"yes": 1, "partly": .5}.get(x["wish"].get(k), 0) for x in first.values() if k in x["wish"]] + [0]) for k in marks}
    last = M.check(w, p, F, ask, on, seen={k: v[0] for k, v in marks.items()})
    p["worst"] = [(i, s["seen"]["flaw"]) for i, s in enumerate(sc) if s.get("seen") and s["seen"]["flaw"] and not s.get("near")]
    return {"plan": p, "raw": p["raw"], "F": F, "voices": voices, "first": [{**x, "ok": before.get(x["id"], x["ok"])} if x["how"] == "seen" else x for x in last], "last": last, "board": board(p)}
