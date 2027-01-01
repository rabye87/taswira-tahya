// 🖥️ the person's own server (the same free Hugging Face Space as the bot): it makes the talking video on its CPU
// when the free GPU is used up. Slower (minutes), but no daily limit, and the phone does nothing heavy meanwhile.
// Every request carries Telegram's signed Mini App data: the server only works for the person who opened the app.
// 3.2: the app's own server is built in, so nobody has to set anything up
import * as keys from "./keys.js";

export const DEFAULT_BOT = "https://rabye-taswira-bot.hf.space";
// 6.12 a server is a Hugging Face Space and nothing else: who the person is goes with every request to it (localhost only when the page itself is there: tests)
const okUrl = u => /^https:\/\/[a-z0-9][a-z0-9-]*\.hf\.space$/.test(u) || (location.hostname === "localhost" && /^http:\/\/localhost(:\d+)?$/.test(u));
const base = () => { const u = (localStorage.getItem("bot_url") || "").trim().replace(/\/+$/, ""); return okUrl(u) ? u : DEFAULT_BOT; };
const tgData = () => window.Telegram?.WebApp?.platform && window.Telegram.WebApp.platform !== "unknown" ? window.Telegram.WebApp.initData || "" : "";
// inside Telegram: Telegram's signed data. Anywhere else: the server's guest pass for this phone (no account, no name)
const initData = () => tgData() || (keys.get("owner_key") ? "owner:" + keys.get("owner_key") : "")
  || (keys.get("guest") ? "guest:" + keys.get("guest") : "")
  || (location.hostname === "localhost" ? localStorage.getItem("dev_init_data") || "" : ""); // tests only
let asking = null;                                // several calls at the start wait for the same pass
export async function ensureId() {
  if (initData()) return true;
  return asking ??= (async () => {
    for (let i = 0; i < 3; i++) {                 // a busy or waking server gets a second and a third try
      if (i) await new Promise(r => setTimeout(r, 1500 * i));
      try {
        const r = await fetch(base() + "/guest", { method: "POST", signal: AbortSignal.timeout(60000) }); if (r.status === 429 || r.status === 403) return false;
        const { token } = r.ok ? await r.json() : {}; if (token) { await keys.set("guest", token); return true; }
      } catch (e) { if (e.name === "TimeoutError") return false; }
    }
    return false;
  })().finally(() => { asking = null; });
}
// a small request that can be sent twice: once more when the connection drops, and with a new pass when the old one is refused
async function ask(path, fields, ms, signal) {
  if (!(await ensureId())) throw new Error(navigator.onLine ? "السرفار ما جاوبش" : "ما ثماش كونكسيون");
  const send = () => { const fd = new FormData(); fd.append("init_data", initData()); for (const [k, v] of Object.entries(fields)) v != null && v !== undefined && (v instanceof Blob ? fd.append(k, v, k + ".wav") : fd.append(k, v)); return fetch(base() + path, { method: "POST", body: fd, signal: signal || AbortSignal.timeout(ms) }); };
  const go = async () => { try { return await send(); } catch (e) { if (e.name === "TimeoutError") throw new Error("السرفار طوّل برشا، عاود بعد شوية"); if (e.name === "AbortError") throw e; await sleep(2000, signal); try { return await send(); } catch (x) { throw x.name === "AbortError" ? x : new Error(x.name === "TimeoutError" ? "السرفار طوّل برشا، عاود بعد شوية" : "ما ثماش كونكسيون"); } } };
  const pass = keys.get("guest"); let r = await go(); if (r.status === 401 && !tgData() && !keys.get("owner_key") && pass) { keys.drop("guest", pass); if (await ensureId()) r = await go(); } return r;
}
export const hasId = () => !!initData();
// 6.12 the word of the owner's link, once, for a session of this phone. A server that is waking up gets some time; false: the word was used or is too old
export async function ownerOpen(code) {
  for (let i = 0; ; i++) {
    let r = null; try { const fd = new FormData(); fd.append("code", code); r = await fetch(base() + "/owner/session", { method: "POST", body: fd, signal: AbortSignal.timeout(60000) }); } catch (e) { if (i > 3) throw e; }
    if (r?.ok) { const { token } = await r.json(); if (!/^\d+\.[\w-]{20,100}$/.test(token || "")) return false; await keys.set("owner_key", token); return true; }
    if (r && r.status < 500) return false; if (i > 3) throw new Error("HTTP " + (r?.status || 0)); await new Promise(r => setTimeout(r, 4000 * (i + 1)));
  }
}
// who am I to the server (the owner sees the team; everyone sees how many are left today)
export async function me() {
  try {
    const r = await fetch(base() + "/me", { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(30000) });
    if (r.status === 401 && keys.get("owner_key") && !tgData()) { keys.drop("owner_key"); return null; }
    if (r.status === 401 && keys.get("guest")) { keys.drop("guest"); return null; }
    if (!r.ok) return null;
    const j = await r.json(); localStorage.setItem("me", JSON.stringify(j)); return j;
  } catch { return null; }
}
const consent = () => localStorage.getItem("consent") === "1" ? "1" : "0";
export const configured = () => okUrl(base()) && !!initData(); // whether its engine is there: check()

const sleep = (ms, signal) => new Promise((res, rej) => {
  const t = setTimeout(res, ms);
  signal?.addEventListener("abort", () => { clearTimeout(t); rej(Object.assign(new Error("cancelled"), { cancelled: true })); }, { once: true });
});

// is the engine there? (a sleeping Space can take a minute to wake up)
export async function check(timeoutMs = 60000, strict = false) {      // strict: only a real answer counts
  if (!okUrl(base())) return false;
  try {
    const r = await fetch(base() + "/", { cache: "no-store", signal: AbortSignal.timeout(timeoutMs) });
    const j = await r.json();
    localStorage.setItem("server_engine", j.engine ? "1" : "0"); localStorage.setItem("server_ed", j.edition || "0");
    localStorage.setItem("server_lipsync", j.lipsync ? "1" : "0"); // «👄 يحكي فيديو» on the server
    localStorage.setItem("server_enh", j.enhance ? "1" : "0");       // ✨ «حسّن» on the server
    localStorage.setItem("server_cap", j.captions ? "1" : "0");      // ✍️ «كتابة وموشن» on the server
    localStorage.setItem("server_mate", j.mate ? "1" : "0"); localStorage.setItem("server_voice", j.voice ? "1" : "0");       // 🎙️ «صوتي» on the server
    if (typeof j.telegram === "boolean") localStorage.setItem("server_tg", j.telegram ? "1" : "0"); // can it reach Telegram
    return strict || !!j.engine;
  } catch { return !strict && localStorage.getItem("server_engine") === "1"; }
}

