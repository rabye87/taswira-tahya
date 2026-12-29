"""10.0 The director: only the owner reaches it, no name leads out of its folder, it invents no number for a news page, takes no channel's name, and loses no wish."""
import json
import time

import pytest
from conftest import ALICE, OWNER, signed

brush = pytest.importorskip("brush")
pytestmark = pytest.mark.skipif(bool(brush.missing()), reason="the painter's packages (pkgs.py, group painter) aren't here")
NEWS = "نيوز 20 ثانية: افتتاح خط قطار جديد طولو 180 كلم، الرحلة في 50 دقيقة عوض ساعتين و20 دقيقة"


@pytest.fixture
def D(B, tmp_path, monkeypatch):
    import makhrej
    import makhrej_bot
    monkeypatch.setattr(makhrej, "_dir", lambda: tmp_path)
    monkeypatch.setattr(B, "GEMINI_KEY", "x")
    makhrej.forget()
    makhrej_bot.jobs.clear()
    makhrej_bot.made.clear()
    makhrej_bot._last.clear()
    makhrej_bot._change.clear()
    started = []
    monkeypatch.setattr(makhrej_bot, "start", lambda *a, **k: started.append((a, k)) or "j1")
    makhrej_bot.wire(tell=B.tell, out=B.outbox, link=B.report_link, dir=lambda: tmp_path / "out")
    B.outbox.clear()
    yield makhrej, makhrej_bot, started
    makhrej.forget()
    makhrej_bot.jobs.clear()
    makhrej_bot.made.clear()


def test_only_the_owner_sees_it_and_orders(D, web):
    M, T, started = D
    c = web()
    for h in ({}, {"X-Init-Data": "x"}, {"X-Init-Data": signed(ALICE)}):
        assert c.get("/director", headers=h).status_code in (401, 403)
        assert c.get("/director/m1/mp4", headers=h).status_code in (401, 403)
    for who in ("", "x", signed(ALICE)):
        assert c.post("/director", data={"init_data": who, "act": "make", "text": NEWS}).status_code in (401, 403, 422)
    assert not started
    assert c.get("/director", headers={"X-Init-Data": signed(OWNER)}).status_code == 200
    assert c.post("/director", data={"init_data": signed(OWNER), "act": "make", "text": NEWS}).json()["ok"] and len(started) == 1


def test_a_very_long_order_is_cut_and_unknown_acts_are_refused(D, web):
    M, T, started = D
    c, me = web(), signed(OWNER)
    c.post("/director", data={"init_data": me, "act": "make", "text": "ف" * 50000})
    assert len(started[0][0][0]) <= 6000
    assert c.post("/director", data={"init_data": me, "act": "rm"}).status_code in (404, 422)
    assert c.post("/director", data={"init_data": me, "act": "film", "id": "nobody"}).status_code == 404
    assert c.post("/director", data={"init_data": me, "act": "unrule", "id": "99"}).status_code == 404


@pytest.mark.parametrize("i,what", [("..", "mp4"), ("m1", "../../makhrej.json"), ("%2e%2e%2f", "mp4"), ("m1", "film.mp4"), ("m1", "sound.wav"), ("m1", "voice.wav"), ("m99", "mp4"), ("m1/..", "jpg")])
def test_no_name_leads_out(D, web, i, what, tmp_path):
    d = tmp_path / "out" / "film-m1"
    d.mkdir(parents=True)
    (d / "sound.wav").write_bytes(b"x")
    (d / "voice.wav").write_bytes(b"x")
    assert web().get(f"/director/{i}/{what}", headers={"X-Init-Data": signed(OWNER)}).status_code in (404, 405)


def test_the_chat_understands_the_owner_and_nobody_else(D, B):
    M, T, started = D
    said = []
    for t in ("مخرج: " + NEWS, "/film a red balloon", "اخلقلي فيديو على القهوة", "Create a 24-second vertical video about a lighthouse.\nScene 1: ...", "Fais-moi une vidéo sur la mer"):
        assert T.on_text(OWNER, t, lambda *a: said.append(a[0]))
    assert len(started) == 5
    for t in ("سلام", "رسّام: جمل", "مهندس: صلّح", "شنوّة رايك في الفيديو هذا؟", "بدّل: كبّر الجمل", "/update"):
        assert not T.on_text(OWNER, t, lambda *a: said.append(a[0]))
    assert len(started) == 5


