"""9.9 The free models don't always answer. A work that has to wait says why and until when, goes on by itself, asks nothing twice, and what is too big is said at once."""
import json
import time
import types

import code_map as C
import coder as K
import coder_bot as E
import crew
import elders
import gem
import pytest
from conftest import OWNER
from test_18_engineer import FIX, SAY, desk, little, mind  # noqa: F401

SEVENTY = "تجربة AvatarSR للتحسين. فمة تخلويض في الفم. استعمل كود مفتوح المصدر لـ Super-Resolution خفيف يركز على الـ Face-parsing. طبق الـ model على الـ frames"
MINUTE = json.dumps({"error": {"details": [{"violations": [{"quotaId": "GenerateContentInputTokensPerModelPerMinute-FreeTier"}]}, {"retryDelay": "9s"}]}})
DAY = json.dumps({"error": {"details": [{"violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}})


@pytest.fixture
def clock(monkeypatch):
    """time goes by without waiting"""
    now = [1_800_000_000.0]
    fake = types.SimpleNamespace(**{k: getattr(time, k) for k in dir(time) if not k.startswith("__")})
    fake.time, fake.sleep = lambda: now[0], lambda s: now.__setitem__(0, now[0] + s)
    monkeypatch.setattr(K, "time", fake)
    return now


@pytest.fixture
def models(monkeypatch, clock, mind):  # noqa: F811
    """what Google answers, one after the other: (code, text)"""
    said, asked = [], []

    def post(url, **k):
        asked.append((clock[0], url.split("/")[-1].split(":")[0]))
        c, t = said.pop(0) if len(said) > 1 else said[0]
        clock[0] += 1
        return types.SimpleNamespace(status_code=c, text=t, json=lambda: {"candidates": [{"content": {"parts": [{"text": t}]}}]})
    monkeypatch.setattr(crew, "web", types.SimpleNamespace(post=post))
    monkeypatch.setattr(crew, "gemma_models", lambda a, k: ["gemma-4-26b-it", "gemma-4-31b-it"])
    monkeypatch.setitem(crew.S, "off", 0.0)
    monkeypatch.setattr(gem, "midnight", lambda now=None: clock[0] + 30000)
    monkeypatch.setattr(elders, "names", lambda k=None: [])
    monkeypatch.setattr(elders, "ask", lambda *a, **k: (_ for _ in ()).throw(elders.Nobody()))
    monkeypatch.setattr(K, "_G", {})
    monkeypatch.setitem(K.S, "stop", lambda: False)
    return said, asked


def test_too_fast_is_waited_for_as_long_as_it_says(models, clock):
    said, asked = models
    said[:] = [(429, MINUTE), (429, MINUTE), (200, "hello")]
    t = clock[0]
    assert K.brains("x") == "hello" and 9 < clock[0] - t < 20, "not a minute for nothing"
    assert crew.S["off"] > t, "the lessons leave it in peace too"


def test_the_share_of_the_day_and_a_busy_model_are_two_things(models, clock):
    said, asked = models
    said[:] = [(429, DAY)]
    with pytest.raises(K.Away) as e:
        K.brains("x")
    assert e.value.why == "day" and e.value.until - clock[0] > 20000 and len(asked) == 2, "nobody is asked again who said «enough for today»"
    K._G.clear()
    asked.clear()
    said[:] = [(503, "")]
    t = clock[0]
    with pytest.raises(K.Away) as e:
        for _ in range(2):
            K.brains("x")
    assert e.value.why == "busy" and clock[0] - t >= K.PATIENT - 70 and len(asked) > 10


def test_when_the_open_one_cant_somebody_else_writes(models, monkeypatch):
    models[0][:] = [(503, "")]
    monkeypatch.setattr(elders, "ask", lambda p, *a, **k: ("from flash", "gemini-3.8-flash") if not k.get("skip") and "skip" not in k else (_ for _ in ()).throw(elders.Nobody()))
    assert K.brains("x") == "from flash" and K.S["who"] == "gemini-3.8-flash"


@pytest.mark.parametrize("why,words", [("day", "متاع اليوم كملت"), ("busy", "ما جاوبوش توّا"), ("minute", "ربع ساعة")])
def test_he_is_told_the_true_reason(mind, why, words):  # noqa: F811
    j = {"id": 1, "kind": "words"}
    K.rest(j, K.Away("no answer", why, time.time() + 3600 * 9 if why == "day" else 0))
    assert words in j["say"] and j["state"] == "wait" and (why == "day") == ("كملت" in j["say"]) and j["next"] > time.time() + 600
    K.rest(j, K.Away("the server is needed"))
    assert "كملت" not in j["say"] and j["paused"] == 1, "his own use of the server isn't the share"
    j["since"] = time.time() - K.LONG - 5
    K.rest(j, K.Away("no answer", "busy"))
    assert j["state"] == "failed" and "Claude" in j["say"]


@pytest.fixture
def works(desk, little, monkeypatch, tmp_path):  # noqa: F811
    """the engineer at work, with a model that stops in the middle"""
    hub, j, out, did, run = desk
    K.load()["jobs"].clear()
    K.load()["faults"].clear()
    E.W["cid"] = OWNER
    monkeypatch.setattr(K.bench, "walls", lambda again=False: "")
    monkeypatch.setattr(K.bench, "check", lambda root, src, wall=60: {"ok": "a + b" in (K.Path(root) / "server" / "small.py").read_text(), "err": {"type": "AssertionError", "said": "", "steps": ["server/small.py:3 in add"]}, "out": ""})
    monkeypatch.setattr(K, "_pytest", lambda: False)
    monkeypatch.setattr(K, "source", lambda c, f: C.Tree(little.root))
    monkeypatch.setattr(K, "advice", lambda p: ("", ""))
    monkeypatch.setattr(K, "second_test", lambda p: "")
    asked, answers = [], ['{"words": ["add"], "files": ["small.py"]}', '{"names": ["small.py:add"]}', K.Away("no answer", "busy"), FIX, '{"ends": true}', SAY]

    def brains(p, *a, **k):
        asked.append(p)
        r = answers.pop(0)
        K.S["who"] = "gemini-4-hydrogen"
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(K, "brains", brains)

    def wait():
        for _ in range(400):
            if not K.busy():
                return K.load()["jobs"][-1]
            time.sleep(.05)
        raise AssertionError("it never ends")
    return out, asked, answers, run, wait


@pytest.mark.parametrize("restarted", [False, True])
def test_it_goes_on_by_itself_and_asks_nothing_twice(works, restarted):
    out, asked, answers, run, wait = works
    E.order(OWNER, "الحساب متاع الأرقام غالط", build=False, design=False)
    j = wait()
    assert j["state"] == "wait" and len(asked) == 3 and "نكمّلها وحدي" in json.dumps(out, ensure_ascii=False)
    n = len(out)
    assert E.turn(OWNER) == "" and len(asked) == 3, "not before its time"
    if restarted:                                                        # /update or a restart: everything comes from the disk
        K.save()
        K._D["d"] = None
        E.hello(OWNER)
        j = K.load()["jobs"][-1]
        assert j["state"] == "wait"
    j["next"] = 0
    assert E.turn(OWNER) == str(j["id"])
    j = wait()
    assert j["state"] == "ready", j
    assert len(asked) == 6 and len(K.load()["jobs"]) == 1, "the two answers from before weren't asked again, and it is still the same work"
    assert len(out) == n + 1 and "حاضرة" in out[-1]["params"]["text"] and K._mem() == {}


def test_another_version_begins_anew(works):
    out, asked, answers, run, wait = works
    E.order(OWNER, "الحساب متاع الأرقام غالط", build=False, design=False)
    j = wait()
    assert K._mem()
    run["c"] = "d" * 40
    j["next"] = 0
    answers[:0] = ['{"words": ["add"], "files": ["small.py"]}', '{"names": ["small.py:add"]}']
    E.turn(OWNER)
    assert wait()["state"] == "ready" and len(asked) == 8 and K.load()["jobs"][-1]["base"] == "d" * 40


def test_a_work_that_was_cut_by_a_restart_goes_on(works):
    out, asked, answers, run, wait = works
    d = K.load()
    d["jobs"].append({"id": 5, "t": 1, "state": "work", "say": "", "src": "owner", "kind": "words", "words": "الحساب غالط", "fault": "", "base": run["c"], "files": {}})
    E.hello(OWNER)
    assert d["jobs"][-1]["state"] == "wait" and K.due()["id"] == 5
    d["jobs"][-1].update(state="work", cut=3)
    E.hello(OWNER)
    assert d["jobs"][-1]["state"] == "failed", "what closes the server again and again isn't begun again for ever"


def test_what_is_too_big_is_said_at_once(works, monkeypatch, tmp_path):
    out, asked, answers, run, wait = works
    assert E.build({"title": SEVENTY, "why": "", "how": "", "n": 70}).startswith("🧱") and not asked and not K.load()["jobs"]
    for w in ("زيد زرّ يورّي قدّاش من فيديو تعمل اليوم", "زيد الوقت في رسالة الفيديو كي يكمل"):
        assert not K.too_big(w)
    d = K.load()                                                         # the one that is stuck on his server since the 29th
    d["jobs"].append({"id": 9, "t": 1, "state": "wait", "say": "x", "src": "team", "kind": "build", "words": SEVENTY, "fault": "", "base": run["c"], "files": {}, "n": 70})
    E.hello(OWNER)
    assert d["jobs"][-1]["state"] == "failed" and "Claude" in out[-1]["params"]["text"] and K.packet(9), "and the question for Claude is ready"
    E.hello(OWNER)
    assert sum("🧱" in json.dumps(x, ensure_ascii=False) for x in out) == 1, "told once"


def test_the_approved_proposal_says_who_builds_it(monkeypatch):
    import contractors as T
    db = object()
    p = {"n": 70, "kind": "build", "state": "waiting", "title": "x", "why": "", "how": SEVENTY}
    monkeypatch.setattr(T, "load", lambda d: {"proposals": {"70": p}})
    monkeypatch.setattr(T, "save", lambda d, x: None)
    monkeypatch.setattr(T, "_log_safe", lambda *a: None)
    monkeypatch.setattr(T, "HANDS", E.build)
    t = T.decide(db, 70, True)
    assert "ابني اقتراح المقاولين 70" in t and "نبني فيها" not in t


def test_the_lessons_rest_while_he_works(B, monkeypatch):
    monkeypatch.setattr(B, "gym_quiet", lambda since=240: True)
    assert B.lessons_may()
    monkeypatch.setattr(K, "busy", lambda: True)
    monkeypatch.setitem(K.S, "now", 3)
    assert not B.lessons_may()
