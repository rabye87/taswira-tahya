"""🎨 9.3 The engineer as a designer: it repairs how the app looks and how it feels under a finger, and shows before and after.

  sees       eyes.py opens the app's screens like a phone and measures them: words that can't be read, buttons smaller than a finger, what is cut, covered, too small
  repairs    a change is only this: in one rule of the app's own style, these properties get these values. No code, no new file, no address, nothing that hides
             something. What the numbers say is repaired by rules that designers use, without any AI; what the owner says in words is written by the free model,
             in the same narrow form, and measured the same way
  proves     every screen is opened again, on two widths: what was wrong is gone, nothing new is wrong, everything that could be read or pressed is still there
  shows      one picture, before and after, for the owner. Only his tap publishes it (ship.py), and his tap takes it back

The style keeps its own language: a colour is taken from the app's own list when one fits, the letters stay Cairo, the steps stay steps."""
import colorsys
import html
import json
import re

import eyes
from code_map import HOST as ADDRESS, Wrong

FILES = ("styles.css", "studio.css", "chat.css")
NEED, FINGER, SMALL = 4.5, 44, 12
# what a change may touch, and how a value may look: nothing that loads, hides, or puts words on the screen
PROPS = {"color", "background", "background-color", "border", "border-color", "border-width", "border-radius", "font-size", "font-weight", "line-height", "padding", "padding-top", "padding-bottom", "padding-left", "padding-right", "padding-inline",
         "padding-block", "margin", "margin-top", "margin-bottom", "margin-left", "margin-right", "margin-inline", "margin-block", "margin-inline-start", "margin-inline-end", "gap", "row-gap", "column-gap", "min-height", "min-width", "height", "width", "max-width",
         "box-shadow", "text-align", "align-items", "justify-content", "flex", "flex-wrap", "flex-direction", "grid-template-columns", "opacity", "white-space", "overflow-wrap", "text-overflow", "aspect-ratio", "outline", "outline-offset", "stroke-width", "transition"}
VALUE = re.compile(r"(?:#[0-9a-fA-F]{3,8}|var\(--[\w-]+\)|(?:rgba?|hsla?|calc|min|max|clamp|minmax|repeat|linear-gradient|cubic-bezier)(?=\()|-?\d*\.?\d+(?:px|rem|em|%|fr|dvh|vh|vw|s|ms|deg)?|[a-z]+(?:-[a-z]+)*|[(),/+*\s-])+")
BAD = re.compile(r"url|expression|attr|element|image|env\s*\(\s*(?!safe)|paint|none\s*;|/\*|[;{}<>\\\"'@]", re.I)
SHUT = re.compile(r"consent|#fixSheet|\.en-|\.ask\b|confirm|#toast", re.I)          # what asks for his word is never dressed up by the engineer itself
_CSS = re.compile(r"/\*.*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|[{};]", re.S)


# ------------------------------------------------------------------ the style as rules
def rules(t: str) -> list:
    """[(selector, media, start of the inside, end of the inside)] of one file"""
    out, stack, at = [], [], 0
    for m in _CSS.finditer(t):
        c = m[0]
        if c == "{":
            stack.append((re.sub(r"/\*.*?\*/", "", t[at:m.start()], flags=re.S).strip(), m.end()))
            at = m.end()
        elif c == "}":
            if stack:
                s, a = stack.pop()
                if not s.startswith("@") and not any(re.match(r"@(?:keyframes|font-face|-webkit-keyframes)", x) for x, _ in stack):
                    out.append((" ".join(s.split()), " ".join(re.sub(r"^@media\s*", "", x) for x, _ in stack if x.startswith("@media")).strip(), a, m.start()))
            at = m.end()
        elif c == ";" or c.startswith("/*"):
            if not stack or c == ";":
                at = m.end() if c == ";" else at
    return out


def same(s: str) -> str:
    """a selector, the way every writer writes it"""
    s = re.sub(r"\s*([,>+~()=:])\s*", r"\1", " ".join(s.split())).replace('"', "").replace("'", "")
    return re.sub(r"::?(before|after|placeholder)", r"::\1", s).lower()


def pairs(inside: str) -> list:
    """[(property, value, start, end)]"""
    out, at, d = [], 0, 0
    for i, c in enumerate(inside + ";"):
        d += (c == "(") - (c == ")")
        if c == ";" and d <= 0:
            m = re.match(r"\s*(?:/\*.*?\*/\s*)*(-{0,2}[\w-]+)\s*:\s*(.*?)\s*$", inside[at:i], re.S)
            if m:
                out.append((m[1].lower(), m[2], at + m.start(1), i))
            at = i + 1
    return out


