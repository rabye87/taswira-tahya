"""9.3 The engineer as a designer, and the second pair of eyes on its code: a change of the look is only numbers and colours in rules that exist, what is published
is made again from these small changes, nothing goes out without the owner's word. No model is asked here.
With SURF_DIR=<folder where the browser is already unpacked> the real screens of the app are opened and measured too."""
import hashlib
import json
import os
import time

import bench
import code_map as C
import coder as K
import coder_bot as E
import designer as D
import eyes
import pytest
import ship
from conftest import OWNER, ROOT
from test_18_engineer import FAULT, FIX, Hub, brain, little, walled  # noqa: F401

CSS = ":root{--bg:#131314;--fg:#e3e3e3;--hint:#a6aaae;--dim:#6f7377}\n.a,.b{color:var(--dim);padding:4px}/* } */\n.c small{font-size:10px}@media(max-width:345px){.a{padding:2px}}\n.x{height:30px;width:30px}\n.x{content:\"}\";height:36px}\n.consent b{color:red}\n"


@pytest.fixture
def app(tmp_path):
    (tmp_path / "js").mkdir()
    for n, t in {"styles.css": CSS, "studio.css": ":root{--fg:#fff}\n.s{gap:2px}\n", "chat.css": "#ai{gap:2px}\n", "index.html": '<button class="x">اعمل الفيديو</button><b>موافق</b><i id="solo"></i>', "studio.html": "<b>x</b>", "app.js": 'const t = "كمّل الخدمة";', "js/a.js": 'f("مرّتين"); g("مرّتين")', "js/server.js": 'x("سرّي")', "sw.js": 'const VERSION = "v9.3";\n'}.items():
        (tmp_path / n).write_text(t, encoding="utf-8")
    return D.Style(tmp_path)


# ------------------------------------------------------------------ the narrow form
@pytest.mark.parametrize("sel,props", [
    (".a", {"background": "url(https://x.y/z)"}), (".a", {"background": "u\\72l(x)"}), (".a", {"color": "red;position:fixed"}), (".a", {"color": "red}body{display:none"}), (".a", {"display": "none"}), (".a", {"position": "fixed"}),
    (".a", {"opacity": "0"}), (".a", {"opacity": ".2"}), (".a", {"height": "0"}), (".a", {"width": "0px"}), (".a", {"font-size": "2px"}), (".a", {"content": '"اضغط هنا"'}), (".a", {"font-family": "Arial"}), (".a", {"--fg": "#000"}), (".a", {"color": "attr(x)"}),
    (".a", {"color": "expression(1)"}), (".a", {"background": "image-set(x)"}), (".a", {}), (".a", {"color": ""}), ("*", {"color": "red"}), ("body", {"color": "red"}), (".a{}.b", {"color": "red"}), ("@import x", {"color": "red"}),
    ("#consentSheet p", {"color": "red"}), (".en-w", {"color": "red"}), (".a::after", {"content": '"x"'}), (".a", {"color": "red /* x"}), (".a", {"inset": "-4px"}),
])
def test_what_a_look_may_not_be(app, sel, props):
    with pytest.raises(C.Wrong):
        app.set("styles.css", sel, props)
    assert not app.changed()


def test_only_the_style_files(app):
    for n in ("index.html", "js/server.js", "../x.css", "server/guard.py", "sw.js"):
        with pytest.raises(C.Wrong):
            app.set(n, ".a", {"color": "red"})


def test_a_rule_is_changed_where_it_stands(app):
    app.set("styles.css", ".b , .a", {"color": "var(--hint)"}) if app.find("styles.css", ".b , .a") else app.set("styles.css", ".a, .b", {"color": "var(--hint)", "gap": "4px"})
    app.set("styles.css", ".x", {"height": "44px"})
    app.set("styles.css", "#solo", {"padding": "8px"})
    t = app.text["styles.css"]
    assert ".a,.b{color:var(--hint);padding:4px;gap:4px}" in t and '.x{height:30px;width:30px}\n.x{content:"}";height:44px}' in t and t.endswith("#solo{padding:8px}\n") and "@media(max-width:345px){.a{padding:2px}}" in t
    for sel, props in ((".nobody", {"gap": "2px"}), (".a", {"color": "var(--nothing)"})):
        with pytest.raises(C.Wrong):
            app.set("styles.css", sel, props)
    assert D.replay(app.old, app.did) == app.changed()
    app.back()
    assert not app.changed() and not app.did


