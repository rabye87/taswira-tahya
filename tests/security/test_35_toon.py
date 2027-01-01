"""10.8 clean drawings, one after the other: the sheet is cut where its drawings are, only what moves changes, a drawing with a mistake stays out, and nothing is ever bent"""
import io
import json
from types import SimpleNamespace as NS

import numpy as np
import pytest


@pytest.fixture
def T(monkeypatch):
    import cv2
    import toon
    monkeypatch.setattr(toon, "finer", lambda a, w, h: cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC))      # the engine for fine lines isn't here
    return toon


def scene(w=270, h=480, seed=3):
    """a place with many corners in it"""
    import cv2
    r, a = np.random.default_rng(seed), np.full((h, w, 3), (150, 170, 140), np.uint8)
    for _ in range(170):
        x, y = int(r.integers(0, w)), int(r.integers(0, h))
        cv2.rectangle(a, (x, y), (x + int(r.integers(6, 34)), y + int(r.integers(6, 34))), [int(v) for v in r.integers(20, 200, 3)], -1)
    return cv2.GaussianBlur(a, (0, 0), .8)


def moved(a, k, dx=0, dy=0):
    """the same place, and somebody in it who stands somewhere else each time (k); the whole drawing a little beside"""
    import cv2
    b = a.copy()
    cv2.circle(b, (70 + 38 * k, 250), 34, (225, 40, 40), -1)
    cv2.circle(b, (70 + 38 * k, 250), 12, (250, 240, 60), -1)
    return cv2.warpAffine(b, np.float32([[1, 0, dx], [0, 1, dy]]), (b.shape[1], b.shape[0]), borderMode=cv2.BORDER_REPLICATE)


