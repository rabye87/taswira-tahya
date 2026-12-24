"""«👄 يحكي فيديو» on the GPU: LatentSync (ByteDance, Apache-2.0) run on a Hugging Face ZeroGPU Space, paid for by the
person's own daily GPU minutes (their HF token). The voice is cut into pieces of at most 7.5 s at its pauses (the Space
takes 8 s of audio per call), each piece is sent with the matching piece of the video, and the pieces are joined back,
then the original voice goes on top. When the GPU minutes are used up, the caller falls back to the CPU engine.

Settings (Space secrets / variables of the person's server):
  HF_TOKEN           secret. A Hugging Face token of the person (read access is enough): the GPU minutes are theirs.
  LATENTSYNC_SPACE   optional. Default "fffiloni/LatentSync"; a copy in their own account (e.g. "Rabye/latentsync")
                     keeps their videos off a public Space and gives the same result.
"""
import inspect
import os
import time

import numpy as np

import lipsync as L

SPACE = os.environ.get("LATENTSYNC_SPACE", "fffiloni/LatentSync").strip()
TOKEN = os.environ.get("HF_TOKEN", "").strip()
API = "/generate_lip_sync_video"
PIECE = 7.5           # seconds of voice per call (the public Space keeps 8)
MIN_PIECE = 2.0
FPS = 25.0            # LatentSync works at 25 frames a second
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p"]
AF = "highpass=f=60,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=80:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=11"


class GpuOut(Exception):
    """The daily GPU minutes are used up (or the GPU can't be had now): use the CPU engine."""


def available() -> bool:
    # 4.2: no GPU anywhere (his choice). LIPSYNC_GPU=1 brings it back
    return bool(TOKEN and SPACE) and os.environ.get("LIPSYNC_GPU", "0") == "1"


def cut_points(x, dur):
    """Where to cut the voice: pieces of at most PIECE seconds, each cut at the quietest moment (a pause) between
    3.5 s and PIECE s after the last cut, a little in favour of longer pieces."""
    from scipy.ndimage import uniform_filter1d
    e = uniform_filter1d(L.voice_energy(x, 100, int(dur * 100) + 1), 15)      # 10 ms steps, 150 ms smoothing
    cuts, t = [0.0], 0.0
    while dur - t > PIECE:
        a = int((t + 3.5) * 100)
        b = int(min(t + PIECE, dur - MIN_PIECE) * 100)
        if b <= a:
            b = a + 50
        span = np.arange(a, b)
        score = e[a:b] + 0.04 * (b - span) / 100.0
        t = span[int(np.argmin(score))] / 100.0
        cuts.append(float(t))
    cuts.append(float(dur))
    return cuts


def _is_quota(msg: str) -> bool:
    m = msg.lower()
    return any(w in m for w in ("zerogpu quota", "exceeded your", "gpu task aborted", "no gpu", "quota", "too many requests"))


def make_predict(tmp):
    """One call of the Space: (video piece, voice piece) -> path of the result video."""
    from gradio_client import Client, handle_file
    kw = {"verbose": False}
    params = inspect.signature(Client.__init__).parameters
    kw["token" if "token" in params else "hf_token"] = TOKEN or None      # gradio_client 1.x calls it hf_token
    if "download_files" in params:
        kw["download_files"] = os.path.join(tmp, "dl")
    if "analytics_enabled" in params:
        kw["analytics_enabled"] = False
    cl = Client(SPACE, **kw)

    def predict(v, a):
        return cl.predict(input_video_path=handle_file(v), input_audio_path=handle_file(a), api_name=API)
    return predict


def prepare(video, voice, tmp):
    """The voice's timeline (silent clip at 25 fps, 1280 px at most), the voice at 16 kHz and where to cut it."""
    tmp = os.path.abspath(tmp)
    os.makedirs(tmp, exist_ok=True)
    x = L.load_voice(voice)
    dur = min(len(x) / 16000.0 + 0.25, L.MAX_SECONDS)
    tl, W, H = L.build_timeline(video, dur, FPS, tmp, max_h=1280)
    wav = os.path.join(tmp, "voice16k.wav")
    L.run([L.FF, "-v", "error", "-y", "-i", voice, "-ac", "1", "-ar", "16000", "-t", f"{dur:.3f}", wav])
    cuts = cut_points(x, dur)
    return {"tmp": tmp, "voice": voice, "x": x, "dur": dur, "tl": tl, "W": W, "H": H, "wav": wav, "cuts": cuts,
            "parts": [None] * (len(cuts) - 1), "gpu_s": 0.0, "calls": 0}


