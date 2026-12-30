"""🎬 10.0 The design before the film. The first thing that comes to mind for an order is what everybody makes; so the director first puts several ideas on the table,
each told in another way, takes the one that surprises and says why, and dresses it: a palette, a kind of drawing, a kind of lettering, a voice, a music, a pace.
What the last films had is off the table: the same sentence twice gives two different films. The owner's own wishes always win."""
import re

import makhrej_fazat as MF

# way: what it is for the writer | scenes, seconds | who talks (1 a voice, 2 two of them, 0 nobody) | pace | what it suits
WAYS = {
    "me": ("The thing itself speaks, «I», with a character of its own: vain, shy, tired, jealous. It wants something and admits a secret near the end", 6, 28, 1, "mid", "story ad explain sport other"),
    "letter": ("A letter that is read aloud to somebody («you»). Who writes, and why, is only understood in the last line", 5, 28, 1, "slow", "story poem docu ad"),
    "backwards": ("It opens on the last moment, which looks like a disaster or a mystery. Then step by step backwards or «an hour earlier», until the same moment returns and means the opposite", 7, 30, 1, "mid", "story ad sport other"),
    "question": ("One strange, exact question. A first answer that everybody believes, and it is wrong; a second one, wrong too; then the true one, shown in one picture", 6, 28, 1, "mid", "explain docu ad other"),
    "countdown": ("5, 4, 3, 2, 1: every scene is one number (big on the screen) and one concrete thing, each stronger than the one before; number 1 is what nobody expects", 6, 24, 1, "fast", "ad sport explain other docu"),
    "clock": ("One single day by the clock: every scene has its exact time on the screen (05:40, 11:15 ...). Something small goes wrong in the middle and is put right at the end", 7, 30, 1, "mid", "story ad docu sport"),
    "quarrel": ("Two voices that disagree, one short line each, scene by scene: one believes, the other doubts and jokes. In the end the doubter is silent, or gives in", 8, 28, 2, "fast", "ad story explain sport other"),
    "silent": ("A silent film: nobody talks. A picture tells, then a card with at most five words, then a picture that answers the card", 7, 26, 0, "mid", "story ad poem"),
    "myth": ("What people say, against what is true, three times; the third one turns against the viewer himself", 7, 28, 1, "fast", "explain docu ad other"),
    "zoom": ("It begins closer than one can recognise, a texture, a drop, a line. Every scene steps back one step; only the last one shows what it was all along", 6, 24, 1, "slow", "explain docu poem story ad"),
    "case": ("An investigation: something is missing or strange, three clues (each one an object), a wrong suspect, then the solution was before our eyes since the first scene", 7, 32, 1, "mid", "story docu explain other"),
    "recipe": ("Told as a recipe for something that is no food: exact ingredients with exact amounts, steps, «leave it to rest», and what comes out", 6, 26, 1, "mid", "ad explain poem other"),
    "what_if": ("What if one small thing in the world worked differently? It begins funny, grows out of hand scene by scene, and the last scene brings it back to the viewer's own life", 6, 28, 1, "fast", "explain story ad other"),
    "museum": ("The year 2126: a guide shows this everyday thing behind glass and explains it to visitors who misunderstand it. What he says about us is true", 5, 28, 1, "slow", "docu explain story ad"),
    "bet": ("A bet with a deadline. It fails once, it fails again worse, and the third time it works in a way that nobody planned", 6, 28, 1, "fast", "story sport ad"),
    "hands": ("One object goes from hand to hand: every scene another owner, another place, another reason to give it away; the last owner is the first one, or a child of his", 6, 30, 1, "mid", "story docu ad"),
    "verse": ("Six short lines that rhyme two by two, spoken like a song without a melody; the first line comes back at the end with one word changed", 6, 26, 1, "slow", "poem story ad"),
}

