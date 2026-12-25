"""🧠 The hands learn by themselves, and Gemini is the teacher.

Each round: the engine draws the same words twice, the best it knows (kept) against a new try. Gemini watches both
with the sound, says which one looks more like a real person, and what to change: the settings (KNOBS) and gestures
it draws itself, as numbers. Only a try that wins is kept, so the memory never gets worse on what it was judged on.
It also learns from a real video of a person talking: the joints' angles only, no picture is kept.

Memory is one small JSON file. What Gemini sends is data: it is checked and clamped here, never run as code.
"""
import base64
import json
import os
import random
import re
import tempfile
import time
import urllib.error
import urllib.request

import cv2
import numpy as np

import engine as E

API = os.environ.get("GEMINI_API", "https://generativelanguage.googleapis.com/v1beta/models")
MODELS = ["gemini-flash-latest", "gemini-flash-lite-latest"]
ASK = None                                    # the server puts its own way of asking here (server/gem.py: it knows which model answers today)
MOST = 28                                     # gestures kept


# ------------------------------------------------------------------ memory
def fresh():
    return {"v": 1, "knobs": dict(E.START), "gestures": json.loads(json.dumps(E.GESTURES)), "taste": {}, "best": None, "rounds": 0, "log": []}


def load(path):
    m = fresh()
    try:
        with open(path, encoding="utf-8") as f: d = json.load(f)
        if not isinstance(d, dict): raise ValueError("not a memory")
    except FileNotFoundError: return m
    except ValueError:
        os.replace(path, f"{path}.broken-{int(time.time())}"); return m      # kept aside, never overwritten
    m["knobs"].update(clean_knobs(d.get("knobs"))); m["gestures"].update(clean_gestures(d.get("gestures")))
    m["taste"] = {k: float(np.clip(v, 0.05, 4)) for k, v in (d["taste"].items() if isinstance(d.get("taste"), dict) else ()) if k in m["gestures"] and isinstance(v, (int, float))}
    for k, t in (("best", (int, float)), ("rounds", int), ("log", list)): m[k] = d[k] if isinstance(d.get(k), t) else m[k]
    return m


def save(m, path):
    m["log"] = m["log"][-200:]
    with open(path + ".part", "w", encoding="utf-8") as f: json.dump(m, f, ensure_ascii=False, indent=1)
    os.replace(path + ".part", path)


def _num(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v)


def clean_knobs(d):
    return {k: float(np.clip(v, E.KNOBS[k][1], E.KNOBS[k][2])) for k, v in (d or {}).items() if k in E.KNOBS and _num(v)} if isinstance(d, dict) else {}


LIM = {"sh": (-15, 60), "el": (-70, 100), "wr": (-30, 30), "head": (-7, 7), "nod": (-5, 5), "body": (-3, 3)}


def clean_gestures(d):
    out = {}
    for name, g in (d or {}).items() if isinstance(d, dict) else ():
        try:
            if not re.fullmatch(r"[a-z][a-z0-9_]{1,23}", name): continue
            ks = [[float(np.clip(t, 0, 1)), {c: round(float(np.clip(v, *LIM[c])), 1) for c, v in a.items() if c in LIM and _num(v)}] for t, a in g["keys"][:10]]
            ks.sort(key=lambda k: k[0]); ks[0], ks[-1] = [0.0, {}], [1.0, {}]              # starts and ends at rest
            if len(ks) < 3 or any(b[0] - a[0] < 0.04 for a, b in zip(ks, ks[1:])) or not any(k[1] for k in ks): continue
            out[name] = {"secs": round(float(np.clip(g["secs"], 0.5, 3.5)), 2), "stroke": round(float(np.clip(g["stroke"], 0.1, 0.9)), 2), "keys": ks}
            if isinstance(g.get("from"), str): out[name]["from"] = g["from"][:20]
        except (KeyError, TypeError, ValueError, IndexError): continue
    return out


