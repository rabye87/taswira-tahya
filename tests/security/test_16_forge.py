"""8.0 The inventor: what the AI writes is read before a phone gets it, who may ask, and the owner's list of wishes."""
import json

import pytest
from conftest import ALICE, OWNER, signed

GOOD = "vec3 fx(vec2 uv, float t) { vec3 c = tex(uv); for (int i = 0; i < 4; i++) { c += 0.01 * uS * sin(t + float(i)); } return c; }"
ANSWER = f"//= name: غبرة ذهب\n//= say: غبرة تطلع\n{GOOD}\n//= name: ثانية\n//= say: حاجة\n{GOOD.replace('0.01', '0.02')}\n"


@pytest.fixture
def F(B):
    import forge
    return forge


@pytest.mark.parametrize("bad", [
    "", "vec3 fx(vec2 uv, float t) { return tex(uv); }" * 200,
    GOOD.replace("i < 4", "i < 9000"), GOOD.replace("i++", "i--"), GOOD.replace("i < 4", "i > -1"), GOOD.replace("{ c += 0.01", "for (int j = 0; j < 3; j++) { i = 0; c += 0.01"),
    GOOD.replace("return c;", "while (true) {} return c;"), GOOD.replace("return c;", "do { } while (true); return c;"),
    GOOD.replace("return c;", "/* // */ while (true) {} // */\n return c;"),
    GOOD.replace("return c;", "for (;;) {} return c;"), GOOD.replace("c += 0.01", "i = 0; c += 0.01"),
    "#version 300 es\n" + GOOD, "#define X while\n" + GOOD, "uniform sampler2D q;\n" + GOOD, GOOD.replace("tex(uv)", "texture(uA, uv).rgb"),
    GOOD.replace("return c;", "gl_FragDepth = 1.; return c;"), GOOD.replace("return c;", "discard; return c;"), "void main() { }", "hello <script>alert(1)</script>",
    GOOD.replace("return c;", "`${alert(1)}` return c;"), GOOD.replace("return c;", "return ع;"), GOOD + "}", GOOD.replace("vec3 fx", "vec3 fy")])
def test_a_program_that_could_hang_or_reach_out_is_refused(F, bad):
    assert F.check(bad)


def test_the_examples_and_a_good_one_pass(F):
    assert F.check(GOOD) == ""
    assert F.check(GOOD.replace("return c;", "float i = 0.; i += 1.; for (int k = 0; k < 3; k++) c += i * 0.01; return c;")) == ""
    for k, s in F.SAMPLE.items():
        items = F.read(s)["items"]
        assert len(items) == 1 and F.check(items[0]["gl"]) == "", k


def test_a_wrong_one_is_written_again_once(F):
    asked = []

    def ai(parts, n, read):
        asked.append(parts[0]["text"])
        return read(ANSWER.split("//= name: ثانية")[0].replace("return c;", "while (true) {} return c;") if len(asked) == 1 else ANSWER.split("//= name: ثانية")[0])
    l = F.invent(ai, "سحر «ذهبي»", "fx", ["مطر"])
    assert len(asked) == 2 and len(l) == 1 and "while" not in l[0]["gl"] and "مطر" in asked[0] and "{" in asked[0] and "{{" not in asked[0].split("An example")[0]


def test_the_ways_in(api, B, F, monkeypatch):
    import painter
    monkeypatch.setattr(B, "GEMINI_KEY", "x" * 39)
    monkeypatch.setattr(painter, "_owner_ask", lambda parts, n, read: read(ANSWER))

    async def turn(*a, **k):
        return None
    monkeypatch.setattr(B, "ai_turn", turn)
    q = {"text": "سحر", "kind": "fx", "like": "[]"}
    assert api.post("/studio/invent", data=q).status_code in (401, 403, 422)
    assert api.post("/studio/invent", data={**q, "init_data": "user=%7B%22id%22%3A7%7D&hash=00"}).status_code in (401, 403)
    r = api.post("/studio/invent", data={**q, "init_data": signed(ALICE)})
    assert r.status_code == 200 and len(r.json()["items"]) == 2 and all(set(x) == {"n", "say", "gl"} for x in r.json()["items"])
    assert api.post("/studio/invent", data={**q, "kind": "../x", "init_data": signed(ALICE)}).status_code == 422
    assert api.post("/studio/invent", data={**q, "like": "{", "init_data": signed(ALICE)}).status_code == 422
    assert api.post("/studio/invent", data={**q, "code": "x" * 7000, "init_data": signed(ALICE)}).status_code == 422


