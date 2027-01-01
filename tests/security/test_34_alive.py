"""10.7 The voice of the street, movement that is really drawn, and films that stand in the owner's own Telegram chat. No engine, no key, no network: played ears, played voices, a played chat."""
import io
import re
import subprocess
import zipfile

import numpy as np
import pytest


# ------------------------------------------------------------------ the voice
def test_only_signs_are_put_on_the_words():
    import human as H
    says = {0: "وين ماشية وحدك؟", 1: "الذيب جرى من الثنية.", 2: "عندي 3 تفاحات."}
    asked = []

    def ask(p, n, k):
        asked.append(p[0]["text"])
        return {"lines": [{"n": 1, "t": "وِينْ مَاشْيَة وَحْدِكْ؟"}, {"n": 2, "t": "القطُّوس رَاقِدْ فُوقْ الحِيطْ."}, {"n": 3, "t": "عَنْدِي ثْلَاثَة تُفَّاحَاتْ."}, {"n": 99, "t": "x"}, "rubbish"]}
    got = H.vowels(says, ask)
    assert got[0] == "وِينْ مَاشْيَة وَحْدِكْ؟" and got[2] == "عَنْدِي ثْلَاثَة تُفَّاحَاتْ."
    assert got[1] == says[1] and len(asked) == 2                                                            # other words: refused, asked once more, then left alone
    assert H.vowels(says, lambda *a: None) == says and H.vowels(says, None) == says


def tone(secs):
    return (np.sin(np.arange(int(secs * 24000)) * .06) * .4).astype(np.float32)


def test_what_is_said_twice_is_cut_off():
    import human as H
    ear = lambda x: [[.1, .5, "وين"], [.5, 1.0, "ماشية"], [1.0, 1.6, "وحدك"], [1.9, 2.4, "ماشية"], [2.4, 3.0, "وحدك"]]  # noqa: E731
    s, x = H.judged(tone(3.2), "وين ماشية وحدك؟", ear)
    assert s > .95 and 1.55 < len(x) / 24000 < 1.9
    s, x = H.judged(tone(3.2), "وين ماشية وحدك؟", lambda x: [[0, 1, "حاجة"], [1, 2, "أخرى"]])
    assert s < .4 and len(x) / 24000 > 3                                                                    # it isn't what was written: nothing is cut, it is said again
    assert H.judged(tone(1), "وين", lambda x: None)[0] == .5


def test_a_bad_line_is_said_again_and_nobody_changes_his_voice(tmp_path, monkeypatch):
    import human as H
    monkeypatch.setattr(H, "KEEP", tmp_path)
    said = []

    def spoken(jobs, most, on, n):
        for j in jobs:
            said.append((j["i"], j["seed"], j["voice"]))
            with open(j["out"], "wb") as f:
                np.save(f, tone(1.0 + j["i"] * .1 + .01 * j["seed"]))

    def ear(x):
        n = round((len(x) / 24000 - 1.0) * 100)
        i, seed = n // 10, 0
        for k in (21, 28, 35):
            if (n - k) % 10 < 2 and 0 <= (n - k) // 10 < 4:
                i, seed = round((n - k) / 10), k
                break
        words = ["وين ماشية", "نمشي للدار", "الريح قوية", "اسكت توا"][i].split()
        if i == 1 and seed == 21 or i == 3:                                                                 # the second is understood the second time, the fourth never
            words = ["زززز"]
        return [[k * .3, k * .3 + .3, w] for k, w in enumerate(words)]
    L = [{"i": 0, "who": "a", "voice": "F2", "say": "وين ماشية", "how": "happy"}, {"i": 1, "who": "a", "voice": "F2", "say": "نمشي للدار", "how": ""},
         {"i": 2, "who": "b", "voice": "M5", "say": "الريح قوية", "how": ""}, {"i": 3, "who": "b", "voice": "M5", "say": "اسكت توا", "how": "shouts"}]
    g = H.perform(L, "ar", True, None, ear=ear, spoken=spoken)
    assert set(g) == {0, 1}, "one line of the second voice can't be understood: all of that voice stays with the server's old one"
    assert (1, 28, "F2") in said and (0, 28, "F2") not in said
    n = len(said)
    H.perform(L[:2], "ar", True, None, ear=ear, spoken=spoken)
    assert len(said) == n, "what was spoken once is kept"
    assert all(np.abs(x).max() < 1 for x in g.values())


