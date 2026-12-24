// 🧍 4.7 who is in the picture: a small open model (MediaPipe, on the phone) cuts the person out of each picture, another finds the face.
// Nothing is sent anywhere. Used for the background (blur, colour, another picture), for words behind the person and for a camera that follows the face
const V = new URL("../lib/talkinghead/vendor/mediapipe/", import.meta.url).href, M = new URL("../models/", import.meta.url).href;
let segP = null, seg = null, faceP = null; const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const files = () => ({ wasmLoaderPath: V + "wasm/vision_wasm_internal.js", wasmBinaryPath: V + "wasm/vision_wasm_internal.wasm" });
async function make(kind, model, opt) {
  const L = await import(V + "vision_bundle.mjs"), base = { modelAssetPath: M + model };
  for (const delegate of ["GPU", "CPU"]) try { return await L[kind].createFromOptions(files(), { baseOptions: { ...base, delegate }, runningMode: "IMAGE", ...opt }); } catch (e) { if (delegate === "CPU") throw e; }
}
export const ready = () => !!seg;
export const load = () => segP ??= make("ImageSegmenter", "selfie_segmenter.tflite", { outputConfidenceMasks: true, outputCategoryMask: false }).then(s => seg = s).catch(e => { segP = null; throw new Error("ما نجّمتش نحضّر قصّان الشخص: " + (e.message || e)); });

const N = 256, small = document.createElement("canvas"), maskC = document.createElement("canvas"); small.width = small.height = maskC.width = maskC.height = N;
const sg = small.getContext("2d", { willReadFrequently: true }), mg = maskC.getContext("2d"), img = mg.createImageData(N, N); let prev = null, prevKey = "", prevT = 0, cost = 0, ran = 0;
const pool = [document.createElement("canvas"), document.createElement("canvas")]; let turn = 0;
// the person alone, on a clear picture as big as asked. key + t: the same clip a moment later leans a little on the mask before, so edges don't flicker
// lively: while it plays on a slow phone, a mask may serve for two pictures
export function person(f, w, h, key = "", t = 0, lively = false, still = false) {
  if (!seg) return null; const a = performance.now(); if (wear && (still || cutLast?.key === key && Math.abs(cutLast.t - t) < .3)) { const c = fine(f, w, h, key, t, still); if (c) return c; }
  if (!(lively && prevKey === key && Math.abs(t - prevT) < .3 && a - ran < cost * 1.5)) {
  sg.drawImage(f, 0, 0, N, N); let m; seg.segment(small, r => { const q = r.confidenceMasks; m = q[q.length - 1].getAsFloat32Array().slice(); });
  if (!m) return null; if (prev && prevKey === key && Math.abs(t - prevT) < .13 && t !== prevT) for (let i = 0; i < m.length; i++) m[i] = m[i] * .7 + prev[i] * .3; prev = m; prevKey = key; prevT = t;
  const d = img.data; for (let i = 0; i < m.length; i++) { const v = clamp((m[i] - .3) / .45, 0, 1); d[i * 4 + 3] = v * v * (3 - 2 * v) * 255; } mg.putImageData(img, 0, 0); ran = performance.now(); cost = ran - a; }
  const c = pool[turn ^= 1]; if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } const g = c.getContext("2d"); g.globalCompositeOperation = "source-over"; g.clearRect(0, 0, w, h); g.imageSmoothingQuality = "high"; g.drawImage(maskC, 0, 0, w, h); g.globalCompositeOperation = "source-in"; g.drawImage(f, 0, 0, w, h); return c;
}

