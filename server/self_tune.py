"""The agent tunes its own code engine, face by face, and writes down every change it makes (2.21).

What it may change (only settings, never code), per face, inside safe limits:
  gain   how much the mouth opens            0.9 .. 2.0   (start 1.35)
  sharp  how clear lips and teeth are        0.5 .. 1.6   (start 1.0)
  sync   frames the mouth comes later (+) or earlier (-)   -3 .. 3   (one frame = 40 ms)

Where a change comes from:
  the owner's words on a fix ("ما يتحرّكش", "مفتوح برشا", "مضبّب", "يتأخّر" ...): done at once, his word is the judge;
  a lesson at rest (5.9, mouth_school.py): the same few seconds drawn twice, and only what scored better is kept here. The team's
  ideas and a mouth that was late in two videos running go that way too: nobody changes a face without a measure any more.
  The owner's rating judges what his words changed: a good one keeps it, a bad one takes it back, and so does a drop in the
  measured score over the next videos.

Every change goes into global/changelog.json in the agent's database (pushed to Hugging Face with it), written in
Tunisian Arabic, so the owner sees it in the nightly report, in /brain and on the stages page.
"""
import json
import os
import time

DEFAULT = {"gain": 1.35, "sharp": 1.0, "sync": 0}
LIMITS = {"gain": (0.9, 2.0), "sharp": (0.5, 1.6), "sync": (-3, 3)}
STEP = {"gain": 0.1, "sharp": 0.15, "sync": 1}
KEEP = 400                      # changelog entries kept
SAY = {"gain": ("الفم يحلّ أكثر", "الفم أهدى"), "sharp": ("الشفايف أوضح", "الشفايف أنعم"), "sync": ("الفم أبطأ شويّة", "الفم أبكر شويّة")}

BIGGER = ("ما يتحرك", "مايتحرك", "جامد", "ميت", "صغير", "ما يحلش", "مايحلش", "يحل شوية", "يحل شويا", "bouge pas",
          "حلّو اكثر", "حلو اكثر", "كبر الفم", "كبّر الفم")
SMALLER = ("مفتوح برشا", "يحل برشا", "كبير برشا", "trop ouvert", "يحل ياسر", "مفتوح ياسر", "اهدى", "هدّي", "هدي الفم")
BLUR = ("مضبب", "مضبّب", "flou", "موش واضح", "مش واضح", "ماهوش واضح", "مهوش واضح", "ضبابي", "ماسط", "طبع")
LATE = ("يتاخر", "متاخر", "ماخر", "تاخير", "بعد الصوت", "late", "retard")
EARLY = ("يسبق", "سابق", "قبل الصوت", "بكري", "early", "avance")


def _norm(t):
    import re
    t = re.sub("[\u064b-\u0652\u0670]", "", (t or "").lower()).replace("ـ", "")
    return " " + t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا") + " "


def _has(t, ws):
    return any(_norm(w).strip() in t for w in ws)


# ------------------------------------------------------------------ settings of a face
def _save_meta(face):
    """Only the face's meta.json (the picture bank stays as it is)."""
    os.makedirs(face.folder, exist_ok=True)
    meta = dict(face.meta)
    meta["frames"] = len(face.crops)
    tmp = os.path.join(face.folder, "meta.json.part")
    with open(tmp, "w") as f:
        json.dump(meta, f, ensure_ascii=False)
    os.replace(tmp, os.path.join(face.folder, "meta.json"))


def get(face):
    t = dict(DEFAULT)
    t.update({k: v for k, v in (face.meta.get("tune") or {}).items() if k in DEFAULT})
    return t


def tuned(face):
    """True when the agent has moved at least one setting of this face away from the start."""
    t = get(face)
    return any(abs(float(t[k]) - float(DEFAULT[k])) > 1e-6 for k in DEFAULT)


def face_name(fid):
    digits = "".join(c for c in str(fid) if c.isdigit()).lstrip("0")
    return f"الوجه {digits or fid}"


def settings_line(face):
    """The face's settings against the start, the way a person says it."""
    t = get(face)
    out = []
    for k, more, less in (("gain", "الفم يحلّ أكثر", "الفم أهدى"), ("sharp", "أوضح", "أنعم")):
        p = round((float(t[k]) / DEFAULT[k] - 1) * 100)
        if p:
            out.append(f"{more if p > 0 else less} بـ {abs(p)} في المية")
    if t["sync"]:
        out.append(f"الفم {'أبكر' if t['sync'] < 0 else 'أبطأ'} بـ {abs(t['sync']) * 40} ميلي ثانية")
    return " · ".join(out) or "كيف البداية"


