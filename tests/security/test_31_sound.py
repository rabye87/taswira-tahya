"""10.4 What a film sounds like: every line in its own language, one request for each actor and never a voice that changes in the middle, one air for each place, music under the
words, nothing torn. A played speech service: no key, no network."""
import base64
import json

import numpy as np
import pytest

LINES = {
    "en": ["The girl walked alone through the dark forest.", "You still have me, old man. Lift me up!"], "fr": ["La petite fille marche seule dans la forêt.", "Regarde, le bateau arrive ce soir."],
    "es": ["La niña caminaba sola por el bosque oscuro.", "¿Quién anda ahí? No tengas miedo."], "pt": ["A menina caminhava sozinha pela floresta escura.", "Não tenhas medo, eu estou aqui."],
    "it": ["La bambina camminava da sola nella foresta buia.", "Aprì la porta e sorrise."], "de": ["Das Mädchen ging allein durch den dunklen Wald.", "Sie öffnete die Tür und lächelte."],
    "nl": ["Het meisje liep alleen door het donkere bos."], "sv": ["Flickan gick ensam genom den mörka skogen."], "da": ["Pigen gik alene gennem den mørke skov."], "fi": ["Tyttö käveli yksin pimeässä metsässä."],
    "pl": ["Dziewczynka szła sama przez ciemny las."], "cs": ["Dívka šla sama temným lesem."], "ro": ["Fetița mergea singură prin pădurea întunecată."], "hu": ["A kislány egyedül ment át a sötét erdőn."],
    "tr": ["Küçük kız karanlık ormanda yalnız yürüyordu."], "id": ["Gadis itu berjalan sendirian di hutan yang gelap."], "vi": ["Cô bé đi một mình trong khu rừng tối."], "ru": ["Девочка шла одна через тёмный лес."],
    "uk": ["Дівчинка йшла сама через темний ліс."], "bg": ["Момичето вървеше само през тъмната гора."], "el": ["Το κορίτσι περπατούσε μόνο στο σκοτεινό δάσος."], "hi": ["लड़की अंधेरे जंगल में अकेली चल रही थी।"],
    "ja": ["少女は暗い森を一人で歩いていました。"], "ko": ["소녀는 어두운 숲속을 혼자 걸었습니다."], "ar": ["كانت الفتاة تمشي وحدها في الغابة المظلمة.", "برشا ناس يحبّو القهوة الصباح."],
}


def test_every_line_is_read_in_its_own_language():
    import tongues
    import voices
    for k, l in LINES.items():
        for t in l:
            assert tongues.of(t) == k and tongues.of(t, k) == k, (k, t)
            assert {q for q, _ in voices.pieces(t, k)} == {k}
    assert tongues.of("Nike", "de") == "de" and tongues.of("") == "" and tongues.of("123 !") == ""
    assert voices.pieces("Wait! <laugh> You again?")[1] == ("en", "<laugh> You again?")                # what an actor does isn't read as a word
    assert "<" not in "".join(t for _, t in voices.pieces("a <script> b"))
    for t in ("女孩走进森林", "הילדה הלכה ביער", "เด็กผู้หญิงเดินในป่า"):                                          # these voices would make noise of it: it is said, not hidden
        with pytest.raises(RuntimeError):
            voices.pieces(t)


