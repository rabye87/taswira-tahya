"""10.6 A long film: its length is understood, its plot is closed before a line is written, everybody keeps his place and his size, what is made once isn't made again, and it comes in pieces that
Telegram takes. A played brain, a played painter, a played voice: no key, no network, no engine."""
import io
import json
import re
import wave
from types import SimpleNamespace

import numpy as np
import pytest

CAST = [("mira", "a ten year old girl with a red coat, short black hair and a tin lantern"), ("otto", "an old man with a long white beard, a blue sailor coat and one wooden leg"), ("fox", "a red fox with one torn ear and a green scarf")]
PLACES = [("harbour", "an old harbour with wooden boats, wet stones and warm lamps"), ("attic", "a dusty attic with chests, ropes and one round window"), ("lighthouse", "a white lighthouse on black rocks above the sea")]
WORDS = "stone river candle window mountain silver garden letter winter shadow bridge feather island copper morning whisper button marble thunder pocket ladder orchard mirror needle compass harbor velvet lantern anchor pebble".split()


class Brain:
    """answers as the free ones do: the ground, its holes, chapter after chapter, what is lost, what doesn't fit"""

    def __init__(self, short=0, dead=0, lost=()):
        self.asked, self.short, self.dead, self.lost, self.n = [], short, dead, set(lost), 0

    def ground(self, n):
        return {"title": "The Lamp", "about": "What do we owe to those who waited for us?", "cast": [{"id": i, "look": l, "tall": t, "voice": "F2", "wants": "home", "fears": "the dark", "hides": "a letter", "talks": "short"} for (i, l), t in zip(CAST, (1.3, 178, None))],
                "places": [{"id": i, "look": l} for i, l in PLACES], "music": "cinema", "tune": "a slow waltz for cello, harp and a music box, minor, 70 BPM, warm and lonely", "end": "She lit it.",
                "chapters": [{"name": f"Part {k + 1}", "where": [PLACES[k % 3][0]], "who": ["mira", "otto"], "begins": "They wait by the water.", "does": "She climbs up to light the lamp.", "against": "The oil is gone, somebody took it.", "turns": f"She learns secret number {k}.", "plants": "a key", "pays": "", "mood": ("sad", "dark", "calm")[k % 3]} for k in range(n)]}

    def line(self, n):
        self.n += 1
        return f"{WORDS[self.n % 30]} {WORDS[self.n // 30 % 30]} " + " ".join(WORDS[(self.n * 7 + q) % 30] for q in range(n - 2)) + "."

    def __call__(self, parts, n, read):
        t = "\n".join(p.get("text", "") for p in parts)
        self.asked.append(t)
        if self.dead:
            self.dead -= 1
            return None
        if "head writer of an animated film" in t:
            return self.ground(int(re.search(r"chapters = exactly (\d+)", t)[1]))
        if "strictest script doctor" in t:
            return {"holes": [{"chapter": 1, "what": "nobody knows why the oil is gone", "close": "Otto hid it out of shame"}]}
        if "Close every one of them" in t:
            return {**(g := self.ground(t.count('"begins"'))), "about": g["about"] + " Closed."}
        if "You write one chapter" in t:
            a, b = map(int, re.search(r"have (\d+) to (\d+) words", t).groups())
            keys = int(re.search(r"At most (\d+) in this chapter", t)[1])
            want, k = (a + b) // 2, int(re.search(r"Now chapter (\d+)", t)[1])
            if self.short:
                self.short -= 1
                want //= 3
            sh, m = [], max(6, want // 9)
            for q in range(m):
                who = ("mira", "otto", "narrator", "fox")[q % 4]
                size = ("wide", "medium", "two", "close", "full", "key" if q < 6 * keys else "full")[q % 6]
                sh.append({"place": PLACES[k % 3][0], "light": "night" if k % 2 else "day", "size": size, "who_is_there": [{"id": i, "pose": ("walk", "point", "sit", "run")[q % 4], "mood": ("calm", "afraid", "sly")[q % 3], "moves": q % 3 == 0} for i in (("mira", "otto") if q % 2 else ("otto",))],
                           "see": f"mira holds the lantern up, moment {self.n}", "who": who, "say": self.line(round(want / m)), "how": "softly", "sound": "waves on stones" if q % 3 else "a door creaks open"})
            return {"shots": sh, "knows": f"The oil was hidden, fact {k}."}
        if "Is each detail in it?" in t:
            ids = [int(q) for q in re.findall(r"^(\d+)\. ", t.split("And the film")[0], re.M)]
            return {"details": [{"id": i, "is": "no" if i in self.lost else "yes", "why": ""} for i in ids]}
        if "This is the whole script" in t:
            return {"lines": [{"n": 2, "why": "nobody says that", "say": "He never came back from the island, you know that."}]}
        if "The owner has read the plot" in t:
            self.lost = set()
            return {"ground": json.loads(re.search(r"same form as this one: (\{.*\})\},\"again\"", t, re.S)[1]), "again": [2]}
        return None


def order(secs, tn=False, kind="story", details=()):
    return {"order": f"a story about a lamp {secs}", "title": "", "kind": kind, "lang": "en", "tn": tn, "details": [{"id": i + 1, "what": d, "q": d, "k": k} for i, (k, d) in enumerate(details)], "hard": {"asked_secs": secs, "secs": min(90, secs), "ratio": "", "quotes": [], "hand": "", "voice": "", "cols": []}}


def pic(w, h, n=0, place=False):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (w, h), (88, 120, 96) if place else (206, 206, 206))
    d = ImageDraw.Draw(im)
    for i in range(n):
        x = w * (i + .5) / n
        d.ellipse((x - 60, h * .12, x + 60, h * .12 + 130), fill=(230, 190, 150))
        d.rectangle((x - 50, h * .12 + 120, x + 50, h * .9), fill=(180, 40 + 50 * i, 40))
    if place:
        d.rectangle((0, h * .7, w, h), fill=(120, 100, 70))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=90)
    return b.getvalue()


