"""🎬 Agent 3, the director: a second open model on this server (Gemma 2 2B instruct, Google's Gemma terms: free to
use, no key, no account, no money), running on the CPU with llama.cpp like the open agent (open_agent.py).

It is the head of production and editing: it reads what the owner writes in the dialogue box, turns it into a plan for
the engine, asks the others, and writes the summary back to him. A different model from the open agent (Qwen), so the
two don't simply agree with themselves.

It sets itself up after the open agent (which installs llama.cpp), when the server is free; the model file (~1.7 GB)
goes into the models folder and stays there. If it can't be had, the director thinks with the open agent's model
instead, and the talk says so.
  DIRECTOR_AGENT=off                      turns it off (the open agent's model plays the director)
  DIRECTOR_MODEL_REPO / DIRECTOR_MODEL_FILE   another GGUF model"""
import json
import os
import threading
import time

import open_agent as OA

ON = os.environ.get("DIRECTOR_AGENT", "on").strip().lower() != "off"
REPO = os.environ.get("DIRECTOR_MODEL_REPO", "bartowski/gemma-2-2b-it-GGUF")
FILE = os.environ.get("DIRECTOR_MODEL_FILE", "gemma-2-2b-it-Q4_K_M.gguf")
NAME = "Gemma 2 مفتوح"

_s = {"state": "off" if not ON else "waiting", "llm": None, "error": "", "lock": threading.Lock(), "busy": threading.Lock()}


def state():
    return _s["state"]


def ready():
    return _s["state"] == "ready" and _s["llm"] is not None


def brain():
    """Which model thinks for the director now (for the roster)."""
    return NAME if ready() else (OA.NAME + " (بلاصة Gemma حتى يتحط)" if OA.ready() else "")


def _setup():
    try:
        import llama_cpp  # noqa: F401  (installed by the open agent)
        _s["state"] = "downloading"
        from huggingface_hub import hf_hub_download
        path = hf_hub_download(REPO, FILE, local_dir=OA.folder())
        _s["state"] = "loading"
        from llama_cpp import Llama
        _s["llm"] = Llama(model_path=path, n_ctx=3072, n_threads=OA.cpus(), verbose=False)
        _s["state"] = "ready"
        print("director agent ready:", FILE, flush=True)
    except Exception as e:  # noqa: BLE001
        _s["state"], _s["error"] = "error", str(e)[:200]
        print("director agent off:", _s["error"], flush=True)


def start(idle=None):
    """Background, once: after the open agent is set up (it brings llama.cpp) and while no video is being made."""
    if not ON:
        return
    import light
    if not light.local_brains_first():
        _s["state"] = "later"
        return

    def go():
        light.low()
        for _ in range(720):                       # up to ~4 hours for the open agent to finish its own setup
            if OA.state() in ("ready", "error", "off"):
                break
            time.sleep(20)
        while idle is not None and not idle():
            time.sleep(20)
        with _s["lock"]:
            if _s["state"] in ("waiting", "error"):
                _setup()
    threading.Thread(target=go, daemon=True).start()


def ensure():
    """3.7: set Gemma up now if it was left for later (only when Gemini couldn't answer)."""
    if ready() or not ON:
        return ready()
    if not OA.ensure():
        return False
    with _s["lock"]:
        if _s["state"] in ("later", "waiting", "error"):
            _setup()
    return ready()


def ask(system, user, max_tokens=400, temperature=0.3):
    """One question to the director; a dict (JSON) or None. Gemma has no system turn, so the rules go first in the
    user turn. When Gemma isn't there, the open agent's model answers in its place."""
    if not ready():
        return OA.ask(system, user, max_tokens=max_tokens, temperature=temperature)
    with _s["busy"]:
        try:
            r = _s["llm"].create_chat_completion(
                messages=[{"role": "user", "content": system + "\n\n" + user}],
                response_format={"type": "json_object"}, temperature=temperature, max_tokens=max_tokens)
            t = r["choices"][0]["message"]["content"]
            return json.loads(t[t.find("{"): t.rfind("}") + 1])
        except Exception as e:  # noqa: BLE001
            print("director answer failed:", str(e)[:160], flush=True)
            return None