def clean_score(ev, gestures, dur):
    out = []
    for e in ev if isinstance(ev, list) else []:
        if isinstance(e, dict) and e.get("g") in gestures and _num(e.get("t")) and 0 <= e["t"] <= dur:
            out.append({"t": round(float(e["t"]), 2), "g": e["g"], "hand": e.get("hand") if e.get("hand") in ("L", "R", "both") else "both",
                        "size": round(float(np.clip(e.get("size") if _num(e.get("size")) else 1, 0.4, 1.5)), 2)})
    out.sort(key=lambda e: e["t"]); keep = []
    for e in out:
        if not keep or e["t"] - keep[-1]["t"] >= 0.55: keep.append(e)
    return keep


class NoArms(ValueError):
    """This photo can't teach the hands: its arms are crossed, hidden or stuck to the body."""


# ------------------------------------------------------------------ Gemini
class Gemini:
    def __init__(self, key, light=False):
        self.key, self.good, self.light = key, None, light          # light: the lessons leave the better model's share to the person's own videos

    def ask(self, parts, temperature=0.4):
        if ASK: return ASK(self.key, parts, temperature, self.light)
        body = json.dumps({"contents": [{"role": "user", "parts": parts}],
                           "generationConfig": {"responseMimeType": "application/json", "temperature": temperature}}).encode()
        err, gone = "no answer", set()
        for wait in (0, 8, 25):
            time.sleep(wait)
            for m in sorted((m for m in MODELS if m not in gone), key=lambda m: m != self.good):
                rq = urllib.request.Request(f"{API}/{m}:generateContent", body, {"content-type": "application/json", "x-goog-api-key": self.key})
                try:
                    with urllib.request.urlopen(rq, timeout=180) as r: d = json.load(r)
                    t = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"] if not p.get("thought"))
                    v = json.loads(re.sub(r"^```(?:json)?|```$", "", t.strip()))
                    if isinstance(v, dict): self.good = m; return v
                    err = "not an object"
                except urllib.error.HTTPError as e:
                    err, said = f"HTTP {e.code}", e.read().decode("utf-8", "ignore")
                    if e.code in (400, 401, 403): raise RuntimeError("Gemini ما قبلش الطلب أو المفتاح: " + said[:200].replace(self.key, "***"))
                    if e.code == 404 or "PerDay" in said: gone.add(m)            # no such model, or its share of the day is used up
                except (KeyError, IndexError, ValueError, OSError) as e: err = type(e).__name__
            if len(gone) == len(MODELS): break
        raise RuntimeError("Gemini ما جاوبش: " + err)


def media(path, mime, fps=None):
    with open(path, "rb") as f: p = {"inlineData": {"mimeType": mime, "data": base64.b64encode(f.read()).decode()}}
    if fps: p["videoMetadata"] = {"fps": fps}             # Gemini looks at one picture a second unless told otherwise
    return p


HOW = ("Movements are drawn by code. A gesture is written for ONE arm: {\"secs\": 0.5-3.5, \"stroke\": 0-1, \"keys\": [[when 0-1, {channel: degrees}], ...]}. "
       "Channels, degrees from the photo's own pose: sh (shoulder, + lifts the arm away from the body, -15..60), el (elbow, + swings the forearm outward and up, "
       "- across the belly, -70..100), wr (wrist, -30..30), and optionally head -7..7, nod -5..5 (+ down), body -3..3. First and last key are {} (rest). 3 to 10 keys. "
       "\"stroke\" is when the accent lands on the stressed syllable. Real gestures have a preparation, a quick stroke, a hold, a slower return. "
       "It is a flat photo: big angles look fake; el 15-55 with sh 3-15 looks best.")


def knobs_text(k): return "\n".join(f"- {n} = {k[n]:.2f} (from {lo} to {hi}): {w}" for n, (_, lo, hi, w) in E.KNOBS.items())


