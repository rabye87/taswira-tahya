"""7.0 The painter: a program that a model wrote has no way out, only the owner reaches it, and a copy from the chat can't bring anything but drawings."""
import io
import json
import time
import zipfile

import pytest
from conftest import ALICE, OWNER, signed

brush = pytest.importorskip("brush")
pytestmark = pytest.mark.skipif(bool(brush.missing()), reason="the painter's packages (pkgs.py, group painter) aren't here")
FILM = 'film({d:3,bg:"dawn",ratio:"1:1"});put("sun",{x:.5,y:.4,w:.4});'


def test_the_wall_has_no_hole():
    assert brush.ready(again=True) == ""                                    # it tries files, folders, the network, new processes and signals from inside


def test_a_program_draws():
    m, pics = brush.stills(FILM, n=2, scale=.3)
    assert len(pics) == 2 and pics[0].width == m["w"]


@pytest.mark.parametrize("code", ["fetch('http://127.0.0.1')", "require('fs')", "import x from 'os'", "os.system('id')", "std.open('/etc/passwd','r')", "process.env.BOT_TOKEN", "XMLHttpRequest()", "new Worker('x')"])
def test_nothing_of_the_machine_is_there(code):
    with pytest.raises(brush.Bad):
        brush.stills(code + ";" + FILM, n=1, scale=.3)


@pytest.mark.parametrize("code", ["while(true){}", "const a=[];while(true)a.push(new Array(1e6).fill(1))", "const f=()=>f();f()", "let s='a';while(true)s+=s", "/(a+)+$/.test('a'.repeat(60)+'b')"])
def test_a_program_that_never_ends_is_stopped(code):
    t = time.time()
    with pytest.raises((brush.Bad, RuntimeError)):
        brush.stills(FILM + code, n=1, scale=.3, wall=6)
    assert time.time() - t < 14


def test_no_flood_of_pictures():
    for code in ('film({d:3});part("x",99999,99999,(g)=>g.fillRect(0,0,1,1));put("x",{x:.5,y:.5,w:1})', 'film({d:999999,bg:"dawn"})', 'film({d:3});part("x",900,900,(g)=>{for(;;)g.fillRect(0,0,1,1)});put("x",{x:.5,y:.5,w:1})'):
        try:
            m, p = brush.stills(code, n=2, scale=.3, wall=10)
            assert m["w"] * m["hh"] <= 2600 * 3200 and len(p) <= 2
        except brush.Bad:
            pass


def test_the_keys_are_not_in_its_environment():
    import inspect
    src = inspect.getsource(brush._start)
    assert "env=env" in src and "os.environ.copy" not in src and "-I" in src


# ------------------------------------------------------------------ who may ask
@pytest.fixture
def P(B, tmp_path, monkeypatch):
    import painter
    import painter_bot
    monkeypatch.setattr(painter, "_dir", lambda: tmp_path)
    monkeypatch.setattr(B, "GEMINI_KEY", "x")
    painter.forget()
    started = []
    monkeypatch.setattr(painter, "start", lambda *a, **k: started.append(a[0]))
    painter_bot.wire(tell=B.tell, out=B.outbox, link=B.report_link, dir=lambda: tmp_path / "out")
    B.outbox.clear()
    yield painter, painter_bot, started
    painter.forget()


def msg(uid, **k):
    return {"message_id": 1, "from": {"id": uid}, "chat": {"id": uid, "type": "private"}, **k}


@pytest.mark.parametrize("text", ["رسّام: جمل", "/draw a camel", "🎨👍 عجبتني", "🎬 اعملها فيديو", "بدّل: كبّر الجمل", "رسّام: نسخة"])
def test_only_the_owner_reaches_it(B, P, text):
    P[0].keep("جمل", {"see": "a camel", "code": FILM, "mark": .8, "jpg": b""})
    said = P[1].last(ALICE)
    B.on_message(msg(ALICE, text=text), [])
    assert not P[2] and not B.outbox and P[0].load()["drawn"][0]["rate"] == 0 and P[1].last(ALICE) == said


def test_the_owner_does(B, P):
    acts = []
    B.on_message(msg(OWNER, text="رسّام: جمل ماشي في الصحراء"), acts)
    assert P[2] == ["جمل ماشي في الصحراء"] and len(acts) == 1


