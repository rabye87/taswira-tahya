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
export function person(f, w, h, key = "", t = 0, lively = false) {
  if (!seg) return null; const a = performance.now();
  if (!(lively && prevKey === key && Math.abs(t - prevT) < .3 && a - ran < cost * 1.5)) {
  sg.drawImage(f, 0, 0, N, N); let m; seg.segment(small, r => { const q = r.confidenceMasks; m = q[q.length - 1].getAsFloat32Array().slice(); });
  if (!m) return null; if (prev && prevKey === key && Math.abs(t - prevT) < .13 && t !== prevT) for (let i = 0; i < m.length; i++) m[i] = m[i] * .7 + prev[i] * .3; prev = m; prevKey = key; prevT = t;
  const d = img.data; for (let i = 0; i < m.length; i++) { const v = clamp((m[i] - .3) / .45, 0, 1); d[i * 4 + 3] = v * v * (3 - 2 * v) * 255; } mg.putImageData(img, 0, 0); ran = performance.now(); cost = ran - a; }
  const c = pool[turn ^= 1]; if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } const g = c.getContext("2d"); g.globalCompositeOperation = "source-over"; g.clearRect(0, 0, w, h); g.imageSmoothingQuality = "high"; g.drawImage(maskC, 0, 0, w, h); g.globalCompositeOperation = "source-in"; g.drawImage(f, 0, 0, w, h); return c;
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
