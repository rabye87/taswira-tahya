// تصويرة تحيا — main app
import { prepImage, toWav, videoInfo, thumbOf, fmtSec } from "./js/media.js";
import * as db from "./js/db.js";

const VERSION = "2.0.0";
const $ = id => document.getElementById(id);
const tg = () => window.Telegram?.WebApp?.initData !== undefined && window.Telegram.WebApp.platform !== "unknown" ? window.Telegram.WebApp : null;
const haptic = (t = "light") => { const h = tg()?.HapticFeedback; if (!h) return;
  try { ["success", "error", "warning"].includes(t) ? h.notificationOccurred(t) : h.impactOccurred(t); } catch {} };

// ---------------- modes ----------------
const MODES = {
  talk:  { e: "🗣️", name: "يحكي", sub: "تصويرة + صوت ← فيديو طبيعي", needs: ["img", "audio"], remote: true, kind: "video",
           tip: "الشخص يحكي بصوتك بحركة طبيعية (راس، عينين، يدين). ياخذ أول 5 ثواني من الصوت. يلزمو إنترنت." },
  lite:  { e: "⚡", name: "يحكي خفيف", sub: "على التلفون، في ثواني", needs: ["img", "audio"], remote: false, kind: "video", tag: "بلا إنترنت",
           tip: "يخدم كامل على تلفونك: يلقى الوجه ويحرّك الفم والعينين والراس مع صوتك. أسرع وبلا إنترنت، أما الحركة أبسط من «يحكي»." },
  sync:  { e: "👄", name: "يحكي فيديو", sub: "فيديو + صوت ← lip-sync", needs: ["video", "audio"], remote: true, kind: "video",
           vid: "🎬 فيديو حقيقي لشخص", vidHint: "وجهو يبان، 3 لـ 10 ثواني",
           tip: "الحركة حقيقية من الفيديو، والموديل يبدّل الفم برك باش يحكي بالصوت الجديد. يلزمو إنترنت." },
  mimic: { e: "🎭", name: "يقلّد", sub: "تصويرة + فيديو حركة", needs: ["img", "video"], remote: true, kind: "video",
           vid: "🎬 فيديو وجه يتحرّك", vidHint: "صوّر روحك، 3 لـ 10 ثواني",
           tip: "التصويرة تعاود نفس حركات الوجه اللي في الفيديو. كل ما الفيديو أوضح، الحركة أطبع. يلزمو إنترنت." },
  "3d":  { e: "🧊", name: "3D", sub: "تصويرة ← موديل تدوّرو بصبعك", needs: ["img"], remote: true, kind: "model", wide: true,
           tip: "يعمل موديل 3D (.glb) من تصويرة. يخدم خير مع حاجة وحدها وخلفية بسيطة. يلزمو إنترنت." },
};
const NEED_NAME = { img: "تصويرة", audio: "صوت", video: "فيديو" };

let mode = localStorage.getItem("mode") in MODES ? localStorage.getItem("mode") : "talk";
const files = { img: null, audio: null, video: null };

function buildModes() {
  $("modes").innerHTML = Object.entries(MODES).map(([k, m]) =>
    `<button class="mode${m.wide ? " wide" : ""}" data-m="${k}">${m.tag ? `<span class="tag">${m.tag}</span>` : ""}
      <span class="e">${m.e}</span><b>${m.name}</b><small>${m.sub}</small></button>`).join("");
  $("modes").querySelectorAll(".mode").forEach(b => b.onclick = () => { haptic(); setMode(b.dataset.m); });
}

function setMode(m) {
  mode = m; localStorage.setItem("mode", m);
  const M = MODES[m];
  document.querySelectorAll(".mode").forEach(x => x.classList.toggle("on", x.dataset.m === m));
  $("imgCard").classList.toggle("hidden", !M.needs.includes("img"));
  $("vidCard").classList.toggle("hidden", !M.needs.includes("video"));
  $("audioCard").classList.toggle("hidden", !M.needs.includes("audio"));
  $("liteCard").classList.toggle("hidden", m !== "lite");
  $("vidLbl").innerHTML = M.vid ? `${M.vid} <span class="muted">${M.vidHint}</span>` : "";
  $("modeTip").textContent = M.tip;
  refresh();
}

