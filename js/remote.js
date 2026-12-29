// Online modes: free Hugging Face Spaces through the Gradio client.
// Each mode has an ordered list of Spaces. If one is asleep, broken or has
// no matching endpoint, the next one is tried.
import { Client, handle_file } from "../lib/gradio-client.js";

const NATURAL_PROMPT = "A realistic video of a person speaking and moving their head and eyes accordingly, sometimes looking at the camera and sometimes looking away but with subtle hands movement that complements their speech.";

// Each Space lists its inputs (view_api). We fill them by kind (photo, voice, video)
// and by name, so a Space that adds or reorders an input still gets the right values.
// `set` gives values by input name; `legacy` is the old fixed call, used only if the list can't be read.
export const PROVIDERS = {
  talk: [
    { space: "alexnasa/OmniAvatar", label: "حركة طبيعية (OmniAvatar)", ep: "/infer_scene", maxAudio: 5,
      set: { text: NATURAL_PROMPT, prompt: NATURAL_PROMPT, num_steps: 4 },
      legacy: f => ({ image_path: handle_file(f.img), audio_path: handle_file(f.audio), text: NATURAL_PROMPT, num_steps: 4 }),
      pick: d => d[0] },
    { space: "multimodalart/MoDA-fast-talking-head", label: "النسخة الخفيفة (MoDA)", ep: "/generate_motion",
      set: { emotion_name: "None", cfg_scale: 1.2 },
      legacy: f => [handle_file(f.img), handle_file(f.audio), "None", 1.2], pick: d => d[0] },
  ],
  sync: [
    { space: "fffiloni/LatentSync", label: "lip-sync (LatentSync)", ep: "/generate_lip_sync_video", maxAudio: 8,
      legacy: f => ({ input_video_path: { video: handle_file(f.video), subtitles: null }, input_audio_path: handle_file(f.audio) }), pick: d => d[0] },
  ],
  mimic: [
    { space: "innoai/LivePortrait", label: "LivePortrait", ep: "/gpu_wrapped_execute_video", flags: true,
      legacy: f => [handle_file(f.img), { video: handle_file(f.video), subtitles: null }, true, true, true], pick: d => d[0] },
    { space: "KwaiVGI/LivePortrait", label: "LivePortrait (الأصلي)", ep: "/gpu_wrapped_execute_video", flags: true,
      legacy: f => [handle_file(f.img), { video: handle_file(f.video), subtitles: null }, true, true, true], pick: d => d[0] },
  ],
  // 4.0 the photo talks with its hands: photo + voice, the whole body follows the speech
  hands: [
    { space: "multimodalart/ltx2-audio-to-video", label: "يحكي بيديه (LTX-2)", ep: "/generate",
      legacy: (f, s) => [handle_file(f.img), handle_file(f.audio), s.prompt, "", s.video_duration, -1], pick: d => d[0] },
  ],
  // 4.0 the photo moves: photo + a movement in words
  move: [
    { space: "zerogpu-aoti/wan2-2-fp8da-aoti-faster", label: "تحريك (Wan 2.2)", ep: "/generate_video",
      set: { steps: 4, randomize_seed: true },
      legacy: (f, s) => ({ input_image: handle_file(f.img), prompt: s.prompt, steps: 4, duration_seconds: s.duration_seconds, randomize_seed: true }), pick: d => d[0] },
    // end_image stays empty: with the same photo there, the video would come back to where it started
    { space: "Upsampler/wan-2-2-14b-image-to-video", label: "تحريك (Wan 2.2، نسخة ثانية)", ep: "/generate_video",
      set: { steps: 4, randomize_seed: true, end_image: null },
      legacy: (f, s) => ({ input_image: handle_file(f.img), prompt: s.prompt, steps: 4, duration_seconds: s.duration_seconds, randomize_seed: true }), pick: d => d[0] },
  ],
  // 4.0 the photo copies a whole body, hands and fingers included
  body: [
    { space: "alexnasa/Wan2.2-Animate-ZEROGPU", label: "حركة البدن (Wan Animate)", ep: "/animate_scene",
      set: { rc_str: "Pose Retarget", resolution_choice: "Low Res" },
      legacy: (f, s) => [{ video: handle_file(f.video), subtitles: null }, s.max_duration_s, handle_file(f.img), "Pose Retarget", "Low Res"], pick: d => d[0] },
  ],
  // 9.7 a picture from words (js/shots.js). The first keeps the face of the picture it is given, so the same invented person goes through a whole film
  photo: [
    { space: "black-forest-labs/FLUX.2-klein-4B", label: "رسّام FLUX.2", ep: "/infer", face: true,
      set: { mode_choice: "Distilled (4 steps)", num_inference_steps: 4, guidance_scale: 1, randomize_seed: false, prompt_upsampling: false },
      legacy: (f, s) => ({ prompt: s.prompt, input_images: f.img ? [{ image: handle_file(f.img), caption: null }] : [], mode_choice: s.mode_choice, seed: s.seed, randomize_seed: false, width: s.width, height: s.height, num_inference_steps: 4, guidance_scale: 1, prompt_upsampling: false }), pick: d => d[0] },
    { space: "mrfakename/Z-Image-Turbo", label: "رسّام Z-Image", ep: "/generate_image",
      set: { num_inference_steps: 9, randomize_seed: false },
      legacy: (f, s) => ({ prompt: s.prompt, height: s.height, width: s.width, num_inference_steps: 9, seed: s.seed, randomize_seed: false }), pick: d => d[0] },
  ],
  "3d": [
    { space: "tencent/Hunyuan3D-2", label: "3D (Hunyuan3D-2)", ep: "/generation_all",
      set: { caption: null, steps: 30, guidance_scale: 5, seed: 1234, octree_resolution: 256, check_box_rembg: true, num_chunks: 8000, randomize_seed: true },
      legacy: f => ({ caption: null, image: handle_file(f.img), steps: 30, guidance_scale: 5, seed: 1234,
        octree_resolution: 256, check_box_rembg: true, num_chunks: 8000, randomize_seed: true }),
      pick: d => d[1] || d[0] },
  ],
};

