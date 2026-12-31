"""10.4 🎭 The film's actors. Each figure's lines are spoken in one go by one of Google's speaking voices, with the feeling that the script gives each line, in the language of the
film (Tunisian too). It uses the owner's own free Gemini key, whose speaking models have a small free share a day of their own: so there is one request for each voice of a film, never one for
each line, and what was spoken once is kept.

    perform(lines, lang, tunisian) -> {i: sound at 44100}     lines: [{"i", "who", "voice" (F1…M5), "say", "how"}]

A voice whose lines can't be told apart afterwards, or that says no, is left to the ten free voices of this server (voices.py): all of its lines, so that nobody changes his voice in the
middle of a film."""
import base64
import hashlib
import io
import os
import re
import subprocess
import tempfile
import threading
import time
import wave
from pathlib import Path

import numpy as np

import cine_sound as CS
import gem

KEEP = Path(tempfile.gettempdir()) / "taswira-voices"
# our ten names -> Google's voices of the same kind: young, warm, clear, deep, old
LIKE = {"F1": "Kore", "F2": "Leda", "F3": "Sulafat", "F4": "Aoede", "F5": "Gacrux", "M1": "Puck", "M2": "Orus", "M3": "Achird", "M4": "Iapetus", "M5": "Algenib"}
CODES = {"ar": "ar-XA", "fr": "fr-FR", "en": "en-US", "es": "es-ES", "de": "de-DE", "it": "it-IT", "pt": "pt-BR", "tr": "tr-TR", "nl": "nl-NL", "pl": "pl-PL", "ru": "ru-RU", "ja": "ja-JP", "ko": "ko-KR", "hi": "hi-IN", "id": "id-ID", "vi": "vi-VN", "uk": "uk-UA", "ro": "ro-RO"}
_L, _S = threading.Lock(), {"t": 0.0, "names": [], "off": {}, "plain": set(), "last": []}
log = lambda *a: print("[actor]", *a, flush=True)  # noqa: E731


class No(RuntimeError):
    """these lines can't be spoken this way now"""


def names() -> list:
    """the speaking models that this key may use, from Google's own list: the newest and full ones first"""
    with _L:
        if _S["names"] and time.time() - _S["t"] < 21600:
            return list(_S["names"])
    got = []
    try:
        r = gem.web.get(f"{gem.API}?pageSize=200", headers={"x-goog-api-key": gem.key()}, timeout=12)
        got = [str(m.get("name", "")).replace("models/", "") for m in r.json().get("models", []) if "generateContent" in (m.get("supportedGenerationMethods") or [])]
        got = [n for n in got if "tts" in n and "gemini" in n]
    except Exception as e:  # noqa: BLE001
        log("no list:", type(e).__name__)
    got = sorted(got, key=gem._rank)
    with _L:
        _S["names"], _S["t"] = got, time.time() if got else time.time() - 21000
    return list(got)


def ready() -> bool:
    return bool(gem.key()) and os.environ.get("ACTOR", "on") != "off" and any(_S["off"].get(n, 0) < time.time() for n in names())