function refresh() {
  const M = MODES[mode];
  const missing = M.needs.filter(k => !files[k]);
  const off = !navigator.onLine;
  $("go").disabled = missing.length > 0 || busy.fg;
  $("go").textContent = !M.remote ? "⚡ ابدا على التلفون" : off ? "📥 سجّلها، تتبعث كي ترجع الكونكسيون" : "✨ ابدا";
  $("goHint").textContent = missing.length ? "ناقص: " + missing.map(k => NEED_NAME[k]).join(" و ") : off && M.remote ? "توّا ما ثماش كونكسيون" : "";
}

// ---------------- pickers ----------------
function showPick(el, url, kind) {
  el.classList.add("has");
  el.innerHTML = (kind === "video" ? `<video src="${url}" muted autoplay loop playsinline></video>` : `<img src="${url}" alt="">`) + `<span class="chg">بدّل</span>`;
}
$("pickImg").onclick = () => $("img").click();
$("img").onchange = async e => {
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  files.img = await prepImage(f);
  showPick($("pickImg"), URL.createObjectURL(files.img), "img"); haptic(); refresh();
};
$("pickVid").onclick = () => $("vid").click();
$("vid").onchange = async e => {
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  const info = await videoInfo(f);
  if (f.size > 60e6) toast("⚠️ الفيديو كبير برشا (" + Math.round(f.size / 1e6) + " MB). قصّو لـ 10 ثواني باش يتبعث أسرع.");
  else if (info.duration > 15) toast("⚠️ الفيديو " + Math.round(info.duration) + " ثانية. الموديلات تخدم خير بـ 3 لـ 10 ثواني.");
  files.video = f; showPick($("pickVid"), URL.createObjectURL(f), "video"); haptic(); refresh();
};
$("audBtn").onclick = () => $("aud").click();
$("aud").onchange = async e => {
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  try { await setAudio(f); } catch { toast("❌ ما نجمتش نقرا هالملف. جرّب mp3 ولا m4a ولا سجّل صوتك."); }
};
async function setAudio(blob) {
  const { wav, duration, cut } = await toWav(blob, 30);
  files.audio = new File([wav], "voice.wav", { type: "audio/wav" });
  $("audPrev").src = URL.createObjectURL(files.audio); $("audPrev").classList.remove("hidden");
  $("audInfo").textContent = fmtSec(duration) + (cut ? " (قصّيتو لـ 30 ث)" : "");
  if (mode === "talk" && duration > 5) toast("ℹ️ «يحكي» ياخذ أول 5 ثواني. «يحكي خفيف» ياخذ حتى 30.");
  haptic(); refresh();
}

// ---------------- recording ----------------
let rec = null, recT = null;
$("recBtn").onclick = async () => {
  if (rec?.state === "recording") { rec.stop(); return; }
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
  catch { toast("❌ ما نجمتش نحل الميكرو. اسمح للتطبيق بالميكرو ولا اختار «ملف صوت»."); return; }
  const chunks = []; rec = new MediaRecorder(stream);
  const actx = new (window.AudioContext || window.webkitAudioContext)();
  const an = actx.createAnalyser(); an.fftSize = 512; actx.createMediaStreamSource(stream).connect(an);
  const buf = new Uint8Array(an.fftSize); const t0 = Date.now();
  $("recMeter").classList.remove("hidden");
  recT = setInterval(() => {
    an.getByteTimeDomainData(buf); let m = 0; for (const v of buf) m = Math.max(m, Math.abs(v - 128));
    $("recMeter").firstElementChild.style.width = Math.min(100, m / 1.1) + "%";
    const s = (Date.now() - t0) / 1000;
    $("recBtn").textContent = `⏹️ وقّف · ${Math.floor(s)} ث`;
    if (s >= 30) rec.stop();
  }, 100);
  rec.ondataavailable = e => e.data.size && chunks.push(e.data);
  rec.onstop = async () => {
    clearInterval(recT); stream.getTracks().forEach(t => t.stop()); actx.close();
    $("recMeter").classList.add("hidden"); $("recBtn").classList.remove("rec"); $("recBtn").textContent = "🎙️ عاود سجّل";
    try { await setAudio(new Blob(chunks, { type: rec.mimeType })); } catch { toast("❌ التسجيل ما خدمش، عاود."); }
  };
  rec.start(250); $("recBtn").classList.add("rec"); haptic("medium");
};

