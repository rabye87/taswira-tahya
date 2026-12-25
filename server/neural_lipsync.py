"""🧠 2.23 the neural engine on CPU, in layers (no GPU, no paid service):
  1. 🔤 hear   the sounds of the voice, any language (universal phone recognizer, ONNX)        nl_phones.py
  2. 👄 draw   the face with new lips (and blinks) by LivePortrait (MIT, ONNX), frame by frame  nl_render.py
  3. 🎨 layers the person's REAL pixels back (optical flow); lips, skin and the inside of the mouth each graded
               to the real picture; grain on the skin only; real eyes; cleaner teeth             nl_finish.py
  4. 👄 detail the person's own lips (from their video) give the fine lines and texture; teeth take their colour  nl_bank.py
  5. 🙂 motion for a still picture: head sway and nods learned from real speakers, as one whole-picture layer  nl_warp.py
Each part runs as its own process (memory comes back after each one). make() returns the measures of the result."""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
import lipsync as L  # noqa: E402
import media  # noqa: E402

DIR = os.path.join(L.MODELS, "neural")
_FF = "https://github.com/facefusion/facefusion-assets/releases/download/models-3.0.0/"
_REPO = "https://raw.githubusercontent.com/rabye87/taswira-tahya/c5068dd/models/"
FILES = {   # every file checked against its SHA-256 before use (hashes of the reviewed downloads)
    "live_portrait_feature_extractor.onnx": (_FF + "live_portrait_feature_extractor.onnx", "980d26afc9af6d1b6c946329df08b89a4a8582c9bb668d9475f5254e69434d15"),
    "live_portrait_motion_extractor.onnx": (_FF + "live_portrait_motion_extractor.onnx", "ef4a00ff50d5d864994eeecb226dc3b298e62afacec8fa4fc8b912835ec4b0ab"),
    "live_portrait_stitcher.onnx": (_FF + "live_portrait_stitcher.onnx", "c6683427edf3e0c3a86e61b1dea1e6dad56c557f5e711fec93966cfb34fd5f87"),
    "live_portrait_generator.onnx": (_FF + "live_portrait_generator.onnx", "db9274114fed504226c5921fc736b9558505e68682e7448631aea7b62cb3048a"),
    "allo_uni2005.onnx": (_REPO + "allo_uni2005.onnx", "b4e0c16e9b9db3b2cb52b47905a9fe274af4384c04869b5f588d46f367d5d01a"),
    "allo_phones.txt": (_REPO + "allo_phones.txt", "bfe6cd8566c2c3a158da6134ba0d067d179123f6adfcac8ea9c7e44671423848"),
}
MAX_SEC = float(os.environ.get("NEURAL_MAX_SEC", "20"))   # the old engine: each second is ~4 minutes of this CPU
FAST_MAX_SEC = float(os.environ.get("NEURAL_FAST_MAX_SEC", "62"))   # 3.8 fast engine: a minute in minutes
FPS = 25.0
_lock = threading.Lock()
state = {"ready": False, "error": ""}


def ensure_models():
    """About 390 MB, once, in the background; the face landmarker is the one the CPU engine already has."""
    with _lock:
        L.ensure_models()
        os.makedirs(DIR, exist_ok=True)
        for name, (url, sha) in FILES.items():
            path = os.path.join(DIR, name)
            if os.path.exists(path + ".ok"):
                continue
            if os.path.exists(path) and L._sha(path) == sha:
                open(path + ".ok", "w").write(sha)
                continue
            tmp = path + ".part"
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if L._sha(tmp) != sha:
                os.remove(tmp)
                raise RuntimeError(f"{name}: the download does not match its SHA-256")
            os.replace(tmp, path)
            open(path + ".ok", "w").write(sha)
        state["ready"] = True
        _split_generator()
    return True


_MK = "/model/dense_motion_network/Softmax_output_0"; _OC = "/model/dense_motion_network/Sigmoid_output_0"


