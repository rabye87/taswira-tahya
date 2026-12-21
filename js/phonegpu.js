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
  const eng = await prepare({ onStage, onDownload: (d, t) => t && onStage(`⬇️ نحمّلو موديل التلفون ${(d / 1e6).toFixed(0)} / ${(t / 1e6).toFixed(0)} MB (مرّة برك)`) });
  if (signal?.aborted) throw Object.assign(new Error("cancelled"), { cancelled: true });
  onStage("نلوّجو على الوجه...");
  await eng.register(imgFile);
  const blob = await eng.speak(audioFile, {
    seed, headMotion,
    onFrame: (i, n) => {
      if (signal?.aborted) throw Object.assign(new Error("cancelled"), { cancelled: true });
      onProgress((i + 1) / n);
    },
  });
  return { blob, mime: "video/mp4", timings: eng.timings.speak };
}

export function forget() { localStorage.removeItem(KEY); return caches.delete("ampixa-talkinghead-4e02c98"); }
