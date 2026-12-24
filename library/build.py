"""📚 4.3 the sound library's index. The sounds are not copied here: they are the free ones of github.com/Robj1925/free-sfx-library
(every file CC0, public domain or Unlicense: any use, no credit asked), read from one fixed commit. This keeps the useful ones.
Run: python3 library/build.py CATALOG.csv sounds.json(sfx-kit) <commit>"""
import csv
import json
import re
import sys
from pathlib import Path

CATS = ["whoosh", "impact", "riser", "pop", "ding", "click", "win", "funny", "nature", "life", "digital", "horror", "music", "drums"]
C = {n: i for i, n in enumerate(CATS)}
KIT = {"appear-and-vanish": "pop", "booms-and-bass": "impact", "bounce-spin-zoom": "funny", "celebration": "win", "cinematic-hits": "impact", "data": "digital",
       "digital": "digital", "everyday-props": "life", "foley": "life", "impacts": "impact", "interface": "click", "keyboard": "click", "logo-stings": "win",
       "mechanical": "life", "money": "life", "notifications": "ding", "phone": "life", "pops": "pop", "reverse-whooshes": "riser", "risers-and-fallers": "riser",
       "shape-changes": "pop", "shimmers": "win", "swipes": "whoosh", "swishes-and-zips": "whoosh", "time": "life", "tones": "ding", "whooshes": "whoosh",
       "writing-and-drawing": "life"}
PLINK = {"alert": "ding", "card": "life", "creature": "funny", "explosion": "impact", "farm": "life", "footstep": "life", "hit": "impact", "horror": "horror", "jingle": "win",
         "jump": "funny", "magic": "win", "mechanic": "life", "nature": "nature", "pickup": "win", "powerup": "win", "puzzle": "ding", "scifi": "digital", "shoot": "digital",
         "ui": "click", "vehicle": "life", "world": "life"}
BARTY = {"ambience": "life", "click": "click", "ding": "ding", "glitch": "digital", "impact": "impact", "pop": "pop", "riser": "riser", "tick": "click", "transition": "whoosh",
         "typing": "click", "ui-blip": "click", "whoosh": "whoosh"}
WORDS = [("horror", r"scary|creepy|eerie|ominous|horror|ghost|scream|monster|war"), ("riser", r"riser|build|reverse|drumroll|drum-roll|tension|power-?down|fall"),
         ("whoosh", r"whoosh|swoosh|swish|sweep|swipe|transition|slide|sword|knife|fly"), ("impact", r"impact|hit|boom|bang|braam|drop|punch|explo|slam|thud|crash|smash|break|shot"),
         ("pop", r"pop|bubble|plop|appear|poof|morph"), ("win", r"success|fanfare|level|win|jingle|magic|shimmer|sparkle|applause|cheer|coin|treasure|chime|logo|gong|cracker"),
         ("click", r"click|mouse|key|typing|button|toggle|switch|back|close|confirm|open|select|tap|tick"), ("ding", r"ding|bell|notif|alert|error|wrong|buzzer|alarm|beep|message"),
         ("digital", r"glitch|digital|robot|laser|cyber|sci|computer|static|vhs|synth|alien|engine"), ("funny", r"cartoon|boing|spring|funny|whistle|wahaha|creature|slime|lip|cute|snore|eat|burp|weird"),
         ("nature", r"wind|rain|water|splash|bird|thunder|fire|sea|stream|cat|dog|animal|growl|meow"), ("drums", r"drum|darbuka|clap|conga|bongo|cymbal")]
