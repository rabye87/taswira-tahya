"""10.2 the bar of the talk: the AI's choices are short, whole and lead nowhere outside; what the video is for goes to the AI and comes back in known words;
a change is taken back alone, also when others came after it; a price or a mark is asked for, never made up."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
P = {"v": 102, "cursor": 0, "dur": 5, "ratio": "9:16", "clips": [{"id": "c1", "type": "image", "start": 0, "len": 5}], "over": [], "texts": [], "audio": []}


def test_the_choices_of_the_ai(B):
    import helper
    d = {"say": "باهي", "opts": [{"n": "بداية أقوى", "ask": "خلّي البداية أقوى"}, {"n": "بداية أقوى", "ask": "خلّي البداية أقوى"}, {"n": "رابط", "ask": "حلّ https://x.y"}, {"n": "<b>", "ask": "زيد"},
                               {"n": "", "ask": "زيد مطر"}, "x", {"n": "موسيقى هادية", "ask": "زيد موسيقى هادية"}, {"n": "سوم", "ask": "زيد سوم"}, {"n": "خاتمة", "ask": "زيد خاتمة"}, {"n": "مطر", "ask": "زيد مطر"}],
         "goal": {"k": "sell", "where": "mars", "mood": "hype", "of": "<قهوة>  الصباح"}}
    r = helper.outcome(d, "x", 1, True, "studio", dict(P), b"", False, 102)
    assert [o["n"] for o in r["opts"]] == ["بداية أقوى", "موسيقى هادية", "سوم", "خاتمة"]
    assert r["goal"] == {"k": "sell", "mood": "hype", "of": "قهوة الصباح"}
    assert "opts" not in helper.outcome(d, "x", 1, True, "studio", dict(P), b"", False, 101)       # an older page doesn't know them
    r = helper.outcome({"say": "باهي", "opts": "no", "goal": []}, "x", 1, True, "studio", dict(P), b"", False, 102)
    assert "opts" not in r and "goal" not in r


def test_the_aim_goes_to_the_ai(B):
    import helper
    q, _, _ = helper.question("studio", "شنوّة رايك؟", {**P, "goal": {"for": "sell something", "about": "ق" * 900}}, [{"t": "نحب نبيع", "a": 0}], b"", False)
    assert '"opts"' in q and "sell something" in q and "ق" * 161 not in q and "Never make up a price" in q
    q, _, _ = helper.question("studio", "شنوّة رايك؟", {**P, "v": 101}, [], b"", False)
    assert '"opts"' not in q


def js(code):
    if not shutil.which("node"):
        pytest.skip("no node here")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_one_change_is_taken_back_alone():
    r = js("""import * as T from './js/turns.js'; const c = x => JSON.parse(JSON.stringify(x)), out = {};
    const A = { ratio: '9:16', clips: [{ id: 'a', m: 1 }, { id: 'b', m: 2 }], over: [], texts: [{ id: 't', text: 'x' }], audio: [] }, B = c(A); B.clips.reverse(); B.over.push({ id: 'o', mg: 'price' }); B.texts = []; B.clips[0].look = 'bw'; B.ratio = '1:1';
    const d = T.diff(A, B), C = c(B); C.over.push({ id: 'p' }); C.clips[1].vol = 0; out.r = T.back(C, d); out.C = c(C); T.back(C, T.turned(d)); out.again = c(C);
    const E = c(B); E.clips[0].look = 'warm'; out.kept = T.back(E, d); out.look = E.clips[0].look ?? E.clips[1].look; out.none = T.diff(A, c(A)); out.gone = T.back(c(B), d, () => false).left;
    const L = T.blank(); for (let i = 0; i < 90; i++) T.line(L, 'x' + i, 1, { add: [{ k: 'over', x: { id: 'q', t: 'y'.repeat(9000) } }], del: [], set: [], top: [] }); out.n = L.l.length; out.heavy = JSON.stringify(L).length; out.last = !!L.l.at(-1).d; console.log(JSON.stringify(out));""")
    assert r["r"] == {"done": 5, "left": 0}
    assert [x["id"] for x in r["C"]["clips"]] == ["a", "b"] and r["C"]["over"] == [{"id": "p"}] and r["C"]["texts"] and r["C"]["ratio"] == "9:16"
    assert [x for x in r["C"]["clips"] if x["id"] == "a"][0]["vol"] == 0                      # what came after stays
    assert {"o", "p"} == {x["id"] for x in r["again"]["over"]} and r["again"]["ratio"] == "1:1"
    assert r["kept"]["left"] == 1 and r["look"] == "warm" and r["none"] is None and r["gone"] == 1
    assert r["n"] == 60 and r["heavy"] < 160_000 and r["last"]


def test_what_the_video_is_for():
    r = js("""import * as G from './js/goal.js'; const h = (t, o) => G.heard(t, o); const s = { n: 1, photo: true, mg: [] };
    console.log(JSON.stringify({ a: h('نحب نبيع القهوة متاعي في انستغرام'), b: h('الهدف نضحّك الناس في تيك توك'), order: [h('زيد سوم من 120 لـ 59 $', 'k'), h('زيد مطر'), h('نحّي السكوت', 'k'), h('بدّل الخلفية بغروب', 'mood'), h('كيفاش نبيع؟')],
      of: h('محلّ حلاقة عم صلاح', 'of'), mood: h('هادي', 'mood'), next: G.next({ k: 'sell', of: 'قهوة', mood: 'hype' }, s), empty: G.next({ k: 'sell', of: 'قهوة' }, { n: 0 }), all: Object.keys(G.KINDS).flatMap(k => G.next({ k }, { ...s, video: true })), asks: [G.asks({}), G.asks({ k: 'sell' }), G.asks({ quiet: 1 }), G.asks({ k: 'fun', where: 'short' })] }));""")
    assert r["a"]["k"] == "sell" and r["a"]["where"] == "short" and "القهوة" in r["a"]["of"]
    assert r["b"]["k"] == "fun" and r["b"]["where"] == "short"
    assert r["order"] == [None] * 5                                                          # an order stays an order
    assert r["of"] == {"of": "محلّ حلاقة عم صلاح"} and r["mood"] == {"mood": "calm"}
    assert 2 <= len(r["next"]) <= 4 and r["empty"][0][1].startswith("اعمللي فيديو إشهار على قهوة")
    for n, o in r["all"]:
        assert not any(c.isdigit() for c in o.split("|")[-1]), (n, o)                        # no number of ours: a price, a mark, a date is asked for
    assert r["asks"] == ["k", "of", "", "mood"]


def test_an_opinion_is_for_the_ai():
    r = js("""import * as G from './js/goal.js'; console.log(JSON.stringify({ yes: ['شنوّة رايك، كيفاش نخلّي الناس توقف؟', 'شنوّة ناقص الفيديو؟', 'ما نعرفش كيفاش نبدا', 'كيفاش نخلّيه أحسن؟'].map(G.opinion), no: ['راجع الفيديو', 'زيد كتابة: شنوّة رايك', 'كيفاش نخلّي الكتابة أكبر؟', 'زيد موسيقى'].map(G.opinion) }));""")
    assert r["yes"] == [True] * 4 and r["no"] == [False] * 4


def test_a_place_and_a_move_in_one_line():
    s = (ROOT / "js/atelier.js").read_text()
    assert "named = plain(words)" in s                                                       # «بمنصّة وخلّي الفنجان يعوم»: the place is read without the move
    assert "e.message || String(e)" not in (ROOT / "js/studio.js").read_text()               # what a machine says is never shown
