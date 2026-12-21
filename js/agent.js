// «العون الذكي»: an AI reviewer that looks at frames of each result next to the original photo,
// says in Tunisian Arabic what is wrong, and picks the next fix. It runs on Hugging Face's
// Inference Providers (a vision model) with the user's own token. Without a token, or if the
// service refuses, simple rules based on the phone's own measurements take its place.

const ROUTER = "https://router.huggingface.co/v1/chat/completions";
// tried in order; Hugging Face changes which models are served, so more than one
export const VLM_MODELS = ["deepseek-ai/DeepSeek-V4-Flash-Vision-Exp", "meta-models/Muse-Glimmer-30B", "Qwen/Qwen2.5-VL-7B-Instruct",
  "zai-org/GLM-4.5V", "Qwen/Qwen2.5-VL-3B-Instruct", "google/gemma-3-27b-it"];
export const BRAINS = { auto: "تلقائي (الأحسن اللي يخدم)", "deepseek-ai/DeepSeek-V4-Flash-Vision-Exp": "DeepSeek V4 Flash Vision",
  "meta-models/Muse-Glimmer-30B": "Muse Glimmer (Meta)", "Qwen/Qwen2.5-VL-7B-Instruct": "Qwen 2.5 VL", "zai-org/GLM-4.5V": "GLM-4.5V" };
export const ACTIONS = ["accept", "fix_lips", "more_steps", "other_model"];

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));

async function toDataUrl(src, w = 384) {
  const W = src.videoWidth || src.width, H = src.videoHeight || src.height;
  const c = document.createElement("canvas"); c.width = w; c.height = Math.round(w * H / W);
  c.getContext("2d").drawImage(src, 0, 0, c.width, c.height);
  return c.toDataURL("image/jpeg", 0.8);
}

// 4 frames spread over the video
export async function grabFrames(blob, n = 4) {
  const v = document.createElement("video"); v.muted = true; v.playsInline = true;
  const url = URL.createObjectURL(blob); v.src = url;
  try {
    await new Promise((r, j) => { v.onloadedmetadata = r; v.onerror = j; setTimeout(j, 15000); });
    let d = isFinite(v.duration) && v.duration ? v.duration : 4;
    const out = [];
    for (let i = 0; i < n; i++) {
      v.currentTime = d * (i + 0.5) / n;
      await new Promise(r => { v.onseeked = r; setTimeout(r, 2500); });
      out.push(await toDataUrl(v));
    }
    return out;
  } finally { URL.revokeObjectURL(url); }
}

const PROMPT = (mode, label, metrics, lessons) => `You are a strict video quality reviewer for a talking-photo app.
Image 1 is the ORIGINAL photo. Images 2-5 are frames from a generated video made by "${label}" (${mode === "mimic" ? "the photo copies the motion of a driving video" : "the photo should speak a voice recording"}).
Phone measurements (0-1, higher is better): ${JSON.stringify(metrics || {})}. "sync" = mouth opening follows the voice loudness.
${lessons || ""}
Judge: identity (same person as the photo?), artifacts (warping, blur, melted teeth/eyes, flicker), mouth (plausible speaking mouth shapes, teeth, lips).
Then choose ONE next action:
- "accept": good enough.
- "fix_lips": face is fine but mouth/lip-sync is weak -> redo only the lips.
- "more_steps": artifacts/blur suggest more generation steps would help (same model).
- "other_model": identity lost or video broken -> try a different model.
Answer ONLY with JSON, no markdown:
{"score":0-10,"identity":0-10,"artifacts":0-10,"mouth":0-10,"problems":["short problem in Tunisian Arabic, Arabic script"],"action":"accept|fix_lips|more_steps|other_model","note":"one short sentence in Tunisian Arabic, Arabic script"}`;

function parseJson(text) {
  const m = String(text || "").match(/\{[\s\S]*\}/);
  if (!m) return null;
  try { return JSON.parse(m[0]); } catch { return null; }
}