$("strength").oninput = e => { const v = +e.target.value; $("strVal").textContent = v < 0.85 ? "خفيف" : v > 1.25 ? "قوي" : "عادي"; };

// ---------------- progress panel ----------------
const REMOTE_STEPS = ["نتصل بالموديل", "نبعث الملفات", "نستنى دورنا في الصف", "الموديل يخدم", "نجيب النتيجة"];
const LITE_STEPS = ["نحضّر موديل الوجه", "نلوّج على الوجه", "نقرا الصوت", "نسجّل الفيديو"];
let pTimer = null;
function progStart(steps, who, { lite = false } = {}) {
  $("form").classList.add("hidden"); $("result").classList.add("hidden"); $("dock").classList.add("hidden");
  $("prog").classList.remove("hidden");
  $("pSteps").innerHTML = steps.map(s => `<li><i></i>${s}</li>`).join("");
  $("pWho").textContent = who || ""; $("pMsg").textContent = "";
  $("pCanvas").classList.toggle("hidden", !lite); $("pBg").classList.toggle("hidden", lite);
  progBar(null); progStep(0);
  const t0 = Date.now(); clearInterval(pTimer);
  pTimer = setInterval(() => $("pTime").textContent = fmtSec((Date.now() - t0) / 1000), 500);
  $("pTime").textContent = "0 ث";
  window.scrollTo({ top: 0, behavior: "smooth" });
}
function progStep(i) {
  [...$("pSteps").children].forEach((li, k) => { li.className = k < i ? "done" : k === i ? "now" : ""; });
}
function progBar(v) { $("pBar").classList.toggle("indet", v == null); $("pBar").firstElementChild.style.width = v == null ? "" : Math.round(v * 100) + "%"; }
function progEnd() {
  clearInterval(pTimer); $("prog").classList.add("hidden");
  $("form").classList.remove("hidden"); $("dock").classList.remove("hidden");
}

// ---------------- jobs (outbox) ----------------
const busy = { running: null, fg: false, abort: null };

async function enqueue() {
  const M = MODES[mode];
  const job = { id: db.uid(), mode, created: Date.now(), status: "queued", files: {} };
  for (const k of M.needs) job.files[k] = files[k];
  job.thumb = files.img ? await thumbOf(files.img, "img") : files.video ? await thumbOf(files.video, "video") : null;
  await db.put("jobs", job);
  return job;
}

$("go").onclick = async () => {
  haptic("medium");
  if (!MODES[mode].remote) return runLite();
  const job = await enqueue();
  if (!navigator.onLine) {
    toast("📥 تسجّلت. تتبعث وحدها كي ترجع الكونكسيون (خلّي التطبيق محلول)."); haptic("warning");
    await renderOutbox(); window.scrollTo({ top: 0, behavior: "smooth" }); return;
  }
  if (busy.running) { toast("📥 تسجّلت. تبدا وحدها كي تكمل اللي قبلها."); renderOutbox(); return; }
  busy.fg = job.id; processQueue();
};

async function processQueue() {
  if (busy.running || !navigator.onLine) return renderOutbox();
  const jobs = (await db.all("jobs")).filter(j => j.status === "queued").reverse(); // oldest first
  const next = jobs.find(j => j.id === busy.fg) || jobs[0];
  if (!next) { busy.fg = false; refresh(); return renderOutbox(); }
  if (await runJob(next) === "stop") return;
  processQueue();
}

