// «العون الذكي»: an AI reviewer that looks at frames of each result next to the original photo,
// says in Tunisian Arabic what is wrong, and picks the next fix. Its brain is Google Gemini
// (free key from AI Studio) or a vision model on Hugging Face's Inference Providers (needs credit).
// Without any key, or if every brain refuses, rules based on the phone's own measurements take its place.

import * as keys from "./keys.js";

const ROUTER = "https://router.huggingface.co/v1/chat/completions";
// tried in order; Hugging Face changes which models are served, so more than one
export const VLM_MODELS = ["deepseek-ai/DeepSeek-V4-Flash-Vision-Exp", "meta-models/Muse-Glimmer-30B", "Qwen/Qwen2.5-VL-7B-Instruct",
  "zai-org/GLM-4.5V", "Qwen/Qwen2.5-VL-3B-Instruct", "google/gemma-3-27b-it"];
const GEMINI = "https://generativelanguage.googleapis.com/v1beta/models/";
// Google renames its models now and then; the "-latest" names follow the newest ones
export const GEMINI_MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3-flash-preview", "gemini-2.5-flash"];

// names Google said don't exist for this key: skipped for a week so nobody waits on them again
const deadGemini = () => { try { const d = JSON.parse(localStorage.getItem("gemini_dead") || "{}"); return Object.keys(d).filter(k => Date.now() - d[k] < 7 * 864e5); } catch { return []; } };
const markDeadGemini = m => { try { const d = JSON.parse(localStorage.getItem("gemini_dead") || "{}"); d[m] = Date.now(); localStorage.setItem("gemini_dead", JSON.stringify(d)); } catch {} };
// a brain that hangs is dropped after a while, so the next one gets its turn
function timeoutSignal(signal, ms) {
  const c = new AbortController(); const t = setTimeout(() => c.abort(new DOMException("timeout", "TimeoutError")), ms);
  signal?.addEventListener("abort", () => c.abort(signal.reason), { once: true });
  c.signal.addEventListener("abort", () => clearTimeout(t), { once: true });
  return c.signal;
}

