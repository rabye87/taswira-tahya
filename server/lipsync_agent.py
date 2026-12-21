"""🤖 The lip-sync agent: chooses the engine, measures the result, fixes what is wrong, and learns.

  Choose   LatentSync on the GPU first (the owner's daily minutes). The CPU engine when the minutes are used up, or
           when the ratings it has learned say the CPU does better for this kind of face.
  Measure  on the server, no key: MediaPipe finds the mouth in every frame of the result and the opening is compared
           with the voice (timing), piece by piece, plus the mouth in pauses and how much of the face was found.
           With the GEMINI_API_KEY secret, Gemini also looks at frames (natural mouth, teeth, artefacts, same person).
  Fix      📐 voice early or late → the voice is moved by those frames (free);
           🔁 a piece whose mouth doesn't follow the voice → that piece is made again with another take (GPU);
           🖥️ LatentSync left the face out or failed → the CPU engine, and the better of the two is kept.
  Learn    every fix's gain, every engine's score per kind of face, and the owner's own rating of the video
           (buttons under it in the chat) are kept in a file; fixes that never help stop being tried, and the
           engine with the better ratings for that kind of face is chosen first next time.
"""
import base64
import datetime
import json
import os
import shutil
import subprocess
import threading
import time

import cv2
import numpy as np

import lipsync as L
import latentsync_remote as gpu

LEARN = os.environ.get("LIPSYNC_LEARN", os.path.join(L.MODELS, "learned.json"))
TRIES = max(1, min(4, int(os.environ.get("LIPSYNC_AGENT_TRIES", "3"))))
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_API = os.environ.get("GEMINI_API", "https://generativelanguage.googleapis.com/v1beta/models")
GOOD = 7.5
TALK = 0.4                      # share of a piece with speech before its mouth can be judged
BAD_SYNC = 0.35                 # mouth-voice match under which a piece with speech is made again (synced: 0.5-0.6)
# what the engines look like before any rating: the owner's own first ratings (Dec 2026): CPU engine 2/10;
# LatentSync looked natural in the test on his account
PRIOR = {"gpu": 8.0, "cpu": 2.0}
_lock = threading.Lock()


# ------------------------------------------------------------------ memory
def load():
    try:
        with open(LEARN) as f:
            d = json.load(f)
    except Exception:  # noqa: BLE001
        d = {}
    d.setdefault("looks", {})      # "gpu|normal" -> [ratings 1..10] (the owner's, or Gemini's when no rating)
    d.setdefault("fixes", {})      # "shift" / "redo" / "cpu" -> [n, total gain]
    d.setdefault("jobs", {})       # job id -> what was chosen, for the owner's rating later
    d.setdefault("gpu_out", 0)     # time the GPU minutes ran out (UTC seconds)
    return d


def save(d):
    with _lock:
        if len(d["jobs"]) > 200:
            for k in sorted(d["jobs"], key=lambda k: d["jobs"][k].get("t", 0))[:-200]:
                d["jobs"].pop(k)
        for k in d["looks"]:
            d["looks"][k] = d["looks"][k][-30:]
        os.makedirs(os.path.dirname(LEARN) or ".", exist_ok=True)
        tmp = LEARN + ".part"
        with open(tmp, "w") as f:
            json.dump(d, f)
        os.replace(tmp, LEARN)


def look(d, engine, kind):
    r = d["looks"].get(f"{engine}|{kind}") or d["looks"].get(f"{engine}|any") or []
    if not r:
        return PRIOR[engine], 0
    w = len(r)
    return (PRIOR[engine] * 2 + sum(r)) / (2 + w), w        # the prior counts as two ratings


def fix_ok(d, name):
    n, g = d["fixes"].get(name, [0, 0.0])
    return n < 3 or g / n > 0.1                                 # stop trying a fix that never helps


def learn_fix(d, name, gain):
    n, g = d["fixes"].get(name, [0, 0.0])
    d["fixes"][name] = [n + 1, g + float(gain)]


def rate(jid, stars):
    """The owner's rating (1..10) of a video the agent made: it teaches which engine looks better for that face."""
    d = load()
    j = d["jobs"].get(jid)
    if not j:
        return False
    if j.get("rated") is not None:          # a second tap replaces the first
        old = d["looks"].get(f"{j['engine']}|{j['kind']}", [])
        if j["rated"] in old:
            old.remove(j["rated"])
    d["looks"].setdefault(f"{j['engine']}|{j['kind']}", []).append(int(stars))
    d["looks"].setdefault(f"{j['engine']}|any", []).append(int(stars))
    j["rated"] = int(stars)
    save(d)
    return True


# ------------------------------------------------------------------ measuring (no key)
def measure(path, x, fps, cuts=None, offset=0):
    """Mouth opening of the result against the voice: overall, per piece, in pauses; face found; face size.
    offset: frames the voice was moved in the file (> 0 = later). lag < 0: the mouth follows the voice late."""
    n = int(cv2.VideoCapture(path).get(cv2.CAP_PROP_FRAME_COUNT))
    if n < 8:
        return {"timing": None, "face_pct": 0}
    lm, ok, _ = L.track(path, fps, n)
    W = cv2.VideoCapture(path).get(cv2.CAP_PROP_FRAME_WIDTH) or 1
    gap = np.full(n, np.nan)
    for k in np.where(ok)[0]:
        gap[k] = L.mouth_gap(lm[k])
    m = ~np.isnan(gap)
    face_pct = float(m.mean())
    fw = float(np.nanmedian(np.linalg.norm(lm[ok, 454] - lm[ok, 234], axis=1))) / W if ok.any() else 0.0
    kind = "small" if fw < 0.12 else "normal"
    if m.sum() < 8 or np.std(gap[m]) < 1e-6:
        return {"timing": None, "face_pct": round(face_pct, 2), "kind": kind, "sync": None}
    from scipy.ndimage import gaussian_filter1d
    es = gaussian_filter1d(L.voice_energy(x, fps, n), 0.8)
    if offset:
        es = np.roll(es, int(offset))
        if offset > 0:
            es[:offset] = 0
        else:
            es[offset:] = 0

    def corr(sel, lag=0):
        a_ = np.roll(es, -lag)[sel]
        b_ = gap[sel]
        return float(np.corrcoef(a_, b_)[0, 1]) if sel.sum() > 6 and np.std(b_) > 1e-6 and np.std(a_) > 1e-6 else None
    best, lag = -1.0, 0
    for lg in range(-3, 4):
        c = corr(m, lg)
        if c is not None and c > best + 0.01 * abs(lg):       # a lag must earn its place
            best, lag = c, lg
    sil = es < 0.08
    op_s = float(np.mean(gap[m & ~sil])) if (m & ~sil).any() else None
    op_p = float(np.mean(gap[m & sil])) if (m & sil).any() else None
    pieces = []
    if cuts:
        for a, b in zip(cuts[:-1], cuts[1:]):
            sel = np.zeros(n, bool)
            sel[int(a * fps):min(n, int(b * fps))] = True
            talk = float((es[sel] > 0.2).mean()) if sel.any() else 0.0
            pieces.append({"sync": corr(sel & m), "talk": round(talk, 2), "face": round(float(m[sel].mean()), 2)})
    pause_ratio = (op_p / op_s) if (op_p is not None and op_s and op_s > 1e-4) else None
    eff = best
    talky = [p for p in pieces if p["talk"] > TALK]      # a piece that is mostly silence can't be judged
    if len(pieces) > 1 and talky:   # one bad piece must show in the score, not hide behind a good one
        w = np.array([p["talk"] for p in talky])
        v = np.array([-0.2 if p["sync"] is None else max(-0.2, p["sync"]) for p in talky])
        eff = min(best, float((w * v).sum() / w.sum()))
    timing = 3.0 + 10.0 * max(0.0, eff)
    if pause_ratio is not None:
        timing += -1.5 if pause_ratio > 0.6 else 0.5 if pause_ratio < 0.35 else 0.0
    if face_pct < 0.5:
        timing -= 1.0
    return {"gaps": [None if np.isnan(v) else round(float(v), 4) for v in gap],
            "timing": round(max(1.0, min(10.0, timing)), 1), "sync": round(best, 3), "lag": lag,
            "pause_ratio": None if pause_ratio is None else round(pause_ratio, 2), "face_pct": round(face_pct, 2),
            "kind": kind, "pieces": pieces}


