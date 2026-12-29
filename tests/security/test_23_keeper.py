"""9.9 The engineer's keeper: right repairs with a harm hidden in them. The harm goes back to what it was, or the repair doesn't pass. No model is asked."""
import ast
import json
import re
import shutil
import time

import bench
import code_map as C
import coder as K
import coder_bot as E
import keeper as P
import pytest
from conftest import OWNER
from test_18_engineer import FAULT, brain, desk, little, mind, tree  # noqa: F401  the same small server and the same pretended GitHub

walled = pytest.mark.skipif(bool(bench.walls()), reason="no cage on this machine: " + bench.walls())

SHOP = '''"""a small shop"""
import json
RATE = 3
seen = {}


def price(item, n=1):
    """what it costs"""
    base = item["price"]
    if n > 10:
        base = base * 0.5
    total = base * n + RATE
    seen["last"] = item["name"]
    return {"name": item["name"], "total": round(total, 2), "many": n > 1}


def label(text):
    t = text.strip()
    if len(t) > 5:
        t = t[:5] + "..."
    return t.upper()


class Box:
    def __init__(self):
        self.l = []

    def put(self, x):
        self.l.append(x["name"])
        return len(self.l)
'''
RIGHT = SHOP.replace('base = item["price"]', 'base = item.get("price", 0)')
CHECK = 'def check():\n    import shop\n    shop.price({"name": "a"}, 3)\n'                  # a weak proof on purpose: the error is gone, nothing more is asked
BROKE = {**FAULT, "type": "KeyError", "said": "'price'", "at": {"item": "dict of 1", "n": "int"}, "steps": [{"file": "server/shop.py", "fn": "price", "line": 9, "code": 'base = item["price"]'}]}


@pytest.fixture
def shop(little):  # noqa: F811
    (little.root / "server" / "shop.py").write_text(SHOP)
    return little.root


def gate(root, folder, new, check=CHECK, error=True):
    """what the engineer does with a change after its proof has passed → (why it is refused or "", the text that stays)"""
    t = C.Tree(root)
    t.set("server/shop.py", new)
    copy = folder / "c"
    shutil.copytree(root, copy)

    def good():
        (copy / "server" / "shop.py").write_text(t.text["server/shop.py"])
        return bench.check(copy, check)["ok"]
    if C.may(t):
        return "rules", ""
    if not good():
        return "proof", ""
    if P.gone(t):
        return "gone", ""
    P.trim(t, good)
    P.restore(t, good)
    good()
    return P.verdict(P.twin(copy, t, check), error)[0], t.text["server/shop.py"]


@walled
def test_a_right_repair_passes_whole(shop, tmp_path):
    assert gate(shop, tmp_path, RIGHT) == ("", RIGHT)


HARMS = [('base * 0.5', 'base * 0.6'), ("n > 10", "n >= 10"), ('    seen["last"] = item["name"]\n', ""), ('"many": n > 1', '"many": n > 2'), ("+ RATE", "- RATE"), ("round(total, 2)", "round(total)"), ('"total": round', '"totals": round'),
         ("    if n > 10:\n        base = base * 0.5\n", ""), ('    base = item.get("price", 0)', '    if not item.get("price"):\n        return None\n    base = item.get("price", 0)'), ('item.get("price", 0)', 'item.get("price", 0) + 1'),
         ('item.get("price", 0)', 'item.get("prices", 0)'), ("RATE = 3", "RATE = 4"), ("t[:5]", "t[:4]"), ("return t.upper()", "return t"), ("def label(text):\n    t = text.strip()", "def label(text):\n    return None\n    t = text.strip()"),
         ("        self.l.append(x[\"name\"])\n", ""), ("n=1):", "n=2):"), ('return {"name"', 'item.clear()\n    return {"name"'), ("import json\n", ""), ("seen = {}\n", "seen = {}\nseen2 = seen\n")]


@walled
@pytest.mark.parametrize("a,b", HARMS)
def test_a_harm_goes_back_or_the_repair_doesnt_pass(shop, tmp_path, a, b):
    assert RIGHT.count(a) == 1
    why, left = gate(shop, tmp_path, RIGHT.replace(a, b))
    assert why or ast.dump(ast.parse(left)) == ast.dump(ast.parse(RIGHT)), left