def test_the_apps_own_rules_are_read():
    s = D.Style(ROOT)
    for n, t in s.old.items():
        r = D.rules(t)
        assert len(r) > 60 and all(t[a - 1] == "{" and t[b] == "}" for _, _, a, b in r), n
    assert s.tokens("styles.css")["--hint"].startswith("#") and D.ratio("#000000", "#ffffff") == 21


def test_colours_that_can_be_read():
    l = D.readable("#6f7377", "#131314", 4.5, {"--hint": "#a6aaae", "--dim": "#6f7377", "--bg": "#131314"})
    assert l[0] == "var(--hint)" and D.ratio(l[1], "#131314") >= 4.5 and D.ratio(D.readable("#999999", "#ffffff")[-1], "#ffffff") >= 4.5


@pytest.mark.parametrize("old,new,good", [("اعمل الفيديو", "ابدا الفيديو", True), ("كمّل الخدمة", "واصل", True), ("مرّتين", "زوز", False), ("سرّي", "علني", False), ("موافق", "كمّل", False), ("اعمل الفيديو", '"><script>', False), ("اعمل الفيديو", "${x}", False), ("اعمل الفيديو", "https://x.y", False), ("ما فماش", "x", False), ("اعمل الفيديو", "ا" * 80, False)])
def test_words_take_the_place_of_words(app, old, new, good):
    t = D.app_texts(app.root)
    assert "js/server.js" not in t
    if good:
        D.reword(app, t, old, new)
        n = app.did[0]["file"]
        assert app.text[n] == t[n].replace(old, new) and D.replay({n: t[n]}, app.did) == {n: app.text[n]}
    else:
        with pytest.raises(C.Wrong):
            D.reword(app, t, old, new)
        assert not app.changed()


def test_words_that_stand_twice_are_changed_where_he_looks(app):
    t = {"index.html": "<b>نبداو</b>", "app.js": 'x("نبداو")', "js/a.js": 'y("نبداو"); z("نبداو")'}
    D.reword(app, t, "نبداو", "يالله نبداو", "index.html")
    assert app.changed() == {"index.html": "<b>يالله نبداو</b>"}
    for page in ("", "js/a.js"):
        with pytest.raises(C.Wrong):
            D.reword(app, t, "نبداو", "هيّا", page)


def test_every_look_has_its_number():
    import re
    assert D.newer('const VERSION = "v9.3";') == 'const VERSION = "v9.3.00.1";' and D.newer(D.newer('const VERSION = "v9.3.2";')) == 'const VERSION = "v9.3.2.00.2";'
    assert "taswira-shell-v9.3.00.1".startswith("taswira-shell-v9.3")          # the page waits for the cache that begins with its own number (index.html)
    assert re.search(r'indexOf\("taswira-shell-v" \+ V\) === 0', (ROOT / "index.html").read_text(encoding="utf-8"))
    with pytest.raises(C.Wrong):
        D.newer("const V = 1")


def screen(words=3, acts=2, tall=800, out=()):
    return {"words": words, "acts": acts, "tall": tall, "out": list(out), "told": [], "shot": None}


def test_nothing_may_be_lost_and_nothing_new_be_wrong():
    b, x = {"screens": {"home": screen()}}, {"kind": "small", "at": ".a", "screen": "home", "t": ""}
    assert not D.lost(b, {"screens": {"home": screen()}})
    for a in (screen(words=2), screen(acts=1), screen(tall=1200)):
        assert D.lost(b, {"screens": {"home": a}})
    b["screens"]["home"]["shape"], flat = {"#go|اعمل": 9.0, "a|x": 1.0}, screen()
    assert "اعمل" in D.lost(b, {"screens": {"home": {**flat, "shape": {"#go|اعمل": 1.0, "a|x": 1.0}}}}) and not D.lost(b, {"screens": {"home": {**flat, "shape": {"#go|اعمل": 4.0}}}})
    assert D.lost(b, {"screens": {}}) and D.fresh([x], [x]) == [] and D.fresh([x], [x, x]) == [x] and D.fresh([x], [{**x, "kind": "over"}])


def test_a_big_tick_is_not_a_repair(app):
    g = {"kind": "finger", "at": ".kv > input", "w": 30, "h": 30, "screens": ["home"], "rule": {"file": "styles.css", "sel": ".x input[type=checkbox]", "prop": "width", "val": "20px"}}
    assert D.ways(g, app) == []