def test_one_cry_that_nobody_can_read_takes_nobody_his_voice():
    import human as H
    l = [{"i": i, "voice": v, "say": t} for i, (v, t) in enumerate([("M2", "وين الساعة جيبولي الساعة"), ("M2", "برشا نسيت أقرب الناس ليك"), ("M2", "دقيقة أخرى يا نور"), ("M2", "لا لا"), ("F2", "خويا مازال وحدو"), ("F2", "سيب خويا الساعة عندي")])]
    assert H.given_up(l, {0: .8, 1: .7, 2: .6, 3: .1, 4: .9, 5: .9}) == set()
    assert H.given_up(l, {0: .8, 1: .1, 2: .2, 3: .1, 4: .9, 5: .9}) == {"M2"}
    assert H.given_up(l, {0: .8, 1: .7, 2: .6, 3: .5, 4: .9}) == {"F2"}                                       # a line that never came: nobody changes his voice in the middle


def test_it_stays_off_without_its_engine(monkeypatch):
    import actor
    import human as H
    import living as L
    assert not H.ready() and not L.on_()                                                                    # conftest.py: the tests bring nothing
    monkeypatch.setattr(H, "soon", lambda: pytest.fail("it brings three gigabytes"))
    got = {0: tone(1)}
    assert actor.instead(got, [{"say": "Hello"}], lambda i: ("a", "F2", 1.0), {"lang": "en", "hard": {"secs": 0}, "kind": "story"}, {}, lambda t: None) is got


def test_ten_invented_speakers():
    import human as H
    with np.load(H.HERE / "human_voices.npz", allow_pickle=False) as z:
        for v in H.VOICES:
            assert z[v + ".who"].shape == (1, 256) and z[v + ".mel"].shape[2] == 80 and z[v + ".emb"].shape == (1, 192) and all(np.isfinite(z[f"{v}.{k}"].astype(float)).all() for k in ("who", "mel", "emb"))
    assert [H.feel(x) for x in ("she whispers", "FURIOUS, shouting", "trembling", "", "a sly smile")] == ["whisper", "angry", "afraid", "calm", "sly"]


# ------------------------------------------------------------------ the movement
def test_the_maker_sees_who_acts():
    import living as L
    for W, H, box in ((1080, 1920, [400, 500, 700, 1300]), (1920, 1080, [100, 200, 500, 1000]), (1024, 1024, [0, 0, 1024, 1024]), (1080, 1920, [900, 1700, 1080, 1920]), (300, 500, [10, 10, 40, 40])):
        (a, b, c, d), (w, h) = L.around(box, W, H)
        assert 0 <= a < c <= W and 0 <= b < d <= H and w % 32 == 0 and h % 32 == 0 and w * h <= L.AREA * 1.02
        assert a <= box[0] and b <= box[1] and c >= box[2] and d >= box[3], "nothing of him is cut off"
        assert (c - a) >= W * .49 or (d - b) >= H * .49
    t = L.words_for({"see": "a girl on a path", "then": {"what": "she lifts her arm"}}, "storybook", True)
    assert "she lifts her arm" in t and "same person" in t and "head stays" in t and "storybook" in t
    assert "jaw opens" in L.words_for({"see": "a wolf", "talks_as": "wolf"}, "anime")
    assert [L.length(d) for d in (1.4, 2.2, 6, 20)] == sorted(L.length(d) for d in (1.4, 2.2, 6, 20)) and L.length(20) == L.LONG[-1]