# five colours from dark to light: the night, the shadow, the one that shouts, the warm one, the paper
PALETTES = {
    "coral midnight": ["#101a3a", "#2c4a7c", "#ff5a4d", "#ffb18a", "#fdf1e3"], "olive and brick": ["#23260f", "#5f6b2a", "#c4492a", "#e6b45a", "#f6eed6"], "plum and lime": ["#2a0f33", "#6a2f73", "#c5e83a", "#f29ec4", "#fbf4ee"],
    "teal and rust": ["#07282c", "#1d6a6c", "#d4581f", "#f0b45c", "#f5efe0"], "ink and vermilion": ["#141414", "#4b4a48", "#e2301e", "#d9b88a", "#f4ede0"], "lagoon": ["#06223f", "#0f6f9e", "#17c9b2", "#ffd76a", "#f0fbf7"],
    "desert rose": ["#3a1520", "#8d3b46", "#e8765a", "#f5bd8c", "#fcefe0"], "forest moss": ["#0f2318", "#2f5c3b", "#e0a030", "#a9c77c", "#f3f3dc"], "violet hour": ["#170f38", "#4a3a9c", "#ff7ab8", "#ffc46b", "#f7f0ff"],
    "sepia letter": ["#2a1a10", "#75502f", "#b5402c", "#d9ab6a", "#f7ead0"], "electric": ["#0a0a1f", "#3b28cc", "#ff2e88", "#27e0ff", "#f5f5ff"], "mustard school": ["#1c2340", "#46609a", "#f0b51d", "#ef7f45", "#fbf5e2"],
    "ice and cherry": ["#0f2130", "#4f7f96", "#d81e4a", "#b9dbe3", "#f6fbfc"], "candy shop": ["#3b1a4a", "#e0457b", "#ffcf33", "#59c9c2", "#fff6ec"], "graphite and amber": ["#17191e", "#4c525e", "#ffab1a", "#c9cdd4", "#f7f5f0"],
    "terracotta sky": ["#1d2f45", "#58839e", "#c8593a", "#efc296", "#f8f0e4"], "peacock": ["#04211f", "#0b6b5b", "#f25c2a", "#84d0a8", "#fbf3df"], "wine and gold": ["#2a0a14", "#7a1730", "#e0a93a", "#e8b7a0", "#fbf1e6"]}

LOOKS = {"cinema": "soft light and depth, like a film", "layers": "flat shapes in deep layers of one colour family", "gouache": "thick brush, paper grain", "papercut": "cut paper with real shadows", "riso": "two inks, grain, a printed zine",
         "ink": "black ink and one colour", "neon": "lines of light in the dark", "poster": "flat bold shapes, a travel poster", "watercolor": "wet edges, much white", "chalk": "chalk on a dark board", "clay": "soft round clay figures"}

# letterings, all of them in the one typeface: what it is for the writer | the captions that go with it | what it suits
LETTERS = {"giant": ("enormous words, one below the other, that fill the page", "big", "fast mid"), "thin": ("very light, large, with much air", "clean", "slow mid"), "tape": ("words on strips of coloured tape, a little crooked", "round", "fast mid"),
           "hollow": ("outlined letters, only the word that counts is full", "tiktok", "fast mid"), "typed": ("typed letter by letter on a sheet of paper", "clean", "slow mid"), "side": ("at the edge of the page beside a thick line, like a magazine", "bar", "slow mid fast"),
           "scatter": ("one word huge, the others small around it", "big", "fast mid"), "stamp": ("stamped on, crooked, in a frame", "bar", "fast mid"), "block": ("letters with a deep coloured shadow, like a shop sign", "round", "fast mid"), "card": ("the frame of an old silent film", "clean", "slow mid")}

VOICES = {"F1": "a calm woman", "F2": "a young woman", "F3": "a warm woman", "F4": "a cheerful woman", "F5": "an older woman", "M1": "a young man", "M2": "a deep cinema narrator", "M3": "a quick man", "M4": "a man next door", "M5": "a rough old man"}
# what the pictures are made of when the owner's free GPU can paint (makhrej.GPU); "drawn" is our own painter, that needs nothing and moves
PRINTS = {"collage": "things cut out of real photos, coloured paper, torn edges", "duotone": "real photos printed in two inks, a word behind the thing", "halftone": "real photos in big printed dots, the thing in full colour", "mono": "black and white photos, one thing keeps its colour",
          "pop": "one thing repeated on loud colours like a pop art print", "photo": "real photos with deep space, a word standing inside the picture"}      # cine_print.py: needs only photos