// one call to a vision model on Hugging Face; tries the models in order; returns parsed JSON
async function callVLM(token, content, signal, maxTokens = 400) {
  if (!token) throw Object.assign(new Error("no token"), { noToken: true });
  let lastErr; const errs = [];
  // the brain the person chose goes first, then the one that answered last time, then the rest
  const chosen = localStorage.getItem("vlm_choice"), last = localStorage.getItem("vlm_model");
  const first = [chosen && chosen !== "auto" ? chosen : null, last].filter(Boolean);
  const models = [...new Set([...first, ...VLM_MODELS])];
  for (const model of models) {
    try {
      const r = await fetch(ROUTER, {
        method: "POST", signal,
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ model, messages: [{ role: "user", content }], max_tokens: maxTokens, temperature: 0.2 }),
      });
      if (r.status === 401 || r.status === 403) throw Object.assign(new Error("المفتاح ما يخدمش مع العون (" + r.status + ")، شوف إلّي علّمت Make calls to Inference Providers"), { fatal: true });
      if (r.status === 402) throw Object.assign(new Error("الرصيد البلاش متاع العون الذكي كمل هالشهر"), { fatal: true, credits: true });
      if (!r.ok) { const t = (await r.text()).slice(0, 120); errs.push(`${model.split("/")[1]} ${r.status} ${t}`); lastErr = new Error(model + " " + r.status); continue; }
      const j = await r.json();
      const out = parseJson(j.choices?.[0]?.message?.content);
      if (!out) { errs.push(`${model.split("/")[1]}: bad JSON`); lastErr = new Error(model + ": جواب موش مفهوم"); continue; }
      localStorage.setItem("vlm_model", model);
      return { out, model };
    } catch (e) {
      if (e?.name === "AbortError" || e?.fatal) throw e;
      errs.push(`${model.split("/")[1]}: ${e?.message || e}`); lastErr = e;
    }
  }
  // every brain failed: say why for each one, so it can be fixed
  throw new Error("العون ما جاوبش | " + (errs.join(" | ") || lastErr?.message || ""));
}

// returns { score10, action, problems, note, model } or throws
export async function aiReview({ token, photo, video, mode, label, metrics, lessons, signal }) {
  if (!token) throw Object.assign(new Error("no token"), { noToken: true });
  const [ref, frames] = await Promise.all([createImageBitmap(photo).then(b => toDataUrl(b)), grabFrames(video, 4)]);
  const content = [{ type: "text", text: PROMPT(mode, label, metrics, lessons) },
    ...[ref, ...frames].map(url => ({ type: "image_url", image_url: { url } }))];
  const { out, model } = await callVLM(token, content, signal);
  return {
    model,
    score10: clamp(+out.score || 0, 0, 10),
    action: ACTIONS.includes(out.action) ? out.action : "accept",
    problems: Array.isArray(out.problems) ? out.problems.slice(0, 3).map(String) : [],
    note: String(out.note || ""),
    parts: { identity: +out.identity, artifacts: +out.artifacts, mouth: +out.mouth },
  };
}

// «👨‍🏫 الأستاذ»: looks at the photo and writes the instructions the video models get
// (the motion prompt, the number of steps, the expression strength). After a weak video it
// rewrites them from the reviewer's critique. Instructions that won rewards before are its examples.
const TEACH = ({ examples, critique, current, lessons }) => `You are the TEACHER of free talking-head video models. The image is the person who will speak.
Write the instructions for the models:
- "prompt": 1-2 English sentences for OmniAvatar describing THIS person speaking naturally (head, eyes, small natural gestures, expression that fits the photo). No names.
- "steps": integer 4-10 (more = cleaner but slower; use 4 unless quality problems).
- "cfg": number 1.0-2.0 for MoDA (higher = stronger expressions; 1.2 is neutral).
- "note": one short sentence in Tunisian Arabic, Arabic script, saying your plan.
${examples?.length ? "Instructions that earned the highest rewards before (learn from them):\n" + examples.map(e => `- (${e.avg.toFixed(2)}) ${e.text}`).join("\n") : ""}
${current ? `Previous instructions: ${JSON.stringify(current)}` : ""}
${critique ? `The reviewer said the last video had these problems: ${critique}. Change the instructions to fix them.` : ""}
${lessons || ""}
Answer ONLY with JSON: {"prompt":"...","steps":4,"cfg":1.2,"note":"..."}`;

export async function aiTeach({ token, photo, examples, critique, current, lessons, signal }) {
  const ref = await createImageBitmap(photo).then(b => toDataUrl(b));
  const { out, model } = await callVLM(token, [{ type: "text", text: TEACH({ examples, critique, current, lessons }) }, { type: "image_url", image_url: { url: ref } }], signal, 300);
  const prompt = String(out.prompt || "").replace(/\s+/g, " ").trim().slice(0, 400);
  if (prompt.length < 15) throw new Error("الأستاذ ما كتبش تعليمات مفهومة");
  return { model, prompt, steps: Math.round(clamp(+out.steps || 4, 4, 10)), cfg: +clamp(+out.cfg || 1.2, 1, 2).toFixed(2), note: String(out.note || "") };
}

// the same decision from the phone's own measurements, when the AI can't be asked
export function ruleReview(c) {
  const p = c.parts || {};
  if ((p.face ?? 1) < 0.6 || (p.ident ?? 1) < 0.5) return { action: "other_model", note: "الوجه ما يبانش مليح ولا تبدّل، نجرّبو موديل آخر" };
  if ((p.sync ?? 1) < 0.55 || (p.motion ?? 1) < 0.3) return { action: "fix_lips", note: "الفم ما يمشيش مع الصوت، نصلّحو الفم" };
  if ((p.sharp ?? 1) < 0.5 || (p.stable ?? 1) < 0.5) return { action: "more_steps", note: "فيها غبشة ولا رعشة، نعاودو بخطوات أكثر" };
  return { action: "accept", note: "النتيجة مقبولة" };
}
