"""📈 3.9 the coach: every video tries to come out with a better score than the one before.

The fast engine (nl_fast.py) has four settings. After each video the agent measures its score (the mouth against the
voice, and the look of the mouth). The coach keeps the settings that gave the best score so far, and for every new
video it tries ONE of them a small step away:
  - the score went up (clearly, more than a little noise): the new step stays, and the next video must beat it;
  - it didn't: the setting goes back, and next time that setting is tried the other way.
So the engine climbs, one small step a video, and never stays on a step that made it worse.

It learns per face when the face is in the database (each person's mouth is different), and for everyone else together.
Every step it keeps or takes back goes into the changelog in Tunisian Arabic (the report, /brain, the stages page).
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


def plan(db, scope, jid, skip=()):
    """The settings for this video: the best ones, with one of them a step away when there is a score to beat.
    Returns {"knobs": {...}, "trial": {key, before, after} or None}."""
    with _lock:
        allv = _load(db)
        s = _scope(allv, scope)
        knobs = dict(s["best"])
        trial = None
        if s["base"] is not None:
            keys = [k for k in ORDER if k not in skip]
            for i in range(len(keys)):
                k = keys[(s["turn"] + i) % len(keys)]
                step = KNOBS[k][3]
                d = s["dirs"].get(k, 1)
                after = _val(k, knobs[k] + d * step)
                if after == knobs[k]:                    # at the limit: the other way
                    d = -d
                    s["dirs"][k] = d
                    after = _val(k, knobs[k] + d * step)
                if after != knobs[k]:
                    trial = {"key": k, "before": knobs[k], "after": after, "jid": jid, "t": round(time.time())}
                    knobs[k] = after
                    break
        s["trial"] = trial
        _save(db, allv)
    return {"knobs": knobs, "trial": trial}


def _label(tr):
    up = tr["after"] > tr["before"]
    return SAY[tr["key"]][0 if up else 1]


def result(db, scope, jid, score, used=True):
    """After the video: was it better than the score to beat? Keeps or takes back the step.
    Returns {"score", "prev", "top", "line", "kept"} (line in Tunisian Arabic)."""
    score = round(float(score), 2)
    with _lock:
        allv = _load(db)
        s = _scope(allv, scope)
        tr = s.get("trial")
        if tr and tr.get("jid") != jid:
            tr = None
        prev, top = s["base"], s["top"]
        kept = None
        if not used:                                     # the fast engine didn't run (too long a voice): nothing to judge
            tr = None
        if prev is None:
            s["base"] = score
            line = f"📈 أوّل سكور: {score:.2f}/10. الفيديو الجاي يحاول يفوتو."
        elif tr is None:
            s["base"] = round(0.7 * prev + 0.3 * score, 2)
            line = (f"📈 السكور {score:.2f}/10 (قبل {prev:.2f})" + (" ↑" if score > prev + NOISE else ""))
        elif score > prev + NOISE:
            s["best"][tr["key"]] = tr["after"]
            s["base"] = round(0.5 * prev + 0.5 * score, 2)
            kept = True
            line = f"📈 السكور طلع من {prev:.2f} لـ {score:.2f}: خلّيت «{_label(tr)}»، والفيديو الجاي يحاول يفوتو"
        else:
            s["dirs"][tr["key"]] = -s["dirs"].get(tr["key"], 1)
            s["base"] = round(0.8 * prev + 0.2 * score, 2)
            kept = False
            how = "طلع شوية برك، موش بالقدر اللي نتأكّد بيه" if score > prev else "ما طلعش"
            line = (f"↩️ السكور {how} ({score:.2f} وقبل {prev:.2f}): رجّعت «{_label(tr)}» كيف كان، "
                    "والمرّة الجاية نجرّب حاجة أخرى")
        if tr is not None:
            s["turn"] = int(s["turn"]) + 1
        if top is None or score > top:
            s["top"] = score
        s["trial"] = None
        s["hist"] = (s["hist"] + [{"t": round(time.time()), "score": score, "trial": tr and tr["key"], "kept": kept}])[-60:]
        _save(db, allv)
    try:
        import self_tune
        self_tune.write(db, {"kind": "coach", "scope": scope or "all", "text": line,
                             **({"key": tr["key"], "before": tr["before"], "after": tr["after"]} if tr else {})})
    except Exception:  # noqa: BLE001
        pass
    return {"score": score, "prev": prev, "top": s["top"], "line": line, "kept": kept}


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
