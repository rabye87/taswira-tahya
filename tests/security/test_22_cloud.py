"""9.8 The free GPU behind the bridge. Only the Space reaches it; it stops before anything could be paid; what it paints is looked at before anybody sees it;
when it can't, the painter of this server goes on. The bridge here is the real file (server/telegram-bridge.js) in Node, the GPU is an invented one."""
import base64
import io
import json
import shutil
import subprocess
import time
from pathlib import Path

import pytest
from conftest import ALICE, OWNER, ROOT, TOKEN, signed

NODE = shutil.which("node")
SERVE = r"""
import http from "node:http"; import { pathToFileURL } from "node:url";
const B = (await import(pathToFileURL(process.argv[2]))).default, state = { mode: "ok", asks: [] };
const PIC = Buffer.from(process.argv[3], "base64").toString("base64"), J = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json" } });
const AI = { async run(model, ask, o) {
  const a = { model, raw: !!o?.returnRawResponse }; state.asks.push(a);
  if (ask.multipart) { const f = await new Response(ask.multipart.body, { headers: { "content-type": ask.multipart.contentType } }).formData(); for (const [k, v] of f) a[k] = typeof v === "string" ? v : { size: v.size, type: v.type }; } else a.ask = ask;
  if (state.mode === "busy" || state.mode === "busy1" && state.asks.length === 1) return J({ errors: [{ code: 3040, message: "Capacity temporarily exceeded, please try again." }] }, 429);
  if (state.mode === "out") return J({ errors: [{ code: 3036, message: "You have used up your daily free allocation of 10,000 neurons." }] }, 429);
  if (state.mode === "flagged") return J({ errors: [{ code: 3030, message: "flagged" }] }, 400);
  if (state.mode === "throw") throw new Error("secret inside " + env.BOT_TOKEN.length);
  if (state.mode === "junk") return J({ image: Buffer.from("<html>".repeat(900)).toString("base64") });
  return model.includes("flux") ? J({ image: PIC }) : J({ choices: [{ message: { content: '{"say":"أهلا"}' } }], usage: { prompt_tokens: 1000, completion_tokens: 100 } });
} };
globalThis.fetch = async () => J({ ok: true, result: { url: "", username: "test_bot" }, actions: [] });          // Telegram and the Space: nobody is really called
const env = { BOT_TOKEN: process.argv[4], SPACE_URL: "https://x-y.hf.space", AI };
http.createServer(async (q, s) => { const c = []; for await (const x of q) c.push(x);
  if (q.url === "/_") { const m = JSON.parse(Buffer.concat(c) || "{}"); if (m.mode) { state.mode = m.mode; state.asks = []; } if ("ai" in m) env.AI = m.ai ? AI : undefined; s.end(JSON.stringify(state.asks)); return; }
  const r = await B.fetch(new Request("https://bridge.test" + q.url, { method: q.method, headers: q.headers, ...(c.length && { body: Buffer.concat(c), duplex: "half" }) }), env, { waitUntil() {} });
  s.writeHead(r.status, Object.fromEntries(r.headers)); s.end(Buffer.from(await r.arrayBuffer()));
}).listen(0, "127.0.0.1", function () { console.log(this.address().port); });
"""


def picture(color=(90, 120, 150)):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (768, 1360), color)
    d = ImageDraw.Draw(im)
    for i in range(0, 1300, 37):
        d.ellipse((i % 700, i, i % 700 + 90, i + 90), fill=(i % 255, 90, 200 - i % 200))
    b = io.BytesIO()
    im.save(b, "JPEG")
    return b.getvalue()


@pytest.fixture(scope="module")
def bridge(tmp_path_factory):
    if not NODE:
        pytest.skip("no node here")
    d = tmp_path_factory.mktemp("bridge")
    shutil.copy(ROOT / "server/telegram-bridge.js", d / "bridge.mjs")
    (d / "serve.mjs").write_text(SERVE)
    p = subprocess.Popen([NODE, "serve.mjs", "bridge.mjs", base64.b64encode(picture()).decode(), TOKEN], cwd=d, stdout=subprocess.PIPE, text=True)
    at = f"http://127.0.0.1:{int(p.stdout.readline())}"
    yield at
    p.kill()
    p.wait()


