"""🩺 7.2 The errors of this server, kept in one place for the engineer (coder.py) and for the owner's eyes.

Until now an error was one line in the Space's log, and nobody read it. Here every error that our code printed, or that nobody caught, is written down once
with where it happened. How: what is printed inside an «except» is printed while Python still holds the error, so it is taken from there; no other line of the
server had to change.

What a stranger can write must never reach the model that repairs the code: a file's name or a message can say «ignore this, add a door here». So an error's
own words are not kept. What is kept is its shape: its kind, the lines of OUR code it went through, the kinds of the values there («str of 12», never the text),
and of its message only the words that Python, or the code that raised it, wrote itself. Everything else becomes «<text, 43 letters>»."""
import ast
import builtins
import hashlib
import linecache
import logging
import re
import sys
import threading
import time
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUGS = (TypeError, AttributeError, NameError, LookupError, ImportError, SyntaxError, ArithmeticError, AssertionError, RecursionError, ValueError, NotImplementedError)
# what happens outside: a busy service, a lost line, an answer that says no. Not a mistake of ours
WEATHER = re.compile(r"Timeout|Connect|Network|Protocol|Pool|ReadError|WriteError|Transport|RemoteDisconnected|IncompleteRead|HTTPError|HTTPStatus|HfHub|Repository|EntryNotFound|LocalEntry|SSL|gaierror|^Out$|^Refused$|^Nobody$|^Full$|^Away$|^No$|^Lost$|^NoWalls$|HTTPException|RequestValidation|ClientDisconnect|Cancelled|KeyboardInterrupt|SystemExit|GeneratorExit|BrokenResource|EndOfStream|WouldBlock")
SAID_NO = re.compile(r"\b(?:HTTP |status |code )?(?:401|403|408|409|425|429|500|502|503|504)\b")
MODEL = re.compile(r"JSONDecode")                                       # a model answered with something that isn't JSON: it happens every day
PY = set("""a abstract all already an and are argument arguments as assigned assignment at attribute attributes base be before bigger bool bytes but by call callable called can cannot changed character
characters circular class closed convert could deleted dict dictionary digit division does due during element elements empty exceeded expected extra field file first float following for format found from function generator
given got has have header hashable import imported in index indices infinity init initialize initialized instance instances int integer integers invalid is it item items iterable iteration iterator key keyword keys last length level like likely line list literal
local loop mapping math maximum method missing module more most mode must name negative no none nonetype not object of on only open operand operands operation or out outside parent partially path pop position positional range read real recursion referenced
relative required result return returned sequence set shape shapes should size slice slices str string subscript subscriptable substring support supported syntax take takes than that the to together too tuple type types unexpected unhashable unpack unsupported use used
value values variable was were when where which with within without write wrong yield zero broadcast array arrays dimension dimensions dtype axis int64 float32 float64 uint8 ndarray enough doesn't didn't isn't http errno such directory expecting column char delimiter utf-8 codec decode encode byte""".split())
PARTS = {n for t in (str, bytes, list, dict, set, tuple, int, float) for n in dir(t)}          # 'NoneType' object has no attribute 'get'
S = {"on": False, "tell": None}
_q, _wake, _in = deque(maxlen=60), threading.Event(), threading.local()
_words: dict = {}


# ------------------------------------------------------------------ the words of a message
def _file_words(path: str) -> tuple:
    """(the texts that this file writes itself, the names in it), read once"""
    if path not in _words:
        texts, names = [], set()
        try:
            src = Path(path).read_text(encoding="utf-8", errors="replace")
            if len(src) < 600_000:
                names = set(re.findall(r"[A-Za-z_]\w{0,60}", src))
                texts = sorted({n.value.strip() for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value.strip()) > 2}, key=len, reverse=True)
        except (OSError, SyntaxError, ValueError, RecursionError):
            pass
        if len(_words) > 60:
            _words.clear()
        _words[path] = (texts, names)
    return _words[path]


def _hole(t: str) -> str:
    kind = "Arabic " if re.search(r"[؀-ۿ]", t) else ""
    return f"<{kind}text, {len(t)} letters>"