def plan(gem, photo_jpg, sound_wav, mem, snd):
    """Gemini hears the words and writes the choreography for them."""
    beats = ", ".join(f"{t:.2f}" for t, _ in snd["beats"])
    q = ("You are a film director who knows how people move their hands when they talk. Look at the photo and listen to the whole voice (any language). "
         "Write which gesture goes with which word, by the meaning and the tone: strong words get a gesture, quiet parts stay calm, pauses have still hands, never the same twice in a row.\n"
         f"Voice length {snd['dur']:.1f} s. Stressed syllables measured at (s): {beats}\nPut each t on one of them.\nGestures: {', '.join(sorted(mem['gestures']))}\n{HOW}\n"
         'Answer JSON: {"events": [{"t": seconds, "g": gesture name, "hand": "L"|"R"|"both", "size": 0.4-1.5}], '
         '"new": {"name_in_latin": gesture}  (0 to 2 new gestures only if these words need one)}')
    r = gem.ask([media(photo_jpg, "image/jpeg"), media(sound_wav, "audio/wav"), {"text": q}])
    new = {k: v for k, v in list(clean_gestures(r.get("new")).items())[:2] if k not in mem["gestures"]}
    for g in new.values(): g["from"] = "gemini"
    return clean_score(r.get("events"), {**mem["gestures"], **new}, snd["dur"]), new


def judge(gem, a, b, facts, cand, tried):
    """Which video is better? The order is random, so the place can't decide."""
    flip = random.random() < 0.5; x, y = (b, a) if flip else (a, b)
    q = ("Two versions of the same talking person; only the movement of arms, hands, head and body differs. Watch both WITH the sound. The mouth is not moving on purpose: ignore it. "
         "Judge like a strict animation supervisor: do the hands follow the stress and rhythm of the voice, does the body move like a living person (weight, follow-through, rest), "
         "are there jumps, floating, repeated or robotic moves, or cut-out edges?\n"
         f"Settings of the NEW try:\n{knobs_text(cand['knobs'])}\nMeasured on it: {json.dumps(facts)}\nIts gestures:\n"
         + json.dumps({k: cand["gestures"][k] for k in {e["g"] for e in cand["score"]}}) + f"\nIts events: {json.dumps(cand['score'])}\n{HOW}\nAlready tried and lost: {json.dumps(tried[-6:])}\n"
         'Answer JSON: {"first": {"rhythm": 0-10, "natural": 0-10, "clean": 0-10}, "second": {the same}, "better": "first"|"second"|"same", '
         '"why": "one short sentence in Tunisian Arabic (Arabic letters)", "next": {"knobs": {1 to 3 settings with their new value}, "gestures": {0 to 2 gestures, new or redrawn under a new latin name}, '
         '"events": [optional: a better list of events]}}. "next" is what to try to beat the better one.')
    r = gem.ask([{"text": "FIRST:"}, media(x, "video/mp4", 8), {"text": "SECOND:"}, media(y, "video/mp4", 8), {"text": q}])
    def mark(d):
        v = [float(np.clip(d[k], 0, 10)) for k in ("rhythm", "natural", "clean") if isinstance(d, dict) and _num(d.get(k))]
        return round(sum(v) / len(v), 2) if len(v) == 3 else None
    f, s = mark(r.get("first")), mark(r.get("second")); old, new = (s, f) if flip else (f, s)
    win = r.get("better") == ("first" if flip else "second")
    return {"old": old, "new": new, "win": bool(win and old is not None and new is not None and new >= old), "why": str(r.get("why", ""))[:300], "next": r.get("next") if isinstance(r.get("next"), dict) else {}}


# ------------------------------------------------------------------ measuring, without any AI
def measure(c, score, snd):
    bt = np.array([t for t, _ in snd["beats"]] or [-9.0]); sp = np.zeros(snd["n"])
    for k in ("shL", "elL", "wrL", "shR", "elR", "wrR"): sp += np.abs(np.gradient(c[k])) * E.FPS
    on = float(np.mean([np.min(np.abs(bt - e["t"])) < 0.12 for e in score])) if score else 0.0
    still = float(np.mean(sp[~snd["talk"]])) if (~snd["talk"]).any() else 0.0
    return {"gestures": len(score), "on_the_beat": round(on, 2), "fastest_deg_per_s": round(float(sp.max())), "moving_share": round(float((sp > 25).mean()), 2), "speed_in_pauses": round(still)}


