"""🎬 10.0 The director for its owner, in his chat and in the app (makhrej.py does the work):

  «مخرج: ...», /film ..., or simply «اخلقلي فيديو على ...»: any language, from three words to a whole page. It answers with one picture of all the scenes and with
  the list of what was carried out; under it: make the film, change something, like, don't like. «بدّل: ...» changes the last one. The film comes when he has
  seen the scenes and tapped.

Every function here is called for the owner only: bot_sender.py asks is_owner() before."""
import re
import shutil
import threading
import time
from pathlib import Path

import makhrej as M

DOOR, FILM, OTHER, CHANGE_KEY, UP, DOWN = "🎬 المخرج", "🎬 ركّب الفيديو", "💡 فكرة أخرى", "✏️ بدّل حاجة", "🎬👍 عجبني", "🎬👎 ما عجبنيش"
KEYS = {"keyboard": [[{"text": FILM}], [{"text": OTHER}, {"text": CHANGE_KEY}], [{"text": UP}, {"text": DOWN}]], "resize_keyboard": True}
AFTER = {"keyboard": [[{"text": UP}, {"text": DOWN}], [{"text": OTHER}, {"text": CHANGE_KEY}]], "resize_keyboard": True}
TRY = {"keyboard": [[{"text": "مخرج: حكاية 3 دقايق: بالون أحمر ضاع من طفل وشاف العالم"}], [{"text": "مخرج: حكاية 10 دقايق على طفلة وفنار قديم"}], [{"text": "مخرج: علاش السماء زرقة؟ 30 ثانية بصوت راجل"}]], "resize_keyboard": True, "one_time_keyboard": True}
ORDER = re.compile(r"^\s*(?:/film(?:@\w+)?|🎬(?=\s*(?:[:：]|$))|(?:يا\s+)?(?:ال)?مخرج|director|r[ée]alisateur)(?=$|[\s:：،,])\s*[:：،,]?\s*(.*)$", re.S | re.I)
_VID = r"(?:فيديو\w*|فديو|فيلم|ريل|برومو|إعلان|اعلان|نيوز|نشر[ةه]|vid[ée]o|film|reel|clip|commercial|animation|news)"
SAID = re.compile(rf"^\s*(?:نحب(?:ك)?\s+)?(?:ا?خلق(?:لي|يلي|ي)?|ا?صنع(?:لي|ي)?|ا?عمل(?:لي|ي|يلي)?|أنشئ|create|make|generate|produce|cr[ée]e[rz]?|fais|r[ée]alise)\b[^.\n]{{0,40}}?{_VID}", re.I)
CHANGE = re.compile(r"^\s*بد[ّ]?ل\s*[:：]?\s*(\S.*)$", re.S)
W = {"tell": None, "out": None, "link": None, "dir": None, "ffmpeg": "ffmpeg", "ask": None, "say": None, "facts": None, "find": None, "real": None, "workers": 2}      # what bot_sender.py lends it
jobs, made = {}, {}                                                                  # what is being made; what is ready, the last ones only (their pictures are big)
_one = threading.Lock()                                                              # one film at a time: the server is small
_last: dict = {}
_change: dict = {}                                                                   # chat -> since when a change is awaited
_seen: dict = {}
KEEP = 4


def wire(**k):
    W.update(k)


def busy() -> bool:
    return any(j["state"] in ("wait", "make", "film") for j in jobs.values())


def folder(i="") -> Path:
    return Path(W["dir"]()) / ("film-" + re.sub(r"\W", "", i) if i else "")


def _bare(t):
    return re.sub(r"^[^\w«]+", "", t)