class Style:
    """The app's style files, and what is changed in them"""

    def __init__(self, root):
        self.root = root
        self.old = {n: (root / n).read_text(encoding="utf-8") for n in FILES if (root / n).is_file()}
        self.text = dict(self.old)
        self.did: list = []
        self.words = " ".join([*self.old.values(), *[p.read_text(encoding="utf-8") for p in [*sorted(root.glob("*.html")), root / "app.js", *sorted((root / "js").glob("*.js"))] if p.is_file()]])

    def tokens(self, page="") -> dict:
        """the app's own colours: {"--hint": "#a6aaae"}; each of the two pages has its own list"""
        res = {}
        for n, t in self.old.items():
            for s, m, a, b in rules(t) if not page or n == page or n == "chat.css" else []:
                if s == ":root" and not m:
                    res.update({k: v for k, v, _, _ in pairs(t[a:b]) if k.startswith("--") and re.fullmatch(r"#[0-9a-fA-F]{6}", v)})
        return res

    def find(self, file, sel, media=""):
        """the last rule of that name: the one that wins"""
        w = same(sel)
        return next(((s, m, a, b) for s, m, a, b in reversed(rules(self.text.get(file, ""))) if same(s) == w and same(m) == same(media)), None)

    def read(self, file, sel, media="") -> dict:
        r = self.find(file, sel, media)
        return {k: v for k, v, _, _ in pairs(self.text[file][r[2]:r[3]])} if r else {}

    def known(self, sel: str) -> bool:
        """every name in a new selector is really used by the app: a rule for nothing changes nothing"""
        l = re.findall(r"[.#]([\w-]+)", sel)
        return bool(l) and all(re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", self.words) for n in l)

    def set(self, file, sel, props: dict, media=""):
        no = allowed(file, sel, props)
        if no:
            raise Wrong(no)
        if file not in self.text:
            raise Wrong(f"there is no style file {file}")
        unknown = [v for x in props.values() for v in re.findall(r"var\((--[\w-]+)\)", str(x)) if not any(re.search(re.escape(v) + r"\s*:", t) for t in self.old.values())]
        if unknown:
            raise Wrong(f"{unknown[0]} is not one of the app's own colours: {', '.join(self.tokens())}")
        t, r = self.text[file], self.find(file, sel, media)
        body = {k: " ".join(str(v).split()) for k, v in props.items()}
        if r is None:
            if media or not self.known(sel):
                raise Wrong(f"the style has no rule «{sel}»: use one of those that you were shown")
            self.text[file] = t.rstrip("\n") + "\n" + sel + "{" + ";".join(f"{k}:{v}" for k, v in body.items()) + "}\n"
        else:
            _, _, a, b = r
            inside = t[a:b]
            for k, v in body.items():
                l = [p for p in pairs(inside) if p[0] == k]
                if l:
                    x = l[-1]
                    keep = " !important" if "!important" in x[1] else ""
                    inside = inside[:x[2]] + f"{k}:{v}{keep}" + inside[x[3]:]
                else:
                    inside = inside.rstrip() + ("" if not inside.strip() or inside.rstrip().endswith((";", "*/")) else ";") + f"{k}:{v}"
            self.text[file] = t[:a] + inside + t[b:]
        self.did.append({"file": file, "sel": sel, "set": body, **({"media": media} if media else {})})

    def changed(self) -> dict:
        return {n: t for n, t in self.text.items() if t != self.old[n]}

    def keep(self) -> tuple:
        return dict(self.text), list(self.did)

    def back(self, k=None):
        self.text, self.did = (dict(k[0]), list(k[1])) if k else (dict(self.old), [])


def allowed(file, sel, props) -> str:
    """'' or why this change is refused, whoever wrote it"""
    if file not in FILES:
        return f"only {', '.join(FILES)} can be changed"
    if not isinstance(sel, str) or not sel.strip() or len(sel) > 260 or re.search(r"[{}@;<\\]|/\*", sel):
        return "this is not a selector"
    if SHUT.search(sel):
        return f"«{sel[:60]}» is closed: what asks the owner for his word is not changed here"
    if re.fullmatch(r"\s*(?:\*|html|body|:root)\s*", sel):
        return "a change of everything at once is not allowed: choose the rule that is wrong"
    if not isinstance(props, dict) or not props or len(props) > 8:
        return "one to eight properties for each rule"
    for k, v in props.items():
        v = str(v).strip()
        if k == "content" and v == '""' or k == "position" and v in ("relative", "absolute") and sel.endswith(("::after", "::before")) or k == "inset" and re.fullmatch(r"-\d{1,2}px(?: -?\d{1,2}px)?", v) and sel.endswith(("::after", "::before")):
            continue                                                        # a bigger place for the finger around a small button
        if k == "position" and v == "relative":
            continue
        if k not in PROPS:
            return f"«{k}» may not be changed; these may: {', '.join(sorted(PROPS))}"
        if not v or len(v) > 160 or BAD.search(v) or not VALUE.fullmatch(v):
            return f"the value «{v[:60]}» of {k} is not allowed"
        if k == "opacity" and not (re.fullmatch(r"0?\.\d+|1", v) and float(v) >= .6):
            return "nothing may be made nearly invisible"
        if k in ("height", "width", "max-width", "font-size", "min-height", "min-width") and re.match(r"-|0(?![.\d])", v):
            return "nothing may be made to disappear"
        if k == "font-size" and re.fullmatch(r"[\d.]+px", v) and not 11 <= float(v[:-2]) <= 40:
            return "letters stay between 11 and 40 px"
    return ""


# ------------------------------------------------------------------ colours
def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def _lum(c):
    f = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (x / 255 for x in c)]
    return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]