def sane(f): return f["gestures"] > 0 and f["on_the_beat"] >= 0.5 and f["fastest_deg_per_s"] < 1100


# ------------------------------------------------------------------ learning from a real person
def watch(video, most=60, say=print):
    """A video of someone talking -> gestures as numbers (joint angles against time)."""
    import mediapipe  # noqa: F401
    cap = cv2.VideoCapture(str(video)); fps = cap.get(cv2.CAP_PROP_FPS) or 25; step = max(1, round(fps / 25)); lm = E.landmarker(video=True)
    rows, i = [], 0
    while i / fps < most:
        ok, im = cap.read()
        if not ok: break
        if i % step == 0:
            h = 640 / max(im.shape[:2]); im = cv2.resize(im, None, fx=min(1, h), fy=min(1, h)); r = lm.detect_for_video(E.mp_image(im), int(i / fps * 1000)); row = [np.nan] * 6
            if r.pose_landmarks:
                P = r.pose_landmarks[0]; H, W = im.shape[:2]; p = lambda j: np.array([P[j].x * W, P[j].y * H]); mid = (P[11].x + P[12].x) / 2 * W
                for S, El, Wr, I in ((11, 13, 15, 19), (12, 14, 16, 20)):
                    if min(P[S].visibility, P[El].visibility, P[Wr].visibility) < 0.5: continue
                    k = 0 if p(S)[0] < mid else 3; sg = -1 if k == 0 else 1
                    ang = [np.degrees(np.arctan2(sg * d[0], d[1])) for d in (p(El) - p(S), p(Wr) - p(El), p(I) - p(Wr))]
                    row[k:k + 3] = [ang[0], (ang[1] - ang[0] + 180) % 360 - 180, (ang[2] - ang[1] + 180) % 360 - 180]
            rows.append(row)
        i += 1
    cap.release(); lm.close()
    if len(rows) < 25: return {}, None
    A, f = np.array(rows, float), fps / step; snd = None
    try: snd = E.hear(E.load_sound(video, most))
    except Exception: pass                                              # noqa: BLE001  a silent video still teaches the shapes
    found, times = {}, []
    for side in (0, 3):
        a = A[:, side:side + 3]; bad = np.isnan(a[:, 0])
        if bad.mean() > 0.4: continue
        x = np.arange(len(a)); a = np.stack([np.interp(x, x[~bad], np.unwrap(a[~bad, j], period=360)) for j in range(3)], 1)
        a = cv2.GaussianBlur(a, (1, 0x7 | 1), 1.4); rest = np.array([np.percentile(a[:, 0], 20), np.median(a[:, 1]), np.median(a[:, 2])])
        d = a - rest; sp = np.abs(np.gradient(d[:, 0])) + np.abs(np.gradient(d[:, 1])); far = np.abs(d[:, 0]) + np.abs(d[:, 1])
        on = far > 9; on = cv2.morphologyEx(on.astype(np.uint8)[:, None], cv2.MORPH_CLOSE, np.ones((5, 1)))[:, 0]
        ed = np.flatnonzero(np.diff(np.r_[0, on, 0])); gap_bad = np.convolve(bad, np.ones(5), "same")
        for s, e in zip(ed[::2], ed[1::2]):
            s, e = max(0, s - 2), min(len(d), e + 2); secs = (e - s) / f
            if not 0.5 <= secs <= 3.5 or gap_bad[s:e].any(): continue
            seg = d[s:e]; top = int(np.argmax(np.where(np.arange(e - s) < 0.8 * (e - s), far[s:e], 0))); st = top / (e - s)
            if snd and snd["beats"]:                                    # the accent is where the voice has its own
                bt = min((abs(t * f - s - top), t * f - s) for t, _ in snd["beats"]); st = bt[1] / (e - s) if bt[0] < 0.25 * f else st
            ks = [[float(u), dict(zip(("sh", "el", "wr"), map(float, seg[int(u * (e - s - 1))] * (1, 1, 0.6))))] for u in np.linspace(0, 1, 8)]
            g = clean_gestures({"seen": {"secs": secs, "stroke": st, "keys": ks}}).get("seen")
            if not g: continue
            v = np.array([[k[1].get(c, 0) for c in ("sh", "el")] for k in g["keys"]])
            if any(np.abs(v - w).mean() < 6 for _, w in found.values()): continue       # one of each kind
            found[f"seen_{int(time.time()) % 100000}_{len(found)}"] = ({**g, "from": "video"}, v); times.append(s / f)
    best = dict(sorted(found.items(), key=lambda kv: -np.abs(kv[1][1]).max())[:8]); times.sort()
    gap = float(np.clip(np.median(np.diff(times)), 0.7, 3.5)) if len(times) > 3 else None
    say(f"👀 لقينا {len(found)} حركات في الفيديو، حفظنا {len(best)}")
    return {k: g for k, (g, _) in best.items()}, gap