def test_small_faces_keep_their_eyes():
    """only the part that moves is drawn, a small face gets a larger picture, and one that is lost anyway isn't drawn"""
    import living as L
    import makhrej_shots as SH
    W, H = 1080, 1920
    whole, near = L.around([0, 0, W, H], W, H, face=60), L.around([350, 800, 750, 1600], W, H, .04, face=60)
    for (a, b, c, d), (w, h) in (whole, near):
        assert w % 32 == 0 == h % 32 and w * h <= L.AREA * 1.64 and abs((c - a) / (d - b) / (w / h) - 1) < .004 and 0 <= a and 0 <= b and c <= W and d <= H
    assert 60 * near[1][1] / (near[0][3] - near[0][1]) > 28 > 60 * 512 / H and L.around([0, 0, W, H], W, H) == ([0, 0, W, H], (288, 512))
    assert SH.where({"box": [10, 20, 60, 90.5], "face": 5}) == {"box": [10, 20, 60, 90.5], "face": 5.0}
    for x in ({}, {"box": [1, 2, 3], "face": 0}, {"box": [50, 0, 40, 90], "face": "7"}, {"box": [0, 0, 3, 3]}, {"box": "all", "face": True}, {"box": [0, 0, None, 9]}):
        assert SH.where(x) == {}
    assert SH.where({"box": [-20, 0, 140, 90]})["box"] == [0, 0, 100, 90]


def test_the_drawings_follow_the_clock():
    import anim
    for n, d, twos in ((49, 4.0, False), (65, 2.7, False), (49, 6.0, True), (25, 1.5, True)):
        p = anim.timed(n, d, .2, twos)
        assert p[0] == (0.0, 0) and all(a[0] < b[0] and a[1] <= b[1] for a, b in zip(p[1:], p[2:])) and p[-1][0] < d and max(k for _, k in p) <= n
        assert not twos or len(p) <= d * 12 + 2
        q = anim.timed(n // 2 + 4, d + 3, .2, twos, True)                                                       # a quiet one goes back the way it came, and never stands
        assert all(x[0] < y[0] and abs(x[1] - y[1]) <= 2 for x, y in zip(q[1:], q[2:])) and q[-1][0] > d + 2.8 and max(k for _, k in q) == n // 2 + 4 and min(k for _, k in q[1:]) == 1
    assert anim.good(73, 1, False) == 73 and anim.good(73, .4, True) == 29 and anim.good(73, .4, False) == 0 == anim.good(73, .8, True, True) == anim.good(41, .2, True) and anim.good(73, .6, False) == 44


def test_a_moving_shot_changes_only_its_own_part(tmp_path, monkeypatch):
    import cv2
    from PIL import Image

    import anim
    import living as L
    ff = __import__("media").ff()
    W, H = 540, 960
    a = np.full((H, W, 3), 90, np.uint8)
    a[::40], a[:, ::40] = 140, 140
    f = tmp_path / "m.mp4"
    p = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "270x480", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(f)], stdin=subprocess.PIPE)
    for k in range(25):
        q = a[240:720, 135:405].copy()
        cv2.circle(q, (60 + k * 6, 240), 30, (220, 60, 40), -1)
        p.stdin.write(q.tobytes())
    p.stdin.close()
    assert p.wait() == 0 and len(L.pictures(f)) == 25
    monkeypatch.setattr(L, "on_", lambda: True)
    monkeypatch.setattr(L, "wait", lambda on, most=0: True)
    asked = []

    def make(todo, on, most=None, ff=None):
        asked.extend(todo)
        return {q["i"]: {"film": str(f), "box": [135, 240, 405, 720], "n": 25, "heads": [None] * 25} for q in todo}
    monkeypatch.setattr(L, "make", make)
    sc = [{"src": "photo", "file": Image.fromarray(a), "depth": None, "d": 3.0, "who": "narrator", "cast": ["girl"], "see": "a girl", "face": [], "human": False},
          {"src": "photo", "file": Image.fromarray(a), "depth": None, "d": 3.0, "who": "narrator", "cast": [], "see": "an empty road", "face": [], "human": False}]
    F = {"scenes": sc, "voice": [], "cut": 0, "dur": 6.0}
    monkeypatch.setattr(anim.C, "times", lambda F: [(0, 3.0, 0), (3.0, 6.0, 0)])
    assert anim.moves(F) == 15 and [q["i"] for q in asked] == [0] and "act" not in sc[1], "a road without anybody keeps its camera"
    c = anim.Cel({**sc[0], "life": 1.0}, W, H, "film", 3.0)
    at = {t: (c._drawing(t), c.a.copy())[1] for t in (0.0, .8, 1.6)}
    rows, cols = c.part
    out = np.ones(at[0.0].shape[:2], bool)
    out[rows, cols] = False
    assert (at[.8][out] == at[0.0][out]).all() and np.abs(at[1.6][~out].astype(int) - at[.8][~out]).max() > 60