def ratio(a, b) -> float:
    x, y = _lum(_rgb(a)), _lum(_rgb(b))
    return (max(x, y) + .05) / (min(x, y) + .05)


def readable(fg, bg, need=NEED, tokens=()) -> list:
    """The nearest colours that can be read there: the app's own ones first, then the same colour a little lighter or darker"""
    far = lambda a, b: sum((x - y) ** 2 for x, y in zip(_rgb(a), _rgb(b)))  # noqa: E731
    own = sorted((far(fg, v), f"var({k})") for k, v in dict(tokens).items() if ratio(v, bg) >= need + .05 and not re.search(r"bg|card|line|ink|acc", k))
    h, l, s = colorsys.rgb_to_hls(*[x / 255 for x in _rgb(fg)])
    up, near = _lum(_rgb(bg)) < .18, ""
    for i in range(1, 100):
        l2 = l + i / 100 if up else l - i / 100
        if not 0 <= l2 <= 1:
            break
        c = "#" + "".join(f"{round(x * 255):02x}" for x in colorsys.hls_to_rgb(h, l2, s))
        if ratio(c, bg) >= need + .1:
            near = c
            break
    res = [v for d, v in own[:1] if d < 14000] + [near] * bool(near)
    return list(dict.fromkeys(res)) or ["var(--fg)"]


# ------------------------------------------------------------------ what designers do about it, without any AI
def _sel(g) -> str:
    """a selector for the thing itself, from the way to it, without its place in the page"""
    a = g["at"].split(" > ")[-1]
    m = re.findall(r"\.[\w-]+|#[\w-]+", a)
    if m:
        return m[0] if m[0][0] == "#" else "".join(m)
    p = re.findall(r"\.[\w-]+|#[\w-]+", g["at"].split(" > ")[0])
    return f"{p[0]} {re.match(r'[a-z0-9]+', a)[0]}" if p else ""