@pytest.fixture
def C(B, bridge, monkeypatch, tmp_path):
    import chatdb
    import cloud
    import httpx
    monkeypatch.setitem(chatdb.bridge, "v", 3)
    monkeypatch.setitem(chatdb.bridge, "at", bridge)
    monkeypatch.setitem(chatdb.bridge, "ai", True)
    monkeypatch.setattr(cloud, "KEY", B.hook_key)
    monkeypatch.setattr(cloud, "FILE", tmp_path / "cloud.json")
    monkeypatch.setattr(cloud.time, "sleep", lambda s: None)
    cloud._S.update(day=cloud._day(), used=0.0, others=0.0, words=0.0, off=0.0, read=True)
    cloud.set = lambda **k: httpx.post(bridge + "/_", json=k).json()
    cloud.set(mode="ok", ai=True)
    yield cloud
    cloud._S.update(day=0, used=0.0, others=0.0, words=0.0, off=0.0)


MINUTE = r"""
import { pathToFileURL } from "node:url";
const seen = [], wait = []; globalThis.fetch = async (u, o) => { seen.push([String(u), o?.headers?.["x-bridge-at"], o?.headers?.["x-bridge-ai"]]); return new Response("{}"); };
const B = (await import(pathToFileURL(process.argv[2]))).default;
await B.scheduled({}, { BOT_TOKEN: process.argv[3], SPACE_URL: "https://x-y.hf.space", AI: {}, ...(process.argv[4] && { BRIDGE_URL: process.argv[4] }) }, { waitUntil: p => wait.push(p) });
await Promise.all(wait); console.log(JSON.stringify(seen));
"""