# ------------------------------------------------------------------ the owner's chat
@pytest.fixture
def base(B, monkeypatch):
    import shutil

    import chatdb
    import filmbase
    shutil.rmtree(chatdb.ROOT, ignore_errors=True)
    chatdb._ix.clear()
    chatdb._wait.clear()
    sent = []
    monkeypatch.setenv("FILMBASE", "on")
    monkeypatch.setattr(chatdb, "send", lambda uid, a, *x: sent.append((uid, a)))
    monkeypatch.setitem(chatdb.bridge, "v", 4)
    monkeypatch.setattr(filmbase, "person", lambda: 77)
    filmbase._out.clear()
    yield filmbase, chatdb, sent
    shutil.rmtree(chatdb.ROOT, ignore_errors=True)
    chatdb._ix.clear()
    chatdb._wait.clear()


def project():
    from PIL import Image
    r = np.random.default_rng(2)
    im = Image.fromarray(np.repeat(np.repeat(r.integers(0, 255, (24, 14, 3)).astype(np.uint8), 8, 0), 8, 1))
    x = tone(1.0)
    return {"id": "m123", "at": 5.5, "plan": {"scenes": [{"file": im, "depth": r.uniform(0, 1, (90, 60)).astype(np.float32), "box": (1, 2.5), "say": "أهلا"}], "faces": {"girl": b"\xff\xd8abc"}},
            "F": {"scenes": [{"file": im}], "voice": [(0.5, x, 0)]}, "voices": {0: (x, .3)}, "board": b"jpg", "none": None, "ok": True, "title": "ليلى"}


def test_a_project_comes_back_as_it_was(base):
    fb, D, sent = base
    r = project()
    b = fb.freeze(r)
    q = fb.thaw(b)
    assert q["title"] == "ليلى" and q["plan"]["scenes"][0]["box"] == (1, 2.5) and q["plan"]["faces"] == r["plan"]["faces"] and list(q["voices"]) == [0] and q["none"] is None and q["ok"] is True
    assert q["plan"]["scenes"][0]["file"] is q["F"]["scenes"][0]["file"], "one painting is one painting"
    assert np.abs(q["voices"][0][0] - r["voices"][0][0]).max() < 1e-3 and np.abs(q["plan"]["scenes"][0]["depth"] - r["plan"]["scenes"][0]["depth"]).max() < 1e-2
    with pytest.raises(TypeError):
        fb.freeze({"a": object()})
    assert {i.filename.rsplit(".", 1)[1] for i in zipfile.ZipFile(io.BytesIO(b)).infolist()} <= {"json", "jpg", "png", "flac", "npz", "bin"}
    # to the chat and back, after this server has forgotten its disk
    assert fb.keep("r-m123", b, title="ليلى", going=0)
    assert not sent and D.pack(77) and any("taswira-data-" in str(a) for _, a in sent)
    assert [k for k, _, _ in fb.there("r-")] == ["r-m123"] and not fb.there("l-")
    assert D.view(77) == {}, "the app's list of projects isn't filled with it"
    assert fb.bring("r-m123", 1) == b and fb.bring("r-m9", 1) is None
    fb.mark("r-m123", going=99, tries=1)
    assert fb.there("r-")[0][1]["going"] == 99


