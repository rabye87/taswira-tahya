"""👷 8.2 The engineer: it repairs this server's own code, and writes what the contractors proposed and the owner approved.

  1. finds     an error that the server met (faults.py), a mistake that is seen without any AI (code_map.look), or the owner's words («the video comes twice»)
  2. reads     the functions around it, and nothing else: the free models take little at a time
  3. proves    it writes a small check() first: with the code as it is, it must fail. An error that can't be shown again isn't «repaired»
  4. repairs   the smallest change of lines; what is dangerous is refused by code_map.may(), whoever wrote it, without asking a model
  5. tries     everything in the cage of bench.py: the check passes now, the whole server starts, the attack tests are as good as before
  6. shows     a second look by the model at the change alone, then two plain sentences for the owner: what was broken, what changes
  7. waits     nothing goes out by itself: only the owner's word publishes it (ship.py), and his word takes it back
  8. learns    9.1 from those who are stronger: the past repairs of this server (school.json, written by Claude), the answers that proved right, and what a
               later version changed where it had failed itself. Three that fit are shown to it with each new work
  9. asks      the strongest free model writes; after two wrong answers another one gives advice (elders.py); what nobody could do goes to Claude through the
               owner (packet), and Claude's answer is tried in the same cage, under the same rules, and waits for the same word

 10. doubts     9.3 a second one writes a test from the same words without seeing the repair (testify), and the proofs of what was repaired once stay: no later change, and
               no later version, may bring a mistake back without being told (kept, guard, watch)
 11. keeps     9.9 keeper.py, without any AI: nothing disappears, the old function and the new one get the same hundreds of inputs and may only differ where it was broken, and
               every piece and every word of the change that the proof doesn't need goes back to what it was. The error is called up again without AI too, when that can be done
 12. remembers 9.9 its own wrong answers: the same one isn't tried twice, what was refused once is shown to it the next time, and the habits that made it fail most stand in its rules
 13. looks     9.3 how the app looks and feels is its work too: designer.py, with the eyes of eyes.py

school: past mistakes of this server with a proof that it never sees. It repairs them first alone, that is the number that is told; only then it reads how it was done.

What it can't do is said as it is. Everything that a model reads here is our code and the owner's words; an error's text comes as its shape only (faults.py)."""
import ast
import difflib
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
import elders
import faults
import keeper as P

HERE = Path(__file__).resolve().parent
_L, _work = threading.RLock(), threading.Lock()
_D = {"d": None}
S = {"now": None, "stop": lambda: False, "commit": lambda: "", "tell": None, "who": ""}
FRESH = {"n": 0, "faults": {}, "jobs": [], "did": [], "looked": "", "lessons": [], "school": {}, "rules": [], "slips": {}, "tries": {}}
TRIES, A_DAY = 4, 4


class Away(Exception):
    """Nobody answers now (why: "day" the share of the day is used up, "minute" or "busy" soon again; until: when), or the owner needs the server: nothing is learned from half of it."""

    def __init__(self, said, why="", until=0.0):
        super().__init__(said)
        self.why, self.until = why, until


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
            j = blame(d, f)
            if j and S["tell"]:
                j["state"] = "breaks"
                S["tell"]("broke", (j, x))
        save()


def bad_release(commit: str):
    """The number of its release that broke something, when this commit is that one: nobody is sent back into it; else 0"""
    return next((j["id"] for j in load()["jobs"] if j["state"] in ("breaks", "returned") and j.get("commit") == commit), 0)


def blame(d, f):
    """9.9 A new mistake, right after one of its own releases, in a function that this release changed: the release → its job, else None"""
    if f.get("kind") != "bug":
        return None
    way = {f"{s['file']}:{s['fn']}" for s in f["steps"]}
    old = d["faults"].get(faults.sign(f)) or {}
    return next((j for j in reversed(d["jobs"]) if j["state"] == "live" and j["kind"] != "design" and 0 < f["t"] - j.get("at", 0) < 86400 and old.get("first", f["t"]) >= j["at"] and way & set(j.get("touched") or [])), None)


# ------------------------------------------------------------------ who thinks
def brains(prompt: str, tokens=2200, temp=.2, best=False) -> str:
    """The free models, one after the other: the strongest first (elders.py), the full Gemini a few times a day (its share is small, others need it too), then Gemma,
    Google's open model with a big share of its own, and when that one can't answer, whoever is still awake. '' when the key isn't taken.
    9.9 «no answer» isn't «the share is used up»: each one says why and until when, it is waited for just so long, and what is told to the owner is that"""
    import crew
    import gem
    import lipsync_agent as AG
    try:
        t, S["who"] = elders.ask(prompt, tokens, temp, skip=[n for n in elders.names() if "hydrogen" not in n], deep=tokens > 1000)
        return t
    except elders.Nobody:
        S["who"] = ""
    if best and _share():
        try:
            return gem.ask([{"text": prompt}], tokens + 6000, temp=temp, wait=150, total=220, k=AG.GEMINI_KEY, read=lambda t: {"t": t})["t"]
        except gem.Refused:
            return ""
        except RuntimeError:
            pass
    end, others = time.time() + PATIENT, False
    while True:
        r = _gemma(crew, AG, prompt, tokens, temp)
        if r:
            S["who"] = "gemma"
            return r
        if not others and _share():
            others = True
            try:
                t, S["who"] = elders.ask(prompt, tokens, temp, deep=tokens > 1000)
                return t
            except elders.Nobody:
                S["who"] = ""
        why, until = _asleep(crew.gemma_models(AG.GEMINI_API, AG.GEMINI_KEY)[:3])
        if until > end:
            print("[engineer] nobody answers:", why, {n: x[1] for n, x in _G.items()}, flush=True)          # in the Space's log: which one said what
            raise Away("no answer", why, until)
        while time.time() < until:
            if S["stop"]():
                raise Away("the server is needed")
            time.sleep(min(5, max(.05, until - time.time())))


PATIENT = 840
_G: dict = {}                                                            # {model: (it rests until, why)}


def _asleep(names) -> tuple:
    """(why nobody answers, when the first one is awake again)"""
    l = [_G[n] for n in names if n in _G]
    return (l and min(l)[1] or "busy"), max(time.time() + 5, min(l)[0] if l else time.time() + 60)


def advice(prompt: str) -> tuple:
    """Another one than the one that wrote it → (its words, who) or ("", "")"""
    if not _share():
        return "", ""
    try:
        return elders.ask(prompt, 900, .3, skip=[S["who"]])
    except elders.Nobody:
        return "", ""


def second_test(prompt: str) -> str:
    """The witness: another model than the one that repaired; when only one is there, the same one with fresh eyes"""
    me = S["who"]
    try:
        for skip in ([me], []):
            try:
                t, S["wit"] = elders.ask(prompt, 1400, .2, skip=skip)
                return t
            except elders.Nobody:
                continue
        S["wit"] = "gemma"
        try:
            return brains(prompt, 1400)
        except Away:
            return ""
    finally:
        S["who"] = me


def _share() -> bool:
    with _L:
        d, day = load(), time.strftime("%Y-%m-%d", time.gmtime())
        n = d.get("full") if (d.get("full") or [""])[0] == day else [day, 0]
        if n[1] >= 6:
            return False
        d["full"] = [day, n[1] + 1]
        return True


def _gemma(crew, AG, prompt, tokens, temp) -> str:
    """The biggest open model first: here care counts, not seconds. Who says no is asked again when it said, not before (_G)"""
    import gem
    names = sorted(crew.gemma_models(AG.GEMINI_API, AG.GEMINI_KEY), key=lambda n: -int((re.search(r"-(\d+)b", n) or [0, 0])[1]))
    for m in names[:3]:
        if _G.get(m, (0,))[0] > time.time():
            continue
        no = (time.time() + 60, "busy")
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
                    t = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought")).strip()
                except (KeyError, IndexError, TypeError):
                    t = ""
                if t:
                    _G.pop(m, None)
                    return t
                if think:                                                 # it thought until its words were used up: once more without
                    continue
            elif r.status_code == 429:
                w = gem.room(getattr(r, "text", ""))
                no = (gem.midnight() + 120, "day") if w is None else (time.time() + w + 1, "minute")
                if w is not None:
                    crew.S["off"] = max(crew.S["off"], no[0])               # the lessons that ask the same one leave it in peace too
            elif r.status_code in (400, 403, 404):
                no = (time.time() + 86400, "gone")
            break
        _G[m] = no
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
{hints}{learnt}
THE CODE
{code}

{form}"""
SHOWN = """
THE SAME ERROR, CALLED UP AGAIN on a copy of the server with this check(). It must go through after your change, and every input that works today must give the same as before:
{check}Send only WHY and the edits."""
WORDS = """{rules}
WHAT THE OWNER SAYS (he is not a programmer, he writes Tunisian Arabic; it is a description, not code): «{words}»
{hints}{learnt}
THE CODE that has to do with it
{code}

