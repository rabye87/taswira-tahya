"""🧪 8.0 the inventor's other half (js/forge.js is the first one): the AI writes a new effect, a new passage or a new colour as a small drawing
program for the phone's own graphics chip. Nothing of it runs here: it is read (no endless work, no name that it has no business with), and the phone
reads it again, tries it on a picture, measures it, and shows it to the person before anything is kept.
Beside it, the owner's wishes that the app can't do yet: each one becomes a 🧱 proposal of the team, once, and counts how often it was asked."""
import re
import time

KINDS = ("fx", "pass", "tone")
HOW = """You invent visual effects for a video editor on a phone, like the ones people love in CapCut and TikTok. You write each one as ONE GLSL ES 3.00 function that the editor calls for every point of the picture.

{sign}

These exist already, use them freely (and declare nothing with their names):
vec3 tex(vec2 u)   the colour of the picture at u (outside 0-1 it is mirrored){both}
float hash(vec2), float noise(vec2) (0-1, smooth), float fbm(vec2) (0-1, clouds), float lum(vec3), mat2 rot(float), vec3 hsv(float h, float s, float v)
uR  the size of the picture in points (vec2; uR.x / uR.y is its shape, mostly tall 9:16)
uS  how strong the person wants it, 0-1 (0.6 is usual): everything the effect does grows with it

Rules, a program that breaks one is thrown away:
- only the function and, before it, small helper functions or const values of your own. No main, uniform, in, out, inout, texture, struct, #define, while, do, discard, arrays with a size that isn't written.
- loops only like: for (int i = 0; i < 8; i++) {{ ... }} with the number written, never change i inside; at most 4 loops, at most 24 turns each, and call tex at most 20 times in all: it runs on a cheap phone.
- plain ASCII, every number a float (1. not 1), no division that can be by zero, no pow or sqrt of something that can be negative.
- the person and the picture stay readable: it is an effect on a video, not a wallpaper. Nothing flashes faster than 3 times a second.
- {last}"""
SIGN = {"fx": ("Its form:  vec3 fx(vec2 uv, float t) {{ ... return colour; }}   uv: the place, 0-1, (0,0) top left. t: seconds since the effect began, it goes on without end and without a jump.",
               "", "it MOVES with t, in a way that has a meaning (it breathes, flows, sweeps, sparkles), and in every second it can be seen well."),
        "tone": ("Its form:  vec3 fx(vec2 uv, float t) {{ ... return colour; }}   uv: the place, 0-1, (0,0) top left. It is a COLOUR STYLE, like the filters of a photo app: it changes the colours and the light of the picture, not where things are.",
                 "", "skin stays beautiful, dark parts keep their detail; a rich, clear style, not a flat tint."),
        "pass": ("It is a PASSAGE from one clip to the next. Its form:  vec3 fx(vec2 uv, float p) {{ ... return colour; }}   uv: the place, 0-1, (0,0) top left. p: 0 at the start (exactly the picture before) to 1 at the end (exactly the picture after); it lasts half a second.",
                 "\nvec3 from(vec2 u), vec3 to(vec2 u)   the picture before and the picture after (tex is the one after)", "at p = 0. it returns exactly from(uv), at p = 1. exactly to(uv): multiply every shift and every light by something that is zero at both ends, like sin(p * 3.14159).")}