# ------------------------------------------------------------------ the changelog
def _path(db):
    return os.path.join(db.folder, "global", "changelog.json")


def _load(db):
    try:
        with open(_path(db)) as f:
            v = json.load(f)
            return v if isinstance(v, list) else []
    except (FileNotFoundError, ValueError):
        return []


def write(db, entry):
    with db.lock:
        log = _load(db)
        entry = dict(entry, t=round(time.time(), 1))
        log.append(entry)
        os.makedirs(os.path.dirname(_path(db)), exist_ok=True)
        tmp = _path(db) + ".tmp"
        with open(tmp, "w") as f:
            json.dump(log[-KEEP:], f, ensure_ascii=False)
        os.replace(tmp, _path(db))
    return entry


def note(db, text, key=None, kind="engine"):
    """A change of the whole engine (not one face). With a key: written once only."""
    if key and any(e.get("key") == key for e in _load(db)):
        return None
    return write(db, {"kind": kind, "text": text, "key": key})


def recent(db, since=None, n=8):
    log = _load(db)
    if since is not None:
        log = [e for e in log if e.get("t", 0) >= since]
    return log[-n:]


def count(db, since=None):
    return len([e for e in _load(db) if since is None or e.get("t", 0) >= since])


def lines(entries):
    return [e["text"] for e in entries if e.get("text")]


# ------------------------------------------------------------------ changing a setting
def _say(key, before, after, fid):
    who = face_name(fid)
    if key == "gain":
        return (f"👄 {who}: الفم ولّى يحلّ أكثر (من {before:.2f} لـ {after:.2f})" if after > before else
                f"👄 {who}: الفم ولّى أهدى (من {before:.2f} لـ {after:.2f})")
    if key == "sharp":
        return (f"🔍 {who}: الشفايف والسنين ولّاو أوضح (من {before:.2f} لـ {after:.2f})" if after > before else
                f"🔍 {who}: رجّع الوضوح أنعم (من {before:.2f} لـ {after:.2f})")
    return f"⏱️ {who}: الفم ولّى يجي {'أبكر' if after < before else 'أبطأ'} بـ {abs(after - before) * 40} ميلي ثانية"


def change(db, face, key, direction, why, source, join=False):
    """Moves one setting one step (direction +1 / -1). Returns the changelog entry, or None at the limit."""
    with db.lock:
        t = get(face)
        lo, hi = LIMITS[key]
        before = t[key]
        after = before + direction * STEP[key]
        after = round(max(lo, min(hi, after)), 2) if key != "sync" else int(max(lo, min(hi, after)))
        if after == before:
            return None
        t[key] = after
        meta = face.meta.setdefault("tune", {})
        meta.update(t)
        meta["v"] = int(meta.get("v", 0)) + 1
        tr = meta.get("trial")
        if join and tr and time.time() - tr.get("t", 0) < 30 and not tr.get("after_scores"):
            tr["changes"] = [c for c in tr["changes"] if c["key"] != key] + [{"key": key, "before": next(
                (c["before"] for c in tr["changes"] if c["key"] == key), before), "after": after}]
        else:
            meta["trial"] = {"changes": [{"key": key, "before": before, "after": after}], "v": meta["v"],
                             "t": time.time(), "base": _base(face), "after_scores": []}
        _save_meta(face)
    return write(db, {"kind": "face", "fid": face.fid, "key": key, "before": before, "after": after, "source": source,
                      "text": _say(key, before, after, face.fid) + (f"، {why}" if why else "")})


def settle(db, face, key, value):
    """A lesson at rest proved this setting better for this face (mouth_school.py measured it, and writes the line)."""
    lo, hi = LIMITS[key]
    with db.lock:
        meta = face.meta.setdefault("tune", {})
        meta.update(get(face))
        meta[key] = int(max(lo, min(hi, value))) if key == "sync" else round(float(max(lo, min(hi, value))), 2)
        meta["v"] = int(meta.get("v", 0)) + 1
        _save_meta(face)


def _base(face):
    s = (face.meta.get("tune") or {}).get("scores") or []
    return round(sum(s[-3:]) / len(s[-3:]), 2) if s else None


def _label(c):
    up = c["after"] > c["before"]
    return {"gain": "الفم يحلّ أكثر" if up else "الفم أهدى", "sharp": "أوضح" if up else "أنعم",
            "sync": "الفم أبطأ" if up else "الفم أبكر"}[c["key"]]


