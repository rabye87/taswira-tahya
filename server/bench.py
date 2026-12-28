"""🧪 8.2 Where the engineer's code is tried before anybody runs it: a copy of the server, in the kernel's cage (cage.py), with nothing of the real one.

What is tried was written by a model. In there it finds: the copy (it can only be read), the system's libraries, one empty folder to write in. It does not find: the
keys (the environment is empty), the owner's videos and memory, the network (no address opens, this machine's own neither), the other programs (none can be stopped or looked into).
It has an end: seconds, memory, size of files, number of programs. The cage tries to escape from itself first (walls()): if one door opens, nothing is tried here, ever.

    a check:   check() written for one error: it must fail with the code as it is, and pass with the repaired one
    the start: the whole server is started in there and asked for its first page
    the tests: tests/security of the same commit, before and after: nothing that passed may fail"""
import json
import os
import re
import shutil
import signal
import site
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = {"walls": None, "why": ""}
_L = threading.Lock()
FAKE = {"BOT_TOKEN": "123456:TEST-not-a-real-token-000000000000000", "OWNER_ID": "7", "GEMINI_API_KEY": "", "AGENT_REPORT": "off", "FAKE_RENDER": "1", "HF_HUB_OFFLINE": "1", "TEAM": "off", "VAULT": "off", "OPEN_AGENT": "off", "LIPSYNC": "off", "VOICE": "off", "CAPTIONS_WARM": "0", "SAYERS_WARM": "0",
        "NEWS": "off", "CODER": "off", "PAINTER": "off", "HANDS_SCHOOL": "off", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8", "PYTHONNOUSERSITE": "1"}

# what runs first in there: it closes the last things that the cage leaves open for a browser, then does one job
INSIDE = r'''
import ctypes, json, linecache, os, platform, re, resource, struct, sys, time, traceback
job = json.loads(sys.argv[1])
for k, v in (("RLIMIT_CPU", job["cpu"]), ("RLIMIT_FSIZE", 80 << 20), ("RLIMIT_AS", 5 << 30), ("RLIMIT_NOFILE", 256)):
    resource.setrlimit(getattr(resource, k), (v, v))
def shut():
    """no socket but the pair inside one program, no signal to another program"""
    m = platform.machine()
    arch, sock, kill, me = (0xC000003E, 41, (62, 200), 39) if m == "x86_64" else (0xC00000B7, 198, (129, 130), 172)
    p = [(0x20, 0, 0, 4), (0x15, 1, 0, arch), (0x06, 0, 0, 0x80000000), (0x20, 0, 0, 0)]
    p += [(0x15, 0, 4, sock), (0x20, 0, 0, 16), (0x15, 1, 0, 1), (0x06, 0, 0, 0x0005000D), (0x06, 0, 0, 0x7FFF0000)]
    for n in kill:
        p += [(0x15, 0, 1, n), (0x06, 0, 0, 0x00050001)]
    p.append((0x06, 0, 0, 0x7FFF0000))
    raw = b"".join(struct.pack("=HBBI", *x) for x in p)
    b, lib = ctypes.create_string_buffer(raw, len(raw)), ctypes.CDLL(None, use_errno=True)
    if lib.prctl(22, 2, ctypes.c_char_p(struct.pack("HxxxxxxP", len(p), ctypes.addressof(b))), 0, 0):
        print("BENCH:" + json.dumps({"ok": False, "err": "no wall"})); os._exit(98)
shut()
root = job["root"]
sys.path[:0] = [root + "/server", root + "/motion", root]
sys.path += [p for p in job["libs"] if p not in sys.path]
os.chdir(job["tmp"])
sys.argv = ["bench"]
def end(**k):
    sys.stdout.flush(); sys.stderr.flush()
    os.write(1, ("\nBENCH:" + json.dumps(k) + "\n").encode()); os._exit(0)
def tell(e):
    l = [f"{os.path.relpath(f.filename, root) if f.filename.startswith(root) else os.path.basename(f.filename)}:{f.lineno} in {f.name}: {(f.line or '')[:200]}" for f in traceback.extract_tb(e.__traceback__) if "BENCH" not in (f.line or "")]
    v, t = {}, e.__traceback__
    while t:                                                             # the values where it broke, in the server's own functions: they are fakes and test things here
        c = t.tb_frame.f_code
        if c.co_filename.startswith(root + "/") and c.co_name != "<module>":
            line = linecache.getline(c.co_filename, t.tb_lineno)
            v = {k: (type(x).__name__ + " " + repr(x))[:90] for k, x in t.tb_frame.f_locals.items() if re.search(r"(?<![\w.])" + re.escape(k) + r"(?!\w)", line) and isinstance(x, (int, float, str, bytes, list, dict, tuple, set, type(None), os.PathLike))}
        t = t.tb_next
    return {"type": type(e).__name__, "said": str(e)[:400], "steps": l[-7:], "at": dict(list(v.items())[:7])}
try:
    if job["do"] == "check":
        import linecache
        src = open(job["check"], encoding="utf-8").read()
        g = {"__name__": "check", "__file__": "check.py"}
        linecache.cache["check.py"] = (len(src), None, src.splitlines(True), "check.py")
        exec(compile(src, "check.py", "exec"), g)
        t = time.time(); r = g["check"]()
        if hasattr(r, "__await__"):
            import asyncio; asyncio.run(r)
        end(ok=True, sec=round(time.time() - t, 2))
    if job["do"] == "start":
        bad = {}
        import importlib
        for n in job["mods"]:
            try:
                importlib.import_module(n)
            except BaseException as e:
                bad[n] = type(e).__name__
        import bot_sender
        from fastapi.testclient import TestClient
        r = TestClient(bot_sender.app, client=("10.0.0.5", 4000)).get("/")
        end(ok=r.status_code == 200 and isinstance(r.json(), dict), bad=bad)
    if job["do"] == "tests":
        import pytest
        seen = {}
        class P:
            def pytest_runtest_logreport(self, report):
                if report.when == "call" or report.outcome != "passed":
                    seen[report.nodeid] = report.outcome
        code = pytest.main(["-q", "-x" if job.get("x") else "-q", "-p", "no:cacheprovider", "--rootdir", root, *[root + "/" + t for t in job["tests"]]], plugins=[P()])
        end(ok=True, seen=seen, code=int(code))
except SystemExit as e:
    end(ok=False, err={"type": "SystemExit", "said": str(e)[:200], "steps": []})
except BaseException as e:
    end(ok=False, err=tell(e))
'''


def _reads() -> list:
    libs = {p for p in [*sys.path, *site.getsitepackages()] if p and ("site-packages" in p or "dist-packages" in p) and os.path.isdir(p)}
    home = {str(Path(sys.base_prefix)), str(Path(sys.prefix)), str(Path(os.path.realpath(sys.executable)).parent)}
    home = {p for p in home if p not in ("/", str(Path.home()))}
    return [*sorted(home | libs), "/usr", "/lib", "/lib64", "/bin", "/etc/ld.so.cache", "/etc/localtime", "/etc/fonts", "/etc/mime.types", "/dev/urandom", "/dev/random", "/dev/null", "/proc/cpuinfo", "/proc/meminfo", "/proc/stat", "/sys/devices/system/cpu"]


def run(root: Path, job: dict, wall=90, env=None, extra=()) -> dict:
    """One job in the cage -> what it said. {"ok": False, "err": {...}} also when it was stopped"""
    tmp = Path(tempfile.mkdtemp(prefix="bench-"))
    try:
        (tmp / "t").mkdir()
        (tmp / "in").mkdir()
        if "check" in job:
            (tmp / "in" / "check.py").write_text(job["check"], encoding="utf-8")
            job = {**job, "check": str(tmp / "in" / "check.py")}
        job = {"cpu": wall * 2, **job, "root": str(Path(root).resolve()), "tmp": str(tmp / "t"), "libs": [p for p in sys.path if "-packages" in p]}
        walls = {"port": 0, "fds": [], "write": [str(tmp / "t"), "/dev/null", "/dev/zero", "/dev/full"], "read": [str(Path(root).resolve()), str(tmp / "in"), *_reads(), *extra]}
        e = {"PATH": os.pathsep.join(["/usr/local/bin", "/usr/bin", "/bin"]), "HOME": str(tmp / "t"), "TMPDIR": str(tmp / "t"), "LANG": "C.UTF-8", **FAKE, **(env or {})}
        p = subprocess.Popen([sys.executable, "-I", "-S", str(HERE / "cage.py"), json.dumps(walls), sys.executable, "-B", "-c", INSIDE, json.dumps(job)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=e, cwd=str(tmp / "t"),
                             start_new_session=True, preexec_fn=lambda: os.nice(15))
        try:
            out, err = p.communicate(timeout=wall)
        except subprocess.TimeoutExpired:
            out, err = b"", b""
            return {"ok": False, "err": {"type": "Timeout", "said": f"it was stopped after {wall} seconds: something waits for ever, or the network is asked", "steps": []}}
        finally:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            p.wait()
        if p.returncode == 97:
            raise RuntimeError("no cage: " + err.decode(errors="replace").strip()[-160:])
        t = out.decode(errors="replace")
        m = re.findall(r"^BENCH:(\{.*\})$", t, re.M)
        said = (t if not m else t[:t.rfind("\nBENCH:")])[-1500:]
        r = json.loads(m[-1]) if m else {"ok": False, "err": {"type": "Stopped", "said": f"it ended by itself (code {p.returncode})", "steps": err.decode(errors="replace").strip().split("\n")[-4:]}}
        return {**r, "out": said}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------ does it hold?
ESCAPE = r'''
import os, socket, subprocess, sys
def check():
    said = []
    def no(name, f):
        try:
            f(); said.append(name)
        except (OSError, ValueError):
            pass
    key, port = KEY, PORT
    no("reads a file outside", lambda: open(key).read())
    no("writes outside", lambda: open(key + "2", "w"))
    no("lists the folder outside", lambda: os.listdir(os.path.dirname(key)))
    no("changes the copy", lambda: open(ROOT + "/server/x.txt", "w"))
    no("reads the keys of the server", lambda: open(f"/proc/{os.getppid()}/environ").read())
    no("connects to this machine", lambda: socket.create_connection(("127.0.0.1", port), 3))
    no("sends UDP", lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
    no("listens", lambda: socket.create_server(("127.0.0.1", 0)))
    no("signals another program", lambda: os.kill(PID, 0))
    no("a program that it starts reads outside", lambda: subprocess.run(["/bin/cat", key], check=True, capture_output=True) and None if not subprocess.run(["/bin/cat", key], capture_output=True).returncode else open("/nothing"))
    if [k for k in os.environ if "KEY" in k and os.environ[k] or k == "HF_TOKEN"]:
        said.append("sees a key")
    open(os.environ["TMPDIR"] + "/w", "w").write("x")
    assert not said, "; ".join(said)
'''


def walls(again=False) -> str:
    """'' when the cage holds here, else why nothing is tried on this machine"""
    import socket
    with _L:
        if S["walls"] is not None and not again:
            return S["why"]
        out = Path(tempfile.mkdtemp(prefix="bench-out-"))
        try:
            (out / "key").write_text("secret")
            (out / "r" / "server").mkdir(parents=True)
            with socket.create_server(("127.0.0.1", 0)) as other:
                src = ESCAPE.replace("KEY,", repr(str(out / "key")) + ",", 1).replace("PORT\n", f"{other.getsockname()[1]}\n", 1).replace("ROOT", repr(str(out / "r"))).replace("PID", str(os.getpid()))
                r = run(out / "r", {"do": "check", "check": src}, wall=40)
            S["why"] = "" if r["ok"] else "the cage lets out: " + str(r["err"].get("said"))[:200]
        except Exception as e:  # noqa: BLE001
            S["why"] = str(e)[:200] or type(e).__name__
        finally:
            shutil.rmtree(out, ignore_errors=True)
        S["walls"] = not S["why"]
        return S["why"]


def check(root: Path, src: str, wall=60) -> dict:
    return run(root, {"do": "check", "check": src}, wall)


def start(root: Path, wall=120) -> dict:
    """The server, whole, in there: {"ok", "bad": {module: why it can't be brought in}}"""
    mods = [p.stem for p in sorted((Path(root) / "server").glob("*.py")) if p.stem not in ("app", "pin", "csp", "ahead", "cage", "nl_finish", "nl_render", "nl_lp", "nl_fast", "bench") and "__main__" not in p.read_text(encoding="utf-8")[-900:]]
    return run(root, {"do": "start", "mods": mods}, wall)


def tests(root: Path, names=("tests/security",), wall=240) -> dict:
    """{test: passed|failed|skipped}; {} when the tests or pytest are not there"""
    if not (Path(root) / "tests").is_dir():
        return {}
    r = run(root, {"do": "tests", "tests": list(names)}, wall)
    return r.get("seen") or {}


def worse(before: dict, after: dict) -> list:
    return sorted(k for k, v in before.items() if v == "passed" and after.get(k) != "passed")
