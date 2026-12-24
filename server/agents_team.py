"""🧠🤖 Two agents that talk to each other before anything is changed.

  🧠 the open agent (open_agent.py, an open model on this server): reads the owner's words and the engine's numbers.
  🤖 Gemini (with the GEMINI_API_KEY secret): hears voice messages and looks at frames of the video.

One proposes, the other answers «agree» or proposes something else with its reason, the first answers once more.
What they agree on is done; when they still differ, the one that saw or heard more (Gemini) decides, and the talk
says so. With only one of them, that one decides; with neither, the agent's own rules (understand_rules) do.
Every turn of the talk is kept (who, what in Darija) for the chat and the stages page."""
import base64
import json
import time
import os
import subprocess

import open_agent as OA

KINDS = ("shift", "redo", "cpu", "gpu")


def clean(acts, dur):
    out = []
    for a in acts or []:
        if not isinstance(a, dict) or a.get("do") not in KINDS:
            continue
        a = dict(a)
        try:
            if a["do"] == "shift":
                a["frames"] = max(-4, min(4, int(a.get("frames", 0))))
                if a["frames"] == 0:
                    continue
            if a["do"] == "redo":
                a["from"] = max(0.0, float(a.get("from", 0)))
                a["to"] = min(float(dur), float(a.get("to", dur)))
                if a["to"] <= a["from"]:
                    a["from"], a["to"] = 0.0, float(dur)
            if a["do"] == "cpu":
                a["weight"] = max(0.8, min(2.2, float(a.get("weight", 1.5))))
        except (TypeError, ValueError):
            continue
        out.append({k: a[k] for k in ("do", "frames", "from", "to", "weight") if k in a})
    return out


def same(a, b):
    """Do two lists of actions mean the same fix (same kinds, shifts in the same direction)?"""
    ka = sorted((x["do"], (x.get("frames", 0) > 0) if x["do"] == "shift" else 0) for x in a)
    kb = sorted((x["do"], (x.get("frames", 0) > 0) if x["do"] == "shift" else 0) for x in b)
    return ka == kb


FAST = {"pick": None, "last": None}   # 3.7.3: the model + setting that answered quickly last time, and how it went


def _gemini(parts, max_tokens=600, fast=False, wait=45):
    """fast: no (or minimal) thinking, so the answer comes in seconds (captions). Newer Gemini models refuse
    thinkingBudget and take thinkingLevel instead, so both are tried; what worked is remembered."""
    import lipsync_agent as AG
    if not AG.GEMINI_KEY:
        return None
    import httpx
    gc = {"temperature": 0.2, "maxOutputTokens": max_tokens, "responseMimeType": "application/json"}
    if fast:
        tries = [FAST["pick"]] if FAST["pick"] else []
        for model in ("gemini-flash-lite-latest", "gemini-flash-latest", "gemini-2.5-flash"):
            for think in ({"thinkingBudget": 0}, {"thinkingLevel": "minimal"}, {"thinkingLevel": "low"}):
                if (model, think) != FAST["pick"]:
                    tries.append((model, think))
    else:
        tries = [(m, None) for m in ([AG._gem["model"]] if AG._gem.get("model") else ["gemini-flash-latest", "gemini-2.5-flash"])]
    t0, notes, gone = time.time(), [], set()
    try:
        with httpx.Client(timeout=wait if fast else 90) as client:
            for model, think in tries:
                if model in gone:
                    continue
                body = {"contents": [{"role": "user", "parts": parts}],
                        "generationConfig": {**gc, **({"thinkingConfig": think} if think else {})}}
                t1 = time.time()
                try:
                    r = client.post(f"{AG.GEMINI_API}/{model}:generateContent", headers={"x-goog-api-key": AG.GEMINI_KEY},
                                    json=body)
                except Exception as e:  # noqa: BLE001   (a timeout on one model: try the next)
                    notes.append(f"{model} {type(e).__name__}")
                    continue
                if r.status_code != 200:
                    notes.append(f"{model} {list(think or {})[:1]} {r.status_code}")
                    if r.status_code in (401, 403):
                        break
                    if r.status_code == 404:          # no such model for this key: skip its other settings
                        gone.add(model)
                    continue
                t = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
                out = json.loads(t[t.find("{"): t.rfind("}") + 1])
                if fast:
                    FAST["pick"] = (model, think)
                    FAST["last"] = {"ok": True, "sec": round(time.time() - t0, 1), "model": model}
                    print(f"gemini fast: {model} {think} answered in {time.time() - t1:.1f} s"
                          + (f" (after: {', '.join(notes)})" if notes else ""), flush=True)
                return out
    except Exception as e:  # noqa: BLE001
        notes.append(type(e).__name__)
    if fast:
        FAST["last"] = {"ok": False, "sec": round(time.time() - t0, 1)}
        print("gemini fast: no answer in %.1f s: %s" % (time.time() - t0, ", ".join(notes)[:300]), flush=True)
    return None