class Painter:
    def __init__(self, left=80):
        self.n, self.asked = left, []

    def left(self):
        return self.n

    def shot(self, words, ratio="1:1", refs=(), seed=0, plain=""):
        if self.n < 1:
            return None
        self.n -= 1
        self.asked.append(words)
        m = re.search(r"character (\d) times", words)
        return pic(1024, 1024, int(m[1]) if m else 2 if words.startswith("Two separate") else 1) if "flat light grey" in words or "Character" in words else pic(1024, 1024, 0, True)


@pytest.fixture
def studio(monkeypatch):
    """the engines that look at pictures are played too: what isn't grey is a figure"""
    import anim
    import cutout
    import makhrej as M
    import saga
    import saga_book
    monkeypatch.setattr(cutout, "alpha", lambda im, careful=True: (np.abs(im.astype(int) - 206).max(2) > 24).astype(np.float32))
    monkeypatch.setattr(cutout, "_clean", lambda im, a: im)
    monkeypatch.setattr(anim, "on_", lambda: False)
    monkeypatch.setattr(anim, "between", lambda a, b, t: (a * (1 - t) + b * t).astype(np.uint8))
    monkeypatch.setattr(saga_book.time, "sleep", lambda s: None)
    monkeypatch.setattr(M, "GPU", Painter())
    saga_book._half.clear()
    return SimpleNamespace(S=saga, B=saga_book, M=M)


def test_the_length_of_a_film_is_understood():
    import makhrej as M
    for t, n in (("حكاية نص ساعة على ذيب", 1800), ("قصة 20 دقيقة على البحر", 1200), ("film de 12 minutes sur un chat", 720), ("half an hour story about a robot", 1800), ("حكاية ربع ساعة", 900), ("قصة مدتها ساعة", 1800), ("فيلم 45 دقيقة", 1800),
                 ("فيديو 30 ثانية", 30), ("نص دقيقة على القهوة", 30), ("a 2 minute story", 120), ("he waited an hour. 40 seconds video", 40), ("نص ساعة قبل الفجر، ذيب خرج", 0), ("half an hour before dawn a wolf came", 0), ("حكاية بالون", 0)):
        assert M.hard(t)["asked_secs"] == n and M.hard(t)["secs"] <= M.MOST_SECS, t