# ------------------------------------------------------------------ the owner's word
@pytest.fixture
def table(app, monkeypatch, tmp_path):
    app.set("styles.css", ".x", {"height": "44px"})
    old = {n: (app.root / n).read_text(encoding="utf-8") for n in ("styles.css", "sw.js", "index.html")}
    hub = Hub({**old, "server/files.json": "{}"})
    monkeypatch.setattr(K, "_file", lambda: tmp_path / "m" / "coder.json")
    monkeypatch.setitem(K._D, "d", None)
    monkeypatch.setattr(ship, "_call", hub.call)
    monkeypatch.setattr(ship.updates, "_get", lambda u, most=0: hub.commits[u.split("/")[5]]["/".join(u.split("/")[6:])].encode())
    monkeypatch.setitem(ship._K, "key", "")
    monkeypatch.setenv("GITHUB_FIX_KEY", "k")
    out, did = [], []
    monkeypatch.setattr(E, "_restart", lambda: did.append("restart"))
    E.wire(out=out, tell=lambda c, x: None, link=lambda p: "/dl/" + p.name, dir=lambda: tmp_path, commit=lambda: "z" * 40, idle=lambda: True, log=lambda a, b: None)
    files = {**app.changed(), "sw.js": D.newer(old["sw.js"])}
    j = {"id": 1, "t": time.time(), "state": "ready", "say": "", "src": "owner", "kind": "design", "words": "كبّر الزرّ", "fault": "", "base": hub.refs["heads/main"], "files": files, "did": list(app.did), "was": {n: hashlib.sha256(old[n].encode()).hexdigest() for n in files},
         "diff": "+x", "check": "", "why": "", "size": [1, 1], "broke": "كبّر الزرّ", "change": "الزرّ أكبر", "proof": {"screens": 12, "found": 1, "left": 0}, "second": {"seen": True, "good": True}}
    j["seal"] = K.seal(j)
    K.load().update(jobs=[j], n=1)
    return hub, j, out, did


def test_his_tap_publishes_the_look_and_takes_it_back(table):
    hub, j, out, did = table
    assert hub.log == [] and "🚀" in E.publish("1") and j["state"] == "live" and did == []                    # the server goes on
    now = hub.commits[hub.refs["heads/main"]]
    assert "height:44px" in now["styles.css"] and "v9.3.00.1" in now["sw.js"] and now["server/files.json"] == "{}"
    assert "↩️" in E.undo("1") and hub.commits[hub.refs["heads/main"]]["styles.css"] == CSS and "v9.3.00.2" in hub.commits[hub.refs["heads/main"]]["sw.js"]


@pytest.mark.parametrize("how", ["other text", "more files", "code", "closed", "moved", "no version", "altered"])
def test_only_the_small_changes_go_this_way(table, how):
    hub, j, out, did = table
    was = hub.refs["heads/main"]
    f = dict(j["files"])
    if how == "other text":
        f["styles.css"] += "body{display:none}\n"
    if how == "more files":
        f["index.html"] = "<script>x</script>"
        j["was"]["index.html"] = hashlib.sha256(hub.commits[was]["index.html"].encode()).hexdigest()
    if how == "code":
        f["server/guard.py"] = "x"
    if how == "closed":
        f["js/server.js"] = "x"
    if how == "moved":
        j["was"]["styles.css"] = "0" * 64
    if how == "no version":
        f.pop("sw.js")
    j["files"] = f
    if how != "altered":
        j["seal"] = K.seal(j)
    else:
        j["files"] = {**f, "styles.css": CSS}
    assert "⚠️" in E.publish("1") and hub.refs["heads/main"] == was and j["state"] in ("ready", "failed")


def test_without_the_key_nothing_goes_out(table, monkeypatch):
    hub, j, out, did = table
    monkeypatch.setenv("GITHUB_FIX_KEY", "")
    assert E.publish("1") == E.NO_KEY and hub.log == [] and j["state"] == "ready"


