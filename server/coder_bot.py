"""👷 8.2 The engineer in the owner's chat and in his app (js/engineer.js); coder.py does the work.

  «مهندس» or /fix          what it found, what it repaired, what waits
  «مهندس: الفيديو يوصلني مرّتين»   he says what is wrong; «مهندس: زيد ...» he wants something small and new
  a repair that was proved comes with three keys: publish it, no, show me the code. «↩️ رجّع N» takes it back afterwards.
Every function here is called for the owner only: bot_sender.py asks is_owner() before."""
import base64
import hashlib
import re
import threading
import time
from pathlib import Path

import code_map as C
import coder as K
import designer as D
import keeper as P
import ship

W = {"tell": None, "out": None, "link": None, "dir": None, "update": lambda: "", "restart": lambda: None, "commit": lambda: "", "idle": lambda: True, "return": None, "log": lambda icon, text: None, "free": lambda: True}
ORDER = re.compile(r"^\s*(?:/fix(?:@\w+)?|👷|(?:يا\s+)?(?:ال)?مهندس)(?=$|[\s:：،])\s*[:：،]?\s*(.*)$", re.S)
KEY = re.compile(r"^(✅ انشر التصليحة|❌ لا التصليحة|📄 كود التصليحة|↩️ رجّع التصليحة|🔁 عاود التصليحة)\s+(\d{1,5})$")
NEW = re.compile(r"^\s*(?:زيد|زيدلي|اعمل|اعمللي|ابني|ابنيلي|طو[ّ]?ر|نحب\s+(?:نزيد|حاجة\s+جديدة|يكون)|add\b|build\b)")
LOOK = re.compile(r"(?i)\b(?:design|ui|ux|css)\b|ديزاين|تصميم|الشكل|شكل\s+(?:ال|التطبيق|الصفحة)|لون|ألوان|الوان|زر[ّ]?(?:\b|ار)|أزرار|الازرار|الأزرار|واجهة|مسافات|كبّر|صغّر|كبر الكتابة|تتقراش|مقصوص|بدّل كلمة|الصفحة الأولى")
NOT_LOOK = re.compile(r"فيديو يخرج|في الفيديو|على الفيديو|متاع الفيديو|السرفار|Telegram|تيليجرام|رسمة|الرسّام يرسم|صوت")
OFF = {"remove_keyboard": True}
_tap = threading.Lock()
NO_KEY = ("التصليحة حاضرة، أما باش ينشرها المهندس وحدو يلزمو مفتاح من GitHub تعملو إنت مرّة وحدة:\n\n1. GitHub ← Settings ← Developer settings ← Fine-grained tokens ← Generate new token.\n2. Repository access: «Only select repositories» واختار taswira-tahya برك.\n"
          "3. Permissions ← Contents: «Read and write». الباقي الكل خلّيه كيف ما هو.\n4. حطّ المفتاح في الـ Space ← Settings ← Secrets باسم GITHUB_FIX_KEY. ما تبعثوش في الشات.\n\nبلا مفتاح، ملف التصليحة هذا تنجّم تعطيه لـ Claude ينشرو.")


def wire(**k):
    W.update(k)
    ship.key()
    K.S["commit"] = W["commit"]
    K.S["tell"] = _back


def _say(cid, text, markup=None):
    W["out"].append({"method": "sendMessage", "params": {"chat_id": cid, "text": text[:4000], **({"reply_markup": markup} if markup else {})}})


def _owner():
    return W.get("cid")