// build the call from the Space's own list of inputs
export function buildArgs(p, files, info) {
  const params = info?.parameters;
  if (!params?.length) return p.legacy(files, p.set || {});
  const out = [], named = {};
  let allNamed = true;
  for (const prm of params) {
    if (prm.hidden || /^state$/i.test(prm.component || "")) { out.push(null); continue; } // the client fills state itself
    const comp = (prm.component || "").toLowerCase(), name = prm.parameter_name || "";
    const py = JSON.stringify(prm.python_type || "");
    let v;
    if (name && p.set && name in p.set) v = p.set[name];
    else if (comp === "gallery") v = files.img ? [{ image: handle_file(files.img), caption: null }] : [];
    else if (comp === "image") v = files.img ? handle_file(files.img) : null;
    else if (comp === "audio") v = files.audio ? handle_file(files.audio) : null;
    // Gradio 4/5 videos are {video, subtitles}; Gradio 6 takes the file itself. The Space's own type decides.
    else if (comp === "video" || /video\s*:/.test(py)) v = files.video ? (/video\s*:/.test(py) ? { video: handle_file(files.video), subtitles: null } : handle_file(files.video)) : null;
    else if (comp === "file" || comp === "model3d") v = files.video ? handle_file(files.video) : files.img ? handle_file(files.img) : null;
    else if (comp === "checkbox" && p.flags) v = true;
    else if (prm.parameter_has_default) v = prm.parameter_default;
    else if (comp === "textbox") v = "";
    else v = null;
    out.push(v); if (name) named[name] = v; else allNamed = false;
  }
  return allNamed ? named : out;
}

// find the result file wherever the Space put it (FileData, {video}, {value}, nested lists...)
function urlOf(x, depth = 0) {
  if (x == null || depth > 5) return null;
  if (typeof x === "string") return /^https?:\/\/|^\/|\.(mp4|webm|mov|glb|gltf|obj)(\?|$)/i.test(x) ? x : null;
  if (Array.isArray(x)) { for (const y of x) { const u = urlOf(y, depth + 1); if (u) return u; } return null; }
  if (typeof x === "object") {
    if (typeof x.url === "string" && x.url) return x.url;
    for (const k of ["video", "value", "file", "model", "path"]) { const u = urlOf(x[k], depth + 1); if (u) return u; }
    for (const y of Object.values(x)) { const u = urlOf(y, depth + 1); if (u) return u; }
  }
  return null;
}
// ZeroGPU Spaces share one free GPU quota per person (or per connection without a token)
export const isQuota = m => /quota|exceeded|rate.?limit|too many requests|\b429\b|sign.?in to|log.?in to|create a free account|pro subscription/i.test(m);
export const isBusy = m => /stalled|connect timeout|no gpu was available|gpu task aborted|queue is full|busy|cuda out of memory|out of memory/i.test(m);
export const isAsleep = m => /paused|sleep|build|runtime_error|starting|not running|space_error/i.test(m);
export const isNetwork = m => /failed to fetch|networkerror|load failed|network|err_internet|connection errored|offline|metadata could not be loaded|could not get space status|could not resolve app config|timed? ?out/i.test(m);

class Cancelled extends Error { constructor() { super("cancelled"); this.cancelled = true; } }
export { Cancelled };