async function runJob(job) {
  const { run, isQuota, isAsleep, isNetwork, errText } = await import("./js/remote.js");
  busy.running = job.id; job.status = "running"; await db.put("jobs", job); renderOutbox();
  const fg = () => busy.fg === job.id;
  const M = MODES[job.mode];
  if (fg()) progStart(REMOTE_STEPS, M.e + " " + M.name);
  const ac = new AbortController(); busy.abort = ac;
  const t0 = Date.now(); let etaEnd = null;
  const say = (step, msg, bar = null) => { if (!fg()) return; if (step != null) progStep(step); if (msg != null) $("pMsg").textContent = msg; progBar(bar); };
  const onStage = s => {
    if (s.label && fg()) $("pWho").textContent = M.e + " " + s.label;
    switch (s.kind) {
      case "connect": say(0, s.try > 1 ? `نجرّب موديل آخر (${s.try} من ${s.of})...` : "نفيّقو ونتصلو بيه..."); break;
      case "waking": say(0, "😴 الموديل كان راقد وقاعد يفيق. ينجم ياخذ 1 لـ 3 دقايق، خلّيه..."); break;
      case "down": say(0, "⚠️ الموديل هذا طافي توّا، نشوفو غيرو..."); break;
      case "fallback": say(0, `🔁 «${s.from}» ما خدمش، نجرّب «${s.to}»...`); break;
      case "upload": say(1, "نبعث التصاور والصوت (حسب سرعة الكونكسيون)..."); break;
      case "queue": say(2, `⏳ قدّامك ${s.position} في الصف${s.eta ? " · تقريبا " + fmtSec(s.eta) : ""}`); break;
      case "work": {
        if (s.eta && !etaEnd) etaEnd = Date.now() + s.eta * 1000;
        const p = s.progress ?? (etaEnd ? Math.min(0.95, 1 - (etaEnd - Date.now()) / (s.eta * 1000 || 1)) : null);
        say(3, "🎬 الموديل يخدم على الفيديو متاعك" + (etaEnd ? ` · باقي تقريبا ${fmtSec((etaEnd - Date.now()) / 1000)}` : "..."), p);
        break;
      }
      case "fetch": say(4, "⬇️ نجيبو النتيجة لتلفونك..."); break;
    }
  };
  try {
    const out = await run(job.mode, job.files, { token: localStorage.getItem("hf_token") || "", onStage, signal: ac.signal });
    onStage({ kind: "fetch" });
    // keep a copy on the phone; if the Space blocks that, keep its link instead
    let blob = null;
    try { const r = await fetch(out.url); if (r.ok) blob = await r.blob(); } catch (e) { console.warn("result fetch", e); }
    const kind = M.kind;
    const rec = { id: db.uid(), mode: job.mode, provider: out.provider, created: Date.now(), blob,
      mime: blob?.type || (kind === "model" ? "model/gltf-binary" : "video/mp4"), kind, remoteUrl: out.url,
      secs: Math.round((Date.now() - t0) / 1000),
      thumb: kind === "video" && blob ? (await thumbOf(blob, "video")) || job.thumb : job.thumb };
    await db.put("results", rec); await db.del("jobs", job.id);
    haptic("success"); updateCount();
    if (fg()) { progEnd(); showResult(rec); }
    else toast(`✅ كمل «${M.name}». تلقاه في 🗂️`, () => openViewer(rec.id));
  } catch (e) {
    const m = errText(e);
    if (e?.cancelled) { await db.del("jobs", job.id); if (fg()) { progEnd(); toast("✖️ بطّلناها"); } }
    else if (isNetwork(m) || !navigator.onLine) {
      job.status = "queued"; await db.put("jobs", job);
      if (fg()) { progEnd(); }
      toast("📶 ما وصلتش للموديلات (الكونكسيون ضعيفة ولا مقطوعة). الخدمة محفوظة ونعاودو وحدنا."); haptic("warning");
      busy.running = null; busy.fg = false; refresh(); renderOutbox(); return "stop";
    } else {
      job.status = "failed";
      job.error = isQuota(m) ? "⏳ الكوطة البلاش وفات. حطّ مفتاح Hugging Face في ⚙️ ولا عاود بعد شوية."
        : isAsleep(m) ? "😴 الموديلات راقدة ولا طافية توّا. عاود بعد دقيقة."
        : "❌ صار مشكل: " + m.slice(0, 160);
      await db.put("jobs", job); haptic("error");
      if (fg()) { progEnd(); toast(job.error); if (isQuota(m)) openSheet("setSheet"); }
    }
  } finally {
    if (busy.running === job.id) busy.running = null;
    if (busy.fg === job.id) busy.fg = false;
    busy.abort = null; refresh(); renderOutbox();
  }
}