def _return(j, x):
    """9.9 its own release makes a mistake that wasn't there before: the server goes back to the version that ran just before, the one that he had approved. Only
    that one, only after a release of the engineer's; what is on GitHub stays until he says so"""
    say = f"👷 التصليحة {j['id']} عملت غلطة جديدة ({plain({'type': x['type'], 'file': x['steps'][-1]['file']})})."
    if W["return"] is None or j.get("seal") != K.seal(j) or not re.fullmatch(r"[0-9a-f]{40}", j["base"]):
        _say(_owner(), say + f" الأحسن ترجّعها: «↩️ رجّع التصليحة {j['id']}».", {"keyboard": [[{"text": f"↩️ رجّع التصليحة {j['id']}"}]], "resize_keyboard": True})
        j["state"] = "live"
        return

    def go():
        end = time.time() + 2400
        while not W["idle"]() and time.time() < end:                                 # a video that is being made is finished first
            time.sleep(15)
        why = W["return"](j["base"])
        if why:
            j["state"] = "live"
            _say(_owner(), say + " حاولت نرجّع السرفار وحدو وما نجّمتش. اضغط الزرّ.", {"keyboard": [[{"text": f"↩️ رجّع التصليحة {j['id']}"}]], "resize_keyboard": True})
            return
        K.remember(K.load()["faults"].get(j.get("fault")), j.get("words", ""), [(re.sub(r"\s+", " ", "\n".join(l[1:] for l in j["diff"].split("\n") if l.startswith("+") and not l.startswith("+++"))).strip(), f"it was published, and then the server met {x['type']} in {x['steps'][-1]['fn']}")])
        with K._L:
            d = K.load()
            d["kept"] = [k for k in d.get("kept") or [] if k["id"] != f"r{j['id']}"]
            f = d["faults"].get(j.get("fault"))
            if f:
                f["state"] = "hard"
            j.update(state="returned", say="عملت غلطة جديدة، فرجع السرفار وحدو للنسخة اللي قبلها")
            K.save(push=True)
        _say(_owner(), say + " رجّعت السرفار وحدي للنسخة اللي كانت تخدم قبلها، ويعاود يحلّ توّا.\n\nباش تتنحّى من GitHub زادة: «↩️ رجّع التصليحة " + str(j["id"]) + "». قبل ما تضغطها ما تعملش /update.", {"keyboard": [[{"text": f"↩️ رجّع التصليحة {j['id']}"}]], "resize_keyboard": True})
        W["log"]("👷", f"التصليحة {j['id']} عملت غلطة جديدة، والسرفار رجع وحدو للنسخة اللي قبلها")
        W["restart"]()
    threading.Thread(target=go, daemon=True, name="coder-return").start()


def _back(what, x):
    if what == "broke":
        if _owner():
            _return(*x)
        return
    if what == "lost":
        if _owner():
            _say(_owner(), "👷 النسخة الجديدة رجّعت غلطة كانت مصلّحة:\n" + "\n".join("• " + t for t in x[:4]) + "\n\nقلّها لـ Claude، ولا ارجع للنسخة اللي قبلها.")
        return
    if _owner():
        _say(_owner(), f"👷 غلطة كنت صلّحتها عاودت ({plain({'type': x['type'], 'file': x['steps'][-1]['file']})}). نشوفها من جديد كي السرفار يرتاح.")


# ------------------------------------------------------------------ what he reads
def proof(j) -> list:
    p = j.get("proof") or {}
    if j["kind"] == "design":
        n, m, left = p.get("screens") or 0, p.get("found") or 0, p.get("left") or 0
        l = [f"حلّ {D.count(n, 'شاشة', 'شاشات')} وقاسهم قبل وبعد: " + ("ما خسرت حتى حاجة" if j["words"] else f"كانو {D.count(m, 'حاجة موش مريحة', 'حاجات موش مريحين')}، " + (f"مازالو {left}" if left else "وتصلّحو الكل")), "عاود قاسهم على تلفون أصغر، وزادة لا باس", "كل كتابة وكل زرّ مازالو موجودين"]
        return l + ["designer ثاني شاف التصويرة قبل وبعد، وعجباتو"] * bool((j.get("second") or {}).get("good"))
    return ["امتحان كتبو من كلامك: قبل يطيح، وتوّا يعدّي. ثبّت فيها إنت كي تتنشر" if j["kind"] == "words" else "امتحان صغير يوري الغلطة: قبل يطيح، وتوّا يعدّي" if j["kind"] != "build" else "امتحان صغير للحاجة الجديدة: قبل يطيح، وتوّا يعدّي", "السرفار الكل يحلّ ويجاوب في البلاصة المسكّرة"] + ([f"{p['tests']} امتحان أمان عدّاو كيف قبل"] if p.get("tests") else []) + ["مراقب ثاني كتب امتحان وحدو، بلا ما يشوف التصليحة، وعدّى زادة"] * bool(p.get("witness")) + ([f"قارن القديم والجديد في {p['same']} تجربة: ما تبدّل كان اللي خاسر" if not p.get("other") else f"قارن القديم والجديد: في {p['same']} تجربة النتيجة هي هي، وفي {p['other']} تبدّلت، وما طاح شي"] if p.get("same") else []) + (["التصليحات القدم مازالو يخدمو"] if p.get("kept") else [])


def part(files) -> str:
    """where in the platform, in his words"""
    return "، ".join(dict.fromkeys(PART[Path(n).stem] for n in files or {} if Path(n).stem in PART))


def by(j) -> str:
    """who wrote it, and who was asked"""
    import elders
    w, a = elders.plain(j.get("who") or ""), elders.plain(j.get("asked") or "")
    return (f"كتبها {w}" + (f"، وشاور {a}" if a else "") + ".") if w else ""


