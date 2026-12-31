"""🏗️ 10.5 What the contractors must not bring again (his words, 31 Dec: «بدّلوهم» and «حط كان حاجات تطور من المنصة»).

Until 10.3 nearly every meeting proposed the clearer mouth once more, in other words each time, though it was built in
7.2 and measured at 98% of his real lips. Now, before every meeting and every talk, they are told what is built, what
was tried and brought nothing, and what can't be built here (with the reason), and a build proposal is dropped before he
sees it when:
  - it is one of those ideas again, however it is worded (closed()),
  - it repeats a proposal of the list already, under another title (twin()),
  - it doesn't say what gets better for the person using the platform and how that is seen or measured (thin()).
Plain code, no language model: the same proposal is always judged the same way."""
import re
import unicodedata

_TASHKEEL = re.compile(r"[\u064B-\u0652\u0670\u0640]")
_PREFIX = ("وبال", "فبال", "وال", "بال", "فال", "كال", "لل", "ال")


def norm(text: str) -> list:
    """Words, lower case, Arabic without its marks, alef/ya/ta marbuta made one, the article taken off."""
    t = unicodedata.normalize("NFKC", str(text or "")).lower()
    t = _TASHKEEL.sub("", t)
    t = re.sub(r"lip[\s\-_]*sync(?:ing|ed)?", "lipsync", t)      # the lip sync is the whole job, not the lips
    t = re.sub("[أإآٱ]", "ا", t).replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    out = []
    for w in re.findall(r"[a-z0-9]+|[\u0621-\u064A]+", t):
        for p in _PREFIX:
            if w.startswith(p) and len(w) - len(p) >= 2:
                w = w[len(p):]
                break
        out.append(w)
    return out


MOUTH = {"فم", "فمو", "شفايف", "شفاه", "شفه", "شفتين", "شفتي", "سنين", "اسنان", "سنان", "ضروس",
         "mouth", "lip", "lips", "teeth", "tooth"}
CLEAR = {"وضوح", "واضح", "اوضح", "توضيح", "يوضح", "نوضحو", "توضح", "دقه", "ضباب", "ضبابيه", "ضبابي", "تخلويض", "بلور", "تبلور",
         "حده", "تفاصيل", "جوده", "كونتراست", "تباين", "تصفيه", "تنظيف", "صفاء", "اصفي",
         "sharp", "sharpen", "sharpening", "sharpness", "unsharp", "blur", "blurry", "deblur", "detail", "details", "resolution",
         "super", "sr", "vsr", "contrast", "clarity", "clear", "enhance", "enhancement", "restoration", "restore", "upscale",
         "esrgan", "realesrgan", "gfpgan", "codeformer", "avatarsr"}
SAME = {"نفس", "ثابت", "ثابته", "same", "consistent", "consistency", "identity", "مطابق", "مطابقه"}
FACE = {"وجه", "ملامح", "شخصيه", "شخصيات", "face", "faces", "character", "characters"}

# What is closed, newest reason first. "say" is what he reads when one is dropped; "en" is what the models read.
CLOSED = [
    {"id": "mouth", "state": "built",
     "say": "وضوح الفم والشفايف والسنين: مبني في 7.2 (98% من وضوح شفايفك الحقيقية)، والسنين تجرّبو في 31 ديسمبر وما زادو شي",
     "en": "mouth, lips or teeth sharpness, clarity, detail, blur, contrast or super-resolution (built in 7.2: the lips have 98% "
           "of the real lips' detail; a teeth pass was tried on Dec 31 and brought nothing)",
     "hit": lambda w: bool(w & MOUTH) and bool(w & CLEAR)},
    {"id": "avatarsr", "state": "cannot",
     "say": "AvatarSR: ما فما لا كود لا موديل منشور",
     "en": "AvatarSR (no code and no weights were ever published)",
     "hit": lambda w: "avatarsr" in w},
    {"id": "codeformer", "state": "cannot",
     "say": "CodeFormer: رخصتو تمنع الاستعمال التجاري، وGFPGAN يخدم من قبل على الأشكال المرسومة",
     "en": "CodeFormer (its licence forbids commercial use; GFPGAN already runs on the drawn mouth shapes)",
     "hit": lambda w: "codeformer" in w or "gfpgan" in w},
    {"id": "phosphene", "state": "cannot",
     "say": "Phosphene: برنامج يخدم كان على Mac، موش على السرفار",
     "en": "Phosphene or Pinokio (a Mac-only desktop app, it can't run on this server)",
     "hit": lambda w: "phosphene" in w or "pinokio" in w},
    {"id": "face", "state": "built",
     "say": "نفس الوجه على طول الفيلم: يعملها المخرج من 10.3",
     "en": "keeping the same face or characters through a whole film (the director does it since 10.3)",
     "hit": lambda w: bool(w & SAME) and bool(w & FACE)},
]
_MOVE = {"حركه", "الحركه", "توقيت", "تزامن", "مزامنه", "sync", "lipsync"}
WORDS = {"built": "مبنية", "tried": "تجرّبت وما زادت شي", "cannot": "ما تنجمش تتبنى"}


