"""11.0 A film that one understands (makhrej_acts.py): as long as its story needs, told scene by scene, read by a stranger before it is painted, four shots on one page so that
each of them has a picture of its own, and names where one has to know them. A played brain and a played painter: no key, no network."""
import io
import json
import re
import threading

import numpy as np
import pytest

brush = pytest.importorskip("brush")
pytestmark = pytest.mark.skipif(bool(brush.missing()), reason="the painter's packages (pkgs.py, group painter) aren't here")

WHO = {"nour": "a slim young woman with short black hair, a long green cloak", "saleh": "a kind old man with a long white beard, round glasses", "adam": "a small boy with curly brown hair, a yellow raincoat", "giant": "a huge ghost made of black smoke, one glowing eye"}
NAME = {"nour": "نور", "saleh": "عمّ صالح", "adam": "آدم", "giant": "الحارس"}
PLACE = {"shop": "a narrow old shop full of clocks", "alley": "a narrow stone alley in the rain", "tower": "the inside of a clock tower with huge gears"}


def read(order, **k):
    import makhrej as M
    h = M.hard(order)
    return {"order": order, "hard": h, "kind": "story", "lang": "ar", "tn": True, "title": "دقيقة وحدة", "tone": "", "about": "a watch that turns back one minute", "name": "", "details": [{"id": 1, "what": "a woman with a magic watch", "q": "", "k": "subject", "s": 0}], **k}