$("pCancel").onclick = () => { haptic(); busy.abort?.abort(); };
$("pBg").onclick = () => {
  busy.fg = false; progEnd(); refresh();
  toast("👍 تكمّل وحدها. خلّي التطبيق محلول، ونقلّك كي تكمل.");
};

async function renderOutbox() {
  const jobs = (await db.all("jobs").catch(() => [])).filter(j => !(j.id === busy.fg && j.status === "running"));
  $("outbox").classList.toggle("hidden", !jobs.length);
  if (!jobs.length) return;
  $("outboxHint").textContent = navigator.onLine ? "" : "تتبعث وحدها كي ترجع الكونكسيون";
  $("jobs").innerHTML = "";
  for (const j of jobs) {
    const M = MODES[j.mode], d = document.createElement("div"); d.className = "job";
    const st = j.status === "running" ? "⏳ يخدم توّا..." : j.status === "failed" ? (j.error || "❌ ما خدمتش") : "📥 تستنى الكونكسيون";
    d.innerHTML = `<img alt=""><div><b>${M.e} ${M.name}</b><small></small></div>`;
    if (j.thumb) d.querySelector("img").src = URL.createObjectURL(j.thumb);
    d.querySelector("small").textContent = st;
    if (j.status !== "running") {
      const retry = document.createElement("button"); retry.className = "pill ghost"; retry.textContent = j.status === "failed" ? "🔁 عاود" : "▶️ توّا";
      retry.onclick = async () => { if (!navigator.onLine) return toast("📴 ما ثماش كونكسيون توّا"); j.status = "queued"; j.error = null; await db.put("jobs", j); busy.fg = j.id; processQueue(); };
      const rm = document.createElement("button"); rm.className = "pill ghost"; rm.textContent = "🗑️";
      rm.onclick = async () => { await db.del("jobs", j.id); renderOutbox(); };
      d.append(retry, rm);
    } else if (busy.fg !== j.id) {
      const see = document.createElement("button"); see.className = "pill ghost"; see.textContent = "✖️";
      see.onclick = () => busy.abort?.abort(); d.append(see);
    }
    $("jobs").append(d);
  }
}

// ---------------- offline lite mode ----------------
async function runLite() {
  if (busy.fg) return;
  // made right on the tap, so the phone lets the voice play into the recording
  const audioCtx = new (window.AudioContext || window.webkitAudioContext)(); audioCtx.resume?.().catch(() => {});
  busy.fg = "lite"; refresh();
  const lite = await import("./js/lite.js");
  progStart(LITE_STEPS, "⚡ يحكي خفيف · على تلفونك", { lite: true });
  const ac = new AbortController(); busy.abort = ac;
  const steps = { "نحضّر": 0, "نلوّج": 1, "نقرا": 2, "نسجّل": 3 };
  const t0 = Date.now();
  try {
    const out = await lite.render(files.img, files.audio, {
      preview: $("pCanvas"), strength: +$("strength").value, signal: ac.signal, audioCtx,
      onStage: s => { const k = Object.keys(steps).find(w => s.startsWith(w)); if (k != null) progStep(steps[k]); $("pMsg").textContent = s; },
      onProgress: p => progBar(p),
    });
    const rec = { id: db.uid(), mode: "lite", provider: "على التلفون", created: Date.now(), blob: out.blob, mime: out.mime, kind: "video",
      secs: Math.round((Date.now() - t0) / 1000), thumb: await thumbOf(files.img, "img") };
    await db.put("results", rec); updateCount(); haptic("success");
    progEnd(); showResult(rec);
  } catch (e) {
    progEnd(); haptic("error");
    toast(e?.cancelled ? "✖️ بطّلناها" : e?.noFace ? "🙈 ما لقيتش وجه واضح. اختار تصويرة الوجه فيها قدّام وكبير وضوء باهي." : "❌ " + (e?.message || e));
  } finally {
    if (audioCtx.state !== "closed") audioCtx.close().catch(() => {});
    busy.fg = false; busy.abort = null; refresh();
  }
}