def test_his_words_find_the_designer(monkeypatch):
    for t, yes in (("كبّر الأزرار متاع الصفحة الأولى", True), ("الكتابة في الإعدادات ما تتقراش", True), ("بدّل لون الزرّ", True), ("حسّن الـ design", True), ("الفيديو يوصلني مرّتين", False), ("الكتابة على الفيديو صغيرة، كبّرها", False), ("السرفار يوقف", False)):
        assert E.looks(t) is yes, t
    said = []
    monkeypatch.setattr(K, "start", lambda done, **k: said.append(k) or "1")
    E.on_text(OWNER, "مهندس: design", lambda *a: None)
    E.on_text(OWNER, "مهندس: كبّر الأزرار", lambda *a: None)
    E.on_text(OWNER, "مهندس: الفيديو يوصلني مرّتين", lambda *a: None)
    assert [(k["design"], k["words"]) for k in said] == [(True, ""), (True, "كبّر الأزرار"), (False, "الفيديو يوصلني مرّتين")]


def test_the_engineer_does_not_change_its_own_eyes():
    assert all(C.SHUT.fullmatch(f"server/{n}.py") for n in ("eyes", "designer", "coder", "ship"))


def test_an_answer_about_the_look_is_read():
    n, t = K.unpack('```\nANSWER 7\n{"why": "x", "changes": [{"file": "styles.css", "selector": ".x", "set": {"gap": "4px"}}], "texts": []}\n=== END\n```')
    assert n == "7" and json.loads(t)["changes"][0]["selector"] == ".x"


def test_ideas_are_his_language_and_have_no_address():
    b = {"screens": {"home": {"shot": b"x"}, "studio": {"shot": b"x"}}}
    good = {"screen": "home", "see": "العنوان صغير", "do": "كبّر العنوان"}
    see = lambda p, s: json.dumps({"ideas": [good, {**good, "do": "حلّ https://x.y"}, {**good, "screen": "bank"}, {**good, "do": "make it big"}, "x"]}, ensure_ascii=False)  # noqa: E731
    assert D.critic(b, see) == [good]


def test_only_our_own_pictures_go_to_the_model(monkeypatch):
    import types

    import elders
    sent = []
    monkeypatch.setattr(elders, "awake", lambda k=None: ["gemini-4-hydrogen"])
    monkeypatch.setattr(elders.gem.web, "post", lambda u, **k: sent.append(k["json"]) or types.SimpleNamespace(status_code=200, text="", json=lambda: {"candidates": [{"content": {"parts": [{"text": "{}"}]}}]}))
    assert elders.ask("look", shots=[b"jpg"], k="k")[1] == "gemini-4-hydrogen"
    p = sent[0]["contents"][0]["parts"]
    assert p[0] == {"text": "look"} and p[1]["inlineData"]["mimeType"] == "image/jpeg" and len(p) == 2


@pytest.fixture
def studio_of(app, monkeypatch, tmp_path):
    """The whole work on the look, with pretended eyes: every screen is measured from the text of the style"""
    monkeypatch.setattr(K, "_file", lambda: tmp_path / "m" / "coder.json")
    monkeypatch.setitem(K._D, "d", None)
    monkeypatch.setitem(K.S, "app", lambda: "a" * 40)
    monkeypatch.setattr(K, "source", lambda c, f, app=False: type("T", (), {"root": tmp_path}))

    class Glass:
        def __init__(self, root):
            self.over = {}

        close = size = go = lambda self, *a: None

        def js(self, code, wait=0):
            return {"parts": [{"at": "#x", "t": "اعمل", "box": [0, 0, 36, 36], "px": 14, "w": "700", "fg": "#ffffff", "act": True}], "rules": [{"f": "styles.css", "m": "", "s": ".x", "d": "height:36px"}, {"f": "styles.css", "m": "", "s": "#consentSheet", "d": "x"}]}
    monkeypatch.setattr(eyes, "Eye", Glass)

    def walk(l, screens=None, pictures=False, width=390):
        l = l if isinstance(l, list) else [l]
        t = l[0].over.get("styles.css", CSS)
        small = "height:36px" in t
        out = [{"kind": "finger", "at": "h2 > button.x", "t": "سكّر", "screen": "home", "w": 36, "h": 36, "box": [0, 0, 36, 36], "rule": {"file": "styles.css", "sel": ".x", "prop": "height", "val": "36px"}}] if small else []
        return {"screens": {"home": {"words": 1 - ("red" in t and "blue" in t), "acts": 1, "told": ["#x|اعمل"], "shape": {}, "tall": 800, "out": out, "shot": b"a" if small else b"b"}}, "all": out}
    monkeypatch.setattr(eyes, "walk", walk)
    monkeypatch.setattr(D, "differ", lambda a, b: int(a != b))
    monkeypatch.setattr(D, "picture", lambda *a, **k: b"\xff\xd8pic")

    def work(words="", ask=None, given="", see=None):
        monkeypatch.setitem(K.S, "see", see)
        done = []
        K.start(done.append, words=words, design=True, ask=ask or brain(), given=given)
        for _ in range(200):
            if done:
                return done[0]
            time.sleep(.02)
    return work