class Speech:
    """Google's speaking models, played: a tone for each line, as long as the line, and a pause after it"""

    def __init__(self, gap=1.2, old=(), full=(), names=("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-3.8-flash")):
        self.gap, self.old, self.full, self.names, self.asked = gap, old, full, names, []

    def get(self, *a, **k):
        return Said(200, {"models": [{"name": "models/" + n, "supportedGenerationMethods": ["generateContent"]} for n in self.names]})

    def post(self, url, headers=None, json=None, timeout=0):
        m, ps = url.split("/")[-1].split(":")[0], json["contents"][0]["parts"]
        self.asked.append((m, json))
        if m in self.full:
            return Said(429, {"error": {"details": [{"violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel"}]}]}})
        if m in self.old and "speechMetadata" in ps[0]:
            return Said(400, {"error": {"message": "Unknown name"}})
        lines = [p["text"].strip() for p in ps] if "speechMetadata" in ps[0] else ps[0]["text"].split("\n\n")[1:]
        x = []
        for t in lines:
            n = int(24000 * .07 * len(t))
            x += [np.sin(np.arange(n) * .05) * .5, np.zeros(int(24000 * self.gap))]
        return Said(200, {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;rate=24000", "data": base64.b64encode((np.concatenate(x) * 32767).astype("<i2").tobytes()).decode()}}]}}]})


class Said:
    def __init__(self, code, d):
        self.status_code, self.d, self.text = code, d, json.dumps(d)

    def json(self):
        return self.d


CAST = [("narrator", "F3", "Once there lived a girl in a red cap, at the edge of the forest."), ("girl", "F4", "I am not afraid of the forest!"), ("narrator", "F3", "But somebody was listening."),
        ("wolf", "M5", "Good morning, little one. Where are you going?"), ("girl", "F4", "To my grandmother.")]
ROWS = [{"i": i, "who": w, "voice": v, "say": t, "how": "low"} for i, (w, v, t) in enumerate(CAST)]


@pytest.fixture
def A(tmp_path, monkeypatch):
    import actor
    import gem
    monkeypatch.setattr(actor, "KEEP", tmp_path / "v")
    monkeypatch.setattr(actor, "_S", {"t": 0.0, "names": [], "off": {}, "plain": set(), "last": []})
    monkeypatch.setattr(actor.time, "sleep", lambda s: None)
    monkeypatch.setenv("GEMINI_API_KEY", "k" * 39)

    def use(**k):
        s = Speech(**k)
        monkeypatch.setattr(gem, "web", s)
        actor._S.update(t=0.0, names=[], off={}, last=[])
        return s
    actor.use = use
    return actor


def test_one_request_for_each_actor_and_every_line_finds_its_place(A):
    s = A.use()
    r = A.perform(ROWS, "en", False, "story", {"girl": "a seven year old girl", "wolf": "a big wolf"})
    assert sorted(r) == [0, 1, 2, 3, 4] and len(s.asked) == 3
    for i, (_, _, t) in enumerate(CAST):
        assert abs(len(r[i]) / 44100 - .07 * len(t)) < .3, i
    one = [d["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] for _, d in s.asked]
    assert len(set(one)) == 3 and s.asked[0][1]["generationConfig"]["speechConfig"]["languageCode"] == "en-US"
    assert "gemini-3.8-flash" not in {m for m, _ in s.asked}                                          # a model that can't speak isn't asked to
    A.perform(ROWS, "en", False, "story", {"girl": "a seven year old girl", "wolf": "a big wolf"})
    assert len(s.asked) == 3                                                                          # what was spoken once is kept


def test_a_used_up_or_an_older_model(A):
    s = A.use(full=("gemini-3.8-flash-tts",))
    assert len(A.perform(ROWS, "en")) == 5 and [m for m, _ in s.asked].count("gemini-3.8-flash-tts") == 1        # asked once, then left alone until tomorrow
    A.KEEP = A.KEEP.with_name("w")
    s = A.use(old=("gemini-3.8-flash-tts",), names=("gemini-3.8-flash-tts",))
    assert len(A.perform(ROWS[:1] + ROWS[2:3], "en")) == 2 and len(s.asked) == 2
    A.KEEP = A.KEEP.with_name("x")
    A.use(full=("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"))
    assert A.perform(ROWS, "en") == {} and not A.ready()


def test_nobody_changes_his_voice_in_the_middle_of_a_film(A):
    s = A.use(gap=.05)                                                                                # the lines run into each other: they can't be told apart
    r = A.perform(ROWS, "en", False, "story")
    assert not {0, 2} & set(r) and not {1, 4} & set(r) and set(r) <= {3} and s.asked
    sc = [{"say": t, "how": ""} for _, _, t in CAST]
    was = {i: np.sin(np.arange(int(44100 * .06 * len(t))) * .05).astype(np.float32) for i, (_, _, t) in enumerate(CAST)}
    w = {"lang": "en", "kind": "story", "hard": {"secs": 30}}
    A.KEEP = A.KEEP.with_name("y")
    A.use()
    got = A.instead(was, sc, lambda i: (CAST[i][0], CAST[i][1], 1.0), w, {}, lambda t: None)
    a, b = sum(map(len, got.values())), sum(map(len, was.values()))
    assert sorted(got) == sorted(was) and .9 < a / b < 1.06                                           # the film keeps its length: the actors are a little quicker
    A.KEEP = A.KEEP.with_name("z")
    got = A.instead(was, sc, lambda i: (CAST[i][0], CAST[i][1], 1.0), w, {}, lambda t: None, {0: .8, 1: 9, 2: 9, 3: 9, 4: 9})
    assert got[0] is was[0] and got[2] is was[2] and got[3] is not was[3]                             # one line that has no room: this whole voice stays as it was


def test_without_a_key_everything_goes_on_as_it_was(A, monkeypatch):
    s = A.use()
    monkeypatch.setenv("GEMINI_API_KEY", "")
    was = {0: np.ones(9)}
    assert A.instead(was, [{"say": "x"}], None, {}, {}, None) is was and not s.asked
    seen = []
    A.tongued(lambda t, v, s, lang="": seen.append(lang), "es")("a", "F1", 1)
    A.tongued(lambda t, v, s: seen.append("old"), "es")("a", "F1", 1)
    assert seen == ["es", "old"]


def test_a_place_has_one_air_and_a_step_is_not_heard_all_the_time():
    import soundlab as SL
    sc = [{"sounds": ["birds in a forest", "footsteps"], "see": "a girl walks in a forest", "where": "forest", "scene": 0}, {"sounds": ["forest birds singing", "footsteps on leaves"], "see": "a girl walks", "where": "forest", "scene": 0},
          {"sounds": [], "see": "a big wolf shows his teeth", "where": "forest", "scene": 0}, {"sounds": ["<b>x</b>", "2>/dev/null"], "see": "a room", "where": "a small room", "scene": 1}]
    h = SL.heard(sc, [(0, 4), (4, 8), (8, 12), (12, 16)])
    air = [q for q in h if q["air"] and q["t"] < 11]
    assert len(air) == 1 and air[0]["d"] > 11.5
    assert any("growl" in q["say"] for q in h if not q["air"])
    assert all(b["t"] - a["t"] >= 8 for a in h for b in h if a is not b and a["say"] == b["say"] and a["t"] <= b["t"] and not a["air"])
    assert not any(c in q["say"] for q in h for c in "<>/$;")


def test_sounds_only_come_from_the_three_places(monkeypatch):
    import httpx
    import soundlab as SL
    monkeypatch.setenv("SOUNDLAB", "on")
    monkeypatch.setattr(httpx, "stream", lambda *a, **k: (_ for _ in ()).throw(AssertionError("asked")))
    for u in ("http://169.254.169.254/latest", "file:///etc/passwd", "https://huggingface.co/other/x.wav", "https://raw.githubusercontent.com/someone/x/x.wav"):
        assert SL.fetch(u) == ""


def test_the_music_lies_under_the_words_and_nothing_is_torn():
    import cine_sound as CS
    import soundlab as SL
    n = 24 * CS.RATE
    F = {"dur": 24.0, "music": "tale", "kind": "story", "cuts": [0, 8, 16], "sfx": [], "take": 0, "heard": SL.heard([{"sounds": ["wind"], "see": "a hill", "scene": 0}], [(0, 24)])}
    s = SL.score(F)
    assert s["from"] == "computed" and s["music"].shape[0] >= n - 2 and SL.score(F) is s              # nothing could be brought: still a film with music, and it is made once
    rng = np.random.default_rng(1)
    talk = (rng.standard_normal(6 * CS.RATE) * .2 * (np.sin(np.arange(6 * CS.RATE) / CS.RATE * 20) > -.5)).astype(np.float32)
    v = [(2.0, talk), (12.0, talk)]
    whole = CS.mix(24.0, v, s["music"], [], [])
    alone = CS.mix(24.0, v, None, [], [])
    assert np.abs(whole).max() < .99 and len(whole) >= n - 2
    m = np.asarray(whole, float) if whole.ndim == 1 else np.asarray(whole, float).mean(1)
    rms = lambda a, b: float(np.sqrt((m[int(a * CS.RATE):int(b * CS.RATE)] ** 2).mean()))  # noqa: E731
    assert rms(3, 7) > 1.4 * rms(9.2, 11.5) > .02 and alone is not None                               # some 5 dB: one hears the music in the pause, and the words over it


def test_a_bad_piece_is_heard_as_bad():
    import soundlab_child as ch
    t = np.arange(ch.RATE * 12) / ch.RATE
    good = np.stack([sum(np.sin(2 * np.pi * f * t) for f in (220, 277, 330)) * .2] * 2, 1).astype(np.float32)
    assert ch.faults(good) == "" and ch.faults(good * 0) == "silent"
    hole = good.copy()
    hole[ch.RATE * 3:ch.RATE * 7] = 0
    assert "hole" in ch.faults(hole)
    assert ch.faults((np.random.default_rng(1).standard_normal(good.shape) * .2).astype(np.float32)) == "only noise" and ch.faults(np.sign(good)) == "torn"


def test_the_maker_gets_no_secret(monkeypatch, tmp_path):
    import soundlab as SL
    f = tmp_path / "soundlab_child.py"
    f.write_text("import os,json\nprint(json.dumps({'out': sorted(os.environ)}))")
    monkeypatch.setattr(SL, "HERE", tmp_path)
    monkeypatch.setitem(SL._at, "files", {})
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    env = SL.run({"music": [], "fx": []})[0]["out"]
    assert "PATH" in env and not {"BOT_TOKEN", "GEMINI_API_KEY", "HF_TOKEN"} & set(env)
