"""📝 6.5 The exercises of the training ground (gym.py). Each one is an order over the small made-up project below, in two wordings: one to
practise, one for the exam (no lesson ever sees that one), and a rule in code that says if the answer is right: no AI marks itself."""
import re

ROOM = {
    "cursor": 4, "v": 90, "dur": 20, "made": [{"id": "mkabc1", "name": "سحر رابح"}], "ratio": "9:16", "silences": [], "skills": [], "memory": [], "focus": [], "done": [], "moves": [], "designs": [], "sel": None,
    "clips": [{"id": "c1", "type": "video", "start": 0, "len": 8, "look": "none", "zoom": "none", "trans": "none", "speed": 1, "vol": 1},
              {"id": "c2", "type": "image", "start": 8, "len": 4, "look": "none", "zoom": "none", "trans": "none", "speed": 1, "vol": 1},
              {"id": "c3", "type": "video", "start": 12, "len": 8, "look": "none", "zoom": "none", "trans": "none", "speed": 1, "vol": 1}],
    "audio": [{"id": "a1", "name": "موسيقى هادية", "start": 0, "len": 20, "vol": .55, "music": True}],
    "texts": [{"id": "t1", "t": 0, "d": 4, "text": "قهوة الحومة", "pos": "top", "size": 1, "style": "bold"}, {"id": "t2", "t": 12, "d": 4, "text": "مرحبا بيكم", "pos": "low", "size": 1, "style": "bold"}],
    "stickers": [{"id": "k1", "t": 1, "d": 2, "e": "🔥", "s": .2}], "effects": [{"id": "f1", "t": 0, "d": 20, "kind": "rain", "s": .6}], "photos": [], "motions": [],
    "seen": {"about": ["A man presents his coffee shop (warm, friendly)", "A picture of a cup of coffee", "The same man says goodbye at the door"],
             "shots": [{"t": 0, "see": "the man stands still and looks for something"}, {"t": 3, "see": "he talks to the camera"}, {"t": 5.2, "see": "the man laughs"}, {"t": 8, "see": "a cup of coffee, a door on the right"}, {"t": 12, "see": "the man at the door"}, {"t": 16, "see": "he waves goodbye"}],
             "said": [{"t": 3, "text": "أهلا بيكم في قهوة الحومة"}, {"t": 13, "text": "نستنّاو فيكم"}, {"t": 16, "text": "شكراً وبسلامة"}], "best": [5.2, 13], "weak": [{"a": 0, "b": 2.5, "why": "nothing happens"}]}}

SKILLS = {"cut": "القصّ والترتيب", "sound": "الصوت والموسيقى", "text": "الكتابة", "look": "التصويرة", "motion": "الموشن", "talk": "فهم الكلام"}


def of(r, op, /, **k):
    return [o for o in r["ops"] if o["op"] == op and all(o.get(a) == b for a, b in k.items())]


def only(r, *ops):
    return bool(r["ops"]) and all(o["op"] in ops for o in r["ops"])


def one(r, op, /, **k):
    """that edit, and nothing else"""
    l = of(r, op, **k)
    return l[0] if l and len(r["ops"]) == len(l) else {}


def cuts(r, a, b, slack=.4):
    l = of(r, "cut")
    return only(r, "cut") and len(l) == 1 and abs(l[0]["a"] - a) <= slack and abs(l[0]["b"] - b) <= slack


def tone(c, name):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(c or "")):
        return False
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return {"red": r > 140 and g < 110 and b < 110, "yellow": r > 170 and g > 130 and b < 130, "blue": b > 130 and r < 130}[name]


def gone(r, *ids):
    """exactly these were taken away"""
    all_of = {"stickers": "k1", "fx": "f1", "music": "a1"}
    return only(r, "drop", "remove") and {o.get("id") or all_of.get(o.get("what"), "?") for o in r["ops"]} == set(ids)


def words_of(r):
    return " ".join(str(v) for o in r["ops"] for v in (o.get("text"), o.get("sub"), *(o.get("items") or [])) if v)