def text(j) -> str:
    if j["kind"] == "design":
        s = j.get("second") or {}
        return "\n".join([f"🎨 شكل جديد {j['id']} حاضر، يستنّى كلمتك.", "", ("🗣 شنوّة طلبت: " if j["words"] else "🔎 شنوّة لقى: ") + j["broke"], "✨ شنوّة يتبدّل: " + j["change"], "", "كيفاش تأكّدنا:", *["• " + x for x in proof(j)],
                          *(["⚠️ المراجعة الثانية ما عجبهاش الشكل. شوف التصويرة مليح قبل ما تنشر."] if s.get("seen") and not s.get("good") else [])])
    a, b = j.get("size") or (0, 0)
    s = j.get("second") or {}
    l = [f"👷 {'حاجة جديدة' if j['kind'] == 'build' else 'تصليحة'} {j['id']} حاضرة، تستنّى كلمتك.", "", ("🧱 شنوّة طلبت: " if j["kind"] == "build" else "🩺 شنوّة كان خاسر" + (f" ({part(j['files'])})" if part(j["files"]) else "") + ": ") + j["broke"], "🔧 شنوّة يتبدّل: " + j["change"], "", *["✅ " + x for x in proof(j)], f"✏️ {a} سطر جديد و {b} قديم، في {'، '.join(n.split('/')[-1] for n in j['files'])}"]
    if s.get("seen") and not s.get("good"):
        l.append("⚠️ المراجعة الثانية موش مقتنعة بيها. الأحسن Claude يشوفها قبل ما تنشرها.")
    if j.get("doubt"):
        l.append("✋ ما نجّمش يثبّت اللي هي صحيحة، فما تتنشرش هكّا. افتح «المهندس» في التطبيق واضغط «شاور Claude».")
    if by(j):
        l.append("🧠 " + by(j))
    return "\n".join(l)


def keys(j) -> dict:
    i = j["id"]
    if j.get("doubt") and j["kind"] != "design":
        return {"keyboard": [[{"text": f"❌ لا التصليحة {i}"}, {"text": f"📄 كود التصليحة {i}"}]], "resize_keyboard": True}
    return {"keyboard": [[{"text": f"✅ انشر التصليحة {i}"}, {"text": f"❌ لا التصليحة {i}"}], [{"text": f"📄 كود التصليحة {i}"}]], "resize_keyboard": True}


def _done(cid):
    def done(j):
        if j["state"] == "done":
            if j["src"] != "self":
                _say(cid, "🎨 " + j["say"])
            return
        if j["state"] == "ready":
            if j.get("pic"):
                W["out"].append({"method": "sendPhoto", "params": {"chat_id": cid, "photo": W["link"](_pic(j)), "caption": "قبل وبعد"}})
            _say(cid, text(j), keys(j))
            W["log"]("👷", f"المهندس حضّر {'حاجة جديدة' if j['kind'] == 'build' else 'تصليحة'} (نمرة {j['id']}) وتستنّى الكلمة")
        elif j["state"] == "wait" and j.get("told"):                                 # he knows that it goes on by itself: once is enough
            pass
        elif j["src"] != "self":                                                     # what it couldn't do alone stands in its sheet, without a message
            _say(cid, f"👷 «{j['words'][:90]}»\n{j['say']}")
            j["told"] = j["state"] == "wait"
            if j["state"] == "failed":
                W["log"]("👷", f"المهندس ما نجّمش {'يبني' if j['kind'] == 'build' else 'يصلّح'} الطلب {j['id']}")
    return done


def _pic(j) -> Path:
    """the picture, where the links of this server may reach it"""
    d = Path(W["dir"]())
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"design-{j['id']}.jpg"
    f.write_bytes(K._file().with_name(f"design-{j['id']}.jpg").read_bytes())
    return f


KIND = {"TypeError": "قيمة من نوع موش منتظر", "AttributeError": "حاجة ناقصة في الكود", "NameError": "اسم موش موجود في الكود", "UnboundLocalError": "اسم موش موجود في الكود", "KeyError": "معلومة ما تلقاتش", "IndexError": "قائمة أقصر من المنتظر", "ValueError": "قيمة ما تصلحش", "ImportError": "قطعة ناقصة",
        "ModuleNotFoundError": "قطعة ناقصة", "ZeroDivisionError": "قسمة على صفر", "FileNotFoundError": "ملف ما تلقاش", "BrokenPipeError": "برنامج وقف في وسط الخدمة", "JSONDecodeError": "جواب موش مفهوم من الذكاء", "RuntimeError": "خدمة وقفت"}
PART = {"captions": "الكتابة على الفيديو", "painter": "الرسّام", "painter_bot": "الرسّام", "studio": "المونتاج", "enhance": "تحسين الفيديو", "voice": "الصوت", "contractors": "المقاولين", "agents_team": "المقاولين", "vault": "خدماتي", "shelf": "المكتبة", "gym": "ساحة التدريب", "mate": "الـ agent متاعك", "helper": "الـ agent",
        "learn": "تعليم اليدين", "engine": "حركة اليدين", "mouth_school": "تدريب الفم", "watch_learn": "التعلّم من الفيديوات", "remake": "تقليد الفيديو", "gem": "Gemini", "crew": "الأسئلة السريعة", "draw": "الرسم", "brain_report": "التقرير"}


