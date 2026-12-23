"""🧠 The open-source agent: a small open model (Qwen2.5 Instruct, Apache-2.0) running on this server's CPU with
llama.cpp. No key, no account, no money: it reads the owner's words and the engine's measurements and answers in JSON.

It sets itself up in the background the first time the server is idle: the llama.cpp wheel (CPU build) and the model
file (~1 GB, from the model's official page on Hugging Face) go into the models folder and stay there. If either can't
be had, the agent stays off and the bot carries on exactly as before (Gemini and the agent's own rules).
  OPEN_AGENT=off            turns it off
  OPEN_MODEL_REPO / _FILE   another GGUF model (default Qwen/Qwen2.5-1.5B-Instruct-GGUF, q4_k_m)"""
import json
import os
import subprocess
import sys
import threading
import time

ON = os.environ.get("OPEN_AGENT", "on").strip().lower() != "off"
REPO = os.environ.get("OPEN_MODEL_REPO", "Qwen/Qwen2.5-1.5B-Instruct-GGUF")
FILE = os.environ.get("OPEN_MODEL_FILE", "qwen2.5-1.5b-instruct-q4_k_m.gguf")
WHEELS = os.environ.get("LLAMA_WHEELS", "https://abetlen.github.io/llama-cpp-python/whl/cpu")
NAME = "Qwen2.5 مفتوح المصدر"

_s = {"state": "off" if not ON else "waiting", "llm": None, "error": "", "lock": threading.Lock(), "busy": threading.Lock()}



def cpus() -> int:
    """3.4.1: the CPUs this container may really use. os.cpu_count() gives the whole machine's (many more than the
    2 of the free Space), and llama.cpp with too many threads crawls: the team took minutes to answer «مرحبا»."""
    n = os.cpu_count() or 2
    try:
        n = min(n, len(os.sched_getaffinity(0)))
    except Exception:  # noqa: BLE001
        pass
    try:
        q, per = open("/sys/fs/cgroup/cpu.max").read().split()[:2]
        if q != "max":
            n = min(n, max(1, int(round(int(q) / int(per)))))
    except Exception:  # noqa: BLE001
        try:
            q = int(open("/sys/fs/cgroup/cpu/cpu.cfs_quota_us").read())
            per = int(open("/sys/fs/cgroup/cpu/cpu.cfs_period_us").read())
            if q > 0:
                n = min(n, max(1, int(round(q / per))))
        except Exception:  # noqa: BLE001
            pass
    return max(1, n)

def folder():
    import lipsync as L
    d = os.path.join(L.MODELS, "open_agent")
    os.makedirs(d, exist_ok=True)
    return d


def state():
    return _s["state"]


def ready():
    return _s["state"] == "ready" and _s["llm"] is not None


def _setup():
    """Install llama.cpp (prebuilt CPU wheel only: nothing is compiled here) and fetch the model, then load it."""
    try:
        try:
            import llama_cpp  # noqa: F401
        except ImportError:
            _s["state"] = "installing"
            r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--prefer-binary", "--only-binary=llama-cpp-python",
                                "--extra-index-url", WHEELS, "llama-cpp-python"], capture_output=True, text=True, timeout=1800)
            if r.returncode != 0:
                raise RuntimeError("llama.cpp install: " + (r.stderr or r.stdout)[-200:])
            import importlib
            importlib.invalidate_caches()
        _s["state"] = "downloading"
        from huggingface_hub import hf_hub_download
        path = hf_hub_download(REPO, FILE, local_dir=folder())
        _s["state"] = "loading"
        from llama_cpp import Llama
        _s["llm"] = Llama(model_path=path, n_ctx=3072, n_threads=cpus(), verbose=False)
        _s["state"] = "ready"
        print("open agent ready:", FILE, "threads", cpus(), flush=True)
    except Exception as e:  # noqa: BLE001
        _s["state"], _s["error"] = "error", str(e)[:200]
        print("open agent off:", _s["error"], flush=True)


def start(idle=None):
    """Set up in the background, once, when no video is being made (idle: a function, True when the server is free).
    3.7: with Gemini there (light.py), nothing is set up at start; ensure() does it the first time Gemini fails."""
    if not ON:
        return
    import light
    if not light.local_brains_first():
        _s["state"] = "later"
        return

    def go():
        light.low()
        while idle is not None and not idle():
            time.sleep(20)
        with _s["lock"]:
            if _s["state"] in ("waiting", "error"):
                _setup()
    threading.Thread(target=go, daemon=True).start()


def ensure():
    """3.7: set the model up now if it was left for later (only when Gemini couldn't answer). True when ready."""
    if ready() or not ON:
        return ready()
    with _s["lock"]:
        if _s["state"] in ("later", "waiting", "error"):
            _setup()
    return ready()


def ask(system, user, max_tokens=350, temperature=0.2):
    """One question to the open model; its answer as a dict (JSON), or None when it isn't ready or answers nonsense."""
    if not ready():
        return None
    with _s["busy"]:
        try:
            r = _s["llm"].create_chat_completion(
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                response_format={"type": "json_object"}, temperature=temperature, max_tokens=max_tokens)
            t = r["choices"][0]["message"]["content"]
            return json.loads(t[t.find("{"): t.rfind("}") + 1])
        except Exception as e:  # noqa: BLE001
            print("open agent answer failed:", str(e)[:160], flush=True)
            return None
