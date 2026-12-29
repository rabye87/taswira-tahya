"""🎨 7.0 The painter in the owner's chat (painter.py does the work). Telegram's side of it, through the bridge:

  «رسّام: جمل ماشي في الصحراء» or /draw ...   it draws, then three moments of the film come back in one picture (a short silent clip: the bridge sends videos
  and documents, not photos). Under it four keys: he likes it, he doesn't, make the video, draw it again. «بدّل: ...» changes the last one.
  Every evening when there is something new: a copy of all it knows (rassam-<day>.zip), and one drawing it made alone, for his word.
  That zip sent back to the bot brings everything back.

Every function here is called for the owner only: bot_sender.py asks is_owner() before."""
import base64
import binascii
import json
import re
import subprocess
import threading
import time
from pathlib import Path

import painter as P

UP, DOWN, FILM, AGAIN = "🎨👍 عجبتني", "🎨👎 ما عجبتنيش", "🎬 اعملها فيديو", "🔁 عاود ارسمها"
KEYS = {"keyboard": [[{"text": UP}, {"text": DOWN}], [{"text": FILM}, {"text": AGAIN}]], "resize_keyboard": True}
OFF = {"remove_keyboard": True}
DOOR = "🎨 الرسّام"
TRY = {"keyboard": [[{"text": DOOR}], [{"text": "رسّام: جمل ماشي في الصحراء وقت الغروب"}], [{"text": "رسّام: حوت ملوّن يعوم تحت البحر"}]], "resize_keyboard": True, "one_time_keyboard": True}
ORDER = re.compile(r"^\s*(?:/draw(?:@\w+)?|🎨|(?:يا\s+)?(?:ال)?رس[ّ]?ام)(?=$|[\s:：،])\s*[:：،]?\s*(.*)$", re.S)
CODE = re.compile(r"^\s*(?:ا?رسم(?:لي|ي)?|صو[ّ]?ر(?:لي)?|اعمل(?:لي)?)\s+(?:لي\s+)?(?:بالكود|موشن)\s*[:：،]?\s+(\S.*)$", re.S)
CHANGE = re.compile(r"^\s*بد[ّ]?ل\s*[:：]\s*(\S.*)$", re.S)
W = {"tell": None, "out": None, "link": None, "dir": None, "ffmpeg": "ffmpeg", "busy": lambda: False}        # what bot_sender.py lends it
_last: dict = {}                                                                     # chat -> the drawing its keys are about


def wire(**k):
    W.update(k)


def last(cid) -> str:
    """the drawing that the keys are about: the last one shown in this chat, also after a restart"""
    return _last.get(cid) or P.load().get("shown") or ""


def shown(cid, i):
    _last[cid] = i
    P.load()["shown"] = i
    P.save()


def _file(name) -> Path:
    d = Path(W["dir"]())
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("ras-*"):                                                        # Telegram has taken it long ago
        if time.time() - f.stat().st_mtime > 6 * 3600:
            f.unlink(missing_ok=True)
    return d / name