def plain(x) -> str:
    """an error in his words: what kind, in which part of the platform"""
    f = Path(x["file"]).stem
    return f"{KIND.get(x['type'], 'غلطة')} في {PART.get(f, 'lip sync' if f.startswith(('nl_', 'lipsync', 'mesh', 'neural', 'latent')) else 'السرفار')}"


STATE = {"new": "جديدة", "back": "عاودت", "work": "نخدم فيها", "ready": "تصليحتها تستنّاك", "wait": "نكمّلوها وحدنا", "hard": "صعيبة عليّ", "repaired": "تصلّحت", "gone": "سامحت فيها"}


def state() -> str:
    v = K.view()
    if not v["on"]:
        return "👷 المهندس موقّف: البلاصة المسكّرة اللي يجرّب فيها ما تحلّتش في السرفار هذا."
    l = ["👷 المهندس: يلقى أخطاء السرفار، يصلّح الكود، ويجرّبو في بلاصة مسكّرة. ما ينشر شي بلا كلمتك.", ""]
    live, wait = [j for j in v["jobs"] if j["state"] == "live"], [j for j in v["jobs"] if j["state"] == "ready"]
    if v["now"]:
        l.append("✍️ توّا: " + (K.one(v["now"]) or {}).get("say", "يخدم"))
    l.append(f"📋 يستنّاو فيك: {len(wait)} · تنشرو: {len(live)}")
    for x in v["faults"][:5]:
        l.append(f"• {plain(x)} · {x['n']} مرّة · {STATE.get(x['state'], x['state'])}")
    if not v["faults"]:
        l.append("• ما سمعت حتى غلطة مازال.")
    l += ["🎨 " + look_line(), "🎓 " + school_line(), "", "كي نحصل في حاجة، افتح «المهندس» في التطبيق واضغط «شاور Claude»."]
    l += ["", "اكتبلي «مهندس: ...» وقلّي شنوّة خاسر، ولا «مهندس: زيد ...» لحاجة جديدة صغيرة، ولا «مهندس: design» باش نشوف شكل التطبيق."]
    return "\n".join(l)


# ------------------------------------------------------------------ his orders
def looks(words: str) -> bool:
    """is it about how the app looks, or about what the server does?"""
    return bool(LOOK.search(words)) and not NOT_LOOK.search(words)


TOO_BIG = "🧱 هذي يلزمها موديل ولا برنامج جديد، والمهندس يبدّل الكود اللي عندنا برك، ما ينزّل شي. هذي يبنيها Claude، وأول حاجة يشوف كان الكود متاعها موجود، بلاش، ويخدم بلا GPU."


def order(cid, words, build=None, src="owner", n=None, design=None) -> str:
    """-> what to tell him at once"""
    words = re.sub(r"\s+", " ", words).strip()[:600]
    design = looks(words) if design is None else design
    build = bool(NEW.match(words)) and not design if build is None else build
    if build and K.too_big(words):
        return TOO_BIG
    try:
        K.start(_done(cid), words=words, build=build, src=src, n=n, design=design)
        if design:
            return "🎨 نحلّ شاشات التطبيق، نقيسهم، ونورّيك تصويرة قبل وبعد. ياخذ دقايق."
        return ("✍️ نبني فيها" if build else "🔎 نلوّج على الغلطة في الكود") + "، ونجرّبها في بلاصة مسكّرة. ياخذ دقايق، ونقولك هوني كي نكمّل."
    except RuntimeError as e:
        if "busy" not in str(e):
            return "👷 المهندس موقّف: البلاصة المسكّرة اللي يجرّب فيها ما تحلّتش في السرفار هذا."
    with K._L:
        q = K.load().setdefault("queue", [])
        if len(q) >= 6:
            return "عندي برشا خدمة تستنّى. كي نكمّلها ابعثلي هذي."
        q.append({"words": words, "build": build, "src": src, "n": n, "design": design})
        K.save()
    return "⏳ عندي خدمة أخرى توّا. حطّيتها في الصف، ونبداها وحدي كي نكمّل."


def build(p: dict) -> str:
    """The contractors' idea that he approved (contractors.decide): it becomes code here"""
    return order(_owner(), f"{p.get('title', '')}. {p.get('why', '')} {p.get('how', '')}", build=True, src="team", n=p.get("n"))


def publish(i) -> str:
    if not _tap.acquire(blocking=False):                                             # two taps are one
        return "⏳ ننشرو في وحدة توّا."
    try:
        return _publish(i)
    finally:
        _tap.release()


