"""👁️ 9.3 The engineer's eyes: it opens the app the way a phone does, walks through its screens, and measures them.

The app's files are read from a folder (the version that is looked at, with a change on top of it or not) and given to the browser of surf.py, in its cage: nothing
of it comes from the network and nothing goes there, not to this server either. So a change is seen before anybody publishes it, and nobody's account is in it.

What is measured is what a good designer checks by hand, with the numbers that they use (WCAG 2.2, Apple's and Google's own rules for fingers):
    contrast   words that can't be read well on what is behind them (4.5, big ones 3)
    finger     a button that is smaller than a finger (44), counted where the finger really lands, not where the box is drawn
    small      words under 12 px (Arabic closes up below that)
    zoom       a box to write in under 16 px: an iPhone zooms the whole page when it is touched
    wide       the page moves sideways, or something stands outside of it
    cut        words that are cut off
    over       a button that lies under another thing: the finger gets something else
    name       a button without any name, for people who hear the page
No AI is in this file: the same page gives the same numbers."""
import base64
import json
import mimetypes
import re
import threading
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit

import surf

HOST = "https://app.invalid/"                                   # a name that exists nowhere: what isn't in the folder isn't there
W, H = 390, 844
NARROW = 360
# how a screen is reached: the page, then what is pressed. A step that isn't there any more ends the walk to that screen, not the work
HI = "?#guideSheet.open [data-close]"                                # «?»: only when it is there
SCREENS = [
    ("hello", "index.html", [], "صفحة الترحيب"),
    ("home", "index.html", [HI], "الصفحة الأولى"),
    ("talk", "index.html", [HI, "#modes [data-m=talk]"], "شاشة «يحكي»"),
    ("captions", "index.html", [HI, "#modes [data-m=cap]"], "شاشة «كتابة وموشن»"),
    ("quality", "index.html", [HI, "#modes [data-m=enh]"], "شاشة «حسّن 4K»"),
    ("history", "index.html", [HI, "#openHist"], "خدماتي"),
    ("settings", "index.html", [HI, "#openSet"], "الإعدادات"),
    ("agent", "index.html", [HI, "#agFab"], "المساعد"),
    ("studio", "studio.html", [], "المونتاج"),
    ("idea", "studio.html", ["#eMake"], "«اكتب فكرة» في المونتاج"),
    ("moulds", "index.html", [HI, "#toMoulds"], "القوالب"),
    ("films", "index.html", [HI, "#toFilms"], "الأفلام الجاهزة"),
]
KINDS = ("contrast", "finger", "small", "zoom", "wide", "cut", "over", "name")
WEIGHT = {"contrast": 3, "finger": 2, "small": 2, "zoom": 2, "wide": 5, "cut": 2, "over": 4, "name": 2}