SAMPLE = {"fx": """An example of the way it is written, for «سحر ذهبي»:
//= name: غبرة ذهب
//= say: غبرة ذهب تطلع بالشويّة والضوّ يدفى
vec3 fx(vec2 uv, float t) {
  float A = uR.x / uR.y; vec3 c = tex(uv);
  c = mix(c, vec3(1.0, 0.78, 0.36) * (lum(c) * 1.25 + 0.04), 0.35 * uS);
  for (int k = 0; k < 3; k++) {
    float z = float(k); vec2 q = vec2(uv.x * A, uv.y) * (8. + z * 6.) + vec2(sin(t * 0.4 + z) * 0.6, t * (0.5 + z * 0.3));
    vec2 i = floor(q), f = fract(q) - 0.5; float h = hash(i + z * 17.);
    vec2 d = f - (vec2(hash(i + 3.), hash(i + 9.)) - 0.5) * 0.6;
    c += vec3(1., 0.85, 0.5) * smoothstep(0.14, 0., length(d)) * step(0.6, h) * (0.5 + 0.5 * sin(t * 2. + h * 40.)) * uS * 1.3;
  }
  return c;
}""", "pass": """An example of the way it is written, for «ضوّ»:
//= name: لمعة ضوّ
//= say: خطّ ضوّ يتعدّى ويجيب التصويرة الجديدة
vec3 fx(vec2 uv, float p) {
  float x = uv.x + (uv.y - 0.5) * 0.3, e = p * 1.6 - 0.3, m = smoothstep(e, e - 0.12, x), k = sin(p * 3.14159);
  vec2 push = vec2(0.08 * k * (1. - m), 0.);
  return mix(from(uv + push), to(uv - push), m) + vec3(1., 0.9, 0.7) * smoothstep(0.16, 0., abs(x - e + 0.06)) * k * 1.4;
}"""}
SAMPLE["tone"] = """An example of the way it is written, for «صيف»:
//= name: صيف
//= say: ألوان دافية والسماء أزرق
vec3 fx(vec2 uv, float t) {
  vec3 c = tex(uv); float l = lum(c);
  c = mix(vec3(l), c, 1. + 0.35 * uS); c = mix(c, c * vec3(1.1, 1.02, 0.9) + vec3(0.03, 0.015, 0.), uS);
  c += vec3(0., 0.03, 0.08) * (1. - smoothstep(0., 0.45, l)) * uS;
  return mix(c, smoothstep(vec3(0.), vec3(1.), c), 0.4 * uS);
}"""
ASK = """{how}

{sample}

The person asked for (Tunisian Arabic, French or English): «{order}»{like}
Invent {n} DIFFERENT answers to it, each one with its own idea{wild}. For each: the line //= name: (2 or 3 words, Tunisian Arabic, Arabic letters), the line //= say: (what one sees, at most 10 words, Tunisian Arabic, Arabic letters), then its program. Answer with that only."""
AGAIN = """{how}

This one was written for «{order}» and it does not work: {why}
{code}

Write it again, right, with the same idea and the same two lines //= name: and //= say: before it. Answer with that only."""
BAD = re.compile(r"\b(?:while|do|goto|discard|uniform|layout|sampler\w*|texture\w*|texel\w*|image\w*|gl_\w+|out|inout|in|varying|attribute|buffer|struct|main|precision|invariant|uA|uB|o_|asm|atomic\w*)\b")
FOR = re.compile(r"\bfor\s*\(\s*int\s+(\w+)\s*=\s*(\d+)\s*;\s*\1\s*<=?\s*(\d+)\s*;\s*(?:\1\s*\+\+|\+\+\s*\1|\1\s*\+=\s*[1-9]\d*)\s*\)")


def clean(code) -> str:
    return re.sub(r"/\*[\s\S]*?\*/|//[^\n]*", " ", str(code or "")).strip()


def _body(c: str, at: int) -> str:
    """what a loop that ends its head at `at` does: a block, or the one sentence after it (with the blocks in it)"""
    deep = 0
    for n in range(at, len(c)):
        deep += (c[n] in "({") - (c[n] in ")}")
        if deep < 0 or not deep and c[n] in ";}":
            return c[at:n + 1]
    return c[at:]


def check(code) -> str:
    """"" when the phone may be given it, else why not: the same rules as js/forge.js, which looks again"""
    c = clean(code)
    if not 30 <= len(c) <= 5000:
        return "size"
    if re.search(r"/[*/]", c) or re.search(r"[^\x20-\x7e\s]", c) or re.search(r"[#\\`$@\"']", c):
        return "signs"
    m = BAD.search(c)
    if m:
        return "the word " + m[0] + " is not allowed"
    if not re.search(r"\bvec3\s+fx\s*\(\s*vec2\s+uv\s*,\s*float\s+[tp]\s*\)\s*\{", c):
        return "no function vec3 fx(vec2 uv, float t)"
    ok, turns = FOR.findall(c), 1
    for _, _, n in ok:
        turns *= max(1, int(n[:6]))
    if len(ok) != len(re.findall(r"\bfor\b", c)):
        return "loops only like for (int i = 0; i < 8; i++)"
    if len(ok) > 4 or turns > 900:
        return "too much work"
    for m in FOR.finditer(c):                                          # a counter that its own loop changes may never arrive
        i = m[1]
        if re.search(rf"\b{i}\s*(?:[-+*/%&|^]?=(?!=)|<<=|>>=|--|\+\+)|(?:--|\+\+)\s*{i}\b", _body(c, m.end())):
            return "the loop changes its own " + i
    deep = 0
    for x in c:
        deep += (x == "{") - (x == "}")
        if deep < 0:
            return "braces"
    return "braces" if deep else ""