def _publish(i) -> str:
    j = K.one(i)
    if not j or j["state"] != "ready":
        return "التصليحة هذي ما عادش تستنّى."
    if j.get("doubt") and j["kind"] != "design":                                   # 9.9 what nobody could prove doesn't go out: Claude looks at it first
        return f"✋ التصليحة {i} ما نجّمتش نثبّت اللي هي صحيحة، فما ننشرهاش. افتح «المهندس» في التطبيق واضغط «شاور Claude»."
    if j.get("seal") != K.seal(j):
        j.update(state="failed", say="تبدّلت من وقت اللي تجرّبت، فما نشرتهاش.")
        K.save()
        return "⚠️ التصليحة هذي موش كيف ما جرّبناها. ما نشرناها، ونعاودوها من الأول."
    if not ship.key():
        return NO_KEY
    if j["kind"] == "design":
        return _publish_look(j)
    if j["base"] != W["commit"]():
        return "السرفار ولّى بنسخة أخرى من وقت اللي جرّبناها. اضغط «🔁 عاود التصليحة " + str(i) + "» باش نجرّبوها على الجديدة."
    if not W["idle"]():
        return "⏳ فمّا فيديو يتعمل توّا. كي يكمّل عاود اضغط."
    j["state"] = "going"
    K.save()
    try:
        was = {n: ship.old(n, j["base"]) for n in j["files"]}
        tree = K.local()
        if any(tree.old.get(n) != t for n, t in was.items()):
            raise ship.Cannot("الملفات اللي في السرفار موش كيف اللي في GitHub. ما بدّلنا شي.")
        tree.text.update(j["files"])
        if C.may(tree, *((260, 3) if j.get("who") == "claude" else (150, 2) if j["kind"] == "build" else (90, 2))) or P.gone(tree):                             # judged again, now
            raise ship.Cannot("التصليحة فيها حاجة ممنوعة، ما نشرناهاش.")
        j["commit"] = ship.release(j["files"], {n: hashlib.sha256(t.encode()).hexdigest() for n, t in was.items()}, f"The engineer, {'new' if j['kind'] == 'build' else 'repair'} {j['id']} in {', '.join(j['files'])}", f"engineer {j['id']}")
        j["at"] = time.time()
        K.save(push=True)
    except Exception as e:  # noqa: BLE001
        j["state"] = "ready"
        K.save()
        print("[engineer] not published:", type(e).__name__, flush=True)
        return "⚠️ " + (str(e) if isinstance(e, ship.Cannot) else "ما نجّمتش نوصل لـ GitHub. ما بدّلنا شي، عاود بعد شويّة.")
    _restart()
    return f"🚀 التصليحة {i} تنشرت. السرفار يعاود يحلّ بيها توّا (دقيقتين)، ونقولك كي تولّي تخدم."


def _publish_look(j) -> str:
    """9.3 the app's look: the server goes on, the phones bring the new one"""
    j["state"] = "going"
    K.save()
    try:
        j["commit"] = ship.release_app(j["files"], j["was"], j["did"], f"The designer, {j['id']} in {', '.join(sorted(set(j['files']) - {'sw.js'}))}", f"design {j['id']}")
    except Exception as e:  # noqa: BLE001
        j["state"] = "ready"
        K.save()
        print("[engineer] not published:", type(e).__name__, flush=True)
        return "⚠️ " + (str(e) if isinstance(e, ship.Cannot) else "ما نجّمتش نوصل لـ GitHub. ما بدّلنا شي، عاود بعد شويّة.")
    j.update(state="live", say="تخدم", at=time.time())
    K.save(push=True)
    W["log"]("🎨", f"تنشر شكل جديد (نمرة {j['id']}): {j['change'][:120]}")
    return f"🚀 الشكل الجديد {j['id']} تنشر. بعد دقيقتين سكّر التطبيق وعاود حلّو. كان ما عجبكش: «↩️ رجّع التصليحة {j['id']}»."


def _restart():
    def go():
        time.sleep(3)
        why = W["update"]()
        if why:
            _say(_owner(), why)
        else:
            W["restart"]()
    threading.Thread(target=go, daemon=True).start()


def undo(i) -> str:
    if not _tap.acquire(blocking=False):
        return "⏳ ننشرو في وحدة توّا."
    try:
        return _undo(i)
    finally:
        _tap.release()


