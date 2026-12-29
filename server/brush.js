// 🖌️ 7.0 The painter's canvas and its drawing parts. It runs inside brush.py: QuickJS, in a process that has no files, no network and no keys.
// Nothing is painted here: every call on the canvas is written down as a line, and brush.py paints the lines with Skia.
// The parts at the end were drawn for the owner's four films (motion-4): the airliner, the gallop in ink, the record player, the cut paper.
"use strict";
const TAU = Math.PI * 2, W = 1080;
let H = 1920, OUT = [], IDS = 0, ON = -1, KEEP = [], CALLS = 0;
const num = (v, d = 0) => { v = +v; return Number.isFinite(v) ? Math.max(-1e6, Math.min(1e6, Math.round(v * 1000) / 1000)) : d; };
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, k) => a + (b - a) * k;
const ease = k => (k = clamp(k), k < .5 ? 4 * k ** 3 : 1 - (2 - 2 * k) ** 3 / 2), out = k => 1 - (1 - clamp(k)) ** 4, back = k => (k = clamp(k), 1 + 2.4 * (k - 1) ** 3 + 1.4 * (k - 1) ** 2);
const wave = (t, every = 2, by = 1, at = 0) => Math.sin((t / every + at) * TAU) * by;
function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const full = c => /^#[0-9a-f]{3}$/i.test(c) ? "#" + [...c.slice(1)].map(x => x + x).join("") : /^#[0-9a-f]{6}/i.test(c) ? c.slice(0, 7) : "#888888";
const hexa = (c, a) => { c = full(c); return `rgba(${[1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16))},${a})`; };
const mixc = (a, b, k) => (a = full(a), b = full(b), "#" + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - k) + parseInt(b.slice(i, i + 2), 16) * k).toString(16).padStart(2, "0")).join(""));
const put_ = l => { if (++CALLS > 90000) throw new Error("too many drawing calls: draw less, or keep what doesn't move in still(name, w, h, g => {...})"); OUT.push(l); };