def paper(four, gap=12, line=255):
    h, w = four[0].shape[:2]
    o = np.full((h * 2 + gap, w * 2 + gap, 3), line, np.uint8)
    for k, x in enumerate(four):
        y, x0 = (k // 2) * (h + gap), (k % 2) * (w + gap)
        o[y:y + h, x0:x0 + w] = x
    from PIL import Image
    return Image.fromarray(o)


def jpg(im) -> bytes:
    b = io.BytesIO()
    im.save(b, "JPEG", quality=95)
    return b.getvalue()


def read(b):
    from PIL import Image
    return np.asarray(Image.open(io.BytesIO(b)).convert("RGB"))


def test_what_the_painter_is_asked_for(T):
    t = T.words({"kind": "talk", "who": "the wolf"})
    assert all(a in t for a in T.AT) and "wolf's mouth is shut" in t and "wide open" in t and "blink" in t and "each of them only once" in t and "No text" in t
    o = T.words({"kind": "once", "a": "the arm hangs", "b": "the arm is halfway up", "c": "the arm points.", "d": ""})
    assert o.index("the arm hangs") < o.index("halfway") < o.index("the arm points") < o.index("eyes are closed") and ".." not in o
    q = T.quiet(["the girl", "the wolf"])
    assert q["kind"] == "little" and all(len(q[k].split()) > 3 and "the girl and the wolf" in q[k] for k in "abcd")


def test_the_camera_stands_nearer_when_a_face_would_be_lost(T):
    assert T.part(1080, 1920) == (0, 0, 1080, 1920) == T.part(1080, 1920, [40, 40, 60, 70], 9)
    x0, y0, x1, y1 = T.part(1080, 1920, [40, 46, 60, 74], 4)
    assert .4 < (x1 - x0) / 1080 < .7 and abs((x1 - x0) / (y1 - y0) - 9 / 16) < .002 and x0 <= 432 and x1 >= 648 and y0 <= 883 and y1 >= 1420
    assert T.part(1080, 1920, [0, 0, 100, 100], 2) == (0, 0, 1080, 1920)                     # who needs the whole picture gets it
    assert T.inside([.25, .25, .75, .75], [50, 50, 60, 60]) == [50, 50, 70, 70] and T.inside([0, 0, .5, .5], [80, 80, 90, 90]) == []


def test_a_sheet_is_cut_where_its_drawings_are(T):
    a = scene()
    four = [moved(a, k) for k in range(4)]
    for gap in (12, 30):
        l = T.cells(paper(four, gap))
        assert len(l) == 4 and len({x.shape for x in l}) == 1 and all(x.min(2).max() < 250 for x in l) and l[0].shape[0] > 455 and l[0].shape[1] > 255
    l = T.cells(paper(four, 0))                                                             # edge to edge, as it was asked for
    assert all(x.shape[0] > 465 for x in l)
    dark = [x.copy() for x in four]
    for x in dark:
        x[400:] = 2                                                                         # the black ground at the foot of a drawing is no line between two
    assert all(x.shape[0] > 465 for x in T.cells(paper(dark, 0)))


def test_only_who_moves_changes(T):
    a = scene(540, 960)
    one, two = moved(a, 0), moved(a, 3, 5, -4)
    p, here, much = T.laid(one, two)
    want = moved(a, 3)
    assert np.abs(p[200:300, 150:220].astype(int) - want[200:300, 150:220]).mean() < 12     # he has come
    assert np.abs(p[225:275, 45:95].astype(int) - want[225:275, 45:95]).mean() < 14         # and isn't in his old place any more
    assert np.array_equal(p[500:900, 60:480], one[500:900, 60:480]) and .002 < much < .2     # the place is the first drawing itself
    assert not here.all() and here[20:-20, 20:-20].all()
    assert T.laid(one, scene(540, 960, 77)) is None                                         # another picture


def test_a_drawing_with_a_mistake_stays_out(T):
    a = scene()
    four = [moved(a, k, k, -k) for k in range(4)]
    r = T.reel(paper(four), 540, 960, "abd")
    assert r["is"] == "abd" and len(r["pics"]) == 3 and all(read(b).shape == (960, 540, 3) for b in r["pics"]) and r["cut"][2] - r["cut"][0] > .9
    four[2] = scene(seed=99)                                                                # the painter went somewhere else: nobody had to say so
    assert T.reel(paper(four), 540, 960)["is"] == "abd"
    four = [scene(seed=70)] + [moved(a, k) for k in (1, 2, 3)]                              # even when it is the first one
    assert T.reel(paper(four), 540, 960)["is"] == "bcd"
    assert T.reel(paper(four), 540, 960, "a") is None and T.reel(paper([a] * 4), 540, 960) is None      # one drawing is no movement, and neither are four times the same
    assert T.enough("talk", "ac") and not T.enough("talk", "bc") and not T.enough("talk", "ad") and T.enough("once", "bcd") and not T.enough("once", "abd") and T.enough("round", "bd") and not T.enough("round", "b")


def test_the_mouth_goes_with_the_voice(T):
    import cine_sound as CS
    n = CS.RATE
    x = np.concatenate([np.sin(np.arange(n) * .09) * np.repeat([.9, .3, .9, .1, .8], n // 5 + 1)[:n], np.zeros(n), np.sin(np.arange(n // 2) * .09) * .9]).astype(np.float32)
    r = {"is": "abcd", "kind": "talk"}
    seq = T.order(r, 4.0, (x, .5), 5)
    at = lambda t: next(k for a, k in reversed(seq) if a <= t + 1e-6)  # noqa: E731
    assert at(.2) in (0, 3) and {at(.5 + k * .1) for k in range(10)} >= {1, 2} and all(at(1.7 + k * .1) in (0, 3) for k in range(7)) and at(3.7) in (0, 3)
    assert any(k == 3 for _, k in seq) and all(b - a > .09 for (a, _), (b, _) in zip(seq, seq[1:]))      # he blinks; no drawing is there for less than a tenth of a second
    assert all(k in (0, 1) for _, k in T.order({"is": "ac", "kind": "talk"}, 4.0, (x, .5), 5)) and {k for _, k in T.order({"is": "abd", "kind": "talk"}, 4.0, (x, .5), 5)} <= {0, 1, 2}
    assert {k for _, k in T.order(r, 6.0, None, 5)} == {0, 3}                                 # nothing is heard: the mouth stays shut, the eyes blink


def test_a_movement_goes_round_and_what_happened_has_happened(T):
    walk = T.order({"is": "abcd", "kind": "round", "fast": True}, 3.0)
    assert [k for _, k in walk[:9]] == [0, 1, 2, 3, 0, 1, 2, 3, 0] and walk[1][0] < .2 and walk[-1][0] < 3
    assert [k for _, k in T.order({"is": "abc", "kind": "round"}, 3.0)][:6] == [0, 1, 2, 1, 0, 1]
    for have in ("abcd", "abc", "acd", "bc", "bcd"):
        s = T.order({"is": have, "kind": "once"}, 4.0)
        assert s[0] == (0.0, 0) and s[-1][0] < 4 and all(b > a for (a, _), (b, _) in zip(s, s[1:]))
        c = have.index("c")
        first = next(t for t, k in s if k == c)
        assert first < 1.8 and all(k in (c, have.find("d")) for t, k in s if t >= first)      # nobody goes back to where he was
    assert all(t < .9 for t, _ in T.order({"is": "abcd", "kind": "once"}, .9))


def test_nothing_is_bent(T, monkeypatch):
    """a straight line stays straight at every moment of every camera, and a shot shows its own drawings and nothing between them"""
    import anim
    import cine as C
    monkeypatch.setattr(anim.Cel, "__init__", lambda *a, **k: pytest.fail("the old way"))
    w, h = 270, 480
    pics = []
    for k in range(3):
        a = np.full((h, w, 3), 40 + 60 * k, np.uint8)
        a[:, 100:170] = 250
        from PIL import Image
        b = io.BytesIO()
        Image.fromarray(a).save(b, "JPEG", quality=95, subsampling=0)
        pics.append(b.getvalue())
    s = {"src": "photo", "file": None, "cam": "", "by": 1.0, "flat": True, "life": 0, "reel": {"pics": pics, "is": "abc", "kind": "round", "seq": [(0.0, 0), (.4, 1), (.8, 2)]}}
    for cam in C.CAMS:
        s["cam"] = cam
        seen = []
        for p in C.picture({"theme": "story", "grade": "film"}, s, w, h, None, 1.2, 12):
            g = p[:, :, 1].astype(int)
            row = [np.flatnonzero(np.abs(np.diff(g[y])) > 40) for y in (30, 240, 450)]
            assert all(len(r) and abs(int(r[0]) - int(row[0][0])) <= 1 for r in row)          # the edge stands at the same place from top to foot
            v = int(g[240, :20].mean())
            seen.append(min(range(3), key=lambda k: abs(v - (40 + 60 * k))))
            assert abs(v - (40 + 60 * seen[-1])) < 14
        assert seen == [0] * 4 + [1] * 4 + [2] * 4
    s["reel"] = None
    from PIL import Image
    s["file"] = Image.fromarray(scene(w, h))
    assert len(list(C.picture({"theme": "story", "grade": "film"}, s, w, h, None, 1.0, 5))) == 5      # who has no drawings is a painting under the camera


def film(n=1, **k):
    from PIL import Image
    a = Image.fromarray(moved(scene(), 0))
    return {"medium": "storybook", "ratio": "9:16", "seed": 1, "cast": [], "scenes": [{"file": a, "secs": 3.0, "see": "the red_girl points", "cast": ["red_girl"], "who": "red_girl", "say": "x", "face": [20, 20, 50, 40], "human": False, **k} for _ in range(n)]}


class Brain:
    def __init__(self, moves, rows):
        self.moves, self.rows, self.asked = moves, list(rows), []

    def __call__(self, parts, n, read):
        t = parts[-1]["text"]
        self.asked.append(t)
        return {"shots": self.moves} if '"shots"' in t else {"rows": self.rows.pop(0)} if self.rows else None


def painter(four=None, have=40):
    g = NS(left=lambda: have, shot=lambda *a: None, asked=[])

    def sheet(words, ratio, refs, seed, plain):
        g.asked.append((words, refs, seed, plain))
        return jpg(four or paper([moved(scene(), k) for k in range(4)]))
    g.sheet = sheet
    return g


ONCE = {"n": 1, "kind": "once", "a": "the red_girl's arm hangs down", "b": "the red_girl's arm is halfway up", "c": "as in the drawing, she points", "d": "", "fast": False, "box": [10, 10, 90, 90], "face": 20, "worth": 3}


@pytest.mark.parametrize("rows,painted,have", [
    ([[{"n": 1, "bad": ""}]], 1, "abcd"),
    ([[{"n": 1, "bad": "d"}]], 1, "abc"),
    ([[{"n": 1, "bad": "c d"}], [{"n": 1, "bad": ""}]], 2, "abcd"),                         # too few are left: once more, with another seed
    ([[{"n": 1, "bad": "acd"}], [{"n": 1, "bad": "abc"}]], 2, ""),
    ([], 1, ""),                                                                            # nobody could look: it stays a painting, and no second sheet is wasted
])
def test_somebody_looks_at_every_drawing_first(T, monkeypatch, rows, painted, have):
    import makhrej as M
    import makhrej_shots as SH
    g, b, p = painter(), Brain([ONCE], rows), film(secs=2.2)                             # 11.0 too short for a second sheet
    monkeypatch.setattr(M, "GPU", g)
    was = p["scenes"][0]["file"]
    SH.drawn(p, b, lambda *_: None, M, {0: []})
    s = p["scenes"][0]
    assert len(g.asked) == painted == len({q[2] for q in g.asked}) and "the red girl's arm is halfway up" in g.asked[0][0] and "red_girl" not in g.asked[0][0] + g.asked[0][3]
    assert "count" in b.asked[1].lower() and "SPEAKS: red girl" in b.asked[0]
    if have:
        assert s["reel"]["is"] == have and s["was"] is was and s["file"].size == was.size and s["reel"]["kind"] == "once" and abs(s["face"][0] - 20) < 6
        import anim
        import toon
        F = {"scenes": [{"src": "photo", "d": 3.0, "reel": dict(s["reel"]), "tr": "cut"}], "voice": []}
        assert toon.ready(F) > 1 and F["scenes"][0]["reel"]["seq"][0] == (0.0, 0) and anim.on_()
    else:
        assert not s.get("reel") and s["file"] is was


def test_who_speaks_gets_a_mouth_and_who_gets_no_answer_breathes(T, monkeypatch):
    import makhrej as M
    import makhrej_shots as SH
    g = painter()
    monkeypatch.setattr(M, "GPU", g)
    talk = {**ONCE, "kind": "talk", "a": "", "b": "", "c": ""}
    p = film(4)
    p["scenes"][1]["who"] = "narrator"                                                      # «talk» for somebody who says nothing here is no answer
    p["scenes"][2]["near"] = True
    p["scenes"][3].update(cast=[], who="narrator")                                          # nobody is there, and nobody said what moves
    b = Brain([talk, {**talk, "n": 2}], [[{"n": 1, "bad": ""}, {"n": 2, "bad": ""}]])
    SH.drawn(p, b, lambda *_: None, M, {0: [], 1: []})
    w = {q[0] for q in g.asked}
    assert len(w) == 2 and sum("mouth is wide open" in x for x in w) == 1 and sum("only all eyes are closed" in x for x in w) == 1
    assert [bool(s.get("reel")) for s in p["scenes"]] == [True, True, False, False] and p["scenes"][0]["reel"]["kind"] == "talk"
    g.asked.clear()
    monkeypatch.setattr(M, "GPU", painter(have=2))                                          # the last of today's paint isn't for this
    q = film()
    SH.drawn(q, b, lambda *_: None, M, {0: []})
    assert not M.GPU.asked and not q["scenes"][0].get("reel")
    assert SH.told([(1, p["scenes"][0]["file"], "x")], lambda *a: {"shots": [None, 3, {"n": "x"}, {"n": 1, "kind": "round", "a": "only one"}, {"n": 7, "kind": "talk"}]}, M) == {}


def test_a_long_film_finds_its_drawings_again(T, monkeypatch, tmp_path):
    import makhrej as M
    import saga
    a = film()["scenes"][0]["file"]
    K, K2 = ({"keys": {0: {"file": a}}} for _ in range(2))
    r = {"book": {"secs": 120, "shots": [{"see": "the red_girl points", "on": [{"id": "red_girl"}], "who": "narrator", "say": "x", "d": 4.0}]}, "plan": {"ratio": "9:16", "seed": 4, "cast": []}}
    g = painter()
    monkeypatch.setattr(M, "GPU", g)
    assert saga.alive(r, K, lambda *_: None, Brain([ONCE], [[{"n": 1, "bad": "d"}]]), M, tmp_path) == 3 and len(g.asked) == 1
    assert saga.alive(r, K2, lambda *_: None, Brain([], []), M, tmp_path) == 3 and len(g.asked) == 1
    assert K2["keys"][0]["reel"]["pics"] == K["keys"][0]["reel"]["pics"] and json.dumps(K2["keys"][0]["reel"]["is"]) == '"abc"' and not list(tmp_path.rglob("*.part*"))
    s = saga.Shot(K2, {"size": "key", "n": 0, "d": 4.0, "v0": .3}, 270, 480, {}, None, None, 5)
    assert type(s.key).__name__ == "Flip" and len({k for _, k in s.key.seq}) == 3


def test_the_maker_of_films_rests(monkeypatch):
    """it melted small faces: only who asks for it gets it, and nothing of it is brought"""
    import living
    monkeypatch.delenv("LIVING", raising=False)
    assert not living.on_()
    monkeypatch.setenv("LIVING", "on")
    assert living.on_()


def test_without_the_engine_for_fine_lines_a_film_is_still_made(monkeypatch):
    import enhance
    import toon
    asked = []

    def gone():
        asked.append(1)
        raise OSError("no net")
    monkeypatch.setattr(enhance, "ensure_models", gone)
    monkeypatch.setattr(toon, "_off", [0.0])
    a = scene(90, 160)
    assert toon.finer(a, 360, 640).shape == (640, 360, 3) and toon.finer(a, 45, 80).shape == (80, 45, 3) and len(asked) == 1      # asked once, not at each of sixty drawings


def test_who_speaks_keeps_one_body(T):
    """a sheet of the real painter gave the girl a third hand in two of the four drawings; her head was good in all of them"""
    a = scene()
    four = []
    for k in range(4):
        x = moved(a, 0)
        x[60:130, 110:170] = (235, 200, 170)                                                # her head, and her mouth in it, more and more open
        x[100:104 + 6 * k, 128:152] = (120, 20, 20)
        if k < 2:
            x[300:340, 60:110] = (250, 210, 180)                                            # a hand too many
        four.append(x)
    head = [110 / 270 * 100, 60 / 480 * 100, 170 / 270 * 100, 130 / 480 * 100]
    r = T.reel(paper(four), 540, 960, "cd", "talk", "abcd", head)
    assert r["is"] == "abcd"
    l = [read(b).astype(int) for b in r["pics"]]
    for x in l:
        assert np.abs(x[590:700, 110:230] - l[2][590:700, 110:230]).mean() < 4               # one body, the good one
    assert np.abs(l[0][200:260, 250:310] - l[2][200:260, 250:310]).max() > 60                # and his mouth opens
    assert T.reel(paper(four), 540, 960, "", "talk", "abcd", head) is None                   # no good body at all
    assert T.reel(paper(four), 540, 960, "cd", "talk")["is"] == "cd"                         # nobody said where his head is: only whole drawings


def test_an_evening_stays_an_evening(T):
    from PIL import Image
    a = scene()
    dusk = Image.fromarray((a * np.array([.45, .4, .62])).astype(np.uint8))
    l = T.toned([moved(a, k) for k in range(4)], dusk)
    was, now, want = a.mean((0, 1)), np.mean([x.mean((0, 1)) for x in l], 0), np.asarray(dusk).mean((0, 1))
    assert np.abs(now - want).sum() < .62 * np.abs(was - want).sum() and now[2] > now[0]
    assert np.abs(l[0][420:, :40].astype(int) - l[3][420:, :40]).max() <= 2                   # the same step for all: nothing flickers


def test_a_crooked_page_leaves_no_paper(T):
    from PIL import Image
    im = paper([moved(scene(), k) for k in range(4)], 14)
    im = im.rotate(.9, Image.BICUBIC, fillcolor=(250, 250, 248))
    l = T.cells(im)
    assert len({x.shape for x in l}) == 1 and abs(l[0].shape[1] / l[0].shape[0] - im.width / im.height) < .006 and l[0].shape[0] > 420
    for x in l:
        w = (x.min(2) > 218) & (x.max(2).astype(int) - x.min(2) < 28)
        assert w[:, :1].mean() < .4 and w[:, -1:].mean() < .4 and w.mean() < .03


def test_a_blink_is_the_same_drawing_with_closed_eyes(T):
    a = scene()
    four = [moved(a, k) for k in range(3)]
    four.append(moved(a, 2))
    four[3][230:420, 60:200] = (40, 90, 200)                                                # the painter let him stand differently in it
    r = T.reel(paper(four), 540, 960, "abcd", "once")
    assert r["is"] == "abcd" and .07 < r["off"] < .5 and T.reel(paper(four), 540, 960, "abcd", "round")["off"] == 0
    s = T.order({**r, "kind": "once"}, 5.0)                                                  # no twitch of a tenth of a second: he stands so for a while, and comes back
    d = [(b - a) for (a, k), (b, _) in zip(s, s[1:]) if k == 3]
    assert len(d) >= 2 and min(d) > .35 and s[-1][1] == 2 and [k for _, k in s[:4]] == [0, 1, 2, 3]
    four[3][20:460, 8:262] = (40, 90, 200)                                                # another picture altogether
    assert "d" not in (T.reel(paper(four), 540, 960, "abcd", "once") or {"is": ""})["is"]


@pytest.mark.parametrize("first,second,painted,have", [("cd", "", 2, "abcd"), ("cd", "abcd", 2, "ab"), ("d", "", 1, "abc"), ("cd", "bcd", 2, "ab")])
def test_a_movement_of_two_drawings_gets_a_second_try_and_waits(T, monkeypatch, first, second, painted, have):
    import makhrej as M
    import makhrej_shots as SH
    g, p = painter(), film(secs=2.2)
    monkeypatch.setattr(M, "GPU", g)
    walk = {**ONCE, "kind": "round", "d": "she stands as at the beginning"}
    SH.drawn(p, Brain([walk], [[{"n": 1, "bad": first}], [{"n": 1, "bad": second}]]), lambda *_: None, M, {})
    assert len(g.asked) == painted and p["scenes"][0]["reel"]["is"] == have


def test_the_eye_says_where_the_head_is():
    import makhrej_shots as SH
    from PIL import Image
    im = Image.new("RGB", (90, 160))
    M = NS(_img=lambda b: {"text": ""})
    ask = lambda x: lambda *a: {"rows": [{"n": 1, "bad": "ab", **x}]}  # noqa: E731
    one = lambda x: SH.right([(1, im, [im] * 4, "he speaks")], ask(x), M)[1]  # noqa: E731
    assert one({"head": [30, 10, 60, 35], "heads": "ABC"}) == {"have": "cd", "head": [30, 10, 60, 35], "heads": "abc"}
    for x in ({}, {"head": [], "heads": "abcd"}, {"head": [60, 10, 30, 35], "heads": "abcd"}, {"head": [0, 0, 100, 100], "heads": "abcd"}, {"head": "here", "heads": None}, {"head": [1, 2, True, "x"]}):
        assert one(x) == {"have": "cd", "head": None, "heads": ""}


def test_only_as_much_is_cut_as_there_is_nothing_to_show(T):
    m = np.ones((960, 540), bool)
    assert T.whole(m) == (0, 0, 1, 1)
    m[:, :17], m[:10] = False, False                                                        # a narrow strip at the left: until now it made the half of a picture go
    x0, y0, x1, y1 = T.whole(m)
    assert .03 <= x0 < .045 and .01 <= y0 < .02 and x1 == y1 == 1
    a = scene()
    four = [moved(a, 0), moved(a, 1, 4, 2), moved(a, 2, -5, 3), moved(a, 3, 0, 90)]           # the last one lies far away
    r = T.reel(paper(four), 540, 960)
    assert r["is"] == "abc" and r["cut"][2] - r["cut"][0] > .93


def test_what_is_shown_is_as_the_painter_drew_it(T):
    """a nose was bent to lie better on the one before it: now a drawing is laid as a whole, or along an edge where both look alike, and is never bent or mixed inside"""
    a = scene(540, 960)
    one, two = a.copy(), a.copy()
    one[200:700, 120:420] = (200, 150, 120)
    two[200:700, 120:420] = (200, 150, 120)
    for y in range(230, 670, 40):
        one[y:y + 12, 150:390] = (40, 30, 30)
        for x in range(150, 390):                                                          # the same lines, now running down to the right
            two[y + (x - 150) // 10:y + (x - 150) // 10 + 12, x] = (40, 30, 30)
    p, here, much = T.laid(one, two)
    assert np.abs(p[215:690, 130:410].astype(int) - two[215:690, 130:410]).max() < 12 and here.all() and much > .02
    assert np.abs(p[800:, :].astype(int) - one[800:, :]).max() < 6


def test_the_scissors_go_where_nothing_is_cut_through(T):
    raw = np.zeros((960, 540), np.float32)
    raw[300:330, 100:440] = 80                                                             # a collar that lies differently, just under the head
    m = T.scissors(raw, [35, 12, 65, 30])
    assert m[200, 270] == 1 and m.mean() < .2 and not m[700].any()
    ring = m - __import__("cv2").erode(m, np.ones((3, 3), np.uint8))
    assert (raw[ring > 0] > 40).mean() < .15                                               # around it, or over it, not along it
    assert T.scissors(raw, [0, 0, 100, 40]).any() and T.scissors(raw, [95, 95, 100, 100]).any()


def test_when_a_jump_comes_out_badly_the_faces_still_live(T, monkeypatch):
    import makhrej as M
    import makhrej_shots as SH
    g, p = painter(), film()
    monkeypatch.setattr(M, "GPU", g)
    SH.drawn(p, Brain([ONCE], [[{"n": 1, "bad": "abd"}], [{"n": 1, "bad": ""}]]), lambda *_: None, M, {})
    assert len(g.asked) == 2 and "halfway up" in g.asked[0][0] and "halfway up" not in g.asked[1][0] and "the red girl exactly as in reference image 1, only all eyes are closed" in g.asked[1][0]
    r = p["scenes"][0]["reel"]
    assert r["kind"] == "little" and r["is"] == "abcd"
    s = T.order(r, 6.0, None, 4)
    assert {k for _, k in s} == {0, 1, 2, 3} and all(b > a for (a, _), (b, _) in zip(s, s[1:])) and all(b - a < .14 for (a, k), (b, _) in zip(s, s[1:]) if k == 2)
    assert T.order({"is": "c", "kind": "little"}, 2.0) and T.order({"is": "ab", "kind": "little"}, .5) == [(0.0, 0)]


def test_drawings_without_a_line_are_cut_where_one_ends(T):
    a = [moved(scene(), k) for k in range(4)]
    for x in a:
        x[:60], x[-60:] = (90, 200, 250), (12, 10, 9)                                       # light above, dark below
    im = np.vstack([np.hstack(a[:2]), np.hstack([x[20:] for x in a[2:]])])                  # the painter drew the lower two a little smaller: the middle of the page is not where they begin
    from PIL import Image
    l = T.cells(Image.fromarray(im))
    assert len({x.shape for x in l}) == 1 and all(x[:12].mean() > 150 for x in l)           # nobody has a strip of his neighbour over his head


@pytest.mark.parametrize("rows,secs,have,then", [([[{"n": 1, "bad": ""}], [{"n": 1, "bad": ""}]], 4.0, 8, True), ([[{"n": 1, "bad": ""}], [{"n": 1, "bad": "a b c d"}], [{"n": 1, "bad": "a b c d"}]], 4.0, 4, False), ([[{"n": 1, "bad": ""}], [{"n": 1, "bad": ""}]], 2.2, 4, False)])
def test_a_long_shot_goes_on_with_a_second_sheet(T, monkeypatch, rows, secs, have, then):
    """11.0 a shot lasts four seconds and its movement was over after one"""
    import makhrej as M
    import makhrej_shots as SH
    import toon
    g, b, p = painter(), Brain([ONCE], rows), film(secs=secs)
    monkeypatch.setattr(M, "GPU", g)
    SH.drawn(p, b, lambda *_: None, M, {0: []})
    r = p["scenes"][0]["reel"]
    assert len(r["pics"]) == have and bool(r.get("then")) == then
    if then:
        assert len(g.asked) == 2 and g.asked[1][1] != g.asked[0][1] and "JUST HAPPENED" in b.asked[2]      # the painter sees the last drawing of the first sheet
        F = {"scenes": [{"src": "photo", "d": 4.0, "reel": dict(r), "tr": "cut"}], "voice": []}
        assert toon.ready(F) >= 6 and max(k for _, k in F["scenes"][0]["reel"]["seq"]) >= 6
