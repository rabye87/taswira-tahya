// 🎥 8.0 a video filmed by a hand that shakes stands still: how the whole picture moves from one frame to the next is measured on small grey
// pictures (a slide and a small turn; what moves by itself in it is left out), the road of the camera is made smooth, and each frame is put back on it.
// Nothing leaves the phone. m.sh = { t, x, y, r, z, was, left }: for the frame of the second t[i], where it goes, in parts of the picture's width and height.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), SIDE = 176, LEAST = 1.03, MOST = 1.24;

// ------------------------------------------------------------------ one grey picture and its smaller ones
function half(a, w, h) { const W = w >> 1, H = h >> 1, o = new Float32Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = y * 2 * w + x * 2; o[y * W + x] = (a[i] + a[i + 1] + a[i + w] + a[i + w + 1]) / 4; } return { a: o, w: W, h: H }; }
function slopes(p) { const { a, w, h } = p, gx = new Float32Array(w * h), gy = new Float32Array(w * h); for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const i = y * w + x; gx[i] = (a[i + 1] - a[i - 1]) / 2; gy[i] = (a[i + w] - a[i - w]) / 2; } p.gx = gx; p.gy = gy; return p; }
export function levels(px, w, h) { const a = new Float32Array(w * h); for (let i = 0; i < a.length; i++) a[i] = px[i * 4] * .3 + px[i * 4 + 1] * .59 + px[i * 4 + 2] * .11; const l = [slopes({ a, w, h })]; while (Math.min(l.at(-1).w, l.at(-1).h) > 40) { const p = l.at(-1); l.push(slopes(half(p.a, p.w, p.h))); } return l; }
function solve(M, b) { const n = b.length; for (let i = 0; i < n; i++) { let p = i; for (let k = i + 1; k < n; k++) if (Math.abs(M[k][i]) > Math.abs(M[p][i])) p = k; if (Math.abs(M[p][i]) < 1e-9) return null; [M[i], M[p]] = [M[p], M[i]]; [b[i], b[p]] = [b[p], b[i]]; for (let k = i + 1; k < n; k++) { const f = M[k][i] / M[i][i]; for (let j = i; j < n; j++) M[k][j] -= f * M[i][j]; b[k] -= f * b[i]; } } for (let i = n - 1; i >= 0; i--) { for (let j = i + 1; j < n; j++) b[i] -= M[i][j] * b[j]; b[i] /= M[i][i]; } return b; }
// where the things of picture A are in picture B: a slide (points of the biggest one), a turn, a size; bad: how unlike they are after that
export function between(A, B, from = [0, 0, 0, 0]) {
  const p = [...from]; let bad = 0, sure = 0;
  for (let L = A.length - 1; L >= 0; L--) {
    const a = A[L], b = B[L].a, { w, h } = a, k = 2 ** L, cx = (w - 1) / 2, cy = (h - 1) / 2, st = L ? 1 : 2; let last = 1e9;
    for (let it = 0; it < (L ? 9 : 5); it++) {
      const M = [0, 1, 2, 3].map(() => [0, 0, 0, 0]), v = [0, 0, 0, 0], tx = p[0] / k, ty = p[1] / k, c = (1 + p[3]) * Math.cos(p[2]), s = (1 + p[3]) * Math.sin(p[2]), tol = it < 2 ? 40 : 16; let sum = 0, n = 0, inn = 0;
      for (let y = 2; y < h - 2; y += st) for (let x = 2; x < w - 2; x += st) {
        const i = y * w + x, u = x - cx, q = y - cy, X = c * u - s * q + cx + tx, Y = s * u + c * q + cy + ty; if (X < 1 || Y < 1 || X >= w - 2 || Y >= h - 2) continue; const xi = X | 0, yi = Y | 0, fx = X - xi, fy = Y - yi, j = yi * w + xi, e = (b[j] * (1 - fx) + b[j + 1] * fx) * (1 - fy) + (b[j + w] * (1 - fx) + b[j + w + 1] * fx) * fy - a.a[i], ae = Math.abs(e); sum += Math.min(60, ae); n++; if (ae > tol) continue; inn++;
        const g = (1 - (ae / tol) ** 2) ** 2, gx = a.gx[i], gy = a.gy[i], J0 = gx, J1 = gy, J2 = gy * u - gx * q, J3 = gx * u + gy * q; const J = [J0, J1, J2, J3]; for (let r = 0; r < 4; r++) { v[r] += g * J[r] * e; for (let o = r; o < 4; o++) M[r][o] += g * J[r] * J[o]; }
      }
      if (n < 60) return { p: [0, 0, 0, 0], bad: 60, sure: 0 }; bad = sum / n; sure = inn / n; for (let r = 0; r < 4; r++) { M[r][r] = M[r][r] * 1.0001 + 1e-3; for (let o = 0; o < r; o++) M[r][o] = M[o][r]; } const d = solve(M, v); if (!d) break; p[0] -= d[0] * k; p[1] -= d[1] * k; p[2] = clamp(p[2] - d[2], -.3, .3); p[3] = clamp(p[3] - d[3], -.25, .25); if (Math.hypot(d[0], d[1]) < .015 && Math.abs(d[2]) * w < .02 || bad > last * 1.02) break; last = bad;
    }
  }
  return { p, bad, sure };
}

