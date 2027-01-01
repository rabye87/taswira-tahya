"""10.8.1 What the team reads each day. arXiv often tells a shared address to wait, in plain text: that is no list of papers and no mistake
of ours either, and the team still gets something to read."""
import io
import time

import pytest

C = pytest.importorskip("contractors")
FEED = ('<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><title>A  new\n mouth</title><summary>It moves</summary>'
        '<id>http://arxiv.org/abs/2612.00001</id></entry><entry><title>Error</title><summary>bad query</summary><id>x</id></entry></feed>')
SOON = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 9 * 86400)) + "T00:00:00.000Z"
SHELF = [{"paper": {"id": "2612.00002", "title": "Lips\n again", "summary": "s", "publishedAt": SOON}}, {"paper": {"id": "2008.10010", "title": "an old one", "summary": "s", "publishedAt": "2020-08-23T00:00:00.000Z"}},
         {"paper": {"id": "../x", "title": "no number", "publishedAt": SOON}}, {"paper": None}, "what?"]


class Answer:
    def __init__(self, status=200, text="", data=None):
        import json
        self.status_code, self._d = status, data
        self.text = text or json.dumps(data if data is not None else {})

    def json(self):
        import json
        return json.loads(self.text)


@pytest.fixture
def web(monkeypatch):
    import httpx
    asked, says = [], {}

    class Client:
        def __init__(self, *a, **k):
            pass

        def get(self, url, params=None):
            k = next(k for k in ("arxiv", "huggingface", "github") if k in url)
            asked.append(k)
            l = says.get(k) or [Answer(data={"items": []})]
            return l.pop(0) if len(l) > 1 else l[0]

        def close(self):
            pass
    monkeypatch.setattr(httpx, "Client", Client)
    monkeypatch.setattr(C.time, "sleep", lambda s: asked.append(s) if s else None)
    return asked, says


def faults_in(monkeypatch, run):
    """what the engineer would hear of it"""
    import faults
    import sys
    got = []
    monkeypatch.setattr(faults, "note", lambda e, how="": got.append(faults.shape(e)))
    monkeypatch.setattr(sys, "stdout", faults.Ear(io.StringIO()))
    r = run()
    return r, [x for x in got if x]


def test_arxiv_answers(web, monkeypatch):
    asked, says = web
    says["arxiv"] = [Answer(text="\ufeff " + FEED)]
    r, bad = faults_in(monkeypatch, C.research)
    assert r == [{"src": "arXiv", "title": "A new mouth", "about": "It moves", "link": "http://arxiv.org/abs/2612.00001"}] and not bad and asked == ["arxiv", "github"]


@pytest.mark.parametrize("busy", [Answer(503, "Rate exceeded."), Answer(200, "Rate exceeded."), Answer(429, FEED), Answer(200, "<html><p>wait</html>")])
def test_arxiv_is_asked_once_more_and_then_the_same_papers_are_read_elsewhere(web, monkeypatch, busy):
    asked, says = web
    says["arxiv"] = [busy, Answer(text=FEED)]
    r, bad = faults_in(monkeypatch, C.research)
    assert len(r) == 1 and not bad and asked == ["arxiv", 5, "arxiv", "github"]
    asked.clear()
    says.update(arxiv=[busy], huggingface=[Answer(data=SHELF)])
    r, bad = faults_in(monkeypatch, C.research)
    assert r == [{"src": "arXiv", "title": "Lips again", "about": "s", "link": "https://arxiv.org/abs/2612.00002"}] and not bad and asked.count("arxiv") == 2


def test_nobody_answers(web, monkeypatch):
    asked, says = web
    says.update(arxiv=[Answer(503, "no")], huggingface=[Answer(502, "<html>")], github=[Answer(403, "slow down")])
    r, bad = faults_in(monkeypatch, C.research)
    assert r == [] and not bad


def test_an_empty_day_keeps_what_was_read(monkeypatch):
    asked = []
    monkeypatch.setattr(C, "_WEB", {"t": time.time() - 30 * 3600, "items": [{"src": "arXiv", "title": "yesterday's"}]})
    monkeypatch.setattr(C, "research", lambda: asked.append(1) or [])
    assert C.news()[0]["title"] == "yesterday's" and C.news() and len(asked) == 1               # not at every meeting
    C._WEB["t"] -= 2.1 * 3600
    monkeypatch.setattr(C, "research", lambda: [{"src": "arXiv", "title": "today's"}])
    assert C.news()[0]["title"] == "today's"
    C._WEB["t"] -= 19 * 3600
    monkeypatch.setattr(C, "research", lambda: 1 / 0)
    assert C.news()[0]["title"] == "today's"