def _split_generator():
    """2.27: the generator in two parts (the face's motion / the drawing), cut from the reviewed file itself, so the motion
    can be worked out once and reused (nl_render.generate). Without the onnx package the whole generator is used."""
    gen = os.path.join(DIR, "live_portrait_generator.onnx"); sha = FILES["live_portrait_generator.onnx"][1]
    parts = {"gen_motion.onnx": (["feature_volume", "source", "target"], [_MK, _OC]),
             "gen_draw.onnx": (["feature_volume", "source", "target", _MK, _OC], ["output"])}
    if all(os.path.exists(os.path.join(DIR, n + ".ok")) and open(os.path.join(DIR, n + ".ok")).read() == sha for n in parts):
        state["reuse"] = True
        return True
    try:
        import onnx.utils
        for n, (ins, outs) in parts.items():
            path = os.path.join(DIR, n); tmp = path + ".part.onnx"
            onnx.utils.extract_model(gen, tmp, ins, outs)
            os.replace(tmp, path)
            open(path + ".ok", "w").write(sha)
        state["reuse"] = True
        print("motion reuse ready", flush=True)
        return True
    except Exception as e:  # noqa: BLE001  the whole generator still draws every frame
        state["reuse"] = False
        print("motion reuse off:", str(e)[:160], flush=True)
        return False


def _times(k):
    return "مرّة" if k == 1 else "مرّتين" if k == 2 else f"{k} مرّات" if 3 <= k <= 10 else f"{k} مرّة"


def _dur(s):
    m, r = divmod(int(s), 60)
    return (f"{m} دقيقة" if m else "") + (" و" if m and r else "") + (f"{r} ثانية" if r or not m else "")


def _learn_file():
    try:
        import lipsync_agent as agent
        d = os.path.join(str(agent.memory().folder), "global")
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, "speed.json")
    except Exception:  # noqa: BLE001
        return os.path.join(DIR, "speed.json")


def ready():
    return all(os.path.exists(os.path.join(DIR, n + ".ok")) for n in FILES)


def prefetch():
    try:
        ensure_models()
    except Exception as e:  # noqa: BLE001
        state["error"] = str(e)[:200]


def _env(move=False, gain=None, preview=0, live=None, extra=None):
    e = dict(os.environ)
    e["NL_PREVIEW_N"] = str(int(preview))
    if gain:
        e["GAIN"] = f"{float(gain):.3f}"
    e.update(NL_DIR=DIR, NL_FL=os.path.join(L.MODELS, "face_landmarker.task"), NL_FF=L.FF,
             NL_THREADS=str(L.THREADS), MOVE="1" if move else "0", NL_PIX="yuv444p", PYTHONPATH=HERE + os.pathsep + e.get("PYTHONPATH", ""),
             NL_LEARN=_learn_file(), NL_LIVE=live or "")
    try:
        import gpu_draw                                        # 3.3: the faces drawn on the owner's free GPU Space
        e["NL_GPU"] = "1" if gpu_draw.wanted() else "0"
    except Exception:  # noqa: BLE001
        e["NL_GPU"] = "0"
    if extra:                                                  # 3.9: the coach's settings for this video
        e.update({k: str(v) for k, v in extra.items()})
    return e


