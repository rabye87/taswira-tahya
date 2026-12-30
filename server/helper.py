"""💬 The popup agent (js/chat.js): one short question or order, typed or spoken, one quick answer, and what to do about it.
On the home page it starts the app's services; in the studio it edits. The answer is data: only the known actions below,
checked here and again on the phone, so nothing it says can run anything else."""
import base64
import json
import re
from pathlib import Path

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
Answer JSON {{{heard}{write}{say}, "do": [0 to 2 actions]}}. Actions:
{{"do":"make","mode":one of the services,"opts":{{...}}}} starts it with the files already chosen; when a file is missing the app shows
the buttons to add it and starts alone right after, so still return the action and say what is missing |
{{"do":"studio","use":"last|file|none","ask":"what the agents there must do, in the person's words"}} for any editing: cutting, music, joining,
titles, montage, and for painting a new picture from words (use none, ask = "ولّد تصويرة ..." with what it shows) (last = the newest finished video, file = the video or photo chosen now) |
{{"do":"open","what":"mine|settings|team|studio"}} (mine = the finished videos) | {{"do":"cancel"}} stops the work under way, only when clearly asked |
{{"do":"retry"}} again what failed | {{"do":"team","text":"..."}} the owner wants the app itself changed or has an idea or complaint about it: it
goes to the team that improves it. When the owner asks for something the app can't do yet, use it too, with what is missing
A question, a complaint or a "how" gets an answer and no action. Start a service only when that very thing is asked: read every word, the verb decides (a photo that "talks" is not one that
"dances"; "writes the words" is not "changes the voice"). When two services fit and the files given don't tell, ask which in one short question, no action.{learned}
{mind}
Say only what is true from the services and the JSON: never say something is finished, sent or
started unless the JSON shows it (say you are starting it). Never stop at «no»: when the app can't do exactly what is asked, start the closest thing it can do, or offer it when that isn't clear, and say in a few words what is different.
A new effect, passage, colour style or button that doesn't exist is made in the editor: "studio" with their words."""

EDIT = """You are the video editor that lives in a popup of a phone editor like CapCut. Your edits are done at once, so they must be exactly what was asked.
{sight} (JSON; cursor = where the person is on the timeline; silences were measured, null = not yet, then look: ears): {state}
The talk so far: {hist}
{who}
If it can't be done well without watching or listening ({cap}"make it professional", choosing the best moments, judging
the picture), answer {{{heard}{order}"look":"ears" (only the sound matters: {cap}what is said)
or "eyes" (only the picture matters) or "both" (each does its half) or "whole" (sound and picture must be judged together: best moments, a summary),
"say":"what you are going to do, in one sentence","ops":[]}}. Otherwise do exactly what is asked, nothing more.
Read every word of the order. The verb decides: زيد / حط = add, نحّي / فسّخ = take away, نقّص / هبّط = lower or shorter (never take away), علّي / كبّر = louder or bigger, بدّل / غيّر = change what is there,
خلّي = set to; and which thing: الكتابة = the texts, الكلام = the speech, الصوت = the sound of the video, الموسيقى = the music, المقطع = one clip. Don't add anything that was not named, don't take away what was
not named. If a word can't be understood or the order has two really different meanings, don't guess: "pick" with 2 or 3 readings and "ops":[]. If all of it can't be done with the ops below, never stop at «no»:
do the closest thing now with ops, and say what you did and which part is not here yet; only for something outside a video editor "ops":[] and the closest thing by name.{wise}{learned}
{mind}
All times are seconds on the timeline as it is now; when no moment is said, effects and sounds go at the cursor, and rain, snow, film, bars and such last the
whole video. "زيد ..." means add it now: take it from the effects, else find it in the libraries. "كبّر الصوت" is volume, "طوّل" is length for a picture. Never invent words to write on the video.
Answer JSON {{{heard}{order}{parts}{write}{say}, "look":"no", "pick":[only when unsure: {{"name":"2 to 5 words in Tunisian","ops":[...]}}], "ops":[at most 30 of:
{ops}]}} A question gets an answer and no edits. Never claim an edit that is not in ops.
To take back the last edit add "act":"undo"; to make the finished video add "act":"export" (only when asked). When there are no clips yet, say to
add a video or pictures first."""


