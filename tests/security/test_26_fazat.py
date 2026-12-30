"""10.1 «الفازات»: the phone and the server draw from one file and move by one table; what takes a person out of a photo is only for people who are signed in,
keeps nothing and believes no picture; the director names no stranger's product, and in the news nothing happens to a picture that didn't happen."""
import io
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import ALICE, signed

np = pytest.importorskip("numpy")
cv2 = pytest.importorskip("cv2")
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
JS = (ROOT / "js/fazat.js").read_text(encoding="utf-8")


def need_skia():
    pytest.importorskip("skia")
    import fazat
    return fazat


def jpg(size=(300, 400), c=(120, 90, 60), kind="JPEG"):
    b = io.BytesIO()
    Image.new("RGB", size, c).save(b, kind)
    return b.getvalue()


def hole(size=(300, 400), box=(100, 120, 200, 300)):
    a = Image.new("L", size, 0)
    a.paste(255, box)
    b = io.BytesIO()
    a.save(b, "PNG")
    return b.getvalue()


# ------------------------------------------------------------------ one source for both
def test_every_effect_is_a_program_that_runs():
    Z = need_skia()
    pic = np.random.default_rng(1).integers(0, 255, (48, 28, 3), np.uint8)
    maps = np.zeros((48, 28, 3), np.uint8)
    maps[12:40, 8:20, 0], maps[..., 1] = 255, 120
    assert len(Z.FX) > 60 and {v["kind"] for v in Z.FX.values()} == {"do", "look", "in"}
    for i in Z.FX:
        r = Z.apply(i, pic, pic[::-1].copy(), maps, .5, 1.0, .6, box=(.3, .25, .7, .8))
        assert r.shape == pic.shape and r.dtype == np.uint8, i


def test_the_phone_has_the_same_helpers():
    Z = need_skia()
    flat = lambda t: re.sub(r"\s+", "", t)  # noqa: E731
    js = flat(JS)
    for line in Z.KIT.strip().split("\n"):
        assert flat(line) in js, line[:60]


@pytest.mark.skipif(not shutil.which("node"), reason="no node here")
def test_the_camera_stands_in_the_same_place_on_both(tmp_path):
    import fazat as Z
    a, b = JS.index("const ease ="), JS.index("export function cutOf")
    f = tmp_path / "p.mjs"
    src = re.sub(r"^export ", "", JS[a:b], flags=re.M)
    src = src[:src.index("function soft(")] if "function soft(" in src else src
    head = "const clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),FAR=.28,ZERO={X:0,Y:0,Z:0,R:0,F:1,x:0,y:0,E:0,o:0,b:0};const CAMS=" + json.dumps(Z.CAMS) + ";\n"
    end = src.index("const COLS") if "const COLS" in src else src.index("const paints") if "const paints" in src else len(src)
    cut = src.index("export function room") if "export function room" in src else src.index("function room")
    end = max(src.index("\n", cut), 0) if end < cut else min(end, src.index("\n", cut))
    f.write_text(head + src[:end] + "\nconst out={};for(const c in CAMS){out[c]=[];for(const a of [.5,1,1.4])for(let i=0;i<=10;i++)out[c].push(pose(c,i/10,i/10*CAMS[c].d,a));out[c].push(room(c,1,.6,16/9));}console.log(JSON.stringify(out));")
    js = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=60, check=True).stdout)

    class S:
        focus, asp = .6, 16 / 9
    for c in Z.CAMS:
        it = iter(js[c])
        for a in (.5, 1, 1.4):
            for i in range(11):
                p, q = Z.pose(c, i / 10, i / 10 * Z.CAMS[c]["d"], a), next(it)
                assert all(abs(p[k] - q[k]) < 1e-6 for k in p), (c, a, i)
        assert abs(Z.Deep.room(S, c, 1) - next(it)) < 1e-6, c