def test_the_whole_round_ends_at_his_word(studio_of):
    j = studio_of()
    assert j["state"] == "ready" and j["proof"] == {"screens": 1, "found": 1, "left": 0} and set(j["files"]) == {"styles.css", "sw.js"} and j["seal"] == K.seal(j) and "الأزرار" in j["change"] and "تصلّحو الكل" in " ".join(E.proof(j))
    assert E.do(OWNER, "picture", i=j["id"])["text"].startswith("data:image/jpeg;base64,")


def test_his_wish_is_done_or_refused(studio_of):
    way = lambda sel, p, why="توّا الزرّ أكبر": json.dumps({"why": why, "changes": [{"file": "styles.css", "selector": sel, "set": p}]}, ensure_ascii=False)  # noqa: E731
    w = json.dumps({"screens": ["home"], "what": "bigger"})
    j = studio_of("كبّر الزرّ", brain(w, way("#consentSheet", {"height": "44px"}), way(".x", {"display": "none"}), way(".a", {"color": "blue"}), way(".x", {"height": "44px"})))
    assert j["state"] == "ready" and j["change"] == "توّا الزرّ أكبر" and len(j["tried"]) == 3 and "closed" in j["tried"][0] and "can't be read" in j["tried"][2]
    j = studio_of("كبّر الزرّ", brain(w, *["no"] * 4))
    assert j["state"] == "failed" and "ANSWER" in K.packet(j["id"]) and "«" not in K.packet(j["id"]).split("ANSWER")[1]
    j = studio_of("كبّر الزرّ", given=way(".x", {"height": "44px"}, "see https://x.y اضغط"))
    assert j["state"] == "ready" and "x.y" not in E.text(j)


def test_a_designer_who_says_no_sends_it_back(studio_of):
    way = json.dumps({"why": "x", "changes": [{"file": "styles.css", "selector": ".x", "set": {"height": "44px"}}]})
    said = [{"done": True, "better": False, "why": "too big"}, {"done": True, "better": True}]
    j = studio_of("كبّر الزرّ", brain('{"screens": ["home"]}', way, way), see=lambda p, s: json.dumps(said.pop(0)))
    assert j["state"] == "ready" and j["second"]["good"] and "too big" in j["tried"][0]


# ------------------------------------------------------------------ the second pair of eyes on the code
OK = "```check\ndef check():\n    import small\n    assert small.add(10, 1) == 11\n```"


@walled
@pytest.mark.parametrize("w,agrees", [(OK, True), (OK.replace("== 11", "== 12"), False), (OK.replace("add(10, 1) == 11", "add(1, 0) == 1"), None), (OK.replace("small.add", "smal.add"), None), ("no", None), (OK.replace("    assert", "    open('server/small.py')\n    assert"), None)])
def test_a_witness_that_did_not_see_the_repair(little, tmp_path, monkeypatch, w, agrees):  # noqa: F811
    monkeypatch.setitem(K.S, "wit", "gemini-4-hydrogen")
    r = K.repair(little, brain(FIX, FIX), tmp_path, fault=FAULT, witness=lambda p: w)
    assert r["ok"] and r["witness"] is agrees and r["doubt"] is (agrees is not True)          # 9.9 what nobody could show is not sure