// ---------------------------------------------------------------- the canvas that writes down
const mul = (m, n) => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3], m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]];
class Gradient { constructor(k, a) { this.v = [k, a.map(x => num(x)), []]; } addColorStop(k, c) { this.v[2].push([clamp(num(k)), String(c)]); } }
const NARG = { m: 2, l: 2, h: 1, v: 1, c: 6, s: 4, q: 4, t: 2, a: 7, z: 0 };
function svg(p, d) {                                         // the letters of an SVG path -> the same calls as by hand
  const tok = String(d).slice(0, 20000).match(/[a-zA-Z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/gi) || []; let i = 0, x = 0, y = 0, x0 = 0, y0 = 0, k = "", was = "", cx = 0, cy = 0;
  while (i < tok.length) {
    if (/[a-z]/i.test(tok[i])) k = tok[i++]; else if (!k) throw new Error("an SVG path begins with M"); else if (k === "M") k = "L"; else if (k === "m") k = "l";
    const l = k.toLowerCase(), rel = k === l, n = NARG[l]; if (n === undefined) throw new Error(`«${k}» is not a letter of an SVG path`);
    if (l === "z") { p.closePath(); x = x0; y = y0; was = l; if (i < tok.length && !/[a-z]/i.test(tok[i])) throw new Error("a number after Z in an SVG path"); continue; }
    if (l === "a" && tok[i + 3]?.length > 1 && /^[01][01]/.test(tok[i + 3])) { const q = tok[i + 3]; tok.splice(i + 3, 1, q[0], q[1], ...(q.length > 2 ? [q.slice(2)] : [])); }
    const v = tok.slice(i, i + n).map(Number); if (v.length < n || v.some(z => !Number.isFinite(z))) throw new Error(`an SVG path stops in the middle of «${k}»`); i += n;
    const X = rel ? x : 0, Y = rel ? y : 0;
    if (l === "m") { p.moveTo(x = x0 = v[0] + X, y = y0 = v[1] + Y); } else if (l === "l") p.lineTo(x = v[0] + X, y = v[1] + Y); else if (l === "h") p.lineTo(x = v[0] + X, y); else if (l === "v") p.lineTo(x, y = v[0] + Y);
    else if (l === "c" || l === "s") { const a = l === "c" ? [v[0] + X, v[1] + Y] : "cs".includes(was) && was ? [2 * x - cx, 2 * y - cy] : [x, y], b = v.slice(l === "c" ? 2 : 0); cx = b[0] + X; cy = b[1] + Y; p.bezierCurveTo(a[0], a[1], cx, cy, x = b[2] + X, y = b[3] + Y); }
    else if (l === "q" || l === "t") { const a = l === "q" ? [v[0] + X, v[1] + Y] : "qt".includes(was) && was ? [2 * x - cx, 2 * y - cy] : [x, y], b = v.slice(l === "q" ? 2 : 0); [cx, cy] = a; p.quadraticCurveTo(cx, cy, x = b[0] + X, y = b[1] + Y); }
    else if (l === "a") { let [rx, ry, f, big, sw, ex, ey] = v; ex += X; ey += Y; rx = Math.abs(rx); ry = Math.abs(ry); f *= Math.PI / 180; if (!rx || !ry) p.lineTo(ex, ey); else if (ex !== x || ey !== y) { const c = Math.cos(f), s = Math.sin(f), dx = (x - ex) / 2, dy = (y - ey) / 2, u = c * dx + s * dy, w = c * dy - s * dx, z = Math.sqrt(Math.max(1, u * u / rx / rx + w * w / ry / ry)); rx *= z; ry *= z; const q = (big === sw ? -1 : 1) * Math.sqrt(Math.max(0, (rx * rx * ry * ry - rx * rx * w * w - ry * ry * u * u) / (rx * rx * w * w + ry * ry * u * u))), a = q * rx * w / ry, b = -q * ry * u / rx; p.ellipse(c * a - s * b + (x + ex) / 2, s * a + c * b + (y + ey) / 2, rx, ry, f, Math.atan2((w - b) / ry, (u - a) / rx), Math.atan2((-w - b) / ry, (-u - a) / rx), !sw); } x = ex; y = ey; }
    was = l;
  }
}
class Path2D {
  constructor(d) { this.c = d instanceof Path2D ? d.c.slice() : []; if (typeof d === "string") svg(this, d); }
  moveTo(x, y) { this.c.push(["M", num(x), num(y)]); } lineTo(x, y) { this.c.push([this.c.length && this.c.at(-1)[0] !== "m" ? "L" : this.c.length > 1 ? "L" : "M", num(x), num(y)]); }
  bezierCurveTo(...a) { this.c.push(["C", ...a.slice(0, 6).map(x => num(x))]); } quadraticCurveTo(...a) { this.c.push(["Q", ...a.slice(0, 4).map(x => num(x))]); }
  arc(x, y, r, a, b, ccw) { this.ellipse(x, y, r, r, 0, a, b, ccw); }
  ellipse(x, y, rx, ry, rot = 0, a = 0, b = TAU, ccw = false) { this.c.push(["E", num(x), num(y), Math.max(0, num(rx)), Math.max(0, num(ry)), num(rot), +(+a).toFixed(5) || 0, +(+b).toFixed(5) || 0, ccw ? 1 : 0]); }
  arcTo(...a) { this.c.push(["T", ...a.slice(0, 5).map(x => num(x))]); } rect(...a) { this.c.push(["R", ...a.slice(0, 4).map(x => num(x))]); }
  roundRect(x, y, w, h, r = 0) { r = Array.isArray(r) ? r.map(v => num(v)) : [num(r)]; this.c.push(["O", num(x), num(y), num(w), num(h), [r[0], r[1] ?? r[0], r[2] ?? r[0], r[3] ?? r[1] ?? r[0]]]); }
  closePath() { this.c.push(["Z"]); } addPath(p) { this.c.push(...p.c); }
}
const FIRST = { fillStyle: "#000", strokeStyle: "#000", lineWidth: 1, lineCap: "butt", lineJoin: "miter", miterLimit: 10, globalAlpha: 1, globalCompositeOperation: "source-over", shadowColor: "transparent", shadowBlur: 0, shadowOffsetX: 0, shadowOffsetY: 0,
  font: "700 40px Cairo", textAlign: "start", textBaseline: "alphabetic", direction: "rtl", lineDashOffset: 0, filter: "none", imageSmoothingEnabled: true, imageSmoothingQuality: "high", letterSpacing: "0px" };
class Context {
  constructor(c) { this.canvas = c; Object.assign(this, FIRST); this._m = [1, 0, 0, 1, 0, 0]; this._d = []; this._s = []; this._p = new Path2D(); this._pm = null; }
  _w(l) { if (ON !== this.canvas.id) { ON = this.canvas.id; put_(["@", ON]); } put_(l); }
  _paint(s) { const v = this[s]; return [v instanceof Gradient ? v.v : String(v), clamp(num(this.globalAlpha, 1)), String(this.globalCompositeOperation), this.shadowBlur || this.shadowOffsetX || this.shadowOffsetY ? [String(this.shadowColor), num(this.shadowBlur), num(this.shadowOffsetX), num(this.shadowOffsetY)] : 0]; }
  _t(n) { this._m = mul(this._m, n).map(x => Math.round(x * 1e5) / 1e5); if (this._m.some(x => !Number.isFinite(x))) throw new Error("a transform got a value that is not a number"); }
  _own() { if (this._pm !== String(this._m)) { this._p.c.push(["m", ...this._m]); this._pm = String(this._m); } return this._p; }
  save() { const s = {}; for (const k in FIRST) s[k] = this[k]; this._s.push([s, this._m, this._d]); this._w(["s"]); }
  restore() { const s = this._s.pop(); if (!s) return; Object.assign(this, s[0]); this._m = s[1]; this._d = s[2]; this._w(["r"]); }
  translate(x, y) { this._t([1, 0, 0, 1, +x, +y]); } scale(x, y = x) { this._t([+x || 1e-6, 0, 0, +y || 1e-6, 0, 0]); } rotate(a) { a = +a; const c = Math.cos(a), s = Math.sin(a); this._t([c, s, -s, c, 0, 0]); }
  transform(...a) { this._t(a.map(Number)); } setTransform(...a) { this._m = [1, 0, 0, 1, 0, 0]; if (a.length >= 6) this._t(a.map(Number)); } resetTransform() { this._m = [1, 0, 0, 1, 0, 0]; }
  beginPath() { this._p = new Path2D(); this._pm = null; }
  _go(p, rule) { const own = !(p instanceof Path2D); return [own ? this._p.c : [["m", ...this._m], ...p.c], (own ? p : rule) === "evenodd" ? 1 : 0, this._m]; }
  fill(p, rule) { const [c, r, m] = this._go(p, rule); if (c.length) this._w(["f", c, r, m, this._paint("fillStyle")]); }
  stroke(p) { const [c, , m] = this._go(p); if (c.length) this._w(["k", c, m, this._paint("strokeStyle"), [Math.max(0, num(this.lineWidth, 1)), this.lineCap, this.lineJoin, num(this.miterLimit, 10), this._d, num(this.lineDashOffset)]]); }
  clip(p, rule) { const [c, r, m] = this._go(p, rule); this._w(["c", c, r, m]); }
  fillRect(x, y, w, h) { const p = new Path2D(); p.rect(x, y, w, h); this.fill(p); } strokeRect(x, y, w, h) { const p = new Path2D(); p.rect(x, y, w, h); this.stroke(p); }
  clearRect(x, y, w, h) { this._w(["x", num(x), num(y), num(w), num(h), this._m]); }
  _text(s, x, y, st) { this._w(["t", String(s).slice(0, 200), num(x), num(y), this._m, this._paint(st), String(this.font), this.textAlign, this.textBaseline, this.direction, st === "strokeStyle" ? num(this.lineWidth, 1) : 0]); }
  fillText(s, x, y) { this._text(s, x, y, "fillStyle"); } strokeText(s, x, y) { this._text(s, x, y, "strokeStyle"); }
  measureText(s) { const w = __measure(String(s).slice(0, 200), String(this.font)); const z = +(/([\d.]+)px/.exec(this.font) || [0, 40])[1]; return { width: w, actualBoundingBoxAscent: z * .75, actualBoundingBoxDescent: z * .25 }; }
  drawImage(c, ...a) { if (!(c instanceof Canvas)) throw new Error("drawImage takes a canvas made by createCanvas, still or art; there are no picture files"); a = a.map(x => num(x)); const [sx, sy, sw, sh, dx, dy, dw, dh] = a.length >= 8 ? a : [0, 0, c.width, c.height, a[0] || 0, a[1] || 0, a[2] ?? c.width, a[3] ?? c.height]; this._w(["i", c.id, sx, sy, sw, sh, dx, dy, dw, dh, this._m, this._paint("fillStyle")]); }
  createLinearGradient(...a) { return new Gradient("l", a.slice(0, 4)); } createRadialGradient(...a) { return new Gradient("r", a.slice(0, 6)); } createConicGradient(...a) { return new Gradient("c", a.slice(0, 3)); }
  setLineDash(d) { this._d = Array.isArray(d) ? d.slice(0, 12).map(x => Math.max(0, num(x))) : []; } getLineDash() { return this._d; }
  getImageData() { throw new Error("pixels can't be read here: use grain(canvas), rough(canvas) or print(canvas)"); } putImageData() { this.getImageData(); } createImageData() { this.getImageData(); } createPattern() { throw new Error("no patterns here: draw it again in a loop"); }
}
for (const k of ["moveTo", "lineTo", "bezierCurveTo", "quadraticCurveTo", "arc", "ellipse", "arcTo", "rect", "roundRect", "closePath"]) Context.prototype[k] = function (...a) { this._own()[k](...a); };
class Canvas { constructor(w, h) { this.width = Math.round(clamp(+w || 1, 1, 2600)); this.height = Math.round(clamp(+h || 1, 1, 3200)); this.id = ++IDS; put_(["n", this.id, this.width, this.height]); } getContext() { return this.g ||= new Context(this); } }
const createCanvas = (w, h) => new Canvas(w, h);

// ---------------------------------------------------------------- what the drawings share
function lin(g, x0, y0, x1, y1, ...st) { const v = g.createLinearGradient(x0, y0, x1, y1); st.forEach(([k, c]) => v.addColorStop(k, c)); return v; }
function rad(g, x, y, r0, r1, ...st) { const v = g.createRadialGradient(x, y, r0, x, y, r1); st.forEach(([k, c]) => v.addColorStop(k, c)); return v; }
const fx = (c, n, ...a) => (put_(["fx", c.id, n, ...a]), c);
const grain = (c, amt = 16, seed = 1) => fx(c, "grain", num(amt), seed | 0), rough = (c, amp = 5, f = 26, seed = 0) => fx(c, "rough", num(amp), num(f), num(seed));
const paper = (w, h, c = [236, 222, 192], seed = 3) => { const k = createCanvas(w, h); fx(k, "paper", c, seed | 0); const g = k.getContext("2d"), r = rng(seed); g.lineWidth = 1; for (let i = 0; i < 160; i++) { g.strokeStyle = r() > .5 ? "rgba(120,86,40,.10)" : "rgba(255,255,240,.16)"; g.beginPath(); const x = r() * w, y = r() * h, a = r() * TAU; g.moveTo(x, y); g.quadraticCurveTo(x + 20 * Math.cos(a + .5), y + 20 * Math.sin(a + .5), x + 36 * Math.cos(a), y + 36 * Math.sin(a)); g.stroke(); } return k; };
const blot = (w, h, col, seed, { edge = .34, soft = .05, rim = .25, sx = 1, sy = 1, wash = 0 } = {}) => fx(createCanvas(w, h), "blot", full(col), num(seed), edge, soft, rim, sx, sy, wash);
const print = (c, { cell = 9, ink = "#17130f", pap = "#f6f1e4", edge = 13 } = {}) => cut(fx(c, "print", num(cell), full(ink), full(pap)), edge);
const cut = (c, edge = 13, col = "#fbf8ef") => fx(c, "cut", num(edge), full(col));
function art(w, h, f, gr = 14, seed = 1) { const c = createCanvas(w, h), g = c.getContext("2d"); f(g, w, h); return gr ? grain(c, gr, seed) : c; }
const STILLS = new Map();
function still(key, w, h, f, gr = 0) { let c = STILLS.get(key); if (!c) { c = f ? art(w, h, f, gr) : w(); STILLS.set(key, c); KEEP.push(c.id); } return c; }
const kept = (key, f) => still(key, f);
const bez = (p, n = 60) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, q = 1 - t; return [0, 1].map(j => q ** 3 * p[0][j] + 3 * q * q * t * p[1][j] + 3 * q * t * t * p[2][j] + t ** 3 * p[3][j]); });
// a soft closed (or open) line through points: the easy way to an animal, a leaf, a sail
function smooth(g, pts, closed = true) { const n = pts.length, at = i => pts[closed ? (i + n) % n : clamp(i, 0, n - 1)]; g.moveTo(...pts[0]); for (let i = 0; i < (closed ? n : n - 1); i++) { const a = at(i - 1), b = at(i), c = at(i + 1), d = at(i + 2); g.bezierCurveTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1]); } if (closed) g.closePath(); }
function blob(g, pts, fill) { g.beginPath(); smooth(g, pts); g.fillStyle = fill; g.fill(); }
// a limb that gets thinner: a leg, an arm, a neck, a branch
function limb(g, a, b, w1, w2, fill) { if (fill) g.fillStyle = fill; const l = Math.atan2(b[1] - a[1], b[0] - a[0]) + Math.PI / 2, c = Math.cos(l), s = Math.sin(l); g.beginPath(); g.moveTo(a[0] - c * w1, a[1] - s * w1); g.lineTo(b[0] - c * w2, b[1] - s * w2); g.lineTo(b[0] + c * w2, b[1] + s * w2); g.lineTo(a[0] + c * w1, a[1] + s * w1); g.closePath(); g.fill(); for (const [p, w] of [[a, w1], [b, w2]]) { g.beginPath(); g.arc(p[0], p[1], w, 0, TAU); g.fill(); } }
const joint = (p, deg, l) => { const a = deg * Math.PI / 180; return [p[0] + Math.sin(a) * l, p[1] + Math.cos(a) * l]; };         // 0 = straight down, + = to the right
function ball(g, x, y, r, c) { g.fillStyle = rad(g, x - r * .35, y - r * .4, r * .05, r * 1.35, [0, mixc(c, "#ffffff", .55)], [.45, c], [1, mixc(c, "#0a0a20", .55)]); g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); }
const glow = (g, x, y, r, c, a = .8) => { g.fillStyle = rad(g, x, y, 0, r, [0, hexa(c, a)], [.4, hexa(c, a * .35)], [1, hexa(c, 0)]); g.fillRect(x - r, y - r, r * 2, r * 2); };
function brush(g, pts, wid, col, seed = 1, { k = 1, dry = .5, n = 70 } = {}) { const r = rng(seed), L2 = pts.length - 1; g.save(); g.strokeStyle = col; g.lineCap = "round"; for (let i = 0; i < n; i++) { const o = (i / (n - 1) - .5) * 2, edge = Math.abs(o), s0 = r() * .05 * (1 + edge), e0 = 1 - r() ** 2 * (.1 + .35 * dry) * (1 + edge * .6); const gap = r() > 1 - dry * .55 ? .45 + r() * .4 : 9; const q = o * wid / 2; g.lineWidth = wid / n * (1.2 + 1.5 * r()); g.globalAlpha = .65 + .35 * r(); g.beginPath(); let on = false; for (let j = 0; j <= L2; j++) { const t = j / L2; if (t < s0 || t > Math.min(e0, k) || (t > gap && t < gap + .12 * r() + .03)) { on = false; continue; } const a = pts[Math.max(0, j - 1)], b = pts[Math.min(L2, j + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l, ww = Math.sin(Math.min(1, t * 5 + .35) * Math.PI / 2) * (1 - .35 * t), x = pts[j][0] + nx * q * ww, y = pts[j][1] + ny * q * ww; on ? g.lineTo(x, y) : g.moveTo(x, y); on = true; } g.stroke(); } g.restore(); }
function spat(g, x, y, n, R, col, seed, dir = null) { const r = rng(seed); g.fillStyle = col; for (let i = 0; i < n; i++) { const a = dir == null ? r() * TAU : dir + (r() - .5) * 1.1, d = R * r() ** .7, s = (1 - d / R) * 9 * r() ** 2 + 1; g.beginPath(); g.ellipse(x + Math.cos(a) * d, y + Math.sin(a) * d, s * (1 + r()), s, a, 0, TAU); g.fill(); } }

// ---------------------------------------------------------------- a film: shots, parts put in them, words
const PARTS = Object.create(null), F = { d: 0, shots: [], ratio: "9:16" };
let S = null, NOW = 0, BEGUN = false, CLEAR = false;                                // CLEAR: the page has no ground, it goes over somebody's video
const RATIO = { "9:16": 1920, "16:9": 608, "1:1": 1080, "4:5": 1350 };
function film(o = {}) { F.ratio = RATIO[o.ratio] ? o.ratio : "9:16"; H = RATIO[F.ratio]; F.shots = []; F.pal = o; shot(o); }
function shot(o = {}) { S = { d: clamp(+o.d || 5, 1, 15), bg: o.bg ?? F.pal?.bg ?? "night", cam: Array.isArray(o.cam) ? o.cam : null, l: [] }; if (F.shots.length === 1 && !F.shots[0].l.length) F.shots = []; F.shots.push(S); if (F.shots.length > 8) throw new Error("8 shots at most"); }
// def: a part of the library. moves: it has to be drawn again at every moment
function def(name, w, h, en, draw, { moves = false, gr = 0, opts = "" } = {}) { PARTS[name] = { w, h, en, draw, moves, gr, opts }; }
function part(name, w, h, draw, gr = 8) { if (typeof w === "function") { draw = w; w = h = 1000; } if (typeof draw !== "function") throw new Error('part needs a function: part("name", 1000, 1000, (g, t) => {...})'); name = String(name).slice(0, 40); PARTS[name] = { w: clamp(+w || 1000, 50, 2000), h: clamp(+h || 1000, 50, 2400), draw, moves: draw.length > 1, gr: clamp(+gr || 0, 0, 24), own: true }; }
const near = n => { const l = Object.keys(PARTS), a = String(n).toLowerCase(); return l.find(x => x.toLowerCase() === a) || null; };
function put(name, o = {}) { if (!S) film(); const n = near(name); if (!n) throw new Error(`there is no part «${name}». Write it with part("${name}", w, h, (g, t) => {...}) before you put it, or use one of the library`); if (S.l.length > 60) throw new Error("60 things in a shot at most"); const X = (Array.isArray(o.keys) ? o.keys : []).filter(k => k && Number.isFinite(+k.x)).sort((a, b) => a.t - b.t); S.l.push({ ...o, n, ...(o.flip == null && NOSE.has(n) && !PARTS[n].own && X.length > 1 && X.at(-1).x < X[0].x - .06 && { flip: true }), ...(/^(?:plane|bird|fish)$/.test(n) && !PARTS[n].own && X.length > 1 && nosed(X, o)) }); }       // nobody walks or flies backwards, and what climbs looks up
function say(text, o = {}) { if (!S) film(); text = String(text ?? "").slice(0, 160).trim(); if (text) S.l.push({ ...o, say: text }); }
const tilt = (a, b, o) => { const dx = b.x - a.x, dy = (+(b.y ?? o.y) || 0) - (+(a.y ?? o.y) || 0); return !dy || Math.abs(dy) < .03 ? 0 : clamp(Math.atan2(dy * H, Math.max(.08, Math.abs(dx)) * W) * 180 / Math.PI * .6, -16, 16) * (dx < 0 ? -1 : 1); };
const nosed = (X, o) => { const z = tilt(X[0], X.at(-1), o), own = X.some(k => Number.isFinite(+k.rot)), sum = own ? X.reduce((a, k) => a + (+k.rot || 0), 0) : +o.rot || 0; return !own && o.rot == null ? { rot: z } : z && sum * z < 0 && Math.abs(sum) < 200 ? { rot: -(+o.rot || 0), keys: o.keys.map(k => k && Number.isFinite(+k.rot) ? { ...k, rot: -k.rot } : k) } : {}; };      // a nose that goes down while it climbs was turned the wrong way
const NOSE = new Set(["animal", "bird", "fish", "person", "car", "plane", "horse", "rider", "contrail", "dust"]), GROUND = new Set(["dune", "sea", "hills", "street"]), KEYS = ["x", "y", "s", "rot", "a"];
function at(l, n, u, d) { const q = (Array.isArray(l.keys) ? l.keys : []).filter(z => z && Number.isFinite(+z[n]) && Number.isFinite(+z.t)).sort((a, b) => a.t - b.t); if (!q.length) return d; if (u <= q[0].t) return +q[0][n]; for (let i = 0; i < q.length - 1; i++) if (u < q[i + 1].t) return mix(+q[i][n], +q[i + 1][n], (l.even ? clamp : ease)((u - q[i].t) / Math.max(.01, q[i + 1].t - q[i].t))); return +q.at(-1)[n]; }
function pose(l, u, d) {
  const v = u - (+l.t || 0), end = l.out || CLEAR ? clamp((d - u) / .35) : 1;
  let x = at(l, "x", u, +l.x || (l.x === 0 ? 0 : .5)), y = at(l, "y", u, +l.y || (l.y === 0 ? 0 : .5)), s = at(l, "s", u, l.s == null ? 1 : +l.s), r = at(l, "rot", u, +l.rot || 0), a = at(l, "a", u, l.a == null ? 1 : +l.a);
  const how = l.in || (l.t > 0 ? "pop" : "none"), k = out(v / .6);
  if (how === "pop" || how === "grow") s *= Math.max(0, how === "pop" ? back(v / .5) : k); else if (how === "fade") a *= clamp(v / .5); else if (how === "up") { y += (1 - k) * .5; a *= clamp(v / .25); } else if (how === "down") { y -= (1 - k) * .5; a *= clamp(v / .25); } else if (how === "left" || how === "fromleft") x -= (1 - k) * 1.1; else if (how === "right" || how === "fromright") x += (1 - k) * 1.1;
  const p = l.loop, w = l.every ? clamp(+l.every, .2, 60) : 0, by = l.by == null ? 1 : +l.by || 0;
  if (p === "float") y += wave(v, w || 3.2, .012 * by, x); else if (p === "swing") r += wave(v, w || 2.4, 5 * by); else if (p === "pulse") s *= 1 + wave(v, w || 1.4, .045 * by); else if (p === "spin") r += v / (w || 6) * 360 * (by < 0 ? -1 : 1); else if (p === "shake") { r += wave(v, w || .25, 2 * by); } else if (CLEAR && !p && !l.keys && /^(?:label|badge|steps|notice|bubble|chart|trend|card|strip|stamp)$/.test(l.n || "strip")) y += wave(v, 3.4, .0045, 0);       // over a video a sign is never quite still
  return { x, y, s, r, a: clamp(a) * end, v };
}
function paintPart(p, name, t, o) {
  const pal = o.c && typeof o.c === "object" ? o.c : {}, q = { ...o, c: pal };
  if (!p.moves) return still("part:" + name + JSON.stringify([pal, o.seed, o.kind, o.text]), () => p.own || p.gr ? art(p.w, p.h, g => p.draw(g, 0, q, p.w, p.h), p.gr, 5) : toCanvas(p, 0, q));
  return p.own ? art(p.w, p.h, g => p.draw(g, t, q, p.w, p.h), p.gr, 5) : toCanvas(p, t, q);
}
const toCanvas = (p, t, q) => { const c = createCanvas(p.w, p.h), r = p.draw(c.getContext("2d"), t, q, p.w, p.h); return r instanceof Canvas ? r : c; };
function backdrop(g, bg, t) {
  const c = still("bg:" + JSON.stringify(bg) + H, () => { const n = typeof bg === "string" ? bg : "", p = BACK[n]; if (p) return p(); const l = (Array.isArray(bg) ? bg : [bg]).filter(x => /^#[0-9a-f]{3,8}$/i.test(x)).map(full); if (!l.length) return BACK.night(); return art(1200, Math.round(H * 1.1), (q, w, h) => { q.fillStyle = l.length < 2 ? rad(q, w / 2, h * .42, 60, Math.max(w, h) * .75, [0, mixc(l[0], "#ffffff", .12)], [1, mixc(l[0], "#000000", .22)]) : lin(q, 0, 0, 0, h, ...l.map((c, i) => [i / (l.length - 1), c])); q.fillRect(0, 0, w, h); }, 12, 3); });
  const s = Math.max(W * 1.1 / c.width, H * 1.1 / c.height); g.drawImage(c, W / 2 - c.width * s / 2, H / 2 - c.height * s / 2, c.width * s, c.height * s);
}
function length() { return F.shots.reduce((a, s) => a + s.d, 0); }
function frame(t) {
  if (!BEGUN) { BEGUN = true; for (let i = 1; i <= IDS; i++) KEEP.push(i); }          // what was made while the program was read stays
  CALLS = 0; NOW = t;
  if (!F.shots.length) throw new Error("nothing was put in the film: use film(), put() and say()");
  let i = 0; while (i < F.shots.length - 1 && t >= F.shots[i].d) t -= F.shots[i++].d;
  const s = F.shots[i], g = PAGE.getContext("2d"); PAGE.height = H; g._s = []; g._m = [1, 0, 0, 1, 0, 0]; Object.assign(g, FIRST);
  g.save(); const cam = { keys: s.cam }; if (s.cam) { const z = at(cam, "s", t, 1), x = at(cam, "x", t, .5), y = at(cam, "y", t, .5); g.translate(W / 2, H / 2); g.scale(z, z); g.rotate(at(cam, "rot", t, 0) * Math.PI / 180); g.translate(-x * W, -y * H); }
  if (!CLEAR) backdrop(g, s.bg, t);
  for (const l of s.l) {
    if (t < (+l.t || 0) || (l.for && t > (+l.t || 0) + +l.for)) continue;
    const q = pose(l, t, s.d); if (q.a <= .003 || q.s <= .002) continue;
    if (l.say) { g._w(["say", l.say, num(q.x * W), num(q.y * H), num(clamp(+l.size || .08, .02, .5) * W * q.s), num(clamp(+l.w || .88, .1, 1.2) * W), String(l.c || F.pal?.ink || "#ffffff"), String(l.c2 || F.pal?.accent || "#ffb35c"), clamp(+l.weight || 800, 200, 1000), String(l.how || "rise"), num(q.v), q.a, num(q.r), [1, 0, 0, 1, 0, 0]]); continue; }
    if (l.n === "contrail") { const m = s.l.find(z => z.n === "plane" && !PARTS.plane.own); if (m) { const z = pose(m, t, s.d), k = (m.flip ? 1 : -1) * ((clamp(+m.w || .5, .01, 4) * z.s) * .47 + (clamp(+l.w || .5, .01, 4) * q.s) * .5), a = z.r * Math.PI / 180; l.flip = m.flip; q.x = z.x + Math.cos(a) * k; q.y = z.y + Math.sin(a) * k * W / H; q.r = z.r; } }       // the trails are always behind their plane
    const p = PARTS[l.n], c = paintPart(p, l.n, l.speed ? q.v * +l.speed : q.v, l), w = clamp(+l.w || .5, .01, 4) * W * q.s, h = w * c.height / c.width;
    if (GROUND.has(l.n) && !p.own) q.y = Math.min(q.y, (s.cam ? at(cam, "y", t, .5) + .3 / Math.max(.5, at(cam, "s", t, 1)) : .8) + h / 2 / H);                     // the ground is always seen
    let hw = w, hh2 = h;
    if (l.n === "arrow" && !p.own && Array.isArray(l.to) && l.to.length > 1) {                    // x, y: where it starts; to: what it points at, its point ends exactly there
      const tx = clamp(+l.to[0] || 0) * W, ty = clamp(+l.to[1] || 0) * H, far = Math.max(1, Math.hypot(tx - q.x * W, ty - q.y * H)), z0 = Math.max(1, W * .34 / far), X = clamp(tx + (q.x * W - tx) * z0, 40, W - 40), Y = clamp(ty + (q.y * H - ty) * z0, 40, H - 40), dx = tx - X, dy = ty - Y, m = dx < 0 ? -1 : 1, k = Math.max(40, Math.hypot(dx, dy)) / Math.hypot(630, 450), z = Math.atan2(dy, dx * m) - Math.atan2(450, 630), v = [(450 - 70) * k, (350 - 110) * k];
      l.flip = m < 0; q.r = z * m * 180 / Math.PI; q.x = (X + m * (v[0] * Math.cos(z) - v[1] * Math.sin(z))) / W; q.y = (Y + v[0] * Math.sin(z) + v[1] * Math.cos(z)) / H; hw = 900 * k; hh2 = 700 * k;
    } else if (CLEAR && !Array.isArray(l.keys)) {                                                 // over a video nothing is cut off by the edge
      const a = Math.abs(q.r % 180) * Math.PI / 180, ex = (Math.abs(Math.cos(a)) * w + Math.sin(a) * h) / 2 / W * .94, ey = (Math.abs(Math.cos(a)) * h + Math.sin(a) * w) / 2 / H * .94, bx = +l.x || (l.x === 0 ? 0 : .5), by = +l.y || (l.y === 0 ? 0 : .5);
      if (ex < .48) q.x += clamp(bx, ex + .02, .98 - ex) - bx; if (ey < .48) q.y += clamp(by, ey + .02, .98 - ey) - by;
    }
    g.save(); g.translate(q.x * W, q.y * H); g.rotate(q.r * Math.PI / 180); if (l.flip) g.scale(-1, 1); g.globalAlpha = q.a; if (l.blend) g.globalCompositeOperation = l.blend;
    if (l.tint || l.hue) g._w(["ti", l.tint ? full(String(l.tint)) : "", num(l.hue || 0)]);
    g.drawImage(c, l.n === "beam" && !p.own ? 0 : -hw / 2, -hh2 / 2, hw, hh2); if (GROUND.has(l.n) && !p.own && !q.r) { const z = Math.round(c.height * .1), hh = z * w / c.width; for (let y = h / 2 - 1, i = 0; y + q.y * H < H * 1.1 && i < 40; y += hh - 2, i++) { g.save(); g.translate(0, y + (i % 2 ? 0 : hh)); g.scale(1, i % 2 ? 1 : -1); g.drawImage(c, 0, c.height - z, c.width, z, -w / 2, 0, w, hh); g.restore(); } } g.restore();       // the ground goes on to the bottom of the page
  }
  g.restore();
  const r = JSON.stringify([OUT, KEEP]); OUT = []; KEEP = []; ON = -1; return r;
}
const PAGE = new Canvas(W, 3200);                       // number 1: the page itself
