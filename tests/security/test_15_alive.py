"""8.0 The photo that moves: who may ask, what is taken for a photo, and that nothing of it stays."""
import base64
import io

import pytest
from conftest import ALICE, BOB, signed
from PIL import Image

np = pytest.importorskip("numpy")


def jpg(size=(400, 300), fmt="JPEG", **k):
    b = io.BytesIO()
    Image.new("RGB", size, "#446688").save(b, fmt, **k)
    return b.getvalue()


@pytest.fixture
def L(B, monkeypatch):
    import alive
    alive._seen.clear()
    monkeypatch.setitem(B._alive, "ready", True)
    return alive


def ask(api, data, who=ALICE, init=None):
    return api.post("/studio/alive", data={"init_data": init if init is not None else signed(who)}, files={"photo": ("p.jpg", data, "image/jpeg")})


def test_a_stranger_gets_nothing(api, L, monkeypatch):
    monkeypatch.setattr(L, "look", lambda im: pytest.fail("looked at"))
    assert ask(api, jpg(), init="").status_code in (401, 403, 422)
    assert ask(api, jpg(), init="user=%7B%22id%22%3A7%7D&hash=00").status_code in (401, 403)


def test_before_the_models_are_here(api, B, L, monkeypatch):
    monkeypatch.setitem(B._alive, "ready", False)
    assert ask(api, jpg()).status_code == 503


@pytest.mark.parametrize("data", [b"", b"hello", b"<svg xmlns='http://www.w3.org/2000/svg'/>", b"GIF89a" + b"0" * 90, b"\x89PNG\r\n\x1a\n" + b"0" * 60, b"%PDF-1.7", b"\x00\x00\x00\x18ftypmp42" + b"0" * 60])
def test_only_a_photo_is_a_photo(api, L, monkeypatch, data):
    monkeypatch.setattr(L, "look", lambda im: pytest.fail("looked at"))
    assert ask(api, data).status_code in (413, 415, 422)


def test_a_bomb_and_a_ribbon(api, L, monkeypatch):
    monkeypatch.setattr(L, "look", lambda im: pytest.fail("looked at"))
    assert ask(api, jpg((9000, 9000), "PNG")).status_code == 413
    assert ask(api, jpg((2000, 100))).status_code == 413


def test_the_photo_is_made_small_and_loses_its_place(api, L, monkeypatch):
    got = {}
    monkeypatch.setattr(L, "look", lambda im: got.update(s=im.shape) or {"v": 1})
    ex = Image.Exif()
    ex[0x0112] = 6                                          # lying on its side
    assert ask(api, jpg((4000, 3000), exif=ex)).json() == {"v": 1}
    assert got["s"] == (1600, 1200, 3)


def test_a_fault_says_nothing_of_the_inside(api, L, monkeypatch):
    def bad(im):
        raise RuntimeError("/home/secret/path " + "x" * 50)
    monkeypatch.setattr(L, "look", bad)
    r = ask(api, jpg())
    assert r.status_code == 502 and "secret" not in r.text


def test_a_day_has_an_end(api, L, monkeypatch):
    monkeypatch.setattr(L, "look", lambda im: {"v": 1})
    codes = [ask(api, jpg(), BOB).status_code for _ in range(60)]
    assert codes[0] == 200 and codes[-1] == 429


def test_the_queue_has_an_end(L):
    held = [L._wait.acquire(blocking=False) for _ in range(6)]
    try:
        assert all(held)
        with pytest.raises(L.Busy):
            L.make(jpg((321, 300)))
    finally:
        for _ in held:
            L._wait.release()


def test_only_the_last_few_stay_in_memory(L, monkeypatch, tmp_path):
    monkeypatch.setattr(L, "look", lambda im: {"n": im.shape[0]})
    monkeypatch.chdir(tmp_path)
    for i in range(12):
        L.make(jpg((300, 300 + i)))
    assert len(L._seen) <= 6 and not list(tmp_path.iterdir())


def test_the_models_are_pinned(L):
    import weights
    for n in ("depth", "scene", "behind"):
        repo, rev, files = weights.FILES[n]
        assert len(rev) == 40 and all(len(h if isinstance(h, str) else h[0]) == 64 for h in files.values()), n


def test_what_the_maps_look_like():
    import alive
    cv2 = pytest.importorskip("cv2")
    if not hasattr(cv2, "ximgproc"):
        pytest.skip("no contrib")
    d = np.zeros((300, 400), np.float32)
    d[100:220, 150:260] = .8                                 # a box in front of a wall
    hole = np.zeros_like(d)
    hole[100:220, 150:260] = 1
    near, soft, ring = alive._fringe(d, hole, np.dstack([d, d, d]).astype(np.float32))
    assert near[97, 200] > .7 and near[60, 200] == 0 and soft[160, 200] > .97 and soft[97, 200] < .5 and ring[160, 200] < .5
    assert len(base64.b64decode(alive._png((near * 255).astype(np.uint8)))) > 60
