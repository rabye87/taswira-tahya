"""✨ 5.9 One place that knows which Gemini answers today, for everybody who asks it: the agents, the lessons of the hands, the
captions, the studio, the copy of a video.

Each Gemini model has its own small free share a day, and Google changes the names. The lessons knew two names only: one was used
up and the other no longer existed, so every single lesson failed, and nobody was told. Now:
  · the list comes from Google, once in six hours: the newest full ones first, the light ones last (they are what is still there
    when the others are used up);
  · a model that says no is left out for as long as it asked: a minute, or until the free share comes back (midnight in California),
    a day when the name no longer exists;
  · when all of them are used up, that is one clear answer (Out), at once, and the owner hears it once a day, with the hour.
Only names, times and refusals are kept here, never a question or an answer."""
import datetime
import json
import os
import re
import threading
import time

import httpx

API = os.environ.get("GEMINI_API", "https://generativelanguage.googleapis.com/v1beta/models")
KNOWN = ("gemini-flash-latest", "gemini-flash-lite-latest")            # when the list can't be read
NOT = ("image", "tts", "audio", "live", "embed", "robotics", "computer", "vision")
CALM = ({"thinkingLevel": "low"}, {"thinkingBudget": 1024}, None)      # a little thinking: careful answers
QUICK = ({"thinkingBudget": 0}, {"thinkingLevel": "minimal"}, {"thinkingLevel": "low"}, None)
web = httpx.Client(timeout=30, limits=httpx.Limits(max_keepalive_connections=8, keepalive_expiry=50), transport=httpx.HTTPTransport(retries=1))
_L = threading.RLock()
_S = {"t": 0.0, "names": [], "off": {}, "why": {}, "way": {}, "good": {}, "told": ""}


class Out(RuntimeError):
    """The free share is used up. secs: how long until there is room again; None when it is for the day."""

    def __init__(self, secs=None):
        super().__init__("HTTP 429" + (" for today" if secs is None else ""))
        self.secs = secs


class Refused(RuntimeError):
    """The key itself is not accepted."""


# ------------------------------------------------------------------ the names
def key() -> str:
    return os.environ.get("GEMINI_API_KEY", "").strip()


def _rank(n):
    v = re.search(r"gemini-(\d+)(?:\.(\d+))?", n)
    ver = (int(v[1]), int(v[2] or 0)) if v else (99, 0)               # «…-latest» is always the newest
    return ("lite" in n, -ver[0], -ver[1], "preview" in n or "exp" in n, len(n), n)


def names(k=None) -> list:
    """Every model this key may use for pictures, sound and words, the better ones first."""
    with _L:
        if _S["names"] and time.time() - _S["t"] < 21600:
            return list(_S["names"])
    got = set(KNOWN)
    try:
        r = web.get(f"{API}?pageSize=200", headers={"x-goog-api-key": k or key()}, timeout=12)
        for m in r.json().get("models", []):
            n = str(m.get("name", "")).replace("models/", "")
            if n.startswith("gemini") and "flash" in n and not any(x in n for x in NOT) and "generateContent" in (m.get("supportedGenerationMethods") or []):
                got.add(n)
    except Exception:  # noqa: BLE001  the two known names are enough to go on
        pass
    l = sorted(got, key=_rank)
    with _L:
        _S["names"], _S["t"] = l, time.time() if len(l) > len(KNOWN) else time.time() - 21000        # a list that wasn't read is asked for again soon
    return list(l)


def models(k=None, light=False) -> list:
    """The names to try now: the full ones, then the light ones (light: the other way round). Those that are used up or gone are left
    out; one that was only busy a moment ago comes last."""
    now, l = time.time(), names(k)
    with _L:
        no = {n: _S["why"].get(n) for n in l if _S["off"].get(n, 0) > now}
        good = _S["good"].get(bool(light))
    l = [n for n in l if no.get(n) in (None, "busy")]
    l.sort(key=lambda n: (n in no, ("lite" in n) != light, n != good))          # the one that answered last time leads its own kind
    return l


# ------------------------------------------------------------------ what they answered
def midnight(now=None) -> float:
    """When the free share of a day comes back: midnight in California."""
    now = now or time.time()
    try:
        from zoneinfo import ZoneInfo
        d = datetime.datetime.fromtimestamp(now, ZoneInfo("America/Los_Angeles"))
        return (d.replace(hour=0, minute=0, second=0, microsecond=0) + datetime.timedelta(days=1)).timestamp()
    except Exception:  # noqa: BLE001  no table of time zones here: eight in the morning, Greenwich
        d = datetime.datetime.fromtimestamp(now, datetime.timezone.utc)
        n = d.replace(hour=8, minute=0, second=0, microsecond=0)
        return (n if n > d else n + datetime.timedelta(days=1)).timestamp()


