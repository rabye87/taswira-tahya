"""2 and 3. The owner's doors, and the owner's sessions: they end, one can be closed, all can be closed at once."""
import json
import os
import re
import time

import pytest
import sessions
from conftest import ALICE, OWNER, ROOT, TOKEN, signed

DOORS = [("post", "/owner/update", {}), ("get", "/team/chat", None), ("post", "/team/chat", {"text": "hello"}), ("post", "/team/meet", {}), ("post", "/team/answer", {"n": "1", "yes": "1"}),
         ("post", "/gym", {"act": "train"}), ("post", "/gym", {"act": "pace", "text": "{}"}), ("post", "/gym", {"act": "drop", "text": "said:x"}),
         ("get", "/painter", None), ("post", "/painter", {"act": "draw", "text": "a cat"})]


def login(api):
    r = api.post("/owner/session", data={"code": sessions.code(OWNER)})
    assert r.status_code == 200
    return r.json()["token"]


def go(api, how, path, data, who):
    return getattr(api, how)(path, headers={"X-Init-Data": who}, **({"data": {"init_data": who, **data}} if data is not None else {})).status_code


@pytest.mark.parametrize("how,path,data", DOORS)
def test_only_the_owner(api, how, path, data):
    guest = "guest:" + api.post("/guest").json()["token"]
    for who in (signed(ALICE), guest, "x", "owner:7." + "0" * 40, "owner:7." + "A" * 43):
        assert go(api, how, path, data, who) in (401, 403), (path, who[:12])


def test_the_library_is_changed_by_the_owner_only(api, monkeypatch):
    import shelf
    did = []
    monkeypatch.setattr(shelf, "remove", lambda i: did.append(i) or True)
    assert api.post("/library/do", data={"init_data": signed(ALICE), "what": "del", "a": "x"}).json() == {"ok": False} and not did
    assert api.post("/library/do", data={"init_data": signed(OWNER), "what": "del", "a": "x"}).json() == {"ok": True} and did == ["x"]


def test_what_the_owner_said_stays_the_owners(api, monkeypatch):
    """6.13 sentences that the training learned: everybody gets them, except those that were learned from the owner's own words"""
    import gym_words
    mine, w = "كلام خاص بصاحب السرفار", {"stamp": 3, "l": {"نقص الموسيقى": ["المزيكا تصدّع في راسي", "كلام خاص بصاحب السرفار"]}}
    monkeypatch.setattr(gym_words, "held", lambda: {**w, "mine": {gym_words.key(mine): 1}})
    get = lambda who: api.get("/gym/words", headers={"X-Init-Data": who})  # noqa: E731
    assert get("x").status_code in (401, 403)
    assert mine in str(get(signed(OWNER)).json()["words"]) and mine not in str(get(signed(ALICE)).json()["words"])
    assert len(get(signed(ALICE)).json()["words"]["نقص الموسيقى"]) == 1


def test_library_add_is_the_owners(api):
    f = {"file": ("a.mp3", b"ID3" + b"\0" * 500)}
    assert api.post("/library/add", data={"init_data": signed(ALICE)}, files=f).status_code == 403


def test_a_session_opens_the_door(api):
    tok = login(api)
    r = api.get("/me", headers={"X-Init-Data": "owner:" + tok})
    assert r.status_code == 200 and r.json()["owner"] is True


def test_the_word_of_the_link_works_once(api):
    c = sessions.code(OWNER)
    assert api.post("/owner/session", data={"code": c}).status_code == 200
    assert api.post("/owner/session", data={"code": c}).status_code == 401


def test_the_word_gets_old(api, monkeypatch):
    c, now = sessions.code(OWNER), time.time()
    monkeypatch.setattr(sessions.time, "time", lambda: now + sessions.CODE_SECS + 1)
    assert sessions.open_with(c) is None


def test_guessing_the_word_is_stopped(api, B):
    B.tries.q.clear()
    got = [api.post("/owner/session", data={"code": "A" * 43}).status_code for _ in range(62)]
    B.tries.q.clear()
    assert got[0] == 401 and got[-1] == 429


def test_a_stranger_gets_no_session(api):
    assert api.post("/owner/session", data={"code": sessions.code(ALICE)}).status_code == 401


def test_it_ends_by_itself(api, monkeypatch):
    tok, now = login(api), time.time()
    assert sessions.who(tok) == OWNER
    monkeypatch.setattr(sessions.time, "time", lambda: now + 31 * 86400)
    assert sessions.who(tok) is None


def test_one_device_closes_its_own(api):
    a, b = login(api), login(api)
    assert api.delete("/owner/session", headers={"X-Init-Data": "owner:" + a}).json()["ok"] is True
    assert api.get("/me", headers={"X-Init-Data": "owner:" + a}).status_code == 401
    assert api.get("/me", headers={"X-Init-Data": "owner:" + b}).status_code == 200


def test_closing_all_closes_all(api):
    old, tok, word = signed(OWNER, at=time.time() - 60), login(api), sessions.code(OWNER)
    assert api.get("/me", headers={"X-Init-Data": old}).status_code == 200
    sessions.close_all()
    for who in ("owner:" + tok, old):                                     # the browser's session, and an opening that Telegram signed before
        assert api.get("/me", headers={"X-Init-Data": who}).status_code == 401
    assert api.post("/owner/session", data={"code": word}).status_code == 401
    assert api.get("/me", headers={"X-Init-Data": signed(OWNER, at=time.time() + 2)}).status_code == 200       # opened again from the bot
    assert api.get("/me", headers={"X-Init-Data": signed(ALICE, at=time.time() - 60)}).status_code == 200       # nobody else is touched


def test_a_new_version_number_closes_all(api, monkeypatch):
    tok = login(api)
    monkeypatch.setenv("OWNER_SESSION_VERSION", "2")
    assert sessions.who(tok) is None


def test_only_a_fingerprint_is_kept(api):
    tok = login(api)
    t = sessions.S["file"].read_text()
    assert tok not in t and tok.split(".")[1] not in t and re.search(r"[0-9a-f]{64}", t)
    assert oct(os.stat(sessions.S["file"]).st_mode & 0o777) == "0o600"
    assert json.loads(t)["sessions"]


def test_the_old_key_for_ever_is_gone(api):
    import hashlib
    import hmac
    old = "7." + hmac.new(hashlib.sha256(b"taswira-owner:" + TOKEN.encode()).digest(), b"7", hashlib.sha256).hexdigest()[:40]
    assert api.get("/me", headers={"X-Init-Data": "owner:" + old}).status_code == 401
    assert "owner_pass" not in (ROOT / "server" / "bot_sender.py").read_text(encoding="utf-8")