// ------------------------------------------------------------------ 5.1 the colour of what they wear
// a bigger open model (MediaPipe, 16 MB, fetched the first time it is asked for) knows hair, skin and clothes apart. The folds and shadows of the cloth stay: only its colour changes
export const WEAR = { none: ["كيف ما كان", ""], white: ["أبيض", "#f4f4f2"], black: ["أكحل", "#1b1b1e"], red: ["أحمر", "#c8202c"], blue: ["أزرق", "#1f57c4"], sky: ["سماوي", "#6db9ea"], green: ["أخضر", "#1f8a4c"], yellow: ["أصفر", "#f2c21d"], orange: ["برتقالي", "#ee7a1e"], pink: ["وردي", "#ee7fae"], violet: ["بنفسجي", "#7641b8"], grey: ["رمادي", "#8b8f96"], beige: ["بيج", "#d8c3a0"], brown: ["بنّي", "#6f4a2e"] };
let wearP = null, wear = null; export const wearReady = () => !!wear;
const wearOn = async d => { const L = await import(V + "vision_bundle.mjs"); return L.ImageSegmenter.createFromOptions(files(), { baseOptions: { modelAssetPath: M + "selfie_multiclass_256x256.tflite", delegate: d }, runningMode: "IMAGE", outputConfidenceMasks: true, outputCategoryMask: false }); };
const speed = q => { let t = 0; for (let i = 0; i < 3; i++) { const a = performance.now(); q.segment(wc, r => r.confidenceMasks[4].getAsFloat32Array()); t = performance.now() - a; } return t; };
export const loadWear = () => wearP ??= (async () => {       // on some phones the graphics chip is quick, on others the processor is: the quicker one is kept
  const gpu = await wearOn("GPU").catch(() => null), a = gpu ? speed(gpu) : 1e9; if (gpu && a < 70) return wear = gpu; const cpu = await wearOn("CPU").catch(e => { if (!gpu) throw e; return null; }), b = cpu ? speed(cpu) : 1e9; if (gpu && a <= b) { cpu?.close(); return wear = gpu; } gpu?.close(); return wear = cpu;
})().catch(e => { wearP = null; throw new Error("ما نجّمتش نحضّر اللبسة: " + (e.message || e)); });
const wc = document.createElement("canvas"), wm = document.createElement("canvas"); wc.width = wc.height = wm.width = wm.height = N;
const wg = wc.getContext("2d", { willReadFrequently: true }), wmg = wm.getContext("2d"), wimg = wmg.createImageData(N, N), known = new Map(), lay = document.createElement("canvas"), whole = document.createElement("canvas"); let wPrev = null, wKey = "", wT = 0, wCost = 0, wRan = 0, wLast = null;
const mid = l => l.sort((a, b) => a - b)[l.length >> 1], FULL = [0, 0, 1];
// looks at one part of the picture (box: x, y, size, 0 to 1), where the person is, so the edges are fine even in a wide video
function see(f, w, h, [x, y, s]) { wg.drawImage(f, x * w, y * h, s * w, s * h, 0, 0, N, N); let m, face, bg; wear.segment(wc, r => { [m, face, bg] = [4, 3, 0].map(i => r.confidenceMasks[i].getAsFloat32Array().slice()); }); return m && { m, face, bg }; }
function around(bg, [x, y, s]) { let a = N, b = -1, c = N, d = -1; for (let i = 0; i < bg.length; i++) if (bg[i] < .4) { const u = i % N, v = i / N | 0; if (u < a) a = u; if (u > b) b = u; if (v < c) c = v; if (v > d) d = v; } if (b < 0) return null; const q = Math.max(b - a, d - c) / N * s * 1.16, z = clamp(q, .2, 1), mx = x + (a + b) / 2 / N * s, my = y + (c + d) / 2 / N * s; return [clamp(mx - z / 2, 0, 1 - z), clamp(my - z / 2, 0, 1 - z), z]; }
// small spots far from the clothes are mistakes: only the big pieces stay
function biggest(m) { const id = new Int32Array(N * N), n = [0], st = []; for (let i = 0; i < m.length; i++) { if (id[i] || m[i] < .35) continue; const k = n.length; n.push(0); st.push(i); id[i] = k; while (st.length) { const q = st.pop(), x = q % N; n[k]++; for (const r of [x && q - 1, x < N - 1 && q + 1, q - N, q + N]) if (r > 0 && r < m.length && !id[r] && m[r] >= .35) { id[r] = k; st.push(r); } } } const top = Math.max(...n) * .04; for (let i = 0; i < m.length; i++) if (id[i] && n[id[i]] < top) m[i] = 0; }
const tiny = document.createElement("canvas"); tiny.width = tiny.height = 24; const tg24 = tiny.getContext("2d", { willReadFrequently: true }); let sigWas = null;
const alike = (a, b) => { if (!a || !b) return false; for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > 5) return false; return true; };
// what the picture says about the clothes: the mask, how light the cloth is, and where the top ends when trousers or a skirt of another colour begin
function clothes(f, w, h, key, t, all) {
  const was = known.get(key + all), on = was && Math.abs(t - was.t) < 2 ? was : null; let box = on?.box || FULL, r = see(f, w, h, box); if (!r) return null; const to = around(r.bg, box);
  const edge = to && box[2] < 1 && (to[2] > box[2] * 1.12 || Math.abs(to[0] - box[0]) > box[2] * .07 || Math.abs(to[1] - box[1]) > box[2] * .07); if (to && (edge || to[2] < box[2] * .8)) { if (edge) { r = see(f, w, h, FULL) || r; const n = around(r.bg, FULL); box = n || FULL; } else box = to; r = see(f, w, h, box) || r; }
  biggest(r.m); cutLast = { key, t, box, bg: r.bg }; const { m, face } = r, same = on && box.every((v, i) => v === on.box[i]); if (wPrev && wKey === key && same && Math.abs(t - wT) < .13 && t !== wT) for (let i = 0; i < m.length; i++) m[i] = m[i] * .7 + wPrev[i] * .3; wPrev = m; wKey = key; wT = t;
  const px = wg.getImageData(0, 0, N, N).data, rows = [], skin = []; for (let y = 0; y < N; y++) { let n = 0, q = [0, 0, 0], k = 0; for (let x = 0; x < N; x++) { const i = y * N + x; if (face[i] > .6) k++; if (m[i] > .7) { n++; for (let j = 0; j < 3; j++) q[j] += px[i * 4 + j]; } } rows.push(n > 3 ? [n, ...q.map(v => v / n)] : null); if (k > 3) skin.push(y); }
  let end = N; if (!all && skin.length) {
    const chin = skin.at(-1), tall = Math.max(8, chin - skin[0]), mean = (a, b) => { let n = 0; const q = [0, 0, 0]; for (let y = Math.max(0, a | 0); y < Math.min(N, b | 0); y++) if (rows[y]) { n += rows[y][0]; for (let j = 0; j < 3; j++) q[j] += rows[y][j + 1] * rows[y][0]; } return n > 40 ? q.map(v => v / n) : null; }, far = (a, b) => Math.hypot(...a.map((v, j) => v - b[j])), g = Math.max(3, tall * .12); let best = 0;
    for (let y = Math.round(chin + tall * 1.5); y < Math.min(N - g, chin + tall * 4.5); y++) { const above = mean(chin + tall * .4, y - 1), a = mean(y - g, y), b = mean(y + 1, y + 1 + g), rest = mean(y + 1, y + 1 + tall); if (!above || !a || !b || !rest) continue; const d = far(a, b); if (d > 30 && far(above, a) < d * .6 && far(above, rest) > 30 && far(rest, b) < d * .6 && d > best) { best = d; end = y; } } }
  const light = []; for (let i = 0; i < m.length; i += 3) if (m[i] > .8 && (i / N | 0) < end) light.push(px[i * 4] * .3 + px[i * 4 + 1] * .59 + px[i * 4 + 2] * .11); if (light.length < 30) return { m, l: 0, end, box };
  const l = mid(light), low = box[1] + (end >= N ? 9 : end / N * box[2]), now = { l: on ? on.l * .9 + l * .1 : l, low: on && (on.low > 2) === (low > 2) ? on.low * .85 + low * .15 : on && on.odd < 4 ? on.low : low, odd: on && (on.low > 2) !== (low > 2) ? on.odd + 1 : 0, box, t }; if (now.odd > 4) now.odd = 0; known.set(key + all, now); return { m, l: now.l, box, end: (now.low - box[1]) / box[2] * N };
}
// the person cut out by the finer model: from the look just taken for the clothes, or a look of its own (photos)
let cutLast = null, cutDone = ""; const cm = document.createElement("canvas"); cm.width = cm.height = N; const cmg = cm.getContext("2d"), cimg = cmg.createImageData(N, N);
function fine(f, w, h, key, t, still) {
  const fw = f.videoWidth || f.displayWidth || f.naturalWidth || f.width, fh = f.videoHeight || f.displayHeight || f.naturalHeight || f.height; if (!(cutLast?.key === key && (still || Math.abs(cutLast.t - t) < .3))) { let box = FULL, r = see(f, fw, fh, box); const n = r && around(r.bg, FULL); if (n) { box = n; r = see(f, fw, fh, box) || r; } if (!r) return null; cutLast = { key, t, box, bg: r.bg }; }
  const c0 = cutLast, id = `${key}|${c0.t}|${c0.box}`; if (cutDone !== id) { const d = cimg.data; for (let i = 0; i < c0.bg.length; i++) { const v = clamp((1 - c0.bg[i] - .5) / .4, 0, 1); d[i * 4 + 3] = v * v * (3 - 2 * v) * 255; } cmg.putImageData(cimg, 0, 0); cutDone = id; }
  const c = pool[turn ^= 1]; if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } const g = c.getContext("2d"), [x, y, s] = c0.box; g.globalCompositeOperation = "source-over"; g.clearRect(0, 0, w, h); g.imageSmoothingQuality = "high"; g.filter = `blur(${(w * s / N * .4).toFixed(2)}px)`; g.drawImage(cm, x * w, y * h, s * w, s * h); g.filter = "none"; g.globalCompositeOperation = "source-in"; g.drawImage(f, 0, 0, w, h); g.globalCompositeOperation = "source-over"; return c;
}
// the same picture with the clothes in another colour; k is one of WEAR. Hair, hands and face stay as they are
export function dress(f, w, h, k, key = "", t = 0, lively = false, all = false, still = false) {
  if (!wear || !WEAR[k]?.[1]) return f; const a = performance.now(), id = key + k + all, fw = f.videoWidth || f.displayWidth || f.naturalWidth || f.width, fh = f.videoHeight || f.displayHeight || f.naturalHeight || f.height;
  tg24.drawImage(f, 0, 0, 24, 24); const sig = tg24.getImageData(0, 0, 24, 24).data, twin = wLast?.id === id && (still || t === wT) && alike(sig, sigWas);      // the same picture painted again: nothing to look for
  if (!twin && !(wLast?.id === id && Math.abs(t - wT) < (lively ? .3 : .05) && (lively ? a - wRan < wCost * 1.5 : wCost > 90 && t !== wT))) { const c = clothes(f, fw, fh, key, t, all); if (!c) return f; const d = wimg.data, e = c.end; for (let i = 0; i < c.m.length; i++) { const v = clamp((c.m[i] - .35) / .4, 0, 1), y = i / N | 0, q = e >= N ? 1 : clamp((e + 1 - y) / 2, 0, 1); d[i * 4 + 3] = v * v * (3 - 2 * v) * q * 255; } wmg.putImageData(wimg, 0, 0); wLast = { id, l: c.l, box: c.box }; sigWas = sig; wRan = performance.now(); wCost = wRan - a; }
  if (!wLast.l) return f; for (const c of [lay, whole]) if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
  // the cloth as light and shadow only, all brought to the same lightness, then coloured; a dark cloth has less in it, and its noise is held back
  const g = lay.getContext("2d"), hex = WEAR[k][1], c3 = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16)), to = c3[0] * .3 + c3[1] * .59 + c3[2] * .11, bright = to > 130, want = bright ? .93 : .82, soft = (wLast.l < 60 ? .7 : 1) * (to > 200 ? .72 : bright ? .85 : 1.05), up = clamp((.5 + (want - .5) / soft) * 255 / Math.max(12, wLast.l), .6, 7), lift = Math.min(1 / want, 255 / Math.max(...c3)), [x, y, s] = wLast.box;
  g.globalCompositeOperation = "source-over"; g.globalAlpha = 1; g.clearRect(0, 0, w, h); g.filter = `grayscale(1) brightness(${up.toFixed(2)}) contrast(${soft.toFixed(2)})`; g.drawImage(f, 0, 0, w, h); g.filter = "none";
  g.globalCompositeOperation = "multiply"; g.fillStyle = `rgb(${c3.map(v => Math.round(v * lift)).join(",")})`; g.fillRect(0, 0, w, h); if (to < 60) { g.globalCompositeOperation = "screen"; g.fillStyle = "#0c0c0e"; g.fillRect(0, 0, w, h); }
  g.globalCompositeOperation = "destination-in"; g.imageSmoothingQuality = "high"; g.filter = `blur(${(w * s / N * .45).toFixed(2)}px)`; g.drawImage(wm, x * w, y * h, s * w, s * h); g.filter = "none"; const o = whole.getContext("2d"); o.globalCompositeOperation = "source-over"; o.clearRect(0, 0, w, h); o.drawImage(f, 0, 0, w, h); o.drawImage(lay, 0, 0); return whole;
}