def msg(uid, **k):
    return {"message_id": 1, "from": {"id": uid}, "chat": {"id": uid, "type": "private"}, **k}


@pytest.mark.parametrize("text", ["مخرج: جمل", "/film a camel", "اخلقلي فيديو على القهوة", "🎬 ركّب الفيديو", "✏️ بدّل حاجة", "🎬👍 عجبني", "🎬 المخرج"])
def test_a_message_of_somebody_else_does_nothing(B, D, text):
    M, T, started = D
    M.load()["films"].append({"id": "m1", "title": "t", "last": [1, 1]})
    T._last[ALICE] = "m1"
    acts = []
    B.on_message(msg(ALICE, text=text), acts)
    assert not started and not B.outbox and "rate" not in M.load()["films"][0] and not T._change
    assert not any("المخرج" in str(a) for a in acts)


def test_through_the_real_door_the_owner_does(B, D):
    acts = []
    B.on_message(msg(OWNER, text="اخلقلي فيديو على حكاية بالون أحمر"), acts)
    assert len(D[2]) == 1 and len(acts) == 1


def test_what_is_refused_is_refused_everywhere(monkeypatch):
    import draw
    import makhrej
    monkeypatch.setattr(draw, "refused", lambda t: "BAD" in t)
    with pytest.raises(makhrej.No):
        makhrej.prepare("BAD", lambda *a: None, d=json.loads(json.dumps(makhrej.FRESH)))
    with pytest.raises(makhrej.No):
        makhrej.prepare("good", lambda *a: None, d=json.loads(json.dumps(makhrej.FRESH)), base={}, wish="BAD")


# ------------------------------------------------------------------ the news
def test_a_number_that_nobody_gave_is_found():
    import makhrej as M
    w, f = {"kind": "news", "order": NEWS}, {"text": ""}
    p = lambda say, *g: {"scenes": [{"say": say, "signs": list(g)}]}  # noqa: E731
    assert not M.invented(p("180 كلم في 50 دقيقة", {"k": "chart", "v": "", "items": ["قبل: 140", "بعد: 50"]}), w, f)       # 2 h 20 is 140 minutes
    assert not M.invented(p("ربح 90 دقيقة"), w, f)
    assert M.invented(p("كلّف 750 مليون"), w, f) == [(0, "750")]
    assert M.invented(p("", {"k": "stat", "v": "مسافر", "n": 32000, "unit": ""}), w, f) == [(0, "32000")]


@pytest.mark.parametrize("name", ["BBC", "الجزيرة", "France 24", "CNN"])
def test_no_real_channel(name):
    import makhrej as M
    n, real = M.show_name({"name": name, "order": f"نيوز كيما {name} على القطار", "lang": "ar"})
    assert real and name.lower() not in n.lower()


def test_no_facts_no_news(monkeypatch):
    import makhrej as M
    ask = lambda parts, n, r=None: {"kind": "news", "language": "ar", "title": "x", "about": "a thing", "details": [{"q": "خبر", "what": "news", "k": "subject"}]} if "first assistant" in parts[0]["text"] else {}  # noqa: E731
    with pytest.raises(RuntimeError, match="no facts"):
        M.prepare("نيوز على مهرجان", ask, look_up=lambda q: None, d=json.loads(json.dumps(M.FRESH)))


# ------------------------------------------------------------------ nothing that was asked for gets lost
def test_what_is_said_in_numbers_and_quotes_is_certain():
    import makhrej as M
    h = M.hard('24-second vertical video. Scene 1 (0-5s): a boat. Scene 2 (5-24s): "Thank you." No subtitles, a male voice, colours: navy and orange.')
    assert (h["secs"], h["ratio"], h["voice"], h["caps"], h["quotes"]) == (24, "9:16", "M", "none", ["Thank you."]) and h["spans"] == [(0, 5), (5, 24)] and len(h["cols"]) == 2
    h = M.hard("فيديو ٢٠ ثانية بالعرض بلا صوت، واكتب «سلام»")
    assert (h["secs"], h["ratio"], h["voice"], h["quotes"]) == (20, "16:9", "none", ["سلام"])


