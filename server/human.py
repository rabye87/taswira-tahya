"""10.7 🗣️ A voice that sounds like somebody. The ten free voices of voices.py read; the Tunisian one hears at once that a machine reads. Google's voices (actor.py) act, but they need the
owner's key and have a small share a day. This engine (human_child.py) speaks the Arabic of the street, the Tunisian too, on this server itself: no key, no share, no end.

    vowels(…)    the brain writes the small signs over the letters (تشكيل): without them the engine guesses, and half of the words come out wrong
    perform(…)   the lines of a film, each character with a voice of its own: spoken in a process of its own, so that its memory is free again afterwards
    judged(…)    then each line is listened to (the ear of captions.py): what was said twice at the end is cut off, and what one can't understand is spoken once more, another way

What was spoken once is kept. When it can't be had, everything is as it was in 10.6."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
KEEP = Path(tempfile.gettempdir()) / "taswira-human"
RATE = 24000
VOICES = ("F1", "F2", "F3", "F4", "F5", "M1", "M2", "M3", "M4", "M5")
log = lambda *a: print("[human]", *a, flush=True)  # noqa: E731
_L, _S = threading.Lock(), {"busy": False, "bad": 0.0, "why": ""}


def on_() -> bool:
    return os.environ.get("HUMAN", "on") != "off"


def models() -> Path:
    import open_agent as OA
    return Path(OA.folder()) / "human"


def ready(lang="ar") -> bool:
    return on_() and lang == "ar" and (models() / "ready").exists()


def wait(on=lambda t: None, most=600) -> bool:
    """the engine is on its way (three gigabytes, once after each start): the film waits for its voices"""
    soon()
    end = time.time() + most
    while _S["busy"] and time.time() < end:
        on("يجيب في الأصوات الجديدة (مرّة وحدة برك)")
        time.sleep(4)
    return ready()


def soon() -> None:
    """brings the engine, once, beside everything else"""
    import shutil
    with _L:
        if not on_() or _S["busy"] or (models() / "ready").exists() or time.time() < _S["bad"] or shutil.disk_usage(tempfile.gettempdir()).free < 8e9:
            return
        _S["busy"] = True

    def go():
        try:
            import pkgs
            import weights
            for g in ("torch", "human"):
                pkgs.install(g)
            weights.bring("human", models())
            (models() / "ready").write_text("1", encoding="utf-8")
            log("the voices are here")
        except Exception as e:  # noqa: BLE001 - the ten voices of before speak; asked again later
            _S["bad"], _S["why"] = time.time() + 3600, f"{type(e).__name__} {str(e)[:160]}"
            log("not yet:", _S["why"])
        finally:
            _S["busy"] = False
    threading.Thread(target=go, daemon=True).start()


# ------------------------------------------------------------------ the words
SIGNS = re.compile(r"[\u064b-\u0652\u0670\u0640]")
FEELS = (("whisper", r"whisper|murmur|secret|hush"), ("angry", r"angr|furious|shout|roar|growl|threat|rage|scream"), ("afraid", r"afraid|fear|scared|trembl|panic|terrif|nervous"), ("sad", r"sad|cry|tear|sorrow|regret|lonely|tired"),
         ("sly", r"sly|cunning|sweet|false|mock|creepy|sinister"), ("excited", r"excit|cheer|thrill|surpris|amaz|triumph"), ("glad", r"happy|glad|joy|laugh|smil|play|bright"), ("warm", r"warm|gentle|tender|soft|kind|love|calm|story"))
MARK = """These are lines that a Tunisian actor speaks. Write each of them again with ALL its vowel signs (تشكيل كامل), as it is SAID in Tunis, not as in the school book:
{l}
The words and their order stay exactly the same, no letter is changed, only signs are put on them: فَتْحة ضَمّة كَسْرة سُكون شَدّة on every letter that has one. In Tunisian most words begin with a letter without a vowel (صْغِيرَة، قْدِيمْ، نْهِزّْ) and end with سكون; there is no تنوين.
Numbers are written as words, as one says them. Example: ماشية لدار ماماتي، نهزلها في الخبز والعسل. -> مَاشْيَة لْدَارْ مَامَاتِي، نْهِزِّلْهَا فِي الخُبْزْ وِالعْسَلْ.
ONE JSON: {{"lines":[{{"n":number,"t":"the line with its signs"}}]}}"""


def bare(t) -> str:
    """only what is heard of it: no signs, one way to write what sounds alike"""
    t = SIGNS.sub("", unicodedata.normalize("NFKC", str(t)))
    t = re.sub("[إأآٱ]", "ا", t).replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي").replace("ء", "")
    t = t.replace("ڨ", "ق").replace("ڤ", "ف").replace("پ", "ب")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


def far(a, b) -> float:
    """how much of a one has to change to have b: 0 the same, 1 nothing of it"""
    if not a or not b:
        return 1.0
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1):
            q.append(min(q[-1] + 1, p[j] + 1, p[j - 1] + (x != y)))
        p = q
    return min(1.0, p[-1] / max(len(a), len(b)))


def vowels(says, ask) -> dict:
    """{i: line} -> {i: the same line with its signs}. A line that comes back with other words stays as it was"""
    out = dict(says)
    todo = [i for i, t in says.items() if len(SIGNS.findall(t)) < .25 * len(re.findall(r"[\u0621-\u064a]", t))]
    for turn in (0, 1):
        for k in range(0, len(todo), 14):
            part = todo[k:k + 14]
            try:
                a = ask([{"text": MARK.format(l="\n".join(f"{n + 1}. {says[i]}" for n, i in enumerate(part)))}], 3000, None) if ask else None
            except Exception as e:  # noqa: BLE001
                log("no signs:", type(e).__name__)
                a = None
            for x in a.get("lines") if isinstance(a, dict) and isinstance(a.get("lines"), list) else []:
                try:
                    i, t = part[int(x["n"]) - 1], re.sub(r"\s+", " ", str(x["t"])).strip()
                except (KeyError, ValueError, TypeError, IndexError):
                    continue
                digits = bool(re.search(r"\d", says[i]))
                if len(t) < 6 * len(says[i]) + 20 and far(bare(says[i]).replace(" ", ""), bare(t).replace(" ", "")) < (.6 if digits else .12) and SIGNS.search(t):
                    out[i] = t
        todo = [i for i in todo if out[i] == says[i]]
        if not todo or not ask:
            break
    return out


def feel(how) -> str:
    h = str(how or "").lower()
    return next((k for k, r in FEELS if re.search(r, h)), "calm")


# ------------------------------------------------------------------ is it what was written
def judged(x, said, ear=None):
    """x: a line at 24000, said: its words -> (how well it is understood, 0 to 1, the line without what was said after its end)"""
    x = trimmed(x)
    if ear is None:
        ear = _ear
    w = ear(x)
    if w is None:                                                        # nobody can listen now
        return .5, x
    want = bare(said).replace(" ", "")
    best = (2.0, len(w))
    for k in range(1, len(w) + 1):
        d = far(want, bare(" ".join(q[2] for q in w[:k])).replace(" ", ""))
        if d < best[0] - 1e-9:
            best = (d, k)
    d, k = best
    if k < len(w) and d < .6:
        cut = min((w[k - 1][1] + w[k][0]) / 2 + .02, w[k - 1][1] + .18)
        x = faded(x[:int(cut * RATE)])
    return max(0.0, 1 - d) if w else 0.0, x


def _ear(x):
    """[[from, to, word]] or None"""
    try:
        import captions
        from scipy.signal import resample_poly
        m = captions._whisper()
        if m is None:
            return None
        q, _ = m.transcribe(resample_poly(x, 2, 3).astype(np.float32), language="ar", word_timestamps=True, beam_size=2, condition_on_previous_text=False, initial_prompt="كلام بالدارجة التونسية.")
        return [[float(a.start), float(a.end), a.word] for s in q for a in s.words or []]
    except Exception as e:  # noqa: BLE001
        log("no ear:", type(e).__name__, str(e)[:100])
        return None


def trimmed(x):
    x = np.asarray(x, np.float32)
    top = float(np.abs(x).max()) if len(x) else 0
    q = np.flatnonzero(np.abs(x) > max(.006, .03 * top))
    return x[max(0, q[0] - int(.03 * RATE)):q[-1] + int(.09 * RATE)] if len(q) else x


def faded(x, a=.004, b=.05):
    x = x.copy()
    n, m = min(len(x), int(a * RATE)), min(len(x), int(b * RATE))
    if n and m:
        x[:n] *= np.linspace(0, 1, n, dtype=np.float32)
        x[-m:] *= np.linspace(1, 0, m, dtype=np.float32) ** 1.5
    return x


def level(x):
    """each line as loud as the others, its peaks not cut"""
    q = x[np.abs(x) > .02 * max(1e-6, float(np.abs(x).max()))]
    r = float(np.sqrt((q ** 2).mean())) if len(q) else 0
    if r < 1e-5:
        return x
    x = x * (.105 / r)
    t = np.abs(x) > .7
    return np.where(t, np.sign(x) * (.7 + .25 * np.tanh((np.abs(x) - .7) / .25)), x).astype(np.float32)


# ------------------------------------------------------------------ the lines
def _spoken(jobs, most, on, n):
    import neural_lipsync as NL
    env = {k: q for k, q in NL._env().items() if k in ("PATH", "HOME", "LANG", "TMPDIR", "LD_LIBRARY_PATH", "VIRTUAL_ENV", "PYTHONPATH")} | {"HF_HUB_OFFLINE": "1"}
    th = max(2, min(4, os.cpu_count() or 2))
    with tempfile.TemporaryDirectory(prefix="human-") as d:
        f = Path(d) / "job.json"
        f.write_text(json.dumps({"dir": str(models()), "voices": str(HERE / "human_voices.npz"), "threads": th, "lines": jobs}), encoding="utf-8")
        p = subprocess.Popen(["nice", "-n", "5", sys.executable, "-B", str(HERE / "human_child.py"), str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env | {"OMP_NUM_THREADS": str(th)}, cwd=d, start_new_session=True)
        err, timer = [], threading.Timer(most, p.kill)
        timer.start()
        t = threading.Thread(target=lambda: err.extend(p.stderr.read()[-800:].splitlines()[-2:]), daemon=True)
        t.start()
        try:
            k = 0
            for row in p.stdout:
                if row.startswith("{"):
                    r = json.loads(row)
                    if "secs" in r:
                        k += 1
                        on(f"كل شخصية تحكي بصوتها: {min(k, n)} من {n}")
                    elif "no" in r or "note" in r:
                        log(row.strip()[:200])
        finally:
            timer.cancel()
            if p.poll() is None:
                p.kill()
            if p.wait():
                t.join(2)
                log("the voices stopped:", p.returncode, " ".join(err)[:300])


def given_up(lines, heard) -> set:
    """the voices that stay with the server's old ones: more than a third of what they say isn't understood, or a line of theirs never came. 11.0 One short cry («no... no!») that the ear can't read took
    a whole character his voice in a film of thirty-six lines"""
    out = set()
    for v in {q["voice"] for q in lines}:
        l = [(heard.get(q["i"]), len(bare(q["say"]).replace(" ", "")) or 1) for q in lines if q["voice"] == v]
        if any(s is None for s, _ in l) or sum(n for s, n in l if s < .3) > .35 * sum(n for _, n in l):
            out.add(v)
    return out


def perform(lines, lang="ar", tn=False, ask=None, on=lambda t: None, most=0, ear=None, spoken=None) -> dict:
    """lines: [{"i", "who", "voice", "say", "how"}] -> {i: sound at 24000}. All lines of a character or none: nobody changes his voice in a film. spoken: for the tests"""
    if not lines or not (spoken or ready(lang)):
        return {}
    t0, most = time.time(), most or max(1500, min(5400, 75 * len(lines)))      # 11.0 a film of three minutes has fifty lines: two cores need their time for them
    KEEP.mkdir(parents=True, exist_ok=True)
    on("نكتبو كيفاه تتنطق كل كلمة")
    marked = vowels({q["i"]: q["say"] for q in lines}, ask)
    key = lambda q, seed: KEEP / (hashlib.sha256(json.dumps(["2", marked[q["i"]], q["voice"], feel(q.get("how")), bool(tn), seed], ensure_ascii=False).encode()).hexdigest()[:28] + ".npy")  # noqa: E731
    best, todo = {}, sorted(lines, key=lambda q: q["voice"])
    for seed in (1, 2, 3):                                               # what isn't understood is said again, another way
        jobs = [{"i": q["i"], "voice": q["voice"] if q["voice"] in VOICES else "F3", "say": marked[q["i"]], "lang": "tn" if tn else "ar", "feel": feel(q.get("how")), "seed": seed * 7 + 14, "out": str(key(q, seed))} for q in todo]
        left = most - (time.time() - t0)
        new = [j for j in jobs if not os.path.exists(j["out"])]
        if new:
            if left < 60:
                break
            (spoken or _spoken)(new, left, on, len(jobs))
        for q, j in zip(todo, jobs):
            if not os.path.exists(j["out"]):
                continue
            x = np.load(j["out"], allow_pickle=False)
            if len(x) < .25 * RATE:
                continue
            s, y = judged(x, q["say"], ear)
            slow = len(y) / RATE / max(1, len(bare(q["say"]).replace(" ", "")))      # seconds for a letter: a line that takes far too long has something in it that isn't his
            s -= .25 if slow > .22 else 0
            if q["i"] not in best or s > best[q["i"]][0]:
                best[q["i"]] = (s, y)
        todo = [q for q in todo if best.get(q["i"], (0,))[0] < .62]
        if not todo:
            break
        on(f"نعاودو {len(todo)} جمل باش يتفهمو مليح")
    lost = given_up(lines, {i: s for i, (s, _) in best.items()})
    out = {q["i"]: level(faded(best[q["i"]][1])) for q in lines if q["voice"] not in lost and q["i"] in best}
    log(len(out), "of", len(lines), "lines,", round(time.time() - t0), "s, understood", [round(best[q["i"]][0], 2) if q["i"] in best else None for q in lines])
    tidy()
    return out


def tidy(most=300_000_000):
    l = sorted((p for p in KEEP.glob("*") if p.is_file()), key=lambda p: p.stat().st_mtime) if KEEP.exists() else []
    n = sum(p.stat().st_size for p in l)
    for p in l:
        if n <= most:
            break
        n -= p.stat().st_size
        p.unlink(missing_ok=True)


def news() -> dict:
    return {"on": on_(), "ready": (models() / "ready").exists(), "busy": _S["busy"], "why": _S["why"] if time.time() < _S["bad"] else ""}