# ------------------------------------------------------------------ his words
OPEN_SYS = """You are the open-source lip-sync agent of a Tunisian content creator, working with a second agent (Gemini).
He speaks Tunisian Darija (Arabic letters, sometimes Latin letters or French). Understand what he wants changed in his
lip-synced video and choose actions. Examples of his words:
 «الفم يتأخّر» = the mouth is late -> {"do":"shift","frames":2}
 «الفم يسبق الصوت» = the mouth is early -> {"do":"shift","frames":-2}
 «يتأخّر برشا» = very late -> {"do":"shift","frames":3}
 «عاود اللخر» / «مضبّب في الثانية 5» -> {"do":"redo","from":T0,"to":T1}
 «الفم مفتوح برشا» -> {"do":"cpu","weight":1.0}   «الفم ما يتحرّكش» -> {"do":"cpu","weight":2.0}
 «ممتاز» rating 9, «باهي» 6, «خايب» 3.
"""
REVIEW_SYS = """You work in a team of two lip-sync agents. The other agent proposed what to do about the owner's words.
Check it against his words. If it is right answer agree=true. If not, give your own actions and say why in one short
sentence. Answer ONLY JSON: {"agree":true|false,"actions":[...],"rating":null,"why":"short reason, Tunisian Arabic,
Arabic script"}"""


def understand(text, audio, mime, dur, engine, rules):
    """Both agents on the owner's words. rules(text, dur, engine) is the fallback. Returns understand()'s dict + talk."""
    import lipsync_agent as AG
    talk = []
    actions_txt = AG.ACTIONS
    task = f"Video: {dur:.1f} s, engine: {engine}.\n{actions_txt}\n"
    # 🤖 Gemini first when it is a voice message: only it can hear it
    g = o = None
    if audio and AG.GEMINI_KEY:
        g = _gemini([{"text": AG.UNDERSTAND.format(dur=dur, engine=engine) + (text or "(voice message attached)")
                      + '\nAlso put what he said, written out, in "heard".'},
                     {"inline_data": {"mime_type": mime, "data": base64.b64encode(audio).decode()}}])
        if g:
            text = text or str(g.get("heard", ""))[:400]
            talk.append(("gemini", "سمعت: «" + text[:120] + "». " + str(g.get("reply", ""))[:160]))
    if text and OA.ready():
        o = OA.ask(OPEN_SYS, task + 'Answer ONLY JSON: {"actions":[...],"rating":null,"reply":"1-2 short sentences, '
                   'Tunisian Arabic, Arabic script"}\nHis words: ' + text)
        if o:
            talk.append(("open", str(o.get("reply", "")) or AG.describe(clean(o.get("actions"), dur))))
    if g is None and o is not None and AG.GEMINI_KEY:
        g = _gemini([{"text": REVIEW_SYS + "\n" + task + "His words: " + text + "\nThe other agent proposed: "
                      + json.dumps({"actions": o.get("actions"), "rating": o.get("rating")}, ensure_ascii=False)}])
        if g:
            if g.get("agree") is True:
                talk.append(("gemini", "متّفق معاه."))
                return _final(o, dur, talk, "agree")
            talk.append(("gemini", str(g.get("why", "عندي رأي آخر"))[:200]))
            # 🧠 answers once
            o2 = OA.ask(REVIEW_SYS, task + "His words: " + text + "\nThe other agent proposed: "
                        + json.dumps({"actions": g.get("actions"), "rating": g.get("rating")}, ensure_ascii=False))
            if o2 and o2.get("agree") is True:
                talk.append(("open", "عندو الحق، نمشيو بكلامو."))
                return _final(g, dur, talk, "agree")
            talk.append(("open", (str(o2.get("why", "")) if o2 else "") or "مازلت نشوف كيفي."))
            talk.append(("team", "ما اتّفقناش: نمشيو بـ Gemini خاطرو سمع وشاف أكثر."))
            return _final(g, dur, talk, "gemini")
    if g is not None and o is None and text and OA.ready():
        o2 = OA.ask(REVIEW_SYS, task + "His words: " + text + "\nThe other agent proposed: "
                    + json.dumps({"actions": g.get("actions"), "rating": g.get("rating")}, ensure_ascii=False))
        if o2 is not None:
            talk.append(("open", "متّفق." if o2.get("agree") is True else (str(o2.get("why", "")) or "عندي رأي آخر")))
            if o2.get("agree") is not True and same(clean(o2.get("actions"), dur), clean(g.get("actions"), dur)):
                talk[-1] = ("open", "متّفق.")
        return _final(g, dur, talk, "gemini")
    if g is not None:
        return _final(g, dur, talk, "gemini")
    if o is not None:
        return _final(o, dur, talk, "open")
    r = rules(text, dur, engine)
    r["talk"] = talk
    return r