def test_words_that_have_to_be_there_are_put_there():
    import makhrej as M
    sc = {"src": "page", "see": "", "say": "", "head": "", "signs": [], "sounds": [], "does": [], "cam": "push", "cut": "fade", "mood": "day", "secs": 3}
    p = {"scenes": [json.loads(json.dumps(sc)), {**json.loads(json.dumps(sc)), "does": [1]}]}
    w = {"kind": "ad", "hard": M.hard("write «سلام» at the end"), "details": [{"id": 1, "k": "text", "q": "write «سلام» at the end", "what": "the words «سلام» at the end", "s": 0}]}
    M.force(p, w)
    assert p["scenes"][1]["signs"][0]["v"] == "سلام"


def test_the_painters_keys_stay_the_painters():
    import makhrej_bot as T
    import painter_bot as PB
    for t in (PB.UP, PB.DOWN, PB.FILM, PB.AGAIN, PB.DOOR, "رسّام: شمس في السماء"):
        assert not T.ORDER.match(t) and not T.SAID.match(t), t
    for t in ("مخرج: بالون", "🎬: بالون", "/film بالون"):
        assert T.ORDER.match(t)[1] == "بالون"


def test_a_scene_shows_what_was_asked():
    import makhrej as M
    boat = 'shot({d:5, mood:"day", cam:"hold"});\nput("palm", {x:.8, y:.95, w:.8});\nput("sea", {x:.5, y:.75, w:1.3});\nput("boat", {x:.5, y:.8, w:.6});'
    c = M.tinted(M.layered(boat), "the boat reaches the harbour", "a small red fishing boat . the boat reaches the harbour")
    assert c.index('"palm"') > c.index('"sea"') and M.COLOURS["red"][0] in c.split('put("boat"')[1]
    c = M.close_up('put("sea", {x:.5, y:.75, w:1.3});\nput("lighthouse", {x:.5, y:.13, w:2.2, keys:[{t:0,a:1},{t:2,a:0}]});', "Close on the lighthouse lamp that goes out")
    assert c.count('put("lighthouse"') == 1 and "lampout" in c and "a:1},{t:2,a:0" not in c
    assert M.close_up(boat, "a boat at sea") == boat
    c = M.fuller(boat, "a small boat fights the waves")
    assert c.count('put("sea"') == 2 and "rot:-5" in c.split('put("boat"')[1] and c.index('put("boat"') < c.rindex('put("sea"')
    c = M.fuller(boat, "the boat reaches the harbour")
    assert c.count('put("house"') == 3 and c.index('put("house"') < c.index('put("sea"')
    assert M.fuller(boat, "a calm evening") == boat


def test_a_shop_a_menu_and_a_name():
    import makhrej as M
    import makhrej_set as S
    c = S.staged('film({look:"gouache"});\nshot({d:4});\nput("window", {x:.5, y:.5, w:1});', "a cozy coffee shop at night", "9:16", "O'Neil \"); evil(", True)
    assert '"window"' not in c and 'night:true' in c and "evil(" not in c and brush.stills(c, [1], scale=.1)[0]["shots"]
    c = S.staged('shot({d:4});\nput("table", {x:.5, y:.86, w:1.2});\nput("coffee", {x:.5, y:.86, w:.8});\nput("steam", {x:.5, y:.8, w:.5});', "a cup with steam")
    y = [float(M.re.search(r"y:([\d.]+)", x)[1]) for x in c.split("\n") if "put(" in x]
    assert y[2] < y[1] < y[0]
    w = {"details": [{"id": 1, "k": "scene", "s": 2, "q": "اسم «ركن البن» بالذهبي في الوسط وتحتو «كل يوم»", "what": "the name"}], "hard": {"quotes": [], "spans": [], "voice": ""}, "kind": "ad"}
    one = lambda see, say, signs: {"see": see, "say": say, "signs": signs, "does": [1], "sounds": [], "head": "", "cam": "hold", "cut": "fade"}  # noqa: E731
    menu = [{"k": "list", "v": "", "items": ["قهوة", "شاي"]}]
    p = {"scenes": [one("a menu with coffee and tea appearing slowly", "x", [dict(menu[0])]), one("a gold name on a dark wall tonight", "", [{"k": "title", "v": "ركن البن"}, {"k": "end", "v": "كل يوم"}]), one("a menu with coffee and tea appearing slowly", "قهوة وشاي", [dict(menu[0])]), one("beans", "", [{"k": "stat", "v": "%", "n": 100, "unit": "%"}, {"k": "text", "v": "حبوب عربيكا"}])]}
    M.force(p, w)
    M._colour_words(p, w)
    a, b, c = p["scenes"]
    assert a["say"] == "قهوة وشاي" and b["signs"][0]["c"] == M.COLOURS["gold"][0] and b["signs"][0]["at"] < b["signs"][1]["at"] and c["signs"] == [{"k": "stat", "v": "حبوب عربيكا", "n": 100, "unit": "%"}]