def test_no_strangers_name_on_the_screen():
    import fazat as Z
    names = " ".join([v["n"] for v in Z.FX.values()] + [v["n"] + v["g"] for v in Z.CAMS.values()])
    assert not re.search(r"higgs|هيغس|kling|runway|sora", names + (ROOT / "server/fazat.fx").read_text(encoding="utf-8") + (ROOT / "server/fazat.json").read_text(encoding="utf-8"), re.I)
    for f in ("index.html", "studio.html"):
        assert "higgs" not in (ROOT / f).read_text(encoding="utf-8").lower()


def test_it_is_there_without_a_net():
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    for f in ("js/fazat.js", "js/fazatdesk.js", "server/fazat.fx", "server/fazat.json"):
        assert f in sw, f


# ------------------------------------------------------------------ the camera and the cut
def photo(h=320, w=180):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = .1 + .5 * np.clip((y / h - .5) * 2, 0, 1)                        # a floor that comes towards us
    s = ((x - w / 2) / 38) ** 2 + ((y - h * .52) / 90) ** 2 < 1
    d[s] = .85
    im = np.dstack([(x / w * 200), (y / h * 200), np.full_like(x, 90)]).astype(np.uint8)
    im[s] = (220, 40, 40)
    return im, d, s


def test_who_stands_out_is_found_without_the_floor():
    import fazat as Z
    im, d, s = photo()
    m, mark = Z.stand(d, 180, 320)
    m = cv2.resize(m, (180, 320)) > .5
    assert mark < .3 and (m & s).sum() / (m | s).sum() > .85
    assert Z.stand(np.tile(np.linspace(0, 1, 320, dtype=np.float32)[:, None], (1, 180)), 180, 320)[1] >= Z.SURE      # a bare floor: nobody
    assert Z.stand(np.zeros((90, 60)), 60, 90)[1] >= Z.SURE


def test_a_scene_is_made_and_the_helpers_make_the_same(tmp_path):
    Z = need_skia()
    im, d, _ = photo()
    m = Z.Deep(im, 144, 256, d)
    assert m.cut
    z, ts = {"cam": "crashin", "fx": "gold", "a": 1.0, "k": .6}, [0.0, .7, 1.4]
    here = [m.film(z, t, 2.0, ["#f2b33d", "#45c4ff", "#1a2440"]) for t in ts]
    there = [x.copy() for x in Z.frames(im, d, 144, 256, z, ts, 2.0, ["#f2b33d", "#45c4ff", "#1a2440"], tmp_path)]
    assert len(there) == 3 and all(np.abs(a.astype(int) - b).max() <= 1 for a, b in zip(here, there))
    assert not list(tmp_path.glob("fz*")) and np.abs(here[0].astype(int) - here[2]).mean() > 3
    flat = Z.Deep(im, 144, 256)                                          # no distances are known: it still moves, and nothing breaks
    assert not flat.cut and flat.film({"cam": "orbit", "fx": "gold", "look": "noir"}, .5, 2.0).shape == (256, 144, 3)


# ------------------------------------------------------------------ the director
def scenes(n=6, **k):
    im = Image.fromarray(photo()[0])
    return [{"src": "photo", "file": im, "depth": photo()[1], "see": f"thing {i}", "find": "", "cam": "push", "does": [], "signs": [], "say": "", **k} for i in range(n)]


def plan(kind, details=(), sc=None, d=None, **g):
    import makhrej_fazat as T
    p = {"scenes": sc or scenes(), "take": 1, "medium": "photo"}
    w = {"kind": kind, "details": [{"id": i, "q": "", "s": 0, "k": "scene", **x} for i, x in enumerate(details, 1)], "hard": {"hand": ""}}
    T.wishes(p, w, lambda s, w: ["coffee cup"])
    names = T.give(p, w, {"open": True, "pace": "mid", **g}, d or {"films": []}, lambda s: True)
    return p["scenes"], names, w