// ---------------- results ----------------
let mvLoaded = null;
const loadMV = () => (mvLoaded ??= import("./lib/model-viewer.min.js"));
async function mediaEl(rec) {
  const url = rec.blob ? URL.createObjectURL(rec.blob) : rec.remoteUrl;
  if (rec.kind === "model") {
    await loadMV();
    const mv = document.createElement("model-viewer");
    Object.assign(mv, { src: url }); mv.setAttribute("camera-controls", ""); mv.setAttribute("auto-rotate", "");
    mv.setAttribute("shadow-intensity", "1"); mv.setAttribute("touch-action", "pan-y"); mv.setAttribute("exposure", "1.1");
    return mv;
  }
  const v = document.createElement("video");
  Object.assign(v, { src: url, controls: true, playsInline: true, loop: true }); v.setAttribute("playsinline", "");
  return v;
}
const ext = rec => rec.kind === "model" ? "glb" : /webm/.test(rec.mime) ? "webm" : "mp4";
const fname = rec => `taswira-${rec.mode}-${new Date(rec.created).toISOString().slice(0, 16).replace(/[:T]/g, "-")}.${ext(rec)}`;

let current = null;
async function showResult(rec) {
  current = rec;
  const M = MODES[rec.mode];
  $("rTitle").textContent = `${M.e} ${M.name} كمل!`;
  $("rWho").textContent = `${rec.provider} · ${fmtSec(rec.secs || 0)}`;
  const el = await mediaEl(rec); $("rMedia").replaceChildren(el);
  if (el.play) el.play().catch(() => {});
  $("result").classList.remove("hidden"); $("form").classList.add("hidden"); $("dock").classList.add("hidden");
  tgNote(rec, $("rTgNote"));
  window.scrollTo({ top: 0, behavior: "smooth" });
}
$("rSave").onclick = () => saveRec(current);
$("rShare").onclick = () => shareRec(current);
$("rNew").onclick = () => { $("result").classList.add("hidden"); $("form").classList.remove("hidden"); $("dock").classList.remove("hidden"); $("rMedia").replaceChildren(); };

function tgNote(rec, el) {
  const inTg = !!tg();
  el.classList.toggle("hidden", !(inTg && !rec.remoteUrl));
  el.textContent = "ℹ️ Telegram ما يخلّيش الصفحات تحفظ فيديو مصنوع على التلفون. باش تنزّلو، حل التطبيق في Chrome ولا ثبّتو (⚙️).";
}

async function saveRec(rec) {
  if (!rec) return; haptic();
  const t = tg();
  if (t && rec.remoteUrl && t.isVersionAtLeast?.("8.0") && t.downloadFile) {
    try { t.downloadFile({ url: rec.remoteUrl, file_name: fname(rec) }, ok => ok && toast("⬇️ قاعد يتنزّل")); return; } catch {}
  }
  const a = document.createElement("a"); a.href = rec.blob ? URL.createObjectURL(rec.blob) : rec.remoteUrl; a.download = fname(rec);
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
  if (t && !rec.remoteUrl) toast("ℹ️ كان ما تنزّلش، حل التطبيق في Chrome");
}
async function shareRec(rec) {
  if (!rec) return; haptic();
  const file = rec.blob && new File([rec.blob], fname(rec), { type: rec.mime });
  try {
    if (file && navigator.canShare?.({ files: [file] })) { await navigator.share({ files: [file], title: "تصويرة تحيا" }); return; }
  } catch (e) { if (e?.name === "AbortError") return; }
  const t = tg();
  if (t && rec.remoteUrl) { t.openTelegramLink("https://t.me/share/url?url=" + encodeURIComponent(rec.remoteUrl) + "&text=" + encodeURIComponent("✨ عملتها بـ تصويرة تحيا")); return; }
  toast("ℹ️ البارتاج موش متوفّر هوني. نزّل الفيديو وبارتاجيه من الغاليري.");
}

