"""8 and 9. Links end, can't be changed, and nobody opens what belongs to somebody else."""
import time

import guard
import pytest
from conftest import ALICE, BOB, OWNER, job, signed


def watch(B, jid, now=None):
    return f"/watch/{jid}/{guard.sign('watch', jid, now)}"


def test_a_watch_link_works_then_ends(B, api, monkeypatch):
    jid = job(B, ALICE)
    u = watch(B, jid)
    assert api.get(u).status_code == 200 and api.get(u + "/stages.json").status_code == 200 and api.get(u + "/video").content == open(B.jobs[jid]["out"], "rb").read()
    assert api.get(u + "/video", headers={"Range": "bytes=0-9"}).status_code == 206                # a player asks for pieces
    now = time.time()
    for days, open_ in ((6.8, True), (7.01, False), (30, False)):
        monkeypatch.setattr(guard.time, "time", lambda d=days: now + d * 86400)
        for part in ("", "/stages.json", "/video", "/img/a.jpg", "/live/1.jpg"):
            got = api.get(u + part).status_code
            assert (got == 200 or part in ("/img/a.jpg", "/live/1.jpg")) if open_ else got == 404, (days, part, got)


def test_never_more_than_seven_days():
    assert max(guard.AGES.values()) <= guard.WEEK == 7 * 86400
    now = 1_800_000_000
    for what in guard.AGES:
        assert int(guard.sign(what, "x", now)[:8], 16) - now <= 7 * 86400
    far = f"{now + 8 * 86400:08x}" + guard._mac("watch", "x", now + 8 * 86400)                    # even one with our own signature
    assert not guard.signed("watch", "x", far, now)


@pytest.mark.parametrize("change", ["time", "mac", "short", "upper", "old", "other", "kind"])
def test_changed_links_are_refused(B, api, change):
    jid, other = job(B, ALICE), job(B, BOB)
    s = guard.sign("watch", jid)
    bad = {"time": f"{int(s[:8], 16) + 86400:08x}" + s[8:], "mac": s[:-1] + ("0" if s[-1] != "0" else "1"), "short": s[:-1], "upper": s.upper() if s.upper() != s else s[:-1] + "G", "old": s[8:], "other": guard.sign("watch", other), "kind": guard.sign("dl", jid)}[change]
    assert api.get(f"/watch/{jid}/{bad}").status_code == 404 and api.get(f"/watch/{jid}/{bad}/video").status_code == 404
    assert api.get(f"/dl/{jid}/{s}").status_code == 404                                              # a link for watching isn't one for taking


def test_the_link_alone_does_not_open_the_team(B, api):
    jid = job(B, OWNER)
    u = watch(B, jid)
    assert api.get(u + "/team").status_code in (403, 404)
    assert api.get(u + "/team", headers={"X-Team-Key": "0" * 40}).status_code in (403, 404)
    assert api.post(u + "/team", data={"text": "hello"}).status_code in (403, 404)
    assert api.post(u + "/team/answer", data={"n": "1", "yes": "1"}).status_code in (403, 404)
    assert api.get(u + "/team", headers={"X-Team-Key": B.talk_key(jid, OWNER)}).status_code == 200
    other = job(B, OWNER)
    assert api.get(watch(B, other) + "/team", headers={"X-Team-Key": B.talk_key(jid, OWNER)}).status_code in (403, 404)
    assert not B.talk_key(job(B, ALICE), ALICE)