MEDIA = {**PRINTS, "drawn": "our painter draws it and it moves: for fairy tales, animals that act and things that don't exist",
         "film": "a still from a feature film shot on 35mm, natural light, shallow depth of field, real skin and real materials",
         "clay": "a frame of a stop-motion film, plasticine figures with fingerprints in them, a handmade miniature set, soft studio light",
         "storybook": "a page of a children's picture book, gouache and coloured pencil, paper grain, warm and a little crooked",
         "diorama": "a handmade paper diorama photographed as a miniature set, layers of cut card, real shadows",
         "photo1970": "a found snapshot from the 1970s, faded colour, slight blur, direct flash, real people caught unposed",
         "oil": "an oil painting with thick visible strokes and one strong light",
         "comic": "a panel of a ligne claire comic, even ink outlines, flat colours, wide clear shapes",
         "felt": "a scene made of needle-felted wool, miniature set, macro lens, soft window light",
         "noir": "a black and white film noir still, one hard lamp, long shadows, smoke"}
PAGES = ("shapes", "paper", "rays", "waves", "halftone", "stripes")
CUTS = {"fast": ["cut", "whip", "zoom", "flash", "slide", "wipe"], "mid": ["cut", "wipe", "fade", "slide", "iris"], "slow": ["fade", "blur", "fade", "iris"]}
MUSIC = {"fast": ["hype", "tech", "cute", "news"], "mid": ["warm", "cute", "tech", "cinema", "mystery"], "slow": ["calm", "sad", "cinema", "warm", "mystery"]}

DESIGN = """You are a creative director whose films are remembered. Someone orders: «{order}»
Subject: {about}. It becomes a video of {secs:g} seconds; the words in it are {lang}.
Before anybody draws, you find the idea. The first idea that comes to mind is the one everybody has (the thing appears, it travels, the end): it is forbidden, and so is every sentence that would fit another subject too.
An idea is: somebody or something definite with a name or a habit, that wants one thing; what stands in the way; a turn that one doesn't see coming but finds right; a last moment that stays, touches or makes one laugh. The subject itself is what all three ideas turn on: without it the story falls apart. {goal}

Ways to tell it that are on the table:
{ways}

The videos before this one. Yours has another hero, another place, another turn and another ending:
{last}
{said}
1. Three ideas, each told in another of these ways. 2. Take the one that a stranger would tell a friend about. 3. Dress it: choose what fits THIS idea.
ONE JSON:
{{"ideas":[{{"way":"one name from the table","idea":"in English, 25 to 40 words: who, where, what they want, the obstacle, the turn","hook":"the first sentence that is heard or read, in {lang}, at most 9 words: concrete, odd, nobody can scroll past it","last":"the last words on the screen, in {lang}, at most 6 words, they land the point; never «the end»"}}],
"pick":1,"why":"in simple Arabic, at most 16 words: why this one is stronger than the other two",
"palette":"{palettes}","look":"{looks}","letters":"{letters}","voice":"{voices}","music":"{music}"{media},"hero":"what the hero looks like in every picture, in English, at most 20 words: kind, age, form, clothes or material, one odd detail"}}"""
GOAL = {"ad": "It sells by making one want it: one true, exact reason, shown and not praised.", "explain": "At the end the viewer knows one thing for sure that he can tell again.", "docu": "Everything that sounds like a fact is one.", "sport": "One feels the effort in the body."}


def used(d, k, n) -> list:
    """what the last n films had"""
    return [x.get(k) for x in d.get("films", [])[-n:] if x.get(k)]


def fresh(all_, last, keep=3) -> list:
    """what the last films didn't have; the ones that were longest ago come back first when too few are left"""
    l = [x for x in all_ if x not in last]
    for x in sorted((x for x in all_ if x in last), key=lambda x: max(i for i, y in enumerate(last) if y == x)):
        if len(l) >= keep:
            break
        l.append(x)
    return l


def turn(l, n) -> list:
    """another one stands first each time: a weak model likes the first of a list"""
    k = n * 7 % len(l) if l else 0
    return l[k:] + l[:k]


