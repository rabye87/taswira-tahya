"""6 and 7. What people send: the real kinds of files work, anything dressed up as one is refused, and ffmpeg opens nothing but the file it was given."""
import http.server
import re
import subprocess
import threading

import media
import pytest
from conftest import ALICE, PIC, ROOT, TONE, make, signed

GOOD = [("mp3", (*TONE, "-c:a", "libmp3lame"), media.VOICE), ("wav", TONE, media.VOICE), ("m4a", (*TONE, "-c:a", "aac"), media.VOICE), ("ogg", (*TONE, "-c:a", "libopus"), media.VOICE),
        ("webm", (*TONE, "-c:a", "libopus"), media.VOICE), ("mp4", (*PIC, *TONE, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest"), media.VIDEO),
        ("webm", (*PIC, "-c:v", "libvpx", "-b:v", "200k"), media.VIDEO), ("mov", (*PIC, "-c:v", "libx264", "-pix_fmt", "yuv420p"), media.VIDEO),
        ("jpg", (*PIC, "-frames:v", "1"), media.PHOTO), ("png", (*PIC, "-frames:v", "1"), media.PHOTO), ("webp", (*PIC, "-frames:v", "1"), media.PHOTO)]


@pytest.mark.parametrize("ext,args,group", GOOD, ids=[g[0] + "-" + g[2][0] for g in GOOD])
def test_real_files_work(tmp_path, ext, args, group):
    p = make(tmp_path, "a." + ext, *args)
    q = tmp_path / "photo.in"
    q.write_bytes(p.read_bytes())                                         # the name says nothing
    i = media.check(q, group, 0 if group is media.PHOTO else 30)
    assert i["ok"] and (group is media.PHOTO or i["dur"] > .5)
    if group is media.VOICE:                                              # and all the way: to the sound that the engine reads
        o = tmp_path / "o.wav"
        assert media.run(["ffmpeg", "-y", "-v", "error", "-i", str(q), "-ar", "16000", "-ac", "1", str(o)]).returncode == 0 and o.stat().st_size > 10000


HLS = "#EXTM3U\n#EXT-X-MEDIA-SEQUENCE:0\n#EXTINF:1.0,\n{}\n#EXT-X-ENDLIST\n"
BAD = {"a playlist": HLS.format("http://127.0.0.1:9/x.ts").encode(), "a list of pieces": b"ffconcat version 1.0\nfile /etc/passwd\n", "a page": b"<html><script>alert(1)</script></html>", "a drawing with a script": b"<svg xmlns='http://www.w3.org/2000/svg'><script/></svg>",
       "a program": b"\x7fELF" + b"\0" * 100, "text": b"hello " * 50, "nothing": b"", "a DASH list": b"<?xml version='1.0'?><MPD></MPD>", "an archive": b"PK\x03\x04" + b"\0" * 100, "a python pickle": b"\x80\x04\x95" + b"\0" * 60, "subtitles": b"WEBVTT\n\n00:00.000 --> 00:01.000\nx\n"}


@pytest.mark.parametrize("group", [media.VOICE, media.VIDEO, media.PHOTO], ids=["voice", "video", "photo"])
@pytest.mark.parametrize("what", BAD)
def test_others_are_refused(tmp_path, what, group):
    p = tmp_path / "x"
    p.write_bytes(BAD[what])
    with pytest.raises(media.Bad):
        media.check(p, group)


def test_a_real_start_and_rubbish_after(tmp_path):
    for head, group in ((b"\0\0\0\x18ftypisom", media.VIDEO), (b"RIFF\x24\0\0\0WAVE", media.VOICE), (b"\x89PNG\r\n\x1a\n", media.PHOTO), (b"\xff\xd8\xff\xe0", media.PHOTO)):
        p = tmp_path / "x"
        p.write_bytes(head + b"\x55" * 4000)
        with pytest.raises(media.Bad):
            media.check(p, group)


def test_too_long_and_too_big(tmp_path):
    p = make(tmp_path, "l.wav", "-f", "lavfi", "-i", "anullsrc=r=8000:cl=mono", "-t", "40")
    with pytest.raises(media.Bad) as e:
        media.check(p, media.VOICE, 30)
    assert e.value.code == 413
    big = make(tmp_path, "b.png", "-f", "lavfi", "-i", "color=s=21000x16:d=1", "-frames:v", "1")
    with pytest.raises(media.Bad) as e:
        media.check(big, media.PHOTO)
    assert e.value.code == 413


@pytest.fixture
def spy():
    """a web server that must never be asked"""
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            self.send_response(200)
            self.end_headers()

        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}/leak.ts", seen
    s.shutdown()


@pytest.mark.parametrize("name", ["x.m3u8", "x.mp4", "x.in"])
def test_a_playlist_calls_nobody(tmp_path, spy, name):
    """even when a playlist gets past everything else, our ffmpeg neither asks the address in it nor opens the file it points to"""
    url, seen = spy
    key = make(tmp_path, "key.ts", *TONE, "-c:a", "aac")
    for inside in (url, "file://" + str(key), str(key)):
        p = tmp_path / name
        p.write_text(HLS.format(inside))
        r = media.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), str(tmp_path / "o.wav")], capture_output=True, timeout=20)
        assert r.returncode != 0
    assert not seen


