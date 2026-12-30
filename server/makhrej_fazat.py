"""The director's tricks (10.1): which move and which effect of fazat.py a scene gets.
  asked(words)       what an order names itself («crash zoom», «يتبخّر غبار») -> {"cam","fx","look"}
  table(d, w)        what the one who writes the scenes may choose from today, never what the last films had
  wishes(p, w)       what was asked for goes to its scene
  give(p, w, g, d)   the rest: about every second photo scene gets a real camera, one or two scenes a thing that happens
In the news nothing happens to a picture that didn't happen: there only the camera moves."""
import re

import fazat as FZ

ASK = [  # what one says -> what it is; the first that fits counts, for each of the three
    ("cam", r"crash[- ]?zoom.{0,12}out", "crashout"), ("cam", r"crash[- ]?zoom|smash zoom|كراش زوم|زوم ضربة|زوم صدمة", "crashin"), ("cam", r"rapid zoom|quick zoom|fast zoom|snap zoom|zoom rapide|زوم سريع", "rapidin"),
    ("cam", r"dolly[- ]?zoom|vertigo|hitchcock|zolly|دوخة سينما|دولي زوم|هيتشكوك", "vertigo"), ("cam", r"bullet[- ]?time|matrix (?:shot|effect|style)|بولت تايم|ماتريكس", "bullet"), ("cam", r"through (?:the|his|her|their) eyes?|into (?:the|his|her|their) eyes?|eyes in|يدخل في العين", "eyes"),
    ("cam", r"yo-?yo", "yoyo"), ("cam", r"whip[- ]?pan", "whip"), ("cam", r"fish-?eye|عين الحوت|عين السمكة", "fisheye"), ("cam", r"snorri ?cam|body[- ]?rig", "snorri"), ("cam", r"hand-?held|shaky cam|caméra à l'épaule|كاميرا في اليد|كاميرا محمولة", "hand"),
    ("cam", r"dutch (?:angle|tilt)|canted|زاوية مايلة|ميلان الكاميرا", "dutch"), ("cam", r"rack focus|focus (?:pull|change|shift)|التركيز يتبدّ?ل", "focus"), ("cam", r"\bfpv\b|racing drone|درون سباق", "fpv"), ("cam", r"hyper-?lapse|هايبر ?لابس", "hyper"), ("cam", r"barrel roll|camera roll|rolls? (?:360|around itself)", "roll"),
    ("cam", r"robo(?:t|tic)?[- ]?arm|motion control|ذراع روبو", "robo"), ("cam", r"hero (?:cam|shot)|لقطة البطل", "hero"), ("cam", r"double dolly", "double"), ("cam", r"aerial|drone|helicopter|درون|من الجو", "aerial"), ("cam", r"crane (?:over|above)|over the head|من فوق راس", "over"),
    ("cam", r"crane (?:shot )?down|رافعة تهبط", "cranedown"), ("cam", r"\bcrane\b|رافعة", "craneup"), ("cam", r"\bjib\b.{0,8}down", "jibdown"), ("cam", r"\bjib\b", "jibup"), ("cam", r"tilt(?:s|ing)? up", "tiltup"), ("cam", r"tilt(?:s|ing)? down", "tiltdown"), ("cam", r"wiggle", "wiggle"),
    ("cam", r"super dolly out", "superout"), ("cam", r"super dolly", "superin"), ("cam", r"arc(?:s|ing)?\b.{0,10}right", "arcright"), ("cam", r"\barc(?:s|ing)? (?:left|shot|around)", "arcleft"), ("cam", r"360|orbit|circles? around|يدور حول|تدور حول", "orbit"), ("cam", r"low shutter|slow shutter|غالق بطيء", "slow"),
    ("cam", r"speed (?:rush|ramp)|road rush", "rush"), ("cam", r"pan(?:s|ning)? left", "panleft"), ("cam", r"pan(?:s|ning)? right", "panright"), ("cam", r"dolly left|truck left|slides? left", "left"), ("cam", r"dolly right|truck right|slides? right", "right"),
    ("fx", r"(?:turn|crumbl|dissolv|disintegrat|disappear|vanish|fall)\w*\W(?:\w+\W){0,3}(?:dust|ash|sand)|disintegrat|thanos|(?:يتبخ|يتفت|يولي|يولّي|يتحول|يتحوّل)\S*\s(?:\S+\s){0,2}(?:غبار|رماد|رمل)|يتبخّ?ر", "dust"), ("fx", r"\bmelt(?:s|ing)?\b|يذوب|تذوب|يسيح", "melt"),
    ("fx", r"vanish(?:es)?|turns? invisible|becomes? invisible|disappears? into thin air|يغبر فجأة|يختفي فجأة", "gone"), ("fx", r"burns? (?:away|up)|burning (?:paper|photo|picture)|(?:photo|picture|paper) burns|تتحرق التصويرة|يتحرق كيما الورقة", "burn"),
    ("fx", r"(?:building|street|wall|architecture|city)\w* (?:\w+ ){0,2}(?:wave|ripple|breathe)|العمارات تتموّ?ج", "wave"), ("fx", r"inception|city (?:folds|bends)|world (?:folds|bends)|تتطوى", "fold"), ("fx", r"cut-?out layers|pop[- ]?up book|طبقات مقصوصة", "layers"),
    ("fx", r"clon(?:es?|ed|ing)|copies of (?:him|her|it|them)self|copies of (?:him|her|it|them)selves|multipl(?:y|ies) (?:him|her|it)self|نسخ منّ?و|نسخ منها|نسخ مكررة", "clones"), ("fx", r"droste|infinite (?:zoom|loop zoom)|picture (?:with)?in (?:a |the |its )?picture|زوم بلا نهاية|زوم لا نهائي", "endless"),
    ("fx", r"sticker (?:\w+ ){0,2}peel|peels? off|ستيكر", "peel"), ("fx", r"(?:turn|chang|transform|become)\w* (?:\w+ ){0,3}(?:gold\b|golden|to gold)|gold(?:en)? statue|midas|(?:يولي|يولّي|يتحول|يتحوّل|تولي|تولّي)\s(?:\S+\s){0,2}(?:ل?ذهب|من ذهب|ذهبي)|فازة (?:ال)?ذهب", "gold"),
    ("fx", r"(?:freez|froze)\w* (?:solid|over|into ice|in ice|to ice)|turns? (?:in)?to ice|covered (?:in|with) ice|يتجمّ?د|يولّ?ي ثلج", "ice"), ("fx", r"turns? (?:in)?to (?:a |an )?(?:stone|marble|statue)|medusa|petrif|(?:يولي|يولّي|يتحول|يتحوّل)\s(?:\S+\s){0,2}(?:تمثال|حجر|رخام)", "stone"),
    ("fx", r"neon (?:out)?lines?|glowing outline|خط نيون|خطّ نيون|حدود نيون", "neon"), ("fx", r"lidar|laser scan|point cloud|3d scan|مسح ليزر", "scan"), ("fx", r"hologra|هولوغرا|هولوجرا", "holo"), ("fx", r"shatter|breaks? like glass|breaks? into pieces|يتكسّ?ر", "shatter"),
    ("fx", r"\blego\b|made of (?:cubes|blocks)|(?:builds?|assembles?) (?:\w+ ){0,3}(?:cubes|blocks|bricks|voxels)|voxel|مكعّ?بات", "cubes"), ("fx", r"on fire|catches fire|set (?:him|her|it)?self on fire|flames (?:around|on|over)|engulfed|يشعل نار|تشعل نار|النار حواليه", "flame"),
    ("fx", r"\bportal\b|magic (?:gate|circle|door)|بوابة سحر|بوّابة سحر", "portal"), ("fx", r"shock ?wave|blast wave|\bexplodes?\b|انفجار", "shock"), ("fx", r"under ?water|under the (?:sea|water)|sous l'eau|تحت الماء|تحت البحر", "under"), ("fx", r"(?:becomes?|turns?|grows?|like) (?:\w+ ){0,2}giant|giant (?:man|woman|person|version)|gigantic|colossal|(?:big|huge|tall) as a building|size of a building|عملاق", "giant"),
    ("fx", r"(?:becomes?|turns?|gets?) (?:\w+ )?tiny|tiny (?:man|woman|person|version)|miniature|shrinks?|صغيّر قدّ|يصغار|يصغر", "tiny"), ("fx", r"levitat|floats? in the air|flies? up|lifts? off the ground|يطير في الهواء|يرتفع في الهواء", "fly"), ("fx", r"motion (?:trail|echo)|echo trail|speed trail|ظلال ورا", "trail"), ("fx", r"time (?:stops|freezes|stands still)|الوقت يوقف|الزمن يوقف|يتوقف الزمن|يتوقف الوقت", "stop"),
    ("fx", r"lightning|برق ورعد|عاصفة برق|صواعق", "storm"), ("fx", r"paparazzi|camera flashes|red carpet|باباراتزي", "flashes"), ("fx", r"ink (?:bleed|bloom|reveal|drop)|(?:out of|from) ink|من الحبر", "ink"), ("fx", r"(?:out of|from|through) (?:the |a |thick )?(?:smoke|fog|mist)|من الدخان|من الضباب", "mist"),
    ("fx", r"\bhalo\b|god ?rays|divine light|هالة نور|هالة ضو", "halo"), ("fx", r"turntable|spins? (?:around )?(?:360|on itself)|product (?:spin|rotation)|يدور على روحو", "spin"), ("fx", r"reflect(?:s|ion|ed) (?:in|on) (?:the |a |still )?(?:water|lake|puddle)|مراية ماء", "water"), ("fx", r"day (?:turns |goes )?(?:in)?to night|time-?lapse|تايم ?لابس|النهار يولّ?ي ليل", "day"),
    ("look", r"thermal|heat vision|كاميرا حرارية", "thermal"), ("look", r"night[- ]?vision|رؤية ليلية", "night"), ("look", r"stained glass|زجاج ملوّ?ن|زجاج معشّ?ق", "glass"), ("look", r"low[- ]?poly|origami|أوريغامي", "poly"), ("look", r"pixel[- ]?art|8[- ]?bit|retro game|بيكسل", "pixel"), ("look", r"half-?tone|نقاط الطباعة", "print"),
    ("look", r"film noir|\bnoir\b|نوار", "noir"), ("look", r"psychedel|acid trip|سايكيديل", "acid"), ("look", r"liquid (?:chrome|metal)|\bchrome\b|كروم", "chrome"), ("look", r"\blava\b|\bmagma\b|لافا", "lava"), ("look", r"cyber-?punk|سايبر ?بانك", "glow"), ("look", r"ultra-?violet|black ?light|فوق بنفسجي", "ultra"),
    ("look", r"engrav|bank-?note|نقش قديم", "engrave"), ("look", r"windows (?:95|98|xp)|desktop windows|شبابيك حاسوب", "windows"), ("look", r"broken mirror|mirror shards|مراية مكسّ?رة", "shards"), ("look", r"object tracking|tracking boxes|detection boxes|كاميرا تتبّ?ع", "track"), ("look", r"radioactive|toxic green|\btoxic\b", "toxic"),
    ("look", r"duo-?tone|لونين فقط", "duo"), ("look", r"pencil sketch|قلم رصاص", "sketch"), ("look", r"particles of light|light particles|جزيئات ضو", "dots"), ("look", r"soap bubbles|فقاقيع", "bubbles"), ("look", r"golden hour|عشيّة دافية", "warm")]