def _run(args, move, on_line=None, log=None, gain=None, preview=0, live=None, extra=None):
    p = subprocess.Popen([sys.executable, "-u", *args], cwd=HERE, env=_env(move, gain, preview, live, extra), stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    media.watch(p)
    tail = []
    try:
        for line in p.stdout:
            tail = (tail + [line.rstrip()])[-30:]
            if on_line:
                on_line(line)
    except BaseException:
        p.kill()            # cancelled (or the caller failed): the part stops at once, no CPU left burning
        p.wait()
        raise
    p.wait()
    if log is not None:
        log.extend(t for t in tail if t.startswith(("INFO {", "DONE", "QA", "BANK_DONE", "CAL", "PLAN", "REUSE", "LEARN")))
    if p.returncode != 0:
        raise RuntimeError(os.path.basename(args[0]) + " failed: " + " | ".join(tail[-4:])[:300])


def still_picture(tl, lmk):
    """A photo (or a video that barely moves): the face needs head motion and blinks of its own. Measured on the
    face itself: how much it changes from frame to frame (a real talking video: ~5-6 grey levels; a photo: under 2)
    and whether the eyelids ever move."""
    import cv2
    ok = ~np.isnan(lmk[:, 0, 0])
    if ok.sum() < 5:
        return True
    l = lmk[ok][:, :, :2]
    fw = np.median(np.linalg.norm(l[:, 454] - l[:, 234], axis=1)) + 1e-6
    lids = np.abs(np.diff(np.linalg.norm(l[:, 159] - l[:, 145], axis=1) / fw))
    m = np.median(l, 0)
    x0, y0 = np.maximum(m.min(0).astype(int), 0)
    x1, y1 = m.max(0).astype(int)
    c, prev, d = cv2.VideoCapture(tl), None, []
    while len(d) < 150:
        okf, f = c.read()
        if not okf:
            break
        g = cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev is not None and g.shape == prev.shape:
            d.append(float(np.abs(g - prev).mean()))
        prev = g
    return bool(d) and float(np.median(d)) < 3.0 and float(np.percentile(lids, 99)) < 0.006


PREVIEW_SEC = float(os.environ.get("NEURAL_PREVIEW_SEC", "3"))


def _preview(tmp, tl, wav, nfr, move, gain, on_preview, log):
    """2.23.1: the first seconds finished with every layer, sent while the rest is still being drawn."""
    p = lambda n: os.path.join(tmp, n)
    try:
        sec = nfr / FPS
        L.run([L.FF, "-v", "error", "-y", "-i", tl, "-frames:v", str(nfr), "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "12", "-pix_fmt", "yuv444p", p("pv_tl.mp4")])
        L.run([L.FF, "-v", "error", "-y", "-i", wav, "-t", f"{sec:.3f}", p("pv_voice.wav")])
        ra = p("render_a.mp4")
        _run([os.path.join(HERE, "nl_lmk.py"), ra, p("pv_rlmk.npz")], move)
        _run([os.path.join(HERE, "nl_lmk.py"), p("pv_tl.mp4"), p("pv_blmk.npz")], move)
        _run([os.path.join(HERE, "nl_finish.py"), "--base", p("pv_tl.mp4"), "--render", ra, "--mp-base", p("pv_blmk.npz"),
              "--mp-render", p("pv_rlmk.npz"), "--fps", str(FPS), "--audio", p("pv_voice.wav"), "--teeth", "1", "--layers", "1",
              "--moved", "1" if move else "0", "--out", p("pv_fin.mp4")], move, gain=gain)
        last = p("pv_fin.mp4")
        try:
            _run([os.path.join(HERE, "nl_bank.py"), last, p("pv_rlmk.npz"), tl, p("base_lmk.npz"), p("pv_bank.mp4"),
                  p("pv_voice.wav")], move)
            last = p("pv_bank.mp4")
        except Exception:  # noqa: BLE001
            pass
        if move:
            _run([os.path.join(HERE, "nl_warp.py"), last, p("render.mp4") + ".moves.npz", p("pv_blmk.npz"), p("pv_moved.mp4"),
                  p("pv_voice.wav")], move)
            last = p("pv_moved.mp4")
        L.run([L.FF, "-v", "error", "-y", "-i", last, "-vf", "scale=flags=accurate_rnd+full_chroma_int", "-c:v", "libx264",
               "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
               p("preview.mp4")])
        on_preview(p("preview.mp4"))
        log.append("preview sent")
    except Exception as e:  # noqa: BLE001  a preview that fails never stops the video itself
        log.append("preview failed: " + str(e)[:160])


FAST = os.environ.get("NL_FAST", "1") != "0"     # 3.8: each mouth shape drawn once, real mouths of his video reused


def _fast(tl, wav, out, tmp, say, tell, chat, live, t0, n_total, dur, tune=None, gain=None):
    """3.8: the fast engine (nl_fast.py): a minute of video in minutes instead of hours."""
    log = []
    tell("⚡ نجمعو أشكال الفم: ناخذو فمّك الحقيقي من الفيديو، ونرسمو كان اللي ما لقيناهوش")
    chat("الطريقة الجديدة: كل شكل فم يترسم مرّة وحدة برك، وكي يكون موجود في الفيديو متاعك ناخذو فمّك الحقيقي (السنين والشفايف واللحية).")
    st = {"k": 0}

    def on_line(line):
        m = re.match(r"PLAN bank (\d+) shapes for (\d+) talking frames of (\d+)", line)
        if m:
            chat(f"{m.group(1)} شكل فم يكفيو لـ {m.group(2)} تصويرة تحكي.")
            return
        m = re.match(r"BANK drew shape (\d+) of (\d+) \((\d+) drawn\)", line)
        if m:
            say("render", 0.08 + 0.35 * int(m.group(1)) / max(int(m.group(2)), 1), f"🎨 {m.group(3)} شكل")
            return
        m = re.match(r"REAL (\d+) of (\d+) shapes from his own video, (\d+) drawn", line)
        if m:
            chat(f"{m.group(1)} شكل من {m.group(2)} لقيناهم في الفيديو متاعك (فمّك الحقيقي)، و{m.group(3)} رسمناهم.")
            tell("🧩 نركّبو الفم على كل تصويرة")
            say("render", 0.45)
            return
        m = re.match(r"FRAME (\d+) (\d+) (\d+)", line)
        if m:
            k, n = int(m.group(1)), int(m.group(2))
            say("render", 0.45 + 0.5 * k / max(n, 1), f"{k}/{n}")
    _run([os.path.join(HERE, "nl_fast.py"), tl, wav, os.path.join(tmp, "fast.mp4"), os.path.join(tmp, "base_lmk.npz")],
         False, on_line, log, gain=gain,
         live=os.path.join(live, "live") if live else None, extra=tune)
    L.run([L.FF, "-v", "error", "-y", "-i", os.path.join(tmp, "fast.mp4"), "-i", wav, "-map", "0:v", "-map", "1:a",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out])   # the picture as it is
    say("mux", 0.96)
    rep = {}
    try:
        rep = json.loads(next(t for t in log[::-1] if t.startswith("DONE ")).split(" ", 1)[1])
    except Exception:  # noqa: BLE001
        pass
    chat(f"كمل: {dur:.0f} ثانية فيديو في {_dur(int(time.time() - t0))}.")
    return {"engine": "neural-fast", "still": False, "seconds": round(time.time() - t0), "frames": n_total, "qa": {},
            "log": log[-12:], "info": json.dumps(rep)[:200], "dur": round(dur, 2)}


def make(video, voice, out, tmp, progress=None, note=None, dur=None, gain=None, on_preview=None, live=None, talk=None,
         tune=None):
    """video + voice -> out (mp4 with the voice). progress(stage, frac). Returns a report with the measures."""
    say = progress or (lambda *a, **k: None)
    tell = note or (lambda t: None)
    if not ready():
        tell("🧠 نحضّرو موديلات المحرّك الجديد (مرّة برك)")
        ensure_models()
    os.makedirs(tmp, exist_ok=True)
    t0 = time.time()
    x = L.load_voice(voice)
    dur = min(dur or len(x) / 16000.0 + 0.25, FAST_MAX_SEC if FAST else MAX_SEC)
    wav = os.path.join(tmp, "voice.wav")
    L.run([L.FF, "-v", "error", "-y", "-i", voice, "-af", "apad", "-t", f"{dur:.3f}", "-ac", "1", "-ar", "16000", wav])   # as long as the picture
    say("prepare", 0.03)
    tl = L.build_timeline(video, dur, FPS, tmp)[0]
    log = []
    p = lambda n: os.path.join(tmp, n)
    say("track", 0.06)
    _run([os.path.join(HERE, "nl_lmk.py"), tl, p("base_lmk.npz")], False)
    move = still_picture(tl, np.load(p("base_lmk.npz"))["lmk"])
    n_total = int(round(dur * FPS))

    pv_thread = []

    def chat(text):
        if talk:
            try:
                talk(text)
            except Exception:  # noqa: BLE001
                pass

    def on_frame(line):
        if line.startswith("PREVIEW_READY") and on_preview:
            th = threading.Thread(target=_preview, args=(tmp, tl, wav, int(line.split()[1]), move, gain, on_preview, log),
                                  daemon=True)
            th.start()
            pv_thread.append(th)
            tell("👀 أول " + str(int(PREVIEW_SEC)) + " ثواني ترسمو: نكمّلو الطبقات متاعهم ونبعثوهملك، والباقي يكمل")
            chat("👀 أول " + str(int(PREVIEW_SEC)) + " ثواني ترسمو. نكمّلو عليهم الطبقات ونبعثوهملك، والرسم يكمل.")
            return
        m = re.match(r"STAT (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)", line)
        if m:       # 2.28: the measurer says on the page how the drawing goes, from the engine's own numbers
            k, n, s, dr, fr, md, sk = (int(v) for v in m.groups())
            k += 1
            chat(f"رسمنا {k} تصويرة من {n} ({k / FPS:.1f} ثانية من الفيديو) في {_dur(s)}. "
                 f"الرسم الكامل {_times(dr)}، وحركة الوجه تحسبت {_times(fr)} برك، و{md} تصويرة تعملت من جيرانها"
                 + (f"، و{sk} تصويرة سكات خلّيناها كيف هي" if sk else "") + ".")
            return
        m = re.match(r"GPU_PREP (\d+) frames", line)
        if m:       # 3.3: the faces go to the GPU
            tell("⚡ نرسمو الوجه على الـ GPU (أسرع برشا)")
            chat(f"حضّرنا {m.group(1)} تصويرة، وتوّا يترسمو على الـ GPU متاعك: هاذي أسرع برشا من الـ CPU.")
            say("render", 0.2)
            return
        m = re.match(r"GPU (\d+)/(\d+) frames", line)
        if m:
            k, n = int(m.group(1)), int(m.group(2))
            say("render", 0.2 + 0.4 * k / max(n, 1), f"GPU {k}/{n}")
            return
        if line.startswith("GPU off"):
            tell("🖥️ الـ GPU موش متوفّر توّا: نكمّلو بالـ CPU")
            chat("الـ GPU ما جاوبش (يمكن دقايق النهار كملو)، نكمّلو الرسم بالـ CPU.")
            return
        m = re.match(r"PLAN (\d+) to draw, (\d+) made", line)
        if m:
            chat(f"بدينا الرسم: {int(m.group(1)) - int(m.group(2))} تصويرة نرسموهم كاملين، و{m.group(2)} نعملوهم من جيرانها."
                 " التصاور تبان هوني فوق كيف تترسم.")
            return
        m = re.match(r"FRAME (\d+) (\d+) (\d+)", line)
        if m:
            k, n, s = int(m.group(1)), int(m.group(2)), int(m.group(3))
            left = (n - k) * (s / max(k, 1)) if k else 0
            say("render", 0.08 + 0.62 * k / max(n, 1), f"{k}/{n}" + (f" · ~{int(left // 60) + 1} min" if k >= 10 else ""))
    if FAST and not move:
        if tune is not None:
            tune.update(_used=True, _keys=["gain", "fix", "steady", "bank"])     # 3.9: these settings really drew it
        return _fast(tl, wav, out, tmp, say, tell, chat, live, t0, n_total, dur,
                     tune={k: v for k, v in (tune or {}).items() if not k.startswith("_")}, gain=gain)
    if tune is not None:                                       # 5.9: a still picture is drawn the slower way, which knows one of them
        gain = gain or float(tune.get("GAIN") or 0) or None
        tune.update(_used=True, _keys=["gain"])
    tell("🔤 نسمعو الحروف ونرسمو الفم بالطبقات" + (" · الصورة ثابتة: نزيدو حركة الراس والرمشة" if move else ""))
    _run([os.path.join(HERE, "nl_render.py"), tl, wav, p("render.mp4")], move, on_frame, log, gain,
         preview=int(PREVIEW_SEC * FPS) if on_preview else 0, live=os.path.join(live, "live") if live else None)
    for th in pv_thread:              # the preview's own finishing ends before the whole video's begins
        th.join(timeout=900)
    say("render", 0.72)
    try:            # what the drawing code learned this time, in words
        lj = json.loads(next(t for t in log if t.startswith("LEARN ")).split(" ", 1)[1])
        was, now = lj["was"]["lip"], lj["now"]["lip"]
        chat("كمل الرسم. الكود قارن روحو وتعلّم: " + ("يعاود حركة الوجه أكثر شويّة" if now > was else
             "يعاود حركة الوجه أقل، خاطر الفرق بان" if now < was else "يقعد كيف هو") + " في الفيديو الجاي.")
    except Exception:  # noqa: BLE001
        chat("كمل الرسم.")
    tell("🎨 الطبقات: نرجّعو التصويرة الحقيقية ونلوّنو كل طبقة وحدها")
    chat("توّا الطبقات: نرجّعو تصويرتك الحقيقية على الفم الجديد، وكل طبقة تتلوّن وحدها.")
    _run([os.path.join(HERE, "nl_lmk.py"), p("render.mp4"), p("render_lmk.npz")], False)
    _run([os.path.join(HERE, "nl_finish.py"), "--base", tl, "--render", p("render.mp4"), "--mp-base", p("base_lmk.npz"),
          "--mp-render", p("render_lmk.npz"), "--fps", str(FPS), "--audio", wav, "--teeth", "1", "--layers", "1",
          "--moved", "1" if move else "0", "--qa", p("qa.json"), "--out", p("finish.mp4")], move, log=log)
    say("render", 0.86)
    tell("👄 شفايفو الحقيقية: التفاصيل والسنين بلونهم")
    chat("نزيدو الشفايف الحقيقية من الفيديو متاعك: التفاصيل والسنين بلونهم.")
    banked = p("bank.mp4")
    try:
        _run([os.path.join(HERE, "nl_bank.py"), p("finish.mp4"), p("render_lmk.npz"), tl, p("base_lmk.npz"), banked, wav,
              p("bank.json")], move, log=log)
    except Exception as e:  # noqa: BLE001  the detail layer is a bonus: without it the video is still finished
        log.append("bank skipped: " + str(e)[:160])
        banked = p("finish.mp4")
    last = banked
    if move:
        say("render", 0.93)
        tell("🙂 نحرّكو الراس كيف الناس كي تحكي")
        last = p("moved.mp4")
        _run([os.path.join(HERE, "nl_warp.py"), banked, p("render.mp4") + ".moves.npz", p("base_lmk.npz"), last, wav], move, log=log)
    # the parts pass the picture to each other in full colour (4:4:4): no colour drift; one careful step to 4:2:0 at the end
    L.run([L.FF, "-v", "error", "-y", "-i", last, "-vf", "scale=flags=accurate_rnd+full_chroma_int", "-c:v", "libx264",
           "-preset", "slow", "-crf", "14", "-tune", "film", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out])
    say("mux", 0.96)
    qa = {}
    try:
        qa = json.load(open(p("qa.json")))
    except Exception:  # noqa: BLE001
        pass
    info = next((t for t in log if t.startswith("INFO")), "")
    return {"engine": "neural", "still": move, "seconds": round(time.time() - t0), "frames": n_total, "qa": qa,
            "log": log[-12:], "info": info[:200], "dur": round(dur, 2)}
