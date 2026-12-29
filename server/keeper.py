"""🧷 9.9 The engineer's keeper: a change repairs what is broken and nothing else. No AI is asked here, whoever wrote the change: a free model, a strong one or Claude.

    gone     nothing disappears: a function, a class, a name, a thing that a function takes, or the inside of a function. An error isn't swallowed either
    twin     the function as it was and the function as it is now get the same hundreds of inputs, side by side in the cage (bench.py). Where the old one worked,
             the new one must give the same. A repair of an error changes only what broke; nothing may break that worked
    trim     every piece of the change that the proof doesn't need is taken out again: what isn't there can't break anything
    show     the error is called up again without AI: inputs of the kind that the server met, until the same error comes at the same line. That is a proof
             that a small model doesn't have to write, and can't write wrong"""
import ast
import builtins
import collections
import difflib
import io
import json
import re
import textwrap
import tokenize
from pathlib import Path

import bench
import code_map as C

CASES, SECONDS = 260, 14


# ------------------------------------------------------------------ what is in a file
def _top(t: ast.Module) -> set:
    """every name that others can take from this file"""
    res = set()
    for x in t.body:
        for y in [x, *(ast.walk(x) if isinstance(x, (ast.If, ast.Try, ast.With)) else [])]:
            if isinstance(y, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                res.add(y.name)
            elif isinstance(y, (ast.Import, ast.ImportFrom)):
                res |= {(a.asname or a.name).split(".")[0] for a in y.names}
            elif isinstance(y, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                res |= {n.id for g in (y.targets if isinstance(y, ast.Assign) else [y.target]) for n in ast.walk(g) if isinstance(n, ast.Name)}
    return res


def _defs(t: ast.Module) -> dict:
    """{Class.method or function, with what it stands in: [its nodes]}"""
    res: dict = {}

    def go(node, before):
        for x in ast.iter_child_nodes(node):
            if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                res.setdefault(before + x.name, []).append(x)
                go(x, before + x.name + ".")
            elif isinstance(x, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
                go(x, before)
    go(t, "")
    return res


def _takes(f) -> list:
    a = f.args
    return [x.arg for x in a.posonlyargs + a.args]


def _must(f) -> set:
    a, p = f.args, _takes(f)
    return set(p[:len(p) - len(a.defaults)]) | {x.arg for x, d in zip(a.kwonlyargs, a.kw_defaults) if d is None}


def _does(f) -> collections.Counter:
    """the simple steps of a function, without its words about itself"""
    c: collections.Counter = collections.Counter()
    for x in ast.walk(f):
        if isinstance(x, ast.stmt) and x is not f and not (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant)) and not isinstance(x, (ast.Pass, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if isinstance(x, (ast.If, ast.While)):
                c[type(x).__name__ + " " + ast.unparse(x.test)] += 1
            elif isinstance(x, (ast.For, ast.AsyncFor)):
                c["for " + ast.unparse(x.iter)] += 1
            elif isinstance(x, (ast.With, ast.AsyncWith)):
                c["with " + ", ".join(ast.unparse(i) for i in x.items)] += 1
            elif isinstance(x, (ast.Try, ast.Match)):
                c[type(x).__name__] += 1
            else:
                c[ast.unparse(x)] += 1
    return c


def _swallows(t) -> int:
    """how many times everything that goes wrong is thrown away without a word"""
    n = 0
    for x in ast.walk(t):
        if isinstance(x, ast.ExceptHandler):
            wide = x.type is None or any(isinstance(y, ast.Name) and y.id in ("Exception", "BaseException") for y in ast.walk(x.type))
            empty = all(isinstance(y, (ast.Pass, ast.Continue, ast.Break)) or isinstance(y, (ast.Return, ast.Expr)) and (y.value is None or isinstance(y.value, ast.Constant) or isinstance(y.value, (ast.List, ast.Dict, ast.Tuple)) and not ast.dump(y.value).count("Name")) for y in x.body)
            n += wide and empty
    return n


def _asks(f) -> set:
    """every single question in the and/or conditions of a function"""
    return {ast.unparse(v) for x in ast.walk(f) if isinstance(x, ast.BoolOp) for v in x.values if not isinstance(v, ast.BoolOp)}


def _inside(q: str, z: str) -> bool:
    """is it the same question with something more in it?"""
    w = iter(re.findall(r"\w+|[^\w\s]", z))
    return all(x in w for x in re.findall(r"\w+|[^\w\s]", q) if x not in "()")


def gone(tree: C.Tree, error=False) -> list:
    """What the change takes away. [] when nothing is lost. error: it repairs an error, so the questions that the code asks stay too"""
    no = []
    for n in tree.changed():
        try:
            a, b = ast.parse(tree.old[n]), ast.parse(tree.text[n])
        except (SyntaxError, ValueError, KeyError):
            continue
        A, B = _defs(a), _defs(b)
        lost = [k for k in A if k not in B]
        no += [f"{n}: {k} was taken out. Nothing may disappear: keep it" for k in lost if not any(k.startswith(z + ".") for z in lost)]
        no += [f"{n}: the name {k} was taken out. Nothing may disappear: keep it" for k in sorted(_top(a) - _top(b) - set(A))]
        for k, l in A.items():
            if k not in B or len(l) != 1 or len(B[k]) != 1 or isinstance(l[0], ast.ClassDef) or isinstance(B[k][0], ast.ClassDef):
                continue
            f, g = l[0], B[k][0]
            if ast.dump(f) == ast.dump(g):
                continue
            p, q = _takes(f), _takes(g)
            if q[:len(p)] != p or {x.arg for x in f.args.kwonlyargs} - {x.arg for x in g.args.kwonlyargs} - set(q) or f.args.vararg and not g.args.vararg or f.args.kwarg and not g.args.kwarg:
                no.append(f"{n}: {k} doesn't take the same things any more ({', '.join(p)} → {', '.join(q)}): others call it like before")
            elif _must(g) - _must(f):
                no.append(f"{n}: {k} now wants {', '.join(sorted(_must(g) - _must(f)))}, and those who call it don't give it: give it a value of its own")
            s, t = _does(f), _does(g)
            out, new = sum((s - t).values()), sum((t - s).values())
            asks = [q for q in sorted(_asks(f)) if q not in ast.unparse(g) and not any(_inside(q, z) for z in _asks(g) | {ast.unparse(x.test) for x in ast.walk(g) if isinstance(x, (ast.If, ast.IfExp, ast.While)) and not isinstance(x.test, ast.BoolOp)})] if error else []
            if asks and out - new <= max(2, sum(s.values()) // 6):
                no.append(f"{n}: {k} doesn't ask «{asks[0]}» any more: that case was there for somebody. Keep every part of the condition and only add what is missing")
            if out - new > max(2, sum(s.values()) // 6) or sum(s.values()) > 2 and not sum(t.values()):
                no.append(f"{n}: {out} steps of {k} are taken out and only {new} are put in: what it did for others is lost. Keep them")
        if _swallows(b) > _swallows(a):
            no.append(f"{n}: a new «except Exception» throws the error away without a word: that hides it, it doesn't repair it. Repair the cause, or catch only the one kind of error that can come here")
    return no[:4]


# ------------------------------------------------------------------ the two side by side
# what runs in the cage. JOB: {"fns": {module: {qualified name: (old source, its class or "")}}, "check": source, "cases", "seconds"}
_TOOLS = r'''
import asyncio, collections, contextlib, copy, importlib, inspect, io, json, os, random, re, signal, sys, textwrap, threading, time, types
JOB = json.loads(__JOB__)
class Slow(BaseException): pass
def _ring(*a): raise Slow()
signal.signal(signal.SIGALRM, _ring)
_real = time.time
SHAPE, TEXT = {"keys": {}, "json": False, "words": [], "nums": []}, "اهلا بيكم في تصويرة تحيا " * 20
def deep(x):
    try: return copy.deepcopy(x)
    except Exception: return x
def norm(x, d=0, seen=()):
    if d > 7 or id(x) in seen: return "..."
    s = (*seen, id(x))
    if x is None or isinstance(x, (bool, str, bytes, int)): return repr(x)
    if isinstance(x, float): return repr(round(x, 6) + 0.0)
    if isinstance(x, dict): return "{" + ", ".join(norm(k, d + 1, s) + ": " + norm(v, d + 1, s) for k, v in list(x.items())[:400]) + "}"
    if isinstance(x, (list, tuple, collections.deque)): return type(x).__name__[0] + "[" + ", ".join(norm(v, d + 1, s) for v in list(x)[:400]) + "]"
    if isinstance(x, (set, frozenset)): return "s{" + ", ".join(sorted(norm(v, d + 1, s) for v in x)) + "}"
    if isinstance(x, os.PathLike): return "path " + re.sub(r"tmp\w+|bench-\w+|\d{9,}", "~", str(x))
    if type(x).__module__ == "numpy":
        try: return f"{type(x).__name__}{getattr(x, 'shape', '')}{hash(x.tobytes())}"
        except Exception: return type(x).__name__
    if isinstance(x, (types.FunctionType, types.MethodType, types.BuiltinFunctionType, type)): return "f " + getattr(x, "__name__", "?")
    try: v = vars(x)
    except TypeError: return "<" + type(x).__name__ + ">"
    return type(x).__name__ + norm({k: v[k] for k in list(v)[:40]}, d + 1, s)
def keep(M):
    """what the module remembers, so that every try begins at the same place"""
    r = {}
    for k, v in list(vars(M).items()):
        if not k.startswith("__") and isinstance(v, (dict, list, set, int, float, str, bool, type(None), collections.deque)) and (not hasattr(v, "__len__") or len(v) < 300):
            try: r[k] = (v, copy.deepcopy(v))
            except Exception: pass
    return r
def back(M, r):
    for k, (v, c) in r.items():
        c = copy.deepcopy(c)
        if isinstance(v, dict): v.clear(); v.update(c)
        elif isinstance(v, (list, collections.deque)): v.clear(); v.extend(c)
        elif isinstance(v, set): v.clear(); v.update(c)
        setattr(M, k, v)
HIT = [set(), False, "old.py"]
def _step(fr, what, arg):
    """does the old function come to the place that was changed?"""
    if not fr.f_code.co_filename.endswith(HIT[2]): return None
    if what == "line" and fr.f_lineno in HIT[0]: HIT[1] = True
    return None if HIT[1] else _step
def once(f, a, k, M, st, lines=None):
    a, k = deep(a), deep(k)
    back(M, st); random.seed(5)
    clock = [1.75e9]
    def tick():
        clock[0] += .01
        return clock[0]
    time.time, time.sleep = tick, lambda s=0: None
    out = io.StringIO()
    signal.setitimer(signal.ITIMER_REAL, .8)
    if lines is not None:
        HIT[:2] = [set(lines), False]; sys.settrace(_step)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            r = f(*a, **k)
            if inspect.iscoroutine(r): r = asyncio.run(r)
            if inspect.isgenerator(r): r = [x for x, _ in zip(r, range(200))]
        res = ("ok", norm(r), norm(a) + norm(k) + norm({n: v for n, (v, c) in st.items()}))
    except Slow: res = ("slow", "", "")
    except BaseException as e: res = ("err", type(e).__name__, str(e)[:400], *where(e))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        if lines is not None: sys.settrace(None)
        time.time, time.sleep = _real, _nap
    return res
_nap = time.sleep
def where(e):
    t, last = e.__traceback__, ("", 0)
    while t:
        n = t.tb_frame.f_code.co_filename
        if "/server/" in n or "/motion/" in n: last = (t.tb_frame.f_code.co_name, t.tb_lineno)
        t = t.tb_next
    return last
def others(x, rnd, words=()):
    """a value a little different from this one"""
    if x is None: return [*rnd.sample(list(words), min(2, len(words))), 0, "", [], {}, "x"]
    if isinstance(x, bool): return [not x, None]
    if isinstance(x, (int, float)): return [*SHAPE["nums"][:8], 0, 1, -1, x + 1, x - 1, x * 2, x / 2 if isinstance(x, float) else x + 7, -x, None, str(x)]
    if isinstance(x, str) and x[:1] in ("[", "{") and len(x) < 4000:         # a text that holds data: the data is changed, not the letters
        try:
            d = json.loads(x); ps = list(paths(d)); l = []
            for _ in range(14): p = rnd.choice(ps); l.append(json.dumps(put(d, p, rnd.choice(others(at(d, p), rnd))), ensure_ascii=False))
            return [*l, "", x[:-1], "{}", "[]"]
        except Exception: pass
    if isinstance(x, str): return ["", x[:len(x) // 2], x + " " + x, x[::-1], x.upper(), x + ".", "0", "3", " " + x, None, "اهلا بيك", *rnd.sample(list(words), min(3, len(words)))]
    if isinstance(x, bytes): return [b"", x[:len(x) // 2], x + x]
    if isinstance(x, (list, tuple)):
        t = type(x) if type(x) in (list, tuple) else list
        l = [t(), t(x[1:]), t(x[:-1]), t([*x, *x]), t(x[::-1])]
        if len(x) > 1: i = rnd.randrange(len(x)); l.append(t([*x[:i], *x[i + 1:]]))
        return l + [None]
    if isinstance(x, dict): return [{}, *[{k: v for k, v in x.items() if k != n} for n in list(x)[:12]], None]
    if isinstance(x, set): return [set(), {*list(x)[1:]}]
    return [None]
def paths(x, p=(), d=0):
    yield p
    if d < 5:
        if isinstance(x, dict):
            for k in list(x)[:20]: yield from paths(x[k], (*p, k), d + 1)
        elif isinstance(x, (list, tuple)):
            for i in range(min(len(x), 8)): yield from paths(x[i], (*p, i), d + 1)
def at(x, p):
    for k in p: x = x[k]
    return x
def put(x, p, v):
    if not p: return v
    if isinstance(x, tuple): l = list(x); l[p[0]] = put(l[p[0]], p[1:], v); return tuple(l)
    y = x.copy(); y[p[0]] = put(x[p[0]], p[1:], v)
    return y
def strange(v, x):
    """nothing where something was, or another kind of thing: the server doesn't really meet that"""
    kind = lambda z: "n" if isinstance(z, (int, float)) and not isinstance(z, bool) else type(z).__name__
    return kind(v) != kind(x)
def near(seeds, n, words=()):
    """[(input, is it strange?)]: the seeds and everything a step or two away from them; the same ones every time"""
    rnd, seen, res, odd = random.Random(7), set(), [], []
    def add(s, w=False):
        try: k = repr(s)[:4000]
        except Exception: k = str(id(s))
        if k in seen: return False
        seen.add(k); res.append(s); odd.append(w); return True
    for s in seeds: add(s)
    one = []
    for s in list(res):
        for p in paths(s):
            if len(p) < 2: continue                                # ((args), {kwargs}): the frame itself stays
            try:
                for v in others(at(s, p), rnd, words): one.append((put(s, p, v), strange(v, at(s, p))))
            except Exception: pass
    rnd.shuffle(one)
    for s, w in one[:n * 2 // 3]: add(s, w)
    for _ in range(n * 3):
        if len(res) >= n or not one: break
        s, w = rnd.choice(one)
        try:
            p = rnd.choice([p for p in paths(s) if len(p) > 1]); v = rnd.choice(others(at(s, p), rnd, words)); add(put(s, p, v), w or strange(v, at(s, p)))
        except Exception: pass
    return list(zip(res, odd))[:n]
def home(M, q):
    """who holds this function: the module or a class in it"""
    h = M
    for x in q.split(".")[:-1]: h = getattr(h, x)
    return h, q.split(".")[-1]
def sample(kind, name, rnd, d=0):
    """a value of the kind that the server met: «dict of 3», «list of 2», «str of 9», «int»"""
    T, J = SHAPE["keys"], SHAPE
    w, n = kind.split(" ")[0], int((re.search(r"of (\d+)", kind) or [0, 1])[1])
    if w == "str" and J["json"] and d == 0 and rnd.random() < .8: return json.dumps(any_of(rnd, name, 1) if rnd.random() < .5 else sample(rnd.choice(["dict of 3", "list of 2", "dict of 1", "list of 3"]), "", rnd, 1), ensure_ascii=False, default=str)
    if w == "str" and J["words"] and rnd.random() < .3: return rnd.choice(J["words"])
    if w == "int" and J["nums"] and rnd.random() < .5: return rnd.choice(J["nums"])
    if w == "str": return rnd.choice([TEXT[:max(1, n)], "a" * min(n, 300), "2026-01-01"[:max(1, n)], '{"a": 1}', "12", "hello"])
    if w == "bytes": return rnd.choice([b"a" * min(n, 400), b"\x89PNG\r\n\x1a\n" + b"0" * min(n, 400)])
    if w == "int": return rnd.choice([0, 1, 2, 3, 5, 10, 100])
    if w == "float": return rnd.choice([0.0, .5, 1.0, 2.5, 10.0])
    if w == "bool": return rnd.random() < .5
    if w in ("NoneType", "None"): return None
    if w in ("True", "False"): return w == "True"
    if w == "dict":
        ks = T.get(name) or [k for l in T.values() for k in l] or ["a"]
        ks = rnd.sample(ks, min(len(ks), max(n, 1) if n < 12 else 12))
        return {k: any_of(rnd, k, d + 1) for k in ks}
    if w in ("list", "tuple", "set"):
        n = min(n, 6)
        one = rnd.random()
        l = [any_of(rnd, name, d + 1, .35 if one < .5 else 0) for _ in range(n)]
        return tuple(l) if w == "tuple" else set(map(str, l)) if w == "set" else l
    if "Path" in w: import pathlib; return pathlib.Path(os.environ["TMPDIR"]) / "a.mp4"
    return types.SimpleNamespace()
def any_of(rnd, name, d, plain=0):
    if d > 3 or rnd.random() < plain: return rnd.choice([None, 0, 1, 1.5, "", "a", "اهلا"])
    return sample(rnd.choice(["str of 6", "int", "float", "NoneType", "dict of 3", "list of 2", "dict of 2", "str of 3"]), name, rnd, d)
def guess(sig, at, rnd):
    """things that this function could be called with"""
    a = {}
    for p in sig.parameters.values():
        if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD): continue
        k = at.get(p.name)
        if k is None and p.default is not p.empty and rnd.random() < .7: continue
        a[p.name] = sample(k or rnd.choice(["str of 6", "int", "float", "dict of 3", "dict of 5", "list of 2", "list of 3", "NoneType"]), p.name, rnd)
    return a
def shaken(b, rnd, words):
    ps = [p for p in paths(b) if p]
    if not ps: return b
    p = rnd.choice(ps)
    try: return put(b, p, rnd.choice([*others(at(b, p), rnd, words), any_of(rnd, str(p[-1]), 1)]))
    except Exception: return b
def tell(**k):
    print("\nTWIN:" + json.dumps(k, ensure_ascii=False)[:1400])
'''
_TWIN = _TOOLS + r'''
def check():
    seeds, mods = {}, {}
    for m, fs in JOB["fns"].items():
        M = mods[m] = importlib.import_module(m)
        for q in fs:
            try: h, n = home(M, q); f = inspect.getattr_static(h, n)
            except AttributeError: continue
            wrap = type(f) if isinstance(f, (staticmethod, classmethod)) else (lambda x: x)
            g = f.__func__ if isinstance(f, (staticmethod, classmethod)) else f
            if not isinstance(g, types.FunctionType): continue
            seeds[m, q] = []
            def rec(*a, _g=g, _k=(m, q), **k):
                if len(seeds[_k]) < 10: seeds[_k].append((deep(a), deep(k)))
                return _g(*a, **k)
            rec.__name__, rec.__wrapped__ = g.__name__, g
            setattr(h, n, wrap(rec)); fs[q] = [fs[q], g, h, n, f]
    g = {"__name__": "check"}
    try:
        exec(compile(JOB["check"], "check.py", "exec"), g)
        r = g["check"]()
        if hasattr(r, "__await__"): asyncio.run(r)
    except BaseException: pass
    end, sums, bad, new, eg = _real() + JOB["seconds"], collections.Counter(), [], [], []; oddly = []
    for (m, q), l in seeds.items():
        M, (src, g, h, n, f) = mods[m], JOB["fns"][m][q]
        setattr(h, n, f)                                                  # the recorder goes away: what is called inside is the real thing again
    for (m, q), l in seeds.items():
        M, (src, now, h, n, f) = mods[m], JOB["fns"][m][q]
        if not l: sums["unseen"] += 1; continue
        ns = dict(vars(M))
        for z, w in JOB["fns"][m].items():                                 # the old one calls the old ones
            if "." not in z and isinstance(w, list):
                exec(compile(textwrap.dedent(w[0]), "old.py", "exec"), ns)
        if "." in q:
            exec(compile(textwrap.dedent(src), "old.py", "exec"), ns)
        was = ns[n]
        was = getattr(was, "__func__", getattr(was, "__wrapped__", was)) if not isinstance(was, types.FunctionType) else was
        now = inspect.unwrap(now)
        was = inspect.unwrap(was)
        st = keep(M)
        for v in list(ns):
            if v in st: ns[v] = st[v][0]
        words = set(re.findall(r"""["']([^"'\n]{1,24})["']""", src))
        SH = JOB["shapes"][m][q]
        SHAPE.update(SH)
        todo, fine = near(l, JOB["cases"], sorted(words)), 0
        def more():
            """inputs that the old one could do: where it was broken for all that is near the proof, there would be nothing to compare"""
            if fine >= 30 or "." in q: return
            rnd, pool, good, stop, far = random.Random(11), [], [], min(end - 3, _real() + 5), 0
            try: sig = inspect.signature(was)
            except (TypeError, ValueError): return
            half = _real() + 3
            while _real() < (stop if good else half) and len(good) < 25:
                b = shaken(rnd.choice(pool), rnd, SHAPE["words"]) if pool and rnd.random() < .6 else guess(sig, SH["at"], rnd)
                x = once(was, (), b, M, st, SH["lines"])
                if x[0] == "ok" and HIT[1]:
                    if all(repr(b) != repr(g) for g in good): good.append(b); pool = (pool + [b])[-30:]
                elif x[0] == "err" and x[4] > far: far, pool = x[4], [b, *pool[-8:]]
            for z in near([((), b) for b in good], 160, sorted(words)): yield z
        import itertools
        for (a, k), odd in itertools.chain(todo, more()):
            if _real() > end: break
            x = once(was, a, k, M, st, SH["lines"])
            there = HIT[1]                                                  # what never comes near the change says nothing about it
            fine += x[0] == "ok" and there
            if x[0] != "ok":
                if x[0] == "err": sums["cured" if once(now, a, k, M, st)[0] == "ok" else "broken"] += 1
                continue
            y = once(now, a, k, M, st)
            if x == y: sums["same" if there else "away"] += 1; continue
            if once(was, a, k, M, st) != x: continue                        # it isn't the same twice by itself: nothing is said about it
            e = {"fn": q, "in": (norm(a) + norm(k))[:260], "was": (x[1] if x[1] != y[1] or y[0] != "ok" else "it left behind: " + x[2])[:160], "now": (y[1] + " " + y[2] if y[0] != "ok" else y[1] if x[1] != y[1] else "it left behind: " + y[2])[:160]}
            if y[0] != "ok" and odd: sums["odd"] += 1; oddly.append(e)
            elif y[0] != "ok": sums["worse"] += 1; bad.append(e)
            else: sums["other"] += 1; new.append(e)
        back(M, st)
    tell(sums=dict(sums), bad=(bad or oddly)[:1], other=sorted(new, key=lambda e: len(e["in"]))[:2])
'''


def changed(tree: C.Tree) -> dict:
    """{module: {function: its old source}}: what stands in both and is different, the outermost one of each"""
    res: dict = {}
    for n in tree.changed():
        a, b = _defs(ast.parse(tree.old[n])), _defs(ast.parse(tree.text[n]))
        ln = tree.old[n].split("\n")
        for k, l in a.items():
            if len(l) != 1 or len(b.get(k, [])) != 1 or isinstance(l[0], ast.ClassDef) or ast.dump(l[0]) == ast.dump(b[k][0]):
                continue
            up = k.rsplit(".", 1)[0] if "." in k else ""
            if up and not isinstance(a[up][0], ast.ClassDef):                # a function inside a function: the outer one is looked at
                continue
            res.setdefault(Path(n).stem, {})[k] = "\n".join(ln[l[0].lineno - 1:l[0].end_lineno])
    return res


def _job(root, code: str, job: dict, wall) -> dict:
    r = bench.check(root, code.replace("__JOB__", repr(json.dumps(job))), wall)
    m = re.findall(r"^TWIN:(\{.*)$", r.get("out") or "", re.M)
    try:
        return json.loads(m[-1]) if m else {"none": str((r.get("err") or {}).get("said") or "")[:200]}
    except ValueError:
        return {"none": "cut"}


def _touched(tree: C.Tree, mod: str, name: str, src: str) -> list:
    """the lines of the old function (its first one is 1) that the change takes away, or stands beside"""
    n = next(n for n in tree.changed() if Path(n).stem == mod)
    new = next((f.src for f in tree.functions(n) if f.name == name), "").split("\n")
    old = src.split("\n")
    while new and not re.match(r"\s*(?:async\s+)?def ", new[0]):                # the lines of its decorators
        new = new[1:]
    l = set()
    for t, i1, i2, _, _ in difflib.SequenceMatcher(None, old, new, False).get_opcodes():
        if t != "equal":
            l |= set(range(i1 + 1, i2 + 1)) or {i1 + 1, i1}
    starts = {}                                                         # a step that goes over several lines is counted at its first one
    for x in ast.walk(ast.parse(textwrap.dedent(src))):
        if isinstance(x, ast.stmt):
            for k in range(x.lineno, (x.end_lineno if not hasattr(x, "body") else x.body[0].lineno - 1 if x.body else x.end_lineno) + 1):
                starts[k] = x.lineno
    return sorted(l | {starts[k] for k in l if k in starts})


def twin(root: Path, tree: C.Tree, check: str, fault=None) -> dict:
    """The new functions (in root) against the old ones → {sums: {same, other, worse, cured, broken, unseen}, bad: [example], other: [examples]}. {} when nothing could be compared"""
    fns = changed(tree)
    if not fns:
        return {}
    at = {k: str(v) for k, v in ((fault or {}).get("at") or {}).items()}
    last = (fault or {"steps": [{"fn": "", "file": ""}]})["steps"][-1]
    shapes = {m: {q: {**shape(s), "lines": _touched(tree, m, q, s), "at": at if q.split(".")[-1] == last["fn"] and Path(last["file"]).stem == m else {}} for q, s in l.items()} for m, l in fns.items()}
    r = _job(root, _TWIN, {"shapes": shapes, "fns": fns, "check": check, "cases": CASES, "seconds": SECONDS}, SECONDS + 40)
    return r if r.get("sums") else {}


def verdict(r: dict, error: bool) -> tuple:
    """→ (why it is refused or '', is it proved that nothing else changed). An error's repair may not change what worked; something else than an error may, but may not break it"""
    s = r.get("sums") or {}
    say = lambda e: f"{e['fn']} with {e['in']} gave {e['was']} before, now {e['now']}"  # noqa: E731
    if s.get("worse") or error and s.get("odd"):
        return "it breaks what worked: " + say(r["bad"][0]) + ". Keep the repair, and let everything else as it was", False
    if error and s.get("other"):
        return "it changes more than what was broken. " + "; ".join(say(e) for e in r["other"][:2]) + ". Only the inputs that raised the error may behave differently: everything that worked must give the same as before", False
    return "", bool(s.get("same", 0) >= 8 and not s.get("other") and not s.get("odd") and not s.get("unseen"))


# ------------------------------------------------------------------ only what is needed
def pieces(tree: C.Tree) -> list:
    """[(file, i1, i2, new lines)]: every piece of the change by itself, from the end to the beginning"""
    l = []
    for n in tree.changed():
        a, b = tree.old[n].split("\n"), tree.text[n].split("\n")
        for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
            if t != "equal":
                l += [(n, *x) for x in _finer(a, b, i1, i2, j1, j2)]
    return l


def _finer(a, b, i1, i2, j1, j2) -> list:
    """[(i1, i2, new lines)]: where more old lines than new ones give way, the old ones that only went away stand by themselves, so that they can come back"""
    if not (j2 > j1 and i2 - i1 > j2 - j1 and i2 - i1 < 40):
        return [(i1, i2, b[j1:j2])]
    near, at, res, gone = lambda x, y: difflib.SequenceMatcher(None, x.strip(), y.strip(), False).ratio(), i1, [], []
    for y in b[j1:j2]:
        k = max(range(at, i2), key=lambda k: near(a[k], y), default=None)
        if k is None or near(a[k], y) < .6:
            return [(i1, i2, b[j1:j2])]
        gone += [(at, k)] if k > at else []
        res.append((k, k + 1, [y]))
        at = k + 1
    return [x for x in res if a[x[0]] != x[2][0]] + [(p, q, []) for p, q in [*gone, *([(at, i2)] if at < i2 else [])]]


def build(tree: C.Tree, l: list) -> dict:
    """the files with only these pieces of the change"""
    res = {}
    for n in {x[0] for x in l}:
        t = tree.old[n].split("\n")
        for _, i1, i2, new in sorted((x for x in l if x[0] == n), key=lambda x: (-x[1], -x[2])):
            t[i1:i2] = new
        res[n] = "\n".join(t)
    return res


def trim(tree: C.Tree, good, most=8) -> int:
    """Takes out every piece that the proof doesn't need → how many. good(): is the proof still there with what is in the tree now?"""
    l = pieces(tree)
    if not 1 < len(l) <= most:
        return 0
    full, n, new = dict(tree.text), 0, _fresh(tree)
    kin = lambda x: re.sub(r"\s+", " ", " ".join(x[3])).strip()  # noqa: E731
    for x in list(l):
        less = [y for y in l if y is not x]
        if not less or any(kin(y) == kin(x) != "" for y in less) or new & set(re.findall(r"\w+", kin(x))):              # the same repair at a second place stays
            continue
        tree.text = {**dict(tree.old), **build(tree, less)}
        try:
            for f in tree.changed():
                ast.parse(tree.text[f])
            ok = not _names_lost(tree, full) and good()
        except (SyntaxError, ValueError):
            ok = False
        if ok:
            l, n = less, n + 1
    tree.text = {**dict(tree.old), **build(tree, l)}
    return n


def _fresh(tree: C.Tree) -> set:
    """the names of the functions that the change brings: who calls them belongs to the repair, also when the proof asks only them"""
    f = lambda t: {k.rsplit(".", 1)[-1] for k in _defs(ast.parse(t))}  # noqa: E731
    return set().union(*[f(tree.text[n]) - f(tree.old[n]) for n in tree.changed()] or [set()])


def _words(t: str) -> list:
    """[(word, where it begins, where it ends)] of a file"""
    at, res = [0], []
    for l in t.split("\n"):
        at.append(at[-1] + len(l) + 1)
    for x in tokenize.generate_tokens(io.StringIO(t).readline):
        if x.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER, tokenize.COMMENT):
            res.append((x.string, at[x.start[0] - 1] + x.start[1], at[x.end[0] - 1] + x.end[1]))
    return res


def restore(tree: C.Tree, good, most=14) -> int:
    """The same inside a line: every word of the old code that the change took away or turned into another one comes back, unless the proof needs it gone → how many.
    What was added stays: a new guard is the repair. Only where a line is still the same line: words of the old code have no business inside a line that was written new"""
    n, full, new = 0, dict(tree.text), _fresh(tree)

    def line(w, k):                                                      # the words that stand on the same line as word k, whichever file it is
        a = b = k
        while a and "\n" not in w[1][w[0][a - 1][2]:w[0][a][1]]:
            a -= 1
        while b + 1 < len(w[0]) and "\n" not in w[1][w[0][b][2]:w[0][b + 1][1]]:
            b += 1
        return [x[0] for x in w[0][a:b + 1]]
    cut = lambda x: re.findall(r"\w+|[^\w\s]", x)  # noqa: E731
    for f in tree.changed():                                              # first whole lines: a line that was only turned a little, and that the proof doesn't need turned
        for _, i1, i2, w in pieces(tree):
            if _ != f or not w or i1 == i2 or len(w) > 40:
                continue
            old = tree.old[f].split("\n")[i1:i2]
            for x in w:
                o = max(old, key=lambda o: difflib.SequenceMatcher(None, cut(o), cut(x), False).ratio())
                if o == x or not x.strip() or new & set(cut(x)) or difflib.SequenceMatcher(None, cut(o), cut(x), False).ratio() < .6 or tree.text[f].count(x + "\n") != 1:
                    continue
                was = tree.text[f]
                tree.text[f] = was.replace(x + "\n", o + "\n")
                try:
                    ast.parse(tree.text[f])
                    ok = not _names_lost(tree, full) and good()
                except (SyntaxError, ValueError):
                    ok = False
                if ok:
                    n += 1
                else:
                    tree.text[f] = was
    for f in tree.changed():
        k = 0
        while k < most:
            a, b = _words(tree.old[f]), _words(tree.text[f])
            ops = [o for o in difflib.SequenceMatcher(None, [x[0] for x in a], [x[0] for x in b], False).get_opcodes() if o[0] in ("replace", "delete")][::-1]
            if k >= len(ops):
                break
            _, i1, i2, j1, j2 = ops[k]
            x, y = line((a, tree.old[f]), i1), line((b, tree.text[f]), min(j1, len(b) - 1)) if b else []
            if new & set(y) or y != ["pass"] and difflib.SequenceMatcher(None, x, y, False).ratio() < .6:
                k += 1
                continue
            s = b[j1][1] if j1 < len(b) else len(tree.text[f])
            e = b[j2 - 1][2] if j2 > j1 else s
            was, old = tree.text[f], tree.old[f][a[i1][1]:a[i2 - 1][2]]
            tree.text[f] = was[:s] + old + (tree.old[f][a[i2 - 1][2]:a[i2][1]] if j2 == j1 and i2 < len(a) else "") + was[e:]
            try:
                ast.parse(tree.text[f])
                ok = not _names_lost(tree, full) and good()
            except (SyntaxError, ValueError):
                ok = False
            if ok:
                n += 1
            else:
                tree.text[f], k = was, k + 1
    return n


def _names_lost(tree, full) -> bool:
    """a piece that others lean on (a new helper, a caller that had to follow) is needed, even when the proof doesn't go there"""
    k = lambda t: {(x["file"], x["what"].split(" (")[0], x["name"]) for x in C.look(t, t.changed() or None)}  # noqa: E731
    f = C._Old(tree)
    f.text = full
    return bool(k(tree) - k(f))


# ------------------------------------------------------------------ the error, called up again without AI
_SHOW = _TOOLS + r'''
def alike(real):
    """the same kind of error at the same line can be another one: its words are compared too (what was a stranger's is a hole in them)"""
    w = re.findall(r"\w+", re.sub(r"<[^<>]*letters>", " ", JOB["said"]))
    have = set(re.findall(r"\w+", real))
    return not w or sum(x in have for x in w) >= .7 * len(w)
def code_of(x, d=0):
    if isinstance(x, (dict, list, tuple, set, str, bytes, int, float, bool, type(None))) : return repr(x)
    if isinstance(x, os.PathLike): return f"__import__('pathlib').Path({str(x.name)!r})"
    return "__import__('types').SimpleNamespace()"
def check():
    SHAPE.update(JOB["shape"])
    M = importlib.import_module(JOB["mod"]); h, n = home(M, JOB["fn"]); f = inspect.unwrap(getattr(h, n)); st = keep(M)
    sig = inspect.signature(f); rnd = random.Random(3); end = _real() + JOB["seconds"]; hit = lambda r: r[0] == "err" and r[1] == JOB["type"] and alike(r[2]) and r[3] == JOB["in"] and r[4] == JOB["line"]
    tries, pool, good, first, soon = 0, [], [], None, _real() + JOB["seconds"] * .45
    def said(best):
        if len(repr(best)) < 1500:
            tell(call=f"{JOB['mod']}.{JOB['fn']}({', '.join(k + '=' + code_of(v) for k, v in best.items())})", tries=tries); return True
    def smaller(best, keys=True):
        """as little as shows the same error; keys: things may go out of a dict too (what works was whole, that stays whole)"""
        small, till = True, _real() + 4
        while small and _real() < till:
            small = False
            for p in [p for p in paths(best) if p]:
                v = at(best, p)
                for w in ([v[1:], v[:-1]] if isinstance(v, (list, tuple, str) if keys else (list, tuple)) and len(v) else [{k: z for k, z in v.items() if k != q} for q in v] if isinstance(v, dict) and keys else []):
                    c = put(best, p, w)
                    if hit(once(f, (), c, M, st)): best = c; small = True; break
                if small: break
        return best
    HIT[2] = JOB["mod"] + ".py"
    while _real() < end and not (first and _real() > soon):
        tries += 1
        src = rnd.choice(good) if good and rnd.random() < .7 else None              # one thing changed in an input that works: that is what the server met, whole
        a = shaken(src or rnd.choice(pool), rnd, SHAPE["words"]) if src or pool and rnd.random() < .6 else guess(sig, JOB["at"], rnd)
        r = once(f, (), a, M, st, [JOB["line"]])
        if hit(r):
            if src and said(smaller(a, False)): return
            first = first or a
            continue
        if r[0] == "ok":
            if HIT[1] and len(good) < 60: good.append(a)                         # it went over the line that broke, and nothing broke
            elif len(pool) < 40: pool.append(a)
        elif r[3] == JOB["in"] and r[4] > JOB.get("far", 0): JOB["far"] = r[4]; pool = [a]
        elif r[4] >= JOB.get("far", 0): pool = (pool + [a])[-40:]
    if first and said(smaller(first)): return
    tell(call="", tries=tries)
'''


def shape(src: str) -> dict:
    """What a function asks its inputs for: {keys: {name: [what is looked up in it]}, words, json: does it read data out of a text}"""
    node = ast.parse(textwrap.dedent(src))
    keys: dict = {}
    alias = {}
    for x in ast.walk(node):                                                # for x in seg["w"]: what x is asked for belongs to «w»
        if isinstance(x, (ast.For, ast.comprehension)) and isinstance(x.target, ast.Name):
            c = [z.value for z in ast.walk(x.iter) if isinstance(z, ast.Constant) and isinstance(z.value, str)] or [z.id for z in ast.walk(x.iter) if isinstance(z, ast.Name)]
            alias[x.target.id] = c[-1] if c else x.target.id
    for x in ast.walk(node):
        k = who = None
        if isinstance(x, ast.Subscript) and isinstance(x.slice, ast.Constant):
            k, who = x.slice.value, x.value
        elif isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr in ("get", "pop", "setdefault") and x.args and isinstance(x.args[0], ast.Constant):
            k, who = x.args[0].value, x.func.value
        elif isinstance(x, ast.Compare) and isinstance(x.left, ast.Constant) and isinstance(x.ops[0], (ast.In, ast.NotIn)):
            k, who = x.left.value, x.comparators[0]
        if isinstance(k, str) and len(k) < 40:
            n = who.id if isinstance(who, ast.Name) else next((z.value for z in ast.walk(who) if isinstance(z, ast.Constant) and isinstance(z.value, str)), "")
            for w in {n, alias.get(n, n)}:
                if k not in keys.setdefault(w, []):
                    keys[w].append(k)
    words = sorted({x.value for x in ast.walk(node) if isinstance(x, ast.Constant) and isinstance(x.value, str) and 0 < len(x.value) < 25})[:60]
    nums = sorted({x.value for x in ast.walk(node) if isinstance(x, ast.Constant) and type(x.value) in (int, float)} | {-x.operand.value for x in ast.walk(node) if isinstance(x, ast.UnaryOp) and isinstance(x.op, ast.USub) and isinstance(x.operand, ast.Constant) and type(x.operand.value) in (int, float)}, key=abs)[:20]
    return {"nums": nums, "keys": keys, "words": words, "json": "json.loads" in src or "_json(" in src}


def show(root: Path, tree: C.Tree, fault: dict, seconds=12) -> str:
    """A check() that calls up the error that the server met, found by trying inputs of the kind it had; '' when it isn't found that way"""
    import coder
    last = fault["steps"][-1]
    if fault.get("lib") or last["file"] not in tree.text or C.SHUT.fullmatch(last["file"]):
        return ""
    fns, marks = coder.around(tree, {**fault, "steps": [last]})
    f = fns[0] if fns else None
    if f is None or f.file != last["file"] or (f.file, f.name) not in marks:
        return ""
    fs = tree.functions(f.file)
    out = min((g for g in fs if g.start <= f.start and g.end >= f.end), key=lambda g: g.start)      # a function inside another one is called through the outer one
    if out.name.count(".") or re.search(r"^\s*async def|^\s*@", out.src.split("\n")[0]):
        return ""
    job = {"mod": Path(f.file).stem, "fn": out.name, "in": last["fn"], "line": marks[f.file, f.name], "type": fault["type"], "said": fault.get("said") or "", "at": {k: str(v) for k, v in (fault.get("at") or {}).items()}, "shape": shape(out.src), "seconds": seconds}
    r = _job(root, _SHOW, job, seconds + 40)
    if not r.get("call"):
        return ""
    own = sorted({m for m in re.findall(r"\braise (\w+)\(", out.src)} & set(dir(builtins)) - {fault["type"], "Exception", "BaseException"})          # a no that the function says itself is an answer
    if own:
        return f"def check():\n    import {job['mod']}\n    try:\n        {r['call']}\n    except ({', '.join(own)},):\n        pass\n"
    return f"def check():\n    import {job['mod']}\n    {r['call']}\n"
