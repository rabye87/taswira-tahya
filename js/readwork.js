// 🔎 6.0 the writing in a picture is found and read on the phone itself, beside the page (a worker), so nothing freezes. Two small open models
// (lib/read/README.md). The first one gives, for every dot, how much it belongs to a line of writing; the second one reads a line, Arabic, French or English.
const AT = new URL("../lib/read/", import.meta.url).href; let on = null;
const get = async (n, p) => { const r = await fetch(AT + n); if (!r.ok) throw new Error("HTTP " + r.status); const all = +r.headers.get("content-length") && !r.headers.get("content-encoding") ? +r.headers.get("content-length") : 0, l = []; let k = 0; for (const s = r.body.getReader(); ;) { const { done, value } = await s.read(); if (done) break; l.push(value); k += value.length; p?.(k, all); } const b = new Uint8Array(k); k = 0; for (const x of l) { b.set(x, k); k += x.length; } return b; };
export const open = p => on ??= (async () => {
  const O = await import(AT + "ort.wasm.min.mjs"); O.env.wasm.wasmPaths = AT; O.env.wasm.numThreads = self.crossOriginIsolated ? Math.min(4, navigator.hardwareConcurrency || 1) : 1; O.env.logLevel = "error"; const got = [0, 0], tell = i => k => { got[i] = k; p?.((got[0] + got[1]) / 6451371); };
  const [f, r, l] = await Promise.all([get("find.onnx", tell(0)), get("read.onnx", tell(1)), fetch(AT + "letters.txt").then(x => x.text())]), o = { executionProviders: ["wasm"], graphOptimizationLevel: "all", logSeverityLevel: 3, enableCpuMemArena: false, enableMemPattern: false }; return { O, F: await O.InferenceSession.create(f, o), R: await O.InferenceSession.create(r, o), L: ["", ...l.split("\n"), " "] };
})().catch(e => { on = null; throw e; });
const M = [.485, .456, .406], D = [.229, .224, .225];
// px: the dots of a picture whose two sides are multiples of 32 -> [{ x, y, w, h (the middle and the size, in dots), a (how it leans, radians), p }]
export async function find(px, W, H, low = .3, sure = .55) {
  const { O, F } = await open(), N = W * H, x = new Float32Array(N * 3); for (let i = 0; i < N; i++) for (let c = 0; c < 3; c++) x[c * N + i] = (px[i * 4 + 2 - c] / 255 - M[c]) / D[c];
  const m = (await F.run({ [F.inputNames[0]]: new O.Tensor("float32", x, [1, 3, H, W]) }))[F.outputNames[0]].data, seen = new Uint8Array(N), st = new Int32Array(N), out = [];
  for (let s = 0; s < N; s++) { if (seen[s] || m[s] <= low) continue; let n = 0, q = 0, sum = 0, sx = 0, sy = 0; st[n++] = s; seen[s] = 1; while (q < n) { const i = st[q++], X = i % W, Y = (i - X) / W; sum += m[i]; sx += X; sy += Y; for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) { const u = X + a, v = Y + b, j = v * W + u; if (u >= 0 && v >= 0 && u < W && v < H && !seen[j] && m[j] > low) { seen[j] = 1; st[n++] = j; } } }
    if (n < 14 || sum / n < sure) continue; const cx = sx / n, cy = sy / n; let xx = 0, yy = 0, xy = 0; for (let k = 0; k < n; k++) { const X = st[k] % W - cx, Y = (st[k] - st[k] % W) / W - cy; xx += X * X; yy += Y * Y; xy += X * Y; }
    let a = Math.atan2(2 * xy, xx - yy) / 2, C, S, u0, u1, v0, v1; const box = z => { a = z; C = Math.cos(a); S = Math.sin(a); u0 = v0 = 1e9; u1 = v1 = -1e9; for (let k = 0; k < n; k++) { const X = st[k] % W - cx, Y = (st[k] - st[k] % W) / W - cy, u = X * C + Y * S, v = Y * C - X * S; if (u < u0) u0 = u; if (u > u1) u1 = u; if (v < v0) v0 = v; if (v > v1) v1 = v; } return (u1 - u0 + 1) * (v1 - v0 + 1); };
    if (Math.abs(a) < .045 || xx < yy * 4) box(0); else { const z = a, flat = box(0); if (box(z) > flat * .88) box(0); }          // it only leans when leaning makes its box really smaller
    const w = u1 - u0 + 1, h = v1 - v0 + 1, d = w * h * 1.55 / (2 * (w + h)), mu = (u0 + u1) / 2, mv = (v0 + v1) / 2; out.push({ x: cx + mu * C - mv * S + .5, y: cy + mu * S + mv * C + .5, w: w + 2 * d, h: h + 2 * d, a, p: sum / n }); }
  return out;
}
// px: the dots of one line, 48 high -> { t, p }
export async function read(px, W, H = 48) {
  const { O, R, L } = await open(), w = Math.max(W, 320), N = w * H, x = new Float32Array(N * 3); for (let y = 0; y < H; y++) for (let i = 0; i < W; i++) for (let c = 0; c < 3; c++) x[c * N + y * w + i] = px[(y * W + i) * 4 + 2 - c] / 127.5 - 1;
  const o = (await R.run({ [R.inputNames[0]]: new O.Tensor("float32", x, [1, 3, H, w]) }))[R.outputNames[0]], [, n, k] = o.dims, d = o.data, out = []; let last = 0, s = 0; for (let i = 0; i < n; i++) { let b = 0, v = -1; for (let j = 0; j < k; j++) if (d[i * k + j] > v) { v = d[i * k + j]; b = j; } if (b && b !== last) { out.push(L[b] || ""); s += v; } last = b; }
  return { t: order(out.join("")).trim(), p: out.length ? s / out.length : 0 };
}
// it reads from left to right what is written from right to left: the Arabic parts are turned round, the numbers and the French words stay
const AR = /[\u0590-\u08ff\ufb50-\ufdff\ufe70-\ufeff]/; export function order(s) { if (!AR.test(s)) return s; const turn = { "(": ")", ")": "(", "[": "]", "]": "[", "{": "}", "}": "{", "<": ">", ">": "<", "«": "»", "»": "«" }; return (s.match(/[0-9A-Za-zÀ-ɏ]+(?:[ .:,%+*/'’&@#_-]*[0-9A-Za-zÀ-ɏ]+)*%?|[^0-9A-Za-zÀ-ɏ]/g) || []).reverse().map(x => turn[x] || x).join(""); }

if (typeof WorkerGlobalScope !== "undefined" && self instanceof WorkerGlobalScope) self.onmessage = async ({ data: q }) => {
  try { const v = q.k === "open" ? (await open(p => self.postMessage({ n: q.n, p })), 1) : q.k === "find" ? await find(q.px, q.w, q.h, q.low, q.sure) : await read(q.px, q.w, q.h); self.postMessage({ n: q.n, v }); } catch (e) { self.postMessage({ n: q.n, e: e.message || String(e) }); }
};
