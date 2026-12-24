// ♻️ 6.0 somebody's video becomes yours: its own pictures, cuts, movement and sound stay as they are, and what you change is changed inside the picture.
// Every line of writing is found and read on the phone (js/read.js) and followed from picture to picture. A line that is changed is rubbed out of the
// picture (its place is filled from what is around it) and the new one is written there: same place, size, colour, and the same movement at the same time.
import { apart, colours, hitsIn, look, reel, sound } from "./eye.js";
import * as Read from "./read.js";
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), r3 = v => Math.round(v * 1000) / 1000, abs = Math.abs, mid = l => { const s = [...l].sort((a, b) => a - b); return s[s.length >> 1] ?? 0; }, rest = () => new Promise(r => setTimeout(r)), stop = s => { if (s?.aborted) throw new DOMException("", "AbortError"); };
const cv = (w, h, often) => { const c = document.createElement("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return [c, c.getContext("2d", { willReadFrequently: !!often })]; };
export const MOST = 90;                           // seconds that are read

// ---------------------------------------------------------------- the video, quickly: its cuts, its colours, the beats of its sound
export async function scan(file, { on = () => {}, signal } = {}) {
  const R = await reel(file); try {
    const d = Math.min(MOST, R.long); if (!(d > .3)) throw new Error("الفيديو قصير برشا"); const n = Math.max(4, Math.round(Math.min(d * 12, 1080))), step = d / n, ts = Array.from({ length: n }, (_, i) => (i + .5) * step), sees = [], ds = [], mv = []; let i = 0;
    for await (const c of R.at(ts, 96)) { stop(signal); const s = c ? look(c).slice() : sees.at(-1) || new Uint8ClampedArray(24 * 42 * 4), p = sees.at(-1); ds.push(p ? apart(s, p) : 0); let k = 0; if (p) for (let j = 0; j < s.length; j += 4) if (abs(s[j] - p[j]) + abs(s[j + 1] - p[j + 1]) + abs(s[j + 2] - p[j + 2]) > 60) k++; mv.push(k / (s.length / 4)); sees.push(s); if (++i % 24 === 0) { on(i / n); await rest(); } }
    const m = mid(ds), at = []; ds.forEach((v, i) => { const nb = Math.max(ds[i - 1] || 0, ds[i + 1] || 0); if ((v > Math.max(13, m * 4) && v >= 1.6 * nb || mv[i] > .6 && v > 12 && v >= 1.25 * nb) && ts[i] - (at.length ? ts[at.at(-1)] : 0) > .22) at.push(i); });
    // to the very picture: the cut is the first one that looks like what comes after
    const cuts = at.map(i => ts[i]), ask = at.flatMap((i, k) => [.2, .4, .6, .8].map(f => [k, i, ts[i - 1] + step * f])), done = new Set(); let q = 0; if (ask.length) for await (const c of R.at(ask.map(x => x[2]), 96)) { const [k, i, t] = ask[q++]; if (!c || done.has(k)) continue; const s = look(c); if (apart(s, sees[i]) < apart(s, sees[i - 1])) { cuts[k] = R.now ?? t; done.add(k); } }
    let hits = [], loud = false; try { const p = await sound(R, file, d); if (p) { hits = hitsIn(p, 16000); loud = p.some(v => abs(v) > .01); } } catch {}
    const r = R.w / R.h; return { R, d, long: R.long, w: R.w, h: R.h, ratio: r > 1.3 ? "16:9" : r > .9 ? "1:1" : r > .7 ? "4:5" : "9:16", cuts: cuts.map(r3), pal: colours(sees.filter((_, i) => i % 6 === 0)), hits, loud };
  } catch (e) { R.close(); throw e; }
}

// ---------------------------------------------------------------- its writing: every line, with its words, its place and its time
const plain = s => s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ""), digits = s => /\p{N}/u.test(s) && s.replace(/[\p{N}\s.,:%$€£+\-/xX]/gu, "").length <= 3;
function alike(a, b) { a = plain(a); b = plain(b); if (a === b) return 1; if (!a || !b) return 0; let p = Array.from({ length: b.length + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const q = [i]; for (let j = 1; j <= b.length; j++) q[j] = Math.min(p[j] + 1, q[j - 1] + 1, p[j - 1] + (a[i - 1] !== b[j - 1])); p = q; } return 1 - p[b.length] / Math.max(a.length, b.length); }
const within = (a, b) => { a = plain(a); b = plain(b); return a.length > 1 && b.length > 1 && (a.startsWith(b) || b.startsWith(a) || a.endsWith(b) || b.endsWith(a)); };
const over = (a, b) => { const w = Math.min(a.x + a.w / 2, b.x + b.w / 2) - Math.max(a.x - a.w / 2, b.x - b.w / 2), h = Math.min(a.y + a.h / 2, b.y + b.h / 2) - Math.max(a.y - a.h / 2, b.y - b.h / 2); return w > 0 && h > 0 ? w * h / (a.w * a.h + b.w * b.h - w * h) : 0; };
// one and the same line in two pictures: its words say so, or its place does while it is still being written or counting
function same(a, b, gap) {
  const s = alike(a.t, b.t), dx = abs(a.x - b.x), dy = abs(a.y - b.y), near = dx < .16 + gap * .5 && dy < .1 + gap * .4, size = Math.max(a.h, b.h) / Math.min(a.h, b.h); if (size > 1.9) return 0; if (s > .72 && near) return s + 1 - dx - dy; const io = over(a, b), side = Math.min(abs(a.x - a.w / 2 - b.x + b.w / 2), abs(a.x + a.w / 2 - b.x - b.w / 2), dx) < .03 && dy < a.h * .5;
  if (side && size < 1.25 && within(a.t, b.t)) return .9; if (io > .45 && size < 1.3 && digits(a.t) && digits(b.t)) return .8; return io > .6 && s > .45 ? .6 + s / 4 : 0;
}
// a thumbnail of a line, to know it again without reading it again
const [sc, sg] = cv(48, 8, true); function stamp(c, q) { sg.drawImage(c, (q.x - q.w / 2) * c.width, (q.y - q.h / 2) * c.height, q.w * c.width, q.h * c.height, 0, 0, 48, 8); const p = sg.getImageData(0, 0, 48, 8).data, o = new Uint8Array(384); for (let i = 0; i < 384; i++) o[i] = p[i * 4] * .3 + p[i * 4 + 1] * .59 + p[i * 4 + 2] * .11; return o; }
const far = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += abs(a[i] - b[i]); return s / a.length; };
const [wc, wg] = cv(8, 8, true), rgb = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]), median = l => { const h = new Uint32Array(256); for (const v of l) h[v]++; let n = 0; for (let i = 0; i < 256; i++) if ((n += h[i]) * 2 >= l.length) return i; return 0; };
// the dots of a line with some room around it, laid straight: { px, w, h, m (the room, in dots), z (dots for one dot of the picture) }
export function cutOut(c, q, high, room = .45) {
  const H = c.height, W = c.width, z = Math.min(1.5, high / (q.h * H)), m = Math.round(q.h * H * z * room), w = Math.round(q.w * W * z) + 2 * m, h = Math.round(q.h * H * z) + 2 * m; wc.width = w; wc.height = h; wg.imageSmoothingQuality = "high"; wg.translate(w / 2, h / 2); wg.rotate(-(q.a || 0)); wg.scale(z, z); wg.drawImage(c, -q.x * W, -q.y * H); wg.setTransform(1, 0, 0, 1, 0, 0); return { px: wg.getImageData(0, 0, w, h).data, w, h, m, z };
}
// what a line is written in: the colour of its letters, of their edge, and of what they lie on
export function inks(o) {
  const { px, w, h, m } = o, far = m - Math.max(3, Math.min(m, (h - 2 * m) * .32)), R = [[], [], []], bins = new Map(), key = i => (px[i] >> 4) << 8 | (px[i + 1] >> 4) << 4 | px[i + 2] >> 4; let ni = 0, no = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { if (x < far || y < far || x >= w - far || y >= h - far) continue; const i = (y * w + x) * 4, inn = x >= m && x < w - m && y >= m && y < h - m, k = key(i), b = bins.get(k) || bins.set(k, [0, 0, 0, 0, 0]).get(k); if (inn) { b[0]++; ni++; } else { b[1]++; no++; if ((x + y) % 2) for (let c = 0; c < 3; c++) R[c].push(px[i + c]); } b[2] += px[i]; b[3] += px[i + 1]; b[4] += px[i + 2]; }
  const bg = R.map(median); let sp = 0; for (let i = 0; i < R[0].length; i++) sp += (abs(R[0][i] - bg[0]) + abs(R[1][i] - bg[1]) + abs(R[2][i] - bg[2])) / 3; sp /= R[0].length || 1;
  const l = [...bins.values()].map(b => { const n = b[0] + b[1]; return { c: [b[2] / n, b[3] / n, b[4] / n], in: b[0] / ni, out: b[1] / no }; }).sort((a, b) => b.in - a.in), g = []; for (const q of l) { if (q.in < .0015) break; const t = g.find(x => rgb(x.c, q.c) < 42); if (t) { const n = t.in + q.in; t.c = t.c.map((v, i) => (v * t.in + q.c[i] * q.in) / n); t.in = n; t.out += q.out; } else g.push({ ...q }); }
  // letters are inside the line and not around it; what is far from the ground counts more than what is half way to it
  for (const q of g) q.v = (q.in - Math.min(q.in, q.out * 1.1)) * Math.min(1, rgb(q.c, bg) / 140) ** (sp < 14 ? 1 : .5); g.sort((a, b) => b.v - a.v); let [a, b] = g; if (!a || a.v <= 0) return null;
  // a colour half way between the ground and a stronger one that there is more of in the line is only the soft rim of letters in that one (it is around the line too: a button's own ground)
  { const d = a.c.map((v, i) => v - bg[i]), n = Math.hypot(...d), full = g.filter(q => { const e = q.c.map((v, i) => v - bg[i]), z = Math.hypot(...e); return q !== a && q.in >= a.in && z > n * 1.15 && (d[0] * e[0] + d[1] * e[1] + d[2] * e[2]) / (n * z || 1) > .95; }).sort((x, y) => y.in - x.in)[0]; if (full) { a = full; if (b === full || b && rgb(b.c, bg) < 30) b = null; } }
  if (b && (b.v < a.v * .22 || rgb(a.c, b.c) < 90)) b = null;
  if (b) { // the edge of the letters is what touches the ground; the letters themselves are inside it
    const near = q => { let n = 0, z = 0; for (let y = 2; y < h - 2; y += 1) for (let x = 2; x < w - 2; x += 2) { const i = (y * w + x) * 4, p = [px[i], px[i + 1], px[i + 2]]; if (rgb(p, q.c) > 46) continue; n++; for (const [dx, dy] of [[-2, 0], [2, 0], [0, -2], [0, 2]]) { const j = i + (dy * w + dx) * 4, u = [px[j], px[j + 1], px[j + 2]]; if (rgb(u, a.c) > 60 && rgb(u, b.c) > 60) { z++; break; } } } return n ? z / n : 0; };
    if (near(a) > near(b) + .04 && b.in > .04) [a, b] = [b, a]; else if (near(b) < near(a) * 1.02) b = null; }
  return { c: a.c.map(Math.round), ...(b && { out: b.c.map(Math.round) }), bg, flat: sp < 14 };
}
// a strip of the picture between two heights -> how much of the ink is in each little square of it
const [vc, vg] = cv(8, 8, true); function inkMap(c, [y0, y1], ink) {
  const w = 180, h = Math.max(4, Math.round(w * (y1 - y0) * c.height / c.width)); vc.width = w; vc.height = h; vg.drawImage(c, 0, y0 * c.height, c.width, (y1 - y0) * c.height, 0, 0, w, h); const p = vg.getImageData(0, 0, w, h).data, W = w >> 1, H = h >> 1, o = new Float32Array(W * H); let sum = 0;
  for (let y = 0; y < H * 2; y++) for (let x = 0; x < w; x++) { const i = (y * w + x) * 4; let v = 0; for (const k of ink) { const e = 1 - Math.hypot(p[i] - k[0], p[i + 1] - k[1], p[i + 2] - k[2]) / 110; if (e > v) v = e; } if (v > 0) { o[(y >> 1) * W + (x >> 1)] += v / 4; sum += v / 4; } } o.sum = sum; return o;
}
const unlike = (a, b) => { let d = 0, m = 0; for (let i = 0; i < a.length; i++) { d += abs(a[i] - b[i]); m += Math.max(a[i], b[i]); } return m < 3 ? 0 : d / m; };
export async function words(S, { on = () => {}, signal } = {}) {
  const { R, d } = S, side = Math.min(720, S.w, S.h), cutIn = (a, b) => S.cuts.some(c => c > a && c <= b), segs = [0, ...S.cuts, d].map((t, i, a) => [t, a[i + 1]]).filter(([a, b]) => b - a > .08);
  const base = segs.flatMap(([a, b]) => { const L = b - a; if (L < .5) return [r3((a + b) / 2)]; const n = Math.max(2, Math.ceil(L - .3) + 1); return Array.from({ length: n }, (_, i) => r3(a + .16 + (L - .3) * i / (n - 1))); });
  await Read.open(p => on("نحضّرو القارئ (مرّة برك)", p * .15)); stop(signal); const obs = []; let old = [], pic = null, done = 0, all = base.length; const step = () => on("نقراو الكتابة", .15 + .6 * Math.min(1, ++done / all), old);
  // the lines of one picture (or of a band of it); what looks as it did before is not read again
  const one = async (c, q, was) => { const k = stamp(c, q), o = was.find(o => over(o, q) > .72 && far(o.k, k) < 8), r = o ? { t: o.t, p: o.rp } : await Read.read(c, q); return { ...q, t: r.t, rp: r.p, k, ink: o?.ink }; };
  const lines = async (c, band, was) => {
    const l = (await Read.find(c, { band })).filter(q => q.h * c.height >= 9 && q.w * c.width >= 9), got = await Promise.all(l.map(async ({ alt, ...q }) => { const a = await one(c, q, was); return !alt || a.t && a.rp > .75 ? [a] : Promise.all(alt.map(x => one(c, x, was))); }));
    return got.flat().filter(q => q.t && (q.rp > .5 || q.h > .06)).map(q => ({ ...q, ink: q.ink || inks(cutOut(c, q, 40)) }));
  };
  { let i = 0; for await (const c of R.at(base, side)) { stop(signal); const t = base[i++]; if (!c) { obs.push({ t, l: [] }); continue; } const k = stamp90(c); old = pic && differ(pic, k) < .0012 ? old.map(q => ({ ...q })) : await lines(c, null, old); pic = k; obs.push({ t, l: old, full: true }); step(); } }
  // between two of those pictures something was written, went away or moved: the band it is in is followed at 12 pictures a second, and read each time it settles
  const twin = (x, l) => l.filter(y => alike(x.t, y.t) > .85).sort((a, b) => abs(a.y - x.y) + abs(a.x - x.x) - abs(b.y - x.y) - abs(b.x - x.x))[0], still = (x, y) => y && abs(x.x - y.x) < .012 && abs(x.y - y.y) < .008 && Math.max(x.h / y.h, y.h / x.h) < 1.15, gaps = [];
  for (let i = 1; i < obs.length; i++) {
    const A = obs[i - 1], B = obs[i]; if (B.t - A.t < .12 || cutIn(A.t, B.t)) continue; const z = [], stay = [];
    for (const [l, m] of [[A.l, B.l], [B.l, A.l]]) for (const x of l) { const y = twin(x, m); if (still(x, y)) { if (l === A.l) stay.push(x); continue; } if (x.rp < .6) continue; const p = y ? [x, y] : [x]; z.push({ a: clamp(Math.min(...p.map(q => q.y - q.h * 1.05)), 0, 1), b: clamp(Math.max(...p.map(q => q.y + q.h * 1.05)), 0, 1), l: [x] }); }
    if (!z.length) continue; z.sort((a, b) => a.a - b.a); for (let k = 1; k < z.length; k++) if (z[k].a < z[k - 1].b - .01) { z[k - 1].b = Math.max(z[k - 1].b, z[k].b); z[k - 1].l.push(...z[k].l); z.splice(k--, 1); }
    const n = Math.max(2, Math.round((B.t - A.t) * 12)); gaps.push({ A, B, z, stay, ts: Array.from({ length: n + 1 }, (_, k) => r3(A.t + (B.t - A.t) * k / n)), f: [] });
  }
  async function settle(g) { for (let zi = 0; zi < g.z.length; zi++) {
    const z = g.z[zi], f = g.f.map(x => x?.[zi]).filter(Boolean), runs = []; if (f.length < 2) continue; const ds = f.map((x, i) => i ? unlike(x.v, f[i - 1].v) : 0); let a = 0; for (let j = 1; j <= f.length; j++) if (j === f.length || ds[j] > .3 || unlike(f[a].v, f[j].v) > .42) { runs.push([a, j - 1]); a = j; }
    let l = runs.filter(([a, b]) => b > a || a === 0 || b === f.length - 1); while (l.length > 2 + (g.B.t - g.A.t) * 7) { const k = l.slice(1, -1).reduce((m, r) => r[1] - r[0] < m[1] - m[0] ? r : m); l.splice(l.indexOf(k), 1); }
    const inZ = l => l.filter(q => q.y > z.a && q.y < z.b), full = x => { const [k, kg] = cv(x.k.width, x.H); kg.drawImage(x.k, 0, Math.round(z.a * x.H)); return k; }, stay = inZ(g.stay); let was = inZ(g.A.l);
    for (const [a, b] of l) {
      let got; if (a === 0) got = inZ(g.A.l); else if (b === f.length - 1) got = inZ(g.B.l);
      else { let m = b; for (let j = b; j >= Math.max(a, b - 8); j--) if ((ds[j] || 0) + (ds[j + 1] || 0) < (ds[m] || 0) + (ds[m + 1] || 0) - .02) m = j; got = await lines(full(f[m]), [z.a, z.b], was); got.push(...stay.filter(q => !got.some(o => over(o, q) > .4))); was = got; }
      if (a) obs.push({ t: f[a].t, l: got, z }); if (b > a && b < f.length - 1) obs.push({ t: f[b].t, l: got, z });
    } } }
  if (gaps.length) { const ask = gaps.flatMap(g => g.ts.map(t => [g, t])); all = done + ask.length / 4; let i = 0;
    for await (const c of R.at(ask.map(x => x[1]), side)) { stop(signal); const [g, t] = ask[i++]; if (i % 4 === 0) step(); g.f.push(c ? g.z.map(z => { const [k, kg] = cv(c.width, (z.b - z.a) * c.height); kg.drawImage(c, 0, -z.a * c.height); return { t, k, H: c.height, v: inkMap(c, [z.a, z.b], z.l.map(q => q.ink?.c).filter(Boolean)) }; }) : null); if (t === g.ts.at(-1)) { await settle(g); g.f = null; } } }
  // the same line from picture to picture
  obs.sort((a, b) => a.t - b.t); const live = [], out = [], says = (o, q) => !o.z || q.y > o.z.a && q.y < o.z.b, end = q => { live.splice(live.indexOf(q), 1); out.push(q); };
  obs.forEach((o, k) => {
    const t = o.t, seen = live.filter(q => says(o, q.on.at(-1))), pairs = [], took = new Set(), used = new Set();
    for (const q of seen) { const e = q.on.at(-1), g = t - e.at, cut = cutIn(e.at, t); if (g < 1.6) o.l.forEach((x, i) => { const v = cut && !(alike(e.t, x.t) > .85 && over(e, x) > .5) ? 0 : same(e, x, Math.min(g, .5)); if (v) pairs.push([v, q, i]); }); }
    for (const [, q, i] of pairs.sort((a, b) => b[0] - a[0])) { if (took.has(i) || used.has(q)) continue; took.add(i); used.add(q); q.on.push({ ...o.l[i], at: t }); q.miss = null; q.no = 0; }
    for (const q of seen) if (!used.has(q)) { q.miss ??= t; q.no = (q.no || 0) + 1; const g = t - q.on.at(-1).at; if (g > .9 || q.no > 1 && g > .5) end(q); }
    o.l.forEach((x, i) => { if (took.has(i)) return; let lo = 0; for (let j = k - 1; j >= 0; j--) if (obs[j].t < t && says(obs[j], x)) { lo = obs[j].t; break; } live.push({ on: [{ ...x, at: t }], lo }); });
  });
  out.push(...live); joined(out, cutIn); let L = out.map(q => shape(q, S)).filter(Boolean);
  // a weak look at letters that were still moving, where a better one stands, is nothing; so is a lone letter that was hardly read
  L = L.filter(q => { const n = plain(q.txt).length, better = L.some(o => o !== q && o.p > q.p && over(o.box, q.box) > .3 && o.t0 - .7 < q.t1 && o.t1 + .7 > q.t0); return q.p > .8 ? n > 1 || q.n > 1 && q.p > .9 : q.n > 1 && n > 2 && !better && (q.p > .6 || q.box.h > .05); });
  L = whole(L, S.w / S.h); L.sort((a, b) => a.t0 - b.t0 || a.box.y - b.box.y).forEach((q, i) => { q.id = "w" + (i + 1); }); return L;
}
// the same words that were lost for a moment (while they went from one place to another, or behind something) are one line
function joined(l, cutIn) {
  const said = q => { const v = new Map(); for (const x of q.on) v.set(x.t, (v.get(x.t) || 0) + x.rp ** 4); return [...v].sort((a, b) => b[1] - a[1])[0][0]; }; l.sort((a, b) => a.on[0].at - b.on[0].at);
  for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) {
    const a = l[i], b = l[j], e = a.on.at(-1), f = b.on[0], g = f.at - e.at; if (g > 1.2) break; if (g <= 0 || cutIn(e.at, f.at) || Math.max(alike(e.t, f.t), alike(said(a), said(b)), within(e.t, f.t) ? .9 : 0) < .85) continue;
    const near = abs(e.x - f.x) < .16 + g * .3 && abs(e.y - f.y) < .1 + g * .3, big = Math.max(e.h, f.h) / Math.min(e.h, f.h), rival = l.some(q => q !== a && q !== b && q.on[0].at <= f.at && q.on.at(-1).at >= e.at && alike(said(q), said(b)) > .85); if (big > (rival ? near ? 2.2 : 1.6 : abs(e.x - f.x) < .025 && abs(e.y - f.y) < .02 ? 9 : near ? 4 : 1.6) || !near && rival) continue;
    a.on.push(...b.on); a.miss = b.miss; l.splice(j, 1); j = i;
  }
}
// words side by side that come and go together, at one height and one size, are one line
function whole(L, r) {
  const ar = /[\u0590-\u08ff]/; for (let i = 0; i < L.length; i++) for (let j = 0; j < L.length; j++) {
    const a = L[i], b = L[j]; const lean = abs((a?.box.a || 0) - (b?.box.a || 0)), loose = lean > .04; if (i === j || !a || !b || a.box.x > b.box.x || abs(a.box.y - b.box.y) > (loose ? .4 : .22) * Math.min(a.box.h, b.box.h) || Math.max(a.box.h, b.box.h) / Math.min(a.box.h, b.box.h) > (loose ? 1.85 : 1.35) || lean > .26 || loose && !(a.ink && b.ink && rgb(a.ink.c, b.ink.c) < 40) || a.run || b.run || digits(a.txt) || digits(b.txt)) continue; const gap = (b.box.x - b.box.w / 2 - a.box.x - a.box.w / 2) * r / a.box.h, both = Math.min(a.t1, b.t1) - Math.max(a.t0, b.t0), all = Math.max(a.t1, b.t1) - Math.min(a.t0, b.t0);
    if (gap < -.5 || gap > .45 || both < all * .5 || abs(a.t1 - b.t1) > .5 || abs(a.t0 - b.t0) > .9 || a.ink && b.ink && rgb(a.ink.c, b.ink.c) > 70) continue; const x0 = Math.min(a.box.x - a.box.w / 2, b.box.x - b.box.w / 2), x1 = Math.max(a.box.x + a.box.w / 2, b.box.x + b.box.w / 2), h = Math.max(a.box.h, b.box.h), [c, d] = a.t0 >= b.t0 ? [a, b] : [b, a], rtl = ar.test(a.txt + b.txt), t = clamp(c.t, Math.max(a.still[0], b.still[0]), Math.max(Math.max(a.still[0], b.still[0]), Math.min(a.still[1], b.still[1])));
    L[i] = { ...c, txt: rtl ? b.txt + " " + a.txt : a.txt + " " + b.txt, p: Math.min(a.p, b.p), t, still: [Math.max(a.still[0], b.still[0]), Math.min(a.still[1], b.still[1])], box: { x: r3((x0 + x1) / 2), y: r3((a.box.y + b.box.y) / 2), w: r3(x1 - x0), h: r3(h), a: loose ? 0 : c.box.a }, t0: Math.min(a.t0, b.t0), t1: Math.max(a.t1, b.t1), lo: Math.min(a.lo, b.lo), hi: Math.max(a.hi, b.hi), n: a.n + b.n }; L.splice(j, 1); i = -1; break;
  } return L;
}
const [bc, bgx] = cv(90, 160, true); const stamp90 = c => { bgx.drawImage(c, 0, 0, 90, 160); return bgx.getImageData(0, 0, 90, 160).data.slice(); }, differ = (a, b) => { let n = 0; for (let i = 0; i < a.length; i += 4) if (abs(a[i] - b[i]) + abs(a[i + 1] - b[i + 1]) + abs(a[i + 2] - b[i + 2]) > 54) n++; return n / (a.length / 4); };
// the pictures it was seen in -> one line: the words as they are when it is whole, where it rests, between which seconds
function shape(q, S) {
  const l = q.on, grown = l.length > 2 && within(l[0].t, l.at(-1).t) && plain(l.at(-1).t).length > plain(l[0].t).length * 1.4, full = Math.max(...l.filter(x => x.rp > .8).map(x => plain(x.t).length), 0), votes = new Map(); for (const x of l) if (!grown || plain(x.t).length > full * .85) votes.set(x.t, (votes.get(x.t) || 0) + x.rp ** 4); if (!votes.size) return null;
  const txt = [...votes].sort((a, b) => b[1] - a[1])[0][0], whole = l.filter(x => alike(x.t, txt) > .8), best = [...whole].sort((a, b) => b.rp - a.rp || b.w - a.w)[0] || l[0], con = x => x.ink?.c && x.ink.bg ? rgb(x.ink.c, x.ink.bg) : 0, top = Math.max(1, ...whole.map(con)), usual = x => { const v = l.filter(o => o.t === x.t).map(o => o.w).sort((a, b) => a - b); return v[v.length >> 1]; }, move = x => { const i = l.indexOf(x), a = l[i - 1], b = l[i + 1], m = o => o ? abs(o.x - x.x) + abs(o.y - x.y) + abs(o.h - x.h) : .02; return m(a) + m(b) - x.rp * .02 + (x.at - q.lo < .3 ? .03 : 0) + (q.miss && q.miss - x.at < .2 ? .01 : 0) + (1 - con(x) / top) * .06 + Math.min(.05, abs(x.w / usual(x) - 1) * .12); }; let quiet = [...whole].sort((a, b) => move(a) - move(b))[0] || best; if (best.rp < .6 && best.h < .05 || !/[\p{L}\p{N}]/u.test(txt)) return null;
  // a number that counts: another one in nearly every picture, or on its way to the one it stops at in big steps
  const num = x => { const m = x.t.replace(/[\s,](?=\d{3})/g, "").match(/\d+(\.\d+)?/); return m ? +m[0] : null; }, way = l.filter(x => x.rp > .7).map(num).filter(v => v != null).filter((v, i, a) => v !== a[i - 1]), goes = way.length > 2 && new Set(way).size === way.length && (way.every((v, i) => !i || v > way[i - 1]) || way.every((v, i) => !i || v < way[i - 1])) && way.some((v, i) => i && abs(v - way[i - 1]) > 3);
  const run = digits(txt) && (goes || new Set(l.map(x => x.t)).size > Math.max(2, l.length * .4)), from = S.cuts.filter(c => c <= l[0].at).at(-1) ?? 0, to = S.cuts.find(c => c > l.at(-1).at) ?? S.d;
  // a clock, a date: the same place says one number after another
  const nums = x => (x.t.match(/\p{N}+/gu) || []).join(), said = new Map(); if (!run && !grown && /\p{N}/u.test(quiet.t)) for (const x of l) if (x.rp > .8 && nums(x) && abs(x.h / quiet.h - 1) < .25 && abs(x.y - quiet.y) < quiet.h * .6 && over(x, quiet) > .4) said.set(nums(x), (said.get(nums(x)) || 0) + 1); const turns = said.size > 2; if (turns) { const n = Math.max(2, Math.ceil(l.length / 3)), first = l.slice(0, n).map(nums).filter(Boolean).sort((a, b) => said.get(b) - said.get(a))[0], g = l.filter((x, i) => i < n && nums(x) === first && x.rp > .8); if (g.length) quiet = g.sort((a, b) => move(a) - move(b))[0]; }
  const k = l.indexOf(quiet), calm = x => abs(x.x - quiet.x) < .006 && abs(x.y - quiet.y) < .005 && abs(x.h / quiet.h - 1) < .06 && abs(x.w / quiet.w - 1) < .05; let a = k, b = k; while (a && calm(l[a - 1])) a--; while (b < l.length - 1 && calm(l[b + 1])) b++;
  const s0 = l[a].at, s1 = l[b].at, d = Math.min(.12, (s1 - s0) * .3);      // (not in its first or last picture)
  return { txt: turns ? quiet.t : txt, p: r3(best.rp), t: r3(clamp(quiet.at, s0 + d, s1 - d)), still: [s0, s1], box: { x: r3(quiet.x), y: r3(quiet.y), w: r3(quiet.w), h: r3(quiet.h), a: r3(quiet.a || 0) }, t0: l[0].at, t1: l.at(-1).at, lo: Math.max(from, q.lo), hi: Math.min(to, q.miss ?? S.d), from, to, ink: quiet.ink, ...(run && { run: l.map(x => [x.at, x.t]) }), ...(turns && (() => { const i = l.findIndex(x => x.at > quiet.at && nums(x) && nums(x) !== nums(quiet)), g = l.filter(x => x.rp > .7 && abs(x.y - quiet.y) < quiet.h * .5); return { turns: i > 0 ? l[i - 1].at : quiet.at, span: [r3(Math.min(...g.map(x => x.x - x.w / 2))), r3(Math.max(...g.map(x => x.x + x.w / 2)))] }; })()), ...(grown && { grown: true }), n: l.length };
}