class Eye(surf.Browser):
    """The same browser, the same walls; what a page asks for is answered from the folder"""

    def __init__(self, root):
        self.root, self.over, self.missing = Path(root).resolve(), {}, set()
        super().__init__()
        for m, a in (("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]}), ("Network.enable", {}), ("Network.setBypassServiceWorker", {"bypass": True}),
                     ("Emulation.setTouchEmulationEnabled", {"enabled": True}), ("Emulation.setTimezoneOverride", {"timezoneId": "UTC"})):
            self.send(m, a)
        self.size(W)

    def size(self, w, h=H, scale=2):
        self.send("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": scale, "mobile": True})

    def file(self, url: str):
        """the bytes of one address of the app, or None"""
        s = urlsplit(url)
        if f"{s.scheme}://{s.netloc}/" != HOST:
            return None
        n = unquote(s.path).lstrip("/") or "index.html"
        if n in self.over:
            return n, self.over[n].encode()
        p = (self.root / n).resolve()
        if not p.is_relative_to(self.root) or "/." in "/" + n or not p.is_file():
            return None
        return n, p.read_bytes()

    def _may(self, p):
        u, i = p["request"]["url"], p["requestId"]
        if u.startswith(("data:", "blob:", "about:")):
            return self._quiet("Fetch.continueRequest", {"requestId": i})
        got = self.file(u) if p["request"]["method"] == "GET" else None
        if got is None:
            self.missing.add(u[:120])
            return self._quiet("Fetch.failRequest", {"requestId": i, "errorReason": "InternetDisconnected"})
        n, b = got
        t = "text/javascript" if n.endswith((".js", ".mjs")) else mimetypes.guess_type(n)[0] or ("font/woff2" if n.endswith(".woff2") else "application/octet-stream")
        self._quiet("Fetch.fulfillRequest", {"requestId": i, "responseCode": 200, "responseHeaders": [{"name": "Content-Type", "value": t + ("; charset=utf-8" if t.startswith("text/") else "")}, {"name": "Cache-Control", "value": "no-store"}], "body": base64.b64encode(b).decode()})

    def go(self, page: str, steps=()) -> bool:
        """opens one screen → False when the way to it isn't there"""
        self.used = time.time()
        self.send("Page.navigate", {"url": "about:blank"}, 15)
        self.send("Storage.clearDataForOrigin", {"origin": HOST.rstrip("/"), "storageTypes": "all"})
        self.send("Page.navigate", {"url": HOST + page}, 25)
        self.settle(14, .6)
        for s in steps:
            maybe, s = s.startswith("?"), s.lstrip("?")
            if not self.js(f"(() => {{ const e = [...document.querySelectorAll({json.dumps(s)})].find(e => e.getClientRects().length); if (!e) return false; e.click(); return true; }})()"):
                if maybe:
                    continue
                return False
            self.settle(8, .7)
        self.js("document.fonts.ready.then(() => 1)")
        return True