def _undo(i) -> str:
    j = K.one(i)
    if not j or j["state"] not in ("live", "returned"):
        return "التصليحة هذي موش منشورة."
    if not ship.key():
        return "⚠️ باش نرجّعها وحدي يلزمني مفتاح GitHub (GITHUB_FIX_KEY)، وما لقيتوش. قلّها لـ Claude يرجّعها."
    if j["kind"] == "design":
        try:
            ship.undo_app(j["files"], j["base"], f"design {j['id']} back")
        except Exception as e:  # noqa: BLE001
            print("[engineer] not taken back:", type(e).__name__, flush=True)
            return "⚠️ " + (str(e) if isinstance(e, ship.Cannot) else "ما نجّمتش نوصل لـ GitHub. ما بدّلنا شي، عاود بعد شويّة.")
        j.update(state="undone", say="رجّعتو")
        K.save(push=True)
        return f"↩️ رجّعنا الشكل كيف ما كان قبل {i}. بعد دقيقتين سكّر التطبيق وعاود حلّو."
    try:
        now = ship.head()
        if any(ship.old(n, now) != t for n, t in j["files"].items()):
            return "⚠️ الكود هذا تبدّل بعد التصليحة، فما ننجّمش نرجّعو وحدي بلا ما نخسّر حاجة أخرى. قلّها لـ Claude."
        was = {n: ship.old(n, j["base"]) for n in j["files"]}
        ship.release(was, {n: hashlib.sha256(t.encode()).hexdigest() for n, t in j["files"].items()}, f"The engineer's repair {j['id']} is taken back", f"engineer {j['id']} back")
    except Exception as e:  # noqa: BLE001
        print("[engineer] not taken back:", type(e).__name__, flush=True)
        return "⚠️ " + (str(e) if isinstance(e, ship.Cannot) else "ما نجّمتش نوصل لـ GitHub. ما بدّلنا شي، عاود بعد شويّة.")
    j.update(state="undone", say="رجّعتها")
    f = K.load()["faults"].get(j.get("fault"))
    if f:
        f["state"] = "hard"
    K.save(push=True)
    _restart()
    return f"↩️ رجّعنا الكود كيف ما كان قبل التصليحة {i}. السرفار يعاود يحلّ توّا (دقيقتين)."


def study(cid, say=None) -> str:
    """9.1 the past mistakes that it hasn't seen yet, one after the other"""
    s = K.school()
    if not s["next"]:
        return school_line()
    try:
        K.study(lambda n: _say(cid, "🎓 " + school_line()) if n else _say(cid, "🎓 الحصّة المجانية كملت توّا، نكمّلو الدروس مبعد."), most=99)
        return "🎓 بدا يقرا: يصلّح أخطاء قدم وحدو، ومبعد يشوف Claude كيفاش صلّحهم. نقولك كي يكمّل."
    except RuntimeError as e:
        return "⏳ عندي خدمة أخرى توّا. كي نكمّل عاود اضغط." if "busy" in str(e) else "👷 المهندس موقّف في السرفار هذا."


def look_line() -> str:
    x = K.load().get("look")
    return "الـ design: مازال ما شافش التطبيق." if not x else f"الـ design: حلّ {D.count(x['screens'], 'شاشة', 'شاشات')}، " + (f"ولقى {D.count(x['n'], 'حاجة موش مريحة', 'حاجات موش مريحين')}." if x["n"] else "والكل مريح.")


def school_line() -> str:
    s = K.school()
    return "المدرسة: مازال ما بداش." if not s["sat"] else f"المدرسة: صلّح {s['right']} من {s['sat']} أخطاء قدم وحدو" + (f"، ومازالو {s['all'] - s['sat']}." if s["next"] else ".")


def answer(cid, i, t) -> tuple:
    """9.1 what Claude answered, brought back by the owner: tried like everything else → (ok, what to say)"""
    try:
        n, given = K.unpack(t)
    except ValueError:
        return False, "⚠️ هذا موش جواب Claude كامل. انسخ البلوك الكل، من ANSWER حتى لـ END."
    j = K.one(i)
    if not j or j["state"] != "failed" and not (j["state"] == "ready" and j.get("doubt")) or n and str(n) != str(i):
        return False, "⚠️ الجواب هذا لسؤال آخر. انسخ السؤال من جديد."
    try:
        K.start(_done(cid), fault=j.get("fault", ""), words=j.get("words", ""), build=j["kind"] == "build", n=j.get("n"), given=given, of=j["id"], design=j["kind"] == "design")
    except RuntimeError as e:
        return False, "⏳ عندي خدمة أخرى توّا. كي نكمّل عاود اضغط." if "busy" in str(e) else "👷 المهندس موقّف في السرفار هذا."
    j.update(state="no", say="جاوب عليها Claude")
    K.save()
    return True, "🧠 نجرّبو جواب Claude في البلاصة المسكّرة. ياخذ دقيقة ولا زوز."


def no(i) -> str:
    j = K.one(i)
    if not j or j["state"] != "ready":
        return "التصليحة هذي ما عادش تستنّى."
    j.update(state="no", say="رفضتها")
    f = K.load()["faults"].get(j.get("fault"))
    if f:
        f["state"] = "gone"
    K.save(push=True)
    return f"❌ باهي، التصليحة {i} ما تتنشرش."