# 6.4 the editor knows the video (studio.see watched it once), decides when the order is a wish, and writes a prompt when it is asked for one
BLIND = "You do NOT see the pictures or hear the sound now: only this project"
SIGHT = """A colleague watched the videos once for you: "seen" in the JSON tells, in seconds of the timeline, what is in the picture (shots) and what is said (said), the strong moments (best) and the poor ones (weak). It may be missing: then look when it matters.
You don't see the pictures at this moment. The project"""
WISE = """
There are two kinds of orders. Exact ones name a thing, a place or a number: what is above is for them, do that and no more. Wishes are about the result («خلّي البداية أقوى», «يشدّ الناس», «ما يملّش», «حزين», «كيف الإشهار»): there you are
the editor and you decide, from "seen" (which moment begins, what is cut, where the camera comes closer, which music), for this video and not a recipe, and "say" tells what is done and why. A wish is never answered by a question alone. One small wish: 3 to 8 ops of your own.
You lead a team, and each of them sees the pictures, hears the sound and is the best at one thing: cut (what stays, order, length, speed, format), sound (music, voice, noises, volume), picture (colours, camera, effects, background, clothes, transitions), words (captions, titles, motion graphics); a reviewer
checks them at the end. A wish about the whole video, or an order with several things of two kinds or more, goes to them: "team" with one clear task for each one who is needed, and "ops":[] and "look":"no". Never send them one plain thing that you can do now.
In an order to write, the words that say where and how («تحت», «فوق», «في الوسط», «كبير», «بالأحمر», «كلمة كلمة», «اسم المحل متاعي») are instructions, never words to put on the video.
«هذا», «الراجل», «كي يطيح», «وقت اللي يضحك», «اللقطة متاع البحر» are found in "seen": use its time. A question about the video is answered from "seen".
When they say that you are not clever or didn't understand: no long excuse. Read "done" and the talk again, say in a few words what you got wrong and repair it now with ops; when nothing was done yet, ask one precise question."""
TEAM = """"team": [only when the work is for the team, 2 to 6: {"who":"cut|sound|picture|words","do":"the task for that one, complete by itself: what, where, when (seconds), the exact texts and numbers of the person; at most 30 words, Tunisian Arabic"}], """
WRITE = """"prompt": "only when they ask you for a prompt (برومت), an idea, a script or a plan of a video: the whole text, ready to be given back to you as an order: Tunisian Arabic, several lines, the length, the format, the style and colours, the music, then scene after scene with its seconds, every text to write
in «», what moves and how, and at the end what must not go wrong; 900 to 2500 characters; as hard as they ask; only what these tools can do (cut, music, sounds, effects, transitions, written and moving titles, counters, charts, lists, things drawn from shapes, moving pages); when there is a video in the project it is made for that video. Else an empty string", """