def table(d, w, own=False) -> dict:
    """what may be chosen today"""
    n, kind = int(d.get("n") or 0) + len(d.get("films", [])), w["kind"]
    ways = fresh([k for k, v in WAYS.items() if kind in v[5].split()] or list(WAYS), used(d, "way", 6), 4)
    if w["hard"]["voice"] == "none":
        ways = ["silent"] + [x for x in ways if x != "silent"][:2]
    elif own:                                                            # 10.3 a painted film is told by voices: most of the empty minutes came from here
        ways = [x for x in ways if x != "silent"] or ways
    if w["hard"]["voice"] in ("F", "M"):
        ways = [x for x in ways if WAYS[x][3] == 1] or ways
    g = w["hard"]["voice"] if w["hard"]["voice"] in ("F", "M") else {"F": "M", "M": "F"}.get((used(d, "voice", 1) or ["x"])[0][0], "")      # a woman after a man, a man after a woman
    return {"ways": turn(ways, n)[:4], "palettes": turn(fresh(list(PALETTES), used(d, "palette", 8), 5), n)[:5], "looks": turn(fresh(list(LOOKS), used(d, "look", 5), 4), n)[:5],
            "letters": turn(fresh([x for x in LETTERS if x != "card"], used(d, "letters", 5), 4), n)[:5], "voices": turn(fresh([v for v in VOICES if not g or v[0] == g], used(d, "voice", 4), 3), n)[:5],
            "music": turn(fresh(["warm", "cinema", "cute", "tech", "calm", "epic", "mystery", "hype", "sad"], used(d, "music", 3), 4), n)[:5], "page": fresh(PAGES, used(d, "page", 4), 1)[n % max(1, len(fresh(PAGES, used(d, "page", 4), 1)))], "n": n}


def free(w) -> bool:
    """is the story ours to find? Not when the order tells it scene by scene, nor in the news"""
    det, h = w["details"], w["hard"]
    return w["kind"] != "news" and not h["spans"] and max([x["s"] for x in det] + [0]) < 2 and sum(x["k"] in ("scene", "say") for x in det) < 4


def has_story(w) -> bool:
    """10.3 does the order bring its story? A known tale, or what happens in it: then no other idea is laid over it, it is told as it is"""
    return w["kind"] == "story" or sum(x["k"] in ("scene", "say") for x in w["details"]) > 1


def _word(v, among, e):
    v = re.sub(r"[^\w ]", " ", str(v or "")).strip().lower()
    return next((x for x in among if x.lower() == v), next((x for x in among if re.search(rf"\b{re.escape(x.lower())}\b", v)), e))


def design(w, d, ask, lang, secs, on=lambda t, j=None: None, gpu=False, own=False) -> dict:
    """-> {way, idea, hook, last, why, ideas, palette, cols, look, letters, voice, voice2, music, page, scenes, secs, pace}"""
    t, h, open_ = table(d, w, own), w["hard"], free(w) and not (own and has_story(w))
    ways = t["ways"]
    media = turn(fresh([m for m in MEDIA if (gpu or m in PRINTS or m == "drawn") and (m != "drawn" or w["kind"] in ("story", "poem") and not any(set(MF.of(x)) & {"cam", "fx"} for x in w["details"])) and (m != "photo1970" or w["kind"] != "ad")], used(d, "medium", 4), 4), t["n"])[:4] if w["kind"] != "news" and h.get("hand") != "draw" and not any(x["k"] == "style" and not MF.of(x) for x in w["details"]) else ["drawn"]
    a = {}
    if open_:
        on("ندوّرو على فكرة ما عملناهاش قبل")
        old = "\n".join(f"- {x.get('order', '')[:60]}: {x['idea'][:170]}" + (f" (ended with «{x['end']}»)" if x.get("end") else "") + {1: " HE LIKED IT", -1: " HE DID NOT LIKE IT"}.get(x.get("rate"), "") for x in d.get("films", [])[-6:] if x.get("idea")) or "- none yet"
        a = ask([{"text": DESIGN.format(order=w["order"][:1500], about=w["about"], secs=secs, lang=lang, goal=GOAL.get(w["kind"], ""), last=old, said=said(d), ways="\n".join(f"- {k}: {WAYS[k][0]}" for k in ways), palettes="|".join(t["palettes"]),
                                                looks="|".join(f"{x}" for x in t["looks"]), letters="|".join(t["letters"]), voices="|".join(f"{v} {VOICES[v]}" for v in t["voices"]), music="|".join(t["music"]), media=',"medium":"' + "|".join(f"{m} ({MEDIA[m][:44]})" for m in media) + '"' if len(media) > 1 else "")}], 1300, None)
        a = a if isinstance(a, dict) else {}
    if "drawn" in media and len(media) > 1:                                 # never the first: a model that doesn't choose gets the strongest
        media = [m for m in media if m != "drawn"] + ["drawn"]
    s = lambda v, n: re.sub(r"\s+", " ", str(v or "")).strip()[:n]  # noqa: E731
    ideas = [{"way": _word(x.get("way"), ways, ways[min(i, len(ways) - 1)]), "idea": s(x.get("idea"), 420), "hook": s(x.get("hook"), 110), "last": s(x.get("last"), 70)} for i, x in enumerate(a.get("ideas") if isinstance(a.get("ideas"), list) else []) if isinstance(x, dict) and len(s(x.get("idea"), 420)) > 30][:4]
    try:
        k = int(re.search(r"\d+", str(a.get("pick")))[0]) - 1
    except (TypeError, ValueError):
        k = 0
    one = ideas[k] if 0 <= k < len(ideas) else ideas[0] if ideas else {"way": ways[0] if open_ else "", "idea": "", "hook": "", "last": ""}
    v = WAYS.get(one["way"], ("", 0, 0, 1, "mid", ""))
    look = _word(a.get("look"), t["looks"], t["looks"][0])
    letters = "card" if one["way"] == "silent" else _word(a.get("letters"), t["letters"], next((x for x in t["letters"] if v[4] in LETTERS[x][2]), t["letters"][0]))
    voice = next((x for x in t["voices"] if x in str(a.get("voice"))), t["voices"][0])
    music = _word(a.get("music"), t["music"], next((x for x in t["music"] if x in MUSIC[v[4]]), t["music"][0]))
    pal = _word(a.get("palette"), t["palettes"], t["palettes"][0])
    other = next((x for x in VOICES if x[0] != voice[0] and x[1] != voice[1]), "M4")
    return {**one, "why": s(a.get("why"), 160), "ideas": ideas, "palette": "" if h["cols"] else pal, "cols": [] if h["cols"] else PALETTES[pal], "look": look, "letters": letters, "voice": voice, "voice2": other if v[3] == 2 else "", "music": music, "page": t["page"], "hero": s(a.get("hero"), 170), "medium": _word(a.get("medium"), media, media[0]),
            "scenes": v[1], "secs": v[2], "pace": v[4], "talks": v[3], "open": open_}


