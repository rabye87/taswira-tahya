"""👷 7.2 The engineer: it repairs this server's own code, and writes what the contractors proposed and the owner approved.

  1. finds     an error that the server met (faults.py), a mistake that is seen without any AI (code_map.look), or the owner's words («the video comes twice»)
  2. reads     the functions around it, and nothing else: the free models take little at a time
  3. proves    it writes a small check() first: with the code as it is, it must fail. An error that can't be shown again isn't «repaired»
  4. repairs   the smallest change of lines; what is dangerous is refused by code_map.may(), whoever wrote it, without asking a model
  5. tries     everything in the cage of bench.py: the check passes now, the whole server starts, the attack tests are as good as before
  6. shows     a second look by the model at the change alone, then two plain sentences for the owner: what was broken, what changes
  7. waits     nothing goes out by itself: only the owner's word publishes it (ship.py), and his word takes it back

What it can't do is said as it is. Everything that a model reads here is our code and the owner's words; an error's text comes as its shape only (faults.py)."""
import ast
import hashlib
import hmac
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import bench
import code_map as C
import faults

HERE = Path(__file__).resolve().parent
_L, _work = threading.RLock(), threading.Lock()
_D = {"d": None}
S = {"now": None, "stop": lambda: False, "commit": lambda: "", "tell": None}
FRESH = {"n": 0, "faults": {}, "jobs": [], "did": [], "looked": ""}
TRIES, A_DAY = 4, 4


class Away(Exception):
    """The free share is used up, or the owner needs the server: nothing is learned from half of it."""


# ------------------------------------------------------------------ what is kept
def _file() -> Path:
    import lipsync_agent
    return Path(lipsync_agent.memory().folder) / "global" / "coder.json"