// ---------------- history & viewer ----------------
async function updateCount() {
  const n = (await db.all("results").catch(() => [])).length;
  $("histCount").textContent = n; $("histCount").classList.toggle("hidden", !n);
  return n;
}
const ago = t => { const s = (Date.now() - t) / 1000;
  return s < 60 ? "توّا" : s < 3600 ? `قبل ${Math.round(s / 60)} د` : s < 86400 ? `قبل ${Math.round(s / 3600)} س` : new Date(t).toLocaleDateString("ar-TN", { day: "numeric", month: "short" }); };
async function renderHistory() {
  const list = await db.all("results");
  const g = $("histGrid"); g.innerHTML = "";
  if (!list.length) { g.innerHTML = `<p class="empty" style="grid-column:1/-1">ما عملت حتى شي مازال.<br>اختار وضع واضغط «ابدا» ✨</p>`; return; }
  for (const r of list) {
    const M = MODES[r.mode] || MODES.talk, b = document.createElement("button"); b.className = "tile";
    b.innerHTML = `<img alt=""><em>${M.e}</em><span></span>`;
    if (r.thumb) b.querySelector("img").src = URL.createObjectURL(r.thumb);
    b.querySelector("span").textContent = `${M.name} · ${ago(r.created)}`;
    b.onclick = () => openViewer(r.id);
    g.append(b);
  }
}
let viewing = null;
async function openViewer(id) {
  const r = await db.get("results", id); if (!r) return;
  viewing = r; const M = MODES[r.mode] || MODES.talk;
  $("vTitle").textContent = `${M.e} ${M.name}`;
  $("vMeta").textContent = `${r.provider || ""} · ${new Date(r.created).toLocaleString("ar-TN")} · ${r.blob ? (r.blob.size / 1e6).toFixed(1) + " MB" : "رابط"}`;
  const el = await mediaEl(r); $("vMedia").replaceChildren(el);
  openSheet("viewSheet"); if (el.play) el.play().catch(() => {});
}
$("vSave").onclick = () => saveRec(viewing);
$("vShare").onclick = () => shareRec(viewing);
$("vDel").onclick = async () => {
  if (!viewing || !(await ask("نمسحو هالفيديو من تلفونك؟"))) return;
  await db.del("results", viewing.id); viewing = null; closeSheet(); renderHistory(); updateCount(); toast("🗑️ تمسح");
};
$("openHist").onclick = () => { haptic(); renderHistory(); openSheet("histSheet"); };

// ---------------- settings ----------------
$("tok").value = localStorage.getItem("hf_token") || "";
$("tok").onchange = () => { localStorage.setItem("hf_token", $("tok").value.trim()); toast("🔑 تسجّل"); };
$("openSet").onclick = async () => {
  haptic(); $("sVer").textContent = VERSION;
  const u = await db.usage(); $("sUse").textContent = u ? `${(u.used / 1e6).toFixed(1)} MB` : "—";
  $("sCount").textContent = await updateCount();
  openSheet("setSheet");
};
$("sWarm").onclick = async () => { haptic(); const r = await navigator.serviceWorker?.getRegistration(); await r?.update(); toast(r?.waiting || r?.installing ? "🔄 نسخة جديدة تتحضّر..." : "✅ عندك آخر نسخة"); };
$("sClear").onclick = async () => {
  if (!(await ask("نمسحو كل الفيديوات والموديلات اللي عملتهم من تلفونك؟"))) return;
  for (const r of await db.all("results")) await db.del("results", r.id);
  updateCount(); closeSheet(); toast("🗑️ تمسح الكل");
};

// ---------------- sheets + back button ----------------
const stack = [];
function openSheet(id) {
  if (stack.at(-1) === id) return;
  $(id).classList.add("open"); stack.push(id);
  history.pushState({ sheet: id }, "");
  tg()?.BackButton?.show();
}
function closeSheet() { if (stack.length) history.back(); }
addEventListener("popstate", () => {
  const id = stack.pop(); if (!id) return;
  $(id).classList.remove("open");
  if (id === "viewSheet") $("vMedia").replaceChildren();
  if (!stack.length) tg()?.BackButton?.hide();
});
document.querySelectorAll(".sheet").forEach(s => {
  s.addEventListener("click", e => { if (e.target === s || e.target.closest("[data-close]")) closeSheet(); });
});