def test_only_a_told_film_of_minutes_goes_to_the_studio():
    import saga as S
    assert S.wanted(order(1800)) and S.wanted(order(420, kind="explain"))
    assert not S.wanted(order(60)) and not S.wanted(order(180)) and not S.wanted(order(300))                  # 11.0 until five minutes each shot is painted for itself and not S.wanted(order(1800, kind="news")) and not S.wanted(order(1800, kind="ad"))


def test_half_an_hour_is_written_and_everything_in_it_holds(studio):
    b = Brain()
    k = studio.B.book(order(1800), 1800.0, 18, b, lambda t: t, lambda *a: None)
    sh, ids, where = k["shots"], {c for c, _ in CAST}, {p for p, _ in PLACES}
    assert len(k["chapters"]) == 12 and k["about"].endswith("Closed.") and k["holes"]
    n = sum(len(s["say"].split()) for s in sh)
    assert .8 < n / (1800 * studio.B.pace(order(1800))) < 1.2                                                # as many words as half an hour needs
    assert all(s["place"] in where and s["who"] in ids | {"narrator"} and all(h["id"] in ids and h["pose"] in studio.B.POSES and h["mood"] in studio.B.MOODS for h in s["on"]) for s in sh)
    assert all(s["on"][0]["id"] == s["who"] for s in sh if s["who"] != "narrator" and s["size"] != "key")     # who speaks is seen, and stands in front
    assert sum(s["size"] == "key" for s in sh) <= 24 and len({s["say"] for s in sh}) == len(sh)
    assert sh[1]["say"].startswith("He never came back") and k["again"] >= 1                                  # what the reader found is in the script
    w = [t for t in b.asked if "You write one chapter" in t]
    assert "fact 1" in w[1] and "The last lines that were heard: none" not in w[1] and "fact 11" in w[11]      # each chapter knows what came before it
    assert [c["tall"] for c in k["cast"]] == [1.3, 1.78, .45]


def test_a_chapter_that_is_too_short_is_written_again(studio):
    b = Brain(short=1)
    studio.B.book(order(180), 180.0, 3, b, lambda t: t, lambda *a: None)
    w = [t for t in b.asked if "You write one chapter" in t]
    assert len(w) == 2 and "this was wrong with it" in w[1] and "words and needs" in w[1]


def test_a_tired_brain_is_waited_for_and_a_begun_book_goes_on(studio):
    b = Brain(dead=3)
    assert studio.B.book(order(180), 180.0, 3, b, lambda t: t, lambda *a: None)["shots"]
    b, said = Brain(), []

    def stops(parts, n, read):                                                                              # nobody answers any more in the fifth chapter
        t = parts[0]["text"]
        said.append("Now chapter 5" in t)
        return None if said[-1] else b(parts, n, read)
    with pytest.raises(RuntimeError, match="no plan"):
        studio.B.book(order(1200), 1200.0, 10, stops, lambda t: t, lambda *a: None)
    c = Brain()
    c.n = 500
    k = studio.B.book(order(1200), 1200.0, 10, c, lambda t: t, lambda *a: None)
    assert not any("head writer" in t for t in c.asked) and sum("You write one chapter" in t for t in c.asked) == len(k["chapters"]) - 4      # four were there


def test_a_wish_changes_only_what_it_touches(studio):
    w = order(600)
    k = studio.B.book(w, 600.0, 6, Brain(), lambda t: t, lambda *a: None)
    c = studio.B.changed(k, w, "the second chapter plays at night", Brain(), lambda *a: None)
    of = lambda b, n: [s["say"] for s in b["shots"] if s["chapter"] == n]  # noqa: E731
    assert all(of(c, n) == of(k, n) for n in range(len(k["chapters"])) if n != 1) and len(c["shots"]) > 20
    with pytest.raises(RuntimeError):
        studio.B.changed(k, w, "x", lambda *a: None, lambda *a: None)