def test_a_copy_only_from_the_owner(B, P):
    doc = {"file_name": "rassam-2026-12-26.zip", "file_id": "f", "file_size": 1000, "mime_type": "application/zip"}
    assert (B.on_message(msg(ALICE, document=doc), []) or {}).get("kind") != "rasfile"
    assert B.on_message(msg(OWNER, document=doc), [])["kind"] == "rasfile"
    B.wanted[(ALICE, "rasfile")] = time.time()
    B.on_file(ALICE, ALICE, "rasfile", b"PK", [])
    assert not B.outbox


# ------------------------------------------------------------------ there and back through the chat
def test_a_copy_brings_everything_back(B, P, tmp_path):
    p = P[0]
    x = p.keep("جمل", {"see": "a camel", "code": FILM, "mark": .8, "jpg": b"\xff\xd8\xff picture"})
    x["rate"] = 1
    p.load()["rules"].append({"rule": "Give every animal a shadow.", "at": 1, "was": .5, "now": .6})
    data = p.pack(tmp_path / "a.zip").read_bytes()
    p.forget()
    for f in tmp_path.glob("painter*"):
        f.unlink()
    assert not p.load()["drawn"]
    assert p.unpack(data) == {"drawn": 1, "parts": 0, "rules": 1}
    y = p.load()["drawn"][0]
    assert y["code"] == FILM and y["rate"] == 1 and p.still_of(y["id"]) == b"\xff\xd8\xff picture"
    assert p.unpack(data) == {"drawn": 0, "parts": 0, "rules": 0}


@pytest.mark.parametrize("files", [{}, {"painter.json": "[]"}, {"painter.json": '{"drawn":[{"id":"../../x","order":"a","code":"b","see":"c","mark":1,"at":1,"rate":0}],"parts":[],"rules":[]}'},
                                   {"painter.json": '{"drawn":{},"parts":7,"rules":null}'}, {"../../evil.py": "x", "painter.json": '{"drawn":[],"parts":[{"name":"a b;","code":"x","en":"y","w":1,"h":1,"at":1}],"rules":[]}'}])