def test_the_pieces_of_a_film_wait_for_each_other(base):
    fb, D, sent = base
    fb.keep("l-one", b"x" * 900)
    D._wait[77]["t"] -= 60
    D.tick(True)
    assert not sent, "twenty shots aren't twenty messages"
    fb.keep("l-two", b"y" * 900)
    D._wait[77]["t"] -= 300
    D.tick(True)
    assert len({str(a) for _, a in sent if "taswira-data-" in str(a)}) == 1 and len(fb.there("l-")) == 2


def test_a_folder_goes_and_comes(base, tmp_path):
    fb, D, _ = base
    a, b = tmp_path / "a", tmp_path / "b"
    (a / "kit").mkdir(parents=True)
    b.mkdir()
    (a / "kit" / "p.jpg").write_bytes(b"painting")
    (a / "c00.mp4").write_bytes(b"chapter")
    (a / "c01.half").write_bytes(b"not whole")
    assert fb.folder("s-m1", a) == 1 and fb.folder("s-m1", a) == 0
    (a / "c01.mp4").write_bytes(b"chapter two")
    assert fb.folder("s-m1", a) == 1
    D.pack(77)
    assert fb.folder_back("s-m1", b, 5) == 3 and (b / "kit" / "p.jpg").read_bytes() == b"painting" and not (b / "c01.half").exists()
    assert fb.folder("s-m1", b) == 0, "what came from there doesn't go there again"
    bad = io.BytesIO()
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("../out.txt", "x")
        z.writestr("/abs.txt", "x")
    assert fb.unpack(bad.getvalue(), b) == 0 and not (tmp_path / "out.txt").exists()


def test_nobody_puts_the_servers_own_kind(api, B, monkeypatch):
    monkeypatch.setattr(B, "bridge_ok", lambda: True)
    monkeypatch.setattr(B, "chat_person", lambda *a: 77)
    r = api.post("/db/put", data={"init_data": "x", "id": "w-r-m1", "kind": "w", "sha": "0" * 64}, files={"file": ("a", b"abc")})
    assert r.status_code == 400


def test_the_film_goes_on_after_the_server_slept(base, monkeypatch):
    import time

    import makhrej_bot as MB
    fb, D, _ = base
    fb.keep("r-m123", fb.freeze(project()), going=0)
    D.pack(77)
    said, started = [], []
    monkeypatch.setattr(MB, "made", {})
    monkeypatch.setattr(MB, "jobs", {})
    monkeypatch.setattr(MB, "_last", {})
    monkeypatch.setitem(MB.W, "tell", lambda cid, t, *a: said.append(t))
    monkeypatch.setattr(MB, "film", lambda i, done: started.append(i))
    MB.back()
    assert "m123" in MB.made and MB._last[77] == "m123" and not started and not said                        # it wasn't being made: it is only there again
    MB.made.clear()
    fb.mark("r-m123", going=int(time.time()) - 60)
    MB.back()
    assert started == ["m123"] and len(said) == 1 and fb.there("r-")[0][1]["tries"] == 1
    fb.mark("r-m123", tries=3)
    MB.made.clear()
    MB.back()
    assert started == ["m123"], "three times are enough"
    MB.made.clear()
    told = []
    assert MB._fetching("m123", told.append) and told and not MB._fetching("m999", told.append)


# ------------------------------------------------------------------ what is brought
def test_everything_that_is_brought_is_written_down():
    import pkgs
    import weights
    lines, _ = pkgs.PINS["human"]
    assert all(re.fullmatch(r"[\w.-]+==[\w.]+ --hash=sha256:[0-9a-f]{64}", x) for x in lines) and {x.split("==")[0] for x in lines} >= {"transformers", "diffusers", "chatterbox-tts", "resemble-perth"}
    for n in ("human", "living", "living-words", "living-speller"):
        repo, rev, files = weights.FILES[n]
        assert re.fullmatch(r"[0-9a-f]{40}", rev) and all(re.fullmatch(r"[0-9a-f]{64}", h) and f.endswith((".safetensors", ".json")) for f, h in files.items())      # no file that could run something