def again(i) -> str:
    j = K.one(i)
    if not j or j["state"] in ("work", "going", "live"):
        return "هذي ما تتعاودش توّا."
    if j["state"] == "wait":                                                         # it goes on now, from where it was
        try:
            K.start(_done(_owner()), again=j, words=j["words"])
        except RuntimeError as e:
            return "⏳ عندي خدمة أخرى توّا. كي نكمّل عاود اضغط." if "busy" in str(e) else "👷 المهندس موقّف في السرفار هذا."
        return "🔁 نكمّلها توّا من البلاصة اللي وصلتلها."
    try:
        K.start(_done(_owner()), fault=j.get("fault", ""), words=j.get("words", ""), build=j["kind"] == "build", src="owner", n=j.get("n"), design=j["kind"] == "design")
    except RuntimeError as e:
        return "⏳ عندي خدمة أخرى توّا. كي نكمّل عاود اضغط." if "busy" in str(e) else "👷 المهندس موقّف في السرفار هذا."
    j.update(state="no", say="تعاودت من جديد")
    K.save()
    return "🔁 نعاودوها على النسخة اللي تخدم توّا."


def code(cid, i) -> str:
    """the change as a file, for Claude or for whoever reads code"""
    j = K.one(i)
    if not j or not j.get("diff"):
        return "ما عنديش الكود متاعها."
    d = Path(W["dir"]())
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"engineer-{j['id']}.txt"
    f.write_text(f"base: {j['base']}\nwhy: {j.get('why', '')}\n\n{j['diff']}\n--- the check\n{j['check']}", encoding="utf-8")
    W["out"].append({"method": "sendDocument", "params": {"chat_id": cid, "document": W["link"](f), "caption": f"📄 كود التصليحة {j['id']}"}})
    return ""


def tap(cid, what, i) -> str:
    if what.startswith("✅"):
        t = publish(i)
        if t == NO_KEY:
            code(cid, i)
        return t
    return no(i) if what.startswith("❌") else code(cid, i) if what.startswith("📄") else undo(i) if what.startswith("↩️") else again(i)


def on_text(cid: int, t: str, say) -> bool:
    """A message of the owner's -> True when it was for the engineer. say(text, markup=None) answers at once"""
    W["cid"] = cid
    m = KEY.match(t.strip())
    if m:
        def go():
            r = tap(cid, m[1], m[2])
            if r:
                _say(cid, r, None if m[1].startswith("📄") else OFF)
        threading.Thread(target=go, daemon=True).start()                             # GitHub may take some seconds
        return True
    m = ORDER.match(t)
    if not m:
        return False
    w = m[1].strip()
    bare = re.fullmatch(r"(?i)(?:ال\s*)?(?:design|ui|ux|ديزاين|تصميم|شكل)[.!]?", w)               # the whole round
    say(order(cid, "", build=False, design=True) if bare else order(cid, w) if len(w) > 5 else state())
    return True


# ------------------------------------------------------------------ the app's sheet
def view() -> dict:
    v = K.view()
    for j in v["jobs"]:
        j["proofs"] = proof(j) if j["state"] in ("ready", "live") else []
        j["say"], j["by"] = str(j.get("say") or ""), by(j)
        j["part"] = part((K.one(j["id"]) or {}).get("files"))
    for x in v["faults"]:
        x["plain"] = plain(x)
    return {**v, "why": "" if v["on"] else "wall", "key": bool(ship.key()), "queue": len(K.load().get("queue") or [])}


def do(cid, act, text_="", i="") -> dict:
    """One tap in the app → {ok, say}"""
    W["cid"] = cid
    if act == "order":
        if len(text_.strip()) < 6:
            raise ValueError(act)
        t = order(cid, text_)
    elif act == "publish":
        t = publish(i)
        if t == NO_KEY:
            return {"ok": False, "say": "", "key": True}
    elif act == "code":
        t = code(cid, i) or "بعثتهولك في Telegram."
    elif act == "packet":
        t = K.packet(i)
        if not t:
            raise KeyError(i)
        return {"ok": True, "say": "", "text": t}
    elif act == "answer":
        ok, t = answer(cid, i, text_)
        return {"ok": ok, "say": t}
    elif act == "study":
        t = study(cid)
    elif act == "look":
        t = order(cid, "", build=False, design=True)
    elif act == "idea":
        x = next((x for x in K.load().get("ideas") or [] if x["id"] == i), None)
        if not x:
            raise KeyError(i)
        K.load()["ideas"].remove(x)
        t = order(cid, f"{x['see']}. {x['do']}", build=False, design=True)
    elif act == "picture":
        j = K.one(i)
        if not j or not j.get("pic") or not K._file().with_name(f"design-{j['id']}.jpg").is_file():
            raise KeyError(i)
        return {"ok": True, "say": "", "text": "data:image/jpeg;base64," + base64.b64encode(K._file().with_name(f"design-{j['id']}.jpg").read_bytes()).decode()}
    elif act == "try":
        f = K.load()["faults"].get(i)
        if not f:
            raise KeyError(i)
        try:
            K.start(_done(cid), fault=i)
            t = "🔎 نخدم فيها توّا."
        except RuntimeError as e:
            t = "⏳ عندي خدمة أخرى توّا." if "busy" in str(e) else "👷 المهندس موقّف في السرفار هذا."
    elif act in ("no", "undo", "again"):
        t = {"no": no, "undo": undo, "again": again}[act](i)
    else:
        raise ValueError(act)
    return {"ok": not re.match(r"[⚠️⏳👷]", t), "say": t}