def add_gestures(mem, new, weight=1.2):
    for k, g in new.items(): mem["gestures"][k] = g; mem["taste"][k] = weight
    extra = [k for k in mem["gestures"] if k not in E.GESTURES]
    for k in sorted(extra, key=lambda k: mem["taste"].get(k, 1))[:max(0, len(mem["gestures"]) - MOST)]: mem["gestures"].pop(k); mem["taste"].pop(k, None)


# ------------------------------------------------------------------ one round after the other
def step_alone(knobs, r):
    """Without Gemini's idea: one setting, one step."""
    k = r.choice(sorted(E.KNOBS)); _, lo, hi, _ = E.KNOBS[k]; return {**knobs, k: float(np.clip(knobs[k] + r.choice((-1, 1)) * 0.15 * (hi - lo), lo, hi))}


def lessons(photo, sound, path, key, rounds=4, secs=10, say=print, gem=None):
    """Learns on one photo and one voice, writes the memory after every round, returns the memory."""
    mem = load(path); gem = gem or Gemini(key, light=True); r = random.Random(); tmp = tempfile.mkdtemp(prefix="motion-")
    wav = os.path.join(tmp, "v.wav"); E.run("ffmpeg", "-v", "error", "-y", *E.SAFE, "-i", sound, "-t", secs, "-ac", 1, "-ar", E.RATE, wav)
    snd = E.hear(E.load_sound(wav)); pup = E.Puppet(photo, height=576)
    if not snd["beats"]: raise ValueError("ما سمعتش كلام في الصوت")
    if not pup.arms: raise NoArms("اليدين ما يبانوش مليح في التصويرة. اختار تصويرة اليدين فيها هابطين وباينين.")
    jpg = os.path.join(tmp, "p.jpg"); cv2.imwrite(jpg, pup.im)
    say("👂 Gemini يسمع ويكتب الحركات على الكلام..."); score, new = plan(gem, jpg, wav, mem, snd)
    if not score: score, new = E.compose(snd, mem["knobs"], mem["gestures"], mem["taste"]), {}
    def draw(v, name):
        c = pup.fit(E.curves(v["score"], snd, v["knobs"], v["gestures"])); f = measure(c, v["score"], snd); return E.render(pup, c, wav, os.path.join(tmp, name), height=480), f
    now = {"knobs": dict(mem["knobs"]), "gestures": {**mem["gestures"], **new}, "score": score}; vid, facts = draw(now, "now.mp4"); idea, tried, wins = {}, [], 0
    for n in range(1, rounds + 1):
        kn = clean_knobs(idea.get("knobs")); gs = {k: {**g, "from": "gemini"} for k, g in list(clean_gestures(idea.get("gestures")).items())[:2] if k not in now["gestures"]}
        cand = {"knobs": {**now["knobs"], **kn} if kn else step_alone(now["knobs"], r), "gestures": {**now["gestures"], **gs}}
        cand["score"] = clean_score(idea.get("events"), cand["gestures"], snd["dur"]) or [dict(e) for e in now["score"]]
        if gs and not any(e["g"] in gs for e in cand["score"]):         # a gesture nobody plays can't be judged
            for e, g in zip(cand["score"][1::2], list(gs) * 9): e["g"] = g
        change = {k: round(v, 2) for k, v in cand["knobs"].items() if abs(v - now["knobs"][k]) > 1e-3}; v2, f2 = draw(cand, f"try{n}.mp4")
        if not sane(f2): say(f"🔁 {n}: ما عجبتش القيّاس، ما بعثناهاش لـ Gemini"); tried.append({"knobs": change, "bad": f2}); idea = {}; continue
        say(f"👀 {n}/{rounds}: Gemini يتفرّج ويقارن..."); j = judge(gem, vid, v2, f2, cand, tried); used = {e["g"] for e in cand["score"]}
        mem["rounds"] += 1; mem["log"].append({"at": int(time.time()), "change": change, "new": sorted(gs), "old": j["old"], "try": j["new"], "kept": j["win"], "why": j["why"]})
        if j["win"]:
            wins += 1; now, vid = cand, v2; mem["knobs"] = dict(cand["knobs"]); mem["best"] = j["new"]; add_gestures(mem, {k: g for k, g in cand["gestures"].items() if k in used and k not in mem["gestures"]})
            for g in used & set(mem["gestures"]): mem["taste"][g] = min(4, mem["taste"].get(g, 1) * 1.1)
        else:
            tried.append({"knobs": change, "gestures": sorted(gs)})
            for g in set(gs): now["gestures"].pop(g, None)
        say(("✅ خير من قبل، حفظناها" if j["win"] else "↩️ موش خير، رجعنا للقديم") + f" ({j['old']} ← {j['new']}) {j['why']}"); idea = j["next"]; save(mem, path)
    save(mem, path); say(f"🎓 كمل الدرس: {wins} تحسينات من {rounds}. الذاكرة فيها {len(mem['gestures'])} حركات.")
    mem["last_score"] = now["score"]; mem["last_video"] = vid; mem["last_gestures"] = now["gestures"]; return mem


