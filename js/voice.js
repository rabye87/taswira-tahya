// 🎚️ 4.7 the sound, worked on by the phone itself: noise taken out, the voice evened, funny voices, and the beat of any song. By code only
const TAU = Math.PI * 2, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), rest = () => new Promise(r => setTimeout(r));
function fft(re, im, inv) {
  const n = re.length; for (let i = 1, j = 0; i < n; i++) { let b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; } }
  for (let l = 2; l <= n; l <<= 1) { const a = TAU / l * (inv ? 1 : -1), h = l >> 1, wr = Math.cos(a), wi = Math.sin(a); for (let i = 0; i < n; i += l) { let c = 1, s = 0; for (let k = i; k < i + h; k++) { const q = k + h, x = re[q] * c - im[q] * s, y = re[q] * s + im[q] * c; re[q] = re[k] - x; im[q] = im[k] - y; re[k] += x; im[k] += y; const t = c * wr - s * wi; s = c * wi + s * wr; c = t; } } }
  if (inv) for (let i = 0; i < n; i++) { re[i] /= n; im[i] /= n; }
}
const N = 1024, HOP = 256, WIN = Float32Array.from({ length: N }, (_, i) => Math.sin(Math.PI * (i + .5) / N));
// every short piece of the sound goes through f(re, im, k) and is laid back over its neighbours
async function pieces(d, f, onP) {
  const out = new Float32Array(d.length + N), re = new Float64Array(N), im = new Float64Array(N), n = Math.ceil(d.length / HOP) + 3;
  for (let k = 0; k < n; k++) { const o = (k - 3) * HOP; for (let i = 0; i < N; i++) { re[i] = (d[o + i] || 0) * WIN[i]; im[i] = 0; } fft(re, im); f(re, im, k); fft(re, im, true); for (let i = 0; i < N; i++) if (o + i >= 0) out[o + i] += re[i] * WIN[i] / 2; if (k % 400 === 399) { onP?.(k / n); await rest(); } }
  return out.subarray(0, d.length);
}
const mirror = (re, im) => { for (let i = 1; i < N / 2; i++) { re[N - i] = re[i]; im[N - i] = -im[i]; } im[0] = im[N / 2] = 0; };

// the steady noise under the voice (fan, wind, street, hiss) is measured where nobody speaks and taken out; then rumble goes and the voice is evened
export async function clean(d, rate, onP) {
  const B = N / 2 + 1, frames = []; await pieces(d, (re, im) => { const m = new Float32Array(B); for (let i = 0; i < B; i++) m[i] = re[i] ** 2 + im[i] ** 2; frames.push(m); }, p => onP?.(p * .4));
  const loud = frames.map(m => m.reduce((a, b) => a + b, 0)), real = loud.map((v, i) => [v, i]).filter(([v]) => v > 1e-7).sort((a, b) => a[0] - b[0]), quiet = real.slice(0, Math.max(6, Math.floor(real.length * .12))), noise = new Float32Array(B);
  if (!real.length) return d.slice(); for (const [, i] of quiet) for (let q = 0; q < B; q++) noise[q] += frames[i][q] / quiet.length;
  for (let q = 1; q < B - 1; q++) noise[q] = (noise[q - 1] + noise[q] * 2 + noise[q + 1]) / 4;
  const gain = new Float32Array(B).fill(1), snr = new Float32Array(B).fill(1), low = Math.round(75 * N / rate), g = new Float32Array(B);
  const out = await pieces(d, (re, im, k) => {
    for (let q = 0; q < B; q++) { const post = Math.max(0, frames[k][q] / (noise[q] * 1.6 + 1e-12) - 1), pre = .94 * gain[q] ** 2 * snr[q] + .06 * post; snr[q] = post; g[q] = Math.max(.09, pre / (1 + pre)); if (q < low) g[q] = 0; }
    for (let q = 0; q < B; q++) { gain[q] = q && q < B - 1 ? (g[q - 1] + g[q] * 2 + g[q + 1]) / 4 : g[q]; re[q] *= gain[q]; im[q] *= gain[q]; } mirror(re, im);
  }, p => onP?.(.4 + p * .5));
  return even(out, rate);
}
// soft words come up, loud ones come down, silence stays silent; the whole ends at a normal loudness
export function even(d, rate) {
  const h = Math.round(rate / 50), n = Math.ceil(d.length / h), e = new Float32Array(n); for (let i = 0; i < n; i++) { let s = 0; const z = Math.min(d.length, (i + 1) * h); for (let j = i * h; j < z; j++) s += d[j] ** 2; e[i] = Math.sqrt(s / h); }
  const top = [...e].sort((a, b) => a - b)[Math.floor(n * .95)] || 0; if (top < 1e-4) return d; const out = new Float32Array(d.length), want = .13; let env = top, g = want / top;
  const G = Float32Array.from(e, v => { env = v > env ? env + (v - env) * .5 : env + (v - env) * .06; const t = v < top * .06 ? Math.min(g, want / top) : clamp(want / Math.max(env, top * .25), .3, 12); return g += (t - g) * (t < g ? .4 : .12); });
  let peak = 0; for (let i = 0; i < d.length; i++) { const x = i / h - .5, a = clamp(Math.floor(x), 0, n - 1), b = Math.min(n - 1, a + 1), q = clamp(x - a, 0, 1); let v = d[i] * (G[a] * (1 - q) + G[b] * q); if (Math.abs(v) > .7) v = Math.sign(v) * (.7 + .28 * Math.tanh((Math.abs(v) - .7) / .28)); out[i] = v; peak = Math.max(peak, Math.abs(v)); }
  return out;
}