ASK = [(k, re.compile(r, re.I), i) for k, r, i in ASK]
SAY = {  # for the one who writes the scenes: what is seen
    "dust": "crumbles into dust and blows away", "melt": "melts like wax", "gone": "vanishes, the place stays empty", "burn": "the picture burns away like paper", "gold": "turns to gold", "ice": "freezes over", "stone": "turns into a marble statue", "neon": "a neon line runs round it",
    "holo": "becomes a hologram", "shatter": "the picture breaks like glass", "cubes": "is built out of cubes", "flame": "flames stand round it", "portal": "a ring of light opens behind it", "shock": "a shock wave goes out from it", "under": "everything is under water", "giant": "grows as big as a building",
    "tiny": "is as small as a toy", "fly": "lifts off the ground", "stop": "time stops, only the camera moves", "storm": "lightning and rain", "flashes": "camera flashes all around, it is a star", "ink": "the picture comes out of ink", "mist": "comes out of smoke", "halo": "rays of light behind it",
    "spin": "turns once like a thing for sale", "clones": "many copies of it stand there", "endless": "the picture is inside itself again and again", "fold": "the ground folds up like a page", "scan": "a laser scans it into points", "water": "it stands over still water", "day": "a whole day goes by in the light", "layers": "comes apart into paper layers", "trail": "leaves shadows of itself behind"}