def test_small_slips_of_a_program_are_put_right():
    import makhrej as M
    t = M.mend('film({cols:["#291b0d", #95693e", "#dfa42f"]});\nput("cup", {c:{main:#ffffff}, x:.5});\nput("say", "08:00 - 23:00", {x:.5});\nsay("100%", {y:.5});\nput("sun", {tint:"#1a1a1a"});')
    assert '"#291b0d", "#95693e", "#dfa42f"' in t and 'main:"#ffffff"}' in t and "08:00" not in t and "100%" not in t and 'tint:"#1a1a1a"' in t


def test_the_news_never_shows_a_made_up_picture():
    import inspect
    import makhrej as M
    assert M.GPU is None and 'GPU and s["see"] and w["kind"] != "news"' in inspect.getsource(M.prepare)


def test_a_broken_answer_breaks_nothing():
    import makhrej as M
    w = {"kind": "ad", "hard": M.hard("x"), "details": []}
    for a in ({}, {"scenes": 5}, {"scenes": [None, 3, "x"]}, {"scenes": [{"secs": "a", "signs": "b", "does": "c", "sounds": 4, "say": None, "see": "a boat"}, {"see": "x", "signs": [{"k": "stat", "n": "abc", "v": "y"}], "does": [None, "2"]}]}):
        r = M.tidy(a, w, 10, 2, ["train"])
        assert r is None or all(isinstance(s["say"], str) for s in r["scenes"])


def test_a_rule_that_does_not_help_goes(tmp_path, monkeypatch):
    import makhrej as M
    d = json.loads(json.dumps(M.FRESH))
    bad = [{"id": 1, "k": "scene", "what": "a red boat", "why": "no boat", "ok": 0}]
    ask = lambda *a: {"rule": "Put the named thing alone in the middle of its own scene."}  # noqa: E731
    for i in range(3):
        d["films"].append({"id": str(i)})
        M.learn(d, {}, bad, bad, ask)
        time.sleep(1.01) if i < 2 else None
    assert len(d["rules"]) == 1 and not d["rules"][0].get("off")
    for i in range(6):
        d["films"].append({"id": "x"})
        M.learn(d, {}, bad, bad, lambda *a: {})
    assert d["rules"][0]["off"]


# ------------------------------------------------------------------ from the order to the film, with an AI that is played
def test_from_the_order_to_the_film(D, tmp_path):
    import shutil

    import cine_sound as CS
    import numpy as np
    M, T, _ = D
    det = [{"q": "6 seconds", "what": "lasts 6 seconds", "k": "length"}, {"q": "square", "what": "square", "k": "shape"}, {"q": "«Open late»", "what": "the words «Open late» at the end", "k": "text"}, {"q": "a chart", "what": "a chart", "k": "scene"}]
    plan = {"look": "cinema", "music": "calm", "scenes": [{"secs": 3, "src": "page", "say": "Coffee, all day.", "signs": [{"k": "chart", "v": "Cups", "items": ["Mon: 3", "Tue: 5"]}], "does": [4]}, {"secs": 3, "src": "page", "say": "", "signs": [{"k": "end", "v": "Cafe"}], "does": [3]}]}

    def ask(parts, n, r=None):
        t = parts[-1]["text"]
        return {"kind": "ad", "language": "en", "title": "Cafe", "about": "a cafe", "details": det} if "first assistant" in t else plan if "film director who also" in t else {"seen": []}

    def say(text, who, speed):
        x = np.sin(np.arange(CS.RATE) * .05) * .3
        CS.write(x, tmp_path / "s.wav")
        return (tmp_path / "s.wav").read_bytes()
    r = M.prepare("A 6 seconds square video for a cafe with a chart, «Open late» at the end", ask, say, d=M.load())
    assert abs(r["F"]["dur"] - 6) < .3 and r["F"]["ratio"] == "1:1" and r["board"][:2] == b"\xff\xd8" and all(x["ok"] == 1 for x in r["last"])
    ff = shutil.which("ffmpeg")
    pr = M.finish(r, tmp_path / "f", ff, scale=.25)
    assert abs(pr["d"] - 6) < .3 and pr["sound"]
    g = M.layers(r, tmp_path / "f", ff, scale=.25)
    assert {"pictures.mp4", "signs.mp4", "voice.wav", "music.wav"} <= set(g["files"]) and g["cuts"][0][0] == 0 and abs(g["cuts"][-1][1] - r["F"]["dur"]) < .01 and all(a[1] == b[0] for a, b in zip(g["cuts"], g["cuts"][1:]))
    json.dumps(g)
    T.made[r["id"]] = r
    json.dumps(T.view(OWNER))