def test_every_moving_picture_is_looked_at(monkeypatch):
    import draw
    import living as L
    film = [np.zeros((32, 32, 3), np.uint8) for _ in range(9)]
    film[6] += 255
    monkeypatch.setattr(L, "pictures", lambda f: film)
    monkeypatch.setattr(draw, "indecent", lambda im: .1)
    assert L.decent("x")
    monkeypatch.setattr(draw, "indecent", lambda im: .9 if np.asarray(im).max() > 0 else .1)
    assert not L.decent("x")

    def broken(im):
        raise RuntimeError("no eye")
    monkeypatch.setattr(draw, "indecent", broken)
    assert not L.decent("x")                                                                                # nobody could look: it isn't shown


def test_somebody_says_what_moves(monkeypatch):
    """who stays in his place ends where he began; who walks doesn't; what the brain doesn't say is read out of the picture's own sentence"""
    from PIL import Image

    import living as L
    import makhrej as M
    import makhrej_shots as SH
    monkeypatch.setattr(L, "on_", lambda: True)
    im = Image.new("RGB", (90, 160))
    base = {"cast": ["girl"], "file": im, "secs": 3.0, "say": "x", "face": [], "human": False}
    p = {"scenes": [{**base, "see": "a girl on a path", "who": "narrator"}, {**base, "see": "a wolf_one in bed", "who": "wolf_one", "cast": ["wolf_one"]}, {**base, "cast": [], "see": "an empty road", "who": "narrator"}],
         "people": {}, "cast": []}
    asked = []

    def ask(parts, *a):
        asked.append(parts[-1]["text"])
        return {"shots": [{"n": 1, "go": "The girl walks towards us, her legs step in turn, the basket swings at her side.", "stays": False}, {"n": 2, "go": "short", "stays": True}, {"n": 9, "go": "x " * 9, "stays": True}, "rubbish"]}
    SH.going(p, ask, lambda t: None, M, {0: [], 1: []})
    a, b, c = p["scenes"]
    assert a["go"]["stays"] is False and "go" not in b and "go" not in c and "TALKS: wolf one" in asked[0] and "3. " not in asked[0]
    assert not L.stays(a) and L.stays(b) and not L.stays({"see": "the girl runs home"}) and not L.stays({"see": "the wolf leaps", "go": None})
    t = L.words_for(a, "storybook")
    assert t.startswith("The girl walks towards us") and "breath" not in t
    assert "goes on the way a real body" in L.words_for({"see": "the wolf runs"}, "anime") and "breath" in L.words_for({"see": "a wolf sleeps"}, "anime")


def test_a_movement_that_melts_is_not_used(monkeypatch):
    """somebody says until where it is good"""
    from PIL import Image

    import makhrej as M
    import makhrej_shots as SH
    im = Image.new("RGB", (90, 160))
    monkeypatch.setattr(SH, "moments", lambda f, n, first: [im] * n)
    l = [(i, im, "x.mp4", "he walks") for i in (2, 5, 7, 8, 11)]
    n = []

    def ask(parts, *a):
        n.append(parts[-1]["text"])
        return {"shots": [{"n": 5, "until": "none", "why": "two heads"}, {"n": 7, "until": "e"}, {"n": 8, "until": "c"}, {"n": 11, "until": "z"}, {"n": 99, "until": "a"}, None]}
    assert SH.watched(l, ask, M) == {5: 0, 7: 1, 8: .6} and len(n) == 2                                     # three to a sheet; a number that isn't on it means nothing
    assert SH.watched(l, lambda *a: None, M) == {}