def test_what_is_painted_fits_into_the_free_share(studio):
    k = studio.B.book(order(1800), 1800.0, 18, Brain(), lambda t: t, lambda *a: None)
    for room in (20, 45, 85):
        q = studio.B.kit(k, room)
        n = len(q["faces"]) + sum(map(len, q["poses"].values())) + sum(map(len, q["busts"].values())) + len(q["places"]) + len(q["keys"])
        assert n == q["n"] <= room and len({p for p, _ in q["places"]}) == 3 and len(q["busts"]) == 3
    assert all(len(l) <= 4 for x in q["poses"].values() for l in x) and any("pass" in l for x in q["poses"].values() for l in x)      # who walks has two drawings
    for l in (["stand", "lie", "sit", "point"], ["run", "leap", "walk", "pass"], ["stand", "side", "back", "stand"]):
        g = studio.S.groups(l)
        assert sum(g, []) == l and all(sum(studio.S.WIDE.get(p, 1) for p in x) <= 4.2 for x in g)


def test_nobody_jumps_to_the_other_side(studio):
    h = lambda *l: [{"id": i} for i in l]  # noqa: E731
    s = studio.S.sides([{"place": "a", "light": "day", "on": h("x", "y")}, {"place": "a", "light": "day", "on": h("y")}, {"place": "a", "light": "day", "on": h("y", "x")}, {"place": "b", "light": "day", "on": h("y")}])
    assert s[0]["x"] != s[0]["y"] and s[1]["y"] == s[0]["y"] == s[2]["y"] and s[2]["x"] == s[0]["x"] and list(s[3]) == ["y"]


def voice(text, v, speed=1.0, **k):
    import cine_sound as CS
    n = int(CS.RATE * (.3 * len(text.split()) + .2))
    b = io.BytesIO()
    with wave.open(b, "wb") as f:
        f.setparams((1, 2, CS.RATE, 0, "NONE", ""))
        f.writeframes((np.sin(np.arange(n) * .06) * 13000 * (np.sin(np.arange(n) * .0009) > -.6)).astype("<i2").tobytes())
    return b.getvalue()


def test_the_whole_way_from_the_order_to_the_parts(studio, tmp_path, monkeypatch):
    import actor
    import cine as C
    S, M = studio.S, studio.M
    monkeypatch.setattr(actor, "tongued", lambda say, lang: say)
    monkeypatch.setattr(C, "CHAT", 3_300_000)
    monkeypatch.setitem(S.SIZE, "16:9", (320, 180))
    monkeypatch.setattr(S, "FPS", 6)
    w = order(240, details=[("character", "a girl with a lantern"), ("scene", "the oil was hidden"), ("length", "4 minutes")])
    brain = Brain(lost=[2])
    r = {"w": w, "id": "m1", "title": "The Lamp", **S.prepare(w, {}, w["order"], brain, lambda *a: None, {"films": []}, M)}
    assert r["board"][:2] == b"\xff\xd8" and [x["ok"] for x in r["last"]] == [1, 1, 1] and [x["ok"] for x in r["first"]] == [1, 0, 1]      # what was lost is written into it
    t = S.told(r)
    assert "The Lamp" in t and "Part 1" in t and "«ركّب الفيديو»" in t
    said = []
    pr = S.finish(r, tmp_path, voice, M, on=lambda t, j=None: said.append(t))
    assert abs(pr["d"] - 240) < 60 and (pr["w"], pr["h"]) == (320, 180) and pr["sound"]
    assert abs(r["alive"]["pictures"] - pr["d"] * 6) < 12
    assert (tmp_path / "film.mp4").exists() and all((tmp_path / p).exists() for p in ("c00.mp4", "c00.wav", "c01.mp4"))
    assert len(r["parts"]) == 2 and abs(sum(C.probe(p)["d"] for p in r["parts"]) - pr["d"]) < 1
    n, was = len(M.GPU.asked), {p.name: p.stat().st_mtime_ns for p in tmp_path.glob("c*.*")}
    S.finish(r, tmp_path, None, M)                                                                          # a second time: nothing is painted, nothing is filmed again
    assert len(M.GPU.asked) == n and was == {p.name: p.stat().st_mtime_ns for p in tmp_path.glob("c*.*")}
    assert any("يصوّر الفصل" in t for t in said) and any("طبقات" in t for t in said)


def test_without_enough_pictures_it_says_so(studio, monkeypatch):
    monkeypatch.setattr(studio.M, "GPU", Painter(6))
    w = order(1800)
    with pytest.raises(RuntimeError, match="no pictures left"):
        studio.S.prepare(w, {}, w["order"], Brain(), lambda *a: None, {"films": []}, studio.M)