const withTimeout = (pr, ms, msg) => Promise.race([pr, new Promise((_, j) => setTimeout(() => j(Object.assign(new Error(msg), { stalled: true })), ms))]);
const STALL_MS = (+globalThis.localStorage?.getItem("dev_stall_ms")) || 6 * 60e3; // the free GPU queue sends news at least this often while a call is alive
const CONNECT_MS = 10 * 60e3; // a sleeping Space can take minutes to wake up, but not forever
// runOne(provider, files, opts) -> { url, provider }: one Space, with live status
export async function runOne(p, files, { token, onStage = () => {}, signal } = {}) {
  if (signal?.aborted) throw new Cancelled();
  const app = await withTimeout(Client.connect(p.space, {
    ...(token ? { token } : {}), events: ["data", "status"],
    status_callback: s => {
      if (s.status === "sleeping" || s.status === "starting" || s.status === "building")
        onStage({ kind: "waking", label: p.label, detail: s.status });
      else if (s.status === "paused" || s.status === "space_error" || s.status === "error")
        onStage({ kind: "down", label: p.label, detail: s.status });
    },
  }), CONNECT_MS, "الموديل ما فاقش (connect timeout)");
  // each call closes its connection when done: open ones pile up during a long job and block new calls
  // a Space that refuses at once can close the call before we start listening: the client then only says "404: Not Found".
  // Ask again to hear the real reason; when it keeps doing it, the free quota is what refuses that fast.
  try {
    for (let i = 0; ; i++) {
      try { return await runOnApp(app, p, files, { onStage, signal }); }
      catch (e) {
        if (!/^404: Not Found$/.test(errText(e))) throw e;
        if (i >= 2) throw new Error("refused at once, most likely the free GPU quota");
      }
    }
  }
  finally { try { app.close(); } catch {} }
}

async function runOnApp(app, p, files, { onStage, signal }) {
  // skip a Space that changed its API instead of sending it wrong inputs
  let info = null;
  try {
    const api = await app.view_api();
    if (api?.named_endpoints && !api.named_endpoints[p.ep]) throw new Error("endpoint missing: " + p.ep);
    info = api?.named_endpoints?.[p.ep] || null;
  } catch (e) { if (/endpoint missing/.test(e.message)) throw e; }
  if (signal?.aborted) throw new Cancelled();
  onStage({ kind: "upload", label: p.label });
  const job = app.submit(p.ep, buildArgs(p, files, info));
  const onAbort = () => { try { job.cancel(); } catch {} };
  signal?.addEventListener("abort", onAbort, { once: true });
  let data = null;
  // a call that goes silent (no queue news, no progress) for too long is dropped, so a long job never hangs on it
  let beat = Date.now(), stallTimer = null;
  const stalled = new Promise((_, rej) => { stallTimer = setInterval(() => {
    if (Date.now() - beat > STALL_MS) rej(Object.assign(new Error("الموديل علق وما عادش يجاوب (stalled)"), { stalled: true }));
  }, 5000); });
  stalled.catch(() => {});
  const it = job[Symbol.asyncIterator]();
  try {
    while (true) {
      const { value: msg, done } = await Promise.race([it.next(), stalled]);
      if (done) break;
      beat = Date.now();
      if (signal?.aborted) throw new Cancelled();
      if (msg.type === "status") {
        if (msg.stage === "error") throw new Error(msg.message || "Space error");
        if (msg.stage === "pending" && msg.position != null && msg.position > 0)
          onStage({ kind: "queue", label: p.label, position: msg.position, size: msg.size, eta: msg.eta });
        else if (msg.stage === "pending" || msg.stage === "generating") {
          const pd = msg.progress_data?.[0];
          onStage({ kind: "work", label: p.label, eta: msg.eta,
            progress: pd && pd.length ? (pd.index + 1) / pd.length : (pd?.progress ?? null) });
        }
      } else if (msg.type === "data") { data = msg.data; break; }
    }
  } catch (e) { if (e?.stalled) try { job.cancel(); } catch {} throw e; }
  finally { clearInterval(stallTimer); signal?.removeEventListener("abort", onAbort); }
  if (signal?.aborted) throw new Cancelled();
  const url = urlOf(p.pick(data || [])) || urlOf(data);
  if (!url) throw new Error("الموديل ما رجّع حتى نتيجة: " + JSON.stringify(data).slice(0, 220));
  return { url, provider: p.label, space: p.space };
}

// run(mode, files, opts) -> first Space of the mode that works
export async function run(mode, files, opts = {}) {
  // opts.set: this job's own values (the movement in words, the length), on top of the Space's
  const list = PROVIDERS[mode].map(p => opts.set ? { ...p, set: { ...p.set, ...opts.set } } : p), onStage = opts.onStage || (() => {});
  let lastErr, quotaErr;
  for (let i = 0; i < list.length; i++) {
    try {
      onStage({ kind: "connect", label: list[i].label, try: i + 1, of: list.length });
      const out = await runOne(list[i], files, opts);
      onStage({ kind: "fetch", label: list[i].label });
      return out;
    } catch (e) {
      if (e?.cancelled || opts.signal?.aborted) throw new Cancelled();
      lastErr = e;
      const m = errText(e);
      if (isQuota(m)) quotaErr = e;
      console.warn(list[i].space, "failed:", m);
      if (isNetwork(m) && !navigator.onLine) throw e;
      if (i < list.length - 1) onStage({ kind: "fallback", from: list[i].label, to: list[i + 1].label, reason: m });
    }
  }
  // the quota is the useful reason, even when the last Space only dropped the line
  if (quotaErr && isNetwork(errText(lastErr))) throw quotaErr;
  throw lastErr || new Error("ما خدم حتى موديل");
}

export function errText(e) {
  if (!e) return "";
  if (typeof e === "string") return e;
  return e.message || e.status?.message || e.detail || JSON.stringify(e).slice(0, 300);
}
