"""10.5 The contractors: a closed idea doesn't come back in other words, a twin of the list is dropped, and a proposal has to
say what gets better for the person using the platform and how it is seen. Plain code: the same text, the same answer."""
import pytest

closed = pytest.importorskip("closed")
GOOD = {"gain": "اللي يتفرّج يفهم الفيديو حتى كان ما يعرفش العربي", "measure": "عدد الفيديوات اللي تخرج بسطرين متاع كتابة"}


def b(title, how, **k):
    return {"kind": "build", "title": title, "how": how, "why": "", **GOOD, **k}


@pytest.mark.parametrize("title,how", [
    ("تحسين دقة الفم", "نستعملو أدوات مفتوحة المصدر لتعديل إطار الفم وفلترة الصورة باش تولي الحركات أضحى وأكثر واقعية."),
    ("تحسين وضوح السنين", "نزيدو فلتر OpenCV بسيط يقوي الكونتراست في بلاصة السنين والشفايف."),
    ("Sharper lips", "an unsharp mask on the mouth area only, after the lip sync, with OpenCV"),
    ("تصفية الشفاه", "نحيّو الضباب من الشفاه بفلتر خفيف بعد ما يكمل الفيديو، كان على البلاصة هذيكة."),
    ("تجربة AvatarSR", "نعديو الفيديو على AvatarSR بعد الـ lip-sync"),
    ("وجه أوضح بـ CodeFormer", "نعديو الوجه على CodeFormer بعد التزامن"),
    ("تجربة Phosphene", "نثبتوا Phosphene ولا Pinokio ونخدمو عليه"),
    ("نفس الوجه في الفيلم", "نخلّيو ملامح الوجه ثابتة في كل لقطة من الفيلم"),
])
def test_a_closed_idea_is_dropped_however_it_is_said(title, how):
    ok, line = closed.check(b(title, how), {})
    assert not ok and line.startswith("🔁")


@pytest.mark.parametrize("title,how", [
    ("تحديث نموذج الـ Lip-sync", "نحدّثو الطريقة باش نزيدو في دقة الحركة ويركب الصوت قد قد مع الفم وقت الكلام السريع."),
    ("كتابة بالإنجليزية تحت العربي", "زر في المونتاج يترجم الكتابة متاع الفيديو للإنجليزية ويحطها سطر ثاني تحت العربي، بالكود اللي موجود."),
    ("lip sync أسرع", "نخلّيو الـ lip sync يرسم دقيقة في خمسة دقايق، نعاودو نستعملو الأشكال اللي ترسمت في الفيديو اللي قبلو."),
])
def test_a_new_idea_goes_through(title, how):
    assert closed.check(b(title, how), {}) == (True, "")


def test_a_twin_of_the_list_is_dropped():
    old = {"30": {"kind": "build", "state": "yes", "title": "كتابة بالإنجليزية تحت العربي",
                  "how": "زر في المونتاج يترجم الكتابة متاع الفيديو للإنجليزية ويحطها سطر ثاني تحت العربي."}}
    ok, line = closed.check(b("ترجمة الكتابة للإنجليزية", "زر في المونتاج يترجم كتابة الفيديو للإنجليزية ويحطها سطر ثاني تحت العربي."), old)
    assert not ok and "30" in line


@pytest.mark.parametrize("p,why", [
    ({"kind": "build", "title": "إضافة قيمة ", "how": "تُضيف قيمة جديدة إلى البيانات مع تحسين قيمة التحدي", **GOOD}, "بالضبط"),
    ({"kind": "build", "title": "قائمة موسيقى", "how": "نزيدو قائمة موسيقى بلاش في المونتاج يختار منها، كل وحدة بالرخصة متاعها مكتوبة تحتها.",
      "measure": "عدد الفيديوات بموسيقى"}, "يتحسّن"),
    ({"kind": "build", "title": "قائمة موسيقى", "how": "نزيدو قائمة موسيقى بلاش في المونتاج يختار منها، كل وحدة بالرخصة متاعها مكتوبة تحتها.",
      "gain": "يلقى موسيقى للفيديو من غير ما يخرج من التطبيق"}, "نقيسو"),
])
def test_a_thin_proposal_is_dropped(p, why):
    ok, line = closed.check(p, {})
    assert not ok and why in line


def test_the_models_are_told_before():
    t = closed.for_models({"7": {"kind": "build", "state": "no", "title": "زر أحمر"}})
    assert "CLOSED" in t and "AvatarSR" in t and "زر أحمر" in t and "measure" in t and len(t) <= 900