def test_a_place_at_another_hour(studio):
    a = np.full((8, 8, 3), 120, np.uint8)
    n, d = studio.S.tone(a, "night", "day"), studio.S.tone(a, "dusk", "day")
    assert n.mean() < 80 and n[0, 0, 2] > n[0, 0, 0] and d[0, 0, 0] > d[0, 0, 2] and studio.S.tone(a, "day", "day") is a


def test_an_eye_looks_at_every_figure(studio):
    S = studio.S
    f = np.zeros((120, 60, 4), np.uint8)
    f[10:110, 15:45] = (200, 40, 40, 255)
    r = {"plan": {"cast": [{"id": i, "look": l} for i, l in CAST]}}
    l = [("mira", "walk", "right", f, (0, 0), "a"), ("mira", "", "front", f, (0, 0), "a"), ("otto", "sit", "front", f, (0, 0), "a"), ("fox", "run", "right", f, (0, 0), "a")]
    eye = lambda p, n, q: {"figures": [{"n": 1, "is": "pass", "looks": "left", "good": True}, {"n": 2, "is": "point", "looks": "right", "good": True}, {"n": 3, "is": "sit", "looks": "front", "good": False}, {"n": 4, "is": "juggle", "looks": "up", "good": True}]}  # noqa: E731
    assert [x[:3] for x in S.looked(l, "poses", r, eye, lambda *a: None)] == [("mira", "pass", "left"), ("mira", "point", "right"), ("fox", "run", "right")]
    assert [x[:2] for x in S.looked(l, "poses", r, None, lambda *a: None)] == [("mira", "walk"), ("otto", "sit"), ("fox", "run")]      # nobody looks: only what is certain


def test_a_figure_without_legs_is_found(studio):
    S = studio.S
    f = lambda h, y: (np.zeros((h, 200, 4), np.uint8), (0, y))  # noqa: E731
    assert S.whole([f(640, 190), f(620, 205), f(440, 230)], ["stand", "walk", "point"]) == [True, True, False]
    assert S.whole([f(640, 190), f(300, 525)], ["stand", "sit"]) == [True, True]                  # who sits is on the ground too
    assert S.whole([f(640, 190), f(500, 180)], ["stand", "leap"]) == [True, True]                 # who leaps isn't
    assert S.whole([f(440, 230)], ["point"]) == [True]                                            # alone: nothing to compare with


def test_the_table_is_kept_as_plain_data(studio, tmp_path):
    S = studio.S
    from PIL import Image
    a = np.zeros((80, 40, 4), np.uint8)
    a[5:75, 8:32] = (90, 120, 40, 255)
    g, h = S.Fig(a, "right"), S.Fig(a)
    g.face, g.side = [30.0, 10.0, 60.0, 25.0], .2
    g.sheet = {"mouths": np.ones((2, 6, 8, 3), np.uint8), "mm": np.ones((2, 6, 8), np.uint8), "lids": np.ones((1, 6, 8, 3), np.uint8), "lm": np.ones((1, 6, 8), np.uint8), "box": [10, 8, 18, 14]}
    h.open, h.half, h.cycle = a[..., :3], a[..., :3], [a, a, a, a]
    f = tmp_path / "table.npz"
    S._keep({"sig": "x", "figs": {("mira", "stand"): g, ("fox", "walk"): h}, "busts": {}, "places": {("wood", "night"): a[..., :3]}, "keys": {7: {"file": Image.new("RGB", (9, 5), (1, 2, 3))}}}, f)
    K = S._kept(f, "x")
    q, w = K["figs"][("mira", "stand")], K["figs"][("fox", "walk")]
    assert (q.a == a).all() and q.looks == "right" and q.face == g.face and (q.rgb(2, 1) == g.rgb(2, 1)).all() and q.cycle is None
    assert w.sheet is None and w.face is None and (w.open == h.open).all() and len(w.cycle) == 4
    assert (K["places"][("wood", "night")] == a[..., :3]).all() and K["keys"][7]["file"].size == (9, 5)
    assert S._kept(f, "y") is None                                       # other paintings: another table
    f.write_bytes(b"\x80\x04cposix\nsystem\n.")
    assert S._kept(f, "x") is None                                       # what isn't a table is not opened as anything else
