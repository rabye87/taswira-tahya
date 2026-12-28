// 🔑 9.0 keys of movement: where a thing is, how big, how turned and how clear at some moments; between them it goes by itself. The same five numbers
// for everything on the screen: a clip (x, y: how far from the middle, s: times its size), a writing and a thing laid over (x, y: its middle, s: its size).
// A clip's keys are at seconds of its own file: cut, moved or slowed down, they stay on the picture they were put on. The others count from their beginning.
// A list of keys is never changed in place: a copy of a thing may hold the same one.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), r4 = v => Math.round(v * 1e4) / 1e4, NS = ["x", "y", "s", "r", "a"], LOW = { top: .15, mid: .5, low: .8 };
export const EASES = { smooth: "ناعمة", line: "مستوية", out: "تبدا بالقوّة", jump: "تنطّ" };
export const BLENDS = { none: ["عادي", "source-over"], screen: ["يضوّي", "screen"], multiply: ["يغمّق", "multiply"], overlay: ["يدخل فيه", "overlay"], soft: ["خفيف", "soft-light"], dodge: ["شعاع", "color-dodge"], diff: ["مقلوب", "difference"] };
const go = { smooth: u => u * u * (3 - 2 * u), line: u => u, out: u => 1 - (1 - u) ** 3, jump: u => u < 1 ? 0 : 1 };

// k: the list of the project it is in (clips, texts, over). What can be held: not a page that holds others, not the captions (they follow the voice)
export const kind = k => k === "clips" ? "clip" : k === "texts" ? "text" : "over";
export const can = (k, o) => !!o && (k === "clips" ? !o.wall && !o.own && !o.bed : k === "texts" ? !o.cap && !o.src : k === "over" && !o.fx && o.mg !== "film" && !(o.half && o.half !== "none"));
export const has = o => !!o.kf?.length;

const still = (o, k) => k === "clip" ? { x: 0, y: 0, s: 1, r: 0, a: 1, ...o.fr } : k === "text" ? { x: o.px ?? .5, y: o.py ?? LOW[o.pos] ?? .8, s: o.size || 1, r: o.rot || 0, a: o.op ?? 1 } : { x: o.x ?? .5, y: o.y ?? .5, s: o.s ?? (o.mg ? 1 : .4), r: o.rot || 0, a: o.op ?? 1 };
// how it is at the moment u
export function at(o, k, u) {
  const l = o.kf; if (!l?.length) return still(o, k); const i = l.findIndex(q => q.t > u); if (i === 0) return pose(l[0]); if (i < 0) return pose(l.at(-1));
  const a = l[i - 1], b = l[i], e = (go[a.e || o.ke] || go.smooth)((u - a.t) / (b.t - a.t || 1)), z = {}; for (const n of NS) z[n] = a[n] + (b[n] - a[n]) * e; return z;
}
const pose = q => ({ x: q.x, y: q.y, s: q.s, r: q.r, a: q.a });
const LIM = { clip: { x: [-1.5, 1.5], y: [-1.5, 1.5], s: [.1, 8] }, text: { x: [-.2, 1.2], y: [-.2, 1.2], s: [.2, 5] }, over: { x: [-.5, 1.5], y: [-.5, 1.5], s: [.03, 4] } };
const fit = (k, z) => { const L = LIM[k], o = {}; for (const n of ["x", "y", "s"]) o[n] = r4(clamp(z[n], ...L[n])); o.r = r4(((z.r + 180) % 360 + 360) % 360 - 180 || 0); if (Math.abs(z.r) > 180) o.r = r4(clamp(z.r, -1440, 1440)); o.a = r4(clamp(z.a, 0, 1)); return o; };
const bake = (o, k, z) => {
  if (k === "clip") { if (Math.abs(z.x) + Math.abs(z.y) + Math.abs(z.s - 1) + Math.abs(z.r) + Math.abs(z.a - 1) < .004) delete o.fr; else o.fr = z; return; }
  if (k === "text") { o.px = z.x; o.py = z.y; o.size = z.s; } else { o.x = z.x; o.y = z.y; o.s = z.s; } if (z.r) o.rot = z.r; else delete o.rot; if (z.a < 1) o.op = z.a; else delete o.op;
};
// the same thing as it is at that moment, for the hand that draws it
export function dress(o, k, u) { if (!has(o)) return o; const z = at(o, k, u); return k === "clip" ? { ...o, fr: z } : k === "text" ? { ...o, px: z.x, py: z.y, size: z.s, rot: z.r, op: z.a } : { ...o, x: z.x, y: z.y, s: z.s, rot: z.r, op: z.a }; }
// put somewhere else by a button or a word: the whole movement goes along. was: rest() before
export const rest = still;
export function follow(o, k, was) { if (!has(o)) return; const n = still(o, k), d = { x: n.x - was.x, y: n.y - was.y, s: n.s / (was.s || 1) }; if (Math.abs(d.x) + Math.abs(d.y) + Math.abs(d.s - 1) > .001) o.kf = o.kf.map(q => ({ ...q, ...fit(k, { ...q, x: q.x + d.x, y: q.y + d.y, s: q.s * d.s }) })); }
export const near = (o, u, e = .06) => { let b = -1, w = e; (o.kf || []).forEach((q, i) => { const d = Math.abs(q.t - u); if (d <= w) { w = d; b = i; } }); return b; };
// something changed by hand or by a word: with keys it is written at this moment, without any it is how the thing always is
export function put(o, k, u, more) {
  const z = fit(k, { ...at(o, k, u), ...more }); if (!has(o)) return bake(o, k, z); const i = near(o, u), l = [...o.kf]; if (i >= 0) l[i] = { ...l[i], ...z }; else l.push({ t: r4(u), ...z }); o.kf = l.sort((a, b) => a.t - b.t);
}
// the button: a key here, or this one goes; the last one that goes leaves the thing as it was there. -> true: there is one now
export function toggle(o, k, u) {
  const i = near(o, u); if (i < 0) { const z = fit(k, at(o, k, u)); o.kf = [...(o.kf || []), { t: r4(u), ...z }].sort((a, b) => a.t - b.t); if (k === "clip" && o.zoom && o.zoom !== "none") o.zoom = "none"; return true; }
  const l = o.kf.filter((_, n) => n !== i); if (l.length) o.kf = l; else { const z = pose(o.kf[i]); delete o.kf; delete o.ke; bake(o, k, z); } return false;
}
export function drop(o, k, u) { if (!has(o)) return; const z = fit(k, at(o, k, u)); delete o.kf; delete o.ke; bake(o, k, z); }
export function reset(o, k) { delete o.kf; delete o.ke; delete o.fr; delete o.rot; delete o.op; delete o.bl; if (k === "text") { delete o.px; delete o.py; delete o.size; } }
// its beginning moved by v seconds, or the piece now runs the other way (sum: where the first second went)
export const shift = (o, v) => { if (has(o) && v) o.kf = o.kf.map(q => ({ ...q, t: r4(q.t - v) })); return o; };
export const mirror = (o, sum) => { if (has(o)) o.kf = o.kf.map(q => ({ ...q, t: r4(sum - q.t) })).reverse(); return o; };

