"""4 and 5. A forged X-Forwarded-For changes nothing, and guests share limits that a new pass doesn't get around."""
import types

import guard
import pytest


def req(way, peer="10.0.0.5"):
    from starlette.requests import Request
    return Request({"type": "http", "method": "GET", "path": "/", "headers": [(b"x-forwarded-for", w.encode()) for w in ([way] if isinstance(way, str) else way)], "client": (peer, 1), "query_string": b""})


@pytest.fixture(autouse=True)
def hops():
    was = dict(guard.net)
    yield
    guard.net.update(was)


@pytest.mark.parametrize("n,way,is_", [
    (1, "8.8.8.8", "8.8.8.8"), (1, "1.1.1.1, 8.8.8.8", "8.8.8.8"), (1, ["1.1.1.1", "8.8.8.8"], "8.8.8.8"), (2, "1.1.1.1, 8.8.8.8, 10.1.1.1", "8.8.8.8"),
    (2, "9.9.9.9, 1.1.1.1, 8.8.8.8, 34.1.2.3", "8.8.8.8"), (2, "8.8.8.8", None), (1, "10.0.0.9", None), (1, "rubbish", None), (1, "", None), (None, "8.8.8.8", None)])
def test_only_what_our_proxies_wrote(n, way, is_):
    guard.net["hops"] = n
    a = guard.address(req(way))
    assert (str(a) if a else None) == is_


def test_reached_directly_no_line_is_read():
    guard.net["hops"] = 1
    assert str(guard.address(req("1.1.1.1", peer="93.184.216.34"))) == "93.184.216.34"


def test_other_lines_change_nothing(api):
    """X-Real-IP, Forwarded, CF-Connecting-IP... nobody reads them"""
    src = (guard.__file__, __import__("bot_sender").__file__)
    for f in src:
        t = open(f, encoding="utf-8").read().lower()
        assert "x-real-ip" not in t and "cf-connecting" not in t and '"forwarded"' not in t and "true-client" not in t


def test_measured_by_our_own_call(api):
    for way, n in ((f"{guard.MARK}, 8.8.8.8", 1), (f"{guard.MARK}, 8.8.8.8, 10.0.0.1", 2), ("8.8.8.8", 1)):
        guard.net.update(hops=None, token="word-of-the-server-1234567890")
        assert api.get("/net/word-of-the-server-1234567890", headers={"X-Forwarded-For": way}).status_code == 200
        assert guard.net["hops"] == n
        assert api.get("/net/word-of-the-server-1234567890").status_code == 404          # once
    guard.net.update(hops=None, token="abc")
    assert api.get("/net/wrong").status_code == 404 and guard.net["hops"] is None


def passes(api, n, way):
    return [api.post("/guest", headers={"X-Forwarded-For": way(i)}).status_code for i in range(n)]


def test_new_invented_addresses_do_not_give_new_passes(api):
    got = passes(api, 20, lambda i: f"{i + 1}.2.3.4, 8.8.8.8")            # 20 invented ones in front, one real place behind
    assert got.count(200) == guard.LIMITS["guest-pass:place"] and got[-1] == 429


def test_unknown_places_share_one_count(api):
    guard.net["hops"] = None
    got = passes(api, guard.LIMITS["guest-pass:unknown"] + 5, lambda i: f"{i + 1}.2.3.4")
    assert got.count(200) == guard.LIMITS["guest-pass:unknown"]


def test_all_guests_together(api, monkeypatch):
    monkeypatch.setitem(guard.LIMITS, "guest-pass", 15)
    got = passes(api, 30, lambda i: f"{20 + i}.2.3.4")                      # thirty real different places
    assert got.count(200) == 15


def one_more(B, uid) -> bool:
    d = B.WORK / __import__("secrets").token_urlsafe(12)
    d.mkdir(parents=True)
    try:
        B.register(d.name, {"user": uid, "state": "done", "created": __import__("time").time(), "dir": str(d)})
        return True
    except B.Full:
        assert not d.exists()                                              # nothing of a refused one stays
        return False


def test_many_requests_of_the_same_moment(B, monkeypatch, tmp_path):
    """twelve at once, through the real door: looked at and counted in one move, so only the person's one place is given"""
    import asyncio

    import httpx
    from conftest import ALICE, PIC, TONE, make, signed
    pic, snd = make(tmp_path, "p.jpg", *PIC, "-frames:v", "1").read_bytes(), make(tmp_path, "v.mp3", *TONE).read_bytes()
    monkeypatch.setattr(B, "engine_ok", lambda: True)
    monkeypatch.setattr(B.todo, "put", lambda *_: None)                    # nothing is drawn: they stay waiting

    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=B.app, client=("10.0.0.5", 4000)), base_url="http://t") as c:
            return await asyncio.gather(*[c.post("/render", data={"init_data": signed(ALICE), "consent": "1"}, files={"photo": ("p.jpg", pic), "voice": ("v.mp3", snd)}) for _ in range(12)])
    got = [r.status_code for r in asyncio.run(go())]
    assert got.count(200) == 1 and got.count(429) == 11, got
    assert len(B.jobs) == 1 and len(B.made[ALICE]) == 1
    assert sum(1 for d in B.WORK.iterdir() if (d / "photo.in").exists()) == 1