# ------------------------------------------------------------------ the work
def start(order, done, of=None, wish="") -> str:
    """The order in the background; done(job) when the scenes are ready to be looked at, or when it failed"""
    import draw as DR
    if DR.refused(order + " " + wish):
        raise M.No()
    if busy():
        raise RuntimeError("busy")
    for k in [k for k, j in jobs.items() if time.time() - j["t"] > 86400]:
        jobs.pop(k)
    i = f"j{int(time.time() * 1000) % 10 ** 9}"
    j = jobs[i] = {"id": i, "order": order, "state": "make", "t": time.time(), "say": "يقرا في الطلب متاعك", "of": of, "steps": []}

    def on(t, jpg=None):
        if re.sub(r"\d+", "", j["say"]) != re.sub(r"\d+", "", t):
            j["steps"] = (j["steps"] + [j["say"]])[-9:]
        j["say"] = t
        if jpg:
            j["jpg"] = jpg

    def go():
        with _one:
            try:
                r = M.prepare(made[of]["order"] if of else order, W["ask"], W["say"], W["facts"], W["find"], on, date=time.strftime("%d/%m/%Y", time.gmtime(time.time() + 3600)), base=made.get(of), wish=wish)
                for k in list(made)[:-KEEP + 1]:
                    made.pop(k, None)
                made[r["id"]] = r
                M.save(push=True)
                j.update(state="ready", film=r["id"], jpg=r["board"], say="المشاهد حاضرين")
                threading.Thread(target=_store, args=(r,), daemon=True).start()
            except M.No:
                j.update(state="failed", say="هذي ما نعملوهاش.")
            except Exception as e:  # noqa: BLE001
                import traceback
                print("[director]", type(e).__name__, str(e)[:200], traceback.format_exc()[-600:], flush=True)
                j.update(state="failed", say="ما لقيتش مصدر موثوق للخبر هذا، وما نحبّش نخترع. ابعثلي الخبر بتفاصيلو ونعملو." if str(e) == "no facts" else
                         ("التصاور المجانية متاع اليوم وفاو. " + ("الفيلم متاعك قاعد كيما هو، عاود اطلب التبديلة غدوة." if of else "الفيلم الطويل يلزمو برشا رسم: عاود اطلبو غدوة الصباح.")) if str(e) == "no pictures left" else
                         "الذكاء المجاني ما جاوبش توّا. عاود بعد شويّة." if "answer" in str(e) or "no plan" in str(e) else "ما نجّمتش نكمّل الفيديو. عاود ابعثلي الطلب.")
        done(j)
    threading.Thread(target=go, daemon=True).start()
    return i


# 10.7 what is made stands in the owner's own Telegram chat (filmbase.py): the server may sleep, the work doesn't get lost
def _store(r) -> None:
    import filmbase
    try:
        filmbase.keep("r-" + r["id"], filmbase.freeze(r), now=True, title=str(r.get("title") or "")[:80], at=int(time.time()), going=0)
    except Exception as e:  # noqa: BLE001 - it stays on this server only
        print("[director] not kept:", type(e).__name__, str(e)[:160], flush=True)


def _fetch(i, wait=150) -> bool:
    """a project that this server has lost -> it is there again"""
    if i in made:
        return True
    import filmbase
    b = filmbase.bring("r-" + i, wait) if re.fullmatch(r"m\d{1,9}", i or "") else None
    if not b:
        return False
    try:
        r = filmbase.thaw(b)
    except Exception as e:  # noqa: BLE001
        print("[director] not read:", type(e).__name__, str(e)[:160], flush=True)
        return False
    for k in list(made)[:-KEEP + 1]:
        made.pop(k, None)
    made[r["id"]] = r
    return i in made


def _kept_there(i) -> bool:
    import filmbase
    return any(k == "r-" + i for k, _, _ in filmbase.there("r-"))


def back(uid=None) -> None:
    """After a new start of the server: the newest project is there again, and a film that was being made goes on where it stopped"""
    import filmbase
    l = filmbase.there("r-")
    if not l or made:
        return
    k, x, _ = l[0]
    going = next((k for k, x, _ in l if x.get("going") and time.time() - x["going"] < 86400 and x.get("tries", 0) < 3), None)
    if not _fetch((going or k)[2:]):
        return
    i, uid = (going or k)[2:], uid or filmbase.person()
    _last.setdefault(uid, i)
    if going and not busy():
        filmbase.mark(going, tries=int(next(x for q, x, _ in l if q == going).get("tries", 0)) + 1)
        W["tell"](uid, "🎬 السرفار كان راقد ورجع. نكمّل الفيلم متاعك من وين وقف، ونبعثهولك كي يحضر.")
        film(i, _film(uid))


def _fetching(i, say) -> bool:
    """it is in the chat and not here: it is on its way. True when that was said"""
    if i in made or not _kept_there(i):
        return False
    threading.Thread(target=_fetch, args=(i,), daemon=True).start()
    say("📦 المشروع هذا مخزون في الـTelegram متاعك. قاعد نرجّع فيه، عاود اضغط بعد نص دقيقة.")
    return True


