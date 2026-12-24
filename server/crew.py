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

web = httpx.Client(timeout=30, limits=httpx.Limits(max_keepalive_connections=8, keepalive_expiry=50), transport=httpx.HTTPTransport(retries=1))       # 5.4: one open line to Google instead of a new one for each question
pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="crew")
S = {"gemma": None, "gemma_t": 0.0, "off": 0.0, "stats": {}}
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


def _gemma(parts, n, wait):
    import lipsync_agent as AG
    if time.time() < S["off"]:
        return None
    for m in gemma_models(AG.GEMINI_API, AG.GEMINI_KEY):
        r = web.post(f"{AG.GEMINI_API}/{m}:generateContent", headers={"x-goog-api-key": AG.GEMINI_KEY}, timeout=wait,
                       json={"contents": [{"role": "user", "parts": parts}], "generationConfig": {"temperature": 0.2, "maxOutputTokens": n}})
        if r.status_code == 200:
            return loads("".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought")))
        if r.status_code == 429:
            S["off"] = time.time() + 60
    return None


def _strong(parts, n, wait):
    """The better Gemini, with a little thinking: slower by some seconds, far fewer mistakes."""
    import lipsync_agent as AG
    tries = ([S["strong"]] if S.get("strong") else []) + [(m, t) for m in ("gemini-flash-latest", "gemini-2.5-flash") for t in ({"thinkingLevel": "low"}, {"thinkingBudget": 1024})
                                                         if (m, t) != S.get("strong")]
    end = time.time() + wait
    for m, t in tries:
        left = end - time.time()
        if left < 2 or time.time() < S.get("strong_off", 0):
            return None
        r = web.post(f"{AG.GEMINI_API}/{m}:generateContent", headers={"x-goog-api-key": AG.GEMINI_KEY}, timeout=left,
                       json={"contents": [{"role": "user", "parts": parts}], "generationConfig": {"temperature": 0.1, "maxOutputTokens": n + 1500, "responseMimeType": "application/json", "thinkingConfig": t}})
        if r.status_code == 200:
            S["strong"] = (m, t)
            return loads("".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought")))
        if r.status_code == 429 and m == "gemini-2.5-flash":
            S["strong_off"] = time.time() + 60
    return None


def sure(parts, n=1800, wait=14, good=lambda d: True, same=lambda a, b: False, odd=lambda d: "", heavy=lambda d: False, soon=3.5):
    """🎯 4.4 for orders: right before quick. The better Gemini, the light one and Gemma work on it at the same time. Two that agree are
    enough (not for taking something away: heavy(d), there the better one is waited for); else the better one decides. odd(d) says what doesn't fit the order: then the better one looks once more, knowing it.
    5.4: after «soon» seconds an answer that fits is enough (not for taking something away), so nobody waits for the slowest one.
    -> (answer, who, seconds, does everything fit?)"""
    import agents_team
    t0, got, jobs = time.time(), {}, {}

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
        jobs[pool.submit(run, "Gemma", lambda: _gemma(parts, n, wait))] = "Gemma"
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
        d, by, sec = ask(parts, n, wait, good) if not got else (None, "", 0)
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
        jobs[pool.submit(run, "Gemma", lambda: _gemma(parts, n, wait))] = "Gemma"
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