def render_piece(ctx, i, predict, lead=0.0):
    """Piece i through LatentSync. lead > 0 starts the call that much earlier (a different take of the same piece)
    and drops the extra frames again, so the piece keeps its exact place in the timeline."""
    a, b = ctx["cuts"][i], ctx["cuts"][i + 1]
    s = max(0.0, a - lead)
    tmp = ctx["tmp"]
    pv, pa = os.path.join(tmp, f"in{i}.mp4"), os.path.join(tmp, f"in{i}.wav")
    L.run([L.FF, "-v", "error", "-y", "-ss", f"{s:.3f}", "-i", ctx["tl"], "-t", f"{b - s:.3f}", "-an", *ENC, pv])
    L.run([L.FF, "-v", "error", "-y", "-ss", f"{s:.3f}", "-i", ctx["wav"], "-t", f"{b - s:.3f}", pa])
    tries = 0
    t0 = time.time()
    while True:
        try:
            r = predict(pv, pa)
            break
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if _is_quota(msg):
                raise GpuOut(msg[:200])
            tries += 1
            if tries >= 2:
                raise RuntimeError("LatentSync: " + msg[:200])
            time.sleep(8)
    ctx["calls"] += 1
    ctx["gpu_s"] += time.time() - t0
    got = r.get("video") if isinstance(r, dict) else (r[0] if isinstance(r, (list, tuple)) else r)
    if not got or not os.path.exists(got):
        raise RuntimeError("LatentSync gave no video")
    skip = int(round((a - s) * FPS))
    frames = int(round((b - a) * FPS))
    po = os.path.join(tmp, f"out{i}_{int(lead * 100)}.mp4")
    W, H = ctx["W"], ctx["H"]
    # same size, same frame count as the piece of the timeline (the model can drop the last frames)
    L.run([L.FF, "-v", "error", "-y", "-i", got, "-an", "-vf",
           f"fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1,tpad=stop_mode=clone:stop_duration=1,"
           f"trim=start_frame={skip},setpts=PTS-STARTPTS", "-frames:v", str(frames), *ENC, po])
    ctx["parts"][i] = po
    return po


def join(ctx, out, offset_frames=0):
    """The pieces back to back, then the voice on top. offset_frames > 0 plays the voice that many frames later."""
    lst = os.path.join(ctx["tmp"], "parts.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in ctx["parts"])
    joined = os.path.join(ctx["tmp"], "joined.mp4")
    L.run([L.FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
    af = (f"adelay={offset_frames * 40}:all=1," if offset_frames > 0 else
          f"atrim=start={-offset_frames * 0.04:.2f},asetpts=PTS-STARTPTS," if offset_frames < 0 else "") + AF
    L.run([L.FF, "-v", "error", "-y", "-i", joined, "-i", ctx["voice"], "-map", "0:v", "-map", "1:a", "-af", af,
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{ctx['dur']:.3f}",
           "-movflags", "+faststart", out])
    return out


def run(video, voice, out, tmp, progress=None, predict=None):
    """video: any video; voice: any audio. All the pieces, joined. Returns (report, ctx)."""
    say = progress or (lambda *a, **k: None)
    t0 = time.time()
    say("prepare", 0.03)
    ctx = prepare(video, voice, tmp)
    predict = predict or make_predict(ctx["tmp"])
    ctx["predict"] = predict
    n = len(ctx["parts"])
    for i in range(n):
        say("render", 0.08 + 0.62 * i / n, f"piece {i + 1}/{n}")
        render_piece(ctx, i, predict)
    say("mux", 0.7)
    join(ctx, out)
    return ({"engine": "latentsync", "space": SPACE, "pieces": n, "seconds": round(ctx["dur"], 2), "fps": FPS,
             "size": f"{ctx['W']}x{ctx['H']}", "took_s": round(time.time() - t0)}, ctx)