def test_what_the_ai_breaks_never_leaves(api, B, F, monkeypatch):
    import painter
    monkeypatch.setattr(B, "GEMINI_KEY", "x" * 39)
    monkeypatch.setattr(painter, "_owner_ask", lambda parts, n, read: read(ANSWER.replace("return c;", "discard; return c;")))

    async def turn(*a, **k):
        return None
    monkeypatch.setattr(B, "ai_turn", turn)
    assert api.post("/studio/invent", data={"text": "x", "init_data": signed(ALICE)}).status_code == 502
    assert api.post("/studio/invent", data={"text": "x", "code": GOOD, "why": "nothing moves", "init_data": signed(ALICE)}).json() == {"items": []}


def test_only_the_owner_has_a_list_of_wishes(api, B, F, monkeypatch, tmp_path):
    import lipsync_agent
    import types
    db = types.SimpleNamespace(folder=str(tmp_path))
    monkeypatch.setattr(lipsync_agent, "memory", lambda: db)
    assert api.post("/wish", data={"init_data": signed(ALICE), "text": "نحب زر يبعث للواتساب"}).status_code == 403
    a = api.post("/wish", data={"init_data": signed(OWNER), "text": "نحب زر يبعث للواتساب"}).json()
    b = api.post("/wish", data={"init_data": signed(OWNER), "text": "نحب زر يبعث للواتساب توّا"}).json()
    assert a["times"] == 1 and b == {"n": a["n"], "times": 2}
    assert api.post("/wish", data={"init_data": signed(OWNER), "text": "?"}).json() == {}
    for i in range(40):
        api.post("/wish", data={"init_data": signed(OWNER), "text": f"كلمة{i} حاجة{i} أخرى{i}"})
    import contractors
    l = [p for p in contractors.load(db)["proposals"].values() if p.get("src") == "wish"]
    assert len(l) == 30 and all(p["kind"] == "build" and p["state"] == "waiting" for p in l)


def test_the_editor_reads_an_invention_from_the_ai(B):
    import studio
    p = {"v": 80, "dur": 10, "clips": [{"id": "a", "type": "image"}, {"id": "b", "type": "image"}], "made": [{"id": "mk1a", "name": "x"}, {"id": "mk2b", "name": "y", "pass": 1}, {"id": "../..", "name": "z"}, 7]}
    ops = [{"op": "invent", "what": "?", "text": "  عاصفة   رمل "}, {"op": "invent", "what": "fx", "text": "أخرى"}, {"op": "fx", "t": 0, "d": 9, "kind": "mk1a"}, {"op": "fx", "t": 0, "d": 9, "kind": "mk2b"}, {"op": "fx", "t": 0, "d": 9, "kind": "mk9"},
           {"op": "trans", "clip": "b", "kind": "mk2b"}, {"op": "trans", "clip": "b", "kind": "mk1a"}, {"op": "fx", "t": 0, "d": 9, "kind": []}]
    got = [(o["op"], o.get("text") or o.get("kind")) for o in studio.clean(ops, p)]
    assert got == [("invent", "عاصفة رمل"), ("fx", "mk1a"), ("trans", "mk2b")]
    assert [o["op"] for o in studio.clean(ops, {**p, "v": 65})] == ["fx", "trans"] and '"invent"' in studio.ops_for(p) and '"invent"' not in studio.ops_for({**p, "v": 65})
    assert studio.clean(ops[2:3], {**p, "made": "mk1a"}) == [] and json.dumps(got)


def test_a_photo_that_lives_by_the_ai(B):
    import studio
    p = {"v": 80, "dur": 10, "clips": [{"id": "a", "type": "image"}, {"id": "b", "type": "video"}]}
    ops = [{"op": "live", "clip": "a", "cam": "push", "k": "more", "on": ["water", "x"], "off": "sky"}, {"op": "live", "clip": "b", "cam": "push"}, {"op": "live", "clip": "all", "cam": "rocket"}]
    got = [{k: v for k, v in o.items() if k != "why"} for o in studio.clean(ops, p)]
    assert got == [{"op": "live", "clip": "a", "cam": "push", "k": "more", "on": ["water"]}, {"op": "live", "clip": "all", "cam": "auto"}]