export const VOICES = { none: "كيف ما هو", clean: "نظيف", deep: "خشين", high: "رقيق", kid: "كرتون", robot: "روبو", phone: "تلفون", echo: "صدى", hall: "قاعة كبيرة", giant: "وحش" };
// same length, higher or lower: small grains laid where they fit each other best (WSOLA), then read faster or slower
async function pitch(d, rate, k) {
  const W = Math.round(rate * .046) & ~1, S = W >> 1, R = Math.round(rate * .012), n = Math.floor(d.length * k), y = new Float32Array(n + W * 2), w = Float32Array.from({ length: W }, (_, i) => .5 - .5 * Math.cos(TAU * (i + .5) / W)); let was = 0;
  for (let o = 0, c = 0; o < n; o += S, c++) {
    const want = Math.round(o / k); let best = want; if (c) { const ref = was + S; let top = -Infinity; for (let q = -R; q <= R; q += 4) { const p = want + q; if (p < 0) continue; let s = 0, e = 1e-9; for (let i = 0; i < S; i += 6) { const v = d[p + i] || 0; s += v * (d[ref + i] || 0); e += v * v; } s /= Math.sqrt(e); if (s > top) { top = s; best = p; } } }
    for (let i = 0; i < W; i++) y[o + i] += (d[best + i] || 0) * w[i]; was = best; if (c % 200 === 199) await rest();
  }
  const out = new Float32Array(d.length); for (let i = 0; i < out.length; i++) { const x = i * k, a = Math.floor(x), q = x - a; out[i] = (y[a] || 0) * (1 - q) + (y[a + 1] || 0) * q; } return out;
}
const band = (d, rate, lo, hi) => { const out = new Float32Array(d.length), a = Math.exp(-TAU * lo / rate), b = Math.exp(-TAU * hi / rate); let l = 0, l2 = 0, h = 0, h2 = 0; for (let i = 0; i < d.length; i++) { h = (1 - a) * d[i] + a * h; const u = d[i] - h; h2 = (1 - a) * u + a * h2; const v = u - h2; l = (1 - b) * v + b * l; l2 = (1 - b) * l + b * l2; out[i] = l2; } return out; };
const rms = d => { let s = 0; for (const v of d) s += v * v; return Math.sqrt(s / (d.length || 1)); };
export async function voice(d, rate, k, onP) {
  if (k === "clean") return clean(d, rate, onP); const r0 = rms(d); let o = d;
  if (k === "deep") o = await pitch(d, rate, .8); if (k === "high") o = await pitch(d, rate, 1.28); if (k === "kid") o = await pitch(d, rate, 1.6);
  if (k === "giant") { o = await pitch(d, rate, .62); const z = Math.round(rate * .045); o = o.map((v, i) => v + .35 * (o[i - z] || 0)); }
  if (k === "robot") o = await pieces(d, (re, im) => { for (let q = 0; q <= N / 2; q++) { re[q] = Math.hypot(re[q], im[q]); im[q] = 0; } mirror(re, im); }, onP);            // every piece starts at the same point of the wave: one flat note
  if (k === "phone") o = band(d, rate, 380, 3000).map(v => Math.tanh(v * 5 / (r0 * 8 + .02)) * .4);
  if (k === "echo") { const z = Math.round(rate * .27); o = Float32Array.from(d); for (let i = z; i < o.length; i++) o[i] += o[i - z] * .42; }
  if (k === "hall") { const L = [.0297, .0371, .0411, .0437, .0533, .0677].map(s => Math.round(s * rate)), b = L.map(n => new Float32Array(n)), low = new Float32Array(L.length); o = new Float32Array(d.length); for (let i = 0; i < d.length; i++) { let s = 0; for (let q = 0; q < L.length; q++) { const j = i % L[q], v = b[q][j]; low[q] = low[q] * .35 + v * .65; b[q][j] = d[i] + low[q] * .84; s += q & 1 ? -v : v; } o[i] = d[i] * .8 + s * .16; } }
  const r1 = rms(o), g = r1 > 1e-6 ? Math.min(8, r0 / r1) : 1; return Float32Array.from(o, v => { v *= g; return Math.abs(v) > .85 ? Math.sign(v) * (.85 + .14 * Math.tanh((Math.abs(v) - .85) / .14)) : v; });
}