def ways(g: dict, style: Style) -> list:
    """[[(file, selector, media, {property: value})]]: the ways to repair one thing, the best first"""
    r = g.get("rule") or {}
    page = "studio.css" if any(n == x and p == "studio.html" for x in g["screens"] for n, p, _, _ in eyes.SCREENS) else "styles.css"
    f, s, m, tok = r.get("file") or "", r.get("sel") or "", r.get("media") or "", style.tokens(page)
    wide = re.fullmatch(r"\s*(?:button|input|small|select|textarea|a|b|p|i|\*|body|html|,|\s)+\s*", s) or r.get("val") in ("inherit", "") or not s      # the rule of everything: a rule for this one alone
    own = _sel(g)
    if f not in FILES:
        f = next((n for n, t in style.old.items() if own and re.search(re.escape(re.findall(r"[.#][\w-]+", own)[0]) + r"(?![\w-])", t)), page)
    at = (f, own, "") if wide else (f, s, m)
    if not f or not at[1]:
        return []
    k = g["kind"]
    if k == "small":
        return [[(*at, {"font-size": f"{SMALL}px"})]]
    if k == "zoom":
        return [[(*at, {"font-size": "16px"})]]
    if k == "contrast":
        q = g.get("fade") or {}
        if q.get("file") in FILES and q.get("sel") and g.get("op", 1) < .95 and ratio(g["fg"], g["bg"]) > 1:
            return [[(q["file"], q["sel"], q.get("media") or "", {"opacity": "1"})]]
        if g.get("ph"):
            return [[(f, (own if wide else s) + "::placeholder", "", {"color": c, "opacity": "1"})] for c in readable(g["fg"], g["bg"], g["need"], tok)]
        l = [[(*at, {"color": c})] for c in readable(g["fg"], g["bg"], g["need"], tok)]
        return l
    if k == "finger":
        have, box = style.read(*at) if not wide else {}, {}
        for p, n in (("height", g["h"]), ("width", g["w"])):
            if n < 39.5 or p in have and have.get("height") == have.get("width"):
                q = p if re.fullmatch(r"\d+px", have.get(p, "")) else f"min-{p}"
                box[q] = f"{FINGER}px"
        if g["at"].split(" > ")[-1].startswith("input") or re.search(r"input|checkbox|radio", at[1]):          # a giant tick is ugly: that needs another idea
            return []
        dx, dy = max(0, -(-(FINGER - g["w"]) // 2)), max(0, -(-(FINGER - g["h"]) // 2))
        out = [[(*at, box)]]
        if "," not in at[1] and "::" not in at[1]:
            out.append([(at[0], at[1], at[2], {"position": "relative"}), (at[0], at[1] + "::after", "", {"content": '""', "position": "absolute", "inset": f"-{dy}px -{dx}px"})])
        return out[::-1] if 0 < g.get("row", 0) < FINGER else out              # beside others that are lower: only the place for the finger grows, the row stays even
    if k == "wide":
        return [[(*at, {"max-width": "100%", "min-width": "auto"} if r.get("prop") == "min-width" else {"width": "auto", "max-width": "100%"})]]
    if k == "cut":
        return [[(*(at if not wide else (f, own, "")), {"white-space": "normal", "overflow-wrap": "anywhere"})]]
    return []


def score(l: list) -> float:
    return sum(eyes.WEIGHT[x["kind"]] for x in l)


def _bad(x) -> float:
    """how wrong it is, in its own unit: more is worse"""
    k = x["kind"]
    return -x.get("k", 0) / .3 if k == "contrast" else -x.get("px", 0) / .5 if k in ("small", "zoom") else -min(x.get("w", 0), x.get("h", 0)) / 3 if k == "finger" else x.get("px", 0) / 8 if k in ("cut", "wide") else 0


def fresh(before: list, after: list) -> list:
    """what is wrong afterwards and wasn't before, or is clearly worse than it was"""
    was, out = {}, []
    for x in before:
        was.setdefault((x.get("screen"), x["kind"], x["at"]), []).append(_bad(x))
    for l in was.values():
        l.sort()
    for x in sorted(after, key=_bad, reverse=True):
        l = was.get((x.get("screen"), x["kind"], x["at"]))
        if not l or l.pop() + 1 < _bad(x):
            out.append(x)
    return out


def lost(before: dict, after: dict) -> str:
    """'' when everything that could be read and pressed is still there, on every screen"""
    for n, b in before["screens"].items():
        a = after["screens"].get(n)
        if a is None:
            return f"the screen «{n}» doesn't open any more"
        if a["words"] < b["words"] or a["acts"] < b["acts"]:
            return f"on the screen «{n}» something can't be read or pressed any more ({b['words']} texts and {b['acts']} buttons before, {a['words']} and {a['acts']} now)"
        flat = next((k for k, v in (b.get("shape") or {}).items() if v >= 1.3 and (a.get("shape") or {}).get(k, v) < min(1.2, v)), "")
        if flat:
            return f"on the screen «{n}» the button «{flat.split('|')[-1]}» ({flat.split('|')[0]}) has nearly the colour of what it lies on now: nobody sees that it is a button"
        if a["tall"] > b["tall"] * 1.12 + 40:
            return f"the screen «{n}» became much longer ({b['tall']} px, now {a['tall']})"
    return ""


def look(eye, style: Style, screens=None, pictures=False, width=eyes.W) -> dict:
    for e in eye if isinstance(eye, list) else [eye]:
        e.over = style.changed()
    return eyes.walk(eye, screens, pictures, width)


def groom(eye, style: Style, before: dict, on=lambda t: None, stop=lambda: False, most=14) -> dict:
    """The round without any AI: the worst first; for each one the first way that takes it away and breaks nothing is kept
    → {did: [{kind, n, sel, screens}], left: [...]}"""
    done, left, now = [], [], before["all"]
    for g in eyes.group(now)[:most * 2]:
        if stop() or len(done) >= most:
            break
        names = sorted(set(g["screens"]))
        was = [x for x in now if x.get("screen") in names]
        good = None
        for w in ways(g, style):
            k = style.keep()
            try:
                for f, s, m, p in w:
                    style.set(f, s, p, m)
            except Wrong:
                style.back(k)
                continue
            r = look(eye, style, names)
            new = fresh(was, r["all"])
            gone = sum(x["kind"] == g["kind"] and x["at"] in g["ats"] for x in was) - sum(x["kind"] == g["kind"] and x["at"] in g["ats"] for x in r["all"])
            if gone > 0 and not new and not lost({"screens": {n: before["screens"][n] for n in names}}, r):
                good = r
                break
            style.back(k)
        if good:
            now = [x for x in now if x.get("screen") not in names] + good["all"]
            done.append({"kind": g["kind"], "n": g["n"], "ats": g["ats"], "sel": style.did[-1]["sel"], "screens": names, "t": g["t"]})
            on(f"صلّح {len(done)}")
        else:
            left.append({x: g.get(x) for x in ("kind", "n", "at", "t", "screens")})
    return {"did": done, "left": left}


def prove(eye, style: Style, before: dict, narrow: dict) -> tuple:
    """Every screen again, on both widths → ('' or why not, the measures after)"""
    after = look(eye, style, pictures=True)
    thin = look(eye, style, width=eyes.NARROW)
    for b, a, n in ((before, after, eyes.W), (narrow, thin, eyes.NARROW)):
        new = fresh(b["all"], a["all"])
        if new:
            x = new[0]
            return f"at {n} px wide something new is wrong on the screen «{x['screen']}»: {x['kind']} at {x['at']} «{x['t'][:30]}»", after
        no = lost(b, a)
        if no:
            return f"at {n} px wide: {no}", after
    return "", after


# ------------------------------------------------------------------ the picture for him
def picture(eye, before: dict, after: dict, names: dict, most=3) -> bytes:
    """Before and after side by side, the screens where most changed: drawn by the same browser, in Cairo"""
    from PIL import Image, ImageChops
    import base64
    import io
    l = []
    for n, b in before["screens"].items():
        a = after["screens"].get(n)
        if a and a.get("shot") and b.get("shot"):
            x, y = (Image.open(io.BytesIO(z["shot"])).convert("L").resize((195, 422)) for z in (b, a))
            d = ImageChops.difference(x, y).point(lambda v: 255 if v > 14 else 0)
            l.append((len(b["out"]) - len(a["out"]), sum(d.histogram()[255:]), n))
    l = [n for _, k, n in sorted(l, reverse=True) if k > 12][:most]
    eye = eye[0] if isinstance(eye, list) else eye
    if not l:
        return b""
    im = lambda b: "data:image/jpeg;base64," + base64.b64encode(b).decode()  # noqa: E731
    rows = "".join(f"<section><h2>{html.escape(names.get(n, n))}</h2><div><figure><figcaption>قبل</figcaption><img src='{im(before['screens'][n]['shot'])}'></figure><figure class=n><figcaption>بعد</figcaption><img src='{im(after['screens'][n]['shot'])}'></figure></div></section>" for n in l)
    eye.over = {"_ba.html": "<!doctype html><html dir=rtl lang=ar><meta charset=utf-8><style>@font-face{font-family:Cairo;src:url(fonts/Cairo.woff2);font-weight:200 1000}*{box-sizing:border-box}body{margin:0;background:#0b0b0c;color:#f1f1f1;font:700 17px/1.6 Cairo;width:"
                + f"{len(l) * 620 + 20}px" + ";display:flex;gap:20px;padding:20px}section{width:580px}h2{font-size:22px;margin:0 0 10px}div{display:flex;gap:14px}figure{margin:0;flex:1}figcaption{padding:4px 0 8px;color:#a6aaae}.n figcaption{color:#f2b33d}img{width:100%;border-radius:18px;border:1px solid #333537;display:block}.n img{border-color:#f2b33d}</style>" + rows}
    eye.size(len(l) * 620 + 20, 760, 1.5)
    eye.send("Page.navigate", {"url": eyes.HOST + "_ba.html"}, 25)
    eye.settle(10, .8)
    out = eye.shot(86)
    eye.over = {}
    eye.size(eyes.W)
    return out


# ------------------------------------------------------------------ what he says in words
TEXT_IN = re.compile(r"index\.html|studio\.html|app\.js|js/(?!server|engineer|keys|renew|remote|db)[\w-]+\.js")
PLAIN = re.compile(r"[\w\s.,:;!?؟،؛«»()/%+…ـً-ْ-]{2,90}")
CLOSED = re.compile(r"إذن|موافق|نوافق|تمسح|تفسخ|امسح|افسخ|مفتاح|كلمة السر|ننشرو|سرفار|خصوص|شروط|بلاش")          # words that ask, warn or promise stay as they were written


def reword(style, texts: dict, old: str, new: str, page=""):
    """One text of the app gets other words. texts: {file: its text}. It has to stand there once, whole, between quotes or tags; page: where he looks, when it stands
    in other files too"""
    old, new = " ".join(str(old).split()), " ".join(str(new).split())
    if not PLAIN.fullmatch(old) or not PLAIN.fullmatch(new) or len(new) > max(24, 2 * len(old)):
        raise Wrong("only plain words can take the place of plain words, and not much longer ones")
    if ADDRESS.search(new) or "//" in new or re.search(r"\d{5}", re.sub(r"\s", "", new)):
        raise Wrong("no address and no number of anybody comes into the words of the app")
    if CLOSED.search(old) or CLOSED.search(new):
        raise Wrong("words that ask for permission, warn or promise something are not changed here")
    hit = [(n, m) for n, t in texts.items() for m in re.finditer(r"(?<=[\"'`>])" + re.escape(old) + r"(?=[\"'`<])", t)]
    if len(hit) > 1 and len([h for h in hit if h[0] == page]) == 1:
        hit = [h for h in hit if h[0] == page]
    if len(hit) != 1:
        raise Wrong(f"«{old}» stands {len(hit)} times in the app: it can only be changed where it stands once")
    n, m = hit[0]
    style.old.setdefault(n, texts[n])
    t = style.text.get(n, texts[n])
    i = t.find(old, max(0, m.start() - 400)) if t != texts[n] else m.start()
    style.text[n] = t[:i] + new + t[i + len(old):]
    style.did.append({"file": n, "old": old, "new": new})


def app_texts(root) -> dict:
    return {n: (root / n).read_text(encoding="utf-8") for n in ["index.html", "studio.html", "app.js", *[f"js/{p.name}" for p in sorted((root / "js").glob("*.js"))]] if TEXT_IN.fullmatch(n) and (root / n).is_file()}


def replay(old: dict, did: list) -> dict:
    """The same small changes made again on the files as they were → {file: text}. What is published has to be exactly this (ship.py)"""
    s = Style.__new__(Style)
    s.root, s.old, s.text, s.did, s.words = None, dict(old), dict(old), [], " ".join(old.values()) + " " + " ".join(re.sub(r"[.#]", " ", x.get("sel", "")) for x in did)
    for x in did:
        if "sel" in x:
            s.set(x["file"], x["sel"], x["set"], x.get("media", ""))
        else:
            if not TEXT_IN.fullmatch(x["file"]):
                raise Wrong(x["file"] + " is closed")
            reword(s, {x["file"]: s.text[x["file"]]}, x["old"], x["new"])
    return s.changed()


WHICH = """The owner of a phone app (Tunisian Arabic, dark, one gold colour) says about its look: «{words}»
These are its screens, each with some of the words that stand on it:
{screens}
Which one or two screens does he mean? If he means the whole app, take the one where it shows best.
Answer with JSON only: {{"screens": ["name"], "what": "in English, one sentence: what he wants to be different"}}"""

WRITE = """You are a careful product designer. The owner of a phone app says: «{words}»
In English: {what}

The app is in Tunisian Arabic, right to left, 390 px wide, dark, with one gold colour. This is the screen «{screen}», from top to bottom.
part | its words | left,top,width,height | letters px/weight colour (* = can be pressed)
{parts}

The rules of the style that these parts obey, as FILE | SELECTOR | what it says:
{rules}

The app's own colours: {tokens}
{crit}
Do what he asks with the FEWEST changes. Rules of the work:
- change only properties of rules like these. Take the selector exactly as it is written above, or a more exact one made of the same names.
- take the app's own colours as var(--name), sizes that fit the ones around (steps of 2 or 4 px), things to press at least 44 px high, letters at least 12 px.
- nothing is hidden, nothing is moved out of the page, no new fonts, no pictures, no position, no display.
- if he asks for other words on the screen, use "texts": the old words exactly as they stand, and the new ones.
{again}
Answer with JSON only:
{{"why": "in simple Tunisian Arabic, Arabic letters, at most 14 words: what he will see now", "changes": [{{"file": "styles.css", "selector": ".x", "set": {{"padding": "12px"}}}}], "texts": [{{"old": "..", "new": ".."}}]}}"""

JUDGE = """You are a strict senior designer. The owner of a phone app asked: «{words}» ({what})
Picture 1 is the screen before, picture 2 is the same screen after the change. Compare them.
Answer with JSON only: {{"done": true if what he asked is really visible in picture 2, "better": true if picture 2 is at least as good to look at and to use (nothing crowded, broken, uneven or too big), "why": "one short English sentence"}}"""

CRITIC = """You are a senior product designer who reviews a phone app in Tunisian Arabic (right to left, dark, one gold colour, letters in Cairo). It makes videos with AI; its users are not technical.
The pictures are these screens, in this order: {names}.
The measures (contrast, size of buttons, small letters) are already checked by a program: don't speak of them. Look at what a program can't see: what the eye meets first and whether it is what the person came for, too many things of the same weight, uneven spaces, things that belong together and stand apart, words that a person wouldn't understand, a next step that isn't clear.
Name at most three things, only what you really see, the most useful first. Each one has to be small: a change of sizes, spaces, colours, weights, or a few words. No new functions.
Answer with JSON only: {{"ideas": [{{"screen": "one of the names", "see": "what is wrong, in simple Tunisian Arabic, at most 16 words", "do": "what to change, in simple Tunisian Arabic, at most 16 words"}}]}}"""


def _json(t):
    t = re.sub(r"<think>.*?</think>|<\|channel>.*?<channel\|>", "", t or "", flags=re.S)
    t = t[t.find("{"): t.rfind("}") + 1]
    for i in [None, *[m.start() for m in re.finditer(r"\}", t)][:60]]:           # a small model closes one bracket too many, now and then
        try:
            d = json.loads(t if i is None else t[:i] + t[i + 1:])
            return d if isinstance(d, dict) else {}
        except ValueError:
            continue
    return {}


def shown(o: dict, rules=11000) -> tuple:
    p = "\n".join(f"{x['at']}{'*' if x['act'] else ''} | {x['t']} | {','.join(map(str, x['box']))} | {x['px']:g}/{x['w']} {x['fg']}" for x in o["parts"])[:7500]
    l, room = [], rules
    for r in o["rules"]:
        t = f"{r['f']} | {r['s'][:200]} | {r['d']}" + (f" | only {r['m']}" if r["m"] else "")
        if not SHUT.search(r["s"]) and room > len(t):
            l.append(t)
            room -= len(t)
    return p, "\n".join(l)


def wish(eye, style: Style, words: str, ask, see, before: dict, narrow: dict, on=lambda t: None, stop=lambda: False, tries=4, texts=None, anywhere=False) -> dict:
    """What he said, done in the narrow form, and measured like everything → {ok, why, screens, seen, after, tried}"""
    one, r = eye[0] if isinstance(eye, list) else eye, {"ok": False, "why": "", "screens": [], "seen": None, "tried": [], "after": None}
    on("يفهم شنوّة تحب")
    scr = "\n".join(f"{n} ({nice}): " + " / ".join(dict.fromkeys(t.split("|", 1)[1] for t in before["screens"][n]["told"][:14] if t.split("|", 1)[1]))[:260] for n, _, _, nice in eyes.SCREENS if n in before["screens"])
    d = _json(ask(WHICH.format(words=words, screens=scr), 300))
    r["screens"] = [n for n in d.get("screens") or [] if n in before["screens"]][:2] or ["home"]
    what, again, name = str(d.get("what") or "")[:300], "", r["screens"][0]
    page, steps = next((p, s) for n, p, s, _ in eyes.SCREENS if n == name)
    one.over = {}
    one.size(eyes.W)
    one.go(page, steps)
    parts, rl = shown(one.js(eyes.OUTLINE, 40))
    tok = ", ".join(f"{k} {v}" for k, v in style.tokens("studio.css" if page == "studio.html" else "styles.css").items())
    for i in range(tries):
        if stop():
            return r
        on("يرسم التبديل" if not i else "يعاود: الأولى ما عجبتوش")
        a = _json(ask(WRITE.format(words=words, what=what, screen=name, parts=parts, rules=rl, tokens=tok, crit="", again=f"\nYour last answer was refused: {again}\nTry another way.\n" if again else ""), 1400))
        style.back()
        try:
            ch, tx = a.get("changes") or [], a.get("texts") or []
            if not isinstance(ch, list) or not isinstance(tx, list) or not ch and not tx or len(ch) > 8 or len(tx) > 4:
                raise Wrong("one to eight changes, as the JSON says")
            for c in ch:
                style.set(str(c.get("file")), str(c.get("selector")), c.get("set"), "")
            for c in tx:
                reword(style, texts or {}, c.get("old", ""), c.get("new", ""), page)
            on("يقيس الشاشات الكل من جديد")
            no, after = prove(eye, style, before, narrow)
            if no:
                raise Wrong(no)
            if not any(differ(before["screens"][n]["shot"], after["screens"][n]["shot"]) for n in (before["screens"] if anywhere else r["screens"]) if n in after["screens"]):
                raise Wrong("nothing changed on this screen: another rule is stronger, take a more exact selector")
            if see:
                on("يشوف التصويرة قبل وبعد")
                v = _json(see(JUDGE.format(words=words, what=what), [before["screens"][name]["shot"], after["screens"][name]["shot"]]))
                r["seen"] = bool(v.get("done") is True and v.get("better") is True) if v else None
                if v and not r["seen"] and i < tries - 1:
                    raise Wrong("a designer looked at the pictures before and after: " + str(v.get("why"))[:240])
            r.update(ok=True, why=" ".join(str(a.get("why") or "").split())[:240], after=after)
            return r
        except (Wrong, AttributeError) as e:
            again = str(e)[:500]
            r["tried"].append(again)
    style.back()
    return r


def differ(a: bytes, b: bytes) -> int:
    """how many points of two pictures are not the same"""
    import io

    from PIL import Image, ImageChops
    x, y = (Image.open(io.BytesIO(z)).convert("L").resize((390, 844)) for z in (a, b))
    return sum(ImageChops.difference(x, y).point(lambda v: 255 if v > 12 else 0).histogram()[255:])


def critic(before: dict, see) -> list:
    """What only an eye sees, on four screens → [{screen, see, do}] in his language: ideas, nothing is changed"""
    n = [x for x in ("home", "talk", "studio", "settings") if x in before["screens"]]
    d = _json(see(CRITIC.format(names=", ".join(n)), [before["screens"][x]["shot"] for x in n])) if see else {}
    ar = lambda t: re.sub(r"\s+", " ", str(t or "")).strip()[:150]  # noqa: E731
    return [{"screen": x["screen"], "see": ar(x.get("see")), "do": ar(x.get("do"))} for x in (d.get("ideas") or []) if isinstance(x, dict) and x.get("screen") in n and re.search(r"[؀-ۿ]{2}", ar(x.get("do"))) and not re.search(r"https?:|www\.|@", ar(x.get("see")) + ar(x.get("do")))][:3]


# ------------------------------------------------------------------ for the release and for the one who reads
def newer(sw: str) -> str:
    """The phones keep one whole version of the app: a change of its look gets a number of its own behind the version's («9.3» → «9.3.00.1»), and every phone
    brings it. The page only looks at the beginning, so it stays the same version for it"""
    def up(m):
        v = re.fullmatch(r"(.+\.00\.)(\d+)", m[1])
        return f'const VERSION = "v{v[1]}{int(v[2]) + 1}"' if v else f'const VERSION = "v{m[1]}.00.1"'
    t, n = re.subn(r'const VERSION = "v(\d+(?:\.\d+){1,5})"', up, sw, count=1)
    if n != 1:
        raise Wrong("the app's version is not where it was")
    return t


def lines(t: str, name: str) -> list:
    """the style with one rule on each line, so that a change can be read"""
    return [x + "\n" for x in re.sub(r"\}(?!\n)", "}\n", t).split("\n")] if name.endswith(".css") else t.splitlines(True)


def count(n: int, one: str, few: str) -> str:
    """12 شاشة, 5 شاشات"""
    return f"{n} {few if 2 < n < 11 else one}"


def told(style_did: list, did: list, names: dict) -> str:
    """what changes, in his words"""
    s = list(dict.fromkeys(n for x in did for n in x["screens"]))
    w = {"finger": "الأزرار الصغار ولّاو قدّ الصبع", "small": "الكتابة الصغيرة ولّات 12", "contrast": "الكتابة الباهتة ولّات تتقرا", "zoom": "الآيفون ما عادش يكبّر الصفحة كي تكتب", "cut": "الكتابة المقصوصة تبان الكل", "wide": "الصفحة ما عادش تتحرّك على جنب"}
    return "، ".join(w[k] for k in dict.fromkeys(x["kind"] for x in did) if k in w) + f". في {count(len(s), 'شاشة', 'شاشات')}: " + "، ".join(names[n] for n in s[:5]) + (" وغيرهم." if len(s) > 5 else ".")