def test_people_stay_who_they_are(tmp_path, monkeypatch):
    """without a second painting the first one stands beside the shot once more, after its end; what must not be shown isn't, and nothing half made stays behind"""
    from PIL import Image

    import enhance
    import living as L
    monkeypatch.setattr(L, "KEEP", tmp_path)
    for k in ("ready", "fits"):
        monkeypatch.setattr(L, k, lambda *a: True)
    monkeypatch.setattr(enhance, "ensure_models", lambda *a, **k: None)
    monkeypatch.setattr(L, "decent", lambda f: "bad" not in str(f))
    made = []
    monkeypatch.setattr(L, "grown", lambda film, first, last, out, *a, **k: (made.append(last is None), out.write_bytes(b"film"), {"n": 33, "heads": []})[-1])
    jobs = []

    def child(job, most, on):
        jobs.append(job)
        yield {"maker": 1}
        for n, s in enumerate(job["shots"]):
            yield {"done": s["key"], "file": "bad" if n == 2 else "good"}
    monkeypatch.setattr(L, "_child", child)
    im = [Image.fromarray((np.random.default_rng(n).random((160, 90, 3)) * 255).astype(np.uint8)) for n in range(4)]
    base = {"box": None, "face": None, "words": "he walks", "d": 2.0}
    got = L.make([{**base, "i": 3, "first": im[0], "last": None}, {**base, "i": 4, "first": im[1], "last": im[3]}, {**base, "i": 5, "first": im[2], "last": None}], ff="ffmpeg")
    a, b, c = jobs[0]["shots"]
    assert a["last"] == a["first"] and a["after"] == L.AFTER and b["last"] != b["first"] and not b.get("after")
    assert set(got) == {3, 4} and made == [True, False]
    assert not list(tmp_path.glob("*.png"))
    monkeypatch.setattr(L, "_child", lambda job, *a: (jobs.append(job), iter([{"no": q["key"], "why": "still"} for q in job["shots"]]))[-1])
    n = len(jobs)
    assert L.make([{**base, "i": 9, "first": im[3], "last": None}], ff="ffmpeg") == {} == L.make([{**base, "i": 9, "first": im[3], "last": None}], ff="ffmpeg") and len(jobs) == n + 1      # nobody moved: not tried again
    assert L.make([{**base, "i": 3, "first": im[0], "last": None}], ff="ffmpeg")[3]["n"] == 33 and len(jobs) == 2            # made once


def test_a_movement_that_went_wrong_is_drawn_once_more(monkeypatch):
    from PIL import Image

    import anim
    import living as L
    import makhrej_shots as SH
    im, calls = Image.new("RGB", (90, 160)), []

    def make(todo, on, most=None, ff=None):
        calls.append(todo)
        return {q["i"]: {"film": f"{q['i']}-{q['seed']}", "n": 73, "heads": [], "box": [0, 0, 9, 9]} for q in todo if q["i"] != 6}
    monkeypatch.setattr(L, "make", make)
    says = {"1-5": 1.0, "2-5": .2, "2-11": .8, "3-5": .4, "3-11": .2, "4-5": 0.0, "4-11": .0, "5-5": .8}
    monkeypatch.setattr(SH, "watched", lambda l, ask, M: {i: says[f] for i, _, f, _ in l if f in says})
    todo = [{"i": i, "first": im, "last": im if i == 5 else None, "seed": 5} for i in range(1, 8)]
    got = anim.chosen(todo, {i: "he walks" for i in range(9)}, {2, 3}, ask=lambda *a: None)
    assert [[q["i"] for q in c] for c in calls] == [list(range(1, 8)), [2, 3, 4]]
    assert all(q["seed"] == 11 and q["free"] is False and 0 < q["after"] < L.AFTER for q in calls[1])
    assert {i: (x["film"], x["n"]) for i, x in got.items()} == {1: ("1-5", 73), 2: ("2-11", 58), 3: ("3-5", 29), 7: ("7-5", 44)}      # 4 stays a living drawing, 5 didn't arrive well at its second painting, 7 nobody looked at
    calls.clear()
    monkeypatch.setattr(SH, "watched", lambda *a: 1 / 0)
    assert {i: x["n"] for i, x in anim.chosen(todo, {i: "" for i in range(9)}, set(), ask=lambda *a: None).items()} == {1: 44, 2: 44, 3: 44, 4: 44, 5: 73, 7: 44} and len(calls) == 1