def load() -> dict:
    with _L:
        if _D["d"] is None:
            try:
                d = json.loads(_file().read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                d = {}
            _D["d"] = {**json.loads(json.dumps(FRESH)), **(d if isinstance(d, dict) else {})}
        return _D["d"]


def save(push=False):
    with _L:
        d = load()
        d["jobs"] = d["jobs"][-60:]
        if len(d["faults"]) > 80:
            for k in sorted(d["faults"], key=lambda k: d["faults"][k]["last"])[:len(d["faults"]) - 80]:
                d["faults"].pop(k)
        p = _file()
        p.parent.mkdir(parents=True, exist_ok=True)
        t = p.with_name("coder.json.new")
        t.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        t.replace(p)
    if push:
        try:
            import lipsync_agent
            lipsync_agent.db_push([], "the engineer")
        except Exception:  # noqa: BLE001
            pass


def seal(j: dict) -> str:
    """The change that was tried is signed: one that was altered since (a copy that came back from elsewhere) can't be published"""
    k = hashlib.sha256(b"taswira-coder:" + os.environ.get("BOT_TOKEN", "").strip().encode()).digest()
    return hmac.new(k, json.dumps([j["id"], j["base"], j["files"]], sort_keys=True).encode(), hashlib.sha256).hexdigest()


def one(i):
    return next((j for j in load()["jobs"] if str(j["id"]) == str(i)), None)


def heard(l: list):
    """The errors that the server met, from faults.py"""
    with _L:
        d = load()
        for f in l:
            k = faults.sign(f)
            x = d["faults"].setdefault(k, {**f, "n": 0, "first": f["t"], "state": "new", "tried": 0})
            x.update(n=x["n"] + 1, last=f["t"], commit=S["commit"]())
            if x["state"] == "repaired" and f["t"] > x.get("at", 0):       # it came back after it was repaired
                x["state"] = "back"
                if S["tell"]:
                    S["tell"]("back", x)
        save()


# ------------------------------------------------------------------ who thinks
def brains(prompt: str, tokens=2200, temp=.2, best=False) -> str:
    """The free models, one after the other: the full Gemini a few times a day (its share is small, others need it too), then Gemma, Google's open model with a big
    share of its own. '' when nobody answered."""
    import crew
    import gem
    import lipsync_agent as AG
    if best and _share():
        try:
            return gem.ask([{"text": prompt}], tokens + 6000, temp=temp, wait=150, total=220, k=AG.GEMINI_KEY, read=lambda t: {"t": t})["t"]
        except gem.Refused:
            return ""
        except RuntimeError:
            pass
    for i in range(4):
        r = _gemma(crew, AG, prompt, tokens, temp)
        if r:
            return r
        if S["stop"]():
            raise Away("the server is needed")
        time.sleep(62)                                                    # its share is counted by the minute
    raise Away("no answer")


def _share() -> bool:
    with _L:
        d, day = load(), time.strftime("%Y-%m-%d", time.gmtime())
        n = d.get("full") if (d.get("full") or [""])[0] == day else [day, 0]
        if n[1] >= 6:
            return False
        d["full"] = [day, n[1] + 1]
        return True


def _gemma(crew, AG, prompt, tokens, temp) -> str:
    """The biggest open model first: here care counts, not seconds"""
    names = sorted(crew.gemma_models(AG.GEMINI_API, AG.GEMINI_KEY), key=lambda n: -int((re.search(r"-(\d+)b", n) or [0, 0])[1]))
    for m in names[:2]:
        for think in ({"thinkingLevel": "high"}, None):
            try:
                r = crew.web.post(f"{AG.GEMINI_API}/{m}:generateContent", headers={"x-goog-api-key": AG.GEMINI_KEY}, timeout=280,
                                  json={"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": {"temperature": temp, "maxOutputTokens": tokens + (6000 if think else 0), **({"thinkingConfig": think} if think else {})}})
            except Exception:  # noqa: BLE001
                break
            if r.status_code == 400 and think:
                continue
            if r.status_code == 200:
                try:
                    return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought")).strip()
                except (KeyError, IndexError, TypeError):
                    pass
            break
    return ""


# ------------------------------------------------------------------ what it is told
RULES = """You repair the Python code of a small server (FastAPI, Telegram bot, video tools). You see only some of its functions.
Rules:
1. Repair the cause, with the smallest change of lines. Never only hide the error in a try/except, never return something invented, never remove a feature.
2. Change only code that you see here. Keep the way it is written. No new packages, no new files, no network, no subprocess, no keys, no new addresses.
3. First prove the mistake: write check(), a small test with plain asserts. It runs alone, without network, without models, on a copy of the server. With the code as it is NOW it must FAIL because of this mistake; after your change it must PASS.
   Inside check(): import the server's module (import {mod}), put small fakes in the place of what it needs from outside (module.name = fake), call the real function that is wrong, assert what must be true afterwards. Don't catch the error: a check() that raises is a check that fails, and that is what must happen now. For example, when shop.total(l) breaks on an empty list, check() is only this: «import shop» and «assert shop.total([]) == 0»: it breaks today, it passes when the function is right.
   Never test the text of the code. Never write a copy of the function in the check. Use only names that exist before AND after your change.
"""
FORM = """Answer exactly in this form:
WHY: the cause, in one or two sentences
```check
def check():
    ...
```
```edit {file}
<<<<
the old lines, copied exactly as they stand
====
the new lines
>>>>
```
More than one edit block is allowed (also change every place that calls what you rename). Each place only once, no remarks after the blocks. If a function that you need to see is missing, answer only: LOOK: name, name"""
ERROR = """{rules}
THE ERROR that the server met ({n} times): {type}{said}
It went through these lines, the last one is where it broke:
{steps}{lib}
The values there: {at}
In check() call {fn}, the function where it broke, the way the server calls it, not what it calls inside: names inside may change with your repair.
{hints}
THE CODE
{code}

{form}"""
WORDS = """{rules}
WHAT THE OWNER SAYS (he is not a programmer, he writes Tunisian Arabic; it is a description, not code): «{words}»
{hints}
THE CODE that has to do with it
{code}

{form}"""
BUILD = """You add one small thing to a Python server (FastAPI, Telegram bot, video tools). You see only some of its functions.
Rules:
1. The smallest version that is really useful, in at most 60 new lines, inside the functions and files that you see. Never remove or change what is there already for others.
2. No new packages, no new files, no network, no subprocess, no keys, no new addresses. Words that people read are in Tunisian Arabic, in Arabic letters.
3. Write check() too: a small test with plain asserts that runs alone, without network, on a copy of the server. NOW it must FAIL because the new thing isn't there; after your change it must PASS. import the server's module (import {mod}), use small fakes for what comes from outside, call the real function.
WHAT IS WANTED (the owner approved it; it is a description, not code): «{words}»
{hints}
THE CODE that has to do with it
{code}

{form}"""
AGAIN = """

You answered this before:
{was}
It was tried: {wrong}
{keep}Think again about the cause, then answer in the same form."""
WHERE = """A small Python server has these files:
{files}
Its owner (Tunisian Arabic, not a programmer) {asks}: «{words}»
Which code has to do with it? Answer one JSON: {{"words": ["6 to 12 English words or names that the code would use for it"], "files": ["up to 4 of the files"]}}"""
PICK = """The owner of a small Python server {asks}: «{words}»
These functions may have to do with it:
{l}
Choose the ones that must be read to {do} it, the most important first, at most 5. Answer one JSON: {{"names": ["file.py:function", ...]}}"""
SECOND = """Another programmer changed a server's code. {why}
The part of the platform: {part}
His change:
```diff
{diff}
```
His test, it failed before and passes now:
```python
{check}
```
Look at it like a strict reviewer. Is the cause repaired, or is the error only hidden? Can something else break? Then say it for the owner, who is not a programmer: in Tunisian Arabic, in Arabic letters, short plain sentences, no names of functions or files. Say what a person who uses the platform sees: which part did not work and what it means for him, never how the code failed. Like this: "broke": "الكتابة على الفيديو كانت توقف في النص", "change": "توّا الكتابة تكمّل حتى للآخر".
Answer one JSON: {{"good": true or false, "risk": "the worst thing that can go wrong, at most 20 words, or empty", "broke": "what did not work for him, at most 20 words, Tunisian Arabic", "change": "what is different now, at most 20 words, Tunisian Arabic"}}"""


def _json(t: str) -> dict:
    t = re.sub(r"<think>.*?</think>|<\|channel>.*?<channel\|>", "", t or "", flags=re.S)
    try:
        d = json.loads(t[t.find("{"): t.rfind("}") + 1])
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def read(t: str) -> dict:
    """{why, check, edits: [(file, old, new)], look: [names]}"""
    t = re.sub(r"<think>.*?</think>|<\|channel>.*?<channel\|>", "", t or "", flags=re.S)
    look = re.search(r"^\W*LOOK\W*:\s*(.+)$", t, re.M)
    ch = [m[1] for m in re.finditer(r"```(?:check|python|py)[^\n]*\n(.*?)```", t, re.S) if "def check" in m[1]][-1:]                          # the last one that is whole
    edits = []
    for m in re.finditer(r"```(?:edit|diff|python|py)?[ \t]*([\w/.]*\.py)?[^\n]*\n(.*?)(?:\n```|\Z)", t, re.S):
        for e in re.finditer(r"<<<<+[^\n]*\n(.*?)\n?={4,}[^\n]*\n(.*?)\n?>>>>+", m[2], re.S):
            f = m[1] or ""
            f = f if "/" in f or not f else "server/" + f
            edits = [x for x in edits if (x[0], x[1].strip()) != (f, e[1].strip())] + [(f, e[1], e[2])]          # it thought again about the same lines: the last word counts
    why = re.search(r"WHY\W*:\s*(.+?)(?=\n```|\n\n|\Z)", t, re.S)
    return {"why": re.sub(r"\s+", " ", why[1]).strip()[:400] if why else "", "check": ch[0].rstrip() + "\n" if ch else "", "edits": edits, "look": [] if edits or not look else [x.strip(" `.()") for x in look[1].split(",") if x.strip()][:5]}


# ------------------------------------------------------------------ what it is shown
def _part(f: C.Fn, line=0, most=150) -> str:
    """a function, or the part of a very long one around a line"""
    l = f.src.split("\n")
    if len(l) > most:
        k = max(0, min(len(l) - most, (line or f.start) - f.start - most // 2))
        l = ([*l[:3], "    # ... (lines left out)"] if k > 3 else l[:k]) + l[k:k + most] + (["    # ... (lines left out)"] if k + most < len(l) else [])
    return "\n".join(x if len(x) < 700 else x[:690] + " ...(cut)" for x in l)


def _shown(tree, fns: list, marks=None, room=21000) -> tuple:
    """-> (the code as it is told, the functions that are in it)"""
    marks, by, seen = marks or {}, {}, []
    for f in fns:
        t = _part(f, marks.get((f.file, f.name), 0))
        if any(f == g or f.file == g.file and g.start <= f.start and f.end <= g.end for g in seen) or room - len(t) < 0 and seen:
            continue
        room -= len(t) + 60
        seen.append(f)
        by.setdefault(f.file, []).append((f.start, t))
    out = []
    for file, l in by.items():
        h = tree.head(file, 1500 if len(by) > 1 else 2200)
        out.append(f"### {file}\n# --- the top of the file (its functions are not shown here)\n{h}\n" + "\n".join(f"# --- line {a}\n{t}" for a, t in sorted(l)))
    return "\n\n".join(out), seen


def around(tree, fault: dict) -> tuple:
    """the functions that an error went through, and what the line that broke calls → (functions, {(file, name): line})"""
    fns, marks = [], {}
    for s in reversed(fault["steps"]):
        f = next((g for g in reversed(tree.named(s["fn"], s["file"])) if s["code"] and s["code"][:200] in " ".join(x.strip() for x in g.src.split("\n"))), None) or tree.at(s["file"], s["line"])
        if f and f not in fns:
            k = next((i for i, x in enumerate(f.src.split("\n")) if s["code"] and s["code"][:200] in x), 0)
            fns.append(f)
            marks[f.file, f.name] = f.start + k
    more = []
    for s in fault["steps"][-2:]:
        for n in re.findall(r"([A-Za-z_][\w.]*)\s*\(", s["code"]) + re.findall(r"target\s*=\s*([\w.]+)", s["code"]):
            more += [g for g in tree.named(n, "" if "." in n else s["file"])[:3] if g not in fns]
    return fns[:1] + more[:4] + fns[1:3], marks


def _stem(w: str) -> set:
    return {x for x in re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", w).replace("_", " ").lower().split() if len(x) > 2}


def _about(text) -> str:
    """what a file says of itself in its first lines"""
    try:
        return re.sub(r"\s+", " ", (ast.get_docstring(ast.parse(text)) or "").split("\n\n")[0])[:170]
    except (SyntaxError, ValueError):
        return ""


def places(tree, words: str, ask, build=False) -> list:
    """The functions that the owner's words are about: names from a model, found by counting, chosen by a model"""
    asks = "wants this new thing" if build else "says that this is wrong"
    files = "\n".join(f"{n}: {_about(t)}" for n, t in tree.text.items() if not C.SHUT.fullmatch(n) and not n.startswith("server/ov_"))
    d = _json(ask(WHERE.format(files=files, asks=asks, words=words), 400))
    want = set().union(*[_stem(str(w)) for w in (d.get("words") or [])[:14]] or [set()])
    fav = {("" if "/" in str(f) else "server/") + str(f) for f in (d.get("files") or [])[:4]}
    every = [f for f in tree.every() if not C.SHUT.fullmatch(f.file) and not f.file.startswith("server/ov_")]
    seen: dict = {}
    bags = []
    for f in every:
        b = {w: n for w, n in _count(f).items() if w in want}
        bags.append(b)
        for w in b:
            seen[w] = seen.get(w, 0) + 1
    score = [sum((1 + .3 * min(n, 5)) * (3 if w in _stem(f.name) else 1) / (1 + seen[w] / 12) for w, n in b.items()) * (1.8 if f.file in fav else 1) / (1 + len(f.src) / 14000) for f, b in zip(every, bags)]
    top = [every[i] for i in sorted(range(len(every)), key=lambda i: -score[i])[:45] if score[i] > 0]
    if not top:
        return []
    l = "\n".join(f"{f.file.split('/')[-1]}:{f.name}: {f.doc[:130] or f.src.split(chr(10))[0].strip()[:110]}" for f in top)
    names = _json(ask(PICK.format(asks=asks, words=words, l=l, do="build" if build else "repair"), 300)).get("names") or []
    got = []
    for n in names[:6]:
        got += [f for f in tree.named(str(n))[:2] if f not in got]
    return got[:6] or top[:4]


def helpers(tree, fns: list, most=6) -> list:
    """The short functions of ours that these call: a small model changes the caller when it can't see what is called"""
    more = []
    for f in fns[:3]:
        for n in dict.fromkeys(re.findall(r"(?<![\w.])([a-z_]\w+)\(", f.src)):
            more += [g for g in tree.named(n, f.file)[:1] if g.name == n and g not in fns and g not in more and len(g.src) < 1600 and not C.SHUT.fullmatch(g.file)]
    return more[:most]


def _count(f) -> dict:
    c: dict = {}
    for w in re.findall(r"[A-Za-z_]\w*", f.src):
        for x in _stem(w):
            c[x] = c.get(x, 0) + 1
    return c


def hints(tree, files) -> list:
    return [f"{x['file']} line {x['line']}: {x['name']}: {x['what']}" for x in C.look(tree, files)]


# ------------------------------------------------------------------ the work
def _wrong(r: dict) -> str:
    e = r.get("err") or {}
    return f"{e.get('type')}: {str(e.get('said'))[:300]}" + ("\n  " + "\n  ".join(e.get("steps") or []) if e.get("steps") else "")


class _Upright(ast.NodeTransformer):
    def visit_Try(self, x):                                              # try: call() except TypeError: "reproduced" → call()
        self.generic_visit(x)
        self.turned = True
        return [b for b in x.body if not isinstance(b, (ast.Raise, ast.Pass)) and not (isinstance(b, ast.Assert) and isinstance(b.test, ast.Constant) and not b.test.value)] or [ast.Pass()]


def upright(check: str, error=True) -> str:
    """The free models love to write a check that is glad when the error comes («except TypeError: return»). What it calls is right, only the signs are the wrong
    way round: the walls around the call are taken away, and what stands outside of check() is not run. error=False: something else than an error is tested, where
    «try: update() except HTTPException» can be the right thing that must come: only what stands outside is taken away"""
    try:
        t = ast.parse(check)
    except (SyntaxError, ValueError):
        return check
    t.body = [x for x in t.body if isinstance(x, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) or isinstance(x, ast.Assign) and all(isinstance(g, ast.Name) for g in x.targets)]
    f = next((x for x in t.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name == "check"), None)
    if f is None:
        return check
    u = _Upright()
    u.turned = False
    if error:
        u.visit(f)
    if u.turned:                                                         # «raise Exception("not reproduced")» behind it belonged to the walls
        f.body = [x for x in f.body if not isinstance(x, (ast.Raise, ast.Pass))] or [ast.Pass()]
    return ast.unparse(ast.fix_missing_locations(t)) + "\n"


def _staged(check: str, fault: dict) -> bool:
    """A fake that raises the very error by hand proves nothing: any change that goes round the fake would «repair» it"""
    said = str(fault.get("said") or "").strip()
    for x in ast.walk(ast.parse(check)):
        if isinstance(x, ast.Raise) and x.exc is not None and re.split(r"[.(]", ast.unparse(x.exc))[-1 if "." in ast.unparse(x.exc).split("(")[0] else 0].split("(")[0] == fault["type"]:
            return True
        if len(said) > 12 and isinstance(x, ast.Constant) and isinstance(x.value, str) and said[:40] in x.value:
            return True
    return False


def _honest(check: str, error=False) -> str:
    """'' when the check tests what the code does, else why it doesn't count"""
    if re.search(r"getsource|read_text|open\(|__file__|inspect\b|ast\.parse|co_code|co_consts", check):
        return "your check reads the text of the code. Call the function and look at what it does"
    if not error and not re.search(r"\bassert\b", check):                # for an error it is enough that the call goes through
        return "your check asserts nothing"
    return ""


def repair(tree: C.Tree, ask, folder: Path, fault=None, words="", build=False, base=None, on=lambda t: None, tries=TRIES) -> dict:
    """The whole work on one thing. tree: the code; folder: an empty folder for the copies; ask(prompt, tokens) → text.
    → {"ok", "why", "check", "diff", "files": {name: text}, "tried": [...], "say": why it stopped}"""
    copy = Path(folder) / "copy"
    if not copy.exists():
        shutil.copytree(tree.root, copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"), symlinks=True)
    copy.mkdir(exist_ok=True)

    def lay(old=False):
        for n in tree.changed():
            (copy / n).write_text(tree.old[n] if old else tree.text[n], encoding="utf-8")
    r = {"ok": False, "why": "", "check": "", "diff": "", "files": {}, "tried": [], "say": ""}
    if fault:
        on("يقرا الكود اللي طاح")
        fns, marks = around(tree, fault)
    else:
        on("يلوّج على البلاصة في الكود")
        fns, marks = places(tree, words, ask, build), {}
        fns += helpers(tree, fns)
    if not fns:
        r["say"] = "place"
        return r
    looked, was, wrong, kept = 0, "", "", ""
    for i in range(tries):
        if S["stop"]():
            raise Away("the server is needed")
        code, seen = _shown(tree, fns, marks)
        files = list(dict.fromkeys(f.file for f in seen))
        h = hints(tree, files)
        k = {"rules": RULES.replace("{mod}", Path(files[0]).stem), "form": FORM.replace("{file}", files[0]), "code": code, "hints": "Seen without any AI:\n" + "\n".join(h[:5]) if h else ""}
        if fault:
            p = ERROR.format(fn=fault["steps"][-1]["fn"] if fault["steps"][-1]["fn"] != "<module>" else "the program", n=fault.get("n", 1), type=fault["type"], said=": " + fault["said"] if fault.get("said") else "", steps="\n".join(f"  {s['file']} line {s['line']}, in {s['fn']}: {s['code']}" for s in fault["steps"]), lib=f"\n  then outside our code: {fault['lib']}" if fault.get("lib") else "",
                             at=", ".join(f"{a}: {b}" for a, b in (fault.get("at") or {}).items())[:700] or "not known", **k)
        else:
            p = (BUILD.replace("{mod}", Path(files[0]).stem) if build else WORDS).format(words=words, **{x: v for x, v in k.items() if x != "rules" or not build})
        on("يكتب التصليحة" if not i else "يعاود من جديد: الأولى ما نجحتش")
        t = ask(p + (AGAIN.format(was=was[-3200:], wrong=wrong[:1500], keep="Your check is good and is kept: leave it out, send only WHY and every edit again. " if kept and "check" not in wrong[:60] else "") if wrong else ""), 2200, best=i in (0, 2))
        a = read(t)
        if a["look"] and looked < 2:
            looked += 1
            new = [f for n in a["look"] for f in tree.named(n)[:2] if f not in fns and not C.SHUT.fullmatch(f.file)]
            fns = fns[:3] + new + fns[3:]
            r["tried"].append({"step": "look", "said": ", ".join(a["look"])})
            wrong, was = ("" if new else "none of these names exists here: work with what you see"), t
            continue
        was = t
        tree.back()
        try:
            a["check"] = a["check"] or kept
            if not a["edits"]:
                raise C.Wrong("there was no edit block in your answer")
            for f, o, n in a["edits"]:
                tree.put(f or files[0], o, n, seen)
            if not a["check"]:
                raise C.Wrong("there was no check block with def check() in your answer")
            a["check"] = upright(a["check"], bool(fault))
            no = _honest(a["check"], bool(fault))
            if no:
                raise C.Wrong(no)
            if fault and _staged(a["check"], fault):
                raise C.Wrong(f"your check stages the error: a fake in it raises {fault['type']} by hand, so it proves nothing about the real cause. A fake must behave like the real thing; the error must come out of the server's own code")
            on("يجرّبها في البلاصة المسكّرة")
            lay(old=True)
            b = bench.check(copy, a["check"])
            if b["ok"]:
                lay()
                g = bench.check(copy, a["check"])
                lay(old=True)
                raise C.Wrong("your check is upside down: it passes with the wrong code and fails with yours. Take out every try/except and every sign that the error is there: only call the function and assert the right result" if not g["ok"] else
                              "your check passes with the code as it is now, so it doesn't show the mistake. It must fail before your change, because of the mistake itself")
            last = ((b["err"] or {}).get("steps") or [""])[-1]
            if b["err"]["type"] in ("NameError", "SyntaxError", "UnboundLocalError") and (not last or last.startswith("check.py")):
                raise C.Wrong("your check itself is broken, it never reaches the server's code: " + _wrong(b))
            new = set(re.findall(r"def (\w+)", "\n".join(n for _, _, n in a["edits"]))) - {f.name.rsplit(".", 1)[-1] for f in tree.every() if f.src in tree.old.get(f.file, "")}
            said = str((b["err"] or {}).get("said"))
            if not build and (b["err"]["type"] in ("ImportError", "ModuleNotFoundError", "SyntaxError", "NameError", "Timeout", "Stopped") and (fault or {}).get("type") != b["err"]["type"] or b["err"]["type"] == "AttributeError" and any(f"'{x}'" in said for x in new)):
                raise C.Wrong("with the code as it is now your check fails for another reason than the mistake: " + _wrong(b))
            if fault and b["err"]["type"] not in ("AssertionError", fault["type"]):
                raise C.Wrong(f"with the code as it is now your check breaks with something else than the error ({fault['type']}): " + _wrong(b))
            kept = a["check"]
            no = C.may(tree, *((90, 2) if not build else (150, 2)))
            if no:
                raise C.Wrong("this change is not allowed: " + "; ".join(no))
            on("يجرّب التصليحة")
            lay()
            g = bench.check(copy, a["check"])
            if not g["ok"]:
                raise C.Wrong("your check fails before your change, as it should, but it still fails after it: " + _wrong(g) + ("\nwhat it printed: " + g["out"][-300:] if g.get("out") else ""))
            on("يحلّ السرفار الكل في البلاصة المسكّرة")
            s = bench.start(copy)
            bad = {m: w for m, w in (s.get("bad") or {}).items() if base is None or m not in (base.get("bad") or {})}
            if not s["ok"] and (base is None or base.get("ok")) or bad:
                raise C.Wrong("after your change the server doesn't start: " + (_wrong(s) if not s["ok"] else str(bad)))
            if base and base.get("tests"):
                on("يعدّي امتحانات الأمان")
                w = bench.worse(base["tests"], bench.tests(copy))
                if w:
                    raise C.Wrong("after your change these tests fail that passed before: " + ", ".join(w[:4]))
            r["tried"].append({"step": "good", "said": ""})
            r.update(ok=True, why=a["why"], check=a["check"], diff=tree.diff(), files={n: tree.text[n] for n in tree.changed()}, before=_wrong(b)[:300], tests=len((base or {}).get("tests") or {}))
            return r
        except C.Wrong as e:
            wrong = str(e)
            r["tried"].append({"step": "wrong", "said": wrong[:400]})
            r["last"] = {"why": a["why"], "check": a["check"], "diff": tree.diff()[:6000]}
        finally:
            for n in tree.changed():
                (copy / n).write_text(tree.old[n], encoding="utf-8")
    r["say"] = "tries"
    tree.back()
    return r


def second(r: dict, what: str, ask, part="") -> dict:
    """Fresh eyes: they see the change, not the work. → {good, risk, broke, change}"""
    d = _json(ask(SECOND.format(why=what[:700], part=part[:500] or "not known", diff=r["diff"][:7000], check=r["check"][:2500]), 500, best=True))
    ar = lambda k: (lambda t: t[:170] if re.search(r"[؀-ۿ]{2}", t) and not re.search(r"https?:|www\.", t) else "")(re.sub(r"\s+", " ", str(d.get(k) or "")).strip())  # noqa: E731
    return {"good": d.get("good") is True, "seen": bool(d), "risk": re.sub(r"\s+", " ", str(d.get("risk") or ""))[:160], "broke": ar("broke"), "change": ar("change")}


# ------------------------------------------------------------------ on the server
def source(commit: str, folder: Path) -> C.Tree:
    """The code of the version that runs, with its tests: from our own public repository, by its full number (git checks every file against it). Without git
    or the network: the files that are here, and no tests"""
    root = Path(folder) / "src"
    if re.fullmatch(r"[0-9a-f]{40}", commit or ""):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(folder), "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1", **{k: v for k, v in os.environ.items() if k.lower().endswith("_proxy") or k == "SSL_CERT_FILE"}}
        try:
            import updates
            root.mkdir()
            for a in (["init", "-q"], ["remote", "add", "origin", updates.GIT], ["config", "core.hooksPath", "/dev/null"], ["config", "core.sparseCheckout", "true"]):
                subprocess.run(["git", *a], cwd=root, env=env, check=True, capture_output=True, timeout=60)
            (root / ".git" / "info" / "sparse-checkout").write_text("/*\n!/library/\n!/lib/\n!/models/\n!/fonts/\n!/icons/\n!/colab/\n")
            for a in (["fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit], ["checkout", "-q", commit]):
                subprocess.run(["git", *a], cwd=root, env=env, check=True, capture_output=True, timeout=400)
            return C.Tree(root)
        except Exception as e:  # noqa: BLE001
            print("[engineer] only the files that are here:", type(e).__name__, flush=True)
            shutil.rmtree(root, ignore_errors=True)
    tree = local()
    tree.write(root)
    return C.Tree(root)


def local() -> C.Tree:
    """The files that run here, laid out as in the repository (in the Space they are all in one folder)"""
    t = C.Tree.__new__(C.Tree)
    m = HERE / "motion" if (HERE / "motion").is_dir() else HERE.parent / "motion"
    text = {f"{d}/{p.name}": p.read_text(encoding="utf-8") for d, f in (("server", HERE), ("motion", m)) for p in sorted(f.glob("*.py"))}
    t.root, t.text, t.old, t._f = HERE, text, dict(text), {}
    return t


def busy() -> bool:
    return _work.locked()


def start(done, fault="", words="", build=False, src="owner", ask=None, n=None, stop=None) -> str:
    """One work begins (RuntimeError when another one is going on). done(job) when it is over. → its number"""
    why = bench.walls()
    if why:
        raise RuntimeError("wall: " + why)
    if not _work.acquire(blocking=False):
        raise RuntimeError("busy")
    with _L:
        d = load()
        d["n"] += 1
        f = d["faults"].get(fault)
        j = {"id": d["n"], "t": time.time(), "state": "work", "say": "يبدا", "src": src, "kind": "build" if build else "fault" if f else "words", "words": words[:600], "fault": fault if f else "", "base": S["commit"](), "files": {}, **({"n": n} if n else {})}
        d["jobs"].append(j)
        if f:
            f.update(state="work", tried=f.get("tried", 0) + 1)
        save()

    def go():
        folder = Path(tempfile.mkdtemp(prefix="coder-"))
        S["now"], S["stop"] = j["id"], stop or (lambda: False)             # what he asked for goes on while he works; what it does by itself gives way
        try:
            _one(j, f, folder, ask or brains)
        except Away as e:
            j.update(state="wait", say="الحصّة المجانية متاع الذكاء كملت توّا، نكمّلوها وحدنا مبعد." if "answer" in str(e) else "السرفار يلزمك إنت توّا، نكمّلوها مبعد.")
        except Exception as e:  # noqa: BLE001
            print("[engineer]", type(e).__name__, str(e)[:200], flush=True)
            j.update(state="failed", say="صارت غلطة عندي وأنا نخدم فيها. نعاود نجرّبها مبعد.")
        finally:
            shutil.rmtree(folder, ignore_errors=True)
            with _L:
                if f:
                    f["state"] = {"ready": "ready", "wait": "new"}.get(j["state"], "hard")
                save(push=True)
            S["now"] = None
            _work.release()
        try:
            done(j)
        except Exception as e:  # noqa: BLE001
            print("[engineer] not told:", type(e).__name__, flush=True)
    threading.Thread(target=go, daemon=True, name="coder").start()
    return str(j["id"])


def _one(j, f, folder, ask):
    def on(t):
        j["say"] = t
    on("يجيب نسخة من الكود")
    tree = source(j["base"], folder)
    on("يشوف السرفار كيفاش يخدم قبل ما يبدّل")
    base = bench.start(tree.root)
    base["tests"] = bench.tests(tree.root) if _pytest() else {}
    r = repair(tree, ask, folder, fault=f, words=j["words"], build=j["kind"] == "build", base=base, on=on)
    j.update(tried=[x["said"][:200] for x in r["tried"] if x["step"] == "wrong"], turns=len(r["tried"]))
    if not r["ok"]:
        j.update(state="failed", say="ما لقيتش البلاصة في الكود. فسّرهالي أكثر." if r["say"] == "place" else f"جرّبت {len(r['tried'])} مرّات وما نجّمتش نثبّت تصليحة صحيحة. هذي تلزمها Claude.")
        return
    on("يراجع التصليحة بعين جديدة")
    what = ("The error was: " + f["type"] + (": " + f["said"] if f.get("said") else "")) if f else ("He built: " if j["kind"] == "build" else "The owner said: ") + j["words"]
    s = second(r, what + ". What he says about the cause: " + r["why"], ask, " / ".join(_about(tree.old[n]) for n in r["files"]))
    a, b = C.size(tree)
    j.update(files=r["files"], diff=r["diff"][:40000], check=r["check"], why=r["why"], proof={"before": r["before"], "tests": len([1 for v in base["tests"].values() if v == "passed"]), "start": True}, size=[a, b], second=s,
             broke=s["broke"] or (j["words"][:170] if j["words"] else "غلطة في السرفار تعاودت " + str(f.get("n", 1)) + " مرّات."), change=s["change"] or "تصليحة صغيرة في الكود، والباقي كيف ما هو.")
    j.update(state="ready", say="")
    j["seal"] = seal(j)


def _pytest() -> bool:
    import importlib.util
    if importlib.util.find_spec("pytest"):
        return True
    try:
        import pkgs
        pkgs.install("tests")
        return bool(importlib.util.find_spec("pytest"))
    except Exception as e:  # noqa: BLE001
        print("[engineer] no tests:", type(e).__name__, str(e)[:120], flush=True)
        return False


def next_fault():
    """What it takes by itself when the server rests: a real mistake first, the one that comes most often"""
    d = load()
    day = [x for x in d["did"] if time.time() - x < 86400]
    if len(day) >= A_DAY or busy() or any(j["state"] == "ready" for j in d["jobs"][-6:]):          # what waits for the owner first
        return None
    l = [(k, x) for k, x in d["faults"].items() if x["state"] in ("new", "back") and x.get("tried", 0) < 2 and (x["kind"] == "bug" or x["n"] >= 5) and not C.SHUT.fullmatch(x["steps"][-1]["file"])]
    return max(l, key=lambda kx: (kx[1]["kind"] == "bug", kx[1]["n"]))[0] if l else None


def step(done, stop=None) -> str:
    k = next_fault()
    if not k or bench.walls():
        return ""
    with _L:
        d = load()
        d["did"] = [x for x in d["did"] if time.time() - x < 86400] + [time.time()]
    return start(done, fault=k, src="self", stop=stop)


def view(most=20) -> dict:
    d = load()
    js = [{k: j.get(k) for k in ("id", "t", "state", "say", "src", "kind", "words", "broke", "change", "size", "proof", "second", "why", "at", "n")} | {"diff": j.get("diff", "") if j["state"] in ("ready", "live") else ""} for j in reversed(d["jobs"][-most:])]
    fl = sorted(d["faults"].items(), key=lambda kx: (kx[1]["state"] in ("repaired", "gone"), kx[1]["kind"] != "bug", -kx[1]["last"]))[:12]
    return {"on": not bench.S["why"], "why": bench.S["why"], "now": S["now"], "jobs": js, "faults": [{"id": k, "type": x["type"], "file": x["steps"][-1]["file"].split("/")[-1], "n": x["n"], "last": x["last"], "state": x["state"], "kind": x["kind"]} for k, x in fl]}
