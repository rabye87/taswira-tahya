"""8.1 The person's own Telegram discussion as the database: who may write and read there, what is refused, and that a list can't be made up."""
import base64
import hashlib
import json
import os
import shutil
import zlib

import pytest
from conftest import ALICE, BOB, OWNER, signed


@pytest.fixture
def C(B):
    import chatdb
    shutil.rmtree(chatdb.ROOT, ignore_errors=True)
    chatdb._ix.clear()
    B.outbox.clear()
    chatdb.send = B.chat_send
    yield chatdb
    shutil.rmtree(chatdb.ROOT, ignore_errors=True)


def mark(*p):
    return hashlib.sha256("".join(hashlib.sha256(x).hexdigest() for x in p).encode()).hexdigest()


@pytest.fixture
def app(B, C, web):
    c = web()
    key = {"x-hook-key": B.hook_key(), "x-bridge": "2"}
    c.get("/hook/outbox", headers=key)                          # the bridge is there

    class App:
        hook = key

        def put(self, uid, iid, data, kind="m", n=1, i=0, sha=None, who=None):
            return c.post("/db/put", data={"init_data": signed(uid) if who is None else who, "id": iid, "kind": kind, "i": i, "n": n, "sha": sha or mark(data)}, files={"file": ("f", data)})

        def open(self, uid, index=""):
            return c.post("/db/open", data={"init_data": signed(uid), "index": index}).json()

        def get(self, uid, iid, i=0):
            return c.get(f"/db/get/{iid}/{i}", headers={"x-init-data": signed(uid)})
    a = App()
    a.c = c
    return a


def test_a_guest_or_nobody_has_no_place_here(B, app):
    assert app.put(0, "abcd1", b"x", who="guest:" + B.guest_token("abcdefghijklmnopqrstuvwx")).status_code == 403
    assert app.put(0, "abcd1", b"x", who="user=%7B%22id%22%3A7%7D&hash=00").status_code in (401, 403)


@pytest.mark.parametrize("iid", ["../../etc/passwd", "a/b", "a", "x" * 60, "a.b", "a\x00bcd"])
def test_a_name_is_no_path(app, iid):
    assert app.put(ALICE, iid, b"x").status_code in (400, 422)


def test_what_does_not_fit_is_refused(C, app):
    assert app.put(ALICE, "abcd1", b"x", sha="0" * 64).status_code == 400
    assert app.put(ALICE, "abcd1", b"x", kind="b").status_code == 400
    assert app.put(ALICE, "abcd1", b"x", n=99999).status_code == 400
    assert app.put(ALICE, "abcd1", b"x" * (C.PIECE + 4097)).status_code in (400, 413)


def test_one_person_never_reads_or_deletes_another(app, C):
    assert app.put(ALICE, "video1", b"of Alice").json() == {"ok": True}
    C.pack(ALICE)
    assert app.get(BOB, "video1").status_code == 404 and not app.open(BOB)["items"]
    assert app.get(OWNER, "video1").status_code == 404                     # the owner of the server neither
    app.c.post("/db/gone", data={"init_data": signed(BOB), "ids": '["video1"]'})
    assert app.get(ALICE, "video1").content == b"of Alice"
    sent = [x for x in app.c.get("/hook/outbox", headers=app.hook).json()["actions"] if str(x.get("ack", "")).startswith("db:")]
    assert [x["params"]["chat_id"] for x in sent] == [ALICE]


def test_a_list_can_not_be_made_up_or_borrowed(app, C):
    app.put(ALICE, "video1", b"of Alice")
    C.pack(ALICE)
    mine = app.open(ALICE)["index"]
    assert C.unseal(ALICE, mine) and C.unseal(BOB, mine) is None
    body, _, seal = mine.partition(".")
    d = json.loads(zlib.decompress(base64.urlsafe_b64decode(body)))
    d["items"]["other1"] = d["items"].get("video1", {})
    forged = base64.urlsafe_b64encode(zlib.compress(json.dumps(d).encode())).decode() + "." + seal
    assert C.unseal(ALICE, forged) is None and "other1" not in app.open(ALICE, forged)["items"]


def test_the_bridge_door_needs_the_key_and_the_right_file(app, C):
    assert app.c.post("/hook/db", params={"ack": f"dbpack:{ALICE}:{'a' * 16}"}, content=b"PK").status_code in (401, 403)
    assert app.c.post("/hook/db", params={"ack": f"dbpack:{ALICE}:{'a' * 16}"}, headers=app.hook, content=b"PK junk").json().get("ok") is not True


def test_what_the_night_invented_is_for_those_with_a_pass_and_wishes_are_private(B, web):
    import forge
    import lipsync_agent
    db = lipsync_agent.memory()
    f = forge._file(db)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding="utf-8") as h:
        json.dump({"day": "x", "tried": [], "l": [{"id": "a1", "k": "fx", "n": "n", "say": "", "gl": "g", "d": "x", "for": "a private wish"}]}, h)
    try:
        c = web()
        assert c.get("/grown").status_code in (401, 403, 422)
        assert "private wish" not in c.get("/grown", headers={"x-init-data": signed(ALICE)}).text
        assert "private wish" in c.get("/grown", headers={"x-init-data": signed(OWNER)}).text
    finally:
        os.remove(f)
