"""💬 The popup agent (js/chat.js): one short question or order, typed or spoken, one quick answer, and what to do about it.
On the home page it starts the app's services; in the studio it edits. The answer is data: only the known actions below,
checked here and again on the phone, so nothing it says can run anything else."""
import base64
import json
import re

import studio

MODES = {
    "hands": "a photo of a person + a voice: the person talks with that voice and moves hands and body (their own photo is moved, the face stays the same). needs photo, audio",
    "move": "a photo makes a movement, no voice. opts.move: wave (waves hello), gest (explains with the hands), clap, dance, turn (moves the head), near / far / side (camera moves, any photo). opts.secs: 3 or 6. needs photo",
    "body": "the photo copies the body movements of the person in a video, up to 30 s. needs photo, video",
    "talk": "a photo's face talks with a voice (up to 12 s). needs photo, audio",
    "lite": "same, quick and simple, on the phone, works offline. needs photo, audio",
    "sync": "lip sync: the mouth of the person in a video follows a new voice, up to a minute. needs video, audio",
    "avatar": "the saved avatar talks with a voice. needs audio (and an avatar saved once)",
    "enh": "better quality: a photo or a video (up to 30 s) to 2K or 4K, noise and compression removed, coloured. opts.size: 2k (faster), 4k, orig (colours only). opts.look: natural, cinema, warm. needs video (a photo is given in the same place)",
    "cap": "writes what is said on a video, in Tunisian, word by word. opts.style: tiktok, box, clean. opts.zoom: true for a zoom on each sentence. opts.title: a short title at the start, only if given by the person. needs video",
    "voice": "any voice becomes the owner's own voice (owner only, a reference voice saved once). needs audio",
}
MOVES = ("wave", "gest", "clap", "dance", "turn", "near", "far", "side")
OPEN = ("mine", "settings", "team", "studio")

SAY = """"say": the answer itself, in Tunisian Arabic, Arabic letters only, the way people talk in Tunis, warm and plain, 1 or 2 short
sentences, no foreign words when a Tunisian one exists, no lists, no emoji. The person writes with many typing mistakes: guess what
they mean from context; ask one short question only when two readings would do really different things."""

HOME = """You are the helper that lives in a popup of «تصويرة تحيا», a free Tunisian phone app that makes photos move and talk and edits
videos. No GPU: the work is done by the owner's small server (minutes, not seconds) or by the phone. You answer at once and you DO
the thing: the actions you return are carried out by the app immediately.
Services: {modes}
The studio: a CapCut-like editor in the app (cut, music, texts, stickers, effects, speed, transitions, export); its own agents edit.
Right now in the app (JSON): {state}
The talk so far: {hist}
{who}
Answer JSON {{{heard}{say}, "do": [0 to 2 actions]}}. Actions:
{{"do":"make","mode":one of the services,"opts":{{...}}}} starts it with the files already chosen; when a file is missing the app shows
the buttons to add it and starts alone right after, so still return the action and say what is missing |
{{"do":"studio","use":"last|file|none","ask":"what the agents there must do, in the person's words"}} for any editing: cutting, music, joining,
titles, montage (last = the newest finished video, file = the video or photo chosen now) |
{{"do":"open","what":"mine|settings|team|studio"}} (mine = the finished videos) | {{"do":"cancel"}} stops the work under way, only when clearly asked |
{{"do":"retry"}} again what failed | {{"do":"team","text":"..."}} the owner wants the app itself changed or has an idea or complaint about it: it
goes to the team that improves it. When the owner asks for something the app can't do yet, use it too, with what is missing
A question gets an answer and no action. Say only what is true from the services and the JSON: never say something is finished, sent or
started unless the JSON shows it (say you are starting it). If the app can't do what is asked, say so plainly and name the closest thing it can do."""

