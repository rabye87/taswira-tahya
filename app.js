// تصويرة تحيا — main app
import { wants, SUGGEST } from "./js/maker.js";
import { wants as talker } from "./js/talker.js";
import { prepImage, toWav, videoInfo, thumbOf, fmtSec } from "./js/media.js";
import * as db from "./js/db.js";
import { MOVES } from "./js/moves.js";
import * as keys from "./js/keys.js";

const VERSION = "10.8.1";
const $ = id => document.getElementById(id);
const tg = () => window.Telegram?.WebApp?.initData !== undefined && window.Telegram.WebApp.platform !== "unknown" ? window.Telegram.WebApp : null;
// 3.2: inside Telegram, Telegram's signed data; anywhere else, this phone's guest pass from the server
// 3.3: the owner's own pass (from /app in Rabyebot) arrives in the address's #k=…, and the address is cleaned at once
// 6.12: what arrives is a word that works once and a few minutes: it is changed for a session that ends by itself (a server from before gives the pass itself)
(() => {
  const m = location.hash.match(/[#&]k=([\w.-]{20,120})/); if (!m) return; history.replaceState(null, "", location.pathname + location.search);
  if (/^\d+\.[0-9a-f]{40}$/.test(m[1])) { keys.set("owner_key", m[1]); return; } if (!m[1].startsWith("c.")) return;
  setTimeout(() => toast("🔑 نحلّو في الباب متاعك..."), 0);
  import("./js/server.js").then(S => S.ownerOpen(m[1].slice(2))).then(ok => { if (ok) location.reload(); else toast("🔑 الرابط هذا تستعمل قبل ولا فات وقتو. ابعث /app لـ Rabyebot يعطيك واحد جديد"); }).catch(e => { logErr("owner", e.message); toast("🔑 السرفار ما جاوبش. ابعث /app لـ Rabyebot وعاود بعد دقيقة"); });
})();
const idData = () => tg()?.initData || (keys.get("owner_key") ? "owner:" + keys.get("owner_key") : "")
  || (keys.get("guest") ? "guest:" + keys.get("guest") : "");
const hasId = () => !!idData();
const meNow = () => { try { return JSON.parse(localStorage.getItem("me") || "null") || {}; } catch { return {}; } };
const haptic = (t = "light") => { const h = tg()?.HapticFeedback; if (!h) return;
  try { ["success", "error", "warning"].includes(t) ? h.notificationOccurred(t) : h.impactOccurred(t); } catch {} };

// ---------------- error log (so problems on the phone can be copied and fixed) ----------------
function logErr(where, msg) {
  try {
    const l = JSON.parse(localStorage.getItem("errlog") || "[]");
    l.unshift({ t: new Date().toISOString().slice(0, 19).replace("T", " "), v: VERSION, where, msg: String(msg || "").replace(/\b(AIza|hf_)[\w-]{8,}|\b\d{5,}[.:][\w-]{30,}|([#&?](?:k|t|hash|key|token)=)[^&\s]+/g, "$1$2…").slice(0, 400),
      ua: navigator.userAgent.replace(/\s+/g, " ").slice(0, 120), tg: !!(window.Telegram?.WebApp?.platform && window.Telegram.WebApp.platform !== "unknown") });
    localStorage.setItem("errlog", JSON.stringify(l.slice(0, 25)));
  } catch {}
}
addEventListener("error", e => logErr("page", e.message));
addEventListener("unhandledrejection", e => logErr("promise", e.reason?.message || e.reason));

// ---------------- modes ----------------
const MODES = {
  hands: { ic: "hand", e: "👐", name: "يحكي بيديه", sub: "بصوتك، ويديه يتحرّكو", needs: ["img", "audio"], remote: true, kind: "video", tag: "جديد",
           tip: "تصويرتك تحكي بصوتك، ويديها وبدنها يتحرّكو مع الكلام. خير تصويرة: من الوسط لفوق، اليدين هابطين وباينين." },
  move:  { ic: "play", e: "🎬", name: "شخص يتحرّك", sub: "اختار الحركة، بلا صوت", needs: ["img"], remote: true, kind: "video", tag: "جديد",
           tip: "تصويرتك تتحرّك: تسلّم، تصفّق، تشطح، ولا الكاميرا تقرّب. لحركة اليدين، لازم اليدين يبانو في التصويرة." },
  body:  { ic: "body", e: "🕺", name: "يقلّد البدن", sub: "البدن واليدين كيف الفيديو", needs: ["img", "video"], remote: true, kind: "video", tag: "جديد",
           vid: "فيديو الحركة", vidHint: "شخص واحد، بدنو ويديه يبانو",
           tip: "تصويرتك تعمل نفس حركات الشخص اللي في الفيديو، حتى 30 ثانية. خلّي الزوز مصوّرين من نفس البعد." },
  talk:  { ic: "talk", e: "🗣️", name: "يحكي", sub: "تصويرة + صوت ← فيديو طبيعي", needs: ["img", "audio"], remote: true, kind: "video",
           tip: "الوجه اللي في التصويرة يحكي بصوتك. باش يحرّك حتى يديه، خوذ «يحكي بيديه»." },
  lite:  { ic: "bolt", e: "⚡", name: "يحكي خفيف", sub: "على التلفون، في ثواني", needs: ["img", "audio"], remote: false, kind: "video", tag: "بلا إنترنت",
           tip: "يخدم كامل على تلفونك، في ثواني وبلا إنترنت. الحركة أبسط من «يحكي»." },
  sync:  { ic: "lips", e: "👄", name: "يحكي فيديو", sub: "الفم يمشي مع صوت جديد", needs: ["video", "audio"], remote: true, kind: "video",
           vid: "فيديو حقيقي لشخص", vidHint: "وجهو يبان، يحكي، حتى دقيقة",
           tip: "الفيديو يقعد كيف ما هو، والفم برك يمشي مع الصوت الجديد. حتى دقيقة صوت، ويجيك كي يكمل." },
  mimic: { ic: "mirror", e: "🎭", name: "يقلّد الوجه", sub: "الراس والوجه كيف الفيديو", needs: ["img", "video"], remote: true, kind: "video",
           vid: "فيديو وجه يتحرّك", vidHint: "صوّر روحك، 3 لـ 10 ثواني",
           tip: "التصويرة تعاود نفس حركات الوجه اللي في الفيديو. كل ما الفيديو أوضح، الحركة أطبع. يلزمو إنترنت." },
  enh:   { ic: "spark", e: "✨", name: "حسّن 4K", sub: "تصويرة ولا فيديو ← 4K صافي", needs: ["video"], remote: true, kind: "video",
           vid: "تصويرة ولا فيديو", vidHint: "حتى 30 ثانية", tip: "يصفّي التصويرة ولا الفيديو ويطلّعو حتى 4K. ثانية فيديو تاخذ من دقيقتين لأربعة، وتنجم تسكّر التطبيق." },
  cap:   { ic: "type", e: "✍️", name: "كتابة وموشن", sub: "فيديو ← كتابة تونسية تتحرّك", needs: ["video"], remote: true, kind: "video",
           vid: "فيديو فيه كلام", vidHint: "حتى دقيقة",
           tip: "يسمع الكلام ويكتبو على الفيديو بالتونسي. كي يكمل تنجم تصلّح أي كلمة." },
  voice: { ic: "mic", e: "🎙️", name: "صوتي", sub: "أي صوت ← بصوتك انت", needs: ["audio"], remote: true, kind: "video", owner: true,
           tip: "أي صوت يرجع بصوتك إنت: نفس الكلام ونفس الإيقاع. يلزمك مرجع صوتك مرّة وحدة." },
  avatar: { ic: "users", e: "🧑", name: "شخصيتي", sub: "صوت برك ← تحكي انت", needs: ["audio"], remote: true, kind: "video",
           tip: "حطّ تصويرتك ولا فيديو قصير ليك مرّة وحدة، ومبعد كل صوت تبعثو تحكي بيه إنت." },
  "3d":  { ic: "cube", e: "🧊", name: "3D", sub: "تصويرة ← موديل تدوّرو بصبعك", needs: ["img"], remote: true, kind: "model", wide: true,
           tip: "يعمل موديل 3D (.glb) من تصويرة. يخدم خير مع حاجة وحدها وخلفية بسيطة. يلزمو إنترنت." },
};
// 6.0: the tools on the home page, in two short lists; each opens a screen of its own
const GROUPS = {
  photo: { name: "شخص في تصويرة", modes: ["talk", "hands", "move", "body", "avatar", "lite"] },
  video: { name: "فيديو وصوت", modes: ["sync", "cap", "enh", "voice"] },
};
const kindOf = m => MODES[m] || (m === "studio" ? { ic: "film", e: "🎬", name: "المونتاج" } : MODES.talk);      // of a finished one
let AG = null;                                          // 💬 4.3 the agent's popup (js/helper.js), once it is loaded
const NEED_NAME = { img: "تصويرة", audio: "صوت", video: "فيديو", avatar: "شخصيتك" };
// 3.0: one set of line icons (the sprite in index.html) instead of emoji in the app's own chrome
const ico = (n, c = "") => `<svg class="ico${c ? " " + c : ""}" aria-hidden="true"><use href="#i-${n}"/></svg>`;

const OLD = ["mimic", "3d"];          // 4.2: these two need a GPU, so they can't be chosen; their old results still open
let mode = localStorage.getItem("mode") in MODES && !OLD.includes(localStorage.getItem("mode")) ? localStorage.getItem("mode") : "talk";
let quality = localStorage.getItem("quality") === "fast" ? "fast" : "best";
const CAN_BEST = [];          // 4.2: no GPU models to choose between any more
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
  haptic(); if (b.dataset.v === "1" && !meNow().voice) { toast("🎙️ سجّل مرجع صوتك قبل: من «صوتي»"); openTool("voice"); return; } setMyV(b.dataset.v); });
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
  toast("✅ شخصيتك تحفظت. توّا ابعث أي صوت.");
};
setLook(look); setSize(esize);

function buildModes() {
  $("modes").innerHTML = Object.values(GROUPS).map(g => `<h2>${g.name}</h2><div class="modes">` + g.modes.map(k => [k, MODES[k]]).map(([k, m]) =>
    `<button class="mode" data-m="${k}"><span class="e">${ico(m.ic)}</span><b>${m.name}</b></button>`).join("") + "</div>").join("");
  $("modes").querySelectorAll(".mode").forEach(b => b.onclick = () => { haptic(); openTool(b.dataset.m); });
}
// a tool on its own screen: its name on top, what it needs, and «ابدا». The phone's back button returns to the home page
function openTool(m) { setMode(m); if (!stack.includes("form")) openSheet("form"); scrollTo(0, 0); }
const inTool = () => stack.includes("form"), goHome = () => { scrollTo(0, 0); if (inTool()) closeAll(); };
function view() {
  const t = inTool(), f = document.getElementById("agFab"); document.body.classList.toggle("tool", t); document.body.classList.toggle("home", !t); $("hTitle").textContent = t ? MODES[mode].name : "تصويرة تحيا"; if (f) (t ? $("hEnd") : $("tabAg")).append(f);
  document.querySelectorAll(".mode").forEach(x => x.classList.toggle("hidden", !!MODES[x.dataset.m].owner && !meNow().owner));
}
// back on the home page: what still works goes on by itself, what is finished is in «خدماتي»
function leaveTool() { if (!$("prog").classList.contains("hidden")) $("pBg").classList.contains("hidden") ? busy.abort?.abort() : $("pBg").click(); $("result").classList.add("hidden"); $("rMedia").replaceChildren(); $("form").classList.remove("hidden"); $("goWrap").classList.remove("hidden"); renderProjects(); renderOutbox(); }
$("toolBack").onclick = () => { haptic(); history.back(); };
const tokHintText = $("tokHintTxt").textContent;
// 🎬 the movement of the photo, and its length
let mvKey = localStorage.getItem("move_key") in MOVES ? localStorage.getItem("move_key") : "wave", mvSec = localStorage.getItem("move_sec") === "6" ? 6 : 3;
$("moveChips").innerHTML = Object.entries(MOVES).map(([k, m]) => `<button class="chip" data-k="${k}">${ico(m.ic)} ${m.name}</button>`).join("");
function setMove(k) { mvKey = k; localStorage.setItem("move_key", k); document.querySelectorAll("#moveChips .chip").forEach(b => { b.classList.toggle("on", b.dataset.k === k); b.setAttribute("aria-pressed", b.dataset.k === k); }); }
function setMoveSec(n) { mvSec = n; localStorage.setItem("move_sec", n); document.querySelectorAll("#moveSec button").forEach(b => b.classList.toggle("on", +b.dataset.n === n)); }
document.querySelectorAll("#moveChips .chip").forEach(b => b.onclick = () => { haptic(); setMove(b.dataset.k); });
document.querySelectorAll("#moveSec button").forEach(b => b.onclick = () => { haptic(); setMoveSec(+b.dataset.n); });
setMove(mvKey); setMoveSec(mvSec);

function setMode(m) {
  if (OLD.includes(m)) m = "hands";
  mode = m; localStorage.setItem("mode", m);
  const M = MODES[m];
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
  $("tokHintTxt").textContent = tokHintText;
  $("tokHint").classList.toggle("hidden", true || m === "enh" || m === "cap" || m === "voice" || m === "avatar" || !!keys.get("hf_token"));
  $("vidLbl").innerHTML = M.vid ? `${ico("film")} ${M.vid} <span class="muted">${vidHint(m)}</span>` : "";
  $("imgLbl").innerHTML = m === "3d" ? `${ico("image")} تصويرة حاجة <span class="muted">حاجة وحدها، خلفية بسيطة</span>`
    : m === "move" ? `${ico("image")} التصويرة <span class="muted">شخص ولا منظر</span>`
    : m === "hands" || m === "body" ? `${ico("image")} تصويرة شخص <span class="muted">البدن واليدين يبانو</span>`
    : `${ico("image")} تصويرة شخص <span class="muted">الوجه يبان مليح وقدّام</span>`;   // 3.8.1: 3D takes a thing, not a face
  $("modeTip").textContent = M.tip;
  view(); refresh();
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
  AG?.files(mode, missing);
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
  else if (info.duration > 15 && (mode === "sync")) toast("⚠️ الفيديو " + Math.round(info.duration) + " ثانية. الموديلات تخدم خير بـ 3 لـ 10 ثواني.");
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
  if (mode === "talk" && duration > 12) toast("ℹ️ «يحكي» ياخذ أول 12 ثانية. «يحكي بيديه» و«يحكي خفيف» ياخذو أكثر.");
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
  if (!inTool()) openSheet("form");
  $("form").classList.add("hidden"); $("result").classList.add("hidden"); $("goWrap").classList.add("hidden");
  $("prog").classList.remove("hidden");
  stepList = [];
  $("pSteps").innerHTML = steps.map(s => `<li><i></i>${s}</li>`).join("");
  $("pWho").textContent = who || ""; $("pMsg").textContent = "";
  $("pCanvas").classList.add("hidden"); $("pBg").classList.toggle("hidden", lite && !keepBg);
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
  $("form").classList.remove("hidden"); $("goWrap").classList.remove("hidden");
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
  if (mode === "move") job.set = { move: mvKey, secs: mvSec };
  if (mode === "body") job.set = { secs: 30 };
  if (mode === "cap") { job.style = cstyle; job.zoom = czoom === "1"; job.title = $("capTitle").value.trim().slice(0, 60); }
  if (mode === "enh") { job.look = look; job.size = esize; if (ewm && meNow().owner && !/^image\//.test(files.video?.type || "")) job.wm = ewm; }
  await db.put("jobs", job);
  return job;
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

// 3.3 🧑 the avatar: the saved photo (a talking photo) or video (lip sync) with the voice just given
$("go").onclick = async () => {
  if (FACE.includes(mode) && !agreed()) return askFace(() => $("go").click());
  if (mode !== "avatar" || AV.blob) { $("go").disabled = true; $("go").textContent = "نبداو..."; }          // seen at once, also when the phone is slow
  if (mode !== "avatar") { try { await goMode(); } finally { refresh(); } return; }
  if (!AV.blob) { toast("🧑 اختار شخصيتك قبل"); return $("avFile").click(); }
  const keep = { img: files.img, video: files.video };
  files[AV.kind] = AV.blob;
  mode = AV.kind === "video" ? "sync" : "talk";
  try { await goMode(); } finally { mode = "avatar"; files.img = keep.img; files.video = keep.video; refresh(); }
};
const SENT = () => srvTg() ? "بدات الخدمة. تنجم تسكّر التطبيق، ويوصلك في Telegram كي يكمل." : "بدات الخدمة. تنجم تسكّر التطبيق، وكي تحلّو تلقاها كاملة.";
async function goMode() {
  haptic("medium"); busy.held = false;
  if (!MODES[mode].remote) return runLite();
  const offline = !navigator.onLine;
  if (mode === "voice") {
    if (!srvVoice()) { toast("🎙️ «صوتي» يخدم على سرفارك، ومازال ما وصلش. عاود بعد دقيقة."); return; }
    if (!meNow().voice) { toast("🎙️ سجّل مرجع صوتك قبل (فوق)"); $("vrefCard").scrollIntoView({ behavior: "smooth", block: "center" }); return; }
    const job = await enqueue(); await db.put("jobs", job);
    toast(SENT());
    haptic("success"); goHome();
    if (offline || busy.running) { renderOutbox(); return; }
    busy.fg = false; processQueue(); return;
  }
  if (mode === "cap") {
    if (!srvCap()) { toast("✍️ «كتابة» تخدم على سرفارك، ومازالت ما وصلتش. عاود بعد دقيقة."); return; }
    const job = await enqueue(); await db.put("jobs", job);
    toast(offline ? "تسجّلت. تتبعث كي ترجع الكونكسيون." : SENT());
    haptic("success"); goHome();
    if (offline || busy.running) { renderOutbox(); return; }
    busy.fg = false; processQueue(); return;
  }
  if (mode === "enh") {
    if (!srvEnh()) { toast("✨ «حسّن» يخدم على سرفارك: حطّ رابط السرفار في الإعدادات، وحلّ التطبيق من Rabyebot."); return openSet(); }
    const job = await enqueue(); await db.put("jobs", job);
    toast(offline ? "تسجّلت. تتبعث كي ترجع الكونكسيون." : SENT());
    haptic("success"); goHome();
    if (offline || busy.running) { renderOutbox(); return; }
    busy.fg = false; processQueue(); return;
  }
  if (mode === "talk" && !srvOn()) { toast("⚡ سرفارك ما جاوبش، نعملوه خفيف على التلفون."); return runLite(); }
  if (!offline) {
    const job = await enqueue(); job.srv = true; await db.put("jobs", job);
    toast(SENT());
    haptic("success"); goHome();
    if (busy.running) { renderOutbox(); return; }
    busy.fg = false; processQueue(); return;
  }
  // offline: keep the job, it goes to the server when the connection is back; a talking photo gets a phone draft now
  const ctx = mode === "talk" ? newAudioCtx() : null;
  await enqueue(); await renderOutbox();
  if (ctx) await runLite({ audioCtx: ctx, label: "مسودّة · النسخة الكبيرة تتبعث كي ترجع الكونكسيون" });
  toast("📥 تسجّلت. تتبعث لسرفارك وحدها كي ترجع الكونكسيون (خلّي التطبيق محلول).");
  haptic("warning"); if (!ctx) goHome();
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
  if (job.mode === "talk" && srvOn()) return handToServer(job);
  if (job.mode === "sync" && srvSync()) return handToServer(job);
  if (["hands", "move", "body"].includes(job.mode)) {   // the photo itself moves on the server: the person is never made up again
    if (srvSync()) return handToServer(job);
    job.status = "failed"; job.error = "👐 هذا يخدم كان على سرفارك، وتوّا ما جاوبش. عاود بعد دقيقة."; await db.put("jobs", job); renderOutbox(); return;
  }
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
  // 4.2: no GPU models any more: the phone or his own server, nothing else
  job.status = "failed"; job.error = MODES[job.mode] && ["talk", "sync"].includes(job.mode) ? "🖥️ سرفارك ما جاوبش توّا. عاود بعد دقيقة." : "هذي كانت تخدم بالـ GPU، ونحّيناها."; await db.put("jobs", job); renderOutbox();
}

// ---------------- 🪶 light: the server makes the whole video ----------------
const srvLive = {}, srvPart = {};                      // what each job on the server is doing, and how much of it is done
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
  busy.running = job.id; job.status = "running"; await db.put("jobs", job); srvLive[job.id] = "نبعثو الملفات..."; renderOutbox();
  try {
    const M = MODES[job.mode];
    job.tg = srvTg();
    const cap = `✅ ${M.e} ${M.name} · 🖥️ تعمل على سرفارك · تصويرة تحيا`;
    job.srvId = job.mode === "voice" ? await S.startVoice(job.files.audio, { tg: job.tg, caption: cap })
      : job.mode === "cap" ? (job.again ? await S.capAgain(job.again.id, job.again.lines, { tg: job.tg })
        : await S.startCap(job.files.video, { tg: job.tg, caption: cap, style: job.style || "tiktok", zoom: !!job.zoom, title: job.title || "" }))
      : job.mode === "enh" ? await S.startEnh(job.files.video, { tg: job.tg, caption: cap, size: job.size || "4k", look: job.look || "natural", wm: job.wm || "" })
      : job.mode === "sync" ? await S.startSync(job.files.video, job.files.audio, { tg: job.tg, caption: cap, myvoice: !!job.myvoice })
      : job.mode === "move" || job.mode === "body" ? await S.startMove(await smallPhoto(job.files.img), { ...job.set, video: job.files.video, tg: job.tg, caption: cap })
      : job.mode === "hands" ? await S.startHands(job.files.img, job.files.audio, { tg: job.tg, caption: cap })
      : await S.start(await smallPhoto(job.files.img), job.files.audio, { tg: job.tg, caption: cap, myvoice: !!job.myvoice });
    job.status = "server"; job.srvAt = Date.now(); job.error = null; await db.put("jobs", job);
    srvLive[job.id] = "وصلت، تبدا توّا";
  } catch (e) {
    const m = String(e?.message || e); logErr("server", m);
    if (e?.status === 428) { localStorage.removeItem("consent"); askFace(); }
    const T = await import("./js/trouble.js"), r = T.read(e), wait = r.wait && r.k !== "busy" || /fetch|network|Failed/i.test(m);          // 8.0 what waiting can cure waits, and goes on by itself
    job.status = wait ? "queued" : "failed"; job.error = wait ? null : r.text;
    await db.put("jobs", job); delete srvLive[job.id]; const tries = Date.now() - (job.triedAt || 0) < 6e5 ? (job.tries || 0) + 1 : 1; if (wait) { job.tries = tries; job.triedAt = Date.now(); await db.put("jobs", job); }
    toast(wait ? T.again("job" + job.id, () => processQueue(), { tries: tries - 1 }) ? `${r.text} الخدمة محفوظة.` : "السرفار ما فاقش بعد ثلاثة مرّات. الخدمة محفوظة، اضغط ▶️ بعد شويّة." : job.error); haptic("warning");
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
    if (s.watch && !j.watch && /^\/watch\/[\w-]+\/[0-9a-f]+$/.test(s.watch)) { j.watch = botUrl() + s.watch + (/^[0-9a-f]{16,128}$/.test(s.watch_key || "") ? "#t=" + s.watch_key : ""); await db.put("jobs", j); renderOutbox(); }
    if (s.state === "queued") srvLive[j.id] = s.ahead ? `في الصف، ${s.ahead} قبلك` : "نحضّرو...";
    else if (s.state === "working") {
      const p = Math.min(.99, s.progress || 0), left = p > .06 && s.seconds > 20 ? s.seconds * (1 - p) / p : 0; srvPart[j.id] = p;
      srvLive[j.id] = `${Math.round(p * 100)}%` + (left ? ` · باقي تقريبا ${fmtSec(left < 60 ? Math.ceil(left / 10) * 10 : Math.ceil(left / 60) * 60)}` : " · بدات الخدمة");
    }
    else if (s.state === "done" && s.sending) { srvLive[j.id] = "كمل، يوصلك توّا في Telegram"; srvPart[j.id] = 1; }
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
          const file = `taswira-${j.mode}-${Date.now()}.${/^image\//.test(blob.type || "") ? "jpg" : "mp4"}`; await db.del("jobs", j.id); delete srvLive[j.id]; haptic("success");
          toast(`✅ كمل «${M.name}». ما بقاتش بلاصة في التطبيق، نخرّجوه لتلفونك طول.`); give().then(G => G.save({ blob, name: file, say: toast })).then(t => t && toast("⬇️ " + t)).catch(x => toast("⬇️ ما نزلش: " + (x.message || x)));
          continue;
        }
        await db.del("jobs", j.id); delete srvLive[j.id]; updateCount(); haptic("success");
        if (s.send_error && /unreachable/.test(s.send_error)) localStorage.setItem("server_tg", "0");
        if (!s.sent) { autoSave(rec); if (srvTg() && botReady(rec)) sendToBot(rec, { quiet: true }); }
        AG?.done(M.name, () => openViewer(rec.id));
        setFresh([...fresh(), rec.id]); updateCount(); toast(`كمل: ${M.name}. اضغط وتفرّج`, () => openViewer(rec.id));
      } catch (e) { srvLive[j.id] = "⬇️ الفيديو حاضر في سرفارك، نجيبوه بعد شوية"; logErr("get-result", e?.name + " " + (e?.message || "")); }
    }
  }
  renderOutbox();
  if ((await db.all("jobs").catch(() => [])).some(j => j.status === "server")) pollT = setTimeout(srvPoll, mine.some(j => Date.now() - (j.srvAt || 0) < 180000) ? 6000 : 15000);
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
// 6.12 a server is a Hugging Face Space and nothing else: who the person is goes with every request to it (localhost only when the page itself is there: tests)
const okUrl = u => /^https:\/\/[a-z0-9][a-z0-9-]*\.hf\.space$/.test(u) || (location.hostname === "localhost" && /^http:\/\/localhost(:\d+)?$/.test(u));
const botUrl = () => { const u = (localStorage.getItem("bot_url") || "").trim().replace(/\/+$/, ""); return okUrl(u) ? u : DEFAULT_BOT; };
const botOn = () => localStorage.getItem("bot_on") === "1" && okUrl(botUrl());
function botReady(rec) { return !!(botUrl() && tg()?.initData && rec?.blob && rec.kind === "video" && rec.blob.size <= BOT_MAX); }
async function sendToBot(rec, { quiet = false } = {}) {
  const T = tg();
  if (!T?.initData) { if (!quiet) toast("📨 هذي تخدم كان كي يكون التطبيق محلول من Rabyebot"); return false; }
  if (!botUrl()) { if (!quiet) toast("📨 حطّ رابط سيرفر البوت في ⚙️ قبل"); return false; }
  if (!rec?.blob) return false;
  if (rec.blob.size > BOT_MAX) { toast("📨 الفيديو فوق 50 MB، البوت ما ينجمش يبعثو. نزّلو من ⬇️"); return false; }
  const M = kindOf(rec.mode);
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
    toast("📨 " + (await import("./js/trouble.js")).read(e, "ما وصلش للبوت").text); haptic("warning");
    return false;
  }
}
$("botUrl").value = localStorage.getItem("bot_url") || "";
$("botOn").checked = localStorage.getItem("bot_on") === "1";
$("botUrl").onchange = () => { const v = $("botUrl").value.trim(); if (v && !okUrl(v.replace(/\/+$/, ""))) { toast("📨 الرابط لازم يكون كيما هكّا: https://...hf.space"); return; } localStorage.setItem("bot_url", v); toast("📨 تسجّل"); };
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
// ⬇️ the finished video goes straight to the phone (on unless turned off in ⚙️)
const autoOn = () => localStorage.getItem("auto_save") !== "0";
function autoSave(rec) {
  if (!autoOn() || !rec || (rec.kind !== "video" && rec.kind !== "model" && rec.kind !== "image")) return;
  const t = tg();
  // inside Telegram a video that was made on the phone goes to the chat by itself; the button then downloads it
  if (t && !rec.remoteUrl) { if (rec.blob) give().then(G => G.lend(rec.blob, "✅ الفيديو متاعك · تصويرة تحيا")).then(() => toast("📨 وصلك في الشات مع Rabyebot. تحبّو في التلفون؟ اضغط «نزّل».")).catch(e => { logErr("give", e?.message || String(e)); }); return; }
  setTimeout(() => saveRec(rec), 600);
}
$("autoSave").checked = autoOn();
$("autoSave").onchange = () => { localStorage.setItem("auto_save", $("autoSave").checked ? "1" : "0"); haptic(); };

$("pCancel").onclick = () => { haptic(); busy.abort?.abort(); };
$("pBg").onclick = () => {
  busy.fg = false; progEnd(); refresh();
  toast("👍 تكمّل وحدها. خلّي التطبيق محلول، ونقلّك كي تكمل.");
};

const thumbUrls = [], fresh = () => { try { return JSON.parse(localStorage.getItem("fresh") || "[]"); } catch { return []; } }, setFresh = l => localStorage.setItem("fresh", JSON.stringify(l.slice(-5)));
// 6.0 on the home page: what is being made, how far it is, and what is ready to be watched
async function renderOutbox() {
  const jobs = (await db.all("jobs").catch(() => [])).filter(j => !(j.id === busy.fg && j.status === "running")), ready = (await Promise.all(fresh().map(id => db.get("results", id).catch(() => null)))).filter(Boolean).reverse();
  $("outbox").classList.toggle("hidden", !jobs.length && !ready.length);
  if (AG) { const j = jobs.find(j => j.status === "server" || j.status === "running"); AG.sub(j ? `${MODES[j.mode].name}: ${plain(srvLive[j.id] || "يخدم")}` : ""); }
  for (const u of thumbUrls.splice(0)) URL.revokeObjectURL(u);
  $("outboxT").textContent = jobs.length ? "يخدمو توّا" : "حاضر"; $("outboxHint").textContent = !jobs.length ? "" : !navigator.onLine ? "تتبعث وحدها كي ترجع الكونكسيون" : jobs.some(j => j.status === "server") ? "تنجم تسكّر التطبيق، تكمّل وحدها" : "";
  const row = (thumb, name, say, part, ...bs) => {
    const d = document.createElement("div"), im = document.createElement("img"), w = document.createElement("div"), b = document.createElement("b"), t = document.createElement("small"); d.className = "job"; im.alt = ""; if (thumb) { im.src = URL.createObjectURL(thumb); thumbUrls.push(im.src); }
    b.textContent = name; t.textContent = plain(say); w.append(b, t); if (part != null) { const l = document.createElement("span"), i = document.createElement("i"); l.className = "bar" + (part ? "" : " indet"); if (part) i.style.width = Math.round(part * 100) + "%"; l.append(i); w.append(l); }
    d.append(im, w, ...bs.filter(Boolean).map(([say, f, k, ic]) => { const x = document.createElement("button"); x.className = k; if (ic) { x.innerHTML = ico(ic); x.setAttribute("aria-label", say); } else x.textContent = say; x.onclick = () => { haptic(); f(); }; return x; })); return d;
  };
  $("jobs").replaceChildren(...jobs.map(j => {
    const n = MODES[j.mode].name, off = async () => { await db.del("jobs", j.id); delete srvLive[j.id]; delete srvPart[j.id]; renderOutbox(); }, live = j.status === "running" && busy.running === j.id ? busy.live : null;
    if (j.status === "server") return row(j.thumb, n, srvLive[j.id] || "تخدم...", srvPart[j.id] || 0, j.watch && ["المراحل", () => { const t = tg(); t?.openLink ? t.openLink(j.watch) : window.open(j.watch, "_blank"); }, "pill ghost"], ["بطّل", async () => { if (!(await ask(`نبطّلو «${n}»؟`))) return; (await import("./js/server.js")).cancel(j.srvId); await off(); toast("بطّلناها"); }, "iconbtn", "x"]);
    if (j.status === "running") return row(j.thumb, n, live?.now || srvLive[j.id] || "تخدم توّا...", 0, busy.fg !== j.id && ["بطّل", () => busy.abort?.abort(), "iconbtn", "x"]);
    const bad = j.status === "failed" || j.status === "paused", go = async () => { if (!navigator.onLine) return toast("ما ثماش كونكسيون توّا"); j.status = "queued"; j.error = null; await db.put("jobs", j); busy.fg = j.id; processQueue(); };
    return row(j.thumb, n, bad ? j.error || "ما كملتش" : busy.held && navigator.onLine ? "مازالت ما تبعثتش" : "تستنّى الكونكسيون", null, [bad ? "عاود" : "ابعث", go, "pill"], ["نحّيها", off, "iconbtn", "trash"]);
  }), ...ready.map(r => row(r.thumb, kindOf(r.mode).name, "كمل " + ago(r.created), null, ["تفرّج", () => openViewer(r.id), "pill"], ["نحّيه من هوني", () => { setFresh(fresh().filter(x => x !== r.id)); renderOutbox(); updateCount(); }, "iconbtn", "x"])));
}

// ---------------- offline lite mode ----------------
async function runLite({ audioCtx: given, label } = {}) {
  if (busy.fg) return;
  // made right on the tap, so the phone lets the voice play into the recording
  const audioCtx = given || newAudioCtx();
  busy.fg = "lite"; refresh();
  const lite = await import("./js/lite.js");
  progStart(LITE_STEPS, "على تلفونك", { lite: true });
  const ac = new AbortController(); busy.abort = ac;
  const steps = { "نحضّر": 0, "نلوّج": 1, "نقرا": 2, "نسجّل": 3 };
  const t0 = Date.now();
  try {
    const out = await lite.render(files.img, files.audio, {
      preview: $("pCanvas"), strength: +$("strength").value, signal: ac.signal, audioCtx,
      onStage: s => { const k = Object.keys(steps).find(w => s.startsWith(w)); if (k != null) progStep(steps[k]); $("pMsg").textContent = s; },
      onProgress: p => { progBar(p); $("pCanvas").classList.remove("hidden"); },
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
  current = rec; if (!inTool()) { if (MODES[rec.mode] && !OLD.includes(rec.mode)) setMode(rec.mode); openSheet("form"); }
  const M = MODES[rec.mode];
  $("rTitle").textContent = `${M.name} كمل!`;
  $("rWho").textContent = `${rec.score != null ? "⭐ " + rec.score + "/100 · " : ""}${rec.provider} · ${fmtSec(rec.secs || 0)}`;
  const el = await mediaEl(rec); $("rMedia").replaceChildren(el);
  renderCands(rec, $("rCands"), $("rMedia"), v => { current = v; });
  renderLog(rec, $("rLog"));
  $("rWarn").textContent = (rec.warn || []).join(" "); $("rWarn").classList.toggle("hidden", !rec.warn?.length);
  if (el.play) el.play()?.catch(() => {});
  $("result").classList.remove("hidden"); $("form").classList.add("hidden"); $("goWrap").classList.add("hidden");
  tgNote(rec, $("rTgNote"));
  window.scrollTo({ top: 0, behavior: "smooth" });
}
$("rSave").onclick = () => saveRec(current);
$("rShare").onclick = () => shareRec(current);
$("rNew").onclick = () => { $("result").classList.add("hidden"); $("form").classList.remove("hidden"); $("goWrap").classList.remove("hidden"); $("rMedia").replaceChildren(); };

const give = () => import("./js/give.js");
function tgNote(rec, el) {
  el.classList.toggle("hidden", !tg()); el.textContent = "كي تضغط «نزّل»، Telegram ينزّلو في التلفون، ونسخة منّو توصلك في الشات مع Rabyebot.";
}
// 5.9 one way out for everything (js/give.js): in Telegram through the server and the chat, in a browser straight to the downloads
let saving = false;
async function saveRec(rec) {
  if (!rec || saving) return; haptic(); saving = true;
  try { const t = await (await give()).save({ blob: rec.blob || null, url: rec.remoteUrl || "", name: fname(rec), caption: `✅ ${kindOf(rec.mode).name} · تصويرة تحيا`, say: toast }); if (t) toast("⬇️ " + t); }
  catch (e) { logErr("save", e?.message || String(e)); toast("⬇️ ما نزلش: " + (e.message || e)); } finally { saving = false; }
}
async function shareRec(rec) {
  if (!rec) return; haptic(); try { const t = await (await give()).share({ blob: rec.blob || null, url: rec.remoteUrl || "", name: fname(rec) }); if (t) toast("ℹ️ " + t); } catch (e) { toast("ℹ️ " + (e.message || e)); }
}

// ---------------- history & viewer ----------------
async function updateCount() {
  const n = (await db.all("results").catch(() => [])).length;
  const k = fresh().length; $("histCount").textContent = k; $("histCount").classList.toggle("hidden", !k);
  return n;
}
const ago = t => { const s = (Date.now() - t) / 1000;
  return s < 60 ? "توّا" : s < 3600 ? `قبل ${Math.round(s / 60)} د` : s < 86400 ? `قبل ${Math.round(s / 3600)} س` : new Date(t).toLocaleDateString("ar-TN", { day: "numeric", month: "short" }); };
async function renderHistory() {
  const list = await db.all("results");
  const g = $("histGrid"); g.innerHTML = "";
  if (!list.length) { g.innerHTML = `<p class="empty" style="grid-column:1/-1">ما عملت حتى شي مازال.<br>كل فيديو يكمل تلقاه هوني.</p>`; return; }
  for (const r of list) {
    const M = kindOf(r.mode), b = document.createElement("button"); b.className = "tile";
    b.innerHTML = `<img alt=""><em>${ico(M.ic)}</em><span></span>`;
    if (r.thumb) b.querySelector("img").src = URL.createObjectURL(r.thumb);
    b.querySelector("span").textContent = `${M.name} · ${ago(r.created)}`;
    b.onclick = () => openViewer(r.id);
    g.append(b);
  }
}
let viewing = null;
async function openViewer(id) {
  const r = await db.get("results", id); if (fresh().includes(id)) { setFresh(fresh().filter(x => x !== id)); renderOutbox(); updateCount(); } if (!r) return;
  viewing = r; const M = kindOf(r.mode);
  $("vTitle").textContent = M.name;
  $("vMeta").replaceChildren(...[ago(r.created), r.blob ? (r.blob.size / 1e6).toFixed(1) + " MB" : ""].filter(Boolean).flatMap((t, i) => { const b = document.createElement("bdi"); b.textContent = t; return i ? [" · ", b] : [b]; }));
  const el = await mediaEl(r); $("vMedia").replaceChildren(el);
  renderCands(r, $("vCands"), $("vMedia"), v => { viewing = { ...v, id: r.id }; });
  renderLog(r, $("vLog"));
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
    el.querySelector(".t span").textContent = plain(j.title);
    el.querySelector(".p").textContent = j.state === "working" ? pct + "%" : j.score != null ? "⭐ " + Math.round(j.score) + "/10" : "";
    el.querySelector(".s").textContent = plain(stateTxt(j));
    el.querySelector(".bar2 i").style.width = pct + "%";
    const row = el.querySelector(".row2");
    const btn = (t, f) => { const b = document.createElement("button"); b.textContent = plain(t); b.onclick = () => { haptic(); f(); }; row.append(b); };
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
  $("kTitle").textContent = plain(k.title);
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
// Rabyebot's «📂 خدماتي» button opens the app straight on this list (6.12 an address can no longer tell the app which server to use)
(() => {
  const q = new URLSearchParams(location.search);
  if (q.get("open") === "mine") setTimeout(() => openHist("srv"), 300);
})();

// ---------------- 🏗️ the team: the dialogue box of the production and editing engine (2.24) ----------------
// Four agents on the server (🎬 the director, 🧠 the open agent, 🤖 Gemini, 📏 the measurer). He writes what he wants
// made or added; they talk it over here, live; what they decide they do themselves; only new code waits for his «✅ موافق».
const TWHO = { owner: "👤 انت", director: "🎬 المخرج", open: "🧠 المساعد المفتوح", gemini: "🤖 Gemini", measurer: "📏 القيّاس", team: "🤝 الفريق" };
const TST = { auto: "⚡ طبّقوه وحدهم", skip: "⏭️ موش توّا", waiting: "⏳ يستنّى كلمتك", yes: "✅ وافقت", no: "❌ رفضت" };
const tesc = x => String(x ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let teamT = null, teamSig = "", teamSent = 0;
function teamUI() {                                    // the team is the owner's
  const on = vaultOn() && !!meNow().owner;
  document.querySelector('#groups [data-g="sound"]')?.classList.toggle("hidden", !meNow().owner);
  if (!meNow().owner && mode === "voice") setMode("sync");
  $("openTeam").classList.toggle("hidden", !on);
  if (on && !teamUI.peeked) { teamUI.peeked = true; peekTeam(); }
}
// 3.4: what the engine changed on its own since he last looked: a badge on the team's tab, a card in the chat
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
const PROG_RE = /^(شنو+ة?|شنية|اش|آش|وريني|قلي)?\s*(طور|تعلم|عملتو|زدتو|الجديد|جديد|التطور|التقدم)/i;
// 💬 4.3 the agent in a popup, for everyone: what the page lends it. It is loaded once the page is up, so opening stays light
async function agentUI() {
  const H = await import("./js/helper.js");
  const lacks = () => MODES[mode].needs.filter(k => !files[k]).concat(mode === "avatar" && !AV.blob ? ["avatar"] : []), ago = t => Math.round((Date.now() - t) / 60000);
  AG = H.start({
    server: async () => { const S = await import("./js/server.js"); if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش توّا"); return S; }, err: e => logErr("agent", e.message || e),
    opened: v => { document.body.classList.toggle("ag-open", v); const t = tg(); if (!stack.length) v ? t?.BackButton?.show() : t?.BackButton?.hide(); },
    state: async () => { const me = meNow(), jobs = await db.all("jobs").catch(() => []), res = await db.all("results").catch(() => []), v = files.video;
      return { owner: !!me.owner, service_on_screen: mode, files: { photo: !!files.img, video: v ? /^image\//.test(v.type || "") ? "a photo" : true : false, audio: !!files.audio, avatar: !!AV.blob, own_voice_saved: !!me.voice }, connection: navigator.onLine, server: srvSync() ? "ready" : "not answering yet", left_today: me.left_today,
        jobs: jobs.slice(0, 6).map(j => ({ what: MODES[j.mode]?.name, state: j.status, now: String(srvLive[j.id] || j.error || "").slice(0, 140), min_ago: ago(j.created) })), finished: res.slice(0, 6).map(r => ({ what: r.mode === "studio" ? "المونتاج" : MODES[r.mode]?.name, min_ago: ago(r.created) })) }; },
    make: (m, o) => { if (!MODES[m] || OLD.includes(m) || (m === "voice" && !meNow().owner)) throw new Error("هذي ما عنديش"); if (o.move) setMove(o.move); if (o.secs) setMoveSec(o.secs > 4 ? 6 : 3); if (o.size) setSize(o.size); if (m === "enh" && o.look) setLook(o.look); if (o.style) setCStyle(o.style); if (m === "cap") { setCZoom(o.zoom ? "1" : "0"); if (o.title) $("capTitle").value = o.title; } openTool(m); return lacks(); },
    need: k => { const b = (n, id, soft) => [n, () => $(id).click(), soft]; if (k !== "audio") return [k === "img" ? b("اختار التصويرة", "img") : k === "avatar" ? b("اختار شخصيتك", "avFile") : b(mode === "enh" ? "اختار التصويرة ولا الفيديو" : "اختار الفيديو", "vid")];
      return [["سجّل صوتك", x => { $("recBtn").click(); clearInterval(x.t); x.t = setInterval(() => { const on = rec?.state === "recording"; x.textContent = on ? "وقّف التسجيل" : "سجّل صوتك"; if (!x.isConnected) clearInterval(x.t); }, 300); }], b("ملف صوت", "aud", true)]; },
    go: () => $("go").click(),
    place: w => { const u = { moulds: "studio.html#moulds", films: "studio.html#films", copy: "studio.html#copy", studio: "studio.html" }[w]; if (u) { location.href = u; return; } AG.close(); ({ mine: () => openHist(), settings: () => openSet(), gym: () => $("toGym").click(), film: () => $("toFilm").click(), paint: () => $("toPaint").click(), fix: () => $("toFix").click(), learnt: () => $("toLearn").click(), projects: () => { if ($("myProj").classList.contains("hidden")) { AG.open(); AG.log("", "ما عندك حتى مشروع محفوظ توّا. اكتب فكرة ونبداو واحد."); } else { $("tabHome").click(); $("myProj").scrollIntoView({ behavior: "smooth", block: "start" }); } } })[w]?.(); },
    open: w => { if (w === "studio") { location.href = "studio.html"; return; } AG.close(); if (w === "mine") openHist(); if (w === "settings") openSet(); if (w === "team") $("openTeam").click(); },
    jobs: async () => (await db.all("jobs")).filter(j => j.status === "server" || j.status === "running").map(j => ({ name: MODES[j.mode]?.name, stop: async () => { if (j.status === "running") return busy.abort?.abort(); (await import("./js/server.js")).cancel(j.srvId); await db.del("jobs", j.id); delete srvLive[j.id]; renderOutbox(); } })),
    retry: async () => { const j = (await db.all("jobs")).find(j => j.status === "failed" || j.status === "paused"); if (!j) return false; j.status = "queued"; j.error = null; await db.put("jobs", j); busy.fg = j.id; processQueue(); return true; },
    team: async text => { const fd = new FormData(); fd.append("init_data", idData()); fd.append("text", text); const r = await fetch(botUrl() + "/team/chat", { method: "POST", body: fd }).catch(() => null); if (r?.ok) teamSent = Date.now(); else AG.log("", r?.status === 409 ? "الفريق يتناقش على حاجة أخرى توّا، عاود بعد دقيقة." : "ما وصلتش للفريق، عاود."); return !!r?.ok; },
    studio: async (use, ask, shelf) => { let b = use === "file" ? files.video || files.img : null; if (use === "last" || (use === "file" && !b)) b = (await db.all("results").catch(() => [])).find(r => r.blob && (r.kind === "video" || r.kind === "image"))?.blob; if (b) await (await caches.open("taswira-pass")).put("/in", new Response(b, { headers: { "content-type": b.type || "video/mp4" } })); sessionStorage.setItem("studio_in", JSON.stringify({ file: !!b, ask, shelf })); location.href = "studio.html"; },
  });
  $("agFab").insertAdjacentHTML("beforeend", "<span>المساعد</span>"); AG.named(); { const q = new URLSearchParams(location.search), id = q.get("v") || ""; if (q.get("open") === "mate" && /^\w{8,40}$/.test(id)) { const nth = /^\d$/.test(q.get("i") || "") ? q.get("i") : null; q.delete("open"); q.delete("v"); q.delete("i"); history.replaceState(history.state, "", location.pathname + (q.size ? "?" + q : "") + location.hash); AG.from(id, nth); } else if (/^(settings|gym|learnt|mine)$/.test(q.get("open") || "")) { const w = q.get("open"); q.delete("open"); history.replaceState(history.state, "", location.pathname + (q.size ? "?" + q : "") + location.hash); setTimeout(() => ({ mine: () => openHist(), settings: () => openSet(), gym: () => $("toGym").click(), learnt: () => $("toLearn").click() })[w](), 60); } } view(); renderOutbox();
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
  $("tProps").innerHTML = (d.proposals || []).map(p => `<div class="prop ${String(p.state).replace(/\W/g, "")}"><b>${ico(p.kind === "setting" ? "gear" : p.kind === "video" ? "film" : "cube")} اقتراح ${+p.n || 0}: ${tesc(p.label)}</b>` +
    (p.why ? `<div class="why">${tesc(p.why)}</div>` : "") + (p.how ? `<div class="why">${tesc(p.how)}</div>` : "") +
    (p.state === "waiting" ? `<div class="row"><button class="btn sm" data-n="${+p.n || 0}" data-y="1">${ico("check")} موافق</button><button class="btn sm ghost" data-n="${+p.n || 0}" data-y="0">${ico("x")} لا</button></div>`
      : `<div class="why">${TST[p.state] || ""}</div>` + (p.state === "auto" && p.kind === "setting" ? `<div class="row"><button class="btn sm ghost" data-n="${+p.n || 0}" data-y="0">رجّع كيف ما كان</button></div>` : "")) + `</div>`).join("");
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
$("tChips").querySelectorAll("[data-q]").forEach(b => b.onclick = () => {
  haptic(); const q = b.dataset.q;
  if (q === "prog") { teamProg = true; teamSig = ""; loadTeam(); return; }
  closeAll().then(() => {
    if (q === "mine") openHist(); else { openTool(q); toast(q === "avatar" ? "🧑 ابعث صوت برك وشخصيتك تحكي بيه" : q === "cap" ? "✍️ حطّ الفيديو، اختار الشكل، واضغط «ابدا»" : "حطّ الملفات واضغط «ابدا»"); }
  });
});
$("tSend").onclick = async () => {
  const text = $("tSay").value.trim(); if (!text) return;
  if (text.length <= 40 && PROG_RE.test(text)) { $("tSay").value = ""; teamProg = true; teamSig = ""; loadTeam(); return; }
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
$("tok").value = keys.get("hf_token");
$("gkey").value = keys.get("gemini_key");
$("gkey").onchange = () => { keys.set("gemini_key", $("gkey").value); localStorage.removeItem("gemini_model"); toast("🤖 مفتاح Gemini تسجّل"); };
$("tok").onchange = () => { keys.set("hf_token", $("tok").value); toast("🔑 تسجّل"); setMode(mode); };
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
  $(id).classList.add("open"); stack.push(id); if (id === "form") view();
  history.pushState({ sheet: id }, "");
  tg()?.BackButton?.show();
}
function closeSheet() { if (stack.length) history.back(); }
addEventListener("popstate", () => {
  const id = stack.pop(); if (!id) return;
  $(id).classList.remove("open");
  if (id === "form") { view(); leaveTool(); }
  if (id === "viewSheet") $("vMedia").replaceChildren();
  if (id === "srvSheet") $("kMedia").replaceChildren();
  if (id === "histSheet") clearTimeout(mineT);
  if (id === "gymSheet") { gymEnd?.(); gymEnd = null; $("gymBox").replaceChildren(); gymUI(); }
  if (id === "fastSheet") { fastEnd?.(); fastEnd = null; $("fastBox").replaceChildren(); fastUI(); }
  if (id === "paintSheet") { paintEnd?.(); paintEnd = null; $("paintBox").replaceChildren(); }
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
const plain = t => String(t ?? "").replace(/[\p{Extended_Pictographic}\u{1F1E6}-\u{1F1FF}\uFE0F\u200D]/gu, "").replace(/\s{2,}/g, " ").replace(/^[\s·:]+|[\s·]+$/g, "");
function toast(msg, onTap) {
  const el = $("toast"); el.textContent = plain(msg); el.classList.add("show");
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
  $("net").classList.toggle("hidden", on); $("net").classList.add("off");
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
  t.BackButton?.onClick(() => stack.length ? closeSheet() : AG?.close());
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
  updateCount(); renderOutbox(); setTimeout(srvPoll, 3000); agentUI().catch(e => logErr("agent", e.message));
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
    teamUI(); gymUI(); paintUI(); fastUI(); limitsUI(me); refresh(); import("./js/renew.js").then(R => S.late() && R.offer()).catch(() => {});
    const M = MODES[mode]; if (M.vid) $("vidLbl").innerHTML = `${ico("film")} ${M.vid} <span class="muted">${vidHint(mode)}</span>`;
  } catch (e) { logErr("connect", e?.message || e); }
}
function limitsUI(me = meNow()) {
  const el = $("sLimits"); if (!el) return;
  el.textContent = !me || me.owner || me.per_day == null ? "" :
    `باقيلك اليوم ${me.left_today} من ${me.per_day} خدمات بلاش. الفيديو حتى ${Math.round(me.lipsync_sec)} ثانية، والـ 4K حتى ${Math.round(me.enh_sec)} ثانية.`;
}
function openGuide() { openSheet("guideSheet"); }
$("guideGo").onclick = () => { haptic("success"); closeSheet(); };
// a face talks or moves only when it is his own or he has the leave of the one it belongs to; asked once, when it is needed
const FACE = ["talk", "hands", "move", "body", "sync", "avatar", "lite"], agreed = () => localStorage.getItem("consent") === "1";
let onYes = null;
function askFace(then) { onYes = then; openSheet("consentSheet"); }
$("consentYes").onclick = () => { localStorage.setItem("consent", "1"); haptic("success"); const f = onYes; onYes = null; if (f) addEventListener("popstate", () => setTimeout(f, 0), { once: true }); closeSheet(); };
addEventListener("online", () => { if (!hasId()) connect(); });
start();

// ---------------- the tab bar ----------------
$("tabHome").onclick = () => { haptic(); window.scrollTo({ top: 0, behavior: "smooth" }); };

// ---------------- 6.0 the projects, and a video to copy: chosen here, opened there ----------------
const PJ = () => import("./js/projects.js"), dur = s => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
const when = t => { const d = Math.floor((new Date().setHours(0, 0, 0, 0) - new Date(t).setHours(0, 0, 0, 0)) / 864e5); return d <= 0 ? "اليوم" : d === 1 ? "البارح" : d < 7 ? `عندو ${d} أيام` : new Date(t).toLocaleDateString("fr-FR", { day: "2-digit", month: "2-digit" }); };
async function renderProjects() {
  const l = await PJ().then(P => P.list()).catch(() => []), far = CL ? CL.away(l) : []; $("myProj").classList.toggle("hidden", !l.length && !far.length);
  $("projs").replaceChildren(...l.slice(0, 40).map(x => { const d = document.createElement("div"), a = document.createElement("a"), p = document.createElement(x.pic ? "img" : "span"), b = document.createElement("b"), s = document.createElement("small"), m = document.createElement("button"); d.className = "pj"; a.href = "studio.html#p=" + x.id; if (x.pic) { p.src = x.pic; p.alt = ""; } else p.innerHTML = ico("film"); b.textContent = x.n || (x.k === "copy" ? "نسخة من فيديو" : "مونتاج"); s.textContent = `${dur(x.d || 0)} · ${when(x.at)}`; a.append(p, b, s); m.innerHTML = ico("dots"); m.setAttribute("aria-label", `أكثر على ${b.textContent}`); m.onclick = () => { haptic(); openProj(x, b.textContent); }; d.append(a, m); return d; }), ...far.slice(0, 40).map(x => { const d = document.createElement("div"), a = document.createElement("button"), p = document.createElement(x.pic ? "img" : "span"), b = document.createElement("b"), s = document.createElement("small"); d.className = "pj far"; a.type = "button"; if (x.pic) { p.src = x.pic; p.alt = ""; } else p.innerHTML = ico("send"); b.textContent = x.n || "مونتاج"; s.textContent = "في Telegram، اضغط يرجع"; a.append(p, b, s); a.onclick = async () => { if (a.disabled) return; haptic(); a.disabled = true; try { await CL.bring(x.id, t => { s.textContent = t; }); location.href = "studio.html#p=" + x.id; } catch (e) { s.textContent = e.message; a.disabled = false; toast(e.message, 7000); } }; d.append(a); return d; }));
}
// 🗄️ 8.1 the projects are kept in the person's own discussion with the bot (js/cloud.js)
let CL = null; const cloudUI = st => { const n = $("projCloud"), b = n.querySelector("button"), t = CL.line(st); n.classList.toggle("hidden", !t); n.querySelector("span").textContent = t?.text || ""; b.classList.toggle("hidden", !t?.act); b.textContent = t?.act || ""; b.onclick = () => { haptic(); CL.press(st, cloudUI); }; };
async function cloudGo() { const [C, S] = await Promise.all([import("./js/cloud.js"), import("./js/server.js")]); if (!S.hasChat()) return; CL = C; await C.wake(cloudUI, renderProjects); }
let pj = null;
function openProj(x, n) { pj = x; $("pjTitle").textContent = n; $("pjName").value = x.n || ""; $("pjName").placeholder = n; openSheet("projSheet"); }
$("pjName").onchange = async () => { const n = $("pjName").value.trim(); if (pj && n) { await (await PJ()).rename(pj.id, n); $("pjTitle").textContent = n; renderProjects(); } };
$("pjOpen").onclick = () => { location.href = "studio.html#p=" + pj.id; };
$("pjTwin").onclick = async () => { const id = await (await PJ()).twin(pj.id); if (id) location.href = "studio.html#p=" + id; };
$("pjDel").onclick = async () => { if (!(await ask(`نمسحو «${$("pjTitle").textContent}»؟ ما يرجعش.`))) return; const gone = await PJ().then(P => P.read(pj.id)); await (await PJ()).remove(pj.id); CL?.gone(pj.id, gone); closeSheet(); renderProjects(); toast("تمسح"); };
// 🌊 8.0 real photos -> the editor, where they move at once (js/alive.js)
$("toAlive").onclick = () => { haptic(); $("liveFile").click(); };
$("toFazat").onclick = () => { haptic(); $("fazatFile").click(); };      // 10.1 a photo or a video, and the page of the moves opens on it
$("fazatFile").onchange = async e => { const f = e.target.files[0]; e.target.value = ""; if (!f) return; toast("نحلّو الفازات..."); try { await (await PJ()).pass({ what: "fazat", files: [f] }); location.href = "studio.html#in"; } catch (x) { logErr("fazat", x?.message || x); toast("التلفون ما عندوش بلاصة كافية للملف"); } };
$("liveFile").onchange = async e => { const l = [...e.target.files].filter(f => /^image\//.test(f.type)).slice(0, 12); e.target.value = ""; if (!l.length) return; toast(l.length > 1 ? "نحلّو التصاور..." : "نحلّو التصويرة..."); try { await (await PJ()).pass({ what: "alive", files: l }); location.href = "studio.html#in"; } catch (x) { logErr("alive", x?.message || x); toast("التلفون ما عندوش بلاصة كافية للتصاور"); } };
$("toCopy").onclick = () => { haptic(); $("copyFile").click(); };
// 🎬 6.11 one sentence -> a whole video (js/maker.js in the editor)
const mkGo = async t => { t = (t || "").trim(); if (!t) return $("mkSay").focus(); haptic(); const w = wants(t) || (!talker(t) && t.length < 70 ? wants("فيديو على " + t) : null); if (w && !w.host && meNow().owner && navigator.onLine) try { await (await import("./js/server.js")).director(); $("mkSay").value = ""; sessionStorage.setItem("director_go", wants(t) ? t : "فيديو على " + t); return void (location.href = "studio.html#film"); } catch {} sessionStorage.setItem("studio_in", JSON.stringify({ file: false, ask: w && !wants(t) ? "فيديو على " + t : t })); location.href = "studio.html"; };
$("mk").onsubmit = e => { e.preventDefault(); mkGo($("mkSay").value); }; $("mkTry").replaceChildren(...SUGGEST.slice(0, 5).map(t => { const b = document.createElement("button"); b.type = "button"; b.textContent = t.replace(/^فيديو (على )?/, ""); b.onclick = () => mkGo(t); return b; }));
$("copyFile").onchange = async e => { const f = e.target.files[0]; e.target.value = ""; if (!f) return; toast("نحلّو الفيديو..."); try { await (await PJ()).pass({ what: "copy", file: f }); location.href = "studio.html#in"; } catch (x) { logErr("copy", x?.message || x); toast("التلفون ما عندوش بلاصة كافية للفيديو هذا"); } };
// what the app learned from the person: said on the home page, seen and taken out in its sheet
const TS = () => import("./js/taste.js"), things = n => n === 1 ? "حاجة" : n === 2 ? "زوز حوايج" : n < 11 ? n + " حوايج" : n + " حاجة";
async function renderLearnt() { const T = await TS(); await T.wake(); const n = T.count(); $("toLearn").classList.toggle("hidden", !n); $("learnN").textContent = things(n); $("sLearnN").textContent = n ? things(n) : "مازال"; $("learnClear").classList.toggle("hidden", !n); }
$("toLearn").onclick = $("sMine").onclick = async () => { haptic(); await (await TS()).show($("learnList"), renderLearnt); openSheet("learnSheet"); };
$("learnClear").onclick = async () => { if (!(await ask("ننساو كل شي تعلّمناه عليك؟ ما يرجعش."))) return; const T = await TS(); await T.clear(); await T.show($("learnList"), renderLearnt); renderLearnt(); toast("نسينا الكل"); };
// 6.5 the training ground (js/gym.js): the owner's
let gymEnd = null; const gymTold = j => { if (j.level) { localStorage.setItem("gym_level", j.level); gymUI(); } };
function gymUI() { $("toGym").classList.toggle("hidden", !meNow().owner); const l = localStorage.getItem("gym_level"); const up = localStorage.getItem("daily_say"); $("gymN").textContent = l ? `المستوى ${l}${up ? ` ${up}` : ""}` : ""; }
$("toGym").onclick = async () => { haptic(); openSheet("gymSheet"); gymEnd?.(); const [G, S] = await Promise.all([import("./js/gym.js"), import("./js/server.js")]); gymEnd = G.sheet($("gymBox"), S, toast, ask, gymTold); };
gymUI();
// 10.0 the director (js/director.js): the owner's. Its film can go to the editor in its layers
let filmEnd = null; const filmUI = () => $("toFilm").classList.toggle("hidden", !meNow().owner);
const directorOpen = async (first = "", go = false) => { haptic(); openSheet("filmSheet"); filmEnd?.(); const [D, S] = await Promise.all([import("./js/director.js"), import("./js/server.js")]); filmEnd = D.sheet($("filmBox"), S, toast, async () => { (await import("./js/renew.js")).offer(true, true); closeSheet(); }, async f => { await (await PJ()).pass({ what: "film", film: f }); location.href = "studio.html#in"; }, first, go); };
$("toFilm").onclick = () => { haptic(); location.href = "studio.html#film"; }; filmUI();      // 10.2 the director is in the editor, with everything else
if (meNow().owner) { const t = sessionStorage.getItem("director_go"); sessionStorage.removeItem("director_go"); if (t) directorOpen(t, true); }      // one sentence that was written in the editor (js/studio.js)
// 7.0 the painter (js/painter.js): the owner's
let paintEnd = null; const paintUI = () => $("toPaint").classList.toggle("hidden", !meNow().owner);
$("toPaint").onclick = async () => { haptic(); openSheet("paintSheet"); paintEnd?.(); const [P, S] = await Promise.all([import("./js/painter.js"), import("./js/server.js")]); paintEnd = P.sheet($("paintBox"), S, toast, async () => { (await import("./js/renew.js")).offer(true, true); closeSheet(); }); };
paintUI();
// 9.8 the quick free painter (js/fastbrush.js): the owner's
let fastEnd = null; const fastUI = () => { const me = meNow(); $("toFast").classList.toggle("hidden", !me.owner); if (me.owner) import("./js/fastbrush.js").then(F => { $("fastN").textContent = F.line(me); }).catch(() => {}); };
$("toFast").onclick = async () => { haptic(); openSheet("fastSheet"); fastEnd?.(); const [F, S] = await Promise.all([import("./js/fastbrush.js"), import("./js/server.js")]); fastEnd = F.sheet($("fastBox"), S, toast, async () => { (await import("./js/renew.js")).offer(true, true); closeSheet(); }); };
fastUI();
// 8.2 the engineer (js/engineer.js): the owner's
let fixEnd = null; const fixUI = () => $("toFix").classList.toggle("hidden", !meNow().owner);
$("toFix").onclick = async () => { haptic(); openSheet("fixSheet"); fixEnd?.(); const [E, S] = await Promise.all([import("./js/engineer.js"), import("./js/server.js")]); fixEnd = E.sheet($("fixBox"), S, toast, ask, async () => { (await import("./js/renew.js")).offer(true, true); closeSheet(); }); };
fixUI();
renderProjects(); renderLearnt(); setTimeout(() => cloudGo().catch(e => logErr("cloud", e?.message || e)), 1500); addEventListener("pageshow", e => { if (e.persisted) { renderProjects(); renderLearnt(); } });
window.appReady?.();
