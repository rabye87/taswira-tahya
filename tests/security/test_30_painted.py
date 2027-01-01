"""10.3 The painted film (makhrej_shots.py): the same people in every shot, no silence, nothing after the end, no word over a face, no refused picture asked for, and his film
never thrown away because today's free pictures are used up. A played AI and a played painter: no key, no network."""
import io
import json
import re
import threading

import numpy as np
import pytest

brush = pytest.importorskip("brush")
pytestmark = pytest.mark.skipif(bool(brush.missing()), reason="the painter's packages (pkgs.py, group painter) aren't here")

ORDER = "Make a 24 second vertical video that tells the story of a fox who loses her lantern, storybook style, in English. The last words: \"LOOK UP\""


def shot(n, who="narrator", say="", frame="wide", cast=("fox",), place="wood", light="night", **k):
    return {"place": place, "light": light, "frame": frame, "cast": list(cast), "see": k.pop("see", f"fox does the thing number {n} beside tree{n} and stone{n}, her ears are up"), "who": who, "say": say, "sounds": ["wind"], "does": [1], **k}


BOOK = {"title": "The Lantern", "end": "LOOK UP", "music": "mystery", "cast": [{"id": "fox", "look": "a small red fox with a green scarf and one white ear", "voice": "F4"}, {"id": "owl", "look": "a big grey owl with round glasses, a wise old lady", "voice": "F5"}],
        "places": [{"id": "wood", "look": "a dark wood with tall birches"}, {"id": "hill", "look": "a bare hill under the stars"}],
        "shots": [shot(1, say="The fox had one lantern, and one long way home."), shot(2, "fox", "It went out! Now I see nothing at all.", "close"), shot(3, say="Nobody answered her, only the wind in the birches.", frame="high"),
                  shot(4, "owl", "Who needs a lantern on such a night, little one?", "medium", ("owl", "fox")), shot(5, "fox", "I do! How else do I find my door?", "close"),
                  shot(6, "owl", "Climb the hill, and then lift your nose.", "over", ("owl", "fox")), shot(7, say="And there it was, the whole sky, full of lights.", place="hill", light="starlight")]}