// ------------------------------------------------------------------ the background behind them
export const BACK = { none: "بلا", blur: "ضباب", dark: "مظلّمة", bw: "أبيض وأكحل", white: "بيضاء", black: "كحلاء", sunset: "غروب", ocean: "بحر", violet: "بنفسجي", green: "خضراء", photo: "تصويرة من عندك" };
const GRAD = { sunset: ["#ff9a5a", "#d83f87", "#44318d"], ocean: ["#7de2fc", "#2a7fd4", "#0b2a5b"], violet: ["#c9a7ff", "#7b3ff2", "#1d0f45"] }, FLAT = { white: "#f5f5f5", black: "#0a0a0a", green: "#00b140" };
// paints the background of the whole frame; put(filter) draws the clip's own picture there
export function back(g, W, H, k, put, photo) {
  if (FLAT[k]) { g.fillStyle = FLAT[k]; g.fillRect(0, 0, W, H); return; }
  if (GRAD[k]) { const l = g.createLinearGradient(0, 0, W * .3, H); GRAD[k].forEach((c, i) => l.addColorStop(i / 2, c)); g.fillStyle = l; g.fillRect(0, 0, W, H); return; }
  if (k === "photo" && photo) { const s = Math.max(W / photo.width, H / photo.height); g.drawImage(photo, (W - photo.width * s) / 2, (H - photo.height * s) / 2, photo.width * s, photo.height * s); return; }
  put(k === "blur" ? `blur(${(W * .022).toFixed(1)}px)` : k === "dark" ? "brightness(.32)" : k === "bw" ? "grayscale(1) contrast(1.05)" : "");
}

