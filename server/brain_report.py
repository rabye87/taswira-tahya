"""🧠 What the agent learned, shown in Telegram every evening, with a copy of its database.

Every evening (REPORT_HOUR, Tunis time, default 21) the bot sends its owner:
  1. a message: what the agent watched and learned today, and how big its database is now;
  2. a picture: how many seconds of speech it learned each day of the last week;
  3. a copy of the whole database (zip, split in parts under Telegram's 20 MB), so the database grows in Telegram
     too, next to its main copy on Hugging Face. Only the owner gets it.
A copy sent back to the bot (forwarded, or picked from the chat) is put in place again by db_restore(): Telegram is
then enough to bring everything the agent learned to a new or emptied server.
"""
import io
import json
import os
import re
import tempfile
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo(os.environ.get("REPORT_TZ", "Africa/Tunis"))
except Exception:  # noqa: BLE001
    TZ = None

OUT = Path(tempfile.gettempdir()) / "taswira-report"
PART = 14 * 1024 * 1024                    # the bridge brings files back up to 15 MB, so every part can come back
FONT = Path(__file__).resolve().parent / "Cairo-Bold.ttf"


def now():
    return datetime.now(TZ) if TZ else datetime.now()


def day_of(t):
    return (datetime.fromtimestamp(t, TZ) if TZ else datetime.fromtimestamp(t)).strftime("%Y-%m-%d")


def history(log, days=7):
    """Seconds of speech learned each day of the last `days` days (films + the owner's own videos)."""
    end = now().date()
    want = [(end - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days - 1, -1, -1)]
    per = {d: 0.0 for d in want}
    films = {d: 0 for d in want}
    for v in (log.get("items") or {}).values():
        d = day_of(v.get("t", 0))
        if d in per:
            per[d] += float(v.get("kept", 0) or 0)
            films[d] += 1
    for v in log.get("own") or []:
        d = day_of(v.get("t", 0))
        if d in per:
            per[d] += float(v.get("seconds", 0) or 0)
    return want, per, films


def _n(k, one, two, few, many):
    return one if k == 1 else two if k == 2 else f"{k} {few}" if 3 <= k <= 10 else f"{k} {many}"


def _sec(v):
    v = round(v)
    return f"{v} " + ("ثواني" if 3 <= v <= 10 else "ثانية")


def text(w_summary, log, db_stats, vault_state, copy=True, changes=None):
    want, per, films = history(log)
    today = want[-1]
    faces = db_stats.get("faces", {})
    frames = sum(f.get("frames", 0) for f in faces.values())
    learned = sum(1 for v in (log.get("items") or {}).values() if day_of(v.get("t", 0)) == today and v.get("kept", 0) > 0)
    lines = ["🧠 تقرير الـ agent متاع اليوم",
             f"👀 تفرّج على {_n(films[today], 'فيلم واحد', 'زوز أفلام', 'أفلام', 'فيلم')}، ولقى ناس يحكيو في {learned} منهم",
             f"🗣️ تعلّم اليوم {_sec(per[today])} كلام، والجمعة هاذي {_sec(sum(per.values()))}",
             f"📚 في الداتا الكل: {w_summary.get('speech_minutes', 0)} دقيقة كلام، {w_summary.get('frames', 0)} حركة فم",
             f"🙂 يعرف {_n(len(faces), 'وجه واحد', 'زوز وجوه', 'وجوه', 'وجه')}، فيهم {frames} صورة فم"]
    if changes is not None:
        shown, today_n, all_n = changes
        if shown:
            lines.append("")
            lines.append(f"🛠️ بدّل في المحرّك متاعو اليوم ({_n(today_n, 'حاجة وحدة', 'زوز حوايج', 'حوايج', 'حاجة')}):")
            lines.extend("• " + t for t in shown)
            if today_n > len(shown):
                lines.append(f"• و{today_n - len(shown)} أخرين قبلهم")
            lines.append("")
        else:
            lines.append("🛠️ ما بدّل حتّى حاجة في المحرّك اليوم: يستنّى خدماتك وتقييماتك باش يتعلّم"
                         + (f" (من الأول بدّل {_n(all_n, 'حاجة وحدة', 'زوز حوايج', 'حوايج', 'حاجة')})" if all_n else ""))
    if isinstance(vault_state, dict):
        lines.append(f"📂 فيديواتك المحفوظة: {vault_state.get('videos', 0)}")
    lines.append("💾 نسخة جديدة من الداتابيز تبعثتلك هوني تحت 👇 (والأصلية في Hugging Face)" if copy else
                 "💾 الداتابيز ما كبرتش برشا من آخر نسخة بعثتهالك، ما عاودتش بعثتها")
    return "\n".join(lines)


def _font(size):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(str(FONT), size)
    except Exception:  # noqa: BLE001
        return ImageFont.load_default()


def _arabic_ok():
    try:
        from PIL import features
        return bool(features.check("raqm"))
    except Exception:  # noqa: BLE001
        return False