FITS = {"ad": "gold halo portal shock flashes spin neon ice mist giant cubes stop holo shatter ink storm fly clones water", "story": "dust stop mist giant tiny fly clones gone melt day ink storm portal endless fold halo burn", "poem": "ink mist day dust water halo stop fly", "sport": "flame shock stop trail storm flashes gold neon giant clones shatter",
        "explain": "scan holo cubes layers tiny giant endless ink", "other": "dust gold mist stop portal neon ink giant tiny halo fly storm clones shatter day"}
SENSE = [(r"ice|cold|frozen|snow|iced", "ice"), (r"fire|burn|hot|flame|grill", "flame"), (r"smoke|steam|fog|smell|aroma|coffee", "mist"), (r"star|famous|celebrity|best", "flashes"), (r"gold|money|price|win|luxury|rich", "gold"), (r"night|neon|city lights", "neon"), (r"storm|rain|thunder", "storm"),
         (r"memory|forgotten|gone|lost|end of|dust|old", "dust"), (r"moment|wait|silence|second|stops?", "stop"), (r"sea|ocean|water|river|lake", "water"), (r"huge|big|power|strong", "giant"), (r"future|robot|machine|computer|phone", "holo"), (r"day|morning|years?|time", "day"), (r"book|letter|write|paper|ink", "ink"), (r"light|holy|dream|hope", "halo")]
