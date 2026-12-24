"""📈 3.9 the coach: the best settings known for each face, and the scores of its videos over time.

The fast engine (nl_fast.py) has four settings. Every video is made with the best ones known for that face (5.9: never with a try:
the tries are made at rest, on the same video twice, by mouth_school.py, which keeps here only what scored better). After each video
the agent measures its score (the mouth against the voice, and the look of the mouth) and the coach says how it compares.

It learns per face when the face is in the database (each person's mouth is different), and for everyone else together.
"""
import json
import os
import threading
import time

#           env of nl_fast   start  limits        step
KNOBS = {"gain": ("GAIN", 1.35, (1.0, 1.9), 0.1),          # how much the mouth opens
         "steady": ("NL_STEADY", 0.2, (0.0, 0.4), 0.05),   # how much of the last frame each frame keeps (calm vs lively)
         "fix": ("NL_BANK_FIX", 0.5, (0.0, 0.8), 0.1),     # how much the drawn mouths are sharpened (teeth, lip lines)
         "bank": ("NL_BANK_K", 24, (16, 36), 4)}           # how many mouth shapes are drawn
ORDER = ("gain", "fix", "steady", "bank")
NOISE = 0.1          # a score has to go up by more than this to count as better
SAY = {"gain": ("الفم يحلّ أكثر", "الفم أهدى"), "steady": ("الحركة أنعم", "الحركة أخفّ"),
       "fix": ("الشفايف والسنين أوضح", "الشفايف أنعم"), "bank": ("أشكال فم أكثر", "أشكال فم أقل")}
_lock = threading.RLock()


def _file(db):
    return os.path.join(db.folder, "global", "coach.json")


def _load(db):
    try:
        with open(_file(db)) as f:
            v = json.load(f)
            return v if isinstance(v, dict) else {}
    except (FileNotFoundError, ValueError):
        return {}


def _save(db, allv):
    os.makedirs(os.path.dirname(_file(db)), exist_ok=True)
    tmp = _file(db) + ".part"
    with open(tmp, "w") as f:
        json.dump(allv, f, ensure_ascii=False)
    os.replace(tmp, _file(db))


def _scope(allv, scope):
    s = allv.setdefault(scope or "all", {})
    s.setdefault("best", {k: v[1] for k, v in KNOBS.items()})
    for k, v in KNOBS.items():
        s["best"].setdefault(k, v[1])
    s.setdefault("base", None)            # the score to beat
    s.setdefault("top", None)             # the best score ever
    s.setdefault("turn", 0)
    s.setdefault("dirs", {k: 1 for k in KNOBS})
    s.setdefault("hist", [])
    return s


def _val(k, v):
    lo, hi = KNOBS[k][2]
    v = max(lo, min(hi, v))
    return int(round(v)) if k == "bank" else round(v, 2)


def env(knobs):
    return {KNOBS[k][0]: str(v) for k, v in knobs.items() if k in KNOBS}


def best(db, scope):
    with _lock:
        return dict(_scope(_load(db), scope)["best"])


def settle(db, scope, key, value):
    """A lesson at rest (mouth_school.py) proved this setting better for this face: the next videos are made with it."""
    with _lock:
        allv = _load(db)
        _scope(allv, scope)["best"][key] = _val(key, value)
        _save(db, allv)


def plan(db, scope, jid, skip=()):
    """The settings for this video: the best ones known."""
    return {"knobs": best(db, scope), "trial": None}


def result(db, scope, jid, score, used=True):
    """After the video: its score next to the ones before (the mean of the last three).
    Returns {"score", "prev", "top", "line", "kept"} (line in Tunisian Arabic)."""
    score = round(float(score), 2)
    with _lock:
        allv = _load(db)
        s = _scope(allv, scope)
        last = [h["score"] for h in s["hist"][-3:]]
        prev, top = (round(sum(last) / len(last), 2) if last else None), s["top"]
        s["hist"] = (s["hist"] + [{"t": round(time.time()), "score": score}])[-60:]
        s["top"] = score if top is None else max(top, score)
        s["base"], s["trial"] = prev, None
        _save(db, allv)
        line = (f"📈 أوّل سكور: {score:.2f}/10" if prev is None else
                f"📈 السكور {score:.2f}/10 (المعدّل قبل {prev:.2f}){' ↑' if score > prev + NOISE else ''}")
    return {"score": score, "prev": prev, "top": s["top"], "line": line, "kept": None}


def summary(db, scope=None):
    """Scores over time, for the report: [{scope, n, first, last, top, base}]."""
    out = []
    for name, s in _load(db).items():
        if scope and name != scope:
            continue
        h = s.get("hist") or []
        if h:
            out.append({"scope": name, "n": len(h), "first": h[0]["score"], "last": h[-1]["score"], "top": s.get("top"),
                        "base": s.get("base"), "kept": sum(1 for x in h if x.get("kept"))})
    return out