class Brain:
    """writes a story of n scenes, and every scene in the shots that it is asked for"""

    def __init__(self, n=9, lost=(), dumb=()):
        self.n, self.lost, self.dumb, self.asked = n, list(lost), set(dumb), []

    def __call__(self, parts, most=None, read=None):
        t = parts[-1]["text"]
        self.asked.append(t)
        ids = list(WHO)
        if t.startswith("You tell a story as a film"):
            return {"title": "دقيقة وحدة", "end": "كل دقيقة بثمنها", "music": "mystery", "cast": [{"id": i, "name": NAME[i], "look": WHO[i], "voice": ("F2", "M5", "F4", "M2")[k]} for k, i in enumerate(ids)],
                    "places": [{"id": i, "name": n, "look": PLACE[i]} for i, n in (("shop", "الدكّان"), ("alley", "الزنقة"), ("tower", "برج الساعة"))],
                    "scenes": [{"place": list(PLACE)[i * 3 // self.n], "light": "night", "when": "right after", "who": [ids[i % 4], "nour"], "what": f"in scene number {i + 1} nour finds the thing number {i + 1} and runs away with it", "so": "she is afraid", "know": "what she wants",
                                "lines": [f"{ids[i % 4]}: «هذي الجملة رقم {i + 1}»"], "does": [1] if not i else []} for i in range(self.n)]}
        if t.startswith("Somebody wants to film this story"):
            return {"holes": [{"scene": 2, "add": "the watch takes a memory each time"}]}
        if t.startswith("You write one scene of a film"):
            i, k = int(re.search(r"Now scene (\d+) of", t)[1]) - 1, int(re.search(r"(\d+) shots in this form", t)[1])
            if i in self.dumb:
                return {}
            one = lambda j: ids[(i + j) % 4]  # noqa: E731
            return {"shots": [{"frame": ("wide", "medium", "close", "over")[j % 4], "cast": [one(j)], "see": f"{one(j)} holds the lamp number {i}{j} high above the stone number {j}{i}", "who": one(j) if j == 1 else "narrator", "say": f"هذي الجملة رقم {i + 1}" if j == 1 and False else f"كلام {i} كلام {j} حكاية طويلة على ساعة قديمة ضاعت", "how": "calm", "sounds": ["rain"]} for j in range(k)]}
        if t.startswith("You have seen a film, once"):
            return {"story": "GUESS", "lost": self.lost.pop(0) if self.lost else []}
        if t.startswith("You wrote this film."):
            return {"lines": [{"n": 1, "say": "هذي نور، عندها ساعة ترجّع دقيقة."}, {"n": 2, "say": "هذا ما يلزموش يتبدّل أبدا."}, {"n": 3, "say": "كلمة " * 40}]}
        return {"problems": []}


@pytest.fixture
def G(monkeypatch):
    import makhrej as M
    import makhrej_acts as AC
    import makhrej_shots as SH
    gpu = type("P", (), {"left": lambda s: 80, "shot": lambda s, *a: None, "sheet": lambda s, *a: None, "ready": lambda s, n: True})()
    monkeypatch.setattr(M, "GPU", gpu)
    return M, AC, SH


# ------------------------------------------------------------------ how long
@pytest.mark.parametrize("t, secs", [("فيلم 60 ثانية على قطّة", 60), ("الوقت: 3 دقايق. حكاية امرأة عندها ساعة ترجّع الوقت دقيقة وحدة، وكل دقيقة بثمنها", 180), ("الوقت: دقيقتين. حكاية", 120), ("الوقت: 20 دقيقة. حكاية فنار", 1200),
                                     ("a 2 minute film about a girl who can stop time for one minute", 120), ("un film de 3 minutes sur la mer", 180), ("حكاية 10 دقايق على طفلة وفنار قديم", 600), ("فيديو دقيقة على القهوة", 60)])
def test_the_length_that_he_says_is_the_length(t, secs):
    import makhrej as M
    assert M.lasts(t) == secs


@pytest.mark.parametrize("t", ["امرأة شابة عندها ساعة جيب ترجّع الوقت دقيقة وحدة، أما كل مرّة ترجّع فيها الوقت تنسى إنسان تحبّو برشا، وفي اللخر تنسى جدّها وما تعرفوش كي تشوفو في الصباح", "five minutes before midnight a clockmaker opens his door and finds a child in the snow who knows his name, and nobody in town has ever seen that child before tonight, but everybody is afraid"])
def test_minutes_inside_the_story_are_no_length(G, t):
    M, AC, SH = G
    w = read(t)
    assert M.lasts(t) == 0 and AC.length(w) >= 100                        # a story gets the time that it needs, and not one minute because the word stands in it


def test_a_watch_that_turns_back_a_minute_is_no_film_of_a_minute(G):
    M, AC, SH = G
    for t in ("حكاية مرا عندها ساعة ترجّع الوقت دقيقة", "a story about a boy who can stop time for a minute", "ساعة ترجع الوقت دقيقة وحدة"):
        assert M.lasts(t) == 0
    assert M.lasts("فيديو على مرا ترجّع الوقت، دقيقة") == 60 or AC.length(read("فيديو على مرا ترجّع الوقت، دقيقة")) >= 60


def test_nine_scenes_get_nine_scenes_time(G):
    M, AC, SH = G
    nine = "حكاية\n" + "\n".join(f"{i}. نور تمشي وتلقى حاجة" for i in range(1, 10))
    assert AC.scenes_in(nine) == 9 and 140 <= AC.length(read(nine)) <= 170
    assert AC.length(read("الوقت: 4 دقايق.\n" + nine) | {"hard": {**M.hard("الوقت: 4 دقايق."), "secs": 240}}) == 240
    w = read("فيلم 60 ثانية\n" + nine)
    assert w["hard"]["asked_secs"] == 60 and AC.length(w) == 60 and "بدّل: خلّيه" in AC.short_of(w)      # he says sixty: it is sixty, and he is told why it can't be followed
    assert not AC.short_of(read(nine)) and not AC.short_of(read("الوقت: 3 دقايق\n" + nine))


def test_the_shots_go_in_fours():
    import makhrej_acts as AC
    for n in range(20, 100, 3):
        for k in range(4, 16):
            l = AC.shares(n, k)
            assert len(l) == k and all(x % 4 == 0 and x >= 4 for x in l) and sum(l) <= max(4 * k, n + 1)


# ------------------------------------------------------------------ the story
def test_a_long_story_is_told_scene_by_scene(G):
    M, AC, SH = G
    w, b = read("الوقت: 3 دقايق. حكاية نور"), Brain(9)
    w["hard"]["secs"] = 180
    r = AC.write(w, {"text": ""}, {}, b, {"rules": [], "faults": []}, M, lambda *a: None, 180.0)
    sh = r["shots"]
    assert len(sh) >= 40 and {s["act"] for s in sh} == set(range(1, 10)) and [s["act"] for s in sh] == sorted(s["act"] for s in sh)
    assert {c["id"]: c["name"] for c in r["cast"]} == NAME and {p["id"] for p in r["places"]} == set(PLACE) and r["end"] == "كل دقيقة بثمنها"
    each = [t for t in b.asked if t.startswith("You write one scene")]
    assert len(each) == 9 and "The last picture was: " in each[1] and "the watch takes a memory each time" in each[1]      # each scene knows what came before, and what the first reader didn't understand
    assert sum(t.startswith("You have seen a film, once") for t in b.asked) == 1


def test_a_scene_that_nobody_writes_is_there_all_the_same_and_an_empty_story_is_no_film(G):
    M, AC, SH = G
    w = read("الوقت: 2 دقايق. حكاية")
    w["hard"]["secs"] = 120
    r = AC.write(w, {"text": ""}, {}, Brain(7, dumb={3}), {"rules": [], "faults": []}, M, lambda *a: None, 120.0)
    assert {s["act"] for s in r["shots"]} == set(range(1, 8)) and any("هذي الجملة رقم 4" in s["say"] for s in r["shots"])
    assert AC.write(w, {"text": ""}, {}, Brain(7, dumb={1, 2, 3, 4, 5}), {"rules": [], "faults": []}, M, lambda *a: None, 120.0) is None
    assert AC.write(w, {"text": ""}, {}, lambda *a: {}, {"rules": [], "faults": []}, M, lambda *a: None, 120.0) is None


def test_scenes_with_their_own_times_keep_them(G):
    M, AC, SH = G
    w, b = read("من 0 لـ 20 ثانية: نور. من 20 لـ 50 ثانية: الحارس. من 50 لـ 90 ثانية: البرج"), Brain(3)
    w["hard"]["spans"], w["hard"]["secs"] = [(0, 20), (20, 50), (50, 90)], 90
    r = AC.write(w, {"text": ""}, {}, b, {"rules": [], "faults": []}, M, lambda *a: None, 90.0)
    assert "scene 2 from 20 to 50 s" in b.asked[0]
    n = [sum(s["act"] == k and not s.get("near") for s in r["shots"]) for k in (1, 2, 3)]
    assert n[0] < n[1] < n[2] and 5 <= n[0] <= 7


def test_a_stranger_asks_and_only_the_narrator_answers(G):
    M, AC, SH = G
    w = read("حكاية نور «كل دقيقة بثمنها»")
    sh = [{"see": "nour stands in the shop", "who": "narrator", "say": "امرأة تدخل للدكّان.", "cast": ["nour"]}, {"see": "saleh looks at nour", "who": "saleh", "say": "شنوّة تحبّ؟", "cast": ["saleh", "nour"]}, {"see": "the watch", "who": "narrator", "say": "كل دقيقة بثمنها.", "cast": []}]
    b = {"cast": [{"id": i, "look": WHO[i], "name": NAME[i]} for i in WHO], "places": [], "shots": sh}
    brain = Brain(lost=[[{"shot": 1, "question": "who is this young woman and what does she hold?"}, {"shot": 77, "question": "nobody has a shot like this"}, "x"]])
    r = AC.clear(b, w, brain, M, lambda *a: None)
    seen = next(t for t in brain.asked if t.startswith("You have seen a film"))
    assert "nour" not in seen.split("shot by shot")[1].split("ONE JSON")[0] and "slim young woman" in seen      # he knows nobody's name: only what one sees and hears
    assert r["shots"][0]["say"] == "هذي نور، عندها ساعة ترجّع دقيقة." and r["shots"][1]["say"] == "شنوّة تحبّ؟" and r["shots"][2]["say"] == "كل دقيقة بثمنها."
    assert r["lost"][0] == 1


# ------------------------------------------------------------------ names
def test_one_reads_who_it_is_once_and_where_we_are(G):
    M, AC, SH = G
    s = lambda place, frame, cast, who="narrator": {"place": place, "frame": frame, "cast": cast, "who": who, "signs": []}  # noqa: E731
    p = {"cast": [{"id": i, "name": NAME[i], "is": "", "look": WHO[i]} for i in WHO], "places": [{"id": i, "name": n} for i, n in (("shop", "الدكّان"), ("alley", "الزنقة"))],
         "scenes": [s("shop", "wide", ["nour"]), s("shop", "medium", ["nour"]), s("shop", "close", ["saleh"], "saleh"), s("shop", "close", ["saleh"]), s("alley", "wide", []), s("alley", "close", ["nour"]), s("alley", "close", ["adam"])]}
    AC.cards(p, {"hard": {}, "details": []})
    l = [(i, q["k"], q["v"]) for i, x in enumerate(p["scenes"]) for q in x["signs"]]
    assert (1, "lower", "نور") in l and (5, "place", "الزنقة") in l and sum(v == "نور" for _, _, v in l) == 1 and all(b[0] - a[0] > 1 for a, b in zip(l, l[1:]))
    assert not any(v == "آدم" for _, _, v in l)                            # who comes once only is no name to keep
    for x in p["scenes"]:
        x["signs"] = []
    assert not AC.cards(p, {"hard": {"caps": "none"}, "details": []}) and not AC.cards(p, {"hard": {}, "details": [{"k": "avoid", "what": "no text on the pictures", "q": ""}]})


# ------------------------------------------------------------------ the pages
def plan(l):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (64, 64), (120, 90, 60)).save(b, "JPEG")
    return {"cast": [{"id": i, "look": WHO[i]} for i in WHO], "places": [{"id": i, "look": PLACE[i]} for i in PLACE], "stuff": "a storybook picture", "ratio": "9:16", "seed": 5, "faces": {i: b.getvalue() for i in WHO},
            "scenes": [{"place": p, "light": li, "frame": f, "cast": list(c), "see": " and ".join(c) + f" near the stone number {i}"} for i, (p, li, f, c) in enumerate(l)]}


