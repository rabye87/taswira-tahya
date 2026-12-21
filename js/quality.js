// Quality tools that run on the phone:
//  preparePhoto: finds the face, frames it, fixes dark photos, warns about bad inputs
//  prepareVoice: removes rumble and long silences, evens the volume, picks the best N seconds
//  scoreVideo:   watches a result and gives it a score (lip-sync, face, sharpness, stability, motion)
import { getHuman } from "./lite.js";
import { encodeWav } from "./media.js";

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const mean = a => a.reduce((s, v) => s + v, 0) / (a.length || 1);
const std = a => { const m = mean(a); return Math.sqrt(mean(a.map(v => (v - m) ** 2))); };

function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; }

// Laplacian variance of a grey crop: higher = sharper
function sharpness(src, box, size = 128) {
  const c = canvas(size, size), x = c.getContext("2d", { willReadFrequently: true });
  x.drawImage(src, box.x, box.y, box.w, box.h, 0, 0, size, size);
  const d = x.getImageData(0, 0, size, size).data, g = new Float32Array(size * size);
  for (let i = 0; i < g.length; i++) g[i] = 0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2];
  let s = 0, s2 = 0, n = 0;
  for (let y = 1; y < size - 1; y++) for (let k = 1; k < size - 1; k++) {
    const i = y * size + k, v = 4 * g[i] - g[i - 1] - g[i + 1] - g[i - size] - g[i + size];
    s += v; s2 += v * v; n++;
  }
  return s2 / n - (s / n) ** 2;
}
function luminance(src, box) {
  const c = canvas(32, 32), x = c.getContext("2d", { willReadFrequently: true });
  x.drawImage(src, box.x, box.y, box.w, box.h, 0, 0, 32, 32);
  const d = x.getImageData(0, 0, 32, 32).data; let s = 0;
  for (let i = 0; i < d.length; i += 4) s += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
  return s / 1024;
}
const faceBox = m => {
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const [x, y] of m) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
};
// face shape ratios, used to check the result still looks like the same person
function geometry(m) {
  const fw = dist(m[234], m[454]) || 1, fh = dist(m[10], m[152]) || 1;
  return [dist(m[33], m[263]) / fw, dist(m[168], m[2]) / fh, dist(m[61], m[291]) / fw,
          dist(m[168], m[0]) / fh, dist(m[172], m[397]) / fw, dist(m[2], m[152]) / fh];
}
const mouthOpen = m => dist(m[13], m[14]) / (dist(m[10], m[152]) || 1);

async function detect(human, src) {
  const r = await human.detect(src);
  const f = r.face?.[0];
  return f?.mesh?.length >= 468 ? f.mesh.map(p => [p[0], p[1]]) : null;
}