MOVES = {  # opening | in between | the end
    "fast": ("crashin hero rapidin vertigo yoyo fisheye superin", "arcright robo double dutch orbit superin rush arcleft whip head", "rapidout superout aerial crashout pull"),
    "mid": ("vertigo superin hero eyes over arcleft", "robo arcleft double focus orbit left craneup arcright hand dutch", "superout aerial craneup vertigoout pull"),
    "slow": ("vertigo over focus arcleft superin", "arcleft focus jibup double left arcright hand slow craneup right", "aerial craneup pull vertigoout")}
CALM = ("over arcleft craneup focus", "arcleft left focus jibup arcright right craneup double", "aerial craneup pull")
INK = {"duotone": "duo", "halftone": "print", "mono": "noir"}                    # a film that is printed in one way stays printed that way
SHARE = {"news": 0, "docu": .8}


def asked(t) -> dict:
    out = {}
    for k, r, i in ASK:
        if k not in out and r.search(str(t)):
            out[k] = i
    if out.get("cam") == "bullet":
        out.setdefault("fx", "stop")
    return out


def of(d) -> dict:
    """the trick that one wish of the order names"""
    if d["k"] in ("text", "say", "music", "sound", "voice", "length", "shape", "avoid"):
        return {}
    r = asked(d["what"] + " " + d["q"])
    return {k: v for k, v in r.items() if k != "cam" or d["k"] in ("camera", "scene", "other", "style", "cut")}


def used(d, n=4) -> list:
    return [x for f in d.get("films", [])[-n:] for x in f.get("tricks", [])]


def table(d, w) -> list:
    if w["kind"] in ("news", "docu"):
        return []
    l, old, n = FITS.get(w["kind"], FITS["other"]).split(), used(d), int(d.get("n") or 0) + len(d.get("films", []))
    new = [x for x in l if x not in old] or l
    k = n * 5 % len(new)
    return (new[k:] + new[:k])[:9]


def told(d, w) -> str:
    l = table(d, w)
    return "" if not l else ("Something may happen to a photo that can't happen in life: \"trick\" is one word from this list, in at most 2 scenes with src photo, only where it IS the story of that moment; everywhere else it is empty: " + "; ".join(f"{x} = {SAY[x]}" for x in l) + ".\n")


def wishes(p, w, alike) -> None:
    """what the order names is put into its scene; what needs a photo gets one"""
    sc = p["scenes"]
    for s in sc:
        s["trick"] = {"fx": s["trick"]} if isinstance(s.get("trick"), str) and s["trick"] in FZ.FX and w["kind"] not in ("news", "docu") else {}
    first = True
    for d in w["details"]:
        a = of(d)
        if not a or w["kind"] == "news" and not (a := {k: v for k, v in a.items() if k == "cam"}):
            continue
        if first:                                                        # his own choice stands in place of ours
            first = False
            for s in sc:
                s["trick"] = {}
        i = [j for j, s in enumerate(sc) if d["id"] in s["does"] and s["see"]] or ([d["s"] - 1] if 0 < d["s"] <= len(sc) else [])
        if not i:
            t = set(re.findall(r"[a-z]{4,}", d["what"].lower()))
            i = [max(range(len(sc)), key=lambda j: (bool(sc[j]["see"]), len(t & set(re.findall(r"[a-z]{4,}", sc[j]["see"].lower()))), -j))]
        i = [j for j in range(len(sc)) if sc[j]["src"] != "page"] or i if "look" in a and not d["s"] else i[:1]
        for j in i:
            s = sc[j]
            s["trick"] = {**s["trick"], **a, "his": 1}
            if w["hard"]["hand"] != "draw" and s["src"] != "photo" and ("cam" in a or "fx" in a):
                s["src"], s["find"] = "photo", s.get("find") or next(iter(alike(s, w)), "")


