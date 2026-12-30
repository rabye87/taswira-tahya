"""🧑‍🎨 10.2 The workshop behind the editor's talk: what is asked in words is made, looked at, and repaired before it is given.

  picture   words -> a real-looking picture: the free GPU (cloud.py), then the makers outside (mcp_client.py), then this server's own painter (draw.py)
  repair    a picture -> its mistakes are looked for (a hand with six fingers, letters that say nothing, a thing that melts) and each is painted again alone
  edit      a picture + «بدّل الكاس بفنجان أخضر», with or without a place shown by a finger -> only that changes; every other point stays exactly as it was
  erase     a picture + a place -> it is gone (cutout.erase), here, at once, with nobody asked
  music     words -> a finished piece as long as the video: ACE-Step outside (with a song's own words when they are wanted), else composed here (cine_sound.py)
  video     a picture + words -> it moves (Wan, outside); nobody there: the phone moves it by itself (js/alive.js, js/puppet.js)
One picture or song is one job with an id; the phone asks how far it is. Nothing is kept longer than half an hour, and only in the memory."""
import base64
import io
import os
import re
import secrets
import tempfile
import threading
import time
from pathlib import Path

import cv2
import numpy as np

KINDS = ("picture", "repair", "edit", "erase", "music", "video")
SAY = {"wait": "في الصف", "read": "نقراو طلبك", "paint": "نرسمو", "look": "نثبّتو في التصويرة", "fix": "نصلّحو الغلطات", "song": "نلحّنو", "mix": "نسوّيو الصوت", "move": "نحرّكو التصويرة"}
TYPE = {"jpg": "image/jpeg", "m4a": "audio/mp4", "mp4": "video/mp4"}
MOST_KEPT = 1800
jobs, line = {}, threading.Condition()
_on = [False]


class No(ValueError):
    """It must not be made; the words say why, in Tunisian."""


# ------------------------------------------------------------------ what the words mean
EDIT = """You prepare one correction of a picture for an image editing model. The person's words (Tunisian Arabic, Arabic, French or English, with typing mistakes): «{t}». The picture is attached{m}.
Answer JSON {{"ok": true or false, "way": "erase" when something only has to disappear, else "change", "en": "one English instruction for the model, 8 to 40 words: exactly what changes and into what, with its colour, material and light, and that everything else stays the same",
"box": [x0,y0,x1,y1] the place that changes, in thousandths of the picture's width and height, or null when it is the whole picture, "plain": "what must be seen there afterwards, 3 to 9 simple English words", "why": "only when not ok: one short sentence in Tunisian Arabic"}}.
ok is false for: undressing or sexualising anybody, changing the face, the body or the clothes of a real person in a way that mocks or deceives, putting a named real person somewhere, a false document, a mark of an owner that is taken off somebody else's work, cruelty."""
FAULTS = """You are the strict art director of a studio. Look at this picture, made by a generator{w}. Find only real mistakes that a person would notice at once: a hand with wrong fingers, an extra or missing limb, eyes that don't match, letters that say nothing, a thing that melts into another, a broken edge, a floating object.
Not mistakes: the style, the taste, blur far away, a dark corner. Answer JSON {{"faults": [{{"what": "3 to 8 English words", "box": [x0,y0,x1,y1] in thousandths of width and height, tight, "way": "erase" when it should simply not be there, else "change", "en": "one English instruction that repairs it, 8 to 30 words", "bad": 1 to 5}}]}}, the worst first, at most 4; an empty list when the picture is good."""
CHECK = """Two pictures: before and after one correction. Asked for: «{en}». Answer JSON {{"done": 0 to 10 how well it was done, "broken": 0 to 10 how much something else was damaged or looks wrong now, "why": "5 to 12 English words"}}"""
SONG = """You brief a composer and a singer's writer. The person's words (Tunisian Arabic, Arabic, French or English): «{t}». The music is for a video of {s} seconds{v}.
Answer JSON {{"ok": true or false, "en": "the piece in 12 to 40 English words: the genre, the instruments by name, the mood, the tempo in bpm, how it begins and grows. No name of an artist, a band or an existing song: say how it sounds instead",
"near": one of {k}, "sung": true only when they ask for words that are sung, "lyrics": "only when sung: new words written by you for this subject, in the language and the dialect they used (Arabic letters for Arabic), with [verse], [chorus] lines, short enough for {s} seconds; never words of an existing song",
"why": "only when not ok: one short sentence in Tunisian Arabic"}}. ok is false for hate, sexual words, cruelty."""