# ------------------------------------------------------------------ the ruler: it runs inside the page, in a world of its own, and changes nothing there
RULER = r"""(() => {
const out = [], W = innerWidth, H = innerHeight, ACT = "button,a[href],input:not([type=hidden]):not([type=file]),select,textarea,summary,[role=button],[role=tab]";
const seen = e => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && [...e.getClientRects()].some(r => r.width > 1 && r.height > 1);
const cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true }); cv.canvas.width = cv.canvas.height = 1; const known = new Map();
const rgba = c => { if (!known.has(c)) { cv.clearRect(0, 0, 1, 1); cv.fillStyle = "#000"; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; known.set(c, [d[0], d[1], d[2], d[3] / 255]); } return known.get(c); };
const mix = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
const lum = c => { const f = c.slice(0, 3).map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
const hex = c => "#" + c.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, "0")).join("");
const deep = e => { const l = []; for (; e; e = e.parentElement) l.push(e); return l; };
// what is really behind a point, from the element down: what stands under it counts too, not only what it is in. null: a picture or a film
function behind(e, x, y) {
  const all = document.elementsFromPoint(x, y), i = all.indexOf(e), l = i < 0 ? deep(e) : all.slice(i), lay = [];
  for (const n of l) {
    const s = getComputedStyle(n); if (n !== e && /^(IMG|VIDEO|CANVAS|MODEL-VIEWER)$/.test(n.tagName)) return null;
    if (/url\(/.test(s.backgroundImage)) return null;
    if (/gradient/.test(s.backgroundImage)) { const g = (s.backgroundImage.match(/(?:rgba?|color|oklch|oklab|hsla?)\([^()]*\)|#[0-9a-f]{3,8}/gi) || []).map(rgba); if (g.length) { const m = [0, 1, 2, 3].map(k => g.reduce((t, c) => t + c[k], 0) / g.length); lay.push(m); if (m[3] > .98) break; } }
    const c = rgba(s.backgroundColor); if (c[3] > 0) { lay.push(c); if (c[3] > .98) break; }
  }
  return lay.reverse().reduce((b, c) => mix(c, b), [19, 19, 20, 1]);
}
const faint = e => deep(e).reduce((o, n) => o * +getComputedStyle(n).opacity, 1);
const off = e => !!e.closest(":disabled,[aria-disabled=true],[inert]");
const cls = e => e.id ? "#" + CSS.escape(e.id) : e.tagName.toLowerCase() + [...e.classList].filter(c => !/^(on|has|open|now|hide|hidden|sel|active)$/.test(c)).slice(0, 2).map(c => "." + CSS.escape(c)).join("");
const sig = e => { const p = e.parentElement; return (e.id || !p || p === document.body ? "" : cls(p) + " > ") + cls(e); };
const said = e => (e.innerText || e.getAttribute("aria-label") || e.getAttribute("placeholder") || "").replace(/\s+/g, " ").trim().slice(0, 40);
const inside = (a, b) => a && b && (a === b || a.contains(b) || (b.closest && b.closest("label")?.control === a));
// which line of which file says it: the rule that wins, on the element or on the one it takes it from
const RULES = []; { const go = (l, f, m) => { for (const r of l) { if (r.selectorText) RULES.push([r, f, m]); if (r.cssRules && !r.selectorText && (!r.media || matchMedia(r.media.mediaText).matches)) go(r.cssRules, f, r.media ? r.media.mediaText : m); } }; for (const s of document.styleSheets) try { if (s.href) go(s.cssRules, new URL(s.href).pathname.slice(1), ""); } catch {} }
const cut = t => { const l = []; let d = 0, b = ""; for (const c of t) { if ("([".includes(c)) d++; if (")]".includes(c)) d--; if (c === "," && !d) { l.push(b.trim()); b = ""; } else b += c; } l.push(b.trim()); return l; };
const spec = s => { const t = s.replace(/:not\(([^)]*)\)/g, " $1"); return (t.match(/#[\w-]+/g) || []).length * 1e4 + (t.match(/\.[\w-]+|\[[^\]]+\]|:(?!:)[\w-]+/g) || []).length * 100 + (t.match(/(^|[\s>+~])[a-z][\w-]*/gi) || []).length; };
function rule(e, props, up) {
  for (let n = e; n; n = up ? n.parentElement : null) {
    let best = null;
    if (props.some(p => n.style.getPropertyValue(p))) return { file: "", sel: "style", prop: props.find(p => n.style.getPropertyValue(p)), val: "" };
    RULES.forEach(([r, f, m], i) => { const p = props.find(p => r.style.getPropertyValue(p)); if (!p) return; for (const s of cut(r.selectorText)) { let ok = false; try { ok = !/::/.test(s) && n.matches(s); } catch {} if (ok) { const k = [r.style.getPropertyPriority(p) ? 1 : 0, spec(s), i]; if (!best || k[0] - best.k[0] || k[1] - best.k[1] || k[2] - best.k[2] > 0) if (!best || (k[0] - best.k[0] || k[1] - best.k[1] || k[2] - best.k[2]) > 0) best = { k, file: f, sel: r.selectorText, prop: p, val: r.style.getPropertyValue(p).trim(), media: m }; } } });
    if (best) { delete best.k; return { ...best, on: n === e ? "" : sig(n) }; }
  }
  return null;
}
const add = (kind, e, x) => { const r = e.getBoundingClientRect(); out.push({ kind, at: sig(e), t: said(e), box: [r.left, r.top + scrollY, r.width, r.height].map(Math.round), ...x }); };
const show = e => { const r = e.getBoundingClientRect(); if (r.top < 70 || r.bottom > H - 170 || r.left < 0 || r.right > W) e.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" }); return e.getBoundingClientRect(); };
const hit = (x, y) => x < 0 || y < 0 || x >= W || y >= H ? undefined : document.elementFromPoint(x, y);
const all = [...document.body.querySelectorAll("*")].filter(e => !e.closest("svg *") && seen(e));
const lid = [...document.querySelectorAll(".sheet.open,.panel,[role=dialog]")].filter(seen);
let words = 0, acts = 0; const told = [], shape = {};
for (const e of all) {                                                                  // the words
  const own = [...e.childNodes].filter(n => n.nodeType === 3 && n.data.trim()), box = /^(INPUT|TEXTAREA)$/.test(e.tagName) && !/^(range|checkbox|radio|color)$/.test(e.type); if (!own.length && !(box && (e.placeholder || e.value))) continue;
  show(e); let r = e.getBoundingClientRect(); if (own.length) { const g = document.createRange(); g.selectNodeContents(own[0]); r = [...g.getClientRects()].find(q => q.width > 1) || r; }
  const x = Math.min(W - 2, Math.max(1, r.left + r.width / 2)), y = r.top + r.height / 2, top = hit(x, y); if (!top || !(inside(e, top) || top.contains(e) && getComputedStyle(e).pointerEvents === "none")) {     // behind an open sheet, or under something small that floats
    const f = top && deep(top).find(p => /fixed|absolute/.test(getComputedStyle(p).position)); if (f && !f.contains(e) && !e.contains(f)) { const q = f.getBoundingClientRect(); if (q.width < W * .6 && q.height < H * .3) add("over", e, { by: sig(f), rule: null }); } continue; }
  words++; told.push(sig(e) + "|" + said(e)); const s = getComputedStyle(e), px = parseFloat(s.fontSize), t = own.map(n => n.data).join(" ").trim() || e.placeholder;
  const letters = /\p{L}/u.test(t); if (letters && px < 11.99 || !letters && px < 9.99) add("small", e, { px, rule: rule(e, ["font-size", "font"], true) });
  if (s.overflowX !== "visible" && e.scrollWidth > e.clientWidth + 1 && !/auto|scroll/.test(s.overflowX) && !box) add("cut", e, { px: e.scrollWidth - e.clientWidth, rule: rule(e, ["overflow", "overflow-x"], false) });
  if (off(e)) continue;
  const bg = behind(e, x, y); if (!bg) continue; const o = faint(e), c0 = rgba(box && !e.value ? getComputedStyle(e, "::placeholder").color : s.color), c = mix([c0[0], c0[1], c0[2], c0[3] * o], bg), big = px >= 24 || px >= 18.66 && +s.fontWeight >= 700, need = big ? 3 : 4.5, k = ratio(c, bg);
  if (k < need - .05) add("contrast", e, { k: +k.toFixed(2), need, fg: hex(c), bg: hex(bg), op: +o.toFixed(2), rule: rule(e, ["color"], true), ph: !!(box && !e.value), ...(o < .95 ? { fade: (n => n && rule(n, ["opacity"], false))(deep(e).find(n => +getComputedStyle(n).opacity < .95)) } : {}) });
}
for (const e of all.filter(e => e.matches(ACT))) {                                      // the things to press
  let r = show(e); const cx = r.left + r.width / 2, cy = r.top + r.height / 2, top = hit(Math.min(W - 1, Math.max(0, cx)), cy); if (!top) continue;
  if (!inside(e, top) && !top.contains(e)) { const c = lid.some(l => l.contains(top) && !l.contains(e)) || deep(top).some(p => { if (p.contains(e) || p === document.body) return false; const q = p.getBoundingClientRect(); return q.width * q.height > W * H * .5; }); if (!c && !off(e)) add("over", e, { by: sig(top), rule: rule(top, ["z-index", "position"], false) }); continue; }
  acts++; const type = e.type || ""; { let n = 0, by = null; for (const i of [.2, .5, .8]) for (const k of [.25, .5, .75]) { const q = hit(r.left + r.width * i, r.top + r.height * k); if (q && !inside(e, q) && !q.contains(e)) { const f = deep(q).find(p => getComputedStyle(p).position === "fixed"); if (f && !f.contains(e)) { n++; by = f; } } } if (n > 2 && by.getBoundingClientRect().width < W * .6) add("over", e, { by: sig(by), rule: null }); }      // something that floats lies on a part of it
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.tagName) && !/^(range|checkbox|radio|color|button|submit)$/.test(type) && parseFloat(getComputedStyle(e).fontSize) < 15.9) add("zoom", e, { px: parseFloat(getComputedStyle(e).fontSize), rule: rule(e, ["font-size", "font"], true) });
  const label = said(e) || e.getAttribute("title") || e.getAttribute("aria-labelledby") || (e.labels && e.labels.length) || e.querySelector("img[alt]:not([alt=''])"); if (!label) add("name", e, {});
  if (e.parentElement && !off(e)) { const o = behind(e.parentElement, cx, cy), i = o && behind(e, cx, cy), b = getComputedStyle(e), k = i ? Math.max(ratio(i, o), parseFloat(b.borderTopWidth) > 0 ? ratio(mix(rgba(b.borderTopColor), o), o) : 1) : 0; if (k) shape[sig(e) + "|" + said(e)] = +k.toFixed(2); }        // how much it stands out from what it lies on
  if (type === "range" || off(e)) continue; if (e.tagName === "A" && getComputedStyle(e).display === "inline" && [...e.parentElement.childNodes].some(n => n.nodeType === 3 && n.data.trim().length > 3)) continue;
  const reach = (dx, dy) => { let n = 0; for (let k = 4; k <= 22; k += 3) { const q = hit(cx + dx * k, cy + dy * k); if (q === undefined ? true : inside(e, q)) n = k; else break; } return n; };
  const lab = e.labels && [...e.labels].find(l => l.contains(e)); if (lab) { const q = lab.getBoundingClientRect(); if (q.width > 43 && q.height > 39.5) continue; }          // the whole line can be pressed
  const w = Math.max(r.width, reach(1, 0) + reach(-1, 0) + 1), h = Math.max(r.height, reach(0, 1) + reach(0, -1) + 1);
  const ru = Math.min(w, h) < 39.5 && rule(e, ["min-height", "height", "padding"], false), row = !ru ? 0 : Math.max(0, ...[...e.parentElement.children].filter(n => { const q = n.getBoundingClientRect(); return n !== e && n.matches(ACT) && Math.abs(q.top + q.height / 2 - cy) < 8 && !(ru.sel && n.matches(ru.sel.replace(/::[\w-]+/g, ""))); }).map(n => n.offsetHeight));      // the ones beside it: it should not stand taller than they do
  if (Math.min(w, h) < 39.5) add("finger", e, { w: Math.round(w), h: Math.round(h), row, rule: rule(e, h < 39.5 ? ["min-height", "height", "padding"] : ["min-width", "width", "padding"], false) });
}
scrollTo(0, 0);
for (const e of all) { const r = e.getBoundingClientRect(); if ((r.right > W + 6 || r.left < -6) && (e.matches(ACT) || [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())) && !deep(e).some(p => /auto|scroll/.test(getComputedStyle(p).overflowX) && p.scrollWidth > p.clientWidth || getComputedStyle(p).position === "fixed")) { const p = deep(e).filter(p => { const q = p.getBoundingClientRect(); return q.right > W + 6 || q.left < -6; }).pop(); if (!out.some(x => x.kind === "wide" && x.at === sig(p))) add("wide", p, { px: Math.round(Math.max(r.right - W, -r.left)), rule: rule(p, ["width", "min-width", "white-space"], false) }); } }
if (W > screen.width + 1) for (const e of all.filter(e => e.offsetWidth > screen.width + 1 && e.parentElement && e.parentElement.offsetWidth <= Math.max(screen.width, W - 1) && !deep(e).slice(1).some(p => /auto|scroll|hidden|clip/.test(getComputedStyle(p).overflowX))).slice(0, 2)) add("wide", e, { px: e.offsetWidth - screen.width, rule: rule(e, ["width", "min-width", "white-space"], false) });       // the phone made the whole page smaller to fit it in
const D = document.scrollingElement; if (!out.some(x => x.kind === "wide") && D.scrollWidth > W + 1) { const l = all.filter(e => { const r = e.getBoundingClientRect(); return (r.right > W + 1 || r.left < -1) && !deep(e.parentElement).some(p => p !== document.body && p !== D && getComputedStyle(p).overflowX !== "visible"); }); for (const e of l.filter(e => !l.some(p => p !== e && e.contains(p))).slice(0, 3)) add("wide", e, { px: D.scrollWidth - W, rule: rule(e, ["width", "min-width", "white-space"], false) }); }
return { words, acts, told, shape, tall: D.scrollHeight, out };
})()"""