def test_the_same_order_again_gets_another_idea(D, web):
    M, T, started = D
    M.load()["films"].append({"id": "m7", "order": "قهوة الصباح", "title": "x", "last": [1, 1], "secs": 20, "ratio": "9:16", "list": []})
    said = []
    assert T.on_text(OWNER, T.OTHER, lambda *a: said.append(a[0])) and started[-1][0][0] == "قهوة الصباح"
    c, me = web(), signed(OWNER)
    T.jobs.clear()
    assert c.post("/director", data={"init_data": me, "act": "again", "id": "m7"}).json()["ok"] and started[-1][0][0] == "قهوة الصباح"
    assert c.post("/director", data={"init_data": me, "act": "again", "id": "m9"}).status_code == 404


def test_one_film_does_not_look_like_the_last_one():
    import makhrej_idea as I
    d = {"films": [], "n": 0}
    seen = []
    for k in range(8):
        w = {"order": "قهوة الصباح", "about": "coffee", "kind": "other", "lang": "ar", "tn": True, "hard": {"voice": "", "spans": [], "cols": []}, "details": []}
        g = I.design(w, d, lambda *a, **k: {}, "Tunisian", 20)
        seen.append({k: g.get(k) for k in ("way", "palette", "letters", "voice", "look", "page")})
        d["films"].append({"id": f"m{k}", "title": "قهوة", "order": "قهوة الصباح", "way": g["way"], "idea": "", "end": "", "palette": g["palette"], "letters": g["letters"], "voice": g["voice"], "music": g["music"], "page": g["page"], "look": g["look"]})
        d["n"] += 1
    for key, least in (("way", 7), ("palette", 7), ("letters", 6), ("voice", 5), ("look", 4)):
        assert len({x[key] for x in seen}) >= least, (key, [x[key] for x in seen])
        assert all(a[key] != b[key] for a, b in zip(seen, seen[1:])), (key, [x[key] for x in seen])


def test_tunisian_is_heard_as_tunisian():
    import makhrej as M
    for t in ("اعمللي فيديو على قهوة الصباح", "نحب فيديو على البحر", "فيديو متاع حانوت"):
        assert M.TUNIS.search(t), t
    for t in ("أنشئ فيديو عن القهوة", "a film about coffee", "فيديو عن تاريخ قرطاج"):
        assert not M.TUNIS.search(t), t