const LATE = "السرفار يلزمو آخر نسخة", old = r => { if ((r.status === 404 || r.status === 405) && (localStorage.getItem("server_ed") == null || late())) setTimeout(() => dispatchEvent(new Event("server-old"))); };
// 5.8 the edition that this app needs; an older server still does all the rest
const NEED = "10.8.1", num = v => String(v || 0).split(".").reduce((s, x, i) => s + (+x || 0) / 1000 ** i, 0);
export const late = (than = NEED) => localStorage.getItem("server_ed") != null && num(localStorage.getItem("server_ed")) < num(than);
export const chat = () => { const u = "https://t.me/humanorbit360_bot?text=" + encodeURIComponent("/update"), w = window.Telegram?.WebApp; if (tgData() && w?.openTelegramLink) w.openTelegramLink(u); else window.open(u, "_blank") || (location.href = u); };
// the owner's tap: "asked" (it restarts), "busy", "off" (no answer), "chat" (a server that can't be asked yet: its message is ready in the bot)
export async function renew() { let r; try { const fd = new FormData(); fd.append("init_data", initData()); r = await fetch(base() + "/owner/update", { method: "POST", body: fd, signal: AbortSignal.timeout(40000) }); } catch { return "off"; } if (r.ok) return "asked"; if (r.status === 409) return "busy"; chat(); return "chat"; }

// 5.8 the video this person has just sent to the bot (v: which one), to be copied here; null when it is no longer there (or the server is older).
// Telegram's own script says who the person is: on a page opened from the bot it is waited for
export async function sent(v = "") { for (const t0 = Date.now(); /tgWebApp/.test(location.hash) && !tgData() && Date.now() - t0 < 8000;) await sleep(120); const r = await ask("/copy/video", { v }, 120000); if (!r.ok) { old(r); return null; } const b = await r.blob(); return b.size > 2000 ? new File([b], "الفيديو من Rabyebot.mp4", { type: b.type || "video/mp4" }) : null; }

const WHY = { 401: "سكّر التطبيق وعاود حلّو، ومبعد عاود جرّب", 403: "السرفار ما قبلش الخدمة هذي", 413: "الملف كبير برشا",
  415: "التصويرة لازمها jpg ولا png، والفيديو mp4 ولا mov", 428: "لازم توافق قبل: الوجه متاعك ولا عندك الإذن",
  429: "عندك خدمة تخدم توّا ولا كمّلت خدمات اليوم. استنّى شوية ولا عاود غدوة", 503: "السرفار مازال يفيق، عاود بعد دقيقة" };
