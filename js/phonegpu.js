// «🎮 على GPU التلفون»: the talking video is made on the phone's own GPU (WebGPU), with Ampixa talkinghead
// (Apache-2.0, lib/talkinghead). No Hugging Face GPU, no quota. The 8 model files (167.9 MB) download once after the
// person asks for it in ⚙️, each one checked against its SHA-256, and then stay on the phone.
const BASE = new URL("../lib/talkinghead/", import.meta.url).href;
const KEY = "phonegpu_ready"; // set once every model file downloaded and passed its check

let enginePromise = null, ortPromise = null;

// what this phone lacks for the engine, in words for the person (empty = it can run)
const FAKE = () => localStorage.getItem("dev_phone_fake"); // only for testing the app's flow on a machine without WebGPU
export async function check() {
  if (FAKE()) return [];
  const missing = [];
  if (!("gpu" in navigator)) missing.push("WebGPU");
  if (typeof VideoEncoder === "undefined" || typeof AudioEncoder === "undefined") missing.push("WebCodecs");
  if (typeof WebAssembly?.Suspending === "undefined") missing.push("JSPI");
  if (!missing.includes("WebGPU")) {
    try { if (!(await navigator.gpu.requestAdapter())) missing.push("GPU adapter"); } catch { missing.push("GPU adapter"); }
  }
  return missing;
}
export const ready = () => localStorage.getItem(KEY) === "1";
// off unless the person turns it on: it takes the whole phone while it works
export const auto = () => localStorage.getItem("phonegpu_auto") === "1";
export const setAuto = on => localStorage.setItem("phonegpu_auto", on ? "1" : "0");
// set while the engine works; still set at the next start means the phone was stuck and closed: turn it off
export function crashedLastTime() {
  const t = +localStorage.getItem("phonegpu_busy") || 0;
  localStorage.removeItem("phonegpu_busy");
  if (t) setAuto(false);
  return !!t;
}
// a smaller photo is plenty for a phone screen and needs far less memory
async function shrink(file, max = 512) {
  const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
  const k = Math.min(1, max / Math.max(bmp.width, bmp.height));
  if (k >= 1) { bmp.close?.(); return file; }
  const c = new OffscreenCanvas(Math.round(bmp.width * k / 2) * 2, Math.round(bmp.height * k / 2) * 2);
  c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height); bmp.close?.();
  return new File([await c.convertToBlob({ type: "image/jpeg", quality: 0.92 })], "photo.jpg", { type: "image/jpeg" });
}

function loadOrt() {
  return ortPromise ??= new Promise((res, rej) => {
    if (globalThis.ort) return res(globalThis.ort);
    const s = document.createElement("script");
    s.src = BASE + "vendor/ort/ort.webgpu.min.js";
    s.onload = () => {
      const ort = globalThis.ort;
      ort.env.wasm.wasmPaths = BASE + "vendor/ort/";
      // GitHub Pages can't turn on cross-origin isolation, so no wasm threads; the networks run on the GPU anyway
      if (!globalThis.crossOriginIsolated) ort.env.wasm.numThreads = 1;
      res(ort);
    };
    s.onerror = () => { ortPromise = null; rej(new Error("ما نجمتش نحلّ onnxruntime")); };
    document.head.appendChild(s);
  });
}

const AR = s => /loading Python/.test(s) ? "نحضّرو Python على التلفون..."
  : /loading models/.test(s) ? "نحضّرو الموديلات..."
  : /preparing model (\d+) \/ (\d+)/.test(s) ? s.replace(/preparing model (\d+) \/ (\d+)/, "نحضّرو الموديل $1 من $2 على الـ GPU...")
  : /finding the face/.test(s) ? "نلوّجو على الوجه..."
  : /reading the audio/.test(s) ? "نقراو الصوت..."
  : /planning the motion/.test(s) ? "نخطّطو حركة الفم والراس..."
  : /rendering frame (\d+) \/ (\d+)/.test(s) ? s.replace(/rendering frame (\d+) \/ (\d+)/, "نرسمو الصورة $1 من $2 على GPU التلفون...")
  : s;

// downloads (first time) and prepares the engine; onDownload(done, total) while the files come
export async function prepare({ onStage = () => {}, onDownload = () => {} } = {}) {
  if (!enginePromise) {
    enginePromise = (async () => {
      const missing = await check();
      if (missing.length) throw Object.assign(new Error("التلفون هذا ما فيهش: " + missing.join("، ")), { unsupported: true, missing });
      await loadOrt();
      const { Engine } = await import(BASE + "engine.js");
      const eng = new Engine({ onStatus: s => eng._onStage?.(AR(s)), onDownload: (d, t) => eng._onDownload?.(d, t) });
      eng._onStage = onStage; eng._onDownload = onDownload;
      await eng.init();
      localStorage.setItem(KEY, "1");
      return eng;
    })();
    enginePromise.catch(() => { enginePromise = null; });
  }
  const eng = await enginePromise;
  eng._onStage = onStage; eng._onDownload = onDownload;
  return eng;
}

// photo + voice -> { blob, mime } made on this phone's GPU
export async function render(imgFile, audioFile, { onStage = () => {}, onProgress = () => {}, signal, seed = 1, headMotion = 1 } = {}) {
  if (FAKE()) {
    for (let i = 1; i <= 5; i++) { await new Promise(r => setTimeout(r, 300)); onStage(`نرسمو الصورة ${i * 20} من 100 على GPU التلفون...`); onProgress(i / 5); }
    const blob = await (await fetch(FAKE())).blob(); return { blob, mime: "video/mp4", timings: {} };
  }
  localStorage.setItem("phonegpu_busy", String(Date.now()));
  try {
    const eng = await prepare({ onStage, onDownload: (d, t) => t && onStage(`⬇️ نحمّلو موديل التلفون ${(d / 1e6).toFixed(0)} / ${(t / 1e6).toFixed(0)} MB (مرّة برك)`) });
    if (signal?.aborted) throw Object.assign(new Error("cancelled"), { cancelled: true });
    // relaxed: after each frame it rests twice as long as the frame took, so the GPU works about a third of the
    // time, like an ordinary app, and the phone stays cool and usable
    eng.restMs = ms => Math.max(60, Math.min(3000, 2 * ms));
    onStage("نلوّجو على الوجه...");
    await eng.register(await shrink(imgFile));
    const blob = await eng.speak(audioFile, {
      seed, headMotion,
      onFrame: (i, n) => {
        if (signal?.aborted) throw Object.assign(new Error("cancelled"), { cancelled: true });
        onProgress((i + 1) / n);
      },
    });
    return { blob, mime: "video/mp4", timings: eng.timings.speak };
  } finally {
    // the GPU and the memory go back to the phone; the files stay stored, so next time only the setup is redone
    try { const eng = await enginePromise; await eng?.release(); } catch {}
    enginePromise = null;
    localStorage.removeItem("phonegpu_busy");
  }
}

export async function releaseNow() { try { const eng = await enginePromise; await eng?.release(); } catch {} enginePromise = null; }
export function forget() { localStorage.removeItem(KEY); setAuto(false); return caches.delete("ampixa-talkinghead-4e02c98"); }