// movements that are asked by their name, from a to b (moments of the thing). k: clip, text or over
export const PATHS = { right: "يمشي لليمين", left: "يمشي لليسار", up: "يطلع لفوق", down: "يهبط لوطى", grow: "يكبر بالشويّة", shrink: "يصغر بالشويّة", spin: "يدور", show: "يظهر بالشويّة", hide: "يغيب بالشويّة", swing: "يتمايل" };
export function path(o, k, name, a, b) {
  const z = at(o, k, a), c = k === "clip", l = (...q) => q.map(([p, m]) => ({ t: r4(a + (b - a) * p), ...fit(k, { ...z, ...m }) })), far = c ? .16 : .3, big = c ? { s: Math.max(z.s, 1.32) } : {}, X = c ? 0 : .5, Y = z.y;
  const L = { right: () => l([0, { ...big, x: X - far }], [1, { ...big, x: X + far }]), left: () => l([0, { ...big, x: X + far }], [1, { ...big, x: X - far }]), up: () => l([0, { ...big, y: c ? .15 : .78 }], [1, { ...big, y: c ? -.15 : .22 }]), down: () => l([0, { ...big, y: c ? -.15 : .22 }], [1, { ...big, y: c ? .15 : .78 }]),
    grow: () => l([0, { s: z.s }], [1, { s: z.s * (c ? 1.45 : 1.8) }]), shrink: () => l([0, { s: z.s * (c ? 1.45 : 1.8) }], [1, { s: z.s }]), spin: () => [{ ...l([0, {}])[0] }, { ...l([1, {}])[0], r: 360 }], show: () => l([0, { a: 0 }], [Math.min(.5, 1 / Math.max(.2, b - a)), { a: z.a || 1 }]), hide: () => l([Math.max(.5, 1 - 1 / Math.max(.2, b - a)), { a: z.a || 1 }], [1, { a: 0 }]),
    swing: () => Array.from({ length: Math.max(3, Math.round((b - a) / .8) + 1) }, (_, i, q) => l([i / (q.length - 1), { r: z.r + (i === 0 || i === q.length - 1 ? 0 : i % 2 ? 6 : -6), y: Y }])[0]) };
  if (!L[name]) return false; o.kf = L[name](); if (name === "spin") o.ke = "line"; else delete o.ke; if (c && o.zoom && o.zoom !== "none") o.zoom = "none"; return true;
}

// turned, see-through, or mixed with what is under: drawn on a sheet of its own when it has to be
let sheet; export const plain = o => !o.rot && (o.op ?? 1) > .996 && (!o.bl || o.bl === "none");
export function layer(g, W, H, cx, cy, o, paint) {
  const a = clamp(o.op ?? 1, 0, 1), way = BLENDS[o.bl]?.[1] || "source-over", turn = k => { if (!o.rot) return paint(k); k.translate(cx, cy); k.rotate(o.rot * Math.PI / 180); k.translate(-cx, -cy); paint(k); }; if (a < .004) return;
  if (a > .996 && way === "source-over") { g.save(); try { turn(g); } finally { g.restore(); } return; }
  const c = sheet ??= document.createElement("canvas"); if (c.width !== W || c.height !== H) { c.width = W; c.height = H; } const k = c.getContext("2d"); k.setTransform(1, 0, 0, 1, 0, 0); k.globalAlpha = 1; k.filter = "none"; k.clearRect(0, 0, W, H); k.save(); try { turn(k); } finally { k.restore(); }
  g.save(); g.globalAlpha = a; g.globalCompositeOperation = way; g.drawImage(c, 0, 0); g.restore();
}

// a finger that moves a thing: the middle and the quarter turns hold it a little. -> what holds it (for the two lines that are shown)
export function hold(z, free = false) { const on = { x: false, y: false }; if (!free) for (const [n, m] of [["x", z.mx], ["y", z.my]]) if (Math.abs(z[n] - m) < .014) { z[n] = m; on[n] = true; } const q = Math.round(z.r / 90) * 90; if (Math.abs(z.r - q) < 4) z.r = q; return on; }