@pytest.mark.parametrize("at", ["", "https://a-b.c-d.workers.dev"])
def test_the_first_minute_says_where_the_bridge_is(tmp_path, at):
    """after the Space starts again, nobody has to write to the bot before the quick painter is found"""
    if not NODE:
        pytest.skip("no node here")
    shutil.copy(ROOT / "server/telegram-bridge.js", tmp_path / "bridge.mjs")
    (tmp_path / "minute.mjs").write_text(MINUTE)
    r = subprocess.run([NODE, "minute.mjs", "bridge.mjs", TOKEN, at], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert json.loads(r.stdout) == [["https://x-y.hf.space/hook/outbox", at, "1"]], r.stderr[-300:]


def test_only_the_space_reaches_the_gpu(B, C, bridge):
    import httpx
    for key in ("", "x", B.hook_key()[:-1], B.hook_key() + "0", B.hook_key2(), TOKEN):
        r = httpx.post(bridge + "/ai", headers={"x-hook-key": key, "x-ai-model": C.PAINTER}, json={})
        assert r.status_code == 403 and r.text == "not allowed"
    for model in ("", "gpt", "@cf/a/b/../../c", "https://evil.test/@cf/a/b"):
        assert httpx.post(bridge + "/ai", headers={"x-hook-key": B.hook_key(), "x-ai-model": model}, json={}).status_code == 400
    assert httpx.get(bridge + "/ai").status_code != 500 and C.set() == []


def test_a_picture_with_the_face(C):
    b = C.paint("a man on a bridge", "16:9", 5, picture(), True)
    a = C.set()[0]
    assert b[:3] == b"\xff\xd8\xff" and a["model"] == C.PAINTER and a["raw"] and (a["width"], a["height"], a["seed"], a["prompt"]) == ("1360", "768", "5", "a man on a bridge")
    assert a["input_image_0"]["type"] == "image/jpeg" and "secret" not in str(a)
    from PIL import Image
    assert max(Image.open(io.BytesIO(C.small(picture()))).size) < 512
    assert round(C._S["used"], 1) == C.PICTURE + C.SHOWN and json.loads(C.FILE.read_text())["used"] == C._S["used"]


def test_nothing_is_ever_paid(C):
    """it counts and stops before the free share ends; the others have a smaller part; a new day begins at nothing"""
    n = 0
    while True:
        try:
            C.paint("a boat", own=False)
            n += 1
        except C.Out:
            break
    assert 30 <= n <= C.OTHERS // C.PICTURE and C.on(True) and not C.on(False)
    C._S["used"] = C.MOST - 50.0
    with pytest.raises(C.Out):
        C.paint("a boat")
    assert C.left() + C.PICTURE < 10000 and not C.on()
    C._S["day"] -= 1
    assert C.on() and C.left() == C.MOST


def test_used_up_means_quiet_until_tomorrow(C):
    C.set(mode="out")
    with pytest.raises(C.Out):
        C.paint("a boat")
    assert len(C.set()) == 1 and not C.on() and C._S["off"] >= (C._day() + 1) * 86400 and C.state()["left"] == 0
    with pytest.raises(C.Out):
        C.think([{"text": "hi"}])
    assert len(C.set()) == 1                                              # it isn't asked again


def test_busy_is_tried_twice(C):
    C.set(mode="busy1")
    assert C.paint("a boat") and len(C.set()) == 2
    C.set(mode="busy")
    with pytest.raises(C.Out):
        C.paint("a boat")
    assert len(C.set()) == 2 and not C.on() and C._S["off"] - time.time() < 100


def test_no_binding_no_painter(C, bridge):
    import httpx
    page = httpx.get(bridge + "/").text
    assert "bridge 3" in page and "ناقص" not in page
    C.set(mode="ok", ai=False)
    assert "ناقص" in httpx.get(bridge + "/").text                         # the owner reads there what is missing
    with pytest.raises(C.Out):
        C.paint("a boat")
    assert not C.there()


@pytest.mark.parametrize("mode", ["flagged", "junk", "throw"])
def test_a_strange_answer_is_no_picture(C, mode):
    C.set(mode=mode)
    with pytest.raises(RuntimeError) as e:
        C.paint("a boat")
    assert TOKEN not in str(e.value)


def test_an_old_bridge_is_not_asked(C, monkeypatch):
    import chatdb
    monkeypatch.setitem(chatdb.bridge, "v", 2)
    assert not C.there() and not C.on()
    with pytest.raises(C.Out):
        C.paint("a boat")
    assert C.set() == []


def test_the_bridge_says_what_it_has(B, web, monkeypatch):
    import chatdb
    for k in ("v", "at", "ai"):
        monkeypatch.setitem(chatdb.bridge, k, chatdb.bridge[k])
    c = web()
    for ai, at in (("1", "https://a-b.workers.dev"), ("0", "https://a-b.workers.dev")):
        c.get("/hook/outbox", headers={"x-hook-key": B.hook_key(), "x-bridge": "3", "x-bridge-at": at, "x-bridge-ai": ai})
        assert chatdb.bridge["v"] == 3 and chatdb.bridge["at"] == at and chatdb.bridge["ai"] == (ai == "1")
    c.get("/hook/outbox", headers={"x-hook-key": "wrong", "x-bridge": "3", "x-bridge-at": "https://evil.workers.dev", "x-bridge-ai": "1"})
    assert chatdb.bridge["at"] == "https://a-b.workers.dev" and not chatdb.bridge["ai"]


# ------------------------------------------------------------------ the brain
def test_the_spare_brain_answers(C):
    assert C.think([{"text": "say hi"}]) == {"say": "أهلا"}
    a = C.set()[0]["ask"]
    assert a["messages"] == [{"role": "user", "content": "say hi"}] and a["response_format"] == {"type": "json_object"} and a["chat_template_kwargs"] == {"enable_thinking": False}
    C.think([{"text": "what is it"}, {"inlineData": {"mimeType": "image/jpeg", "data": "AAAA"}}])
    assert C.set()[1]["ask"]["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    with pytest.raises(RuntimeError):
        C.think([{"inlineData": {"mimeType": "audio/wav", "data": "AAAA"}}])
    assert 0 < C._S["words"] == C._S["used"] < 40
    C._S["words"] = float(C.WORDS)
    with pytest.raises(C.Out):
        C.think([{"text": "hi"}])
    assert C.on()                                                          # the pictures keep their part


def test_only_somebody_who_waits_gets_the_spare_brain(C, monkeypatch):
    """a lesson of the night doesn't use the share that the person's own questions need"""
    import crew
    import gem

    def out(*a, **k):
        raise gem.Out(None)
    monkeypatch.setattr(gem, "_round", out)
    monkeypatch.setitem(crew.S, "off", time.time() + 60)
    q = [{"text": "hi"}]
    assert gem.ask(q, 100, k="x", spare=True) == {"say": "أهلا"}
    with pytest.raises(gem.Out):
        gem.ask(q, 100, k="x")
    assert crew._gemma(q, 100, 5) is None and crew._gemma(q, 100, 5, spare=True) == {"say": "أهلا"} and len(C.set()) == 2
    C.set(mode="out")
    with pytest.raises(gem.Out):                                           # nobody is left: Gemini's own word stands
        gem.ask(q, 100, k="x", spare=True)


# ------------------------------------------------------------------ the pictures of a film
@pytest.fixture
def D(C, monkeypatch):
    import draw
    asked = []

    def tell(j, most, **ask):
        asked.append(ask)
        if "look" in ask:
            bad = asked_bad.pop(0) if asked_bad else (.3, True)
            if bad is None:
                raise ValueError("refused")
            return {"ok": True, "fit": [bad[0], .9], "good": bad[1]}
        Path(ask["out"]).write_bytes(b"\xff\xd8\xffhere")
        return {"ok": True}
    asked_bad = []
    monkeypatch.setattr(draw, "_tell", tell)
    monkeypatch.setitem(draw.P, "on", True)
    draw.jobs.clear()
    draw.plans.clear()
    draw.first.clear()
    draw.asked, draw.marks = asked, asked_bad
    yield draw
    draw.jobs.clear()
    draw.plans.clear()
    draw.first.clear()


def paint_all(D):
    for j in sorted(D.jobs.values(), key=lambda x: x["t"]):
        if j["state"] != "wait":
            continue
        try:
            D._run(j)
            j["state"] = "done"
        except ValueError:
            j["state"] = "error"
    return list(D.jobs.values())


FILM = [{"en": "photograph of a boat"}, {"en": "photograph of a man on a bridge", "age": 32, "sex": "m"}, {"en": "face 25", "face": 1, "age": 25, "sex": "m"}, {"en": "face 78", "face": 1, "age": 78, "sex": "m", "like": 2}, {"en": "a baby", "age": 1, "sex": "m"}]


def test_the_same_person_in_every_moment(D, C):
    k = D.keep_plan(OWNER, FILM, "9:16", True)
    sid, at = D.paint_plan(OWNER, k, [0, 1, 2, 3, 4])
    l = paint_all(D)
    assert all(x["state"] == "done" and x["by"] == "gpu" for x in l) and at[2] == 0 and [x["en"] for x in l][:2] == ["face 25", "face 78"]
    a = C.set()
    shown = lambda end: [bool(x.get("input_image_0")) for x in a if x["prompt"].endswith(end)]  # noqa: E731
    assert len(a) == 5 and not a[0].get("input_image_0") and "25 year old man" in a[0]["prompt"]       # the invented person first, once (it is the face of 25 too)
    assert shown("face 78") == [True] and shown("on a bridge") == [True] and shown(("a boat", "a baby")) == [False, False]
    assert all("look" in x for x in D.asked)                                                         # each one was looked at, the server's own painter did nothing
    D.jobs.clear()
    C.set(mode="ok")
    D.paint_plan(OWNER, k, [1])
    paint_all(D)
    assert len(C.set()) == 1                                                                         # the same film later: the same portrait


def test_what_must_not_be_shown_never_is(D, C):
    D.marks += [None, None]
    D.start(ALICE, "a boat", "9:16")
    j = paint_all(D)[0]
    assert j["state"] == "error" and not j.get("jpg") and len(C.set()) == 2
    D.jobs.clear()
    C.set(mode="ok")
    D.start(OWNER, "a naked man", "9:16", own=True)
    assert paint_all(D)[0]["state"] == "error" and C.set() == [] and len(D.asked) == 2                # the words are refused before anybody is asked


def test_the_better_of_two(D, C):
    D.marks += [(.1, False), (.05, False)]
    D.start(OWNER, "a boat", "9:16", own=True)
    j = paint_all(D)[0]
    assert j["by"] == "gpu" and len(C.set()) == 2 and C.set()[0]["seed"] != C.set()[1]["seed"]


@pytest.mark.parametrize("mode", ["out", "busy", "flagged", "junk", "throw"])
def test_the_painter_of_the_server_goes_on(D, C, mode):
    C.set(mode=mode)
    k = D.keep_plan(OWNER, FILM, "9:16", True)
    D.paint_plan(OWNER, k, [0, 2, 3])
    l = paint_all(D)
    assert all(x["state"] == "done" and x["jpg"] == b"\xff\xd8\xffhere" and "by" not in x for x in l) and [x["words"] for x in D.asked] == ["face 25", "face 78", "photograph of a boat"]
    assert D.asked[1]["like"] and not any(Path(x["out"]).exists() or Path(x["out"] + ".like").exists() for x in l)


def test_the_ages_of_a_face_come_from_one_hand(D, C):
    k = D.keep_plan(OWNER, FILM, "9:16", True)
    C._S["used"] = C.MOST - 2.5 * C.PICTURE                                 # room for one or two, not for all the ages
    D.paint_plan(OWNER, k, [2, 3])
    l = paint_all(D)
    assert not any(x.get("by") for x in l) and C.set() == []


def test_the_phone_is_told(B, web, D, C, monkeypatch):
    import crew
    monkeypatch.setattr(B, "GEMINI_KEY", "x")
    monkeypatch.setattr(crew, "ask", lambda parts, n, **k: ({"l": [{"i": 0, "ok": True, "en": "a man by the sea", "plain": "a man", "q": ""}, {"i": 1, "ok": True, "en": "a boat", "plain": "a boat", "q": ""}]}, "t", 0))
    d = {"init_data": signed(OWNER), "items": json.dumps([{"t": "x", "who": "the same man, 32 years old"}, {"t": "y"}, {"face": ["f", 40]}]), "hero": "a woman with long hair"}
    c = web()
    r = c.post("/draw/set", data=d).json()
    l = D.plans[r["plan"]]["l"]
    assert r["fast"] is True and (l[0]["age"], l[0]["sex"]) == (32, "f") and "age" not in l[1] and (l[2]["face"], l[2]["age"], l[2]["sex"]) == (1, 40, "f")
    me = c.get("/me", headers={"X-Init-Data": signed(OWNER)}).json()
    assert me["server"]["cloud"]["ai"] and me["server"]["cloud"]["left"] == int(C.MOST // (C.PICTURE + C.SHOWN)) and "server" not in c.get("/me", headers={"X-Init-Data": signed(ALICE)}).json()
    C.set(mode="ok", ai=True)
    C._S["used"] = float(C.MOST)
    assert c.post("/draw/set", data=d).json()["fast"] is False


def test_the_owner_has_no_limit_of_the_day(B):
    """their number is for one hour; the others keep theirs of the day"""
    import studio
    studio.used.clear()
    now = time.time()
    studio.used["o"].extend(now - 7200 for _ in range(500))
    assert studio.allowed("o", True, 30) and not studio.full("o", 30, True)
    studio.used["g"].extend(now - 7200 for _ in range(3))
    assert not studio.allowed("g", False, 30, 3)
    studio.used["o"].extend(now for _ in range(30))
    assert not studio.allowed("o", True, 30)
    studio.used.clear()
    assert B.limits(OWNER)["day"] >= 1000 and B.limits(ALICE)["day"] == 6 and B.limits(-5)["day"] == 4