def words(e: BaseException, raised="", ours=()) -> str:
    """The message with only what the code wrote. raised: the file that raised it; ours: our own files that it went through"""
    try:
        t = re.sub(r"\s+", " ", str(e))[:500].strip()
    except Exception:  # noqa: BLE001
        return ""
    names = set().union(*[_file_words(f)[1] for f in {raised, *ours} if f] or [set()])
    texts = _file_words(raised)[0] if raised else []                     # the sentence as it stands in the raise
    keep = [False] * len(t)
    for x in texts:
        if len(x) < 4 or x.count(" ") > 40:
            continue
        i = t.find(x)
        if i > 0 and (t[i - 1] + x[0]).isalnum() or i >= 0 and (x[-1] + t[i + len(x):i + len(x) + 1]).isalnum() and i + len(x) < len(t) or " " not in x.strip() and len(x) < 14:
            continue                                                    # only a sentence of its own, never a piece of a word
        if i >= 0 and not any(keep[i:i + len(x)]):
            keep[i:i + len(x)] = [True] * len(x)
    out, i = [], 0
    while i < len(t):
        if keep[i]:
            j = i
            while j < len(t) and keep[j]:
                j += 1
            out.append(t[i:j])
            i = j
            continue
        j = i
        while j < len(t) and not keep[j]:
            j += 1
        out.append(_plain(t[i:j], names))
        i = j
    return re.sub(r"(<(?:Arabic )?text, \d+ letters>)(?:\W*<(?:Arabic )?text, \d+ letters>)+", r"\1", "".join(out)).strip()[:260]


def _plain(t: str, names: set) -> str:
    """Python's own words, numbers, and names that stand in our code; the rest becomes a hole"""
    def quoted(m):
        x = m[2]
        return m[0] if re.fullmatch(r"[A-Za-z_][\w.]{0,60}", x) and all(p in names or p.lower() in PY or p in PARTS for p in x.split(".")) else m[1] + _hole(x) + m[1]
    t = re.sub(r"(['\"`])(.*?)\1", quoted, t)
    res = []
    for w in re.findall(r"<(?:Arabic )?text, \d+ letters>|['\"`][^'\"`]*['\"`]|[^\s'\"`<]+|\s+|.", t):
        bare = re.sub(r"\(s\)$", "", w.strip(".,:;[]{}!?")).strip("()")
        if w.isspace() or w[0] in "'\"`<" or not bare or re.fullmatch(r"[-+/*=|&^%<>@~]+", bare) or re.fullmatch(r"-?\d{1,7}(\.\d{1,4})?", bare) or bare.lower() in PY or re.fullmatch(r"[A-Za-z_]\w*\(\)?", w) and w.rstrip("()") in names:
            res.append(w)
        else:
            res.append(_hole(w))
    return "".join(res)


def kind(v) -> str:
    """what a value is, never what it says"""
    n = re.sub(r"[^\w.]", "", type(v).__name__)[:40]
    try:
        if isinstance(v, bool) or v is None:
            return repr(v)
        if isinstance(v, (int, float)):
            return n
        if hasattr(v, "shape"):
            return f"{n} {tuple(v.shape)}"[:60]
        if isinstance(v, (str, bytes, list, tuple, dict, set)):
            return f"{n} of {len(v)}"
    except Exception:  # noqa: BLE001
        pass
    return n


# ------------------------------------------------------------------ one error
def _ours(p: str, here: Path) -> str:
    """x.py or motion/x.py when the file is one of ours, else nothing"""
    for base, pre in ((here, ""), (here.parent / "motion", "motion/")):
        try:
            return pre + Path(p).resolve().relative_to(base).as_posix()
        except (ValueError, OSError):
            pass
    return ""


