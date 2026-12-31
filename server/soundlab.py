"""10.4 🎹 The film's composer and its sound man, on this server, free and without any daily share.

    score(F, on)   -> what the mixing desk (cine_sound.mix) needs: music that is made for this very film (its length, its mood, how it goes), and the real
                      sound of what one sees: a recording from the free pool (CC0) when there is one that fits, else one that is made from the words

The music and the missing sounds come from Stable Audio 3 small (Stability AI; "This Stability AI Model is licensed under the Stability AI Community License,
Copyright (c) Stability AI Ltd. All Rights Reserved"; Powered by Stability AI), on the processor, in a process of its own (soundlab_child.py). An ear (CLAP) hears
every sound before it goes into the film: a sound that isn't what was asked for isn't taken.
When the maker isn't here (its files are brought once, about two gigabytes), a recorded piece from FreePD (CC0) is taken, and at last the computed music of cine_sound.py."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import cine_sound as CS

HERE = Path(__file__).resolve().parent
RATE = CS.RATE
KEEP = Path(tempfile.gettempdir()) / "taswira-sounds"                    # what was brought or made: the next version of the film has it at once
_one, _bring, _ready, _at = threading.Lock(), threading.Lock(), threading.Event(), {}
log = lambda *a: print("[soundlab]", *a, flush=True)  # noqa: E731

# ------------------------------------------------------------------ what each mood sounds like: (for the ear, for the maker)
MOODS = {
    "news": ("urgent news theme music with pulsing strings", ("Urgent news programme theme, pulsing string ostinato, orchestral hits, tight percussion, serious and confident, 120 BPM",
             "Modern broadcast news underscore, driving low strings, clean synth pulse, timpani accents, focused, 112 BPM", "Documentary newsroom music, staccato violins, deep drums, muted piano pattern, tense and precise, 116 BPM")),
    "cinema": ("emotional cinematic orchestral film music", ("Emotional cinematic film score, warm string orchestra, solo cello melody, french horns, soft piano, wide and moving, 72 BPM",
               "Sweeping orchestral film music, legato violins carry a memorable theme, harp arpeggios, horns answer, heartfelt, 78 BPM", "Intimate film score, felt piano theme joined by strings and a lonely oboe, grows into full orchestra, 68 BPM")),
    "calm": ("calm soft piano and strings music", ("Peaceful modern classical, felt piano and soft strings, slow, intimate, warm room, 70 BPM", "Quiet acoustic guitar and warm pads, gentle melody, morning light, tender, 76 BPM",
             "Soft piano, celesta and airy strings, floating slow melody, tranquil, 64 BPM")),
    "hype": ("energetic modern music with heavy drums", ("Energetic future bass instrumental for a sport advert, punchy 808 drums, bright synth brass stabs, big drop, modern, 140 BPM",
             "Driving electronic rock instrumental, distorted bass, stomping drums, claps, electric guitar riff, triumphant, 128 BPM", "Confident hip hop instrumental, hard drums, brass hits, rolling hi hats, deep bass, swagger, 96 BPM")),
    "warm": ("traditional Arabic music with oud and darbuka", ("Traditional North African Tunisian ensemble, oud lead melody, darbouka and riq groove, qanun and violins answering, warm and inviting, live acoustic recording, 100 BPM",
             "Tunisian malouf inspired music, oud and nay flute melody, bendir frame drum, strings in unison, nostalgic and warm, 88 BPM", "Mediterranean acoustic music, oud, qanun and hand percussion, playful melody, sunny old town, 108 BPM")),
    "cute": ("playful light music with marimba and pizzicato strings", ("Playful children's film music, pizzicato strings, marimba, glockenspiel, clarinet melody, light percussion, curious and funny, 112 BPM",
             "Whimsical fairy tale music, celesta, harp and woodwinds dancing, soft strings, magical and warm, 104 BPM", "Cheerful ukulele, whistle, hand claps and toy piano, happy and simple, 118 BPM")),
    "epic": ("epic orchestral trailer music with big drums", ("Epic orchestral battle score, taiko drums, heroic brass theme, choir pads, fast string ostinato, powerful, 130 BPM",
             "Heroic adventure film score, soaring french horns, full orchestra, marching drums, triumphant, 120 BPM", "Dark epic trailer music, low brass, pounding drums, rising strings, huge climax, 100 BPM")),
    "sad": ("sad emotional piano and cello music", ("Sad solo piano with a distant cello, slow minor melody, lonely and tender, 60 BPM", "Melancholic string quartet, slow lament, a fragile violin theme, 58 BPM",
            "Sorrowful film score, soft piano, solo violin, quiet string orchestra, loss and memory, 62 BPM")),
    "tech": ("clean modern electronic technology music", ("Clean modern technology underscore, plucked synth arpeggio, soft kick, airy pads, optimistic and precise, 110 BPM", "Minimal electronic music for science, glassy synth pulses, warm bass, light percussion, curious, 104 BPM",
             "Futuristic ambient electronica, evolving synth textures, steady soft beat, inspiring, 100 BPM")),
    "mystery": ("dark mysterious orchestral film music", ("Dark fairy tale film score, mysterious and tender, celesta and harp melody, solo cello, warm string orchestra, 72 BPM", "Mysterious film noir score, bass clarinet, low strings, distant piano notes, quiet tension, 66 BPM",
                "Suspense film music, trembling strings, soft timpani, eerie woodwinds, a hidden melody, 80 BPM")),
}
ARC = {"story": "opens quietly, the tension grows, the strongest moment comes near the end, then a calm warm ending", "poem": "opens with one instrument, slowly opens up, ends softly on a long note", "ad": "starts at once, builds steadily, ends on one strong final hit",
       "sport": "starts at once, builds steadily, big climax, ends on one strong final hit", "news": "steady all the way, a clear final hit", "docu": "opens quietly, grows slowly, a wide moving climax, a resolved ending", "explain": "light and steady, grows a little, a clear friendly ending", "other": "opens softly, grows, ends clearly"}
_NAMES = re.compile(r"(?:,\s*)?\b(?:in the style of|like|by|à la|inspired by)\s+(?:[A-Z][\w'.-]+\s*)+")      # nobody's own style is asked for


def asks(F, w=None) -> tuple:
    """what the ear listens for, and the order to the maker"""
    kind = F["music"] if F["music"] in MOODS else "cinema"
    ear, l = MOODS[kind]
    n = int(F.get("take") or 0) + int(F["dur"] * 10)
    tune = re.sub(r"\s+", " ", re.sub(r"[^\w\s,.'&%-]", " ", _NAMES.sub(" ", str(F.get("tune") or "")))).strip(" ,.")[:260]
    if len(re.findall(r"[a-zA-Z]{3,}", tune)) < 5:
        tune = l[n % len(l)]
    return ear, f"{tune}, instrumental, {ARC.get(F.get('kind') or 'other', ARC['other'])}, polished production, high quality studio recording"


# ------------------------------------------------------------------ what one hears in a picture
AIR = r"wind|rain|sea|ocean|waves|forest|birds|crickets|night|market|crowd|souk|traffic|street|city|river|stream|water flow|waterfall|fountain|fire|fireplace|crackl|campfire|storm|snow|desert|caf[eé]|restaurant|ambien|room|factory|workshop|stadium|harbou?r|farm|jungle|hum\b|engine|train ride|classroom|people talking|chatter"
PLACES = (  # (what stands in the picture, what one hears there)
    (r"storm|lightning", "thunder and heavy rain"), (r"\brain", "steady rain falling"), (r"blizzard|snow", "cold winter wind blowing"), (r"desert|dunes?\b|sahara", "soft wind blowing over sand"),
    (r"night.*(?:forest|wood|jungle)|(?:forest|woods?|jungle).*night", "crickets and an owl in a forest at night"), (r"forest|woods\b|woodland|jungle|thicket|clearing", "birds singing in a quiet forest"),
    (r"sea\b|ocean|beach|shore|ship|lighthouse|harbou?r|island", "sea waves on the shore"), (r"waterfall|river|stream|brook|fountain", "a stream of water flowing"),
    (r"market|souk|bazaar", "a busy market crowd talking"), (r"stadium|arena|football pitch", "a stadium crowd cheering"), (r"caf[eé]|restaurant|bakery", "people chatting in a cafe"), (r"factory|workshop|machine room", "machines working in a workshop"),
    (r"fireplace|hearth|campfire|bonfire|forge", "a fire crackling in a fireplace"), (r"spaceship|space station|outer space|planet", "deep low hum of a spaceship"), (r"street|city|avenue|road|traffic", "city street traffic in the distance"),
    (r"village|farm|field|garden|meadow|countryside|path\b|hills?\b|olive", "birds chirping in the countryside"), (r"\bnight\b|moonlight", "crickets at night"), (r"kitchen", "a pot boiling on a stove"),
    (r"room|house|cottage|home|bedroom|bed\b|cabin|palace|castle|office|school|library", "a clock ticking in a quiet room"))
EVENTS = (
    (r"howl", "a wolf howling"), (r"(?:wolf|wolves).*(?:growl|snarl|teeth|jaws|claws)", "a wolf growling"), (r"(?:lion|tiger|bear|monster|beast|dragon).*(?:growl|snarl|teeth|jaws|claws|roar)", "a big beast roaring"), (r"growl|snarl|bares? (?:his|her|its) teeth", "a dog growling"), (r"\broars?\b", "a lion roaring"), (r"knock", "knocking on a wooden door"), (r"(?:opens?|pushes|closes?|shuts?|through) (?:the |a |an )?(?:old |wooden |heavy |front )*(?:door|gate)", "an old wooden door creaking open"),
    (r"\bax(?:e)?\b.*(?:swings?|chops?|strikes?|hits?|breaks?)|(?:swings?|chops?|strikes?) .*\bax", "an axe chopping wood"), (r"gallop|on (?:a |his |her )?horse|horse(?:back)? runs", "a horse galloping"), (r"\b(?:runs?|running|races?|racing|sprints?|chases?|flees?|rushes)\b", "fast footsteps running"),
    (r"\b(?:walks?|walking|steps|strolls?|wanders?|marches|tiptoes?|comes? closer|enters?)\b", "footsteps walking slowly"), (r"\blaugh", "a person laughing"), (r"\b(?:splash|jumps? into (?:the )?(?:water|sea|river))", "a water splash"), (r"\bpours?\b", "water pouring into a glass"),
    (r"(?:glass|window|vase|bottle|lamp).{0,30}(?:breaks?|shatter|broken)|shatters?", "glass shattering"), (r"\b(?:falls?|drops?|tumbles?|collapses?|crash)", "a heavy thud"), (r"\bmatch\b|lights? (?:a |the )?(?:candle|lamp|lantern)", "a match being lit"),
    (r"turns? (?:the |a )?page|open(?:s|ing)? (?:a |the |an )?(?:old )?book|letter|parchment|unrolls?|map\b", "paper pages turning"), (r"\bbell\b", "a bell ringing"), (r"(?:rides?|drives?|car|truck).{0,30}(?:drives?|speeds?|stops?|starts?|road)", "a car driving past"),
    (r"typ(?:es|ing)|keyboard|laptop", "typing on a keyboard"), (r"phone (?:rings?|buzz)", "a phone ringing"), (r"\bwings?\b|takes? off|flies|flying|flutter", "bird wings flapping"), (r"claps?\b|applau", "people clapping"), (r"\bbites?\b|\beats?\b|chews?", "biting a crunchy apple"),
    (r"digs?\b|shovel", "digging earth with a shovel"), (r"hammer", "a hammer hitting metal"), (r"kick(?:s|ing)? (?:a |the )?ball", "kicking a football"), (r"cooks?|fry|frying|stirs?|sizzl", "food frying in a pan"), (r"sword|blade", "a sword being drawn"),
    (r"magic|sparkl|glitter|glows? suddenly", "magical sparkling chimes"), (r"sneez", "a person sneezing"), (r"explo(?:des?|sion)|blows? up", "a big explosion"), (r"\bsnor(?:e|ing)|sleeps?\b", "a person snoring softly"), (r"engine|rocket|launch", "a rocket engine launching"))
SAY = {"sea": "sea waves on the shore", "wind": "wind blowing", "rain": "steady rain falling", "night": "crickets at night", "fire": "a fire crackling in a fireplace", "city": "city street traffic in the distance", "birds": "birds singing", "gulls": "seagulls calling at the sea",
       "crowd": "a crowd of people talking", "engine": "a car engine running", "water": "a stream of water flowing", "storm": "thunder and heavy rain", "heartbeat": "a heart beating", "clock": "a clock ticking", "horse": "a horse galloping", "steps": "footsteps walking slowly",
       "forest": "birds singing in a quiet forest", "space": "deep low hum of a spaceship", "train": "a train passing", "market": "a busy market crowd talking", "camera": "a camera shutter click"}
_STOP = set("a an the of on in at to and with being is are his her its old quiet slowly softly low deep big busy heavy steady soft into over from light far away distance person people sound sounds close near small large".split())
MOST_FX, MOST_AIR = 12, 4                                                # different sounds in one film


def airy(q) -> bool:
    return bool(re.search(AIR, str(q), re.I))


def heard(sc, T, w=None) -> list:
    """what one hears in the film: [{t, d, say, air, n, i}]. sc: the shots, T: [(from, to)]. What the writer asked for comes first; a shot that says nothing is looked at"""
    out, air = [], {}
    kinds = []
    for i, s in enumerate(sc):
        l = [q for q in dict.fromkeys(re.sub(r"\s+", " ", re.sub(r"[^\w\s'-]", " ", str(q))).strip()[:60] for q in s.get("sounds") or []) if q]
        l = [(SAY.get(q.lower()) or (q if " " in q and re.search(r"[a-z]{3}", q.lower()) else SAY.get(CS.named(q)) or q), CS.named(q)) for q in l]
        l = [q for q in l if re.search(r"[a-z]{3}", q[0].lower())]
        see = " ".join(str(s.get(k) or "") for k in ("see", "find")).lower()
        own = [(q, n) for q, n in l if q and not airy(q)]
        if not own and s.get("see"):
            own = [(q, "") for r, q in EVENTS if re.search(r, see)][:1]
        for k, (q, n) in enumerate(own[:2]):
            out.append({"t": T[i][0] + .25 + .9 * k, "d": min(4.0, T[i][1] - T[i][0] + .3), "say": q, "air": False, "n": n, "i": i})
        a = next(((q, n) for q, n in l if q and airy(q)), None)
        kinds.append(a or next(((q, "") for r, q in PLACES if re.search(r, (str(s.get("where") or "") + " " + see))), None))
    was, one = None, {}
    for i, s in enumerate(sc):                                           # a scene has one air: the first that was asked for, else what its place sounds like
        if kinds[i]:
            one.setdefault(s.get("scene", i), kinds[i])
    for i, s in enumerate(sc):                                           # and it goes on under all its shots
        k = s.get("scene", i)
        a = one.get(k)
        if a:
            if was and was[0] == k and air.get("say") == a[0]:
                air["d"] = T[i][1] + .3 - air["t"]
            else:
                air = {"t": max(0, T[i][0] - .25), "d": T[i][1] - T[i][0] + .55, "say": a[0], "air": True, "n": a[1], "i": i}
                out.append(air)
            was = (k, a)
        else:
            was, air = None, {}
    seen, keep = {True: [], False: []}, []
    for h in out:                                                        # not every step of every shot: the same short sound at most twice, some eight seconds apart
        q = seen[h["air"]]
        if h["say"] not in q:
            if len(q) >= (MOST_AIR if h["air"] else MOST_FX):
                continue
            q.append(h["say"])
        if not h["air"] and (len([x for x in keep if x["say"] == h["say"]]) > 1 or any(x["say"] == h["say"] and h["t"] - x["t"] < 8 for x in keep)):
            continue
        keep.append(h)
    return sorted(keep, key=lambda h: h["t"])


# ------------------------------------------------------------------ the free pool of recordings
_pool = {}
stem = lambda q: re.sub(r"(?:ings?|ed|es|s|e)$", "", q) if len(q) > 3 else q  # noqa: E731


def search(say, air, most=4) -> list:
    """recordings that may be this sound -> [address]: the names of the pool first, then the ear decides"""
    if not _pool:
        p = json.loads((HERE / "pool.json").read_text(encoding="utf-8"))
        _pool.update(rev=p["rev"], labels=[{stem(x) for x in l[2].split()} for l in p["labels"]], sounds=p["sounds"])
    q = {stem(x) for x in re.findall(r"[a-z]+", say.lower()) if x not in _STOP}
    if not q:
        return []
    near = {i: len(q & l) / (len(l) ** .3) for i, l in enumerate(_pool["labels"]) if q & l}
    got = []
    for f, i, secs, words in _pool["sounds"]:
        if i in near and (secs >= 6 if air else .4 <= secs <= 9):
            got.append((near[i] + .35 * len(q & {stem(x) for x in words.split()}) + (min(secs, 15) / 60 if air else 0), f))
    got.sort(key=lambda x: (-x[0], x[1]))
    top = [x for x in got if got and x[0] >= got[0][0] * .72][:24]
    step = max(1, len(top) // most)
    return [f"https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/{_pool['rev']}/clips/{f}.wav" for _, f in top[::step][:most]]


KIT = "https://raw.githubusercontent.com/Robj1925/free-sfx-library/{c}/sounds/{f}.wav"
KITS = {"whoosh": ("sfx-kit/whooshes/whoosh-medium-medium", "sfx-kit/whooshes/whoosh-fast-medium", "sfx-kit/whooshes/whoosh-medium-soft"), "swish": ("sfx-kit/swishes-and-zips/swish-soft", "sfx-kit/swipes/swipe-medium-soft", "sfx-kit/swishes-and-zips/swish-medium"),
        "pop": ("sfx-kit/pops/pop-small-in", "sfx-kit/pops/pop-medium-in", "sfx-kit/pops/pop-small-bubble"), "ding": ("sfx-kit/tones/tone-ding-high", "sfx-kit/notifications/notification-success-clear"), "hit": ("sfx-kit/cinematic-hits/cinematic-drum-big", "sfx-kit/impacts/impact-deep-firm"),
        "boom": ("sfx-kit/booms-and-bass/boom-hit-medium", "sfx-kit/booms-and-bass/boom-drop-medium"), "rise": ("sfx-kit/data/data-countup-medium", "sfx-kit/risers-and-fallers/riser-1s-soft"), "sparkle": ("sfx-kit/shimmers/shimmer-medium-soft", "sfx-kit/shimmers/shimmer-medium-sparkle"),
        "sting": ("sfx-kit/logo-stings/sting-bold-short", "sfx-kit/logo-stings/sting-bright-short"), "thud": ("sfx-kit/impacts/impact-heavy-soft",), "click": ("sfx-kit/interface/click-snap-soft",), "tick": ("sfx-kit/interface/click-clip-soft",)}
OLD = "813cc8a0956de622a273504a2d173e1462894e3b"


def fetch(url, most=12_000_000) -> str:
    """one file of the pool, once; '' when it can't be had. Only from the two places above, and it is only ever read as a wav"""
    if not url.startswith(("https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/", "https://raw.githubusercontent.com/Robj1925/free-sfx-library/", "https://raw.githubusercontent.com/0lhi/FreePD/")) or os.environ.get("SOUNDLAB") == "off":
        return ""
    import httpx
    KEEP.mkdir(parents=True, exist_ok=True)
    p = KEEP / (hashlib.sha256(url.encode()).hexdigest()[:24] + (".wav" if url.endswith(".wav") else ".bin"))
    if p.exists():
        return str(p)
    half = p.with_suffix(f".{threading.get_ident()}")
    try:
        with httpx.stream("GET", url, timeout=20, follow_redirects=True, headers={"User-Agent": "media-finder/1.0"}) as r, open(half, "wb") as f:
            r.raise_for_status()
            for b in r.iter_bytes(1 << 16):
                f.write(b)
                if f.tell() > most:
                    return ""
        os.replace(half, p)
        return str(p)
    except Exception as e:  # noqa: BLE001
        log("not brought:", url[-40:], type(e).__name__)
        return ""
    finally:
        half.unlink(missing_ok=True)


