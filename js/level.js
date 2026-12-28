// 🔊 9.0 the finished sound as loud as the platforms play it (−14 LUFS, the way TikTok, YouTube and Instagram measure it: ITU-R BS.1770), and never over
// the top: a peak is held down gently before it comes. Somebody who turned everything down keeps it down.
const HP = [[1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, .73248077421585], [1, -2, 1, -1.99004745483398, .99007225036621]];      // the ear's curve, for 48 000 a second
export const TARGET = -14;
// how loud the whole of it is; channels: Float32Array[] at 48 kHz -> LUFS, or -Infinity when there is nothing to hear
export function lufs(channels, rate = 48000) {
  const step = Math.round(rate / 10), n = Math.floor(channels[0].length / step); if (n < 1) return -Infinity; const E = new Float64Array(n);
  for (const ch of channels) { let a1 = 0, a2 = 0, b1 = 0, b2 = 0, c1 = 0, c2 = 0, e1 = 0, e2 = 0; const [p, q] = HP; for (let i = 0, k = 0; k < n; k++) { let s = 0; for (const end = i + step; i < end; i++) { const x = ch[i], y = p[0] * x + p[1] * a1 + p[2] * a2 - p[3] * b1 - p[4] * b2; a2 = a1; a1 = x; b2 = b1; b1 = y; const z = q[0] * y + q[1] * c1 + q[2] * c2 - q[3] * e1 - q[4] * e2; c2 = c1; c1 = y; e2 = e1; e1 = z; s += z * z; } E[k] += s / step; } }
  const w = Math.min(4, n), B = []; for (let k = 0; k + w <= n; k++) { let s = 0; for (let j = 0; j < w; j++) s += E[k + j]; B.push(s / w); } const db = v => -.691 + 10 * Math.log10(v || 1e-20), mean = l => l.reduce((s, v) => s + v, 0) / l.length;
  let l = B.filter(v => db(v) > -70); if (!l.length) return -Infinity; const gate = db(mean(l)) - 10; l = l.filter(v => db(v) > gate); return l.length ? db(mean(l)) : -Infinity;
}
// peaks above the top are held, from a little before to a little after
export function limit(channels, gain, top = .891) {
  const S = 64, L = 5, len = channels[0].length, n = Math.ceil(len / S), need = new Float32Array(n + L).fill(1); for (let k = 0; k < n; k++) { let p = 0; for (const ch of channels) for (let i = k * S, e = Math.min(len, i + S); i < e; i++) { const v = Math.abs(ch[i]); if (v > p) p = v; } p *= gain; if (p > top) need[k] = top / p; }
  let was = 1; for (let k = 0; k < n; k++) { let g = need[k]; for (let j = 1; j <= L; j++) if (need[k + j] < g) g = need[k + j]; g = Math.min(g, was + .006); for (const ch of channels) for (let i = k * S, e = Math.min(len, i + S), j = 0; i < e; i++, j++) ch[i] *= gain * (was + (g - was) * (j + 1) / S); was = g; }
}
// buf: an AudioBuffer at 48 kHz, changed in place. ask: how loud the person wants it against the usual (1), at most 1
export function even(buf, ask = 1, most = 14) {
  const l = Array.from({ length: buf.numberOfChannels }, (_, i) => buf.getChannelData(i)), was = lufs(l, buf.sampleRate); if (!Number.isFinite(was) || was < -58 || ask <= 0) return { was, gain: 1 };
  const db = Math.min(most, TARGET + 20 * Math.log10(Math.min(1, ask)) - was), gain = 10 ** (db / 20); limit(l, gain); return { was, gain };
}
// the loudness the person left in this project: the strongest of what they hear (music comes in at .55 by itself)
export function asked(p, kind) { let v = 0; for (const c of p.clips) if (kind(c.bed?.m || c.m) === "video") v = Math.max(v, c.vol ?? 1); for (const o of p.over) if (o.m && !o.mg && kind(o.m) === "video") v = Math.max(v, o.vol ?? 1); for (const a of p.audio) v = Math.max(v, a.music ? a.vol / .55 : a.fx ? a.vol / .8 : a.vol); return Math.min(1, v); }
