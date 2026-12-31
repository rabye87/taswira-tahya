"""10.6 The drawings of a living film: which mouth stands when, when the eyes shut, which drawing comes after which, and that a second painting is laid only where something moved.
No engine and no network: only what decides."""
import numpy as np
import pytest


def test_few_mouths_say_a_whole_line():
    import anim_face as AF
    r = np.random.default_rng(3)
    O = np.repeat(r.uniform(0, 1, 40), 3) * (np.arange(120) > 20)
    k, i = AF.shapes(O, np.zeros(120), np.zeros(120), 4)
    assert len(k) == 4 and i.min() == 0 and i.max() == 4 and not i[:20].any() and max(o for o, _, _ in k) > .75
    assert all(abs((k[q - 1][0] if q else 0) - o) < .3 for q, o in zip(i, O))                              # the mouth that stands there is the one that is heard
    assert AF.shapes(np.zeros(30), np.zeros(30), np.zeros(30), 4)[0] == []


def test_eyes_shut_now_and_then():
    import anim_face as AF
    b = AF.blinks(25 * 20, np.zeros(500, bool), 5)
    n = int(((b[1:] == 1) & (b[:-1] == 0)).sum())
    assert 3 <= n <= 14 and set(b) == {0, 1, 2} and (b > 0).mean() < .16


def test_an_action_has_a_beginning_and_an_end():
    import anim
    for d, begins, n, again, quick in ((4.0, None, 7, False, False), (4.0, None, 5, True, False), (1.7, .55, 3, False, True), (6.0, .6, 5, True, False), (2.0, 1.9, 7, False, False)):
        p = anim.plan(d, begins, n, again, quick, 12)
        assert p[0] == (0.0, 0) and all(a[0] < b[0] for a, b in zip(p[1:], p[2:])) and p[-1][0] < d
        assert max(k for _, k in p) <= n + 1 and (again or p[-1][1] == n + 1)                              # it goes on from where it was, or it stays where it came
        assert all(abs(a[1] - b[1]) == 1 for a, b in zip(p, p[1:]))                                         # no drawing is left out