def _labels(tr):
    return "» و«".join(_label(c) for c in _changes(tr))


def _changes(tr):
    return tr.get("changes") or ([{"key": tr["key"], "before": tr["before"], "after": tr["after"]}] if "key" in tr else [])


def _undo(db, face, why):
    """Takes back every change on trial; one changelog line."""
    with db.lock:
        meta = face.meta.setdefault("tune", {})
        tr = meta.get("trial")
        if not tr:
            return None
        for c in _changes(tr):
            meta[c["key"]] = c["before"]
        meta["trial"] = None
        meta["v"] = int(meta.get("v", 0)) + 1
        _save_meta(face)
    return write(db, {"kind": "face", "fid": face.fid, "key": ",".join(c["key"] for c in _changes(tr)),
                      "source": "undo", "text": f"↩️ {face_name(face.fid)}: رجّع «{_labels(tr)}» كيف كان، {why}"})


# ------------------------------------------------------------------ what teaches it
def from_words(db, face, said, acts=()):
    """The owner's words on a fix of a code-engine video. Returns the entries written."""
    t = _norm(said)
    out = []
    q = (said or "").strip()
    q = (q[:40] + "…") if len(q) > 40 else q
    why = f"على خاطر قلت «{q}»" if q else "على خاطر طلبت تصليح"
    late = _has(t, LATE) or any(a.get("do") == "shift" and a.get("frames", 0) > 0 for a in acts)
    early = _has(t, EARLY) or any(a.get("do") == "shift" and a.get("frames", 0) < 0 for a in acts)
    if late != early:                       # mouth late: it must come earlier next time
        out.append(change(db, face, "sync", -1 if late else 1, why, "words", join=True))
    if _has(t, SMALLER):
        out.append(change(db, face, "gain", -1, why, "words", join=True))
    elif _has(t, BIGGER):
        out.append(change(db, face, "gain", 1, why, "words", join=True))
    if _has(t, BLUR):
        out.append(change(db, face, "sharp", 1, why, "words", join=True))
    return [e for e in out if e]


def after_job(db, face, score, lag):
    """After each video the code engine made for this face: its own measure.
    The mouth late or early by the same frames twice in a row -> the next lesson at rest tries the timing (mouth_school.py).
    A change on trial whose next two videos measure clearly worse -> it takes it back."""
    out = []
    with db.lock:
        meta = face.meta.setdefault("tune", {})
        meta["scores"] = (meta.get("scores") or [])[-19:] + [float(score)]
        lags = (meta.get("lags") or [])[-4:] + [int(lag or 0)]
        meta["lags"] = lags
        tr = meta.get("trial")
        if tr:
            tr.setdefault("after_scores", []).append(float(score))
        _save_meta(face)
    if tr and len(tr["after_scores"]) >= 2 and tr.get("base") is not None:
        now = sum(tr["after_scores"][-2:]) / 2
        if now < tr["base"] - 0.8:
            e = _undo(db, face, f"على خاطر القياس طاح (من {tr['base']:.1f} لـ {now:.1f})")
            if e:
                out.append(e)
        elif len(tr["after_scores"]) >= 3:          # three videos and no complaint: it stays
            with db.lock:
                meta["trial"] = None
                _save_meta(face)
    if len(lags) >= 2 and lags[-1] == lags[-2] and lags[-1] != 0:
        # measure(): lag < 0 means the mouth follows the voice late -> bring it earlier
        import mouth_school
        mouth_school.wish(db, "sync", 1 if lags[-1] > 0 else -1, "measure")
        with db.lock:
            meta["lags"] = []
            _save_meta(face)
    return out


def on_rating(db, face, stars, made=None):
    """The owner's rating of a code-engine video judges the change on trial, if that video was made with it."""
    with db.lock:
        tr = (face.meta.get("tune") or {}).get("trial")
    if not tr or (made is not None and made < tr.get("t", 0)):
        return []
    if stars <= 4:
        e = _undo(db, face, f"على خاطر عطيت {stars}/10")
        return [e] if e else []
    if stars >= 7:
        with db.lock:
            face.meta["tune"]["trial"] = None
            _save_meta(face)
        return [write(db, {"kind": "face", "fid": face.fid, "key": ",".join(c["key"] for c in _changes(tr)),
                           "source": "kept", "text": f"✅ {face_name(face.fid)}: ثبّت «{_labels(tr)}»، على خاطر عطيت {stars}/10"})]
    return []