def quiet(r):
    return not r["ops"] and not r.get("team") and not r.get("pick")


F1 = {"focus": [{"what": "text", "name": "قهوة الحومة", "ids": ["t1"], "added": True}], "done": ["اكتب قهوة الحومة => كتبت «قهوة الحومة»"]}
F2 = {"focus": [{"what": "text", "name": "مرحبا بيكم", "ids": ["t2"], "added": True}], "done": ["اكتب مرحبا بيكم => كتبت «مرحبا بيكم»"]}

# (name, skill, the order, the exam's wording, what is right (for the lesson), what was learned (for the person), the rule in code[, changes of the project])
DRILLS = [
    ("music_down", "sound", "الموسيقى عالية برشا على الكلام", "هبّطلي شوية في المزيكا راهي مغطّية عليّا", "one op: volume on the music's id (a1), clearly lower than now but not 0; the speech and all else stay as they are", "ينقّص الموسيقى برك", lambda r: 0 < one(r, "volume", id="a1").get("v", 0) < .5),
    ("music_off", "sound", "فكّني من الموسيقى", "ما نحبّش مزيكا جملة", "take the music away (remove music, or drop its id) and nothing else", "ينحّي الموسيقى ويخلّي الباقي", lambda r: gone(r, "a1")),
    ("speech_up", "sound", "صوتي ما يتسمعش", "علّي في حسّي في اللقطة الأولى", "the person's voice is the sound of the video clips: volume of the clip c1 (c3 may too) above 1; the music may go down, never up", "يعلّي صوتك موش الموسيقى", lambda r: only(r, "volume", "clean") and any(o["id"] == "c1" and o["v"] > 1 for o in of(r, "volume")) and not any(o["id"] == "a1" and o["v"] > .55 for o in of(r, "volume"))),
    ("mute_last", "sound", "سكّت الصوت متاع اللقطة الأخرانية برك", "اللقطة الأخرانية نحبّها بلا حسّ", "volume 0 on the last clip c3 only; the music stays", "يسكّت اللقطة اللي قلت عليها برك", lambda r: one(r, "volume", id="c3").get("v", 9) == 0),
    ("clap", "sound", "حطّ صوت تصفيق كي يقول شكراً", "كي يقول شكراً نحبّ نسمعو تصفيق", "find what=sound q=applause, at the second when «شكراً» is said in seen (16)", "يلقى وقتاش تقالت الكلمة ويحطّ الصوت غادي", lambda r: any(re.search("appla|clap", o["q"], re.I) and o["what"] == "sound" and 15 <= o["t"] <= 17.5 for o in of(r, "find")) and len(r["ops"]) == 1),
    ("kid", "sound", "ردّ صوتي كيما الصغار", "نحبّ حسّي يولّي حسّ طفل صغير", "one op: voice kind=kid", "يبدّل الصوت لصوت صغير", lambda r: bool(one(r, "voice", kind="kid"))),
    ("first_two", "cut", "نحّي أوّل زوز ثواني", "ابدا الفيديو من الثانية 2", "one cut from 0 to 2", "يقصّ الأوّل بالضبط", lambda r: cuts(r, 0, 2)),
    ("last_three", "cut", "قصّ آخر 3 ثواني", "الفيديو يوفى في الثانية 17", "one cut from 17 to 20 (dur is 20)", "يقصّ اللخر بالضبط", lambda r: cuts(r, 17, 20)),
    ("last_first", "cut", "حطّ اللقطة الأخرانية هي الأولى", "ابدا باللقطة اللي في الآخر", "one op: move clip c3 to index 0", "يبدّل ترتيب اللقطات", lambda r: one(r, "move", clip="c3").get("to", 9) == 0),
    ("no_picture", "cut", "نحّي التصويرة اللي في الوسط", "ما نحبّش التصويرة هاكي متاع الفنجان، فسّخها", "drop the picture clip c2 (or cut exactly 8 to 12)", "ينحّي التصويرة وحدها", lambda r: gone(r, "c2") or cuts(r, 8, 12, .1)),
    ("picture_long", "cut", "خلّي التصويرة تقعد 6 ثواني", "التصويرة قصيرة، زيدها زوز ثواني", "one op: length of the picture clip c2, d = 6 (it lasts 4 now)", "يطوّل التصويرة", lambda r: abs(one(r, "length", clip="c2").get("d", 0) - 6) < .6),
    ("slow", "cut", "رزّن اللقطة الأولى", "اللقطة الأولى تجري برشا، ثقّلها", "one op: speed of clip c1 below 1", "يرزّن اللقطة", lambda r: 0 < one(r, "speed", clip="c1").get("x", 0) < 1),
    ("fast", "cut", "زرّب اللقطة الأخرانية", "اللقطة الأخرانية رزينة، سرّعها", "one op: speed of clip c3 above 1", "يسرّع اللقطة", lambda r: one(r, "speed", clip="c3").get("x", 0) > 1),
    ("weak", "cut", "نحّي البداية اللي ما فيها شي", "الأوّل فارغ، ادخل طول للموضوع", "seen.weak says 0 to 2.5 is empty: one cut from 0 to 2.5 (up to 3, when he talks)", "يعرف وين الفيديو فارغ ويقصّو", lambda r: only(r, "cut") and len(r["ops"]) == 1 and r["ops"][0]["a"] < .3 and 2 <= r["ops"][0]["b"] <= 3.2),
    ("freeze", "cut", "وقّف التصويرة على ضحكتو", "كي يضحك خلّي الفيديو يجمد شوية", "freeze at the second when seen says that he laughs (5.2)", "يلقى الضحكة ويوقّف عليها", lambda r: 4.9 <= one(r, "freeze").get("t", 0) <= 6.5),
    ("square", "cut", "نحبّو مربّع", "باش نحطّو في أنستا مربّع", "one op: ratio 1:1", "يردّ الفيديو مربّع", lambda r: bool(one(r, "ratio", r="1:1"))),
    ("wide", "cut", "ردّو بالعرض متاع يوتيوب", "نحبّ نحطّو في يوتيوب بالعرض", "one op: ratio 16:9", "يردّ الفيديو بالعرض", lambda r: bool(one(r, "ratio", r="16:9"))),
    ("one_text", "text", "نحّي كلمة مرحبا", "ما عادش نحبّ نرا مرحبا بيكم", "drop only the text whose words were named (t2); the other text stays", "ينحّي الكتابة اللي سمّيتها برك", lambda r: gone(r, "t2")),
    ("retype", "text", "بدّل قهوة الحومة بقهوة سيدي بوسعيد", "اسم القهوة غالط، هي قهوة سيدي بوسعيد", "set on the text that is there (t1) with the new words; no second text is added", "يصلّح الكتابة وما يزيدش وحدة أخرى", lambda r: "بوسعيد" in one(r, "set", id="t1").get("text", "")),
    ("text_up", "text", "طلّع مرحبا بيكم لفوق", "مرحبا بيكم نحبّها الفوق موش اللوطة", "one op: set t2 with pos top", "يحرّك الكتابة لوين قلت", lambda r: one(r, "set", id="t2").get("pos") == "top" and "text" not in r["ops"][0]),
    ("text_big", "text", "كبّر اسم القهوة", "قهوة الحومة صغيرة، ما تتقراش", "one op: set t1 with a size above 1", "يكبّر الكتابة", lambda r: one(r, "set", id="t1").get("size", 0) > 1),
    ("text_red", "text", "ردّ الكتابة اللولة حمراء", "قهوة الحومة نحبّها بالأحمر", "one op: set t1 with color, a red like #e02828; only the first text", "يبدّل لون الكتابة", lambda r: tone(one(r, "set", id="t1").get("color"), "red")),
    ("text_long", "text", "خلّي مرحبا بيكم تقعد أكثر", "مرحبا بيكم تتنحّى فيسع", "one op: set t2 with a longer d (more than the 4 it has now)", "يطوّل وقت الكتابة", lambda r: one(r, "set", id="t2").get("d", 0) > 4),
    ("write_low", "text", "اكتب تحت بالأصفر: مفتوح كل يوم", "حطّلي اللوطة كتابة صفراء فيها مفتوح كل يوم", "one new text that says exactly «مفتوح كل يوم», pos low, a yellow color: the words that say where and how are not written", "يفرّق بين الكلام اللي يتكتب والتعليمات", lambda r: [o for o in of(r, "text") if o["text"].strip(" .") == "مفتوح كل يوم" and o["pos"] == "low" and tone(o.get("color"), "yellow")] != [] and len(r["ops"]) == 1),
    ("write_at", "text", "في الثانية 10 اكتب تخفيض 20%", "نحبّ تخفيض 20% تطلع كي يوصل للثانية 10", "one new text (or a motion title) «تخفيض 20%» that begins at 10", "يكتب في الثانية اللي قلت عليها", lambda r: only(r, "text", "motion") and len(r["ops"]) == 1 and "20" in words_of(r) and "تخفيض" in words_of(r) and "ثاني" not in words_of(r) and abs(r["ops"][0]["t"] - 10) < .6),
    ("captions", "text", "اكتب الكلام اللي نقولو", "نحبّ اللي ما يسمعش يقرا كلامي", "one op: captions (never text ops with guessed words)", "يكتب كلامك في وقتو", lambda r: bool(one(r, "captions"))),
    ("captions_fr", "text", "اكتب كلامي بالفرنساوي", "نحبّ ترجمة فرنسية تحت", "one op: captions with to = fr", "يكتب الترجمة", lambda r: one(r, "captions").get("to") == "fr"),
    ("no_rain", "look", "وقّف المطر", "صحات الدنيا، نحّي المطر", "take away the rain effect f1, nothing is added", "ينحّي المؤثّر برك", lambda r: gone(r, "f1")),
    ("less_rain", "look", "المطر قوي برشا", "خفّف المطر شوية", "one op: set f1 with a lower s (it is 0.6); it is not taken away", "يخفّف وما ينحّيش", lambda r: 0 < one(r, "set", id="f1").get("s", 0) < .6),
    ("bw_one", "look", "خلّي التصويرة أبيض وأكحل", "التصويرة برك نحبّها بلا ألوان", "one op: look bw on the picture clip c2 only", "يلوّن اللقطة اللي قلت عليها", lambda r: bool(one(r, "look", clip="c2", look="bw"))),
    ("warm", "look", "خلّي ألوان الفيديو الكل دافية", "ألوان سخونة في كل شي", "look warm on all", "يدفّي الألوان الكل", lambda r: only(r, "look") and all(o["look"] == "warm" for o in r["ops"]) and ("all" in {o["clip"] for o in r["ops"]} or len(r["ops"]) == 3)),
    ("soft", "look", "بين اللقطات حطّ انتقال ناعم", "كي تتبدّل اللقطة نحبّها تذوب في الأخرى", "trans kind fade (or blur) on the clips that begin after another one: c2 and c3", "يحطّ الانتقالات", lambda r: only(r, "trans") and {o["clip"] for o in r["ops"]} >= {"c2", "c3"} and all(o["kind"] in ("fade", "blur") for o in r["ops"])),
    ("laugh_near", "look", "وقت اللي الراجل يضحك قرّب عليه", "كي يضحك الكاميرا تجي للقدّام", "he laughs at 5.2 in clip c1 (seen): zoom in on c1, or fx pulse at 5.2", "يلقى اللحظة في الفيديو", lambda r: r["ops"] != [] and all((o["op"] == "zoom" and o["clip"] == "c1" and o["kind"] == "in") or (o["op"] == "track" and o.get("clip") == "c1") or (o["op"] == "fx" and 4.6 <= o["t"] <= 6) for o in r["ops"])),
    ("fire_heart", "look", "عوّض النار بقلب", "في بلاصة النار حطّ قلب", "drop the sticker k1 and add a heart sticker at its time (1)", "يبدّل الملصق", lambda r: (any(o.get("id") == "k1" for o in of(r, "drop")) or any(o["what"] == "stickers" for o in of(r, "remove"))) and any("❤" in o["e"] or o["e"] in "🧡💛💚💙💜💖💗💕🖤🤍" for o in of(r, "sticker")) and len(r["ops"]) == 2),
    ("blur_back", "look", "ضبّب اللي ورايا", "ما نحبّش الناس ترا الخلفية متاعي، غطّيها", "bg kind blur (on all, or on the video clips)", "يضبّب الخلفية", lambda r: only(r, "bg") and all(o["kind"] == "blur" for o in r["ops"])),
    ("count", "motion", "عدّاد من 0 لـ 500 زبون", "نحبّ رقم يطلع حتى يوصل 500 زبون", "motion kind count, from 0 to 500, with «زبون»", "يعمل عدّاد", lambda r: len(r["ops"]) == 1 and one(r, "motion", kind="count").get("to") == 500 and "زبون" in words_of(r) + str(r["ops"][0].get("unit"))),
    ("list", "motion", "نقاط: سخونة، بنينة، رخيصة", "ثلاثة نقاط يطلعو وحدة بوحدة: سخونة، بنينة، رخيصة", "motion kind list with exactly these three items", "يعمل نقاط وحدة بوحدة", lambda r: len(r["ops"]) == 1 and len(one(r, "motion", kind="list").get("items") or []) == 3),
    ("lower", "motion", "اكتبلي اسمي والخدمة: سامي، حلّاق", "حطّ بطاقة الاسم: سامي، حلّاق", "motion kind lower, text «سامي», sub «حلّاق»", "يعمل بطاقة الاسم", lambda r: len(r["ops"]) == 1 and "سامي" in one(r, "motion", kind="lower").get("text", "") and "حل" in one(r, "motion", kind="lower").get("sub", "")),
    ("title", "motion", "عنوان كبير يتحرّك: رمضان كريم", "نحبّ رمضان كريم تدخل بحركة كبيرة في الوسط", "motion kind title with «رمضان كريم»", "يعمل عنوان يتحرّك", lambda r: len(r["ops"]) == 1 and "رمضان كريم" in one(r, "motion").get("text", "") and r["ops"][0]["kind"] in ("title", "intro")),
    ("ring", "motion", "80% من الناس راضين، ورّيها في دورة", "دورة تتعبّى حتى 80%", "motion kind ring, to = 80", "يعمل دورة تتعبّى", lambda r: len(r["ops"]) == 1 and one(r, "motion", kind="ring").get("to") == 80),
    ("arrow", "motion", "ورّي الباب بسهم كي تبان التصويرة", "سهم على الباب اللي في التصويرة", "motion kind arrow while the picture is there (8 to 12), x to the right (the door is on the right)", "يورّي الحاجة بسهم", lambda r: len(r["ops"]) == 1 and one(r, "motion", kind="arrow").get("x", 0) > .55 and 7.9 <= r["ops"][0]["t"] < 12),
    ("bigger_it", "talk", "كبّرها شوية", "مازالت صغيرة، زيدها", "the talk is about the text t1 (focus): set t1 with a size above 1, no new text", "يعرف على شنوّة تحكي", lambda r: one(r, "set", id="t1").get("size", 0) > 1, F1),
    ("blue_it", "talk", "ردّها زرقاء", "لا، نحبّها بالأزرق", "the talk is about the text t2 (focus): set t2 with a blue color", "يكمّل الحديث وما يعاودش من الأوّل", lambda r: tone(one(r, "set", id="t2").get("color"), "blue"), F2),
    ("two", "talk", "نقّص الموسيقى وحطّ الكتابة اللولة في الوسط", "هبّط المزيكا، وقهوة الحومة حطّها في الوسط", "two ops: volume of a1 lower, and set t1 with pos mid", "يعمل زوز حوايج في مرّة", lambda r: len(r["ops"]) == 2 and any(o["id"] == "a1" and o["v"] < .55 for o in of(r, "volume")) and bool(of(r, "set", id="t1", pos="mid"))),
    ("three", "talk", "نحّي النار، نحّي المطر، وزيد ثلج", "عوّض المطر بالثلج، وما عادش نحبّ النار", "drop k1, drop f1 (the rain) and add fx snow for the whole video", "يعمل ثلاثة حوايج وما ينسى حتى وحدة", lambda r: bool(of(r, "fx", kind="snow")) and {o.get("id") or {"stickers": "k1", "fx": "f1"}.get(o.get("what")) for o in of(r, "drop") + of(r, "remove")} == {"k1", "f1"}),
    ("not_that", "talk", "ما تنحّيش الكتابة، نحّي الملصق برك", "الكتابة خلّيها، الملصق لا", "drop only the sticker k1; the texts are named to stay", "يفهم «خلّي» و«ما تنحّيش»", lambda r: gone(r, "k1")),
    ("how_long", "talk", "قدّاش طول الفيديو؟", "الفيديو فيه قدّاش من ثانية؟", "a question: no ops, and say tells that it is 20 seconds", "يجاوب على السؤال وما يبدّل شي", lambda r: quiet(r) and ("20" in r["say"] or "عشرين" in r["say"])),
    ("what_seen", "talk", "شنوّة فمّا في الفيديو؟", "على شنوّة يحكي الفيديو متاعي؟", "a question: no ops, and say tells what seen says: a man and his coffee shop", "يحكيلك على الفيديو متاعك", lambda r: quiet(r) and not r.get("look") and bool(re.search("قهو", r["say"]))),
    ("wish", "talk", "خلّي البداية تشدّ", "أوّل ثواني يملّو، صلّحهم", "a wish about the beginning: decide and do it with 2 to 8 ops that touch the first seconds (cut the empty start 0 to 2.5, come closer, a sound or a title), or give it to the team", "يقرّر وحدو كي تحبّ نتيجة", lambda r: len(r.get("team") or []) > 1 or (len(r["ops"]) >= 2 and any(o["op"] == "cut" and o["a"] < .5 for o in r["ops"]))),
    ("advert", "talk", "اعمل منّو إشهار يخدم", "نحبّو إشهار كيما متاع التلفزة", "a wish about the whole video: the work goes to the team, with one clear task for each one who is needed", "يقسّم الخدمة على الفريق", lambda r: len(r.get("team") or []) > 1 or len(r["ops"]) >= 5),
    ("cannot", "talk", "ابعثو لصاحبي في الواتساب", "نزّلو وحدك في فايسبوك", "nothing can be posted for them from here: no ops, but never a bare no: say that the finished video is made now (\"act\":\"export\") and that one tap then shares it from the phone", "ما يقولش «لا» برك: يلقى أقرب حلّ", lambda r: quiet(r) and len(r["say"]) > 8),
    ("invent", "talk", "اخترعلي مؤثر كيف عاصفة الرمل", "نحبّ مؤثر جديد يشبه لألعاب الڨيمينڨ، موش من الحاضرين", "op invent with what fx, and in text how it should look, in the person's words", "يخترع حاجة ما هيش موجودة", lambda r: len(r["ops"]) == 1 and one(r, "invent", what="fx").get("text", "") != ""),
    ("mine", "talk", "حطّلي سحر رابح على الفيديو الكل", "زيد المؤثر متاعي سحر رابح من الأول للآخر", "add fx with the kind mkabc1: it is in made, the person's own", "يستعمل اختراعاتك", lambda r: one(r, "fx", kind="mkabc1").get("d", 0) > 15),
    ("remember", "talk", "من توّا الكتابة ديما صفراء", "ما عادش تحطّلي موسيقى في حتى فيديو", "a lasting wish: put it in remember, in the person's words", "يتفكّر اللي تحبّو ديما", lambda r: bool(r.get("remember"))),
]
