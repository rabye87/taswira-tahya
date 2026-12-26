"""7.0 The painter: a program that a model wrote has no way out, only the owner reaches it, and a copy from the chat can't bring anything but drawings."""
import io
import json
import time
import zipfile

import pytest
from conftest import ALICE, OWNER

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