# ------------------------------------------------------------------ the maker's files
def _files() -> dict:
    import open_agent as OA
    import weights
    d = weights.bring("composer", os.path.join(OA.folder(), "composer"))
    e = weights.bring("ear", os.path.join(OA.folder(), "ear"))
    t = d / "tflite"
    return {k: str(v) for k, v in {"words": t / "t5gemma/encoder_fp16.tflite", "letters": d / "tensorRT/sm_120/t5gemma/tokenizer.json", "music": t / "sa3-sm-music/dit_w8a8.tflite", "fx": t / "sa3-sm-sfx/dit_w8a8.tflite", "sound": t / "same-s/dec_w8a8.tflite",
                                  "ear": e / "onnx/audio_model_quantized.onnx", "ear_words": e / "onnx/text_model_quantized.onnx", "ear_letters": e / "tokenizer.json"}.items()}


def warm() -> bool:
    if _ready.is_set():
        return True
    with _bring:
        if not _ready.is_set():
            try:
                try:
                    import ai_edge_litert.compiled_model  # noqa: F401
                    import tokenizers  # noqa: F401
                except ImportError:
                    import pkgs
                    pkgs.install("composer")
                _at["files"] = _files()
                _ready.set()
                log("the composer is here")
            except Exception as e:  # noqa: BLE001
                _at["again"] = time.monotonic() + 900
                log("no composer:", str(e)[:200])
                return False
    return True