# 5.5 the talk is one conversation, not single lines
MIND = """You remember. The talk above is one conversation: a short line («كبّرها», «لا، حمرا», «أكثر», «كيما قبل», «والأخرى زادة») continues it, so work out from the talk what it is about before you
answer; ask only if the talk doesn't tell. "memory" in the JSON = what this person told you to remember: follow it in all you add, unless this very order says otherwise, and use it to answer them."""
MIND_EDIT = """ "focus" = what was touched last, newest first, with ids: «ها / هو / هاذي / هاكي / الأولى» mean it, and an order with no thing named is about it (use set / volume / drop on those ids, don't add a second one).
"done" = the last orders and what was made of them: when the person says it isn't right, change that very thing. Work like one editor: things on the picture at the same moment get different places
(top, mid, low; captions stay low), the texts of one video share one style and colour, a new sound doesn't cover the speech, and nothing already there is lost."""
# 10.2 the bar of the editor's talk: what the video is for, and what can be done next, to be picked with a tap
AIM = """
You are their partner on this video, not a machine that waits for orders. "goal" in the JSON = what the video is for, as far as it is known: every idea of yours serves it, and "say" may tell in a few words how.
When the line is not an order but talk (what they want to reach, a doubt, «شنوّة رايك», «ما نعرفش»), don't edit and don't look: "ops":[], "look":"no", and answer like a good creative director: one clear opinion about THIS video in 1 or 2 short sentences, then real choices in "opts". Two or three choices that are truly different (another idea, another feeling, another opening), never the same one in other words.
Each "ask" in "opts" is an order that names the thing, the place and the words, never a wish or a question: good, for a video about shoes: «ابدا بزوم سريع على الصباط وحط كلمات تضرب: خطوتك تحكي عليك», «بدّل الخلفية بغروب وخلّي الصباط ينطّ», «قصّ أول ثانية وزيد موسيقى حماسية»; yours are your own, for THIS video; bad: «خلّيه أقوى», «اعمل فيديو احترافي».
When there are no clips yet you still talk about the idea and the aim, and "opts" are ways to begin («اعمللي فيديو ...» makes a whole video from one sentence). After an edit, "opts" are the next steps that this video needs most.
Never make up a price, a mark, a number of customers, a date or a name: ask for it in "say"."""
OPTS = """"opts": [0 to 4 choices to tap: {"n":"2 to 5 words, Tunisian Arabic letters","ask":"the whole order as they would say it to you, Tunisian, at most 30 words, complete by itself, something the ops can really do"}], "goal": {only what THIS line newly says about the aim, else {}: "k":"sell|brand|story|teach|fun|event","of":"what it is about, 1 to 6 words of theirs","where":"short|tube|post|chat","mood":"hype|calm|lux|fun"}, """
GOAL = {"k": ("sell", "brand", "story", "teach", "fun", "event"), "where": ("short", "tube", "post", "chat"), "mood": ("hype", "calm", "lux", "fun")}
PARTS = """"parts": [each separate thing the order asks for, in its order, none left out: {"ask":"2 to 6 words, Tunisian Arabic letters","ok":true if the ops below really do it, "why":"when not ok: why, 3 to 8 words, Tunisian"}], """
KEEP = """"remember": "only when the person states a lasting wish about their videos or their name (always, never, from now on): that wish in their words, at most 14 words; else an empty string", """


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
                out.append({"do": k, "use": a.get("use") if a.get("use") in ("last", "file", "none") else "last", "ask": str(a.get("ask", ""))[:1500]})
            elif k == "open" and a["what"] in OPEN and (owner or a["what"] != "team"):
                out.append({"do": k, "what": a["what"]})
            elif k in ("cancel", "retry"):
                out.append({"do": k})
            elif k == "team" and owner and str(a.get("text", "")).strip():
                out.append({"do": k, "text": str(a["text"]).strip()[:600]})
        except (KeyError, TypeError):
            continue
    return out[:2]


DROP = re.compile(r"(^|\s)(و?(نح[يّ]|فسخ|فسّخ|امسح|احذف|شيل|طف[يّ]|بلا )\S*)")
LESS = re.compile(r"(^|\s)و?(خفض|اخفض|أخفض|نزّل|نقص|نقّص|هبط|هبّط|وطي|وطّي|صغر|صغّر|خفف|خفّف)\S*")
ADD = re.compile(r"(^|\s)و?(زيد|زبد|حط|حطّ|ضيف|أضف|اكتب|ركب|ركّب|اعمل|اعملي|دير|هات|جيب|نزيد|تزيد|نحط|تحط|منتج|خل[يّ]|بدل|بدّل|غير|غيّر|رجع|رجّع)\S*")
ADDS = {"draw", "music", "sfx", "find", "fx", "text", "sticker", "motion", "scene"}
ASKS = re.compile(r"[؟?]\s*$|(^|\s)(علاش|كيفاش|وقتاش|شنو[ّة]*|شنية|شنيّة|قدّاش|قداش|وين|فين)(\s|$)")


def odd(text: str, d: dict, state: dict) -> str:
    """What in an answer doesn't fit the order, measured with rules and no AI; "" when it fits."""
    raw = d.get("ops") or []
    ops = studio.clean(raw, state)
    yes = [x for x in parts_of(d) if x["ok"]]
    if team_of(d):
        return ""
    if len(yes) > 1 and (d.get("look") or "no") == "no" and not d.get("pick") and len(ops) + bool(d.get("act")) + bool(d.get("remember")) < len(yes):
        return f"the order has {len(yes)} things that you call done, and there are ops for only {len(ops)} of them: give the ops of every one."
    if raw and not ops and not d.get("pick"):
        return "none of the ops is allowed as written (wrong id, kind or field)."
    ks = {o["op"] for o in ops}
    if not text or not ks:
        return ""
    if re.search(r"(^|\s)(علاش|كيفاش|وقتاش|شنية|شنيّة|قدّاش|قداش)(\s|$)", text):
        return "it is a question, so it gets an answer and no edits."
    drop, less, add = bool(DROP.search(text)), bool(LESS.search(text)), bool(ADD.search(text))
    if (drop or less) and not add and ks & ADDS:
        return f"the order only takes away or lowers, and the answer adds ({', '.join(sorted(ks & ADDS))})."
    if less and not drop and not add and ks & {"remove", "drop"}:
        return "the order lowers or shortens, and the answer takes the thing away completely."
    if add and not drop and not less and ks & {"remove", "drop"} and not re.search(r"بدل|بدّل|غير|غيّر|خل|رجع|رجّع|منتج|محترف", text):
        return "the order only adds, and the answer takes something away."
    words = len(text.split())
    if words <= 4 and len(ops) > 3 + 2 * len(state["clips"]) and not (len(ops) <= 10 and WISH.search(text)) and not re.search(r"منتج|محترف|اكتب|سكوت|سكات", text):
        return f"the order is one small thing, and the answer makes {len(ops)} edits."
    if re.search(r"مطر|ثلج|نار|دخان", text) and "fx" in ks and add:
        want = {k for w, k in (("مطر", "rain"), ("ثلج", "snow"), ("نار", "fire"), ("دخان", "smoke")) if w in text and not re.search("صوت[^،,.]{0,12}" + w, text)}
        if want - {o.get("kind") for o in ops if o["op"] == "fx"}:
            return f"missing the effect {', '.join(sorted(want))}."
    return ""