def test_a_strangers_video(B, api):
    jid = job(B, ALICE)
    me, not_me = {"X-Init-Data": signed(ALICE)}, [{"X-Init-Data": signed(BOB)}, {"X-Init-Data": "guest:" + api.post("/guest").json()["token"]}, {"X-Init-Data": signed(OWNER)}, {}]
    assert api.get(f"/render/{jid}", headers=me).status_code == 200 and api.get(f"/render/{jid}/video", headers=me).status_code == 200
    for h in not_me:
        for how, path in (("get", f"/render/{jid}"), ("get", f"/render/{jid}/video"), ("delete", f"/render/{jid}"), ("post", f"/captions/{jid}/again"), ("delete", f"/mine/{jid}"), ("get", f"/draw/{jid}"), ("get", f"/draw/{jid}/jpg")):
            kw = {"data": {"init_data": h.get("X-Init-Data", "x"), "words": "[]", "style": "x"}} if how == "post" else {}
            assert getattr(api, how)(path, headers=h, **kw).status_code in (401, 403, 404, 422), (how, path)
    assert jid in B.jobs and not B.jobs[jid].get("cancel")
    mine = api.get("/mine", headers={"X-Init-Data": signed(BOB)})
    assert mine.status_code == 200 and jid not in mine.text


@pytest.mark.parametrize("name", ["..%2f..%2fout.mp4", "%2e%2e/%2e%2e/etc/passwd", "a.jpg%00", "..%5cx.jpg", "stages.json", "A.jpg", "/etc/passwd"])
def test_no_way_out_of_the_folder(B, api, name):
    jid = job(B, ALICE)
    assert api.get(f"{watch(B, jid)}/img/{name}").status_code in (404, 405)
    assert api.get(f"/library/f/{name}/{guard.sign('lib', name)}").status_code in (404, 405)
    assert api.get(f"/dl/r/{name}/{guard.sign('report', name)}").status_code in (404, 405)


def test_others_videos_are_not_kept_for_the_owner(B, api, monkeypatch):
    kept = []
    import vault
    monkeypatch.setenv("VAULT", "on")
    monkeypatch.setattr(vault, "keep", lambda j: kept.append(j["id"]))
    monkeypatch.setitem(B.bot_state, "seen", time.time())
    v = lambda: {"video": ("v.mp4", b"\0\0\0\x18ftypisom" + b"\0" * 3000)}  # noqa: E731
    for who in (signed(ALICE), "guest:" + api.post("/guest").json()["token"]):
        assert api.post("/send", data={"init_data": who, "caption": "x", "link": "1"}, files=v()).status_code == 200
    time.sleep(.2)
    B.keep_video(B.jobs[job(B, ALICE)])                                  # whoever calls it
    time.sleep(.1)
    assert not kept
    assert api.post("/send", data={"init_data": signed(OWNER), "caption": "x"}, files=v()).status_code == 200
    time.sleep(.3)
    assert len(kept) == 1


def test_files_go_after_six_hours(B, api, monkeypatch):
    old, new = job(B, ALICE, finished=time.time() - B.KEEP_S - 60), job(B, ALICE)
    a, b = B.jobs[old]["dir"], B.jobs[new]["dir"]
    orphan = B.WORK / "AAAAAAAAAAAAAAAA"
    orphan.mkdir(exist_ok=True)
    (orphan / "voice.in").write_bytes(b"x")
    import os
    os.utime(orphan, (time.time() - B.KEEP_S - 60,) * 2)
    os.utime(orphan / "voice.in", (time.time() - B.KEEP_S - 60,) * 2)
    B.tidy()
    assert not os.path.exists(a) and old not in B.jobs and not orphan.exists() and os.path.exists(b) and new in B.jobs


def test_what_a_person_deletes_goes_at_once(B, api):
    from pathlib import Path
    j = job(B, ALICE)
    folder, link = Path(B.jobs[j]["dir"]), f"/dl/{j}/{B.dl_sig(j)}"
    assert api.get(link).status_code == 200
    assert api.delete(f"/mine/{j}", headers={"X-Init-Data": signed(BOB)}).status_code == 404 and folder.exists()          # somebody else can't
    assert api.delete(f"/mine/{j}", headers={"X-Init-Data": signed(ALICE)}).status_code == 200
    assert not folder.exists() and api.get(link).status_code == 404
