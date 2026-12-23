// تصويرة تحيا — main app
import { prepImage, toWav, videoInfo, thumbOf, fmtSec } from "./js/media.js";
import * as db from "./js/db.js";
import { MOVES, movePrompt, HANDS_PROMPT } from "./js/moves.js";

const VERSION = "4.0";
const $ = id => document.getElementById(id);
const tg = () => window.Telegram?.WebApp?.initData !== undefined && window.Telegram.WebApp.platform !== "unknown" ? window.Telegram.WebApp : null;
// 3.2: inside Telegram, Telegram's signed data; anywhere else, this phone's guest pass from the server
// 3.3: the owner's own pass (from /app in Rabyebot) arrives in the address's #k=…, is kept, and the address is cleaned
(() => { const m = location.hash.match(/[#&]k=(\d+\.[0-9a-f]{40})/); if (m) { localStorage.setItem("owner_key", m[1]); history.replaceState(null, "", location.pathname + location.search); } })();
const idData = () => tg()?.initData || (localStorage.getItem("owner_key") ? "owner:" + localStorage.getItem("owner_key") : "")
  || (localStorage.getItem("guest") ? "guest:" + localStorage.getItem("guest") : "");
const hasId = () => !!idData();
const meNow = () => { try { return JSON.parse(localStorage.getItem("me") || "null") || {}; } catch { return {}; } };
const haptic = (t = "light") => { const h = tg()?.HapticFeedback; if (!h) return;
  try { ["success", "error", "warning"].includes(t) ? h.notificationOccurred(t) : h.impactOccurred(t); } catch {} };

// ---------------- error log (so problems on the phone can be copied and fixed) ----------------
function logErr(where, msg) {
  try {
    const l = JSON.parse(localStorage.getItem("errlog") || "[]");
    l.unshift({ t: new Date().toISOString().slice(0, 19).replace("T", " "), v: VERSION, where, msg: String(msg || "").slice(0, 400),
      ua: navigator.userAgent.replace(/\s+/g, " ").slice(0, 120), tg: !!(window.Telegram?.WebApp?.platform && window.Telegram.WebApp.platform !== "unknown") });
    localStorage.setItem("errlog", JSON.stringify(l.slice(0, 25)));
  } catch {}
}
addEventListener("error", e => logErr("page", e.message));
addEventListener("unhandledrejection", e => logErr("promise", e.reason?.message || e.reason));

// ---------------- modes ----------------
const MODES = {
  hands: { ic: "hand", e: "👐", name: "يحكي بيديه", sub: "بصوتك، ويديه يتحرّكو", needs: ["img", "audio"], remote: true, kind: "video", tag: "جديد",
           tip: "الشخص يحكي بصوتك ويديه وبدنو يتحرّكو مع الكلام. خير تصويرة: من الوسط لفوق واليدين يبانو. ياخذ أول 5 ثواني من الصوت." },
  move:  { ic: "play", e: "🎬", name: "حرّك تصويرة", sub: "اختار الحركة، بلا صوت", needs: ["img"], remote: true, kind: "video", tag: "جديد",
           tip: "التصويرة تولّي فيديو: يسلّم، يصفّق، يمشي، ولا المنظر يتحرّك. لحركة اليدين، خير تصويرة اليدين يبانو فيها." },
  body:  { ic: "body", e: "🕺", name: "يقلّد البدن", sub: "البدن واليدين كيف الفيديو", needs: ["img", "video"], remote: true, kind: "video", tag: "جديد",
           vid: "فيديو الحركة", vidHint: "شخص واحد، بدنو ويديه يبانو",
           tip: "التصويرة تعاود حركة البدن واليدين متاع الفيديو. ياخذ أول 5 ثواني (بلا مفتاح Hugging Face: ثانيتين). خلّي التصويرة والفيديو مصوّرين من نفس البعد." },
  talk:  { ic: "talk", e: "🗣️", name: "يحكي", sub: "تصويرة + صوت ← فيديو طبيعي", needs: ["img", "audio"], remote: true, kind: "video",
           tip: "الشخص يحكي بصوتك بحركة طبيعية (راس، عينين، يدين). ياخذ أول 5 ثواني من الصوت. يلزمو إنترنت." },
  lite:  { ic: "bolt", e: "⚡", name: "يحكي خفيف", sub: "على التلفون، في ثواني", needs: ["img", "audio"], remote: false, kind: "video", tag: "بلا إنترنت",
           tip: "يخدم كامل على تلفونك: يلقى الوجه ويحرّك الفم والعينين والراس مع صوتك. أسرع وبلا إنترنت، أما الحركة أبسط من «يحكي»." },
  sync:  { ic: "lips", e: "👄", name: "يحكي فيديو", sub: "الفم يمشي مع صوت جديد", needs: ["video", "audio"], remote: true, kind: "video",
           vid: "فيديو حقيقي لشخص", vidHint: "وجهو يبان، يحكي، حتى دقيقة",
           tip: "الحركة حقيقية من الفيديو، والموديل يبدّل الفم برك باش يحكي بالصوت الجديد. مع سرفارك: كل شكل فم يترسم مرّة وحدة، وكي يكون موجود في الفيديو ياخذ فمّك الحقيقي (حتى دقيقة صوت، والدقيقة تكمل في دقايق) والفيديو يجيك في Telegram. كل ما يكون الفيديو فيه كلام أكثر، يطلع أحسن. يلزمو إنترنت." },
  mimic: { ic: "mirror", e: "🎭", name: "يقلّد الوجه", sub: "الراس والوجه كيف الفيديو", needs: ["img", "video"], remote: true, kind: "video",
           vid: "فيديو وجه يتحرّك", vidHint: "صوّر روحك، 3 لـ 10 ثواني",
           tip: "التصويرة تعاود نفس حركات الوجه اللي في الفيديو. كل ما الفيديو أوضح، الحركة أطبع. يلزمو إنترنت." },
  enh:   { ic: "spark", e: "✨", name: "حسّن 4K", sub: "تصويرة ولا فيديو ← 4K صافي", needs: ["video"], remote: true, kind: "video",
           vid: "تصويرة ولا فيديو", vidHint: "حتى 30 ثانية", tip: "سرفارك يطلّعو حتى 4K: يفسخ الضغط والنويز، يصلّح الوجه، ويلوّنو تلوين احترافي. كل ثانية فيديو تاخذ قريب دقيقتين في 2K وقريب أربعة في 4K. تنجم تسكّر التطبيق، وكي يكمل تلقاه في «خدماتي» (وفي Telegram كان جيت من Rabyebot)." },
  cap:   { ic: "type", e: "✍️", name: "كتابة وموشن", sub: "فيديو ← كتابة تونسية تتحرّك", needs: ["video"], remote: true, kind: "video",
           vid: "فيديو فيه كلام", vidHint: "حتى دقيقة",
           tip: "سرفارك يسمع الكلام ويكتبو على الفيديو بالتونسي بخطّ Cairo، كلمات قليلة في كل مرّة والكلمة اللي تتقال بالذهبي. «موشن» يزيد zoom في كل جملة، والعنوان يدخل في الأول. كي يكمل تنجم تصلّح أي كلمة وتعاود في ثواني." },
  voice: { ic: "mic", e: "🎙️", name: "صوتي", sub: "أي صوت ← بصوتك انت", needs: ["audio"], remote: true, kind: "video", owner: true,
           tip: "أي صوت (صوت واحد آخر، صوت AI، ولا فيديو) يرجع بصوتك انت: نفس الكلام ونفس الإيقاع، بلون صوتك. يلزمك مرجع صوتك مرّة وحدة. ليك انت برك." },
  avatar: { ic: "users", e: "🧑", name: "الـ avatar متاعي", sub: "صوت برك ← تحكي انت", needs: ["audio"], remote: true, kind: "video",
           tip: "حطّ تصويرتك ولا فيديو قصير ليك مرّة وحدة، ومبعد كل صوت تبعثو (صوتك ولا أي صوت) يتركّب عليه بـ lip sync. التصويرة تحكي بحركة راس، والفيديو يبقى حركتو الحقيقية." },
  "3d":  { ic: "cube", e: "🧊", name: "3D", sub: "تصويرة ← موديل تدوّرو بصبعك", needs: ["img"], remote: true, kind: "model", wide: true,
           tip: "يعمل موديل 3D (.glb) من تصويرة. يخدم خير مع حاجة وحدها وخلفية بسيطة. يلزمو إنترنت." },
};
// 4.0: the tools in three short lists instead of one long one
const GROUPS = {
  photo: { name: "تصويرة", ic: "image", modes: ["hands", "move", "body", "talk", "mimic", "avatar", "enh", "lite", "3d"] },
  video: { name: "فيديو", ic: "film", modes: ["sync", "cap", "enh"] },
  sound: { name: "صوت", ic: "mic", modes: ["voice"], owner: true },
};
const groupOf = m => Object.keys(GROUPS).find(g => GROUPS[g].modes.includes(m)) || "photo";
let group = "photo";
const NEED_NAME = { img: "تصويرة", audio: "صوت", video: "فيديو", avatar: "الـ avatar" };
// 3.0: one set of line icons (the sprite in index.html) instead of emoji in the app's own chrome
const ico = (n, c = "") => `<svg class="ico${c ? " " + c : ""}" aria-hidden="true"><use href="#i-${n}"/></svg>`;

let mode = localStorage.getItem("mode") in MODES ? localStorage.getItem("mode") : "talk";
let quality = localStorage.getItem("quality") === "fast" ? "fast" : "best";
const CAN_BEST = ["talk", "sync", "mimic"];
function setQuality(q) {
  quality = q; localStorage.setItem("quality", q);
  document.querySelectorAll("#qualSeg button").forEach(b => b.classList.toggle("on", b.dataset.q === q));
}
document.querySelectorAll("#qualSeg button").forEach(b => b.onclick = () => { haptic(); setQuality(b.dataset.q); });
const files = { img: null, audio: null, video: null };
// ✨ «حسّن»: the look and the size
let look = localStorage.getItem("enh_look") || "natural", esize = localStorage.getItem("enh_size") || "4k";
let ewm = "";                                                   // 3.3 the watermark remover (the owner's)
function setLook(l) { look = l; localStorage.setItem("enh_look", l); document.querySelectorAll("#lookSeg button").forEach(b => b.classList.toggle("on", b.dataset.l === l)); }
function setSize(z) { esize = z; localStorage.setItem("enh_size", z); document.querySelectorAll("#sizeSeg button").forEach(b => b.classList.toggle("on", b.dataset.s === z)); }
document.querySelectorAll("#lookSeg button").forEach(b => b.onclick = () => { haptic(); setLook(b.dataset.l); });
document.querySelectorAll("#sizeSeg button").forEach(b => b.onclick = () => { haptic(); setSize(b.dataset.s); });
function setWm(w) { ewm = w; document.querySelectorAll("#wmSeg button").forEach(b => b.classList.toggle("on", b.dataset.w === w)); }
document.querySelectorAll("#wmSeg button").forEach(b => b.onclick = () => { haptic(); setWm(b.dataset.w); });
// ✍️ 3.5 «كتابة وموشن»: the style of the words and the motion
let cstyle = localStorage.getItem("cap_style") || "tiktok", czoom = localStorage.getItem("cap_zoom") === "1" ? "1" : "0";
function setCStyle(c) { cstyle = c; localStorage.setItem("cap_style", c); document.querySelectorAll("#capSeg button").forEach(b => b.classList.toggle("on", b.dataset.c === c)); }
function setCZoom(z) { czoom = z; localStorage.setItem("cap_zoom", z); document.querySelectorAll("#motSeg button").forEach(b => b.classList.toggle("on", b.dataset.z === z)); }
document.querySelectorAll("#capSeg button").forEach(b => b.onclick = () => { haptic(); setCStyle(b.dataset.c); });
document.querySelectorAll("#motSeg button").forEach(b => b.onclick = () => { haptic(); setCZoom(b.dataset.z); });
setCStyle(cstyle); setCZoom(czoom);
// 🎙️ 3.6 «صوتي»: his reference voice (once), the mode, and «بصوتي» on the talking videos
let myv = localStorage.getItem("my_voice") === "1" ? "1" : "0";
function setMyV(v) { myv = v; localStorage.setItem("my_voice", v); document.querySelectorAll("#vcSeg button").forEach(b => b.classList.toggle("on", b.dataset.v === v)); }
document.querySelectorAll("#vcSeg button").forEach(b => b.onclick = () => {
  haptic(); if (b.dataset.v === "1" && !meNow().voice) { toast("🎙️ سجّل مرجع صوتك قبل: من «صوتي»"); setMode("voice"); return; } setMyV(b.dataset.v); });
setMyV(myv);
function vrefUI() { $("vrefState").textContent = meNow().voice ? "✓ محفوظ (تنجم تبدّلو)" : "مرّة وحدة"; }
async function sendRef(blob) {
  const S = await import("./js/server.js");
  toast("📤 نبعثو مرجع صوتك...");
  try { const r = await S.voiceRef(blob); const m = meNow(); m.voice = true; localStorage.setItem("me", JSON.stringify(m)); vrefUI(); haptic("success");
    toast(`✅ صوتك تحفظ مرجع (${Math.round(r.seconds || 0)} ث). توّا حطّ أي صوت واضغط «ابدا».`); }
  catch (e) { toast("⚠️ " + (e.message || e)); }
}
$("vrefPick").onclick = () => $("vrefFile").click();
$("vrefFile").onchange = async e => { const f = e.target.files[0]; e.target.value = ""; if (f) sendRef(f); };
let vrefRec = null;
$("vrefRec").onclick = async () => {
  if (vrefRec) { vrefRec.stop(); return; }
  try {
    const st = await navigator.mediaDevices.getUserMedia({ audio: true }); const parts = [];
    vrefRec = new MediaRecorder(st); vrefRec.ondataavailable = e => parts.push(e.data);
    vrefRec.onstop = () => { st.getTracks().forEach(t => t.stop()); const b = new Blob(parts, { type: vrefRec.mimeType || "audio/webm" }); vrefRec = null;
      $("vrefRec").innerHTML = ico("mic") + " سجّل توّا"; if (b.size > 2000) sendRef(b); };
    vrefRec.start(); $("vrefRec").innerHTML = ico("check") + " وقّف"; toast("🎙️ احكي عادي 20 ثانية، ومبعد اضغط «وقّف»");
    setTimeout(() => vrefRec?.stop(), 60000);
  } catch { toast("⚠️ ما نجّمتش نحلّ الميكرو"); }
};
// 3.3 🧑 the avatar: one photo or short video of the person, kept on the phone (Cache Storage), used with every voice
const AV = { kind: null, blob: null };
async function avLoad() {
  try { const r = await (await caches.open("taswira-avatar")).match("/avatar"); if (!r) return;
    const b = await r.blob(); AV.blob = b; AV.kind = /^video\//.test(b.type) ? "video" : "img"; avShow(); refresh(); } catch {}
}
function avShow() {
  if (!AV.blob) return;
  const u = URL.createObjectURL(AV.blob);
  $("pickAv").classList.add("has");
  $("pickAv").innerHTML = (AV.kind === "video" ? `<video src="${u}" muted playsinline loop autoplay></video>` : `<img src="${u}" alt="">`)
    + `<span class="chg">بدّل</span>`;
}
$("pickAv").onclick = () => { haptic(); $("avFile").click(); };
$("avFile").onchange = async () => {
  const f = $("avFile").files[0]; if (!f) return;
  if (f.size > 40e6) { toast("⚠️ الملف كبير برشا (أكثر من 40 MB)"); return; }
  try { await (await caches.open("taswira-avatar")).put("/avatar", new Response(f, { headers: { "Content-Type": f.type || "image/jpeg" } })); } catch {}
  AV.blob = f; AV.kind = /^video\//.test(f.type) ? "video" : "img"; avShow(); refresh();
  toast("✅ الـ avatar تحفظ. توّا ابعث أي صوت.");
};
setLook(look); setSize(esize);

function buildModes() {
  $("groups").innerHTML = Object.entries(GROUPS).map(([k, g]) => `<button data-g="${k}" role="tab">${ico(g.ic)} ${g.name}</button>`).join("");
  $("groups").querySelectorAll("button").forEach(b => b.onclick = () => {
    haptic(); const g = b.dataset.g; if (g === group) return;
    group = g;
    setMode(GROUPS[g].modes.includes(lastIn[g]) ? lastIn[g] : GROUPS[g].modes[0]);
  });
  $("modes").innerHTML = [...new Set(Object.values(GROUPS).flatMap(g => g.modes))].map(k => [k, MODES[k]]).map(([k, m]) =>
    `<button class="mode" data-m="${k}">${m.tag ? `<span class="tag">${m.tag}</span>` : ""}
      <span class="e">${ico(m.ic)}</span><b>${m.name}</b><small>${m.sub}</small></button>`).join("");
  $("modes").querySelectorAll(".mode").forEach(b => b.onclick = () => { haptic(); setMode(b.dataset.m); $("needTitle").scrollIntoView({ behavior: "smooth", block: "center" }); });
}
const lastIn = {};
const tokHintText = $("tokHintTxt").textContent;
// 🎬 the movement of the photo, and its length
let mvKey = localStorage.getItem("move_key") in MOVES ? localStorage.getItem("move_key") : "wave", mvSec = localStorage.getItem("move_sec") === "5" ? 5 : 3;
$("moveChips").innerHTML = Object.entries(MOVES).map(([k, m]) => `<button class="chip" data-k="${k}">${ico(m.ic)} ${m.name}</button>`).join("");
function setMove(k) { mvKey = k; localStorage.setItem("move_key", k); document.querySelectorAll("#moveChips .chip").forEach(b => { b.classList.toggle("on", b.dataset.k === k); b.setAttribute("aria-pressed", b.dataset.k === k); }); }
function setMoveSec(n) { mvSec = n; localStorage.setItem("move_sec", n); document.querySelectorAll("#moveSec button").forEach(b => b.classList.toggle("on", +b.dataset.n === n)); }
document.querySelectorAll("#moveChips .chip").forEach(b => b.onclick = () => { haptic(); setMove(b.dataset.k); });
document.querySelectorAll("#moveSec button").forEach(b => b.onclick = () => { haptic(); setMoveSec(+b.dataset.n); });
setMove(mvKey); setMoveSec(mvSec);

function setMode(m) {
  mode = m; localStorage.setItem("mode", m);
  const M = MODES[m];
  if (!GROUPS[group].modes.includes(m)) group = groupOf(m);   // «حسّن» is in two lists: stay in the one on screen
  lastIn[group] = m;
  document.querySelectorAll("#groups button").forEach(b => { const on = b.dataset.g === group; b.classList.toggle("on", on); b.setAttribute("aria-selected", on);
    b.classList.toggle("hidden", !!GROUPS[b.dataset.g].owner && !meNow().owner); });
  document.querySelectorAll(".mode").forEach(x => { x.classList.toggle("on", x.dataset.m === m); x.classList.toggle("hidden", !GROUPS[group].modes.includes(x.dataset.m)); });
  $("moveCard").classList.toggle("hidden", m !== "move");
  $("imgCard").classList.toggle("hidden", !M.needs.includes("img"));
  $("vidCard").classList.toggle("hidden", !M.needs.includes("video"));
  $("audioCard").classList.toggle("hidden", !M.needs.includes("audio"));
  $("liteCard").classList.toggle("hidden", m !== "lite");
  $("qualSeg").classList.toggle("hidden", !CAN_BEST.includes(m));
  $("lookSeg").classList.toggle("hidden", m !== "enh"); $("sizeSeg").classList.toggle("hidden", m !== "enh");
  const own = !!meNow().owner; $("wmSeg").classList.toggle("hidden", m !== "enh" || !own); $("wmNote").classList.toggle("hidden", m !== "enh" || !own);
  $("avCard").classList.toggle("hidden", m !== "avatar");
  const ownV = !!meNow().owner;
  $("vrefCard").classList.toggle("hidden", m !== "voice" || !ownV);
  $("vcSeg").classList.toggle("hidden", !(ownV && (m === "sync" || m === "avatar" || m === "talk")));
  if (m === "voice") vrefUI();
  $("capSeg").classList.toggle("hidden", m !== "cap"); $("motSeg").classList.toggle("hidden", m !== "cap"); $("capCard").classList.toggle("hidden", m !== "cap");
  $("vid").accept = m === "enh" ? "video/*,image/*" : "video/*";
  if (!files.video) { const t = $("pickVid").querySelector("span:last-child"); if (t) t.textContent = m === "enh" ? "اضغط واختار تصويرة ولا فيديو" : "اضغط واختار فيديو"; }
  if (m !== "enh" && files.video && /^image\//.test(files.video.type || "")) { files.video = null; $("pickVid").classList.remove("has"); $("pickVid").innerHTML = `<span class="ic">${ico("plus")}</span><span>اضغط واختار فيديو</span>`; }
  $("tokHintTxt").textContent = m === "hands" ? "«يحكي بيديه» يحجز قريب 3 دقايق GPU، وبلا مفتاح عندك دقيقتين برك في النهار. حطّ مفتاح Hugging Face (بلاش) باش يخدم." : tokHintText;
  $("tokHint").classList.toggle("hidden", !M.remote || m === "enh" || m === "cap" || m === "voice" || m === "avatar" || !!localStorage.getItem("hf_token"));
  $("vidLbl").innerHTML = M.vid ? `${ico("film")} ${M.vid} <span class="muted">${vidHint(m)}</span>` : "";
  $("imgLbl").innerHTML = m === "3d" ? `${ico("image")} تصويرة حاجة <span class="muted">حاجة وحدها، خلفية بسيطة</span>`
    : m === "move" ? `${ico("image")} التصويرة <span class="muted">شخص ولا منظر</span>`
    : m === "hands" || m === "body" ? `${ico("image")} تصويرة شخص <span class="muted">البدن واليدين يبانو</span>`
    : `${ico("image")} تصويرة شخص <span class="muted">الوجه يبان مليح وقدّام</span>`;   // 3.8.1: 3D takes a thing, not a face
  $("modeTip").textContent = M.tip;
  refresh();
}

// 3.8.1: the length shown is the one this server really takes from this person (a guest has shorter limits)
function vidHint(m) {
  const me = meNow(), sec = n => n >= 60 ? "حتى دقيقة" : `حتى ${Math.round(n)} ثانية`;
  if (m === "enh" && me.enh_sec) return `فيديو ${sec(me.enh_sec)} في 4K، ${sec(me.enh_sec * 2)} في 2K`;
  if (m === "sync" && me.lipsync_sec) return "وجهو يبان، يحكي، " + sec(me.lipsync_sec);
  return MODES[m].vidHint;
}
function refresh() {
  const M = MODES[mode];
  const missing = M.needs.filter(k => !files[k]).concat(mode === "avatar" && !AV.blob ? ["avatar"] : []);
  const off = !navigator.onLine;
  $("go").disabled = missing.length > 0 || busy.fg;
  $("go").innerHTML = !M.remote ? ico("bolt") + " ابدا على التلفون" : off ? ico("clock") + " سجّلها، تتبعث كي ترجع الكونكسيون" : ico("spark") + " ابدا";
  $("goHint").textContent = missing.length ? "ناقص: " + missing.map(k => k === "video" && M.vid ? M.vid : NEED_NAME[k]).join(" و ") : off && M.remote ? "توّا ما ثماش كونكسيون" : "";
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
  if (mode === "enh" && /^image\//.test(f.type || "")) {      // ✨ «حسّن» takes a photo too
    if (f.size > 40e6) return toast("⚠️ التصويرة فوق 40 MB.");
    files.video = f; showPick($("pickVid"), URL.createObjectURL(f), "img"); haptic(); refresh(); return;
  }
  const info = await videoInfo(f);
  if (f.size > 60e6) toast("⚠️ الفيديو كبير برشا (" + Math.round(f.size / 1e6) + " MB). قصّو لـ 10 ثواني باش يتبعث أسرع.");
  else if (info.duration > 15 && (mode === "sync" || mode === "mimic" || mode === "body")) toast("⚠️ الفيديو " + Math.round(info.duration) + " ثانية. الموديلات تخدم خير بـ 3 لـ 10 ثواني.");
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
  if (mode === "hands" && duration > 5) toast("ℹ️ «يحكي بيديه» ياخذ أول 5 ثواني.");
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
    $("recBtn").innerHTML = `${ico("x")} وقّف · ${Math.floor(s)} ث`;
    if (s >= 30) rec.stop();
  }, 100);
  rec.ondataavailable = e => e.data.size && chunks.push(e.data);
  rec.onstop = async () => {
    clearInterval(recT); stream.getTracks().forEach(t => t.stop()); actx.close();
    $("recMeter").classList.add("hidden"); $("recBtn").classList.remove("rec"); $("recBtn").innerHTML = ico("mic") + " عاود سجّل";
    try { await setAudio(new Blob(chunks, { type: rec.mimeType })); } catch { toast("❌ التسجيل ما خدمش، عاود."); }
  };
  rec.start(250); $("recBtn").classList.add("rec"); haptic("medium");
};

$("strength").oninput = e => { const v = +e.target.value; $("strVal").textContent = v < 0.85 ? "خفيف" : v > 1.25 ? "قوي" : "عادي"; };

// ---------------- progress panel ----------------
const REMOTE_STEPS = ["نتصل بالموديل", "نبعث الملفات", "نستنى دورنا في الصف", "الموديل يخدم", "نجيب النتيجة"];
const LITE_STEPS = ["نحضّر موديل الوجه", "نلوّج على الوجه", "نقرا الصوت", "نسجّل الفيديو"];
let pTimer = null;
function progStart(steps, who, { lite = false, keepBg = false } = {}) {
  $("form").classList.add("hidden"); $("result").classList.add("hidden"); $("dock").classList.add("hidden");
  $("prog").classList.remove("hidden");
  stepList = [];
  $("pSteps").innerHTML = steps.map(s => `<li><i></i>${s}</li>`).join("");
  $("pWho").textContent = who || ""; $("pMsg").textContent = "";
  $("pCanvas").classList.toggle("hidden", !lite); $("pBg").classList.toggle("hidden", lite && !keepBg);
  progBar(null); if (steps.length) progStep(0);
  const t0 = Date.now(); clearInterval(pTimer);
  pTimer = setInterval(() => $("pTime").textContent = fmtSec((Date.now() - t0) / 1000), 500);
  $("pTime").textContent = "0 ث";
  window.scrollTo({ top: 0, behavior: "smooth" });
}
let stepList = [];
// the steps are always recorded (also while a job works quietly), so «شنوّة صار خطوة بخطوة» is complete
function stepRecord(id, label, state, note, score, list = stepList) {
  let st = list.find(x => x.id === id);
  if (!st) { st = { id, label: label || "" }; list.push(st); }
  if (label) st.label = label; if (state) st.state = state; if (note != null) st.note = note; if (score != null) st.score = score;
}
function stepUI(id, label, state, note, score) {
  stepRecord(id, label, state, note, score);
  const ul = $("pSteps"); ul.replaceChildren();
  for (const x of stepList) {
    const li = document.createElement("li"); li.className = x.state || "";
    const d = document.createElement("div"), t = document.createElement("span"), e = document.createElement("em");
    t.textContent = x.label; e.textContent = x.note || ""; d.append(t); if (x.note) d.append(e);
    li.append(document.createElement("i"), d);
    if (x.score != null) { const sc = document.createElement("span"); sc.className = "sc"; sc.textContent = "⭐ " + x.score; li.append(sc); }
    ul.append(li);
  }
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
const busy = { running: null, fg: false, abort: null, draftCtx: null, held: true };
const newAudioCtx = () => { const c = new (window.AudioContext || window.webkitAudioContext)(); c.resume?.().catch(() => {}); return c; };

async function enqueue() {
  const M = MODES[mode];
  const job = { id: db.uid(), mode, created: Date.now(), status: "queued", files: {}, quality: CAN_BEST.includes(mode) ? quality : "fast" };
  for (const k of M.needs) job.files[k] = files[k];
  job.thumb = files.img ? await thumbOf(files.img, "img") : files.video ? await thumbOf(files.video, /^image\//.test(files.video.type || "") ? "img" : "video") : null;
  if ((mode === "sync" || mode === "talk") && myv === "1" && meNow().owner && meNow().voice) job.myvoice = true;
  if (mode === "move") job.set = { prompt: movePrompt(mvKey, $("moveText").value.slice(0, 200)), duration_seconds: mvSec };
  if (mode === "body") job.set = { max_duration_s: Math.max(2, Math.min(localStorage.getItem("hf_token") ? 5 : 2, Math.floor((await videoInfo(files.video)).duration || 2))) };
  if (mode === "hands") {   // the model makes 5 seconds at most: send it that much voice, so the sound and the picture end together
    const cut = await toWav(files.audio, 5);
    job.files.audio = new File([cut.wav], "voice.wav", { type: "audio/wav" });
    job.set = { prompt: HANDS_PROMPT, video_duration: Math.max(1, Math.min(5, Math.ceil(cut.duration * 2) / 2)) };
  }
  if (mode === "cap") { job.style = cstyle; job.zoom = czoom === "1"; job.title = $("capTitle").value.trim().slice(0, 60); }
  if (mode === "enh") { job.look = look; job.size = esize; if (ewm && meNow().owner && !/^image\//.test(files.video?.type || "")) job.wm = ewm; }
  await db.put("jobs", job);
  return job;
}

// the free GPU of the person's Hugging Face account is used up: when it comes back (0 = it's there or unknown)
function gpuBack() {
  try {
    const g = JSON.parse(localStorage.getItem("gpu_back") || "null"), tok = !!localStorage.getItem("hf_token");
    return !g || g.t < Date.now() + 120e3 || (tok && !g.tok) ? 0 : g.t;
  } catch { return 0; }
}
function fmtAt(t) {
  const d = new Date(t), now = new Date(), hm = d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  if (d.toDateString() === now.toDateString()) return "اليوم على " + hm;
  return (d.getHours() < 6 ? "الليلة على " : "غدوة على ") + hm;
}
// 🖥️ the person's own server can make the video when the free GPU is used up (checked in ⚙️ or a while after opening)
const srvOn = () => okUrl(botUrl()) && localStorage.getItem("server_engine") === "1" && hasId();
// 🪶 light: with the server set, a talking video is made only there. The phone sends two files and rests;
// Rabyebot brings the video to Telegram, so the app can be closed. (Off in ⚙️ = the phone helps as before.)
const lightOn = () => srvOn() && localStorage.getItem("srv_light") !== "0";
// 👄 «يحكي فيديو» on the person's own server (no GPU quota): used whenever the server has it
const srvSync = () => okUrl(botUrl()) && localStorage.getItem("server_lipsync") === "1" && hasId();
const srvEnh = () => okUrl(botUrl()) && localStorage.getItem("server_enh") === "1" && hasId();
const srvCap = () => okUrl(botUrl()) && localStorage.getItem("server_cap") === "1" && hasId();
const srvVoice = () => okUrl(botUrl()) && localStorage.getItem("server_voice") === "1" && hasId();
// can the server reach Telegram to send the video? (Hugging Face blocks it unless the Cloudflare relay is set)
const srvTg = () => !!tg()?.initData && botOn() && localStorage.getItem("server_tg") !== "0";
const quotaMsg = t => `⏳ الـ GPU البلاش يرجع ${fmtAt(t)}. اضغط 🔁 عاود وقتها.`;

// 3.3 🧑 the avatar: the saved photo (a talking photo) or video (lip sync) with the voice just given
$("go").onclick = async () => {
  if (mode !== "avatar") return goMode();
  if (!AV.blob) { toast("🧑 اختار الـ avatar متاعك قبل"); return $("avFile").click(); }
  const keep = { img: files.img, video: files.video };
  files[AV.kind] = AV.blob;
  mode = AV.kind === "video" ? "sync" : "talk";
  try { await goMode(); } finally { mode = "avatar"; files.img = keep.img; files.video = keep.video; refresh(); }
};
async function goMode() {
  haptic("medium"); busy.held = false;
  if (!MODES[mode].remote) return runLite();
  const offline = !navigator.onLine;
  if (mode === "voice") {
    if (!srvVoice()) { toast("🎙️ «صوتي» يخدم على سرفارك، ومازال ما وصلش. عاود بعد دقيقة."); return; }
    if (!meNow().voice) { toast("🎙️ سجّل مرجع صوتك قبل (فوق)"); $("vrefCard").scrollIntoView({ behavior: "smooth", block: "center" }); return; }
    const job = await enqueue(); await db.put("jobs", job);
    toast(srvTg() ? "🎙️ سرفارك يحوّلو لصوتك. تنجم تسكّر، Rabyebot يبعثهولك في Telegram." : "🎙️ سرفارك يحوّلو لصوتك.");
    haptic("success"); window.scrollTo({ top: 0, behavior: "smooth" });
    if (offline || busy.running) { renderOutbox(); return; }
    busy.fg = false; processQueue(); return;
  }
  if (mode === "cap") {
    if (!srvCap()) { toast("✍️ «كتابة» تخدم على سرفارك، ومازالت ما وصلتش. عاود بعد دقيقة."); return; }
    const job = await enqueue(); await db.put("jobs", job);
    toast(offline ? "📥 تسجّلت. تتبعث لسرفارك كي ترجع الكونكسيون." : srvTg() ? "✍️ سرفارك يسمع ويكتب. تنجم تسكّر، Rabyebot يبعثهولك في Telegram." : "✍️ سرفارك يسمع ويكتب. كي يكمل تنجم تصلّح أي كلمة.");
    haptic("success"); window.scrollTo({ top: 0, behavior: "smooth" });
    if (offline || busy.running) { renderOutbox(); return; }
    busy.fg = false; processQueue(); return;
  }
  if (mode === "enh") {
    if (!srvEnh()) { toast("✨ «حسّن» يخدم على سرفارك: حطّ رابط السرفار في الإعدادات، وحلّ التطبيق من Rabyebot."); return openSet(); }
    const job = await enqueue(); await db.put("jobs", job);
    toast(offline ? "📥 تسجّلت. تتبعث لسرفارك كي ترجع الكونكسيون." : srvTg() ? "✨ سرفارك يحسّنها. تنجم تسكّر التطبيق، Rabyebot يبعثهالك في Telegram." : "✨ سرفارك يحسّنها. تنجم تسكّر، وكي تحلّ التطبيق تتنزّل وحدها.");
    haptic("success"); window.scrollTo({ top: 0, behavior: "smooth" });
    if (offline || busy.running) { renderOutbox(); return; }
    busy.fg = false; processQueue(); return;
  }
  if (mode === "talk" && !offline && lightOn()) {
    const job = await enqueue(); job.srv = true; await db.put("jobs", job);
    toast(srvTg() ? "🖥️ سرفارك يعمل الفيديو. تنجم تسكّر التطبيق، Rabyebot يبعثهولك في Telegram كي يكمل."
      : "🖥️ سرفارك يعمل الفيديو. تنجم تسكّر التطبيق، وكي تحلّو يتنزّل الفيديو لتلفونك وحدو.");
    haptic("success"); window.scrollTo({ top: 0, behavior: "smooth" });
    if (busy.running) { renderOutbox(); return; }
    busy.fg = false; processQueue(); return;
  }
  // the free GPU is used up for hours: don't send it for nothing. Keep the job for later, and for «يحكي» make the phone draft now
  const back = offline ? 0 : gpuBack();
  // the server can do it: send the job as usual, it goes straight to the server (with a phone draft first)
  if (back && mode === "talk" && srvOn()) {
    busy.draftCtx = newAudioCtx();
    const job = await enqueue(); job.quality = "best"; await db.put("jobs", job);
    toast("🖥️ الـ GPU البلاش وفى، فالفيديو يتعمل على سرفارك (ياخذ دقايق). تنجم تسكّر، يوصلك في Telegram.");
    if (busy.running) { renderOutbox(); return; }
    busy.fg = job.id; processQueue(); return;
  }
  if (back) {
    const ctx = mode === "talk" ? newAudioCtx() : null;
    const job = await enqueue(); job.status = "paused"; job.error = quotaMsg(back); await db.put("jobs", job); await renderOutbox();
    if (ctx) {
      await runLite({ audioCtx: ctx, label: "مسودّة · الـ GPU البلاش يرجع " + fmtAt(back) });
      toast("⚡ عملتلك مسودّة على التلفون. الـ GPU البلاش يرجع " + fmtAt(back) + "، والخدمة الكبيرة تستنّاك في «الخدمات اللي تستنى».", null);
    } else toast(job.error);
    haptic("warning"); window.scrollTo({ top: 0, behavior: "smooth" }); return;
  }
  if (offline && mode === "talk") busy.draftCtx = newAudioCtx();
  else if (!offline && !busy.running && mode === "talk" && quality === "best") busy.draftCtx = newAudioCtx();
  const job = await enqueue();
  if (offline) {
    await renderOutbox();
    if (mode === "talk") { // a draft on the phone now, the big version later
      await runLite({ audioCtx: busy.draftCtx, label: "مسودّة · النسخة الكبيرة تتبعث كي ترجع الكونكسيون" });
      busy.draftCtx = null;
      toast("📥 خذيت مسودّة على التلفون. النسخة الكبيرة تتبعث وحدها كي ترجع الكونكسيون.");
    } else toast("📥 تسجّلت. تتبعث وحدها كي ترجع الكونكسيون (خلّي التطبيق محلول).");
    haptic("warning"); window.scrollTo({ top: 0, behavior: "smooth" }); return;
  }
  if (busy.running) { toast("📥 تسجّلت. تبدا وحدها كي تكمل اللي قبلها."); renderOutbox(); return; }
  busy.fg = job.id; processQueue();
}


async function processQueue() {
  if (busy.running || !navigator.onLine) return renderOutbox();
  // right after opening, nothing heavy starts by itself: waiting jobs start on a tap, so the app opens light
  if (busy.held && !busy.fg) return renderOutbox();
  busy.held = false;
  const jobs = (await db.all("jobs")).filter(j => j.status === "queued").reverse(); // oldest first
  const next = jobs.find(j => j.id === busy.fg) || jobs[0];
  if (!next) { busy.fg = false; refresh(); return renderOutbox(); }
  if (await runJob(next) === "stop") return;
  processQueue();
}

// what the remote status means, in words
function stageText(s, etaRef) {
  switch (s.kind) {
    case "connect": return s.try > 1 ? `نجرّب موديل آخر (${s.try} من ${s.of})...` : "نفيّقو ونتصلو بيه...";
    case "waking": return "😴 الموديل كان راقد وقاعد يفيق. ينجم ياخذ 1 لـ 3 دقايق، خلّيه...";
    case "down": return "⚠️ الموديل هذا طافي توّا، نشوفو غيرو...";
    case "fallback": return `🔁 «${s.from}» ما خدمش، نجرّب «${s.to}»...`;
    case "upload": return "نبعث التصاور والصوت (حسب سرعة الكونكسيون)...";
    case "queue": return `⏳ قدّامك ${s.position} في الصف${s.eta ? " · تقريبا " + fmtSec(s.eta) : ""}`;
    case "work": {
      if (s.eta && !etaRef.end) etaRef.end = Date.now() + s.eta * 1000;
      return "🎬 الموديل يخدم" + (etaRef.end ? ` · باقي تقريبا ${fmtSec((etaRef.end - Date.now()) / 1000)}` : "...");
    }
    case "fetch": return "⬇️ نجيبو النتيجة لتلفونك...";
  }
  return "";
}

async function runJob(job) {
  if (job.mode === "talk" && (job.srv || lightOn()) && srvOn()) return handToServer(job);
  if (job.mode === "sync" && srvSync()) return handToServer(job);
  if (job.mode === "voice") {
    if (srvVoice()) return handToServer(job);
    job.status = "failed"; job.error = "🎙️ «صوتي» يخدم كان على سرفارك."; await db.put("jobs", job); renderOutbox(); return;
  }
  if (job.mode === "cap") {
    if (srvCap()) return handToServer(job);
    job.status = "failed"; job.error = "✍️ «كتابة» تخدم كان على سرفارك."; await db.put("jobs", job); renderOutbox(); return;
  }
  if (job.mode === "enh") {
    if (srvEnh()) return handToServer(job);
    job.status = "failed"; job.error = "✨ «حسّن» يخدم كان على سرفارك (الإعدادات)."; await db.put("jobs", job); renderOutbox(); return;
  }
  const remote = await import("./js/remote.js");
  const { isQuota, isAsleep, isNetwork, errText } = remote;
  busy.running = job.id; job.status = "running"; await db.put("jobs", job); renderOutbox();
  const fg = () => busy.fg === job.id;
  const M = MODES[job.mode];
  const best = job.quality === "best" && CAN_BEST.includes(job.mode);
  const ac = new AbortController(); busy.abort = ac;
  const t0 = Date.now();
  const token = localStorage.getItem("hf_token") || "";
  const draftCtx = busy.draftCtx; busy.draftCtx = null;
  // a long «أحلى نتيجة» job keeps the screen on, so the phone doesn't stop it halfway
  let wake = null;
  const holdScreen = async () => { if (best && document.visibilityState === "visible" && !wake) try { wake = await navigator.wakeLock?.request("screen"); wake?.addEventListener("release", () => { wake = null; }); } catch {} };
  document.addEventListener("visibilitychange", holdScreen); holdScreen();
  if (fg()) progStart(best ? [] : REMOTE_STEPS, M.name + (best ? " · أحلى نتيجة" : ""), { lite: best && job.mode === "talk" && !!draftCtx, keepBg: true });
  try {
    let rec;
    if (best) {
      const { runBest } = await import("./js/pipeline.js");
      const lite = draftCtx && fg() ? await import("./js/lite.js") : null;
      const eta = {}; let cur = null; const labels = {}; const jobSteps = [];
      busy.live = { now: "", best: null, wins: [], t0 };
      const res = await runBest(job, {
        token, signal: ac.signal, lite, onError: (w, m) => logErr(job.mode + ":" + w, m),
        draftOpts: lite ? { preview: $("pCanvas"), strength: +$("strength").value || 1, audioCtx: draftCtx } : null,
        step: (id, label, state, note, score) => {
          if (state === "now") { cur = id; eta.end = null; }
          if (label) labels[id] = label;
          const name = labels[id] || "";
          if (state === "now") busy.live.now = `${name}${note ? " · " + String(note).slice(0, 70) : ""}`;
          if (state === "done" && score != null && !/نختارو/.test(name)) {
            if (busy.live.best == null || score > busy.live.best) { busy.live.wins.push(`${name}: ⭐ ${score}${busy.live.best != null ? ` (كانت ${busy.live.best})` : ""}`); busy.live.best = score; }
          }
          if (state === "done" && /🧠|👨‍🏫|🔁/.test(name + (note || ""))) busy.live.wins.push(`${name}${note ? ": " + String(note).replace(/ · ⏱️.*$/, "").slice(0, 60) : ""}`);
          if (id === "draft" && (state === "done" || state === "fail")) {
            $("pCanvas").classList.add("hidden");
            // the draft needed the screen; the rest works quietly while the person uses the app
            if (fg() && job.mode === "talk") { busy.fg = false; progEnd(); refresh(); toast("🤫 يكمّل وحدو في الخفاء. تشوف شنوّة يعمل وشنوّة حقّق فوق في «الخدمات اللي تستنى»."); }
          }
          stepRecord(id, label, state, note, score, jobSteps); // the job's own record, whatever the screen shows
          if (fg()) stepUI(id, label, state, note, score);
          else liveTick();
        },
        onStage: (s, id) => {
          if (!fg()) { if (typeof s !== "string") { const t = stageText(s, eta); if (t) { busy.live.now = `${labels[id || cur] || ""} · ${t}${s.progress != null ? " " + Math.round(s.progress * 100) + "%" : ""}`; liveTick(); } } else { busy.live.now = `${labels[cur] || ""} · ${s}`; liveTick(); } return; }
          if (typeof s === "string") { if (cur) stepUI(cur, null, null, s); return; }
          const txt = stageText(s, eta); if (txt) stepUI(id || cur, null, null, txt);
          if (txt && !fg()) { busy.live.now = `${labels[id || cur] || ""} · ${txt}`; liveTick(); }
          progBar(s.kind === "work" && s.progress != null ? s.progress : null);
        },
      });
      const w = res.winner;
      rec = { id: db.uid(), mode: job.mode, provider: w.label, created: Date.now(), blob: w.blob, mime: w.mime || "video/mp4", kind: "video",
        remoteUrl: w.url || null, secs: Math.round((Date.now() - t0) / 1000), score: w.score, notes: w.notes || [], quality: "best", warn: res.warn || [],
        thumb: (await thumbOf(w.blob, "video")) || job.thumb,
        log: jobSteps.map(x => ({ label: x.label, note: x.note || "", score: x.score ?? null, state: x.state || "" })),
        alts: res.candidates.slice(1).map(c => ({ label: c.label, score: c.score, notes: c.notes || [], blob: c.blob, mime: c.mime || "video/mp4", url: c.url || null })) };
    } else {
      if (fg()) progStep(0);
      const eta = {};
      const out = await remote.run(job.mode, job.files, { token, set: job.set, signal: ac.signal, onStage: s => {
        if (s.label && fg()) $("pWho").textContent = s.label;
        const idx = { connect: 0, waking: 0, down: 0, fallback: 0, upload: 1, queue: 2, work: 3, fetch: 4 }[s.kind];
        if (fg()) { if (idx != null) progStep(idx); $("pMsg").textContent = stageText(s, eta);
          progBar(s.kind === "work" ? (s.progress ?? (eta.end && s.eta ? Math.min(0.95, 1 - (eta.end - Date.now()) / (s.eta * 1000)) : null)) : null); }
      } });
      // keep a copy on the phone; if the Space blocks that, keep its link instead
      let blob = null;
      try { const r = await fetch(out.url); if (r.ok) blob = await r.blob(); } catch (e) { console.warn("result fetch", e); }
      rec = { id: db.uid(), mode: job.mode, provider: out.provider, created: Date.now(), blob,
        mime: blob?.type || (M.kind === "model" ? "model/gltf-binary" : "video/mp4"), kind: M.kind, remoteUrl: out.url,
        secs: Math.round((Date.now() - t0) / 1000),
        thumb: M.kind === "video" && blob ? (await thumbOf(blob, "video")) || job.thumb : job.thumb };
    }
    await db.put("results", rec); await db.del("jobs", job.id);
    haptic("success"); updateCount();
    autoSave(rec);
    if (botOn() && botReady(rec)) sendToBot(rec, { quiet: true });
    if (fg()) { progEnd(); showResult(rec); }
    else toast(`✅ كمل «${M.name}»${rec.score != null ? " · ⭐ " + rec.score : ""}. تلقاه في 🗂️`, () => openViewer(rec.id));
  } catch (e) {
    const m = errText(e);
    if (!e?.cancelled) logErr(job.mode, m);
    // a draft made before the connection dropped is still worth keeping
    const draft = e?.partial?.find(c => c.draft);
    if (draft) await db.put("results", { id: db.uid(), mode: "lite", provider: "مسودّة على التلفون", created: Date.now(), blob: draft.blob, mime: draft.mime, kind: "video", score: draft.score, thumb: job.thumb });
    if (e?.cancelled) { await db.del("jobs", job.id); if (fg()) { progEnd(); toast("✖️ بطّلناها"); } }
    else if (isNetwork(m) || !navigator.onLine) {
      job.status = "queued"; await db.put("jobs", job);
      if (fg()) progEnd();
      toast("📶 ما وصلتش للموديلات (الكونكسيون ضعيفة ولا مقطوعة). الخدمة محفوظة ونعاودو وحدنا." + (draft ? " المسودّة في 🗂️" : "")); haptic("warning");
      busy.running = null; busy.fg = false; refresh(); renderOutbox(); updateCount(); return "stop";
    } else {
      const back = isQuota(m) ? (e?.quotaUntil || gpuBack()) : 0;
      job.status = back ? "paused" : "failed";
      job.error = back ? quotaMsg(back)
        : isQuota(m) ? (token ? "⏳ الـ GPU البلاش متاع حسابك وفى. عاود بعد شوية." : "⏳ الكوطة البلاش وفات. حطّ مفتاح Hugging Face في ⚙️ ولا عاود بعد شوية.")
        : isAsleep(m) ? "😴 الموديلات راقدة ولا طافية توّا. عاود بعد دقيقة."
        : e?.noFace ? "🙈 ما لقيتش وجه واضح في التصويرة."
        : "❌ صار مشكل: " + m.slice(0, 160);
      await db.put("jobs", job); haptic("error");
      if (fg()) { progEnd(); toast(job.error); if (isQuota(m) && !token) openSet(); }
    }
  } finally {
    document.removeEventListener("visibilitychange", holdScreen); wake?.release().catch(() => {}); wake = null;
    if (draftCtx && draftCtx.state !== "closed") draftCtx.close().catch(() => {});
    if (busy.running === job.id) { busy.running = null; busy.live = null; }
    if (busy.fg === job.id) busy.fg = false;
    busy.abort = null; refresh(); renderOutbox();
  }
}

// ---------------- 🪶 light: the server makes the whole video ----------------
const srvLive = {};
// a smaller photo is enough for the engine and uploads faster (no face model on the phone: the server finds the face)
async function smallPhoto(f) {
  try {
    const b = await createImageBitmap(f, { imageOrientation: "from-image" }), k = Math.min(1, 1280 / Math.max(b.width, b.height));
    if (k === 1 && /jpe?g|png/.test(f.type)) { b.close?.(); return f; }
    const c = document.createElement("canvas"); c.width = Math.round(b.width * k); c.height = Math.round(b.height * k);
    c.getContext("2d").drawImage(b, 0, 0, c.width, c.height); b.close?.();
    const out = await new Promise(r => c.toBlob(r, "image/jpeg", 0.9)); c.width = c.height = 0;
    return out ? new File([out], "photo.jpg", { type: "image/jpeg" }) : f;
  } catch { return f; }
}
async function handToServer(job) {
  const S = await import("./js/server.js");
  busy.running = job.id; job.status = "running"; await db.put("jobs", job); srvLive[job.id] = job.mode === "cap" ? (job.again ? "📤 نبعثو الكتابة المصلّحة..." : "📤 نبعثو الفيديو لسرفارك...") : job.mode === "enh" ? "📤 نبعثوها لسرفارك..." : job.mode === "sync" ? "📤 نبعثو الفيديو والصوت لسرفارك..." : "📤 نبعثو التصويرة والصوت لسرفارك..."; renderOutbox();
  try {
    const M = MODES[job.mode];
    job.tg = srvTg();
    const cap = `✅ ${M.e} ${M.name} · 🖥️ تعمل على سرفارك · تصويرة تحيا`;
    job.srvId = job.mode === "voice" ? await S.startVoice(job.files.audio, { tg: job.tg, caption: cap })
      : job.mode === "cap" ? (job.again ? await S.capAgain(job.again.id, job.again.lines, { tg: job.tg })
        : await S.startCap(job.files.video, { tg: job.tg, caption: cap, style: job.style || "tiktok", zoom: !!job.zoom, title: job.title || "" }))
      : job.mode === "enh" ? await S.startEnh(job.files.video, { tg: job.tg, caption: cap, size: job.size || "4k", look: job.look || "natural", wm: job.wm || "" })
      : job.mode === "sync" ? await S.startSync(job.files.video, job.files.audio, { tg: job.tg, caption: cap, myvoice: !!job.myvoice })
      : await S.start(await smallPhoto(job.files.img), job.files.audio, { tg: job.tg, caption: cap, myvoice: !!job.myvoice });
    job.status = "server"; job.srvAt = Date.now(); job.error = null; await db.put("jobs", job);
    srvLive[job.id] = "🖥️ وصلت لسرفارك" + (job.tg ? " · تنجم تسكّر، الفيديو يجيك في Telegram" : "");
  } catch (e) {
    const m = String(e?.message || e); logErr("server", m);
    if (e?.status === 428) { localStorage.removeItem("consent"); openGuide(); }
    job.status = /fetch|network|Failed/i.test(m) ? "queued" : "failed";
    job.error = job.status === "queued" ? null : "🖥️ سرفارك ما قبلهاش: " + m.slice(0, 120);
    await db.put("jobs", job); delete srvLive[job.id];
    toast(job.status === "queued" ? "🖥️ سرفارك ما جاوبش (ينجم يكون راقد ويفيق). الخدمة محفوظة، اضغط ▶️ بعد دقيقة." : job.error); haptic("warning");
    busy.running = null; renderOutbox(); return "stop";
  }
  busy.running = null; renderOutbox(); srvPoll();
}
// the phone only asks now and then how far the server is, and only while the app is on the screen
let pollT = null, polling = false, pollAgain = false;
// 3.3.1: one check at a time. Two at once (the app coming back on screen while the timer fires) fetched the same
// finished video twice and sent it twice to Telegram.
async function srvPoll() {
  if (polling) { pollAgain = true; return; }
  polling = true;
  try { await srvPollOnce(); } finally {
    polling = false;
    if (pollAgain) { pollAgain = false; setTimeout(srvPoll, 1500); }
  }
}
async function srvPollOnce() {
  clearTimeout(pollT); pollT = null;
  const mine = (await db.all("jobs").catch(() => [])).filter(j => j.status === "server");
  if (!mine.length) return;
  if (document.hidden || !navigator.onLine) return; // starts again when the app comes back
  const S = await import("./js/server.js");
  for (const j of mine) {
    let s;
    try { s = await S.status(j.srvId); } catch (e) { srvLive[j.id] = "🖥️ سرفارك ما جاوبش توّا، نعاودو نسألو بعد شوية"; continue; }
    if (s.watch && !j.watch && /^\/watch\/[\w-]+\/[0-9a-f]+$/.test(s.watch)) { j.watch = botUrl() + s.watch; await db.put("jobs", j); renderOutbox(); }
    if (s.state === "queued") srvLive[j.id] = s.ahead ? `⏳ في الصف متاع سرفارك (${s.ahead} قبلك)` : "⏳ سرفارك يحضّر...";
    else if (s.state === "working") srvLive[j.id] = `🖥️ سرفارك يخدم ${Math.round((s.progress || 0) * 100)}% · ${Math.round((s.seconds || 0) / 60)} دق`
      + (s.tries > 1 ? ` · 🤖 نسخة ${s.try} من ${s.tries}` : "") + (j.tg ? " · تنجم تسكّر، يجيك في Telegram" : "");
    else if (s.state === "done" && s.sending) srvLive[j.id] = "📨 Rabyebot يبعثلك فيه توّا...";
    else if (s.state === "gone") {
      j.status = "failed"; j.error = "🖥️ سرفارك تعاود شعل ونسى الخدمة. اضغط 🔁 عاود."; j.srvId = null; j.srv = true; await db.put("jobs", j); delete srvLive[j.id];
    } else if (s.state === "failed") {
      j.status = "failed"; j.error = "🖥️ سرفارك ما كمّلهاش: " + String(s.error || "").slice(0, 120); j.srvId = null; j.srv = true; await db.put("jobs", j); delete srvLive[j.id];
      logErr("server", s.error || "failed");
    } else if (s.state === "done") {
      try {
        const blob = await S.video(j.srvId), M = MODES[j.mode];
        const rv = s.review || {};
        const rec = { id: db.uid(), mode: j.mode, provider: "🖥️ سرفارك" + (rv.score != null ? " + 🤖 العون الذكي" : ""), created: Date.now(), blob, mime: blob.type || "video/mp4", kind: /^image\//.test(blob.type || "") ? "image" : "video",
          score: rv.score != null ? Math.round(rv.score * 10) : undefined, notes: [rv.note, rv.tries > 1 ? `🔁 العون عمل ${rv.tries} نسخ وخلّالك الأحلى` : ""].filter(Boolean),
          secs: Math.round((Date.now() - (j.srvAt || j.created)) / 1000), thumb: j.thumb, sentTg: s.sent ? Date.now() : null,
          remoteUrl: s.dl ? (await import("./js/server.js")).base_() + s.dl : null, // a link Telegram can download from
          caps: Array.isArray(s.caps) ? s.caps : undefined, srvId: Array.isArray(s.caps) ? j.srvId : undefined, // ✍️ 3.5: to correct the words
          warn: s.send_error && !/unreachable/.test(s.send_error) ? ["📨 Rabyebot ما بعثوش: " + s.send_error] : [] };
        try { await db.put("results", rec); }
        catch (e) {                    // 3.8.1: no room left in the app's storage (a big 4K video): straight to the phone instead
          logErr("save-result", e?.name + " " + (e?.message || ""));
          const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
          a.download = `taswira-${j.mode}-${Date.now()}.${/^image\//.test(blob.type || "") ? "jpg" : "mp4"}`;
          document.body.append(a); a.click(); a.remove();
          await db.del("jobs", j.id); delete srvLive[j.id]; haptic("success");
          toast(`✅ كمل «${M.name}». ما بقاتش بلاصة في التطبيق، فتنزّل لتلفونك مباشرة (شوف التنزيلات).`);
          continue;
        }
        await db.del("jobs", j.id); delete srvLive[j.id]; updateCount(); haptic("success");
        if (s.send_error && /unreachable/.test(s.send_error)) localStorage.setItem("server_tg", "0");
        if (!s.sent) { autoSave(rec); if (srvTg() && botReady(rec)) sendToBot(rec, { quiet: true }); }
        toast(`✅ كمل «${M.name}» على سرفارك${s.sent ? " وبعثهولك Rabyebot في Telegram" : rec.remoteUrl ? " ⬇️ يتنزّل لتلفونك" : ""}. تلقاه في 🗂️`, () => openViewer(rec.id));
      } catch (e) { srvLive[j.id] = "⬇️ الفيديو حاضر في سرفارك، نجيبوه بعد شوية"; logErr("get-result", e?.name + " " + (e?.message || "")); }
    }
  }
  renderOutbox();
  if ((await db.all("jobs").catch(() => [])).some(j => j.status === "server")) pollT = setTimeout(srvPoll, 20000);
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) srvPoll(); });

// the quiet progress card is redrawn at most once a second
let liveTimer = null;
function liveTick() { if (!liveTimer) liveTimer = setTimeout(() => { liveTimer = null; renderOutbox(); }, 1000); }

// ---------------- 📨 Rabyebot sends the finished video ----------------
// The app can't post to a chat; Rabyebot can, from a small server the person runs on Hugging Face (server/), where
// the bot key stays. The server checks Telegram's signature on the Mini App data and sends only to that person.
const BOT_MAX = 50 * 1024 * 1024;
// 3.2: the app's own server is built in (anyone can use it, no setup); a different one can still be set in ⚙️
const DEFAULT_BOT = "https://rabye-taswira-bot.hf.space";
const botUrl = () => ((localStorage.getItem("bot_url") || "").trim() || DEFAULT_BOT).replace(/\/+$/, "");
const okUrl = u => /^https:\/\//.test(u) || /^http:\/\/localhost(:\d+)?$/.test(u); // localhost only for testing
const botOn = () => localStorage.getItem("bot_on") === "1" && okUrl(botUrl());
function botReady(rec) { return !!(botUrl() && tg()?.initData && rec?.blob && rec.kind === "video" && rec.blob.size <= BOT_MAX); }
async function sendToBot(rec, { quiet = false } = {}) {
  const T = tg();
  if (!T?.initData) { if (!quiet) toast("📨 هذي تخدم كان كي يكون التطبيق محلول من Rabyebot"); return false; }
  if (!botUrl()) { if (!quiet) toast("📨 حطّ رابط سيرفر البوت في ⚙️ قبل"); return false; }
  if (!rec?.blob) return false;
  if (rec.blob.size > BOT_MAX) { toast("📨 الفيديو فوق 50 MB، البوت ما ينجمش يبعثو. نزّلو من ⬇️"); return false; }
  const M = MODES[rec.mode] || MODES.talk;
  const fd = new FormData();
  fd.append("init_data", T.initData);
  fd.append("caption", `✅ ${M.e} ${M.name}${rec.score != null ? " · ⭐ " + rec.score + "/100" : ""} · تصويرة تحيا`);
  fd.append("video", rec.blob, (rec.mime || "").includes("webm") ? "taswira.webm" : "taswira.mp4");
  try {
    const r = await fetch(botUrl() + "/send", { method: "POST", body: fd });
    if (!r.ok) {
      const d = await r.json().catch(() => ({}));
      const why = { 401: "التطبيق لازمو يتحلّ من جديد من Rabyebot", 403: "السيرفر ما قبلش (شوف ALLOWED_USERS)", 413: "الفيديو كبير برشا", 429: "برشا فيديوات في ساعة، استنى شوية", 503: d.detail === "the bot bridge is not set up" ? "جسر البوت (Cloudflare) مازال ما خدمش" : "مفتاح البوت مازال ما تحطّش في السيرفر" }[r.status] || (d.detail || r.status);
      throw new Error(why);
    }
    const ok = await r.json().catch(() => ({}));
    rec.sentTg = Date.now(); if (rec.id) await db.put("results", rec).catch(() => {});
    haptic("success"); toast(ok.queued ? "📨 Rabyebot يبعثلك الفيديو في Telegram، في دقيقة على أقصى تقدير" : "📨 Rabyebot بعثلك الفيديو في Telegram");
    return true;
  } catch (e) {
    const m = String(e?.message || e); logErr("bot", m);
    toast("📨 ما وصلش للبوت: " + (/fetch|network/i.test(m) ? "السيرفر ما جاوبش (ينجم يكون راقد، عاود بعد دقيقة)" : m)); haptic("warning");
    return false;
  }
}
$("botUrl").value = localStorage.getItem("bot_url") || "";
$("botOn").checked = localStorage.getItem("bot_on") === "1";
$("botUrl").onchange = () => { const v = $("botUrl").value.trim(); if (v && !okUrl(v)) { toast("📨 الرابط لازم يبدا بـ https://"); return; } localStorage.setItem("bot_url", v); toast("📨 تسجّل"); };
$("srvLight").checked = localStorage.getItem("srv_light") !== "0";
$("srvLight").onchange = () => { localStorage.setItem("srv_light", $("srvLight").checked ? "1" : "0"); haptic(); };
$("botOn").onchange = () => { localStorage.setItem("bot_on", $("botOn").checked ? "1" : "0"); haptic(); };
$("botTest").onclick = async () => {
  haptic(); const u = botUrl(); if (!u) return ($("botState").textContent = "حطّ الرابط متاع السيرفر قبل");
  $("botState").textContent = "نثبّتو...";
  try {
    const r = await fetch(u + "/", { cache: "no-store" }); const j = await r.json();
    localStorage.setItem("server_engine", j.engine ? "1" : "0"); localStorage.setItem("server_enh", j.enhance ? "1" : "0");
    if ("lipsync" in j) localStorage.setItem("server_lipsync", j.lipsync ? "1" : "0");
    if (typeof j.telegram === "boolean") localStorage.setItem("server_tg", j.telegram ? "1" : "0");
    $("botState").textContent = (j.ok ? "✅ السيرفر يخدم ومفتاح البوت محطوط." : "⚠️ السيرفر يخدم أما مفتاح البوت (BOT_TOKEN) مازال ما تحطّش.")
      + (j.engine ? " 🖥️ محرّك الفيديو موجود." + (localStorage.getItem("srv_light") !== "0" ? " 🪶 الفيديو يتعمل الكل في سرفارك، والتلفون يرتاح." : " كي يوفى الـ GPU البلاش، الفيديو يتعمل هوني.") : j.ok ? " محرّك الفيديو مازال موش مركّب (بدّل الـ Dockerfile بالجديد)." : "")
      + (j.engine && "agent" in j ? (j.agent ? " 🤖 العون الذكي يتفرّج في كل فيديو." : " 🤖 العون الذكي مطفي في سرفارك (يلزمو مفتاح Gemini).") : "")
      + (j.chat ? " 💬 Rabyebot يجاوب ويعمل الفيديو من وسط Telegram." : "")
      + (j.telegram === false ? " ⚠️ جسر البوت (Cloudflare) مازال ما كلّمش سرفارك: الفيديو يتنزّل لتلفونك من التطبيق، والشات يخدم كي يتركّب الجسر." : "")
      + (tg()?.initData ? "" : " (التجربة الكاملة تصير من داخل Rabyebot)");
  } catch { $("botState").textContent = "❌ السيرفر ما جاوبش. ثبّت في الرابط، ولا استنى دقيقة كان راقد."; }
};
$("rBot").onclick = () => sendToBot(current);
// ⬇️ the finished video goes straight to the phone (on unless turned off in ⚙️)
const autoOn = () => localStorage.getItem("auto_save") !== "0";
function autoSave(rec) {
  if (!autoOn() || !rec || (rec.kind !== "video" && rec.kind !== "model" && rec.kind !== "image")) return;
  const t = tg();
  // inside Telegram only a video with a web address can be saved; one made on the phone needs Chrome or the bot
  if (t && !rec.remoteUrl) { if (!botOn()) toast("ℹ️ الفيديو هذا تعمل على التلفون، وTelegram ما يخلّيش يتنزّل وحدو. اضغط ⬇️ نزّل في Chrome، ولا شعّل 📨 Rabyebot في ⚙️."); return; }
  setTimeout(() => saveRec(rec), 600);
}
$("autoSave").checked = autoOn();
$("autoSave").onchange = () => { localStorage.setItem("auto_save", $("autoSave").checked ? "1" : "0"); haptic(); };
$("vBot").onclick = () => sendToBot(viewing);

$("pCancel").onclick = () => { haptic(); busy.abort?.abort(); };
$("pBg").onclick = () => {
  busy.fg = false; progEnd(); refresh();
  toast("👍 تكمّل وحدها. خلّي التطبيق محلول، ونقلّك كي تكمل.");
};

const thumbUrls = [];
async function renderOutbox() {
  const jobs = (await db.all("jobs").catch(() => [])).filter(j => !(j.id === busy.fg && j.status === "running"));
  $("outbox").classList.toggle("hidden", !jobs.length);
  if (!jobs.length) return;
  $("outboxHint").textContent = navigator.onLine ? "" : "تتبعث وحدها كي ترجع الكونكسيون";
  $("jobs").innerHTML = "";
  for (const u of thumbUrls.splice(0)) URL.revokeObjectURL(u);
  for (const j of jobs) {
    const M = MODES[j.mode], d = document.createElement("div"); d.className = "job";
    const live = j.status === "running" && busy.running === j.id ? busy.live : null;
    const st = j.status === "server" ? (srvLive[j.id] || "🖥️ سرفارك يخدم" + (j.tg ? " · تنجم تسكّر، الفيديو يجيك في Telegram" : " · تنجم تسكّر، يتنزّل كي تحلّ التطبيق")) : live ? `🔄 ${live.now || "يخدم..."}` : j.status === "running" ? "⏳ يخدم توّا..." : (j.status === "failed" || j.status === "paused") ? (j.error || "❌ ما خدمتش") : busy.held && navigator.onLine ? "⏸️ تستنّاك: اضغط ▶️ توّا" : "📥 تستنى الكونكسيون";
    d.innerHTML = `<img alt=""><div><b>${M.name}</b><small></small><ul class="wins"></ul></div>`;
    if (j.thumb) { const u = URL.createObjectURL(j.thumb); thumbUrls.push(u); d.querySelector("img").src = u; }
    d.querySelector("small").textContent = st;
    // what it achieved so far, newest first: the person sees the work without waiting on a screen
    if (live) {
      const items = [live.best != null ? `⭐ أحسن نسخة لحدّ توّا: ${live.best}/100 · ⏱️ ${fmtSec((Date.now() - live.t0) / 1000)}` : `⏱️ ${fmtSec((Date.now() - live.t0) / 1000)}`, ...live.wins.slice(-3).reverse()];
      d.querySelector(".wins").replaceChildren(...items.map(t => { const li = document.createElement("li"); li.textContent = t; return li; }));
    }
    if (j.status === "server") {
      const x = document.createElement("button"); x.className = "pill ghost"; x.textContent = "✖️";
      x.onclick = async () => { (await import("./js/server.js")).cancel(j.srvId); await db.del("jobs", j.id); delete srvLive[j.id]; renderOutbox(); toast("✖️ بطّلناها"); };
      if (j.watch) {
        const w = document.createElement("button"); w.className = "pill"; w.textContent = "👀 المراحل";
        w.onclick = () => { haptic(); const t = tg(); t?.openLink ? t.openLink(j.watch) : window.open(j.watch, "_blank"); };
        d.append(w);
      }
      d.append(x);
    } else if (j.status !== "running") {
      const retry = document.createElement("button"); retry.className = "pill ghost"; retry.textContent = j.status === "failed" || j.status === "paused" ? "🔁 عاود" : "▶️ توّا";
      const go = async () => { j.status = "queued"; j.error = null; await db.put("jobs", j); busy.fg = j.id; processQueue(); };
      retry.onclick = async () => {
        if (!navigator.onLine) return toast("📴 ما ثماش كونكسيون توّا");
        const back = MODES[j.mode].remote ? gpuBack() : 0;
        if (back && j.mode === "talk" && srvOn()) { j.quality = "best"; return go(); }
        if (back) return toast(`⏳ الـ GPU البلاش يرجع ${fmtAt(back)}. اضغط هوني كان تحب تجرّب على كل حال.`, () => { localStorage.removeItem("gpu_back"); go(); });
        go();
      };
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
async function runLite({ audioCtx: given, label } = {}) {
  if (busy.fg) return;
  // made right on the tap, so the phone lets the voice play into the recording
  const audioCtx = given || newAudioCtx();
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
    const rec = { id: db.uid(), mode: "lite", provider: label || "على التلفون", created: Date.now(), blob: out.blob, mime: out.mime, kind: "video",
      secs: Math.round((Date.now() - t0) / 1000), thumb: await thumbOf(files.img, "img") };
    await db.put("results", rec); updateCount(); haptic("success");
    progEnd(); showResult(rec);
    autoSave(rec);
    if (botOn() && botReady(rec)) sendToBot(rec, { quiet: true });
  } catch (e) {
    if (!e?.cancelled) logErr("lite", e?.message || e);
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
  if (rec.kind === "image") { const im = document.createElement("img"); im.src = url; im.alt = ""; return im; }
  const v = document.createElement("video");
  Object.assign(v, { src: url, controls: true, playsInline: true, loop: true }); v.setAttribute("playsinline", "");
  return v;
}
const ext = rec => rec.kind === "model" ? "glb" : rec.kind === "image" ? "jpg" : /webm/.test(rec.mime) ? "webm" : /^audio\//.test(rec.mime || "") ? "m4a" : "mp4";
// 3.3: every saved file says its day, its time (the phone's own clock) and its number: taswira_2026-12-23_01-24_n7.mp4
function recNum(rec) {
  const nums = JSON.parse(localStorage.getItem("nums") || "{}");
  const key = rec.id || rec.created; if (!nums[key]) { const n = +(localStorage.getItem("num_last") || 0) + 1; localStorage.setItem("num_last", n); nums[key] = n; localStorage.setItem("nums", JSON.stringify(nums)); }
  return nums[key];
}
const fname = rec => { const d = new Date(rec.created || Date.now()), z = v => String(v).padStart(2, "0");
  return `taswira_${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}_${z(d.getHours())}-${z(d.getMinutes())}_n${recNum(rec)}.${ext(rec)}`; };

function renderLog(rec, el) {
  const ol = el.querySelector("ol"); ol.replaceChildren();
  for (const x of rec.log || []) {
    const li = document.createElement("li"), sm = document.createElement("small");
    li.textContent = `${x.state === "fail" ? "✕ " : x.state === "skip" ? "– " : ""}${x.label}${x.score != null ? " · ⭐ " + x.score : ""}`;
    sm.textContent = x.note; if (x.note) li.append(sm); ol.append(li);
  }
  el.classList.toggle("hidden", !(rec.log || []).length); el.open = false;
}
const scoreClass = n => n >= 75 ? "score" : n >= 55 ? "score mid" : "score low";
// the winner and the other versions the models made, with their scores; tap one to watch it
function renderCands(rec, box, media, onPick) {
  const list = rec.score != null ? [{ label: rec.provider, score: rec.score, notes: rec.notes || [], blob: rec.blob, mime: rec.mime, url: rec.remoteUrl, win: true }, ...(rec.alts || [])] : [];
  box.classList.toggle("hidden", list.length < 2 && rec.score == null);
  box.replaceChildren();
  list.forEach((c, i) => {
    const b = document.createElement("button"); if (i === 0) b.className = "on";
    const d = document.createElement("div"), t = document.createElement("b"), n = document.createElement("small");
    t.textContent = (c.win ? "🏆 " : "") + c.label; n.textContent = c.notes?.length ? c.notes.join("، ") : (c.win ? "الأحلى بين النسخ" : "نسخة أخرى");
    d.append(t, n);
    const sc = document.createElement("span"); sc.className = scoreClass(c.score); sc.textContent = c.score + "/100";
    b.append(d, sc);
    b.onclick = async () => {
      haptic(); box.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
      const view = { ...rec, blob: c.blob, mime: c.mime, remoteUrl: c.url, provider: c.label, kind: "video" };
      const el = await mediaEl(view); media.replaceChildren(el); el.play?.().catch(() => {}); onPick(view);
    };
    box.append(b);
  });
}

let current = null;
async function showResult(rec) {
  current = rec;
  const M = MODES[rec.mode];
  $("rTitle").textContent = `${M.name} كمل!`;
  $("rWho").textContent = `${rec.score != null ? "⭐ " + rec.score + "/100 · " : ""}${rec.provider} · ${fmtSec(rec.secs || 0)}`;
  const el = await mediaEl(rec); $("rMedia").replaceChildren(el);
  renderCands(rec, $("rCands"), $("rMedia"), v => { current = v; });
  renderLog(rec, $("rLog"));
  $("rWarn").textContent = (rec.warn || []).join(" "); $("rWarn").classList.toggle("hidden", !rec.warn?.length);
  if (el.play) el.play()?.catch(() => {});
  $("result").classList.remove("hidden"); $("form").classList.add("hidden"); $("dock").classList.add("hidden");
  tgNote(rec, $("rTgNote"));
  $("rBot").classList.toggle("hidden", !botReady(rec));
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
  if (!list.length) { g.innerHTML = `<p class="empty" style="grid-column:1/-1">ما عملت حتى شي مازال.<br>اختار وضع واضغط «ابدا».</p>`; return; }
  for (const r of list) {
    const M = MODES[r.mode] || MODES.talk, b = document.createElement("button"); b.className = "tile";
    b.innerHTML = `<img alt=""><em>${ico(M.ic)}</em><span></span>`;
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
  $("vTitle").textContent = M.name;
  $("vMeta").textContent = `${r.score != null ? "⭐ " + r.score + "/100 · " : ""}${r.provider || ""} · ${new Date(r.created).toLocaleString("ar-TN")} · ${r.blob ? (r.blob.size / 1e6).toFixed(1) + " MB" : "رابط"}`;
  const el = await mediaEl(r); $("vMedia").replaceChildren(el);
  renderCands(r, $("vCands"), $("vMedia"), v => { viewing = { ...v, id: r.id }; });
  renderLog(r, $("vLog"));
  $("vBot").classList.toggle("hidden", !botReady(r));
  $("vCap").classList.toggle("hidden", !(r.caps && r.srvId)); $("vCapEdit").classList.add("hidden");
  openSheet("viewSheet"); if (el.play) el.play()?.catch(() => {});
}
$("vSave").onclick = () => saveRec(viewing);
// ✍️ 3.5: correct the words of a captions video: drawn again on the server with the same times (quick, no new hearing)
$("vCap").onclick = () => {
  if (!viewing?.caps) return;
  haptic(); $("vCapText").value = viewing.caps.join("\n"); $("vCapEdit").classList.remove("hidden");
  $("vCapText").focus(); $("vCapEdit").scrollIntoView({ behavior: "smooth", block: "center" });
};
$("vCapGo").onclick = async () => {
  const lines = $("vCapText").value.split("\n").map(x => x.trim()).filter(Boolean);
  if (!viewing?.srvId || !lines.length) return;
  haptic("medium");
  const job = { id: db.uid(), mode: "cap", created: Date.now(), status: "queued", files: {}, quality: "fast", thumb: viewing.thumb,
                again: { id: viewing.srvId, lines } };
  await db.put("jobs", job); closeSheet();
  toast("✍️ نعاودو نكتبوه بكلامك. يكمل في ثواني.");
  busy.held = false;
  if (!busy.running) { busy.fg = false; processQueue(); } else renderOutbox();
};
$("vShare").onclick = () => shareRec(viewing);
$("vDel").onclick = async () => {
  if (!viewing || !(await ask("نمسحو هالفيديو من تلفونك؟"))) return;
  await db.del("results", viewing.id); viewing = null; closeSheet(); renderHistory(); updateCount(); toast("🗑️ تمسح");
};
$("openHist").onclick = () => { haptic(); openHist(); };

// ---------------- 📂 the videos kept on the server ----------------
// Every video the server finishes is kept in a private dataset on the person's own Hugging Face account, so it
// isn't lost when the server forgets it or restarts. Here they are listed with the ones being made now, to watch,
// download, make again or delete.
let histTab = null, mineT = null, keptOpen = null;
const vaultOn = () => okUrl(botUrl()) && hasId();
function openHist(tab) {
  const on = vaultOn() && !!meNow().owner;            // 3.2: the kept copies on the server are the owner's; everyone else's stay on their phone
  $("histTabs").classList.toggle("hidden", !on);
  setHistTab(on ? (tab || histTab || "srv") : "phone");
  openSheet("histSheet");
}
function setHistTab(t) {
  histTab = t;
  $("histTabs").querySelectorAll("button").forEach(b => b.classList.toggle("on", b.dataset.t === t));
  $("srvPane").classList.toggle("hidden", t !== "srv");
  $("phonePane").classList.toggle("hidden", t !== "phone");
  clearTimeout(mineT);
  if (t === "srv") loadMine(true); else renderHistory();
}
$("histTabs").querySelectorAll("button").forEach(b => b.onclick = () => { haptic(); setHistTab(b.dataset.t); });
const mineH = () => ({ "X-Init-Data": idData() });
const stateTxt = j => j.state === "queued" ? (j.ahead ? `⏳ في الصف (${j.ahead} قبلك)` : "⏳ يحضّر")
  : j.state === "working" ? (j.step || "🖥️ يخدم") : j.state === "done" ? "📂 كمل، قاعد يتحفظ في البلاصة المسكّرة"
  : "⚠️ ما كمّلش: " + (j.error || "");
async function loadMine(first) {
  clearTimeout(mineT);
  if (histTab !== "srv" || !$("histSheet").classList.contains("open") && !first) return;
  if (first && !$("srvGrid").children.length) $("srvGrid").innerHTML = `<p class="empty2">⏳ نجيبو خدماتك من سرفارك...</p>`;
  let d;
  try {
    const r = await fetch(botUrl() + "/mine", { headers: mineH(), cache: "no-store", signal: AbortSignal.timeout(30000) });
    d = await r.json();
    if (!r.ok) throw new Error(r.status === 401 ? "حلّ التطبيق من جديد من Rabyebot" : d.detail || "HTTP " + r.status);
  } catch (e) {
    $("srvNote").textContent = "⚠️ سرفارك ما جاوبش توّا (" + (e.message || e) + "). نعاودو بعد شوية.";
    mineT = setTimeout(loadMine, 15000); return;
  }
  renderMine(d);
  if (d.now.some(j => j.state !== "failed")) mineT = setTimeout(loadMine, 5000);
}
function renderMine(d) {
  const box = $("srvNow"); box.replaceChildren();
  for (const j of d.now) {
    const el = document.createElement("div"); el.className = "mjob" + (j.state === "failed" ? " bad" : "");
    const pct = j.state === "working" ? Math.round(j.progress * 100) : j.state === "done" ? 100 : 0;
    el.innerHTML = `<div class="t"><span></span><span class="p"></span></div><p class="s"></p><div class="bar2"><i></i></div><div class="row2"></div>`;
    el.querySelector(".t span").textContent = j.title;
    el.querySelector(".p").textContent = j.state === "working" ? pct + "%" : j.score != null ? "⭐ " + Math.round(j.score) + "/10" : "";
    el.querySelector(".s").textContent = stateTxt(j);
    el.querySelector(".bar2 i").style.width = pct + "%";
    const row = el.querySelector(".row2");
    const btn = (t, f) => { const b = document.createElement("button"); b.textContent = t; b.onclick = () => { haptic(); f(); }; row.append(b); };
    if (j.watch) btn("👀 المراحل", () => tg()?.openLink ? tg().openLink(j.watch) : open(j.watch, "_blank"));
    if (j.state === "queued" || j.state === "working") btn("✖️ بطّل", async () => {
      if (!(await ask("نبطّلو هالخدمة؟"))) return;
      await fetch(botUrl() + "/mine/" + j.id, { method: "DELETE", headers: mineH() }).catch(() => {});
      toast("✖️ بطّلناها"); loadMine();
    });
    if (j.state === "failed") btn("🗑️ نحّيها", async () => {
      await fetch(botUrl() + "/mine/" + j.id, { method: "DELETE", headers: mineH() }).catch(() => {}); loadMine();
    });
    if (!row.children.length) row.remove();
    box.append(el);
  }
  const v = d.vault || {};
  $("srvNote").textContent = v.copy === "on" ? `🔒 ${d.kept.length} فيديو في البلاصة المسكّرة متاعك على Hugging Face (taswira-videos). ما يشوفهم حد غيرك.`
    : "⚠️ البلاصة المسكّرة موش واصلة توّا (" + (v.copy || "") + "). الفيديوات تستنّى وتتحفظ كي ترجع.";
  const sig = JSON.stringify(d.kept.map(k => [k.id, k.score, k.thumb])) + d.now.length;
  if (sig === renderMine.sig) return; // the same videos: leave the grid alone, so a tap on it isn't lost
  renderMine.sig = sig;
  const g = $("srvGrid"); g.replaceChildren();
  if (!d.kept.length && !d.now.length) g.innerHTML = `<p class="empty2">ما فمّا حتى فيديو محفوظ مازال.<br>كل فيديو يكمل من توّا يتحفظ هوني وحدو.</p>`;
  for (const k of d.kept) {
    const b = document.createElement("button"); b.className = "tile" + (k.thumb ? "" : " noimg");
    b.innerHTML = (k.thumb ? `<img alt="" loading="lazy">` : `<b class="ph">${ico("film")}</b>`) + `<em>${ico("lips")}</em><span></span>`;
    if (k.thumb) b.querySelector("img").src = botUrl() + k.thumb;
    const name = k.title.replace(/^[^\p{L}]+/u, "").trim();          // the title without its leading emoji
    b.querySelector("span").textContent = `${name} · ${ago((k.finished || 0) * 1000)}`;
    if (k.score != null) { const sc = document.createElement("i"); sc.className = "sc"; sc.textContent = Math.round(k.score) + "/10"; b.append(sc); }
    b.onclick = () => openKept(k);
    g.append(b);
  }
}
function openKept(k) {
  keptOpen = k; haptic();
  $("kTitle").textContent = k.title;
  const when = new Date((k.finished || 0) * 1000).toLocaleString("ar-TN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  // each part in its own <bdi>, so numbers and "MB" keep their order inside the Arabic line
  $("kMeta").replaceChildren(...[k.score != null ? "⭐ " + Math.round(k.score) + "/10" : "", k.seconds ? fmtSec(k.seconds) : "",
    k.mb ? k.mb + " MB" : "", when, k.said ? "💬 " + k.said : ""].filter(Boolean).flatMap((t, i) => {
    const b = document.createElement("bdi"); b.textContent = t; return i ? [" · ", b] : [b]; }));
  const v = document.createElement("video"); v.controls = true; v.playsInline = true; v.preload = "metadata";
  if (k.thumb) v.poster = botUrl() + k.thumb;
  v.src = botUrl() + k.video;
  $("kMedia").replaceChildren(v);
  $("kAgain").classList.toggle("hidden", k.kind === "upload" || !(k.inputs || []).length);
  openSheet("srvSheet");
}
$("kSave").onclick = () => keptOpen && saveRec({ remoteUrl: botUrl() + keptOpen.video, mode: "talk", created: (keptOpen.finished || 0) * 1000, mime: (keptOpen.file || "").endsWith(".webm") ? "video/webm" : "video/mp4" });
$("kAgain").onclick = async () => {
  const k = keptOpen; if (!k || !(await ask("نعاودو هالفيديو من نفس الحاجات؟ القديم يقعد كيف ما هو."))) return;
  const fd = new FormData(); fd.append("init_data", idData()); fd.append("tg", localStorage.getItem("bot_on") === "1" ? "1" : "0");
  const r = await fetch(botUrl() + "/mine/" + k.id + "/again", { method: "POST", body: fd }).catch(() => null);
  const d = r && await r.json().catch(() => ({}));
  if (!r || !r.ok) { toast("⚠️ " + (r?.status === 429 ? "عندك خدمتين يستنّاو، استنّى يكملو" : r?.status === 410 ? "الحاجات اللي تعمل منهم ما تحفظوش" : (d?.detail || "سرفارك ما جاوبش"))); return; }
  toast("🔁 بدينا نعاودوه"); closeSheet(); setTimeout(() => loadMine(), 400);
};
$("kDel").onclick = async () => {
  const k = keptOpen; if (!k || !(await ask("نفسخو هالفيديو من البلاصة المسكّرة؟ ما يرجعش."))) return;
  const r = await fetch(botUrl() + "/mine/" + k.id, { method: "DELETE", headers: mineH() }).catch(() => null);
  if (!r || !r.ok) { toast("⚠️ ما تفسخش، عاود"); return; }
  keptOpen = null; renderMine.sig = ""; closeSheet(); toast("🗑️ تفسخ"); setTimeout(() => loadMine(), 400);
};
// Rabyebot's «📂 خدماتي» button opens the app straight on this list (and tells it where the server is the first time)
(() => {
  const q = new URLSearchParams(location.search);
  const srv = (q.get("srv") || "").replace(/\/+$/, "");
  if (srv && !localStorage.getItem("bot_url") && /^https:\/\/[a-z0-9-]+\.hf\.space$/.test(srv)) { localStorage.setItem("bot_url", srv); $("botUrl").value = srv; }
  if (q.get("open") === "mine") setTimeout(() => openHist("srv"), 300);
})();

// ---------------- 🏗️ the team: the dialogue box of the production and editing engine (2.24) ----------------
// Four agents on the server (🎬 the director, 🧠 the open agent, 🤖 Gemini, 📏 the measurer). He writes what he wants
// made or added; they talk it over here, live; what they propose waits for his «✅ موافق».
const TWHO = { owner: "👤 انت", director: "🎬 المخرج", open: "🧠 الـ agent المفتوح", gemini: "🤖 Gemini", measurer: "📏 القيّاس", team: "🤝 الفريق" };
const TST = { waiting: "⏳ يستنّى كلمتك", yes: "✅ وافقت", no: "❌ رفضت" };
const tesc = x => String(x ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
let teamT = null, teamSig = "", teamSent = 0;
function teamUI() {                                    // the team is the owner's
  const on = vaultOn() && !!meNow().owner;
  document.querySelector('#groups [data-g="sound"]')?.classList.toggle("hidden", !meNow().owner);
  if (!meNow().owner && mode === "voice") setMode("sync");
  $("openTeam").classList.toggle("hidden", !on);
  $("chatBar").classList.toggle("hidden", !on); document.body.classList.toggle("has-chat", on);
  if (on && !teamUI.peeked) { teamUI.peeked = true; peekTeam(); }
}
// 3.4: what the engine changed on its own since he last looked: a badge on the chat bar, a card in the chat
const seenAt = () => +(localStorage.getItem("team_seen") || 0);
function progNew(d) { return (d.progress || []).filter(e => e.t > seenAt()); }
function renderProg(d, force) {
  const all = d.progress || [], fresh = progNew(d), el = $("tProg");
  const show = fresh.length ? fresh.slice(-6) : force ? all.slice(-5) : [];
  el.classList.toggle("hidden", !show.length && !force);
  const when = t => new Date(t * 1000).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  el.innerHTML = `<h3>${fresh.length ? `📈 ${fresh.length} حاجات جديدة طوّروها من آخر مرّة` : "📈 آخر حاجات طوّروها"}</h3>` + (show.length
    ? `<ul>${show.slice().reverse().map(e => `<li>${e.t > seenAt() ? '<span class="new">جديد</span>' : ""}${tesc(e.text)}<small>${when(e.t)}</small></li>`).join("")}</ul>`
    : `<p class="small muted">مازالو ما بدّلو حتى شي وحدهم. كل فيديو تعملو يتعلّمو منو.</p>`);
  const b = $("cbNew"); b.textContent = fresh.length; b.classList.toggle("hidden", !fresh.length);
}
function markSeen(d) {                                  // he has seen them now: the badge goes, the card keeps its «جديد» until next time
  const t = Math.max(0, ...(d.progress || []).map(e => e.t)); if (t > seenAt()) localStorage.setItem("team_seen", String(t));
  $("cbNew").classList.add("hidden");
}
async function peekTeam() {                             // one quiet look when the app opens, for the badge
  try {
    const r = await fetch(botUrl() + "/team/chat", { headers: mineH(), cache: "no-store", signal: AbortSignal.timeout(20000) });
    if (r.ok) renderProg(await r.json(), false);
  } catch {}
}
// 3.4: the chat bar makes the work easier: short asks open the right tool at once, everything else goes to the team
const INTENTS = [                                       // matched on the text without its vowel marks (حسّن = حسن)
  { re: /^(حسن|4k|تلوين|لون|watermark|واترمارك|فسخ)/i, go: () => { setMode("enh"); toast("✨ حطّ التصويرة ولا الفيديو، واختار كيفاش، واضغط «ابدا»"); } },
  { re: /^(كتابة|كتابه|اكتب|ترجمة|ترجمه|سوتيتر|موشن|motion|subtitle|caption)/i, go: () => { setMode("cap"); toast("✍️ حطّ الفيديو، اختار الشكل، واضغط «ابدا»"); } },
  { re: /^(صوتي|بصوتي|voice)/i, go: () => { if (!meNow().owner) return toast("🎙️ «صوتي» لمولى التطبيق برك"); setMode("voice"); toast(meNow().voice ? "🎙️ حطّ أي صوت واضغط «ابدا»" : "🎙️ سجّل مرجع صوتك قبل، مرّة وحدة"); } },
  { re: /^(avatar|أفاتار|افاتار|الافاتار|الأفاتار)/i, go: () => { setMode("avatar"); toast("🧑 الـ avatar متاعك: ابعث صوت برك وهو يحكي بيه"); } },
  { re: /^(lip|ليب|فيديو يحكي|ركب الصوت|صوت جديد|فيديو بصوت)/i, go: () => { setMode("sync"); toast("👄 حطّ الفيديو والصوت واضغط «ابدا»"); } },
  { re: /^(تصويرة تحكي|صورة تحكي|يحكي)$/i, go: () => { setMode("talk"); toast("🗣️ حطّ التصويرة والصوت واضغط «ابدا»"); } },
  { re: /^(خدماتي|فيديوهاتي|فيديواتي|فيديوات|الفيديوهات)$/i, go: () => openHist() },
];
const PROG_RE = /^(شنو+ة?|شنية|اش|آش|وريني|قلي)?\s*(طور|تعلم|عملتو|زدتو|الجديد|جديد|التطور|التقدم)/i;
const bare = t => t.replace(/[\u064B-\u0652\u0640]/g, "").replace(/[؟?!.،]+$/g, "").trim();
function chatIntent(text) {
  const t = bare(text);
  if (t.length <= 30) for (const it of INTENTS) if (it.re.test(t)) { closeAll().then(it.go); haptic("success"); return true; }
  if (t.length <= 40 && PROG_RE.test(t)) { openTeamSheet(true); return true; }
  return false;
}
function closeAll() {
  return new Promise(res => {
    const step = () => { if (!stack.length) return res(); addEventListener("popstate", () => setTimeout(step, 0), { once: true }); history.back(); };
    step();
  });
}
function openTeamSheet(prog) {
  if (!$("teamSheet").classList.contains("open")) openSheet("teamSheet");
  teamSig = ""; teamProg = !!prog; loadTeam();
}
let teamProg = false;
function renderTeam(d) {
  $("tRoster").innerHTML = (d.team || []).map(a => `<div class="who ${a.on ? "" : "off"}"><b>${tesc(a.icon)} ${tesc(a.name)}<span class="dot"></span></b>` +
    `<small>${tesc(a.job)}</small><small>🧩 ${tesc(a.brain)}</small></div>`).join("");
  const t = $("tTalk"), atEnd = t.scrollHeight - t.scrollTop - t.clientHeight < 40;
  t.innerHTML = (d.talk || []).map(m => `<div class="tmsg ${m.who === "owner" ? "owner" : ""}"><span class="n">${tesc(TWHO[m.who] || m.who)}` +
    `${m.video ? " · 🎬 على فيديو" : ""}</span>${tesc(m.text)}</div>`).join("") || `<p class="small muted">اكتبلهم أوّل كلمة تحت.</p>`;
  if (atEnd) t.scrollTop = t.scrollHeight;
  $("tTyping").textContent = !d.busy ? "" : d.thinking === "⏳ الفيديو" ? "⏳ يستنّاو الفيديو يوفى باش ما يبطّوهش، ومبعد يكمّلو الحديث"
    : d.thinking ? `⏳ ${d.thinking} يخمّم… (${d.thinking_s} ثانية)` : "⏳ الفريق قاعد يتناقش…";
  $("tSend").disabled = !!d.busy;
  $("tMeet").disabled = !!d.busy;
  $("tNext").textContent = d.next_meeting ? "🟢 يتلاقاو وحدهم كل شويّة ويتعلّمو من الفيديوات. الجلسة الجاية: "
    + (d.next_meeting * 1000 <= Date.now() ? "كي يرتاح السرفار" : new Date(d.next_meeting * 1000).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })) : "";
  $("tProps").innerHTML = (d.proposals || []).map(p => `<div class="prop ${p.state}"><b>${ico(p.kind === "setting" ? "gear" : p.kind === "video" ? "film" : "cube")} اقتراح ${p.n}: ${tesc(p.label)}</b>` +
    (p.why ? `<div class="why">${tesc(p.why)}</div>` : "") + (p.how ? `<div class="why">${tesc(p.how)}</div>` : "") +
    (p.state === "waiting" ? `<div class="row"><button class="btn sm" data-n="${p.n}" data-y="1">${ico("check")} موافق</button><button class="btn sm ghost" data-n="${p.n}" data-y="0">${ico("x")} لا</button></div>`
      : `<div class="why">${TST[p.state] || ""}</div>`) + `</div>`).join("");
  $("tProps").querySelectorAll("button").forEach(b => b.onclick = () => teamAnswer(b.dataset.n, b.dataset.y, b));
  renderProg(d, teamProg); markSeen(d);
}
async function loadTeam() {
  clearTimeout(teamT);
  if (!$("teamSheet").classList.contains("open")) return;
  let d = null;
  try {
    const r = await fetch(botUrl() + "/team/chat", { headers: mineH(), cache: "no-store", signal: AbortSignal.timeout(30000) });
    d = await r.json();
    if (!r.ok) throw new Error(r.status === 401 ? "حلّ التطبيق من جديد من Rabyebot" : d.detail || "HTTP " + r.status);
    const k = JSON.stringify(d); if (k !== teamSig) { teamSig = k; renderTeam(d); }
  } catch (e) { $("tTyping").textContent = "⚠️ ما نجّمتش نوصل للفريق: " + e.message; logErr("team", e.message); }
  teamT = setTimeout(loadTeam, d?.busy || Date.now() - teamSent < 8000 ? 2500 : 12000);
}
async function teamAnswer(n, y, b) {
  b.disabled = true; haptic();
  const fd = new FormData(); fd.append("init_data", idData()); fd.append("n", n); fd.append("yes", y);
  try { const r = await fetch(botUrl() + "/team/answer", { method: "POST", body: fd }); const j = await r.json(); toast(j.reply || "✅"); }
  catch { b.disabled = false; toast("⚠️ ما وصلش، عاود"); }
  teamSig = ""; loadTeam();
}
$("openTeam").onclick = () => {
  haptic();
  if (!vaultOn()) { toast("🏗️ الفريق يخدم كي يكون التطبيق محلول من Rabyebot وسرفارك مركّب"); return; }
  openTeamSheet(false);
};
$("cbOpen").onclick = () => { haptic(); openTeamSheet(!$("cbNew").classList.contains("hidden")); };
async function cbGo() {
  const text = $("cbSay").value.trim();
  if (!text) { $("cbOpen").click(); return; }
  if (chatIntent(text)) { $("cbSay").value = ""; return; }
  openTeamSheet(false); $("tSay").value = text; $("cbSay").value = ""; $("tSend").click();
}
$("cbSend").onclick = () => { haptic(); cbGo(); };
$("cbSay").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); cbGo(); } });
$("tChips").querySelectorAll("[data-q]").forEach(b => b.onclick = () => {
  haptic(); const q = b.dataset.q;
  if (q === "prog") { teamProg = true; teamSig = ""; loadTeam(); return; }
  closeAll().then(() => {
    if (q === "mine") openHist(); else { setMode(q); toast(q === "avatar" ? "🧑 ابعث صوت برك والـ avatar يحكي بيه" : q === "cap" ? "✍️ حطّ الفيديو، اختار الشكل، واضغط «ابدا»" : "حطّ الملفات واضغط «ابدا»"); }
  });
});
$("tSend").onclick = async () => {
  const text = $("tSay").value.trim(); if (!text) return;
  if (chatIntent(text)) { $("tSay").value = ""; return; }
  $("tSend").disabled = true; haptic();
  const fd = new FormData(); fd.append("init_data", idData()); fd.append("text", text);
  try {
    const r = await fetch(botUrl() + "/team/chat", { method: "POST", body: fd });
    if (r.ok) { $("tSay").value = ""; teamSent = Date.now(); $("tTyping").textContent = "⏳ وصل كلامك، الفريق بدا يتناقش…"; }
    else $("tTyping").textContent = r.status === 409 ? "⏳ الفريق يتناقش على حاجة أخرى، عاود بعد دقيقة." : "⚠️ ما وصلش، عاود.";
  } catch { $("tTyping").textContent = "⚠️ ما وصلش، عاود."; }
  $("tSend").disabled = false; teamSig = ""; loadTeam();
};
$("tMeet").onclick = async () => {
  haptic(); $("tMeet").disabled = true;
  const fd = new FormData(); fd.append("init_data", idData());
  try { const r = await fetch(botUrl() + "/team/meet", { method: "POST", body: fd });
    $("tTyping").textContent = r.ok ? "🟢 بداو الجلسة: تفرّج عليهم يحكيو…" : r.status === 409 ? "⏳ يتناقشو توّا، استنّى شويّة." : "⚠️ ما وصلش، عاود."; }
  catch { $("tTyping").textContent = "⚠️ ما وصلش، عاود."; }
  teamSent = Date.now(); teamSig = ""; loadTeam();
};
teamUI();

// ---------------- settings ----------------
$("tok").value = localStorage.getItem("hf_token") || "";
$("gkey").value = localStorage.getItem("gemini_key") || "";
$("gkey").onchange = () => { localStorage.setItem("gemini_key", $("gkey").value.trim()); localStorage.removeItem("gemini_model"); toast("🤖 مفتاح Gemini تسجّل"); };
$("tok").onchange = () => { localStorage.setItem("hf_token", $("tok").value.trim()); toast("🔑 تسجّل"); setMode(mode); };
$("tokHintBtn").onclick = () => { haptic(); openSet().then(() => setTimeout(() => $("tok").focus(), 300)); };
function showErrs() {
  const l = JSON.parse(localStorage.getItem("errlog") || "[]");
  $("sErrN").textContent = l.length ? `(${l.length})` : "(ما فماش)";
  $("sErrBox").textContent = l.map(e => `${e.t} v${e.v} ${e.tg ? "TG" : "WEB"} [${e.where}] ${e.msg}`).join("\n") || "";
  $("sErrBox").classList.toggle("hidden", !l.length);
}
$("sErrCopy").onclick = async () => {
  const l = JSON.parse(localStorage.getItem("errlog") || "[]");
  const txt = l.map(e => `${e.t} v${e.v} ${e.tg ? "TG" : "WEB"} [${e.where}] ${e.msg} | ${e.ua}`).join("\n");
  try { await navigator.clipboard.writeText(txt || "no errors"); toast("📋 تنسخو، ابعثهملي"); }
  catch { const r = document.createRange(); r.selectNodeContents($("sErrBox")); getSelection().removeAllRanges(); getSelection().addRange(r); toast("علّمتهم، انسخهم من القائمة"); }
};
$("openSet").onclick = () => { haptic(); openSet(); };
async function openSet() {
  $("sVer").textContent = VERSION; showErrs();
  pgUI();
  import("./js/agent.js").then(A => {
    const sel = $("sBrain"), cur = localStorage.getItem("vlm_choice") || "auto";
    sel.replaceChildren(...Object.entries(A.BRAINS).map(([v, t]) => { const o = document.createElement("option"); o.value = v; o.textContent = t; o.selected = v === cur; return o; }));
    sel.onchange = () => { localStorage.setItem("vlm_choice", sel.value); if (sel.value !== "auto") localStorage.removeItem("vlm_model"); haptic(); toast("🤖 " + A.BRAINS[sel.value]); };
  });
  import("./js/learn.js").then(L => {
    const x = L.summary(); $("sLearn").textContent = x.jobs ? `من ${x.jobs} خدمات` : "مازال";
    const rows = L.board(), medal = ["🥇", "🥈", "🥉"];
    $("sBoardRows").replaceChildren(...rows.map((w, i) => {
      const d = document.createElement("div"); d.className = "brow";
      const b = document.createElement("b"); b.textContent = `${medal[i] || "▫️"} ${L.NAMES_AR[w.name] || w.name.split("/").pop()}`;
      const sm = document.createElement("small"); sm.textContent = `${w.plays} مرّات · ربح ${w.wins}`;
      const pt = document.createElement("span"); pt.className = "pts" + (w.points < 0 ? " neg" : ""); pt.textContent = (w.points >= 0 ? "+" : "") + w.points.toFixed(1);
      d.append(b, sm, pt); return d;
    }));
    $("sBoard").classList.toggle("hidden", !rows.length);
    const ls = L.lessonsAr(); $("sLessons").replaceChildren(...ls.map(t => { const li = document.createElement("li"); li.textContent = t; return li; }));
    $("sLessons").classList.toggle("hidden", !ls.length);
  });
  const u = await db.usage(); $("sUse").textContent = u ? `${(u.used / 1e6).toFixed(1)} MB` : "—";
  $("sCount").textContent = await updateCount();
  limitsUI();
  openSheet("setSheet");
  if (navigator.onLine) import("./js/server.js").then(S => S.me()).then(m => m && limitsUI(m)).catch(() => {}); // the count left today, fresh
}
$("sWarm").onclick = async () => { haptic(); const r = await navigator.serviceWorker?.getRegistration(); await r?.update(); toast(r?.waiting || r?.installing ? "🔄 نسخة جديدة تتحضّر..." : "✅ عندك آخر نسخة"); };
// 🎮 the phone's own GPU: say whether this phone can run it, and download its model only when asked
const NEED_AR = { WebGPU: "WebGPU", WebCodecs: "WebCodecs (تسجيل الفيديو)", JSPI: "JSPI (متاع Chrome الجديد)", "GPU adapter": "GPU ينجم يخدم" };
async function pgUI(err = "") {
  const P = await import("./js/phonegpu.js");
  const miss = await P.check();
  $("pgDel").classList.toggle("hidden", !P.ready());
  if (miss.length) {
    $("pgState").textContent = "❌ تلفونك (ولا Telegram هوني) ما فيهش: " + miss.map(m => NEED_AR[m] || m).join("، ") + ". جرّب تحلّ التطبيق في Chrome الجديد.";
    $("pgGet").disabled = true; return;
  }
  $("pgState").textContent = P.ready() ? (P.auto() ? "✅ مشعول: يخدم مرتاح، ثلث الـ GPU برك، ويرتاح بين صورة وصورة. أبطأ، أما التلفون يقعد يخدم عادي." : "✅ محمّل، أما مطفي: شعلو من تحت كي تحبّ.") : "✅ تلفونك ينجم يخدمو. حمّل الموديل مرّة برك.";
  $("pgAutoRow").classList.toggle("hidden", !P.ready()); $("pgAuto").checked = P.auto();
  $("pgGet").disabled = P.ready(); $("pgGet").textContent = P.ready() ? "✅ محمّل" : "⬇️ عاود حمّل الموديل (172 MB، مرّة برك)".replace("عاود ", err ? "عاود " : "");
  if (err) $("pgState").textContent = "❌ " + err + " · اللي تحمّل يقعد، والمرّة الجاية يكمّل.";
}
const pgErrAr = m => /fingerprint|failed its check/i.test(m) ? "ملف من الموديل ما تعدّاش التثبيت، ما خزّنّاهش"
  : /fetch|network|HTTP/i.test(m) ? "الكونكسيون ما خلاتش نحمّل الموديل" : /quota|storage/i.test(m) ? "البلاصة في التلفون ما كفاتش" : m;
$("pgGet").onclick = async () => {
  haptic(); const P = await import("./js/phonegpu.js");
  $("pgGet").disabled = true; $("pgBar").classList.remove("hidden");
  try {
    await P.prepare({ onStage: m => { $("pgState").textContent = m; },
      onDownload: (d, t) => { if (t) { $("pgBar").firstElementChild.style.width = Math.round(100 * d / t) + "%"; $("pgState").textContent = `⬇️ ${(d / 1e6).toFixed(0)} / ${(t / 1e6).toFixed(0)} MB · كل ملف يتثبّت فيه`; } } });
    await P.releaseNow(); // the GPU and the memory go back to the phone right after the check
    haptic("success"); toast("🎮 GPU التلفون محمّل. شعلو من ⚙️ كي تحبّ يخدم.");
    $("pgBar").classList.add("hidden"); pgUI();
  } catch (e) { const m = String(e?.message || e); logErr("phonegpu", m); haptic("error"); $("pgBar").classList.add("hidden"); pgUI(pgErrAr(m)); }
};
$("pgAuto").onchange = async () => { (await import("./js/phonegpu.js")).setAuto($("pgAuto").checked); haptic(); pgUI(); };
$("pgDel").onclick = async () => {
  if (!(await ask("نفسخو موديل GPU التلفون (172 MB) من تلفونك؟"))) return;
  await (await import("./js/phonegpu.js")).forget(); toast("🗑️ تفسخ"); pgUI();
};
$("sLearnReset").onclick = async () => {
  if (!(await ask("ننساو اللي تعلّمو التطبيق على الموديلات ونبداو من جديد؟"))) return;
  (await import("./js/learn.js")).reset(); $("sLearn").textContent = "مازال"; $("sLessons").classList.add("hidden"); $("sBoard").classList.add("hidden"); toast("🧠 بدينا من جديد");
};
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
  if (id === "srvSheet") $("kMedia").replaceChildren();
  if (id === "histSheet") clearTimeout(mineT);
  if (id === "teamSheet") clearTimeout(teamT);
  if (id === "setSheet") teamUI();
  if (id === "guideSheet") localStorage.setItem("guide_done", "1");   // 3.8.1: shown once; a face job asks for the tick itself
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
  el.style.pointerEvents = onTap ? "auto" : "none"; el.onclick = onTap ? () => { hideToast(); onTap(); } : null;
  clearTimeout(toastT); toastT = setTimeout(hideToast, onTap ? 6000 : 4200);
}
// 3.7: a hidden message no longer catches taps (it stayed clickable, invisible, over the buttons under it)
function hideToast() {
  const el = $("toast"); el.classList.remove("show"); el.style.pointerEvents = "none"; el.onclick = null;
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
  $("installBar").querySelector("p").textContent = "باش تثبّتو على التلفون ويخدم حتى بلا كونكسيون، حلّو في Chrome واضغط «ثبّت».";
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
        if (nw.state === "installed" && navigator.serviceWorker.controller) nw.postMessage("skip");
      });
    });
    let reloaded = false;
    const hadController = !!navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener("controllerchange", () => {
      if (reloaded || !hadController) return;
      if (busy.fg || busy.running) { toast("🔄 فما نسخة جديدة. اضغط هوني كي تكمل باش تحدّث", () => location.reload()); return; }
      reloaded = true; location.reload();
    });
    if (okUrl(botUrl())) setTimeout(() => { if (!document.hidden && navigator.onLine) import("./js/server.js").then(S => S.check(20000)).catch(() => {}); }, 15000);
    // a while after opening, when the phone is idle, keep the offline face model on the phone (download only, once)
    setTimeout(() => {
      const c = navigator.connection;
      if (document.hidden || !navigator.onLine || c?.saveData || /2g/.test(c?.effectiveType || "")) return;
      navigator.serviceWorker.ready.then(r => r.active?.postMessage("warm")).catch(() => {});
    }, 45000);
  } catch (e) { console.warn("sw", e); }
}