def film(i, done) -> str:
    """The owner saw the scenes and wants the film"""
    r = made[i]
    if busy():
        raise RuntimeError("busy")
    k = "v" + i
    j = jobs[k] = {"id": k, "order": r["order"], "state": "film", "t": time.time(), "say": "يخدم الموسيقى والمؤثرات", "film": i, "jpg": r["board"], "steps": []}

    def go():
        import filmbase
        with _one:
            try:
                filmbase.mark("r-" + i, going=int(time.time()))
                old = [f for f in folder().glob("film-m*") if f.is_dir() and f != folder(i) and time.time() - f.stat().st_mtime > (48 if (f / "kit").exists() else 6) * 3600]      # 10.6 a long one goes on tomorrow with what was painted today
                for f in old:
                    shutil.rmtree(f, ignore_errors=True)
                M.finish(r, folder(i), W["ffmpeg"], lambda t, _=None: j.update(say=t), workers=W["workers"], ask=W.get("ask"), **({"say": W["say"]} if r.get("book") else {}))
                j.update(state="done", file=r["file"], say="الفيديو حاضر")
                filmbase.mark("r-" + i, going=0)
            except Exception as e:  # noqa: BLE001
                print("[director] film:", type(e).__name__, str(e)[:300], flush=True)
                filmbase.mark("r-" + i, going=0)
                j.update(state="failed", say="التصاور المجانية متاع اليوم وفاو. غدوة عاود اضغط «ركّب الفيديو»: يكمّل من وين وقف." if str(e) == "no pictures left" else "ما نجّمتش نركّب الفيديو. عاود اضغط.")
        done(j)
    threading.Thread(target=go, daemon=True).start()
    return k


def layers(i, done=lambda j: None) -> str:
    """The film in its layers, for the editor"""
    r = made[i]
    if busy():
        raise RuntimeError("busy")
    k = "l" + i
    j = jobs[k] = {"id": k, "order": r["order"], "state": "film", "t": time.time(), "say": "يفصل الطبقات", "film": i, "jpg": r["board"], "steps": []}

    def go():
        with _one:
            try:
                j["got"] = M.layers(r, folder(i), W["ffmpeg"], lambda t, _=None: j.update(say=t))
                j.update(state="done", say="الطبقات حاضرين")
            except Exception as e:  # noqa: BLE001
                print("[director] layers:", type(e).__name__, str(e)[:300], flush=True)
                j.update(state="failed", say="ما نجّمتش نفصل الطبقات. عاود اضغط.")
        done(j)
    threading.Thread(target=go, daemon=True).start()
    return k


# ------------------------------------------------------------------ in the chat
def _ready(cid):
    def done(j):
        if j["state"] != "ready":
            return W["tell"](cid, "⚠️ " + j["say"])
        r = made[j["film"]]
        _last[cid] = r["id"]
        t = M.told(r) + "\n\nشوف المشاهد. تعجبك؟ اضغط «ركّب الفيديو». تحب تبدّل حاجة؟ اكتب «بدّل: ...»"
        try:
            import painter_bot
            d = folder(r["id"])
            d.mkdir(parents=True, exist_ok=True)
            W["out"].append({"method": "sendVideo", "params": {"chat_id": cid, "reply_markup": KEYS, "video": W["link"](painter_bot.clip(r["board"], d / "scenes.mp4")), "caption": t[:1000]}})
        except Exception as e:  # noqa: BLE001
            print("[director] board:", type(e).__name__, str(e)[:160], flush=True)
            W["out"].append({"method": "sendMessage", "params": {"chat_id": cid, "text": t, "reply_markup": KEYS}})
    return done


def _film(cid):
    def done(j):
        if j["state"] != "done":
            return W["tell"](cid, "⚠️ " + j["say"])
        r = made.get(j["film"])
        cap = f"🎬 «{r['title'] if r else j['order'][:60]}»" + _count(r) + (_credits(r) if r else "")
        f = Path(j["file"])
        if r and r.get("parts"):                                         # 10.6 a long film comes in pieces that Telegram takes; in the app it is whole
            n = len(r["parts"])
            for k, q in enumerate(r["parts"]):
                more = f"\nالجزء {k + 1} من {n}" + ("\nالفيلم الكامل في قطعة وحدة: التطبيق ← المخرج." if not k else "")
                W["out"].append({"method": "sendVideo", "params": {"chat_id": cid, "video": W["link"](Path(q)), "caption": (cap + more)[:1000], **({"reply_markup": AFTER} if k == n - 1 else {})}})
            return
        try:
            import cine
            s = cine.small(f, W["ffmpeg"])
            cap += "" if s == f else "\n(نسخة خفيفة على خاطر Telegram. الكاملة في التطبيق: المخرج.)"
        except Exception as e:  # noqa: BLE001
            print("[director] small:", type(e).__name__, str(e)[:160], flush=True)
            return W["tell"](cid, "🎬 الفيديو حاضر، أما كبير على Telegram. حلّو من التطبيق: المخرج.")
        W["out"].append({"method": "sendVideo", "params": {"chat_id": cid, "video": W["link"](s), "caption": cap[:1000], "reply_markup": AFTER}})
    return done