def soon(wait: float = 0) -> bool:
    """begins bringing the maker, if nobody does; True when it is here after at most so many seconds"""
    if os.environ.get("SOUNDLAB") == "off":
        return False
    end = time.monotonic() + wait
    if not _ready.is_set() and not _bring.locked() and time.monotonic() > _at.get("again", 0):
        threading.Thread(target=warm, daemon=True).start()
    while not _ready.is_set() and time.monotonic() < end and time.monotonic() > _at.get("again", 0):
        _ready.wait(.2)
    return _ready.is_set()


def run(job, on=lambda t: None) -> list:
    """one job in the maker's own process -> its answers, [{out, use|made|bad, score}]"""
    job = {"threads": 2, "most": 600, **job}
    with _one, tempfile.TemporaryDirectory(prefix="lab-") as d:
        f = os.path.join(d, "job.json")
        with open(f, "w", encoding="utf-8") as w:
            json.dump({**job, "files": _at["files"]}, w)
        env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TMPDIR", "LD_LIBRARY_PATH", "VIRTUAL_ENV")} | {"OMP_NUM_THREADS": "2", "TF_CPP_MIN_LOG_LEVEL": "3"}      # no secret goes in
        p = subprocess.Popen([sys.executable, "-B", str(HERE / "soundlab_child.py"), f], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=d, start_new_session=True)
        timer = threading.Timer(job["most"] + 60, p.kill)
        timer.start()
        said = []
        threading.Thread(target=lambda: said.extend(p.stderr.read()[-600:].splitlines()[-2:]), daemon=True).start()
        got, n = [], len(job.get("music") or []) + len(job.get("fx") or [])
        try:
            for row in p.stdout:
                if row.startswith("{"):
                    got.append(json.loads(row))
                    on(f"{len(got)}/{n}")
        finally:
            timer.cancel()
            if p.poll() is None:
                try:
                    p.wait(20)
                except subprocess.TimeoutExpired:
                    p.kill()
            if p.returncode:
                log("the maker stopped:", p.returncode, " | ".join(said)[:300])
        return got


