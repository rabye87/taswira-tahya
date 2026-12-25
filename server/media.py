"""6.12 🧪 The door for every file that somebody sends, before ffmpeg opens it.

  · what the file is, is read from its own first bytes, never from its name or from what the sender says; anything else than the known
    picture, sound and video kinds is refused, so a playlist (HLS, DASH, concat) that points to other files or addresses never gets in;
  · then ffmpeg itself says what is inside: its length and size are checked before any real work starts;
  · every ffmpeg command of the server goes through cmd(): its inputs can only be files of this disk (or our own pipe), in the known kinds,
    and it always has a time limit. Commands are lists; no shell is ever used."""
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

PROTOCOLS = "file,pipe,fd"
FORMATS = "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,wav,mp3,ogg,flac,aac,amr,aiff,caf,avi,png_pipe,jpeg_pipe,webp_pipe,image2,mjpeg,rawvideo"
VOICE = ("wav", "mp3", "ogg", "flac", "aac", "amr", "aiff", "caf", "mp4", "webm")
VIDEO = ("mp4", "webm")
PHOTO = ("jpg", "png", "webp")
MAX_SIDE, MAX_PIXELS, MAX_PHOTO = 8192, 4096 * 4096, 120_000_000
TIME = int(os.environ.get("FFMPEG_MAX_SEC", "1800"))            # no single command may take longer, whatever it was given
LONG = int(os.environ.get("RENDER_MAX_SEC", "14400"))           # a command that waits for our own pictures lives as long as the drawing does
# OpenCV reads videos with its own copy of ffmpeg: the same limits
os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", f"protocol_whitelist;{PROTOCOLS}|format_whitelist;{FORMATS}")


class Bad(ValueError):
    """The file can't be used. .code: the HTTP answer (415 not the right kind, 413 too big, 422 nothing usable in it)."""

    def __init__(self, text, code=415):
        super().__init__(text)
        self.code = code


def sniff(b: bytes) -> str:
    """What the file is, by its first bytes ('' = none of the known kinds)."""
    if b[4:8] == b"ftyp":
        return "heic" if b[8:12] in (b"heic", b"heix", b"mif1", b"avif", b"msf1") else "mp4"
    if b[:4] == b"RIFF":
        return {b"WAVE": "wav", b"WEBP": "webp", b"AVI ": "avi"}.get(b[8:12], "")
    if b[:4] == b"FORM" and b[8:12] in (b"AIFF", b"AIFC"):
        return "aiff"
    for k, v in ((b"\x1aE\xdf\xa3", "webm"), (b"\xff\xd8\xff", "jpg"), (b"\x89PNG\r\n\x1a\n", "png"), (b"OggS", "ogg"), (b"ID3", "mp3"), (b"fLaC", "flac"), (b"#!AMR", "amr"), (b"caff", "caf")):
        if b.startswith(k):
            return v
    if len(b) > 3 and b[0] == 0xFF and b[1] & 0xF6 == 0xF0:                         # AAC with its ADTS headers
        return "aac"
    if len(b) > 3 and b[0] == 0xFF and b[1] & 0xE0 == 0xE0 and b[1] & 0x18 != 0x08 and b[1] & 0x06 and b[2] & 0xF0 != 0xF0 and b[2] & 0x0C != 0x0C:
        return "mp3"
    return ""


def kind(b: bytes, group) -> str:
    k = sniff(b[:16])
    if k not in group:
        raise Bad("not a file of the right kind")
    return k


def ff() -> str:
    try:
        import lipsync
        return lipsync.FF
    except Exception:  # noqa: BLE001
        return os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"