def _time(r) -> str:
    """10.7 every movement is drawn, picture after picture: that isn't done in a minute, and he should know"""
    try:
        import living
        import toon
        if toon.on_():                                                   # 10.8 the movement is drawn before he sees the scenes; what is left is to put the film together
            m = r["F"]["dur"] / 60
            return "\nالفيلم طويل: ياخو تقريب ربع ساعة. تنجّم تسكّر التطبيق، يكمّل وحدو." if r["plan"].get("painted") and not r.get("book") and m > 1.4 else ""
        n = sum(1 for s in r["plan"]["scenes"] if s.get("cast")) if r["plan"].get("painted") and not r.get("book") else 0
        if not n or not living.on_():
            return ""
        m = min(living.MOST / 60, 8 + 4.5 * n)
        return "\nنرسمو الحركة متاع كل مشهد بالحقّ، تصويرة بعد تصويرة: ياخو تقريب " + ("نصف ساعة." if m < 40 else "ساعة." if m < 65 else "ساعة وربع.") + " تنجّم تسكّر التطبيق، يكمّل وحدو."
    except Exception:  # noqa: BLE001
        return ""


def _count(r) -> str:
    """10.6 how many pictures the film has, and how many of them were drawn for its movement"""
    a = (r or {}).get("alive") or {}
    return f"\n🎞️ {a['pictures']} تصويرة ورا بعضها" + (f"، {a['drawings']} رسمة حركة" if a.get("drawings") else "") if a.get("pictures") else ""


def _credits(r) -> str:
    l = [f"{s['credit'].get('who') or s['credit'].get('by') or ''} ({s['credit'].get('lic', '')})" for s in r["plan"]["scenes"] if isinstance(s.get("credit"), dict)]
    return ("\n📷 " + "، ".join(x for x in dict.fromkeys(l) if len(x) > 4)) if l else ""


HOW = ("🎬 المخرج: تعطيه جملة ولا صفحة كاملة، بأي لغة، ويعمل الفيديو من الأول للآخر.\n\n"
       "• «مخرج: حكاية بالون أحمر ضاع من طفل»\n• «مخرج: الوقت: 3 دقايق. ...» (من دقيقة حتى لـ 5 كل لقطة مرسومة وحدها، وكان ما تقولش الوقت ياخو هو قدّاش يلزم للقصّة)\n• «مخرج: حكاية 20 دقيقة على ...» (فيلم طويل بفصول، حتى نص ساعة)\n• «مخرج: نيوز 30 ثانية» وتحتها الخبر متاعك\n• برومبت طويل فيه المشاهد والأوقات والألوان والجمل: كل تفصيلة يكتبها في قايمة ويراجعها وحدة وحدة\n\n"
       "يبدا بالقراية، بعد السيناريو، الصوت، الرسم، الموشن جرافيك، الموسيقى والمؤثرات، ومبعد يتفرّج في خدمتو ويصلّح. يبعثلك المشاهد قبل، والفيديو كي تقلّو.\n\n«بدّل: ...» يبدّل في آخر فيديو. وكل غلطة تتعاود يكتب منها قاعدة باش ما يعاودهاش.")


def state() -> str:
    d = M.load()
    l = [HOW]
    if d["films"]:
        a, b = sum(x["last"][0] for x in d["films"]), sum(x["last"][1] for x in d["films"])
        l.append(f"\n📚 {len(d['films'])} فيديوات · طبّق {M._n(a)} من {b} تفصيلة · {sum(not r.get('off') for r in d['rules'])} قواعد تعلّمهم")
    return "\n".join(l)


def order(cid, text, say, done=None, of=None, wish="") -> str:
    try:
        i = start(text, done or _ready(cid), of=of, wish=wish)
        say("✏️ نبدّل اللي قلت عليه ونخلّي الباقي كيما هو. نبعثلك المشاهد." if wish else "🎬 قريت الطلب، وباش نكتب السيناريو ونرسم المشاهد. نبعثهملك قبل ما نركّب الفيديو.")
        return i
    except M.No:
        say("هذي ما نعملوهاش.")
    except RuntimeError:
        say("⏳ عندي فيديو قاعد نخدم فيه. كي يكمل ابعثلي الجديد.")
    return ""