def clip(jpg: bytes, out: Path) -> Path:
    """The picture as three seconds of silent video."""
    r = subprocess.run([W["ffmpeg"], "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", "1", "-i", "pipe:0", "-vf", "tpad=stop_mode=clone:stop_duration=3,fps=8,scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p",
                        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-t", "3", "-movflags", "+faststart", str(out)], input=jpg, capture_output=True, timeout=90)
    if r.returncode:
        raise RuntimeError("clip: " + r.stderr[-150:].decode(errors="replace"))
    return out


def picture(cid, i, text):
    """The stills of a drawing, with the four keys"""
    jpg = P.still_of(i)
    p = {"chat_id": cid, "reply_markup": KEYS}
    if jpg:
        W["out"].append({"method": "sendVideo", "params": {**p, "video": W["link"](clip(jpg, _file(f"ras-{i}.mp4"))), "caption": text[:1000]}})
    else:
        W["out"].append({"method": "sendMessage", "params": {**p, "text": text}})
    shown(cid, i)


def _ready(cid):
    def done(j):
        if j["state"] != "ready":
            return W["tell"](cid, "⚠️ " + j["say"])
        x = P.one(j["drawing"])
        try:
            picture(cid, x["id"], f"🎨 «{x['order'][:200]}»\nلقطات من الفيلم، وهو يعطي روحو {round(x['mark'] * 100)} على 100.\n\nعجبتك؟ قلّي باش يتعلّم. تحب تبدّل حاجة؟ اكتب «بدّل: ...»")
        except Exception as e:  # noqa: BLE001
            print("[painter] stills:", type(e).__name__, str(e)[:160], flush=True)
            W["tell"](cid, "⚠️ الرسمة كملت، أما ما نجّمتش نبعث التصاور. عاود اطلبها.")
    return done


def _film(cid):
    def done(j):
        if j["state"] != "done":
            return W["tell"](cid, "⚠️ " + j["say"])
        W["out"].append({"method": "sendVideo", "params": {"chat_id": cid, "video": W["link"](Path(j["file"])), "caption": f"🎬 «{j['order'][:200]}»\nمرسوم بالكود الكل، بلا صوت."}})
    return done


HOW = ("🎨 الرسّام: تقلّو شنوّة تحب تشوف، يكتب الكود، يرسم، يتفرّج في الرسمة ويصلّحها، ومبعد يبعثلك لقطات قبل الفيديو.\n\n"
       "• «رسّام: جمل ماشي في الصحراء وقت الغروب»\n• «بدّل: كبّر الجمل وزيد نجوم» يبدّل في آخر رسمة\n• «رسّام: نسخة» يبعثلك الداتا الكل في ملف\n\n"
       "كل فيلم فيه 3 مشاهد وستيل آخر. تحب ستيل معيّن؟ زيدو في الطلب: «بالحبر»، «نيون»، «ورق مقصوص»، «مائي»...\nعندك تصويرة عجبك ستيلها؟ علّمهالو من صفحة الرسّام في التطبيق.\n\n"
       "ويتعلّم وحدو: كي السرفار يكون فارغ يدخل لمتاحف وأفلام مفتوحة، ياخو منها الألوان والضو والحركة. «رسّام: اتعلّم» يخلّيه يخرج توّا.\n\n"
       "كل 👍 و 👎 متاعك يتعلّم منها. والملف متاع الداتا، كي تعاود تبعثهولي، يرجّع كل شي.")


def state() -> str:
    v = P.view()
    l = [HOW, "", f"📚 {v['lib']} قطعة في المكتبة" + (f"، منهم {len(v['parts'])} تعلّمهم وحدو" if v["parts"] else "") + f" · {v['all']} رسمة محفوظة · 👍 {v['liked']} · دروس: {v['rules']}"]
    if v["school"]["pics"] or v["school"]["films"]:
        l.append(f"🏛️ تعلّم من {v['school']['pics']} لوحة و{v['school']['films']} فيلم مفتوحين")
    if v["exam"]:
        a, b = v["exam"][0]["mark"], v["exam"][-1]["mark"]
        l.append(f"📏 الامتحان (نفس الـ 12 طلب كل مرّة): الرسم {b}" + (f" والحركة {v['exam'][-1]['move']}" if "move" in v["exam"][-1] else "") + " على 100" + (f"، أول مرّة كان {a}" if len(v["exam"]) > 1 else ""))
    else:
        l.append("📏 مازال ما عدّاش الامتحان. يعدّيه وحدو كي السرفار يكون فارغ.")
    if not v["on"]:
        l.append("⚠️ موقّف توّا: " + ("يحضّر في روحو، عاود بعد دقيقة." if "module" in v["why"].lower() else "البلاصة المسكّرة اللي يخدم فيها الكود ما تحلّتش في السرفار هذا."))
    return "\n".join(l)


ANEW = P.ANEW


def order(cid, text, say, of=None, wish="", done=None, p=None, want="") -> str:
    """-> the name of its job, or nothing"""
    try:
        i = P.start(text, done or _ready(cid), of=of, wish=wish, p=p, want=want)
        say("🔁 نبدّل فيها، ونبعثلك اللقطات." if wish else f"✍️ نرسم «{text[:80]}»: نكتب الكود، نشوف الرسمة ونصلّحها، ومبعد نبعثلك اللقطات.")
        return i
    except P.No:
        say("هذي ما نرسمهاش.")
    except RuntimeError as e:
        say("⏳ عندي رسمة قاعد نخدم فيها. كي تكمل ابعثلي الجديدة." if "busy" in str(e) else "⚠️ الرسّام مازال يحضّر في روحو في السرفار. عاود بعد دقيقتين.")
    return ""


def on_text(cid: int, text: str, say) -> bool:
    """A message of the owner's -> True when it was for the painter. say(text, markup=None) answers at once"""
    if text in (UP, DOWN, FILM, AGAIN):
        x = P.one(last(cid))
        if not x:
            say("ما عنديش رسمة محفوظة. اكتب «رسّام: ...» وقلّي شنوّة نرسم.", OFF)
        elif text == FILM:
            i = x["id"]
            if P.busy():
                say("⏳ عندي رسمة قاعد نخدم فيها. كي تكمل عاود اضغط.")
            else:
                P.film(i, _file(f"ras-film-{i}.mp4"), _film(cid), ffmpeg=W["ffmpeg"])
                say(f"🎬 نعمل في الفيديو متاع «{x['order'][:80]}». نبعثهولك كي يكمل.")
        elif text == AGAIN:
            order(cid, x["order"], say, of=x["id"], wish=ANEW)
        elif text == UP:
            threading.Thread(target=lambda: W["tell"](cid, P.rate(x["id"], True)), daemon=True).start()        # its new parts are tried behind the wall: some seconds
        else:
            say(P.rate(x["id"], False))
        return True
    g = CHANGE.match(text)
    if g and P.one(last(cid)):
        x = P.one(last(cid))
        P.said(x["id"], g[1])
        order(cid, x["order"], say, of=x["id"], wish=g[1].strip())
        return True
    if text == DOOR:
        say(state(), TRY)
        return True
    g = ORDER.match(text) or CODE.match(text)
    if not g:
        return False
    what = (g[1] or "").strip()
    if not what:
        say(state(), TRY)
    elif re.fullmatch(r"(?:ا?تعل[ّ]?م|اخرج\s+تعل[ّ]?م|learn)(?:\s+(?:وحدك|توّ?ا))?", what):
        ok = P.go_out(lambda l: W["tell"](cid, out_said(l)))
        say("🏛️ خارج نتعلّم: 3 لوحات من متاحف مفتوحة وفيلمين مفتوحين. نقلّك شنوّة تعلّمت كي نرجع." if ok else BUSY)
    elif re.fullmatch(r"(?:ال)?(?:نسخ[ةه]|داتا|copy)", what):
        threading.Thread(target=copy, args=(cid, True), daemon=True).start()
    else:
        order(cid, what, say)
    return True


def out_said(l) -> str:
    return "🏛️ رجعت:\n" + "\n".join("• " + x for x in l) if l else "🏛️ خرجت وما رجعتش بحاجة جديدة المرّة هذي: يا المواقع المفتوحة ما جاوبوش، يا الحصّة المجانية كملت. نعاود وحدي في الليل."


def hello(cid, why=""):
    """Once, when it starts for the first time on this server (or can't): the owner is told, with keys to press"""
    d = P.load()
    if d.get("hello") == (why or "yes"):
        return
    d["hello"] = why or "yes"
    P.save(push=True, note="the painter started")
    if why:
        W["tell"](cid, "🎨 الرسّام دخل للسرفار أما موقّف: البلاصة المسكّرة اللي يخدم فيها الكود ما تحلّتش. السبب: " + why[:160])
    else:
        W["out"].append({"method": "sendMessage", "params": {"chat_id": cid, "text": "🎨 الرسّام حاضر ويخدم في السرفار متاعك.\n\nاضغط على طلب من اللوطا، ولا اكتب طلبك: «رسّام: ...»", "reply_markup": TRY}})


# ------------------------------------------------------------------ the sheet in the app (js/painter.js), the same work
BUSY = "عندي رسمة قاعد نخدم فيها. كي تكمل عاود اضغط."
_seen: dict = {}                                                                     # uid -> when the app last looked: who is looking needs no message


def _there(uid):
    return time.time() - _seen.get(uid, 0) < 15


def _film_file(i) -> Path:
    return Path(W["dir"]()) / f"ras-film-{i}.mp4"


def view(uid) -> dict:
    _seen[uid] = time.time()
    v = P.view(12)
    for x in v["drawn"]:
        x["film"] = _film_file(x["id"]).exists() and P.jobs.get("v" + x["id"], {}).get("state") != "film"
    j = next((j for s in (("draw", "film"), ("wait",)) for j in v["jobs"] if j["state"] in s), None)
    bad = next((j for j in v["jobs"] if j["state"] == "failed" and time.time() - P.jobs[j["id"]]["t"] < 900), None)
    last = P.one((P.jobs.get(max(P.jobs, key=lambda k: P.jobs[k]["t"], default="")) or {}).get("drawing") or "")          # 7.1 the editor asks for the one it ordered
    v["place"] = {"id": last["id"], "job": next((k for k, j in P.jobs.items() if j.get("drawing") == last["id"] and j["state"] == "ready"), ""), "order": last["order"], "rate": last.get("rate", 0), "as": "over" if last.get("over") else "scene", "film": _film_file(last["id"]).exists() and P.jobs.get("v" + last["id"], {}).get("state") != "film"} if last and (last.get("over") or last.get("scene")) else None
    return {**{k: v[k] for k in ("on", "looks", "styles", "place", "drawn", "all", "liked", "lib", "rules", "exam", "school")}, "out": (v["now"] or {}).get("t", "") if P.S["now"] and not P.busy() else "", "why": "" if v["on"] else "soon" if "module" in v["why"].lower() else "wall", "own": len(v["parts"]),
            "now": j and {**j, "pic": bool(P.jobs[j["id"]].get("jpg"))}, "bad": bad and {"id": bad["id"], "say": bad["say"]}}


def where(raw: str):
    """7.1 the place in his video that the editor sends: {as, secs, ratio, words, pics: [JPEG in base64], at, all, about}. ValueError when it isn't one"""
    if not raw:
        return None, {}
    if len(raw) > 1_600_000:
        raise ValueError("too big")
    try:
        q = json.loads(raw)
        pics = [base64.b64decode(x, validate=True) for x in q.get("pics") or []]
        return P.place(q.get("as"), q.get("secs"), q.get("ratio"), q.get("words") or "", pics), q
    except (TypeError, AttributeError, binascii.Error) as e:
        raise ValueError("not a place") from e


def do(uid, act, text="", i="", place="", want="") -> dict:
    """One tap in the app -> {ok, say}. KeyError: no such drawing; ValueError: no such act"""
    if act == "look":                                                                # 9.5 a picture that he likes: its style is learned, the picture isn't kept
        return look(place)
    if act == "learn":                                                               # it goes to the open museums and films now
        ok = P.go_out()
        return {"ok": ok, "say": "خرج يتعلّم: 3 لوحات من متاحف مفتوحة وفيلمين مفتوحين." if ok else BUSY}
    if act == "unlook":
        if not P.forget_look(i):
            raise KeyError(i)
        return {"ok": True, "say": "نحّينا الستيل هذا."}
    p, q = where(place)
    if act == "ideas":
        if not p:
            raise ValueError(act)
        n = lambda k: float(q[k]) if isinstance(q.get(k), (int, float)) and 0 <= q[k] < 1e5 else 0.0  # noqa: E731
        l = P.ideas(p, n("at"), n("all"), str(q.get("about") or ""))
        return {"ok": bool(l), "ideas": l, "say": "" if l else "ما جاتنيش فكرة توّا. اكتبلي إنت شنوّة تحب."}
    said = []
    answer = lambda t, markup=None: said.append(t)  # noqa: E731
    _seen[uid] = time.time()
    if act in ("draw", "change", "again", "film") and P.busy():                      # the sheet shows one thing being made
        return {"ok": False, "say": BUSY}
    if act == "draw":
        if not text.strip():
            raise ValueError(act)
        ok = order(uid, text, answer, done=_app_ready(uid, p), p=p, want=want if want in P.PF.LOOKS or want in {s["id"] for s in P.load().get("styles") or []} else "")
        return {"ok": bool(ok), "job": ok, "say": "" if ok else said[0]}
    x = P.one(i)
    if not x:
        raise KeyError(i)
    if act in ("change", "again"):
        if act == "change":
            if not text.strip():
                raise ValueError(act)
            P.said(i, text)
        if bool(p) != bool(x.get("over") or x.get("scene")):
            raise ValueError("its place in the video")
        ok = order(uid, x["order"], answer, of=i, wish=text.strip() if act == "change" else ANEW, done=_app_ready(uid, p), p=p)
        return {"ok": bool(ok), "job": ok, "say": "" if ok else said[0]}
    if act in ("up", "down"):
        return {"ok": True, "say": P.rate(i, act == "up")}
    if act == "film":
        if _film_file(i).exists():
            return {"ok": True, "say": ""}
        P.film(i, _file(f"ras-film-{i}.mp4"), (lambda j: None) if x.get("over") or x.get("scene") else _app_film(uid), ffmpeg=W["ffmpeg"])
        return {"ok": True, "say": ""}
    raise ValueError(act)


def look(raw: str) -> dict:
    if len(raw) > 1_600_000:
        raise ValueError("too big")
    try:
        jpg = base64.b64decode(json.loads(raw)["pics"][0], validate=True)
    except (TypeError, KeyError, IndexError, binascii.Error) as e:
        raise ValueError("not a picture") from e
    try:
        s = P.learn_look(jpg)
    except RuntimeError:
        return {"ok": False, "say": "ما نجّمتش نشوف التصويرة توّا. عاود بعد شويّة."}
    return {"ok": True, "id": s["id"], "say": f"تعلّمت الستيل «{s['name']}». الفيلم الجاي ينجّم يكون بيه."}


def _app_ready(uid, p=None):
    """who left the app gets the pictures in Telegram, who is looking sees them there"""
    def done(j):
        if p:                                                                        # it belongs to a video that is in the editor: only there can it be seen in its place
            if not _there(uid):
                W["tell"](uid, "🎨 الرسمة متاع الفيديو حاضرة. ارجع للمونتاج باش تشوفها." if j["state"] == "ready" else "⚠️ " + j["say"])
            return
        if j["state"] == "ready":
            shown(uid, j["drawing"])
        if not _there(uid):
            _ready(uid)(j)
    return done


def _app_film(uid):
    def done(j):
        if j["state"] == "done" or not _there(uid):                                  # the film goes to the chat in any case: from there it is kept and shared
            _film(uid)(j)
    return done


def file(i: str, what: str):
    """-> the stills as bytes, the film's path, or None"""
    if what == "jpg":
        return (P.jobs.get(i) or {}).get("jpg") or P.laid.get(i) or (P.still_of(i) if P.one(i) else None) or None
    if what == "mp4" and P.one(i) and _film_file(i).exists() and P.jobs.get("v" + i, {}).get("state") != "film":
        return _film_file(i)
    return None


# ------------------------------------------------------------------ kept in Telegram
def copy(cid, asked=False) -> bool:
    try:
        st, d = P.stamp(), P.load()
        if not d["drawn"] and not d["rules"]:
            if asked:
                W["tell"](cid, "مازال ما عندي حتى رسمة محفوظة.")
            return False
        f = P.pack(_file(f"rassam-{time.strftime('%Y-%m-%d', time.gmtime(time.time() + 3600))}.zip"))
        W["out"].append({"method": "sendDocument", "params": {"chat_id": cid, "document": W["link"](f), "caption": f"💾 الداتا متاع الرسّام: {len(d['drawn'])} رسمة بالكود والتصاور والتقييم متاعك، {len(d['parts'])} قطعة و{len(d['rules'])} دروس تعلّمهم · {f.stat().st_size / 1e6:.1f} MB\nباش ترجّعهم للسرفار، ابعثلي الملف هذا."}})
        d["copied"], d["copy_at"] = st, int(time.time())
        P.save()
        return True
    except Exception as e:  # noqa: BLE001
        print("[painter] copy:", type(e).__name__, str(e)[:160], flush=True)
        if asked:
            W["tell"](cid, "⚠️ ما نجّمتش نحضّر النسخة. عاود بعد شويّة.")
        return False


def back(cid, data: bytes):
    """the owner sent a copy back"""
    try:
        n = P.unpack(data)
        W["tell"](cid, f"✅ رجعت الداتا متاع الرسّام: {n['drawn']} رسمة، {n['parts']} قطعة، {n['rules']} دروس. اللي كان هوني قعد في بلاصتو." if any(n.values()) else "✅ كل اللي في الملف موجود عندي ديجا.")
    except Exception as e:  # noqa: BLE001
        print("[painter] back:", type(e).__name__, str(e)[:160], flush=True)
        W["tell"](cid, "⚠️ الملف هذا موش نسخة صحيحة من الرسّام. ما بدّلنا شي.")


def evening(cid):
    """once a day: the copy when something is new, and one drawing of its own for his word"""
    d, now = P.load(), time.time()
    hour = time.gmtime(now + 3600).tm_hour
    if not 19 <= hour < 23 or now - d.get("evening", 0) < 20 * 3600:
        return
    d["evening"] = int(now)
    P.save()
    if d.get("copied") != P.stamp():
        copy(cid)
    x = next((x for x in reversed(d["drawn"]) if x.get("self") and not x.get("rate") and not x.get("asked") and now - x["at"] < 3 * 86400), None)
    if x:
        x["asked"] = True
        picture(cid, x["id"], f"🎨 اليوم الرسّام تدرّب وحدو ورسم هذي: «{x['order']}».\nعجبتك ولا لا؟ كلمتك هي اللي تعلّمو.")
