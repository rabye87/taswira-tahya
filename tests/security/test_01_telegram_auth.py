"""1. Telegram authentication: only what Telegram signed for this bot, whole and recent."""
import time

import pytest
from conftest import ALICE, OWNER, TOKEN, signed


def me(api, data):
    return api.get("/me", headers={"X-Init-Data": data}).status_code


def test_real_one_passes(api):
    assert me(api, signed(ALICE)) == 200


@pytest.mark.parametrize("what,data", [
    ("nothing", ""), ("rubbish", "hash=1"), ("no hash", "auth_date=1&user=%7B%22id%22%3A1%7D"),
    ("another bot's key", signed(ALICE, token="1:other")), ("too old", signed(ALICE, at=time.time() - 25 * 3600)), ("from the future", signed(ALICE, at=time.time() + 3600)),
    ("no user", signed(ALICE, user="{}")), ("user is a list", signed(ALICE, user="[1]")), ("a negative number, like a guest's", signed(-5)), ("true is not a number", signed(ALICE, user='{"id": true}')),
    ("a date in words", signed(ALICE, auth_date="now")), ("a date with a dot", signed(ALICE, auth_date="1e10")), ("letters of another alphabet in the hash", "auth_date=1&hash=" + "%C3%A9" * 64)])
def test_the_rest_does_not(api, what, data):
    assert me(api, data) == 401, what


def test_one_changed_letter(api):
    good = signed(ALICE)
    assert me(api, good.replace(str(ALICE), str(ALICE + 1))) == 401            # another person's number under the same signature
    assert me(api, good[:-1] + ("0" if good[-1] != "0" else "1")) == 401


def test_guest_pass_is_signed(api):
    tok = api.post("/guest").json()["token"]
    assert me(api, "guest:" + tok) == 200
    gid, sig = tok.split(".")
    assert me(api, f"guest:{gid}.{'0' * 32}") == 401
    assert me(api, f"guest:{gid[:-1]}{'A' if gid[-1] != 'A' else 'B'}.{sig}") == 401
    assert me(api, "guest:" + gid) == 401


def test_other_sites_are_refused(api):
    assert api.get("/me", headers={"X-Init-Data": signed(ALICE), "Origin": "https://evil.example"}).status_code == 403
    r = api.get("/me", headers={"X-Init-Data": signed(ALICE), "Origin": "https://rabye87.github.io"})
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "https://rabye87.github.io"


HOOKS = [("post", "/hook/update"), ("post", "/hook/file?kind=photo&uid=7&chat=7"), ("post", "/hook/ack"), ("get", "/hook/outbox"), ("post", "/hook/setup")]


@pytest.mark.parametrize("how,path", HOOKS)
def test_only_our_bridge_brings_messages(api, B, how, path):
    """the doors that Telegram's messages come through: a key made from the bot's token, compared whole"""
    k = B.hook_key()
    for bad in ("", "x", k[:-1], k[:-1] + ("0" if k[-1] != "0" else "1"), k.upper() + " ", TOKEN):
        assert getattr(api, how)(path, headers={"X-Hook-Key": bad}).status_code == 403
    assert getattr(api, how)(path).status_code == 403
    assert not B.jobs


def test_the_key_of_telegrams_own_server(api, B):
    """6.13 it is given once, for a word that the owner's order made and only the bot can read; a wrong, old or used word gets nothing"""
    link = lambda w: api.post("/hook/link", json={"word": w})  # noqa: E731
    assert link("").status_code == link(None).status_code == link("x" * 43).status_code == api.post("/hook/link", content=b"[1]").status_code == 403
    say = lambda uid, n: api.post("/hook/update", headers={"X-Hook-Key": B.hook_key()}, json={"update_id": n, "message": {"from": {"id": uid}, "chat": {"id": uid, "type": "private"}, "text": "/telegram"}}).json()["actions"]  # noqa: E731
    assert not [a for a in say(ALICE, 9001) if a["method"] == "setMyCommands"]
    a = next(a for a in say(OWNER, 9002) if a["method"] == "setMyCommands")
    assert a["params"]["scope"] == {"type": "chat", "chat_id": OWNER}                 # nobody else's list
    w = a["params"]["commands"][0]["description"]
    assert link(w[:-1]).status_code == 403
    k = link(w).json()["key"]
    assert k == B.hook_key2() != B.hook_key() and link(w).status_code == 403
    assert api.get("/hook/outbox", headers={"X-Hook-Key": k}).status_code == 200
    w = B.link_word()
    assert [link("wrong").status_code for _ in range(5)] == [403] * 5 and link(w).status_code == 403
    w = B.link_word()
    B._link["end"] = 1
    assert link(w).status_code == 403


def test_a_message_that_says_it_is_the_owner(api, B):
    """without the bridge's key, a message in the owner's name does nothing"""
    r = api.post("/hook/update", json={"update_id": 1, "message": {"from": {"id": 7}, "chat": {"id": 7, "type": "private"}, "text": "/logout"}})
    assert r.status_code == 403
    import sessions
    assert not sessions.S["since"]


def test_the_token_is_never_said(api, B):
    """no public answer has the bot's key or a part of it"""
    for r in (api.get("/"), api.get("/me", headers={"X-Init-Data": signed(7)}), api.post("/guest"), api.get("/nothing"), api.get("/me")):
        assert TOKEN not in r.text and TOKEN.split(":")[1] not in r.text