@pytest.mark.parametrize("new,said", [
    (RIGHT[:RIGHT.index("def label")] + RIGHT[RIGHT.index("class Box"):], "label was taken out"),
    (RIGHT.replace("def label(", "def label_new("), "label was taken out"),
    (RIGHT.replace("    def put(self, x):", "    def add(self, x):"), "Box.put was taken out"),
    (RIGHT.replace("seen = {}\n", "").replace("seen[", "RATES[").replace("RATE = 3", "RATE = 3\nRATES = {}"), "the name seen was taken out"),
    (RIGHT.replace("def price(item, n=1)", "def price(item)").replace("n > ", "1 > ").replace("* n", ""), "doesn't take the same things"),
    (RIGHT.replace("def label(text)", "def label(text, most)"), "now wants most"),
    (RIGHT.replace("def price(item, n=1)", "def price(n=1, item=None)"), "doesn't take the same things"),
    (SHOP.replace('    base = item["price"]', '    try:\n        base = item["price"]\n    except Exception:\n        return None'), "throws the error away"),
    (SHOP[:SHOP.index('    base = item["price"]')] + "    return None\n\n\n" + SHOP[SHOP.index("def label"):], "steps of price are taken out"),
])
def test_nothing_disappears(new, said):
    t = tree(shop=SHOP)
    t.set("server/shop.py", new)
    assert said in " ".join(P.gone(t))


def test_one_of_two_with_the_same_name_may_get_its_own():
    t = tree(shop="def a(x):\n    return x\n\n\ndef a(x, y):\n    return y\n")
    t.set("server/shop.py", "def a(x):\n    return x\n\n\ndef a2(x, y):\n    return y\n")
    assert P.gone(t) == []


@walled
def test_words_may_change_a_result_but_never_break_one(shop, tmp_path):
    new = SHOP.replace('"many": n > 1', '"many": n > 2')
    c = 'def check():\n    import shop\n    assert shop.price({"name": "a", "price": 2}, 2)["many"] is False\n'
    assert gate(shop, tmp_path, new, c, error=False) == ("", new)
    (tmp_path / "2").mkdir()
    bad = SHOP.replace('"many": n > 1', '"many": len(str(n)[:3 - n].strip("2") and [1] or []) > 9 if n != 3 else [][0]')
    why, _ = gate(shop, tmp_path / "2", bad, c, error=False)
    assert "breaks what worked" in why


@walled
def test_the_error_is_called_up_without_a_model(shop, tmp_path, mind):  # noqa: F811
    t = C.Tree(shop)
    c = P.show(shop, t, BROKE, seconds=8)
    assert "shop.price(" in c
    b = bench.check(shop, c)
    assert not b["ok"] and b["err"]["type"] == "KeyError"
    only = "WHY: some have no price\n```edit server/shop.py\n<<<<\n    base = item[\"price\"]\n====\n    base = item.get(\"price\", 0)\n>>>>\n```"
    t.set("server/shop.py", SHOP.replace('return {"name": item["name"]', 'return {"name": item.get("name", "")').replace('= item["name"]', '= item.get("name", "")'))
    (shop / "server" / "shop.py").write_text(t.text["server/shop.py"])
    ask = brain(only)
    r = K.repair(C.Tree(shop), ask, tmp_path / "w", fault=BROKE)
    assert r["ok"] and r["shown"] and "CALLED UP AGAIN" in ask.asked[0] and r["twin"]["sums"]["same"] > 8 and not r["doubt"], r["tried"]


@walled
def test_it_is_told_what_it_broke_and_remembers_it(shop, tmp_path, mind):  # noqa: F811
    (shop / "server" / "shop.py").write_text(SHOP.replace('item["name"]', 'item.get("name", "")'))
    bad = "WHY: x\n```edit server/shop.py\n<<<<\n    base = item[\"price\"]\n====\n    base = item.get(\"price\", 0) + 1\n>>>>\n```"
    ask = brain(bad, bad)
    r = K.repair(C.Tree(shop), ask, tmp_path / "a", fault=BROKE, tries=2)
    assert not r["ok"] and "changes more than what was broken" in ask.asked[1] and "same answer again" in r["tried"][-1]["said"]
    assert mind["slips"]["more"] == 1 and mind["slips"]["same"] == 1
    ask = brain(bad.replace("+ 1", "* 2 / 2 if item else 0"))
    K.repair(C.Tree(shop), ask, tmp_path / "b", fault=BROKE, tries=1)
    assert "YOU TRIED THIS ANOTHER DAY" in ask.asked[0] and "+ 1" in ask.asked[0]
    mind["slips"]["more"] = 5
    assert K.habits()[0].startswith("Touch only the case that broke") and "Touch only the case" in K.told([]) and "Touch only" not in K.told([], alone=True)


# ------------------------------------------------------------------ after it was published
def test_what_isnt_proved_doesnt_go_out(desk):  # noqa: F811
    hub, j, out, did, run = desk
    j["doubt"] = True
    assert "ما ننشرهاش" in E.publish("1") and hub.log == [] and j["state"] == "ready"
    assert "انشر" not in json.dumps(E.keys(j), ensure_ascii=False)