# ------------------------------------------------------------------ alone
def hello(cid):
    """After the server opened: what was published is running, or it isn't"""
    W["cid"], d, run = cid, K.load(), W["commit"]()
    for j in d["jobs"]:
        if j["state"] == "work":                                                     # the server closed in the middle of it
            j["cut"] = j.get("cut", 0) + 1                                             # 9.9 the same work goes on from where it was; three times cut is enough
            if j["cut"] > 3 or j["src"] == "self" and j["kind"] != "fault":
                j.update(state="failed", say="السرفار عاود حلّ وأنا نخدم فيها.")
            else:
                j.update(state="wait", next=0, say="السرفار عاود حلّ وأنا نخدم فيها. نكمّلها وحدي بعد دقايق، من البلاصة اللي وصلتلها.")
                if j.get("fault") in d["faults"]:
                    d["faults"][j["fault"]]["state"] = "wait"
        if j["state"] == "wait" and j["kind"] == "build" and K.too_big(j["words"]):   # one from before 9.9 that nothing would ever have finished
            j.update(state="failed", say=TOO_BIG)
            _say(cid, f"👷 «{j['words'][:90]}»\n{TOO_BIG}")
        if j["state"] == "going" and j["kind"] == "design":
            j["state"] = "ready"
        if j["state"] == "going":
            here = K.local().text
            if j.get("commit") and (j["commit"] == run or all(here.get(n) == t for n, t in j["files"].items())):
                j.update(state="live", say="تخدم")
                K.keep_proof(j)
                if j.get("who") not in (None, "", "gemma"):                          # 9.1 somebody stronger wrote it, it was proved, and he published it: a lesson
                    K.learn(j["who"], [(d["faults"].get(j.get("fault")) or {}).get("type")], j["files"], j.get("why", ""), "The repair that was proved and published.", j.get("diff", ""), j.get("words", ""))
                f = d["faults"].get(j.get("fault"))
                if f:
                    f.update(state="repaired", at=time.time())
                _say(cid, f"✅ التصليحة {j['id']} تخدم توّا في السرفار.\n{j['change']}\n\nكان ما عجبتكش: «↩️ رجّع التصليحة {j['id']}».", {"keyboard": [[{"text": f"↩️ رجّع التصليحة {j['id']}"}]], "resize_keyboard": True, "one_time_keyboard": True})
                W["log"]("👷", f"تنشرت التصليحة {j['id']}: {j['change'][:120]}")
            else:
                j.update(state="ready", say="")
                _say(cid, f"👷 التصليحة {j['id']} ما دخلتش للسرفار. مازالت حاضرة، تنجّم تعاود تنشرها.", keys(j))
    try:
        n = K.later(K.local())
        if n:
            W["log"]("👷", f"المهندس تعلّم من النسخة الجديدة: {n} درس")
    except Exception as e:  # noqa: BLE001
        print("[engineer] nothing learned:", type(e).__name__, flush=True)
    for f in d["faults"].values():
        if f["state"] == "work":
            f["state"] = "new"
    K.save()


def turn(cid) -> str:
    """When the server rests: what he asked for first, then an error that it heard itself"""
    W["cid"] = cid
    if K.busy():
        return ""
    w = K.due()
    with K._L:
        q = K.load().get("queue") or []
        x = q.pop(0) if q and not (w and w["src"] != "self") else None
        if x:
            K.save()
    if x:
        try:
            return K.start(_done(cid), fault=x.get("fault", ""), words=x["words"], build=x["build"], src=x["src"], n=x.get("n"), design=x.get("design", False))
        except RuntimeError:
            return ""
    if w:
        try:
            return K.start(_done(cid), again=w, words=w["words"], stop=(lambda: not W["free"]()) if w["src"] == "self" else None)
        except RuntimeError:
            return ""
    return K.step(_done(cid), lambda: not W["free"]())
