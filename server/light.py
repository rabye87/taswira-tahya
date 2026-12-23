"""🪶 3.7: the server stays light on the free Space's 2 CPUs.
  LIGHT=0                turns all of this off (3.6's behaviour)
- the team thinks with Gemini (seconds) when its key is set; the two open models on this server (Qwen, Gemma) are
  only set up and used when Gemini can't answer, so they don't take a minute of both CPUs for each answer;
- the agent no longer watches films on this CPU by itself (AGENT_WATCH=1 brings it back);
- everything done in the background (learning, setting models up, meetings) runs at the lowest priority, so a video
  being made for him always gets the CPUs first."""
import os
import threading

LIGHT = os.environ.get("LIGHT", "1").strip() != "0"
GEMINI = bool(os.environ.get("GEMINI_API_KEY", "").strip())


def low():
    """This thread (and the ffmpeg it starts) goes to the back of the CPU queue."""
    if not LIGHT:
        return
    try:
        os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 19)
    except Exception:  # noqa: BLE001
        pass


def local_brains_first() -> bool:
    """True when the team should think with the open models on this server rather than Gemini."""
    return not (LIGHT and GEMINI)