def _final(j, dur, talk, who):
    import lipsync_agent as AG
    acts = clean(j.get("actions"), dur)
    rt = j.get("rating")
    reply = str(j.get("reply", "") or "")[:400]
    if not reply or who != "open" and j.get("agree") is not None:
        reply = ("فهمنا: " + AG.describe(acts) + ". نبعثلك نسخة جديدة.") if acts else (reply or "قلّي شنوّة نصلّحو بالضبط.")
    return {"actions": acts, "rating": int(rt) if isinstance(rt, (int, float)) else None, "reply": reply, "talk": talk,
            "decided": who}


# ------------------------------------------------------------------ a finished video
JUDGE_OPEN = """You are the open-source agent of a lip-sync team. You can't see the video; you read the engine's
measurements of it: sync = how much the mouth opening follows the voice (0..1, real speakers 0.5-0.7), lag = frames
the mouth is late (<0) or early (>0), pause_ratio = mouth opening during silences vs speech (good < 0.35), pieces =
the same per part of the video. Decide if it needs a fix.
""" + "{actions}" + """
Answer ONLY JSON: {{"score":0-10,"actions":[...],"why":"one short sentence, Tunisian Arabic, Arabic script"}}
Measurements: {m}"""
JUDGE_GEMINI = """You are one of two lip-sync agents. Images are frames of a lip-synced video (mouth should match
speech, look natural: no blur, melted teeth, seams). The other agent read the measurements and proposed: {o}.
Measurements: {m}. Agree, or give your fix and why.
{actions}
Answer ONLY JSON: {{"agree":true|false,"score":0-10,"actions":[...],"why":"one short sentence, Tunisian Arabic, Arabic script"}}"""


def _frames(video, n=4):
    import lipsync as L
    out = []
    try:
        dur = float(L.video_info(video)["dur"])
        for i in range(n):
            r = subprocess.run([L.FF, "-v", "error", "-ss", f"{dur * (i + 0.5) / n:.2f}", "-i", video, "-frames:v", "1",
                                "-vf", "scale=384:-2", "-f", "image2", "-c:v", "mjpeg", "pipe:1"], capture_output=True, timeout=60)
            if r.stdout:
                out.append(base64.b64encode(r.stdout).decode())
    except Exception:  # noqa: BLE001
        pass
    return out


def judge(video, measure, dur):
    """Both agents on a finished lip-sync video. {score, actions, talk, decided} or None when neither can judge."""
    import lipsync_agent as AG
    m = {k: measure.get(k) for k in ("sync", "lag", "timing", "pause_ratio", "face_pct") if k in (measure or {})}
    if measure and measure.get("pieces"):
        m["pieces"] = [{"sync": p.get("sync"), "talk": p.get("talk")} for p in measure["pieces"]][:8]
    talk = []
    o = OA.ask("You answer only JSON.", JUDGE_OPEN.format(actions=AG.ACTIONS, m=json.dumps(m))) if OA.ready() else None
    if o:
        talk.append(("open", str(o.get("why", ""))[:200] or f"قريت الأرقام: {o.get('score')}/10"))
    g = None
    if AG.GEMINI_KEY:
        imgs = _frames(video)
        if imgs:
            g = _gemini([{"text": JUDGE_GEMINI.format(o=json.dumps(o, ensure_ascii=False) if o else "nothing (it is off)",
                                                      m=json.dumps(m), actions=AG.ACTIONS)}]
                        + [{"inline_data": {"mime_type": "image/jpeg", "data": b}} for b in imgs])
    if g:
        talk.append(("gemini", ("متّفق. " if g.get("agree") is True else "") + str(g.get("why", ""))[:200]))
    if o and g:
        if g.get("agree") is True or same(clean(o.get("actions"), dur), clean(g.get("actions"), dur)):
            sc = (float(o.get("score", 5)) + float(g.get("score", 5))) / 2
            return {"score": round(sc, 1), "actions": clean(o.get("actions"), dur) or clean(g.get("actions"), dur),
                    "talk": talk, "decided": "agree"}
        talk.append(("team", "ما اتّفقناش على التصليح: ما نبدّلو شي وحدنا، نستنّاو رأيك."))
        return {"score": round(min(float(o.get("score", 5)), float(g.get("score", 5))), 1), "actions": [], "talk": talk,
                "decided": "differ"}
    one = g or o
    if not one:
        return None
    return {"score": round(max(0.0, min(10.0, float(one.get("score", 5)))), 1), "actions": clean(one.get("actions"), dur),
            "talk": talk, "decided": "gemini" if g else "open"}


def talk_text(talk, most=4):
    """The talk for the chat: a few short lines."""
    who = {"open": "🧠", "gemini": "🤖", "team": "🤝"}
    return "\n".join(f"{who.get(w, '•')} {t}" for w, t in talk[-most:] if t)