def test_many_files_of_the_same_moment(B, api):
    import asyncio

    import httpx
    who, big = "guest:" + api.post("/guest", headers={"X-Forwarded-For": "8.8.8.8"}).json()["token"], b"\0\0\0\x18ftypisom" + b"\0" * 2_000_000      # over 1 MB: read from the disk, others get in between

    async def go():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=B.app, client=("10.0.0.5", 4000)), base_url="http://t") as c:
            return await asyncio.gather(*[c.post("/send", data={"init_data": who, "link": "1"}, headers={"X-Forwarded-For": "8.8.8.8"}, files={"video": ("v.mp4", big + bytes([i]))}) for i in range(B.LINKS[0] + 8)])
    got = [r.status_code for r in asyncio.run(go())]
    assert got.count(200) == B.LINKS[0] and got.count(429) == 8, got


def test_videos_of_guests_per_place_and_together(B, api, monkeypatch):
    def guest(ip):
        t = api.post("/guest", headers={"X-Forwarded-For": ip}).json()["token"]
        uid = B.guest_uid(t) if hasattr(B, "guest_uid") else None
        api.get("/me", headers={"X-Init-Data": "guest:" + t, "X-Forwarded-For": ip})
        return uid or max(B.place_of, key=lambda u: B.place_of[u][1])
    done = 0
    for i in range(12):                                                    # one place, a new pass each time
        u = guest("8.8.4.4")
        done += one_more(B, u)
    assert done == guard.LIMITS["guest-job:place"]
    monkeypatch.setitem(guard.LIMITS, "guest-job", done + 2)
    for i in range(6):
        u = guest(f"{30 + i}.8.4.4")
        done += one_more(B, u)
    assert done == guard.LIMITS["guest-job"]


def test_at_most_so_many_at_once(B, api):
    from conftest import job
    for i in range(guard.QUEUE):
        job(B, 5000 + i, state="queued")
    assert B.limit_reason(9999) == "busy" and B.limit_reason(7) == ""


def test_counts_survive_a_restart(tmp_path):
    a = guard.Days(tmp_path / "t.json")
    assert [a.take([("x", 2)]) for _ in range(3)] == ["", "", "x"]
    assert guard.Days(tmp_path / "t.json").take([("x", 2)]) == "x"
    assert guard.Days(tmp_path / "t.json").n == {"x": 2}


def test_no_address_is_written_down(tmp_path, api):
    assert "8.8.8.8" not in guard.place(req("8.8.8.8")) and len(guard.place(req("8.8.8.8"))) == 20


def test_seats_of_the_assistant(B, api, monkeypatch):
    """the free AI: a few answers at once for everybody else than the owner, and a seat always comes back"""
    import asyncio

    async def many():
        rs = [types.SimpleNamespace(scope={}) for _ in range(9)]
        for r in rs[:4]:
            await guard.seat(r, 1001, .1)
        with pytest.raises(Exception):
            await guard.seat(rs[4], 1001, .1)                              # one person: four
        for r in rs[4:4 + guard.AI_AT_ONCE - 4]:
            await guard.seat(r, 1002, .1)
        with pytest.raises(Exception):
            await guard.seat(rs[8], 1003, .1)                              # everybody: all taken
        for r in rs:
            guard.rise(r.scope)
        await guard.seat(rs[8], 1003, .1)
        guard.rise(rs[8].scope)
    asyncio.run(many())
    assert not {k: v for k, v in guard._ai.items() if v}
    from conftest import ALICE, signed
    monkeypatch.setattr(B, "GEMINI_KEY", "k")
    for _ in range(3):                                                     # through the real door: what fails gives its seat back too
        api.post("/studio/find", data={"init_data": signed(ALICE), "what": "photo", "q": "؟؟"})
    assert not {k: v for k, v in guard._ai.items() if v}


def test_questions_to_the_ai_are_counted(B, api, monkeypatch):
    import finder
    from conftest import signed
    monkeypatch.setattr(B, "GEMINI_KEY", "k")
    monkeypatch.setattr(finder, "english", lambda q, gem=None: "")
    monkeypatch.setitem(guard.LIMITS, "public-ai", 5)
    got = [api.post("/studio/find", data={"init_data": signed(3000 + i), "what": "photo", "q": "قهوة"}).status_code for i in range(8)]      # eight different people
    assert got == [422] * 5 + [429] * 3