def cmd(args) -> list:
    """An ffmpeg command whose inputs can only be what they should be: before every -i, which protocols and kinds of files may be opened.
    An input with its own -f (raw pictures from us, lavfi, our own list of pieces) keeps that one kind."""
    a = [str(x) for x in args]
    out, own, piped, i = [a[0]], "", False, 1
    while i < len(a):
        if a[i] == "-i" and i + 1 < len(a):
            src = a[i + 1]
            if own != "lavfi" and src != "pipe:0" and re.match(r"[A-Za-z][A-Za-z0-9+.,-]*:", src):
                raise Bad("only files of this server can be opened")
            out += ["-protocol_whitelist", PROTOCOLS] + ([] if own else ["-format_whitelist", FORMATS]) + ["-i", src]
            piped, own, i = piped or src in ("-", "pipe:0"), "", i + 2
        elif a[i] == "-f" and i + 1 < len(a):
            out, own, i = out + a[i:i + 2], a[i + 1], i + 2
        else:
            out, i = out + [a[i]], i + 1
    return out if piped or "-nostdin" in out else out[:1] + ["-nostdin"] + out[1:]


def film(args, host="archive.org") -> list:
    """The one command that reads from the internet: the public films the agent watches (watch_learn.py), over https and from that one site."""
    a = [str(x) for x in args]
    i = a.index("-i")
    if not a[i + 1].startswith(f"https://{host}/") or a.count("-i") != 1:
        raise Bad("not a film of that site")
    return a[:1] + ["-nostdin"] + a[1:i] + ["-protocol_whitelist", "https,tls,tcp,httpproxy,crypto", "-format_whitelist", FORMATS] + a[i:]


def run(args, timeout=None, check=False, **k):
    """subprocess.run for ffmpeg: a list, never a shell, always with a time limit."""
    if k.pop("shell", False):
        raise Bad("no shell here")
    ready = film(args) if k.pop("net", False) else cmd(args)
    if "input" not in k:
        k.setdefault("stdin", subprocess.DEVNULL)
    return subprocess.run(ready, timeout=min(timeout or TIME, TIME), check=check, **k)


def popen(args, **k):
    """subprocess.Popen for the videos read or written picture by picture: the same limits, and stopped after LONG seconds."""
    p = subprocess.Popen(cmd(args), **k)
    return watch(p)


def watch(p, most=None):
    def look():
        try:
            p.wait(timeout=most or LONG)
        except subprocess.TimeoutExpired:
            p.kill()
    threading.Thread(target=look, daemon=True).start()
    return p


def probe(path) -> dict:
    """What ffmpeg finds in a file: {"dur", "sound", "video", "w", "h"} (dur 0 when the file doesn't say)."""
    t = run([ff(), "-hide_banner", "-i", str(path)], timeout=30, capture_output=True).stderr.decode("utf-8", "replace")
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    v = re.search(r"Stream #.*?Video: (?!.*attached pic).*?(\d{2,5})x(\d{2,5})", t)
    return {"dur": int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else 0.0, "sound": bool(re.search(r"Stream #.*Audio:", t)), "video": bool(v), "w": int(v[1]) if v else 0, "h": int(v[2]) if v else 0, "ok": "Input #0" in t}


def check(path, group, most=0.0) -> dict:
    """The whole look at one file already on the disk. most: the longest it may last, in seconds (0 = the caller cuts it)."""
    p = Path(path)
    with open(p, "rb") as f:
        k = kind(f.read(16), group)
    if group is PHOTO:
        return dict(_photo(p), kind=k)
    i = probe(p)
    if not i["ok"]:
        raise Bad("the file is damaged", 422)
    if group is VIDEO and not i["video"]:
        raise Bad("there is no picture in this video", 422)
    if group is VOICE and not i["sound"]:
        raise Bad("there is no sound in this file", 422)
    if i["video"] and (max(i["w"], i["h"]) > MAX_SIDE or i["w"] * i["h"] > MAX_PIXELS):
        raise Bad("the picture of this video is too big", 413)
    if most and i["dur"] > most:
        raise Bad("this file is too long", 413)
    return dict(i, kind=k)


def _photo(p: Path) -> dict:
    from PIL import Image
    try:
        with Image.open(p, formats=("JPEG", "PNG", "WEBP")) as im:              # its size is in the first bytes: a small file that opens into a giant is refused before
            w, h = im.size
            if w * h > MAX_PHOTO or max(w, h) > 20000:
                raise Bad("the photo is too big", 413)
            im.verify()
    except Bad:
        raise
    except Exception:  # noqa: BLE001
        raise Bad("the photo is damaged", 422)
    return {"w": w, "h": h, "dur": 0.0, "sound": False, "video": False, "ok": True}