def team_of(d: dict) -> list:
    """6.4 what the one who understood gives to each of the others"""
    out = [{"step": x["who"], "do": re.sub(r"\s+", " ", str(x.get("do") or "")).strip()[:240]} for x in (d.get("team") if isinstance(d.get("team"), list) else []) if isinstance(x, dict) and x.get("who") in studio.STEPS and str(x.get("do") or "").strip()][:6]
    return out if len(out) > 1 else []


def parts_of(d: dict) -> list:
    out = []
    for x in d.get("parts") if isinstance(d.get("parts"), list) else []:
        t = re.sub(r"\s+", " ", str(x.get("ask") or "")).strip()[:70] if isinstance(x, dict) else ""
        if t:
            out.append({"ask": t, "ok": x.get("ok") is not False, "why": re.sub(r"\s+", " ", str(x.get("why") or "")).strip()[:90]})
    return out[:10]


AGAIN = re.compile(r"(^|[\s،,])(لا|موش|مش|مازال\S*|أكثر|اكثر|أقل|اقل|كيما|كيف|قبل|زادة|هاذي|هذي|هاكي|هاك|الأولى|الثانية)([\s،,]|$)|^\S{2,7}(ها|هم)(\s|$)|\S\s.*\sو\S{2,}\s")


WISH = re.compile(r"أقوى|اقوى|يشدّ?|يملّ?|يهبّ?ل|طاقة|حماس|حزين|فرحان|باهي|أحسن|احسن|كيف ال|كيما|إشهار|اشهار|احترافي|محترف|برومت|prompt")


def patience(text: str, voice: bytes, v: int) -> float:
    """5.5 seconds before the quick model's answer alone is enough: a plain short order hardly waits; one with several things, one that leans on
    what was said before, or a spoken one gets the better model's reading."""
    hard = bool(voice or len(text) > 45 or len(text.split()) > 7 or AGAIN.search(text))
    if v >= 64:                      # 6.4: the plain orders are done on the phone, so what comes here deserves the better reading
        return 11.0 if hard or WISH.search(text) else 6.0
    return 8.0 if hard and v >= 55 else 3.5


def same(a: dict, b: dict, state: dict) -> bool:
    def key(d):
        return sorted((o["op"], str(o.get("kind") or o.get("what") or o.get("id") or o.get("clip") or o.get("look") or o.get("text") or o.get("r") or ""), round(float(o.get("t") or o.get("a") or 0)), round(float(o.get("v") or o.get("x") or 0), 1))
                      for o in studio.clean(d.get("ops"), state))
    ka, kb = key(a), key(b)
    return (a.get("look") or "no") == (b.get("look") or "no") and ka == kb and bool(ka or (a.get("look") or "no") != "no") and not a.get("pick") and not b.get("pick")


# ------------------------------------------------------------------ what the owner corrected: kept in the agent's database
def lessons() -> list:
    try:
        import lipsync_agent
        return json.loads((Path(lipsync_agent.memory().folder) / "global" / "orders.json").read_text(encoding="utf-8"))[:200]
    except Exception:  # noqa: BLE001
        return []