@pytest.mark.parametrize("first_open", (True, False))
def test_a_beast_speaks_only_while_it_is_heard(first_open):
    import anim
    import cine_sound as CS
    x = np.concatenate([np.sin(np.arange(CS.RATE) * .05) * .5, np.zeros(CS.RATE // 2), np.sin(np.arange(CS.RATE) * .05) * .5]).astype(np.float32)
    p, shut = anim.chatter(x, .5, 4.0, 3, first_open), 4 if first_open else 0
    at = lambda t: [k for a, k in p if a <= t + 1e-6][-1]  # noqa: E731
    assert at(.2) == shut and at(1.8) == shut and at(3.7) == shut and at(1.0) != shut and at(2.6) != shut


def scene(arm):
    import cv2
    r = np.random.default_rng(1)
    a = cv2.GaussianBlur(cv2.resize(r.integers(40, 200, (40, 24, 3)).astype(np.uint8), (480, 800), interpolation=cv2.INTER_CUBIC), (0, 0), 2)
    for x, y in r.integers(20, 460, (60, 2)):
        cv2.circle(a, (int(x), int(y * 1.6)), 6, tuple(int(v) for v in r.integers(0, 255, 3)), -1)
    cv2.rectangle(a, (200, 300), (290, 700), (200, 40, 40), -1)
    cv2.ellipse(a, (245, 240), (45, 60), 0, 0, 360, (235, 200, 170), -1)
    cv2.line(a, (285, 380), arm, (235, 200, 170), 26)
    return a


def test_a_second_painting_changes_only_what_moved():
    from PIL import Image

    import anim
    a, b = scene((360, 560)), scene((420, 200))
    b = np.clip(np.roll(b, 3, 1).astype(int) + 9, 0, 255).astype(np.uint8)                                  # painted once more: a little beside it, a little lighter
    f = anim.follows(Image.fromarray(a), Image.fromarray(b), [40, 22, 62, 38])
    assert f and .01 < f["much"] < .4 and f["face"]
    p = np.asarray(f["to"]).astype(int)
    assert np.abs(p[600:, :150] - a[600:, :150]).max() < 4 and np.abs(p[210:280, 215:275] - a[210:280, 215:275]).max() < 4      # the ground and his face are the first painting still
    assert np.abs(p[205:240, 405:420] - a[205:240, 405:420]).mean() > 20                                     # the arm is up
    assert anim.follows(Image.fromarray(a), Image.fromarray(a)) is None                                     # nothing moved
    assert anim.follows(Image.fromarray(a), Image.fromarray(np.random.default_rng(2).integers(0, 255, a.shape).astype(np.uint8))) is None


def test_it_can_be_switched_off(monkeypatch):
    import anim
    monkeypatch.setenv("ANIM", "off")
    assert not anim.on_() and anim.ready({"scenes": []}, lambda *a: None) in ({"faces": 0, "drawings": 0}, None, {})


def test_the_face_engine_gets_no_secret(monkeypatch, tmp_path):
    import anim
    import neural_lipsync as N
    seen = {}

    class P:
        stdout = ['{"i": 0, "ok": true}\n']

        def __init__(self, cmd, env=None, **k):
            seen.update(env)

        poll = wait = lambda self: 0
        kill = lambda self: None  # noqa: E731
    for k in ("BOT_TOKEN", "HF_TOKEN", "GEMINI_API_KEY", "RELAY_SECRET"):
        monkeypatch.setenv(k, "not-for-you")
    monkeypatch.setattr(anim.subprocess, "Popen", P)
    assert [r["i"] for r in anim._child(N, str(tmp_path), {"shots": []}, 5)] == [0]
    assert "PATH" in seen and "not-for-you" not in seen.values() and not any("TOKEN" in k or "SECRET" in k or k.endswith("API_KEY") for k in seen)


def test_a_painting_that_was_only_painted_again_does_not_move():
    """10.6 the painter puts everything a few pixels elsewhere: that is no movement. An arm that goes down is one"""
    import anim
    import cv2
    rng = np.random.default_rng(3)
    a = cv2.GaussianBlur(rng.integers(0, 255, (640, 360, 3), np.uint8), (0, 0), 3)
    a = cv2.normalize(a, None, 20, 235, cv2.NORM_MINMAX)
    y, x = np.mgrid[0:640, 0:360].astype(np.float32)
    b = cv2.remap(a, x + 5 * np.sin(y / 200), y + 4 * np.cos(x / 150), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    assert float((anim.same_place(a, b)[1] > .3).mean()) < .01
    b[300:420, 100:230] = (200, 30, 30)
    p, al = anim.same_place(a, b)
    assert float((al[320:400, 120:210] > .9).mean()) > .95 and float((al > .3).mean()) < .2
    assert np.abs(p[:200].astype(int) - a[:200]).max() <= 1             # where nothing moved it is the first painting itself


def test_a_third_arm_is_painted_again_and_what_nobody_saw_stays_still(monkeypatch):
    """10.6 the eye says «not good»: one more try with another seed; when no eye answers, the shot keeps its one painting"""
    import io
    from types import SimpleNamespace as NS

    import cv2
    import makhrej as M
    import makhrej_shots as SH
    from PIL import Image
    monkeypatch.setattr(SH, "_paint", lambda M_, words, ratio, refs, seed, plain: seeds.append((seed, words)) or png(b))
    rng = np.random.default_rng(5)
    a = cv2.GaussianBlur(rng.integers(0, 255, (640, 360, 3), np.uint8), (0, 0), 3)
    a = cv2.normalize(a, None, 20, 235, cv2.NORM_MINMAX)
    b = a.copy()
    b[300:420, 100:230] = (200, 30, 30)

    def png(x):
        o = io.BytesIO()
        Image.fromarray(x).save(o, "PNG")
        return o.getvalue()

    class Eye:
        def __init__(self, says):
            self.says, self.asked = list(says), []

        def __call__(self, parts, n, read):
            t = " ".join(x.get("text", "") for x in parts)
            if "THE" not in t and '"shots"' in t:
                return {"shots": [{"n": 1, "then": "the girl's arm that pointed up is down now and hangs at her side", "worth": 3}]}
            self.asked.append(t)
            return self.says.pop(0) if self.says else None

    def film():
        return {"medium": "anime", "ratio": "9:16", "seed": 1, "cast": [], "scenes": [{"file": Image.fromarray(a), "secs": 3.0, "see": "girl points", "cast": [], "who": "narrator", "say": "", "face": None}]}
    monkeypatch.setattr(M, "GPU", NS(left=lambda: 40, shot=None))
    for says, moves, painted in (([{"pairs": [{"n": 1, "good": True}]}], True, 1), ([{"pairs": [{"n": 1, "good": False}]}, {"pairs": [{"n": 1, "good": True}]}], True, 2), ([], False, 2)):
        seeds, p, eye = [], film(), Eye(says)
        SH.later(p, eye, lambda *_: None, M, {})
        assert bool(p["scenes"][0].get("then")) is moves and len(seeds) == painted == len({s for s, _ in seeds})
        assert "two arms" in seeds[0][1] and "Count".lower() in eye.asked[0].lower()