def give(p, w, g, d, cut) -> list:
    """after the photos are there. cut(scene): does a thing stand out in its photo? -> the names of what this film uses"""
    sc = p["scenes"]
    ph = [i for i, s in enumerate(sc) if s["src"] == "photo" and s.get("file") is not None and hasattr(s["file"], "convert")]
    n, old, pace, take = len(sc), used(d), g.get("pace") or {"news": "slow", "docu": "slow", "poem": "slow", "ad": "fast", "sport": "fast"}.get(w["kind"], "mid"), int(p.get("take") or 0)
    pool = [x.split() for x in (CALM if w["kind"] in ("docu", "news") else MOVES[pace])]
    lens = any(x["k"] == "camera" and not of(x) for x in w["details"])
    share, most, names = SHARE.get(w["kind"], .55), 2 if n < 8 else 3, []
    fx = [i for i in ph if sc[i].get("trick", {}).get("fx")]
    for i in fx:                                                         # nobody stands out in this photo: nothing can happen to him
        t = sc[i]["trick"]
        if FZ.FX[t["fx"]]["need"] and not cut(sc[i]) or not t.get("his") and fx.index(i) >= most:
            t.pop("fx")
    if w["kind"] not in ("news", "docu") and g.get("open") and not any(sc[i]["trick"].get("fx") for i in ph):      # nothing happens in the whole film: one thing does, at the turn
        may = [x for x in FITS.get(w["kind"], FITS["other"]).split() if x not in old]
        for i in sorted(ph, key=lambda i: abs(i - (n - 2)) + .1 * (i == 0)):
            t = sc[i]["see"].lower()
            x = next((x for r, x in SENSE if x in may and re.search(rf"\b(?:{r})", t) and (cut(sc[i]) or not FZ.FX[x]["need"])), None)
            if x:
                sc[i]["trick"]["fx"] = x
                break
    want = [i for i in ph if any(k in sc[i]["trick"] for k in ("fx", "cam", "look"))]
    for i in sorted(ph, key=lambda i: (i != 0, i != n - 1, i % 2, i)):
        if i not in want and len(want) < round(share * len(ph)):
            want.append(i)
    for i in sorted(want):
        s, t = sc[i], sc[i]["trick"]
        c = t.get("cam")
        if not c:
            l = pool[0 if i == 0 else 2 if i == n - 1 else 1]
            if lens and s["cam"] not in ("push",):                       # the order speaks of the camera: what it says is kept
                l = [{"pull": "pull", "left": "left", "right": "right", "rise": "craneup", "drop": "cranedown", "follow": "left", "orbit": "orbit", "hold": "still"}.get(s["cam"], "push")]
            elif t.get("fx"):                                            # what happens must be seen: the camera keeps calm
                l = [x for x in ("arcleft", "superin", "arcright", "push", "craneup") if x not in names] or ["push"]
            l = [x for x in l if x not in names and x not in old] or [x for x in l if x not in names] or l
            c = l[(take * 3 + i) % len(l)]
        z = {"cam": c, "a": 1.0, "k": .6}
        if t.get("fx"):
            z["fx"] = t["fx"]
        look = t.get("look") or ("" if t.get("fx") else INK.get(p.get("medium"), ""))
        if look:
            z["look"] = look
        s["fz"] = z
        if s.get("lay"):                                                 # its word stands inside the picture as before
            s["lay"] = "real"
        names += [x for x in (c, z.get("fx")) if x]
    for s in sc:
        if s["src"] == "draw" and s.get("trick", {}).get("look"):        # a drawing can wear a look too
            s["fz"] = {"look": s["trick"]["look"], "k": .6}
    return names


def done(d, sc):
    """was the trick that a wish names carried out? None: it names none"""
    a = of(d)
    if not a:
        return None
    return all(any((s.get("fz") or {}).get(k) == v for s in sc) for k, v in a.items()), " ".join(a.values())