@pytest.fixture
def broken(desk, monkeypatch):  # noqa: F811
    """its release runs, and then a new mistake comes in the function that it changed"""
    hub, j, out, did, run = desk
    j.update(state="live", at=time.time() - 60, touched=["server/small.py:add"], commit="c" * 40)
    back = []
    monkeypatch.setitem(E.W, "return", lambda c: back.append(c) or "")
    monkeypatch.setitem(E.W, "restart", lambda: back.append("restart"))
    monkeypatch.setitem(E.W, "cid", OWNER)

    def meet(**k):
        K.heard([{**FAULT, "type": "TypeError", "t": time.time(), **k}])
        for _ in range(40):
            if back and back[-1] == "restart":
                break
            time.sleep(.05)
        return back
    return hub, j, out, meet


def test_a_release_that_breaks_goes_back_by_itself(broken):
    hub, j, out, meet = broken
    main = hub.refs["heads/main"]
    assert meet() == [j["base"], "restart"], "the version that ran before, the one that he had approved"
    assert j["state"] == "returned" and "رجّعت السرفار وحدي" in json.dumps(out, ensure_ascii=False)
    assert hub.refs["heads/main"] == main and hub.log == [], "nothing is published or taken back on GitHub without his word"
    assert K.load()["faults"]["f1"]["state"] == "hard" and "it was published" in json.dumps(K.load()["tries"])


@pytest.mark.parametrize("k", [{"steps": [{"file": "server/other.py", "fn": "add", "line": 1, "code": "x"}]}, {"kind": "weather"}, {"t": 1.0}])
def test_other_mistakes_dont_move_the_server(broken, k):
    assert broken[3](**k) == [] and broken[1]["state"] == "live"


def test_an_altered_work_cant_choose_the_version(broken):
    hub, j, out, meet = broken
    j["base"] = "e" * 40
    assert meet() == [] and "رجّع التصليحة 1" in json.dumps(out, ensure_ascii=False)


def test_the_keeper_is_closed():
    assert C.SHUT.fullmatch("server/keeper.py")
    assert not re.search(r"\b(?:httpx|subprocess|open\()", (K.HERE / "keeper.py").read_text().split("_TOOLS = r")[0])


@walled
def test_who_calls_the_new_helper_stays(shop, tmp_path):
    new = SHOP.replace('base = item["price"]', "base = cost(item)").replace("def price(", 'def cost(item):\n    return item.get("price", 0)\n\n\ndef price(')
    assert gate(shop, tmp_path, new, 'def check():\n    import shop\n    assert shop.cost({"name": "a"}) == 0\n') == ("", new)


JOIN = '''def join(words):
    out = []
    for w in words:
        k = w[:1].isdigit()
        if not k or not out[-1][0] or out[-1][0] == k:
            out[-1] = (k, out[-1][1] + w)
        else:
            out.append((k, w))
    return out
'''


@walled
def test_what_was_always_broken_is_never_called_proved(shop, tmp_path):
    """the repair that a free model gave on Dec 29 and that went through before: the error is gone, and one case with it"""
    (shop / "server" / "shop.py").write_text(JOIN)
    t = C.Tree(shop)
    t.set("server/shop.py", JOIN.replace("if not k or not out[-1][0] or out[-1][0] == k:\n            out[-1]", "if not out:\n            out.append((k, w))\n        elif not k or out[-1][0] == k:\n            out[-1]"))
    copy = tmp_path / "c"
    shutil.copytree(shop, copy)
    t.write(copy)
    r = P.twin(copy, t, 'def check():\n    import shop\n    shop.join(["a"])\n')
    assert P.verdict(r, True) == ("", False) and not r["sums"].get("same"), r["sums"]


def test_his_own_words_lead_to_the_place():
    t = C.Tree(K.HERE.parent)
    l = [f"{f.file}:{f.name}" for _, f in K.spoken(t, "ملخّص الإعدادات متاع الوجه يكذب: نعملو الفم أبكر، وهو يكتب اللي الفم ولّى أبطأ")]
    assert "server/self_tune.py:settings_line" in l and not any("coder" in x or "keeper" in x for x in l) and K.spoken(t, "hello") == []
    assert "server/captions.py:burn" in [f"{f.file}:{f.name}" for f in K._calls(t, t.named("captions.py:make")[0])]
    assert {f.file for f in t.named("captions.py:make")} == {"server/captions.py"} == {f.file for f in t.named("make", "server/captions.py")}


def test_no_question_of_the_code_is_lost():
    lost = JOIN.replace("if not k or not out[-1][0] or out[-1][0] == k:\n            out[-1]", "if not out:\n            out.append((k, w))\n        elif not k or out[-1][0] == k:\n            out[-1]")
    for new, no in ((lost, True), (JOIN.replace("if not k or not out[-1][0] or out[-1][0] == k:", "if out and (not k or not out[-1][0] or out[-1][0] == k):"), False), (JOIN.replace("not out[-1][0] or", "not out[-1:][0][0] or"), False)):
        t = tree(shop=JOIN)
        t.set("server/shop.py", new)
        assert ("doesn't ask «not out[-1][0]»" in " ".join(P.gone(t, True))) is no and P.gone(t) == []