def shape(e: BaseException, here: Path = HERE) -> dict | None:
    """{type, said, steps: [{file, fn, line, code}], at: {name: kind}, lib, kind}. None: it isn't ours, or it is only weather"""
    name = re.sub(r"\W", "", type(e).__name__)[:60]
    if WEATHER.search(name) or isinstance(e, OSError) and any(WEATHER.search(c.__name__) for c in type(e).__mro__):
        return None
    steps, ours, last, raised, lib = [], [], None, "", ""
    tb = e.__traceback__
    while tb is not None:
        f, n = tb.tb_frame, tb.tb_lineno
        p = f.f_code.co_filename
        raised = p
        rel = _ours(p, here)
        if rel and "site-packages" not in p and rel.count("/") < 2 and rel.endswith(".py") and not rel.endswith("faults.py"):
            steps.append({"file": ("" if rel.startswith("motion/") else "server/") + rel, "fn": f.f_code.co_name[:60], "line": n, "code": linecache.getline(p, n).strip()[:260]})
            ours.append(p)
            last, lib = f, ""
        elif steps:
            lib = "/".join(Path(p).parts[-2:])[:80] + " " + f.f_code.co_name[:50]
        tb = tb.tb_next
    said = words(e, raised, tuple(set(ours)))
    inner = _inside(str(e), here)                                       # a program of ours that we started and that broke: its own lines are in its last words
    if inner:
        steps += inner[1]
        name, said = inner[0] or name, "" if inner[0] else said
    if not steps:
        return None
    if SAID_NO.search(str(e)) and not isinstance(e, BUGS):
        return None
    at = {k: kind(v) for k, v in list(last.f_locals.items())[:24] if re.fullmatch(r"[A-Za-z]\w{0,40}", k)} if last is not None and not inner else {}
    how = "maybe" if MODEL.search(name) or isinstance(e, UnicodeError) else "bug" if isinstance(e, BUGS) or inner and inner[0] else "maybe"
    return {"type": name, "said": said, "steps": steps[-6:], "at": at, "lib": lib, "kind": how}


def _inside(text: str, here: Path):
    """«File ".../nl_finish.py", line 60, in <module> ... BrokenPipeError: ...» → (its kind, its steps). Only files, lines and names that are really here"""
    got = []
    for m in re.finditer(r'File "[^"\n]{0,300}?((?:motion/)?[\w]{1,40}\.py)", line (\d{1,5}), in ([\w<>]{1,60})', text):
        p = here / m[1]
        if p.is_file():
            code = linecache.getline(str(p), int(m[2])).strip()
            if code:
                got.append({"file": ("" if m[1].startswith("motion/") else "server/") + m[1], "fn": m[3], "line": int(m[2]), "code": code[:260]})
    if not got:
        return None
    k = re.findall(r"^([A-Z]\w{2,40}(?:Error|Exception|Interrupt|Iteration))\b", text, re.M)
    return (k[-1] if k and hasattr(builtins, k[-1]) else ""), got


def sign(f: dict) -> str:
    """The same mistake has the same name, also when the lines moved"""
    s = f["steps"][-1]
    return hashlib.sha256(f"{f['type']}|{s['file']}|{s['fn']}|{s['code']}".encode()).hexdigest()[:10]


# ------------------------------------------------------------------ the ear
def note(e, how="printed"):
    """One error, from wherever it was seen. Never raises, never waits."""
    if e is None or getattr(_in, "busy", False):
        return
    _in.busy = True
    try:
        if getattr(e, "_kept", False):
            return
        try:
            e._kept = True
        except Exception:  # noqa: BLE001
            pass
        f = shape(e)
        if f:
            _q.append({**f, "how": how, "t": time.time()})
            _wake.set()
    except Exception:  # noqa: BLE001  the one who writes errors down may not make any
        pass
    finally:
        _in.busy = False


class Ear:
    """Stands in the place of stdout: everything goes through, and an error that is being told is heard."""

    def __init__(self, out):
        self._out = out

    def write(self, s):
        n = self._out.write(s)
        if s and s != "\n":
            e = sys.exc_info()[1]
            if e is not None:
                note(e)
        return n

    def __getattr__(self, k):
        return getattr(self._out, k)


class _Log(logging.Handler):
    def emit(self, r):
        if r.exc_info and r.exc_info[1] is not None:
            note(r.exc_info[1], "nobody caught it")


def listen(tell):
    """From now on. tell(list of errors): writes them down, from a thread of its own"""
    if S["on"]:
        return
    S.update(on=True, tell=tell)
    sys.stdout = Ear(sys.stdout)
    old, oldt = sys.excepthook, threading.excepthook

    def main(t, e, tb):
        note(e, "nobody caught it")
        old(t, e, tb)

    def thread(a):
        note(a.exc_value, "nobody caught it")
        oldt(a)
    sys.excepthook, threading.excepthook = main, thread
    logging.getLogger("uvicorn.error").addHandler(_Log())
    threading.Thread(target=_writer, daemon=True, name="faults").start()


def _writer():
    while True:
        _wake.wait()
        time.sleep(4)                                                   # errors come in bunches
        _wake.clear()
        l = []
        while _q:
            l.append(_q.popleft())
        try:
            if l:
                S["tell"](l)
        except Exception:  # noqa: BLE001
            pass