# the big mixed folder: only these, the rest is game voices and doubles
LAV = {"100-cc0-sfx": None, "100-cc0-sfx-2": None, "40-cc0-water-splash-slime-sfx": "nature", "75-cc0-breaking-falling-hit-sfx": "impact", "80-cc0-creature-sfx": "funny",
       "80-cc0-rpg-sfx": None, "50-cc0-sci-fi-sfx": "digital", "25-cc0-bang-sfx": "impact", "30-cc0-sfx-loops": None, "beast-or-animal": "nature", "kenney-casinoaudio": "life",
       "8-bit jingles": "win", "hit jingles": "win", "pizzicato jingles": "win", "sax jingles": "win", "steel jingles": "win", "maximiliano-stradex-ambient": "music",
       "micro pack - cat meows": "nature", "micro pack - madameberry - stream noises": "nature", "bb - slide whistle (aug 2021)": "funny", "vehicles": "life", "explosions": "impact",
       "micro pack - organic wooshes": "whoosh", "bb - bottle plops (apr 2021)": "pop"}


def guess(name):
    n = name.lower()
    return next((c for c, r in WORDS if re.search(r, n)), "life")


rows = list(csv.DictReader(open(sys.argv[1])))
kit = {"sfx-kit/" + s["file"].removeprefix("sounds/"): s for s in json.load(open(sys.argv[2]))["sounds"]}
out, seen = [], {}
for x in rows:
    p, src, cat, d, f = x["path"].removeprefix("sounds/"), x["source"], x["category"].lower(), float(x["duration_s"]), x["format"]
    stem = Path(p).stem
    if f not in ("vorbis", "mp3", "pcm_s16le", "pcm_s24le") or d < 0.03 or d > 200 or "preview" in stem.lower():
        continue
    tags = ""
    if src == "sfx-kit":
        s, c = kit.get(p), KIT[cat]
        tags = " ".join(s["tags"][:6]) if s else ""
    elif src == "plinkfx":
        if f != "vorbis" or not re.search(r"-[12]$", stem):      # two takes of each, the light files
            continue
        c = PLINK[cat]
    elif src == "soundkit":
        c = "music" if cat == "music-beds" else guess(stem)
    elif src == "barty-motion-graphics":
        if cat not in BARTY or not re.search(r"[a-z]{4}", re.sub(r"kenney|interface", "", stem)):
            continue
        c, tags = BARTY[cat], cat
    elif src in ("jinglescript-sfx", "sound-cc0", "redeclipse-ambience"):
        c = guess(stem)
    elif src == "stargate-sample-pack" and cat in ("darbuka", "claps", "crash"):
        c, tags = "drums", cat.replace("darbuka", "darbuka drum")
    elif src == "lavender-cc0-sounds" and cat in LAV:
        if cat in ("vehicles", "explosions") and f != "vorbis":
            continue
        c = LAV[cat] or guess(stem)
        tags = {"micro pack - cat meows": "cat meow", "micro pack - madameberry - stream noises": "stream water river", "bb - slide whistle (aug 2021)": "slide whistle",
                "beast-or-animal": "beast animal", "micro pack - organic wooshes": "whoosh", "bb - bottle plops (apr 2021)": "bottle plop", "vehicles": "car engine",
                "explosions": "explosion", "maximiliano-stradex-ambient": "ambient calm", "25-cc0-bang-sfx": "bang"}.get(cat, cat.replace(" jingles", " jingle") if "jingle" in cat else "")
    else:
        continue
    if d > 30 and c not in ("music", "nature", "horror", "life"):
        c = "music"
    k = (src, re.sub(r"[\W_]*\d+$", "", stem.lower()))            # at most 4 of a kind
    seen[k] = seen.get(k, 0) + 1
    if seen[k] > (20 if c in ("music", "win") else 4):
        continue
    out.append([p, C[c], round(d, 1), tags])
order = {"sfx-kit": 0, "soundkit": 1, "jinglescript-sfx": 2, "barty-motion-graphics": 3, "sound-cc0": 4, "redeclipse-ambience": 5, "plinkfx": 6}
out.sort(key=lambda r: (r[1], order.get(r[0].split("/")[0], 7)))
Path(__file__).with_name("sounds.json").write_text(json.dumps({"commit": sys.argv[3], "cats": CATS, "sounds": out}, ensure_ascii=False, separators=(",", ":")))
print(len(out), {c: sum(r[1] == i for r in out) for c, i in C.items()})