def _ordered(i) -> str:
    return made[i]["order"] if i in made else next((x["order"] for x in reversed(M.load()["films"]) if x["id"] == i or not i), "")


def on_text(cid: int, text: str, say) -> bool:
    """A message of the owner's -> True when it was for the director"""
    i = _last.get(cid, "")
    if text == DOOR:
        say(state(), TRY)
        return True
    if text == OTHER:                                                     # the same order, a new design: what the last films had is off the table
        x = _ordered(i)
        order(cid, x, say) if x else say("ابعثلي شنوّة تحب، مثلاً: «مخرج: قهوة الصباح».")
        return True
    if text in (FILM, CHANGE_KEY, UP, DOWN):
        if text in (UP, DOWN):
            i = i or next((x["id"] for x in reversed(M.load()["films"])), "")
            say(M.rate(i, text == UP) if i else "مازال ما عملنا حتى فيديو.")
            if text == DOWN and i:
                _change[cid] = ("why", time.time())
        elif _fetching(i, say):
            pass
        elif i not in made:
            say("الفيديو هذاكا ما عادش محفوظ في السرفار. عاود ابعثلي الطلب.")
        elif text == CHANGE_KEY:
            _change[cid] = ("change", time.time())
            say("شنوّة نبدّل؟ اكتبها توّا، مثلاً: «المشهد الثاني في الليل، والعنوان بالأصفر».")
        else:
            try:
                film(i, _film(cid))
                say("🎬 نركّب في الفيديو. نبعثهولك كي يكمل." + _time(made[i]))
            except RuntimeError:
                say("⏳ عندي فيديو قاعد نخدم فيه. كي يكمل عاود اضغط.")
        return True
    what, t = _change.pop(cid, ("", 0))
    g = CHANGE.match(text)
    if what and time.time() - t < 900 and not text.startswith("/") and not ORDER.match(text) and not SAID.match(text) and i:
        if what == "why":
            say(M.rate(i, False, text))
        elif _fetching(i, say):
            _change[cid] = (what, time.time())
        elif i in made:
            order(cid, made[i]["order"], say, of=i, wish=g[1] if g else text)
        else:
            say("الفيديو هذاكا ما عادش محفوظ في السرفار. عاود ابعثلي الطلب.")
        return True
    if g and i in made and newest(cid):
        order(cid, made[i]["order"], say, of=i, wish=g[1].strip())
        return True
    m = ORDER.match(text)
    if not m and not SAID.match(text):
        return False
    w = (m[1] if m else text).strip()
    if not w:
        say(state(), TRY)
    else:
        order(cid, w, say)
    return True


def newest(cid) -> bool:
    """«بدّل: ...» is about the last thing that was shown: a film, or a drawing of the painter's"""
    try:
        import painter
        x = painter.one(painter.load().get("shown") or "")
        return not x or x["at"] < int(made[_last[cid]]["at"])
    except Exception:  # noqa: BLE001
        return True


# ------------------------------------------------------------------ the sheet in the app (js/director.js)
def _there(uid):
    return time.time() - _seen.get(uid, 0) < 15


def _row(x) -> dict:
    r = made.get(x["id"])
    return {"id": x["id"], "title": x["title"], "order": x["order"], "secs": x["secs"], "ratio": x["ratio"], "done": x["last"], "marks": {"all": x["marks"]["all"], "parts": [{"t": M.MK.PARTS[k][0], "v": v} for k, v in x["marks"]["parts"].items() if k in M.MK.PARTS]} if x.get("marks") else None, "why": x.get("why", ""), "rate": x.get("rate", 0), "live": bool(r), "film": _mp4(x["id"]).exists() and jobs.get("v" + x["id"], {}).get("state") != "film",
            "list": [{"t": q["what"], "q": next((y["q"] for y in (r or {}).get("last", []) if y["what"] == q["what"]), ""), "ok": q["ok"], "how": q["how"], "why": q["why"]} for q in x["list"]],
            "notes": M.notes(r) if r else [], "layers": jobs.get("l" + x["id"], {}).get("got")}


def _mp4(i) -> Path:
    return folder(i) / "film.mp4"