// Gemini's free share comes back at midnight in California: told in the person's own hour
const again = () => { try { const [h, m] = new Intl.DateTimeFormat("en-GB", { timeZone: "America/Los_Angeles", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(new Date()).split(":").map(Number), t = new Date(Date.now() + ((24 - h) * 60 - m) * 6e4 + 6e5); return ` ${t.getDate() === new Date().getDate() ? "اليوم" : "غدوة"} بعد ${t.getHours() < 13 ? t.getHours() || 12 : t.getHours() - 12}${t.getHours() < 12 ? " متاع الصباح" : ""}`; } catch { return " غدوة"; } };
// what went wrong, in the person's words. say: { 502: "…" } for this service
async function wrong(r, say = {}) {
  old(r); const d = String((await r.json().catch(() => ({}))).detail || ""), day = r.status >= 500 && /for today/.test(d);
  if (r.status === 429 && /many people/.test(d)) return Object.assign(new Error("برشا ناس يسألو توّا، عاود بعد دقيقة"), { status: 429 });
  return Object.assign(new Error(day ? `حصّة Gemini البلاش كمّلت اليوم، ترجع${again()}` : r.status >= 500 && /is busy|HTTP 429/.test(d) ? "Gemini عندو برشا خدمة توّا، عاود بعد دقيقة" : say[r.status] || (r.status === 404 ? LATE : WHY[r.status]) || "HTTP " + r.status), { status: r.status, day });
}

const voiceName = v => "voice." + ((v.type || "").includes("wav") ? "wav" : (v.type || "").includes("mpeg") ? "mp3"
  : (v.type || "").includes("mp4") || (v.type || "").includes("m4a") ? "m4a" : (v.type || "").includes("ogg") ? "ogg" : "webm");
const H = () => ({ "X-Init-Data": initData() });

// 🪶 light: hand the whole video to the server and return at once. With tg, Rabyebot sends it when it's done,
// so the app can be closed meanwhile. The phone does nothing heavy.
export async function start(photo, voice, { seed = 1, head, tg = false, caption = "", myvoice = false, signal } = {}) {
  const fd = new FormData();
  if (myvoice) fd.append("myvoice", "1");
  fd.append("init_data", initData()); fd.append("seed", String(seed));
  if (head != null) fd.append("head", String(head)); // left out: the server's agent starts from the motion it learned
  fd.append("tg", tg ? "1" : "0"); fd.append("caption", caption); fd.append("consent", consent());
  fd.append("photo", photo, "photo." + ((photo.type || "").split("/")[1] || "jpg"));
  fd.append("voice", voice, voiceName(voice));
  const r = await fetch(base() + "/render", { method: "POST", body: fd, signal });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw Object.assign(new Error(WHY[r.status] || d.detail || "HTTP " + r.status), { status: r.status, off: r.status === 503 || r.status === 403 }); }
  return (await r.json()).id;
}
// 👄 a video + a voice: the server redraws the mouth so it speaks the voice (no GPU, no daily limit)
export async function startSync(video, voice, { tg = false, caption = "", myvoice = false, signal } = {}) {
  const fd = new FormData();
  if (myvoice) fd.append("myvoice", "1");
  fd.append("init_data", initData()); fd.append("tg", tg ? "1" : "0"); fd.append("caption", caption); fd.append("consent", consent());
  fd.append("video", video, "video." + (/webm/.test(video.type || "") ? "webm" : /quicktime/.test(video.type || "") ? "mov" : "mp4"));
  fd.append("voice", voice, voiceName(voice));
  const r = await fetch(base() + "/lipsync", { method: "POST", body: fd, signal });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw Object.assign(new Error(r.status === 413 ? "الفيديو فوق 40 MB ولا الصوت فوق 15 MB" : WHY[r.status] || d.detail || "HTTP " + r.status), { status: r.status }); }
  return (await r.json()).id;
}
// 👐 4.1: a photo + a voice: the photo itself moves (hands, body, lips). Nobody is made up again, so the face stays his
export async function startHands(photo, voice, { tg = false, caption = "", signal } = {}) {
  const fd = new FormData();
  fd.append("init_data", initData()); fd.append("tg", tg ? "1" : "0"); fd.append("caption", caption); fd.append("consent", consent());
  fd.append("photo", photo, "photo." + ((photo.type || "").split("/")[1] || "jpg")); fd.append("voice", voice, voiceName(voice));
  const r = await fetch(base() + "/hands", { method: "POST", body: fd, signal });
  old(r); if (!r.ok) { const d = await r.json().catch(() => ({})); throw Object.assign(new Error(r.status === 404 ? LATE : WHY[r.status] || d.detail || "HTTP " + r.status), { status: r.status }); }
  return (await r.json()).id;
}
// 🎬 4.2: the photo makes a movement (move), or the movements of a body in a video. By code, no GPU
export async function startMove(photo, { move = "", video = null, secs = 5, tg = false, caption = "", signal } = {}) {
  const fd = new FormData();
  fd.append("init_data", initData()); fd.append("tg", tg ? "1" : "0"); fd.append("caption", caption); fd.append("consent", consent()); fd.append("move", move); fd.append("secs", String(secs));
  fd.append("photo", photo, "photo." + ((photo.type || "").split("/")[1] || "jpg")); if (video) fd.append("video", video, "video.mp4");
  const r = await fetch(base() + "/move", { method: "POST", body: fd, signal });
  old(r); if (!r.ok) { const d = await r.json().catch(() => ({})); throw Object.assign(new Error(r.status === 404 ? LATE : WHY[r.status] || d.detail || "HTTP " + r.status), { status: r.status }); }
  return (await r.json()).id;
}
// 🎬 4.1 the studio's agents: the timeline (JSON), small pictures and the sound -> the edits to make
export async function plan(ask, project, pics, times, sound, { signal, who = "" } = {}) {   // who: «ears» or «eyes», half the work each
  const fd = new FormData(); if (who) fd.append("who", who);
  fd.append("init_data", initData()); fd.append("ask", ask); fd.append("project", JSON.stringify(project)); fd.append("times", JSON.stringify(times));
  pics.forEach((p, i) => fd.append("pics", p, i + ".jpg")); if (sound) fd.append("sound", sound, "sound.wav");
  const r = await fetch(base() + "/studio/plan", { method: "POST", body: fd, signal });
  if (!r.ok) throw await wrong(r, { 429: "كمّلت طلبات المساعد متاع اليوم", 502: "Gemini ما جاوبش توّا، عاود بعد شوية", 503: "المساعد يلزمو Gemini في سرفارك" });
  return r.json();
}
// 🔬 5.6 a video taken apart and made again (server/remake.py): step = read | again | words
export async function remake(step, job, pics = [], sound = null, { signal } = {}) {
  const fd = new FormData(); fd.append("init_data", initData()); fd.append("step", step); fd.append("job", JSON.stringify(job)); pics.forEach((p, i) => fd.append("pics", p, i + ".jpg")); if (sound) fd.append("sound", sound, "sound.wav");
  const r = await fetch(base() + "/studio/remake", { method: "POST", body: fd, signal: signal && AbortSignal.any ? AbortSignal.any([signal, AbortSignal.timeout(175000)]) : signal });
  if (!r.ok) throw await wrong(r, { 422: LATE, 429: "كمّلت التقليد متاع اليوم، عاود غدوة", 502: "Gemini ما جاوبش توّا، عاود بعد شوية" }); return r.json();
}
// 🌊 8.0 a photo -> how near things are in it, what moves by itself, what is behind (server/alive.py), for js/alive.js
export async function alive(photo, signal) {
  const r = await ask("/studio/alive", { photo }, 120000, signal); if (!r.ok) throw await wrong(r, { 429: "حرّكت برشا تصاور اليوم، عاود غدوة", 502: "ما نجّمتش نقرا التصويرة", 503: "السرفار مازال يتحضّر للتصاور، عاود بعد دقيقتين" }); return r.json();
}
// 🧪 8.0 effects, passages and colours that the AI writes (server/forge.py) -> [{ n, say, gl }]; bad: { code, why } = write that one again. js/forge.js reads and tries them before anything is shown
export async function invent(text, kind, like = [], bad = null) { const r = await ask("/studio/invent", { text, kind, like: JSON.stringify(like), code: bad?.code || "", why: bad?.why || "" }, 150000); if (!r.ok) throw await wrong(r, { 429: "اخترعنا برشا اليوم، نكمّلو غدوة", 502: "الـAI ما جاوبش توّا" }); return ((await r.json()).items || []).filter(x => typeof x?.gl === "string").slice(0, 4); }
export async function grown() { const r = await fetch(base() + "/grown", { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(30000) }); return r.ok ? (await r.json()).items : []; }      // 🌱 8.1 what the server invented by itself
export async function wish(text, near = "") { const r = await ask("/wish", { text, near }, 20000); return r.ok ? r.json() : null; }
// ✍️ 4.6 what is said in a sound, each word with its time -> { lang, how, lines: [{ s, e, w: [[s, e, word]] }] }
export async function words(sound, to = "", { signal } = {}) {
  const r = await ask("/studio/words", { to, sound }, 170000, signal);
  if (!r.ok) throw await wrong(r, { 429: "كمّلت الكتابات متاع اليوم، عاود غدوة", 502: "ما نجّمش يسمع توّا، عاود بعد شوية" });
  return r.json();
}
// ✂️ 9.5 the sentences of a video, numbered, read by the AI: which stay and in what order -> { keep: [numbers], say, clips: [{ title, keep }] }
export async function cutter(text, lines, dur, clips = 0) { const r = await ask("/studio/cut", { text: text.slice(0, 400), lines: JSON.stringify(lines).slice(0, 30000), dur, clips }, 60000); if (!r.ok) throw await wrong(r, {}); const q = await r.json(), n = lines.length, ok = a => Array.isArray(a) ? a.filter((x, i) => Number.isInteger(x) && x >= 0 && x < n && a.indexOf(x) === i) : []; return { keep: ok(q.keep), say: String(q.say || "").slice(0, 200), clips: (Array.isArray(q.clips) ? q.clips : []).map(c => ({ title: String(c?.title || "").slice(0, 60), keep: ok(c?.keep) })).filter(c => c.keep.length).slice(0, 6) }; }
// 🗣️ 4.9 a written line read aloud by the server -> a wav
export async function say(text, speed = 1, voice = "") {        // 9.4 voice: one of the ten (js/voices.js); an older server reads with its own
  const r = await ask("/studio/say", { text, speed, ...(voice && { voice }) }, 170000);
  if (!r.ok) throw await wrong(r, { 400: "ما ثمّا حتى كلمة تتقرا", 429: "كمّلت القراية متاع اليوم، عاود غدوة", 502: "الصوت مازال يتحضّر، عاود بعد دقيقة" }); return r.blob();
}
// 👀 6.4 one file is watched once by the server -> { about, mood, shots, said, best, weak }, in seconds of the file
export async function see(pics, times, dur, sound, signal) {
  const fd = new FormData(); fd.append("init_data", initData()); fd.append("dur", String(dur)); fd.append("times", JSON.stringify(times)); pics.forEach((p, i) => fd.append("pics", p, i + ".jpg")); if (sound) fd.append("sound", sound, "sound.wav"); const out = AbortSignal.timeout(45000);
  const r = await fetch(base() + "/studio/see", { method: "POST", body: fd, signal: signal && AbortSignal.any ? AbortSignal.any([signal, out]) : out }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.json();
}
// 💬 4.3 the popup agent: one line or a few spoken words -> { say, heard, do / ops, by, sec }
export async function agent(place, text, state, hist, voice, signal) {
  const r = await ask("/agent", { place, text, state: JSON.stringify(state), hist: JSON.stringify(hist), voice: voice || null }, 48000, signal && AbortSignal.any ? AbortSignal.any([signal, AbortSignal.timeout(48000)]) : undefined);
  if (!r.ok) throw await wrong(r, { 429: "كمّلت كلامك مع المساعد اليوم", 502: "المساعد ما جاوبش توّا", 503: "المساعد يلزمو Gemini في سرفارك" });
  return r.json();
}
// 🧑‍🚀 6.9 the owner's own agent (js/mate.js): one thing said -> its number, how it goes, the page it is on, stop, its name and memory
const mateGet = async (p, ms = 12000) => { const r = await fetch(base() + "/mate" + p, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(ms) }); if (!r.ok) throw Object.assign(new Error(WHY[r.status] || "HTTP " + r.status), { status: r.status }); return r; };
export async function mateAsk(text, state, hist, voice) {
  const r = await ask("/mate", { text, state: JSON.stringify(state), hist: JSON.stringify(hist), voice: voice || null }, 48000);
  if (!r.ok) throw await wrong(r, { 409: "مازلت نخدم في الطلب اللي قبل", 429: "حكينا برشا اليوم، نكمّلو غدوة", 503: "يلزمني Gemini في سرفارك" }); return r.json();
}
export const mateLook = async id => (await mateGet("/" + id)).json(), mateShot = async id => (await mateGet(`/${id}/shot`, 20000)).blob(), mateMe = async () => (await mateGet("")).json(), mateStop = id => ask(`/mate/${id}/stop`, {}, 12000);
export async function mateSet(what, text) { const r = await ask("/mate/set", { what, text }, 20000); if (!r.ok) throw await wrong(r, {}); return r.json(); }
// 🎨 5.4 a new picture painted from words on the server's CPU: on({ p, stage, ahead, secs }) while it works -> a jpg
export async function draw(text, ratio, on = () => {}, signal) {
  const bad = (st, m) => Object.assign(new Error({ 404: LATE, 429: "كمّلت الرسم متاع اليوم، عاود غدوة", 502: "الرسّام ما فهمش توّا، عاود بعد شوية", 503: "الرسّام عندو خدمة برشا ولا مازال يفيق، عاود بعد دقيقة" }[st] || m || WHY[st] || "HTTP " + st), { status: st });
  const r = await ask("/draw", { text, ratio }, 45000, signal); old(r); if (!r.ok) throw bad(r.status); const j = await r.json(); if (j.no) throw Object.assign(new Error(j.no), { no: true }); let lost = 0;
  for (;;) {
    await sleep(1500, signal); let s = null; try { const q = await fetch(`${base()}/draw/${j.id}`, { headers: H(), cache: "no-store", signal: AbortSignal.timeout(15000) }); if (q.status === 404) throw bad(500, "السرفار عاود بدا في وسط الرسم. عاود اطلبها."); if (q.ok) s = await q.json(); } catch (e) { if (e.status || ++lost > 10) throw e.status ? e : new Error("تقطعت الكونكسيون مع السرفار"); }
    if (!s) continue; lost = 0; on(s); if (s.state === "error") throw new Error(s.why || "الرسّام وقف"); if (s.state === "done") break;
  }
  const g = await fetch(`${base()}/draw/${j.id}/jpg`, { headers: H(), signal: AbortSignal.timeout(60000) }); if (!g.ok) throw bad(g.status); return g.blob();
}
// 🎬 9.7 all the pictures of a film at once (js/shots.js): its moments read and said for a painter; what is left to paint here; how far it is; one picture; let go
export async function filmPaint(plan, which) { const r = await ask(`/draw/set/${plan}/paint`, { which: JSON.stringify(which) }, 30000); if (!r.ok) throw await wrong(r, { 404: "الفيلم هذا ما عادش عند السرفار", 429: "كمّلت الرسم متاع اليوم، عاود غدوة", 503: "الرسّام عندو خدمة برشا، عاود بعد دقيقة" }); return r.json(); }
export async function filmStart(items, ratio, hero, signal) { const r = await ask("/draw/set", { items: JSON.stringify(items), ratio, hero }, 90000, signal); old(r); if (!r.ok) throw await wrong(r, { 404: LATE, 429: "كمّلت الأفلام متاع اليوم، عاود غدوة", 502: "الرسّام ما فهمش توّا، عاود بعد شوية", 503: "الرسّام عندو خدمة برشا ولا مازال يفيق، عاود بعد دقيقة" }); const j = await r.json(); if (j.no) throw Object.assign(new Error(j.no), { no: true }); return j; }
export async function filmLook(sid) { const r = await fetch(`${base()}/draw/set/${sid}`, { headers: H(), cache: "no-store", signal: AbortSignal.timeout(15000) }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.json(); }
export async function filmPic(id) { const r = await fetch(`${base()}/draw/${id}/jpg`, { headers: H(), signal: AbortSignal.timeout(60000) }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.blob(); }
export async function filmStop(sid) { await ask(`/draw/set/${sid}/stop`, {}, 15000).catch(() => {}); }
// 🎓 4.4 an order that was done wrong and what it really meant: the server's agents remember it too
// 🏋️ 6.5 the training ground: what it knows (since: the stamp of the drawings that are here), and its owner's taps
export async function gym(since = -1) { if (!(await ensureId())) throw new Error("السرفار ما جاوبش"); const r = await fetch(`${base()}/gym?since=${since}`, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(30000) }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.json(); }
// 🎨 7.0 the painter (js/painter.js): what it has and is doing, a tap, and the bytes of its pictures and films
export async function painter() { if (!(await ensureId())) throw new Error("السرفار ما جاوبش"); const r = await fetch(`${base()}/painter`, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(30000) }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.json(); }
export async function painterDo(act, id = "", text = "", place = "", look = "") { const r = await ask("/painter", { act, id, text, ...(place && { place }), ...(look && { look }) }, act === "ideas" || act === "look" ? 200000 : 60000); if (!r.ok) throw await wrong(r, { 403: "هذي للمالك برك", 404: "الرسمة هذي ما عادش موجودة", 429: "رسمنا برشا اليوم، نكمّلو غدوة", 503: "الرسّام موقّف في السرفار" }); return r.json(); }
export async function painterFile(id, what) { const r = await fetch(`${base()}/painter/${encodeURIComponent(id)}/${what}`, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(120000) }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.blob(); }
// ✨ 10.1 what stands behind the subject of a photo (server/fazat.py): photo and mask go, the photo without its subject comes; nothing is kept
export async function behind(photo, mask) { const fd = new FormData(); fd.append("photo", photo, "p.jpg"); fd.append("mask", mask, "m.png"); fd.append("init_data", initData()); const r = await fetch(base() + "/studio/behind", { method: "POST", body: fd, signal: AbortSignal.timeout(60000) }); if (!r.ok) throw new Error("behind"); return r.blob(); }
// 🧑‍🎨 10.2 the workshop (server/atelier.py): a picture, its repair, a change in it, something out of it, music, a picture that moves. on({ p, stage, ahead }) while it works -> { blob, did, left, by, sung, lyrics }
export async function make(kind, { text = "", photo = null, mask = null, ratio = "9:16", secs = 0, voice = false } = {}, on = () => {}, signal) {
  const say = { 404: LATE, 413: "التصويرة كبيرة برشا", 415: "التصويرة هذي ما تتقراش", 422: "ما فهمتش شنوّة نعمل", 429: "عملنا برشا اليوم، نكمّلو غدوة", 502: "ما فهمتش توّا، عاود بعد شويّة", 503: "الورشة مشغولة ولا مازالت تتحضّر، عاود بعد دقيقة" }, bad = (st, m) => Object.assign(new Error(m || say[st] || WHY[st] || "HTTP " + st), { status: st });
  const r = await ask("/make", { kind, text, ratio, secs: String(Math.round(secs * 10) / 10), voice: voice ? 1 : 0, ...(photo && { photo }), ...(mask && { mask }) }, 90000, signal); old(r); if (!r.ok) throw bad(r.status); const j = await r.json(); if (j.no) throw Object.assign(new Error(j.no), { no: true }); let lost = 0, s = null;
  try { for (;;) {
    await sleep(1600, signal); s = null; try { const q = await fetch(`${base()}/make/${j.id}`, { headers: H(), cache: "no-store", signal: AbortSignal.timeout(15000) }); if (q.status === 404) throw bad(500, "السرفار عاود بدا في وسط الخدمة. عاود اطلبها."); if (q.ok) s = await q.json(); } catch (e) { if (e.status || ++lost > 12) throw e.status ? e : new Error("تقطعت الكونكسيون مع السرفار"); }
    if (!s) continue; lost = 0; on(s); if (s.state === "error") throw Object.assign(new Error(s.why || "ما كمّلتش"), { no: s.no }); if (s.state === "done") break;
  } } catch (e) { if (signal?.aborted) ask(`/make/${j.id}/stop`, {}, 12000).catch(() => {}); throw e; }
  const g = await fetch(`${base()}/make/${j.id}/file`, { headers: H(), signal: AbortSignal.timeout(120000) }); if (!g.ok) throw bad(g.status); return { blob: await g.blob(), did: s.did || [], left: s.left || [], by: s.by, sung: s.sung, lyrics: s.lyrics };
}
// ✂️ 10.2 the thing in a photo without what is around it (server/cutout.py) -> { blob (WebP, see-through), box, share, w, h, stands }; null: there is no subject in it
export async function lift(photo, signal) { const r = await ask("/studio/lift", { photo }, 150000, signal); if (r.status === 422) return null; old(r); if (!r.ok) throw await wrong(r, { 404: LATE, 429: "قصّينا برشا تصاور اليوم، نكمّلو غدوة", 502: "ما نجّمتش نقرا التصويرة", 503: "المقصّ مازال يتحضّر في السرفار، عاود بعد دقيقتين" }); let about = {}; try { about = JSON.parse(r.headers.get("X-Lift") || "{}"); } catch {} return { ...about, blob: await r.blob() }; }
// 🔌 10.2 the free makers that speak MCP (server/mcp_client.py), for their owner: who they are, one more, one less
export async function makers() { if (!(await ensureId())) throw new Error("السرفار ما جاوبش"); const r = await fetch(`${base()}/mcp/makers`, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(20000) }); if (!r.ok) throw Object.assign(new Error(r.status === 404 ? LATE : "HTTP " + r.status), { status: r.status }); return r.json(); }
export async function makersDo(act, where) { const r = await ask("/mcp/makers", { act, where }, 90000); if (!r.ok) throw await wrong(r, { 403: "هذي للمالك برك" }); return r.json(); }
// 🎬 10.0 the director (js/director.js): what it is making and has made, a tap, and the bytes of the scenes, the films and their layers
export async function director() { if (!(await ensureId())) throw new Error("السرفار ما جاوبش"); const r = await fetch(`${base()}/director`, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(30000) }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.json(); }
export async function directorDo(act, id = "", text = "") { const r = await ask("/director", { act, id, text }, 60000); if (!r.ok) throw await wrong(r, { 403: "هذي للمالك برك", 404: "الفيديو هذا ما عادش موجود", 429: "عملنا برشا اليوم، نكمّلو غدوة", 503: "المخرج موقّف في السرفار" }); return r.json(); }
export async function directorFile(id, what) { const r = await fetch(`${base()}/director/${encodeURIComponent(id)}/${what}`, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(240000) }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.blob(); }
// 👷 8.2 the engineer (js/engineer.js): what it found and repaired, and a tap
export async function engineer() { if (!(await ensureId())) throw new Error("السرفار ما جاوبش"); const r = await fetch(`${base()}/engineer`, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(30000) }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.json(); }
export async function engineerDo(act, id = "", text = "") { // 9.1 packet: the question for Claude, answer: what Claude said
  const r = await ask("/engineer", { act, id: String(id), text }, act === "publish" || act === "undo" ? 180000 : 60000); if (!r.ok) throw await wrong(r, { 403: "هذي للمالك برك", 404: "هذي ما عادش موجودة", 429: "طلبنا برشا اليوم، نكمّلو غدوة", 503: "المهندس موقّف في السرفار" }); return r.json(); }
// 🧠 6.13 the sentences that the training ground found (js/known.js); since: the stamp of the ones that are here
export async function gymWords(since = 0) { if (!(await ensureId())) return null; const r = await fetch(`${base()}/gym/words?since=${since}`, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(30000) }); return r.ok ? r.json() : null; }
export async function gymDo(act, text) { const r = await ask("/gym", { act, text }, 60000); if (!r.ok) throw await wrong(r, { 403: "هذي للمالك برك" }); return r.json(); }
export async function lesson(l) { const fd = new FormData(); for (const [k, v] of Object.entries({ init_data: initData(), said: l.said, did: l.did || "", meant: l.meant })) fd.append(k, v); const r = await fetch(base() + "/agent/lesson", { method: "POST", body: fd, signal: AbortSignal.timeout(15000) }); return r.ok; }
// 📚 4.5 the library that grows: what is new in it, the person's own things, what was looked for and not found
export const isOwner = () => { try { return !!JSON.parse(localStorage.getItem("me") || "{}").owner; } catch { return false; } };
export async function library() { await ensureId(); const r = await fetch(base() + "/library", { headers: H(), cache: "no-store", signal: AbortSignal.timeout(25000) }); return r.ok ? r.json() : null; }
export async function libraryAdd(blob, name, found) {
  const fd = new FormData(); fd.append("init_data", initData()); fd.append("file", blob, "file"); fd.append("name", name || ""); if (found) fd.append("found", JSON.stringify(found));
  const r = await fetch(base() + "/library/add", { method: "POST", body: fd, signal: AbortSignal.timeout(180000) });
  old(r); if (!r.ok) throw new Error({ 404: LATE, 403: "المكتبة يزيد فيها كان مولى التطبيق", 413: "الملف كبير برشا (40 MB بالكثير)", 415: "الملف هذا موش صوت ولا تصويرة ولا فيديو" }[r.status] || WHY[r.status] || "HTTP " + r.status); return r.json();
}
export async function libraryDo(what, a, b = "") { if (!isOwner()) return false; const fd = new FormData(); for (const [k, v] of Object.entries({ init_data: initData(), what, a, b })) fd.append(k, v); const r = await fetch(base() + "/library/do", { method: "POST", body: fd, signal: AbortSignal.timeout(20000) }); return r.ok && (await r.json()).ok; }
// 🔎 4.3 a free photo or video from the open libraries, with its author and licence
export async function find(what, q, skip = [], want = "") {      // 9.7 want: what the photo must show, looked at by the server's eye
  const r = await ask("/studio/find", { what, q, skip: JSON.stringify(skip), ...(want && { want }) }, 120000);
  if (!r.ok) throw await wrong(r, { 410: "ما لقينا شي بلاش على هذا", 429: "كمّلت التلويج متاع اليوم", 502: "المكتبة ما جاوبتش توّا، عاود" });
  let about = {}; try { about = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(r.headers.get("X-Found")), c => c.charCodeAt(0)))); } catch {}
  return { blob: await r.blob(), about };
}
// 6.9 the file that a link of the owner's gives (a picture, a video, a sound)
export async function take(u) {
  const r = await ask("/studio/take", { url: u }, 150000); old(r);
  if (!r.ok) throw await wrong(r, { 403: "الروابط يهبّطهم كان مولى التطبيق", 404: "الموقع ما حلّش", 413: "الملف كبير برشا (60 MB بالكثير)", 415: "الرابط هذا ما فيهش تصويرة ولا فيديو ولا صوت", 451: "YouTube وTikTok وFacebook وInstagram ما يخلّيوش التهبيط. الفيديو هذا هبّطو إنت للتلفون وزيدو من عندك" });
  let about = {}; try { about = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(r.headers.get("X-Found")), c => c.charCodeAt(0)))); } catch {} return { blob: await r.blob(), about };
}
// 5.9 on: how much of it has gone up (0 to 1). -> { id }: the server keeps it six hours, and Telegram can download it from there (js/give.js)
// 6.2 link: only the address, not the chat, so outside Telegram too -> { id, dl }
export async function sendTg(video, caption, on = null, link = false, again = false) {
  if (link && !(await ensureId())) throw new Error(navigator.onLine ? "السرفار ما جاوبش" : "ما ثماش كونكسيون");
  const pass = keys.get("guest"), fd = new FormData(); if (link) fd.append("link", "1"); fd.append("init_data", initData()); fd.append("video", video, "file." + ((video.type || "video/mp4").split("/")[1] || "mp4").replace("jpeg", "jpg")); fd.append("caption", caption);
  const [st, body] = await new Promise((ok, no) => { const x = new XMLHttpRequest(); let quiet = 0; const alive = ms => { clearTimeout(quiet); quiet = setTimeout(() => { x.abort(); no(new Error("الكونكسيون وقفت في الوسط")); }, ms); }; x.open("POST", base() + "/send"); alive(60000); x.upload.onprogress = e => { alive(e.loaded < e.total ? 60000 : 150000); if (e.lengthComputable) on?.(e.loaded / e.total); }; x.onloadend = () => clearTimeout(quiet); x.onload = () => { let j = {}; try { j = JSON.parse(x.responseText); } catch {} ok([x.status, j]); }; x.onerror = () => no(new Error("ما ثماش كونكسيون")); x.send(fd); });
  if (st === 401 && link && !again && !tgData() && !keys.get("owner_key") && pass) { keys.drop("guest", pass); return sendTg(video, caption, on, link, true); }
  if (link && st === 403) { setTimeout(() => dispatchEvent(new Event("server-old"))); throw Object.assign(new Error(LATE + ". صاحب التطبيق يبعث \u2066/update\u2069 لـ Rabyebot"), { status: st }); }
  if (st < 200 || st > 299) throw Object.assign(new Error({ 413: "الفيديو فوق 50 MB", 507: "السرفار معبّي توّا، عاود بعد ساعة", 403: "هذي تخدم كان كي تحلّ التطبيق من Rabyebot", 415: "السرفار يلزمو آخر نسخة باش يبعث الملف هذا: ابعث /update لـ Rabyebot", 429: "برشا فيديوات في ساعة، استنّى شويّة", 503: "الجسر بين السرفار وTelegram ما يخدمش توّا" }[st] || WHY[st] || "HTTP " + st), { status: st });
  return body;
}
// ✨ 3.1 «حسّن»: one photo or one video, made up to 4K on the server (graded, the face and the compression fixed)
export async function startEnh(media, { tg = false, caption = "", size = "4k", look = "natural", wm = "", signal } = {}) {
  const fd = new FormData();
  fd.append("init_data", initData()); fd.append("tg", tg ? "1" : "0"); fd.append("caption", caption);
  fd.append("size", size); fd.append("look", look); if (wm) fd.append("wm", wm);
  const t = media.type || "", ext = /png/.test(t) ? "png" : /image/.test(t) ? "jpg" : /webm/.test(t) ? "webm" : /quicktime/.test(t) ? "mov" : "mp4";
  fd.append("media", media, "media." + ext);
  const r = await fetch(base() + "/enhance", { method: "POST", body: fd, signal });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw Object.assign(new Error(r.status === 413 ? "الملف فوق 40 MB" : r.status === 503 ? "«حسّن» موش مركّب في سرفارك" : WHY[r.status] || d.detail || "HTTP " + r.status), { status: r.status }); }
  return (await r.json()).id;
}
// ✍️ 3.5 «كتابة وموشن»: the words heard, corrected in Tunisian, written on the video; a zoom on each sentence; a title
export async function startCap(video, { tg = false, caption = "", style = "tiktok", zoom = false, title = "", signal } = {}) {
  const fd = new FormData();
  fd.append("init_data", initData()); fd.append("tg", tg ? "1" : "0"); fd.append("caption", caption);
  fd.append("style", style); fd.append("zoom", zoom ? "1" : "0"); fd.append("title", title);
  const t = video.type || "";
  fd.append("media", video, "video." + (/webm/.test(t) ? "webm" : /quicktime/.test(t) ? "mov" : "mp4"));
  const r = await fetch(base() + "/captions", { method: "POST", body: fd, signal });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw Object.assign(new Error(r.status === 413 ? "الفيديو فوق 40 MB" : r.status === 503 ? "«كتابة» موش خدّامة في سرفارك توّا" : WHY[r.status] || d.detail || "HTTP " + r.status), { status: r.status }); }
  return (await r.json()).id;
}
// 🎙️ 3.6 «صوتي»: his reference voice (once), then any voice in his voice
export async function voiceRef(blob, { signal } = {}) {
  const fd = new FormData();
  fd.append("init_data", initData()); fd.append("media", blob, voiceName(blob));
  const r = await fetch(base() + "/voice/ref", { method: "POST", body: fd, signal });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw Object.assign(new Error(r.status === 422 ? "قصير برشا: احكي 10 ثواني على الأقل" : r.status === 403 ? "«صوتي» ليك انت برك" : WHY[r.status] || d.detail || "HTTP " + r.status), { status: r.status }); }
  return r.json();
}
export async function startVoice(voice, { tg = false, caption = "", signal } = {}) {
  const fd = new FormData();
  fd.append("init_data", initData()); fd.append("tg", tg ? "1" : "0"); fd.append("caption", caption);
  fd.append("media", voice, voiceName(voice));
  const r = await fetch(base() + "/voice", { method: "POST", body: fd, signal });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw Object.assign(new Error(r.status === 409 ? "سجّل مرجع صوتك قبل" : r.status === 503 ? "«صوتي» موش خدّام في سرفارك توّا" : WHY[r.status] || d.detail || "HTTP " + r.status), { status: r.status }); }
  return (await r.json()).id;
}
// ✏️ his corrected lines on the same video (drawn again with the same times)
export async function capAgain(id, lines, { tg = false, signal } = {}) {
  const fd = new FormData();
  fd.append("init_data", initData()); fd.append("tg", tg ? "1" : "0"); fd.append("lines", JSON.stringify(lines));
  const r = await fetch(`${base()}/captions/${id}/again`, { method: "POST", body: fd, signal });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw Object.assign(new Error(r.status === 404 || r.status === 410 ? "سرفارك نسى الفيديو (يتفسخ بعد 6 سوايع): ابعثو مرّة أخرى" : WHY[r.status] || d.detail || "HTTP " + r.status), { status: r.status }); }
  return (await r.json()).id;
}
// where a video handed to the server stands (gone: the server restarted, or the video was kept longer than it keeps them)
export async function status(id) {
  const r = await fetch(`${base()}/render/${id}`, { headers: H(), cache: "no-store", signal: AbortSignal.timeout(20000) });
  if (r.status === 404) return { state: "gone" };
  const s = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(WHY[r.status] || s?.detail || "HTTP " + r.status), { status: r.status });
  return s;
}
// 3.8.1: a big video comes in pieces of 4 MB, each tried up to 3 times (one long download could break half way,
// and then it started again from zero, forever)
export async function video(id) {
  const url = `${base()}/render/${id}/video`, PART = 4 << 20, parts = [];
  let type = "";
  for (let at = 0; at < 2e9; at += PART) {
    let r, err;
    for (let t = 0; t < 3; t++) {
      try {
        r = await fetch(url, { headers: { ...H(), Range: `bytes=${at}-${at + PART - 1}` }, cache: "no-store" });
        if (r.status === 416 && at > 0) return new Blob(parts, { type });   // past the end: it was exactly a whole number of parts
        if (!r.ok) throw new Error("ما نجمناش نجيبو الفيديو من سرفارك (" + r.status + ")");
        const b = await r.blob(); type = type || r.headers.get("content-type") || b.type;
        if (r.status !== 206) return new Blob([b], { type });            // the server sent it whole
        parts.push(b);
        if (b.size < PART) return new Blob(parts, { type });
        err = null; break;
      } catch (e) { err = e; await new Promise(res => setTimeout(res, 1500 * (t + 1))); }
    }
    if (err) throw err;
  }
  return new Blob(parts, { type });
}
export const base_ = base;
export const cancel = id => fetch(`${base()}/render/${id}`, { method: "DELETE", headers: H() }).catch(() => {});