def test_every_shot_is_on_a_page_once_and_no_page_has_five_people():
    import makhrej_acts as AC
    r = np.random.default_rng(3)
    for n in (1, 2, 5, 9, 36, 61):
        p = plan([(list(PLACE)[i * 3 // n], "night" if i % 7 else "day", "medium", list(r.choice(list(WHO), r.integers(0, 4), replace=False))) for i in range(n)])
        l = AC.pages(p["scenes"], range(n))
        assert sorted(i for x in l for i in x) == list(range(n)) and all(1 <= len(x) <= 4 for x in l)
        assert all(len({c for i in x for c in p["scenes"][i]["cast"]}) <= 4 for x in l)
        assert len(l) <= n / 4 * 1.9 + 2                                   # four shots for the price of one picture, nearly


def test_everybody_is_named_by_his_portrait_so_that_nobody_wears_his_neighbours_clothes():
    import makhrej_acts as AC
    p = plan([("shop", "night", "wide", ["saleh", "nour"]), ("shop", "night", "close", ["nour"]), ("shop", "night", "over", ["saleh"])])
    words, refs, at = AC.page(p, [0, 1, 2])
    assert refs == ["nour", "saleh"] and at == [0, 1, 2, 0]                 # three shots: one of them is painted twice, and the better one stays
    assert words.count("slim young woman of reference image 1 (short black hair, a long green cloak)") == 3 and "kind old man of reference image 2 (a long white beard, round glasses)" in words
    assert not re.search(r"\b(nour|saleh)\b", words) and "{" not in words
    assert all(a in words for a in ("Upper left", "Upper right", "Lower left", "Lower right")) and PLACE["shop"] in words
    p = plan([("shop", "night", "wide", []), ("tower", "day", "wide", [])])
    words, _, _ = AC.page(p, [0, 1])
    assert PLACE["shop"] in words and PLACE["tower"] in words              # two places on one page: each picture says where it is


def sheet(line=True, colours=((200, 60, 40), (40, 160, 70), (50, 70, 190), (210, 190, 60)), w=768, h=1360):
    """a page as the painter gives it: four pictures, a light line between them"""
    a, r = np.zeros((h, w, 3), np.uint8), np.random.default_rng(1)
    for k, c in enumerate(colours):
        y, x = k // 2 * h // 2, k % 2 * w // 2
        a[y:y + h // 2, x:x + w // 2] = np.clip(np.array(c) + r.normal(0, 9, (h // 2, w // 2, 3)) + np.linspace(-20, 20, h // 2)[:, None, None], 0, 255)
    if line:
        a[h // 2 - 4:h // 2 + 4], a[:, w // 2 - 4:w // 2 + 4] = 250, 250
    return a


def jpg(a):
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(a).save(b, "JPEG", quality=94)
    return b.getvalue()


def test_a_page_is_cut_into_its_shots_and_one_that_is_no_page_is_asked_for_again(G):
    M, AC, SH = G
    import toon
    from PIL import Image
    assert toon.four(Image.fromarray(sheet())) and not toon.four(Image.fromarray(np.clip(np.random.default_rng(2).normal(120, 9, (1360, 768, 3)), 0, 255).astype(np.uint8)))
    asked, lock = [], threading.Lock()

    def paint(words, ratio, refs, seed, plain):
        with lock:
            asked.append(seed)
            return jpg(sheet()) if len(asked) != 1 else jpg(np.full((1360, 768, 3), 90, np.uint8))
    M.GPU = type("P", (), {"left": lambda s: 50, "sheet": lambda s, *a: paint(*a)})()
    p = plan([("shop", "night", "wide", ["nour"])] * 5)
    got, spare = AC.paint_pages(p, M, lambda *a: None, [0, 1, 2, 3, 4])
    assert set(got) == set(range(5)) and len(asked) == 3 and len(set(asked)) == 3
    assert all(im.width < 400 and im.height < 690 for im in got.values())   # the white lines of the page are cut away
    means = [np.asarray(got[i]).reshape(-1, 3).mean(0) for i in range(4)]
    assert means[0][0] > 150 and means[1][1] > 120 and means[2][2] > 150 and means[3][0] > 150 and means[3][1] > 150
    assert set(spare) <= {4}


def test_a_shot_goes_on_where_its_first_drawings_end():
    import toon
    r = {"kind": "once", "is": "abcd", "then": {"kind": "once", "is": "abcd", "at": 4}}
    l = toon.order(r, 6.0, None, 3)
    n = [k for _, k in l]
    assert l[0] == (0.0, 0) and all(a < b for (a, _), (b, _) in zip(l, l[1:])) and l[-1][0] < 6
    assert max(n) >= 6 and n.index(4) > n.index(2) and min(n[n.index(4):]) >= 4      # what happened has happened: the second sheet never goes back to the first
    assert all(k < 4 for _, k in toon.order(r, 1.2, None, 3))               # a short shot has no time for two


def test_make_it_longer_tells_the_same_story_anew_with_the_same_people(G, monkeypatch):
    M, AC, SH = G
    w, b = read("حكاية نور"), Brain(6)
    d = {"rules": [], "faults": []}
    old = SH.write(w, {"text": ""}, {}, b, d, M)
    assert len(old["raw"]["shots"]) >= 20 and not old.get("brief")
    seen = []
    real = AC.write
    monkeypatch.setattr(AC, "write", lambda *a: seen.append(a[8]) or real(*a))
    for wish, secs in (("خلّيه 4 دقايق", 240), ("خلّي المشهد الثاني في الليل", 0)):
        v = M.changed(w, wish, lambda *a: {}, lambda *a: None)
        v["hard"]["secs"] = min(SH.MOST_SECS, v["hard"].get("asked_secs", 0))
        assert v["hard"]["secs"] == secs
        n = len(seen)
        r = SH.write(v, {"text": ""}, {}, Brain(12), d, M, was=old["raw"], wish=wish)
        assert len(seen) - n == (1 if secs else 0)                         # only the length asks for a new telling; a wish about one scene leaves the others as they are
        if secs:
            assert [c["id"] for c in seen[-1]["cast"]] == list(WHO) and len(r["shots"]) > 1.5 * len(old["raw"]["shots"]) and r["secs"] == 240


def test_a_film_is_as_long_as_todays_pictures_carry_it(G, monkeypatch):
    M, AC, SH = G
    monkeypatch.setattr(M, "GPU", type("P", (), {"left": lambda s: 18, "shot": lambda s, *a: None})())
    nine = "حكاية\n" + "\n".join(f"{i}. نور تمشي وتلقى حاجة" for i in range(1, 10))
    r = SH.write(read(nine), {"text": ""}, {}, Brain(9), {"rules": [], "faults": []}, M)
    assert r["brief"] and r["secs"] == 90
    w = read("الوقت: 3 دقايق.\n" + nine)
    w["hard"]["secs"] = 180                                                # a length that he gave stays
    r = SH.write(w, {"text": ""}, {}, Brain(9), {"rules": [], "faults": []}, M)
    assert r["secs"] == 180 and not r["brief"]


def test_a_hem_or_a_cloud_that_touches_the_middle_is_still_a_page_of_four():
    """a good page of the cast was thrown away for the smoke around one of them, and four pictures of the day's share were spent in its place"""
    from PIL import Image, ImageDraw
    import toon

    def page(smoke=0, one=False):
        im = Image.new("RGB", (480, 480), (212, 212, 208))
        d = ImageDraw.Draw(im)
        if one:
            d.ellipse((130, 60, 350, 440), fill=(40, 90, 60))
        else:
            for x in (60, 300):
                for y in (40, 280):
                    d.rectangle((x, y, x + 110, y + 160), fill=(40, 90, 60))
            d.rectangle((300, 190, 300 + smoke, 290), fill=(60, 60, 60))
        return im
    assert toon.free(page()) and toon.free(page(smoke=45)) and not toon.free(page(smoke=170)) and not toon.free(page(one=True))