def room(text) -> float | None:
    """What a «too many» says: the seconds to wait, or None when the share of the day is gone."""
    try:
        d = (json.loads(text) if isinstance(text, (str, bytes)) else text)["error"].get("details") or []
        if any("PerDay" in str(v.get("quotaId", "")) for x in d for v in x.get("violations") or []):
            return None
        w = next((x["retryDelay"] for x in d if x.get("retryDelay")), "20s")
        return min(65.0, max(1.0, float(str(w).rstrip("s"))))
    except (KeyError, ValueError, TypeError, AttributeError):
        return 20.0


def said(model, code, text=""):
    """A model said no: it is left out for as long as it asked."""
    now = time.time()
    if code == 429:
        w = room(text)
        until = midnight(now) if w is None else now + w
    elif code == 404:
        until = now + 86400
    elif code >= 500 or code == 0:                                    # busy, or no answer in time
        until = now + 45
    else:
        return
    with _L:
        _S["off"][model] = until
        _S["why"][model] = "day" if code == 429 and until - now > 70 else "minute" if code == 429 else "gone" if code == 404 else "busy"
        for q in (True, False):
            if _S["good"].get(q) == model:
                _S["good"][q] = None


def fine(model, light=False):
    with _L:
        _S["off"].pop(model, None)
        _S["why"].pop(model, None)
        _S["good"][bool(light)] = model


def used_up(k=None):
    """None while at least one model may answer; else the Out that says until when."""
    if models(k):
        return None
    now = time.time()
    with _L:
        soon = [_S["off"].get(n, 0) - now for n in names(k) if _S["why"].get(n) == "minute"]
    return Out(max(1.0, min(soon)) if soon else None)


def hour(now=None) -> str:
    """The hour in Tunis when the free share comes back."""
    return time.strftime("%H:%M", time.gmtime(midnight(now) + 3600))


def line() -> str:
    return f"⏳ حصّة Gemini المجانية متاع اليوم كملت. ترجع وحدها مع {hour()} (توقيت تونس). الباقي الكل يخدم عادي."


def news() -> str:
    """The sentence for the owner, once for each day it happens, else nothing."""
    try:
        o = used_up() if key() else None
    except Exception:  # noqa: BLE001
        return ""
    day = str(int(midnight()))
    with _L:
        if o is None or o.secs is not None or _S["told"] == day:
            return ""
        _S["told"] = day
    return line()


# ------------------------------------------------------------------ one question
def loads(t):
    """The JSON object in an answer, whatever is written around it."""
    t = re.sub(r"^```(?:json)?|```$", "", (t or "").strip()).strip()
    try:
        d = json.loads(t)
    except ValueError:
        try:
            d = json.loads(t[t.find("{"): t.rfind("}") + 1])
        except ValueError:
            d = json.loads(mended(t))                                    # 10.3 one missing bracket of a small free brain threw a whole script away
    if not isinstance(d, dict):
        raise ValueError("not an object")
    return d


def mended(t) -> str:
    """JSON that breaks off in the middle or has a bracket too few or a comma too many -> as much of it as is whole. Nothing is added but brackets"""
    i = t.find("{")
    if i < 0:
        raise ValueError("not an object")
    out, open_, k, n, good = [], [], i, len(t), None                    # good: up to here everything is whole, and what is still open there
    want = lambda: open_[-1][1] if open_ else ""  # noqa: E731           # in an object: k = a name comes, : = the colon, v = a value, "," = a comma or the end
    while k < n:
        c = t[k]
        if c in " \t\r\n":
            k += 1
            continue
        if c == '"':
            e = k + 1
            while e < n and t[e] != '"':
                e += 2 if t[e] == "\\" else 1
            if e >= n:
                break                                                    # the words break off
            s = t[k:e + 1]
            try:
                json.loads(s)
            except ValueError:                                          # a real line break inside the words
                s = json.dumps(re.sub(r"\s+", " ", s[1:-1]).replace('\\"', '"'), ensure_ascii=False)
            if want() == ",":                                           # the comma was forgotten
                out.append(",")
                open_[-1][1] = "k" if open_[-1][0] == "{" else "v"
            out.append(s)
            k = e + 1
            if want() == "k":
                open_[-1][1] = ":"
                continue
        elif c in "{[":
            if want() == ",":
                out.append(",")
            elif want() in ("k", ":"):                                  # a new thing begins where a name should stand: the one before it wasn't closed
                if want() == ":" or not open_ or len(open_) < 2:
                    break
                while out and out[-1] == ",":
                    out.pop()
                out += ["}", ","]
                open_.pop()
            if open_:
                open_[-1][1] = ","
            out.append(c)
            open_.append([c, "k" if c == "{" else "v"])
            k += 1
            continue
        elif c in "}]":
            while out and out[-1] == ",":
                out.pop()
            mine = "{" if c == "}" else "["
            if not any(q[0] == mine for q in open_):
                k += 1
                continue
            if want() in (":", "v") and open_[-1][0] == "{":
                break
            while open_[-1][0] != mine:
                out.append("}" if open_.pop()[0] == "{" else "]")
            out.append(c)
            open_.pop()
            k += 1
            if not open_:
                return "".join(out)
        elif c == ",":
            if want() == ",":
                out.append(",")
                open_[-1][1] = "k" if open_[-1][0] == "{" else "v"
            k += 1
            continue
        elif c == ":":
            if want() == ":":
                out.append(":")
                open_[-1][1] = "v"
            k += 1
            continue
        else:
            m = re.match(r"(?:-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null)(?=[\s,}\]])", t[k:k + 40])
            if not m or want() not in ("v", ","):
                break
            if want() == ",":
                break
            out.append(m[0])
            k += len(m[0])
        if open_ and want() != ",":
            open_[-1][1] = ","
        good = (len(out), [list(q) for q in open_])
    if not good:
        raise ValueError("nothing whole in it")
    return "".join(out[:good[0]]) + "".join("}" if q[0] == "{" else "]" for q in reversed(good[1]))


