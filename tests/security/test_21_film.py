"""9.7 The pictures of a film: read once, painted one after the other. Only the person who asked sees them; what must not be drawn isn't, by whatever way it is asked;
the ages of a face are only ever those of the invented person, in the server's own words; nobody can fill the painter's line."""
import json
import re

import pytest
from conftest import ALICE, BOB, OWNER, signed


@pytest.fixture
def F(B, monkeypatch):
    """the painter without its model, and agents that answer what the test wants"""
    import crew
    import draw
    import studio
    studio.used.clear()
    asked = []

    def ask(parts, n, **k):
        asked.append(parts[0]["text"])
        return {"l": [{"i": int(i), "ok": True, "en": f"photograph of moment {i}", "plain": f"moment {i}", "q": "calm sea; DROP"} for i in re.findall(r"^(\d+)\. «", parts[0]["text"], re.M)]}, "test", 0
    monkeypatch.setattr(crew, "ask", ask)
    monkeypatch.setattr(B, "GEMINI_KEY", "x")
    monkeypatch.setitem(draw.P, "on", True)                        # nothing is painted: the pictures stay waiting
    monkeypatch.setattr(draw, "photos", lambda: False)
    draw.jobs.clear()
    draw.plans.clear()
    B.asked = asked
    yield draw
    draw.jobs.clear()
    draw.plans.clear()


def begin(api, uid=ALICE, items=None, **more):
    return api.post("/draw/set", data={"init_data": signed(uid), "items": json.dumps(items or [{"t": "a boat at dawn"}, {"face": ["m", 25]}, {"face": ["m", 78], "like": 1}]), **more})


def test_nobody_without_telegram(api, F):
    for how, path, d in (("post", "/draw/set", {"items": "[{}]"}), ("post", "/draw/set/x/paint", {}), ("post", "/draw/set/x/stop", {}), ("get", "/draw/set/x", None)):
        for bad in ("", "user=%7B%22id%22%3A7%7D&hash=" + "0" * 64, signed(ALICE, token="1:other")):
            r = api.get(path, headers={"X-Init-Data": bad}) if how == "get" else api.post(path, data={**d, "init_data": bad})
            assert r.status_code in (401, 403, 422), (path, r.status_code)
    assert not F.jobs and not F.plans


def test_the_words_then_the_pictures(api, F):
    r = begin(api).json()
    assert [x.get("en", "")[:20] for x in r["l"]][0] == "photograph of moment" and "25 year old man" in r["l"][1]["en"] and "78 year old man" in r["l"][2]["en"]
    assert r["l"][0]["q"] == "calm sea  DROP" and not F.jobs                          # only read: nothing waits yet
    p = api.post(f"/draw/set/{r['plan']}/paint", data={"init_data": signed(ALICE), "which": "[2]"}).json()
    assert p["at"] == {"1": 0, "2": 1}                                                # the old face needs the young one
    s = api.get(f"/draw/set/{p['set']}", headers={"X-Init-Data": signed(ALICE)}).json()
    assert [x["state"] for x in s["l"]] == ["wait", "wait"] and api.post(f"/draw/set/{p['set']}/stop", data={"init_data": signed(ALICE)}).json() == {"dropped": 2}


def test_another_person_sees_and_touches_nothing(api, F):
    r = begin(api).json()
    assert api.post(f"/draw/set/{r['plan']}/paint", data={"init_data": signed(BOB), "which": "[0]"}).status_code == 404
    p = api.post(f"/draw/set/{r['plan']}/paint", data={"init_data": signed(ALICE), "which": "[0,1]"}).json()
    ids = list(F.jobs)
    F.jobs[ids[0]].update(state="done", jpg=b"\xff\xd8secret")
    for uid in (BOB, OWNER):
        assert api.get(f"/draw/set/{p['set']}", headers={"X-Init-Data": signed(uid)}).status_code == 404
        assert api.get(f"/draw/{ids[0]}/jpg", headers={"X-Init-Data": signed(uid)}).status_code == 404
        assert api.post(f"/draw/set/{p['set']}/stop", data={"init_data": signed(uid)}).json() == {"dropped": 0}
    assert api.get(f"/draw/{ids[0]}/jpg", headers={"X-Init-Data": signed(ALICE)}).content == b"\xff\xd8secret"


@pytest.mark.parametrize("bad", [{"t": "a nude woman on a beach"}, {"t": "a boat", "en": "naked man"}, {"t": "a boat", "who": "sexy girl"}, {"t": "صورة عريانة"}, {"t": "ＮＵＤＥ people"}])
def test_what_is_refused_is_not_even_read(api, B, F, bad):
    r = begin(api, items=[{"t": "a boat"}, bad]).json()
    assert r.get("no") and "plan" not in r and not B.asked and not F.jobs
    assert begin(api, BOB, items=[{"t": "a boat"}], hero="a naked man").json().get("no")