def test_a_wrong_copy_changes_nothing(P, tmp_path, files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for k, v in files.items():
            z.writestr(k, v)
    try:
        assert not any(P[0].unpack(b.getvalue()).values())
    except (ValueError, KeyError):
        pass
    d = P[0].load()
    assert not d["drawn"] and not d["parts"] and not list(tmp_path.parent.glob("evil*"))


def test_a_bomb_is_refused(P):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("painter.json", json.dumps({"drawn": []}) + " " * 70_000_000)
    with pytest.raises(ValueError):
        P[0].unpack(b.getvalue())


# ------------------------------------------------------------------ an order from beginning to end, with an AI that is played
def wait(f, s=25):
    t = time.time()
    while time.time() - t < s:
        if f():
            return True
        time.sleep(.05)
    return False


def test_an_order_from_beginning_to_end(B, tmp_path, monkeypatch):
    import painter
    import painter_bot
    monkeypatch.setattr(painter, "_dir", lambda: tmp_path)
    monkeypatch.setattr(B, "GEMINI_KEY", "x")
    n = []

    def ask(parts, tokens, read):
        n.append("".join(p.get("text", "") for p in parts))
        return read(f"```js\n// see: a sun, sky\n{FILM}\n```") if read else {"missing": [], "wrong": ["too small"], "clean": 5 if len(n) < 3 else 9}
    monkeypatch.setattr(painter, "_owner_ask", ask)
    painter.forget()
    painter.jobs.clear()
    painter_bot.wire(tell=B.tell, out=B.outbox, link=B.report_link, dir=lambda: tmp_path / "out")
    B.outbox.clear()
    B.on_message(msg(OWNER, text="رسّام: شمس في السماء"), [])
    assert wait(lambda: B.outbox)
    a = B.outbox.popleft()
    assert a["method"] == "sendVideo" and a["params"]["chat_id"] == OWNER and a["params"]["video"].startswith("/dl/r/ras-") and painter_bot.UP in str(a["params"]["reply_markup"])
    assert len(n) == 4 and "too small" in n[2]                              # it was looked at, and what was wrong went back
    r = B.report_file(*a["params"]["video"].split("/")[3:])
    assert r.media_type == "video/mp4"
    x = painter.load()["drawn"][0]
    B.on_message(msg(OWNER, text=painter_bot.UP), [])
    assert wait(lambda: B.outbox) and x["rate"] == 1 and x["code"].endswith(FILM)
    B.outbox.clear()
    assert "sun" in painter.told(painter.book("شمس كبيرة"))                 # what he liked is shown when something near it is asked
    B.on_message(msg(OWNER, text="بدّل: كبّر الشمس"), [])
    assert wait(lambda: B.outbox) and "كبّر الشمس" in "".join(n[4:])
    B.outbox.clear()
    B.on_message(msg(OWNER, text=painter_bot.FILM), [])
    assert wait(lambda: B.outbox, 60)
    f = B.outbox.popleft()
    assert f["method"] == "sendVideo" and "ras-film-" in f["params"]["video"]
    B.on_message(msg(OWNER, text="رسّام: نسخة"), [])
    assert wait(lambda: B.outbox) and B.outbox.popleft()["method"] == "sendDocument"
    painter.forget()


def test_the_state_is_told(B, P):
    acts = []
    B.on_message(msg(OWNER, text="رسّام"), acts)
    assert "المكتبة" in acts[0]["params"]["text"]


def test_what_the_library_has_is_not_drawn_again(P):
    code = '// see: a small plane\npart("smallAirplane", 900, 500, (g, t) => { g.fillStyle = "#fff"; g.fillRect(0, 0, 90, 50); });\npart("wheel", 90, 90, g => { g.fillRect(0, 0, 9, 9); });\nput("smallAirplane", {x:.5, y:.5});put("wheel", {x:.1});'
    new, took = P[0].shelf_first(code)
    assert took == ["plane"] and 'put("plane", {x:.5' in new and "smallAirplane" not in new and 'part("wheel"' in new
    assert 'put("animal", {kind:"camel", x:.5' in P[0].shelf_first(code.replace("smallAirplane", "camel"))[0]


def test_no_title_that_nobody_asked_for(P):
    c = 'film({d:3});\n  say("a (b", {x:.5, y:.1});\nput("sun", {x:.5});\nsay(`c`);'
    assert P[0].no_words(c) == 'film({d:3});\n\nput("sun", {x:.5});\n'
    assert P[0].WORDS.search("طيارة واكتب «سفرة»") and not P[0].WORDS.search("جمل ماشي في الصحراء")


def test_a_rule_stays_only_when_the_pictures_get_better(P, monkeypatch):
    p = P[0]
    for good in (True, False):
        p.forget()
        monkeypatch.setattr(p, "_dir", lambda q=P[1].W["dir"]() / str(good): q)
        p.load()["faults"] = ["the legs are not joined"] * 6
        monkeypatch.setattr(p, "tried", lambda o, must, ask, d, tries=2: {"mark": .7, "seen": 1, "clean": 7, "is": "x", "jpg": b"new" if d["rules"] else b"old"})

        def ask(parts, n, read):
            if "Write one rule" in parts[0]["text"]:
                return {"rule": "Join every leg to the body with a limb that starts inside it."}
            first = parts[1]["inlineData"]["data"] == p._img(b"new")["inlineData"]["data"]
            return {"better": (1 if first else 2) if good else 1}               # the second one always takes the first picture: no answer
        assert bool(p.lesson(ask)) == good == bool(p.load()["rules"])


def test_the_owner_finds_it_and_only_the_owner(B, P, web):
    own = B.owner_commands()
    assert [a["params"]["scope"]["chat_id"] for a in own] == [OWNER] and own[0]["params"]["commands"][0]["command"] == "draw"
    acts = web().post("/hook/setup", headers={"X-Hook-Key": B.hook_key()}).json()["actions"]
    assert "draw" not in str([a for a in acts if a["method"] == "setMyCommands" and "scope" not in a["params"]])
    assert "رسّام" not in B.TXT_PUBLIC


def test_it_says_hello_once(B, P):
    P[1].hello(OWNER)
    P[1].hello(OWNER)
    assert len(B.outbox) == 1
    for row in B.outbox.popleft()["params"]["reply_markup"]["keyboard"]:
        acts = []
        B.on_message(msg(OWNER, text=row[0]["text"]), acts)
        assert acts
    assert P[2] == ["جمل ماشي في الصحراء وقت الغروب", "حوت ملوّن يعوم تحت البحر"]
    P[1].hello(OWNER, "refused")
    assert "موقّف" in B.outbox.popleft()["params"]["text"]


# ------------------------------------------------------------------ 7.0 its sheet in the app
def head(uid):
    return {"X-Init-Data": signed(uid)}


@pytest.mark.parametrize("who", [ALICE, None])
def test_the_sheet_is_the_owners(B, P, web, who):
    i = P[0].keep("جمل", {"see": "a camel", "code": FILM, "mark": .8, "jpg": b"\xff\xd8x"})["id"]
    api, data = web(), signed(who) if who else ""
    for path in ("/painter", f"/painter/{i}/jpg", f"/painter/{i}/mp4"):
        r = api.get(path, headers={"X-Init-Data": data})
        assert r.status_code in (401, 403), path
    for act in ("draw", "up", "down", "change", "again", "film"):
        assert api.post("/painter", data={"init_data": data, "act": act, "id": i, "text": "x"}).status_code in (401, 403, 422)
    assert not P[2] and P[0].one(i)["rate"] == 0


def test_the_sheet_gives_only_its_own_files(B, P, web):
    i = P[0].keep("جمل", {"see": "a camel", "code": FILM, "mark": .8, "jpg": b"\xff\xd8x"})["id"]
    api = web()
    assert api.get(f"/painter/{i}/jpg", headers=head(OWNER)).content == b"\xff\xd8x"
    for path in ("/painter/nobody/jpg", f"/painter/{i}/mp4", f"/painter/{i}/code", "/painter/..%2f..%2fapp/jpg", "/painter/%2e%2e/mp4", "/painter/painter.json/jpg"):
        assert api.get(path, headers=head(OWNER)).status_code == 404, path
    seen = api.get("/painter", headers=head(OWNER)).text
    assert "film(" not in seen and "/tmp" not in seen                       # no code and no path of the machine
    post = lambda **d: api.post("/painter", data={"init_data": signed(OWNER), **d}).status_code  # noqa: E731
    assert (post(act="up", id="nobody"), post(act="draw", text="  "), post(act="rm", id=i), post(act="change", id=i)) == (404, 422, 422, 422)


def test_the_sheet_from_beginning_to_end(B, web, tmp_path, monkeypatch):
    import painter
    import painter_bot
    monkeypatch.setattr(painter, "_dir", lambda: tmp_path)
    monkeypatch.setattr(B, "GEMINI_KEY", "x")
    import threading
    n, go = [], threading.Event()

    def ask(parts, tokens, read):
        go.wait(20)
        n.append("".join(p.get("text", "") for p in parts))
        return read(f"```js\n// see: a sun, sky\n{FILM}\n```") if read else {"missing": [], "wrong": [], "clean": 9}
    monkeypatch.setattr(painter, "_owner_ask", ask)
    painter.forget()
    painter.jobs.clear()
    painter_bot.wire(tell=B.tell, out=B.outbox, link=B.report_link, dir=lambda: tmp_path / "out")
    B.outbox.clear()
    api = web()
    look = lambda: api.get("/painter", headers=head(OWNER)).json()  # noqa: E731
    do = lambda **d: api.post("/painter", data={"init_data": signed(OWNER), **d}).json()  # noqa: E731
    assert look()["drawn"] == [] and do(act="draw", text="شمس في السماء")["ok"]
    assert look()["now"]["order"] == "شمس في السماء" and not do(act="draw", text="جمل")["ok"]   # one at a time, and it is told
    go.set()
    assert wait(lambda: not look()["now"])
    x = look()["drawn"][0]
    assert not x["film"] and api.get(f"/painter/{x['id']}/jpg", headers=head(OWNER)).content[:2] == b"\xff\xd8"
    assert not B.outbox                                                     # he is looking: nothing is sent beside it
    assert painter_bot.last(OWNER) == x["id"] and do(act="down", id=x["id"])["ok"] and look()["drawn"][0]["rate"] == -1
    assert do(act="change", id=x["id"], text="كبّر الشمس")["ok"] and wait(lambda: not look()["now"]) and "كبّر الشمس" in "".join(n)
    y = look()["drawn"][0]
    assert y["id"] != x["id"] and do(act="up", id=y["id"])["ok"] and look()["liked"] == 1
    assert do(act="film", id=y["id"])["ok"] and api.get(f"/painter/{y['id']}/mp4", headers=head(OWNER)).status_code == 404   # not before it is whole
    assert wait(lambda: look()["drawn"][0]["film"], 60)
    r = api.get(f"/painter/{y['id']}/mp4", headers=head(OWNER))
    assert r.headers["content-type"] == "video/mp4" and b"ftyp" in r.content[:16]
    assert wait(lambda: B.outbox) and B.outbox.popleft()["method"] == "sendVideo"               # the film is in the chat too
    painter_bot._seen.clear()                                               # he closed the app: the stills come to Telegram
    assert do(act="draw", text="قمر")["ok"]
    painter_bot._seen.clear()
    assert wait(lambda: B.outbox) and "قمر" in B.outbox[0]["params"]["caption"]
    painter.forget()


# ------------------------------------------------------------------ 7.1 in the middle of his video
def jpg(size=(360, 640), color="#7a5a3a", fmt="JPEG"):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, fmt)
    return b.getvalue()