def _pcm(d) -> np.ndarray:
    """what came back -> mono at 44100"""
    for p in ((d.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []:
        q = p.get("inlineData") or p.get("inline_data")
        if q and q.get("data"):
            b, kind = base64.b64decode(q["data"]), str(q.get("mimeType") or q.get("mime_type") or "")
            if b[:4] == b"RIFF":
                with wave.open(io.BytesIO(b)) as w:
                    rate, ch, x = w.getframerate(), w.getnchannels(), np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
                x = x.reshape(-1, ch).mean(1)
            else:
                rate = int((re.search(r"rate=(\d+)", kind) or [0, 24000])[1])
                x = np.frombuffer(b[:len(b) // 2 * 2], "<i2").astype(np.float32) / 32768
            from scipy.signal import resample_poly
            g = np.gcd(rate, CS.RATE)
            return resample_poly(x, CS.RATE // g, rate // g).astype(np.float32)
    raise No("no sound came back")


def _bodies(lines, voice, code, style):
    """the request, in the two ways these models know: with the feeling beside each line, or (older ones) told in front"""
    conf = {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}, **({"languageCode": code} if code else {})}}
    if not any(l.get("how") for l in lines) and len(lines) == 1:
        yield "parts", {"contents": [{"parts": [{"text": lines[0]["say"], "speechMetadata": {"style": style}}]}], "generationConfig": conf}
    else:
        yield "parts", {"contents": [{"parts": [{"text": l["say"] + ("\n\n" if k < len(lines) - 1 else ""), "speechMetadata": {"style": f"{style}. {l.get('how') or 'natural'}. Two full seconds of silence after it"}} for k, l in enumerate(lines)]}], "generationConfig": conf}
    told = f"Read these lines aloud, as {style}. Read only the lines, exactly, and leave two full seconds of silence between them." + ("".join(f" Line {k + 1}: {l['how']}." for k, l in enumerate(lines) if l.get("how"))) + "\n\n" + "\n\n".join(l["say"] for l in lines)
    yield "plain", {"contents": [{"parts": [{"text": told}]}], "generationConfig": conf}


def _ask(lines, voice, lang, style, end) -> np.ndarray:
    why = "nobody"
    for model in names():
        if _S["off"].get(model, 0) > time.time() + max(0, min(25, end - time.time())):
            continue
        for way, body in _bodies(lines, voice, CODES.get(lang, ""), style):
            if way == "parts" and model in _S["plain"]:
                continue
            for _ in range(2):
                left = end - time.time()
                if left < 8:
                    raise No("no time left")
                w = _S["off"].get(model, 0) - time.time()
                if w > 0:
                    if w > min(25, left - 8):
                        break
                    time.sleep(w)
                with _L:                                                 # three a minute are free: the fourth waits for its turn instead of being refused
                    now = time.time()
                    _S["last"] = [t for t in _S["last"] if now - t[1] < 61]
                    mine = [t for t in _S["last"] if t[0] == model]
                    hold = mine[-3][1] + 61 - now if len(mine) >= 3 else 0
                if hold > 0:
                    if hold > left - 8:
                        break
                    time.sleep(hold)
                with _L:
                    _S["last"].append((model, time.time()))
                try:
                    r = gem.web.post(f"{gem.API}/{model}:generateContent", headers={"x-goog-api-key": gem.key()}, json=body, timeout=min(120, left))
                except Exception as e:  # noqa: BLE001
                    why = type(e).__name__
                    _S["off"][model] = time.time() + 45
                    break
                if r.status_code == 200:
                    try:
                        return _pcm(r.json())
                    except No as e:                                      # it sometimes answers with words: once more
                        why = str(e)
                        continue
                why = f"HTTP {r.status_code}"
                if r.status_code == 429:
                    s = gem.room(r.text)
                    _S["off"][model] = gem.midnight() if s is None else time.time() + s
                    if s is None:
                        log(model, "is used up for today")
                        break
                    continue
                if r.status_code == 400:                                 # this one doesn't know the new form
                    _S["plain"].add(model) if way == "parts" else None
                elif r.status_code in (403, 404):
                    _S["off"][model] = time.time() + 86400
                else:
                    _S["off"][model] = time.time() + 45
                break
            if _S["off"].get(model, 0) > time.time() + 25:
                break
    raise No(why)


# ------------------------------------------------------------------ one sound -> the lines in it
def _long(t) -> float:
    """how long a line is expected to be, in letters that are heard"""
    return sum(1.0 if re.match(r"[\w\u0600-\u06ff]", c) else .35 for c in re.sub(r"[\u064b-\u0652]", "", t)) + 5


def part(x, says) -> list:
    """The pauses cut it: of all the places where nothing is heard those are taken that give each line about the time its letters need. No when it doesn't come out"""
    h = int(CS.RATE * .02)
    e = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1) + 1e-12)
    top = float(np.percentile(e, 95))
    if top < 1e-3:
        raise No("silent")
    on = e > top * .05
    idx = np.flatnonzero(on)
    a, b = int(idx[0]), int(idx[-1]) + 1
    gaps, i = [], a
    while i < b:
        if not on[i]:
            j = i
            while j < b and not on[j]:
                j += 1
            if j - i >= 12:
                gaps.append((i, j))
            i = j
        i += 1
    n = len(says)
    if n > 1:
        if len(gaps) < n - 1:
            raise No("the lines run into each other")
        want = [_long(t) for t in says]
        talk = [0] + list(np.cumsum(on[a:b]))
        heard = lambda s, t: talk[t - a] - talk[s - a]  # noqa: E731
        per = heard(a, b) / sum(want)
        # best[k][g]: the cost when line k ends at gap g
        INF, G = 1e9, len(gaps)
        cost = lambda s, t, k: abs(np.log(max(1, heard(s, t)) / max(1, want[k] * per))) ** 1.5  # noqa: E731
        best, way = np.full((n, G + 1), INF), np.zeros((n, G + 1), int)
        for g, (s, _) in enumerate(gaps):
            best[0][g] = cost(a, s, 0) - min(.6, (gaps[g][1] - gaps[g][0]) * .02 * .4)
        for k in range(1, n):
            for g in range(k, G + 1):
                if k == n - 1 and g < G:
                    continue
                t = b if g == G else gaps[g][0]
                if g == G and k < n - 1:
                    continue
                for p in range(k - 1, g):
                    c = best[k - 1][p] + cost(gaps[p][1], t, k) - (min(.6, (gaps[g][1] - gaps[g][0]) * .02 * .4) if g < G else 0)
                    if c < best[k][g]:
                        best[k][g], way[k][g] = c, p
        if best[n - 1][G] >= INF / 2:
            raise No("the lines can't be told apart")
        cut, g = [G], G
        for k in range(n - 1, 0, -1):
            g = int(way[k][g])
            cut.append(g)
        cut = cut[::-1]
        ends = [gaps[g][0] if g < G else b for g in cut]
        starts = [a] + [gaps[g][1] for g in cut[:-1]]
        for k, (s, t) in enumerate(zip(starts, ends)):
            q = heard(s, t) / max(1, want[k] * per)
            if not .45 < q < 2.2:
                raise No("a line is too long or too short")
    else:
        starts, ends = [a], [b]
    out = []
    for s, t in zip(starts, ends):
        y = x[max(0, s * h - int(.03 * CS.RATE)):min(len(x), t * h + int(.10 * CS.RATE))].copy()
        k = min(len(y) // 2, int(.012 * CS.RATE))
        y[:k] *= np.linspace(0, 1, k)
        y[-k * 3:] *= np.linspace(1, 0, len(y[-k * 3:]))
        out.append(y)
    secs = sum(len(y) for y in out) / CS.RATE
    rate = sum(_long(t) - 5 for t in says) / max(.1, secs)
    if not 4 < rate < 30:                                                # letters a second: it said something else
        raise No("it said something else")
    return out


# ------------------------------------------------------------------ all of them
KID = {"F": "a small girl, bright and lively", "M": "a small boy, bright and lively"}


def style_of(who, look, voice, kind, tn, lang) -> str:
    t = str(look or "").lower()
    if who == "narrator":
        s = {"story": "a warm storyteller by the fire who draws people in, with pauses and small smiles", "poem": "a quiet reader of poems, slow, each word counts", "ad": "a confident voice of a premium advert, warm and near", "sport": "an intense voice of a sport film, low and driven",
             "news": "a serious news presenter, clear and even", "docu": "a calm narrator of a great documentary", "explain": "a friendly teacher who is curious himself"}.get(kind, "a warm narrator, natural and near")
    else:
        old, kid = re.search(r"\b(?:old|elderly|grand\w+|granny)\b", re.sub(r"years?[ -]old", "", t)), re.search(r"\b(?:girl|boy|child|kid|baby|little|small|young)\b", t)
        beast = re.search(r"\b(?:wolf|bear|lion|dragon|ogre|monster|giant|troll|beast)\b", t)
        s = "a deep rough sly beast" if beast else KID[voice[0]] if kid else ("an old woman" if voice[0] == "F" else "an old man") + ", soft and a little hoarse" if old else ("a woman" if voice[0] == "F" else "a man") + ", natural, like a good film actor"
    return s + (", Tunisian, speaking Tunisian Arabic as in Tunis" if tn else ", Modern Standard Arabic with correct case endings" if lang == "ar" else "")


def perform(lines, lang="en", tn=False, kind="other", looks=None, most=240, on=lambda t: None) -> dict:
    """{i: sound}. What can't be had isn't in it"""
    if not lines or not ready():
        return {}
    KEEP.mkdir(parents=True, exist_ok=True)
    by, out, end = {}, {}, time.time() + most
    for l in lines:
        by.setdefault((l["who"], l["voice"]), []).append(l)
    used = {}
    for (who, v), l in sorted(by.items(), key=lambda q: -sum(len(x["say"]) for x in q[1])):       # who talks most comes first: if the free share ends, the narrator is there
        voice = LIKE.get(v, "Kore")
        if voice in used.values():
            free = [LIKE[k] for k in LIKE if k[0] == v[0] and LIKE[k] not in used.values()]
            voice = free[0] if free else voice
        used[who] = voice
        style = style_of(who, (looks or {}).get(who), v, kind, tn, lang)
        parts, now, n = [], [], 0
        for x in l:                                                      # about half a minute in one go
            if now and (n + len(x["say"]) > 520 or len(now) > 9):
                parts.append(now)
                now, n = [], 0
            now.append(x)
            n += len(x["say"])
        parts.append(now)
        got = {}
        try:
            for q in parts:
                key = hashlib.sha256(repr((voice, lang, tn, style, [(x["say"], x.get("how") or "") for x in q])).encode()).hexdigest()[:24]
                f = KEEP / (key + ".npz")
                if f.exists():
                    with np.load(f, allow_pickle=False) as z:
                        ys = np.split(z["x"].astype(np.float32) / 32767, np.cumsum(z["n"])[:-1])
                else:
                    on(f"{len(out) + len(got)}/{len(lines)}")
                    ys = part(_ask(q, voice, lang, style, end), [x["say"] for x in q])
                    np.savez(f, n=np.array([len(y) for y in ys]), x=(np.clip(np.concatenate(ys), -1, 1) * 32767).astype(np.int16))
                for x, y in zip(q, ys):
                    got[x["i"]] = y
            out.update(got)
        except No as e:
            log(f"{who}: {e}; the server's own voice speaks for them")
            if "nobody" in str(e) or "HTTP 429" in str(e):
                if who == "narrator" or not out:
                    break
        except Exception as e:  # noqa: BLE001
            log(f"{who}: {type(e).__name__} {str(e)[:120]}")
    return out


def _ff() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # noqa: BLE001
        return "ffmpeg"


def paced(x, k) -> np.ndarray:
    """the same voice a little quicker (k over 1) or calmer, not higher"""
    if abs(k - 1) < .012:
        return x
    r = subprocess.run([_ff(), "-v", "error", "-f", "f32le", "-ar", str(CS.RATE), "-ac", "1", "-i", "-", "-af", f"atempo={min(1.25, max(.8, k)):.4f}", "-f", "f32le", "-"], input=x.astype("<f4").tobytes(), capture_output=True, timeout=60)
    y = np.frombuffer(r.stdout, "<f4")
    return y.copy() if len(y) > len(x) * .5 else x


def deeper(x, k):
    """the same length, a higher (over 1) or a deeper voice: a child, a giant"""
    if abs(k - 1) < .02:
        return x
    from scipy.signal import resample_poly
    y = paced(x, 1 / k)
    return resample_poly(y, 100, round(100 * k)).astype(np.float32)


def instead(got, sc, who, w, looks, on, slots=None, ask=None) -> dict:
    """got: the lines as the ten voices of the server speak them, with the length that the film needs -> the same film with actors, all lines of a voice or none. who(i) -> (who, voice, height).
    One pace for the whole film; slots {i: the longest it may be} when the order gives every scene its seconds"""
    import human
    if got and w.get("lang", "ar") == "ar":
        human.soon() if ready() else human.wait(on)
    if not got or not ready() and not human.ready(w.get("lang", "ar")):
        return got
    on("الممثلين يحكيو")
    of = {i: who(i) for i in got}
    say = [{"i": i, "who": of[i][0], "voice": of[i][1], "say": sc[i]["say"], "how": sc[i].get("how", "")} for i in sorted(got)]
    new = perform(say, w.get("lang", "ar"), bool(w.get("tn")), w["kind"], looks) if ready() else {}
    left = [q for q in say if q["i"] not in new]
    if left and human.ready(w.get("lang", "ar")):                                  # 10.7 who isn't acted by Google's voices is spoken by the server's own, and not read
        from scipy.signal import resample_poly
        more = human.perform(left, w.get("lang", "ar"), bool(w.get("tn")), ask, on)
        new |= {i: resample_poly(x, 147, 80).astype(np.float32) for i, x in more.items()}
        of |= {i: (*of[i][:2], 1.0 if of[i][1] in ("F2", "F4", "M5") else of[i][2]) for i in more}      # a child's voice is a child's already, a beast's a beast's
    if not new:
        return got
    q = {i: np.flatnonzero(np.abs(x) > .012) for i, x in new.items()}
    new = {i: deeper(x[max(0, q[i][0] - 300):q[i][-1] + 1200] if len(q[i]) else x, 1 + (of[i][2] - 1) * .5) for i, x in new.items()}
    if w["hard"]["secs"] or slots:
        k = sum(len(x) for x in new.values()) / max(1, sum(len(got[i]) for i in new))
        k = min(1.2, k) if k > 1.03 else max(.9, k) if k < .93 else 1.0
        new = {i: paced(x, k) for i, x in new.items()}
        for i, most in (slots or {}).items():
            if i in new and len(new[i]) > most * CS.RATE:
                new[i] = paced(new[i], len(new[i]) / (most * CS.RATE) + .01)
                if len(new[i]) > (most + .25) * CS.RATE:                 # it can't be said in that time: then this whole voice stays with the server
                    new = {j: x for j, x in new.items() if of[j][0] != of[i][0]}
    top = max((float(np.abs(x).max()) for x in new.values()), default=0)
    log(len(new), "of", len(got), "lines are acted")
    return {**got, **{i: x / max(top, 1e-3) * .88 for i, x in new.items()}}


def tongued(say, lang):
    """the server's own voices are told the language of the film too; an older way of speaking that doesn't ask for it goes on as it is"""
    import inspect
    try:
        many = len(inspect.signature(say).parameters)
    except (TypeError, ValueError):
        many = 3
    return (lambda t, v, s: say(t, v, s, lang)) if many > 3 else say


def news() -> dict:
    """for the owner's screen: which speaking models there are, and which of them have nothing left today"""
    now = time.time()
    return {"names": list(_S["names"]), "off": {n: round(t - now) for n, t in _S["off"].items() if t > now}}