def view(uid) -> dict:
    _seen[uid] = time.time()
    d = M.load()
    j = next((j for j in jobs.values() if j["state"] in ("make", "film")), None)
    bad = next((j for j in sorted(jobs.values(), key=lambda j: -j["t"]) if j["state"] == "failed" and time.time() - j["t"] < 900), None)
    return {"now": j and {"id": j["id"], "order": j["order"][:300], "say": _bare(j["say"]), "steps": j["steps"], "state": j["state"], "film": j.get("film", ""), "pic": bool(j.get("jpg"))}, "bad": bad and {"id": bad["id"], "say": bad["say"], "order": bad["order"][:6000]},
            "films": [_row(x) for x in reversed(d["films"][-8:])], "n": len(d["films"]), "level": M.MK.level(d), "rules": [{"t": r.get("ar") or r["rule"], "his": bool(r.get("his")), "id": k} for k, r in enumerate(d["rules"]) if not r.get("off")]}


def do(uid, act, text="", i="") -> dict:
    """One tap in the app -> {ok, say}. KeyError: no such film; ValueError: no such act"""
    said = []
    answer = lambda t, markup=None: said.append(_bare(t))  # noqa: E731
    _seen[uid] = time.time()
    if act == "make":
        if len(text.strip()) < 3:
            raise ValueError(act)
        k = order(uid, text.strip(), answer, done=_app(uid, _ready))
        return {"ok": bool(k), "job": k, "say": "" if k else said[0]}
    if act == "again":
        x = _ordered(i) if i else ""
        if not x:
            raise KeyError(i)
        k = order(uid, x, answer, done=_app(uid, _ready))
        return {"ok": bool(k), "job": k, "say": "" if k else said[0]}
    if act == "unrule":
        r = M.load()["rules"]
        if not i.isdigit() or int(i) >= len(r):
            raise KeyError(i)
        r[int(i)]["off"] = True
        M.save(push=True)
        return {"ok": True, "say": "نحّيت القاعدة هذي."}
    if act in ("up", "down"):
        return {"ok": True, "say": M.rate(i, act == "up", text)}
    if i not in made:
        if _fetching(i, answer):
            return {"ok": False, "say": said[0]}
        if any(x["id"] == i for x in M.load()["films"]):
            return {"ok": False, "say": "الفيديو هذا ما عادش محفوظ في السرفار. عاود اطلبو."}
        raise KeyError(i)
    if act == "change":
        if not text.strip():
            raise ValueError(act)
        k = order(uid, made[i]["order"], answer, done=_app(uid, _ready), of=i, wish=text.strip())
        return {"ok": bool(k), "job": k, "say": "" if k else said[0]}
    if act == "layers" and made[i].get("book"):
        return {"ok": False, "say": "الفيلم الطويل ما يدخلش للمونتاج طبقة طبقة. تحب تبدّل فيه حاجة؟ اضغط «بدّل» وقول شنوّة."}
    if act == "layers":
        if jobs.get("l" + i, {}).get("got"):
            return {"ok": True, "say": ""}
        try:
            layers(i)
        except RuntimeError:
            return {"ok": False, "say": "عندي فيديو قاعد نخدم فيه. كي يكمل عاود اضغط."}
        return {"ok": True, "say": ""}
    if act == "film":
        if _mp4(i).exists():
            return {"ok": True, "say": ""}
        try:
            film(i, _app(uid, _film, always=True))
        except RuntimeError:
            return {"ok": False, "say": "عندي فيديو قاعد نخدم فيه. كي يكمل عاود اضغط."}
        return {"ok": True, "say": ""}
    raise ValueError(act)


def _app(uid, then, always=False):
    """who left the app gets it in Telegram; the film goes there in any case"""
    def done(j):
        if j["state"] == "ready":
            _last[uid] = j["film"]
        if not _there(uid) or always and j["state"] == "done":
            then(uid)(j)
    return done


def file(i: str, what: str):
    """-> the scenes as bytes, the film's path, or None: only the names that were given here"""
    if what == "jpg":
        return (jobs.get(i) or {}).get("jpg") or (made.get(i) or {}).get("board")
    if what == "mp4" and re.fullmatch(r"m\d{1,9}", i) and _mp4(i).exists() and jobs.get("v" + i, {}).get("state") != "film":
        return _mp4(i)
    got = jobs.get("l" + i, {}).get("got") or {}
    if what in got.get("files", []) and (folder(i) / what).exists():
        return folder(i) / what
    return None