def group(l: list) -> list:
    """The same mistake of the same line of the style is one thing to repair, however many times and on however many screens it is seen"""
    by: dict = {}
    for x in l:
        r = x.get("rule") or {}
        k = (x["kind"], r.get("file", ""), r.get("sel", "") if x["kind"] not in ("name", "over", "cut") else x["at"], (x.get("fg"), x.get("bg")) if x["kind"] == "contrast" else ())
        g = by.setdefault(k, {**x, "n": 0, "screens": [], "ats": []})
        g["n"] += 1
        if x.get("screen") not in g["screens"]:
            g["screens"].append(x.get("screen"))
        if x["at"] not in g["ats"]:
            g["ats"].append(x["at"])
        if x["kind"] == "contrast" and x["k"] < g["k"] or x["kind"] in ("small", "zoom") and x["px"] < g["px"] or x["kind"] == "finger" and min(x["w"], x["h"]) < min(g["w"], g["h"]):
            g.update({a: b for a, b in x.items() if a not in ("n", "screens", "ats")})
    return sorted(by.values(), key=lambda g: -WEIGHT[g["kind"]] * (1 + min(len(g["screens"]), 6)) * (1 + min(g["n"], 8) / 8))


def _walk(eye, names, pictures, width, out):
    eye.size(width)
    for name, page, steps, _ in SCREENS:
        if name in names and eye.go(page, steps):
            shot = eye.shot(82) if pictures else None
            d = eye.js(RULER, 40)
            for x in d["out"]:
                x["screen"] = name
            out[name] = {**d, "shot": shot}