EDIT = """You are the video editor that lives in a popup of a phone editor like CapCut. You answer at once and your edits are done at once.
You do NOT see the pictures or hear the sound now: only this project (JSON; cursor = where the person is on the timeline; silences were measured, null = not yet, then look: ears): {state}
The talk so far: {hist}
{who}
If it can't be done well without watching or listening (captions of what is said, "make it professional", choosing the best moments, judging
the picture), answer {{{heard}"look":"ears" (only the sound matters: captions, what is said)
or "eyes" (only the picture matters) or "both" (each does its half) or "whole" (sound and picture must be judged together: best moments, a summary),
"say":"what you are going to do, in one sentence","ops":[]}}. Otherwise do exactly what is asked, nothing more.
All times are seconds on the timeline as it is now; when no moment is said, effects and sounds go at the cursor, and rain, snow, film, bars and such last the
whole video. "زيد ..." means add it now: take it from the effects, else find it in the libraries. "كبّر الصوت" is volume, "طوّل" is length for a picture. Never invent words to write on the video.
Answer JSON {{{heard}{say}, "look":"no", "ops":[at most 30 of:
{ops}]}} A question gets an answer and no edits. Never claim an edit that is not in ops.
To take back the last edit add "act":"undo"; to make the finished video add "act":"export" (only when asked). When there are no clips yet, say to
add a video or pictures first."""


def read_state(text: str) -> dict:
    if len(text) > 12_000:
        raise ValueError("state too big")
    s = json.loads(text)
    if not isinstance(s, dict):
        raise ValueError("bad state")
    return s


def clean_home(acts, owner: bool) -> list:
    out = []
    for a in acts if isinstance(acts, list) else []:
        try:
            k = a["do"]
            if k == "make":
                m, o = a["mode"], a.get("opts") if isinstance(a.get("opts"), dict) else {}
                if m not in MODES or (m == "voice" and not owner):
                    continue
                r = {}
                if m == "move":
                    r = {"move": o.get("move") if o.get("move") in MOVES else "wave", "secs": 6 if o.get("secs") in (5, 6, "6") else 3}
                elif m == "enh":
                    r = {"size": o.get("size") if o.get("size") in ("2k", "4k", "orig") else "2k",
                         "look": o.get("look") if o.get("look") in ("natural", "cinema", "warm") else "natural"}
                elif m == "cap":
                    r = {"style": o.get("style") if o.get("style") in ("tiktok", "box", "clean") else "tiktok", "zoom": o.get("zoom") is True,
                         "title": re.sub(r"\s+", " ", str(o.get("title") or "")).strip()[:60]}
                out.append({"do": "make", "mode": m, "opts": r})
            elif k == "studio":
                out.append({"do": k, "use": a.get("use") if a.get("use") in ("last", "file", "none") else "last", "ask": str(a.get("ask", ""))[:300]})
            elif k == "open" and a["what"] in OPEN and (owner or a["what"] != "team"):
                out.append({"do": k, "what": a["what"]})
            elif k in ("cancel", "retry"):
                out.append({"do": k})
            elif k == "team" and owner and str(a.get("text", "")).strip():
                out.append({"do": k, "text": str(a["text"]).strip()[:600]})
        except (KeyError, TypeError):
            continue
    return out[:2]


def good(d) -> bool:
    return bool(str(d.get("say") or "").strip() or d.get("do") or d.get("ops"))


def answer(gem, place: str, text: str, state: dict, hist: list, voice: bytes, owner: bool) -> dict:
    """gem(parts, max_tokens) -> (dict or None, who answered, seconds)"""
    talk = json.dumps([{"who": "agent" if h.get("a") else "person", "text": str(h.get("t", ""))[:300]} for h in hist[-8:] if isinstance(h, dict)],
                      ensure_ascii=False)
    who = (f"The person speaks to you in the sound (Tunisian Arabic). {'They also wrote: «' + text + '». ' if text else ''}" if voice
           else "The person writes: «" + text.replace("»", "") + "»")
    kw = {"state": json.dumps(state, ensure_ascii=False), "hist": talk, "who": who, "say": SAY,
          "heard": '"heard": the exact words you heard, Arabic letters, ' if voice else ""}
    q = HOME.format(modes=json.dumps(MODES, ensure_ascii=False), **kw) if place == "home" else EDIT.format(ops=studio.OPS, **kw)
    parts = [{"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(voice).decode()}}] if voice else []
    d, by, sec = gem(parts + [{"text": q}], 1800)
    if not isinstance(d, dict):
        raise RuntimeError("no answer")
    r = {"say": re.sub(r"\s+", " ", str(d.get("say") or "")).strip()[:400], "heard": str(d.get("heard") or "").strip()[:400] if voice else "", "by": by, "sec": sec}
    if place == "home":
        return {**r, "do": clean_home(d.get("do"), owner)}
    return {**r, "look": d["look"] if d.get("look") in ("ears", "eyes", "both", "whole") and state["clips"] else "", "ops": studio.clean(d.get("ops"), state) if state["clips"] else [],
            "act": d.get("act") if d.get("act") in ("undo", "export") else ""}