# ------------------------------------------------------------------ Gemini's look (optional)
PROMPT = """You review a lip-synced video. Image 1 is a frame of the ORIGINAL footage; images 2-5 are frames of the
result, taken while the person speaks. Judge only the face: does the mouth look natural and real (lips, teeth, inner
mouth, no blur or melting), no artefacts around the mouth and chin, same person, same skin and beard.
Choose ONE action: "accept" (looks real), "retake" (some frames broken: make it again), "cpu" (the face is not
handled at all, e.g. a drawing or a profile).
Answer ONLY JSON: {"look":0-10,"identity":0-10,"artifacts":0-10,"action":"accept|retake|cpu",
"note":"one short sentence in Tunisian Arabic, Arabic script"}"""
_gem = {"model": None}


def _jpg(img):
    h, w = img.shape[:2]
    s = 384 / max(h, w)
    ok, b = cv2.imencode(".jpg", cv2.resize(img, (int(w * s), int(h * s))), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return base64.b64encode(b.tobytes()).decode()


def frames_at(path, ks):
    cap, out = cv2.VideoCapture(path), []
    for k in ks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k))
        ok, f = cap.read()
        if ok:
            out.append(f)
    return out


def gemini_look(path, tl, x, fps):
    if not GEMINI_KEY:
        return {}
    import httpx
    n = int(cv2.VideoCapture(path).get(cv2.CAP_PROP_FRAME_COUNT))
    e = L.voice_energy(x, fps, n)
    talk = np.argsort(-e)[: max(4, n // 5)]
    ks = sorted(np.random.default_rng(1).choice(talk, 4, replace=False)) if len(talk) >= 4 else [n // 2] * 4
    ntl = int(cv2.VideoCapture(tl).get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    imgs = frames_at(tl, [min(int(ks[0]), ntl - 1)]) + frames_at(path, ks)
    parts = [{"text": PROMPT}] + [{"inline_data": {"mime_type": "image/jpeg", "data": _jpg(i)}} for i in imgs]
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 600, "responseMimeType": "application/json"}}
    with httpx.Client(timeout=90) as client:
        for model in ([_gem["model"]] if _gem["model"] else ["gemini-flash-latest", "gemini-2.5-flash"]):
            try:
                r = client.post(f"{GEMINI_API}/{model}:generateContent", headers={"x-goog-api-key": GEMINI_KEY}, json=body)
                if r.status_code in (400, 401, 403):
                    return {}
                if r.status_code != 200:
                    continue
                t = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
                j = json.loads(t[t.find("{"): t.rfind("}") + 1])
                _gem["model"] = model
                act = j.get("action") if j.get("action") in ("accept", "retake", "cpu") else "accept"
                return {"look": max(0.0, min(10.0, float(j.get("look", 5)))), "action": act,
                        "note": str(j.get("note", ""))[:200]}
            except Exception:  # noqa: BLE001
                continue
    _gem["model"] = None
    return {}


# ------------------------------------------------------------------ the agent
def final(m, look_):
    t = m.get("timing")
    if t is None:
        return round(min(look_, 4.0), 1)
    return round(0.5 * t + 0.5 * look_, 1)


def _strip(m):
    return {k: v for k, v in m.items() if k not in ("pieces", "gaps")}


def make(jid, video, voice, out, tmp, progress=None, note=None, cpu_quality="best", predict=None, stages=None):
    """The whole job. progress(stage, frac, text) moves the bar; note(text) adds a line to the steps the owner sees;
    stages (a Stages) fills the stages page. Returns a report: score 1-10, a note for the owner, what was tried."""
    say = progress or (lambda *a, **k: None)
    tell = note or (lambda t: None)
    st = stages or NoStages()
    d = load()
    tmp = os.path.abspath(tmp)
    os.makedirs(tmp, exist_ok=True)
    log, cands = [], []          # cands: [score, path, engine, measure, gemini]
    offsets = {}                 # path -> how many frames the voice was moved
    retakes = {}                 # piece -> how many times it was made again
    x = L.load_voice(voice)
    dur = min(len(x) / 16000.0 + 0.25, L.MAX_SECONDS)
    st.set("in", "📥 وصل الفيديو والصوت", f"الصوت {dur:.1f} ثانية",
           images=[st.img("in_video", thumb(video, 0.2))])
    st.timeline(dur=round(dur, 2), wave=envelope(x[: int(dur * 16000)]), pieces=[], cuts=[0, round(dur, 2)], playhead=0,
                strip=st.img("strip", film_strip(video, dur)))
    gpu_ok = gpu.available() and (time.time() - d.get("gpu_out", 0) > 3600)
    # 1. choose: what the agent knows about this kind of face (taken from the footage itself)
    probe = os.path.join(tmp, "probe.mp4")
    L.run([L.FF, "-v", "error", "-y", "-i", video, "-t", "3", "-an", "-vf", "fps=10,scale=-2:720", *gpu.ENC, probe])
    pm = measure(probe, x[: 16000 * 3], 10.0)
    kind = pm.get("kind", "normal")
    g_look, g_n = look(d, "gpu", kind)
    c_look, c_n = look(d, "cpu", kind)
    first = "gpu" if gpu_ok and (g_look >= c_look - 0.5 or c_n < 3) else "cpu"
    log.append(f"choose:{first} (gpu {g_look:.1f}/{g_n}, cpu {c_look:.1f}/{c_n}, face {kind})")
    why = ("LatentSync على الـ GPU" if first == "gpu" else
           "محرّك الـ CPU: دقايق الـ GPU كملت" if not gpu_ok else "محرّك الـ CPU: تقييماتك قالت إنو أحسن لهالنوع من الوجوه")
    st.set("choose", "🤖 الـ agent يختار المحرّك", why + (" · وجه صغير" if kind == "small" else ""),
           nums={"GPU": round(g_look, 1), "CPU": round(c_look, 1)})
    ctx = None
    if first == "gpu":
        try:
            tell("👄 LatentSync يرسم الفم (GPU)")
            say("prepare", 0.03)
            ctx = gpu.prepare(video, voice, os.path.join(tmp, "gpu"))
            ctx["predict"] = predict or gpu.make_predict(ctx["tmp"])
            n = len(ctx["parts"])
            st.timeline(cuts=[round(c, 2) for c in ctx["cuts"]], pieces=[{"state": "wait"} for _ in range(n)],
                        strip=st.img("strip", film_strip(ctx["tl"], ctx["dur"])))
            st.set("cut", "✂️ نقصّو الصوت في السكات", f"{n} قطع، كل وحدة {gpu.PIECE:g} ثواني على الأكثر (الخطوط الحمراء في الـ timeline)")
            for i in range(n):
                say("render", 0.08 + 0.6 * i / n, f"piece {i + 1}/{n}")
                st.tl["playhead"] = ctx["cuts"][i]
                st.piece(i, state="work")
                st.set(f"p{i}", f"👄 القطعة {i + 1} من {n} في LatentSync",
                       f"من {ctx['cuts'][i]:.1f} لـ {ctx['cuts'][i + 1]:.1f} ثانية")
                po = gpu.render_piece(ctx, i, ctx["predict"])
                st.piece(i, state="done", img=st.img(f"p{i}_after", thumb(po, (ctx["cuts"][i + 1] - ctx["cuts"][i]) / 2, 120)))
                st.set(f"p{i}", f"👄 القطعة {i + 1} من {n} في LatentSync",
                       f"من {ctx['cuts'][i]:.1f} لـ {ctx['cuts'][i + 1]:.1f} ثانية · قبل ← بعد", state="done",
                       images=[st.img(f"p{i}", _pair_piece(ctx, i, po))])
            say("mux", 0.7)
            st.set("join", "🎧 نلصقو القطع ونركّبو الصوت")
            gpu.join(ctx, out, offset_frames=d.get("offset_bias", 0))
            offsets[out] = d.get("offset_bias", 0)
            if d.get("offset_bias"):
                log.append(f"offset learned from the owner: {d['offset_bias']} frames")
            say("check", 0.72)
            tell("🤖 الـ agent يقيس الفم مع الصوت")
            st.set("measure", "📏 الـ agent يقيس الفم مع الصوت", "الأزرق: قدّاش الفم محلول · الرمادي: قوّة الصوت")
            m = measure(out, x, gpu.FPS, ctx["cuts"], offsets[out])
            gl = gemini_look(out, ctx["tl"], x, gpu.FPS)
            lk = gl.get("look", g_look)
            cands.append([final(m, lk), out, "gpu", m, gl])
            st.set("measure", "📏 الـ agent يقيس الفم مع الصوت",
                   "الأزرق: قدّاش الفم محلول · الرمادي: قوّة الصوت" + (f" · Gemini: {gl['note']}" if gl.get("note") else ""),
                   state="done", images=[st.img("measure", chart_img(m, x, gpu.FPS, out))],
                   nums={"التوقيت": m.get("timing"), "الشكل": round(lk, 1), "المجموع": cands[-1][0],
                         "القطع": " · ".join("؟" if p["sync"] is None else f"{p['sync']:.2f}" for p in m.get("pieces", []))})
            log.append(f"gpu: timing {m.get('timing')} sync {m.get('sync')} lag {m.get('lag')} look {lk}")
            for i, pc_ in enumerate(m.get("pieces", [])):
                st.piece(i, sync=pc_["sync"], talk=pc_["talk"])
        except gpu.GpuOut:
            d["gpu_out"] = time.time()
            log.append("gpu: minutes used up")
            tell("⏳ دقايق الـ GPU متاع اليوم كملت")
            st.set("gpuout", "⏳ دقايق الـ GPU متاع اليوم كملت", "نكمّلو بمحرّك الـ CPU", state="warn")
            gpu_ok = False
        except Exception as e:  # noqa: BLE001
            log.append("gpu failed: " + str(e)[:160])
            tell("⚠️ الـ GPU ما جاوبش")
            st.set("gpufail", "⚠️ الـ GPU ما جاوبش", "نكمّلو بمحرّك الـ CPU", state="warn")
    # 2. fix, a few rounds, keep whatever scores best
    rounds = 0
    while cands and rounds < TRIES:
        best = max(cands, key=lambda c: c[0])
        s0, path, eng, m, gl = best
        bad_now = [p for p in (m.get("pieces") or []) if p["talk"] > TALK and p["face"] > 0.5
                   and (p["sync"] is None or p["sync"] < BAD_SYNC)]
        if (s0 >= GOOD + 1 and not bad_now and abs(m.get("lag") or 0) < 2) or eng == "cpu" or ctx is None:
            break
        rounds += 1
        did = False
        # 📐 the voice early or late: move it (free)
        sh = int(np.clip(-(m.get("lag") or 0), -2, 2)) if abs(m.get("lag") or 0) >= 2 else 0
        if sh and fix_ok(d, "shift") and not any(c[2] == "gpu-shift" for c in cands):
            off_now = offsets.get(path, 0)
            tell(f"📐 الـ agent يصلّح التوقيت ({abs(sh) * 40} ms)")
            st.set("shift", "📐 الـ agent يصلّح التوقيت",
                   ("الفم كان يتأخّر على الصوت" if sh > 0 else "الفم كان يسبق الصوت") + f": نحرّكو الصوت {abs(sh) * 40} ms", state="now")
            p2 = os.path.join(tmp, "fix_shift.mp4")
            gpu.join(ctx, p2, offset_frames=off_now + sh)
            offsets[p2] = off_now + sh
            m2 = measure(p2, x, gpu.FPS, ctx["cuts"], offsets[p2])
            s2 = final(m2, gl.get("look", g_look))
            learn_fix(d, "shift", s2 - s0)
            cands.append([s2, p2, "gpu-shift", m2, gl])
            log.append(f"shift {sh}: {s0} -> {s2}")
            st.set("shift", "📐 الـ agent يصلّح التوقيت",
                   ("الفم كان يتأخّر على الصوت" if sh > 0 else "الفم كان يسبق الصوت") + f": حرّكنا الصوت {abs(sh) * 40} ms"
                   + ("" if s2 > s0 else " · ما زادش شي، خلّينا الأول"),
                   state="fix", nums={"قبل": s0, "بعد": s2})
            did = True
        # 🔁 pieces whose mouth doesn't follow the voice: another take of just those pieces
        bad = [i for i, p in enumerate(m.get("pieces") or [])
               if p["talk"] > TALK and p["face"] > 0.5 and retakes.get(i, 0) < 2
               and (p["sync"] is None or p["sync"] < BAD_SYNC)]
        if gl.get("action") == "retake" and not bad:
            bad = list(range(len(ctx["parts"])))
        if bad and gpu_ok and fix_ok(d, "redo") and len(bad) <= max(1, len(ctx["parts"]) // 2 + 1):
            tell(f"🔁 الـ agent يعاود {len(bad)} قطعة ما مشاتش مع الصوت")
            names = "، ".join(str(i + 1) for i in bad)
            st.set(f"redo{rounds}", "🔁 الـ agent يعاود القطع الخايبة", f"القطعة {names}: الفم ما مشاش مع الصوت، لقطة أخرى")
            keep = list(ctx["parts"])
            try:
                for i in bad:
                    retakes[i] = retakes.get(i, 0) + 1
                    st.tl["playhead"] = ctx["cuts"][i]
                    st.piece(i, state="work")
                    gpu.render_piece(ctx, i, ctx["predict"], lead=0.4 + 0.2 * rounds)
                    st.piece(i, state="fixed", img=st.img(f"p{i}_after", thumb(ctx["parts"][i], (ctx["cuts"][i + 1] - ctx["cuts"][i]) / 2, 120)))
                p3 = os.path.join(tmp, f"fix_redo{rounds}.mp4")
                off3 = offsets.get(path, d.get("offset_bias", 0))
                gpu.join(ctx, p3, offset_frames=off3)
                offsets[p3] = off3
                m3 = measure(p3, x, gpu.FPS, ctx["cuts"], off3)
                gl3 = gemini_look(p3, ctx["tl"], x, gpu.FPS) if gl else {}
                s3 = final(m3, gl3.get("look", gl.get("look", g_look)))
                learn_fix(d, "redo", s3 - s0)
                cands.append([s3, p3, "gpu", m3, gl3 or gl])
                log.append(f"redo {bad}: {s0} -> {s3}")
                if s3 >= s0:
                    for i, pc_ in enumerate(m3.get("pieces", [])):
                        st.piece(i, sync=pc_["sync"], talk=pc_["talk"])
                st.set(f"redo{rounds}", "🔁 الـ agent يعاود القطع الخايبة",
                       f"القطعة {names}: لقطة أخرى" + ("" if s3 >= s0 else " · الأولى كانت أحسن، خلّيناها"), state="fix",
                       nums={"قبل": s0, "بعد": s3},
                       images=[st.img(f"redo{rounds}_{i}", _pair_piece(ctx, i, ctx["parts"][i])) for i in bad[:3]])
                if s3 < s0:
                    ctx["parts"] = keep
            except gpu.GpuOut:
                d["gpu_out"] = time.time()
                gpu_ok = False
                ctx["parts"] = keep
                log.append("redo: minutes used up")
                st.set(f"redo{rounds}", "🔁 الـ agent يعاود القطع الخايبة", "دقايق الـ GPU كملت، خلّينا اللي عندنا", state="warn")
            did = True
        if not did:
            break
    # 🖥️ the CPU engine: when the GPU couldn't be used, or left the face out, or Gemini says so
    best = max(cands, key=lambda c: c[0]) if cands else None
    need_cpu = best is None or (best[3].get("face_pct", 1) < 0.4) or (best[4].get("action") == "cpu") \
        or (best[3].get("timing") is not None and best[3]["timing"] < 4.0)
    if need_cpu and (best is None or fix_ok(d, "cpu")):
        tell("🖥️ الـ agent يجرّب محرّك الـ CPU" if best else "🖥️ نخدمو بمحرّك الـ CPU")
        st.set("cpu", "🖥️ محرّك الـ CPU" if best is None else "🖥️ الـ agent يجرّب محرّك الـ CPU",
               "على الـ CPU: ياخذ وقت أكثر" + ("" if best is None else " · نقارنو بين الزوز ونخلّيو الأحسن"))
        pc = os.path.join(tmp, "cpu.mp4")
        try:
            L.lipsync(video, voice, pc, quality=cpu_quality, length="voice", weight=d.get("cpu_weight"),
                      progress=say, tmp=os.path.join(tmp, "cpu"))
            mc = measure(pc, x, 25.0)
            glc = gemini_look(pc, ctx["tl"] if ctx else probe, x, 25.0)
            sc = final(mc, glc.get("look", c_look))
            if best is not None:
                learn_fix(d, "cpu", sc - best[0])
            cands.append([sc, pc, "cpu", mc, glc])
            log.append(f"cpu: {sc}")
            st.set("cpu", "🖥️ محرّك الـ CPU" if best is None else "🖥️ الـ agent يجرّب محرّك الـ CPU",
                   "" if best is None else ("الـ CPU طلع أحسن، خلّيناه" if sc > best[0] else "LatentSync أحسن، خلّيناه"),
                   state="done" if best is None else "fix", nums={"CPU": sc} if best is None else {"GPU": best[0], "CPU": sc},
                   images=[st.img("cpu", chart_img(mc, x, 25.0, pc))])
        except Exception as e:  # noqa: BLE001
            log.append("cpu failed: " + str(e)[:160])
            st.set("cpu", "🖥️ محرّك الـ CPU", "ما خدمش", state="warn")
            if best is None:
                save(d)
                raise
    best = max(cands, key=lambda c: c[0])
    s, path, eng, m, gl = best
    if path != out:
        shutil.copy(path, out)
    keep_ctx(tmp, ctx if eng != "cpu" else None, video, voice, "cpu" if eng == "cpu" else "gpu",
             offsets.get(path, d.get("offset_bias", 0)), s)
    engine = "cpu" if eng == "cpu" else "gpu"
    d["jobs"][jid] = {"t": time.time(), "engine": engine, "kind": m.get("kind", kind), "score": s, "rated": None}
    if gl.get("look") is not None:      # Gemini's look counts like a rating until the owner rates
        d["looks"].setdefault(f"{engine}|{m.get('kind', kind)}", []).append(round(gl["look"]))
    save(d)
    words = "ممتاز" if s >= 8 else "باهي" if s >= 6.5 else "متوسّط"
    msg = gl.get("note") or (f"الفم مع الصوت: {words}" + ("" if engine == "gpu" else " · بالـ CPU"))
    st.timeline(playhead=0, done=True, engine=engine, score=s)
    st.set("final", "✅ الفيديو الأخير", msg, state="done", nums={"التقييم": f"{s}/10"},
           images=[st.img("final", thumb(out, min(dur / 2, 2.0)))])
    st.close()
    shutil.rmtree(os.path.join(tmp, "cpu"), ignore_errors=True)
    return {"score": s, "note": msg, "tries": len(cands), "engine": engine, "kind": m.get("kind", kind),
            "measure": _strip(m), "log": log, "fixes": [c[2] for c in cands],
            "gpu_calls": ctx["calls"] if ctx else 0, "gpu_s": round(ctx["gpu_s"]) if ctx else 0}


def _pair_piece(ctx, i, part):
    """Before / after of the middle of piece i (the piece file starts at the piece's start)."""
    a, b = ctx["cuts"][i], ctx["cuts"][i + 1]
    mid = (b - a) / 2
    src = os.path.join(ctx["tmp"], f"src{i}.mp4")
    L.run([L.FF, "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", ctx["tl"], "-t", f"{b - a:.3f}", "-an", *gpu.ENC, src])
    return mouth_pair(src, part, mid)


# ------------------------------------------------------------------ the stages page: what the agent does, in pictures
class Stages:
    """Writes stages.json and small JPEGs in <job>/stages/ as the work goes, for the server's stages page."""
    def __init__(self, folder):
        self.dir = os.path.abspath(folder)
        os.makedirs(self.dir, exist_ok=True)
        self.items = []
        self.tl = {}
        self.write()

    def timeline(self, **kw):
        """The editor's timeline: dur, wave (loudness 0..1), strip (film strip image), cuts, pieces, playhead."""
        self.tl.update(kw)
        self.write()

    def piece(self, i, **kw):
        self.tl["pieces"][i].update(kw)
        self.write()

    def write(self):
        tmp = os.path.join(self.dir, "stages.json.part")
        with open(tmp, "w") as f:
            json.dump({"t": time.time(), "items": self.items, "timeline": self.tl}, f, ensure_ascii=False)
        os.replace(tmp, os.path.join(self.dir, "stages.json"))

    def img(self, name, image):
        if image is None:
            return None
        cv2.imwrite(os.path.join(self.dir, name + ".jpg"), image, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return name + ".jpg"

    def set(self, key, title, text="", state="now", images=None, nums=None):
        """state: now (being done), done, fix (a fix the agent made), warn."""
        for it in self.items:
            if it["state"] == "now" and it["key"] != key:
                it["state"] = "done"
        it = next((i for i in self.items if i["key"] == key), None)
        if it is None:
            it = {"key": key}
            self.items.append(it)
        it.update(title=title, text=text, state=state, t=round(time.time()))
        if images is not None:
            it["images"] = [x for x in images if x]
        if nums is not None:
            it["nums"] = nums
        self.write()

    def close(self):
        for it in self.items:
            if it["state"] == "now":
                it["state"] = "done"
        self.write()


class NoStages(Stages):
    def __init__(self):
        self.items = []
        self.tl = {}

    def write(self):
        pass

    def img(self, name, image):
        return None


def wave_img(x, dur, cuts=None, w=960, h=170):
    """The voice as a waveform, the cuts as lines and the pieces numbered by colour."""
    im = np.full((h, w, 3), 255, np.uint8)
    n = len(x)
    cols = [(80, 140, 230), (90, 190, 120), (230, 150, 70), (200, 100, 200), (90, 200, 210), (120, 120, 230)]
    if cuts:
        for i, (a, b) in enumerate(zip(cuts[:-1], cuts[1:])):
            cv2.rectangle(im, (int(a / dur * w), 0), (int(b / dur * w), h), tuple(int(c * 0.25 + 191) for c in cols[i % 6]), -1)
    step = max(1, n // w)
    env = np.abs(x[: step * w].reshape(w, -1)).max(axis=1) if n >= w else np.abs(x)
    env = env / (np.percentile(env, 99) + 1e-9)
    for i, v in enumerate(env):
        y = int(min(1.0, v) * (h / 2 - 8))
        cv2.line(im, (i, h // 2 - y), (i, h // 2 + y), (60, 60, 60), 1)
    if cuts:
        for c in cuts[1:-1]:
            X = int(c / dur * w)
            cv2.line(im, (X, 0), (X, h), (30, 30, 220), 2)
    return im


def envelope(x, n=400):
    k = max(1, len(x) // n)
    e = np.sqrt((x[: k * n].reshape(n, -1) ** 2).mean(axis=1)) if len(x) >= n else np.abs(x)
    return [round(float(v), 3) for v in np.clip(e / (np.percentile(e, 98) + 1e-9), 0, 1)]


def film_strip(path, dur, n=10, h=90):
    tiles = [thumb(path, min(dur - 0.05, dur * (i + 0.5) / n), h) for i in range(n)]
    tiles = [t for t in tiles if t is not None]
    return np.hstack(tiles) if tiles else None


def thumb(path, t, height=360):
    cap = cv2.VideoCapture(path)
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, f = cap.read()
    if not ok:
        return None
    s = height / f.shape[0]
    return cv2.resize(f, (int(f.shape[1] * s), height))


def mouth_pair(before, after, t, size=300):
    """The same moment before and after, cropped on the mouth (whole frames when no face is found)."""
    a, b = thumb(before, t, 720), thumb(after, t, 720)
    if a is None or b is None:
        return None
    try:
        det = L.Landmarks()
        p = det(a, 0)
        det.close()
    except Exception:  # noqa: BLE001
        p = None
    if p is not None:
        cx, cy = p[[13, 14, 61, 291]].mean(axis=0)
        fw = np.linalg.norm(p[454] - p[234])
        r = int(max(40, 0.55 * fw))
        x0, y0 = int(max(0, cx - r)), int(max(0, cy - r * 0.8))
        x1, y1 = int(min(a.shape[1], cx + r)), int(min(a.shape[0], cy + r * 1.2))
        a, b = a[y0:y1, x0:x1], b[y0:y1, x0:x1]
    a = cv2.resize(a, (size, int(size * a.shape[0] / a.shape[1])))
    b = cv2.resize(b, (size, int(size * b.shape[0] / b.shape[1])))
    gap = np.full((a.shape[0], 8, 3), 255, np.uint8)
    return np.hstack([a, gap, b])


def chart_img(m, x, fps, path, w=960, h=220):
    """Mouth opening of the result (blue) over the voice's loudness (grey)."""
    n = int(cv2.VideoCapture(path).get(cv2.CAP_PROP_FRAME_COUNT))
    if n < 4 or "gaps" not in m:
        return None
    im = np.full((h, w, 3), 255, np.uint8)
    e = L.voice_energy(x, fps, n)
    e = np.clip(e / (e.max() + 1e-9), 0, 1)
    g = np.array([np.nan if v is None else v for v in m["gaps"]], float)
    ok = ~np.isnan(g)
    if ok.any():
        lo, hi = np.nanpercentile(g, 3), np.nanpercentile(g, 97)
        g = np.clip((g - lo) / (hi - lo + 1e-9), 0, 1)
    for k in range(n):
        X = int(k / n * w)
        cv2.line(im, (X, h - 10), (X, h - 10 - int(e[k] * (h - 30))), (205, 205, 205), max(1, w // n))
    pts = [(int(k / n * w), h - 10 - int(g[k] * (h - 30))) for k in range(n) if ok[k]]
    for p0, p1 in zip(pts[:-1], pts[1:]):
        if p1[0] - p0[0] <= 3 * max(1, w // n):
            cv2.line(im, p0, p1, (200, 90, 30), 2)
    return im


# ------------------------------------------------------------------ talking with the owner
def keep_ctx(tmp, ctx, video, voice, engine, offset, score):
    """What a later fix needs, kept in the job's folder: the pieces, the cuts, the voice, the offset."""
    c = {"engine": engine, "video": os.path.abspath(video), "voice": os.path.abspath(voice), "offset": int(offset or 0),
         "score": score, "takes": (ctx or {}).get("takes", {})}
    if ctx:
        c.update({k: ctx[k] for k in ("tmp", "dur", "tl", "W", "H", "wav", "cuts", "parts")})
    with open(os.path.join(tmp, "ctx.json"), "w") as f:
        json.dump(c, f)


ACTIONS = """Allowed actions (a list, possibly empty):
 {"do":"shift","frames":N}   N in -4..4. The mouth moves AFTER the sound (late) -> N=+2; the mouth moves BEFORE the
                             sound (early) -> N=-2. Bigger complaint -> bigger N.
 {"do":"redo","from":T0,"to":T1}  make that part again (seconds; whole video when unclear): blur, teeth, a wrong mouth.
 {"do":"cpu","weight":W}     use the CPU engine (W 1.0 calm mouth .. 2.0 big mouth; 1.5 normal).
 {"do":"gpu"}                use LatentSync on the GPU again (after a CPU video).
Also: "rating" 1-10 when the owner judges the video (great=9, ok=6, bad=3), else null."""

UNDERSTAND = """You are the lip-sync agent of a Tunisian content creator. He just got a lip-synced video
({dur:.1f} s long, engine: {engine}) and tells you, in Tunisian Darija (Arabic or Latin letters, maybe French),
what he thinks or wants changed. Understand him and choose what to do.
""" + ACTIONS + """
Answer ONLY JSON: {{"actions":[...],"rating":null,"reply":"what you understood and will do, 1-2 short sentences in
Tunisian Arabic, Arabic script, friendly"}}. If you need more detail before changing anything, give no action and
ask ONE short question in "reply". His words: """


def _has(t, *ws):
    return any(w in t for w in ws)


def understand_rules(text, dur, engine):
    """No key: the common Darija ways of saying it."""
    import re
    t = " " + re.sub("[\u064b-\u0652\u0670]", "", (text or "").lower()).replace("ـ", "").replace("أ", "ا").replace("إ", "ا").replace("آ", "ا") + " "
    acts, rating = [], None
    big = 3 if _has(t, "برشا", "ياسر", "barcha", "beaucoup", "trop") else 2
    late = _has(t, "يتاخر", "متاخر", "ماخر", "تاخير", "بعد الصوت", "late", "retard", "yet2a5er", "m2a5er")
    early = _has(t, "يسبق", "سابق", "قبل الصوت", "بكري", "early", "avance", "yesbe9")
    if late and not early:
        acts.append({"do": "shift", "frames": big})
    elif early and not late:
        acts.append({"do": "shift", "frames": -big})
    region = None
    if _has(t, "اللول", "الاول", "البداية", "بداية", "debut", "start", "lowel"):
        region = (0.0, dur / 3)
    if _has(t, "اللخر", "الاخر", "الاخير", "النهاية", "اخر", "fin", "end", "lekher"):
        region = (dur * 2 / 3, dur)
    if _has(t, "النص", "الوسط", "milieu", "middle"):
        region = (dur / 3, dur * 2 / 3)
    import re
    num = re.search(r"(\d+(?:[.,]\d+)?)", t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")))
    if num and _has(t, "ثاني", "ثواني", "sec", "s "):
        c = float(num.group(1).replace(",", "."))
        region = (max(0.0, c - 2), min(dur, c + 2))
    redo = _has(t, "عاود", "اعاود", "redo", "refais", "مرة اخرى", "مره اخرى", "3awed", "مضبب", "flou", "سنين", "dents",
                "مشوه", "ماسط", "موش طبيعي")
    if _has(t, "cpu", "المحرك الاخر", "المحرك الثاني"):
        acts.append({"do": "cpu", "weight": 1.5})
    elif _has(t, "gpu", "latentsync"):
        acts.append({"do": "gpu"})
    if _has(t, "مفتوح برشا", "يحل برشا", "يحل فمو", "كبير برشا", "trop ouvert"):
        acts.append({"do": "cpu", "weight": 1.0} if engine == "cpu" else {"do": "redo", "from": 0, "to": dur})
    if _has(t, "ما يتحركش", "جامد", "ميت", "صغير", "ما يحلش", "bouge pas"):
        acts.append({"do": "cpu", "weight": 2.0} if engine == "cpu" else {"do": "redo", "from": 0, "to": dur})
    if (redo or region) and not any(a["do"] in ("redo", "cpu", "gpu") for a in acts):
        a0, b0 = region or (0.0, dur)
        acts.append({"do": "redo", "from": round(a0, 1), "to": round(b0, 1)})
    if _has(t, "ممتاز", "مزيان برشا", "هايل", "top", "parfait", "👍", "behi barcha", "يعطيك الصحة"):
        rating = 9
    elif _has(t, "متوسط", "مزيان", "باهي", "moyen", "😐"):
        rating = 6 if not acts else None
    elif _has(t, "خايب", "ماسط", "nul", "👎", "5ayeb"):
        rating = 3
    if acts:
        reply = "فهمتك: " + describe(acts) + ". نبعثلك نسخة جديدة."
    elif rating and rating >= 8:
        reply = "يعطيك الصحة 🙏 نتعلّم منها: الفيديوات الجاية نخدمها بنفس الطريقة."
    elif rating:
        reply = "شنوّة بالضبط موش عاجبك؟ الفم يتأخّر ولا يسبق، مضبّب، مفتوح برشا، ولا جزء معيّن (اللول، النص، اللخر)؟"
    else:
        reply = ("ما فهمتكش مليح 🙏 قلّي مثلا: «الفم يتأخّر»، «الفم يسبق»، «عاود اللخر»، «مضبّب في الثانية 5»، "
                 "«الفم مفتوح برشا»، ولا «جرّب الـ CPU».")
    return {"actions": acts, "rating": rating, "reply": reply}


def describe(acts, past=False):
    out = []
    for a in acts:
        if a["do"] == "shift":
            v = ("أخّرت" if past else "نأخّرو") if a["frames"] > 0 else ("قدّمت" if past else "نقدّمو")
            out.append(f"{v} الصوت {abs(a['frames']) * 40} ms")
        elif a["do"] == "redo":
            out.append(f"{'عاودت' if past else 'نعاودو'} من {a.get('from', 0):.0f} لـ {a.get('to', 0):.0f} ثانية بلقطة أخرى")
        elif a["do"] == "cpu":
            w = a.get("weight", 1.5)
            out.append(("خدمتو" if past else "نخدموه") + " بمحرّك الـ CPU" + (" بفم أهدى" if w < 1.3 else " بفم أكبر" if w > 1.7 else ""))
        elif a["do"] == "gpu":
            out.append(("عاودتو" if past else "نعاودوه") + " بـ LatentSync على الـ GPU")
    return "، ".join(out)


def understand(text=None, audio=None, mime="audio/ogg", dur=10.0, engine="gpu"):
    """The owner's words (text, or a voice message with GEMINI_API_KEY) -> actions, a rating, a reply in Darija."""
    if GEMINI_KEY:
        import httpx
        parts = [{"text": UNDERSTAND.format(dur=dur, engine=engine) + (text or "(voice message attached)")}]
        if audio:
            parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(audio).decode()}})
        body = {"contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 500, "responseMimeType": "application/json"}}
        try:
            with httpx.Client(timeout=60) as client:
                for model in ([_gem["model"]] if _gem["model"] else ["gemini-flash-latest", "gemini-2.5-flash"]):
                    r = client.post(f"{GEMINI_API}/{model}:generateContent", headers={"x-goog-api-key": GEMINI_KEY}, json=body)
                    if r.status_code != 200:
                        continue
                    t = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
                    j = json.loads(t[t.find("{"): t.rfind("}") + 1])
                    acts = [a for a in j.get("actions", []) if isinstance(a, dict) and a.get("do") in ("shift", "redo", "cpu", "gpu")]
                    for a in acts:
                        if a["do"] == "shift":
                            a["frames"] = max(-4, min(4, int(a.get("frames", 0))))
                        if a["do"] == "redo":
                            a["from"] = max(0.0, float(a.get("from", 0)))
                            a["to"] = min(dur, float(a.get("to", dur)))
                        if a["do"] == "cpu":
                            a["weight"] = max(0.8, min(2.2, float(a.get("weight", 1.5))))
                    rt = j.get("rating")
                    return {"actions": acts, "rating": int(rt) if isinstance(rt, (int, float)) else None,
                            "reply": str(j.get("reply", ""))[:400] or describe(acts)}
        except Exception:  # noqa: BLE001
            pass
    if audio and not text:
        return {"actions": [], "rating": None,
                "reply": "باش نفهم الصوت يلزمني مفتاح Gemini في السرفار. اكتبهالي بالكتيبة وتوّا نصلّحها."}
    return understand_rules(text, dur, engine)


def job_info(tmp):
    try:
        with open(os.path.join(tmp, "ctx.json")) as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


def learn_words(acts):
    """What the owner says again and again becomes the default: an offset, a calmer or bigger CPU mouth."""
    d = load()
    t = d.setdefault("talk", {})
    for a in acts:
        k = a["do"] + (("+" if a["frames"] > 0 else "-") if a["do"] == "shift" else "")
        t[k] = t.get(k, 0) + 1
        if a["do"] == "shift":
            same = t.get(k, 0)
            if same >= 2:      # said twice the same way: start every new video with half of it
                d["offset_bias"] = max(-3, min(3, int(d.get("offset_bias", 0)) + (1 if a["frames"] > 0 else -1)))
                t[k] = 0
        if a["do"] == "cpu" and a.get("weight") and a["weight"] != 1.5:
            d["cpu_weight"] = round(0.5 * float(d.get("cpu_weight") or 1.5) + 0.5 * a["weight"], 2)
    save(d)


def refine(jid, parent_tmp, acts, out, tmp, progress=None, note=None, cpu_quality="best", predict=None, stages=None,
           said=""):
    """Applies the owner's fix to the video the agent made before. Returns a report like make()."""
    say = progress or (lambda *a, **k: None)
    tell = note or (lambda t: None)
    st = stages or NoStages()
    c = job_info(parent_tmp)
    if not c:
        raise RuntimeError("the earlier video is gone")
    learn_words(acts)
    tmp = os.path.abspath(tmp)
    os.makedirs(tmp, exist_ok=True)
    x = L.load_voice(c["voice"])
    dur = float(c.get("dur") or len(x) / 16000.0)
    log = []
    engine, offset = c["engine"], int(c.get("offset", 0))
    cuts = c.get("cuts") or [0, dur]
    st.timeline(dur=round(dur, 2), wave=envelope(x[: int(dur * 16000)]), cuts=[round(v, 2) for v in cuts], playhead=0,
                pieces=[{"state": "done"} for _ in cuts[:-1]] if engine == "gpu" else [],
                strip=st.img("strip", film_strip(c.get("tl") or c["video"], dur)))
    st.set("said", "💬 قلتلي", said or "—", state="done")
    st.set("plan", "🤖 الـ agent فهم وقرّر", describe(acts), state="done")
    for a in acts:
        if a["do"] == "gpu" or (a["do"] in ("redo", "shift") and engine == "cpu" and gpu.available()):
            tell("👄 LatentSync يرسم الفم (GPU)")
            st.set("gpu", "👄 LatentSync يعاود الفيديو كامل على الـ GPU", "")
            rep, ctx = gpu.run(c["video"], c["voice"], out, os.path.join(tmp, "gpu"), progress=say, predict=predict)
            c.update({k: ctx[k] for k in ("tmp", "dur", "tl", "W", "H", "wav", "cuts", "parts")})
            cuts = c["cuts"]
            st.timeline(cuts=[round(v, 2) for v in cuts], pieces=[{"state": "done"} for _ in cuts[:-1]])
            st.set("gpu", "👄 LatentSync يعاود الفيديو كامل على الـ GPU", f"{len(cuts) - 1} قطع", state="done")
            engine, offset = "gpu", load().get("offset_bias", 0)
            log.append("gpu")
            if a["do"] == "gpu":
                continue
        if a["do"] == "cpu":
            tell("🖥️ الـ agent يخدمو بمحرّك الـ CPU")
            w = a.get("weight")
            st.set("cpu", "🖥️ محرّك الـ CPU", "بفم أهدى" if w and w < 1.3 else "بفم أكبر" if w and w > 1.7 else "")
            L.lipsync(c["video"], c["voice"], out, quality=cpu_quality, length="voice", weight=w,
                      progress=say, tmp=os.path.join(tmp, "cpu"))
            engine = "cpu"
            st.timeline(pieces=[], cuts=[0, round(dur, 2)])
            st.set("cpu", "🖥️ محرّك الـ CPU", "كمل", state="fix")
            log.append(f"cpu {w}")
        elif a["do"] == "shift":
            offset = max(-6, min(6, offset + int(a["frames"])))
            tell(f"📐 الـ agent يصلّح التوقيت ({offset * 40} ms)")
            st.set("shift", "📐 الـ agent يصلّح التوقيت",
                   (f"الصوت تأخّر {offset * 40} ms" if offset > 0 else f"الصوت تقدّم {-offset * 40} ms" if offset < 0
                    else "رجع التوقيت كيف ما كان"), state="fix")
            log.append(f"shift -> {offset}")
        elif a["do"] == "redo" and engine == "gpu":
            ctx = dict(c, predict=predict or gpu.make_predict(tmp), calls=0, gpu_s=0.0, tmp=tmp)
            idx = [i for i, (p0, p1) in enumerate(zip(cuts[:-1], cuts[1:]))
                   if p1 > a.get("from", 0) and p0 < a.get("to", dur)] or list(range(len(c["parts"])))
            tell(f"🔁 الـ agent يعاود {len(idx)} قطعة بلقطة أخرى")
            names = "، ".join(str(i + 1) for i in idx)
            st.set("redo", "🔁 الـ agent يعاود القطع", f"القطعة {names} بلقطة أخرى")
            for i in idx:
                n_take = c["takes"].get(str(i), 0) + 1
                c["takes"][str(i)] = n_take
                st.tl["playhead"] = cuts[i]
                st.piece(i, state="work")
                gpu.render_piece(ctx, i, ctx["predict"], lead=0.3 * n_take + 0.1)
                st.piece(i, state="fixed", img=st.img(f"p{i}_after", thumb(ctx["parts"][i], (cuts[i + 1] - cuts[i]) / 2, 120)))
            c["parts"] = ctx["parts"]
            st.set("redo", "🔁 الـ agent يعاود القطع", f"القطعة {names} بلقطة أخرى · قبل ← بعد", state="fix",
                   images=[st.img(f"redo_{i}", _pair_piece(ctx, i, ctx["parts"][i])) for i in idx[:3]])
            log.append(f"redo {idx}")
    if engine == "gpu":
        say("mux", 0.9)
        st.set("join", "🎧 نلصقو القطع ونركّبو الصوت")
        gpu.join(dict(c, tmp=tmp), out, offset_frames=offset)
    say("check", 0.94)
    tell("🤖 الـ agent يقيس النسخة الجديدة")
    st.set("measure", "📏 الـ agent يقيس النسخة الجديدة", "الأزرق: قدّاش الفم محلول · الرمادي: قوّة الصوت")
    m = measure(out, x, 25.0, cuts if engine == "gpu" else None, offset if engine == "gpu" else 0)
    lk, _ = look(load(), engine, m.get("kind", "normal"))
    s = final(m, lk)
    for i, pc_ in enumerate(m.get("pieces", [])):
        if i < len(st.tl.get("pieces", [])):
            st.piece(i, sync=pc_["sync"], talk=pc_["talk"])
    st.set("measure", "📏 الـ agent يقيس النسخة الجديدة", "الأزرق: قدّاش الفم محلول · الرمادي: قوّة الصوت", state="done",
           images=[st.img("measure", chart_img(m, x, 25.0, out))],
           nums={"قبل": c.get("score"), "بعد": s})
    keep_ctx(tmp, c if engine == "gpu" else None, c["video"], c["voice"], engine, offset, s)
    d = load()
    d["jobs"][jid] = {"t": time.time(), "engine": engine, "kind": m.get("kind", "normal"), "score": s, "rated": None}
    save(d)
    words = "ممتاز" if s >= 8 else "باهي" if s >= 6.5 else "متوسّط"
    st.timeline(playhead=0, done=True, engine=engine, score=s)
    st.set("final", "✅ النسخة المصلّحة", describe(acts, past=True), state="done", nums={"التقييم": f"{s}/10"},
           images=[st.img("final", thumb(out, min(dur / 2, 2.0)))])
    st.close()
    return {"score": s, "note": f"{describe(acts, past=True)} · الفم مع الصوت: {words}", "tries": 1, "engine": engine,
            "measure": _strip(m), "log": log}