def said(d) -> str:
    """what he said about the films before, in his words: it weighs more than our taste"""
    l = [r.get("ar") or r["rule"] for r in d.get("rules", []) if r.get("his") and not r.get("off")][-6:]
    return "\nWhat he said about earlier films. Obey it before anything else:\n" + "\n".join("- " + x[:240] for x in l) + "\n" if l else ""


def told(x, lang) -> str:
    """the design as the one who writes the scenes gets it"""
    if not x.get("idea"):
        return ""
    return (f"The film is designed already. You carry this out and don't fall back into something ordinary:\nHow it is told: {WAYS[x['way']][0]}.\nThe idea: {x['idea']}\n" + (f"The first words of the film, exactly: «{x['hook']}»\n" if x["hook"] else "") + (f"The last words on the screen, exactly: «{x['last']}»\n" if x["last"] else "The last scene has a sign of kind end: at most 5 words that land the point, never «the end»\n")
            + (f"The hero looks like this each time, say it in every \"see\" where the hero is: {x['hero']}\n" if x.get("hero") else "")
            + (f"The film is made of real photographs, printed by a designer: {PRINTS[x['medium']]}. So every scene has \"src\":\"photo\" with another \"find\" (an object, hands, a face, a place that carries this step; the hero's own thing may come back once), and exactly one sign of kind text: ONE or TWO words, the word of this moment, that the voice stresses.\n" if x.get("medium") in PRINTS else "")
            + f"Every scene does one step of this idea: the hero is in it by name or habit, something changes in it, and it makes the next one necessary. The turn comes in the scene before the last.\n"
            + ("Two people talk: each \"say\" is ONE line of one of them, they take turns, scene by scene, the first scene is the one who believes.\n" if x["talks"] == 2 else "Nobody talks: \"say\" is empty everywhere; every second scene has a sign of kind text with at most 5 words.\n" if x["talks"] == 0 else "")
            + f"The voice tells what the picture can't show: a thought, a price, a smell, a number, what he said. Never what one sees anyway. No sentence that would fit another film, in {lang} as people really talk. The colours of the film are fixed: don't name others in \"see\", except for a thing whose colour matters.\n")


FLAT = re.compile(r"^\W*(?:the end|end|fin|النهاية|نهاية|تمت|انتهى|شكرا للمشاهدة|رحلة|البداية|start|intro)\W*$", re.I)
