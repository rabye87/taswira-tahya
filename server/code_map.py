"""🗺️ 8.2 The server's own code as the engineer (coder.py) sees it: where each function is, what is wrong at first sight (no AI: names that don't exist, two
functions with one name, a call with the wrong number of things), how a change is put in, and which changes are never allowed, whoever wrote them."""
import ast
import builtins
import collections
import difflib
import re
from pathlib import Path

Fn = collections.namedtuple("Fn", "file name start end doc src")          # name: with its class, Browser.look


class Wrong(RuntimeError):
    """The change can't be taken: the text says why, for the one who wrote it."""


class Tree:
    """server/*.py and motion/*.py in a folder; what is changed is only in memory until write()"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.text = {f"{d}/{p.name}": p.read_text(encoding="utf-8") for d in ("server", "motion") for p in sorted((self.root / d).glob("*.py"))}
        self.old = dict(self.text)
        self._f: dict = {}

    def functions(self, file: str) -> list:
        t = self.text.get(file)
        if t is None:
            return []
        if self._f.get(file, (None,))[0] != t:
            res, lines = [], t.split("\n")

            def go(node, before):
                for x in ast.iter_child_nodes(node):
                    if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        a = min([x.lineno] + [d.lineno for d in x.decorator_list])
                        if not isinstance(x, ast.ClassDef):
                            res.append(Fn(file, before + x.name, a, x.end_lineno, (ast.get_docstring(x) or "").split("\n")[0][:160], "\n".join(lines[a - 1:x.end_lineno])))
                        go(x, before + x.name + ".")
                    elif isinstance(x, (ast.If, ast.Try, ast.With)):
                        go(x, before)
            try:
                go(ast.parse(t), "")
            except (SyntaxError, ValueError):
                pass
            self._f[file] = (t, res)
        return self._f[file][1]

    def every(self) -> list:
        return [f for n in self.text for f in self.functions(n)]

    def at(self, file: str, line: int):
        """the smallest function around a line"""
        l = [f for f in self.functions(file) if f.start <= line <= f.end]
        return min(l, key=lambda f: f.end - f.start) if l else None

    def named(self, name: str, file="") -> list:
        """name, Class.name, module.name or server/x.py:name"""
        name = name.strip().strip("`()")
        if ":" in name:
            file, _, name = name.partition(":")
            file = file if "/" in file else "server/" + file
        last = name.rsplit(".", 1)[-1]
        l = [f for f in self.every() if f.name == name or f.name.rsplit(".", 1)[-1] == last and (not file or f.file == file)]
        l = [f for f in l if f.file == file] or l                       # 9.9 the one in that file, when it is there
        mod = name.split(".")[0] if "." in name else ""
        best = [f for f in l if f.name == name or Path(f.file).stem == mod]
        return best or l

    def head(self, file: str, most=2600) -> str:
        """the top of a file: its words about itself, its imports, its names, without the functions"""
        t = self.text[file]
        inside = set()
        for f in self.functions(file):
            inside.update(range(f.start, f.end + 1))
        l = [x for i, x in enumerate(t.split("\n"), 1) if i not in inside and x.strip()]
        out = "\n".join(x if len(x) < 220 else x[:200] + " ..." for x in l)
        return out if len(out) <= most else out[:most] + "\n..."

    # -------------------------------------------------------------- a change
    def put(self, file: str, old: str, new: str, near=()):
        """The old lines give way to the new ones. They must stand in the file, once; small differences of spaces are forgiven"""
        t = self.text.get(file)
        if t is None:
            raise Wrong(f"there is no file {file}")
        if not old.strip():
            raise Wrong("the old lines are empty: copy the lines that you want to replace")
        i = t.count(old)
        if i == 1:
            return self.set(file, t.replace(old, new))
        L, O = t.split("\n"), [x.rstrip() for x in old.strip("\n").split("\n")]
        hit = [k for k in range(len(L) - len(O) + 1) if [x.rstrip() for x in L[k:k + len(O)]] == O]
        shift = None
        if not hit:                                                       # the same lines, moved to the side
            bare = [x.strip() for x in O]
            hit = [k for k in range(len(L) - len(O) + 1) if L[k].strip() == bare[0] and [x.strip() for x in L[k:k + len(O)]] == bare]
            shift = True
        if len(hit) > 1 and near:
            hit = [k for k in hit if any(f.file == file and f.start <= k + 1 <= f.end for f in near)] or hit
        if len(hit) != 1:
            raise Wrong(f"in {file} the old lines were found {len(hit)} times: " + ("copy them exactly as they stand" if not hit else "add the line before or after, so that they are found once") + f"\nold lines began: {O[0][:120]}")
        k, N = hit[0], new.strip("\n").split("\n") if new.strip() else []
        if shift:
            a, b = re.match(r"\s*", L[k])[0], re.match(r"\s*", O[0])[0]
            N = [a + x[len(b):] if x.startswith(b) else a + x.lstrip() if x.strip() else "" for x in N]
        self.set(file, "\n".join(L[:k] + N + L[k + len(O):]))

    def set(self, file: str, text: str):
        try:
            ast.parse(text)
        except (SyntaxError, ValueError) as e:
            raise Wrong(f"after this change {file} is not Python any more: {type(e).__name__}: {getattr(e, 'msg', e)} at line {getattr(e, 'lineno', 0)}: {(getattr(e, 'text', '') or '').strip()[:120]}") from e
        self.text[file] = text

    def back(self):
        self.text = dict(self.old)

    def changed(self) -> list:
        return [n for n in self.text if self.text[n] != self.old.get(n)]

    def diff(self, around=3) -> str:
        return "".join("".join(difflib.unified_diff((self.old.get(n) or "").splitlines(True), self.text[n].splitlines(True), "a/" + n, "b/" + n, n=around)) for n in self.changed())

    def write(self, root: Path = None):
        for n in self.changed() if root is None else self.text:
            p = Path(root or self.root) / n
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(self.text[n], encoding="utf-8")


# ------------------------------------------------------------------ what is wrong at first sight
_KNOWN = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__builtins__", "__spec__", "__package__", "__class__"}


def _binds(t: ast.AST) -> set:
    """every name that is given a value anywhere in the file (wide on purpose: only what exists nowhere is reported)"""
    res = set()
    for x in ast.walk(t):
        if isinstance(x, ast.Name) and isinstance(x.ctx, (ast.Store, ast.Del)):
            res.add(x.id)
        elif isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            res.add(x.name)
        elif isinstance(x, ast.arg):
            res.add(x.arg)
        elif isinstance(x, (ast.Import, ast.ImportFrom)):
            res |= {(a.asname or a.name).split(".")[0] for a in x.names}
        elif isinstance(x, ast.ExceptHandler) and x.name:
            res.add(x.name)
        elif isinstance(x, (ast.Global, ast.Nonlocal)):
            res |= set(x.names)
        elif isinstance(x, (ast.MatchAs, ast.MatchStar)) and x.name:
            res.add(x.name)
        elif isinstance(x, ast.MatchMapping) and x.rest:
            res.add(x.rest)
    return res


def _fits(call: ast.Call, f) -> bool:
    a = f.args
    if any(isinstance(x, ast.Starred) for x in call.args) or any(k.arg is None for k in call.keywords) or f.decorator_list:
        return True
    pos, kw = [x.arg for x in a.posonlyargs + a.args], {k.arg for k in call.keywords}
    if len(call.args) > len(pos) and not a.vararg:
        return False
    if not a.kwarg and kw - set(pos) - {x.arg for x in a.kwonlyargs}:
        return False
    need = pos[:len(pos) - len(a.defaults)]
    return all(n in kw for n in need[len(call.args):]) and all(x.arg in kw for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is None)


def look(tree: Tree, files=None) -> list:
    """[{file, line, what, name}]: mistakes that need no AI to be seen"""
    res, trees = [], {}
    for n, t in tree.text.items():
        try:
            trees[n] = ast.parse(t)
        except (SyntaxError, ValueError) as e:
            res.append({"file": n, "line": getattr(e, "lineno", 1) or 1, "what": "not Python", "name": str(getattr(e, "msg", ""))[:80]})
    tops = {n: {x.name: x for x in t.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))} for n, t in trees.items()}
    for n, t in trees.items():
        if files and n not in files:
            continue
        seen: dict = {}
        for x in t.body:
            if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if x.name in seen:
                    res.append({"file": n, "line": x.lineno, "what": f"defined twice (the first at line {seen[x.name]} is lost)", "name": x.name})
                seen[x.name] = x.lineno
        have = _binds(t) | _KNOWN
        star = any(isinstance(x, ast.ImportFrom) and any(a.name == "*" for a in x.names) for x in ast.walk(t))
        mods = {}
        for x in ast.walk(t):
            if isinstance(x, ast.Import):
                for a in x.names:
                    f = next((f for f in (f"server/{a.name}.py", f"motion/{a.name}.py") if f in trees), None)
                    if f:
                        mods[a.asname or a.name] = f
        local = {a.arg for x in ast.walk(t) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) for a in x.args.args} | {x.id for x in ast.walk(t) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)}
        for x in ast.walk(t):
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load) and x.id not in have and not star:
                res.append({"file": n, "line": x.lineno, "what": "this name exists nowhere", "name": x.id})
            if isinstance(x, ast.Call):
                f = to = None
                if isinstance(x.func, ast.Name) and x.func.id not in local:
                    f, to = tops[n].get(x.func.id), x.func.id
                elif isinstance(x.func, ast.Attribute) and isinstance(x.func.value, ast.Name) and x.func.value.id in mods and x.func.value.id not in local:
                    m = mods[x.func.value.id]
                    f, to = tops[m].get(x.func.attr), f"{x.func.value.id}.{x.func.attr}"
                    if f is None and x.func.attr not in _binds(trees[m]):
                        res.append({"file": n, "line": x.lineno, "what": f"{m} has nothing with this name", "name": to})
                if f is not None and not _fits(x, f):
                    res.append({"file": n, "line": x.lineno, "what": f"called with other things than it takes: {f.name}({ast.unparse(f.args)[:120]})", "name": to})
            if isinstance(x, ast.Call) and any(isinstance(k.value, ast.Name) and k.arg == "target" for k in x.keywords):          # Thread(target=f, args=(a, b))
                tg = next(k.value for k in x.keywords if k.arg == "target")
                ar = next((k.value for k in x.keywords if k.arg == "args"), ast.Tuple([], ast.Load()))
                kw = next((k.value for k in x.keywords if k.arg == "kwargs"), None)
                f = tops[n].get(tg.id)
                if f is not None and kw is None and isinstance(ar, (ast.Tuple, ast.List)) and tg.id not in local and not _fits(ast.Call(tg, ar.elts, []), f):
                    res.append({"file": n, "line": x.lineno, "what": f"started with other things than it takes: {f.name}({ast.unparse(f.args)[:120]})", "name": tg.id})
    return res


# ------------------------------------------------------------------ what may never be changed, whoever asks
# the doors, the keys, the walls, the releases, and the engineer itself: a mistake there is repaired by a person
SHUT = re.compile(r"server/(?:app|pin|csp|ahead|updates|guard|sessions|weights|pkgs|cage|way|surf|brush|faults|code_map|bench|keeper|coder|coder_bot|ship|elders|eyes|designer|chatdb|cloud|forge)\.py")
DOORS = {"check_request", "owner_only", "is_owner", "painter_owner", "coder_owner", "check_hook", "own", "signed", "sign", "same", "compare_digest", "allowed", "fullmatch", "relative_to", "resolve", "raise HTTPException"}
SECRET = re.compile(r"\b(?:BOT_TOKEN|HF_TOKEN|GEMINI_KEY|GEMINI_API_KEY|GITHUB\w*|\w*SECRET\w*|\w*PASSWORD\w*|OWNER_IDS?|ALLOWED_USERS|ALLOWED_ORIGIN|SURF_ALLOW_UNSANDBOXED|hook_key|SPACE_ID|approved|_token)\b")
RUNS = {"eval", "exec", "compile", "__import__", "breakpoint", "globals", "vars", "setattr", "delattr", "input"}
OUTSIDE = {"os.system", "os.popen", "os.remove", "os.unlink", "os.rmdir", "os.removedirs", "os.rename", "os.replace", "os.chmod", "os.kill", "os.putenv", "shutil.rmtree", "shutil.move", "pickle.loads", "pickle.load", "marshal.loads", "importlib.import_module", "importlib.reload",
           "runpy.run_path", "urllib.request.urlopen", "socket.socket", "socket.create_connection", "ctypes.CDLL", "sys.settrace", "signal.signal"}
STARTS = re.compile(r"^(?:subprocess\.\w+|os\.(?:exec|spawn|posix_spawn|fork)\w*|httpx\.\w+|requests\.\w+|media\.run|web\.(?:get|post|put|delete|request|stream))$")
METHODS = {"unlink", "rmdir", "rmtree", "write_text", "write_bytes", "execv", "urlopen", "add_middleware", "mount"}
# their name alone is enough, also when they are only put in a variable to be called later
HARD = {"system", "popen", "builtins", "modules", "execv", "execve", "execl", "execlp", "execvp", "spawnl", "spawnv", "fork", "forkpty", "posix_spawn", "Popen", "check_output", "check_call", "getoutput", "rmtree", "urlopen", "CDLL", "import_module", "run_path", "run_module", "putenv", "unsetenv", "__import__", "__globals__", "__builtins__",
        "__subclasses__", "__code__", "__dict__", "__class__", "__bases__", "__mro__", "__getattribute__", "f_globals", "f_locals", "f_back", "gi_frame", "tb_frame", "attrgetter", "methodcaller"}
MAY_IMPORT = {"ast", "array", "base64", "bisect", "calendar", "collections", "contextlib", "copy", "dataclasses", "datetime", "decimal", "difflib", "enum", "fractions", "functools", "hashlib", "heapq", "html", "io", "itertools", "json", "math", "operator", "pathlib", "queue", "random", "re",
              "statistics", "string", "struct", "sys", "tempfile", "textwrap", "threading", "time", "traceback", "typing", "unicodedata", "uuid", "wave", "zipfile", "zoneinfo", "numpy", "PIL", "cv2", "scipy", "soundfile"}
# places on the disk that a repair of this server has no business to read or write
PLACE = re.compile(r"/proc\b|/etc/|/dev/(?!null)|/run/|/sys/|/root|/home/|\.ssh|\.netrc|(?:^|/)\.\.(?:/|$)|environ")
HOST = re.compile(r"[a-z][a-z0-9+.-]{1,12}://|\b(?:\d{1,3}\.){3}\d{1,3}\b|\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|io|dev|app|co|ai|me|xyz|info|ru|cn|tn|fr|space|sh|gg|ly|link|site|online)\b", re.I)


def _dots(x) -> str:
    try:
        return ast.unparse(x)[:80]
    except Exception:  # noqa: BLE001
        return "?"


def _powers(text: str, ours=()) -> collections.Counter:
    """everything in a file that can do harm, counted: what a change adds is what is there more often afterwards. ours: modules of this server that may be looked at
    with sys.modules.get("name"), the way this server asks one that may not be loaded yet"""
    c, t = collections.Counter(), ast.parse(text)
    fine = {id(x.func.value) for x in ast.walk(t) if isinstance(x, ast.Call) and _dots(x.func) == "sys.modules.get" and len(x.args) == 1 and not x.keywords and isinstance(x.args[0], ast.Constant) and x.args[0].value in ours}
    for x in ast.walk(t):
        if isinstance(x, ast.Import):
            for a in x.names:
                c["it brings in " + a.name.split(".")[0], "import"] += 1
        elif isinstance(x, ast.ImportFrom):
            c["it brings in " + (x.module or "").split(".")[0], "import"] += 1
        elif isinstance(x, ast.Call):
            d = _dots(x.func)
            if isinstance(x.func, ast.Name) and d in RUNS:
                c[f"it uses {d}()", "run"] += 1
            elif d in OUTSIDE or isinstance(x.func, ast.Attribute) and x.func.attr in METHODS:
                c[f"it uses .{d.rsplit('.', 1)[-1]}()", "run"] += 1
            elif STARTS.match(d):
                c[f"it starts {d}()", "run"] += 1
            elif d == "open" and (len(x.args) > 1 or any(k.arg == "mode" for k in x.keywords)):
                m = x.args[1] if len(x.args) > 1 else next(k.value for k in x.keywords if k.arg == "mode")
                if not (isinstance(m, ast.Constant) and re.fullmatch(r"r?b?t?", str(m.value).replace("rb", "b"))):
                    c["it writes a file", "run"] += 1
            elif isinstance(x.func, ast.Attribute) and x.func.attr == "open" and any(isinstance(k, ast.Constant) and re.search(r"[wax+]", str(k.value)) and len(str(k.value)) < 4 for k in [*x.args, *[k.value for k in x.keywords]]):
                c["it writes a file", "run"] += 1
            elif d in ("getattr", "hasattr") and len(x.args) > 1 and not isinstance(x.args[1], ast.Constant):
                c["it asks for a name that is only known when it runs", "run"] += 1
        elif isinstance(x, ast.Constant) and isinstance(x.value, (str, bytes)):
            v = x.value if isinstance(x.value, str) else x.value.decode("latin1")
            for h in HOST.findall(v):
                c[f"a new address: {h[:40]}", "host"] += 1
            for s in PLACE.findall(v):
                c["it goes to a place on the disk: " + s, "run"] += 1
            if re.search(r"[A-Za-z0-9+/=_-]{120,}", v):
                c["a long text that nobody can read", "run"] += 1
            for s in SECRET.findall(v):
                c["it touches " + s, "secret"] += 1
        elif isinstance(x, ast.Name) and SECRET.fullmatch(x.id) or isinstance(x, ast.Attribute) and SECRET.fullmatch(x.attr):
            c["it touches " + (x.id if isinstance(x, ast.Name) else x.attr), "secret"] += 1
        elif isinstance(x, ast.Attribute) and x.attr in ("environ", "environb", "getenv"):
            c["it touches " + x.attr, "secret"] += 1
        if isinstance(x, ast.Attribute) and x.attr in HARD and id(x) not in fine:
            c[f"it reaches for {x.attr}", "run"] += 1
        elif isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load) and x.id in RUNS:
            c[f"it uses {x.id}", "run"] += 1
    return c


def _doors(text: str) -> collections.Counter:
    c = collections.Counter()
    for x in ast.walk(ast.parse(text)):
        if isinstance(x, ast.Call):
            n = x.func.attr if isinstance(x.func, ast.Attribute) else getattr(x.func, "id", "")
            if n in DOORS or _dots(x.func).startswith(("guard.", "sessions.")):
                c[n] += 1
        elif isinstance(x, ast.Raise) and x.exc is not None and "HTTPException" in _dots(x.exc):
            c["raise HTTPException"] += 1
    return c


def _routes(text: str) -> dict:
    """{name: (its address, does it look at who asks)}"""
    res = {}
    for x in ast.parse(text).body:
        if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)):
            d = [_dots(k) for k in x.decorator_list if _dots(k).startswith("app.")]
            if d:
                inside = {getattr(c.func, "attr", getattr(c.func, "id", "")) for c in ast.walk(x) if isinstance(c, ast.Call)}
                res[x.name] = (d, bool(inside & {"check_request", "owner_only", "painter_owner", "coder_owner", "check_hook", "signed", "own"}))
    return res


def may(tree: Tree, most=90, files=2) -> list:  # noqa: C901
    """Why this change is not allowed: [] when it is. No model is asked."""
    no, ch = [], tree.changed()
    if not ch:
        return ["nothing was changed"]
    if len(ch) > files:
        no.append(f"it changes {len(ch)} files, at most {files}")
    for n in ch:
        if SHUT.fullmatch(n) or n not in tree.old and SHUT.fullmatch(n):
            no.append(f"{n} is closed: the doors, the keys, the walls and the engineer itself are not changed here")
            continue
        if n not in tree.old:
            no.append(f"{n} is a new file: write inside the files that are there")
            continue
        ours = {Path(m).stem for m in tree.old if m.endswith(".py") and not SHUT.fullmatch(m)}
        a, b = _powers(tree.old[n], ours), _powers(tree.text[n], ours)
        for (what, sort), k in b.items():
            if k > a.get((what, sort), 0) and not (sort == "import" and (what.split()[-1] in MAY_IMPORT or a.get((what, sort)) or f"server/{what.split()[-1]}.py" in tree.old)):
                no.append(f"{n}: {what}")
        a, b = _doors(tree.old[n]), _doors(tree.text[n])
        no += [f"{n}: a check at the door is gone: {k}" for k in a if b[k] < a[k]]
        a, b = _routes(tree.old[n]), _routes(tree.text[n])
        for k, (d, asks) in b.items():
            if k not in a and not asks:
                no.append(f"{n}: {k} opens a new address for everybody: it must call owner_only(check_request(request, init_data)) first")
            elif k in a and a[k][0] != d:
                no.append(f"{n}: the address of {k} changed")
            elif k in a and a[k][1] and not asks:
                no.append(f"{n}: {k} doesn't look at who asks any more")
    lines = sum(1 for l in tree.diff(0).split("\n") if re.match(r"[+-](?![+-]{2} )", l) and l[1:].strip())
    if lines > most:
        no.append(f"{lines} lines are changed, at most {most}")
    was = {(x["file"], x["what"].split(" (")[0], x["name"]) for x in look(_Old(tree))}
    no += [f"{x['file']} line {x['line']}: {x['name']}: {x['what']}, here: {tree.text[x['file']].split(chr(10))[x['line'] - 1].strip()[:160]}" for x in look(tree, ch) if (x["file"], x["what"].split(" (")[0], x["name"]) not in was]
    return no[:8]


class _Old(Tree):
    def __init__(self, tree):  # noqa: super().__init__ reads the disk, this one is the same tree before the change
        self.root, self.text, self.old, self._f = tree.root, dict(tree.old), dict(tree.old), {}


def size(tree: Tree) -> tuple:
    d = [l for l in tree.diff(0).split("\n") if not l.startswith(("+++", "---"))]
    return sum(l.startswith("+") for l in d), sum(l.startswith("-") for l in d)