def perform(photo, sound, path, out, key="", secs=30, height=832, say=print, gem=None, seed=None, watch=None):
    """The finished video, with everything learned so far."""
    mem = load(path); wav = out + ".wav"; E.run("ffmpeg", "-v", "error", "-y", *E.SAFE, "-i", sound, "-t", secs, "-ac", 1, "-ar", 48000, wav)
    snd = E.hear(E.load_sound(wav)); pup = E.Puppet(photo, height=height); g, score = mem["gestures"], []
    if not pup.arms: say(E.why_still(pup))
    if (key or gem) and snd["beats"]:
        jpg = out + ".jpg"; cv2.imwrite(jpg, pup.im); small = out + ".s.wav"; E.run("ffmpeg", "-v", "error", "-y", "-i", wav, "-ar", E.RATE, small)
        try: score, new = plan(gem or Gemini(key), jpg, small, mem, snd); g = {**g, **new}
        except RuntimeError as e: say("⚠️ " + str(e)[:120] + " (نكمّلو باللي تعلّمناه)")
        finally: os.remove(jpg); os.remove(small)
    score = score or E.compose(snd, mem["knobs"], g, mem["taste"], seed=seed or 0); say(f"✍️ {len(score)} حركات على {snd['dur']:.0f} ثانية، نرسمو...")
    c = E.curves(score, snd, mem["knobs"], g)
    if pup.arms and not E.whole(pup, pup.fit(c), gem or (Gemini(key) if key else None), say): pup.glue()
    try: E.render(pup, c, wav, out, watch=watch)
    finally: os.remove(wav)
    return out