def _gem(parts, tokens=700, wait=30.0):
    import gem
    try:
        return gem.ask(parts, tokens, light=True, quick=True, wait=wait, spare=True)
    except TypeError:
        return gem.ask(parts, tokens)


def _see(jpg: bytes, most=1024) -> dict:
    im = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
    k = min(1.0, most / max(im.shape[:2]))
    if k < 1:
        im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    return {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()).decode()}}


def _jpg(im) -> bytes:
    return cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 94])[1].tobytes()


def _box(b, w, h, wide=0.0):
    """[x0,y0,x1,y1] in thousandths -> whole points, a little wider, or None"""
    try:
        x0, y0, x1, y1 = (float(v) / 1000 for v in b)
    except (TypeError, ValueError):
        return None
    x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
    a, c = (x1 - x0) * wide, (y1 - y0) * wide
    x0, y0, x1, y1 = (int(np.clip(v, 0, 1) * n) for v, n in ((x0 - a, w), (y0 - c, h), (x1 + a, w), (y1 + c, h)))
    return (x0, y0, x1, y1) if x1 - x0 > 8 and y1 - y0 > 8 else None


# ------------------------------------------------------------------ one correction
def _painters(own):
    """who can change a picture from words now: [(name, f(jpg, words, ratio, seed) -> bytes)]"""
    import cloud
    import mcp_client as M
    l = []
    if cloud.on(own, 1):
        l.append(("gpu", lambda jpg, en, ratio, seed: cloud.paint(en, ratio, seed, jpg, own)))
    if M.makers("edit", own):
        l.append(("mcp", lambda jpg, en, ratio, seed: M.make("edit", en, ratio, seed=seed, image=jpg, own=own, most=200)[0]))
    return l


def _ratio(w, h):
    return min({"9:16": 9 / 16, "4:5": .8, "1:1": 1.0, "16:9": 16 / 9}.items(), key=lambda q: abs(np.log(w / h / q[1])))[0]


def _window(w, h, box):
    """the place and enough around it to understand it, in one of the forms that the painters know"""
    if not box or (box[2] - box[0]) * (box[3] - box[1]) > .42 * w * h:
        return 0, 0, w, h
    x0, y0, x1, y1 = box
    side = max((x1 - x0) * 1.9, (y1 - y0) * 1.9, min(w, h) * .34)
    s = int(min(side, w, h))
    if s < max(x1 - x0, y1 - y0) * 1.15:
        return 0, 0, w, h
    x, y = int(np.clip((x0 + x1) / 2 - s / 2, 0, w - s)), int(np.clip((y0 + y1) / 2 - s / 2, 0, h - s))
    return x, y, x + s, y + s