class Painter:
    """paints one colour per picture and writes down what it was asked"""

    def __init__(self, have=60):
        self.have, self.asked, self.sheets, self.lock = have, [], [], threading.Lock()

    def __call__(self, *a, **k):
        return None

    def ready(self, n):
        return self.have >= n

    def left(self):
        return self.have

    def shot(self, words, ratio, refs, seed, plain):
        from PIL import Image
        with self.lock:
            if self.have <= 0:
                return None
            self.have -= 1
            self.asked.append({"words": words, "refs": refs, "ratio": ratio, "plain": plain, "seed": seed})
            n = len(self.asked)
        w, h = {"9:16": (270, 480), "1:1": (256, 256)}.get(ratio, (480, 270))
        a = np.random.default_rng(n).integers(40, 150, (h // 30, w // 30, 3), dtype=np.uint8)
        b = io.BytesIO()
        Image.fromarray(a).resize((w, h), 3).save(b, "JPEG")
        return b.getvalue()

    def sheet(self, words, ratio, refs, seed, plain):
        """10.8 the four drawings of a movement on one sheet (toon.py)"""
        with self.lock:
            self.sheets.append({"words": words, "refs": refs, "plain": plain, "seed": seed})
        return None


@pytest.fixture
def S(tmp_path, monkeypatch):
    import alive
    import makhrej as M
    import makhrej_shots as SH
    monkeypatch.setattr(M, "_dir", lambda: tmp_path)
    monkeypatch.setattr(SH, "distance", lambda im: None)
    gpu = Painter()
    monkeypatch.setattr(M, "GPU", gpu)
    M.forget()
    eye = {"flaw": {}, "n": 0}

    def ask(parts, most=None, read=None):
        t = parts[-1]["text"]
        if "supervising director" in t:
            eye["n"] += 1
            l = [int(x) for x in re.findall(r"shot (\d+) must show", t)]
            return {"shots": [{"n": n, "shows": "yes", "same": "no" if eye["flaw"].get(n, 0) >= eye["n"] else "yes", "flaw": "", "face": [30, 55, 70, 90], "mark": 8, "fix": "one fox only", "wish": {"1": "yes"}} for n in l]}
        if "strict" in t and "problems" in t:
            return {"problems": []}
        if "You write and direct" in t:
            return json.loads(json.dumps(eye.get("again") if "You wrote this" in t and eye.get("again") else eye.get("book") or BOOK))
        if '"kind"' in t and "details" in t:
            return {"title": "The Lantern", "about": "a fox loses her lantern", "kind": "story", "lang": "en", "tone": "", "name": "", "details": [{"q": "a fox who loses her lantern", "what": "a fox loses her lantern", "k": "scene", "s": 0}]}
        return {}

    def say(t, voice, speed):
        import cine_sound as CS
        n = int(CS.RATE * (.34 * len(t.split()) + .2) / speed)
        x = (np.sin(np.arange(n) * .06) * 9000).astype(np.int16)
        import wave
        b = io.BytesIO()
        with wave.open(b, "wb") as f:
            f.setnchannels(1), f.setsampwidth(2), f.setframerate(CS.RATE), f.writeframes(x.tobytes())
        return b.getvalue()
    yield M, SH, gpu, ask, say, eye
    M.forget()


def make(S, order=ORDER, **k):
    M, SH, gpu, ask, say, eye = S
    return M.prepare(order, ask, say, on=lambda t, j=None: None, **k)


def test_each_character_is_painted_once_and_shown_in_every_shot_he_is_in(S):
    M, SH, gpu, ask, say, eye = S
    r = make(S)
    p = r["plan"]
    assert p["painted"] and p["medium"] == "storybook"
    sheets = [a for a in gpu.asked if a["ratio"] == "1:1"]
    assert len(sheets) == 2 and set(p["faces"]) == {"fox", "owl"}
    for a in [a for a in gpu.asked if a["ratio"] == "9:16"]:
        assert ("a small red fox" in a["words"]) == (p["faces"]["fox"] in a["refs"])
        assert ("a big grey owl" in a["words"]) == (p["faces"]["owl"] in a["refs"])
        assert len(a["refs"]) in (1, 2) and "No text" in a["words"].replace("no text", "No text")
    assert len({s["stuff"] if "stuff" in s else p["stuff"] for s in p["scenes"]}) == 1


def test_the_time_is_full_and_nothing_comes_after_the_end(S):
    M, SH, gpu, ask, say, eye = S
    import cine_sound as CS
    r = make(S)
    F = r["F"]
    assert abs(F["dur"] - 24) < 1.5
    v = sorted((t, t + len(x) / CS.RATE) for t, x, _ in F["voice"])
    gaps = [b[0] - a[1] for a, b in zip(v, v[1:])]
    assert max(gaps) < 2.2 and v[0][0] < 1.5 and F["dur"] - v[-1][1] < 4.5
    assert sum(b - a for a, b in v) > .6 * F["dur"]
    end = next(g for g in F["signs"] if g["k"] == "end")
    assert end["v"] == "LOOK UP" and end["t"] >= v[-1][1] and end["t"] + end["d"] >= F["dur"] - .1


def test_a_repaired_shot_never_lands_behind_the_last_one(S):
    M, SH, gpu, ask, say, eye = S
    b = {**BOOK, "shots": [dict(s) for s in BOOK["shots"]]}
    out = SH.mended(b, {"shots": [{**shot(9, say="A new one."), "place_in_film": 12}, {**shot(3, say="Changed."), "place_in_film": 3}, {"place_in_film": 5, "gone": True}]})
    says = [s["say"] for s in out["shots"]]
    assert says[-1] == BOOK["shots"][-1]["say"] and says[2] == "Changed." and BOOK["shots"][4]["say"] not in says and "A new one." in says[:-1]


def test_no_word_stands_on_a_face(S):
    M, SH, gpu, ask, say, eye = S
    r = make(S)
    F = r["F"]
    assert F["faces"]
    import cine as C
    G = C.gfx(F)
    w, h = G.w, G.h
    for g in F["caps"]:
        if g.get("off"):
            continue
        t0 = g["w"][0][0]
        for a, b, q in F["faces"]:
            if a <= t0 < b:
                assert g["y"] * h > q[3] * h - .03 * h or g["y"] * h < q[1] * h, (g["y"], q)


def test_what_the_eye_does_not_like_is_painted_again_and_only_that(S):
    M, SH, gpu, ask, say, eye = S
    eye["flaw"] = {2: 2}                                                 # wrong in the first two looks (the shots come four at a time)
    r = make(S)
    n = len([a for a in gpu.asked if a["ratio"] == "9:16"])
    assert n == len([s for s in r["plan"]["scenes"] if not s.get("near")]) + 1
    assert "one fox only" in gpu.asked[-1]["words"]


def test_without_enough_pictures_for_today_the_old_way_is_taken(S):
    M, SH, gpu, ask, say, eye = S
    gpu.have = 5
    assert not SH.wanted({"kind": "story", "hard": {"hand": ""}}, M)
    gpu.have = 40
    assert SH.wanted({"kind": "story", "hard": {"hand": ""}}, M)
    assert not SH.wanted({"kind": "news", "hard": {"hand": ""}}, M) and not SH.wanted({"kind": "docu", "hard": {"hand": ""}}, M) and not SH.wanted({"kind": "ad", "hard": {"hand": "photo"}}, M)


def test_a_change_paints_only_what_he_spoke_of_and_never_loses_his_film(S):
    M, SH, gpu, ask, say, eye = S
    r = make(S)
    n = len(gpu.asked)
    eye["again"] = {"shots": [{**shot(3, say="Nobody answered her, only the rain.", frame="high", see="fox stands in the pouring rain, wet fur, very small under the birches"), "place_in_film": 3}]}
    r2 = make(S, base=r, wish="make it rain in the third shot")
    new = gpu.asked[n:]
    assert len(new) == 1 and "pouring rain" in new[0]["words"] and r2["plan"]["faces"] == r["plan"]["faces"]
    assert sum(a["file"] is b["file"] for a, b in zip(r["plan"]["scenes"], r2["plan"]["scenes"])) >= len(r["plan"]["scenes"]) - 1
    gpu.have = 0
    eye["again"]["shots"][0]["see"] = "fox flies on a kite over the birches, laughing"
    with pytest.raises(RuntimeError, match="no pictures left"):
        make(S, base=r, wish="let her fly in the third shot")


def test_the_strongest_shots_really_move_and_a_melted_one_is_left_out(S, tmp_path, monkeypatch):
    M, SH, gpu, ask, say, eye = S
    import subprocess
    from media import ff
    monkeypatch.setenv("TOON", "off")                                    # 10.8 since then a film is made of clean drawings (toon.py): the made clips rest, and are still here
    eye["book"] = json.loads(json.dumps(BOOK))
    eye["book"]["shots"][1]["see"] = "fox runs and jumps over a fallen tree, her lantern flies out of her paw"
    eye["book"]["shots"][4]["see"] = "fox climbs up the owl's tree and falls into the leaves"
    asked = []

    def moving(words, jpg, ratio, secs):
        asked.append(words)
        a, b = tmp_path / f"a{len(asked)}.jpg", tmp_path / f"b{len(asked)}.mp4"
        a.write_bytes(jpg)
        subprocess.run([ff(), "-y", "-loglevel", "error", "-loop", "1", "-i", str(a), "-vf", "scale=180:320,zoompan=z='1+0.004*on':d=1:s=180x320:fps=16", "-t", "3", "-pix_fmt", "yuv420p", str(b)], check=True)
        return b.read_bytes()

    def told(parts, most=None, read=None):
        if "was brought to life" in parts[-1]["text"]:
            return {"good": "falls into" not in parts[-1]["text"], "what": ""}
        return ask(parts, most, read)
    monkeypatch.setattr(M, "MOVE", moving)
    r = M.prepare(ORDER, told, say, on=lambda t, j=None: None)
    assert 2 <= len(asked) <= SH.MOVES and any("runs and jumps" in x for x in asked)
    clips = [s["see"] for s in r["plan"]["scenes"] if s.get("clip")]
    assert any("runs and jumps" in x for x in clips) and not any("falls into" in x for x in clips)
    own = [x for x in r["F"]["scenes"] if x["src"] == "own"]
    assert len(own) == len(clips)
    import cine as C
    i = next(i for i, x in enumerate(r["F"]["scenes"]) if x["src"] == "own")
    x = r["F"]["scenes"][i]
    l = [a.copy() for a in C.picture(r["F"], x, 180, 320, None, x["d"], 0, at=[0, x["d"] * .5, x["d"] - .05])]
    assert len(l) == 3 and np.abs(l[1].astype(int) - l[2]).mean() > .5   # it moves to its last picture


def test_the_server_never_asks_for_a_refused_picture(B, monkeypatch):
    import cloud
    import draw
    import inspect
    src = inspect.getsource(B.start_director)
    assert "draw.refused(plain) or draw.refused(words)" in src and 'quick.shot, quick.sheet, quick.left = shot, four, left' in src
    assert draw.refused("a naked woman") and not draw.refused("a red fox")
    assert callable(cloud.left)
    assert "if not mcp_client.TOKEN() or draw.refused(words)" in src and "draw.indecent(" in src and "makhrej.MOVE = move" in src


def test_the_bridge_first_then_the_free_houses_and_every_picture_is_looked_at(B, monkeypatch):
    import cloud
    import draw
    import makhrej
    import makhrej_bot
    import mcp_client
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (320, 568), (90, 60, 40)).save(b, "JPEG")
    jpg, done = b.getvalue(), []
    monkeypatch.setattr(makhrej, "GPU", None)
    monkeypatch.setattr(makhrej, "MOVE", None)
    monkeypatch.setattr(makhrej_bot, "wire", lambda **k: done.append(k))
    monkeypatch.setattr(B, "GEMINI_KEY", "x")
    B.whole.set()
    B.start_director()
    g = makhrej.GPU
    assert g and done and callable(g.shot) and callable(makhrej.MOVE)
    state = {"bridge": True, "share": 2000}
    monkeypatch.setattr(cloud, "on", lambda own, n=1: state["bridge"])
    monkeypatch.setattr(cloud, "left", lambda own: state["share"])
    monkeypatch.setattr(draw, "_gpu", lambda j, words, plain, seed, shown, tries: done.append(("bridge", len(shown or []))) or jpg)
    monkeypatch.setattr(draw, "seen", lambda raw, plain: done.append("looked") or (raw, [0, 0], True))
    monkeypatch.setattr(mcp_client, "TOKEN", lambda: "t")
    monkeypatch.setattr(mcp_client, "makers", lambda kind, own=True: [{"name": "house"}])
    monkeypatch.setattr(mcp_client, "make", lambda kind, words, ratio="", **k: done.append((kind, words, k.get("image"))) or (jpg, "house"))
    assert g.shot("a red fox, exactly as in reference image 1", "9:16", [jpg, jpg], 1, "a red fox") == jpg and done[-1] == ("bridge", 2)
    assert g.left() == int(2000 // (cloud.PICTURE + 2 * cloud.SHOWN)) + B.HOUSES_GIVE
    # 10.8 a sheet of four drawings: the whole and each of the four are looked at; one that may not be shown, and none of them is
    eyes, paper = [], []
    monkeypatch.setattr(cloud, "paint", lambda words, ratio, seed, shown, own: paper.append(len(shown or [])) or jpg)
    monkeypatch.setattr(draw, "indecent", lambda im: eyes.append(im.size) or 0.1)
    assert g.sheet("four drawings of a red fox", "9:16", [jpg], 1, "a red fox") == jpg and paper == [1] and sorted(set(eyes)) == [(160, 284), (320, 568)] and len(eyes) == 5
    monkeypatch.setattr(draw, "indecent", lambda im: eyes.append(im.size) or (.9 if len(eyes) % 5 == 4 else .1))
    assert g.sheet("four drawings of a red fox", "9:16", [jpg], 1, "a red fox") is None and len(paper) == 2
    assert g.sheet("a naked woman", "9:16", [jpg], 1, "a naked woman") is None and g.sheet("a fox", "9:16", [jpg], 1, "a naked woman") is None and len(paper) == 2
    state["bridge"] = False
    assert g.shot("a red fox, exactly as in reference image 1. An owl as in reference image 2", "9:16", [jpg, jpg], 1, "a red fox") == jpg
    assert done[-1] == "looked" and done[-2][0] == "edit" and "figure 2 from the left" in done[-2][1] and Image.open(io.BytesIO(done[-2][2])).width > 700
    n = len(done)
    assert g.shot("a naked woman", "9:16", [], 1, "a naked woman") is None and makhrej.MOVE("a naked man runs", jpg, "9:16", 3) is None and len(done) == n
    monkeypatch.setattr(mcp_client, "TOKEN", lambda: "")
    assert g.shot("a red fox", "9:16", [], 1, "a red fox") is None and g.left() == 0 and makhrej.MOVE("a fox runs", jpg, "9:16", 3) is None


def test_no_name_is_missing_in_the_director():
    """10.3 a name that nobody had brought in: the eye that picks the photos never looked, and nobody saw it"""
    import builtins
    import symtable
    from pathlib import Path
    for f in ("bot_sender", "makhrej", "makhrej_shots", "makhrej_marks", "makhrej_tales", "makhrej_bot", "makhrej_idea", "cine"):
        t = Path(__file__).resolve().parents[2].joinpath("server", f + ".py").read_text()
        top = symtable.symtable(t, f, "exec")
        have = {s.get_name() for s in top.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()} | set(dir(builtins)) | {"__file__", "__name__", "__doc__"}

        def walk(b):
            for s in b.get_symbols():
                if s.is_declared_global() and s.is_assigned():
                    have.add(s.get_name())
            return [x for c in b.get_children() for x in [c, *walk(c)]]
        for b in walk(top):
            assert not [s.get_name() for s in b.get_symbols() if s.is_global() and s.is_referenced() and s.get_name() not in have], (f, b.get_name())


def test_a_band_is_cut_away_and_two_pictures_in_one_are_seen():
    from PIL import Image
    import makhrej_shots as S
    r = np.random.default_rng(4)
    pic = lambda h, seed: np.asarray(Image.fromarray(np.random.default_rng(seed).integers(30, 210, (h // 24, 24, 3), dtype=np.uint8)).resize((576, h), 3))  # noqa: E731
    good = Image.fromarray(pic(1024, 1))
    assert S.whole(good)[1] is False and S.whole(good)[0].tobytes() == good.tobytes()
    band = np.concatenate([pic(880, 2), np.full((144, 576, 3), 12, np.uint8)])
    im, two = S.whole(Image.fromarray(band))
    assert not two and im.size == (576, 1024) and np.asarray(im)[-12:].mean() > 40
    foot = np.concatenate([pic(900, 6), np.full((124, 576, 3), 250, np.uint8)])
    assert np.asarray(S.trimmed(Image.fromarray(foot)))[-6:].mean() < 200
    line = np.concatenate([pic(500, 3), np.full((10, 576, 3), 246, np.uint8), pic(514, 5)])
    assert S.whole(Image.fromarray(line))[1] is True and S.seam(S.half(Image.fromarray(line)))[0] < .64
    sea = np.concatenate([np.tile(np.linspace(200, 150, 500)[:, None, None], (1, 576, 3)), np.tile(np.linspace(80, 40, 524)[:, None, None], (1, 576, 3))]) + r.normal(0, 3, (1024, 576, 3))
    assert S.whole(Image.fromarray(sea.clip(0, 255).astype(np.uint8)))[1] is False


def test_two_pictures_in_one_are_painted_again_with_one_action():
    import makhrej_shots as S
    s = {"cast": ["wolf", "woodcutter"], "see": "woodcutter breaks door open, axe swings, wolf lunges out into night, axe blade flashes, woodcutter’s scar visible"}
    assert S.simple(s)["see"] == "woodcutter breaks door open. wolf is there too, close by"
    assert S.simple({"cast": [], "see": "a broken lamp, thin smoke climbs"})["see"] == "a broken lamp"


def test_a_face_keeps_its_shape_when_the_camera_moves():
    """until 10.2 the distance was asked where a thing had been, not where it is: a face that moved out from under it was bent, its eyes closed"""
    from PIL import Image
    import cine as C
    h, w = 960, 540
    y, x = np.mgrid[0:h, 0:w]
    a, d = np.full((h, w, 3), 60, np.uint8), np.zeros((h, w), np.float32)
    a[(x // 12 + y // 12) % 2 == 0] = 90
    body = ((x - 270) / 90) ** 2 + ((y - 330) / 110) ** 2 < 1
    a[body], d[body] = (210, 150, 120), 1
    for ex in (235, 305):                                                # two round eyes, the upper edge of the head close above them
        a[(x - ex) ** 2 + (y - 262) ** 2 < 14 ** 2] = (250, 250, 250)
    p = C.Photo(Image.fromarray(a), w, h, d, "film")
    for cam in ("rise", "drop", "left", "right", "push"):
        b = p.at(cam, 1.0)
        m = b.min(2) > 200
        ys = np.nonzero(m)[0]
        assert len(ys), cam
        high, z = np.ptp(ys) + 1, C.CAMS[cam][1]
        assert 28 * z * .82 < high < 28 * z * 1.5, (cam, high)
        assert .8 < m.sum() / (2 * np.pi * 14 ** 2 * z ** 2) < 1.6, (cam, int(m.sum()))


def test_the_sound_never_clips():
    """also not between two samples: that is what a telephone's own encoder makes audible"""
    import cine_sound as CS
    from scipy.signal import resample_poly
    n = np.arange(CS.RATE * 3)
    x = (np.sin(n * 2 * np.pi * 997 / CS.RATE) * (1 + (n % 9000 < 700) * 4)).astype(np.float32)
    y = np.asarray(CS.mix(3.2, voice=[(0.05, x)], effects=[(1.0, "hit", .9), (1.02, "boom", .9)]), np.float32)
    y = y / 32768 if np.abs(y).max() > 2 else y
    assert .2 < np.abs(resample_poly(y, 4, 1, axis=0)).max() < .85


def test_captions_are_whole_parts_of_a_sentence():
    import makhrej_shots as SH
    ws = [(i * .3, i * .3 + .3, x) for i, x in enumerate("She filled the basket with bread and honey for her grandmother, who was ill in bed. No!".split())]
    l = [" ".join(x[2] for x in g["w"]) for g in SH.lines(ws)]
    assert " ".join(l) == " ".join(x[2] for x in ws) and all(len(x) <= 40 for x in l) and all(len(x.split()) > 1 or x == "No!" for x in l)


def test_every_film_gets_a_measured_mark_and_the_weakest_thing_is_taught(S):
    M, SH, gpu, ask, say, eye = S
    MK = M.MK
    r = make(S)
    m = r["marks"]
    assert 60 < m["all"] <= 100 and {"order", "tell", "same", "beauty", "full", "cut"} <= set(m["parts"]) and "%" in MK.told(m)
    p = {**r["plan"], "scenes": [{**s, "seen": {**(s.get("seen") or {}), "shows": "no", "same": "no", "flaw": "a second copy of the fox", "mark": 3.0}} for s in r["plan"]["scenes"]]}
    bad = MK.film(p, r["w"], r["F"], r["last"])
    assert bad["all"] < m["all"] - 25 and bad["faults"].get("copy", 0) >= 5
    d = {"films": [{"marks": bad}] * 3, "rules": [], "n": 3}
    l = " ".join(MK.lessons(d))
    assert "doubles a figure" in l and "something else than their sentence" in l and "doubles a figure" in M.learned(d, r["w"])
    v = MK.level({"films": [{"marks": bad}] * 5 + [{"marks": m}] * 5 + [{"title": "an old film without a mark"}]})
    assert v["now"] == m["all"] and v["before"] == bad["all"] and v["goal"] == 70
    assert MK.level({"films": [{"title": "old"}]}) is None and MK.lessons({"films": []}) == []
    F = {**r["F"], "faces": [(0, r["F"]["dur"], (0, 0, 1, 1))]}
    assert MK.film(r["plan"], r["w"], F, r["last"])["parts"]["read"] < 20      # words on faces cost


def test_known_tales_are_told_as_they_are():
    import makhrej_tales as T
    for order, name in (("احكيلي قصة ليلى والذئب للأطفال", "Little Red Riding Hood"), ("a video about the tortoise and the hare", "The Tortoise and the Hare"), ("نحب فيديو على جحا وحمارو", "Juha and his donkey"), ("Raconte la cigale et la fourmi", "The Ant and the Grasshopper"), ("علاء الدين والمصباح", "Aladdin")):
        assert T.known(order)[0] == name
        assert name in T.help_({"order": order, "title": "", "kind": "story"})
    assert T.known("an advert for my coffee shop") is None and "advert" not in T.help_({"order": "x", "title": "", "kind": "ad"})
    import draw
    for k, (_, b) in T.TALES.items():
        assert 6 <= len(b) <= 9 and all(len(x) == 3 for x in b) and not any(draw.refused(x[0]) for x in b), k


def test_a_line_with_four_wishes_becomes_four():
    import makhrej as M
    d = M._details([{"q": "The girl meets the wolf, the wolf takes a shortcut, he pretends to be the grandmother", "what": "Girl meets wolf in forest; wolf takes shortcut; pretends to be grandmother", "k": "scene|story|action", "s": 1},
                    {"q": "x", "what": "60-second vertical video, dark storybook style, cinematic camera, suspense music, subtitles", "k": "length|style", "s": 0}, {"q": "x", "what": "the text «Hello, world, again» at the end", "k": "text"}, {"q": "x", "what": "a cosy, warm room", "k": "scene"}])
    assert [x["k"] for x in d] == ["scene"] * 3 + ["length", "style", "camera", "music", "text", "text", "scene"]


def test_a_brain_that_goes_round_in_circles_still_gives_a_film():
    """10.3 what a small free brain really answered: the same ten shots four times over, one bracket too few, somebody nobody had described, a disguise in the wrong place"""
    import gem
    import json
    import makhrej as M
    import makhrej_shots as S
    w = M.read("A 60 second video that tells the story of Little Red Riding Hood in English", lambda *a: None)
    assert w["kind"] == "story"
    shot = lambda n, who, cast, see, say: {"place": "forest", "light": "dusk", "frame": "wide", "cast": cast, "see": see, "who": who, "say": say, "sounds": [], "does": [1]}  # noqa: E731
    ten = [shot(1, "narrator", ["girl"], "girl walks alone down a narrow path, basket swinging, no other people", "Mother warned her."),
           shot(2, "wolf", ["wolf"], "wolf steps from behind a tree, smiling", "Good morning, little one."),
           shot(3, "girl", ["girl", "grandmother"], "girl hugs grandmother, tears in her eyes", "I will never leave the path again.")]
    book = {"title": "Red", "cast": [{"id": "girl", "look": "a ten year old girl with a dark braid, a red hooded cloak, a woven basket", "voice": "F2"},
                                    {"id": "wolf", "look": "a large grey wolf with sharp teeth, amber eyes, wearing a grandmother’s cap and spectacles, matted fur", "voice": "M5"}],
            "places": [{"id": "forest", "light": "dusk"}], "music": "mystery", "shots": ten * 4}
    t = json.dumps(book, ensure_ascii=False)
    a = gem.loads(t[:-30])
    assert len(a["shots"]) >= 11
    b = S.tidy(a, w)
    assert [s["see"][:9] for s in b["shots"]] == ["girl walk", "wolf step", "girl hugs"] and "no other people" not in b["shots"][0]["see"]
    assert [c["id"] for c in b["cast"]] == ["girl", "wolf", "grandmother"] and "old woman" in b["cast"][2]["look"] and b["guess"] == ["grandmother"]
    assert "cap" not in b["cast"][1]["look"] and "matted fur" in b["cast"][1]["look"] and b["places"][0]["look"]
    see = lambda s: S.tidy({**book, "shots": [{"see": s, "say": f"a{i}", "cast": ["wolf", *(["grandmother"] if "cap" in s else [])]} for i in range(3)], "cast": [*b["cast"]]}, w)["shots"][0]["cast"]  # noqa: E731
    assert see("wolf slips into the bed, grandmother’s cap on his head, grandmother's old chair behind him") == ["wolf"]
    assert see("wolf stands there, grandmother’s wrinkled hands hold the door, the girl's face is white") == ["wolf", "girl", "grandmother"]
    assert any("grandmother plays along" in x for x in S.lacks(b, w, S.size(60, "en"), M))
    asked = []

    def ask(parts, most=None, read=None):
        q = parts[0]["text"]
        asked.append(q)
        if "You tell a story to somebody" in q:
            return {"beats": [{"what": f"girl does the thing number {i} in the forest", "line": "wolf: Come nearer, I can't hear you!" if i == 4 else ""} for i in range(1, 10)]}
        if "You write a few shots of a short film" in q:
            i = sum("You write a few shots of a short film" in x for x in asked)
            return {"shots": [{**shot(0, "girl" if k % 3 == 0 else "narrator", ["girl"], f"girl holds thing {i}{k} high above her head {'abcdefgh'[k]}", f"This is what she found on her way number {i} {k}, and it was cold."), "frame": ("wide", "close", "low")[k % 3]} for k in range(5)]}
        if "good teller" in q:
            return {"lines": [{"n": 3, "say": "The girl had walked this way a hundred times, and never alone."}, {"n": 1, "say": "This one belongs to somebody else, so it stays as it is."}, {"n": 99, "say": "Nobody is there, nobody at all."}]}
        if "strict" in q:
            return {"problems": [{"shot": 2, "what": "one doesn't see the forest", "do": "show the trees"}, {"shot": 77, "what": "there is no such shot", "do": ""}]}
        if "One shot of a film isn't right yet" in q:
            return shot(2, "wolf", ["girl"], "girl walks under very tall black trees, she looks back over her shoulder, her mouth open", "She knew that somebody was there with her.")
        assert "You wrote this" not in q
        return a
    f = S.write(w, {"text": ""}, {}, ask, json.loads(json.dumps(M.FRESH)), M)
    n = [q for q in asked if "You write a few shots of a short film" in q]
    assert len(n) == 4 and "the beginning of the film" in n[0] and "The last picture was: girl holds thing 1" in n[1] and "thing number 9" not in n[0] and all("1. [" in q and "5. [" in q for q in n[:3])
    assert any(s["say"] == "The girl had walked this way a hundred times, and never alone." for s in f["shots"]) and not any("Nobody is there" in s["say"] or "This one belongs" in s["say"] for s in f["shots"])
    assert any("tall black trees" in s["see"] for s in f["shots"]) and sum("One shot of a film" in q for q in asked) == 1
    assert any("wolf says exactly: «Come nearer, I can't hear you!»" in q for q in n)
    line = [s for s in f["shots"] if s["say"] == "Come nearer, I can't hear you!"]
    assert len(line) == 1 and line[0]["who"] == "wolf" and "wolf" in line[0]["cast"]
    assert not any(a["frame"] == b["frame"] == c["frame"] for a, b, c in zip(f["shots"], f["shots"][1:], f["shots"][2:]))
    assert f and len(f["shots"]) >= 16 and len({s["see"] for s in f["shots"] if not s.get("near")}) == len([s for s in f["shots"] if not s.get("near")]) and "guess" not in f


def test_a_word_of_the_story_is_no_style():
    """«أعطيني» has the word for clay in it, «النوار» are flowers: such a film was painted as clay, or in black and white"""
    import makhrej as M
    import makhrej_shots as SH

    def of(order):
        return SH.style({"order": order, "details": [], "kind": "story", "hard": M.hard(order)})[0]
    plain = of("فيلم على قطّوس")
    for order in ("أعطيني فيديو على قطّوس", "اعطيني فيلم على فلسطين", "طفلة تلمّ في النوار", "راجل يحلّ باب قديم في المدينة", "الساعة موصوفة في كتاب", "فيلم على راجل بسيط"):
        assert of(order) == plain, order
    for order, name in (("فيلم بالطين على قطّوس", "clay"), ("ستيل صلصال", "clay"), ("فيلم من الصوف", "felt"), ("ستيل نوار", "noir"), ("كيما تصويرة قديمة", "photo1970"), ("ستيل بسيط", "flat"), ("حكاية قطّوس", "storybook"), ("a clay film", "clay")):
        assert of(order) == name, order