def ask(parts, tokens=None, temp=0.2, light=False, quick=False, wait=45.0, total=None, k=None, patient=0.0, note=None, read=None, spare=False) -> dict:
    """One question with its pictures and sounds -> the answer (a JSON object). light: the light models first (seconds count more
    than care); quick: no long thinking. read: turns the words of the answer into a dict when it isn't JSON (7.0: a drawing program). spare: somebody waits for this answer: when Gemini's share of the day is used up, the free brain of cloud.py is asked (9.8; never for lessons).
    Raises Out (used up), Refused (the key) or RuntimeError (nobody answered)."""
    k = k or key()
    if not k:
        raise Refused("no key")
    late = time.time() + patient
    while True:
        try:
            return _round(parts, tokens, temp, light, quick, wait, total or wait * 1.6, k, note, read)
        except Out as e:
            if e.secs is None or time.time() + e.secs > late:
                if spare:
                    try:
                        import cloud
                        return cloud.think(parts, tokens, temp, read, wait)
                    except Exception as x:  # noqa: BLE001  the other one doesn't answer either: Gemini's own word stands
                        print("the spare brain:", type(x).__name__, str(x)[:80], flush=True)
                raise
            time.sleep(e.secs + .5)


def _round(parts, tokens, temp, light, quick, wait, total, k, note, read=None):
    end, why, tried, ways = time.time() + total, "no model", set(), QUICK if quick else CALM
    while True:
        m = next((n for n in models(k, light) if n not in tried), None)
        if m is None:
            break
        tried.add(m)
        for i in range(_S["way"].get((m, quick), 0), len(ways)):
            left = end - time.time()
            if left < 1.5:
                raise RuntimeError("Gemini: " + why)
            conf = {"temperature": temp, **({} if read else {"responseMimeType": "application/json"}), **({"maxOutputTokens": tokens} if tokens else {}), **({"thinkingConfig": ways[i]} if ways[i] else {})}
            t0 = time.time()
            try:
                r = web.post(f"{API}/{m}:generateContent", headers={"x-goog-api-key": k}, timeout=min(wait, left), json={"contents": [{"role": "user", "parts": parts}], "generationConfig": conf})
            except httpx.HTTPError as e:
                why = type(e).__name__
                said(m, 0)
                break
            if r.status_code == 400 and "API_KEY" not in r.text and "API key" not in r.text:
                why = "HTTP 400"                                       # this one doesn't know this way of saying how long to think
                continue
            if r.status_code in (400, 401, 403):
                raise Refused(f"HTTP {r.status_code}")
            if r.status_code != 200:
                why = f"HTTP {r.status_code}"
                said(m, r.status_code, r.text)
                break
            _S["way"][(m, quick)] = i
            try:
                d = (read or loads)("".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought")))
                if d is None:
                    raise ValueError("nothing that can be read")
            except (KeyError, IndexError, ValueError, TypeError, AttributeError) as e:
                why = type(e).__name__
                break
            fine(m, light)
            if note:
                note(m, time.time() - t0)
            return d
    o = used_up(k)
    if o:
        raise o
    raise RuntimeError("Gemini: " + why)