def _line_up(new, old):
    """a painter gives the whole picture back a little moved or a little wider: it is laid on the old one again"""
    h, w = old.shape[:2]
    new = cv2.resize(new, (w, h), interpolation=cv2.INTER_AREA if new.shape[1] > w else cv2.INTER_CUBIC)
    try:
        k = min(1.0, 480 / max(w, h))
        a, b = (cv2.GaussianBlur(cv2.cvtColor(cv2.resize(x, None, fx=k, fy=k), cv2.COLOR_BGR2GRAY), (0, 0), 1.2) for x in (old, new))
        m = np.eye(2, 3, dtype=np.float32)
        s, m = cv2.findTransformECC(a, b, m, cv2.MOTION_AFFINE, (3, 40, 1e-4), None, 5)
        if s > .8 and abs(m[0, 0] - 1) < .08 and abs(m[1, 1] - 1) < .08 and abs(m[0, 1]) < .04 and max(abs(m[0, 2]), abs(m[1, 2])) < .07 * 480:
            m[:, 2] /= k
            return cv2.warpAffine(new, m, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    except cv2.error:
        pass
    return new


def join(old, new, hole=None):
    """only what really changed is taken from the new picture; the rest stays the old one, point for point. hole: 0..1, the place that may change"""
    h, w = old.shape[:2]
    new = _line_up(new, old)
    d = cv2.GaussianBlur(np.abs(old.astype(np.float32) - new.astype(np.float32)).max(2), (0, 0), max(2, w / 220))
    if hole is not None:
        ring = (cv2.dilate(hole, np.ones((max(5, w // 30) | 1,) * 2, np.uint8)) > .5) & (hole < .3)
        if ring.sum() > 80:                                                          # its light is the light around the place
            new = np.clip(new.astype(np.float32) + np.clip(np.median(old[ring].astype(np.float32) - new[ring].astype(np.float32), 0), -22, 22), 0, 255).astype(np.uint8)
        m = cv2.GaussianBlur(hole, (0, 0), max(2, w / 130))
    else:
        at = max(26.0, float(np.median(d)) * 2.6)
        m = (d > at).astype(np.uint8)
        k = max(5, w // 40) | 1
        m = cv2.dilate(cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((max(3, w // 160) | 1,) * 2, np.uint8)), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)), np.ones((max(5, w // 60) | 1,) * 2, np.uint8))
        if not .0006 < m.mean() < .55:                                               # nothing that can be told apart, or the whole picture is another one
            return new, float(m.mean())
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(2, w / 160))
    m = m[:, :, None]
    return (old * (1 - m) + new * m).astype(np.uint8), float((m > .3).mean())


def change(im, en, box=None, hole=None, own=True, seed=None, check=None, on=lambda p, t: None):
    """a picture (BGR) + an English instruction -> the corrected picture, or RuntimeError. box: where; hole: the exact place, painted by a finger"""
    h, w = im.shape[:2]
    if hole is not None:
        ys, xs = np.where(hole > .4)
        if not len(xs):
            hole = None
        else:
            box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    x0, y0, x1, y1 = _window(w, h, box)
    part, mark = im[y0:y1, x0:x1], hole[y0:y1, x0:x1] if hole is not None else None
    if mark is None and box and (x1 - x0, y1 - y0) != (w, h):
        mark = np.zeros(part.shape[:2], np.float32)
        gx, gy = int((box[2] - box[0]) * .14) + 4, int((box[3] - box[1]) * .14) + 4
        cv2.rectangle(mark, (max(0, box[0] - x0 - gx), max(0, box[1] - y0 - gy)), (min(x1 - x0, box[2] - x0 + gx), min(y1 - y0, box[3] - y0 + gy)), 1.0, -1)
    ph, pw = part.shape[:2]
    seed, best, last = seed if seed is not None else int(time.time() * 997) % (1 << 30), None, RuntimeError("nobody can paint now")
    words = en.rstrip(". ") + ". Keep everything else exactly the same: the same people, the same place, the same light, the same frame."
    for n, (who, f) in enumerate(_painters(own) * 2):
        if n > 2:
            break
        on(.25 + .2 * n, SAY["paint"])
        try:
            new = cv2.imdecode(np.frombuffer(f(_jpg(part), words, _ratio(pw, ph), seed + 131 * n), np.uint8), cv2.IMREAD_COLOR)
            if new is None:
                raise RuntimeError("not a picture")
        except Exception as e:  # noqa: BLE001 - the next painter
            last = e
            print("atelier:", who, type(e).__name__, str(e)[:120], flush=True)
            continue
        got, moved = join(part, new, mark)
        if moved < .0004 or float(np.abs(got.astype(np.int16) - part).mean()) < .25:
            last = RuntimeError("nothing changed")
            continue
        out = im.copy()
        out[y0:y1, x0:x1] = got
        on(.4 + .2 * n, SAY["look"])
        mark10 = 6.0
        if check:
            try:
                d = check([{"text": CHECK.format(en=en[:300])}, _see(_jpg(part), 768), _see(_jpg(got), 768)], 200)
                mark10 = float(d.get("done", 6)) - .9 * float(d.get("broken", 0))
            except Exception:  # noqa: BLE001 - nobody looks: it is taken as it is
                pass
        if best is None or mark10 > best[0]:
            best = (mark10, out, who)
        if mark10 >= 5.5:
            break
    if best is None or best[0] < 0:
        raise last if best is None else RuntimeError("it did not come out right")
    return best[1], best[2]


def erase(im, hole):
    import alive
    import cutout

    def paint(a, b):
        with alive._lock:
            return alive._fill(a, b)
    return cutout.erase(im, hole, paint)


def repair(im, own=True, gem=None, about="", on=lambda p, t: None, most=3):
    """-> (the picture, [what was repaired], [what is still there])"""
    gem = gem or _gem
    h, w = im.shape[:2]
    did, left = [], []
    try:
        l = gem([{"text": FAULTS.format(w=f" for «{about[:160]}»" if about else "")}, _see(_jpg(im), 1280)], 800).get("faults") or []
    except Exception as e:  # noqa: BLE001
        print("atelier: nobody looks at the picture:", type(e).__name__, str(e)[:80], flush=True)
        return im, did, left
    l = [f for f in l if isinstance(f, dict) and float(f.get("bad") or 0) >= 2.5 and _box(f.get("box"), w, h)][:most]
    for n, f in enumerate(l):
        on(.35 + .5 * n / max(1, len(l)), SAY["fix"])
        b, what = _box(f["box"], w, h, .06), re.sub(r"[^\w ,'-]", "", str(f.get("what") or ""))[:80]
        try:
            if f.get("way") == "erase" and (b[2] - b[0]) * (b[3] - b[1]) < .12 * w * h:
                m = np.zeros((h, w), np.float32)
                m[b[1]:b[3], b[0]:b[2]] = 1
                im = erase(im, m)
            else:
                im, _ = change(im, str(f.get("en") or "repair " + what)[:300], b, own=own, check=gem)
            did.append(what)
        except Exception as e:  # noqa: BLE001 - it stays, and it is said
            print("atelier: repair:", type(e).__name__, str(e)[:100], flush=True)
            left.append(what)
    return im, did, left


# ------------------------------------------------------------------ the jobs
def _ok(d, words=""):
    import draw
    if not isinstance(d, dict):
        raise RuntimeError("no answer")
    if d.get("ok") is False:
        raise No(re.sub(r"[<>]", "", str(d.get("why") or ""))[:160] or "هذي ما نجّموش نعملوها.")
    if draw.refused(str(d.get("en") or "") + " " + words):
        raise No("هذي ما نجّموش نعملوها.")
    return d


def _decent(jpg):
    """what comes from outside is looked at before anybody sees it, by the same eye as everything that is painted here"""
    import draw
    from PIL import Image
    try:
        bad = draw.indecent(Image.open(io.BytesIO(jpg)).convert("RGB")) > .6
    except Exception as e:  # noqa: BLE001
        raise RuntimeError("the eye isn't there: " + type(e).__name__)
    if bad:
        raise No("هذي ما نجّموش نوريوها.")


def _picture(j, on):
    """a single picture: outside first when the free GPU can't, this server's own painter in the end"""
    import cloud
    import draw
    import mcp_client as M
    seed, b, who = j["seed"], None, ""
    on(.08, SAY["paint"])
    if not cloud.on(j["own"], 1) and M.makers("picture", j["own"]):
        try:
            b, who = M.make("picture", j["en"], j["ratio"], seed=seed, own=j["own"], on=lambda n: on(.2, f"{SAY['paint']} · {n}"), most=240)
            _decent(b)
        except M.Off as e:
            b = None
            print("atelier: no picture outside:", str(e)[:100], flush=True)
    if b is None:
        i = draw.start(j["uid"], j["en"], j["ratio"], seed, own=j["own"])
        while True:
            s = draw.look(j["uid"], i)
            if s["state"] == "done":
                b, who = draw.jobs[i]["jpg"], draw.jobs[i].get("by") or "here"
                break
            if s["state"] == "error":
                raise No(s["why"]) if s["why"] == draw.NEVER else RuntimeError(s["why"])
            if j["state"] == "gone":
                return
            on(.1 + .6 * s["p"], s["stage"])
            time.sleep(1)
    im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        raise RuntimeError("not a picture")
    j["did"] = []
    if who != "here" and who != "cpu" and _painters(j["own"]):                        # a mistake is repaired before it is shown
        on(.75, SAY["look"])
        im, j["did"], j["left"] = repair(im, j["own"], about=j["en"], on=lambda p, t: on(.75 + .22 * p, t), most=2)
    j.update(data=_jpg(im), ext="jpg", by=who)


def _edit(j, on):
    import alive
    im = alive.photo(j["photo"])
    h, w = im.shape[:2]
    hole = None
    if j.get("mask"):
        m = cv2.imdecode(np.frombuffer(j["mask"], np.uint8), cv2.IMREAD_GRAYSCALE)
        if m is None:
            raise RuntimeError("the place could not be read")
        hole = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255
        if not .0002 < float((hole > .5).mean()) < .8:
            hole = None
    if j["kind"] == "erase":
        if hole is None:
            raise No("بيّنلي بصبعك وين نفسّخ.")
        on(.3, SAY["fix"])
        return j.update(data=_jpg(erase(im, hole)), ext="jpg", by="here")
    if j["kind"] == "repair":
        on(.1, SAY["look"])
        im, did, left = repair(im, j["own"], on=on)
        return j.update(data=_jpg(im), ext="jpg", by="here", did=did, left=left)
    on(.08, SAY["read"])
    where = ", and the person painted over the place that changes: it is the white part of the second picture" if hole is not None else ""
    parts = [{"text": EDIT.format(t=j["text"][:400].replace("»", ""), m=where)}, _see(j["photo"] if j["photo"][:2] == b"\xff\xd8" else _jpg(im))]
    if hole is not None:
        parts.append(_see(_jpg(cv2.cvtColor((hole * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)), 512))
    d = _ok(_gem(parts), j["text"])
    b = _box(d.get("box"), w, h, .05)
    if d.get("way") == "erase" and (hole is not None or b and (b[2] - b[0]) * (b[3] - b[1]) < .3 * w * h):
        if hole is None:
            hole = np.zeros((h, w), np.float32)
            hole[b[1]:b[3], b[0]:b[2]] = 1
        on(.5, SAY["fix"])
        return j.update(data=_jpg(erase(im, hole)), ext="jpg", by="here", en=str(d.get("en") or ""))
    out, who = change(im, str(d["en"])[:400], b, hole, j["own"], j["seed"], _gem, on)
    got = _jpg(out)
    _decent(got)
    j.update(data=got, ext="jpg", by=who, en=str(d["en"])[:400])


def _sound(raw: bytes, secs: float) -> bytes:
    """a piece as it came -> as long as the video, as loud as the others, with an end"""
    import media
    with tempfile.TemporaryDirectory() as t:
        a, b = Path(t, "in"), Path(t, "out.m4a")
        a.write_bytes(raw)
        dur = media.probe(a)["dur"] or secs
        if dur < min(secs * .5, 8):
            raise RuntimeError("too short")
        secs = min(secs, dur)
        fade = min(2.2, secs * .12)
        r = media.run([media.ff(), "-y", "-v", "error", "-i", a, "-t", f"{secs:.2f}", "-vn", "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:d=0.03,afade=t=out:st={secs - fade:.2f}:d={fade:.2f}", "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", b], timeout=120, capture_output=True)
        if r.returncode or not b.is_file():
            raise RuntimeError("the sound could not be read")
        x = media.run([media.ff(), "-v", "info", "-i", b, "-af", "volumedetect", "-f", "null", "-"], timeout=60, capture_output=True).stderr.decode("utf-8", "replace")
        m = re.search(r"mean_volume: (-?[\d.]+)", x)
        if m and float(m[1]) < -45:
            raise RuntimeError("it is silent")
        return b.read_bytes()


def _music(j, on):
    import cine_sound
    import mcp_client as M
    secs = float(np.clip(j["secs"] or 30, 6, 240))
    on(.06, SAY["read"])
    try:
        import crew
        d = _ok(crew.ask([{"text": SONG.format(t=j["text"][:500].replace("»", ""), s=round(secs), v=", with somebody talking over it" if j.get("voice") else "", k="/".join(cine_sound.KINDS))}], 700, good=lambda x: x.get("ok") is False or bool(x.get("en")))[0], j["text"])
    except No:
        raise
    except Exception:  # noqa: BLE001 - nobody reads the words now: the composer of this server reads the simplest of them
        d = {"en": "", "near": _near(j["text"]), "sung": False}
    near = d.get("near") if d.get("near") in cine_sound.KINDS else _near(j["text"])
    words = str(d.get("lyrics") or "")[:2500] if d.get("sung") else ""
    j.update(en=str(d.get("en") or "")[:400], lyrics=words)
    if d.get("en"):
        on(.15, SAY["song"])
        for _ in range(2):
            if not M.makers("music", j["own"]):
                break
            try:
                raw, who = M.make("music", str(d["en"])[:500], secs=min(240, round(secs + 2)), lyrics=words, seed=j["seed"], own=j["own"], on=lambda n: on(.3, f"{SAY['song']} · {n}"), most=360)
                on(.85, SAY["mix"])
                return j.update(data=_sound(raw, secs), ext="m4a", by=who, sung=bool(words))
            except (M.Off, RuntimeError) as e:
                print("atelier: no music outside:", str(e)[:120], flush=True)
                break
    on(.5, SAY["song"])
    x = cine_sound.music(near, secs, take=j["seed"] % 9000 + 1)
    with tempfile.TemporaryDirectory() as t:
        p = Path(t, "a.wav")
        cine_sound.write(x / max(1e-6, float(np.abs(x).max())) * .8, p)
        on(.8, SAY["mix"])
        j.update(data=_sound(p.read_bytes(), secs), ext="m4a", by="here", sung=False, near=near)


def _near(text):
    for r, k in ((r"تونس|عربي|شرقي|عود|دربوك|تراث|قهو|oud|arab", "warm"), (r"حزين|حزن|بيانو|sad|triste|piano", "sad"), (r"نيوز|أخبار|news|info", "news"), (r"حماس|رياض|سريع|sport|hype|energ", "hype"), (r"ملحم|حرب|تاريخ|epic|[ée]pique", "epic"),
                 (r"غموض|رعب|جريم|myst|suspens|horror", "mystery"), (r"أطفال|صغار|مضحك|فرح|cute|enfant|kids|happy", "cute"), (r"تكنو|تطبيق|ذكاء|tech|digital|futur", "tech"), (r"سينما|فيلم|cinema|film|cin[ée]", "cinema")):
        if re.search(r, text, re.I):
            return k
    return "calm"


def _video(j, on):
    import alive
    import mcp_client as M
    im = alive.photo(j["photo"])
    on(.08, SAY["read"])
    try:
        d = _ok(_gem([{"text": f"""Write how this picture comes to life for an image-to-video model. The person's words: «{j['text'][:300].replace('»', '')}». Answer JSON {{"ok": true or false, "en": "one English description, 15 to 40 words: who or what moves and how, small natural movement, the camera, the same place and light", "why": "only when not ok: one short sentence in Tunisian Arabic"}}. ok is false for anything sexual, cruel, or a real person made to do or say what they didn't."""}, _see(_jpg(im), 768)], 300), j["text"])
        en = str(d["en"])[:400]
    except No:
        raise
    except Exception:  # noqa: BLE001
        raise RuntimeError("nobody reads the words now")
    on(.2, SAY["move"])
    raw, who = M.make("video", en, _ratio(im.shape[1], im.shape[0]), secs=float(np.clip(j["secs"] or 4, 2, 5)), seed=j["seed"], image=_jpg(im), own=j["own"], on=lambda n: on(.35, f"{SAY['move']} · {n}"), most=420)
    import media
    with tempfile.TemporaryDirectory() as t:
        p = Path(t, "v.mp4")
        p.write_bytes(raw)
        media.check(p, media.VIDEO, 30)
        c = cv2.VideoCapture(str(p))
        ok, f = c.read()
        c.release()
        if not ok:
            raise RuntimeError("the video could not be read")
        _decent(_jpg(f))
    j.update(data=raw, ext="mp4", by=who, en=en)


DO = {"picture": _picture, "edit": _edit, "erase": _edit, "repair": _edit, "music": _music, "video": _video}


def start(uid, kind, text="", photo=None, mask=None, ratio="9:16", secs=0.0, seed=None, own=False, en="", voice=False) -> str:
    if kind not in DO:
        raise KeyError(kind)
    with line:
        now = time.time()
        for k in [k for k, x in jobs.items() if x.get("end") and now - x["end"] > MOST_KEPT or x["state"] in ("wait", "work") and now - x["seen"] > 1500]:
            jobs.pop(k)
        busy = [x for x in jobs.values() if x["state"] in ("wait", "work")]
        if len(busy) >= 8 or sum(x["uid"] == uid for x in busy) >= (4 if own else 2):
            raise RuntimeError("busy")
        i = secrets.token_urlsafe(12)
        jobs[i] = {"uid": uid, "kind": kind, "text": re.sub(r"\s+", " ", text).strip()[:600], "photo": photo, "mask": mask, "ratio": ratio, "secs": float(secs or 0), "seed": int(seed) if seed is not None else secrets.randbelow(1 << 30),
                   "own": own, "en": en, "voice": voice, "state": "wait", "p": 0.0, "stage": SAY["wait"], "t": now, "seen": now}
        if not _on[0]:
            _on[0] = True
            for lane in (("music",), ("picture", "edit", "erase", "repair", "video")):
                threading.Thread(target=_loop, args=(lane,), daemon=True).start()
        line.notify_all()
        return i


def _loop(lane):
    while True:
        with line:
            j = next((x for x in sorted(jobs.values(), key=lambda x: x["t"]) if x["state"] == "wait" and x["kind"] in lane), None)
            if not j:
                line.wait(30)
                continue
            j["state"] = "work"

        def on(p, t, j=j):
            j["p"], j["stage"] = max(j["p"], min(.98, p)), t
        try:
            DO[j["kind"]](j, on)
            end = {"state": "done", "p": 1.0} if j.get("data") else {"state": "error", "why": "ما كمّلتش. عاود."}
        except No as e:
            end = {"state": "error", "why": str(e), "no": True}
        except Exception as e:  # noqa: BLE001
            print("atelier:", j["kind"], type(e).__name__, str(e)[:200], flush=True)
            end = {"state": "error", "why": {"music": "اللحن ما خرجش. عاود بعد شويّة.", "video": "محرّكي الفيديو البلاش مشغولين توّا."}.get(j["kind"], "الرسّامين البلاش مشغولين توّا. عاود بعد شويّة.")}
        with line:
            j.pop("photo", None)
            j.pop("mask", None)
            if j["state"] != "gone":
                j.update(end, end=time.time())


def look(uid, i) -> dict:
    j = jobs.get(i)
    if not j or j["uid"] != uid:
        raise KeyError(i)
    j["seen"] = time.time()
    ahead = sum(x["state"] in ("wait", "work") and x["t"] < j["t"] and (x["kind"] == "music") == (j["kind"] == "music") for x in list(jobs.values())) if j["state"] == "wait" else 0
    return {"state": j["state"], "kind": j["kind"], "p": round(j["p"], 2), "stage": j["stage"], "ahead": ahead, "why": j.get("why", ""), "no": bool(j.get("no")), "by": j.get("by", ""), "did": j.get("did") or [], "left": j.get("left") or [],
            "sung": bool(j.get("sung")), "lyrics": j.get("lyrics", ""), "ext": j.get("ext", ""), "secs": round((j.get("end") or time.time()) - j["t"])}


def file(uid, i) -> tuple:
    j = jobs.get(i)
    if not j or j["uid"] != uid or not j.get("data"):
        raise KeyError(i)
    return j["data"], TYPE[j["ext"]]


def stop(uid, i):
    j = jobs.get(i)
    if j and j["uid"] == uid:
        with line:
            j["state"] = "gone"
            jobs.pop(i, None)
