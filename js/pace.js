// ⚡ 6.7 a speed that changes by itself inside one piece: quick, slow on the best moment, quick again.
// Every curve is the place in the file (0 to 1) for each moment of the piece (0 to 1). The length of the piece stays (out - in) / speed, so nothing else has to know.
const N = 200;
// what the speed does along the piece, relative; k: moments of the piece (0 to 1) and how quick there
const SHAPE = { montage: [[0, 2.2], [.2, 2.2], [.38, .45], [.62, .45], [.8, 2.2], [1, 2.2]], hero: [[0, 1.5], [.3, 1.5], [.5, .35], [.72, .35], [.9, 1.5], [1, 1.5]], bullet: [[0, 3], [.28, 3], [.36, .3], [.66, .3], [.74, 3], [1, 3]], start: [[0, 2.6], [.3, 2.2], [.6, .6], [1, .5]], finish: [[0, .5], [.4, .6], [.7, 2.2], [1, 2.6]], jump: [[0, .6], [.2, 2.6], [.4, .6], [.6, 2.6], [.8, .6], [1, 2.6]] };
export const CURVES = { none: "عادية", montage: "سريع بطيء سريع", hero: "لحظة البطل", bullet: "رصاصة", start: "تبدا سريعة", finish: "توفى سريعة", jump: "نطّات" };
const smooth = u => u * u * (3 - 2 * u), quick = (l, u) => { const i = l.findIndex(q => q[0] >= u); if (i <= 0) return l[0][1]; const [a, x] = l[i - 1], [b, y] = l[i]; return x + (y - x) * smooth((u - a) / (b - a || 1)); };
const TAB = {}; const tab = k => TAB[k] ??= (() => { const l = SHAPE[k], f = new Float32Array(N + 1); for (let i = 1; i <= N; i++) f[i] = f[i - 1] + quick(l, (i - .5) / N); const all = f[N]; for (let i = 0; i <= N; i++) f[i] /= all; return f; })();
const F = (k, u) => { const t = tab(k), x = Math.min(N, Math.max(0, u * N)), i = Math.min(N - 1, Math.floor(x)); return t[i] + (t[i + 1] - t[i]) * (x - i); };
const has = c => c.curve && SHAPE[c.curve.k], len = c => (c.out - c.in) / (c.speed || 1);
// the second of the file that is seen x seconds after the beginning of the piece
export function sec(c, x) { if (!has(c)) return c.in + x * (c.speed || 1); const { k, a = 0, b = 1 } = c.curve, u = Math.min(1, Math.max(0, x / len(c))), f0 = F(k, a), f1 = F(k, b); return c.in + (c.out - c.in) * (F(k, a + (b - a) * u) - f0) / (f1 - f0 || 1); }
export function rate(c, x) { if (!has(c)) return c.speed || 1; const l = len(c), h = Math.min(.02, l / 20), a = Math.max(0, x - h), b = Math.min(l, x + h); return Math.min(8, Math.max(.1, (sec(c, b) - sec(c, a)) / (b - a))); }
// one piece cut in two: each half keeps its part of the curve, and its own length
export function cut(c, x) { if (!has(c)) return [{}, {}]; const { k, a = 0, b = 1 } = c.curve, l = len(c), q = a + (b - a) * x / l, m = sec(c, x); return [{ curve: { k, a, b: q }, speed: (m - c.in) / x }, { curve: { k, a: q, b }, speed: (c.out - m) / (l - x) }]; }
export const rates = (c, from, d, n = 64) => Float32Array.from({ length: n }, (_, i) => rate(c, from + d * i / (n - 1)));
// a small drawing of it, for its button
export const icon = k => { const l = SHAPE[k] || [[0, 1], [1, 1]]; return "M" + Array.from({ length: 23 }, (_, i) => `${(1 + i).toFixed(0)} ${(21 - Math.min(18, quick(l, i / 22) * 5.8)).toFixed(1)}`).join("L"); };
