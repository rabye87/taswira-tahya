"""1. Telegram authentication: only what Telegram signed for this bot, whole and recent."""
import time

import pytest
from conftest import ALICE, TOKEN, signed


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


def test_the_token_is_never_said(api, B):
    """no public answer has the bot's key or a part of it"""
    for r in (api.get("/"), api.get("/me", headers={"X-Init-Data": signed(7)}), api.post("/guest"), api.get("/nothing"), api.get("/me")):
        assert TOKEN not in r.text and TOKEN.split(":")[1] not in r.text