// ------------------------------------------------------------------ the face, along a video
// frames: async pictures of the video one after the other, ts their times -> [[t, x, y, size]...] (0 to 1), smoothed like a calm cameraman; [] when there is no face
export async function facePath(frames, ts, onP) {
  const D = await (faceP ??= make("FaceDetector", "blaze_face_short_range.tflite", { minDetectionConfidence: .45 }).catch(e => { faceP = null; throw e; }));
  const raw = []; let i = 0, was = null;
  for await (const f of frames) {
    const t = ts[i++]; onP?.(i / ts.length); if (!f) continue; const w = f.videoWidth || f.width, h = f.videoHeight || f.height;
    const look = (x, y, s) => { const c = small.getContext("2d"); c.clearRect(0, 0, N, N); c.drawImage(f, x, y, s, s, 0, 0, N, N); return (D.detect(small).detections || []).map(q => { const b = q.boundingBox; return { x: (x + (b.originX + b.width / 2) * s / N) / w, y: (y + (b.originY + b.height / 2) * s / N) / h, s: b.height * s / N / h, p: q.categories[0]?.score || 0 }; }); };
    const side = Math.min(w, h), n = Math.max(1, Math.ceil(Math.max(w, h) / side * 1.4 - .4)), list = []; for (let k = 0; k < n; k++) { const o = n > 1 ? (Math.max(w, h) - side) * k / (n - 1) : 0; list.push(...(w > h ? look(o, 0, side) : look(0, o, side))); }      // the model sees squares: the picture is looked at piece by piece
    if (!list.length) { raw.push(null); continue; } const best = list.sort((a, b) => score(b, was) - score(a, was))[0]; was = best; raw.push([t, best.x, best.y, best.s]); if (i % 5 === 0) await new Promise(r => setTimeout(r));
  }
  const got = raw.filter(Boolean); if (got.length < Math.max(1, raw.length * .15)) return [];
  const full = ts.slice(0, raw.length).map((t, k) => { if (raw[k]) return raw[k]; const a = raw.slice(0, k).findLast(Boolean), b = raw.slice(k).find(Boolean), q = a && b ? (t - a[0]) / (b[0] - a[0]) : 0; return a && b ? [t, 1, 2, 3].map((x, j) => j ? a[j] + (b[j] - a[j]) * q : t) : [t, ...(a || b).slice(1)]; });
  const calm = (k, j) => { let s = 0, n = 0; for (let q = -6; q <= 6; q++) { const p = full[clamp(k + q, 0, full.length - 1)], w = Math.exp(-q * q / 9); s += p[j] * w; n += w; } return Math.round(s / n * 1000) / 1000; };
  return full.map((p, k) => [Math.round(p[0] * 100) / 100, calm(k, 1), calm(k, 2), calm(k, 3)]);
}
const score = (q, was) => q.p + q.s * 2 - (was ? Math.hypot(q.x - was.x, q.y - was.y) * 3 : 0);          // the same person as before, else the nearest one
export function faceAt(path, t) { let i = path.findIndex(p => p[0] >= t); if (i < 0) return path.at(-1).slice(1); if (!i) return path[0].slice(1); const a = path[i - 1], b = path[i], q = (t - a[0]) / (b[0] - a[0] || 1); return [1, 2, 3].map(j => a[j] + (b[j] - a[j]) * q); }