def walk(eyes, screens=None, pictures=False, width=W) -> dict:
    """{screens: {name: {words, acts, out, shot}}, all: [...]}; eyes: one, or several that share the walk"""
    l, n, out, bad = eyes if isinstance(eyes, (list, tuple)) else [eyes], [x[0] for x in SCREENS if not screens or x[0] in screens], {}, []

    def one(i):
        try:
            _walk(l[i], n[i::len(l)], pictures, width, out)
        except Exception as e:  # noqa: BLE001
            bad.append(e)
    t = [threading.Thread(target=one, args=(i,), daemon=True) for i in range(len(l))]
    [x.start() for x in t]
    [x.join() for x in t]
    if bad:
        raise bad[0]
    res = {k: out[k] for k in n if k in out}
    return {"screens": res, "all": [x for d in res.values() for x in d["out"]]}


# what stands on a screen, for somebody who can't see it: every part with its words, its place, its size, its colours, and the rules of the style that it obeys
OUTLINE = RULER[:RULER.index("const add = ")] + r"""
const l = [], used = new Map();
for (const e of document.body.querySelectorAll("*")) {
  if (e.closest("svg *") || !seen(e)) continue; const r = e.getBoundingClientRect(), own = [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()), act = e.matches(ACT), s = getComputedStyle(e);
  if (!own && !act && !(r.width > 120 && (rgba(s.backgroundColor)[3] > 0 || s.display === "grid" || s.display === "flex"))) continue;
  const x = r.left + r.width / 2, y = r.top + r.height / 2; if (y > 0 && y < H && x > 0 && x < W) { const q = document.elementFromPoint(x, y); if (q && !inside(e, q) && !q.contains(e)) continue; }
  l.push({ at: sig(e), t: own || act ? said(e) : "", box: [r.left, r.top + scrollY, r.width, r.height].map(Math.round), px: parseFloat(s.fontSize), w: s.fontWeight, fg: hex(rgba(s.color)), act });
  for (const [r2, f, m] of RULES) { const k = f + "|" + m + "|" + r2.selectorText; if (used.has(k) || !f) continue; let ok = false; try { ok = e.matches(r2.selectorText.replace(/::[\w-]+|:(?:active|focus|hover)[\w-]*/g, "")); } catch {} if (ok) used.set(k, { f, m, s: r2.selectorText, d: r2.style.cssText.slice(0, 420) }); }
}
return { parts: l.slice(0, 90), rules: [...used.values()].slice(0, 120) };
})()"""