# ------------------------------------------------------------------ made to fit
def ready_fx(x, d=4.0) -> np.ndarray:
    """a short sound begins at once, ends softly, and is as loud as the others"""
    e = np.abs(x).max(1)
    top = float(e.max())
    if top < 1e-4:
        return np.zeros((10, 2), np.float32)
    a = int(np.argmax(e > top * .06))
    x = x[max(0, a - 200):][:int(max(.4, d) * RATE)].copy()
    n = min(len(x), int(.25 * RATE))
    x[-n:] *= np.linspace(1, 0, n)[:, None] ** 1.5
    h = RATE // 10
    r = np.sqrt((x[:max(1, len(x) // h) * h].reshape(-1, h * x.shape[1] if len(x) >= h else x.size) ** 2).mean(1)).max() if len(x) >= h else float(np.sqrt((x ** 2).mean()))
    return (x * min(.85 / max(1e-6, float(np.abs(x).max())), .26 / max(1e-6, float(r)))).astype(np.float32)


def ready_air(x, d) -> np.ndarray:
    """the air of a place, as long as the scene: its end goes over into its beginning"""
    n, x = int(d * RATE), CS.filt(x, "high", 60)
    m = min(len(x) // 3, int(1.5 * RATE))
    x = x[int(.05 * RATE):len(x) - int(.05 * RATE)] if len(x) > RATE else x
    out = x
    while len(out) < n and m > 100:
        k = np.linspace(0, 1, m)[:, None].astype(np.float32)
        out = np.concatenate([out[:-m], out[-m:] * np.sqrt(1 - k) + x[:m] * np.sqrt(k), x[m:]])
    out = out[:n].copy()
    k = min(len(out) // 2, int(.6 * RATE))
    out[:k] *= np.linspace(0, 1, k)[:, None]
    out[-k:] *= np.linspace(1, 0, k)[:, None]
    return (out * min(.8 / max(1e-6, float(np.abs(out).max())), .12 / max(1e-6, float(np.sqrt((out ** 2).mean()))))).astype(np.float32)


def ready_music(x, secs) -> np.ndarray:
    """begins with the first picture and is over with the last one; as loud as every other music (-16 LUFS). Its quiet parts come up a little: they are heard under a voice too"""
    from scipy.ndimage import uniform_filter1d
    h = RATE // 10
    r = np.sqrt((x[:len(x) // h * h].reshape(-1, h * 2) ** 2).mean(1) + 1e-9)
    r = np.sqrt(uniform_filter1d(r * r, 31))
    top = np.percentile(r, 85)
    k = (np.maximum(r, top * .06) / top) ** -.42
    x = x * np.interp(np.arange(len(x)), np.arange(len(k)) * h + h / 2, np.clip(k, .7, 2.6))[:, None].astype(np.float32)
    n, e = int(secs * RATE), np.abs(x).max(1)
    a = int(np.argmax(e > max(1e-4, float(e.max()) * .02)))
    x = x[max(0, a - 400):][:n]
    x = np.concatenate([x, np.zeros((max(0, n - len(x)), 2), np.float32)]).copy()
    k = min(len(x), int(1.6 * RATE))
    x[-k:] *= (np.cos(np.linspace(0, np.pi, k)) * .5 + .5)[:, None]
    x[:300] *= np.linspace(0, 1, 300)[:, None]
    return (x * min(4, 10 ** ((-16 - CS.loud(x)) / 20))).astype(np.float32)


def joined(parts, laps) -> np.ndarray:
    """a long film has its music in parts: each one goes over into the next"""
    out = parts[0]
    for x in parts[1:]:
        m = min(int(laps * RATE), len(out) // 2, len(x) // 2)
        k = np.linspace(0, 1, m)[:, None].astype(np.float32)
        out = np.concatenate([out[:-m], out[-m:] * np.sqrt(1 - k) + x[:m] * np.sqrt(k), x[m:]])
    return out


def recorded(kind, secs, seed, ff="ffmpeg"):
    """a recorded piece from FreePD (CC0), pinned by its fingerprint; its real end falls on the end of the film. None when it can't be had"""
    p = HERE / "pieces.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"of": {}}
    l = d["of"].get(kind) or d["of"].get("cinema") or []
    for q in range(min(2, len(l))):
        name, sha, _ = l[(seed + q) % len(l)]
        from urllib.parse import quote
        f = fetch(f"https://raw.githubusercontent.com/0lhi/FreePD/{d['rev']}/{quote(name)}", 40_000_000)
        if not f or hashlib.sha256(Path(f).read_bytes()).hexdigest() != sha:
            Path(f).unlink(missing_ok=True) if f else None
            continue
        r = subprocess.run([ff, "-v", "error", "-nostdin", "-i", f, "-t", "600", "-ac", "2", "-ar", str(RATE), "-f", "s16le", "-"], capture_output=True, timeout=90)
        x = np.frombuffer(r.stdout, "<i2").astype(np.float32).reshape(-1, 2) / 32768
        if len(x) < 12 * RATE:
            continue
        n = int(secs * RATE)
        e = np.flatnonzero(np.abs(x).max(1) > .01)
        x = x[e[0]:e[-1]] if len(e) else x
        if len(x) > n * 1.02:                                            # its beginning, then its own end: they meet where both sound most alike
            tail, m = int(min(14, secs * .3) * RATE), int(1.2 * RATE)
            end, h = x[-tail:], RATE // 50
            want = n - tail + m
            env = lambda y: np.sqrt((y[:len(y) // h * h].mean(1).reshape(-1, h) ** 2).mean(1))  # noqa: E731
            b, best = env(end[:m]), (-9, 0)
            for s in range(-int(1.5 * RATE), int(1.5 * RATE), h):
                y = x[want + s - m:want + s]
                if len(y) == m:
                    a = env(y)
                    c = float(np.corrcoef(a, b)[0, 1]) if a.std() > 1e-6 and b.std() > 1e-6 else -1
                    best = max(best, (c, s))
            x = joined([x[max(0, best[1]):want + best[1]] if best[1] > 0 else x[:want + best[1]], end], 1.2)
        elif len(x) < n:
            x = joined([x[:int(len(x) * .85)]] * (n // int(len(x) * .8)) + [x], 1.5)[-n:]
        return ready_music(x, secs)
    return None


# ------------------------------------------------------------------ all of it
_turn = threading.Lock()


def score(F, on=lambda t, j=None: None, wait=150, most=600) -> dict:
    with _turn:                                                          # what begins early is finished first, then taken from where it was kept
        return _score(F, on, wait, most)


def _score(F, on, wait, most) -> dict:
    """{"music": stereo or None, "from": made|recorded|computed|none, "sfx": [(t, sound, loud)], "places": [(t, sound, loud)], "log": [...]}. Kept with the film: the second time it is there at once"""
    if F.get("_score"):
        return F["_score"]
    KEEP.mkdir(parents=True, exist_ok=True)
    dur, seed, notes = F["dur"], int(F["dur"] * 10) % 97 + 1 + int(F.get("take") or 0), []
    hs = F.get("heard") or []
    say = {(h["say"], h["air"]): max([q["d"] for q in hs if q["say"] == h["say"]] or [3]) for h in hs}
    on("يحضّر الموسيقى والأصوات")
    here = soon(wait)
    with ThreadPoolExecutor(8) as ex:
        urls = {k: search(*k) if here else search(k[0], k[1], 1) for k in say}
        got = dict(zip([u for l in urls.values() for u in l], ex.map(fetch, [u for l in urls.values() for u in l])))
        small = sorted({n for _, n, _ in F["sfx"] if isinstance(n, str) and n in KITS})
        kit = dict(zip(small, ex.map(lambda n: fetch(KIT.format(c=OLD, f=KITS[n][int(F.get("take") or 0) % len(KITS[n])])), small)))
    have = {k: [got[u] for u in l if got.get(u)] for k, l in urls.items()}
    music, src, sounds = None, "none", {}
    if here:
        parts, laps = 1, 3.0
        while (dur + (parts - 1) * laps) / parts > 116:
            parts += 1
        ear, ask = asks(F)
        one = (dur + (parts - 1) * laps) / parts
        jobs = {"music": [], "fx": [], "most": most}
        key = lambda *a: str(KEEP / (hashlib.sha256(json.dumps(a).encode()).hexdigest()[:24] + ".wav"))  # noqa: E731
        ms = []
        if F["music"] != "none":
            for i in range(parts):
                q = ask if parts == 1 else ask + ", " + ("the opening" if not i else "the final part with the ending" if i == parts - 1 else "the middle part, tension")
                o = key("music", q, round(one, 1), seed)
                ms.append(o)
                if not os.path.exists(o):
                    jobs["music"].append({"say": ear, "ask": q, "secs": round(one, 2), "seed": seed, "out": o})
        outs = {}
        for (q, air), d in say.items():
            outs[(q, air)] = o = key("fx", q, air)
            if not os.path.exists(o) and not os.path.exists(o + ".use"):
                jobs["fx"].append({"say": q, "secs": 11 if air else 3.4, "seed": seed, "out": o, "have": have[(q, air)]})
        if jobs["music"] or jobs["fx"]:
            on("يألّف الموسيقى على قدّ الفيلم")
            try:
                for a in run(jobs, lambda k: on(f"يألّف الموسيقى والأصوات {k}")):
                    if a.get("use"):
                        Path(a["out"] + ".use").write_text(a["use"], encoding="utf-8")       # the next version of the film needs no second hearing
                    notes.append({**a, "out": next((q for (q, _), o in outs.items() if o == a["out"]), "music"), "use": bool(a.get("use"))})
            except Exception as e:  # noqa: BLE001
                log("no sound made:", type(e).__name__, str(e)[:160])
        import soundlab_child as ch
        for k, o in outs.items():
            f = o if os.path.exists(o) else Path(o + ".use").read_text(encoding="utf-8") if os.path.exists(o + ".use") else ""
            if f:
                try:
                    sounds[k] = ch.read(f)
                except Exception:  # noqa: BLE001
                    pass
        if ms and all(os.path.exists(o) for o in ms):
            music, src = ready_music(joined([ch.read(o) for o in ms], laps), dur), "made"
    else:                                                                # nobody listens today: only a recording whose own name says what it is
        import soundlab_child as ch
        for k, l in have.items():
            try:
                sounds[k] = ch.read(l[0])
            except Exception:  # noqa: BLE001
                pass
    if F["music"] != "none" and music is None:
        try:
            music = recorded(F["music"], dur, seed)
            src = "recorded" if music is not None else src
        except Exception as e:  # noqa: BLE001
            log("no recorded piece:", type(e).__name__, str(e)[:160])
    if F["music"] != "none" and music is None:
        music, src = ready_music(CS.music(F["music"], dur, F["cuts"], seed=seed, take=int(F.get("take") or 0)), dur), "computed"
    sfx, places = [], []
    import soundlab_child as ch
    for t, n, v in F["sfx"]:
        if isinstance(n, str) and kit.get(n):
            try:
                n, v = ready_fx(ch.read(kit[n]), 2.6), v * .9
            except Exception:  # noqa: BLE001
                pass
        sfx.append((t, n, v))
    for h in hs:
        x = sounds.get((h["say"], h["air"]))
        if h["air"]:
            x = ready_air(x, h["d"]) if x is not None else CS.place(h["n"], h["d"], h["i"] + 2) if h["n"] in CS.PLACES else None
            if x is not None:
                places.append((h["t"], x, .55))
        else:
            x = ready_fx(x, h["d"]) if x is not None else CS.effect(h["n"]) if h["n"] in CS.EFFECTS else CS.place(h["n"], 2.0, h["i"] + 2) if h["n"] in CS.PLACES else None
            if x is not None:
                sfx.append((h["t"], x, .5))
    F["_score"] = {"music": music, "from": src, "sfx": sfx, "places": places, "log": notes}
    log(json.dumps({"music": src, "sounds": len(sfx), "places": len(places), "log": notes}, ensure_ascii=False)[:1500])
    return F["_score"]


def early(F) -> None:
    """The length of the film is known when everybody has spoken: the composer begins then, while the pictures are drawn. Nobody waits for it, and what it makes is there when the film is mixed"""
    if os.environ.get("SOUNDLAB") == "off":
        return

    def go():
        try:
            tidy()
            score({"heard": [], "take": 0, **F, "sfx": [], "cuts": []})
        except Exception as e:  # noqa: BLE001
            log("early:", type(e).__name__, str(e)[:160])
    threading.Thread(target=go, daemon=True).start()


def tidy(most=1_500_000_000):
    """what was kept longest goes when there is too much"""
    l = sorted((p for p in KEEP.glob("*") if p.is_file()), key=lambda p: p.stat().st_mtime) if KEEP.exists() else []
    n = sum(p.stat().st_size for p in l)
    for p in l:
        if n <= most:
            break
        n -= p.stat().st_size
        p.unlink(missing_ok=True)