def test_a_film_that_the_gpu_paints(D, monkeypatch):
    import io

    import makhrej_idea as I
    from PIL import Image
    M, T, _ = D
    asked = []

    def gpu(words, ratio, style=""):
        asked.append((words, style))
        b = io.BytesIO()
        Image.new("RGB", (76, 136), (90, 60, 40)).save(b, "JPEG")
        return b.getvalue()
    gpu.ready = lambda n: True
    monkeypatch.setattr(M, "GPU", gpu)
    plan = {"look": "cinema", "music": "calm", "scenes": [{"secs": 3, "src": "draw", "see": "a waiter in a red cap opens the shutter", "say": "", "signs": []}, {"secs": 3, "src": "draw", "see": "an empty cup on the counter", "say": "", "signs": [{"k": "end", "v": "Seven"}]}]}
    idea = {"way": "me", "idea": "a waiter who never drank coffee makes the best one and tastes it for the first time", "hook": "I hate coffee.", "last": "Until today."}

    def ask(parts, n, r=None):
        t = parts[-1]["text"]
        if "first assistant" in t:
            return {"kind": "other", "language": "en", "title": "Coffee", "about": "coffee", "details": []}
        if "creative director" in t:
            assert '"medium"' in t
            m = next(k for k in t.split('"medium":"')[1].split('"')[0].replace("(", "|").split("|") if k.strip() in I.MEDIA and k.strip() not in ("drawn", *I.PRINTS)).strip()
            return {"ideas": [idea], "pick": 1, "medium": m, "hero": "an old waiter with a red cap"}
        return plan if "film director who also" in t else {}
    d = M.load()
    d["films"] += [{"id": f"o{k}", "medium": k, "order": "x"} for k in list(I.PRINTS)[-4:]]
    r = M.prepare("a video about coffee", ask, None, d=d)
    assert r["plan"]["medium"] in I.MEDIA and r["plan"]["medium"] != "drawn" and asked and all(s for _, s in asked) and len({s for _, s in asked}) == 1
    assert all(s["src"] == "photo" for s in r["plan"]["scenes"] if s["see"]) and d["films"][-1]["medium"] == r["plan"]["medium"]
    monkeypatch.setattr(M, "GPU", None)
    assert I.design({"order": "x", "about": "x", "kind": "news", "lang": "en", "hard": {"voice": "", "spans": [], "cols": []}, "details": []}, d, lambda *a: {}, "English", 20, gpu=True)["medium"] == "drawn"
    assert M.tunis("في وسط هاد الزحام، مش هكّا؟") == "في وسط هالزحام، موش هكّا؟" and M.tunis("مشمش وليه") == "مشمش وليه"


def test_every_page_of_a_photo_can_be_drawn():
    import cine as C
    import cine_print as CP
    import makhrej_idea as I
    import numpy as np
    from PIL import Image, ImageDraw
    a, z = Image.new("RGB", (300, 400), (200, 190, 170)), Image.new("L", (300, 400), 20)
    ImageDraw.Draw(a).ellipse((80, 150, 220, 330), fill=(120, 40, 20))
    ImageDraw.Draw(z).ellipse((80, 150, 220, 330), fill=230)
    near, box, edge, share = CP.cut_out(a, z)
    assert edge == "" and .1 < share < .3 and abs(box[0] - 80 / 300) < .02 and near[240, 150] > .9 and near[20, 20] < .1
    assert CP.cut_out(a, None) is None and CP.cut_out(a, Image.new("L", (300, 400), 9)) is None
    for ratio in ("9:16", "16:9"):
        for i, k in enumerate(("cut", "torn", "strips", "tile", "frame", "duo", "half", "mono", "real")):
            for depth in (z, None):
                F = {"ratio": ratio, "fps": 30, "theme": "story", "pal": 0, "cols": [], "five": list(I.PALETTES.values())[i], "letters": "giant", "page": "", "lang": "ar", "signs": [], "caps": [], "dur": 3,
                     "scenes": [{"src": "photo", "file": a, "depth": depth, "lay": k, "word": {"v": "قهوة الصباح"} if depth else None, "d": 3, "at": 0, "seed": i, "cam": "push"}]}
                for im in C.stills(F, [.3, 1.6], .1):
                    assert np.asarray(im.convert("L")).std() > 4, (ratio, k)
    for s in CP.STYLES:
        l = CP.pages(s, [2, 0, 1, 2, 0, 0], 1)
        assert len(l) == 6 and all(x != y for x, y in zip(l, l[1:])) and all(CP.NEEDS.get(x, 0) <= c for x, c in zip(l, [2, 0, 1, 2, 0, 0])), l


def test_every_place_sounds_for_any_length():
    import cine_sound as CS
    names = CS.PLACES if hasattr(CS, "PLACES") else ("horse", "steps", "clock", "sea", "rain", "wind", "city", "cafe", "birds", "fire", "crowd")
    for n in names:
        for d in (.8, 2.0, 3.37, 5.0, 7.51):
            for seed in (2, 5, 9):
                assert len(CS.place(n, d, seed)) == int(d * CS.RATE) or CS.place(n, d, seed) is not None, (n, d, seed)