// if none of the known names answers, ask Google which Flash models this key can use
async function listGemini(key, signal) {
  try {
    const r = await fetch(GEMINI.replace(/\/$/, "") + "?pageSize=200", { headers: { "x-goog-api-key": key }, signal });
    if (!r.ok) return [];
    const j = await r.json();
    return (j.models || []).filter(m => /flash/i.test(m.name) && !/image|tts|audio|live|embed/i.test(m.name) && (m.supportedGenerationMethods || []).includes("generateContent"))
      .map(m => m.name.replace(/^models\//, ""));
  } catch { return []; }
}
export const geminiKey = () => keys.get("gemini_key");
export const hasBrain = token => !!(geminiKey() || token);
export const BRAINS = { auto: "تلقائي (الأحسن اللي يخدم)", gemini: "Google Gemini (بلاش)", "deepseek-ai/DeepSeek-V4-Flash-Vision-Exp": "DeepSeek V4 Flash Vision",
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
async function callHF(token, content, signal, maxTokens, errs) {
  let lastErr;
  // the brain the person chose goes first, then the one that answered last time, then the rest
  const chosen = localStorage.getItem("vlm_choice"), last = localStorage.getItem("vlm_model");
  const first = [chosen && !["auto", "gemini"].includes(chosen) ? chosen : null, last].filter(Boolean);
  const models = [...new Set([...first, ...VLM_MODELS])];
  for (const model of models) {
    try {
      const r = await fetch(ROUTER, {
        method: "POST", signal,
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ model, messages: [{ role: "user", content }], max_tokens: maxTokens, temperature: 0.2 }),
      });
      if (r.status === 401 || r.status === 403) throw Object.assign(new Error("المفتاح ما يخدمش مع العون (" + r.status + ")، شوف إلّي علّمت Make calls to Inference Providers"), { fatal: true });
      if (r.status === 402) throw Object.assign(new Error("Hugging Face ما عندوش رصيد للعون (الحسابات البلاش ما عادش عندها)"), { fatal: true, credits: true });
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
  throw lastErr || new Error("Hugging Face ما جاوبش");
}

// the same call on Google Gemini with the user's free AI Studio key
async function callGemini(key, content, signal, maxTokens, errs) {
  const parts = content.map(c => {
    if (c.type === "text") return { text: c.text };
    const m = /^data:([^;]+);base64,(.*)$/.exec(c.image_url.url);
    return { inline_data: { mime_type: m[1], data: m[2] } };
  });
  const last = localStorage.getItem("gemini_model");
  const models = [...new Set([last, ...GEMINI_MODELS].filter(Boolean))];
  if (models.every(m => deadGemini().includes(m))) localStorage.removeItem("gemini_dead");
  let lastErr, listed = false;
  for (let i = 0; i < models.length; i++) {
    const model = models[i];
    try {
      if (deadGemini().includes(model)) continue;
      // no long "thinking": the answer is a short JSON, so thinking only makes it slow
      const think = /^gemini-2\.5/.test(model) ? { thinkingBudget: model.includes("lite") ? 0 : 0 } : { thinkingLevel: "minimal" };
      const send = withThink => fetch(GEMINI + model + ":generateContent", {
        method: "POST", signal: timeoutSignal(signal, 30000),
        headers: { "x-goog-api-key": key, "Content-Type": "application/json" },
        body: JSON.stringify({ contents: [{ role: "user", parts }],
          generationConfig: { temperature: 0.2, maxOutputTokens: Math.max(maxTokens, 800), responseMimeType: "application/json", ...(withThink ? { thinkingConfig: think } : {}) } }),
      });
      let r = await send(true);
      if (r.status === 400) { const t = await r.clone().text(); if (/thinking/i.test(t)) r = await send(false); }
      if (!r.ok) {
        const t = (await r.text()).slice(0, 160);
        if (r.status === 404) markDeadGemini(model);
        errs.push(`gemini/${model} ${r.status} ${t}`);
        if (r.status === 400 && /API_KEY_INVALID|API key not valid/i.test(t) || r.status === 401 || r.status === 403)
          throw Object.assign(new Error("مفتاح Gemini ما يخدمش (" + r.status + ")، ثبّت فيه في ⚙️"), { fatal: true });
        lastErr = new Error("gemini " + r.status);
        // 404 = model renamed, 429 = free limit for this model: try the next; once, add the names Google lists
        if (r.status === 404 && !listed) { listed = true; for (const m of await listGemini(key, signal)) if (!models.includes(m)) models.push(m); }
        continue;
      }
      const j = await r.json();
      const text = (j.candidates?.[0]?.content?.parts || []).map(p => p.text || "").join("");
      const out = parseJson(text);
      if (!out) { errs.push(`gemini/${model}: bad JSON ${j.candidates?.[0]?.finishReason || ""}`); lastErr = new Error("جواب موش مفهوم"); continue; }
      localStorage.setItem("gemini_model", model);
      return { out, model: "gemini/" + model };
    } catch (e) {
      if (signal?.aborted || e?.fatal) throw e;
      errs.push(`gemini/${model}: ${e?.name === "TimeoutError" || e?.name === "AbortError" ? "ما جاوبش في 30 ث" : e?.message || e}`); lastErr = e;
    }
  }
  throw lastErr || new Error("Gemini ما جاوبش");
}

// asks the brains in the order the person chose (auto: the free Gemini first), falls back to the other
async function callVLM(token, content, signal, maxTokens = 400) {
  const gkey = geminiKey();
  if (!gkey && !token) throw Object.assign(new Error("no key"), { noToken: true });
  const chosen = localStorage.getItem("vlm_choice") || "auto";
  const brains = [];
  if (gkey) brains.push("gemini");
  if (token) chosen !== "auto" && chosen !== "gemini" ? brains.unshift("hf") : brains.push("hf");
  const errs = []; const fatal = [];
  for (const b of brains) {
    try { return b === "gemini" ? await callGemini(gkey, content, signal, maxTokens, errs) : await callHF(token, content, signal, maxTokens, errs); }
    catch (e) {
      if (signal?.aborted) throw e;
      if (e?.fatal) { fatal.push(e); errs.push(e.message); }
    }
  }
  // every brain failed: say why for each one, so it can be fixed. Only stop asking for this job when no brain can work.
  const err = new Error("العون ما جاوبش | " + errs.join(" | "));
  if (fatal.length === brains.length) { err.fatal = true; err.message = fatal.map(f => f.message).join(" · "); err.detail = errs.join(" | "); }
  throw err;
}

// returns { score10, action, problems, note, model } or throws
export async function aiReview({ token, photo, video, mode, label, metrics, lessons, signal }) {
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