def remember(said: str, did: str, meant: str) -> int:
    import lipsync_agent
    tidy = lambda t, n: re.sub(r"\s+", " ", str(t)).strip()[:n]  # noqa: E731
    l = {"said": tidy(said, 160), "wrong": tidy(did, 160), "meant": tidy(meant, 200)}
    if not l["said"] or not l["meant"]:
        return 0
    al = [l] + [x for x in lessons() if x.get("said") != l["said"]]
    p = Path(lipsync_agent.memory().folder) / "global" / "orders.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(al[:200], ensure_ascii=False), encoding="utf-8")
    try:
        lipsync_agent.db_push([], "an order was corrected")
    except Exception:  # noqa: BLE001
        pass
    return len(al)


def taught(state: dict, owner: bool) -> str:
    l = [x for x in (state.pop("learned", None) or []) if isinstance(x, dict)][:12] + (lessons()[:30] if owner else [])
    seen, out = set(), []
    for x in l:
        s = str(x.get("said", ""))[:160]
        if s and s not in seen:
            seen.add(s)
            out.append(f"«{s}» was done wrong ({str(x.get('wrong') or '')[:120]})" + (f"; it meant: «{str(x['meant'])[:200]}»" if x.get("meant") else ""))
    return "\nThis person's own corrections, follow them: " + " | ".join(out[:30]) if out else ""


def opts_of(d: dict) -> list:
    """the choices that the AI offers: a short name and a whole order, no line that leads anywhere"""
    out, seen = [], set()
    for x in d.get("opts") if isinstance(d.get("opts"), list) else []:
        n, a = (re.sub(r"\s+", " ", str(x.get(k) or "")).strip() for k in ("n", "ask")) if isinstance(x, dict) else ("", "")
        if not (2 <= len(n) <= 60 and 2 <= len(a) <= 260) or re.search(r"https?:|www\.|[<>{}]", n + a) or not re.search(r"[\u0621-\u064a]", n) or a in seen:
            continue
        seen.add(a)
        out.append({"n": n[:44], "ask": a})
    return out[:4]


def goal_of(d: dict) -> dict:
    g = d.get("goal") if isinstance(d.get("goal"), dict) else {}
    r = {k: g[k] for k, l in GOAL.items() if g.get(k) in l}
    of = re.sub(r"\s+", " ", re.sub(r"[<>{}]", "", str(g.get("of") or ""))).strip()
    return {**r, **({"of": of[:60]} if 1 < len(of) else {})}


def good(d) -> bool:
    return bool(str(d.get("say") or "").strip() or d.get("do") or d.get("ops") or d.get("prompt") or d.get("team"))


def question(place: str, text: str, state: dict, hist: list, voice: bytes, owner: bool, book=None, who: str = "") -> tuple:
    """what the agent is asked -> (the question, how long a quick answer is waited for, the app's version). who: 6.13 the training ground asks several orders at once"""
    if isinstance(state.get("goal"), dict):
        state["goal"] = {str(k)[:14]: str(x)[:160] for k, x in list(state["goal"].items())[:6]}
    else:
        state.pop("goal", None)
    learned = taught(state, owner)
    v = state.get("v") if isinstance(state.get("v"), int) else 0
    if place != "home" and v >= 64:
        import gym
        learned += gym.told(text, owner) if book is None else book
    state["memory"] = [str(x)[:160] for x in state.get("memory") or [] if isinstance(x, str)][:24] if isinstance(state.get("memory"), list) else []
    soon = patience(text, voice, v)
    talk = json.dumps([{"who": "agent" if h.get("a") else "person", "text": str(h.get("t", ""))[:300]} for h in hist[-16:] if isinstance(h, dict)],
                      ensure_ascii=False)
    who = who or (f"The person speaks to you in the sound (Tunisian Arabic). {'They also wrote: «' + text + '». ' if text else ''}" if voice
           else "The person writes: «" + text.replace("»", "") + "»")
    cap = "" if (state.get("v") or 0) >= 46 else "captions of what is said, "          # 4.6: captions are an edit of their own
    kw = {"cap": cap, "state": json.dumps(state, ensure_ascii=False), "hist": talk, "who": who, "say": (KEEP if v >= 55 else "") + (OPTS if v >= 102 and place != "home" else "") + SAY,
          "heard": '"heard": the exact words you heard, Arabic letters, ' if voice else "", "learned": learned, "mind": MIND + (MIND_EDIT if place != "home" else "") + (AIM if v >= 102 and place != "home" else "") if v >= 55 else "", "parts": PARTS if v >= 55 else "",
          "sight": SIGHT if state.get("seen") else BLIND, "wise": WISE if v >= 64 else "", "write": ((TEAM if place != "home" else "") + WRITE) if v >= 64 else "",
          "order": '"order": what the person wants, word by word, in plain English, '}
    q = HOME.format(modes=json.dumps(MODES, ensure_ascii=False), **kw) if place == "home" else EDIT.format(ops=studio.ops_for(state), **kw)
    return q, soon, v