def place(**k):
    import base64
    return json.dumps({"as": "over", "secs": 2, "ratio": "9:16", "words": "", "pics": [base64.b64encode(jpg()).decode()] * 3, **k})


@pytest.mark.parametrize("bad", [{"as": "x"}, {"ratio": "9:99"}, {"secs": "nan"}, {"secs": -1}, {"secs": None}, {"pics": []}, {"pics": ["%%%"]}, {"pics": ["aGVsbG8="]}, {"pics": 7}, {"pics": [5]}, "png", "wide", "[]", "{"])
def test_a_wrong_place_is_refused(B, P, web, bad):
    import base64
    raw = bad if isinstance(bad, str) and bad in "[]{" else place(pics=[base64.b64encode(jpg(fmt="PNG") if bad == "png" else jpg((4000, 20))).decode()]) if isinstance(bad, str) else place(**bad)
    r = web().post("/painter", data={"init_data": signed(OWNER), "act": "draw", "text": "سهم", "place": raw})
    assert r.status_code == 422 and not P[2]


def test_ideas_only_for_the_owner(B, P, web, monkeypatch):
    monkeypatch.setattr(P[0], "_owner_ask", lambda *a: {"ideas": ["سهم على الفنجان", "no arabic here", 7, "دايرة على الوجه", "بار اسم لوطى", "رابعة"]})
    api = web()
    assert api.post("/painter", data={"init_data": signed(ALICE), "act": "ideas", "place": place()}).status_code == 403
    assert api.post("/painter", data={"init_data": signed(OWNER), "act": "ideas"}).status_code == 422
    assert api.post("/painter", data={"init_data": signed(OWNER), "act": "ideas", "place": place()}).json()["ideas"] == ["سهم على الفنجان", "دايرة على الوجه", "بار اسم لوطى"]