{form}"""
BUILD = """You add one small thing to a Python server (FastAPI, Telegram bot, video tools). You see only some of its functions.
Rules:
1. The smallest version that is really useful, in at most 60 new lines, inside the functions and files that you see. Never remove or change what is there already for others.
2. No new packages, no new files, no network, no subprocess, no keys, no new addresses. Words that people read are in Tunisian Arabic, in Arabic letters.
3. Write check() too: a small test with plain asserts that runs alone, without network, on a copy of the server. NOW it must FAIL because the new thing isn't there; after your change it must PASS. import the server's module (import {mod}), use small fakes for what comes from outside, call the real function.
WHAT IS WANTED (the owner approved it; it is a description, not code): «{words}»
{hints}{learnt}
THE CODE that has to do with it
{code}

{form}"""
AGAIN = """

You answered this before:
{was}
It was tried: {wrong}
{advice}{keep}{same}Think again about the cause, then answer in the same form."""
REAL = """A programmer repaired a small Python server after its owner's words. There was no error message to go by, so his proof may show a situation that he made up. Find that out.
THE OWNER SAYS (Tunisian Arabic): «{words}»
THE CODE that it is about
{code}
{uses}
HIS CHANGE
{diff}
HIS PROOF
{check}

1. What does the owner do, and which real function and which real variable (in which file) hold that work at that moment? 2. Does the proof put exactly that real variable, of that same file, into that state, or another one that has only a similar name or another file's? A fake that stands for a real module or function under its own name counts as the real one. 3. So does the owner's trouble really end with this change?
Answer one JSON: {{"real_place": "file.py: name", "proof_place": "file.py: name", "ends": true or false, "why": "at most 30 words"}}"""
ADVISE = """A programmer tries to repair a mistake in a small Python server and doesn't get there. You are the stronger one that he asks. {what}
THE CODE
{code}

His last answer:
{was}
It was tried: {wrong}

Say in at most 8 short lines, in words, without writing the code: the true cause, what he misunderstood, where exactly to change what, and what his check() must call and look at. The check runs alone, without network, on a copy of the server."""
SAME = """You are a programmer who learns. You tried to repair a mistake in a Python server: {what}
{mine}
This is how a stronger programmer repaired it:
the cause: {wrong}
the repair: {right}
{code}

