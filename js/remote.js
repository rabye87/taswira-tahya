// Online modes: free Hugging Face Spaces through the Gradio client.
// Each mode has an ordered list of Spaces. If one is asleep, broken or has
// no matching endpoint, the next one is tried.
import { Client, handle_file } from "../lib/gradio-client.js";

const NATURAL_PROMPT = "A realistic video of a person speaking and moving their head and eyes accordingly, sometimes looking at the camera and sometimes looking away but with subtle hands movement that complements their speech.";

export const PROVIDERS = {
  talk: [
    { space: "alexnasa/OmniAvatar", label: "حركة طبيعية (OmniAvatar)", ep: "/infer_scene",
      args: f => ({ image_path: handle_file(f.img), audio_path: handle_file(f.audio), text: NATURAL_PROMPT, num_steps: 4 }),
      pick: d => d[0] },
    { space: "multimodalart/MoDA-fast-talking-head", label: "النسخة الخفيفة (MoDA)", ep: "/generate_motion",
      args: f => [handle_file(f.img), handle_file(f.audio), "None", 1.2], pick: d => d[0] },
  ],
  sync: [
    { space: "fffiloni/LatentSync", label: "lip-sync (LatentSync)", ep: "/generate_lip_sync_video",
      args: f => ({ input_video_path: handle_file(f.video), input_audio_path: handle_file(f.audio) }), pick: d => d[0] },
  ],
  mimic: [
    { space: "innoai/LivePortrait", label: "LivePortrait", ep: "/gpu_wrapped_execute_video",
      args: f => [handle_file(f.img), { video: handle_file(f.video), subtitles: null }, true, true, true], pick: d => d[0] },
    { space: "KwaiVGI/LivePortrait", label: "LivePortrait (الأصلي)", ep: "/gpu_wrapped_execute_video",
      args: f => [handle_file(f.img), { video: handle_file(f.video), subtitles: null }, true, true, true], pick: d => d[0] },
  ],
  "3d": [
    { space: "tencent/Hunyuan3D-2", label: "3D (Hunyuan3D-2)", ep: "/generation_all",
      args: f => ({ caption: null, image: handle_file(f.img), steps: 30, guidance_scale: 5, seed: 1234,
        octree_resolution: 256, check_box_rembg: true, num_chunks: 8000, randomize_seed: true }),
      pick: d => d[1] || d[0] },
  ],
};

const urlOf = x => x?.url || x?.video?.url || x?.value?.url || x?.path || (typeof x === "string" ? x : null);
export const isQuota = m => /quota|exceeded|rate.?limit|too many requests|429/i.test(m);
export const isAsleep = m => /paused|sleep|build|runtime_error|starting|not running|space_error/i.test(m);
export const isNetwork = m => /failed to fetch|networkerror|load failed|network|err_internet|connection errored|offline|metadata could not be loaded|could not get space status|could not resolve app config|timed? ?out/i.test(m);

class Cancelled extends Error { constructor() { super("cancelled"); this.cancelled = true; } }
export { Cancelled };

// run(mode, files, { token, onStage, signal }) -> { url, provider }
export async function run(mode, files, { token, onStage = () => {}, signal } = {}) {
  const list = PROVIDERS[mode];
  let lastErr;
  for (let i = 0; i < list.length; i++) {
    const p = list[i];
    if (signal?.aborted) throw new Cancelled();
    try {
      onStage({ kind: "connect", label: p.label, try: i + 1, of: list.length });
      const app = await Client.connect(p.space, {
        ...(token ? { token } : {}), events: ["data", "status"],
        status_callback: s => {
          if (s.status === "sleeping" || s.status === "starting" || s.status === "building")
            onStage({ kind: "waking", label: p.label, detail: s.status });
          else if (s.status === "paused" || s.status === "space_error" || s.status === "error")
            onStage({ kind: "down", label: p.label, detail: s.status });
        },
      });
      // skip a Space that changed its API instead of sending it wrong inputs
      try {
        const api = await app.view_api();
        if (api?.named_endpoints && !api.named_endpoints[p.ep]) throw new Error("endpoint missing: " + p.ep);
      } catch (e) { if (/endpoint missing/.test(e.message)) throw e; }
      if (signal?.aborted) throw new Cancelled();
      onStage({ kind: "upload", label: p.label });
      const job = app.submit(p.ep, p.args(files));
      const onAbort = () => { try { job.cancel(); } catch {} };
      signal?.addEventListener("abort", onAbort, { once: true });
      let data = null;
      try {
        for await (const msg of job) {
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
      } finally { signal?.removeEventListener("abort", onAbort); }
      if (signal?.aborted) throw new Cancelled();
      const url = urlOf(p.pick(data || []));
      if (!url) throw new Error("الموديل ما رجّع حتى نتيجة");
      onStage({ kind: "fetch", label: p.label });
      return { url, provider: p.label };
    } catch (e) {
      if (e?.cancelled || signal?.aborted) throw new Cancelled();
      lastErr = e;
      const m = errText(e);
      console.warn(p.space, "failed:", m);
      if (isNetwork(m) && !navigator.onLine) throw e; // no point trying the next Space offline
      if (i < list.length - 1) onStage({ kind: "fallback", from: p.label, to: list[i + 1].label, reason: m });
    }
  }
  throw lastErr || new Error("ما خدم حتى موديل");
}

export function errText(e) {
  if (!e) return "";
  if (typeof e === "string") return e;
  return e.message || e.status?.message || e.detail || JSON.stringify(e).slice(0, 300);
}