def test_the_film_that_goes_over_a_video(tmp_path):
    """multiplied by its right half and with its left half added, it is the same picture as the still that he said yes to"""
    import subprocess

    import numpy as np
    import painter
    from PIL import Image
    p = painter.place("over", 1, "9:16", "", [jpg()])
    code = painter.fit('film({d:9,bg:"night",ratio:"1:1"});put("ring",{x:.5,y:.3,w:.6,t:0});put("label",{x:.5,y:.8,w:.8,text:"ربيع",sub:"قهواجي"});', p)
    m = brush.movie(code, tmp_path / "o.mp4", fps=30, scale=2 / 3, clear=True)
    assert (m["w"], m["hh"], m["d"], m["n"]) == (1440, 1280, 1, 30)
    _, (a,) = brush.clear_stills(code, times=[.5], scale=2 / 3)
    assert a[..., 3].min() == 0 and a[..., 3].max() == 255 and (a[..., :3] <= a[..., 3:4]).all()
    want = np.asarray(brush.over(a, p["pics"][0]), np.float32)
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(tmp_path / "o.mp4"), "-vf", "select=eq(n\\,15),scale=in_color_matrix=bt709", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    f = np.frombuffer(raw, np.uint8).reshape(1280, 1440, 3).astype(np.float32)
    under = np.asarray(Image.open(io.BytesIO(jpg())).convert("RGB").resize((720, 1280)), np.float32)
    got = np.clip(under * f[:, 720:] / 255 + f[:, :720], 0, 255)
    assert np.abs(got - want).mean() < 1.5 and np.percentile(np.abs(got - want), 99) < 24


