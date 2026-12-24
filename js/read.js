// 🔎 6.0 the page's side of js/readwork.js: a picture goes in, its lines of writing come out, with their places and their words.
// Two readers work side by side when the phone has the strength for it
let team = [], turn = 0, n = 0; const wait = new Map(), HANDS = (navigator.hardwareConcurrency || 2) >= 4 && (navigator.deviceMemory || 4) >= 4 ? 2 : 1;
function hire() {
  const w = new Worker(new URL("./readwork.js", import.meta.url), { type: "module" }); w.onmessage = ({ data: d }) => { const q = wait.get(d.n); if (!q) return; if (d.p != null) return q.on?.(d.p); wait.delete(d.n); "e" in d ? q.no(new Error(d.e)) : q.ok(d.v); };
  w.onerror = e => { e.preventDefault?.(); for (const [k, q] of [...wait]) if (q.w === w) { wait.delete(k); q.no(new Error(e.message || "worker")); } team = team.filter(x => x !== w); }; return w;
}
const post = (w, k, more = {}, buf = [], on) => new Promise((ok, no) => { const id = ++n; wait.set(id, { ok, no, on, w }); w.postMessage({ n: id, k, ...more }, buf); });
const give = (k, more, buf) => { if (!team.length) team.push(hire()); return post(team[turn++ % team.length], k, more, buf); };
export async function open(on) { if (!team.length) team.push(hire()); await post(team[0], "open", {}, [], on); if (team.length < HANDS) { const w = hire(); post(w, "open").then(() => team.push(w), () => w.terminate()); } }
export const close = () => { for (const w of team) w.terminate(); team = []; for (const q of wait.values()) q.no(new DOMException("", "AbortError")); wait.clear(); };

const c1 = document.createElement("canvas"), c2 = document.createElement("canvas"), dots = c => c.getContext("2d", { willReadFrequently: true }), size = s => [s.videoWidth || s.width, s.videoHeight || s.height];
// src: anything that can be drawn -> its lines, the pieces of one line put together: { x, y, w, h } from 0 to 1 of the picture (h of its height), a, p.
// band: only between these two heights
async function look(src, long, band) {
  const [y0, y1] = band || [0, 1], [w, h0] = size(src), h = h0 * (y1 - y0), k = long / Math.max(w, h0), W2 = Math.max(32, Math.round(w * k / 32) * 32), H2 = Math.max(32, Math.round(h * k / 32) * 32); c1.width = W2; c1.height = H2; const g = dots(c1); g.imageSmoothingQuality = "high"; g.drawImage(src, 0, y0 * h0, w, h, 0, 0, W2, H2);
  const px = g.getImageData(0, 0, W2, H2).data, l = await give("find", { w: W2, h: H2, px }, [px.buffer]); return together(l).map(q => ({ ...q, x: q.x / W2, y: y0 + q.y / H2 * (y1 - y0), w: q.w / W2, h: q.h / H2 * (y1 - y0) }));
}
const share = (a, b) => { const w = Math.min(a.x + a.w / 2, b.x + b.w / 2) - Math.max(a.x - a.w / 2, b.x - b.w / 2), h = Math.min(a.y + a.h / 2, b.y + b.h / 2) - Math.max(a.y - a.h / 2, b.y - b.h / 2); return w > 0 && h > 0 ? w * h / Math.min(a.w * a.h, b.w * b.h) : 0; };
// It is looked at twice, near and from afar: very big letters are only seen as writing from afar (alt: what was seen there from near, in case it reads better)
export async function find(src, { long = 640, band } = {}) {
  const [w, h] = size(src), [near, off] = await Promise.all([look(src, long, band), look(src, long / 2, band)]), far = off.filter(q => q.h * h > .05 * Math.max(w, h)); let out = near;
  for (const q of far) { const on = out.filter(o => share(o, q) > .5), all = on.reduce((n, o) => n + o.w * o.h, 0); if (!on.length || on.length === 1 && q.w * q.h > on[0].w * on[0].h * 1.6 && q.h < on[0].h * 1.9 || on.length > 1 && on.every(o => o.h < q.h * .8) && all < q.w * q.h * .75) out = [...out.filter(o => !on.includes(o)), on.length ? { ...q, alt: on } : q]; } return out;
}
function together(l) {                                // the words of one line, found apart
  l = l.map(q => ({ ...q })).sort((a, b) => a.x - b.x); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) {
    const a = l[i], b = l[j], h = Math.min(a.h, b.h), gap = Math.abs(b.x - a.x) - (a.w + b.w) / 2, dy = Math.abs((b.y - a.y) - Math.tan(a.a) * (b.x - a.x)); if (Math.abs(a.a - b.a) > .06 || Math.max(a.h, b.h) > h * 1.55 || dy > h * .4 || gap > h * .55) continue;
    const x0 = Math.min(a.x - a.w / 2, b.x - b.w / 2), x1 = Math.max(a.x + a.w / 2, b.x + b.w / 2), y0 = Math.min(a.y - a.h / 2, b.y - b.h / 2), y1 = Math.max(a.y + a.h / 2, b.y + b.h / 2); l[i] = a.a ? { ...a, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, w: Math.max(a.w, b.w, Math.hypot(b.x - a.x, b.y - a.y) + (a.w + b.w) / 2), h: Math.max(a.h, b.h) } : { ...a, x: (x0 + x1) / 2, y: (y0 + y1) / 2, w: x1 - x0, h: y1 - y0, p: Math.min(a.p, b.p) }; l.splice(j, 1); j = i; } return l;
}
// one of those lines, read: { t, p }. q in the measures of find()
export async function read(src, q) {
  const [w, h] = size(src), lh = Math.max(4, q.h * h), lw = Math.max(4, q.w * w), W2 = Math.min(1600, Math.max(16, Math.round(48 * lw / lh))); c2.width = W2; c2.height = 48; const g = dots(c2); g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = "#000"; g.fillRect(0, 0, W2, 48); g.imageSmoothingQuality = "high"; g.translate(W2 / 2, 24); g.scale(W2 / lw, 48 / lh); g.rotate(-q.a || 0); g.drawImage(src, -q.x * w, -q.y * h, w, h); g.setTransform(1, 0, 0, 1, 0, 0);
  const px = g.getImageData(0, 0, W2, 48).data; return give("read", { w: W2, h: 48, px }, [px.buffer]);
}