@pytest.mark.parametrize("t,k,v", [("crash zoom on his face", "cam", "crashin"), ("كراش زوم على الوجه", "cam", "crashin"), ("bullet time around the fighter", "cam", "bullet"), ("he crumbles into dust", "fx", "dust"), ("يتبخّر غبار", "fx", "dust"), ("الفنجان يولّي ذهب", "fx", "gold"),
                                   ("the cup turns into gold", "fx", "gold"), ("the city is under water", "fx", "under"), ("night vision", "look", "night"), ("dolly zoom", "cam", "vertigo")])
def test_a_trick_that_is_named_is_done(t, k, v):
    import makhrej_fazat as T
    assert T.asked(t).get(k) == v
    sc, _, w = plan("ad", [{"what": t, "k": "camera" if k == "cam" else "scene", "s": 2}])
    assert sc[1]["fz"][k] == v and T.done(w["details"][0], sc)[0] is True


@pytest.mark.parametrize("t", ["a golden cup on a table", "a tiny shop in Paris", "an old man drinks coffee", "محل ذهب في المدينة", "morning light in the kitchen", "an ice cream shop", "a stone house", "the fire station"])
def test_an_ordinary_sentence_asks_for_no_trick(t):
    import makhrej_fazat as T
    assert not {"fx", "look"} & set(T.asked(t)), T.asked(t)


def test_in_the_news_only_the_camera_moves():
    sc, names, _ = plan("news", [{"what": "the minister turns into gold, crash zoom", "k": "camera", "s": 1}], scenes(trick="flame"))
    assert sc[0]["fz"]["cam"] == "crashin" and not any("fx" in (s.get("fz") or {}) or "look" in (s.get("fz") or {}) for s in sc)
    assert plan("news", (), scenes(trick="flame"))[1] == []


def test_two_films_do_not_have_the_same_tricks():
    a = plan("ad", sc=scenes(8))[1]
    b = plan("ad", sc=scenes(8), d={"films": [{"tricks": a}]})[1]
    assert a and b and not set(a) & set(b) - {"push"}, (a, b)


def test_not_every_scene_shouts():
    sc = plan("ad", sc=scenes(6, trick="gold"))[0]
    assert sum("fx" in (s.get("fz") or {}) for s in sc) == 2


# ------------------------------------------------------------------ the server's one new door
@pytest.fixture
def L(B, monkeypatch):
    import alive
    monkeypatch.setitem(B._alive, "ready", True)
    monkeypatch.setattr(alive, "_fill", lambda im, m: np.where(m[..., None] > .5, 7, im).astype(np.uint8))
    return alive


def ask(api, photo_, mask, init=None):
    return api.post("/studio/behind", data={"init_data": signed(ALICE) if init is None else init}, files={"photo": ("p.jpg", photo_, "image/jpeg"), "mask": ("m.png", mask, "image/png")})


def test_a_stranger_gets_nothing(api, L):
    for i in ("", "x", "user=%7B%22id%22%3A7%7D&hash=00"):
        assert ask(api, jpg(), hole(), i).status_code in (401, 403, 422)


def test_before_the_models_are_here(api, B, L, monkeypatch):
    monkeypatch.setitem(B._alive, "ready", False)
    assert ask(api, jpg(), hole()).status_code == 503


def test_the_subject_is_taken_away(api, L):
    r = ask(api, jpg(), hole())
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and r.headers["cache-control"] == "no-store"
    a = np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB"))
    assert a[200, 150].max() < 40 and a[20, 20].max() > 90


@pytest.mark.parametrize("p,m", [(b"hello", None), (None, b"hello"), (b"<svg xmlns='http://www.w3.org/2000/svg'/>", None), (None, b"%PDF-1.7"), (None, hole((400, 300), (10, 10, 100, 100))), (None, hole(box=(0, 0, 1, 1))), (None, hole(box=(0, 0, 300, 400))), (jpg((9000, 9000), kind="PNG"), None)])
def test_only_pictures_that_fit_together(api, L, p, m):
    assert ask(api, p if p is not None else jpg(), m if m is not None else hole()).status_code in (413, 415, 422)
