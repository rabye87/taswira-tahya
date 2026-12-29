"""⚡ 4.3 several quick agents on the same question at the same time; the first good answer is used and the others are let go.
  · Gemini (the light one, no long thinking)
  · Gemma: Google's open-weights model, free with the same key and with its own daily allowance, so the app still answers
    when Gemini's is used up
  · Qwen on this server (open_agent.py, Apache-2.0): only when neither answers, because it is slow on the free CPU
Nothing here costs money or needs another account."""
import json
import re
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait as wait_for

import httpx

import gem

web = gem.web       # 5.4: one open line to Google instead of a new one for each question
pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="crew")
S = {"gemma": None, "gemma_t": 0.0, "off": 0.0, "stats": {}, "agree": None}
lock = threading.Lock()


def _note(who, ok, sec):
    with lock:
        s = S["stats"].setdefault(who, {"won": 0, "ok": 0, "asked": 0, "sec": None})
        s["asked"] += 1
        if ok:
            s["ok"] += 1
            s["sec"] = round(sec if s["sec"] is None else s["sec"] * .7 + sec * .3, 2)


def gemma_models(api, key) -> list:
    """The open models this key may use, the quick ones first (mixture of experts, then by size); asked once a day."""
    if S["gemma"] is not None and time.time() - S["gemma_t"] < 86400:
        return S["gemma"]
    names = []
    try:
        r = httpx.get(f"{api}?pageSize=200", headers={"x-goog-api-key": key}, timeout=10)
        names = [m["name"].replace("models/", "") for m in r.json().get("models", []) if "gemma" in m.get("name", "") and "generateContent" in m.get("supportedGenerationMethods", [])]
    except Exception:  # noqa: BLE001
        pass

    def rank(n):
        gen, size = re.search(r"gemma-(\d+)", n), re.search(r"-(\d+)b", n)
        b = int(size.group(1)) if size else 0
        return (-(int(gen.group(1)) if gen else 0), b < 12, "a4b" not in n, b)     # the newest, big enough for Tunisian, the light mixture first
    S["gemma"], S["gemma_t"] = sorted(names, key=rank)[:3], time.time()
    return S["gemma"]


def loads(t: str):
    t = re.sub(r"<think>.*?</think>|<\|channel>.*?<channel\|>", "", t, flags=re.S)
    d = json.loads(t[t.find("{"): t.rfind("}") + 1])
    return d if isinstance(d, dict) else None