def test_the_same_playlist_opens_another_file_with_a_bare_ffmpeg(tmp_path):
    """what the limits are for: without them ffmpeg reads the file that a playlist points to (over the network it refuses by itself, at least in 6.1)"""
    other = make(tmp_path, "other.ts", *TONE, "-c:a", "aac")
    p, o = tmp_path / "x.m3u8", tmp_path / "o.wav"
    p.write_text(HLS.format(other))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), str(o)], capture_output=True, timeout=20, stdin=subprocess.DEVNULL)
    assert o.exists() and o.stat().st_size > 10000
    o.unlink()
    assert media.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), str(o)], capture_output=True, timeout=20).returncode != 0 and not o.exists()


@pytest.mark.parametrize("src", ["http://1.1.1.1/a.mp4", "https://a.b/c", "concat:/etc/passwd|/etc/hosts", "tcp://1.1.1.1:80", "rtmp://x/y", "data:audio/wav;base64,AA", "subfile,,start,0,end,9,,:/etc/passwd", "ftp://a/b", "gopher://x"])
def test_addresses_are_not_inputs(src):
    with pytest.raises(media.Bad):
        media.cmd(["ffmpeg", "-i", src, "o.wav"])


def test_every_input_has_its_limits():
    c = media.cmd(["ffmpeg", "-i", "a", "-f", "lavfi", "-i", "sine", "-i", "b", "o"])
    assert c.count("-protocol_whitelist") == 3 and c.count("-format_whitelist") == 2 and "-nostdin" in c
    assert set(media.PROTOCOLS.split(",")) == {"file", "pipe", "fd"} and not {"hls", "dash", "concat", "applehttp", "image2pipe"} & set(media.FORMATS.split(","))


def test_a_command_that_never_ends_is_stopped():
    with pytest.raises(subprocess.TimeoutExpired):
        media.run(["ffmpeg", "-v", "error", "-re", "-f", "lavfi", "-i", "sine=d=60", "-f", "null", "-"], timeout=1)
    p = media.watch(subprocess.Popen(["sleep", "30"]), most=.3)
    assert p.wait(timeout=5) != 0


def test_no_shell_and_no_way_around():
    """no program of the server uses a shell, and no ffmpeg starts without the limits (media.py in the server; SAFE in motion/, which also runs alone)"""
    for f in [*(ROOT / "server").glob("*.py"), *(ROOT / "motion").glob("*.py")]:
        t = f.read_text(encoding="utf-8")
        assert not re.search(r"shell\s*=\s*True|os\.system\(|os\.popen\(", t), f.name
        if f.name == "media.py":
            continue
        for m in re.finditer(r"subprocess\.(run|Popen|check_output|check_call|call)\((.{0,400}?)(?:\n\S|\n\n)", t, re.S):
            if re.search(r"\bFF\b|ffmpeg", m[2]):
                assert ".cmd(" in m[2] or (f.parent.name == "motion" and ("SAFE" in m[2] or "*snd" in m[2])), (f.name, m[0][:160])


def send(api, path, data, **files):
    return api.post(path, data={"init_data": signed(ALICE), "consent": "1", **data}, files=files)


def test_the_real_doors_refuse_them(api, B, monkeypatch):
    for n in ("lipsync_ok", "engine_ok", "enhance_ok", "cap_ok"):
        monkeypatch.setattr(B, n, lambda: True)
    before = {p.name for p in B.WORK.iterdir()}
    pl = BAD["a playlist"]
    for path, files in (("/render", {"photo": ("a.jpg", b"\xff\xd8\xff" + b"\0" * 2000), "voice": ("v.mp3", pl)}), ("/lipsync", {"video": ("a.mp4", pl), "voice": ("v.wav", BAD["a page"])}),
                        ("/hands", {"photo": ("a.jpg", BAD["a program"]), "voice": ("v.wav", pl)}), ("/enhance", {"media": ("a.mp4", pl)}), ("/captions", {"video": ("a.mp4", pl)})):
        r = send(api, path, {}, **files)
        assert r.status_code in (413, 415, 422), (path, r.status_code, r.text[:120])
    assert {p.name for p in B.WORK.iterdir()} == before and not B.jobs                 # nothing is left of them on the disk


def test_too_big_is_stopped_at_the_gate(api):
    r = api.post("/me", content=b"x", headers={"Content-Length": str(4 * 1024 ** 2)})
    assert r.status_code == 413

    def slow():                                                            # no size is said; it is counted while it comes
        for _ in range(5):
            yield b"x" * 1024 ** 2
    assert api.post("/owner/session", content=slow(), headers={"Content-Type": "application/x-www-form-urlencoded"}).status_code == 413