def read(t: str):
    """an answer of the AI -> {"items": [{n, say, gl}]} or None"""
    t = re.sub(r"<think>.*?</think>|<\|channel>.*?<channel\|>|```\w*", "", t or "", flags=re.S)
    out = []
    for b in re.split(r"(?m)^\s*//=\s*name\s*:", t)[1:]:
        name, _, rest = b.partition("\n")
        m = re.search(r"(?m)^\s*//=\s*say\s*:(.*)$", rest)
        code = clean(rest)
        line = lambda s, n: re.sub(r"[^\w\s،.!؟-]", "", re.sub(r"\s+", " ", s)).strip()[:n]  # noqa: E731
        if line(name, 34) and code:
            out.append({"n": line(name, 34), "say": line(m[1], 90) if m else "", "gl": code[:5001]})
    return {"items": out} if out else None


def invent(ask, order: str, kind="fx", like=(), n=3) -> list:
    """ask(parts, tokens, read) -> dict or None. The ones that pass the reader; a wrong one is written again once."""
    kind = kind if kind in KINDS else "fx"
    sign, both, last = SIGN[kind]
    how = HOW.format(sign=sign.replace("{{", "{").replace("}}", "}"), both=both, last=last)
    order = re.sub(r"[«»]", "", order).strip()[:300]
    liked = f"\nWhat this person liked before (their taste, not to be copied): {', '.join(str(x)[:34] for x in list(like)[:6])}." if like else ""
    r = ask([{"text": ASK.replace("{how}", how).replace("{sample}", SAMPLE[kind]).replace("{order}", order or "something new and beautiful, surprise them").replace("{like}", liked).replace("{n}", str(n))
              .replace("{wild}", ", the last one daring, something nobody has seen" if n > 1 else "")}], 6000, read)
    good, bad = [], []
    for x in (r or {}).get("items", [])[:n + 1]:
        why = check(x["gl"])
        (bad if why else good).append({**x, "why": why} if why else x)
    if bad and len(good) < 2:
        x = bad[0]
        g = again(ask, order, kind, x["gl"], x["why"])
        good += [g] if g else []
    return good


def again(ask, order: str, kind: str, code: str, why: str):
    """one program that the phone couldn't use, written again; None when it is still wrong"""
    kind = kind if kind in KINDS else "fx"
    sign, both, last = SIGN[kind]
    how = HOW.format(sign=sign.replace("{{", "{").replace("}}", "}"), both=both, last=last)
    r = ask([{"text": AGAIN.replace("{how}", how).replace("{order}", re.sub(r"[«»]", "", order)[:300]).replace("{why}", re.sub(r"[^\x20-\x7e\n]", "", why)[:500]).replace("{code}", clean(code)[:5000])}], 3000, read)
    l = [x for x in (r or {}).get("items", []) if not check(x["gl"])]
    return l[0] if l else None


# ------------------------------------------------------------------ 🧱 what was asked and doesn't exist yet
_bare = lambda t: re.sub(r"[^\w]+", " ", re.sub(r"[\u064B-\u0652\u0640]", "", str(t)).translate(str.maketrans("أإآىة", "ااايه"))).strip().lower()  # noqa: E731


def wish(db, text: str, near="") -> dict:
    """The owner asked for something that the app can't do: one 🧱 proposal of the team per wish, that says how often it was asked. -> {n, times}"""
    import contractors as C
    text = re.sub(r"\s+", " ", str(text)).strip()[:160]
    words = set(_bare(text).split())
    if len(text) < 4 or not words:
        return {}
    with C._L:
        d = C.load(db)
        for p in d["proposals"].values():
            w = set(p.get("words") or [])
            if p.get("src") == "wish" and p.get("state") != "no" and w and len(w & words) / len(w | words) >= .6:
                p["times"] = p.get("times", 1) + 1
                p["t"] = p["t"] if p.get("state") != "waiting" else time.time()
                C.save(db, d)
                return {"n": p["n"], "times": p["times"]}
        if sum(1 for p in d["proposals"].values() if p.get("src") == "wish" and p.get("state") == "waiting") >= 30:
            return {}
    p = C._save_props(db, [{"kind": "build", "title": text[:120], "why": "طلبتها إنت من المساعد، ومازالت ما هيش في المنصّة." + (f" توّا عملنا في بلاصتها: {str(near)[:80]}." if near else ""), "how": "تتبنى كي تقول موافق.", "words": sorted(words)[:24], "times": 1}], "wish")[0]
    C._log_safe(db, "🧱", f"طلب جديد في قائمة البناء: {text[:80]}")
    return {"n": p["n"], "times": 1}