def _gemma(parts, n, wait, read=None, spare=False):
    import lipsync_agent as AG
    if time.time() < S["off"]:
        return _spare(parts, n, wait, read) if spare else None
    for m in gemma_models(AG.GEMINI_API, AG.GEMINI_KEY):
        r = web.post(f"{AG.GEMINI_API}/{m}:generateContent", headers={"x-goog-api-key": AG.GEMINI_KEY}, timeout=wait,
                       json={"contents": [{"role": "user", "parts": parts}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": n}})
        if r.status_code == 200:
            return (read or loads)("".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought")))
        if r.status_code == 429:
            S["off"] = time.time() + 60
    return _spare(parts, n, wait, read) if spare else None


def _spare(parts, n, wait, read=None):
    """9.8 the same open brain on Cloudflare's free share (cloud.py), when Google's says no; only for somebody who waits, never for lessons"""
    try:
        import cloud
        return cloud.think(parts, n, .2, read, wait)
    except RuntimeError:
        return None


def _strong(parts, n, wait):
    """The better Gemini, with a little thinking: slower by some seconds, far fewer mistakes."""
    import lipsync_agent as AG
    if not any("lite" not in m for m in gem.models(AG.GEMINI_KEY)):       # the better ones are used up: the light one is already asked beside this
        return None
    try:
        return gem.ask(parts, n + 1500, temp=.1, wait=wait, total=wait, k=AG.GEMINI_KEY)
    except RuntimeError:
        return None


# 6.13 the quick AI is waited for less when it has been right: the better one goes on in the background after a quick answer was used, and what it says is
# compared. After a dozen orders of the same sort, «right 95 times of 100» makes the wait a third of what it was. When it is wrong more often, the wait is long again.
def patient(soon: float) -> float:
    l = (S["agree"] or {}).get(str(soon)) or []
    good = sum(l) / len(l) if len(l) >= 12 else 0
    return soon * (.35 if good >= .95 else .6 if good >= .85 else 1)


def _compare(soon, jobs, same, good):
    """when both have answered, whoever was used: did the quick one say the same as the better one?"""
    two = {w: f for f, w in jobs.items() if w in ("Gemini+", "Gemini")}
    once = []

    def done(_):
        if len(two) < 2 or not all(f.done() for f in two.values()):
            return
        with lock:
            if once:
                return
            once.append(1)
        try:
            a, b = two["Gemini+"].result(), two["Gemini"].result()
            if a is not None and b is not None and good(a) and good(b):
                with lock:
                    S["agree"] = S["agree"] if S["agree"] is not None else {}
                    S["agree"][str(soon)] = (S["agree"].get(str(soon)) or [])[-39:] + [int(bool(same(a, b)))]
        except Exception:  # noqa: BLE001
            pass
    for f in two.values():
        f.add_done_callback(done)


def sure(parts, n=1800, wait=14, good=lambda d: True, same=lambda a, b: False, odd=lambda d: "", heavy=lambda d: False, soon=3.5):
    """🎯 4.4 for orders: right before quick. The better Gemini, the light one and Gemma work on it at the same time. Two that agree are
    enough (not for taking something away: heavy(d), there the better one is waited for); else the better one decides. odd(d) says what doesn't fit the order: then the better one looks once more, knowing it.
    5.4: after «soon» seconds an answer that fits is enough (not for taking something away), so nobody waits for the slowest one.
    -> (answer, who, seconds, does everything fit?)"""
    import agents_team
    t0, got, jobs = time.time(), {}, {}
    wait = max(wait, soon * 1.8)

    def run(who, f):
        t = time.time()
        try:
            d = f()
            ok = isinstance(d, dict) and bool(good(d))
        except Exception:  # noqa: BLE001
            d, ok = None, False
        _note(who, ok, time.time() - t)
        return d if ok else None
    jobs[pool.submit(run, "Gemini+", lambda: _strong(parts, n, wait))] = "Gemini+"
    jobs[pool.submit(run, "Gemini", lambda: agents_team._gemini(parts, n, fast=True, wait=wait))] = "Gemini"
    if all("text" in p for p in parts):
        jobs[pool.submit(run, "Gemma", lambda: _gemma(parts, n, wait, spare=True))] = "Gemma"
    _compare(soon, jobs, same, good)
    soon = patient(soon)
    left, pick, by = set(jobs), None, ""
    while left and time.time() - t0 < wait:
        now = time.time() - t0
        done, left = wait_for(left, timeout=max(.05, (soon if now < soon else wait) - now), return_when=FIRST_COMPLETED)
        for f in done:
            if f.result() is not None:
                got[jobs[f]] = f.result()
        fit = {w: d for w, d in got.items() if not odd(d)}
        pair = next(((a, b) for a in fit for b in fit if a < b and same(fit[a], fit[b]) and not heavy(fit[a])), None)
        if "Gemini+" in fit:
            pick, by = fit["Gemini+"], "Gemini+"
            break
        if pair:
            pick, by = fit[pair[0]], " + ".join(pair)
            break
        one = next((w for w in ("Gemini", "Gemma") if w in fit and not heavy(fit[w])), None) if time.time() - t0 >= soon - .02 else None
        if one:
            pick, by = fit[one], one
            break
    if pick is None and got:
        by = next(w for w in ("Gemini+", "Gemini", "Gemma") if w in got)
        pick, why = got[by], odd(got[by])
        if why:
            q = parts[:-1] + [{"text": parts[-1]["text"] + f"\nAnother editor answered {json.dumps(pick, ensure_ascii=False)[:1500]}\nbut that is not what was asked: {why} Read the order again, word by word, and give the right answer."}]
            again = run("Gemini+", lambda: _strong(q, n, 10)) or run("Gemini", lambda: agents_team._gemini(q, n, fast=True, wait=8))
            if again:
                pick, by = again, "Gemini+"
    if pick is None:
        d, by, sec = ask(parts, n, min(wait, 14), good) if not got else (None, "", 0)
        return d, by, round(time.time() - t0, 1), bool(d) and not odd(d)
    for w in by.split(" + "):
        S["stats"].setdefault(w, {"won": 0, "ok": 0, "asked": 0, "sec": None})["won"] += 1
    return pick, by, round(time.time() - t0, 1), not odd(pick)


def ask(parts, n=1800, wait=12, good=lambda d: True):
    """(answer, who, seconds); (None, "", s) when nobody answers. good(d): is it a usable answer?"""
    import agents_team
    t0, jobs = time.time(), {}

    def run(who, f):
        t = time.time()
        try:
            d = f()
            ok = isinstance(d, dict) and bool(good(d))
        except Exception:  # noqa: BLE001
            d, ok = None, False
        _note(who, ok, time.time() - t)
        return d if ok else None
    jobs[pool.submit(run, "Gemini", lambda: agents_team._gemini(parts, n, fast=True, wait=wait))] = "Gemini"
    if all("text" in p for p in parts):                                     # it reads; the sound is for Gemini
        jobs[pool.submit(run, "Gemma", lambda: _gemma(parts, n, wait, spare=True))] = "Gemma"
    left = set(jobs)
    while left and time.time() - t0 < wait * 2:
        done, left = wait_for(left, timeout=wait * 2, return_when=FIRST_COMPLETED)
        for f in done:
            if f.result() is not None:
                S["stats"][jobs[f]]["won"] += 1
                return f.result(), jobs[f], round(time.time() - t0, 1)
    import open_agent as OA
    if all("text" in p for p in parts):
        if OA.ready():
            d = OA.ask("You answer only JSON.", parts[-1]["text"][-6500:], max_tokens=300)
            if isinstance(d, dict) and good(d):
                _note("Qwen", True, time.time() - t0)
                return d, "Qwen", round(time.time() - t0, 1)
        else:
            threading.Thread(target=OA.ensure, daemon=True).start()         # ready for next time
    return None, "", round(time.time() - t0, 1)