def test_a_drawing_in_a_video_from_beginning_to_end(B, web, tmp_path, monkeypatch):
    import painter
    import painter_bot
    monkeypatch.setattr(painter, "_dir", lambda: tmp_path)
    monkeypatch.setattr(B, "GEMINI_KEY", "x")
    seen = []

    def ask(parts, tokens, read):
        seen.append(parts)
        return read('```js\n// see: a ring\nfilm({d:2, bg:"night"});put("ring",{x:.5,y:.4,w:.7,t:.1});\n```') if read else {"missing": [], "wrong": [], "clean": 9}
    monkeypatch.setattr(painter, "_owner_ask", ask)
    painter.forget()
    painter.jobs.clear()
    painter_bot.wire(tell=B.tell, out=B.outbox, link=B.report_link, dir=lambda: tmp_path / "out")
    B.outbox.clear()
    api = web()
    look = lambda: api.get("/painter", headers=head(OWNER)).json()  # noqa: E731
    do = lambda **d: api.post("/painter", data={"init_data": signed(OWNER), **d}).json()  # noqa: E731
    r = do(act="draw", text="دايرة على الفنجان", place=place(words="شوف الفنجان"))
    assert r["ok"] and wait(lambda: not look()["now"])
    v = look()
    x = v["place"]
    assert x["job"] == r["job"] and x["as"] == "over" and not v["drawn"]                          # it is the editor's: the sheet of the home page doesn't show it
    assert "شوف الفنجان" in seen[0][0]["text"] and "SEE-THROUGH" in seen[0][0]["text"] and any("inlineData" in p for p in seen[0])
    laid, kept = api.get(f"/painter/{x['id']}/jpg", headers=head(OWNER)).content, painter.still_of(x["id"])
    assert laid[:2] == b"\xff\xd8" and laid != kept                         # what is written down has no picture of his video
    assert do(act="film", id=x["id"])["ok"] and wait(lambda: look()["place"]["film"], 60)
    assert api.get(f"/painter/{x['id']}/mp4", headers=head(OWNER)).content[4:8] == b"ftyp" and not B.outbox
    assert api.post("/painter", data={"init_data": signed(OWNER), "act": "change", "id": x["id"], "text": "أصغر"}).status_code == 422       # a change needs its place
    f = painter.pack(tmp_path / "c.zip")
    painter.forget()
    painter.unpack(f.read_bytes())
    assert painter.one(x["id"])["over"] is True
    painter.forget()


def test_no_drawing_lies_on_a_face(P, monkeypatch):
    p = P[0].place("over", 2, "9:16", "", [jpg()] * 3)
    p["faces"] = [[(.35, .2, .3, .17)]] * 3
    on, off = 'film({d:2});put("badge",{x:.5,y:.28,w:.5,t:0,text:"50"});', 'film({d:2});put("badge",{x:.5,y:.75,w:.5,t:0,text:"50"});'
    assert "covers the face" in P[0].look_over(P[0].fit(on, p), p)[3][0] and P[0].look_over(P[0].fit(off, p), p)[3] == []
    asked = []
    monkeypatch.setattr(P[0], "_faces", lambda im: [(.35, .2, .3, .17)])
    P[0].draw("سوم", lambda parts, n, read: asked.append(parts[0].get("text", "")) or (read(f"```js\n{off}\n```") if read else {"clean": 9}), p=p, d=json.loads(json.dumps(P[0].FRESH)))
    assert "x 0.50, y 0.2" in asked[0]


@pytest.mark.parametrize("a,b", [('put("ring", {x:.5, c:{main:"#fff"});', 'put("ring", {x:.5, c:{main:"#fff"}});'), ('put("sun", {x:.5, t:.0.8});', 'put("sun", {x:.5, t:0.8});'), ('say("a { b", {x:.5});', 'say("a { b", {x:.5});')])
def test_small_slips_are_repaired(P, a, b):
    assert P[0].program(f"```js\nfilm({{d:3}});\n{a}\n```")["code"].split("\n")[1] == b


def test_nothing_lies_on_the_words(P):
    c = 'film({d:4});\nput("label", {x:.5, y:.85, w:.7, t:.2, c:{main:"#fff"}, text:"ربيع"});\nput("coffee", {x:.5, y:.92, w:.4, c:{main:"#fff"}});\nput("steam", {x:.5, y:.88, w:.3});\nput("bird", {x:.5, y:.3, w:.3});\nput("ring", {x:.5, y:.85, w:.3});'
    assert P[0].uncover(c.split('\nput("bird"')[0], "9:16").strip().split("\n") == c.split("\n")[:2]             # also when it is the last line
    assert P[0].uncover(c, "9:16").split("\n") == ["film({d:4});", c.split("\n")[1], 'put("bird", {x:.5, y:.3, w:.3});', 'put("ring", {x:.5, y:.85, w:.3});']