@walled
def test_a_small_models_no_is_no_proof(little, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setitem(K.S, "wit", "gemma")
    r = K.repair(little, brain(FIX), tmp_path, fault=FAULT, witness=lambda p: OK.replace("== 11", "== 12"))
    assert r["ok"] and r["witness"] is None and r["doubt"]


@walled
def test_a_repair_that_only_fits_its_own_proof_is_sent_back(little, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setitem(K.S, "wit", "gemini-4-hydrogen")
    narrow, seen = FIX.replace("return a + b", "return 5"), []
    ask = brain(narrow, FIX)
    r = K.repair(little, ask, tmp_path, fault=FAULT, witness=lambda p: seen.append(p) or OK)
    assert r["ok"] and "return a + b" in r["diff"] and r["witness"] is True and "independent test" in ask.asked[1] and "return 5" not in seen[0]


@walled
def test_an_old_repair_is_not_broken_again(little, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(K, "kept", lambda: [("r1", "def check():\n    import small\n    assert small.add(0, 0) == 0\n"), ("stale", "def check():\n    import small\n    assert small.gone() == 0\n"), ("other", "def check():\n    import nothing\n")])
    ask = brain(FIX.replace("return a + b", "return a + b if a else 9"), FIX)
    r = K.repair(little, ask, tmp_path, fault=FAULT)
    assert r["ok"] and "repaired before" in ask.asked[1] and "if a else" not in r["diff"]


@walled
def test_the_values_are_told(little):  # noqa: F811
    b = bench.check(little.root, "def check():\n    import small\n    assert small.add('x', 3) == 5\n")
    assert b["err"]["at"] == {"a": "str 'x'", "b": "int 3"} and "a = str 'x'" in K._wrong(b)


@walled
def test_a_new_version_that_brings_a_mistake_back_is_told(little, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(K, "_file", lambda: tmp_path / "m" / "coder.json")
    monkeypatch.setitem(K._D, "d", None)
    monkeypatch.setitem(K._B, "d", {"lessons": [], "exam": []})
    monkeypatch.setitem(K.S, "commit", lambda: "a" * 40)
    K.keep_proof({"id": 4, "check": "def check():\n    import small\n    assert small.add(2, 2) == 0\n", "words": "", "broke": "الحساب"})
    assert K.watch(little) == [] and K.watch(little) == []
    monkeypatch.setitem(K.S, "commit", lambda: "b" * 40)
    (little.root / "server" / "small.py").write_text("def add(a, b):\n    return a + b\n")
    assert K.watch(little) == ["الحساب"]


@walled
@pytest.mark.parametrize("who,wit,w,sure", [("gemma", "gemma", "no", False), ("gemma", "gemma", OK, True), ("gemini-4-hydrogen", "gemini-3.8-flash", "no", True)])
def test_a_small_model_alone_is_never_sure_from_words(little, tmp_path, monkeypatch, who, wit, w, sure):  # noqa: F811
    monkeypatch.setitem(K.S, "who", who)
    monkeypatch.setitem(K.S, "wit", wit)
    r = K.repair(little, brain('{"words": ["add"], "files": ["small.py"]}', '{"names": ["small.py:add"]}', FIX, '{"ends": true}'), tmp_path, words="الحساب متاع الأرقام غالط", witness=lambda p: w)
    assert r["ok"] and r["doubt"] is (not sure)


# ------------------------------------------------------------------ the real screens
seeing = pytest.mark.skipif(not os.environ.get("SURF_DIR"), reason="no browser unpacked")


@seeing
def test_the_real_app_is_seen_measured_and_repaired(tmp_path):
    import shutil
    r = tmp_path / "app"
    shutil.copytree(ROOT, r, ignore=shutil.ignore_patterns(".git", "library", "lib", "models", "server", "tests", "motion", "colab"))
    (r / "styles.css").write_text((r / "styles.css").read_text(encoding="utf-8") + "\n.mk .try button{color:#c08a20;min-height:24px;height:24px}\n#toCopy{font-size:9px}\n", encoding="utf-8")
    e = eyes.Eye(r)
    try:
        s = D.Style(r)
        b = eyes.walk(e, ["home"], True)
        k = {(x["kind"], x["at"]) for x in b["all"]}
        assert {("contrast", "#mkTry > button"), ("finger", "#mkTry > button")} <= k and not {u for u in e.missing if "app.invalid" in u and "library" not in u and "lib/" not in u}
        g = D.groom(e, s, b)
        a = D.look(e, s, ["home"], True)
        assert g["did"] and not D.fresh(b["all"], a["all"]) and D.score(a["all"]) < D.score(b["all"]) / 3 and not D.lost(b, a) and D.replay(s.old, s.did) == s.changed()
        assert D.picture(e, b, a, {"home": "الصفحة الأولى"})[:2] == b"\xff\xd8"
        for u in ("https://example.com/", "file:///etc/passwd", eyes.HOST + "../server/app.py", eyes.HOST + ".git/config", eyes.HOST + "%2e%2e/x"):
            assert e.file(u) is None
    finally:
        e.close()