def answer(gem, place: str, text: str, state: dict, hist: list, voice: bytes, owner: bool, sure=None, book=None) -> dict:
    """gem(parts, max_tokens) -> (dict or None, who answered, seconds); sure(parts, max_tokens, same, odd, heavy) -> the same + does it fit the order.
    book: 6.5 the lessons of the training ground, only given by the training itself (gym.py), which tries them out"""
    q, soon, v = question(place, text, state, hist, voice, owner, book)
    parts = [{"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(voice).decode()}}] if voice else []
    fits = True
    if sure and place == "home":
        d, by, sec, fits = sure(parts + [{"text": q}], 1800 if v < 64 else 4000, lambda a, b: bool(a.get("do")) and clean_home(a.get("do"), owner) == clean_home(b.get("do"), owner),
                                lambda x: "it is a question, so it gets an answer and no work is started." if ASKS.search(text or str(x.get("heard") or "")) and any(k["do"] in ("make", "studio") for k in clean_home(x.get("do"), owner)) else "", lambda x: False, soon)
        if d and not fits:
            d = {**d, "do": []}
    elif sure:
        d, by, sec, fits = sure(parts + [{"text": q}], 4500 if (state.get("v") or 0) >= 52 else 1800, lambda a, b: same(a, b, state), lambda x: odd(text or str(x.get("heard") or ""), x, state),
                                lambda x: bool({o["op"] for o in studio.clean(x.get("ops"), state)} & {"remove", "drop", "cut"}), soon)
    else:
        d, by, sec = gem(parts + [{"text": q}], 1800)
    if isinstance(d, dict) and v >= 102 and place != "home" and not d.get("ops") and ASKS.search(text or str(d.get("heard") or "")) and opts_of(d):
        d = {**d, "look": "no"}                                              # they asked for an opinion: nothing is changed behind their back
    return outcome(d, by, sec, fits, place, state, voice, owner, v)


def outcome(d, by, sec, fits, place: str, state: dict, voice: bytes, owner: bool, v: int) -> dict:
    """the answer as it came -> what the app may do with it"""
    if not isinstance(d, dict):
        raise RuntimeError("no answer")
    r = {"say": re.sub(r"\s+", " ", str(d.get("say") or "")).strip()[:400], "heard": str(d.get("heard") or "").strip()[:400] if voice else "", "by": by, "sec": sec}
    if v >= 64 and len(str(d.get("prompt") or "").strip()) > 80:
        r["prompt"] = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", str(d["prompt"]).replace("\\n", "\n"))).strip()[:4000]
    if v >= 55 and str(d.get("remember") or "").strip():
        r["remember"] = re.sub(r"\s+", " ", str(d["remember"])).strip()[:160]
    if place == "home":
        return {**r, "do": clean_home(d.get("do"), owner)}
    if v >= 102:
        r.update({k: x for k, x in (("opts", opts_of(d)), ("goal", goal_of(d))) if x})
    pick = []
    for x in d.get("pick") if isinstance(d.get("pick"), list) and state["clips"] else []:
        ops = studio.clean(x.get("ops"), state) if isinstance(x, dict) else []
        if ops and str(x.get("name") or "").strip():
            pick.append({"name": re.sub(r"\s+", " ", str(x["name"])).strip()[:40], "ops": ops})
    if len(pick) > 1:
        r["pick"] = pick[:3]
        d = {**d, "ops": [], "look": ""}
    if v >= 64 and state["clips"] and team_of(d) and not r.get("pick"):
        return {**r, "team": team_of(d), "look": "", "ops": [], "act": ""}
    if not fits and not r.get("pick"):
        r["sure"] = False
        if d.get("ops") and state["clips"] and not studio.clean(d.get("ops"), state):
            r["say"] = "فهمتك، أما هذي ما نجّمتش نعملها. قلّي بكلام آخر ولا اختار من الأزرار اللوطانية."
    if v >= 55 and len(parts_of(d)) > 1:
        r["parts"] = parts_of(d)
    return {**r, "look": d["look"] if d.get("look") in ("ears", "eyes", "both", "whole") and state["clips"] else "", "ops": studio.clean(d.get("ops"), state) if state["clips"] else [],
            "act": d.get("act") if d.get("act") in ("undo", "export") else ""}