def chart(log, path):
    """A 1080x1080 picture: seconds of speech learned per day, last 7 days."""
    from PIL import Image, ImageDraw
    want, per, films = history(log)
    W = H = 1080
    im = Image.new("RGB", (W, H), (15, 17, 23))
    d = ImageDraw.Draw(im)
    ar = _arabic_ok()
    if ar:
        d.text((W - 60, 60), "شنوّة تعلّم الـ agent كل نهار", font=_font(54), fill=(244, 245, 248), anchor="ra",
               direction="rtl")
        d.text((W - 60, 140), "ثواني كلام تعلّمها من الأفلام ومن فيديواتك", font=_font(32), fill=(141, 148, 165),
               anchor="ra", direction="rtl")
    total = sum(per.values())
    if ar:
        d.text((60, 60), f"{round(total)}", font=_font(72), fill=(255, 122, 89), anchor="la")
        d.text((60, 160), "ثانية الجمعة هاذي", font=_font(28), fill=(255, 122, 89), anchor="la", direction="rtl")
    else:
        d.text((60, 60), f"{round(total)}s", font=_font(72), fill=(255, 122, 89), anchor="la")
    top, bottom, left, right = 260, 900, 80, W - 80
    peak = max(max(per.values()), 1.0)
    n = len(want)
    slot = (right - left) / n
    for i, day in enumerate(want):
        v = per[day]
        x0 = left + i * slot + slot * 0.18
        x1 = left + (i + 1) * slot - slot * 0.18
        h = (bottom - top) * (v / peak)
        y0 = bottom - max(h, 6)
        # gradient bar, violet to orange like the app
        for y in range(int(y0), bottom):
            t = (y - y0) / max(1, bottom - y0)
            c = (int(124 + (255 - 124) * (1 - t)), int(92 + (122 - 92) * (1 - t)), int(255 + (89 - 255) * (1 - t)))
            d.line([(x0, y), (x1, y)], fill=c)
        d.text(((x0 + x1) / 2, y0 - 14), str(round(v)), font=_font(34), fill=(244, 245, 248), anchor="ms")
        dt = datetime.strptime(day, "%Y-%m-%d")
        d.text(((x0 + x1) / 2, bottom + 46), f"{dt.day}/{dt.month}", font=_font(30), fill=(141, 148, 165), anchor="ms")
        if films[day]:
            d.text(((x0 + x1) / 2, bottom + 92), f"{films[day]}", font=_font(26), fill=(124, 92, 255), anchor="ms")
    d.line([(left, bottom), (right, bottom)], fill=(60, 64, 78), width=3)
    if ar:
        d.text((W - 60, H - 40), "الرقم البنفسجي: عدد الأفلام اللي تفرّج فيها", font=_font(26), fill=(141, 148, 165),
               anchor="rs", direction="rtl")
    im.save(path, "PNG")
    return path


def db_zip(folder, stamp):
    """The database folder (faces, index, what was watched) zipped, then cut in parts of 14 MB."""
    folder = Path(folder)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(folder.rglob("*")):
            rel = f.relative_to(folder).as_posix()
            if f.is_file() and not rel.startswith(".") and "/." not in rel and not rel.endswith(".part"):
                z.write(f, rel)
    data = buf.getvalue()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("agent-db-*"):
        old.unlink(missing_ok=True)
    parts = []
    count = max(1, -(-len(data) // PART))
    for i in range(count):
        name = f"agent-db-{stamp}.zip" if count == 1 else f"agent-db-{stamp}.zip.{i + 1:03d}"
        p = OUT / name
        p.write_bytes(data[i * PART:(i + 1) * PART])
        parts.append(p)
    return parts, len(data)


# ------------------------------------------------------------------ back from Telegram
COPY = re.compile(r"agent-db-(\d{4}-\d{2}-\d{2})\.zip(?:\.(\d{3}))?")
KEEP = re.compile(r"index\.json|report\.json|faces/f\d{3,6}/(bank\.npz|meta\.json)|global/(?!owner\.|update\.)[\w-]{1,40}\.(npz|json)|global/avatar/(avatar\.bin|kind\.txt)")
BIGGEST = 800 * 1024 * 1024


def db_check(data):
    """The files inside a copy of the database: {name: bytes}. Anything that isn't one of the database's own files
    is refused, so a zip from elsewhere can't write outside it."""
    out, total = {}, 0
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for i in z.infolist():
            if i.is_dir():
                continue
            if not KEEP.fullmatch(i.filename):
                continue
            total += i.file_size
            if total > BIGGEST:
                raise ValueError("too big")
            b = z.read(i)
            if i.filename.endswith(".json"):
                json.loads(b)
            out[i.filename] = b
    if "index.json" not in out:
        raise ValueError("not a copy of the database")
    return out


def db_restore(folder, files):
    """Puts a checked copy in place, file by file. What is on the server and not in the copy stays."""
    folder = Path(folder)
    for name, b in sorted(files.items(), key=lambda f: f[0] == "index.json"):     # the index last: it points at the rest
        if name == "report.json":                                                 # the evening schedule stays the server's own
            continue
        p = folder / name
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".part")
        tmp.write_bytes(b)
        os.replace(tmp, p)
    return len({n.split("/")[1] for n in files if n.startswith("faces/")})


class Schedule:
    """Remembers the owner and the last day a report went, in a small file next to the database."""

    def __init__(self, folder):
        self.path = Path(folder) / "report.json"
        try:
            self.s = json.loads(self.path.read_text())
        except (FileNotFoundError, ValueError):
            self.s = {}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.s))

    def owner(self):
        return self.s.get("owner")

    def set_owner(self, uid):
        if self.s.get("owner") != uid:
            self.s["owner"] = uid
            self.save()

    def due(self, hour):
        n = now()
        return n.hour >= hour and self.s.get("last") != n.strftime("%Y-%m-%d")

    def done(self):
        self.s["last"] = now().strftime("%Y-%m-%d")
        self.save()

    def copy_due(self, size):
        """A new database copy every evening something was learned, or once a week: no pile of the same files."""
        last, t = self.s.get("copy_size", 0), self.s.get("copy_t", 0)
        return size != last or time.time() - t > 7 * 86400

    def copied(self, size):
        self.s["copy_size"], self.s["copy_t"] = size, time.time()
        self.save()


def folder_size(folder):
    return sum(f.stat().st_size for f in Path(folder).rglob("*") if f.is_file() and not f.name.endswith(".part"))