export async function render(photo, voice, { signal, seed = 1, head = 1, onStage, onProgress } = {}) {
  onStage?.("نبعثو التصويرة والصوت لسرفارك...");
  const id = await start(photo, voice, { seed, head, signal });
  let r;
  const H = { "X-Init-Data": initData() };
  const cancel = () => fetch(`${base()}/render/${id}`, { method: "DELETE", headers: H }).catch(() => {});
  signal?.addEventListener("abort", cancel, { once: true });
  let misses = 0;
  // the server works alone; the phone only asks every few seconds how far it is
  while (true) {
    await sleep(misses ? 15000 : 6000, signal);
    let s;
    try { r = await fetch(`${base()}/render/${id}`, { headers: H, cache: "no-store", signal }); s = await r.json(); misses = 0; }
    catch (e) { if (signal?.aborted) throw Object.assign(new Error("cancelled"), { cancelled: true }); if (++misses > 12) throw new Error("سرفارك ما عادش يجاوب"); continue; }
    if (r.status === 404) throw new Error("سرفارك نسى الخدمة (ينجم يكون تعاود شعل)");
    if (!r.ok) throw new Error(WHY[r.status] || s?.detail || "HTTP " + r.status);
    if (s.state === "failed") throw new Error("سرفارك ما كمّلش: " + (s.error || ""));
    if (s.state === "queued") onStage?.(s.ahead ? `⏳ في الصف متاع سرفارك (${s.ahead} قبلك)` : "⏳ سرفارك يحضّر...");
    if (s.state === "working") { onProgress?.(s.progress); onStage?.(`🖥️ سرفارك يخدم... ${Math.round(s.progress * 100)}% · ${Math.round(s.seconds / 60)} دق`); }
    if (s.state === "done") break;
  }
  onStage?.("⬇️ نجيبو الفيديو من سرفارك...");
  r = await fetch(`${base()}/render/${id}/video`, { headers: H, signal });
  if (!r.ok) throw new Error("ما نجمناش نجيبو الفيديو من سرفارك");
  const blob = await r.blob();
  return { blob, mime: blob.type || "video/mp4" };
}
// 🗄️ 8.1 the person's own Telegram chat as the database (js/cloud.js, server/chatdb.py)
export const hasChat = () => !!(tgData() || keys.get("owner_key"));
const dbPost = async (path, fields, ms = 180000) => { const fd = new FormData(); fd.append("init_data", initData()); for (const [k, v] of Object.entries(fields)) v instanceof Blob ? fd.append(k, v, k + ".bin") : fd.append(k, v); const r = await fetch(base() + path, { method: "POST", body: fd, signal: AbortSignal.timeout(ms) }); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return r.json(); };
export const dbOpen = index => dbPost("/db/open", { index: index || "" }, 60000), dbPut = f => dbPost("/db/put", f), dbGone = ids => dbPost("/db/gone", { ids: JSON.stringify(ids) }, 30000);
export async function dbGet(id, i) { const r = await fetch(`${base()}/db/get/${id}/${i}`, { headers: { "X-Init-Data": initData() }, cache: "no-store", signal: AbortSignal.timeout(180000) }); if (r.status === 202) return { wait: true }; if (r.status === 409) return r.json(); if (!r.ok) throw Object.assign(new Error("HTTP " + r.status), { status: r.status }); return { blob: await r.blob() }; }