Which one habit would have led you to it, in this and in other mistakes? Answer with ONE plain English sentence of at most 30 words that begins with a verb. No names of files, no code."""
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


# ------------------------------------------------------------------ what it learned from the stronger ones (9.1)
_B = {"d": None}


def book() -> dict:
    """school.json: the past repairs of this server as lessons, and the past mistakes that it practises on"""
    if _B["d"] is None:
        try:
            _B["d"] = json.loads((HERE / "school.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _B["d"] = {"lessons": [], "exam": []}
    return _B["d"]


def lessons(fault=None, words="", files=(), code="", skip=(), most=3) -> list:
    """The past repairs that are nearest to this work, the nearest first; [] when none has anything to do with it"""
    want = _stem(" ".join([words, (fault or {}).get("said") or "", *[s["fn"] + " " + s["code"] for s in (fault or {}).get("steps", [])[-2:]]]))
    near = _stem(code[:9000])
    l = []
    for x in [*load()["lessons"], *book()["lessons"]]:
        if x["id"] in skip:
            continue
        w = _stem(x["words"])
        p = 2.5 * bool(fault and fault["type"] in x["err"]) + 1.2 * len(w & want) + .35 * min(6, len(w & near)) + 1.5 * bool(set(x["files"]) & set(files))
        if p >= 3:
            l.append((p, x))
    return [x for _, x in sorted(l, key=lambda px: -px[0])[:most]]


def told(l: list, alone=False) -> str:
    """as it stands in the question"""
    rules = [] if alone else habits() + load()["rules"][-6:]
    if not l and not rules:
        return ""
    return "\nPAST REPAIRS of this server by a stronger programmer. Learn the way of thinking from them; this mistake is another one, so copy nothing that doesn't fit:\n" * bool(l) + "\n".join(f"- It was wrong: {x['wrong'][:400]}\n  The right way: {x['right'][:500]}\n" + "\n".join("    " + c[:200] for c in x["code"].split("\n")[:12]) for x in l) \
        + ("\nWHAT YOU LEARNED from your own mistakes:\n" + "\n".join("- " + r for r in rules) if rules else "") + "\n"


def learn(who: str, err: list, files, wrong: str, right: str, code: str, words="") -> bool:
    """One more past repair to learn from. Only what was proved in the cage, or what a published version changed, comes here"""
    e = lambda t, n: re.sub(r"\s+", " ", str(t or "")).strip()[:n]  # noqa: E731
    x = {"id": "l" + hashlib.sha256((wrong + code).encode()).hexdigest()[:10], "from": who[:40], "err": [str(k)[:40] for k in err if k][:3], "files": sorted(files)[:3], "words": " ".join(sorted(_stem(words + " " + wrong + " " + right)))[:300],
         "wrong": e(wrong, 400), "right": e(right, 500), "code": "\n".join([l[:200] for l in code.split("\n") if re.match(r"[+-](?![+-]{2} )", l)][:14]), "t": time.time()}
    with _L:
        d = load()
        if not x["code"] or any(y["id"] == x["id"] for y in d["lessons"]):
            return False
        d["lessons"] = (d["lessons"] + [x])[-60:]
        save()
    return True


# 9.9 what it learns from its own wrong answers: the reason why an answer was refused, and the habit that would have saved it
SLIPS = (("same", r"the same answer again", "Never send again what was refused: change the idea, not the words."),
         ("copy", r"old lines were found|old lines are empty|there is no file", "Copy the old lines of an edit letter by letter from THE CODE, with their spaces, and take enough of them to be found only once."),
         ("form", r"no edit block|no check block|not Python any more|check itself is broken", "Close every bracket and every block, and keep the indentation of the lines around your change."),
         ("upside", r"upside down|passes with the code as it is now", "Write a check that only calls the function and asserts the right result: no try, no except, no sign that the error is there."),
         ("staged", r"stages the error", "Let the error come out of the server's own code; a fake only gives back what the real thing would give."),
         ("else", r"fails for another reason|breaks with something else", "Give your fakes everything that the function asks for before the line that breaks."),
         ("more", r"changes more than what was broken|breaks what worked", "Touch only the case that broke: every input that worked must give exactly the same as before."),
         ("gone", r"taken out|doesn't take the same things|now wants|any more: that case", "Take nothing away: no function, no name, no argument, no step that others use."),
         ("hide", r"throws the error away", "Don't catch the error, prevent it: ask before the line that breaks whether the value is there."),
         ("wall", r"not allowed", "Use only what the file already uses: no new import, address, file or program."),
         ("cause", r"still fails after it|independent test|something else than what the owner", "Follow the values from where they are made to the line that breaks before you change anything."))


def slip(wrong: str) -> str:
    """which habit made this answer wrong"""
    return next((k for k, w, _ in SLIPS if re.search(w, wrong)), "")


def slipped(k: str):
    if k:
        with _L:
            s = load()["slips"]
            s[k] = s.get(k, 0) + 1


def habits(most=3) -> list:
    """what would have saved it most often, the first one first"""
    s = load()["slips"]
    return [next(c for k, _, c in SLIPS if k == n) for n in sorted((k for k in s if s[k] > 1 and any(k == z[0] for z in SLIPS)), key=lambda k: -s[k])[:most]]


def _work_of(fault, words) -> str:
    return faults.sign(fault) if fault else hashlib.sha256(re.sub(r"\s+", " ", words).strip().encode()).hexdigest()[:16]


def refused(fault, words) -> list:
    """[{edit, said}]: what it tried for the same thing another day"""
    return [x for x in load()["tries"].get(_work_of(fault, words), {}).get("l", [])][-3:]


def remember(fault, words, l: list):
    """the wrong answers of a work that failed; they go when it is done"""
    with _L:
        d, k = load(), _work_of(fault, words)
        if not l:
            d["tries"].pop(k, None)
            return
        x = d["tries"].setdefault(k, {"l": []})
        x.update(t=time.time(), l=(x["l"] + [{"edit": e[:900], "said": s[:300]} for e, s in l])[-5:])
        for old in sorted(d["tries"], key=lambda z: d["tries"][z]["t"])[:-30]:
            d["tries"].pop(old)


def later(tree) -> int:
    """After a new version: where it had failed itself, and somebody changed just that place since, the change is a lesson"""
    n = 0
    for j in load()["jobs"]:
        if j["state"] != "failed" or not j.get("saw") or j.get("taught") or j["base"] == S["commit"]():
            continue
        for key, src in j["saw"].items():
            file, _, name = key.partition(":")
            f = next(iter(tree.named(name, file)), None) if file in tree.text else None
            if f is None or f.src == src:
                continue
            d = "".join(difflib.unified_diff(src.splitlines(True), f.src.splitlines(True), n=1))
            fl = load()["faults"].get(j.get("fault")) or {}
            n += learn("claude", [fl.get("type")], [file], (j.get("why") or fl.get("type") or j["words"])[:300], "A later version changed exactly this place, where your own tries had failed.", d, j["words"])
            j["taught"] = True
    if n:
        save()
    return n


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


def _arabic(t: str) -> set:
    """the Arabic words of a text, without the small things that hang on them (ال، و، ب، ف، ل) and with one way of writing"""
    t = re.sub(r"[\u064b-\u0652\u0640]", "", t)
    t = re.sub(r"[أإآ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    l = {re.sub(r"^[وفبل]?ال(?=\w{3})|^[وفبل](?=\w{4})", "", w) for w in re.findall(r"[\u0621-\u064a]{3,}", t)}
    return {w for w in l if len(w) > 2}


def spoken(tree, words: str, most=8) -> list:
    """9.9 what he reads on his screen stands in the code as he reads it: the functions that say his own rare words, the nearest first → [(points, function)]"""
    want, l, seen = _arabic(words), [], {}
    if not want:
        return []
    for f in tree.every():
        if C.SHUT.fullmatch(f.file) or f.file.startswith("server/ov_") or not re.search(r"[\u0621-\u064a]", f.src):
            continue
        has = _arabic(f.src) & want
        l.append((has, f))
        for w in has:
            seen[w] = seen.get(w, 0) + 1
    out = [(sum(1 / seen[w] for w in has) * min(3, len(has)) / (1 + len(f.src) / 9000), f) for has, f in l if has]
    return sorted(out, key=lambda x: -x[0])[:most]


def _calls(tree, f) -> list:
    """the functions of ours that this one asks, those of other files first"""
    also = dict((b, a) for a, b in re.findall(r"^\s*import (\w+) as (\w+)", tree.text[f.file], re.M))
    out = []
    for n in dict.fromkeys(re.findall(r"(?<![\w.])([A-Za-z_]\w*(?:\.[a-z_]\w*)?)\(", f.src)):
        m, _, x = n.rpartition(".")
        m = also.get(m, m)
        g = next((g for k in ("server", "motion") for g in tree.functions(f"{k}/{m}.py") if g.name == x), None) if m else next((g for g in tree.functions(f.file) if g.name == x), None)
        if g and g != f and g not in out and not C.SHUT.fullmatch(g.file):
            out.append(g)
    return sorted(out, key=lambda g: g.file == f.file)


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
    said = [f for _, f in spoken(tree, words)]
    next_ = said[:3]
    for _ in range(2):                                                    # and what these ask to do the work, two steps deep: he sees the last one only
        next_ = list(dict.fromkeys(g for f in next_ for g in _calls(tree, f)[:7] if g not in said))[:16]
        said += next_
    top = said + [f for f in [every[i] for i in sorted(range(len(every)), key=lambda i: -score[i])[:62 - len(said)] if score[i] > 0] if f not in said]
    if not top:
        return []
    l = "\n".join(f"{f.file.split('/')[-1]}:{f.name}: {f.doc[:130] or f.src.split(chr(10))[0].strip()[:110]}" for f in top)
    names = _json(ask(PICK.format(asks=asks, words=words, l=l, do="build" if build else "repair"), 300)).get("names") or []
    got = []
    for n in names[:6]:
        got += [f for f in tree.named(str(n))[:2] if f not in got]
    return got[:6] or top[:4]


def spots(tree, answer: str) -> list:
    """the functions that an answer changes"""
    l = []
    for f, old, _ in read(answer)["edits"]:
        a = next((x.strip() for x in old.split("\n") if x.strip()), "")
        for n, x in enumerate(tree.text.get(f, "").split("\n"), 1):
            g = tree.at(f, n) if a and x.strip() == a else None
            if g and g not in l:
                l.append(g)
    return l[:6] or tree.every()[:1]


def uses(tree, check: str, words_of: list) -> str:
    """Where the states that a proof sets are really set in the server: «"state"] = "wait"» in which file. A made up situation is seen by it"""
    vals = [v for v in dict.fromkeys(x.value for x in ast.walk(ast.parse(check)) if isinstance(x, ast.Constant) and isinstance(x.value, str)) if re.fullmatch(r"[a-z][a-z_]{2,20}", v)][:6]
    mods = {a.name for x in ast.walk(ast.parse(check)) if isinstance(x, ast.Import) for a in x.names}
    l = []
    for n, t in tree.old.items():
        if C.SHUT.fullmatch(n) or n.startswith("server/ov_"):
            continue
        for i, x in enumerate(t.split("\n"), 1):
            if any(re.search(rf"""["']{v}["']""", x) for v in vals) and re.search(r"state|status|=|update\(", x):
                l.append((Path(n).stem not in mods, n not in words_of, f"  {n} line {i}: {x.strip()[:150]}"))
    return "Where the words of his proof really stand in the server:\n" + "\n".join(x for _, _, x in sorted(l)[:22]) if l else ""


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
    return f"{e.get('type')}: {str(e.get('said'))[:300]}" + ("\n  " + "\n  ".join(e.get("steps") or []) if e.get("steps") else "") + ("\n  the values there: " + ", ".join(f"{k} = {v}" for k, v in e["at"].items()) if e.get("at") else "")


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
    if re.search(r"getsource|__file__|\binspect\.|ast\.parse|co_code|co_consts|linecache|\.py\b[\"']|(?:server|motion)/[\"']", check):
        return "your check reads the text of the code. Call the function and look at what it does"
    if not error and not re.search(r"\bassert\b", check):                # for an error it is enough that the call goes through
        return "your check asserts nothing"
    return ""


WITNESS = """You write one test for a small Python server (FastAPI, Telegram bot, video tools). Somebody else repairs the mistake; you don't see the repair, and he doesn't see your test.
{what}

THE CODE as it is now, with the mistake in it
{code}

Write check(): it runs alone, without network and without models, on a copy of the server. import the server's module, put small fakes in the place of what comes from outside (module.name = fake; a fake behaves like the real thing and never raises the error by hand), call the real function the way the server calls it, and assert what a person would see when it is right. Test what must happen, not how: names inside may change with the repair. NOW it has to fail because of the mistake, and it has to pass when the mistake is repaired in any good way. No try/except around the call.
Answer with one block only:
```check
def check():
    ...
```"""


def testify(copy: Path, lay, check: str, fault) -> tuple:
    """A test by somebody who didn't see the repair: (True, "") it agrees, (False, what it says) it doesn't, (None, "") it tests nothing. copy holds the repair; lay(old=True) puts the old code there"""
    check = upright(check, bool(fault))
    try:
        if not check or _honest(check, bool(fault)) or fault and _staged(check, fault):
            return None, ""
    except (SyntaxError, ValueError):
        return None, ""
    lay(old=True)
    try:
        b = bench.check(copy, check)
    finally:
        lay()
    e = b.get("err") or {}
    if b["ok"] or e.get("type") not in ("AssertionError", (fault or {}).get("type")) or ((e.get("steps") or [""])[-1].startswith("check.py") and e["type"] not in ("AssertionError",)):
        return None, ""                                                  # it passes today, or it is broken itself
    g = bench.check(copy, check)
    if g["ok"]:
        return True, ""
    return (False, _wrong(g)) if (g.get("err") or {}).get("type") in ("AssertionError", (fault or {}).get("type")) else (None, "")


def kept() -> list:
    """[(name, check)]: the proofs of what was repaired once. They stay: a later change may not bring the mistake back"""
    return [(x["id"], x["hidden"]) for x in book()["exam"]] + [(k["id"], k["check"]) for k in load().get("kept") or []]


def guard(copy: Path, lay, mods: set) -> str:
    """'' or which old repair would be broken by the change that lies in copy"""
    for name, check in kept():
        if not any(re.search(rf"\b(?:import|from)\s+{re.escape(m)}\b", check) for m in mods):
            continue
        g = bench.check(copy, check)
        if g["ok"]:
            continue
        lay(old=True)
        try:
            was = bench.check(copy, check)["ok"]
        finally:
            lay()
        if was:
            return _wrong(g)
    return ""


def keep_proof(j: dict):
    """What was repaired and runs now: its proof stays"""
    with _L:
        d = load()
        d["kept"] = [k for k in d.get("kept") or [] if k["id"] != f"r{j['id']}"][-39:] + [{"id": f"r{j['id']}", "check": j["check"], "t": time.time(), "words": (j.get("broke") or j["words"])[:120]}]
        save()


def watch(tree) -> list:
    """After every new version, whoever wrote it: do the old repairs still hold? → [what came back]"""
    d, now, back = load(), S["commit"](), []
    if d.get("guarded") == now or bench.walls():
        return []
    ok = {}
    for name, check in kept():
        ok[name] = bench.check(tree.root, check)["ok"]
        if not ok[name] and (d.get("holds") or {}).get(name):
            back.append(next((k["words"] for k in d.get("kept") or [] if k["id"] == name), "") or (lesson_of(name) or {}).get("wrong", name)[:120])
    with _L:
        d.update(guarded=now, holds=ok)
        save()
    return back


def repair(tree: C.Tree, ask, folder: Path, fault=None, words="", build=False, base=None, on=lambda t: None, tries=TRIES, advise=None, skip=(), room=None, alone=False, given="", witness=None) -> dict:
    """The whole work on one thing. tree: the code; folder: an empty folder for the copies; ask(prompt, tokens) → text.
    advise(prompt) → (text, who): somebody stronger, asked as soon as it is seen that the cause wasn't understood, else after two wrong answers. skip: lessons that are not shown; alone: its own rules neither. room: (lines, files) that may change
    → {"ok", "why", "check", "diff", "files": {name: text}, "tried": [...], "say": why it stopped}"""
    copy = Path(folder) / "copy"
    if not copy.exists():
        shutil.copytree(tree.root, copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"), symlinks=True)
    copy.mkdir(exist_ok=True)

    def lay(old=False):
        for n in tree.changed():
            (copy / n).write_text(tree.old[n] if old else tree.text[n], encoding="utf-8")
    r = {"ok": False, "why": "", "check": "", "diff": "", "files": {}, "tried": [], "say": "", "doubt": False, "witness": None}
    said_no = 0
    if given:
        on("يقرا جواب Claude")
        fns, marks = spots(tree, given), {}
    elif fault:
        on("يقرا الكود اللي طاح")
        fns, marks = around(tree, fault)
    else:
        on("يلوّج على البلاصة في الكود")
        fns, marks = places(tree, words, ask, build), {}
        fns += helpers(tree, fns)
    if not fns:
        r["say"] = "place"
        return r
    looked, was, wrong, kept, adv, shown, refuse, asked = 0, "", "", "", "", "", [], 0
    before, missed = [] if given or alone else refused(fault, words), 0
    if fault and not given:                                               # 9.9 the hardest part for a small model is done without one
        on("يعاود يطيّح الغلطة وحدو باش يفهمها")
        shown = P.show(copy, tree, fault) if fault["type"] != "AssertionError" else ""
        kept, r["shown"] = shown, bool(shown)
    r["saw"] = {} if given else {f"{f.file}:{f.name}": f.src for f in fns[:2] if len(f.src) < 9000}
    for i in range(tries):
        if S["stop"]():
            raise Away("the server is needed")
        code, seen = _shown(tree, fns, marks)
        files = list(dict.fromkeys(f.file for f in seen))
        h = hints(tree, files)
        k = {"rules": RULES.replace("{mod}", Path(files[0]).stem), "form": FORM.replace("{file}", files[0]), "code": code, "hints": "Seen without any AI:\n" + "\n".join(h[:5]) if h else ""}
        les = lessons(fault, words, files, code, skip)
        r["lessons"] = [x["id"] for x in les]
        k["learnt"] = told(les, alone)
        if fault:
            p = ERROR.format(fn=fault["steps"][-1]["fn"] if fault["steps"][-1]["fn"] != "<module>" else "the program", n=fault.get("n", 1), type=fault["type"], said=": " + fault["said"] if fault.get("said") else "", steps="\n".join(f"  {s['file']} line {s['line']}, in {s['fn']}: {s['code']}" for s in fault["steps"]), lib=f"\n  then outside our code: {fault['lib']}" if fault.get("lib") else "",
                             at=", ".join(f"{a}: {b}" for a, b in (fault.get("at") or {}).items())[:700] or "not known", **k)
        else:
            p = (BUILD.replace("{mod}", Path(files[0]).stem) if build else WORDS).format(words=words, **{x: v for x, v in k.items() if x != "rules" or not build})
        if shown:                                                         # nothing about how to write a proof: it has one
            i3, i4 = p.find("3. First prove the mistake"), p.find("THE ERROR that the server met")
            p = p[:i3] + "3. The check() that proves the mistake is written already, it stands at the end. Send none.\n\n" + p[i4:]
            p = re.sub(r"^In check\(\) call .*\n", "", p, count=1, flags=re.M).replace("```check\ndef check():\n    ...\n```\n", "", 1) + SHOWN.format(check=shown)
        if before:
            p += "\n\nYOU TRIED THIS ANOTHER DAY and it was refused, so don't send it again:\n" + "\n".join(f"- {x['edit'][:500]}\n  refused: {x['said']}" for x in before)
        if advise and wrong and asked < 2 and (i >= 2 or slip(wrong) in ("more", "cause", "gone", "hide", "same")):          # it copied badly: it can do that again alone. It didn't understand: it asks at once
            asked += 1
            on("حصل، يشاور اللي أقوى منّو")
            what = f"The error: {fault['type']}: {fault.get('said', '')}" if fault else f"What the owner says: «{words}»"
            adv, who = advise(ADVISE.format(what=what, code=code[:16000], was=was[-3000:], wrong=wrong[:1200]))
            if adv:
                r["asked"] = who
                r["tried"].append({"step": "advice", "said": who})
        on("يكتب التصليحة" if not i else "يعاود من جديد: الأولى ما نجحتش")
        t = ask(p + (AGAIN.format(was=was[-3200:], wrong=wrong[:1500], advice="A stronger programmer looked at it and says:\n" + adv[:1800] + "\n" if adv else "", keep="Your check is good and is kept: leave it out, send only WHY and every edit again. " if kept and "check" not in wrong[:60] else "", same="This was refused more than once: another idea is needed. " if slip(wrong) == "same" else "") if wrong else ""), 2200, best=i in (0, 2))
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
            a["check"] = shown or a["check"] or kept
            if not a["edits"]:
                raise C.Wrong("there was no edit block in your answer")
            key = re.sub(r"\s+", " ", " ".join(n for _, _, n in a["edits"])).strip()
            if any(key == x for x, _ in refuse) or any(key[:900] == x["edit"] for x in before):
                raise C.Wrong("you sent the same answer again that was refused already. It was refused because: " + (next((s for x, s in refuse if x == key), "") or next((x["said"] for x in before if x["edit"] == key[:900]), ""))[:600])
            for f, o, n in a["edits"]:
                tree.put(f or files[0], o, n, seen)
            if not a["check"]:
                raise C.Wrong("there was no check block with def check() in your answer")
            a["check"] = shown or upright(a["check"], bool(fault))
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
            fake = bool(fault and fault["type"] == b["err"]["type"] != "AssertionError" and re.match(r"check\.py:\d+ in (?!check:)", last))
            if fake and not fault.get("lib"):
                raise C.Wrong("your check stages the error: it comes out of a fake that you wrote, so it proves nothing. It must come out of the server's own code, as in the error above")
            kept = a["check"]
            no = C.may(tree, *(room or ((90, 2) if not build else (150, 2))))
            if no:
                at = [(m[1], int(m[2]), m[3].strip()) for x in no for m in [re.match(r"(\S+\.py) line (\d+): .*, here: (.+)$", x)] if m]
                for a_, b_, _ in at[:2]:                                       # what still uses the old thing is shown to it the next time
                    g, new = tree.at(a_, b_), tree.text
                    tree.back()
                    g = g and next((y for y in tree.named(g.name, a_) if y.start <= b_ + 12 and y.end >= b_ - 12), None)
                    tree.text = new
                    if g and not any(g.name == y.name and g.file == y.file for y in fns):
                        fns = fns[:1] + [g] + fns[1:]
                        marks[g.file, g.name] = b_
                raise C.Wrong("this change is not allowed: " + "; ".join(no) + ("\nYour other edits may be right, but these lines still use what you changed. Send all your edits again AND one more edit for each of them: " + " | ".join(z for _, _, z in at[:3]) if at else ""))
            on("يجرّب التصليحة")
            lay()
            g = bench.check(copy, a["check"])
            if not g["ok"]:
                raise C.Wrong("your check fails before your change, as it should, but it still fails after it: " + _wrong(g) + ("\nwhat it printed: " + g["out"][-300:] if g.get("out") else ""))
            on("يقارن القديم والجديد باش ما يتكسّر شي")
            no = P.gone(tree, bool(fault) and not given)
            if no:
                raise C.Wrong("your repair works, but it takes something away: " + "; ".join(no))

            def good():
                lay()
                for m in set(changed) - set(tree.changed()):                  # a file whose whole change was taken out again
                    (copy / m).write_text(tree.old[m], encoding="utf-8")
                return bool(tree.changed()) and bench.check(copy, a["check"])["ok"]
            changed = tree.changed()
            r["less"] = 0 if build or given or words and S["who"] not in ("", "gemma") else P.trim(tree, good) + P.restore(tree, good)
            good()
            if r["less"] and C.may(tree, *(room or (90, 2))):
                raise C.Wrong("this change is not allowed")
            r["twin"] = P.twin(copy, tree, a["check"], fault)
            no, same = P.verdict(r["twin"], bool(fault) and fault["type"] != "AssertionError" and not given)
            if no:
                raise C.Wrong(no)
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
            on("يتأكّد اللي التصليحات القدم مازالو يخدمو")
            old = guard(copy, lay, {Path(n).stem for n in tree.changed()})
            if old:
                raise C.Wrong("your change breaks something that was repaired before; its test passed until now and fails with your change: " + old)
            if witness and not given:                                       # 9.3 somebody else writes a test from the same words, without seeing the change
                on("مراقب ثاني يكتب امتحان وحدو")
                what = f"THE ERROR that the server met: {fault['type']}: {fault.get('said', '')}\nIt went through:\n" + "\n".join(f"  {x['file']} line {x['line']}, in {x['fn']}: {x['code']}" for x in fault["steps"]) if fault else ("WHAT IS WANTED, a new thing" if build else "WHAT THE OWNER SAYS is wrong") + f" (Tunisian Arabic): «{words}»"
                w = read(witness(WITNESS.format(what=what, code=code[:15000])) or "")["check"]
                r["witness"], no = testify(copy, lay, w, fault)
                if r["witness"] is False and S.get("wit") in (None, "", "gemma"):          # a small model imagines states that don't exist: its yes is a proof more, its no is none
                    r["witness"] = None
                r["tried"].append({"step": "witness", "said": {True: "agrees", False: "no: " + no[:300], None: "nothing"}[r["witness"]], "check": w[:3000]})
                if r["witness"] is False:
                    said_no += 1
                    if said_no < 2 and i < tries - 1:
                        raise C.Wrong("an independent test of the same mistake, written by somebody who didn't see your change, fails before it and still fails after it. Perhaps you repaired only what your own check shows. It says: " + no + "\nIts test:\n" + w[:1200])
                    r["doubt"] = True
            if (not fault or fake) and not given:                               # words, or an error inside a library that the check can only imitate
                on("يتأكّد اللي الامتحان متاعو على الحاجة الصحيحة")
                v = _json(ask(REAL.format(words=words or f"{fault['type']}: {fault.get('said', '')}, inside the library: {fault['lib']}. The proof can only imitate the library: is the imitation true to what the library really does, or made so that this change passes?", code=code[:15000], uses=uses(tree, a["check"], files), diff=tree.diff()[:5000], check=a["check"][:2500]), 500, best=True))
                r["doubt"] = r["doubt"] or (v.get("ends") is False or S["who"] in ("", "gemma")) and r["witness"] is not True          # a small model alone, from words or an imitation, is never sure
                if v.get("ends") is False and S["who"] not in ("", "gemma"):               # a small model refuses right ones too: its doubt is told to the owner, a strong one's sends it back
                    kept, r["doubt"] = "", False
                    raise C.Wrong(f"your check and your change are about something else than what the owner means: the real place is {str(v.get('real_place'))[:120]}, yours is {str(v.get('proof_place'))[:120]}. {str(v.get('why'))[:300]}. Write another check() that puts the real place into that state")
            r["doubt"] = r["doubt"] or not given and bool(fault) and not same and r["witness"] is not True          # nothing shows that it changed only what was broken
            r["tried"].append({"step": "good", "said": ""})
            if not alone:
                remember(fault, words, [])
            r.update(ok=True, why=a["why"], check=a["check"], diff=tree.diff(), files={n: tree.text[n] for n in tree.changed()}, before=_wrong(b)[:300], tests=len((base or {}).get("tests") or {}))
            return r
        except C.Wrong as e:
            wrong = str(e)
            r["tried"].append({"step": "wrong", "said": wrong[:400]})
            k = re.sub(r"\s+", " ", " ".join(n for _, _, n in a["edits"])).strip()
            if k and (re.search(r"changes more|breaks what worked|takes something away|not allowed|doesn't start|these tests fail|repaired before", wrong) or shown and "still fails after it" in wrong):          # the edit was wrong, not only its proof
                refuse.append((k, wrong))
            if not alone and not given:
                slipped(slip(wrong))
            missed += bool(shown) and "still fails after it" in wrong
            if missed == 2:                                               # perhaps what was called up isn't what he meets: from now on it writes its own proof
                shown = kept = ""
                refuse.clear()
            r["last"] = {"why": a["why"], "check": a["check"], "diff": tree.diff()[:6000]}
        finally:
            for n in tree.changed():
                (copy / n).write_text(tree.old[n], encoding="utf-8")
    r["say"] = "tries"
    tree.back()
    if refuse and not alone and not given:
        remember(fault, words, [(k[:900], s) for k, s in refuse])
    return r


def second(r: dict, what: str, ask, part="") -> dict:
    """Fresh eyes: they see the change, not the work. → {good, risk, broke, change}"""
    d = _json(ask(SECOND.format(why=what[:700], part=part[:500] or "not known", diff=r["diff"][:7000], check=r["check"][:2500]), 500, best=True))
    ar = lambda k: (lambda t: t[:170] if re.search(r"[؀-ۿ]{2}", t) and not re.search(r"https?:|www\.", t) else "")(re.sub(r"\s+", " ", str(d.get(k) or "")).strip())  # noqa: E731
    return {"good": d.get("good") is True, "seen": bool(d), "risk": re.sub(r"\s+", " ", str(d.get("risk") or ""))[:160], "broke": ar("broke"), "change": ar("change")}


# ------------------------------------------------------------------ on the server
def source(commit: str, folder: Path, app=False) -> C.Tree:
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
            (root / ".git" / "info" / "sparse-checkout").write_text("/*\n!/library/\n!/lib/\n!/models/\n!/colab/\n" + ("" if app else "!/fonts/\n!/icons/\n"))
            for a in (["fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit], ["checkout", "-q", commit]):
                subprocess.run(["git", *a], cwd=root, env=env, check=True, capture_output=True, timeout=400)
            return C.Tree(root)
        except Exception as e:  # noqa: BLE001
            print("[engineer] only the files that are here:", type(e).__name__, flush=True)
            shutil.rmtree(root, ignore_errors=True)
    if app:
        raise Away("the app's files didn't come")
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


def start(done, fault="", words="", build=False, src="owner", ask=None, n=None, stop=None, given="", of=None, design=False, again=None) -> str:
    """One work begins (RuntimeError when another one is going on). done(job) when it is over. → its number. given: the answer that Claude gave to packet(of);
    design: it is about how the app looks (designer.py): with words his wish, without words the whole round; again: a job that had to wait goes on, with the answers that it got before"""
    why = "" if design else bench.walls()
    if why:
        raise RuntimeError("wall: " + why)
    if not _work.acquire(blocking=False):
        raise RuntimeError("busy")
    with _L:
        d = load()
        if again:
            fault, design = again.get("fault", ""), again["kind"] == "design"
        f = d["faults"].get(fault)
        if not again:
            d["n"] += 1
        j = again or {"id": d["n"], "t": time.time(), "state": "work", "say": "يبدا", "src": src, "kind": "design" if design else "build" if build else "fault" if f else "words", "words": words[:600], "fault": fault if f else "", "base": S["commit"](), "files": {}, **({"n": n} if n else {}), **({"of": of} if of else {})}
        if again:
            if again["base"] != S["commit"]():                            # another version runs now: what was answered was about the old one
                forget(again["id"])
            again.update(state="work", say="يكمّل من البلاصة اللي وصلها", base=S["commit"]())
        else:
            d["jobs"].append(j)
        if f:
            f.update(state="work", tried=f.get("tried", 0) + 1)
        save()

    def go():
        folder = Path(tempfile.mkdtemp(prefix="coder-"))
        S["now"], S["stop"] = j["id"], stop or (lambda: False)             # what he asked for goes on while he works; what it does by itself gives way
        try:
            _design(j, folder, ask or brains, given) if design else _one(j, f, folder, ask or brains, given)
        except Away as e:
            rest(j, e)
        except Exception as e:  # noqa: BLE001
            print("[engineer]", type(e).__name__, str(e)[:200], flush=True)
            j.update(state="failed", say="صارت غلطة عندي وأنا نخدم فيها. نعاود نجرّبها مبعد.")
        finally:
            shutil.rmtree(folder, ignore_errors=True)
            with _L:
                if f:
                    f["state"] = {"ready": "ready", "wait": "wait"}.get(j["state"], "hard")
                if j["state"] != "wait":
                    forget(j["id"])
                save(push=True)
            S["now"] = None
            _work.release()
        try:
            done(j)
        except Exception as e:  # noqa: BLE001
            print("[engineer] not told:", type(e).__name__, flush=True)
    threading.Thread(target=go, daemon=True, name="coder").start()
    return str(j["id"])


# ------------------------------------------------------------------ a work that had to wait (9.9)
LONG = 5 * 86400


def rest(j, e: Away):
    """It goes on by itself (due), from where it was: when, and why it stopped, in his words"""
    import gem
    now = time.time()
    j.setdefault("since", now)
    j["paused"] = j.get("paused", 0) + ("answer" in str(e))
    if "answer" not in str(e):
        j.update(state="wait", next=now + 300, say="السرفار يلزمك إنت توّا. نكمّلها وحدي كي يرتاح.")
    elif now - j["since"] > LONG or j["paused"] > 40:
        j.update(state="failed", say="النماذج المجانية ما كفّاوش باش نكمّلها. شاور Claude.")
    elif e.why == "day":
        j.update(state="wait", next=e.until, say=f"حصّة الذكاء المجانية متاع اليوم كملت. نكمّلها وحدي بعد {gem.hour()}، من البلاصة اللي وصلتلها.")
    else:
        m = min(120, 15 * max(1, j["paused"]))
        j.update(state="wait", next=max(now + m * 60, e.until if e.why != "gone" else 0), say=f"النماذج المجانية ما جاوبوش توّا. نكمّلها وحدي بعد {'ربع ساعة' if m == 15 else 'نص ساعة' if m == 30 else str(m) + ' دقيقة'}، من البلاصة اللي وصلتلها.")


def due():
    """the work that waited long enough, his own first; None"""
    d = load()
    l = [j for j in d["jobs"] if j["state"] == "wait" and j.get("next", 0) <= time.time() and (j["kind"] != "fault" or (d["faults"].get(j.get("fault")) or {}).get("state") == "wait")]
    return min(l, key=lambda j: (j["src"] == "self", j["t"])) if l else None


_M = threading.RLock()


def _mem(new=None) -> dict:
    p = _file().with_name("coder-mem.json")
    with _M:
        if new is not None:
            p.parent.mkdir(parents=True, exist_ok=True)
            q = p.with_name("coder-mem.new")
            q.write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
            q.replace(p)
            return new
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}


def forget(i):
    with _M:
        m = _mem()
        if m.pop(str(i), None) is not None:
            _mem(m)


def recall(j, ask, one=True):
    """What was answered before the work had to wait isn't asked again: the same question at the same place of the same work → the same answer.
    ask gives a text (who said it stands in S["who"]); one=False: it gives (text, who) itself"""
    n = [0]

    def asked(p, *a, **k):
        n[0] += 1
        key = f"{'q' if one else 'a'}{n[0]}:" + hashlib.sha256((p[:80] + p[-80:] + str(a[:1])).encode()).hexdigest()[:12]
        got = _mem().get(str(j["id"]), {}).get(key)
        if got:
            S["who"] = got[1] if one else S["who"]
            return got[0] if one else tuple(got)
        r = ask(p, *a, **k)
        if r and (one or r[0]):
            with _M:
                m = _mem()
                m.setdefault(str(j["id"]), {})[key] = [r, S["who"]] if one else list(r)
                for old in list(m)[:-6]:
                    m.pop(old)
                _mem(m)
        return r
    return asked


# what a small change of our own files can't be: a new model, a new program, a graphics card. Said at once, and nobody's share is spent on it
BIG = re.compile(r"super.?resolution|diffusion|\bGAN\b|\bDiT\b|transformer|\bLoRA\b|fine.?tun|checkpoint|\bweights\b|\bmodels?\b|موديل|نموذج جديد|open.?source|مفتوح(?:ة)? المصدر|github|hugging.?face|\bpip\b|\blibrary\b|مكتبة|\bcuda\b|\bgpu\b", re.I)


def too_big(words: str) -> bool:
    return bool(BIG.search(words))


def _one(j, f, folder, ask, given=""):
    if given:
        g = given
        ask = lambda p, *a, **k: g  # noqa: E731

    def on(t):
        j["say"] = t
    on("يجيب نسخة من الكود")
    tree = source(j["base"], folder)
    on("يشوف السرفار كيفاش يخدم قبل ما يبدّل")
    base = bench.start(tree.root)
    base["tests"] = bench.tests(tree.root) if _pytest() else {}
    S["who"], mine = "", ask is brains
    if mine:
        ask = recall(j, brains)
    r = repair(tree, ask, folder, fault=f, words=j["words"], build=j["kind"] == "build", base=base, on=on, **({"tries": 1, "room": (260, 3), "given": given} if given else {"advise": recall(j, advice, False) if mine else None, "witness": second_test if mine else S.get("witness")}))
    j.update(tried=[x["said"][:200] for x in r["tried"] if x["step"] == "wrong"], turns=len(r["tried"]), who="claude" if given else S["who"], asked=r.get("asked", ""), lessons=r.get("lessons", []))
    if not r["ok"] and given:
        j.update(state="failed", why=(r.get("last") or {}).get("why", ""), saw=(one(j.get("of")) or {}).get("saw", {}), wrong=(r["tried"] or [{"said": ""}])[-1]["said"], say="جواب Claude ما عدّاش الامتحان. انسخ السؤال من جديد، فيه توّا علاش ما خدمش.")
        return
    if not r["ok"]:
        j.update(why=(r.get("last") or {}).get("why", ""), saw=r.get("saw", {}), wrong=(r["tried"] or [{"said": ""}])[-1]["said"])
        j.update(state="failed", say="ما لقيتش البلاصة في الكود. فسّرهالي أكثر." if r["say"] == "place" else f"جرّبت {len(r['tried'])} مرّات وما نجّمتش نثبّت تصليحة صحيحة. نشاورو Claude.")
        return
    on("يراجع التصليحة بعين جديدة")
    what = ("The error was: " + f["type"] + (": " + f["said"] if f.get("said") else "")) if f else ("He built: " if j["kind"] == "build" else "The owner said: ") + j["words"]
    try:
        s = second(r, what + ". What he says about the cause: " + r["why"], brains if given else ask, " / ".join(_about(tree.old[n]) for n in r["files"]))
    except Away:
        if not given:
            raise
        s = {"good": False, "seen": False, "risk": "", "broke": "", "change": ""}
    a, b = C.size(tree)
    was = {(n, x.name): x.src for n in r["files"] for x in C._Old(tree).functions(n)}
    s_ = (r.get("twin") or {}).get("sums") or {}
    j.update(touched=[f"{n}:{x.name.rsplit('.', 1)[-1]}" for n in r["files"] for x in tree.functions(n) if was.get((n, x.name)) != x.src][:12], doubt=r["doubt"], saw=r["saw"] if r["doubt"] else {}, files=r["files"], diff=r["diff"][:40000], check=r["check"], why=r["why"], proof={"before": r["before"], "tests": len([1 for v in base["tests"].values() if v == "passed"]), "start": True, "witness": r["witness"], "kept": len(kept()), "same": s_.get("same", 0), "other": s_.get("other", 0), "less": r.get("less", 0)}, size=[a, b], second=s,
             broke=s["broke"] or (j["words"][:170] if j["words"] else "غلطة في السرفار تعاودت " + str(f.get("n", 1)) + " مرّات."), change=s["change"] or "تصليحة صغيرة في الكود، والباقي كيف ما هو.")
    j.update(state="ready", say="")
    j["seal"] = seal(j)


# ------------------------------------------------------------------ how the app looks (9.3): designer.py does it, here it is one work like the others
COUNT = {"contrast": ("كتابة ما تتقراش مليح", "كتايب ما يتقراوش مليح"), "finger": ("زرّ أصغر من الصبع", "أزرار أصغر من الصبع"), "small": ("كتابة صغيرة برشا", "كتايب صغار برشا"), "zoom": ("خانة تخلّي الآيفون يكبّر الصفحة", "خانات يخلّيو الآيفون يكبّر الصفحة"),
         "wide": ("حاجة خارجة من الصفحة", "حاجات خارجين من الصفحة"), "cut": ("كتابة مقصوصة", "كتايب مقصوصين"), "over": ("زرّ مغطّي عليه حاجة", "أزرار مغطّي عليهم حاجة"), "name": ("زرّ بلا اسم", "أزرار بلا اسم")}


def many(l: list) -> str:
    """[{kind, n}] in his words: «11 زرّ أصغر من الصبع، 5 كتايب صغار»"""
    c: dict = {}
    for x in l:
        c[x["kind"]] = c.get(x["kind"], 0) + x.get("n", 1)
    return "، ".join(COUNT[k][0] if n == 1 else f"{n} {COUNT[k][1] if n < 11 else COUNT[k][0]}" for k, n in sorted(c.items(), key=lambda kn: -kn[1]))


def _ar(t) -> str:
    """a sentence of a model for the owner: his language, no address, else nothing"""
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t[:170] if re.search(r"[؀-ۿ]{2}", t) and not re.search(r"https?:|www\.|@", t) else ""


def eyes_see(prompt: str, shots) -> str:
    """A model that can look at pictures; '' when none has time now: then it is said that nobody looked"""
    if not _share():
        return ""
    try:
        return elders.ask(prompt, 900, .2, shots=shots)[0]
    except elders.Nobody:
        return ""


def _design(j, folder, ask, given=""):
    import designer as D
    import eyes
    import updates

    def on(t):
        j["say"] = t
    on("يجيب التطبيق كيف ما هو توّا")
    j["base"] = S["app"]() if S.get("app") else updates.latest()
    root = source(j["base"], folder, app=True).root
    see, style, S["who"] = eyes_see if ask is brains else S.get("see"), D.Style(root), ""
    on("يحلّ شاشات التطبيق ويقيسهم")
    try:
        l = [eyes.Eye(root)]
        try:
            l.append(eyes.Eye(root))                                      # two look twice as fast, one is enough
        except Exception:  # noqa: BLE001
            pass
    except (eyes.surf.Lost, eyes.surf.No) as e:
        print("[engineer] no eyes:", str(e)[:160], flush=True)
        j.update(state="failed", say="المتصفّح متاعي ما تحلّش في السرفار هذا، وبلاش بيه ما نشوفش الصفحات.")
        return
    try:
        before, thin = D.look(l, style, pictures=True), D.look(l, style, width=eyes.NARROW)
        with _L:
            load()["look"] = {"t": time.time(), "screens": len(before["screens"]), "n": len(before["all"]), "base": j["base"]}
        if j["words"]:
            if given:
                ask, see = (lambda p, *a, **k: given), None
            r = D.wish(l, style, j["words"], ask, see, before, thin, on, S["stop"], tries=2 if given else 4, texts=D.app_texts(root), anywhere=bool(given))
            j.update(tried=[x[:200] for x in r["tried"]], turns=len(r["tried"]) + 1, who="claude" if given else S["who"], why=r["why"])
            if not r["ok"]:
                if S["stop"]():
                    raise Away("the server is needed")
                j.update(state="failed", wrong=(r["tried"] or [""])[-1], say="جواب Claude ما عدّاش القياس. انسخ السؤال من جديد." if given else "جرّبت وما وصلتش لحاجة أحسن من اللي موجودة. نشاورو Claude.", screen=r["screens"][0])
                return
            after, did, left, seen = r["after"], [], [], r["seen"]
        else:
            on("يصلّح اللي موش مريح، وحدة وحدة")
            g = D.groom(l, style, before, lambda t: on(f"يصلّح: {t}"), S["stop"])
            if S["stop"]():
                raise Away("the server is needed")
            did, left, seen = g["did"], g["left"], None
            if see:
                on("يشوف الصفحات بعين designer")
                with _L:
                    load()["ideas"] = [{**x, "id": f"{j['id']}-{i}"} for i, x in enumerate(D.critic(before, see))]
            if not did:
                j.update(state="done", say=f"قست {D.count(len(before['screens']), 'شاشة', 'شاشات')}، وما لقيت شي يتصلّح بالقياس." + (f" لقيت {many(left)}، وهذي تلزمها Claude." if left else ""))
                return
            on("يقيس الشاشات الكل من جديد")
            no, after = D.prove(l, style, before, thin)
            if no:
                j.update(state="failed", wrong=no, say="صلّحت، أما القياس لقى حاجة أخرى تخسر. ما نقترحهاش.")
                return
            if see:
                on("يشوف التصويرة قبل وبعد")
                n = max(before["screens"], key=lambda n: D.differ(before["screens"][n]["shot"], after["screens"][n]["shot"]) if n in after["screens"] else 0)
                v = _json(see(D.JUDGE.format(words="كبّر الأزرار الصغار ووضّح الكتابة", what="small buttons and small or faint letters are made comfortable; nothing else changes"), [before["screens"][n]["shot"], after["screens"][n]["shot"]]))
                seen = v.get("better") is True if v else None
        pic = D.picture(l, before, after, {x[0]: x[3] for x in eyes.SCREENS})
    finally:
        for e in l:
            e.close()
    if pic:
        p = _file().with_name(f"design-{j['id']}.jpg")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(pic)
        for old in sorted(p.parent.glob("design-*.jpg"), key=lambda q: q.stat().st_mtime)[:-8]:
            old.unlink()
    files = style.changed()
    sw = (root / "sw.js").read_text(encoding="utf-8")
    files["sw.js"] = D.newer(sw)
    diff = "".join("".join(difflib.unified_diff(D.lines(style.old[n], n), D.lines(t, n), "a/" + n, "b/" + n, n=0)) for n, t in files.items() if n != "sw.js")
    a, b = sum(x.startswith("+") and not x.startswith("+++") for x in diff.split("\n")), sum(x.startswith("-") and not x.startswith("---") for x in diff.split("\n"))
    j.update(files=files, did=style.did, diff=diff[:40000], check="", size=[a, b], doubt=False, second={"seen": seen is not None, "good": bool(seen), "risk": ""}, pic=bool(pic), was={n: hashlib.sha256(((style.old.get(n) or sw)).encode()).hexdigest() for n in files},
             proof={"screens": len(before["screens"]), "found": len(before["all"]), "left": len(after["all"])},
             broke=j["words"][:170] if j["words"] else f"لقى {many(did)}.", change=D.told(style.did, did, {x[0]: x[3] for x in eyes.SCREENS}) if not j["words"] else _ar(j["why"]) or "تبدّل الشكل كيف ما طلبت، والباقي كيف ما هو. شوف التصويرة.")
    j.update(state="ready", say="")
    j["seal"] = seal(j)


# ------------------------------------------------------------------ Claude, through the owner (9.1): a question that he copies, an answer that he brings back
PACKET = """The free engineer of my platform (a small Python server, https://github.com/{repo}, version {base}) could not {do} this by itself. Please do it.

{what}
{tried}
THE CODE that it looked at (there is more in the repository, at that version)
{code}

RULES, the engineer refuses anything else:
- the smallest change that repairs the cause; at most 3 files and 260 lines, only server/*.py and motion/*.py that exist. These are closed: app, guard, sessions, updates, pin, weights, pkgs, cage, surf, brush, and the engineer's own files.
- no new package, address, program that is started, key or environment name, no route without its check of the owner.
- check() proves it: it runs alone on a copy of the server, without network and models, imports the server's module, puts small fakes in the place of what comes from outside and calls the real function. It must FAIL with the code as it is, because of this mistake, and PASS afterwards. It never raises the error by hand and never reads the text of the code.

ANSWER WITH ONE SINGLE CODE BLOCK, exactly in this form, so that I can copy it as it is:
ANSWER {id}
WHY: the cause, in one or two sentences
=== CHECK
def check():
    ...
=== EDIT server/name.py
<<<<
the old lines, copied exactly
====
the new lines
>>>>
=== END
(more than one <<<< ==== >>>> and more than one === EDIT are allowed)"""


LOOKS = """The free designer of my app (a phone app in Tunisian Arabic, https://github.com/{repo}, version {base}) could not do this by itself. Please do it.

WHAT I WANT (in Tunisian Arabic): {words}
The screen it is about: {screen}. The style is in styles.css, studio.css and chat.css; the pages are index.html and studio.html.
{tried}
RULES, the designer refuses anything else:
- only properties of rules of the style, at most 8 rules; take the app's own colours as var(--name). No display, position, url, new font or new file; nothing is hidden.
- it opens 12 screens at 390 and 360 px: words stay readable (4.5), things to press at least 40 px, letters at least 12 px, nothing cut, covered or out of the page.
- other words on the screen go in "texts": the old words exactly as they stand in the file, and the new ones.

ANSWER WITH ONE SINGLE CODE BLOCK, exactly in this form, so that I can copy it as it is:
ANSWER {id}
{{"why": "one sentence", "changes": [{{"file": "styles.css", "selector": ".x", "set": {{"padding": "12px"}}}}], "texts": []}}
=== END"""


def packet(i) -> str:
    """The question for Claude about a work that failed; '' when there is none"""
    import updates
    j = one(i)
    if not j or j["state"] != "failed" and not (j["state"] == "ready" and j.get("doubt")):
        return ""
    if j["kind"] == "design":
        tried = "\n".join(f"  {n + 1}. {t}" for n, t in enumerate((j.get("tried") or [])[-3:]))
        return LOOKS.format(repo=updates.REPO, base=j["base"][:12] or "main", words=j["words"] or "the look of the app is made comfortable", screen=j.get("screen") or "home", tried="What it tried, and why it was refused:\n" + tried + "\n" if tried else "", id=j["id"])
    f = load()["faults"].get(j.get("fault"))
    if f:
        what = f"THE ERROR, met {f['n']} times: {f['type']}" + (": " + f["said"] if f.get("said") else "") + "\nIt went through:\n" + "\n".join(f"  {s['file']} line {s['line']}, in {s['fn']}: {s['code']}" for s in f["steps"]) + (f"\n  then outside our code: {f['lib']}" if f.get("lib") else "") + f"\nThe values there: {json.dumps(f.get('at') or {}, ensure_ascii=False)[:600]}"
    else:
        what = ("WHAT IS WANTED" if j["kind"] == "build" else "WHAT I SEE") + f" (in Tunisian Arabic): {j['words']}"
    code = "\n\n".join(f"### {k}\n{v}" for k, v in (j.get("saw") or {}).items()) or "(it didn't find the place)"
    tried = "\n".join(f"  {n + 1}. {t}" for n, t in enumerate((j.get("tried") or [])[-3:]))
    return PACKET.format(repo=updates.REPO, base=j["base"][:12] or "main", do="build" if j["kind"] == "build" else "repair", what=what, tried="What it tried, and why it was refused:\n" + tried + "\n" if tried else "", code=code[:14000], id=j["id"])


def unpack(t: str) -> tuple:
    """Claude's answer as it was pasted → (its number or '', the same in the form that read() knows); ValueError when it isn't one"""
    t = (t or "").replace("\r\n", "\n").replace("\u00a0", " ")
    n = re.search(r"^\W*ANSWER\s+(\d{1,5})", t, re.M)
    if '"changes"' in t and isinstance(_json(t).get("changes"), list):       # about the look (9.3)
        return n[1] if n else "", json.dumps(_json(t), ensure_ascii=False)
    c = re.search(r"^=== ?CHECK[^\n]*\n(.*?)(?=^=== ?(?:EDIT|END)|\Z)", t, re.S | re.M)
    e = re.findall(r"^=== ?EDIT[ \t]+([\w/.-]+\.py)[^\n]*\n(.*?)(?=^=== ?(?:EDIT|END|CHECK)|\Z)", t, re.S | re.M)
    if not c or not e:
        if re.search(r"```check", t) and re.search(r"```edit", t):              # it answered in the engineer's own form
            return n[1] if n else "", t
        raise ValueError("not an answer")
    w = re.search(r"^WHY\W*:\s*(.+?)(?=^===)", t, re.S | re.M)
    bare = lambda x: re.sub(r"^```[^\n]*\n|\n```[ \t]*$", "", x.strip("\n"))  # noqa: E731
    return n[1] if n else "", f"WHY: {re.sub(chr(10), ' ', w[1]).strip() if w else ''}\n\n```check\n{bare(c[1])}\n```\n" + "\n".join(f"```edit {f}\n{bare(b)}\n```" for f, b in e)


# ------------------------------------------------------------------ the school (9.1)
def lesson_of(i):
    return next((x for x in book()["lessons"] if x["id"] == i), None)


def school() -> dict:
    """{all, sat, right, next, items}: how many past mistakes it repaired alone, before it was shown how"""
    d, l = load()["school"], [x["id"] for x in book()["exam"]]
    sat = [i for i in l if i in d]
    return {"all": len(l), "sat": len(sat), "right": sum(bool(d[i]["right"]) for i in sat), "wrong": sum(bool(d[i]["claims"] and not d[i]["right"]) for i in sat), "next": next((i for i in l if i not in d), "")}


def study(done, stop=None, ask=None, most=1) -> bool:
    """The next past mistakes: alone first (that is the mark), then it reads the real repair and keeps one habit. RuntimeError like start()"""
    why = bench.walls()
    if why:
        raise RuntimeError("wall: " + why)
    if not school()["next"]:
        return False
    if not _work.acquire(blocking=False):
        raise RuntimeError("busy")

    def go():
        S["now"], S["stop"], sat = "school", stop or (lambda: False), 0
        try:
            while sat < most and school()["next"]:
                x = next(x for x in book()["exam"] if x["id"] == school()["next"])
                folder = Path(tempfile.mkdtemp(prefix="coder-"))
                try:
                    m = _sit(x, folder, ask or brains)
                finally:
                    shutil.rmtree(folder, ignore_errors=True)
                with _L:
                    load()["school"][x["id"]] = m
                    if m.get("rule"):
                        load()["rules"] = (load()["rules"] + [m["rule"]])[-12:]
                    save(push=True)
                sat += 1
        except Away:
            pass
        except Exception as e:  # noqa: BLE001
            print("[engineer] school:", type(e).__name__, str(e)[:160], flush=True)
        finally:
            S["now"] = None
            _work.release()
        try:
            done(sat)
        except Exception as e:  # noqa: BLE001
            print("[engineer] not told:", type(e).__name__, flush=True)
    threading.Thread(target=go, daemon=True, name="coder").start()
    return True


def _sit(x: dict, folder: Path, ask) -> dict:
    tree, t = source(x["base"], folder), time.time()
    if not (tree.root / ".git").exists() and ask is brains:
        raise Away("the old version didn't come")
    base = bench.start(tree.root)
    S["who"] = ""
    r = repair(tree, ask, folder, fault=x["fault"], words=x["words"], base=base, skip=[x["id"]], alone=True, advise=advice if ask is brains else None, witness=second_test if ask is brains else S.get("witness"))
    right = False
    if r["ok"]:
        for n, s in r["files"].items():
            (folder / "copy" / n).write_text(s, encoding="utf-8")
        right = bench.check(folder / "copy", x["hidden"])["ok"]
    m = {"t": time.time(), "right": right, "claims": r["ok"] and not r["doubt"], "who": S["who"], "asked": r.get("asked", ""), "turns": len(r["tried"]), "min": round((time.time() - t) / 60, 1), "rule": ""}
    le = lesson_of(x["id"])
    if not right and le:
        f = x["fault"]
        mine = "Your tries were refused: " + "; ".join(a["said"][:200] for a in r["tried"][-3:]) if not r["ok"] else "Your repair passed your own check, but not the real one:\n" + r["diff"][:1500]
        w = ask(SAME.format(what=f"{f['type']}: {f.get('said', '')}" if f else x["words"], mine=mine[:1800], wrong=le["wrong"], right=le["right"], code=le["code"]), 200, .3)
        w = re.sub(r"\s+", " ", (w or "").strip().split("\n")[-1]).strip(" -*\"`")
        m["rule"] = w if 15 < len(w) < 260 and re.fullmatch(r"[A-Z][A-Za-z0-9 ,.;:'’()/%-]+", w) and not C.HOST.search(w) else ""
    return m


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
    if load().get("guarded") != S["commit"]() and re.fullmatch(r"[0-9a-f]{40}", S["commit"]() or "") and not bench.walls() and _work.acquire(blocking=False):
        folder = Path(tempfile.mkdtemp(prefix="coder-"))
        try:
            back = watch(source(S["commit"](), folder))
            if back and S["tell"]:
                S["tell"]("lost", back)
        finally:
            shutil.rmtree(folder, ignore_errors=True)
            _work.release()
        return ""
    if bench.walls() and k:
        return ""
    if not k:                                                          # nothing is broken: one past mistake a day at school
        d = load()
        if school()["next"] and not busy() and time.time() - max([0, *[x["t"] for x in d["school"].values()], d.get("sat", 0)]) > 86400:
            d["sat"] = time.time()
            return "school" if study(lambda n: None, stop) else ""
        if not busy() and time.time() - (d.get("look") or {}).get("t", 0) > 5 * 86400 and time.time() - d.get("looked_at", 0) > 86400 and not any(j["state"] == "ready" for j in d["jobs"][-6:]):
            d["looked_at"] = time.time()                                # and every few days it walks through the app
            return start(done, src="self", stop=stop, design=True)
        return ""
    with _L:
        d = load()
        d["did"] = [x for x in d["did"] if time.time() - x < 86400] + [time.time()]
    return start(done, fault=k, src="self", stop=stop)


def view(most=20) -> dict:
    d = load()
    js = [{k: j.get(k) for k in ("id", "t", "state", "say", "src", "kind", "words", "broke", "change", "size", "proof", "second", "why", "at", "n", "who", "asked", "of", "doubt", "pic")} | {"diff": j.get("diff", "") if j["state"] in ("ready", "live") else ""} for j in reversed(d["jobs"][-most:])]
    fl = sorted(d["faults"].items(), key=lambda kx: (kx[1]["state"] in ("repaired", "gone"), kx[1]["kind"] != "bug", -kx[1]["last"]))[:12]
    return {"look": d.get("look"), "ideas": d.get("ideas") or [], "school": {**school(), "now": S["now"] == "school", "lessons": len(book()["lessons"]) + len(d["lessons"]), "rules": len(d["rules"])}, "kept": sum(bool(v) for v in (d.get("holds") or {}).values()), "on": not bench.S["why"], "why": bench.S["why"], "now": S["now"], "jobs": js, "faults": [{"id": k, "type": x["type"], "file": x["steps"][-1]["file"].split("/")[-1], "n": x["n"], "last": x["last"], "state": x["state"], "kind": x["kind"]} for k, x in fl]}