// ---------------- start ----------------
async function start() {
  buildModes(); setQuality(quality); setMode(mode); netUI(); avLoad();
  initTelegram(); addEventListener("load", initTelegram); setTimeout(initTelegram, 1500);
  initSW(); db.persist();
  // jobs cut off when the app was closed go back in the queue
  // a job cut off when the app was closed waits for a tap: if the phone got stuck, it must not start again by itself
  for (const j of await db.all("jobs").catch(() => [])) if (j.status === "running") { j.status = "paused"; j.error = "⏸️ وقفت كي تسكّر التطبيق. اضغط 🔁 عاود باش تكمّل."; await db.put("jobs", j); }
  import("./js/learn.js").then(L => L.restore()).catch(() => {});
  import("./js/phonegpu.js").then(P => { if (P.crashedLastTime()) { logErr("phonegpu", "stopped while working (phone stuck or app closed); auto-use turned off"); toast("🎮 GPU التلفون وقف المرّة اللي فاتت، طفّيناه. تنجم تشعلو من ⚙️."); } }).catch(() => {});
  updateCount(); renderOutbox(); setTimeout(srvPoll, 3000);
  connect();
  if (localStorage.getItem("guide_done") !== "1") setTimeout(openGuide, 600);
  // weak connection: try the waiting jobs again every 90 s while the app is open
  setInterval(async () => {
    if (!navigator.onLine || busy.running || document.hidden) return;
    if ((await db.all("jobs")).some(j => j.status === "queued")) processQueue();
  }, 90000);
}
// 3.2 open to everyone: the server is built in. Outside Telegram the phone gets a guest pass once (no account, no name);
// then the app asks the server what it has (the engines) and who we are (the owner sees the team; everyone sees what's left today)
async function connect() {
  if (!navigator.onLine) return;
  try {
    const S = await import("./js/server.js");
    if (!(await S.ensureId())) return;
    await S.check(60000);
    const me = await S.me();
    teamUI(); limitsUI(me); refresh();
    const M = MODES[mode]; if (M.vid) $("vidLbl").innerHTML = `${ico("film")} ${M.vid} <span class="muted">${vidHint(mode)}</span>`;
  } catch (e) { logErr("connect", e?.message || e); }
}
function limitsUI(me = meNow()) {
  const el = $("sLimits"); if (!el) return;
  el.textContent = !me || me.owner || me.per_day == null ? "" :
    `باقيلك اليوم ${me.left_today} من ${me.per_day} خدمات بلاش. الفيديو حتى ${Math.round(me.lipsync_sec)} ثانية، والـ 4K حتى ${Math.round(me.enh_sec)} ثانية.`;
}
function openGuide() {
  $("consentBox").checked = localStorage.getItem("consent") === "1";
  $("guideGo").disabled = !$("consentBox").checked;
  openSheet("guideSheet");
}
$("consentBox").onchange = () => { $("guideGo").disabled = !$("consentBox").checked; haptic(); };
$("guideGo").onclick = () => {
  if (!$("consentBox").checked) return;
  localStorage.setItem("consent", "1"); localStorage.setItem("guide_done", "1"); haptic("success"); closeSheet();
};
addEventListener("online", () => { if (!hasId()) connect(); });
start();

// ---------------- the tab bar ----------------
$("tabHome").onclick = () => { haptic(); window.scrollTo({ top: 0, behavior: "smooth" }); };