// ---------------- photo ----------------
export async function preparePhoto(file, { onStage } = {}) {
  const human = await getHuman(onStage);
  onStage?.("نشوف التصويرة ونحسّنها...");
  const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
  const s0 = Math.min(1, 1400 / Math.max(bmp.width, bmp.height));
  const W = Math.round(bmp.width * s0), H = Math.round(bmp.height * s0);
  const src = canvas(W, H); src.getContext("2d").drawImage(bmp, 0, 0, W, H); bmp.close?.();
  const m = await detect(human, src);
  if (!m) throw Object.assign(new Error("ما لقيتش وجه واضح في التصويرة"), { noFace: true });
  const fb = faceBox(m), warnings = [], fixes = [];
  const fw = dist(m[234], m[454]), yaw = (m[1][0] - (m[234][0] + m[454][0]) / 2) / (fw || 1);
  if (Math.abs(yaw) > 0.28) warnings.push("الوجه مايل، خير كان يكون قدّام الكاميرا");
  if (mouthOpen(m) > 0.045) warnings.push("الفم محلول في التصويرة، الموديلات تخدم خير بفم مسكّر");
  const sharp = sharpness(src, fb);
  if (sharp < 40) warnings.push("التصويرة مغبّشة شوية");
  const lum = luminance(src, fb);

  // frame head + shoulders when the face is small in the picture
  let crop = { x: 0, y: 0, w: W, h: H };
  if (fb.h / H < 0.33) {
    const ch = Math.min(H, fb.h * 2.9), cw = Math.min(W, ch * 0.8);
    const cx = fb.x + fb.w / 2, cy = fb.y + fb.h * 0.62;
    crop = { w: cw, h: ch, x: clamp(cx - cw / 2, 0, W - cw), y: clamp(cy - ch * 0.45, 0, H - ch) };
    fixes.push("قرّبت على الوجه");
  }
  const scale = Math.min(1, 1024 / Math.max(crop.w, crop.h));
  const out = canvas(Math.round(crop.w * scale), Math.round(crop.h * scale)), ox = out.getContext("2d");
  if (lum < 85) { ox.filter = `brightness(${(1 + (85 - lum) / 110).toFixed(2)}) contrast(1.06)`; fixes.push("فتّحت الضوء"); }
  else if (lum > 205) { ox.filter = "brightness(0.9) contrast(1.05)"; fixes.push("نقّصت الضوء"); }
  ox.drawImage(src, crop.x, crop.y, crop.w, crop.h, 0, 0, out.width, out.height);
  const blob = await new Promise(r => out.toBlob(r, "image/jpeg", 0.92));
  const ref = { geometry: geometry(m), sharp: sharpness(src, fb) };
  return { file: new File([blob], "photo.jpg", { type: "image/jpeg" }), warnings, fixes, ref };
}

// ---------------- voice ----------------
export async function prepareVoice(file, { windowSec = 0 } = {}) {
  const Ctx = window.AudioContext || window.webkitAudioContext, ctx = new Ctx();
  const buf = await ctx.decodeAudioData(await file.arrayBuffer()); ctx.close?.();
  const rate = 16000, len = Math.ceil(buf.duration * rate);
  const off = new OfflineAudioContext(1, len, rate);
  const s = off.createBufferSource(); s.buffer = buf;
  const hp = off.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 80;
  s.connect(hp).connect(off.destination); s.start();
  let x = (await off.startRendering()).getChannelData(0);
  const fixes = [];
  // loudness per 20 ms
  const hop = rate / 50, n = Math.floor(x.length / hop), rms = new Float32Array(n);
  for (let f = 0; f < n; f++) { let a = 0; for (let i = f * hop; i < (f + 1) * hop; i++) a += x[i] * x[i]; rms[f] = Math.sqrt(a / hop); }
  const sorted = Array.from(rms).sort((a, b) => a - b);
  const thr = Math.max((sorted[Math.floor(n * 0.15)] || 0) * 2.2, (sorted[Math.floor(n * 0.98)] || 0) * 0.06, 1e-4);
  const voiced = Array.from(rms, v => v > thr ? 1 : 0);
  let a = voiced.indexOf(1), b = voiced.lastIndexOf(1);
  if (a < 0) { a = 0; b = n - 1; }
  a = Math.max(0, a - 8); b = Math.min(n - 1, b + 10); // keep 0.15 s before / 0.2 s after
  if (a > 10 || b < n - 12) fixes.push("قصّيت السكات");
  // best window: the N seconds with the most speech
  if (windowSec && (b - a) / 50 > windowSec + 0.3) {
    const w = Math.round(windowSec * 50); let best = a, sum = 0, top = -1;
    for (let f = a; f <= b; f++) { sum += voiced[f]; if (f - a >= w) sum -= voiced[f - w]; if (f - a >= w - 1 && sum > top) { top = sum; best = f - w + 1; } }
    // start just before a word, not in the middle of one
    let st = best; while (st > a && voiced[st - 1] && best - st < 15) st--;
    a = st; b = Math.min(b, a + w - 1);
    fixes.push(`اخترت أحسن ${windowSec} ثواني فيها كلام`);
  }
  x = x.slice(a * hop, (b + 1) * hop);
  // even volume: speech RMS to ~0.1, peaks under 0.95
  const loud = Array.from(rms.slice(a, b + 1)).filter(v => v > thr);
  const g = clamp(0.1 / (mean(loud) || 0.1), 0.5, 8);
  let peak = 0; for (const v of x) peak = Math.max(peak, Math.abs(v));
  const gain = Math.min(g, 0.95 / (peak || 1));
  if (Math.abs(gain - 1) > 0.15) fixes.push(gain > 1 ? "علّيت الصوت" : "هبّطت الصوت");
  const y = new Float32Array(x.length); for (let i = 0; i < x.length; i++) y[i] = x[i] * gain;
  return { file: new File([encodeWav(y, rate)], "voice.wav", { type: "audio/wav" }), duration: y.length / rate, fixes };
}

