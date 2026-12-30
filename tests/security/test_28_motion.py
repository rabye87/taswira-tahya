"""10.2 motion graphics: code sees what is wrong with a graphic and repairs it, the class learns from its mistakes, and what the agent asks for is held in its limits."""
import copy

import pytest

BAD = [{"k": "text", "text": "عرض خاص", "size": .2, "x": .5, "y": .4, "c": "#ffffff", "t": 0}, {"k": "text", "text": "-30%", "size": .16, "x": .5, "y": .42, "c": "#ffffff", "t": 0},
       {"k": "rect", "x": .5, "y": .4, "w": .9, "h": .4, "c": "#eeeeee", "t": 0}, {"k": "circle", "x": .5, "y": .9, "w": .05, "h": .05, "c": "#dddddd", "t": 0}]
GOOD = [{"k": "circle", "x": .5, "y": .42, "w": .8, "h": .8, "c": "#d92b2b", "t": 0, "in": "pop"}, {"k": "ring", "x": .5, "y": .42, "w": .86, "h": .86, "c": "#ffb52e", "line": .012, "t": .15, "in": "draw"},
        {"k": "text", "text": "-30%", "size": .24, "x": .5, "y": .4, "w": .8, "c": "#ffffff", "t": .3, "in": "pop", "loop": "pulse"}, {"k": "rect", "x": .5, "y": .68, "w": .6, "h": .13, "r": .5, "c": "#14171d", "t": .5, "in": "up"},
        {"k": "text", "text": "عرض خاص", "size": .08, "x": .5, "y": .68, "w": .5, "c": "#ffffff", "t": .65, "in": "up"}, {"k": "star", "x": .16, "y": .16, "w": .1, "h": .1, "c": "#ffb52e", "t": .8, "in": "spin", "loop": "spin"},
        {"k": "star", "x": .84, "y": .18, "w": .08, "h": .08, "c": "#ffb52e", "t": .95, "in": "spin", "loop": "float"}]
TX = ["عرض خاص", "-30%"]


@pytest.fixture
def G(B, monkeypatch, tmp_path):
    import gym
    import gym_motion
    old = copy.deepcopy(gym.load())
    monkeypatch.setattr(gym, "save", lambda *a, **k: None)
    d = gym.load()
    for k in ("motions", "mfaults", "mmarks", "mtries"):
        d.pop(k, None)
    yield gym_motion
    d.clear()
    d.update(old)


def test_a_strict_eye(G):
    import studio
    n, bad = G.measure(studio.motion_ok(GOOD), 4, TX)
    assert n >= 90, bad
    n, bad = G.measure(studio.motion_ok(BAD), 4, TX)
    assert n < 40 and {"cover", "hidden", "few", "once"} <= {k for k, _ in bad}
    assert G.measure([], 4, TX)[0] == 0
    assert "words" in {k for k, _ in G.measure(studio.motion_ok(GOOD), 4, ["كلمة ناقصة"])[1]}


def test_code_repairs_what_it_can(G):
    import studio
    was, _ = G.measure(studio.motion_ok(BAD), 4, TX)
    L, did = G.mend(studio.motion_ok(BAD), 4)
    n, bad = G.measure(L, 4, TX)
    assert did and n > was + 30 and not {"cover", "hidden", "pale", "once"} & {k for k, _ in bad}, (n, bad, did)
    good, did = G.mend(studio.motion_ok(GOOD), 4)
    assert G.measure(good, 4, TX)[0] >= 90 and not did                     # what is good is left alone
    assert studio.motion_ok(L)                                             # what comes out is still what the phone can draw


def test_it_learns_from_its_mistakes(G, monkeypatch):
    import gym
    said, answers = [], [BAD, GOOD, GOOD]

    def ask(parts, *a, **k):
        said.append(parts[0]["text"])
        return {"layers": copy.deepcopy(answers[min(len(said), len(answers)) - 1])}
    monkeypatch.setattr(gym, "ask", ask)
    say = G.lesson("x", ("عرض خاص", "برومو تخفيض", "a sale badge", TX))
    d = gym.load()
    assert "تعلّم موشن جديد" in say and d["motions"][0]["name"] == "عرض خاص" and d["motions"][0]["score"] >= 90
    assert "What is wrong with it" in said[1] and "stand on each other" in said[1]
    assert d["mmarks"][0] < 40
    d["mfaults"] = {"cover": 2.2, "pale": .4}
    assert "stand on each other" in G.habits() and "colour" not in G.habits()
    assert G.lesson("x", ("عرض خاص", "برومو تخفيض", "a sale badge", TX)) == "" and len(d["motions"]) == 1      # the same mark is not better: the old one stays
    assert G.skill()["of"] == 2


def test_a_bad_answer_is_never_kept(G, monkeypatch):
    import gym
    for a in ({}, {"layers": "x"}, {"layers": [{"k": "script", "text": "<b>"}]}):
        monkeypatch.setattr(gym, "ask", lambda *q, **k: a)
        assert G.lesson("x", ("سؤال", "كويز", "a question", ["؟"])) == ""
    assert gym.load()["motions"] == []


def test_the_new_kinds_are_held_in_their_limits(B):
    import studio
    p = {"v": 102, "dur": 10, "clips": [{"id": "c1", "start": 0, "len": 10}], "ratio": "9:16"}
    ops = [{"op": "motion", "kind": "price", "t": 1, "d": 4, "from": 120, "to": 59, "unit": "$" * 40, "text": "ع" * 900}, {"op": "motion", "kind": "steps", "t": 1, "d": 4, "items": ["ا"] * 60},
           {"op": "motion", "kind": "evil", "t": 1, "text": "x"}]
    out = studio.clean(copy.deepcopy(ops), p)
    assert [o.get("kind") for o in out] == ["price", "steps"]
    assert out[0]["to"] == 59 and len(out[0]["text"]) < 200 and len(str(out[0].get("unit", ""))) <= 8 and len(out[1]["items"]) <= 8
    assert "kinetic" in studio.ops_for(p) and "kinetic" not in studio.ops_for({**p, "v": 101})