// ------------------------------------------------------------------ the road, made smooth
function soft(v, s) { const R = Math.ceil(s * 2.6), n = v.length, k = [...Array(R + 1)].map((_, i) => Math.exp(-(i * i) / (2 * s * s))); return v.map((_, i) => { let a = 0, w = 0; for (let j = -R; j <= R; j++) { let q = i + j, x; if (q < 0) x = 2 * v[0] - v[Math.min(n - 1, -q)]; else if (q >= n) x = 2 * v[n - 1] - v[Math.max(0, 2 * n - 2 - q)]; else x = v[q]; a += x * k[Math.abs(j)]; w += k[Math.abs(j)]; } return a / w; }); }
const shaky = v => { let s = 0, n = 0; for (let i = 1; i < v.length - 1; i++) { s += (v[i - 1] - 2 * v[i] + v[i + 1]) ** 2; n++; } return n ? Math.sqrt(s / n) : 0; };
// steps: [{ p, bad, sure }] from one picture to the next (w, h: the small picture), t: the second of each -> what is stored
export function road(steps, w, h, t, turned = h / w) {
  const parts = [[0]], X = [0], Y = [0], R = [0]; steps.forEach((s, i) => { const cut = s.bad > 24 || s.sure < .35, [x, y, r] = cut ? [0, 0, 0] : s.p; X.push(X[i] + x / w); Y.push(Y[i] + y / h); R.push(R[i] + r); if (cut) parts.push([i + 1]); else parts.at(-1).push(i + 1); });
  const x = [], y = [], r = [], s = Math.max(1.2, .55 * (t.length - 1) / Math.max(.05, t.at(-1) - t[0])); for (const p of parts) { const f = v => { const q = p.map(i => v[i]), m = soft(q, Math.min(s, Math.max(1, p.length / 5))); return m.map((e, i) => e - q[i]); }; x.push(...f(X)); y.push(...f(Y)); r.push(...f(R)); }
  // how much closer the picture must be so that its edges stay out of sight; the few frames that would need more are put back less
  const need = x.map((_, i) => 1 / (1 - 2 * Math.min(.4, Math.max(Math.abs(x[i]) + Math.abs(r[i]) * turned / 2, Math.abs(y[i]) + Math.abs(r[i]) / turned / 2)))), sort = [...need].sort((p, q) => p - q), z = clamp(sort[Math.floor((sort.length - 1) * .97)] * 1.004, LEAST, MOST), room = (1 - 1 / z) / 2;
  for (let i = 0; i < x.length; i++) { const m = Math.max(Math.abs(x[i]) + Math.abs(r[i]) * turned / 2, Math.abs(y[i]) + Math.abs(r[i]) / turned / 2); if (m > room) { const k = room / m; x[i] *= k; y[i] *= k; r[i] *= k; } }
  const was = Math.hypot(shaky(X), shaky(Y) * turned) + shaky(R) * .5, left = Math.hypot(shaky(X.map((v, i) => v + x[i])), shaky(Y.map((v, i) => v + y[i])) * turned) + shaky(R.map((v, i) => v + r[i])) * .5, R4 = v => Math.round(v * 1e5) / 1e5; return { t: t.map(v => Math.round(v * 1e4) / 1e4), x: x.map(R4), y: y.map(R4), r: r.map(R4), z: R4(z), was: R4(was), left: R4(left) };
}
// the frames in order -> the road; step(p) 0-1
export async function measure(frames, ts, step) {
  const c = document.createElement("canvas"), g = c.getContext("2d", { willReadFrequently: true }), steps = [], t = []; let A = null, w = 0, h = 0, n = 0, from = [0, 0, 0, 0], turned = 1;
  for await (const f of frames) { const sec = f?.at ?? ts[n]; n++; const fw = f && (f.videoWidth || f.width), fh = f && (f.videoHeight || f.height); if (!fw || t.length && sec <= t.at(-1) + 1e-4) continue; if (!w) { const k = SIDE / Math.max(fw, fh); w = c.width = Math.max(48, Math.round(fw * k)); h = c.height = Math.max(48, Math.round(fh * k)); turned = fh / fw; } g.drawImage(f, 0, 0, w, h); const B = levels(g.getImageData(0, 0, w, h).data, w, h); if (A) { let q = between(A, B, from); if (q.bad > 10) { const z = between(A, B); if (z.bad < q.bad) q = z; } steps.push(q); t.push(sec); from = q.bad < 24 ? [q.p[0] * .6, q.p[1] * .6, 0, 0] : [0, 0, 0, 0]; } if (!A) t.push(sec); A = B; if (n % 8 === 0) { step?.(n / ts.length); await new Promise(r => setTimeout(r)); } }
  if (steps.length < 4) return null; return road(steps, w, h, t, turned);
}
// where this second of the file goes: { x, y (parts of the width and the height), r, z }
export function at(sh, sec) { const t = sh?.t; if (!t?.length) return null; let i = 0, j = t.length - 1; if (!(sec > t[0])) j = 0; else if (sec >= t[j]) i = j; else while (j - i > 1) { const m = (i + j) >> 1; if (t[m] <= sec) i = m; else j = m; } const f = j > i ? (sec - t[i]) / (t[j] - t[i]) : 0, v = q => q[i] * (1 - f) + q[j] * f; return { x: v(sh.x), y: v(sh.y), r: v(sh.r), z: sh.z }; }
export const calm = sh => !!sh && sh.was < .0012;     // it hardly shook