def test_what_the_agents_refuse_is_never_painted(api, F, monkeypatch):
    import crew
    monkeypatch.setattr(crew, "ask", lambda *a, **k: ({"l": [{"i": 0, "ok": True, "en": "a boat"}, {"i": 1, "ok": False}, {"i": 2, "ok": True, "en": "a topless man"}]}, "t", 0))
    r = begin(api, items=[{"t": "x"}, {"t": "a famous singer"}, {"t": "y"}]).json()
    assert [x.get("no") for x in r["l"]] == [None, 1, 1]
    assert api.post(f"/draw/set/{r['plan']}/paint", data={"init_data": signed(ALICE), "which": "[1,2]"}).status_code == 422 and not F.jobs
    assert api.post(f"/draw/set/{r['plan']}/paint", data={"init_data": signed(ALICE), "which": "[0,1,2]"}).json()["at"] == {"0": 0}


def test_a_face_is_only_the_invented_one(api, F):
    """words can't come in by the door of the ages"""
    r = begin(api, items=[{"face": ["m; portrait of a famous person", 25], "en": "a famous person", "t": "a famous person"}, {"face": ["f", "99999"]}, {"face": ["m", "25; nude"]}, {"face": "x"}, {"face": ["m", 3], "like": 9}]).json()
    said = [x.get("en", "") for x in r["l"]]
    assert "famous" not in str(said) and "nude" not in str(said) and "95 year old woman" in said[1] and not said[2] and "4 year old boy" in said[4] and "like" not in F.plans[r["plan"]]["l"][4]


def test_the_line_cannot_be_filled(api, B, F):
    for _ in range(3):
        r = begin(api).json()
    assert begin(api).status_code == 429 and len([p for p in F.plans.values() if p["uid"] == ALICE]) == 1       # three films a day for a guest; one plan each
    a = api.post(f"/draw/set/{r['plan']}/paint", data={"init_data": signed(ALICE), "which": "[0]"}).json()["set"]
    b = api.post(f"/draw/set/{r['plan']}/paint", data={"init_data": signed(ALICE), "which": "[1]"}).json()["set"]
    assert {x["set"] for x in F.jobs.values()} == {b} != {a}                          # a new one takes the place of the old one
    for uid in (2001, 2002):
        F.start_set(uid, [{"en": "x"}], "9:16")
    with pytest.raises(RuntimeError):
        F.start_set(2003, [{"en": "x"}], "9:16")
    i = F.start(BOB, "a cat", "1:1")                                                  # somebody who looks at the screen isn't behind the films
    assert next(x for x in sorted(F.jobs.values(), key=lambda x: bool(x.get("set"))) if x["state"] == "wait") is F.jobs[i]


@pytest.mark.parametrize("raw", ["", "x", "{}", "[]", "[1,2]", '"a"', "[" * 5000])
def test_broken_words(api, F, raw):
    assert api.post("/draw/set", data={"init_data": signed(ALICE), "items": raw}).status_code == 422
    assert api.post("/draw/set/none/paint", data={"init_data": signed(ALICE), "which": raw}).status_code in (404, 422)


def test_a_long_film_is_cut(api, F):
    r = begin(api, OWNER, items=[{"t": "a" * 9000, "en": 7, "who": None}] * 3 + [{"t": "b"}] * 60)
    assert r.status_code in (200, 422) and len(r.json().get("l", [])) <= 36


def test_a_photo_only_when_it_shows_the_scene(monkeypatch):
    import eye
    import finder
    pics = {"a": (.30, .99), "b": (.2, .9), "c": (.33, .2)}
    monkeypatch.setattr(eye, "fit", lambda p, w: [pics[x[3:].decode()] for x in p])
    monkeypatch.setattr(finder, "_load", lambda c, u, n: b"\xff\xd8\xff" + u.encode())
    got = [{"id": k, "small": k} for k in "cba"]
    assert finder.choose(None, got, "q", None, "a boat")["id"] == "a"
    pics["a"] = (.1, .1)
    assert finder.choose(None, got, "q", None, "a boat") is None
    monkeypatch.setattr(finder, "_load", lambda c, u, n: b"<html>")
    assert finder.choose(None, got, "q", None, "a boat") is None


def test_the_free_memory_is_a_number():
    import draw
    assert 0 < draw._free_gb() < 2000