// ---------------- scoring ----------------
async function audioEnvelope(blob, times, win = 0.06) {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext, ctx = new Ctx();
    const buf = await ctx.decodeAudioData(await blob.arrayBuffer()); ctx.close?.();
    const d = buf.getChannelData(0), r = buf.sampleRate;
    const env = times.map(t => {
      const i0 = Math.max(0, Math.floor((t - win) * r)), i1 = Math.min(d.length, Math.floor((t + win) * r));
      let s = 0; for (let i = i0; i < i1; i++) s += d[i] * d[i]; return Math.sqrt(s / Math.max(1, i1 - i0));
    });
    return std(env) > 1e-4 ? env : null;
  } catch { return null; }
}
function corr(a, b) {
  const ma = mean(a), mb = mean(b); let s = 0, sa = 0, sb = 0;
  for (let i = 0; i < a.length; i++) { s += (a[i] - ma) * (b[i] - mb); sa += (a[i] - ma) ** 2; sb += (b[i] - mb) ** 2; }
  return sa && sb ? s / Math.sqrt(sa * sb) : 0;
}

// light on the phone: 8 frames a second over 6 seconds at 288 px is enough to judge the mouth, the face and the sharpness
export async function scoreVideo(blob, { audio, ref, expectSec = 0, useSync = true, onStage, fps = 8, maxSec = 6, signal } = {}) {
  const human = await getHuman(onStage);
  const v = document.createElement("video"); v.muted = true; v.playsInline = true; v.preload = "auto";
  const url = URL.createObjectURL(blob); v.src = url;
  try {
    await new Promise((res, rej) => { v.onloadedmetadata = res; v.onerror = () => rej(new Error("ما نجمتش نحل الفيديو")); setTimeout(() => rej(new Error("الفيديو ما تحلّش")), 15000); });
    let dur = v.duration;
    if (!isFinite(dur)) { v.currentTime = 1e6; await new Promise(r => { v.onseeked = r; setTimeout(r, 3000); }); dur = v.duration; v.currentTime = 0; }
    if (!isFinite(dur) || !dur) dur = expectSec || 5;
    const W = 288, H = Math.round(W * (v.videoHeight || 640) / (v.videoWidth || 360));
    const c = canvas(W, H), x = c.getContext("2d", { willReadFrequently: true });
    const times = []; for (let t = 0.1; t < Math.min(dur, maxSec) - 0.05; t += 1 / fps) times.push(t);
    const meshes = [];
    for (let i = 0; i < times.length; i++) {
      if (signal?.aborted) throw Object.assign(new Error("cancelled"), { cancelled: true });
      v.currentTime = times[i];
      await new Promise(r => { v.onseeked = r; setTimeout(r, 2500); });
      x.drawImage(v, 0, 0, W, H);
      const t0 = performance.now();
      meshes.push(await detect(human, c));
      // rest as long as the picture took (at least a little), so the phone's graphics chip is busy half the time at most
      await new Promise(r => setTimeout(r, Math.max(30, Math.min(800, performance.now() - t0))));
      if (i === Math.floor(times.length / 2) && meshes[i]) meshes.sharp = sharpness(c, faceBox(meshes[i]));
      onStage?.(`نقيّم النتيجة... ${Math.round(((i + 1) / times.length) * 100)}%`);
    }
    const ok = meshes.map((m, i) => m ? i : -1).filter(i => i >= 0);
    const parts = {}, notes = [];
    parts.face = ok.length / (times.length || 1);
    if (ok.length >= 6) {
      const mouth = ok.map(i => mouthOpen(meshes[i]));
      parts.motion = clamp(std(mouth) / 0.018);
      // lip-sync: does the mouth open when the voice is loud? (best match within ±0.35 s)
      if (useSync) {
        const env = (await audioEnvelope(blob, ok.map(i => times[i]))) || (audio && await audioEnvelope(audio, ok.map(i => times[i])));
        if (env) {
          let best = -1;
          for (let lag = -3; lag <= 3; lag++) {
            const a = [], b = [];
            for (let k = 0; k < mouth.length; k++) if (k + lag >= 0 && k + lag < env.length) { a.push(mouth[k]); b.push(env[k + lag]); }
            if (a.length > 5) best = Math.max(best, corr(a, b));
          }
          // a still mouth can't be in sync, whatever the numbers say
          parts.sync = clamp((best - 0.2) / 0.45) * clamp(std(mouth) / 0.012);
          parts.syncRaw = +best.toFixed(3);
        }
      }
      // jitter: shaking of stable points between frames
      const pts = [33, 263, 1, 168];
      const acc = [];
      for (let k = 2; k < ok.length; k++) {
        if (ok[k] - ok[k - 2] !== 2) continue;
        const A = meshes[ok[k - 2]], B = meshes[ok[k - 1]], C = meshes[ok[k]], fw = dist(B[234], B[454]) || 1;
        acc.push(mean(pts.map(p => Math.hypot(A[p][0] - 2 * B[p][0] + C[p][0], A[p][1] - 2 * B[p][1] + C[p][1]))) / fw);
      }
      parts.stable = acc.length ? 1 - clamp((mean(acc) - 0.006) / 0.03) : 0.7;
      if (ref?.geometry) {
        const g = mean(ok.map(i => mean(geometry(meshes[i]).map((v2, j) => Math.abs(v2 - ref.geometry[j]) / (ref.geometry[j] || 1)))));
        parts.ident = clamp(1 - (g - 0.04) * 5);
      }
      if (meshes.sharp != null) parts.sharp = ref?.sharp ? clamp(meshes.sharp / (ref.sharp * 0.6)) : clamp(meshes.sharp / 60);
    }
    const W8 = { face: 0.1, sync: 0.25, ident: 0.2, sharp: 0.2, stable: 0.1, motion: 0.15 };
    let tot = 0, wsum = 0;
    for (const [k, w] of Object.entries(W8)) if (parts[k] != null && k in W8) { tot += w * parts[k]; wsum += w; }
    let score = wsum ? (tot / wsum) * 100 : 0;
    if (parts.face < 0.6) { score *= parts.face; notes.push("الوجه ما يبانش في برشا تصاور"); }
    if (expectSec && dur < expectSec * 0.8) { score *= 0.75 + 0.25 * (dur / expectSec); notes.push("أقصر من الصوت"); }
    if (parts.sync != null && parts.sync < 0.4) notes.push("الفم ما يمشيش مليح مع الصوت");
    if (parts.motion != null && parts.motion < 0.25) notes.push("الفم ما يتحرّكش برشا");
    if (parts.stable != null && parts.stable < 0.5) notes.push("فما رعشة");
    return { score: Math.round(score), parts, notes, duration: dur };
  } finally { URL.revokeObjectURL(url); v.removeAttribute("src"); v.load?.(); }
}