function ask(q) {
  const t = tg();
  if (t?.showConfirm && t.isVersionAtLeast?.("6.2")) return new Promise(r => t.showConfirm(q, r));
  return Promise.resolve(confirm(q));
}
let toastT;
function toast(msg, onTap) {
  const el = $("toast"); el.textContent = msg; el.classList.add("show");
  el.style.pointerEvents = onTap ? "auto" : "none"; el.onclick = onTap ? () => { el.classList.remove("show"); onTap(); } : null;
  clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove("show"), onTap ? 6000 : 4200);
}

// ---------------- connection ----------------
function netUI() {
  const on = navigator.onLine;
  $("net").classList.toggle("off", !on);
  $("net").lastElementChild.textContent = on ? "متصل" : "بلا كونكسيون · «يحكي خفيف» يخدم";
  refresh();
}
addEventListener("online", () => { netUI(); toast("📶 رجعت الكونكسيون"); processQueue(); });
addEventListener("offline", netUI);

// ---------------- install / Telegram / service worker ----------------
let deferred = null;
addEventListener("beforeinstallprompt", e => { e.preventDefault(); deferred = e; if (!tg()) $("installBar").classList.remove("hidden"); });
$("installBtn").onclick = async () => {
  const t = tg();
  if (t) { t.openLink(location.href.split("#")[0]); return; }
  if (!deferred) return; deferred.prompt(); await deferred.userChoice; deferred = null; $("installBar").classList.add("hidden");
};
addEventListener("appinstalled", () => { $("installBar").classList.add("hidden"); toast("📲 تثبّت! تلقاه في التلفون"); });

function initTelegram() {
  const t = tg(); if (!t || initTelegram.done) return; initTelegram.done = true;
  t.ready(); t.expand();
  try { t.disableVerticalSwipes?.(); } catch {}
  try { t.setHeaderColor?.("bg_color"); t.setBackgroundColor?.("bg_color"); } catch {}
  t.BackButton?.onClick(() => closeSheet());
  document.documentElement.classList.add("in-tg");
  // installing only works from a real browser, so offer to open it there
  $("installBar").querySelector("p").textContent = "📲 باش تثبّتو على التلفون ويخدم حتى بلا كونكسيون، حلّو في Chrome واضغط «ثبّت».";
  $("installBtn").textContent = "حل في Chrome";
  if (!matchMedia("(display-mode: standalone)").matches) $("installBar").classList.remove("hidden");
}

async function initSW() {
  if (!("serviceWorker" in navigator)) return;
  try {
    const reg = await navigator.serviceWorker.register("sw.js");
    reg.addEventListener("updatefound", () => {
      const nw = reg.installing;
      nw?.addEventListener("statechange", () => {
        if (nw.state === "installed" && navigator.serviceWorker.controller)
          toast("🔄 نسخة جديدة جاهزة. اضغط هوني باش تحدّث", () => { nw.postMessage("skip"); });
      });
    });
    let reloaded = false;
    navigator.serviceWorker.addEventListener("controllerchange", () => { if (!reloaded) { reloaded = true; location.reload(); } });
  } catch (e) { console.warn("sw", e); }
}

// ---------------- start ----------------
async function start() {
  buildModes(); setMode(mode); netUI();
  initTelegram(); addEventListener("load", initTelegram); setTimeout(initTelegram, 1500);
  initSW(); db.persist();
  // jobs cut off when the app was closed go back in the queue
  for (const j of await db.all("jobs").catch(() => [])) if (j.status === "running") { j.status = "queued"; await db.put("jobs", j); }
  updateCount(); renderOutbox();
  if (navigator.onLine) setTimeout(processQueue, 1200);
  // weak connection: try the waiting jobs again every 90 s while the app is open
  setInterval(async () => {
    if (!navigator.onLine || busy.running || document.hidden) return;
    if ((await db.all("jobs")).some(j => j.status === "queued")) processQueue();
  }, 90000);
}
start();