// ------------------------------------------------------------------ the beat of any song -> { bpm, first: second of the first beat, sure } or null
export function beat(d, rate) {
  const h = Math.round(rate / 100), n = Math.floor(d.length / h), lo = Math.exp(-TAU * 180 / rate), E = new Float32Array(n), F = new Float32Array(n); let l = 0;
  for (let i = 0; i < n; i++) { let a = 0, b = 0; for (let j = i * h; j < (i + 1) * h; j++) { l = (1 - lo) * d[j] + lo * l; a += l * l; b += (d[j] - l) ** 2; } E[i] = Math.log(1e-6 + a / h); F[i] = Math.log(1e-6 + b / h); }
  const on = new Float32Array(n); for (let i = 2; i < n; i++) on[i] = Math.max(0, E[i] - E[i - 2]) + .6 * Math.max(0, F[i] - F[i - 2]); let m = 0; for (const v of on) m += v / n; for (let i = 0; i < n; i++) on[i] = Math.max(0, on[i] - m); if (n < 300) return null;
  const at = x => { const a = Math.floor(x), q = x - a; return (on[a] || 0) * (1 - q) + (on[a + 1] || 0) * q; }, near = x => Math.max(at(x - 1), at(x), at(x + 1));
  const ac = lag => { let s = 0; for (let i = 0; i + lag < n; i++) s += on[i] * at(i + lag); return s / (n - lag); }; let best = [0, 0], sum = 0, c = 0;
  for (let bpm = 60; bpm <= 180; bpm += .5) { const lag = 6000 / bpm, s = (ac(lag) + .5 * ac(lag * 2) + .25 * ac(lag * 4)) * Math.exp(-.5 * (Math.log2(bpm / 118) / .9) ** 2); sum += s; c++; if (s > best[0]) best = [s, bpm]; }
  let fine = [0, best[1], 0]; for (let bpm = best[1] - .75; bpm <= best[1] + .75; bpm += .05) { const lag = 6000 / bpm; for (let p = 0; p < lag; p += 1) { let s = 0; for (let x = p; x < n; x += lag) s += near(x); s /= n / lag; if (s > fine[0]) fine = [s, bpm, p]; } }
  const sure = best[0] / (sum / c || 1); return sure < 1.35 ? null : { bpm: Math.round(fine[1] * 100) / 100, first: Math.round(fine[2]) / 100 + .01, sure: Math.round(sure * 100) / 100 };
}