def text_of(p: dict) -> str:
    return " ".join(str(p.get(k, "")) for k in ("title", "why", "how", "gain", "measure"))


def closed(p: dict):
    """The closed idea that this build proposal brings again, or None."""
    ws = norm(text_of(p))
    w = {x for i, x in enumerate(ws) if not (x == "دقه" and i + 1 < len(ws) and ws[i + 1] in _MOVE)}   # «دقة الحركة»: the timing
    return next((c for c in CLOSED if c["hit"](w)), None)


_STOP = set(norm("في من على الى إلى و ولا او باش بش نستعملو نعملو نزيدو حاجه حاجة كان برك متاع اللي هذا هذي كيف مع the a an of to in "
                 "and or for with on by is be we our use add make free open source tool tools code python opencv مجاني مجانا بلاش "
                 "مفتوح مفتوحه مصدر ادوات اداه تحسين نحسنو يحسن منطقه"))


def _bag(p):
    return {w for w in norm(" ".join(str(p.get(k, "")) for k in ("title", "how"))) if len(w) > 2 and w not in _STOP}


def twin(p: dict, old: dict):
    """The number of a build proposal of the list that says the same thing in other words (most of its words), or None."""
    a = _bag(p)
    if len(a) < 3:
        return None
    for n, q in sorted(old.items(), key=lambda x: -int(x[0]) if str(x[0]).isdigit() else 0):
        if q.get("kind") != "build" or q.get("state") not in ("waiting", "yes", "no"):
            continue
        b = _bag(q)
        if b and len(a & b) / len(a | b) >= 0.5:
            return n
    return None


VAGUE = re.compile(r"^\s*(?:إضافة|اضافة|تحديد|تحسين|تحديث|زيادة)\s+(?:قيمة|قيمه|النموذج|الخدمة|الجودة)?\s*$")


def thin(p: dict):
    """Why a build proposal says too little to be judged (his rule: only what makes the platform better), or None."""
    if VAGUE.match(str(p.get("title", ""))) or len(norm(p.get("how", ""))) < 8:
        return "ما يقولش شنوّا يتبنى بالضبط"
    if len(norm(p.get("gain", ""))) < 4:
        return "ما يقولش شنوّا يتحسّن للي يخدم بالمنصّة"
    if len(norm(p.get("measure", ""))) < 3:
        return "ما يقولش كيفاش نشوفو ولا نقيسو اللي تحسّن"
    return None


def for_models(old: dict = None, most: int = 900) -> str:
    """The closed list as the models read it, before they propose."""
    lines = ["CLOSED, never propose these again, in any words:"] + ["- " + c["en"] for c in CLOSED]
    no = [q.get("title", "") for q in (old or {}).values() if q.get("kind") == "build" and q.get("state") == "no"][-6:]
    if no:
        lines.append("- what the owner refused: " + "; ".join(t[:60] for t in no))
    lines.append("Propose only what makes the platform better for the person using it (the app, the editor, the director, "
                 "captions, voices, speed, the bot, the lip sync), something not on this list. For a build, say in \"gain\" what "
                 "the person will see better and in \"measure\" how it is seen or measured. Nothing new and worth it: propose nothing.")
    return "\n".join(lines)[:most]


def check(p: dict, old: dict):
    """(keep, line for him) for one build proposal."""
    c = closed(p)
    if c:
        return False, f"🔁 «{str(p.get('title', ''))[:50]}» طاح: {c['say']}."
    n = twin(p, old)
    if n:
        return False, f"🔁 «{str(p.get('title', ''))[:50]}» طاح: نفس الاقتراح {n}، بكلام آخر."
    why = thin(p)
    if why:
        return False, f"❌ «{str(p.get('title', ''))[:50]}» طاح: {why}."
    return True, ""
