// 🎬 4.1 the studio: a video editor on the phone (cut, split, speed, sound, words, pictures, looks), with agents that edit
// in front of the person. The project is plain data; draw() paints any moment of it, for the preview and for the export
// alike, so what is seen is what comes out. Media stay on the phone (IndexedDB), except what a server tool is asked to do.
import * as S from "./server.js";
import * as appDb from "./db.js";
import { encodeWav } from "./media.js";
import * as Give from "./give.js";
import * as Ready from "./ready.js";
import { MUSIC, SFX, music, sfx } from "./sounds.js";
import { MOVES } from "./moves.js";
import { FX, effect } from "./effects.js";
import * as Ideas from "./ideas.js";
import { place as where, SAY } from "./places.js";
import * as Direct from "./direct.js";
import * as Maker from "./maker.js";
import * as Stage from "./stage.js";
import * as Actors from "./actordesk.js";
import * as Voices from "./voices.js";
import { MG, WALLS, design, motion, pageFor, pair, wall, whole } from "./motion.js";
import { film, hole, page, showPics } from "./film.js";
import * as Desk from "./filmdesk.js";
import * as Remix from "./remixdesk.js";
import * as Lines from "./lines.js";
import { arrived } from "./letters.js";
import * as Proj from "./projects.js";
import * as Renew from "./renew.js";
import { popup } from "./chat.js";
import * as Doctor from "./doctor.js";
import * as Trouble from "./trouble.js";
import * as Forge from "./forgedesk.js";
import * as Steady from "./steady.js";
import * as Clear from "./clear.js";
import * as Pen from "./pen.js";
import * as Shop from "./workshop.js";
import * as Cloud from "./cloud.js";
import * as Grown from "./grown.js";
import { briefs, checks, dropBrief, fitMusic, isBrief, runBrief, teamJob } from "./brief.js";
import { TRIED, asksPrompt, seen, sheet, unseen, watch as watchOnce } from "./sense.js";
import * as Lib from "./library.js";
import { EDITION, lessons, teach, understand } from "./orders.js";
import * as Who from "./person.js";
import { VOICES, beat, voice } from "./voice.js";
import { drawText, follow as stick, linesPage, reword, tie } from "./captions.js";
import * as Ent from "./entrances.js";
import * as Mem from "./memory.js";
import { chosen } from "./follow.js";
import { free, order as inOrder } from "./arrange.js";
import * as Gym from "./gym.js";
import * as Hear from "./hear.js";
import * as Pip from "./pip.js";
import * as Over from "./overdraw.js";
import * as Pace from "./pace.js";
import { grasp as understood } from "./grasp.js";
import * as Known from "./known.js";
import * as Daily from "./daily.js";
import { LOOKS, PASS, long, pass, tint } from "./pass.js";
import { tiles } from "./tiles.js";
import { COMES, INKS, face, letters } from "./ink.js";
import * as Mould from "./mould.js";
import * as Mate from "./mate.js";
import * as Bring from "./bring.js";
import { FONTS } from "./letters.js";
import * as Alive from "./alive.js";
import * as AliveDesk from "./alivedesk.js";
import * as Keys from "./frames.js";
import * as Grade from "./grade.js";
import * as Level from "./level.js";
import * as Srt from "./srt.js";
import * as Pro from "./prodesk.js";
import * as Band from "./band.js";
import * as Pilot from "./pilot.js";
import * as Speech from "./speech.js";
import * as SpD from "./speechdesk.js";
import * as Board from "./board.js";
import { known as seenOf } from "./sense.js";

const $ = id => document.getElementById(id), uid = () => "x" + Math.random().toString(36).slice(2, 9), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const tg = () => window.Telegram?.WebApp, haptic = () => { try { tg()?.HapticFeedback?.selectionChanged(); } catch {} };
let PX = 56; const FPS = 30;                   // timeline pixels per second (9.0: two fingers stretch it), pictures per second in the export when nothing else is asked
const RATIOS = { "9:16": [1080, 1920], "1:1": [1080, 1080], "4:5": [1080, 1350], "16:9": [1920, 1080] };
const ZOOMS = { none: "ثابت", in: "يقرّب", out: "يبعد" }, TRANS = { none: "قصّة", fade: "أسود", white: "ضوّ", zoom: "دخلة", blur: "ضباب", shake: "رجّة", ...PASS };
const STYLES = { bold: "عريض", gold: "ذهبي", box: "خانة", neon: "نيون", clean: "بسيط", ...INKS }, POS = { top: "لفوق", mid: "الوسط", low: "لوطى" };
const ANIM = { pop: "تنطّ", words: "كلمة بكلمة", type: "تتكتب", one: "كلمة كبيرة", none: "ثابتة", ...COMES }, MOVE = { bounce: "ينطّ", shake: "يرعش", pulse: "ينبض", none: "ثابت" };
const COLORS = { "": "العادي", "#ffffff": "أبيض", "#ffd23f": "أصفر", "#ff9a3d": "برتقالي", "#ff4d4d": "أحمر", "#ff8ad1": "وردي", "#b07cff": "بنفسجي", "#4da3ff": "أزرق", "#3ddc84": "أخضر", "#151515": "أكحل" };
const EMO = ["🔥", "😂", "❤️", "😍", "👏", "👍", "💯", "✨", "⭐", "🎉", "😱", "🤔", "👀", "💪", "🙏", "😎", "💸", "📌", "👇", "👉", "✅", "❌", "⚡", "🇹🇳"];
// one tap, no AI: the same edits the agents make, already chosen
const TEMPLATES = { tiktok: { n: "سريع ومشوّق", look: "vivid", trans: ["zoom", "shake"], zoom: ["in", "out"], music: "hype", beat: 1, quiet: 1 }, film: { n: "سينما", look: "cinema", trans: ["fade", "blur"], zoom: ["in"], music: "cinema" }, memo: { n: "ذكريات", look: "warm", trans: ["white", "blur"], zoom: ["in", "out"], music: "calm" }, party: { n: "فرح تونسي", look: "vivid", trans: ["zoom", "white"], zoom: ["in", "out"], music: "darb", beat: 1 }, ad: { n: "إعلان", look: "cool", trans: ["zoom", "blur"], zoom: ["in", "out"], music: "trap", beat: 1, quiet: 1 } };

// ------------------------------------------------------------------ storage
const tx = Proj.tx;                            // the projects and their files (js/projects.js)
const blank = () => ({ id: Proj.uid(), ratio: "9:16", clips: [], over: [], texts: [], audio: [], jobs: [] });
let P = blank(), sel = null, T = 0, playing = false, busy = false;
const media = new Map();                       // id -> {id, blob, kind, name, dur, w, h, url, el, img, thumbs, wave}
const undoS = [], redoS = [];
let saveT;
// 8.0 a project carries the invented effects that it uses, so it opens the same on another phone
function keepMade() { const used = new Set([...P.over.map(x => x.fx), ...P.clips.map(c => c.trans)].filter(k => /^mk/.test(k || ""))); if (!used.size) return; Grown.used(used); const has = new Set((P.made || []).map(x => x.id)); for (const x of Forge.mine()) if (used.has(x.id) && !has.has(x.id)) P.made = [Forge.plainOf(x), ...(P.made || [])]; if ((P.made || []).length > 24) P.made = P.made.filter(x => used.has(x.id)).concat(P.made.filter(x => !used.has(x.id))).slice(0, 24); }
const save = () => { keepMade(); clearTimeout(saveT); saveT = setTimeout(() => store(), 250); };
// the project as it is now, with a small picture of it for the home page
let pic0 = { id: "", at: 0 };
async function store() { clearTimeout(saveT); saveT = 0; const p = P, pic = (pic0.id !== p.id || Date.now() - pic0.at > 8000) && !busy ? small() : ""; if (pic) pic0 = { id: p.id, at: Date.now() }; try { await Proj.write(p, { d: total(p), ...(pic && { pic }) }); Cloud.soon(); } catch { toast("ما بقاتش بلاصة في التلفون"); } }
function small() { if (!P.clips.length) return ""; const c = document.createElement("canvas"), g = c.getContext("2d", { willReadFrequently: true }); c.height = 192; c.width = Math.round(192 * cv.width / cv.height); if (c.width > 192) { c.height = Math.round(192 * 192 / c.width); c.width = 192; } g.drawImage(cv, 0, 0, c.width, c.height); const d = g.getImageData(0, 0, c.width, c.height).data; let v = 0; for (let i = 0; i < d.length; i += 40) v += d[i] + d[i + 1] + d[i + 2]; return v / (d.length / 40) > 24 ? c.toDataURL("image/jpeg", .72) : ""; }
const mark = () => { undoS.push(JSON.stringify(P)); if (undoS.length > 80) undoS.shift(); redoS.length = 0; };
function backTo(n) { const was = busy; busy = false; for (let i = undoS.length; i > Math.max(0, n) && undoS.length; i--) step(undoS, redoS); busy = was; }      // as it was before all of this, even in the middle of a work
function step(from, to) { if (!from.length || busy) return; to.push(JSON.stringify(P)); const jobs = P.jobs; P = JSON.parse(from.pop()); P.jobs = jobs; sel = null; if (dxAuto && from === undoS && JSON.stringify(P) === dxAuto.was) { for (const x of dxAuto.l) { Doctor.learn(x.k, false); Doctor.fine(x.key); } dxAuto = null; } changed(); }
const edit = f => { mark(); f(); changed(); };

// ------------------------------------------------------------------ the timeline's arithmetic
const len = c => (c.out - c.in) / (c.speed || 1);
const starts = (p = P) => { let t = 0; return p.clips.map(c => { const s = t; t += len(c); return s; }); };
const total = (p = P) => p.clips.reduce((s, c) => s + len(c), 0);
const at = (t, p = P) => { let s = 0; for (const c of p.clips) { const l = len(c); if (t < s + l) return { c, s, l, x: t - s }; s += l; } const c = p.clips.at(-1); return c ? { c, s: s - len(c), l: len(c), x: len(c) - 1e-3 } : null; };
const find = id => { for (const k of ["clips", "over", "texts", "audio"]) { const i = P[k].findIndex(x => x.id === id); if (i >= 0) return { k, i, x: P[k][i] }; } return null; };
const fmt = (t, d = 0) => `${Math.floor(t / 60)}:${(t % 60).toFixed(d).padStart(d ? 4 : 2, "0")}`;

function splitAt(t) {
  const h = at(t); if (!h || h.x < 0.08 || h.l - h.x < 0.08) return false;
  const c = h.c, m = Pace.sec(c, h.x), [c1, c2] = Pace.cut(c, h.x), b = { ...c, id: uid(), in: m, ...c2, trans: "none", ...(c.bed && { bed: { ...c.bed, in: c.bed.in + h.x * (c.bed.speed || 1) } }) };
  delete b.fi; delete c.fade; Object.assign(c, c1); c.out = m; P.clips.splice(P.clips.indexOf(c) + 1, 0, b); return true;
}
// removes a stretch of the timeline; what is after it (words, sounds, pictures) comes along
const CRUMB = .3;                              // a piece shorter than this is only a blink on the screen: a cut takes it along
function cutRange(a, b) {
  const st0 = starts(); P.clips.forEach((c, i) => { const s = st0[i], e = s + len(c); if (e - s < CRUMB * 2) return; if (a > s && a - s < CRUMB && b > a) a = s; if (b < e && e - b < CRUMB && b > s) b = e; });
  splitAt(a); splitAt(b); const st = starts();
  P.clips = P.clips.filter((c, i) => { const m = st[i] + len(c) / 2; return m < a || m > b; });
  const w = b - a, map = t => t <= a ? t : t >= b ? t - w : a;
  for (const k of ["texts", "over"]) P[k] = P[k].map(x => { if (x.src) return x; const s = map(x.at), e = map(x.at + x.d); return { ...x, at: s, d: e - s, ...(Keys.has(x) && { kf: x.kf.map(q => ({ ...q, t: Math.max(0, map(x.at + q.t) - s) })) }), ...(x.in != null && x.at >= a && x.at < b && { in: x.in + (b - x.at) * (x.speed || 1) }) }; }).filter(x => x.d > 0.15);
  P.audio = P.audio.flatMap(x => {
    const e = x.at + x.out - x.in; if (e <= a) return [x]; if (x.at >= b) return [{ ...x, at: x.at - w }];
    if (P.keepMusic || x.music) return [{ ...x, at: Math.min(x.at, a) }];             // music plays on under a cut
    const r = []; if (x.at < a - 0.05) r.push({ ...x, out: x.in + a - x.at, ...(x.fade && { fade: 0 }) }); if (e > b + 0.05) r.push({ ...x, id: r.length ? uid() : x.id, at: a, in: x.in + b - x.at, ...(x.fi && { fi: 0 }) }); return r;
  });
  stick(P, media); return a;
}
// the crumbs earlier cuts left between the pieces of a video
function tidy() { let n = 0; for (let i = P.clips.length - 1; i >= 0 && P.clips.length > 1; i--) { const l = len(P.clips[i]); if (l < CRUMB) { const s = starts()[i]; cutRange(s, s + l); n++; } } return n; }

// ------------------------------------------------------------------ media
async function load(rec) {
  const m = { ...rec, url: URL.createObjectURL(rec.blob), thumbs: [], wave: null }; media.set(m.id, m);
  if (m.kind === "image") { m.img = await createImageBitmap(m.blob, { imageOrientation: "from-image" }); m.w = m.img.width; m.h = m.img.height; m.dur = 0; }
  else {
    const el = m.el = document.createElement(m.kind === "video" ? "video" : "audio"); el.preload = "auto"; el.playsInline = true; el.src = m.url;
    await new Promise((ok, no) => { el.onloadedmetadata = ok; el.onerror = () => no(new Error("ما نجّمناش نقراو الملف هذا")); setTimeout(() => no(new Error("الملف ما تحلّش")), 15000); });
    if (!isFinite(el.duration)) { el.currentTime = 1e7; await new Promise(r => { el.ondurationchange = () => isFinite(el.duration) && r(); setTimeout(r, 4000); }); el.currentTime = 0; }
    m.dur = isFinite(el.duration) ? el.duration : 1; m.w = el.videoWidth / (m.ov ? 2 : 1); m.h = el.videoHeight;
    for (const e of ["seeked", "loadeddata"]) el.addEventListener(e, () => { if (!playing) paint(); });
    if (el.requestVideoFrameCallback) { const see = (n, q) => { m.seen = q.mediaTime; if (!playing && P.words?.[m.id]) paint(); el.requestVideoFrameCallback(see); }; el.requestVideoFrameCallback(see); }
  }
  dress(m); return m;
}
async function dress(m) {                       // film strip and sound wave, quietly
  try {
    if (m.kind === "image") m.thumbs = [m.img];
    if (m.kind === "video") {
      const v = document.createElement("video"); v.muted = true; v.playsInline = true; v.src = m.url; await new Promise((r, j) => { v.onloadeddata = r; v.onerror = j; });
      const n = clamp(Math.ceil(m.dur), 1, 40);
      for (let i = 0; i < n; i++) { v.currentTime = (i + .5) * m.dur / n; await new Promise(r => { v.onseeked = r; setTimeout(r, 1500); }); const c = document.createElement("canvas"); c.height = 116; c.width = Math.round(116 * m.w / m.h) || 65; c.getContext("2d").drawImage(v, 0, 0, c.width, c.height); c.at = (i + .5) * m.dur / n; m.thumbs.push(c); if (i % 6 === 5) lanes(); }
      v.removeAttribute("src"); v.load();
    }
    lanes();
    if (m.kind !== "image") {
      const b = await decode(m).catch(() => null); if (!b) { m.mute = true; return; }
      const d = b.getChannelData(0), h = Math.round(b.sampleRate / 50), w = new Float32Array(Math.ceil(d.length / h)); let top = 0.02;
      for (let i = 0; i < w.length; i++) { let s = 0; const e = Math.min(d.length, (i + 1) * h); for (let j = i * h; j < e; j++) s += d[j] * d[j]; w[i] = Math.sqrt(s / h); top = Math.max(top, w[i]); }
      m.wave = w.map(v => v / top); m.loud = top; lanes();
    }
  } catch {}
}
let dctx; const bufs = new Map();
async function decode(m) {                      // the whole sound of a file; the last few are kept
  if (bufs.has(m.id)) return bufs.get(m.id);
  dctx ??= new OfflineAudioContext(1, 1, 32000);
  const p = m.blob.arrayBuffer().then(a => dctx.decodeAudioData(a)); bufs.set(m.id, p); if (bufs.size > 4) bufs.delete(bufs.keys().next().value); p.catch(() => bufs.delete(m.id)); return p;
}
async function addMedia(blob, name = "", more = {}) { Renew.rest();
  const kind = /^image/.test(blob.type) ? "image" : /^audio/.test(blob.type) ? "audio" : "video", rec = { id: uid(), blob, kind, name: name.slice(0, 40), at: Date.now(), ...more };
  const m = await load(rec); await tx("media", "readwrite", s => s.put(rec)); return m;
}
// a file that something was found out about is written again, with all that is known of it
const keepMedia = m => { const { id, blob, kind, name, from, tone, at, ov, face, faceTo, faceS, lib } = m; return tx("media", "readwrite", s => s.put({ id, blob, kind, name, from, tone, ...(lib && { lib }), ...(at && { at }), ...(ov && { ov }), ...(face && { face, faceTo, faceS }), ...(m.al && { al: Alive.plainOf(m.al) }), ...(m.say && { say: m.say }), ...(m.rig && { rig: m.rig }), ...(m.sh && { sh: m.sh }) })).catch(() => {}); };
const clipOf = m => ({ id: uid(), m: m.id, in: 0, out: m.kind === "image" ? 4 : m.dur, speed: 1, vol: 1, look: "none", zoom: m.kind === "image" ? "in" : "none", trans: "none" });

async function pickMain(files) {
  if (!files.length) return; toast("نحضّرو الملفات...");
  const got = []; for (const f of files) try { got.push(await addMedia(f, f.name)); } catch (e) { toast(e.message || "ملف ما تحلّش"); }
  if (!got.length) return;
  const first = !P.clips.length; edit(() => { const h = at(T), i = P.clips.length ? (T >= total() - 0.05 ? P.clips.length : P.clips.indexOf(h.c) + (h.x > h.l / 2 ? 1 : 0)) : 0;
    if (!P.clips.length) { const m = got[0], r = m.w / m.h; P.ratio = r > 1.3 ? "16:9" : r > 0.9 ? "1:1" : r > 0.7 ? "4:5" : "9:16"; }
    P.clips.splice(i, 0, ...got.map(clipOf)); if (first && !later && !ag.isOpen && got.some(m => m.kind === "video")) panel = "new"; });
  toast(got.length > 1 ? `زدنا ${got.length} ملفات` : "زدناه"); if (later) { const t = later; later = ""; ask(t, null, true); } return got;
}

// ------------------------------------------------------------------ drawing one moment
const cv = $("cv"), cx = cv.getContext("2d"), shown = m => Math.abs((m.seen ?? -9) - m.el.currentTime) < .06 ? m.seen : m.el.currentTime;
// 🎥 8.0 a frame of a shaky video put back where a steady hand would have it (js/steady.js); its edges stay out of sight
function still1(g, f, x, y, w, h, o) {
  if (!o) return g.drawImage(f, x, y, w, h); const q = look1([.5 + o.x, .5 + o.y], o.c), flip = o.c.flip ? -1 : 1; g.save(); if (!o.full) { g.beginPath(); g.rect(x, y, w, h); g.clip(); } g.translate(x + w / 2 + (q[0] - .5) * w, y + h / 2 + (q[1] - .5) * h); g.rotate(o.r * flip); g.scale(o.z, o.z); g.drawImage(f, -w / 2, -h / 2, w, h); g.restore();
}
// the picture of one piece, without what lies over it
function base(g, W, H, { c, x, l }, t, f, m, sec, p) {
  if (c.wall) { c.wall === "own" ? page(g, W, H, c.own, t) : wall(g, W, H, c.wall, t); if (c.own?.slot && p === P) hole(g, W, H, c.own); for (const o of [...p.over, ...p.texts]) if (o.behind && !o.fx && !o.off && t >= o.at && t < o.at + o.d) item(g, W, H, o, t, p); const e = c.trans === "fade" || c.trans === "white" ? clamp(x / .4, 0, 1) : 1; if (e < 1) { g.globalAlpha = 1 - e; g.fillStyle = c.trans === "fade" ? "#000" : "#fff"; g.fillRect(0, 0, W, H); g.globalAlpha = 1; } }
  else if (f && m) {
    const [w0, h0] = size(c, m), cover = Math.max(W / w0, H / h0), fit = Math.min(W / w0, H / h0), path = c.track && m.face?.length ? m.face : null, full = path || c.fit === "fill" || cover / fit < 1.45 && !c.fit, bg = c.bg && c.bg.k !== "none" ? c.bg : null, behind = [...p.over.filter(o => o.behind && !o.fx), ...p.texts.filter(x => x.behind && !x.off)].filter(o => t >= o.at && t < o.at + o.d), key = c.key && f !== m.img && f !== m.el ? 1 : 0, cut = !key && (bg || behind.length) && who(p), fr = Keys.has(c) || c.fr ? Keys.at(c, "clip", sec) : null;
    const q = x / l, tr = c.trans !== "none" ? clamp(x / 0.4, 0, 1) : 1, e = 1 - (1 - tr) ** 3;
    let z = c.live && m.al ? 1 : c.zoom === "in" ? 1 + 0.12 * q : c.zoom === "out" ? 1.12 - 0.12 * q : 1; if (c.trans === "zoom") z *= 1.35 - 0.35 * e; const jx = c.trans === "shake" ? Math.sin(x * 90) * (1 - tr) * W * .03 : 0, a = c.adj;
    if (path) z *= c.track === "near" ? clamp(.3 * H / (m.faceS * m.h * cover), 1.04, 2.4) : cover / fit < 1.2 ? 1.22 : 1.04; const s = (full ? cover : fit) * z * (fr?.s ?? 1), face = path && look1(Who.faceAt(path, sec), c), hold = c.steady && !path && m.kind === "video" ? Steady.at(m.sh, sec) : null, px = (face ? clamp(W / 2 - face[0] * w0 * s, Math.min(0, W - w0 * s), Math.max(0, W - w0 * s)) : (W - w0 * s) / 2) + (fr ? fr.x * W : 0), py = (face ? clamp(H * .4 - face[1] * h0 * s, Math.min(0, H - h0 * s), Math.max(0, H - h0 * s)) : (H - h0 * s) / 2) + (fr ? fr.y * H : 0), lone = fr && (px > 1 || py > 1 || px + w0 * s < W - 1 || py + h0 * s < H - 1 || Math.abs(fr.r) > .3 || fr.a < .99); g.filter = [LOOKS[c.look]?.[1], a && `brightness(${a.b}) contrast(${a.c}) saturate(${a.s})`, c.trans === "blur" && e < 1 && `blur(${((1 - e) * W * .03).toFixed(1)}px)`].filter(Boolean).join(" ") || "none"; const tone = g.filter; if ((!full || lone && !path) && !bg && !key) { const s = cover * 1.1; g.filter = "blur(24px) brightness(.45)"; g.drawImage(f, (W - w0 * s) / 2, (H - h0 * s) / 2, w0 * s, h0 * s); g.filter = tone; }      // what is beside a picture that doesn't fill the frame
    const held1 = paint => { if (!fr || !fr.r && fr.a > .996) return paint(); g.save(); g.globalAlpha = fr.a; const cx = px + w0 * s / 2, cy = py + h0 * s / 2; g.translate(cx, cy); g.rotate(fr.r * Math.PI / 180); g.translate(-cx, -cy); try { paint(); } finally { g.restore(); } };
    if (bg && cut) Who.back(g, W, H, bg.k, flt => { const q = full ? s : cover * 1.1; g.filter = [tone !== "none" && tone, flt].filter(Boolean).join(" ") || "none"; g.drawImage(f, full ? px + jx : (W - w0 * q) / 2, full ? py : (H - h0 * q) / 2, w0 * q, h0 * q); g.filter = "none"; }, media.get(bg.m)?.img); else if (key) { g.filter = "none"; if (bg) Who.back(g, W, H, bg.k, flt => { const q = cover * 1.1, raw = m.img || (p === P ? m.el : null) || f; g.filter = flt || "none"; g.drawImage(raw, (W - w0 * q) / 2, (H - h0 * q) / 2, w0 * q, h0 * q); g.filter = "none"; }, media.get(bg.m)?.img); } else held1(() => still1(g, f, px + jx, py, w0 * s, h0 * s, hold && !(bg && cut) ? { ...hold, c, full } : null));
    g.filter = "none"; for (const o of behind) item(g, W, H, o, t, p);
    if (cut) { const k = Math.min(1, w0 * s / w0, h0 * s / h0), me = Who.person(f, Math.round(w0 * k), Math.round(h0 * k), c.id, x, playing, m.kind === "image" && !c.live && !c.talk); if (me) { g.filter = tone; held1(() => still1(g, me, px + jx, py, w0 * s, h0 * s, hold && !bg ? { ...hold, c, full } : null)); g.filter = "none"; } } else if (key) { g.filter = tone; held1(() => still1(g, f, px + jx, py, w0 * s, h0 * s, hold ? { ...hold, c, full } : null)); g.filter = "none"; }
    tint(g, W, H, c.look); if (c.adj) Grade.over(g, W, H, c.adj, t);
    if (e < 1 && (c.trans === "fade" || c.trans === "white")) { g.globalAlpha = 1 - e; g.fillStyle = c.trans === "fade" ? "#000" : "#fff"; g.fillRect(0, 0, W, H); g.globalAlpha = 1; }
  }
}
// 🌊 8.0 the photo as its camera sees it at this moment (js/alive.js); null: it stands still, or it isn't ready yet
function living(c, m, x, l, W, H) {
  if (!c.live || m?.kind !== "image" || !m.al) return null; const turn = (c.rot || 0) % 180, w = turn ? m.h : m.w, h = turn ? m.w : m.h, cover = Math.max(W / w, H / h), fit = Math.min(W / w, H / h), s = c.fit === "fill" || cover / fit < 1.45 && !c.fit || c.track ? cover : fit, f = Alive.frame(m, c.live, x, l, Math.min(m.w, m.w * s * (c.track ? 1.3 : 1)));
  if (!f && !m.al.ready && !m.al.bad && Alive.can()) Alive.open(m.al).then(() => { if (!playing) paint(); }, () => { m.al.bad = true; }); return f;
}
// the last picture of a piece, for the passage to the next one
const tails = new Map(), tailKey = (c, W, p) => c.id + (p === P ? "" : "o") + W;
function keepTail(g, W, H, c, x, p) { const k = tailKey(c, W, p); let q = tails.get(k); if (!q) { if (tails.size > 3) tails.delete(tails.keys().next().value); q = { cv: document.createElement("canvas") }; tails.set(k, q); } if (q.cv.width !== W || q.cv.height !== H) { q.cv.width = W; q.cv.height = H; } q.cv.getContext("2d").drawImage(g.canvas, 0, 0, W, H); q.end = c.out; q.look = c.look; q.x = x; q.l = len(c); }
function tailOf(W, H, c, t, p) {
  const q = tails.get(tailKey(c, W, p)); if (q && q.cv.height === H && q.end === c.out && q.look === c.look && q.l - q.x < .2) return q.cv; const m = media.get(c.m), l = len(c), x = Math.max(0, l - .05), k = document.createElement("canvas"); k.width = W; k.height = H; const g = k.getContext("2d"), f = Stage.face(c, m, t - .05, p, W * 1.1) || living(c, m, x, l, W, H) || m?.img || little(c, Pace.sec(c, x)); if (!f && !c.wall) return null; base(g, W, H, { c, x, l }, t - .05, graded(c, m, f && (c.rot || c.flip) ? turned(f, m, c) : f, W, H, p, Pace.sec(c, x)), m, Pace.sec(c, x), p); keepTail(g, W, H, c, x, p); return k;
}
function draw(g, W, H, t, src, p = P) {
  g.globalAlpha = 1; g.filter = "none"; g.fillStyle = "#000"; g.fillRect(0, 0, W, H); const h = at(t, p); if (!h) return;
  const { c, x, l } = h, sec = Pace.sec(c, x), m = media.get(c.m), f00 = Stage.face(c, m, t, p, W * 1.1) || living(c, m, x, l, W, H) || src(c, sec), ch = f00 && m && p.words?.[c.m], f0 = ch ? Lines.on(f00, m, ch, f00 === m.el ? shown(m) : f00.at ?? sec, W, H, { out: p !== P, playing: p === P && playing }) : f00, f1 = f0 && m && (c.rot || c.flip) ? turned(f0, m, c) : f0, f = f1 && m && c.wear && worn(p) ? wearing(f1, c, m, x, W, H) : f1;
  base(g, W, H, h, t, graded(c, m, crisp(c, m, f, W, H, !!m?.img && f === m.img), W, H, p, sec), m, m?.kind !== "video" || !f00 ? sec : f00 === m.el ? shown(m) : f00.at ?? sec, p);      // the second of the very frame that is drawn
  // 6.8 both pictures at once: the last one of the piece before was kept while it was drawn; when the white line jumps right into the passage, its film strip gives one
  const i = p.clips.indexOf(c), nx = p.clips[i + 1]; if (nx && PASS[nx.trans] && x > l - .35) keepTail(g, W, H, c, x, p); if (i > 0 && PASS[c.trans] && x < long(c.trans, l)) { const q = tailOf(W, H, p.clips[i - 1], t - x, p); if (q) pass(g, W, H, c.trans, q, x / long(c.trans, l)); }
  const two = p.over.find(o => o.half && o.half !== "none" && o.m && t >= o.at && t < o.at + o.d); if (two) Pip.squeeze(g, W, H, two.half);
  if (c.bed?.L && m) { const b = media.get(c.bed.m); if (b) { const cover = Math.max(W / b.w, H / b.h), fit = Math.min(W / b.w, H / b.h), s = cover / fit < 1.45 ? cover : fit; g.save(); g.translate((W - b.w * s) / 2, (H - b.h * s) / 2); Lines.over(g, b.id, c.bed.L, p.words?.[b.id], c.bed.in + x * (c.bed.speed || 1), b.w * s, b.h * s, c.id + c.m); g.restore(); } }
  for (const o of p.over) if (o.fx && t >= o.at && t < o.at + o.d) effect(g, W, H, o, t);
  for (const o of p.over) if (!o.fx && !o.behind && t >= o.at && t < o.at + o.d) item(g, W, H, o, t, p);
  for (const x of p.texts) if (!x.off && !x.behind && t >= x.at && t < x.at + x.d) item(g, W, H, x, t, p);
}
// 🔍 8.1 a small or blurred picture that was asked to be clear (js/clear.js); the little pictures of the lanes do without
function crisp(c, m, f, W, H, fixed) { if (!c.hd || !f || !m || W < 300 || strips || !Clear.can()) return f; const [w, h] = size(c, m), s = Math.max(W / w, H / h); return Clear.frame(f, w, h, c.fit === "fill" || s / Math.min(W / w, H / h) < 1.45 && !c.fit || c.track ? s : Math.min(W / w, H / h), c.hd, fixed); }
// 🎨 9.0 its own colours, the look of a file, the green sheet taken away (js/grade.js)
function graded(c, m, f, W, H, p, sec) { if (!f || !m || !Grade.asks(c)) return f; const [w, h] = size(c, m), z = Keys.has(c) || c.fr ? Math.max(1, Keys.at(c, "clip", sec).s) : 1; return Grade.frame(f, w, h, Math.max(w, h) * Math.max(W / w, H / h) * Math.min(2, z), c, p.luts); }
// one text, animation, sticker or picture, with the movements that were learnt (js/entrances.js) when it has some
function item(g, W, H, o, t, p) {
  // 9.0 its keys, how it is turned, how clear it is and what it is mixed with (js/frames.js)
  const kind = o.text != null && !o.mg ? "text" : "over", q = Keys.dress(o, kind, t - o.at); if (Keys.plain(q) || o.mg === "film") return item1(g, W, H, q, t, p); if (media.get(o.m)?.ov) { q.op = 1; delete q.bl; }
  Keys.layer(g, W, H, W * (kind === "text" ? q.px ?? .5 : q.x ?? MG[q.mg]?.x ?? .5), H * (kind === "text" ? q.py ?? { top: .15, mid: .5, low: .8 }[q.pos] ?? .8 : q.y ?? MG[q.mg]?.y ?? .5), q, k => item1(k, W, H, q, t, p));
}
function item1(g, W, H, o, t, p) {
  const h = held(o, p), word = o.text != null && !o.mg, plainly = (k, q = o) => word ? drawText(k, W, H, q, h ? q.at + 1 : t) : put2(k, W, H, q, t, p), mv = o.mv && !h && !media.get(o.m)?.ov && Object.fromEntries(Object.entries(o.mv).map(([k, i]) => [k, p.moves?.[i]]).filter(([, m]) => Ent.okMove(m)));
  if (!mv || !Object.keys(mv).length) return plainly(g); const q = word && mv.in && (o.anim || "pop") === "pop" ? { ...o, anim: "none" } : o;
  Ent.moved(g, mv, t - o.at, o.at + o.d - t, W * (word ? o.px ?? .5 : o.x ?? .5), H * (word ? o.py ?? { top: .15, mid: .5, low: .8 }[o.pos] ?? .8 : o.y ?? .5), Math.min(W, H), k => plainly(k, q));
}
// a clip turned by quarters or mirrored: its picture as it is seen, its size, and where a point of it went
const size = (c, m = media.get(c.m)) => c.rot % 180 ? [m.h, m.w] : [m.w, m.h];
// does this picture fill the frame, or is it shown whole with its edges beside it
const fills = c => { if (!media.get(c.m)) return true; const [w, h] = size(c), [W, H] = RATIOS[P.ratio] || [9, 16], a = Math.max(W / w, H / h) / Math.min(W / w, H / h); return !!c.track || c.fit === "fill" || a < 1.45 && !c.fit; };
let turnC; function turned(f, m, c) { const [w, h] = size(c, m), z = Math.min(1, 1920 / Math.max(w, h)), k = turnC ??= document.createElement("canvas"), W = Math.round(w * z), H = Math.round(h * z); if (k.width !== W || k.height !== H) { k.width = W; k.height = H; } const g = k.getContext("2d"); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); g.translate(W / 2, H / 2); if (c.flip) g.scale(-1, 1); g.rotate((c.rot || 0) * Math.PI / 180); g.drawImage(f, -m.w * z / 2, -m.h * z / 2, m.w * z, m.h * z); return k; }
function look1([x, y, s], c) { const r = ((c.rot || 0) + 360) % 360; [x, y] = r === 90 ? [1 - y, x] : r === 180 ? [1 - x, 1 - y] : r === 270 ? [y, 1 - x] : [x, y]; return [c.flip ? 1 - x : x, y, s]; }
// the model that finds the person comes the first time it is needed; the picture is drawn again when it is there
function who(p) { if (Who.ready()) return true; if (p === P) Who.load().then(() => playing || paint(), e => { if (!who.told) toast(e.message); who.told = true; }); return false; }
function worn(p) { if (Who.wearReady()) return true; if (p === P) Who.loadWear().then(() => playing || paint(), e => { if (!worn.told) toast(e.message); worn.told = true; }); return false; }
function wearing(f, c, m, x, W, H) { const [w, h] = size(c, m), k = Math.min(1, 1.4 * Math.max(W / w, H / h), 1920 / Math.max(w, h)); return Who.dress(f, Math.round(w * k), Math.round(h * k), c.wear.k, c.id, x, playing, !!c.wear.all, m.kind === "image" && !c.live); }
async function setWear(l, k, all) { if (k !== "none") await Who.loadWear(); for (const c of l) k === "none" ? delete c.wear : c.wear = { k, ...(all && { all: true }) }; return k === "none" ? "رجّعت اللبسة كيف ما كانت." : `${all ? "اللبسة ولّات" : "المريول ولّى"} ${Who.WEAR[k][0]}.`; }
// the background said in words: a free picture of it is looked for; without one, the nearest colours
async function backOf(l, o) {
  const key = "bg" + o.q, seen = used[key] ??= []; let got = null; ag.log("المصوّر", `نلوّجو على تصويرة ${o.said || o.q}...`); try { const { look: search } = await import("./finder.js"); try { got = await search("photo", o.q, seen); } catch { got = await S.find("photo", o.q, seen); } } catch {}
  if (!got) { if (o.or) { await setBack(l, o.or); return `ما لقيتش تصويرة ${o.said || ""} توّا، حطّيت ألوان قريبة ليها.`; } throw new Error(`ما لقيتش تصويرة مجانية متاع «${o.said || o.q}». تنجّم تحطّ تصويرة من عندك.`); }
  const { blob, about } = got; if (about.id) seen.push(about.id); const m = await addMedia(blob, about.title || o.q); if (about.license && !/^(cc0|pdm|public|pd)/i.test(about.license)) (P.credits ??= []).push({ m: m.id, t: `${about.title || o.q} — ${about.by || "?"} (${about.license.replace(/^BY/, "CC BY")})` }); await setBack(l, "photo", m.id); return `الخلفية ولّات ${o.said || about.title || o.q}.`;
}
function put2(g, W, H, o, t, p) {
  { if (o.mg === "film") return film(g, W, H, o, t - o.at); if (o.mg === "actor") return Stage.draw(g, W, H, o, t, p, held(o, p)); if (o.mg) return motion(g, W, H, o, held(o, p) ? o.at + Math.max(0, o.d - .6) : t); if (o.e) return sticker(g, W, H, o, held(o, p) ? 9 : t - o.at, o.at + o.d - t); const m = media.get(o.m); if (m?.kind === "video" || m && (o.half && o.half !== "none" || o.shape || o.cut || o.full)) return second(g, W, H, o, t, p, m); if (!m?.img) return; const w = W * o.s, hh = w * m.h / m.w; g.globalAlpha = held(o, p) ? 1 : clamp(Math.min(t - o.at, o.at + o.d - t) / 0.2, 0, 1); g.drawImage(m.img, o.x * W - w / 2, o.y * H - hh / 2, w, hh); g.globalAlpha = 1; }
}
// 📺 6.7 a second video (or picture) at the same time: its own player here, its own pictures when the file is made
const outPip = new Map(); let strips = false;
function second(g, W, H, o, t, p, m) {
  const strip = () => m.thumbs[clamp(Math.floor(Pip.time(o, m, t) / m.dur * m.thumbs.length), 0, m.thumbs.length - 1)]; let f = m.img, alone = null; if (!f) { if (p !== P) f = outPip.get(o.id); else if (strips) f = strip(); else { const q = Pip.player(o, m, () => { if (!playing) paint(); }), w = Pip.time(o, m, t); if (!playing && !q.el.seeking && Math.abs(q.el.currentTime - w) > .04) q.el.currentTime = w; f = q.el.readyState >= 2 ? q.el : strip(); } } if (!f) return;
  const half = o.half && o.half !== "none", fw = f.videoWidth || f.width, fh = f.videoHeight || f.height; if (m.ov) return Pip.laid(g, W, H, o, f, fw, fh, 1); if (o.key && !half) alone = Grade.frame(f, fw, fh, W * o.s * 1.2 * Math.max(1, fh / fw), { key: o.key }, null, "over"); if (alone === f) alone = null; else if (!alone && o.cut && !half && who(p)) { const k = Math.min(1, W * o.s * 1.3 / fw); alone = Who.person(f, Math.round(fw * k), Math.round(fh * k), o.id, t, playing, m.kind === "image"); }
  if (o.full) o = { ...o, z: 1.02 + .08 * clamp((t - o.at) / Math.max(1, o.d), 0, 1) }; Pip.draw(g, W, H, o, f, fw, fh, half || held(o, p) || o.mv ? 1 : clamp(Math.min(t - o.at, o.at + o.d - t) / .2, 0, 1), alone);
}
// what the second video is, on the timeline: taken from the big line, or a file
const isPip = x => !!x?.m && media.get(x.m)?.kind === "video" && x.d != null;
function lay(x, o = {}) { const half = o.half && o.half !== "none" ? o.half : null, wide = RATIOS[P.ratio][0] > RATIOS[P.ratio][1], used = P.over.filter(q => isPip(q) && !q.half && q.at < x.at + x.d && x.at < q.at + q.d).length, [a, b] = Pip.CORNERS[["tr", "tl", "br", "bl"][used % 4]]; return snug(Object.assign(x, { x: o.x ?? a, y: o.y ?? b, s: o.s ?? (wide ? .28 : .4), shape: o.shape || "round" }, half && { half }, o.cut && { cut: true })); }
const snug = x => { const m = media.get(x.m), r = RATIOS[P.ratio]; return Pip.inside(x, r[0] / r[1], (m.h || m.img?.height || 1) / (m.w || m.img?.width || 1)); };
function lift(c, o = {}) {      // a piece of the big line goes over the one before it (the first one goes over the second)
  const i = P.clips.indexOf(c); if (i < 0 || P.clips.length < 2) return null; const st = starts(), at0 = i ? st[i - 1] : 0, m = media.get(c.m), wasLen = len(c); P.clips.splice(i, 1); const x = lay({ id: uid(), m: c.m, at: at0, d: Math.max(.3, Math.min(m.kind === "image" ? Math.max(wasLen, 3) : wasLen, total() - at0)), in: m.kind === "image" ? 0 : c.in, vol: m.kind === "image" || o.mute ? 0 : c.vol, speed: c.speed || 1 }, o); P.over.push(x); return x;
}
async function pickPip(files) {
  if (!need() || !files.length) return; const how = pipHow; pipHow = {}; toast("نحضّرو الفيديو..."); let m; try { m = await addMedia(files[0], files[0].name); } catch (e) { return toast(e.message || "الملف ما تحلّش"); }
  const t0 = T >= total() - .5 ? 0 : T; edit(() => { const at = how.half ? 0 : t0, x = lay({ id: uid(), m: m.id, at, d: Math.min(m.kind === "image" ? how.half ? total() : 4 : m.dur, total() - at), in: 0, vol: how.mute ? 0 : 1, speed: 1 }, how); P.over.push(x); sel = x.id; panel = null; }); seek(find(sel).x.at + .3); follow(); toast(how.half ? "الشاشة ولّات مقسومة على زوز" : "جرّو بصبعك وين تحبّ");
}
let pipHow = {}, tryT = 0;
const held = (x, p) => p === P && !playing && sel === x.id;                 // the one being changed is shown whole, without its entrance
function sticker(g, W, H, o, x, left) {
  const k = clamp(x / .25, 0, 1), pop = 1 + 2.700 * (k - 1) ** 3 + 1.700 * (k - 1) ** 2, size = W * o.s, still = x === 9, w = still ? 0 : x * 6;
  g.save(); g.translate(o.x * W, o.y * H - (o.anim === "bounce" ? Math.abs(Math.sin(w)) * size * .18 : 0)); if (o.anim === "shake") g.rotate(Math.sin(w * 2.500) * .16); const s = pop * (o.anim === "pulse" ? 1 + .1 * Math.sin(w) : 1); g.scale(s, s); g.globalAlpha = still ? 1 : clamp(left / .15, 0, 1);
  g.font = `${size}px "Noto Color Emoji", "Apple Color Emoji", sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(o.e, 0, 0); g.restore();
}
const now = c => { const m = media.get(c.m); return m?.img || (m?.el?.readyState >= 2 ? m.el : null); };
const paint = () => { draw(cx, cv.width, cv.height, T, now); if (lines0?.x || lines0?.y) { cx.save(); cx.strokeStyle = "#f2b33d"; cx.lineWidth = 2; cx.setLineDash([10, 8]); cx.beginPath(); if (lines0.x) { cx.moveTo(cv.width / 2, 0); cx.lineTo(cv.width / 2, cv.height); } if (lines0.y) { cx.moveTo(0, cv.height / 2); cx.lineTo(cv.width, cv.height / 2); } cx.stroke(); cx.restore(); } };

// ------------------------------------------------------------------ music goes down while someone talks
function talk(t, p = P) {
  const loud = (m, s) => m?.wave && m.loud > 0.01 && m.wave[Math.floor(s * 50)] > 0.16, h = t >= 0 && t < total(p) && at(t, p);
  return !!(h && h.c.vol > 0.05 && (h.c.bed ? loud(media.get(h.c.bed.m), h.c.bed.in + h.x * (h.c.bed.speed || 1)) : loud(media.get(h.c.m), Pace.sec(h.c, h.x)))) || p.over.some(o => o.vol > .05 && t >= o.at && t < o.at + o.d && isPip(o) && loud(media.get(o.m), Pip.time(o, media.get(o.m), t))) || p.audio.some(a => !a.music && !a.fx && a.vol > 0.05 && t >= a.at && t < a.at + a.out - a.in && loud(media.get(a.m), a.in + t - a.at));
}
const duck = (t, p = P) => { for (let d = -0.4; d <= 0.31; d += 0.1) if (talk(t + d, p)) return 0.25; return 1; };
let dk = 1;
// ------------------------------------------------------------------ playing
let ac; const gains = new Map();
function gain(m, v) {
  if (!ac || !m.el) return;
  if (!gains.has(m.id)) { const g = ac.createGain(); ac.createMediaElementSource(m.el).connect(g).connect(ac.destination); gains.set(m.id, g); } gains.get(m.id).gain.value = rec ? 0 : v;
}
// how much of a sound is heard x seconds after its beginning: it comes up (fi) and goes down (fade)
const swell = (a, x, l) => (a.fi ? clamp(x / a.fi, 0, 1) : 1) * (a.fade ? clamp((l - x) / a.fade, 0, 1) : 1);
function seek(t) {                              // paused: show this moment
  T = clamp(t, 0, total()); const h = at(T); $("tNow").textContent = fmt(T, 1);
  if (h) { const el = media.get(h.c.m)?.el, w = Pace.sec(h.c, h.x); if (el && Math.abs(el.currentTime - w) > 0.02) el.currentTime = Math.min(w, media.get(h.c.m).dur - 0.02); }
  paint(); keyBtn();
}
function follow() { $("scroll").scrollLeft = T * PX; }
// 9.0 the band stretched: only what is there is moved while the fingers are on it, it is drawn again after
let seats = [], pinching = false;
function stretch(px, done = true) { PX = clamp(px, Band.MIN, Band.MAX); for (const [d, s, l] of seats) { d.style.left = s * PX + "px"; d.style.width = Math.max(6, l * PX) + "px"; } $("lane").style.width = Math.max(total(), ...P.audio.map(a => a.at + a.out - a.in), 0) * PX + "px"; follow(); if (done) lanes(); ruler(); }
let last = 0, waited = 0, drawn = 0;
function tick(n) {
  if (!playing) return; const dt = Math.max(0, Math.min(0.1, (n - last) / 1000)); last = n;      // the first picture's own time can be a little before «play»
  const h = at(T), used = new Set(), cv1 = h && h.c.vol * swell(h.c, h.x, h.l); let hold = false;
  if (h) {
    const m = media.get(h.c.m), el = m?.el, w = Pace.sec(h.c, h.x), sp = Pace.rate(h.c, h.x), bed = h.c.bed, bm = bed && media.get(bed.m);
    if (bm?.el) { const w3 = bed.in + h.x * (bed.speed || 1); used.add(bm.id); gain(bm, cv1); bm.el.playbackRate = bed.speed || 1; if (Math.abs(bm.el.currentTime - w3) > .25 && !bm.el.seeking) bm.el.currentTime = w3; if (bm.el.paused) bm.el.play().catch(() => {}); }
    if (el) { used.add(m.id); const w2 = h.c.snd && media.get(h.c.snd); gain(m, w2?.el || bm ? 0 : cv1); if (w2?.el) { used.add(w2.id); gain(w2, cv1); w2.el.playbackRate = sp; w2.el.preservesPitch = false; if (Math.abs(w2.el.currentTime - w) > .12 && !w2.el.seeking) w2.el.currentTime = w; if (w2.el.paused) w2.el.play().catch(() => {}); } el.playbackRate = sp; el.preservesPitch = false;
      if (Math.abs(el.currentTime - w) > 0.25 && !el.seeking) el.currentTime = w; if (el.paused) el.play().catch(() => {});
      if ((el.seeking || el.readyState < 3) && waited < 1.5) { hold = true; waited += dt; } else waited = 0; }
  }
  for (const a of P.audio) { const m = media.get(a.m), x = T - a.at; if (!m?.el || x < 0 || x >= a.out - a.in || used.has(m.id)) continue; used.add(m.id); if (a.music) dk += (duck(T) - dk) * Math.min(1, dt * 7); gain(m, a.vol * (a.music ? dk : 1) * swell(a, x, a.out - a.in));
    if (hold) { m.el.pause(); continue; } if (Math.abs(m.el.currentTime - a.in - x) > 0.25 && !m.el.seeking) m.el.currentTime = a.in + x; m.el.playbackRate = 1; if (m.el.paused) m.el.play().catch(() => {}); }
  const on = new Set(); for (const o of P.over) { if (!isPip(o) || T < o.at || T >= o.at + o.d) continue; const m = media.get(o.m), q = Pip.player(o, m, () => { if (!playing) paint(); }), w = Pip.time(o, m, T); on.add(q.id); gain(q, o.vol ?? 1); if (hold) { q.el.pause(); continue; } q.el.playbackRate = o.speed || 1; if (Math.abs(q.el.currentTime - w) > .25 && !q.el.seeking) q.el.currentTime = w; if (q.el.paused && w < m.dur - .1) q.el.play().catch(() => {}); } for (const q of Pip.players()) if (!on.has(q.id) && !q.el.paused) q.el.pause();
  for (const m of media.values()) if (m.el && !used.has(m.id) && !m.el.paused) m.el.pause();
  // the clock goes with the video that is seen: what is written in it stays on its letters
  if (!hold) { const el = h && media.get(h.c.m)?.el, own = el && !h.c.curve && !el.paused && !el.seeking && el.readyState > 2 ? h.s + (el.currentTime - h.c.in) / (h.c.speed || 1) - T - dt : 0; T += dt + (Math.abs(own) < .25 ? clamp(own * .12, -.012, .012) : 0); }
  if (T >= total()) { T = total(); stop(); paint(); follow(); return; }
  if (n - drawn > 29) { drawn = n; $("tNow").textContent = fmt(T, 1); paint(); follow(); } requestAnimationFrame(tick);
}
const ICON = { play: '<path d="M8 5v14l11-7z"/>', stop: '<path d="M7 5h3.500v14H7zM13.500 5H17v14h-3.500z"/>' };
function start() { if (!P.clips.length || busy) return; if (T >= total() - 0.05) T = 0; ac ??= new AudioContext(); ac.resume(); playing = true; waited = 0; last = performance.now(); $("play").firstElementChild.innerHTML = ICON.stop; requestAnimationFrame(tick); }
function stop() { playing = false; if (rec?.state === "recording") rec.stop(); for (const m of media.values()) m.el?.pause(); for (const q of Pip.players()) q.el.pause(); $("play").firstElementChild.innerHTML = ICON.play; }

// ------------------------------------------------------------------ the timeline on screen
const buttonsNow = () => { $("undo").disabled = !undoS.length; $("redo").disabled = !redoS.length; };
function lanes() {
  const all = Math.max(total(), ...P.audio.map(a => a.at + a.out - a.in), 0), st = starts();
  $("lane").style.width = all * PX + "px"; $("tAll").textContent = fmt(total()); $("undo").disabled = !undoS.length; $("redo").disabled = !redoS.length; $("ridAll").disabled = ![P.clips, P.over, P.texts, P.audio, P.jobs].some(l => l.length);
  // things that are there at the same moment lie one under the other (up to three), so that each can be seen and touched
  let more = 0; const rows = (box, arr) => { const ends = [], at = new Map(); if (box.id !== "trMain") for (const q of [...arr].sort((a, b) => a.s - b.s)) { let r = ends.findIndex(e => e <= q.s + .02); if (r < 0) r = ends.length < 3 ? ends.length : ends.indexOf(Math.min(...ends)); ends[r] = Math.max(ends[r] || 0, q.s + q.l); at.set(q.x.id, r); } const n = Math.max(1, ends.length); box.style.height = n > 1 ? n * 22 - 2 + "px" : ""; more += n > 1 ? n * 22 - 30 : 0; return [n, at]; };
  seats = []; const put = (box, arr, [n, row] = rows(box, arr)) => box.replaceChildren(...arr.map(({ x, s, l, label, paint }) => {
    const d = document.createElement("div"); seats.push([d, s, l]); d.className = "ck" + (sel === x.id ? " on" : ""); d.dataset.id = x.id; d.style.left = s * PX + "px"; d.style.width = Math.max(6, l * PX) + "px"; if (n > 1) { d.style.top = row.get(x.id) * 22 + "px"; d.style.height = d.style.lineHeight = "20px"; }
    if (paint) { const c = document.createElement("canvas"); c.width = Math.min(6000, Math.max(6, l * PX)); c.height = box.id === "trMain" ? 58 : 28; paint(c.getContext("2d"), c.width, c.height); d.append(c); }
    if (label) { const e = document.createElement("em"); e.textContent = label; e.dir = "auto"; d.append(e); } if (x.fi || x.fade) for (const [q, side] of [[x.fi, "a"], [x.fade, "z"]]) if (q) { const i = document.createElement("s"); i.className = "sw " + side; i.style.width = Math.min(100, q / l * 100) + "%"; d.append(i); }
    if (Keys.has(x) && l > 0) for (const q of x.kf) { const at = keyAt(x, q.t, box.id === "trMain"); if (at < -.01 || at > l + .01) continue; const i = document.createElement("u"); i.className = "kd"; i.style.left = clamp(at / l * 100, 0, 100) + "%"; i.dataset.at = s + at; d.append(i); }
    if (sel === x.id) for (const k of ["l", "r"]) { const g = document.createElement("i"); g.className = "hd " + k; g.dataset.k = k; d.append(g); }
    return d;
  }));
  put($("trMain"), P.clips.map((c, i) => ({ x: c, s: st[i], l: len(c), label: [c.own?.slot && "حطّ تصويرتك " + c.own.slot, c.curve ? "⚡ " + Pace.CURVES[c.curve.k] : Math.abs(c.speed - 1) > .02 && +c.speed.toFixed(2) + "x", c.trans !== "none" && TRANS[c.trans], c.look !== "none" && LOOKS[c.look][0], P.jobs.some(j => j.clip === c.id) && "يخدم..."].filter(Boolean).join(" · "), paint: (g, w, h) => {
    const m = media.get(c.m), n = m?.thumbs.length; if (!n) return; const tw = h * m.w / m.h; for (let x = 0; x < w; x += tw) { const sec = c.in + (x + tw / 2) / w * (c.out - c.in), k = n === 1 ? 0 : clamp(Math.floor(sec / m.dur * n), 0, n - 1); g.drawImage(m.thumbs[k], x, 0, tw, h); }
    if (m.wave && c.vol) { g.fillStyle = "rgba(255,255,255,.55)"; for (let x = 0; x < w; x += 3) { const v = m.wave[Math.floor((c.in + x / w * (c.out - c.in)) * 50)] || 0; g.fillRect(x, h - v * 14, 2, v * 14); } } } })));
  put($("trText"), P.texts.filter(x => !x.off).map(x => ({ x, s: x.at, l: x.d, label: x.text })));
  put($("trOver"), P.over.map(x => ({ x, s: x.at, l: x.d, label: x.fx ? "✦ " + FX[x.fx]?.n : x.mg === "pen" ? "✎ " + (x.name || "رسمة بصبعك") : x.mg === "actor" ? "🗣️ " + (Stage.CAST[x.who]?.n || "شخص") : x.mg ? "◆ " + (x.text || x.name || MG[x.mg]?.n || "أنيميشن").replace(/\*/g, "") : x.e || (media.get(x.m)?.ov ? "🎨 " + (x.order || "رسمة") : isPip(x) ? "▶ فيديو" : "تصويرة") })));
  put($("trAud"), P.audio.map(x => ({ x, s: x.at, l: x.out - x.in, label: (x.music ? "♪ " : "") + (media.get(x.m)?.name || "صوت"), paint: (g, w, h) => { const m = media.get(x.m); if (!m?.wave) return; g.fillStyle = "rgba(255,255,255,.5)"; for (let i = 0; i < w; i += 3) { const v = (m.wave[Math.floor((x.in + i / w * (x.out - x.in)) * 50)] || 0) * h * Math.min(1, x.vol); g.fillRect(i, (h - v) / 2, 2, Math.max(1, v)); } } })));
  $("tl").style.setProperty("--more", more + "px"); ruler();
}
// where a key is, in seconds after the beginning of its thing on the band
function keyAt(x, t, clip) { if (!clip) return t; if (!x.curve) return (t - x.in) / (x.speed || 1); let a = 0, b = len(x); if (t < x.in) return -1; if (t > x.out) return b + 1; for (let i = 0; i < 22; i++) { const m = (a + b) / 2; Pace.sec(x, m) < t ? a = m : b = m; } return a; }
function ruler() {
  const c = $("ruler"), w = $("scroll").clientWidth, r = devicePixelRatio || 1; if (!w) return; c.width = w * r; c.style.width = w + "px"; c.style.marginLeft = -w / 2 + "px"; c.style.marginRight = -w / 2 + "px"; c.height = 18 * r; c.style.height = "18px";
  const g = c.getContext("2d"), t0 = ($("scroll").scrollLeft - w / 2) / PX; g.scale(r, r); g.fillStyle = "#777c81"; g.font = "10px Cairo"; const [big, bit] = Band.steps(PX); for (let i = Math.max(0, Math.floor(t0 / bit)); i * bit < t0 + w / PX + bit; i++) { const s = i * bit, x = (s - t0) * PX, n = s / big; Math.abs(n - Math.round(n)) > .02 ? g.fillRect(x, 8, 1, 3) : g.fillText(big < 1 ? s.toFixed(big < .1 ? 2 : 1) : fmt(Math.round(s)), x - 9, 12); }
}
$("scroll").addEventListener("scroll", () => { ruler(); if (!playing && !drag && !pinching) { const t = clamp($("scroll").scrollLeft / PX, 0, total()); if (Math.abs($("scroll").scrollLeft - T * PX) > .9) seek(t); } }, { passive: true });
$("scroll").addEventListener("pointerdown", () => { if (playing) stop(); });

let drag = null, stuck = null;
Band.two($("scroll"), { start: () => { if (busy || !P.clips.length) return false; if (playing) stop(); if (drag) { P = JSON.parse(drag.was); drag = null; } pinching = PX; $("scroll").style.overflowX = "hidden"; }, move: q => stretch(pinching * q.k, false), end: () => { pinching = false; $("scroll").style.overflowX = ""; lanes(); follow(); tools(); } });
$("wider").onclick = () => { if (!P.clips.length) return; haptic(); stretch(Band.next(PX, total(), $("scroll").clientWidth)); toast(PX > 100 ? "قريب: تشوف كل لقطة" : Math.abs(PX - Band.USUAL) < 1 ? "الحجم العادي" : "الفيديو الكل قدّامك"); };
// the moments that hold what is moved: the white line, the beginnings and ends of the others, the beats of the music
function magnets(x) { const st = starts(), l = [0, T, total(), ...st, ...Band.beats(P)]; for (const q of [...P.over, ...P.texts.filter(t => !t.off && !t.cap), ...P.audio]) if (q !== x && !q.music) l.push(q.at, q.at + (q.d ?? q.out - q.in)); return l; }
function stick1(v, l) { const [to, by] = Band.snap(v, l, PX); if (by !== stuck) { stuck = by; if (by != null) haptic(); const n = $("snapAt"); n.classList.toggle("hide", by == null); if (by != null) n.style.left = by * PX + "px"; } return to; }
$("lane").addEventListener("pointerdown", e => {
  const ck = e.target.closest(".ck"), k = e.target.dataset.k; if (!ck || busy || e.target.className === "kd") return; const f = find(ck.dataset.id); if (!f) return;
  if (e.isPrimary === false) return; if (k) drag = { f, k, x0: e.clientX, o: { ...f.x }, was: JSON.stringify(P) };
  else if (sel === ck.dataset.id && f.k !== "clips") drag = { f, k: "move", x0: e.clientX, o: { ...f.x }, was: JSON.stringify(P) };
  if (drag) { drag.l = magnets(f.x); e.preventDefault(); $("lane").setPointerCapture(e.pointerId); $("scroll").style.overflowX = "hidden"; }
});
$("lane").addEventListener("touchstart", e => { if (e.target.dataset.k || (e.target.closest(".ck.on") && !e.target.closest("#trMain"))) e.preventDefault(); }, { passive: false });
$("lane").addEventListener("pointermove", e => {
  if (!drag) return; const { f, k, o } = drag, x = f.x, m = media.get(x.m); let d = (e.clientX - drag.x0) / PX; if (Math.abs(e.clientX - drag.x0) > 3) drag.moved = true; if (!drag.moved) return;
  { const L = o.d ?? (f.k === "clips" ? len(o) : o.out - o.in), s = f.k === "clips" ? starts()[f.i] : o.at, near = v => Band.snap(v, drag.l, PX); if (k === "l") { if (f.k !== "clips") d = stick1(s + d, drag.l) - s; } else if (k === "r") d = stick1(s + L + d, f.k === "clips" ? drag.l.filter(q => q <= s || q === T || q < s + L - .01 || P.audio.some(a => Math.abs(a.at - q) < .001)) : drag.l) - s - L; else { const a = near(s + d), b = near(s + L + d); d = a[1] != null && (b[1] == null || Math.abs(a[0] - s - d) <= Math.abs(b[0] - s - L - d)) ? stick1(s + d, drag.l) - s : stick1(s + L + d, drag.l) - s - L; } }
  if (f.k === "clips") { const s = d * (o.speed || 1), max = m.kind === "image" ? 60 : m.dur; if (k === "l") { if (m.kind === "image") x.out = clamp(o.out - s, 0.3, max); else x.in = clamp(o.in + s, 0, o.out - 0.2); } else x.out = clamp(o.out + s, o.in + 0.2, max); }
  else if (f.k === "audio") { if (k === "move") x.at = Math.max(0, o.at + d); else if (k === "l") { const v = clamp(d, Math.max(-o.in, -o.at), o.out - o.in - 0.2); x.in = o.in + v; x.at = o.at + v; } else x.out = clamp(o.out + d, o.in + 0.2, m.dur); }
  else if (isPip(x)) { const sp = x.speed || 1; if (k === "move") x.at = Math.max(0, o.at + d); else if (k === "l") { const v = clamp(d, Math.max(-o.at, -(o.in || 0) / sp), o.d - .2); x.at = o.at + v; x.d = o.d - v; x.in = (o.in || 0) + v * sp; x.kf = o.kf; Keys.shift(x, v); } else x.d = clamp(o.d + d, .2, Pip.longest(x, m)); }
  else { if (k === "move") x.at = Math.max(0, o.at + d); else if (k === "l") { const v = clamp(d, -o.at, o.d - 0.2); x.at = o.at + v; x.d = o.d - v; x.kf = o.kf; Keys.shift(x, v); } else x.d = Math.max(0.2, o.d + d); }
  lanes(); paint();
});
const drop = () => { stuck = null; $("snapAt").classList.add("hide"); if (!drag) return; const d = drag; drag = null; if (!d.f.x.kf) delete d.f.x.kf; $("scroll").style.overflowX = ""; if (d.moved) { if (d.f.x.src) { if (d.f.x.w) d.f.x.w = d.f.x.w.map(w => w.map(v => Math.min(v, d.f.x.d))); tie(d.f.x, P, media); } undoS.push(d.was); redoS.length = 0; changed(); } };
$("lane").addEventListener("pointerup", drop); $("lane").addEventListener("pointercancel", drop);
$("lane").addEventListener("click", e => { if (busy) return; if (e.target.className === "kd") { haptic(); sel = e.target.closest(".ck").dataset.id; seek(+e.target.dataset.at); follow(); lanes(); tools(); return paint(); } const ck = e.target.closest(".ck"); sel = ck ? ck.dataset.id : null; panel = null; haptic();
  if (sel) { const f = find(sel), a = f.k === "clips" ? starts()[f.i] : f.x.at, l = f.k === "clips" ? len(f.x) : f.x.d ?? f.x.out - f.x.in; if (T < a || T >= a + l) { seek(a + Math.min(0.3, l / 2)); follow(); } }   // what is being changed is what is seen
  lanes(); tools(); $("tools").scrollLeft = 0; paint(); });
// words and pictures are moved with the finger on the picture itself
let grab = null;
// where we are inside a thing, as its keys count (a clip: seconds of its file); how long it is; the moments its ready movements go from and to
const inside = f => f.k === "clips" ? Pace.sec(f.x, clamp(T - starts()[f.i], 0, Math.max(0, len(f.x) - .001))) : clamp(T - f.x.at, 0, f.x.d), longOf = f => f.k === "clips" ? len(f.x) : f.x.d ?? f.x.out - f.x.in, endsOf = f => f.k === "clips" ? [f.x.in, f.x.out] : [0, f.x.d];
let lines0 = null; const holdable = f => f && !busy && (f.k === "over" || f.k === "texts" || f.k === "clips" && Keys.can("clips", f.x));
function heldTo(f, z, on) { Keys.put(f.x, Keys.kind(f.k), f.u, z); if (f.x.cap) for (const y of same(f.x)) y.px = f.x.px, y.py = f.x.py, y.size = f.x.size; lines0 = on; paint(); }
const keyed = () => { keyBtn(); if (P && sel && Keys.has(find(sel)?.x || {})) lanes(); };
cv.addEventListener("pointerdown", e => { if (taking) return; const f = sel && find(sel); if (holdable(f) && e.isPrimary !== false) { f.u = inside(f); grab = { x: e.clientX, y: e.clientY, f }; cv.setPointerCapture(e.pointerId); } });
cv.addEventListener("pointermove", e => { if (!grab || grab.two || e.isPrimary === false) return; const { f } = grab, k = Keys.kind(f.k); if (!grab.o) { if (Math.hypot(e.clientX - grab.x, e.clientY - grab.y) < (k === "clip" ? 9 : 5)) return; mark(); delete f.x.full; grab.o = Keys.at(f.x, k, f.u); } const r = cv.getBoundingClientRect(), z = { x: grab.o.x + (e.clientX - grab.x) / r.width, y: grab.o.y + (e.clientY - grab.y) / r.height, r: grab.o.r, mx: k === "clip" ? 0 : .5, my: k === "clip" ? 0 : .5 }, on = Keys.hold(z); if (k !== "clip") { z.x = clamp(z.x, 0, 1); z.y = clamp(z.y, 0, 1); } if ((on.x || on.y) && !(lines0?.x || lines0?.y)) haptic(); heldTo(f, { x: z.x, y: z.y }, on); });
// two fingers: bigger, smaller, turned, and moved with their middle
Band.two(cv, { start: () => { const f = sel && find(sel); if (!holdable(f) || taking || f.x.fx || f.k === "over" && !Keys.can("over", f.x)) return false; f.u = inside(f); if (!grab?.o) mark(); grab = { f, two: true, o: Keys.at(f.x, Keys.kind(f.k), f.u), turns: 0 }; }, move: q => { if (!grab?.two) return; const { f, o } = grab, k = Keys.kind(f.k), r = cv.getBoundingClientRect(); if (Math.abs(q.r) > 9) grab.turns = 1; const z = { x: o.x + q.x / r.width, y: o.y + q.y / r.height, r: o.r + (grab.turns ? q.r : 0), mx: k === "clip" ? 0 : .5, my: k === "clip" ? 0 : .5 }, on = Keys.hold(z); heldTo(f, { x: z.x, y: z.y, s: o.s * q.k, ...(!f.x.cap && { r: z.r }) }, on); }, end: () => { grab = null; lines0 = null; paint(); tools(); keyed(); save(); } });
let held0 = null; cv.addEventListener("pointerdown", () => { held0 = sel || playing; }, { capture: true }); cv.addEventListener("click", () => { const c = !busy && !playing && !held0 && at(T)?.c; if (c?.own?.slot && !P.over.some(o => o.mg && T >= o.at && T < o.at + o.d)) Desk.one(desk, c); });
cv.addEventListener("pointerup", () => { if (!grab || grab.two) return; const tap = !grab.o, k = grab.f.k; grab = null; if (lines0) { lines0 = null; paint(); } if (tap) { if (k === "clips") return; sel = null; panel = null; changed(); } else { save(); keyed(); if (panel === "pose") tools(); } });
// the colour of the green sheet, taken with a finger
let taking = null; cv.addEventListener("click", e => { if (!taking) return; e.stopImmediatePropagation(); const f = taking, r = cv.getBoundingClientRect(), x = Math.round((e.clientX - r.left) / r.width * cv.width), y = Math.round((e.clientY - r.top) / r.height * cv.height); taking = null; const was = f.x.key; delete f.x.key; paint(); const d = cx.getImageData(clamp(x - 3, 0, cv.width - 7), clamp(y - 3, 0, cv.height - 7), 7, 7).data, c = [0, 0, 0]; for (let i = 0; i < d.length; i += 4) for (let j = 0; j < 3; j++) c[j] += d[i + j] / 49; if (was) f.x.key = was; edit(() => { f.x.key = { ...(was || {}), c: c.map(Math.round), hand: 1 }; }); }, { capture: true });
// ◆ the key: here or not here
const keyBtn = () => { const f = sel && find(sel), b = $("kf"), ok = !!f && Keys.can(f.k, f.x) && !P.words?.[f.x.m]; b.classList.toggle("hide", !ok); if (ok) { const on = Keys.near(f.x, inside(f)) >= 0; b.classList.toggle("on", on); b.classList.toggle("some", Keys.has(f.x)); b.setAttribute("aria-label", on ? "نحّي المفتاح هوني" : "مفتاح حركة هوني"); } };
$("kf").onclick = () => { if (busy) return; stop(); const f = sel && find(sel); if (!f || !Keys.can(f.k, f.x)) return; haptic(); let now = false; edit(() => { now = Keys.toggle(f.x, Keys.kind(f.k), inside(f)); }); if (now && f.x.kf?.length === 1) toast("هذا أول مفتاح. امشي لقدّام في الفيديو، حرّك ولا كبّر بصبعك، ويتزاد الثاني وحدو."); };
const nudge1 = n => { if (busy || !P.clips.length) return; stop(); seek(Math.round(T * FPS + n) / FPS + 1e-4); follow(); keyBtn(); }; $("prev1").onclick = () => nudge1(-1); $("next1").onclick = () => nudge1(1);

// ------------------------------------------------------------------ tools
const I = { pen: "M4 20l1-4L16.500 4.500a2.100 2.100 0 0 1 3 3L8 19zM14.500 6.500l3 3", cam: "M4 8h3l1.500-2.500h7L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1zM12 10a3.300 3.300 0 1 0 0 6.600 3.300 3.300 0 0 0 0-6.600", film2: "M3.500 7.500h11v9h-11zM14.500 11l6-3v8l-6-3", hold: "M4 8.500V5a1 1 0 0 1 1-1h3.500M15.500 4H19a1 1 0 0 1 1 1v3.500M20 15.500V19a1 1 0 0 1-1 1h-3.500M8.500 20H5a1 1 0 0 1-1-1v-3.500M12 8.500v7M8.500 12h7", star: "M12 3.500l2.600 5.300 5.900.9-4.300 4.100 1 5.800-5.200-2.700-5.200 2.700 1-5.800L3.500 9.700l5.900-.9z", health: "M12 20s-7.500-4.500-7.500-10A4.300 4.300 0 0 1 12 7.300 4.300 4.300 0 0 1 19.500 10c0 5.500-7.500 10-7.500 10M8 12h2l1.500-2.500 2 4L15 12h1.500", wave: "M3 8c3-3 6-3 9 0s6 3 9 0M3 14c3-3 6-3 9 0s6 3 9 0M9 20h6", pip: "M4 5h16v14H4zM12.500 12H18v5h-5.500z", half: "M4 4h16v16H4zM4 12h16", curve: "M3 17c4 0 4-10 9-10s5 10 9 10", add: "M12 5v14M5 12h14", music: "M9 18V6l10-2v12M9 18a2.500 2.500 0 1 1-5 0 2.500 2.500 0 0 1 5 0M19 16a2.500 2.500 0 1 1-5 0 2.500 2.500 0 0 1 5 0", mic: "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3M5 11a7 7 0 0 0 14 0M12 18v3", text: "M4.500 6.500v-2h15v2M12 4.500v15M9 19.500h6", pic: "M4 5h16v14H4zM4 16l5-5 4 4 2-2 5 4", agent: "M12 3c.6 4.300 2.700 6.400 7 7-4.300.6-6.400 2.700-7 7-.6-4.300-2.700-6.400-7-7 4.300-.6 6.400-2.700 7-7z", split: "M12 3v18M4 7h4v10H4M20 7h-4v10h4", del: "M4 6.500h16M9.500 6.500V4h5v2.500M6.500 6.500l1 13.500h9l1-13.500", speed: "M4 17a8 8 0 1 1 16 0M12 17l4-6", vol: "M4 9.500v5h3.500L12 19V5L7.500 9.500zM16 9a4 4 0 0 1 0 6M18.500 6.500a8 8 0 0 1 0 11", look: "M12 3a9 9 0 1 0 0 18V3z", zoom: "M10.500 4a6.500 6.500 0 1 1 0 13 6.500 6.500 0 0 1 0-13M15.500 15.500 21 21M8 10.500h5M10.500 8v5", trans: "M3 6h8v12H3zM13 6h8v12h-8M8 12h8", left: "M14.500 6l-6 6 6 6", right: "M9.500 6l6 6-6 6", up: "M12 20V5M6 11l6-6 6 6M4 20h16", hand: "M8 12.500V6a1.500 1.500 0 0 1 3 0v5M11 10.500V4.500a1.500 1.500 0 0 1 3 0v6M14 11V6a1.500 1.500 0 0 1 3 0v8.500c0 3.600-2.200 6-5.500 6-2.600 0-4-1.100-5.300-3.200L4 13.700a1.500 1.500 0 0 1 2.500-1.600L8 14", lips: "M2.500 12c2.500-3.600 5-5.300 7-5.300 1 0 1.700.6 2.500.6s1.500-.6 2.500-.6c2 0 4.500 1.700 7 5.300-2.600 3.600-5.800 5.300-9.500 5.300S5.100 15.600 2.500 12zM2.500 12h19", quiet: "M4 12h2M9 8v8M13 5v14M17 12h3", copy: "M8 8h12v12H8zM16 8V4H4v12h4", size: "M4 20l16-16M13 4h7v7M11 20H4v-7", edit: "M4 20l1-4L16 5l3 3L8 19z", smile: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M8.500 10v.5M15.500 10v.5M8 14.500a5 5 0 0 0 8 0", fresh: "M20 11a8 8 0 1 0-2.300 5.600M20 5v6h-6" };
let panel = null, rec = null, group = null, of0 = null;      // group: the place that is open in the bar; of0: what it was opened for
const btn = (ic, name, f, cls = "") => { const b = document.createElement("button"); b.className = cls; b.innerHTML = `<svg viewBox="0 0 24 24"><path d="${I[ic]}"/></svg>`; b.append(name); b.onclick = () => { if (busy) return; haptic(); f(); }; return b; };
const show = k => { panel = panel === k ? null : k; tools(); };
// 6.0 a place in the bar with its own tools behind it: one tap opens it, the arrow goes back
const place = (k, ic, name, cls = "") => btn(ic, name, () => { group = k; panel = null; tools(); }, "gr " + cls);
const splitHere = () => edit(() => splitAt(T) || toast("وقّف الخط الأبيض في وسط المقطع"));
const PLACES = {
  add: () => [btn("add", "فيديو وتصاور", () => $("fMain").click(), "hot"), btn("pip", "فيديو فوق الفيديو", () => { pipHow = {}; $("fPip").click(); }), btn("half", "زوز في الشاشة", () => { pipHow = { half: RATIOS[P.ratio][0] > RATIOS[P.ratio][1] ? "r" : "b" }; $("fPip").click(); }), btn("pic", "تصويرة فوق", () => $("fOver").click()), btn("look", "تصاور المكتبة", () => shelf("pic")), btn("agent", "ولّد تصويرة", askDraw, "ag"), btn("music", "صوت من التلفون", () => $("fAud").click()), btn("copy", "قلّد فيديو", () => Remix.pick(desk)), btn("look", "أفلام جاهزة", () => Desk.shelfOf(desk))],
  draw: () => [btn("smile", "شخص يحكي", () => Actors.open(desk), "hot"), btn("pen", "ارسم بصبعك", () => board(), "hot"), btn("agent", "ولّد تصويرة", askDraw, "ag"), btn("film2", "صوّر فيديو", () => serve("film")), btn("cam", "صوّر تصويرة", () => serve("photo")), btn("pic", "احفظ اللقطة", () => snap()), btn("agent", "رسمات تتحرّك", () => show("motion")), S.isOwner() ? btn("agent", "الرسّام", () => paintDesk(), "ag") : ""],
  text: () => [btn("text", "زيد كتابة", addText, "hot"), btn("star", "ماركتي", () => Pro.brandPage(proD), "ag"), btn("lips", "اكتب اللي يتقال", () => ask("اكتب الكلام"), "ag"), caps().length ? btn("edit", "صلّح الكلام", fixLines) : "", SpD.voiced(desk) ? btn("split", "قصّ من الكلام", () => SpD.page(desk), "hot") : "", videoOn() ? btn("edit", "الكلام المكتوب في الفيديو", () => Remix.open(desk, videoOn())) : "", P.texts.some(x => !x.off) ? btn("up", "خرّج ملف SRT", srtOut) : "", btn("add", "حطّ ملف SRT", () => Pro.file(".srt,.vtt,text/plain", srtIn))],
  sound: () => [btn("music", "موسيقى", () => shelf("music"), "hot"), btn("vol", "أصوات", () => shelf("sound")), btn("mic", rec ? "وقّف" : "سجّل صوتك", record, rec ? "rec" : ""), btn("music", "صوت من التلفون", () => $("fAud").click()), btn("quiet", "نحّي السكوت", dropSilence), SpD.voiced(desk) ? btn("split", "قصّ من الكلام", () => SpD.page(desk), "hot") : "", btn("speed", "قصّ على الإيقاع", async () => { await findBeat(); let n; edit(() => { n = onBeat(); }); toast(n ? `قصّينا ${n} مقاطع على الإيقاع` : "زيد موسيقى قبل"); })],
  style: () => [btn("look", "قوالب", () => Mould.open(desk), "hot"), btn("star", "ماركتي", () => Pro.brandPage(proD), "ag"), btn("size", "ضبط الألوان وحدو", () => work("نقيسو الألوان", () => autoGrade(P.clips)), "ag"), btn("size", "ستيل كامل", () => show("tpl")), btn("agent", "مؤثرات", () => shelf("fx")), btn("star", "اخترع مؤثر", () => ask("اخترعلي مؤثر جديد"), "ag"), S.isOwner() ? btn("agent", "الرسّام", () => paintDesk(), "ag") : "", btn("agent", "موشن", () => show("motion")), btn("smile", "ملصقات", () => show("emo")), btn("up", "تعلّم موشن", () => learnMoves(), "ag")],
  ai: () => [btn("agent", "منتجهولي", () => ask("اعمللي فيديو جاهز"), "ag"), btn("health", "الأخطاء", () => doctor(), "hot"), btn("look", "راجع الفيديو", () => inspect(null), "ag"), btn("size", "نظّم", () => ask("نظّم المونتاج"), "ag"), btn("lips", "وجه يحكي", () => serve("talk"), "ag"), btn("hand", "يحكي بيديه", () => serve("hands"), "ag"), btn("star", "يقلّد حركات فيديو", () => serve("body"), "ag"), btn("smile", "شخصيتي تحكي", () => serve("avatar"), "ag"), btn("up", "صفّي 4K", () => serve("4k"), "ag"), S.isOwner() ? btn("mic", "بصوتي", () => serve("mine"), "ag") : "", btn("agent", "ولّد تصويرة", askDraw, "ag"), btn("up", "مهارات AI", () => shelf("skill"), "ag")],
  mine: () => [btn("star", "اخترع", () => ask("اخترعلي مؤثر جديد"), "ag"), btn("add", "زيد زر", () => ask("زيد زر")), ...Lib.mine().slice(0, 14).map(s => btn("up", s.n, () => ask(s.ask), "hot")), ...Forge.mine().slice(0, 20).map(x => btn("star", x.n, () => useMade(x), "hot"))],
};
const hasMine = () => Lib.mine().length || Forge.mine().length;
// the video whose writing can be changed: the one on the screen, else the only one there is
const videoOn = () => { const c = at(T)?.c, v = c && !c.wall && !c.bed && media.get(c.m); if (v?.kind === "video") return v; const l = [...new Set(P.clips.filter(c => !c.wall && !c.bed && media.get(c.m)?.kind === "video").map(c => c.m))]; return l.length === 1 ? media.get(l[0]) : null; };
function tools() {
  const f = sel && find(sel), x = f?.x; let b = []; if (sel && !f) sel = null; if (of0 !== (f ? sel : "") + (P.clips.length ? "" : "0")) { of0 = (f ? sel : "") + (P.clips.length ? "" : "0"); group = null; } const back = () => btn("right", "ارجع", () => { group = panel = null; tools(); }, "bk");
  const del = () => btn("del", "فسّخ", () => edit(() => { P[f.k].splice(f.i, 1); sel = null; }));
  if (!f) {
    if (group && PLACES[group]) b = [back(), ...PLACES[group]()]; else if (!P.clips.length) b = [btn("add", "فيديو وتصاور", () => $("fMain").click(), "hot"), btn("copy", "قلّد فيديو", () => Remix.pick(desk), "ag"), btn("look", "أفلام جاهزة", () => Desk.shelfOf(desk), "ag"), btn("agent", "ولّد تصويرة", askDraw, "ag"), btn("film2", "صوّر فيديو", () => serve("film")), btn("cam", "صوّر تصويرة", () => serve("photo")), btn("smile", "شخص يحكي", () => Actors.open(desk), "ag")];
    else b = [Desk.holes(P).length ? btn("pic", "حطّ تصاوري", () => Desk.mineIn(desk), "hot") : "", P.copy && media.has(P.copy) ? btn("edit", "كلام الفيديو", () => Remix.open(desk), "hot") : "", place("add", "add", "زيد"), place("text", "text", "كتابة"), place("draw", "pen", "ارسم وصوّر"), place("sound", "music", "صوت"), place("style", "look", "ستيل"), place("ai", "agent", "AI", "ag"), hasMine() ? place("mine", "star", "أدواتي", "ag") : "", btn("split", "قصّ هوني", splitHere), !P.maker && SpD.voiced(desk) ? btn("lips", "قصّ من الكلام", () => SpD.page(desk), "ag") : ""];
  } else if (f.k === "clips") {
    const m = media.get(x.m), im = m.kind === "image", go = [P.clips.length > 1 ? btn("pip", "حطّو فوق الفيديو", () => { edit(() => { const q = lift(x); sel = q?.id || null; }); seek((find(sel)?.x.at ?? 0) + .3); follow(); toast("جرّو بصبعك وين تحبّ"); }) : "", btn("left", "قدّام", () => edit(() => { if (f.i) { P.clips.splice(f.i, 1); P.clips.splice(f.i - 1, 0, x); } })), btn("right", "لتالي", () => edit(() => { P.clips.splice(f.i, 1); P.clips.splice(f.i + 1, 0, x); })), btn("copy", "نسخة", () => edit(() => P.clips.splice(f.i + 1, 0, { ...x, id: uid() })))];
    if (x.own?.slot) b.push(btn("pic", "حطّ تصويرة ولا فيديو", () => Desk.one(desk, x), "hot"), btn("look", "لوّجلي على وحدة", () => Desk.askFree(desk, x), "ag"), del(), btn("size", "الطول", () => show("len")), btn("trans", "الدخلة", () => show("trans")), ...go); else {
      const inside = {
        shape: () => [btn("look", "الألوان", () => show("look")), btn("size", "ضبط الألوان", () => show("adj"), "ag"), Keys.can("clips", x) ? btn("zoom", "الحجم والحركة", () => show("pose"), "ag") : "", btn("zoom", "الكاميرا", () => show("zoom")), im ? "" : btn("hold", x.steady ? "رجّع الرعشة" : "ثبّت الرعشة", () => work("نثبّتو الفيديو", () => steady([x], !x.steady)), "ag"), btn("trans", "الدخلة", () => show("trans")), btn("size", fills(x) ? "كامل" : "عبّي", () => edit(() => { x.fit = fills(x) ? true : "fill"; })), btn("right", "دوّر", () => edit(() => { x.rot = ((x.rot || 0) + 90) % 360; })), btn("copy", "مراية", () => edit(() => { x.flip = !x.flip; }))],
        person: () => [btn("pic", "الخلفية", () => show("bg"), "ag"), btn("look", "المريول", () => show("wear"), "ag"), x.bed || x.wall ? "" : btn("pic", "شاشة خضرا", () => show("key"), "ag"), btn("zoom", x.track ? "ما عادش يتبّع" : "يتبّع الوجه", () => work("نلوّجو على الوجه", () => track([x], !x.track)), "ag")],
        voice: () => [btn("vol", "قدّاش عالي", () => show("vol")), btn("quiet", x.tone?.includes("clean") ? "الصوت الأصلي" : "نظّف الصوت", () => work("ننظّفو الصوت", () => setTone([x], x.tone?.includes("clean") ? "none" : "clean")), "ag"), btn("mic", "بدّل الصوت", () => show("voice"), "ag"), btn("wave", "يطلع ويهبط", () => show("fade"))],
        time: () => [btn("speed", "السرعة", () => show("speed")), x.bed ? "" : btn("curve", "سرعة تتبدّل", () => show("curve"), "ag"), btn("quiet", "جمّد اللقطة", () => work("نجمّدو اللقطة", () => freeze(T))), btn("left", x.rev0 ? "يمشي عادي" : "بالمقلوب", () => work("نقلبو الفيديو", () => reverse(x)), "ag")],
        make: () => [btn("up", "جودة 2K", () => tool("upscale", x), "ag"), btn("up", "جودة 4K", () => tool("upscale", x, false, "", { size: "4k" }), "ag"), btn("health", x.hd ? "الوضوح الأصلي" : "وضّحها توّا", () => edit(() => { const on = !x.hd; P.clips.forEach(c => { if (c.m === x.m) on ? c.hd = 1 : delete c.hd; }); }), "ag"), im ? btn("star", "يقلّد حركات فيديو", () => serve("body"), "ag") : "", im ? btn("agent", "حركات الشخص", () => show("act"), "ag") : "", im ? btn("hand", "يحكي بيديه", () => serve("hands"), "ag") : btn("lips", "فم مع الصوت", () => serve("lips"), "ag"), im ? btn("lips", "وجه يحكي", () => serve("talk"), "ag") : ""],
        order: () => go,
      };
      if (group && inside[group]) b = [back(), ...inside[group]()]; else b.push(x.slot != null ? btn("pic", "بدّل التصويرة", () => Desk.one(desk, x), "hot") : im || x.wall || x.bed ? "" : btn("edit", "بدّل كلامو", () => Remix.open(desk, m), "hot"), btn("split", "قصّ هوني", splitHere), del(), im && !x.wall ? btn("wave", x.live ? "الحركة" : "حرّكها", () => x.live ? show("live") : bringAlive(x), "hot") : "", im ? btn("size", "الطول", () => show("len")) : place("time", "speed", "السرعة"), im ? "" : place("voice", "vol", "الصوت"), place("shape", "look", "الشكل"), place("person", "pic", "الشخص", "ag"), place("make", "agent", "AI", "ag"), place("order", "copy", "ترتيب"));
    }
  } else if (f.k === "texts") b.push(btn("edit", "بدّل الكلام", () => show("words")), x.cap ? btn("text", "الكلام الكل", fixLines) : "", btn("look", "الستيل", () => show("style")), btn("text", "الخط", () => show("font")), btn("look", "اللون", () => show("color")), btn("agent", "الحركة", () => show("anim")), btn("up", "دخلة وخرجة", () => show("mv"), "ag"), x.cap ? "" : btn("mic", "اقراها بصوت", () => work("نقراو الكتابة", () => readOut([x])), "ag"), btn("size", "البلاصة", () => show("pos")), btn("pic", x.behind ? "قدّام الشخص" : "ورا الشخص", () => edit(() => { behind(same(x), !x.behind); }), "ag"), Keys.can("texts", x) ? btn("zoom", "الحجم والحركة", () => show("pose"), "ag") : btn("zoom", "الحجم", () => show("tsize")), btn("copy", "نسخة", () => edit(() => P.texts.push({ ...x, id: uid(), at: x.at + x.d }))), del());
  else if (f.k === "over" && x.mg === "film") b.push(btn("edit", "بدّل الكلام", () => Desk.wordsPage(desk)), btn("agent", "بدّلو لمشروعي", () => Desk.askAbout(desk), "ag"), btn("look", "اللون", () => Desk.paint(desk)), btn("pic", "اللوغو", () => Desk.logo(desk)), btn("copy", "نسخة", () => edit(() => { const y = { ...JSON.parse(JSON.stringify(x)), id: uid(), at: Math.min(x.at + x.d, Math.max(0, total() - .5)) }; P.over.push(y); sel = y.id; })), del());
  else if (f.k === "over" && x.mg === "pen") b.push(btn("edit", "كمّل الرسم", () => board(x), "hot"), btn("wave", { draw: "تترسم وحدها", alive: "تتحرّك", stay: "واقفة" }[x.how || "draw"], () => edit(() => { x.how = { draw: "alive", alive: "stay", stay: "draw" }[x.how || "draw"]; })), btn("zoom", "الحجم والحركة", () => show("pose"), "ag"), btn("speed", "الفيديو الكل", () => edit(() => { x.at = 0; x.d = total(); })), btn("pic", x.behind ? "قدّام الشخص" : "ورا الشخص", () => edit(() => { x.behind = !x.behind; }), "ag"), btn("copy", "نسخة", () => edit(() => { const y = { ...JSON.parse(JSON.stringify(x)), id: uid(), at: Math.min(x.at + x.d, Math.max(0, total() - .5)) }; P.over.push(y); sel = y.id; })), del());
  else if (f.k === "over" && x.mg === "actor") b.push(...Actors.tools(desk, x, btn, show), btn("speed", "الفيديو الكل", () => edit(() => { x.at = 0; x.d = total(); })), btn("copy", "نسخة", () => edit(() => { const y = { ...JSON.parse(JSON.stringify(x)), id: uid(), at: Math.min(x.at + x.d, Math.max(0, total() - .5)) }; P.over.push(y); sel = y.id; })), del());
  else if (f.k === "over" && x.mg) b.push(x.sq ? "" : x.mg === "free" ? btn("up", "احفظ التصميم", () => { keepDesign(x, true); toast(`حفظت «${x.name || "تصميم"}». تلقاه في «موشن».`); }, "ag") : MG[x.mg].f.length ? btn("edit", "بدّل الكلام", () => show("mg")) : "", x.mg === "free" ? "" : btn("look", "اللون", () => show("color")), btn("zoom", "الحجم والحركة", () => show("pose"), "ag"), btn("up", "دخلة وخرجة", () => show("mv"), "ag"), btn("speed", "الفيديو الكل", () => edit(() => { x.at = 0; x.d = total(); })), btn("copy", "نسخة", () => edit(() => { const y = { ...JSON.parse(JSON.stringify(x)), id: uid(), at: Math.min(x.at + x.d, Math.max(0, total() - .5)) }; P.over.push(y); sel = y.id; })), del());
  else if (f.k === "over" && media.get(x.m)?.ov) b.push(S.isOwner() ? btn("edit", "بدّل الرسمة", () => paintDesk(x), "hot") : "", btn("zoom", "الحجم والحركة", () => show("pose"), "ag"), btn("pic", x.behind ? "قدّام الشخص" : "ورا الشخص", () => edit(() => { x.behind = !x.behind; }), "ag"), btn("copy", "نسخة", () => edit(() => { const y = { ...x, id: uid(), at: Math.min(x.at + x.d, Math.max(0, total() - .5)) }; P.over.push(y); sel = y.id; })), del());
  else if (f.k === "over" && (isPip(x) || x.half)) { const vid = isPip(x); b.push(btn("half", "البلاصة", () => show("half"), "hot"), x.half ? btn("copy", "بدّل بلاصتهم", () => edit(() => { x.half = { b: "t", t: "b", l: "r", r: "l" }[x.half]; })) : btn("zoom", "الحجم والحركة", () => show("pose"), "ag"), x.half ? "" : btn("look", "الشكل", () => show("pshape")), vid ? btn("vol", "قدّاش عالي", () => show("vol")) : "", x.half ? "" : btn("pic", x.cut ? "رجّع خلفيتو" : "نحّي خلفيتو", () => work("نقصّو الشخص", async () => { await Who.load(); x.cut ? delete x.cut : x.cut = true; }), "ag"), x.half ? "" : btn("pic", "شاشة خضرا", () => show("key"), "ag"), vid ? btn("split", "قصّ هوني", () => edit(() => { const d = T - x.at; if (d < .15 || d > x.d - .15) return toast("وقّف الخط الأبيض في وسط الفيديو هذا"); P.over.splice(f.i + 1, 0, Keys.shift({ ...x, id: uid(), at: T, d: x.d - d, in: (x.in || 0) + d * (x.speed || 1) }, d)); x.d = d; })) : "", x.half ? "" : btn("up", "دخلة وخرجة", () => show("mv"), "ag"), btn("speed", "الفيديو الكل", () => edit(() => { x.at = 0; x.d = Math.min(total(), Pip.longest(x, media.get(x.m))); })), btn("add", "رجّعو في الشريط", () => edit(() => { const c = { ...clipOf(media.get(x.m)), ...(vid && { in: x.in || 0, out: Math.min(media.get(x.m).dur, (x.in || 0) + x.d * (x.speed || 1)), vol: x.vol ?? 1 }) }; P.over.splice(f.i, 1); P.clips.push(c); sel = c.id; })), del()); }
  else if (f.k === "over") b.push(x.fx ? btn("size", "القوّة", () => show("osize")) : btn("zoom", "الحجم والحركة", () => show("pose"), "ag"), x.fx ? btn("agent", "بدّل المؤثر", () => shelf("fx")) : "", x.fx ? btn("speed", "الفيديو الكل", () => edit(() => { x.at = 0; x.d = total(); })) : "", x.e ? btn("agent", "الحركة", () => show("move")) : "", x.fx ? "" : btn("up", "دخلة وخرجة", () => show("mv"), "ag"), x.fx ? "" : btn("pic", x.behind ? "قدّام الشخص" : "ورا الشخص", () => edit(() => { x.behind = !x.behind; }), "ag"), del());
  else b.push(btn("vol", "الصوت", () => show("vol")), btn("wave", "يطلع ويهبط", () => show("fade")), x.music || x.fx ? "" : btn("quiet", x.tone?.includes("clean") ? "الصوت الأصلي" : "نظّف الصوت", () => work("ننظّفو الصوت", () => setTone([x], x.tone?.includes("clean") ? "none" : "clean")), "ag"), x.music || x.fx ? "" : btn("mic", "بدّل الصوت", () => show("voice"), "ag"), btn("split", "قصّ هوني", () => edit(() => { const d = T - x.at; if (d > 0.1 && d < x.out - x.in - 0.1) { const y = { ...x, id: uid(), at: T, in: x.in + d }; delete y.fi; P.audio.splice(f.i + 1, 0, y); x.out = x.in + d; delete x.fade; } else toast("وقّف الخط الأبيض في وسط الصوت"); })), del());
  $("tools").replaceChildren(...b.filter(Boolean)); options(f); keyBtn();
}
const same = x => x.cap ? P.texts.filter(q => q.cap) : [x], caps = () => P.texts.filter(x => x.cap && !x.off).sort((a, b) => a.at - b.at);
function fixLines() { stop(); mark(); let n = 0; linesPage({ list: caps(), seek: x => { seek(x.at + .05); follow(); }, set: (x, v) => { reword(x, v); n++; paint(); save(); }, drop: x => { const i = P.texts.indexOf(x); if (i >= 0) P.texts.splice(i, 1); n++; paint(); }, close: () => { if (!n) undoS.pop(); changed(); } }); }
function options(f) {
  const o = $("opt"), x = f?.x; o.replaceChildren(); o.classList.toggle("hide", !panel); o.classList.remove("al"); if (!panel) return;
  const pick = (map, key) => o.append(...Object.entries(map).map(([k, n]) => { const b = document.createElement("button"); b.textContent = Array.isArray(n) ? n[0] : n; b.className = x[key] === k ? "on" : ""; b.onclick = () => { edit(() => { for (const q of same(x)) q[key] = k; }); }; return b; }));
  const range = (a, z, s, v, show, set) => { const r = document.createElement("input"), out = document.createElement("output"); Object.assign(r, { type: "range", min: a, max: z, step: s, value: v }); out.textContent = show(v); r.onpointerdown = () => mark(); r.oninput = () => { set(+r.value); out.textContent = show(+r.value); lanes(); paint(); }; r.onchange = save; o.append(r, out); };
  if (panel === "ratio") return Pro.out(o, proD, RATIOS); if (x?.mg === "actor" && Actors.panel(o, desk, x, panel)) return;
  const mark1 = i => o.children[i]?.classList.add("on"), list = (m, f) => o.append(...Object.entries(m).map(([k, n]) => { const b = document.createElement("button"); b.textContent = n; b.onclick = () => { if (!busy && need()) f(k); }; return b; }));
  if (panel === "new") for (const [n, f, c] of [["بدّل الكلام المكتوب فيه", () => { panel = null; tools(); Remix.open(desk, videoOn()); }, "on"], ["نمنتجو عادي", () => { panel = null; tools(); }, ""]]) { const b = document.createElement("button"); b.textContent = n; b.className = c; b.onclick = () => { if (!busy) f(); }; o.append(b); }
  if (!x && panel === "emo") list(Object.fromEntries(EMO.map(e => [e, e])), e => edit(() => { const q = { id: uid(), e, at: Math.min(T, Math.max(0, total() - 1)), d: 2, x: .5, y: .3, s: .22, anim: "bounce" }; P.over.push(q); sel = q.id; panel = null; }));
  if (!x && panel === "motion") { list(Object.fromEntries(Object.entries(MG).filter(([k]) => k !== "slate").map(([k, v]) => [k, v.n])), addMotion); const mine = designs(); if (mine.length) { const s = document.createElement("span"); s.textContent = "تعلّمهم:"; o.append(s); mine.forEach(q => { const b = document.createElement("button"); b.textContent = "✨ " + q.name; b.onclick = () => { if (!busy && need()) { edit(() => { sel = putMotion({ kind: "free", name: q.name, layers: q.layers, t: T, d: q.d }).id; panel = null; }); glance(find(sel)?.x.at ?? 0, q.d); } }; o.append(b); }); }
    const hearts = Gym.drawings(); if (hearts.length) { const s = document.createElement("span"); s.textContent = "رسمات:"; o.append(s); hearts.forEach(q => { const b = document.createElement("button"); b.textContent = q.name; b.onclick = () => { if (!busy && need()) { edit(() => { sel = putMotion({ kind: "free", name: q.name, known: true, layers: q.layers, t: T, d: q.d, s: .7 }).id; free(P, [sel], total()); panel = null; }); glance(find(sel)?.x.at ?? 0, q.d); } }; o.append(b); }); } }
  if (!x && panel === "tpl") list(Object.fromEntries(Object.entries(TEMPLATES).map(([k, v]) => [k, v.n])), template);
  if (!x) return;
  if (panel === "color") for (const [k, n] of Object.entries(COLORS)) { const b = document.createElement("button"); b.className = "sw" + ((x.color || "") === k ? " on" : ""); b.style.background = k || "none"; b.setAttribute("aria-label", n); if (!k) b.textContent = n; b.onclick = () => edit(() => { for (const q of same(x)) k ? q.color = k : delete q.color; }); o.append(b); }
  if (panel === "wear") for (const [k, [n, hex]] of Object.entries(Who.WEAR)) { const b = document.createElement("button"); b.className = "sw" + ((x.wear?.k || "none") === k ? " on" : ""); b.style.background = hex || "none"; b.setAttribute("aria-label", n); if (!hex) b.textContent = n; b.onclick = () => work("نبدّلو لون المريول", () => setWear([x], k, x.wear?.all)); o.append(b); }
  if (panel === "bg") { list(Who.BACK, k => k === "photo" ? pickBack([x]) : work("نقصّو الشخص من التصويرة", () => setBack([x], k))); mark1(Object.keys(Who.BACK).indexOf(x.bg?.k || "none")); }
  if (panel === "voice") { list(VOICES, k => work("نبدّلو الصوت", () => setTone([x], k))); mark1(Object.keys(VOICES).indexOf(x.tone?.split("+").at(-1) || "none")); }
  if (panel === "act") list(Object.fromEntries(Object.entries(MOVES).map(([k, v]) => [k, v.name])), k => { panel = null; tool("move", x, false, k); });
  if (panel === "anim") tiles(o, "anim", ANIM, x.anim || "pop", { text: x.text, color: x.color, style: x.style, font: x.font }, k => { edit(() => { for (const q of same(x)) q.anim = k; }); seek(x.at); start(); clearTimeout(tryT); tryT = setTimeout(() => { if (playing) stop(); }, Math.min(x.d, 1.8) * 1000); }); if (panel === "move") pick(MOVE, "anim");
  if (panel === "mv") { const l = Ent.liked(), b1 = (n, on, f) => { const b = document.createElement("button"); b.textContent = n; b.className = on ? "on" : ""; b.onclick = f; o.append(b); }; b1("بلا", !x.mv, () => edit(() => { for (const q of same(x)) delete q.mv; })); for (const m of l) b1(m.n, x.mv?.[m.kind] === Ent.idOf(m), () => { edit(() => setMove(m, same(x))); showMove(m, x); }); b1(l.length ? "تعلّم أكثر" : "تعلّم حركات من النات", false, () => learnMoves()); }
  if (panel === "adj") return Pro.colours(o, proD, f); if (panel === "pose") return Pro.pose(o, proD, f); if (panel === "key") return Pro.sheet(o, proD, f); if (panel === "fade") return Pro.fades(o, proD, f, "fi", "fade");
  if (panel === "curve") for (const [k, n] of Object.entries(Pace.CURVES)) { const b = document.createElement("button"); b.className = "cur" + ((x.curve?.k || "none") === k ? " on" : ""); b.innerHTML = `<svg viewBox="0 0 24 24"><path d="${Pace.icon(k)}"/></svg>`; b.append(n); b.onclick = () => { if (busy) return; edit(() => { k === "none" ? delete x.curve : x.curve = { k }; }); const s = starts()[P.clips.indexOf(x)]; seek(s); if (k !== "none") start(); }; o.append(b); }
  if (panel === "half") for (const [k, n] of Object.entries(Pip.HALVES)) { const b = document.createElement("button"); b.textContent = n; b.className = (x.half || "none") === k ? "on" : ""; b.onclick = () => edit(() => { k === "none" ? delete x.half : x.half = k; if (x.s == null) lay(x); }); o.append(b); } if (panel === "pshape") { const v = x.shape; x.shape ??= "rect"; pick(Pip.SHAPES, "shape"); if (!v) delete x.shape; }
  if (panel === "look" || panel === "trans" || panel === "style") { const at0 = P.clips.indexOf(x), th = c => { const m = c && media.get(c.m); return !m || c.wall ? null : m.img || m.thumbs?.[Math.min(m.thumbs.length - 1, Math.floor((c === x ? c.in : c.out - .05) / m.dur * m.thumbs.length))]; }, key = panel; tiles(o, key, { look: LOOKS, trans: TRANS, style: STYLES }[key], x[key], { a: th(P.clips[at0 - 1]), b: th(x), text: x.text, color: x.color, first: at0 === 0, tone: k => LOOKS[k][1] }, k => { edit(() => { for (const q of same(x)) q[key] = k; }); if (key === "trans" && k !== "none" && at0 > 0) { seek(Math.max(0, starts()[at0] - .4)); start(); clearTimeout(tryT); const until = starts()[at0] + .9; tryT = setTimeout(() => { if (playing && T < until + .6) stop(); }, 1500); } }, () => edit(() => { for (const c of P.clips) if (c !== x) { if (key === "trans" && c === P.clips[0]) continue; c[key] = x[key]; } toast(key === "trans" ? "حطّيناها بين المقاطع الكل" : "على المقاطع الكل"); })); }
  if (panel === "font") tiles(o, "font", FONTS, face(x), { text: x.text, color: x.color, style: x.style }, k => edit(() => { for (const q of same(x)) q.font = k; }));
  if (panel === "live" && x.live && media.get(x.m)?.al) AliveDesk.panel(o, media.get(x.m), x.live, aliveDesk(x)); if (panel === "zoom") pick(ZOOMS, "zoom"); if (panel === "pos") for (const [k, n] of Object.entries(POS)) { const b = document.createElement("button"), on = q => q.pos === k && q.py == null; b.textContent = n; b.className = on(x) ? "on" : ""; b.onclick = () => edit(() => { for (const q of same(x)) { q.pos = k; delete q.px; delete q.py; } if (Keys.has(x)) x.kf = x.kf.map(q => ({ ...q, x: .5, y: { top: .15, mid: .5, low: .8 }[k] })); }); o.append(b); }
  if (panel === "speed") range(0.5, 2, 0.05, x.speed, v => v.toFixed(2) + "x", v => { x.speed = v; delete x.curve; }); if (panel === "vol") range(0, 2, 0.05, x.vol, v => Math.round(v * 100) + "%", v => { x.vol = v; });
  if (panel === "len") range(0.5, 30, 0.1, x.out, v => v.toFixed(1) + "s", v => { x.out = v; }); if (panel === "osize") range(0.1, 1, 0.01, x.s, v => Math.round(v * 100) + "%", v => { x.s = v; }); if (panel === "tsize") range(0.5, 2, 0.05, x.size || 1, v => Math.round(v * 100) + "%", v => { for (const q of same(x)) q.size = v; });
  if (panel === "msize") range(.4, 1.8, .02, x.s ?? 1, v => Math.round(v * 100) + "%", v => { x.s = v; });
  if (panel === "mg") for (const k of MG[x.mg].f) { const i = document.createElement("input"); i.type = "text"; i.dir = "auto"; i.maxLength = 200; i.placeholder = i.ariaLabel = { text: "الكلام", sub: "سطر صغير تحتو", items: x.mg === "chart" ? "قهوة 30، تاي 50" : "نقطة، نقطة، نقطة", to: "الرقم" }[k]; i.value = k === "items" ? (x.items || []).join("، ") : x[k] ?? ""; i.onfocus = () => mark(); i.oninput = () => { const v = i.value.trim(); if (k === "items") x.items = v.split(/[،,|]/).map(q => q.trim()).filter(Boolean).slice(0, 6); else if (k === "to") { const q = pair(v); if (v) { x.to = q.v; x.unit = q.pc ? "%" : x.unit; } } else v ? x[k] = v : delete x[k]; paint(); }; i.onchange = () => { lanes(); save(); }; o.append(i); }
  if (panel === "words") { const i = document.createElement("input"); i.type = "text"; i.dir = "auto"; i.value = x.text; i.maxLength = 120; i.onfocus = () => mark(); i.oninput = () => { if (x.w || x.src) reword(x, i.value); else x.text = i.value.replace(/\s+/g, " ").trim() || " "; paint(); }; i.onchange = () => { lanes(); save(); }; o.append(i); i.focus(); }
}
const proD = { P: () => P, T: () => T, total, edit, mark, save, paint: () => paint(), lanes, tools, toast, media, addMedia, work, uid, now: f => inside(f), ends: f => endsOf(f), long: f => longOf(f), keyed: () => keyed(), panel: show, show: f => glance(f.k === "clips" ? starts()[P.clips.indexOf(f.x)] : f.x.at, longOf(f)), autoGrade: l => autoGrade(l), keyOf: f => keyOf(f), pick: f => { taking = f; stop(); toast("اضغط على الخلفية في الصورة"); } };
// 🎨 9.0 small pictures of a thing, from its film strip: what its colours lack, and the colour of the sheet behind it
function bits(x, n = 5) {
  const m = media.get(x.m), a = x.in || 0, z = x.out ?? a + x.d * (x.speed || 1), l = m?.thumbs?.length ? Array.from({ length: n }, (_, i) => m.thumbs[clamp(Math.floor((a + (z - a) * (i + .5) / n) / (m.dur || 1) * m.thumbs.length), 0, m.thumbs.length - 1)]) : m?.img ? [m.img] : [], c = document.createElement("canvas"); if (!l.length) return []; c.width = 96; c.height = clamp(Math.round(96 * m.h / m.w), 16, 220); const g = c.getContext("2d", { willReadFrequently: true }); return l.map(f => { g.drawImage(f, 0, 0, c.width, c.height); return g.getImageData(0, 0, c.width, c.height); });
}
async function autoGrade(l) { let n = 0; for (const c of l) { if (c.wall || c.own) continue; const a = Grade.auto(bits(c)); if (a) { c.adj = { ...a, ...(c.adj?.v && { v: c.adj.v }), ...(c.adj?.n && { n: c.adj.n }) }; n++; } else delete c.adj; } return n ? n === 1 ? "ظبطت الضوّ والألوان." : `ظبطت الضوّ والألوان في ${n} مقاطع.` : "الألوان باهين كيما هوما، ما بدّلت شي."; }
async function keyOf(f, quiet = false) { const c = bits(f.x).map(Grade.guess).filter(Boolean); if (!c.length) throw new Error("ما لقيتش خلفية خضرا ولا زرقا. اضغط «خوذ اللون بصبعك» ووريني اللون."); if (!Grade.can()) throw new Error("التلفون هذا ما ينجّمش ينحّي اللون. جدّد Chrome."); f.x.key = { c: [0, 1, 2].map(j => Math.round(c.reduce((s, q) => s + q[j], 0) / c.length)) }; if (f.k === "clips" && !f.x.bg && !quiet) { panel = "bg"; return "نحّيتها. توّا اختار شنوّة تحبّ وراه."; } return `نحّيت الخلفية ${f.x.key.c[1] >= f.x.key.c[2] ? "الخضراء" : "الزرقاء"}.`; }
// 📝 9.0 the writing out as a file, and in
async function srtOut() { const c = caps(), l = c.length ? c : P.texts.filter(x => !x.off && !x.brand), s = Srt.write(l); if (!s) return toast("ما ثمّا حتى كتابة"); if (Give.inTg()) { try { await navigator.clipboard.writeText(s); toast(`نسخت ${l.length} سطر. لصّقهم وين تحبّ.`); } catch { toast("Telegram ما خلّاش ننسخها. حلّ التطبيق في Chrome."); } return; } toast(await Give.save({ blob: new Blob(["\ufeff" + s], { type: "application/x-subrip" }), name: "taswira.srt" })); }
async function srtIn(f) {
  if (!need()) return; let l; try { l = Srt.read(await f.text()); } catch (e) { return toast(e.message || "الملف ما تقراش"); } const all = total(), fit = l.filter(q => q.at < all - .1), old = P.texts.find(x => x.cap); if (!fit.length) return toast("الكتابة هذي تبدا بعد ما يوفى الفيديو");
  const like = old ? { pos: old.pos, style: old.style, anim: old.anim, ...(old.color && { color: old.color }), ...(old.size && { size: old.size }), ...(old.font && { font: old.font }), ...(old.py != null && { px: old.px, py: old.py }) } : { pos: "low", style: "bold", anim: "words", ...JSON.parse(JSON.stringify(habit().cap || {})) };
  edit(() => { P.texts = P.texts.filter(x => !x.cap); for (const q of fit) { const x = { id: uid(), text: q.text, at: q.at, d: Math.min(q.d, all - q.at), cap: true, ...like }; P.texts.push(x); } }); toast(`حطّيت ${fit.length} سطر${fit.length < l.length ? "، والباقي بعد ما يوفى الفيديو" : ""}`);
}
function changed() {
  for (const x of [...P.over, ...P.texts]) if (x.brand) { x.at = 0; x.d = Math.max(.5, total()); }
  P.audio = P.audio.filter(a => { if (!a.mgOf) return true; const o = P.over.find(x => x.id === a.mgOf); if (o) a.at = Math.min(o.at + a.off, total()); return !!o; });      // the quiet sound of an animation goes where it goes
  const [w, h] = RATIOS[P.ratio]; if (cv.width !== w / 2 || cv.height !== h / 2) { cv.width = w / 2; cv.height = h / 2; }
  $("ratio").textContent = P.ratio; $("empty").classList.toggle("hide", !!P.clips.length); $("export").disabled = !P.clips.length;
  Pip.keep(new Set(P.over.map(x => x.id)), id => gains.delete(id)); stick(P, media); T = Math.min(T, total()); lanes(); tools(); seek(T); follow(); save(); Remix.refresh(); health();
}
const need = () => P.clips.length || (toast("حطّ فيديو ولا تصويرة قبل"), 0);
function addText() { if (!need()) return; edit(() => { const x = { id: uid(), text: "اكتب هوني", at: Math.min(T, Math.max(0, total() - 1)), d: 2.5, pos: "low", style: "bold" }; P.texts.push(x); sel = x.id; panel = "words"; }); }
async function addSound(blob, name, at, from = 0) { if (!need()) return; try { const m = await addMedia(/^video/.test(blob.type) ? new Blob([blob], { type: "audio/mp4" }) : blob, name); const t = at ?? (T >= total() - 0.1 ? 0 : T); edit(() => { const a = { id: uid(), m: m.id, at: t, in: Math.min(from, m.dur / 2), out: m.dur, vol: 1 }; P.audio.push(a); sel = a.id; if (at != null && P.page === "copy") for (const c of P.clips) c.vol = Math.min(c.vol, .3); }); } catch (e) { toast(e.message || "الصوت ما تحلّش"); } }
// a voice over the video: the video goes, without its sound, while the person speaks; it stops with the video, or with a tap
let heard1 = null;      // what waits for the voice that is being recorded
async function record() {
  if (rec) return stop(); if (!need() || busy) return; stop();
  try { const st = await navigator.mediaDevices.getUserMedia({ audio: true }), parts = [], r = new MediaRecorder(st); r.ondataavailable = e => parts.push(e.data); let t0 = 0, w0 = 0, late = 0;
    r.onstop = async () => { st.getTracks().forEach(t => t.stop()); rec = null; tools(); const told1 = heard1; heard1 = null; await addSound(new Blob(parts, { type: r.mimeType || "audio/webm" }), "صوتك", t0, late); seek(t0); follow(); told1?.(); };
    r.start(); rec = r; start(); t0 = T; w0 = performance.now(); const wait = () => { if (rec !== r) return; if (T > t0 + .05) late = clamp((performance.now() - w0) / 1000 - (T - t0), 0, 1.5); else requestAnimationFrame(wait); }; wait(); tools(); Remix.refresh(); toast("احكي توّا، واضغط «وقّف» كي تكمل"); }
  catch { toast("التلفون ما عطاش الإذن للميكرو. حطّ ملف صوت."); }
}
async function putMusic(kind, step) {
  const secs = clamp(total(), 3, 180), m = await addMedia(new Blob([await music(kind, secs)], { type: "audio/wav" }), MUSIC[kind][0]); if (step) mark();
  P.audio = P.audio.filter(a => !a.music); P.audio.push({ id: uid(), m: m.id, at: 0, in: 0, out: Math.min(m.dur, secs), vol: .55, music: true, kind, bpm: MUSIC[kind][1] }); if (step) changed();
}
async function putSfx(kind, t) { const old = [...media.values()].find(m => m.fx === kind), m = old || await addMedia(new Blob([await sfx(kind)], { type: "audio/wav" }), SFX[kind]); m.fx = kind; P.audio.push({ id: uid(), m: m.id, at: Math.min(t, total()), in: 0, out: m.dur, vol: .7, fx: true }); }
// the beat of a song that was brought in is found in its sound
async function findBeat() { for (const a of P.audio) if (a.music && !a.bpm) { const b = await decode(media.get(a.m)).catch(() => null), r = b && beat(b.getChannelData(0).subarray(0, b.sampleRate * 60), b.sampleRate); if (r && r.sure > 2) { a.bpm = r.bpm; a.first = r.first; } } }
// clips end on the music's beat; only a quiet tail is ever cut, never a word
function onBeat() {
  const a = P.audio.find(x => x.music && x.bpm); if (!a) return 0; const b = 60 / a.bpm, z = a.at + (a.first ? (a.first - a.in) % b : 0); let n = 0;
  for (let i = 0; i < P.clips.length - 1; i++) { const c = P.clips[i], s = starts()[i], e = s + len(c), q = z + Math.floor((e - z) / b + 1e-3) * b; if (e - q < .03 || q - s < .4) continue; let quiet = true; for (let t = q - .05; t < e; t += .04) if (talk(t)) quiet = false; if (quiet) { cutRange(q, e); n++; } } return n;
}
function whatAbout() { about = true; log("", "على شنوّة تحب الفيديو؟ اكتب الموضوع بكلمة ولا زوز."); ag.keep("على شنوّة تحب الفيديو؟", true); row1 = ag.buttons([...Maker.SUGGEST.map(t => [t.replace(/^فيديو /, ""), () => ask(t), true]), ["إنت اختار", () => ask("اعمللي فيديو على كيفك")]]); }
// 🎞️ 5.2 an animation put on the timeline, with its quiet sound. A design made by the agent is learned: it stays in «موشن», and the ones that were
// kept are shown to the agent the next time, so its designs get closer to the person's taste
const designs = () => { try { return JSON.parse(localStorage.getItem("studio_motions") || "[]"); } catch { return []; } };
function keepDesign(x, liked) { if (!x.layers?.length) return; const l = designs(), name = (x.name || "تصميم").slice(0, 30), was = l.find(q => q.name === name), n = { name, d: x.d, layers: x.layers, n: (was?.n || 0) + (liked ? 3 : 1), at: Date.now() }; try { localStorage.setItem("studio_motions", JSON.stringify([n, ...l.filter(q => q !== was)].sort((a, b) => b.n - a.n || b.at - a.at).slice(0, 16))); } catch {} }
function dropDesign(name) { try { localStorage.setItem("studio_motions", JSON.stringify(designs().map(q => q.name === name ? { ...q, n: q.n - 1 } : q).filter(q => q.n > 0))); } catch {} }
function putMotion(o) {
  const k = MG[o.kind], learnt = o.kind === "free" && !o.layers && designs().find(q => q.name === o.name), byHeart = o.kind === "free" && (o.known ? o : !o.layers && !learnt && Gym.known(o.name)), layers = o.kind === "free" ? design(byHeart ? byHeart.layers : o.layers ? whole(o.layers) : learnt?.layers) : null; if (!k && !layers?.length) return null; const all = total(), at = clamp(o.t ?? 0, 0, Math.max(0, all - .4)), d = clamp(o.d || learnt?.d || k?.d || all, .4, Math.max(.4, all - at));
  const x = { id: uid(), mg: o.kind, at, d, x: o.x ?? k?.x ?? .5, y: o.y ?? k?.y ?? .5, s: o.s ?? 1 }; for (const q of ["text", "sub", "items", "from", "to", "unit", "color", "name"]) if (o[q] != null && o[q] !== "") x[q] = o[q]; if (layers) x.layers = layers; if (byHeart) x.sq = true; P.over.push(x); return x;
}
async function motionSound(x) { const s = MG[x.mg]?.snd || (x.mg === "free" && ["pop", 0]); if (!s || x.d < s[1] || P.audio.some(a => a.mgOf && Math.abs(a.at - x.at - s[1]) < .4)) return; await putSfx(s[0], x.at + s[1]); Object.assign(P.audio.at(-1), { vol: .3, mgOf: x.id, off: s[1] }); }
async function sceneClip(kind, d, own) { const c = document.createElement("canvas"), [W, H] = RATIOS[P.ratio]; c.width = W / 2; c.height = H / 2; own ? page(c.getContext("2d"), W / 2, H / 2, own, 0) : wall(c.getContext("2d"), W / 2, H / 2, kind, 0); const m = await addMedia(await new Promise(r => c.toBlob(r, "image/jpeg", .9)), "صفحة " + (WALLS[kind] || WALLS.night)[0]); return { ...clipOf(m), out: d || 6, zoom: "none", wall: own ? "own" : WALLS[kind] ? kind : "night", ...(own && { own }) }; }
async function addMotion(k) { if (k === "actor") return Actors.open(desk); const v = MG[k], first = { title: "عنوانك هوني", lower: "إسمك", list: "علاش أحنا؟", count: "متابع", ring: "راضين", chart: "شنوّة تحبّو؟", arrow: "شوف هوني", follow: "تابعني", quote: "الصبر مفتاح *الفرج*", intro: "إسم الفيديو", outro: "شكراً على المشاهدة" }[k]; edit(() => { const x = putMotion({ kind: k, t: k === "intro" || k === "progress" ? 0 : k === "outro" ? Math.max(0, total() - v.d) : T >= total() - .3 ? 0 : T, d: v.d, text: first, ...(k === "list" && { items: ["نقطة أولى", "نقطة ثانية", "نقطة ثالثة"] }), ...(k === "chart" && { items: ["قهوة 60", "تاي 45", "عصير 20"] }), ...(k === "count" && { to: 1000 }), ...(k === "ring" && { to: 90 }) }); sel = x.id; panel = v.f.length ? "mg" : null; }); const x = find(sel)?.x; if (x) { await motionSound(x); changed(); if (!v.f.length) glance(x.at, x.d); } }
async function template(k) {
  if (busy) return; const t = TEMPLATES[k]; stop(); busy = true;
  try { const ops = [{ op: "look", clip: "all", look: t.look, why: "لون واحد" }]; if (t.quiet) for (const [a, b] of await silences(await mix(16000, 1, { bg: false }))) if (P.clips.some((c, i) => media.get(c.m).kind === "video" && starts()[i] < b && starts()[i] + len(c) > a) && total() - (b - a) > 1) ops.push({ op: "cut", a, b, why: "سكوت" });
    P.clips.forEach((c, i) => { ops.push({ op: "zoom", clip: c.id, kind: t.zoom[i % t.zoom.length], why: "حركة كاميرا" }); if (i) ops.push({ op: "trans", clip: c.id, kind: t.trans[i % t.trans.length], why: "دخلة" }); }); ops.push({ op: "music", kind: t.music, why: MUSIC[t.music][0] }); if (t.beat) ops.push({ op: "beat", why: "على الإيقاع" });
    await apply(ops); toast(`قالب «${t.n}» تركّب`); } catch (e) { toast(Trouble.read(e, "ما كمّلش").text); } finally { busy = false; $("cursor").classList.add("hide"); changed(); }
}
let sure = 0;
// 6.0 several projects: each stays on the phone as it was left. This one is saved, then another takes the table
async function leave() { stop(); if (saveT || P.clips.length) await store(); Remix.close(true); undoS.length = redoS.length = 0; sel = panel = group = null; T = 0; }
function letGo(keep = new Set()) { for (const [id, m] of [...media]) if (!keep.has(id)) { if (m.el) { m.el.pause(); m.el.removeAttribute("src"); m.el.load(); } URL.revokeObjectURL(m.url); media.delete(id); try { gains.get(id)?.disconnect(); } catch {} gains.delete(id); bufs.delete(id); Lines.forget([id]); } }
async function fresh() { if (busy) return; await leave(); if (!Proj.bare(P)) { P = blank(); letGo(); } later = ""; changed(); }
const wipe = fresh;
async function openProject(id) {
  const p = await Proj.read(id).catch(() => null); if (!p) return false; await leave(); const used = Proj.uses(p); letGo(used); for (const m of used) if (!media.has(m)) { const r = await tx("media", "readonly", s => s.get(m)).catch(() => null); if (r) await load(r).catch(() => {}); } await Lines.load([...used]);
  Forge.setUp(p.made); for (const x of p.made || []) if (x.pass) TRANS[x.id] = x.n; P = { ...blank(), ...p, id }; for (const k of ["clips", "over", "audio"]) P[k] = P[k].filter(x => x.e || FX[x.fx] || x.mg || media.has(x.m)); for (const c of P.clips) if (c.bed && !media.has(c.bed.m)) delete c.bed; changed(); if (P.page === "copy" && media.has(P.copy)) Remix.open(desk); return true;
}

// ------------------------------------------------------------------ the sound of the whole timeline
async function mix(rate, ch, { music = true, bg = true, own = true, raw = false, from = 0, p = P, to = total(p) } = {}) {
  const n = Math.max(1, Math.ceil((to - from) * rate)), o = new OfflineAudioContext(ch, n, rate);
  const put = async (m, t, a, b, v, speed = 1, low = false, fade = 0, c = null, rise = 0) => { if (!m || m.mute || !v || t >= to || t + (b - a) / speed <= from) return; const buf = await decode(m).catch(() => null); if (!buf) return;
    const skip = Math.max(0, from - t), s = o.createBufferSource(), g = o.createGain(), d = (b - a) / speed - skip, w = Math.max(0, t - from); s.buffer = buf; s.playbackRate.value = speed; g.gain.setValueAtTime(0, w); g.gain.linearRampToValueAtTime(v, w + 0.008); g.gain.setValueAtTime(v, Math.max(w + 0.009, w + d - 0.01)); g.gain.linearRampToValueAtTime(0, w + d); let end = g; if (low) { end = o.createGain(); g.connect(end); let v0 = duck(from + w, p); end.gain.setValueAtTime(v0, w); for (let x = .1; x < d; x += .1) { const v1 = duck(from + w + x, p); v0 += (v1 - v0) * .5; end.gain.linearRampToValueAtTime(v0, w + x); } } if (fade) { const q = o.createGain(), e = w + d, k = Math.min(fade, d + skip); q.gain.setValueAtTime(clamp(d / k, 0, 1), w); if (d > k) q.gain.setValueAtTime(1, e - k); q.gain.linearRampToValueAtTime(0, e); end.connect(q); end = q; } if (rise && skip < rise) { const q = o.createGain(), k = Math.min(rise - skip, d); q.gain.setValueAtTime(clamp(skip / rise, 0, 1), w); q.gain.linearRampToValueAtTime(clamp((skip + k) / rise, 0, 1), w + k); end.connect(q); end = q; } s.connect(g); end.connect(o.destination); if (c?.curve && !c.bed) { s.playbackRate.setValueCurveAtTime(Pace.rates(c, skip, d - .01), w, d - .01); s.start(w, Pace.sec(c, skip)); s.stop(w + d); } else s.start(w, a + skip * speed, d * speed); };
  if (own) { const st = starts(p), runs = []; for (const [i, c] of p.clips.entries()) { const b = c.bed, m = media.get(b ? b.m : c.m); if (m?.kind !== "video") continue; const src = !raw && !b && media.get(c.snd) || m, k = (b ? b.speed : c.speed) || 1, a = b ? b.in : c.in, e = a + len(c) * k, q = runs.at(-1); if (c.curve && !b || c.fi || c.fade) { runs.push({ src, v: c.vol, k, a, e, t: st[i], c }); continue; } if (q && !q.c && q.src === src && q.v === c.vol && q.k === k && Math.abs(q.e - a) < .004 && Math.abs(q.t + (q.e - q.a) / q.k - st[i]) < .004) q.e = e; else runs.push({ src, v: c.vol, k, a, e, t: st[i] }); } for (const q of runs) await put(q.src, q.t, q.a, q.e, q.v, q.k, false, q.c?.fade || 0, q.c, q.c?.fi || 0); for (const x of p.over) if (isPip(x)) { const m = media.get(x.m), k = x.speed || 1; await put(m, x.at, x.in || 0, Math.min(m.dur, (x.in || 0) + Math.min(x.d, to - x.at) * k), x.vol ?? 1, k); } }
  if (music) for (const a of p.audio) if (bg || !(a.music || a.fx)) await put(raw && media.get(a.m0) || media.get(a.m), a.at, a.in, a.out, a.vol, 1, a.music, a.fade, null, a.fi || 0);
  return o.startRendering();
}
async function silences(b) {                    // stretches with nobody talking, from the measured sound
  const d = b.getChannelData(0), h = Math.round(b.sampleRate / 50), e = []; for (let i = 0; i + h <= d.length; i += h) { let s = 0; for (let j = 0; j < h; j++) s += d[i + j] ** 2; e.push(Math.sqrt(s / h)); }
  const so = [...e].sort((x, y) => x - y), hi = so[Math.floor(so.length * .9)] || 0, th = Math.max(0.004, Math.min(hi * 0.12, (so[Math.floor(so.length * .1)] || 0) * 3 + 0.002)), out = []; if (hi < 0.008) return []; let a = -1;
  for (let i = 0; i <= e.length; i++) { const q = i < e.length && e[i] < th; if (q && a < 0) a = i; if (!q && a >= 0) { if (i - a > 27) out.push([a / 50 + (a ? .12 : 0), i / 50 - (i < e.length ? .12 : 0)]); a = -1; } } return out;
}
// a picture has no sound of its own: only the silences inside the videos are ever cut
const quiets = sil => { const st = starts(); return sil.flatMap(([a, b]) => P.clips.map((c, i) => media.get(c.m).kind === "video" ? [Math.max(a, st[i]), Math.min(b, st[i] + len(c))] : [0, 0])).filter(([a, b]) => b - a > .25).sort((x, y) => x[0] - y[0]).reduce((l, q) => { const p = l.at(-1), near = p && q[0] - p[1] < .12 && !st.some(s => s > p[1] - .01 && s < q[0] + .01); near ? p[1] = q[1] : l.push([...q]); return l; }, []); };
async function dropSilence() {
  if (!need()) return; toast("نسمعو الصوت..."); const s = quiets(await silences(await mix(16000, 1, { bg: false }))); if (!s.length) return toast("ما لقيناش سكوت طويل");
  const k = s.reduce((t, [a, b]) => t + b - a, 0); if (total() - k < 0.5) return toast("ما لقيناش كلام"); edit(() => s.reverse().forEach(([a, b]) => cutRange(a, b))); toast(`نحّينا ${s.length} سكتات، ${k.toFixed(1)} ثانية`);
}

// ------------------------------------------------------------------ out: one mp4
let stopOut = null; const OUT = "نخرّجو الفيديو. خلّي التطبيق محلول.";
async function render(W, H, onP, p = JSON.parse(JSON.stringify(P)), FPS = p.out?.fps || 30) {   // a copy: what changes meanwhile waits for the next one
  const M = await import("../lib/mediabunny.js"); await document.fonts.load("800 40px Cairo", "تصويرة"); await letters([...p.texts, ...p.over].filter(x => !x.off)); stopOut = { no: false }; if (p.words) { await Lines.settle(p, media, (t, v) => onP(v, t), () => !stopOut || stopOut.no); if (stopOut.no) { stopOut = null; throw Object.assign(new Error("بطّلنا"), { cancelled: true }); } onP(0, OUT); } if (p.clips.some(c => c.bg && c.bg.k !== "none") || [...p.texts, ...p.over].some(x => x.behind || x.cut)) await Who.load(); if (p.clips.some(c => c.wear)) await Who.loadWear(); await Stage.ready(p);
  try {
    const dur = total(p), n = Math.max(1, Math.round(dur * FPS)), c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d", { alpha: false }), rate = Math.round(Math.min(W * H * (30 + (FPS - 30) * .5) * 0.11, Give.inTg() ? Math.max(9e5, Give.BIG * 7.4 / dur - 16e4) : Infinity));
    const vc = await M.getFirstEncodableVideoCodec(["avc", "hevc", "vp9", "vp8"], { width: W, height: H, bitrate: rate }); if (!vc) throw Object.assign(new Error("التلفون هذا ما يعرفش يصنع فيديو في التطبيق. جدّد Chrome."), { big: Math.min(W, H) > 720 });
    const out = new M.Output({ format: new M.Mp4OutputFormat({ fastStart: "in-memory" }), target: new M.BufferTarget() }), vs = new M.CanvasSource(c, { codec: vc, bitrate: rate }); out.addVideoTrack(vs, { frameRate: FPS });
    const snd = await mix(48000, 2, { p }); if (p.out?.loud !== 0) Level.even(snd, Level.asked(p, id => media.get(id)?.kind)); const ak = await M.getFirstEncodableAudioCodec(["aac", "opus"], { numberOfChannels: 2, sampleRate: 48000, bitrate: 160000 }), as = ak && new M.AudioBufferSource({ codec: ak, bitrate: 160000 }); if (as) out.addAudioTrack(as);
    await out.start(); if (as) { await as.add(snd); as.close(); }
    // a picture that is another one than the one before is written whole: marks of the old one would stay in it. 9.5: and so is the first quiet one after a fade
    const tiny = document.createElement("canvas"); tiny.width = 12; tiny.height = 20; const tg = tiny.getContext("2d", { willReadFrequently: true }); let last = null, base = null, stir = false, whole = 0; const far = (a, b) => { let v = 0; for (let i = 0; i < a.length; i++) v += Math.abs(a[i] - b[i]); return v / 720; }, jump = t => { tg.drawImage(c, 0, 0, 12, 20); const d = tg.getImageData(0, 0, 12, 20).data, was = last; last = d; if (!was) { base = d; return false; } const v = far(d, was), calm = stir && v < 2.5 && t - whole > .1 && far(d, base) > 16; if (v >= 6) stir = true; else if (v < 2.5) stir = false; if (!calm && (v < 14 || t - whole < .4)) return false; whole = t; base = d; return true; };
    let k = 0, s = 0; const pips = p.over.filter(isPip).map(o => { const m = media.get(o.m), ts = []; for (let i = 0; i < n; i++) if (i / FPS >= o.at && i / FPS < o.at + o.d) ts.push(Pip.time(o, m, i / FPS)); return { o, it: ts.length ? pictures(M, m, ts) : null }; }).filter(q => q.it); outPip.clear();
    for (const cl of p.clips) {
      const l = len(cl), m = media.get(cl.m), ts = []; while (k + ts.length < n && (k + ts.length) / FPS < s + l - 1e-6) ts.push(Pace.sec(cl, (k + ts.length) / FPS - s)); s += l;
      const frames = m.kind === "image" ? ts.map(() => m.img) : pictures(M, m, ts); let f = null; if (cl.live && m.al) await Alive.open(m.al).catch(() => {});
      for await (const x of frames) { if (stopOut.no) { await out.cancel(); throw Object.assign(new Error("بطّلنا"), { cancelled: true }); } f = x || f; for (const { o, it } of pips) if (k / FPS >= o.at && k / FPS < o.at + o.d) { const q = await it.next(); if (q.value) outPip.set(o.id, q.value); } draw(g, W, H, k / FPS, () => f, p); await vs.add(k / FPS, 1 / FPS, jump(k / FPS) ? { keyFrame: true } : undefined); if (++k % 6 === 0) onP(k / n); }
    }
    vs.close(); await out.finalize(); return new Blob([out.target.buffer], { type: "video/mp4" });
  } finally { stopOut = null; outPip.clear(); }
}
async function* pictures(M, m, ts, opt = {}) {            // a clip's pictures in order: decoded straight from the file, else by seeking
  let tr = null; try { tr = await new M.Input({ source: new M.BlobSource(m.blob), formats: M.ALL_FORMATS }).getPrimaryVideoTrack(); if (!(await tr?.canDecode())) tr = null; } catch { tr = null; }
  if (tr) { const first = await tr.getFirstTimestamp(); for await (const r of new M.CanvasSink(tr, { poolSize: 2, ...opt }).canvasesAtTimestamps(ts.map(t => Math.max(t + .002, first)))) { if (r) r.canvas.at = r.timestamp; yield r?.canvas || null; } return; }
  const v = document.createElement("video"); v.muted = true; v.playsInline = true; v.src = m.url; await new Promise((r, j) => { v.onloadeddata = r; v.onerror = () => j(new Error("فيديو ما يتقراش")); });
  for (const t of ts) { v.currentTime = Math.min(t, m.dur - 0.01); await new Promise(r => { v.onseeked = r; setTimeout(r, 1200); }); yield v; }
}
const even = v => Math.round(v / 2) * 2;
async function exportAll(e, sureOut) {
  if (busy || !P.clips.length) return; const gap = Desk.holes(P).length; if (gap && sureOut !== true) { stop(); openAi(); log("", `مازالت ${gap === 1 ? "بلاصة فارغة تستنّى تصويرة" : Desk.many(gap, "بلاصة", "بلايص") + " فارغين يستنّاو في تصاور"}.`); return ag.buttons([["حطّ تصاوري وفيديواتي", () => Desk.mineIn(desk)], ["لوّجلي على تصاور مجانية", () => Desk.askFree(desk), true], ["خرّجو هكا", () => { closeAi(); exportAll(null, true); }, true]]); }
  if (sureOut !== true && P.page !== "copy" && !Remix.isOpen()) { const bad = (await dxLight()).filter(x => x.sev > 1 && x.fix && !x.slow); if (bad.length) { stop(); Doctor.close(); openAi(); log("", `قبل ما نخرّجو: ${bad.slice(0, 3).map(x => x.ar).join("، ")}${bad.length > 3 ? ` و${bad.length - 3} أخرين` : ""}.`); return ag.buttons([["صلّحهم وخرّجو", async (b, r) => { r.remove(); await dxFix(bad); closeAi(); exportAll(null, true); }], ["خرّجو هكا", (b, r) => { r.remove(); bad.forEach(x => { Doctor.learn(x.k, false); Doctor.fine(x.key); }); closeAi(); exportAll(null, true); }, true], ["وريهملي", () => { closeAi(); doctor(); }, true]]); } }
  let v = null; look2?.abort(); stop(); if (P.jobs.length) toast("فمّا مقطع مازال يخدم في السرفار: الفيديو يخرج بلا بيه"); busy = true; let lock; try { lock = await navigator.wakeLock?.request("screen"); } catch {}
  try {
    const ask1 = P.out?.q || ((navigator.deviceMemory || 8) < 4 ? 720 : 1080), l = [P.ratio, ...(P.out?.all ? Object.keys(RATIOS).filter(k => k !== P.ratio) : [])], got = []; let size = Math.min(Trouble.most(ask1), ask1), F = P.out?.fps || 30; live({ t: OUT, p: 0, cancel: () => { if (stopOut) stopOut.no = true; } }); if (size < ask1) toast(`التلفون يتعب بأكثر من ${size}: نخرّجوه بيها`);
    // 9.0 every form that was asked, one after the other; a phone that can't carry the size gets the one under it
    for (const [i, k] of l.entries()) {
      const [w, h] = RATIOS[k], many = l.length > 1 ? `${i + 1} من ${l.length} · ` : ""; if (many) live({ t: many + OUT, p: 0 });
      try { for (; ;) try { Trouble.begins({ id: P.id, size }); got.push([k, await render(even(w * size / 1080), even(h * size / 1080), (p, t) => live({ p, ...(t && { t: many + t }) }), { ...JSON.parse(JSON.stringify(P)), ratio: k }, F)]); break; } catch (e) { if (Trouble.kind(e) !== "mem" && !e.big || size <= 540) throw e; console.warn(e); size = [1440, 1080, 720, 540].find(s => s < size); if (size < 1080) F = 30; Trouble.lighter(size); Alive.rest(); live({ t: "التلفون تعب، نعاودوه أخفّ", p: 0 }); await wait(600); } }
      catch (e) { if (!got.length || !e.cancelled && Trouble.kind(e) !== "mem") throw e; break; }
      const b = got.at(-1)[1], r = { id: appDb.uid(), mode: "studio", provider: "المونتاج" + (many && " " + k), created: Date.now(), blob: b, mime: b.type, kind: "video", notes: [], secs: 0, thumb: await shot(0.3, 240) }; await appDb.put("results", r).catch(() => {});
    } live(null); v = got[0][1]; remember(); done(v, got);
  } catch (e) { v = null; live(null); toast(e.cancelled ? "بطّلنا" : Trouble.read(e, "ما خرجش").text); }
  finally { Trouble.ends(); busy = false; lock?.release?.(); seek(T); }
  if (v) inspect(v).catch(() => {});
}
// 🔎 5.4 after the video comes out (or «راجع الفيديو»): the file is measured, then the reviewer compares it with every order of this project. What is
// wrong is said as it is, with a button that repairs it and brings the video out again
let look2 = null;
const asked = () => [...(P.brief?.items || []).map(x => ({ t: x.do, step: x.step })), ...(P.asks || [])].slice(-20);
async function inspect(v) {
  if (busy) return toast("نكمّل اللي في يدّي ومبعد"); if (!P.clips.length) return need(); look2?.abort(); const me = look2 = new AbortController(), was = JSON.stringify([P.clips, P.over, P.texts, P.audio]), l = asked(), gone = () => me.signal.aborted; stop(); const A = v && fin ? fin : ag; if (A === ag) { openAi(); ag.log("المراجع", "نثبّت في الفيديو: الصورة، الصوت، والطلبات متاعك..."); } else { A.clear(); by4(A); } row1?.remove(); row1 = null;
  if (!localStorage.getItem("review_told")) { localStorage.setItem("review_told", "1"); A.log("", "باش نثبّتو فيه، تصاور صغار من الفيديو والصوت متاعو يمشيو للسرفار متاعك و Gemini."); } A.wait(true, () => me.abort()); A.step("نثبّتو في الصورة والصوت"); let m, r = null, why = "";
  try {
    const { measure } = await import("./review.js"); m = await measure(v, { total: total(), ratio: RATIOS[P.ratio], shot, mix: () => mix(16000, 1, { to: Math.min(total(), 90) }) }); if (gone()) throw 0; A.step("نقارنو بالطلبات متاعك");
    const q = [...checks(P, total, P.brief?.facts, media).filter(x => !/^(short|gap|over)$/.test(x.k)), ...await Doctor.scan(dx, true)], tip = q.filter(x => x.go && !x.fix && !(x.sev > 1)), facts = [...m.out, ...q.filter(x => !tip.includes(x))]; const text = l.length ? "This is everything the client asked, in order. A later order can change or cancel an earlier one: then the earlier one is ok.\n" + l.map((x, i) => `${i + 1}. ${x.t}${x.did ? ` (the app answered: ${x.did})` : ""}`).join("\n") : "راجع الفيديو";
    try { if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش"); r = await S.plan(text.slice(0, 5900), { ...slim(describe(null)), brief: { items: l.map(x => ({ do: x.t, step: x.step || "picture" })), checks: facts.map(x => x.en) } }, m.pics, m.ts, m.snd, { who: "review", signal: AbortSignal.any ? AbortSignal.any([me.signal, AbortSignal.timeout(150000)]) : me.signal }); } catch (e) { if (gone()) throw 0; why = e.name === "TimeoutError" ? "السرفار طوّل برشا" : e.message || String(e); }
    A.wait(false); if (busy || was !== JSON.stringify([P.clips, P.over, P.texts, P.audio])) return A.log("", "بدّلت الفيديو في وسط المراجعة. كي تكمّل قلّي «راجع الفيديو».");
    const box = document.createElement("div"), line = (c, t, w) => { const p = document.createElement("p"), i = document.createElement("i"), d = document.createElement("span"); p.className = c; d.textContent = t; if (w) { const s = document.createElement("small"); s.textContent = w; d.append(s); } p.append(i, d); box.append(p); }, h = document.createElement("b"); box.className = "brief"; h.textContent = "المراجعة"; box.append(h);
    const got = l.map((x, i) => r?.items?.find(z => z.n === i + 1)), no = got.filter(z => z?.ok === false).length, yes = got.filter(z => z?.ok).length, found = r?.found || []; if (r) l.forEach((x, i) => got[i] ? line(got[i].ok ? "ok" : "no", x.t, got[i].why) : line("", x.t, "ما نجّمش نتأكّد منها")); for (const x of facts) line("no", x.ar); for (const x of tip) line("", x.ar, x.go === "up" ? "نصيحة: «كبّرو 2K» يصفّيه" : "نصيحة"); for (const x of found) line("no", `${fmt(x.t)} · ${x.what}`); if (box.children.length > 1) A.put(box);
    const bad = no + facts.length + found.length, say = [r && l.length ? `عملت ${yes} من ${l.length} اللي طلبتهم.` : "", bad ? `لقيت ${bad === 1 ? "حاجة" : bad + " حاجات"} لازمها تصليح.` : r ? "ما لقيت حتى غلطة، الفيديو حاضر." : "الصورة والصوت مريقلين.", why && `أما ما نجّمتش نقارن بالطلبات متاعك: ${why}.`].filter(Boolean).join(" "); if (A === ag) log("", say); else if (gone()) return; else A.log("", say); ag.keep(say, true);
    const ops = r?.ops || [], mine = facts.filter(x => x.fix); told = bad ? { of: was, ops, found: seenBad(r, l) } : null; if (bad && (ops.length || mine.length || v && m.out.length)) row1 = A.buttons([["صلّحهم", () => mend(ops, mine, !!v)], ["خلّيه هكا", (b, q) => q.remove(), true]]); else if (why) row1 = A.buttons([["عاود راجع", () => inspect(v), true]]); if (!A.isOpen) ag.dot(true);
  } catch (e) { A.wait(false); if (gone()) { if (look2 === me && !busy && A === ag) ag.log("", "بطّلت المراجعة."); } else if (A === ag) log("", "ما كمّلتش المراجعة: " + (e.message || e)); } finally { if (look2 === me) look2 = null; }
}
// 🩺 8.0 the doctor (js/doctor.js): what it needs of the studio; its button on the picture; repairing in one step that one undo gives back
const dx = {
  P: () => P, total, ratio: () => RATIOS[P.ratio], starts, media, uid, len, find: id => find(id), little: (c, s) => little(c, s), mix: (...a) => mix(...a), talks: () => talks(), alive: l => setLive(l, { cam: "auto" }),
  bare: (c, t) => { strips = true; try { draw(c.getContext("2d", { willReadFrequently: true }), c.width, c.height, t, little, { ...P, texts: [] }); } finally { strips = false; } },
  under: t => { const h = at(t); return h ? JSON.stringify([h.c.m, h.c.look, h.c.adj, h.c.zoom, h.c.live, h.c.fit, h.c.bg, h.c.rot, h.c.trans, Math.round((h.c.in + h.x) * 2), P.ratio, P.over.filter(o => t >= o.at && t < o.at + o.d).map(o => [o.id, o.x, o.y, o.s, o.s0])]) : ""; },
  face: async c => { const p = await Promise.race([Who.facePath([c], [0]), wait(7000).then(() => [])]); return p[0]?.slice(1); },
  tool: k => TOOL[k] || "الخدمة", again: q => { P.lost = (P.lost || []).filter(x => x !== q && x.clip !== q.clip); const c = P.clips.find(x => x.id === q.clip); if (!c) return ""; after1.push(() => tool(q.kind, c, false, q.mv || "")); return "عاودت الخدمة في السرفار"; },
  sharp: (c, how) => { if (!Clear.can()) return false; for (const x of P.clips) if (x.m === c.m && !x.wall) x.hd = how; return true; },
  fill: async c => { const s = await Desk.fill(desk, c); return s === "pic" ? "حطّيت تصويرة مجانية" : s === "own" ? "حطّيت تصويرة من متاعك" : s ? "عملت خلفية" : ""; },
  music: async () => { const k = habit().music || "calm"; await putMusic(MUSIC[k] ? k : "calm"); return `حطّيت موسيقى ${MUSIC[MUSIC[k] ? k : "calm"][0]}`; }, quiets: async () => quiets((await hear()).sil || []), cutQuiet: async () => { const s = quiets((await hear()).sil || []), k = s.reduce((t, [a, b]) => t + b - a, 0); if (!s.length || total() - k < .5) return ""; [...s].reverse().forEach(([a, b]) => cutRange(a, b)); return `قصّيت ${k.toFixed(1)} ثانية سكوت`; },
};
let dxAt = 0, dxNow = [], dxAuto = null; const dxTried = new Set(), DEEP = /^(loudm|loud|low|mute|quiet|face)$/;
const dxLight = async () => { try { return dxNow = P.clips.length ? await Doctor.scan(dx) : []; } catch (e) { console.warn(e); return dxNow = []; } };
function health() { clearTimeout(dxAt); dxAt = setTimeout(async () => {
  const typing = panel === "words" || /^(INPUT|TEXTAREA)$/.test(document.activeElement?.tagName || ""); if (busy || asking || playing || typing || document.hidden || Remix.isOpen() || Desk.working()) return void (dxAt = setTimeout(health, 1500)); if (P.page === "copy") { dxNow = []; return dxChip(); }
  await dxLight(); const own = dxNow.filter(x => x.fix && !x.slow && Doctor.sure(x.k) && !dxTried.has(P.id + x.key)); if (own.length) { own.forEach(x => dxTried.add(P.id + x.key)); const was = JSON.stringify(P), r = await dxFix(own, true); if (r?.did.length) { dxAuto = { was, l: r.did }; toast("صلّحت وحدي: " + r.did.map(x => x.s).slice(0, 2).join("، ")); } } dxChip();
}, 1300); }
function dxChip() { const b = $("dx"), n = dxNow.length; b.classList.toggle("hide", !n || !P.clips.length); b.classList.toggle("bad", dxNow.some(x => x.sev > 1)); b.lastElementChild.textContent = n; b.setAttribute("aria-label", `الأخطاء: ${n}`); }
// what is to be repaired is looked for again just before: the timeline may have changed since. One repair can disturb another (a silence cut out
// takes its time from the words above it): it looks again after each round, until nothing is left that can be repaired. all: everything that is found
const after1 = []; let hard = false;      // hard: the person says that it is still wrong
async function heal(keys, deep, all = false) {
  const did = [], tried = new Map(); let was = null, left = [], no = [];
  for (let i = 0; i < 5; i++) {
    left = await Doctor.scan(dx, deep, all && hard); if (i > 3) break; was ??= new Set(left.map(x => x.key)); const l = left.filter(x => x.fix && (tried.get(x.key) || 0) < 2 && (all || keys.has(x.key) || i && !x.slow && !was.has(x.key))); if (!l.length) break; l.forEach(x => tried.set(x.key, (tried.get(x.key) || 0) + 1));
    const r = await Doctor.repair(dx, l); no = r.no; for (const x of r.did) if (!did.some(q => q.key === x.key)) did.push(x); if (!r.did.length) break;
  }
  return { did, no: no.filter(x => !did.some(q => q.key === x.key)), left };
}
const drain = async () => { for (const f of after1.splice(0)) try { await f(); } catch (e) { console.warn(e); } };
async function dxFix(l, alone) {
  if (busy) { toast("نكمّل اللي في يدّي ومبعد"); return null; } const keys = new Set(l.map(x => x.key)), slow = l.some(x => x.slow), was = JSON.stringify(P); let r = { did: [], no: [] }; stop(); busy = true; if (slow) live({ t: "نصلّحو", p: .1 });
  try { r = await heal(keys, l.some(x => DEEP.test(x.k))); if (!alone) grow(r.did); } catch (e) { toast(e.message || String(e)); } finally { busy = false; if (slow) live(null); }
  if (JSON.stringify(P) !== was) { undoS.push(was); if (undoS.length > 80) undoS.shift(); redoS.length = 0; changed(); if (!alone) r.did.forEach(x => Doctor.learn(x.k, true)); } if (!alone && r.no.length && !r.did.length) toast(r.no[0].e || "ما نجّمتش نصلّحها توّا، عاود شويّة أخرى"); drain(); await dxLight(); dxChip(); return r;
}
async function doctor(deep = true) {
  if (!need()) return; if (busy) return toast("نكمّل اللي في يدّي ومبعد"); stop(); closeAi(); let l; if (deep) { live({ t: "نشوفو الصورة، الكلام والصوت", p: .3 }); try { l = await Doctor.scan(dx, true); } finally { live(null); } } else l = dxNow;
  Doctor.open(dx, l, { fix: x => dxFix(x), fine: x => { Doctor.learn(x.k, false); Doctor.fine(x.key); dxNow = dxNow.filter(q => q.key !== x.key); dxChip(); }, show: x => { stop(); if (x.el && find(x.el)) { sel = x.el; tools(); lanes(); } seek(x.t); follow(); }, go: x => { const f = find(x.id)?.x; if (!f) return; sel = x.id; changed(); if (x.go === "hole") Desk.one(desk, f); else if (x.go === "up") tool("upscale", f); } });
}
// 8.1 by words: «صلّح الأخطاء». What can be measured is repaired, round after round; what the reviewer had found (or finds now, when it answers) is
// repaired too; then it is looked at once more and told as it is. One «رجّع» gives all of it back. again: «ما صلحتش», «مازال فما أخطاء»
let told = null;      // what the reviewer found last, and of which timeline
const face1 = () => JSON.stringify([P.clips, P.over, P.texts, P.audio]);
async function doctorSay(again = false) {
  const b = busy, depth = undoS.length, was = JSON.stringify(P), seen = told?.of === face1() ? told : null; row1?.remove(); row1 = null; stop(); busy = true; hard = again; let r = { did: [], left: [] }, ai = [], why = "", card = null; const me = new AbortController();
  const list = (l, left) => { const x = card || el1("div", "", "brief"), t = el1("b", "التصليح"); x.replaceChildren(t); for (const [c, s, w] of l) { const p = el1("p", "", c), d = el1("span", s); if (w) d.append(el1("small", w)); p.append(el1("i"), d); x.append(p); } for (const q of left) { const p = el1("p", "", "no"), d = el1("span", q.ar); d.append(el1("small", q.why)); p.append(el1("i"), d); x.append(p); } if (!card && (l.length || left.length)) ag.put(card = x); };
  const rows = () => [...r.did.map(x => ["ok", x.s]), ...ai.map(x => ["ok", x])];
  try {
    ag.wait(true, () => me.abort()); if (seen?.ops.length) { ag.step("نصلّحو اللي لقاه المراجع"); const depth1 = undoS.length; await apply(seen.ops, true).catch(e => { why = e.message || String(e); }); undoS.length = Math.min(undoS.length, depth1); if (!why) ai.push(...seen.found); }
    ag.step("نشوفو الصورة، الكلام والصوت"); r = await heal(new Set(), true, true); if (JSON.stringify(P) !== was) changed(); list(rows(), r.left);
    if (!seen && !me.signal.aborted) { ag.step("المراجع يثبّت بعينيه"); const q = await reviewer(me.signal).catch(e => { why = e.message || String(e); return null; }); if (q && !me.signal.aborted) { if (q.ops.length) { ag.step("نصلّحو اللي لقاه المراجع"); const d = undoS.length; await apply(q.ops, true); undoS.length = Math.min(undoS.length, d); ai.push(...q.found); const z = await heal(new Set(), false, true); r.did.push(...z.did.filter(x => !r.did.some(y => y.key === x.key))); r.left = z.left; } else if (q.found.length) ai.length = 0, r.said = q.found; list(rows(), r.left); } }
  } catch (e) { why = e.message || String(e); } finally { busy = b; hard = false; ag.wait(false); if (JSON.stringify(P) !== was) { undoS.length = Math.min(depth, undoS.length); undoS.push(was); redoS.length = 0; changed(); lastDid = { text: "صلّح الأخطاء", did: "صلّحت الأخطاء", depth, jobs: P.jobs.map(j => j.id), designs: [] }; } }
  told = null; r.did.forEach(x => Doctor.learn(x.k, true)); grow(r.did); drain(); await dxLight(); dxChip(); const n = r.did.length + ai.length, some = k => k === 1 ? "حاجة" : k === 2 ? "زوز حوايج" : k < 11 ? `${k} حوايج` : `${k} حاجة`;
  const say = n ? `صلّحت ${some(n)}.${r.left.length ? ` باقي ${some(r.left.length)} ما نجّمتش عليها توّا.` : " ما عاد باقي حتى غلطة نشوفها."}` : r.left.length ? `لقيت ${some(r.left.length)} ما نجّمتش نصلّحها توّا.` : r.said ? `المراجع لقى: ${r.said.join("، ")}. قلّي كيفاش تحبّها ونعملها.` : "ثبّتت في الكلام والصورة والصوت: ما لقيت حتى غلطة نقيسها."; log("", say); ag.keep(say, true);
  if (n) { fix1([["شوف الفيديو", () => { closeAi(); seek(0); start(); }], ["رجّع كيما كان", () => { if (!busy && undoS.length) { step(undoS, redoS); log("", "رجّعت كيما كان."); } }, true]]); if (!again) return; } if (!n || again) wrongs();
}
const el1 = (n, t = "", c = "") => { const e = document.createElement(n); e.textContent = t; if (c) e.className = c; return e; }, fix1 = l => ag.buttons(l);
// it sees nothing wrong and the person does: the usual complaints, each with what repairs it
function wrongs() {
  log("", "شنوّة اللي موش عاجبك بالضبط؟ اضغط عليه ونصلّحو، ولا اكتبهولي."); const go = (say, f) => async (b, r) => { if (busy) return; r.remove(); const was = JSON.stringify(P); mark(); const s = await f(); if (JSON.stringify(P) === was) undoS.pop(); changed(); log("", s || say); };
  ag.buttons([
    ["الصورة موش واضحة", go("وضّحت الصورة.", () => { const l = P.clips.filter(c => !c.wall && media.get(c.m)); l.forEach(c => { c.hd = c.hd === 1 ? 2 : c.hd || 1; }); grow(l.map(c => ({ k: "soft", up: c.id }))); return l.length ? "" : "ما ثمّاش تصويرة ولا فيديو توضّحها."; })],
    ["الكلام ما يتقراش", go("كبّرت الكلام وعطيتو خلفية.", () => { const l = P.texts.filter(x => !x.off); l.forEach(x => { x.style = "box"; delete x.color; x.size = Math.min(2, (x.size || 1) * 1.15); }); return l.length ? "" : "ما ثمّاش كلام مكتوب في الفيديو."; })],
    ["الصوت خايب", (b, r) => { r.remove(); ask("نظّف الصوت"); }], ["الحركة ماسطة", (b, r) => { r.remove(); ask("زيد حركة للتصاور"); }],
    ["فيه حاجة زايدة", (b, r) => { r.remove(); ask("شنوة فما في الفيديو"); }], ["موش اللي طلبتو", (b, r) => { r.remove(); const l = asked(); if (l.length) ask(l.at(-1).t); else log("", "عاود اكتبلي طلبك بكلمتين ونعملو من جديد."); }, true]]);
}
// the reviewer compares the timeline with what was asked -> { ops, found }
async function reviewer(signal) {
  if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش"); if (!localStorage.getItem("review_told")) { localStorage.setItem("review_told", "1"); log("", "باش نثبّتو فيه، تصاور صغار من الفيديو والصوت متاعو يمشيو للسرفار متاعك و Gemini."); }
  const { measure } = await import("./review.js"), l = asked(), m = await measure(null, { total: total(), ratio: RATIOS[P.ratio], shot, mix: () => mix(16000, 1, { to: Math.min(total(), 90) }) }), stop1 = AbortSignal.any ? AbortSignal.any([signal, AbortSignal.timeout(90000)]) : signal;
  const r = await S.plan((l.length ? "This is everything the client asked, in order. A later order can change or cancel an earlier one: then the earlier one is ok.\n" + l.map((x, i) => `${i + 1}. ${x.t}${x.did ? ` (the app answered: ${x.did})` : ""}`).join("\n") : "راجع الفيديو").slice(0, 5900), { ...slim(describe(null)), brief: { items: l.map(x => ({ do: x.t, step: x.step || "picture" })), checks: [] } }, m.pics, m.ts, m.snd, { who: "review", signal: stop1 }); return { ops: r?.ops || [], found: seenBad(r, l) };
}
const seenBad = (r, l) => [...(r?.items || []).filter(z => z?.ok === false && l[z.n - 1]).map(z => l[z.n - 1].t + (z.why ? ` (${z.why})` : "")), ...(r?.found || []).map(x => `${fmt(x.t)} · ${x.what}`)].slice(0, 8);
// the pictures that were made clearer here are also grown on the server, quietly, one after the other: the bigger one takes the place by itself
let growOff = 0; async function grow(did) {
  const ids = did.filter(x => x.k === "soft" && x.up).map(x => x.up); if (!ids.length || Date.now() < growOff || S.busyUp?.()) return; const done = new Set();
  for (const id of ids.slice(0, 4)) { const c = P.clips.find(x => x.id === id), m = c && media.get(c.m); if (!m || done.has(m.id) || P.words?.[m.id] || P.jobs.some(j => j.clip === c.id) || m.blob.size > 24e6 || m.kind === "video" && m.dur > 20) continue; done.add(m.id);
    try { if (!(await S.ensureId())) return; const src = m.kind === "image" ? await photoOf(m) : m.blob, j = await S.startEnh(src, { size: "2k" }); P.jobs.push({ id: j, clip: c.id, kind: "upscale", whole: true, at: Date.now(), auto: true }); await store(); lanes(); watch(); } catch (e) { growOff = Date.now() + 36e5; return console.warn(e); } }
}
const photoOf = async m => { if (/jpe?g|png/.test(m.blob.type) && m.blob.size <= 3e6) return m.blob; const k = Math.min(1, 2000 / Math.max(m.w, m.h)), x = document.createElement("canvas"); x.width = m.w * k; x.height = m.h * k; x.getContext("2d").drawImage(m.img, 0, 0, x.width, x.height); return new Promise(q => x.toBlob(q, "image/jpeg", .93)); };
async function mend(ops, mine, out) {
  if (busy) return toast("نكمّل اللي في يدّي ومبعد"); if (fin) { const f = fin; fin = null; f.close(true); } row1?.remove(); row1 = null; stop(); busy = true; const depth = undoS.length; let ok = true;
  try { if (ops.length) await apply(ops); else mark(); const keys = new Set(mine.map(x => x.key)); if (keys.size) grow((await heal(keys, true, true)).did); lastDid = { text: "صلّحهم", did: "صلّحت", depth, jobs: P.jobs.map(j => j.id), designs: [] }; }
  catch (e) { ok = false; log("", Trouble.read(e, "ما كمّلش").text); } finally { busy = false; ag.wait(false); ag.mini(false); $("cursor").classList.add("hide"); changed(); drain(); }
  if (!ok) return; openAi(); log("", out ? "صلّحت. نخرّجو من جديد ونثبّت مرّة أخرى." : "صلّحت. نثبّت مرّة أخرى."); if (out) { closeAi(); await exportAll(); } else await inspect(null);
}
// 5.9 the finished video has its own screen (js/ready.js): in the phone at once, in the chat when the app is open inside Telegram; the reviewer answers there
let fin = null;
function done(v, all = [], k = P.ratio) {
  try { Remix.finished(desk); } catch (e) { console.warn(e); } closeAi(); fin = Ready.show({ blob: v, ratio: RATIOS[k], ...(all.length > 1 && { title: `حاضر بمقاس ${k}` }), name: `taswira-${all.length > 1 ? k.replace(":", "x") + "-" : ""}${new Date().toISOString().slice(0, 16).replace(/\D/g, "")}.mp4`, caption: "✅ الفيديو متاعك · تصويرة تحيا", sub: `${fmt(total()).replace(/\.\d$/, "")} · ${(v.size / 1e6).toFixed(1)} MB`, more: [...all.filter(q => q[0] !== k).map(q => [`المقاس ${q[0]}`, f => { f.close(); done(q[1], all, q[0]); }]), ["ارجع للمونتاج", f => f.close()]], onClose: () => { fin = null; look2?.abort(); } });
}
const by4 = A => { const by = new Set((P.credits || []).filter(c => [...P.clips, ...P.over].some(x => x.m === c.m)).map(c => c.t)); if (by.size) A.log("", "فيه حاجات من مكتبات مجانية تطلب ذكر صاحبها. حطّ هذا في الوصف: " + [...by].join(" · ")); };
const little = (cl, s) => { const m = media.get(cl.m), n = m?.thumbs.length; return n ? m.thumbs[clamp(Math.floor(s / (m.dur || 1) * n), 0, n - 1)] : m?.img || null; };
function still(t, w) { const c = document.createElement("canvas"), r = RATIOS[P.ratio]; c.width = w; c.height = Math.round(w * r[1] / r[0]); strips = true; try { draw(c.getContext("2d"), c.width, c.height, t, little); } finally { strips = false; } return c; }
async function shot(t, w = 320) {               // one small picture of the timeline, from the film strips (fast)
  const c = still(t, w); return new Promise(k => c.toBlob(k, "image/jpeg", 0.72));
}

// ------------------------------------------------------------------ server tools: the result takes the clip's place
let liveOff = null;
function live(o) { const L = $("live"); if (!o) { L.classList.add("hide"); L.querySelector("img").removeAttribute("src"); return; } L.classList.remove("hide"); if (o.t) $("liveT").textContent = o.t; if (o.p != null) $("liveB").style.width = Math.round(o.p * 100) + "%"; if (o.s != null) $("liveS").textContent = o.s; else if (o.t) $("liveS").textContent = ""; if (o.img) L.querySelector("img").src = o.img; if (o.cancel) liveOff = o.cancel; }
$("liveX").onclick = () => liveOff?.();
const TOOL = { body: "نقلّدو حركات الفيديو", mine: "نردّوه بصوتك", move: "نحرّكو التصويرة بالكود", upscale: "نزيدو الجودة", hands: "نحرّكو اليدين والفم", talk: "نخلّيو الوجه يحكي", lips: "نركّبو الفم على الصوت" };
async function tool(kind, c, ok = false, mv = "", more = {}) {
  if (busy) return; if (P.jobs.some(j => j.clip === c.id)) return toast("المقطع هذا يخدم توّا");
  const m = media.get(c.m), s = starts()[P.clips.indexOf(c)]; let snd = null, to = s;
  if (kind !== "upscale") {
    if (kind !== "move" && kind !== "body") {
    for (const a of P.audio) { if (a.music || a.fx) continue; const e = a.at + a.out - a.in; if (a.at < s + len(c) && e > s) to = Math.max(to, e); }
    if (to - s < 0.5) { sel = c.id; return Shop.run(kind, shop); }
    }
    if (localStorage.getItem("consent") !== "1") { openAi(); log("قبل ما نبداو", "الوجه هذا متاعك، ولا عندك إذن مولاه؟ التصويرة والصوت يمشيو لسرفارك."); const b = document.createElement("button"); b.className = "cta"; b.textContent = "إي، موافق"; b.onclick = () => { localStorage.setItem("consent", "1"); b.remove(); closeAi(); tool(kind, c, false, mv, more); }; $("aiLog").append(b); return; }
  }
  stop(); busy = true; live({ t: "نحضّرو المقطع", p: 0, cancel: () => { if (stopOut) stopOut.no = true; } });
  try {
    if (!/^(upscale|move|body)$/.test(kind)) { const b = await mix(16000, 1, { own: false, bg: false, from: s, to: Math.min(to, s + 30) }); snd = encodeWav(b.getChannelData(0), 16000); }
    if (!(await S.ensureId())) { if (/^(talk|hands)$/.test(kind) && m.kind === "image") { live(null); return await lite(c, m, snd); } throw new Error("سرفارك ما جاوبش. استنّى دقيقة وعاود."); }
    let src = m.blob; const whole = m.kind === "image" || ((kind === "upscale" || c.in < 0.05 && c.out > m.dur - 0.05) && m.dur <= 30 && m.blob.size < 38e6);
    if (!whole) { const k = Math.min(1, 1280 / Math.max(m.w, m.h)), W = even(m.w * k), H = even(m.h * k); src = await render(W, H, p => live({ p: p * .5 }), { ...blank(), clips: [{ ...c, out: Math.min(c.out, c.in + 30), speed: 1, look: "none", zoom: "none", trans: "none" }] }); }
    else if (m.kind === "image") src = await photoOf(m);
    live({ t: "نبعثو لسرفارك" });
    const id = await (kind === "upscale" ? S.startEnh(src, { size: more.size || "2k" }) : kind === "body" ? S.startMove(src, { video: more.video }) : kind === "move" ? S.startMove(src, { move: mv, secs: clamp(len(c), 3, 15) }) : kind === "hands" ? S.startHands(src, snd) : kind === "talk" ? S.start(src, snd) : S.startSync(src, snd));
    P.jobs.push({ id, clip: c.id, kind, whole, at: Date.now(), ...(mv && { mv }), ...(kind === "body" && { once: true }) }); P.lost = (P.lost || []).filter(x => x.clip !== c.id); await store(); lanes(); watch();
  } catch (e0) { let e = e0; live(null); if (e.status === 428) localStorage.removeItem("consent");
    if (snd && m.kind === "image" && /^(talk|hands)$/.test(kind) && e.name !== "AbortError" && (!e.status || e.status >= 500 || e.off)) { try { await lite(c, m, snd); return; } catch (x) { e = x; } }      // nobody answered: it talks all the same
    const t = Trouble.read(e).text; if (kind === "upscale" && !c.hd && Clear.can()) { edit(() => dx.sharp(c, 1)); toast(`وضّحتها في التلفون توّا. ${t}`); } else toast(t); }
  finally { busy = false; }
}
// the server is away: the face talks all the same, made on the phone (js/lite.js), a little simpler
async function lite(c, m, snd) {
  const L = await import("./lite.js"), A = new (window.AudioContext || window.webkitAudioContext)(), stop1 = new AbortController(); live({ t: "السرفار راقد، نعملوها في التلفون", p: .02, cancel: () => stop1.abort() });
  try { const r = await L.render(await photoOf(m), snd, { audioCtx: A, signal: stop1.signal, preview: document.createElement("canvas"), onStage: s => live({ s }), onProgress: p => live({ p }) }); await swap({ clip: c.id, kind: "talk" }, r.blob); toast("التصويرة تحكي توّا"); } catch (e) { if (!e?.cancelled) throw e; } finally { live(null); if (A.state !== "closed") A.close().catch(() => {}); }
}
// 🧰 8.1 what the workshop borrows (js/workshop.js), the board for the finger (js/pen.js), and the moment on the screen kept as a photo
const under1 = c => { const s = starts()[P.clips.indexOf(c)], e = s + len(c); return [s, e]; };
const shop = {
  openAi: () => openAi(), closeAi: () => closeAi(), log: (...a) => log(...a), buttons: l => (row1?.remove(), row1 = ag.buttons(l)), toast: t => toast(t), ask: t => ask(t), owner: () => S.isOwner(), draw: () => board(), snap: () => snap(), keep: () => keepInChat(), add: l => pickMain(l),
  clip: kind => { const ok = c => c && !c.wall && media.get(c.m) && (!kind || media.get(c.m).kind === kind), a = sel && P.clips.find(c => c.id === sel), b = at(T)?.c, l = P.clips.filter(ok); return ok(a) ? a : ok(b) ? b : l.length === 1 ? l[0] : l.at(-1) || null; },
  show: (c, k) => { closeAi(); sel = c.id; panel = k; changed(); }, alive: c => { closeAi(); bringAlive(c); }, tool: (k, c, more = {}) => { closeAi(); return tool(k, c, false, "", more); }, seek: c => { sel = c.id; seek(under1(c)[0] + .05); follow(); tools(); lanes(); },
  put: async (f, name) => { try { const m = await addMedia(f, name || f.name || "ملف"); if (!P.clips.length) { const r = m.w / m.h; P.ratio = r > 1.3 ? "16:9" : r > .9 ? "1:1" : r > .7 ? "4:5" : "9:16"; } let c; edit(() => { c = clipOf(m); const h = at(T); P.clips.splice(P.clips.length && h && T < total() - .05 ? P.clips.indexOf(h.c) + 1 : P.clips.length, 0, c); sel = c.id; }); shop.seek(c); return c; } catch (e) { toast(e.message || "ملف ما تحلّش"); return null; } },
  voiced: c => { const [s, e] = under1(c); return P.audio.some(a => !a.music && !a.fx && Math.min(e, a.at + a.out - a.in) - Math.max(s, a.at) >= .5); },
  record: (c, then) => { shop.seek(c); heard1 = then; if (media.get(c.m).kind === "image" && len(c) < 20) { edit(() => { c.out = c.in + 20; }); const w = heard1; heard1 = () => { const a = P.audio.find(x => x.id === sel) || P.audio.at(-1); if (a) c.out = c.in + Math.max(1, a.out - a.in); changed(); w(); }; } record(); },
  sound: async (f, c) => { const n = P.audio.length; await addSound(f, f.name, under1(c)[0]); const a = P.audio[n]; if (a && media.get(c.m).kind === "image") { c.out = c.in + Math.min(60, a.out - a.in); changed(); } return !!a; }, expect: f => { expecting = f; $("aiSay").focus(); },
  read: async (t, c) => { if (busy) return false; busy = true; ag.wait(true); try { if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش باش يقراه. سجّلو بصوتك."); mark(); const n = P.audio.length; await readOut([], t, under1(c)[0]); const a = P.audio[n]; if (a && media.get(c.m).kind === "image") c.out = c.in + a.out - a.in; changed(); return !!a; } catch (e) { log("", e.message || String(e)); return false; } finally { busy = false; ag.wait(false); } },
  mine: async () => { const l = P.audio.filter(a => !a.music && !a.fx), a = l.find(x => x.id === sel) || l.find(x => T >= x.at && T < x.at + x.out - x.in) || l[0]; if (!a) { openAi(); log("", "شنوّة نردّو بصوتك؟"); row1 = ag.buttons([["سجّل صوت", () => { closeAi(); record(); }], ["صوت من التلفون", () => $("fAud").click()]]); return; } if (busy) return; busy = true; live({ t: "نبعثو الصوت", p: 0 }); try { if (!(await S.ensureId())) throw new Error("سرفارك ما جاوبش. استنّى دقيقة وعاود."); const id = await S.startVoice(media.get(a.m).blob); P.jobs.push({ id, sound: a.id, clip: "", kind: "mine", at: Date.now() }); await store(); lanes(); watch(); } catch (e) { live(null); toast(Trouble.read(e).text); } finally { busy = false; } },
};
const penWords = text => { const [W, H] = RATIOS[P.ratio], x = P.texts.find(q => !q.off && T >= q.at && T < q.at + q.d) || P.texts.find(q => !q.off && !q.cap), b = x && Doctor.box(x, RATIOS[P.ratio]); let f = null; { const h = at(T), m = h && media.get(h.c.m), q = m?.face?.length && look1(Who.faceAt(m.face, Pace.sec(h.c, h.x)), h.c); if (q) f = q; } return Pen.wants(text, W, H, f, b); };
// 🗄️ «احفظ المشروع في الـdiscussion»: now, and said truly how it went
async function keepInChat() {
  if (!Cloud.able()) return log("", "حلّ التطبيق من البوت في Telegram، ووقتها كل مشاريعك تتحفظ في الـdiscussion متاعك وحدها."); await store(); localStorage.setItem("chatdb", "1"); log("", "نبعثو المشروع للـdiscussion متاعك..."); ag.wait(true);
  try { await Cloud.open(); if (!Cloud.st.on) return log("", "السرفار ما وصلش للبوت توّا. المشروع محفوظ في التلفون، ونبعثوه وحدنا كي يرجع."); await Cloud.sync({ force: true }); const x = Cloud.st.items[P.id]; log("", x?.ok ? "المشروع محفوظ في الـdiscussion متاعك. تلقاه في «مشاريعي» من أي تلفون." : Cloud.st.bad ? Cloud.line(Cloud.st).text : "وصل للسرفار، وTelegram مازال يحفظ فيه. تلقاه في «مشاريعي»."); } catch (e) { log("", Trouble.read(e).text); } finally { ag.wait(false); }
}
let expecting = null; const serve = k => { if (busy) return toast("نكمّل اللي في يدّي ومبعد"); stop(); return Shop.run(k, shop); };
function board(x = null) {
  if (busy) return; if (!x && !P.clips.length) return need(); stop(); closeAi(); const [W, H] = RATIOS[P.ratio], S1 = Math.min(W, H), k = x?.s ?? 1, off = x && [(x.x - .5) * W / S1, (x.y - .5) * H / S1], from = x && x.strokes.map(q => ({ ...q, w: q.w * k, p: q.p.map(([a, b]) => [a * k + off[0], b * k + off[1]]) })); sel = null; panel = null; group = null; if (x) { x.off1 = true; } paint(); lanes();
  Pen.open({ stage: $("stage"), canvas: cv, side: $("side"), W, H, from, how: x?.how, closed: () => { if (x) delete x.off1; tools(); paint(); }, done: (l, how) => { if (x) { edit(() => { if (!l.length) { P.over = P.over.filter(o => o !== x); return; } const y = Pen.item(l, W, H); Object.assign(x, { x: y.x, y: y.y, s: 1, strokes: y.strokes, how }); }); } else edit(() => { const at0 = T >= total() - .3 ? Math.max(0, total() - 3) : T, y = { id: uid(), ...Pen.item(l, W, H, { how }), at: at0, d: Math.min(4, Math.max(.8, total() - at0)) }; P.over.push(y); sel = y.id; }); const y = x || P.over.at(-1); if (y && P.over.includes(y)) { P.asks = [...P.asks || [], { t: "رسمة بصبعي" }].slice(-30); lookAt(y.id); } } });
}
async function snap() {
  if (!need() || busy) return; stop(); const [w, h] = RATIOS[P.ratio], k = 1080 / Math.min(w, h), c = document.createElement("canvas"); c.width = even(w * k); c.height = even(h * k); toast("نحفظو اللقطة..."); const g = c.getContext("2d"), was = sel; sel = null; try { paint(); await wait(120); draw(g, c.width, c.height, T, (cl, s) => { const m = media.get(cl.m); return m.img || m.el; }); } finally { sel = was; }
  const b = await new Promise(r => c.toBlob(r, "image/jpeg", .94)); if (!b) return toast("ما نجّمتش نحفظها"); await Give.save({ blob: b, name: `taswira-${Date.now().toString(36)}.jpg`, caption: "📸 لقطة من المونتاج", say: t => toast(t) }); return b;
}
let watching = false;
async function watch() {                        // follows the server's work, with the picture being drawn
  if (watching) return; watching = true; let miss = 0;
  while (P.jobs.length) {
    const j = P.jobs[0]; let s; try { s = await S.status(j.id); miss = 0; } catch { if (++miss > 30) break; await new Promise(r => setTimeout(r, 6000)); continue; }
    if (!P.jobs.includes(j)) continue;
    const end = () => { P.jobs = P.jobs.filter(x => x !== j); live(null); save(); lanes(); };
    if (s.state === "done") { try { if (!j.auto) live({ t: "نجيبو النتيجة", p: 1 }); while (busy || playing) await wait(700); await swap(j, await S.video(j.id)); toast(j.auto ? `المقطع ${P.clips.findIndex(c => c.id === j.clip) + 1} ولّى 2K` : "كمل، تبدّل المقطع"); } catch (e) { if (/^(off|sleep)$/.test(Trouble.kind(e)) && (j.lost = (j.lost || 0) + 1) < 6) { live(null); await new Promise(r => setTimeout(r, 8000)); continue; } toast(Trouble.read(e, "النتيجة ما وصلتش").text); } end(); continue; }
    if (s.state === "failed" || s.state === "gone") { end(); if (j.auto) continue; if (!j.once && P.clips.some(c => c.id === j.clip)) { P.lost = [...(P.lost || []).filter(x => x.clip !== j.clip), { clip: j.clip, kind: j.kind, mv: j.mv, why: s.state === "gone" ? "السرفار تعاود شعل ونسى الخدمة" : String(s.error || "").slice(0, 90) }].slice(-4); save(); health(); } toast(s.state === "gone" ? "السرفار تعاود شعل ونسى الخدمة، عاودها" : "ما كمّلش: " + String(s.error || "").slice(0, 100)); continue; }
    if (!hidden && !j.auto) live({ t: TOOL[j.kind], p: s.progress || 0, s: s.state === "queued" ? (s.ahead ? `في الصف، ${s.ahead} قبلك` : "السرفار يحضّر") : s.now || "", cancel: () => { S.cancel(j.id); end(); } });
    if (s.watch && /^\/watch\/[\w-]+\/[0-9a-f]+$/.test(s.watch) && !hidden && !j.auto) try { const q = await (await fetch(S.base_() + s.watch + "/stages.json", { cache: "no-store" })).json(); if (Number.isInteger(q.live?.k)) live({ img: `${S.base_()}${s.watch}/live/${q.live.k}.jpg${q.live.kind === "hands" ? "?h" : ""}` }); } catch {}
    await new Promise(r => setTimeout(r, document.hidden ? 15000 : 2500));
  }
  watching = false;
}
let hidden = false;
$("live").addEventListener("click", e => { if (e.target.id !== "liveX" && P.jobs.length && !busy) { hidden = true; live(null); toast("يكمّل وحدو، وانت كمّل المونتاج"); } });
async function swap(j, blob) {
  if (j.sound) { const x = P.audio.find(a => a.id === j.sound); if (!x) return; const m = await addMedia(new Blob([blob], { type: /^video|mp4/.test(blob.type) ? "audio/mp4" : blob.type || "audio/wav" }), "بصوتي"); mark(); x.m = m.id; x.out = Math.min(x.out, m.dur); x.in = Math.min(x.in, Math.max(0, x.out - .2)); delete x.m0; delete x.tone; return changed(); }
  const c = P.clips.find(x => x.id === j.clip); if (!c) return; const m = await addMedia(blob, TOOL[j.kind]); mark(); const old = media.get(c.m); if (j.kind === "upscale" && j.whole) for (const x of P.clips) if (x !== c && x.m === old.id) { x.m = m.id; delete x.hd; if (m.kind === "video") x.out = Math.min(x.out, m.dur); } if (j.kind === "upscale") delete c.hd; c.m = m.id;
  if (m.kind !== "image") { const same = j.kind === "upscale" && j.whole && Math.abs(m.dur - old.dur) < 0.6; if (same) c.out = Math.min(c.out, m.dur); else { c.in = 0; c.out = m.dur; } if (j.kind !== "upscale") { c.vol = 0; c.zoom = "none"; c.speed = 1; } }  // the voice is already on its own track
  hidden = false; changed();
}

// ------------------------------------------------------------------ the agents: they move, and each edit is done in view
const WHO = { pose: "المصوّر", path: "الموشن", keys: "الموشن", key: "المصوّر", out: "المخرج", pip: "المخرج", swap: "المخرج", curve: "المخرج", motion: "الموشن", scene: "الموشن", wear: "المصوّر", steady: "المصوّر", copy: "المخرج", read: "الصوت", nudge: "الكاتب", fade: "الصوت", cut: "المخرج", move: "المخرج", length: "المخرج", ratio: "المخرج", zoom: "المصوّر", trans: "المصوّر", look: "الألوان", speed: "المخرج", volume: "الصوت", text: "الكاتب", tool: "المخرج", music: "الصوت", sfx: "الصوت", beat: "الصوت", sticker: "الكاتب", captions: "الكاتب", bg: "المصوّر", track: "المصوّر", turn: "المصوّر", freeze: "المخرج", reverse: "المخرج", clean: "الصوت", voice: "الصوت", fx: "المؤثرات", find: "المكتبة", draw: "الرسّام", move_style: "الموشن", remove: "المخرج", skill: "المهارات", set: "المخرج", drop: "المخرج", adjust: "الألوان" };
const CHIPS = [["اعمللي فيديو", () => { if (!busy) { row1?.remove(); whatAbout(); } }], "اعطيني أفكار", ["قلّد فيديو", () => Remix.pick(desk)], ["أفلام جاهزة", () => Desk.shelfOf(desk)], "اعطيني برومت", ["برومت طويل", howBrief], ["ولّد تصويرة", () => askDraw()], ["تعلّم موشن", () => learnMoves()], ["راجع الفيديو", () => inspect(null)], "زيد موشن غرافيك", "فسّخ كل شي", "زيد اهتزاز", "نحّي السكوت", "زيد موسيقى حماسية", "زيد مطر وصوت رعد", "اكتب الكلام على الفيديو", "منتجو فيديو محترف", "ألوان سينما", "نظّم المونتاج", ["شنوّة تتفكّر؟", () => ask("شنوّة تتفكّر؟")]];
const ag = popup({ host: $("stage"), title: "المساعد", hint: "مثلاً: زيد مطر", hello: "قلّي شنوّة نزيد ولا نبدّل، نعملو توّا. مثلاً: «زيد اهتزاز»، «زيد صوت تصفيق»، «زيد تصويرة بحر».", chips: CHIPS, onSay: (t, v) => ask(t, v), onFiles: bring, onOpen: () => { setTimeout(tellGrown, 1100); setTimeout(() => { S.ensureId().catch(() => {}); if (P.clips.length && !busy) hear().catch(() => {}); if (localStorage.getItem("seen_files") && P.clips.length && !busy) S.ensureId().then(k => k && !S.late("6.5") && watchAll()).catch(() => {}); const l = Ent.untold(); if (l.length && !busy) showMoves(l, "تعلّمت وحدي"); }, 250); } });
if (Mate.able() && Mate.name()) ag.title(Mate.name());
const desk = { say: async (t, h) => { if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش"); return h ? Voices.speak(t, h) : S.say(t); }, film: (w, o) => make(w, o), plan: w => idea(w), ask: t => ask(t), tool: (k, c) => tool(k, c), keepMedia: m => keepMedia(m), clip: k => shop.clip(k), writeFor: w => writer(w), rework: sc => { const m = P.maker; if (!m) return; m.sc = sc; m.w.host = sc.host; return make({ ...m.w, ratio: P.ratio }, { same: true, small: true, script: Direct.back(P, media), seed: m.seed, seen: m.used, say: "بدّلتها." }); }, clipOf: m => clipOf(m), shot: (t, w) => shot(t, w), mix: (...a) => mix(...a), logo: async F => F.n === "إشهار تطبيق" ? (await addMedia(await (await fetch("icons/icon-512.png")).blob(), "اللوغو")).id : null, P: () => P, media, ag, S, uid, edit, mark, seek, save, changed, addMedia, putMusic: k => putMusic(k), putSfx, get start() { return start; }, total, log: (...a) => { const x = log(...a); if (!a[2]) ag.keep(a[1], true); else ag.keep(a[1]); return x; }, wallClip: (k, d, own) => sceneClip(k, d, own), busy: v => { busy = v; if (v) stop(); }, isBusy: () => busy, openAi: () => ag.open(), closeAi: () => ag.close(), toast, paint: () => paint(), unmark: () => undoS.pop(), back: n => { while (n-- && undoS.length) P = JSON.parse(undoS.pop()); },
  // 9.5 what the montage by the words needs (js/speechdesk.js)
  snip: (a, b) => cutRange(a, b), split: t => splitAt(t), starts: () => starts(), silences: b => silences(b), steps: () => undoS.length, stepsBack: n => { stop(); backTo(n); }, T: () => T, show: (t, l) => glance(Math.max(0, t), l), grasp: t => grasp(t), why: e => e.name === "TimeoutError" ? "السرفار بطى برشا. عاود بعد دقيقة." : /[\u0600-\u06ff]/.test(e.message || "") ? e.message : "الإنترنت ولا السرفار ما جاوبش.",
  apply: async ops => { saying = "فوق"; const r = await apply(ops, true); changed(); return r; }, picture: async o => { const x0 = { ...o }; await putFound(x0); const x = find(x0.id)?.x; if (x) { x.at = clamp(o.t, 0, Math.max(0, total() - .5)); x.d = Math.min(o.d, total() - x.at); if (o.full) Object.assign(x, { full: true, x: .5, y: .5, s: 1 }); } return x; },
  fetchClip: async (what, q, said, d) => { const o = { what, q, said, t: 0, d: d || 3, as: "clip" }, was = P.clips; P.clips = [...was]; try { await putFound(o); const c = P.clips.find(x => x.id === o.id); if (c && d) c.out = c.in + (media.get(c.m)?.kind === "image" ? d : Math.min(d, c.out - c.in)); return c || null; } finally { P.clips = was; } },
  again: (a, b) => { splitAt(b); splitAt(a); const st = starts(), l = P.clips.filter((c, i) => st[i] + len(c) / 2 > a && st[i] + len(c) / 2 < b).map(c => ({ ...JSON.parse(JSON.stringify(c)), id: uid(), trans: "none" })), d = l.reduce((s, c) => s + len(c), 0); for (const k of ["texts", "over", "audio"]) for (const x of P[k]) if (!x.src && !x.music) x.at += d; P.clips.unshift(...l); },
  hush: (a, b, v) => { const x = P.audio.find(q => q.music && q.at < b && q.at + q.out - q.in > a); if (!x) return false; const s = Math.max(a, x.at), e = Math.min(b, x.at + x.out - x.in), i = P.audio.indexOf(x), cut = (t0, t1, vol) => t1 - t0 > .05 ? [{ ...x, id: uid(), at: t0, in: x.in + t0 - x.at, out: x.in + t1 - x.at, vol }] : [], l = [...cut(x.at, s, x.vol), ...cut(s, e, Math.min(1, x.vol * v)), ...cut(e, x.at + x.out - x.in, x.vol)]; l.slice(0, -1).forEach(q => delete q.fade); l.slice(1).forEach(q => delete q.fi); P.audio.splice(i, 1, ...l); return true; },
  write: lines => { const like = { pos: "low", style: "bold", anim: "words", ...JSON.parse(JSON.stringify(habit().cap || {})) }; for (const l of lines) { const x = { id: uid(), text: l.w.map(w => w[2]).join(" "), at: l.s, d: Math.max(.3, l.e - l.s), cap: true, w: l.w.map(([a, b]) => [a - l.s, b - l.s]), ...like }; tie(x, P, media); P.texts.push(x); } stick(P, media); },
  aside: async (name, f) => { const was = P; P = JSON.parse(JSON.stringify(P)); P.id = Proj.uid(); P.name = name; P.jobs = []; delete P.brief; try { await f(); const p = P; seek(0); await wait(60); const pic = small(); P = was; await Proj.write(p, { d: total(p), ...(pic && { pic }) }); return p.id; } finally { P = was; await Proj.write(P, { d: total() }); changed(); } }, openProject: async id => { await openProject(id); ag.close(); },
  piece: (a, b) => { splitAt(b); splitAt(a); return at((a + Math.max(a + .1, b)) / 2)?.c.id; }, pose: (c, m) => Keys.put(c, "clip", 0, m), plainPose: c => { delete c.fr; },
  punch: (a, b, s) => { const h = at(a), c = h?.c; if (!c || !Keys.can("clips", c)) return; const u = t => Pace.sec(c, clamp(t - h.s, 0, h.l - .001)), z = Keys.at(c, "clip", u(a)); c.kf ??= [{ t: u(Math.max(h.s, a - .12)), ...z }]; for (const [t, k] of [[a - .12, 1], [a + .16, s], [b, s], [b + .35, 1]]) if (t < h.s + h.l + .3) Keys.put(c, "clip", u(t), { ...z, s: z.s * k }); if (c.zoom !== "none") c.zoom = "none"; },
  cleanVoice: async () => { const l = talks().filter(x => !/clean/.test(x.tone || "")); if (!l.length) return false; ag.wait(true); try { await setTone(l, "clean"); changed(); return true; } finally { ag.wait(false); } },
  depth: () => JSON.stringify(P), undoTo: was => { const jobs = P.jobs; redoS.push(JSON.stringify(P)); while (undoS.length && undoS.at(-1) !== was) redoS.push(undoS.pop()); undoS.pop(); P = JSON.parse(was); P.jobs = jobs; sel = null; panel = null; T = 0; changed(); }, now: () => T, sel: () => sel, playing: () => playing, still: (c, t) => draw(c.getContext("2d"), c.width, c.height, t, little), search: async (q, seen) => { const { english } = await import("./sights.js"), e = english(q); if (e) try { const { look: search } = await import("./finder.js"), r = await search("photo", e, seen); if (r) return r; } catch {} return S.find("photo", e || q, seen); }, // 9.2 what the film maker borrows: a camera that goes through a photo whose depth is known, one that passes over the others, colours that sit together, a real video from the open libraries
  writer: w => writer(w), camera: async (m, d, { id, cams, last, k = 1, i = 0 }) => { if (!Alive.can()) return null; if (/^[\w-]+\.webp$/.test(id || "")) { m.lib = id; if (!m.al) await deepen(m, id); } if (!m.al || m.al.bad || m.al.rough) return null; await Alive.open(m.al); const l = (m.al.kind === "person" ? ["float", "push", "orbit"] : cams).filter((x, j, a) => x !== last || a.length < 2), v = { cam: l[i % l.length], a: +(Alive.best(m.al).a * k).toFixed(3) }; v.a = Alive.tune(m.al, v, d).a; return v; },
  over: (c, d, way) => { c.zoom = "none"; c.kf = [0, 1].map(q => ({ t: +(d * q).toFixed(3), x: .055 * way * (q ? 1 : -1), y: q ? -.012 : .012, s: 1.16, r: 0, a: 1 })); c.ke = "line"; }, grade: l => { for (const c of l) { const a = Grade.auto(bits(c)), z = Grade.tidy({ ...a, ...(a?.w && { w: a.w / 2 }), ...(a?.g && { g: a.g / 2 }), ...(c.adj?.v && { v: c.adj.v }), ...(c.adj?.n && { n: c.adj.n }) }); if (z) c.adj = z; else delete c.adj; } }, searchVideo: async (q, seen) => { const { look } = await import("./finder.js"); return look("video", q, seen); },
  credit: (m, about) => { if (about.license && !/^(cc0|pdm|public|pd)/i.test(about.license)) (P.credits ??= []).push({ m: m.id, t: `${about.title || m.name} — ${about.by || "?"} (${about.license.replace(/^BY/, "CC BY")})` }); }, update: now => Renew.offer(true, now),
  // 6.0 for the page of a copied video (js/remixdesk.js)
  fresh, copyVideo: (f, about) => { const m = [...media.values()].find(m => m.kind === "video" && m.blob.size === f.size); if (m && P.clips.length && P.clips.every(c => c.m === m.id) && !P.over.length) return Remix.open(desk, m, about); return Remix.begin(desk, f, about); }, stage: $("stage"), canvas: cv, stop, toggle: () => playing ? stop() : start(), record, recording: () => !!rec, quietly: t => { lanes(); tools(); seek(t); follow(); save(); }, toldChange: () => { redoS.length = 0; buttonsNow(); } };
showPics(id => media.get(id)?.img); Stage.lend({ media, decode: m => decode(m), again: () => { if (!playing) paint(); }, cut: async (m, w, h) => { await Who.load(); return Who.person(m.img, w, h, "talk" + m.id, 0, false, true); } });
const openAi = () => ag.open(), closeAi = () => ag.close(), log = (who, t, me) => me && within ? {} : ag.log(who, t, me); let within = 0;      // within: one step of a sentence that is already written above
const wait = ms => new Promise(r => setTimeout(r, ms));
async function point(el, text, ms = 520) { const c = $("cursor"), r = el.getBoundingClientRect(); c.classList.remove("hide"); c.lastElementChild.textContent = text; c.style.transform = `translate(${clamp(r.left + r.width / 2, 20, innerWidth - 150)}px,${clamp(r.top + r.height / 2, 60, innerHeight - 70)}px)`; await wait(ms); }
let asking = false, quit = null; const next = [];      // asked while it works: done right after
let known = [], later = "", quietAt = null;      // the skills' names; what to do once there is a video; the silences already measured
Lib.skills().then(l => { known = l; }).catch(() => {});
setTimeout(() => Lib.refresh().then(() => Lib.skills()).then(l => { known = l; }).catch(() => {}), 2500);      // what the library grew by since
const sig = () => JSON.stringify([P.clips.map(c => [c.m, c.in, c.out, c.speed, c.vol]), P.audio.map(a => [a.m, a.at, a.in, a.out, a.vol])]);
async function hear() { const k = sig(); if (quietAt?.k !== k) { const b = await mix(16000, 1, { bg: false, to: Math.min(total(), 90) }); let top = 0; for (const v of b.getChannelData(0)) top = Math.max(top, Math.abs(v)); quietAt = { k, sil: await silences(b), snd: top > 0.005 ? encodeWav(b.getChannelData(0), 16000) : null }; } return quietAt; }
// 👀 6.4 the videos that nobody has watched yet are watched once (js/sense.js), so that the agent knows what it talks about
const ownSound = async m => { const b = await decode(m).catch(() => null); if (!b) return null; const o = new OfflineAudioContext(1, Math.ceil(Math.min(b.duration, 90) * 16000), 16000), s = o.createBufferSource(); s.buffer = b; s.connect(o.destination); s.start(); const x = (await o.startRendering()).getChannelData(0); let top = 0; for (const v of x) top = Math.max(top, Math.abs(v)); return top > .005 ? encodeWav(x, 16000) : null; };
const watchAll = signal => watchOnce({ S, P, media, sound: ownSound, signal });
// a prompt it wrote (or the tried one) is read, changed and done with one tap; one for a whole new film doesn't go on top of what is there
function promptSheet(t) { sheet(ag, t, v => P.clips.length && /من غير فيديو|بلا فيديو|من غير تصاور|كامل/.test(v) ? ag.buttons([["في مونتاج جديد", async (b, r) => { r.remove(); await run("wipe"); ask(v); }], ["فوق اللي موجود", (b, r) => { r.remove(); ask(v); }, true]]) : ask(v)); }
// one order: understood here at once when it is plain (js/orders.js); one that can mean two things is asked with buttons; else the quick
// agents; and the full look and listen only when it is needed. ans: the answer of a button
const names = () => known.map(s => [s.n, { op: "skill", id: s.id }]), PICK = { pickMain: "fMain", pickOver: "fOver", pickPip: "fPip", pickHalf: "fPip", pickSound: "fAud", pickMusic: "fMus" };
// 📋 5.2 all the material at once (videos, photos, music), then a brief of any length
function howBrief() { const l = briefs(), last = P.brief && !P.brief.end ? P.brief : null; ag.log("", "1. اضغط ＋ وزيد فيديواتك والموسيقى متاعك. 2. اكتب ولا الصق البرومت متاعك كامل، قدّ ما هو طويل. 3. ابعث. نقراه الكل، نعمل قايمة، نخدم خطوة بخطوة، ومبعد نراجع."); const b = [...last ? [["كمّل اللي وقف", () => brief(last.text, last)]] : [], ...l.length ? [[`كيما «${l[0].title || "آخر مرّة"}»`, () => brief(l[0].text), true]] : []]; if (b.length) ag.buttons(b); }
async function bring(files) {
  if (Pilot.take(files)) return; if (busy) return toast("نكمّل اللي في يدّي ومبعد"); const snd = files.filter(f => /^audio/.test(f.type) || /\.(mp3|m4a|wav|ogg|aac|opus|flac)$/i.test(f.name)), pic = files.filter(f => !snd.includes(f)), waiting = !!later;      // the song first: a brief that waits begins with the pictures
  for (const f of snd) { const m = await addMedia(/^audio/.test(f.type) ? f : new Blob([f], { type: "audio/mpeg" }), f.name).catch(() => null); if (!m) { ag.log("", `«${f.name}» ما تحلّش.`); continue; } const a = { id: uid(), m: m.id, at: 0, in: 0, out: m.dur, vol: .55, music: true }; edit(() => { P.audio = P.audio.filter(x => !x.music); P.audio.push(a); if (P.clips.length) fitMusic(P, total, media, uid); });
    ag.log("", `ركّبت «${m.name}» كموسيقى.`); ag.buttons([["لا، هذا كلام موش موسيقى", (b, r) => { r.remove(); edit(() => { P.audio = P.audio.filter(x => x.m !== m.id); P.audio.push({ id: uid(), m: m.id, at: 0, in: 0, out: m.dur, vol: 1 }); }); ag.log("", "باهي، حطّيتو صوت كلام."); }, true]]); }
  let got = []; if (pic.length) { T = total(); got = await pickMain(pic) || []; } openAi(); if (!got.length || waiting) return; const v = got.filter(m => m.kind === "video"); ag.log("", v.length ? `زدت ${v.length === 1 ? "الفيديو" : v.length + " فيديوات"}. شنوّة نعملو ${v.length === 1 ? "بيه" : "بيهم"}؟` : `زدت ${got.length === 1 ? "ملف" : got.length + " ملفات"}. توّا اكتبلي البرومت.`);
  if (v.length) ag.buttons([...v.slice(0, 3).map(m => [v.length === 1 ? "قلّدو" : `قلّد «${(m.name || "فيديو").slice(0, 18)}»`, () => Desk.copyThis(desk, m)]), ["نمنتجو", (b, r) => { r.remove(); ag.log("", "باهي. اكتبلي شنوّة تحب نعمل فيه، ولا برومت كامل."); }, true]]);
}
async function brief(text, on = null) {
  if (busy) return toast("نكمّل اللي في يدّي ومبعد"); stop(); openAi(); row1?.remove(); row1 = null; if (!on) { log("", text, true); ag.keep(text); }
  if (!P.clips.length && !(await animationPage(text))) { if (!/(^|\s)(?:ال)?(?:فيديو|فيديوات|فيديوهات|تصاور|تصويرة|ملفات)\s+(?:اللي|إلي|هاذم|هاذي|هذا|متاعي|متاعنا)|تصاوري|فيديوهاتي|(?:ال)?(?:موسيقى|غناية|أغنية|اغنية|لقطات|مقاطع|مونتاج)\s+(?:متاعي|متاعنا|اللي عندي)|(?:نحّ?ي|قصّ?|فسّ?خ)\S*\s+(?:ال)?(?:بداية|سكوت|أول|صوت)|اللي (?:نعطي|بعث|زدت)/.test(text)) return idea(Maker.fromBrief(text)); later = text; ag.log("", "البرومت وصل. زيد الفيديوات والموسيقى بـ ＋ ونبدا وحدي."); ag.buttons([["زيد الفيديوات والموسيقى", () => $("aiFiles").click()], ["اعملو بلاش فيديواتي", (b, r) => { r.remove(); later = ""; idea(Maker.fromBrief(text)); }, true]]); return; }
  busy = asking = true; const depth = undoS.length, jobs = P.jobs.map(j => j.id); let lock = null, r = null; try { lock = await navigator.wakeLock?.request("screen"); } catch {}
  try {
    if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش"); mark();
    r = await runBrief({ ag, log, wait, S, P: () => P, total, shot, hear, hearAll: async () => { const { sil } = await hear(), b = await mix(16000, 1, { to: Math.min(total(), 90) }); return { sil, snd: encodeWav(b.getChannelData(0), 16000) }; }, describe: sil => slim(describe(sil)), apply: async o => { await apply(o); openAi(); }, save, fit: () => { fitMusic(P, total, media, uid); lanes(); }, ratio: k => { P.ratio = k; changed(); } }, text, on);
    openAi(); log("", r.say); ag.keep(r.say, true); lastDid = { text, did: r.say, depth, jobs, designs: [], brief: true }; after(true); ag.buttons([["شوف الفيديو", () => { closeAi(); seek(0); start(); }]]);
  } catch (e) { ag.wait(false); openAi(); const old = /^(404|422)$/.test(e.status);
    if (P.brief && !P.brief.end && P.brief.text === text) { log("", `وقفت في النصّ: ${e.message || e}. اللي عملتو محفوظ.`); ag.buttons([["كمّل", () => brief(text, P.brief)], ["رجّع الكل كيف ما كان", () => { backTo(depth); delete P.brief; changed(); }, true]]); }
    else { log("", `${old ? "باش نفهم برومت طويل، السرفار يلزمو آخر نسخة" : Trouble.read(e, "ما نجّمتش نقرا البرومت").text.replace(/\.$/, "")}.`); const l = text.split(/\n|[.؛!]/).map(x => x.replace(/^[\s\d\-*•.)]+/, "").trim()).filter(x => x.length > 3), ok = l.map(x => understand(x, describe(), names())).filter(x => x?.ops?.length && !x.picks); if (ok.length) ag.buttons([[`اعمل ${ok.length} حاجات فهمتهم وحدي`, async (b, q) => { q.remove(); if (busy) return; busy = true; try { for (const x of l) { const y = understand(x, describe(), names()); if (y?.ops?.length && !y.picks) await apply(y.ops); } log("", "عملت اللي فهمتو برك."); } catch (e) { log("", "ما كمّلش: " + (e.message || e)); } finally { busy = false; openAi(); changed(); } }]]); } }
  finally { busy = asking = false; lock?.release?.().catch(() => {}); ag.wait(false); ag.mini(false); $("cursor").classList.add("hide"); changed(); } if (next.length) ask(...next.shift());
}
// 🧯 8.0 the phone closed the page while a video was being made: it is made lighter from now on, and offered again
function afterFall() { const o = Trouble.died(); if (!o || !P.clips.length || o.id !== P.id) return; ag.dot(true); ag.open(); ag.log("", "المرّة اللي فاتت التلفون وقف في وسط التخريج. مونتاجك محفوظ الكل، وتوّا نخرّجوه أخفّ باش ما يوقفش."); ag.buttons([["خرّجو", (b, r) => { r.remove(); closeAi(); exportAll(null, true); }], ["مبعد", (b, r) => r.remove(), true]]); }
// 🎬 6.11 one sentence -> a whole video (js/maker.js). What was open stays in «مشاريعي»; the script comes from the AI when it answers, else from the phone; it always ends with a video
const writer = async (w, had) => { if (!navigator.onLine || !(await S.ensureId())) return null; const keys = await Maker.kindsOf(); return S.plan(`${w.text}\n\nPICTURES: ${keys.join(", ")}`.slice(0, 5900), { dur: 0, clips: [], brief: { film: { secs: w.secs, ratio: w.ratio, kind: w.kind, lines: w.lines.slice(0, 14), about: w.topic, taste: Mem.told()?.slice(0, 8), ...(had && { had }) } } }, [], [], null, { who: "film" }); };
// 🧭 9.2 an idea is talked over first (js/pilot.js), then everything is made alone; «ما عادش تشاورني»: at once
// 🎭 9.4 a person who talks, asked for in words: with a subject it is planned like every film, with its words it is made at once, with neither its card is opened
function someone(a) {
  if (busy) return toast("نكمّل اللي في يدّي ومبعد"); const m = a.photo ? shop.clip("image") : null, pic = m && media.get(m.m), who = a.who || Actors.fits(a.topic || a.say) || "leila"; if (a.photo || !a.say && !a.topic) return void Actors.open(desk, { ...a, who: a.photo ? null : a.who, ...(pic && { m: pic }), over: P.clips.length > 0 && !a.film && !a.photo });
  if (a.say) return void Actors.start(desk, { ...a, who, text: a.say, topic: "", over: P.clips.length > 0 && !a.film }); const w = Maker.wants("فيديو على " + a.topic) || { text: a.topic, topic: a.topic, secs: 0, ratio: "9:16", kind: "topic", lines: [] }; return idea({ ...w, secs: a.secs || w.secs, ratio: a.ratio || w.ratio, voice: true, host: { who, style: a.style, shape: a.shape, back: "topic", caps: 1, ...(a.topic.length < 26 && { head: a.topic }) } });
}
function idea(w) { if (busy) return toast("نكمّل اللي في يدّي ومبعد"); if (!Pilot.asks()) return make(w); stop(); openAi(); row1?.remove(); row1 = null; about = null; return void Pilot.consult(desk, w, { ai: w => writer(w), go: (w, o) => make(w, { ...o, asked: true }) }); }
let about = null;                                  // «اعمللي فيديو» without a subject: the next words are the subject
async function make(w, o = {}) {
  if (busy) return toast("نكمّل اللي في يدّي ومبعد"); stop(); openAi(); row1?.remove(); row1 = null; about = null; let kept = false; if ((!o.same) && (P.clips.length || P.over.length || P.audio.length)) { await fresh(); kept = true; }
  if (kept) ag.log("", "المشروع القديم محفوظ في «مشاريعي». نبداو واحد جديد."); busy = asking = true; mark(); const depth = undoS.length - 1; let r = null, lock = null; try { lock = await navigator.wakeLock?.request("screen"); } catch {}
  try { r = await Maker.produce(desk, w, { ...o, same: !!o.same && !o.clean, write: o.script ? null : o.write || (w => writer(w, o.had)) }); if (!o.small) { r.fixed = await polish(); undoS.length = Math.min(depth + 1, undoS.length); } }
  catch (e) { ag.wait(false); console.warn(e); backTo(depth); if (e.mute) { log("", "الصوت يجي من السرفار، وما جاوبش توّا. شنوّة نعملو؟"); ag.buttons([["عاود", (b, r) => { r.remove(); make(w, { ...o, script: e.sc }); }], ["نسجّل بصوتي", (b, r) => { r.remove(); Actors.open(desk, { who: e.sc.host?.who, say: [e.sc.title, ...e.sc.scenes.map(x => x.text)].join(". ").replace(/\*/g, "") }); }, true], ["بلا شخص", (b, r) => { r.remove(); make({ ...w, host: null, voice: false }, { ...o, script: { ...e.sc, host: null, voice: false } }); }, true]]); } else log("", Trouble.read(e, "ما كمّلش").text); } finally { busy = asking = false; lock?.release?.().catch(() => {}); ag.wait(false); changed(); }
  if (!r) return; if (o.quiet) return r; lastDid = { text: w.text, did: o.say || "عملت الفيديو", film: !o.small, depth, jobs: P.jobs.map(j => j.id), designs: [] }; const mute = P.maker?.sc.novoice, say = o.voice && mute ? "الصوت اللي يقرا يجي من السرفار، وما جاوبش توّا. الفيديو كيما كان، عاود قلّي «اقرا الكلام بصوت» بعد شويّة." : o.say || `هاو الفيديو${w.topic ? ` «${w.topic}»` : ""}: ${Math.round(r.secs)} ثانية، ${r.n} مشاهد.${mute ? " الصوت اللي يقرا ما جاوبش توّا، قلّي «اقرا الكلام بصوت» بعد شويّة." : ""}`; if (mute) delete P.maker.sc.novoice; log("", say); ag.keep(`${say} الكلام: ${r.sc.scenes.map(x => x.text.replace(/\*/g, "")).join(" · ")}`.slice(0, 290), true); if (!o.small) by4(ag); made(); if (next.length) return ask(...next.shift()); if (r.fixed?.length && !o.small) { const s = `وراجعتو وصلّحت وحدي: ${r.fixed.slice(0, 4).join("، ")}.`; ag.log("", s); ag.keep(s, true); } if (o.small) { const f = P.over.find(x => x.id === (P.maker.film[o.at] || P.maker.film[0]).over); sel = null; seek(f ? f.at + Math.min(1.4, f.d * .6) : 0); return r; } watchIt(); secondLook(); return r;
}
// 🩺 9.2 the last look, the same for every video that is made here: the person's brand when there is one, then the doctor sees and repairs, and looks again. What it did, in a few words
async function polish({ brand = true, deep = true } = {}) {
  const did = []; ag.wait(true); ag.step("نثبّتو في كل شي ونصلّحو"); try { if (brand && Pro.branded() && ![...P.over, ...P.texts].some(x => x.brand)) { const n = undoS.length; if (await Pro.dressIn(desk)) did.push("حطّيت ماركتك"); undoS.length = Math.min(n, undoS.length); } for (const a of P.audio) if (a.music && a.fade == null && a.out - a.in > 6 && a.at + a.out - a.in > total() - .3) a.fade = 1.2; const r = await heal(new Set(), deep, true); did.push(...r.did.map(x => x.s)); changed(); } catch (e) { console.warn(e); } finally { ag.wait(false); } return did;
}
// 👀 then the AI watches it from the beginning to the end while the person watches too; what it finds is repaired when the playing stops, and one tap gives it back
let eye2 = null;
async function secondLook() {
  eye2?.abort(); if (!navigator.onLine || S.late("8.1") || [...P.clips, ...P.over, ...P.audio].some(c => media.get(c.m)?.mine) && !localStorage.getItem("seen_files")) return;   /* their own files go nowhere by themselves */ const me = eye2 = new AbortController(), id = P.id, was = face1(); await wait(1500);
  let q = null; try { q = await reviewer(me.signal); } catch { return; } while (!me.signal.aborted && (playing || busy || asking || document.hidden)) await wait(500); if (me.signal.aborted || P.id !== id || face1() !== was || !q) return; if (!q.ops.length) { if (!q.found.length) ag.log("", "المراجع تفرّج في الفيديو الكل: ما لقى حتى غلطة."); return; }
  busy = true; const before = JSON.stringify(P), depth = undoS.length; let ok = false; try { await apply(q.ops, true); await heal(new Set(), false, true); ok = JSON.stringify(P) !== before; } catch (e) { console.warn(e); P = JSON.parse(before); } finally { busy = false; undoS.length = Math.min(depth, undoS.length); if (ok) { undoS.push(before); redoS.length = 0; } changed(); }
  if (!ok) return; const say = `المراجع تفرّج في الفيديو الكل وصلّح وحدو: ${q.found.slice(0, 3).map(x => x.replace(/^[\d:.]+ · /, "")).join("، ") || "شويّة تفاصيل"}.`; openAi(); log("", say); ag.keep(say, true); row1?.remove(); made(); ag.buttons([["رجّع كيما كان", (b, r) => { r.remove(); if (!busy && undoS.length) { step(undoS, redoS); log("", "رجّعت كيما كان."); } }, true]]);
}
function made() { row1?.remove(); row1 = ag.buttons([["▶ تفرّج", () => watchIt(true)], ["خرّج الفيديو", () => { closeAi(); exportAll(); }], ...(Alive.can() && P.clips.some(c => !c.live && !c.wall && media.get(c.m)?.kind === "image") ? [["حرّك التصاور باحتراف", () => ask("حرّك التصاور باحتراف"), true]] : []), ["ستيل آخر", () => remake("style"), true], ["تصاور أخرين", () => remake("pics"), true], ["موسيقى أخرى", () => remake("song"), true], ["بدّل الكلام", () => remake("words"), true]]); }
// it is shown at once; the window comes back when it is over
function watchIt() { closeAi(); T = 0; seek(0); start(); const t = setInterval(() => { if (playing) return; clearInterval(t); if (T >= total() - .3 && !busy && P.maker && !document.querySelector(".fin,#fin:not(.hide)") && !rec) { openAi(); } }, 400); }
async function remake(what) {
  const m = P.maker; if (!m || busy) return; if (what === "words") { openAi(); ag.log("", "هاو الكلام الكل. بدّل فيه اللي تحب، والفيديو يتبدّل معاه."); ag.put(Maker.lines(desk, P)); row1?.remove(); row1 = ag.buttons([["▶ تفرّج", () => watchIt(true)], ["اكتبلي كلام آخر", () => remake("again"), true]]); return; }
  if (what === "again" || what === "all") return make({ ...m.w, ratio: P.ratio }, { same: true, clean: true, seed: m.seed + 1, seen: what === "all" ? m.used : [], had: Direct.back(P, media).scenes.map(x => x.text.replace(/\*/g, "")) });
  if (what === "song") { busy = true; ag.wait(true); try { const l = Object.keys(MUSIC), a = P.audio.find(x => x.music), k = l[(l.indexOf(a?.kind) + 1) % l.length]; await putMusic(k, true); const b = P.audio.find(x => x.music); if (b) { b.vol = .7; b.fade = 1.2; } log("", `بدّلت الموسيقى: ${MUSIC[k][0]}.`); } finally { busy = false; ag.wait(false); changed(); } made(); return watchIt(); }
  const sc = Direct.back(P, media); for (const x of [sc, ...sc.scenes, sc.end || {}]) { delete x.keep; if (what === "pics") delete x.m; } return make({ ...m.w, ratio: P.ratio }, { same: true, script: sc, seed: m.seed + (what === "style" ? 1 : 0), seen: what === "pics" ? m.used : [] });
}
// 🎬 6.11 the film is spoken to scene by scene (js/direct.js): «نحّي المشهد 2», «زيد نومرو التلفون ...», «خلّيه 10 ثواني»
function direct(text) { if (!P.maker || !P.clips.length || !P.maker.film?.some(f => P.clips.some(c => c.id === f.clip))) return null; try { return Direct.several(text, { sc: Direct.back(P, media), w: { ...P.maker.w, ratio: P.ratio }, secs: total(), just: lastDid?.did === "عملت الفيديو" || !!lastDid?.film, just2: P.asks?.length > 0 && !P.texts.length, own: P.focus?.[0]?.what === "text" && P.texts.some(t => P.focus[0].ids.includes(t.id)) }); } catch (e) { console.warn(e); return null; } }
async function redo(r) {
  if (r.how?.pics) r.sc.scenes.concat(r.sc, r.sc.end || []).forEach(x => delete x.m); if (r.stop) { log("", r.say); return ag.keep(r.say, true); } if (r.lines) return remake("words"); const h = r.how || {}; if (h.topic) return make(r.w, { same: true, clean: true }); if (h.all) return remake("all"); if (h.words) return remake("again"); if (h.style) return remake("style");
  for (const x of r.rest) next.push([x, null, true]); const m = P.maker; return make({ ...r.w, secs: r.w.secs || 0 }, { same: true, small: true, script: r.sc, seed: m.seed, seen: m.used, say: r.say, at: h.i || 0, voice: h.voice });
}
const AGAIN = [[/^(?:نحب )?(?:بدل|غير)?\s*(?:ال)?ستيل(?: اخر| اخرى)?$|^(?:نحب )?ستيل اخر$/, "style"], [/^(?:نحب )?(?:بدل|غير|جيب|هات)?\s*(?:ال)?(?:تصاور|صور)(?: اخرين| اخرى| اخرا)?$/, "pics"], [/^(?:نحب )?(?:بدل|غير)?\s*(?:ال)?(?:موسيقي|غنايه)(?: اخري| اخرى)?$/, "song"], [/^(?:نحب )?(?:بدل|غير|وريني|نبدل)?\s*(?:ال)?(?:كلام|كلام الفيديو|سيناريو|السيناريو)$/, "words"]];
// 🧭 6.11 every screen of the app from here too (js/places.js)
async function goTo(w) {
  if (w === "moulds") { closeAi(); return Mould.open(desk); } if (w === "films") return Desk.shelfOf(desk); if (w === "copy") return Remix.pick(desk); if (w === "library") { closeAi(); return shelf("sound"); } if (w === "mine") return fromApp();
  if (w === "projects") { const all1 = await Proj.list().catch(() => []); if (Cloud.able() && !Cloud.st.known) await Promise.race([Cloud.open().catch(() => {}), wait(5000)]); const l = all1.filter(x => x.id !== P.id).slice(0, 12).concat(Cloud.away(all1).slice(0, 8).map(x => ({ ...x, name: `${x.n || "مشروع"} (في Telegram)`, far: true }))); if (!l.length) return log("", "ما عندك حتى مشروع آخر محفوظ."); log("", SAY[w]); row1 = ag.buttons(l.map(x => [x.name || x.n || "مشروع", async () => { if (busy) return; row1?.remove(); if (x.far) { ag.wait(true); try { await Cloud.bring(x.id, t => log("", t)); } catch (e) { return log("", e.message); } finally { ag.wait(false); } } await openProject(x.id); if (P.maker) made(); else closeAi(); }, true])); return; }
  await store(); location.href = "index.html" + (w === "home" ? "" : "?open=" + w);
}
// 💡 6.11 the ideas (js/ideas.js): asked for, kept, and done when they say so, one after the other, each one checked
async function giveIdeas(text, q, ai = false) {
  stop(); openAi(); row1?.remove(); row1 = null; if (text) { log("", text, true); ag.keep(text); } const mine = !!P.clips.length && q.edit; let l = mine && !ai ? Ideas.forVideo(describe(), q.n) : [], say = "";
  if (!l.length && Mate.able() && navigator.onLine) { busy = asking = true; try { if (!(await S.ensureId())) throw 0; const { say: _, ...v } = slim(describe()), r = await Mate.run(ag, S, text || "أفكار أخرين", { place: mine ? "the video editor: they want ideas for the video that is open" : "the video editor: they want ideas for new videos", owner: true, memory: Mem.told(), had: Ideas.all().map(x => x.t), video: mine ? v : "none" }, null); l = Ideas.from(r, text || "أفكار"); say = l.length && r.say.split("\n")[0].length < 160 && !/^[•\d-]/.test(r.say) ? r.say.split("\n")[0] : ""; if (l.length) Mate.under(ag, { ...r, choices: null }, t => ask(t)); } catch {} finally { busy = asking = false; ag.wait(false); } }
  if (!l.length) l = mine ? Ideas.forVideo(describe(), 8).slice(-q.n) : Ideas.local(q, Mem.told()); l = Ideas.keep(l); log("", say || (mine ? "هاو شنوّة ناقص الفيديو هذا:" : `هاو ${l.length === 1 ? "فكرة" : l.length + " أفكار"}. اضغط على اللي تعجبك، ولا قول «طبّقهم».`)); ag.keep(Ideas.line(l), true); row1 = Ideas.show(ag, l, i => doIdeas(i), () => giveIdeas("", q, true)).row; if (next.length) ask(...next.shift());
}
async function doIdeas(ix) {
  if (busy) return toast("نكمّل اللي في يدّي ومبعد"); openAi(); row1?.remove(); row1 = null; const l = Ideas.all(); if (!l.length) { log("", "ما عنديش أفكار محفوظين توّا. هاو شويّة، قول «طبّقهم» كان عجبوك."); return giveIdeas("", { n: 4, about: "" }); }
  if (!ix.length) { log("", "أنا وحدة؟"); row1 = Ideas.show(ag, l, i => doIdeas(i)).row; return ag.keep(Ideas.line(l), true); } const films = ix.filter(i => Ideas.isFilm(l[i])), edits = ix.filter(i => !films.includes(i));
  if (!films.length && !P.clips.length) { log("", "الأفكار هاذم متاع فيديو محلول، وتوّا المونتاج فارغ. زيد الفيديو متاعك ونطبّقهم عليه وحدي."); later = "طبّق الأفكار " + ix.map(i => i + 1).join(" و "); ag.buttons([["اختار الفيديو", () => $("fMain").click()]]); return; }
  if (films.length === 1 && !edits.length) { const i = films[0]; log("", `نخدمو «${l[i].t}».`); const r = await make(Maker.wants(l[i].ask)); Ideas.did(i, !!r); return; }
  const box = document.createElement("div"), rows = {}; box.className = "brief run"; box.append(Object.assign(document.createElement("b"), { textContent: "نطبّقهم واحدة واحدة" })); for (const i of [...films, ...edits]) { const q = document.createElement("p"); q.append(document.createElement("i"), l[i].t); box.append(q); rows[i] = q; } ag.put(box); const out = [], shots = [];
  for (const i of films) { rows[i].className = "now"; const r = await make(Maker.wants(l[i].ask), { quiet: true }).catch(() => null); if (r) { P.name = l[i].t.slice(0, 40); await store(); shots.push([l[i].t, P.id]); } Ideas.did(i, !!r); rows[i].className = r ? "ok" : "no"; out.push(!!r); ag.put(box); }
  for (const i of edits) { rows[i].className = "now"; const was = sum(), d = P.jobs.length; await ask(l[i].ask, null, true).catch(() => {}); row1?.remove(); row1 = null; const ok = sum() !== was || P.jobs.length > d; Ideas.did(i, ok); rows[i].className = ok ? "ok" : "no"; out.push(ok); ag.put(box); }
  const good = out.filter(Boolean).length, bad = out.length - good; if (edits.length && good) mendNow(); const say = `${bad ? `طبّقت ${good} من ${out.length}. ${[...films, ...edits].filter((i, n) => !out[n]).map(i => `«${l[i].t}»`).join("، ")} ما نجّمتهاش.` : good === 1 ? "طبّقتها." : `طبّقتهم الكل (${good}).`}${shots.length > 1 ? " كل فيديو محفوظ وحدو في «مشاريعي»." : ""}`; log("", say); ag.keep(say, true);
  if (shots.length > 1) row1 = ag.buttons([...shots.map(([t, id]) => [`▶ ${t}`, async () => { if (busy) return; if (P.id !== id) await openProject(id); made(); watchIt(); }]), ["خرّج هذا", () => { closeAi(); exportAll(); }, true]]); else if (shots.length) made(); else row1 = ag.buttons([["شوف الفيديو", () => { closeAi(); seek(0); start(); }]]); if (next.length) ask(...next.shift());
}
const sum = () => JSON.stringify([P.clips, P.over, P.texts, P.audio, P.ratio]);
// after several orders in a row: what the phone sees wrong by itself is put right (a gap in the music, a writing past the end)
function mendNow() { try { const l = P.audio.some(a => a.music); if (l) edit(() => fitMusic(P, total, media, uid)); const T1 = total(); if (P.over.some(o => o.at >= T1 - .2) || P.texts.some(t => t.at >= T1 - .2)) edit(() => { P.over = P.over.filter(o => o.at < T1 - .2); P.texts = P.texts.filter(t => t.at < T1 - .2); }); changed(); } catch {} }
// an animation asked for with nothing on the timeline: it gets a page that moves
async function animationPage(text) { if (!/موشن|مو?شين|[اأإ]?نيم[ايأ]|رسوم متحر|انفوغراف|إنفوغراف|motion|anima|infograph/i.test(text)) return false; const n = +(text.replace(/[٠-٩]/g, c => "٠١٢٣٤٥٦٧٨٩".indexOf(c)).match(/(\d{1,2})\s*(?:ث|ثانية|ثواني|sec|s\b)/)?.[1] || 8), k = pageFor(text); const c = await sceneClip(k, clamp(n, 3, 60)); edit(() => { P.clips.push(c); }); seek(0); return true; }
// 🔗 5.5 what was touched last, so «كبّرها», «نحّيها», «أكثر» are understood; and the answer that buttons wait for, written instead of tapped
let waits = null, blank1 = null, saying = null, lastOne = null;
const whatOf = f => f.k === "texts" ? f.x.cap ? "cap" : "text" : f.k === "over" ? f.x.fx ? "fx" : f.x.mg ? "motion" : f.x.e ? "sticker" : "photo" : f.k === "audio" ? f.x.music ? "music" : f.x.fx ? "sfx" : "sound" : "clip";
const nameOf = f => { const w = whatOf(f), x = f.x, n = String(media.get(x.m)?.name || "").slice(0, 24); return w === "cap" ? "الكلام المكتوب" : w === "text" ? `«${x.text.slice(0, 28)}»` : w === "fx" ? `«${FX[x.fx]?.n || x.fx}»` : w === "motion" && x.mg === "actor" ? Stage.CAST[x.who]?.n || "الشخص" : w === "motion" ? `«${(x.text || x.name || MG[x.mg]?.n || "الأنيميشن").replace(/\*/g, "").slice(0, 28)}»` : w === "sticker" ? x.e : w === "photo" ? x.half ? "الفيديو الثاني" : isPip(x) ? "الفيديو اللي فوق" : n ? `تصويرة «${n}»` : "التصويرة" : w === "music" ? "الموسيقى" : w === "clip" ? `المقطع ${f.i + 1}` : n ? `صوت «${n}»` : "الصوت"; };
function focus() {
  const l = (P.focus || []).map(f => ({ ...f, ids: f.ids.filter(find) })).filter(f => f.ids.length ? f.add || f.what !== "clip" || f.g === undoS.length : f.g === undoS.length && !f.add).map(f => f.ids.length ? { ...f, n: f.ids.length > 1 && f.what !== "cap" ? f.n : nameOf(find(f.ids[0])) } : f), s = sel && find(sel);
  return s ? [{ what: whatOf(s), ids: [sel], n: nameOf(s), add: true, g: -1 }, ...l.filter(f => !f.ids.includes(sel))] : l;
}
const MADE = { captions: "cap", draw: "photo", find: "photo", read: "sound", scene: "clip", copy: "clip" };
function touched(was, ops, act) {               // what came in is what the next «ها» is about; else what was changed
  const b = JSON.parse(was), g = undoS.length, add = {}; for (const k of ["texts", "over", "audio", "clips"]) for (const [i, x] of P[k].entries()) if (!b[k].some(y => y.id === x.id) && (k !== "clips" || ops.some(o => /^(draw|find|scene|copy|freeze)$/.test(o.op)))) (add[whatOf({ k, i, x })] ??= []).push(x.id);
  const at = w => { const i = ops.findLastIndex(o => (MADE[o.op] || o.op) === w || o.op === "find" && /sfx|sound|clip/.test(w) || o.op === "draw" && w === "clip"); return i; }; let l = Object.entries(add).sort((x, y) => at(y[0]) - at(x[0])).map(([what, ids]) => ({ what, ids: what === "cap" ? ids.slice(0, 1) : ids, n: ids.length > 1 && what !== "cap" ? { text: "الكتابات", photo: "التصاور", clip: "المقاطع", sticker: "الملصقات", fx: "المؤثرات" }[what] || nameOf(find(ids[0])) : nameOf(find(ids[0])), add: true, g }));
  if (!l.length) { const old = P.focus || [], m = {}; for (const o of ops) { const id = o.id || (o.clip !== "all" && o.clip), f = id && find(id); if (f) { const w = whatOf(f); (m[w] ??= { what: w, ids: [], n: nameOf(f), add: !/clip|music/.test(w) || old.some(q => q.add && q.ids.includes(id)), g }).ids.push(id); } else if (!/^(cut|drop|remove|learn|skill)$/.test(o.op)) m[o.op] ??= { what: o.op, ids: [], n: WHO[o.op] || "", add: false, g }; } l = Object.values(m).reverse(); }
  if (l.length) P.focus = [...l, ...(P.focus || []).filter(f => !l.some(q => q.ids.some(i => f.ids.includes(i))) && f.ids.length)].slice(0, 8); P.lastAct = act || null;
}
// words -> what to do: about the last thing, several at once, or a plain order; null: the AI
// 👂 6.6 the strict rules stand between two ears (js/hear.js): one for what they take the wrong way, one for the everyday sentences they don't know
let lastAsk = "", lastOps = [];                  // the order before this one, and what it did: «زادة في اللخر», «ما عملت شي»
// in a film that was made (js/maker.js) a new writing goes where that scene has none, for as long as the scene lasts
function inFilm(r, text) { if (!P.maker?.film || !r?.ops || /تحت|لوط|اللوطا/.test(Lib.plain(text))) return r; for (const o of r.ops) if (o.op === "text" && o.pos === "low") { o.pos = "top"; const f = P.over.find(x => x.mg === "slate" && o.t >= x.at - .15 && o.t < x.at + x.d); if (f) { o.t = f.at; o.d = Math.max(1, f.d - .1); } } return r; }
function grasp(text) { if (P.clips.length) return inFilm(grasp1(text), text); try { return grasp1(text); } catch { return { ops: [] }; } }      // nothing to work on yet: it is kept for when there is
const around = (st = describe) => ({ st, focus, names: names(), lastAct: P.lastAct, one: lastOne && find(lastOne.id) ? lastOne.id : null, undo: !!undoS.length, asked: lastAsk, ops: lastOps }), grasp1 = (text, left) => understood(text, around(), left);
// 6.13 the AI did it and it was left so: the next time the phone knows that sentence by itself (js/known.js)
let justDid = null; function keepIt(now) { const f = justDid; if (!f) return; if (now !== true && Date.now() - f.at < 25000) return void setTimeout(keepIt, 26000); justDid = null; if (undoS.length > f.depth) try { Known.learn(f.text, f.ops, f.st, c => understood(c, { ...around(() => f.st), known: false })); } catch {} }
const TIDY = /^(?:(?:نحبك|نحب|بالله) )?(?:ت)?(?:نظم|رتب|نسق|سقم|وحد|range|organise|arrange)(?:لي)? (?:(?:ال)?(?:مونتاج|فيديو|مشروع|كتابه|كتابات|كلام|حاجات|الوان|شكل|كل شي|الكل|كلشي)(?: و ?(?:ال)?(?:مونتاج|كتابه|كتابات|حاجات|الوان|شكل))*)(?: (?:هذا|الكل|مليح))?$|^(?:خلي|رد) (?:كل شي|الكل|(?:ال)?فيديو|(?:ال)?مونتاج|(?:ال)?كتابات) (?:متناسقه?|منظمه?|مرتبه?|منسقه?)$|^(?:ال)?(?:كتابه|كتابات|حاجات|كل شي) (?:فوق|راكبه? علي) (?:بعضها|بعضهم|بعض)$|^(?:ما عندوش|معندوش|ما ثماش|ما فيهش|بلا) (?:ال)?(?:تنسيق|تنظيم)$|^(?:ال)?(?:فيديو|مونتاج|كل شي) (?:موش|مش) (?:منظم|متناسق|مرتب|منسق)$/;
function putInOrder() {
  if (!P.clips.length) return log("", "ما ثمّا شي ننظّموه، زيد فيديو قبل."); const was = JSON.stringify(P), depth = undoS.length; mark(); const n = tidy(), did = inOrder(P, total()); if (n) did.push(`نحّيت ${n} مقاطع صغار برشا`); const songs = P.audio.filter(a => a.music); if (songs.length && Math.max(...songs.map(a => a.at + a.out - a.in)) < total() - 1) { fitMusic(P, total, media, uid); did.push("كمّلت الموسيقى حتى للّخر"); }
  if (!did.length) { undoS.pop(); return log("", "ثبّتت في كل شي: ما ثمّا حتى حاجة فوق حاجة، والشكل واحد. منظّم."); } changed(); const say = `نظّمت المونتاج: ${did.join("، ")}.`; log("", say); ag.keep(say, true); lastDid = { text: "نظّم المونتاج", did: say, depth, jobs: P.jobs.map(j => j.id), designs: [] }; touched(was, [], null); after(true);
}
function recall() { const l = (P.asks || []).slice(-6); if (!l.length) return log("", "مازلنا ما عملنا شي في المونتاج هذا. قلّي بشنوّة نبداو."); const box = document.createElement("div"), h = document.createElement("b"); box.className = "brief"; h.textContent = "آخر اللي طلبتو"; box.append(h); for (const a of l) { const p = document.createElement("p"), i = document.createElement("i"), s = document.createElement("span"), d = document.createElement("small"); p.className = "ok"; s.textContent = String(a.t).slice(0, 90); d.textContent = (a.did || "").slice(0, 120); s.append(d); p.append(i, s); box.append(p); } ag.put(box); }
// each thing of an order that had several, with what became of it
function listed(parts) { const box = document.createElement("div"), h = document.createElement("b"); box.className = "brief"; h.textContent = `طلبت ${parts.length} حاجات`; box.append(h); for (const q of parts) { const p = document.createElement("p"), i = document.createElement("i"), s = document.createElement("span"); p.className = q.ok ? "ok" : "no"; s.textContent = q.ask; if (!q.ok && q.why) { const d = document.createElement("small"); d.textContent = q.why; s.append(d); } p.append(i, s); box.append(p); } ag.put(box); }
let lastDid = null, lesson = null, row1 = null;          // the lastDid order done, for «غالط»; the one being corrected; the buttons under it
// 6.9 several found things at once: pictures and videos are pieces of the video (or lie over it), sounds go where the white line is; one step back takes all of it out
async function putMany(l, w = {}) {
  stop(); const got = []; toast("نزيدوهم في المونتاج..."); for (const x of l) try { got.push([x, await addMedia(x.blob, x.about?.title || x.said || "")]); } catch {} if (!got.length) { ag.log("", "الملفات ما تحلّوش في التلفون هذا."); return 0; } const over = w.over && P.clips.length; let n = 0;
  edit(() => { let when = T >= total() - .1 ? (over ? 0 : total()) : T, i = P.clips.length ? (T >= total() - .05 ? P.clips.length : P.clips.indexOf(at(T).c) + 1) : 0; for (const [x, m] of got) { const a = x.about || {}; if (a.license && !/^(cc0|pdm|public|pd)/i.test(a.license)) (P.credits ??= []).push({ m: m.id, t: `${a.title || x.said} — ${a.by || "?"} (${a.license.replace(/^BY/, "CC BY")})` });
    if (m.kind === "audio") { P.audio.push({ id: uid(), m: m.id, at: Math.min(when, Math.max(0, total() - .3)), in: 0, out: m.dur, vol: .8, fx: true }); when += Math.min(m.dur, 4); } else if (over && m.kind === "image") { P.over.push({ id: uid(), m: m.id, at: Math.min(when, Math.max(0, total() - .5)), d: 3, x: .5, y: .35, s: .6 }); when += 3; } else { const c = clipOf(m); c.out = Math.min(m.kind === "image" ? 3 : m.dur, got.length > 1 ? 5 : 12); if (m.kind === "video") c.vol = 0; P.clips.splice(i++, 0, c); } n++; } });
  openAi(); const t = `زدت ${n === 1 ? "حاجة وحدة" : n === 2 ? "زوز حوايج" : n + " حوايج"} في المونتاج.`; log("", t); ag.keep(t, true); S.ensureId().then(ok => ok && Bring.keep(S, l)).catch(() => {}); if (w.then) return ask(w.then); if (P.clips.length > 1) ag.buttons([["منتجهم مع موسيقى", (b, r) => { r.remove(); ask("اعمللي فيديو جاهز"); }], ["رجّع", (b, r) => { r.remove(); step(undoS, redoS); ag.log("", "نحّيتهم."); }, true]]); return n;
}
async function fetchAll(w, text) { stop(); openAi(); row1?.remove(); row1 = null; if (text) { log("", text, true); ag.keep(text); } busy = asking = true; try { await Bring.run(ag, w, { server: async () => { if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش"); return S; }, put: async (l, w) => { busy = asking = false; await putMany(l, w); } }); } finally { busy = asking = false; } }
// 6.9 something has to be found on the web first: the owner's agent finds it with its browser, and what it says to do is done here
async function lookUp(text) {
  stop(); openAi(); row1?.remove(); row1 = null; log("", text, true); busy = asking = true; let r = null;
  try { if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش"); const { say: _, ...v } = slim(describe()); r = await Mate.run(ag, S, text, { place: "the video editor, their video is open here. To change it: {\"do\":\"studio\",\"use\":\"last\",\"ask\":one short order in Tunisian, every text to write in «»}", owner: true, memory: Mem.told(), video: P.clips.length ? v : "empty" }, null); }
  catch (e) { if (!Bring.skills(text)) log("", (navigator.onLine ? e.message || "السرفار ما جاوبش توّا" : "ما ثماش كونكسيون") + "."); } finally { busy = asking = false; ag.wait(false); } ag.keep(text); if (Bring.skills(text)) r = await Bring.ready(r); if (!r) return;
  { const l = Ideas.from(r, text); if (l.length) { const k = Ideas.keep(l); log("", r.ideas?.length ? r.say : "هاو أفكار:"); ag.keep(Ideas.line(k), true); Mate.under(ag, { ...r, choices: null }, t => ask(t)); row1 = Ideas.show(ag, k, i => doIdeas(i)).row; return; } }
  if (r.say) { log("", r.say); ag.keep(r.say, true); } Mate.under(ag, r, t => ask(t)); if (r.prompt) promptSheet(r.prompt); const sk = (r.do || []).filter(a => a.do === "skill"), br = (r.do || []).find(a => a.do === "bring"); if (sk.length) await Bring.learned(ag, sk, t => ask(t)); if (sk.length) known = await Lib.skills(); if (br) return fetchAll({ items: br.items, put: br.put, over: br.over, then: br.then || "" }); const a = (r.do || []).find(a => a.do === "studio" && a.ask && a.ask !== text); if (a) return a.ask.length > 170 ? promptSheet(a.ask) : ask(a.ask, null, true);
}
// 🧯 8.0 an order that the server or the connection stopped is not lost: it goes on by itself when they are back (another order takes its place)
let kept1 = { t: "", n: 0 }; const waitFor = (text, e, voice) => { const r = Trouble.read(e); if (!r.wait || r.k === "busy" || !text || voice) return r.text; if (kept1.t !== text) kept1 = { t: text, n: 0 }; const go = n => { if (busy || asking) return void Trouble.again("ask", go, { tries: n - 1, first: 4000 }); kept1.n = n; openAi(); ag.log("", "رجع، نكمّلو طلبك."); ask(text, null, true, { retry: true }); }; return Trouble.again("ask", go, { tries: kept1.n }) ? r.text : `${r.text.split(".")[0]}. جرّبت ثلاثة مرّات. طلبك محفوظ، عاود قلّي بعد شويّة.`; };
async function ask(text, voice, again = false, ans = null) {
  if (ans?.go) return ans.go(); if (ans?.retry) ans = null; else { Trouble.drop("ask"); if (!ans) kept1 = { t: "", n: 0 }; }
  if (ans?.again) return ask(ans.again, null, again);
  text = (text || "").trim(); const t0 = performance.now(); if (!text && !voice) return; if (busy) { if (!asking) return toast("نكمّل اللي في يدّي ومبعد"); ag.log("", "نكمّل هذي ومبعد نعملها."); next.push([text, voice, false, ans]); return; }
  if (expecting && text && !ans) { const f = expecting; expecting = null; if (!/^(?:لا|بطل|خليه|خلي|خليها)$/.test(Lib.plain(text))) { log("", text, true); row1?.remove(); row1 = null; return f(text); } }
  if (Actors.isOpen() && text && !ans && !voice) { openAi(); log("", text, true); if (Actors.hear(desk, text)) return; }
  if (Pilot.isOpen() && text && !ans && !voice) { if (where(text) && where(text) !== "studio" || Shop.service(text) || Remix.wants?.(text) || P.clips.length && !/ثاني|دقيق|صوت|ستيل|مشهد|بالعرض|بالطول|مربع/.test(Lib.plain(text)) && grasp(text)?.ops?.length) Pilot.close(); else { openAi(); row1?.remove(); row1 = null; log("", text, true); ag.keep(text); return Pilot.hear(text); } }
  { const v = text && !ans && Lib.plain(text).match(/^(?:نحبك |عاود |رجع |ارجع )?(شاورني|(?:ما عادش|ما عاد|بلاش ما) تشاورني)(?: .*)?$/); if (v) { stop(); openAi(); log("", text, true); Pilot.setAsks(v[1] === "شاورني"); return log("", v[1] === "شاورني" ? "باهي، كل فكرة نشاورك فيها قبل ما نخدمها." : "باهي، من هنا وفات تعطيني الفكرة ونخدم طول. كي تحبّني نشاورك، قلّي «شاورني»."); } }
  if (text && !ans && !voice) {
    if (blank1) { const id = blank1; blank1 = null; if (find(id) && !/^(?:لا|بطل|خليها|خلي)$/.test(Lib.plain(text))) return ask(text, null, false, { ops: [{ op: "set", id, text: text.replace(/^[«"“]|[»"”]$/g, "").slice(0, 120), why: "الكتابة" }], say: `ولّات «${text.slice(0, 60)}».` }); }
    if (naming) { const x = naming; naming = null; if (text.length < 35 && !/^(?:لا|بطل|خليه|خلي|خليها)$/.test(Lib.plain(text))) { log("", text, true); return callIt(x, text); } }
    if (waits) { const l = waits, i = chosen(text, l); waits = null; if (i != null) { log("", text, true); ag.keep(text); row1?.remove(); row1 = null; if (i < 0) { ag.keep("ما بدّلت شي", true); return log("", "باهي، ما عملت شي."); } return ask(l[i][0], null, true, l[i][1]); } }
    const q = Mem.about(text); if (q) { stop(); openAi(); log("", text, true); if (q.what === "card") return Mem.card(ag); if (q.what === "clear") return Mem.wipe(ag); if (q.what === "done") return recall(); const l = Mem.forget(q.of); return log("", l.length ? `نسيت: ${l.map(f => `«${f.t}»`).join("، ")}.` : "هذي ما كنتش حافظها."); }
    if (P.clips.length && !again && !P.maker && !within) { const l = Board.steps(text); if (l && !Board.read(text, Board.pieces(desk, m => seenOf(m).about), total())) { const g = grasp(text), whole = g?.ops?.length || g?.runs?.length, spoken = SpD.voiced(desk), of = s => Board.read(s, Board.pieces(desk, m => seenOf(m).about), total()) || spoken && Speech.wants(s, { texts: P.texts.filter(x => !x.off).length }) || (q => q?.ops?.length || q?.runs?.length || q?.picks?.length)(grasp(s)); if (l.filter(of).length >= Math.max(1, l.length - 1) && (!whole || (g.ops?.length || 0) + (g.runs?.length || 0) < l.length || l.some(s => (w => w && !w.soft)(spoken && Speech.wants(s, {}))))) return inSteps(text, [...l.filter(of), ...l.filter(s => !of(s))]); } }      // 9.5 several orders in one sentence
    if (P.clips.length && !again && !P.maker) { const b = Board.read(text, Board.pieces(desk, m => seenOf(m).about), total()); if (b) { stop(); openAi(); row1?.remove(); row1 = null; log("", text, true); ag.keep(text); if (b.k === "fit" && SpD.voiced(desk) && await SpD.run(desk, { k: "best", s: b.d, soft: true }, text)) return; const n0 = undoS.length, more = await Board.run(desk, b, m => seenOf(m).best); if (more.length) await inSteps("", more, n0); return; } }      // 9.5 a storyboard with the person's own files, or an order about several pieces
    if (P.clips.length && !again && !isBrief(text, null) && !(P.maker && direct(text)) && SpD.voiced(desk)) { const w = Speech.wants(text, { texts: P.texts.filter(x => !x.off).length }); if (w && !(w.soft && !w.word && (g => g?.ops?.length || g?.runs?.length)(grasp(text)))) { stop(); openAi(); row1?.remove(); row1 = null; log("", text, true); ag.keep(text); SpD.close(); return await SpD.run(desk, w, text) ? undefined : ask(text, null, true); } }      // 9.5 what is asked about the words that are said
    const w = !/^(?:زيد|حط|بدل|بدّل) (?:مشهد|جملة|كتابة)/.test(text) && Mem.wish(text), f = w && Mem.add(w.fact); if (f) { stop(); openAi(); log("", text, true); ag.keep(text); Mem.saved(ag, f); ag.keep(`حفظتها: ${f.t}`, true); if (!P.clips.length) return; const st = describe(), out = Mem.unwanted(f.p || {}, st); if (out.length) { row1?.remove(); row1 = ag.buttons([["نحّيها توّا من الفيديو", () => ask(text, null, true, { ops: out, say: "نحّيتها." }), true]]); return; } const now = Mem.atOnce(f.p || {}, st); return now.length ? ask(text, null, true, { ops: now, say: "وعملتها توّا في الفيديو هذا." }) : undefined; }
    if (P.clips.length && !isBrief(text, null)) { const put = () => { stop(); openAi(); row1?.remove(); row1 = null; log("", text, true); ag.keep(text); }; let said = false; if (Actors.told({ ...desk, log: (k, t, me) => { if (!said) { said = true; put(); } log(k, t, me); }, edit: f => { if (!said) { said = true; put(); } edit(f); }, rework: sc => { if (!said) { said = true; put(); } return desk.rework(sc); } }, text)) return; }
    { const a = !isBrief(text, null) && Actors.wants(text); if (a && !(P.clips.length && !a.film && !a.say && !a.topic && !a.who && !a.photo)) { stop(); openAi(); row1?.remove(); row1 = null; log("", text, true); ag.keep(text); return someone(a); } }
    { const k = Shop.service(text), d = !k && P.clips.length && penWords(text); if (k || d) { stop(); openAi(); row1?.remove(); row1 = null; log("", text, true); ag.keep(text); if (k) return serve(k); if (d.hand) { log("", "ارسم بصبعك فوق الفيديو."); return board(); } let y; edit(() => { const t0 = T >= total() - .1 ? 0 : T; y = { id: uid(), ...d.item, at: t0, d: Math.min(4, Math.max(.8, total() - t0)) }; P.over.push(y); sel = y.id; }); const say = `رسمت ${d.what}. جرّو بصبعك للبلاصة اللي تحبّها.`; log("", say); ag.keep(say, true); return lookAt(y.id); } }
    { const w = where(text); if (w && w !== "studio") { stop(); openAi(); log("", text, true); ag.keep(text); return goTo(w); } }
    if (/^(?:(?:وريني|وينهم|وين|هات|حل|حللي|افتح|شوف) )?(?:ادواتي|ازراري|اختراعاتي|موثراتي|مؤثراتي|(?:ال)?(?:ادوات|ازرار|اختراعات|موثرات|مؤثرات) متاعي)$/.test(Lib.plain(text).trim())) { stop(); openAi(); log("", text, true); ag.keep(text); row1?.remove(); row1 = null; const l = [...Forge.mine().slice(0, 12).map(x => [x.n, () => useMade(x)]), ...Lib.mine().slice(0, 8).map(s => [s.n, () => ask(s.ask)])]; log("", l.length ? "هاو اللي عندك. اضغط على واحد نحطّوه توّا، ولا نخترعو جديد." : "مازال ما عندكش أدوات متاعك. نخترعو الأول؟"); row1 = ag.buttons([...l, ["اخترعلي مؤثر جديد", () => ask("اخترعلي مؤثر جديد"), true], ["زيد زر", () => ask("زيد زر"), true]]); return; }
    { const b = Forge.button(text); if (b) return makeButton(text, b, again); const iv = Forge.more(text) ? {} : Forge.asks(text); if (iv && (iv.text == null || Forge.firm(text) || !grasp(text)?.ops)) return inventIt(text, iv, iv.text == null, again); }
    if (!isBrief(text, null) && (Remix.heard(desk, text) || Desk.heard(desk, text))) { stop(); return; }
    { const ix = Ideas.pick(text, Ideas.near(ag.talk)); if (ix && !(Bring.since() > Ideas.at() && Bring.more(text))) { stop(); openAi(); log("", text, true); ag.keep(text); return doIdeas(ix); } const q = Ideas.asks(text); if (q) return giveIdeas(text, q); }
    { const sub = about && text.length < 90 ? Maker.wants(text) || Maker.wants("فيديو على " + text) : null, w = P.clips.length && /(?:^| )(?:انترو|اوترو|intro|outro|مقدمه|خاتمه)(?: |$)/.test(Lib.plain(text)) ? null : sub || (q => q?.loose && (P.clips.length || q.secs && q.secs <= 8 && !again) ? null : q)(Maker.wants(text)) || Maker.alone(text, !!P.clips.length), m = P.maker && P.clips.length && AGAIN.find(([r]) => r.test(Lib.plain(text)))?.[1]; if (m) { stop(); openAi(); log("", text, true); ag.keep(text); return remake(m); } const d = !isBrief(text, null) && direct(text); if (d) { stop(); openAi(); row1?.remove(); row1 = null; log("", text, true); ag.keep(text); return redo(d); }
      if (w && !isBrief(text, null) && !(w.bare && !w.free && P.clips.length)) { stop(); openAi(); row1?.remove(); row1 = null; log("", text, true); ag.keep(text); if (w.bare && !w.free) return whatAbout(); return idea(w); } if (about) about = null; }
    if (!again) { const m = Bring.more(text); if (m?.put) { log("", text, true); ag.keep(text); return putMany(m.list, m.want); } const own = !!grasp(text), w1 = m?.want || Bring.wants(text, "studio"), w = own && w1?.items.length === 1 && w1.items[0].n === 1 && w1.items[0].k !== "link" ? null : w1; if (w && !(w.ai && Mate.able())) return fetchAll(w, text); if (Bring.skills(text) && !Mate.able()) { closeAi(); return shelf("skill"); }
      if (Mate.able() && (w || Bring.skills(text) || !own && Bring.near(text) || Mate.web(text)) && !isBrief(text, null)) return lookUp(text); }
    if (TIDY.test(Lib.plain(text))) { stop(); openAi(); log("", text, true); ag.keep(text); row1?.remove(); row1 = null; return putInOrder(); }
    if (/^(?:كمل|كملها|نكملو|continue)$/.test(Lib.plain(text)) && P.brief && !P.brief.end) return brief(P.brief.text, P.brief);
  } waits = null; const heard = () => grasp(text);
  if (text && !ans && isBrief(text, heard())) return brief(text); const wantsText = !!text && asksPrompt(Lib.plain(text)); if (text && !ans && !P.clips.length && !wantsText) await animationPage(text); stop(); openAi(); row1?.remove(); row1 = null;
  const mine = again ? {} : log("", text || "🎙️ ...", true); let tools = [], r = ans || (text && heard()) || null; const local = !!r, said = text, by = r?.known || null, runs = r?.runs || [], full = ans?.full || text, then = r?.then; if (text && !ans && !r?.redo && !/^(undo|redo|reset|wrong|recall|again|sorry)$/.test(runs[0])) lastAsk = text; if (!/^(undo|reset|wrong|sorry)$/.test(runs[0])) keepIt(true); else justDid = null;
  if (lastDid?.empty && (runs[0] === "undo" || runs[0] === "reset" || !P.clips.length && /^\s*(رج+[ّ]?ع|رد)/.test(text))) return wrong(); if (runs[0] === "empty") { ag.keep(full); return empty(); } if (/^mould/.test(runs[0])) { closeAi(); return Mould.open(desk, runs[0].split(":")[1] || ""); } look2?.abort(); if (runs[0] === "another") { ag.keep(text); return another(lastOne); } if (runs[0] === "retext") { blank1 = focus()[0]?.ids[0]; ag.keep(text); return log("", "شنوّة نكتبو في بلاصتها؟ اكتبهالي."); } if (runs[0] === "learn") return learnMoves(); if (runs[0] === "learned") return showMoves(null); if (runs[0] === "review") return inspect(null); const paints = r?.ops?.some(o => o.op === "draw" || o.known); if (runs[0]?.startsWith("teach:")) return learnDrawing(runs[0].slice(6), text); if (runs[0] === "again" && lastAsk) return ask(lastAsk, null, true); if (runs[0] === "sorry") { ag.keep(text); if (!lastAsk) return log("", "سامحني. قلّي شنوّة تحب بكلمتين، كيما «كبّر الكتابة» ولا «نقّص الموسيقى»، ونعملها توّا."); const q = Hear.redo(null, { asked: lastAsk }); return which(q.ask, q.picks, text); } if (runs[0] === "wrong") return wrong(); if (runs[0] === "recall") { ag.keep(text); return recall(); } if (runs[0] === "no") { lesson = { said: full, did: "" }; return log("", "باهي، ما بدّلت شي. قلّي بكلام آخر."); } if (r?.pip) pipHow = r.pip; const file = !r?.ops && runs.find(k => PICK[k]); if (file) return $(PICK[file]).click(); if (runs[0] === "record") return record(); if (/^mg:/.test(runs[0])) { closeAi(); return addMotion(runs[0].slice(3)); } if (runs[0] === "pickBack") return pickBack([...P.clips], r.wear);
  if (runs[0] === "library" || runs[0] === "libnew" || runs[0] === "libfx" || runs[0] === "libmusic" || runs[0] === "libpics") { closeAi(); return shelf({ libpics: "pic", library: "sound", libfx: "fx", libmusic: "music", libnew: "new" }[runs[0]]); }
  if (!P.clips.length && r && !r.ops && !r.look && !runs.length) return log("", r.say || r.ask); if (!P.clips.length && !paints && (r || !S.hasId() && !wantsText)) { later = text; ag.log("", "حطّ فيديو ولا تصويرة قبل، ومبعد نعملها وحدي. ولا نعملك فيديو كامل من عندي."); ag.buttons([["اختار فيديو ولا تصاور", () => $("fMain").click()], ["اعمل فيديو من عندك", (b, r) => { r.remove(); later = ""; const w = !local && Maker.wants("فيديو على " + text); w && !w.bare ? idea(w) : whatAbout(); }]]); return; }
  if (r?.ask) { ag.keep(text); return which(r.ask, r.picks, text); }
  busy = asking = true; quit = new AbortController(); let make2 = null; const depth = undoS.length, jobs = P.jobs.map(j => j.id), off = () => quit.abort(); let act = "", said2 = "", more = r?.more, team = null;
  try {
    if (r) ag.keep(text); for (const k of runs) if (/^(undo|redo|reset|quiet|split|tidy|fillmusic|fillscreen|at:.*)$/.test(k)) await run(k, true); else act = k;
    if (r?.look) { if (r.say) log("", r.say); ag.wait(true, off); if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش"); const { sil, snd } = await hear(); r = await watching2(r.text || text, r.look, sil, snd); ag.wait(false); }
    else if (!r) {
      ag.wait(true, off); let { sil, snd } = P.clips.length ? await Promise.race([hear(), wait(700).then(() => ({ sil: null }))]) : { sil: [] };
      try {
        if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش"); if (unseen(P, media).length && !S.late("6.5")) { ag.step(P.clips.length > 1 ? "نتفرّج على اللي عندك مرّة وحدة، باش نفهمك" : "نتفرّج على الفيديو مرّة وحدة، باش نفهمك"); await Promise.race([watchAll(quit.signal), wait(12000)]); if (quit.signal.aborted) throw new Error("بطّلنا"); ag.step("نفهم اللي قلتو"); } const state = { ...slim(describe(sil)), learned: lessons().slice(0, 12).map(l => ({ said: l.said, wrong: l.did, meant: l.meant })) };
        try { r = await S.agent("studio", text, state, ag.talk, voice, quit.signal); } catch (e) { const q = text && P.clips.length && !quit.signal.aborted && e.status !== 404 ? grasp1(text, true) : null; if (q?.ops && !q.runs && !q.picks) r = q; else if (e.status !== 404 || !text || !P.clips.length) throw e; else r = { look: "whole", ops: [] }; }   // an older server has only the full look
        if (r.heard) { mine.textContent = text = r.heard; if (Pilot.isOpen() || !P.clips.length && [Maker.wants(text), Maker.alone(text)].some(w => w && !w.bare)) { ag.wait(false); mine.remove?.(); make2 = () => ask(text, null, true); return; } const w = Mem.wish(text), f = w && Mem.add(w.fact); if (f) { Mem.saved(ag, f); if (!r.ops?.length) r.say = ""; } if (Forge.button(text) || Forge.asks(text)) { ag.wait(false); make2 = () => ask(text, null, true); return; } const u = grasp(text); if (u?.ops && !u.picks) r = { ...u, by: r.by, sec: r.sec }; } ag.keep(text); if (r.remember) { const f = Mem.add(r.remember); if (f) Mem.saved(ag, f); } act = r.act || "";      // spoken but plain: done the sure way
        if (!r.prompt && wantsText) r = { say: "ما نجّمتش نكتب واحد جديد توّا. هاو واحد مجرّب، تنجّم تبدّل فيه.", prompt: TRIED };
        if (r.prompt) { ag.wait(false); const s = r.say || "هاو البرومت. بدّل فيه اللي تحب، ومبعد اضغط «اخدمو توّا»."; log("", s); ag.keep(`${s} [كتبتلو برومت: ${r.prompt.slice(0, 200)}]`, true); return promptSheet(r.prompt); }
        if (r.team?.length > 1 && P.clips.length) { ag.wait(false); team = teamJob(text, r.team, r.say); }
        if (!team && !P.clips.length && !r.ops?.some(o => o.op === "draw")) { ag.wait(false); if (/[؟?]\s*$/.test(text)) { ag.keep(r.say, true); return log("", r.say || "زيد فيديو ولا تصويرة، ومبعد اسألني عليهم."); } later = text; ag.keep(r.say, true); log("", r.say || "حطّ فيديو ولا تصويرة قبل."); ag.buttons([["اختار فيديو ولا تصاور", () => $("fMain").click()]]); return; }
        if (r.pick?.length) { ag.wait(false); return which(r.say || "شنوّة تقصد؟", r.pick.map(p => [p.name, { ops: p.ops, full: text }]), text); }
        if (r.sure === false && r.ops?.length) { ag.wait(false); return which(`فهمت هكا: «${r.say}» نعملها؟`, [["إي، اعملها", { ops: r.ops, say: "عملتها.", full: text }], ["لا، موش هكا", { runs: ["no"], full: text }]], text); }
        { const iv = r.ops?.find(o => o.op === "invent"); if (iv) { r.ops = r.ops.filter(o => o.op !== "invent"); make2 = () => inventIt(text, { text: iv.text || text, ...(iv.what === "pass" && { pass: 1 }), ...(iv.what === "tone" && { tone: 1 }) }, false, true); } }
        if (r.look) { ({ sil, snd } = await hear()); if (r.say) log("", r.say); r = { ...await watching2(text, r.look, sil, snd), by: r.by }; }
      } catch (e) { if (wantsText && !quit.signal.aborted) { ag.wait(false); const s = "السرفار ما كتبش واحد جديد توّا. هاو واحد مجرّب، تنجّم تبدّل فيه."; log("", s); ag.keep(s, true); return promptSheet(TRIED); } if (quit.signal.aborted || !text || !P.clips.length) throw e; const film = P.clips.length === 1 && P.clips[0].wall && !P.over.length ? Maker.wants(text) : null; if (film?.loose) { ag.wait(false); P.clips.length = 0; undoS.pop(); make2 = () => idea(film); return; }   /* 9.2 nobody to draw a short one: the phone makes a drawn film */ r = byHand(text, sil || (await hear()).sil); if (!r.ops.length) { ag.wait(false); ag.keep(text); return near(text, /^(off|sleep)$/.test(Trouble.kind(e)) ? waitFor(text, e, voice) : "", true); } r.say = `${e.message || e}. عملت اللي نجّمت بالتلفون برك.`; }
      ag.wait(false);
    }
    if (!team) {
    let did = "", one = null, told = false, failed = false; if (r.ops?.length) { const was = JSON.stringify(P), st0 = local || ans || r.look ? null : describe(); saying = full; let res; try { res = await apply(r.ops, local && !!r.say); } finally { saying = null; } if (res.moved && r.say) r.say += " " + res.moved; if (res.late && r.say) r.say = r.say.replace(/في (\d+):(\d\d(?:\.\d+)?)/g, (x, a, b) => +a * 60 + +b > total() - .5 ? "في الآخر" : x); if (!res.failed && !res.tools?.length && !res.one && JSON.stringify(P) === was && !r.ops.some(o => /^(?:read|learn|find|draw|tool|skill|auto)$/.test(o.op))) { r.say = "هذا كان معمول أصلاً في الفيديو، ما بدّلت شي. تحبّو أقوى ولا حاجة أخرى؟"; res.did = ""; } lastOne = res.one || null; touched(was, r.ops, r.act && r.by == null ? r.act : null); tools = res.tools; did = res.did; if (!res.failed) lastOps = r.ops; one = res.one; told = res.told; failed = res.failed; if (!ans && !failed) Daily.order(!local, performance.now() - t0); if (st0 && r.by && !failed && JSON.stringify(P) !== was) { justDid = { text, ops: r.ops, st: st0, depth, at: Date.now() }; setTimeout(keepIt, 26000); } }
    openAi(); if (!local && !r.ops?.length && !act && !r.parts && !make2 && (!r.say || /ما فهمت/.test(r.say))) return near(text); if (!local && !r.ops?.length && !act && !r.parts && !make2 && Hear.cant(r.say) && !Hear.never(text)) return near(text, r.say); const say = local ? [r.say, /^كملنا/.test(did) && r.say ? "" : did].filter(Boolean).join(" ") : r.say || did || (act || make2 ? "" : "قلّي بكلمتين شنوّة تحب، ونعملها."); if (say) { log("", say); ag.keep(say, true); } if (r.parts?.length > 1) listed(r.parts); if (!local && told && say !== did) { log("", did); ag.keep(did, true); }
    said2 = say; if (r.by && r.sec) ag.log("", `${r.by} · ${r.sec} ث`).className = "by"; const changedIt = undoS.length > depth && !runs.some(k => /^(undo|redo|reset)$/.test(k));
    if (changedIt || tools.length) { lastDid = { text: full, did: say, depth, jobs, known: by?.said || null, designs: (r.ops || []).filter(o => o.op === "motion" && o.kind === "free" && !o.known).map(o => o.name) }; if (changedIt && !failed) P.asks = [...P.asks || [], { t: full.slice(0, 300), did: (say || "").slice(0, 160) }].slice(-30); if (one?.op === "draw" && one.m) more = placesOf(one); if (lesson && full !== lesson.said) Hear.akin(lesson.said, full) ? learnt(full) : lesson = null; } if (!then) after(changedIt || tools.length, one, more);
    }
  } catch (e) { ag.wait(false); openAi(); log("", quit.signal.aborted ? "بطّلتها." : undoS.length > depth ? Trouble.read(e, "وقفت في النصّ").text : waitFor(text, e, voice)); } finally { busy = asking = false; ag.wait(false); ag.mini(false); $("cursor").classList.add("hide"); changed(); if (make2) setTimeout(make2, 0); }
  if (team) return brief(text, team);
  if (act) PICK[act] ? row1 = ag.buttons([["اختار من التلفون", () => $(PICK[act]).click(), true]]) : await run(act); if (then && !quit.signal.aborted) which(then.ask, then.picks, text);
  for (const o of tools) { const c = P.clips.find(x => x.id === o.clip); if (c) { closeAi(); await tool(o.tool, c, false, o.move || ""); } }
  if (next.length) ask(...next.shift());
      // the slow services start by themselves too; «بطّل» stops them, «رجّع» takes them back
}
// 🧪 8.0 «ننجّم» in every case: the nearest things are offered, one of them always invented from the person's own words; what really doesn't exist is kept to be built
function near(text, say = "", later = false) {
  const g = Hear.guess(text, describe()), cant = !!say && !later; if (cant) { g.picks = g.picks.filter(p => p[0] !== "نحّي الفيديو"); say = say.split(/(?<=[.!؟\n])\s*/).filter(s => !Hear.cant(s)).join(" ").trim(); } const n = cant ? Forge.wish(S, text, g.picks[0]?.[0]) : 0;
  which(later && say ? `${say} ولا نعملو وحدة من هاذم توّا بالتلفون:` : cant ? `${say ? say + " " : ""}ننجّم نقرّبلك منها توّا، اختار:${n ? " (والكاملة كتبتها في قائمة البناء.)" : ""}` : g.ask, [...g.picks.slice(0, 4), ["اخترعلي حاجة قريبة", { go: () => inventIt(text, { text }, false, true) }]], text);
}
// 9.5 one order after the other, each on the video as the one before left it; one button takes them all back
async function inSteps(text, l, n0 = undoS.length) {
  if (text) { stop(); openAi(); row1?.remove(); row1 = null; log("", text, true); ag.keep(text); } within++; try { for (const s of l) { if (row1) { row1.remove(); row1 = null; } await ask(s); if (waits || expecting) break; } } finally { within--; } if (waits || expecting || undoS.length <= n0) return; row1?.remove(); if (text) lastAsk = text;
  row1 = ag.buttons([["راجعو وصلّحو", () => ask("راجع الفيديو")], ["غالط، رجّع الكل", () => { desk.stepsBack(n0); log("", "رجّعت كل شي كيما كان."); }, true]]);
}
// the pictures that an invention is tried on: the moment on the screen; for a passage, both sides of the nearest cut
// 🌱 8.1 what added itself since yesterday (js/grown.js): made while nobody waits, told once, each one tried with a tap
async function growNow() {
  Lib.refresh().catch(() => {});
  if (location.hostname === "localhost" && !localStorage.getItem("grow_test") || !Grown.due()) return; if (busy || playing || document.hidden || ag.isOpen || Pen.isOpen()) return void setTimeout(growNow, 20000);
  const l = await Grown.grow(S, async p => pairOf(p)).catch(e => { console.warn(e); return []; }); if (!l.length) return; for (const x of Forge.mine()) if (x.pass) TRANS[x.id] = x.n; tools(); if (ag.isOpen) return tellGrown(); ag.dot(true); if (P.clips.length && !busy) toast(`زدت وحدي: ${l.map(x => x.n).join("، ")}`);
}
function tellGrown() {
  if (busy || asking || !ag.isOpen || row1?.isConnected || Pilot.isOpen()) return; const l = Grown.news(), c = Grown.library(Lib.came()); if (!l.length && !c) return; if (l.length) log("", Grown.say(l)); if (c) log("", c.say);
  row1 = ag.buttons([...l.map(x => [x.n, () => { const y = Forge.mine().find(q => q.id === x.id); if (y) useMade(y); }, true]), ...(c ? [[c.pics ? "ورّيني التصاور" : "ورّيني الأصوات", () => { closeAi(); shelf(c.pics ? "pic" : "new"); }]] : [])]);
}
setTimeout(growNow, 9000);
function pairOf(pass) {
  if (!P.clips.length) return { pic: Forge.scene(0), other: Forge.scene(1) }; if (!pass) return { pic: still(clamp(T, 0, Math.max(0, total() - .05)), 270), other: null }; if (P.clips.length < 2) return { pic: still(T, 270), other: Forge.scene(1) };
  const st = starts().slice(1), at0 = st.reduce((a, b) => Math.abs(b - T) < Math.abs(a - T) ? b : a), i = starts().indexOf(at0); return { pic: still(Math.min(at0 + Math.min(.9, len(P.clips[i]) * .7), total() - .05), 270), other: still(Math.max(0, at0 - .1), 270) };
}
let naming = null, made1 = null;
function callIt(x, n) { n = n.trim(); Forge.rename(x.id, n); x.n = n; if (x.pass) TRANS[x.id] = n; for (const m of P.made || []) if (m.id === x.id) m.n = n; save(); lanes(); tools(); log("", `ولّى اسمو «${n}». قول «زيد ${n}» وقت اللي تحب ونحطّو طول.`); }
async function inventIt(text, want, again1 = false, quiet = false) {
  if (busy) { next.push([text, null, false, null]); return; } stop(); openAi(); row1?.remove(); row1 = null; waits = null; if (!quiet) log("", text, true); ag.keep(text); if (!again1) made1 = null; let r; ag.wait(true); await wait(60);
  try { r = await Forge.invent({ ag, S, log: t => { ag.wait(false); log("", t); ag.keep(t, true); }, pics: pairOf, has: () => P.clips.length, use: useMade, talk: () => ag.isOpen, waits: l => { waits = l.map(([n, f]) => [n, { go: f }]); } }, text, want, again1); } catch (e) { console.warn(e); r = null; } ag.wait(false);
  if (r?.shelf || !r) { log("", r?.say || "هاو المؤثرات الحاضرين، اختار منهم:"); return void (row1 = ag.buttons([["حلّ المؤثرات", () => { closeAi(); shelf("fx"); }]])); }
  row1 = ag.buttons([["اخترع غيرهم", () => inventIt("غيرهم", null, true), true]]);
}
// one of them is chosen (in the talk, among «أدواتي», in the library): it goes on the video and is a button from now on
async function useMade(x, want = {}) {
  if (busy) return; const was = Forge.mine().some(q => q.id === x.id); x = Forge.keep(x); ag.hold(null); if (x.pass) TRANS[x.id] = x.n; const where = was ? "" : " وولّى زر في «أدواتي»."; row1?.remove(); row1 = null; tools();
  if (!P.clips.length) { openAi(); log("", `حفظت «${x.n}».${where} زيد فيديو ولا تصويرة ونحطّوه فوقها.`); row1 = ag.buttons([["اختار فيديو ولا تصاور", () => $("fMain").click()]]); return; }
  if (x.pass && P.clips.length < 2) { openAi(); log("", `حفظت دخلة «${x.n}».${where} الدخلة تجي بين زوز مقاطع: زيد مقطع ثاني، ولا قصّ هوني.`); row1 = ag.buttons([["زيد فيديو ولا تصويرة", () => $("fMain").click()], ["قصّ هوني", () => ask("قصّ هوني"), true]]); return; }
  const depth = undoS.length, on = made1 && find(made1)?.x; edit(() => { P.made = [Forge.plainOf(x), ...(P.made || []).filter(q => q.id !== x.id)].slice(0, 24); if (x.pass) for (const c of P.clips.slice(1)) c.trans = x.id; else if (on?.fx) on.fx = x.id; else { const o = { id: uid(), fx: x.id, at: 0, d: total(), s: .6 }; P.over.push(o); made1 = o.id; } });
  const say = x.pass ? `حطّيت دخلة «${x.n}» بين المقاطع.${where}` : `حطّيت «${x.n}» على الفيديو الكل.${where}`; if (ag.isOpen) { log("", say); ag.keep(say, true); } else toast(say); lastDid = { text: x.n, did: say, depth, jobs: P.jobs.map(j => j.id), made: x }; const o1 = made1; if (x.pass) glance(Math.max(0, starts()[1] - .7), 2); else { P.focus = [{ what: "fx", n: `مؤثر «${x.n}»`, ids: [o1], add: true, g: undoS.length }]; if (!playing) lookAt(o1); }
  if (ag.isOpen) row1 = ag.buttons([...x.pass ? [] : [["هوني برك، 3 ثواني", () => { const f = find(o1)?.x; if (f) { edit(() => { f.at = Math.min(T, Math.max(0, total() - 3)); f.d = Math.min(3, total() - f.at); }); log("", `خلّيتو في ${fmt(f.at, 1)} برك.`); } }, true], ["أخفّ", () => force(o1, -.2), true], ["أقوى", () => force(o1, .2), true]], ["بدّل اسمو", () => { naming = x; log("", "شنوّة نسمّيوه؟ اكتبلي الاسم."); }, true], ["اخترع غيرهم", () => inventIt("غيرهم", null, true), true], ["غالط، رجّعها", () => wrong(), true]]);
}
const force = (id, by) => { const f = find(id)?.x; if (!f) return; const v = clamp(r2((f.s ?? .6) + by), .15, 1); if (v === f.s) return toast(by > 0 ? "هذا أقوى حاجة" : "هذا أخفّ حاجة"); edit(() => { f.s = v; }); if (!playing) lookAt(id, true); };
// an effect comes in and goes out softly: standing at its very first picture nobody would see it. It is played for two seconds, or the picture stands where it is full
const lookAt = (id, still) => { const f = find(id)?.x; if (!f) return; const a = f.at + .6, z = f.at + f.d - .8, t = T >= a && T <= z ? T : z > a ? a : f.at + f.d / 2; if (still) seek(t); else glance(t, clamp(z - t, .4, 2)); };
// «زيد زر ...»: a button that does what the words say
function makeButton(text, b, quiet) {
  stop(); openAi(); row1?.remove(); row1 = null; if (!quiet) log("", text, true); ag.keep(text);
  if (!b.body) { log("", `ننجّم نصنعلك الزر اللي تحب. قلّي شنوّة يعمل، مثلاً: «زيد زر${b.name ? ` اسمو ${b.name}` : ""} ينحّي السكوت ويزيد موسيقى هادية». ولا جرّب واحد من هاذم:`); const l = ["زيد زر اسمو ستيل تونسي يزيد لون دافي ويزيد موسيقى دربوكة", "زيد زر اسمو نظيف ينحّي السكوت وينظّف الصوت", "زيد زر اسمو أكشن يزيد مؤثر اهتزاز ويزيد موسيقى حماسية"]; row1 = ag.buttons(l.map(t => [Forge.button(t).name, () => ask(t), true])); return; }
  const r = Forge.build({ log: t => { log("", t); ag.keep(t, true); }, changed: () => { Lib.skills().then(l => { known = l; }).catch(() => {}); tools(); }, try: q => { try { const g = grasp1(q); return g?.ops || g?.runs || g?.parts ? g : null; } catch { return null; } } }, b, text); if (!r) return near(text);
  row1 = ag.buttons([["جرّبو توّا", () => ask(r.ask)], ["فسّخو", (x, row) => { const s = Lib.mine().find(q => q.n === r.nm); if (s) Lib.forget(s.id); row.remove(); tools(); log("", "فسّختو."); }, true]]);
}
// an order that can mean two things: the person says which one
function which(q, picks, text) { log("", q); ag.keep(`${q} (${picks.map(p => p[0]).join(" / ")})`, true); waits = picks.map(([n, a]) => [n, { ...a, full: a.full || `${text}: ${n}` }]); row1 = ag.buttons(picks.map(([n, a]) => [n, () => ask(n, null, false, { ...a, full: a.full || `${text}: ${n}` }), true])); }
// under what was just done: another one, other kinds, and «غالط» which takes it back and learns
function after(did, one, more) {
  if (!did) return; const l = []; if (one) l.push(["وحدة أخرى", () => another(one), true]); for (const [n, a] of more || []) l.push([n, () => { if (a.ops && undoS.length > (lastDid?.depth ?? 0)) backTo(lastDid.depth); ask(n, null, false, a); }, true]);
  l.push(["غالط، رجّعها", () => wrong(), true]); row1 = ag.buttons(l);
}
// 5.3 «فسّخ كل شي»: everything goes at once. The files stay until the studio is closed, so one tap brings it all back
function empty() {
  const jobs = P.jobs; later = ""; lesson = null; if (!P.clips.length && !P.over.length && !P.texts.length && !P.audio.length && !jobs.length) return log("", "ما ثمّا شي نفسّخوه، المونتاج فارغ.");
  jobs.forEach(j => S.cancel(j.id)); mark(); lastDid = { empty: true, depth: undoS.length - 1, jobs: [] }; P = { ...blank(), id: P.id, ratio: P.ratio }; sel = panel = null; T = 0; changed(); log("", `فسّخت كل شي، المونتاج فارغ.${jobs.length ? " ووقّفت الخدمات اللي كانت تمشي." : ""}`); ag.keep("فسّخت كل شي", true); row1 = ag.buttons([["رجّع كل شي", () => wrong(), true], ["زيد فيديو ولا تصاور", () => $("fMain").click(), true]]);
}
function wrong() {
  row1?.remove(); row1 = null; if (lastDid?.empty) { backTo(lastDid.depth); lastDid = null; return log("", "رجّعت كل شي كيف ما كان."); } if (!lastDid) return log("", undoS.length ? "قلّي «رجّع» باش نرجّعو آخر حاجة، ولا قلّي شنوّة تحب بالضبط." : "سامحني. قلّي شنوّة تحب بالضبط.");
  justDid = null; if (lastDid.known) { Known.wrong(lastDid.known); if (S.isOwner() && !S.late("6.13")) S.gymDo("drop", "said:" + lastDid.known).catch(() => {}); } backTo(lastDid.depth); const mine = P.jobs.filter(j => !lastDid.jobs.includes(j.id)); mine.forEach(j => S.cancel(j.id)); P.jobs = P.jobs.filter(j => !mine.includes(j)); changed();
  if (lastDid.made) { Forge.drop(lastDid.made.id); made1 = null; tools(); } (lastDid.designs || []).forEach(dropDesign); if (lastDid.brief) dropBrief(lastDid.text); lesson = { said: lastDid.text, did: lastDid.did }; teach({ ...lesson, meant: "" }); lastDid = null; log("", "سامحني، رجّعتها كيف ما كانت. قلّي بالضبط شنوّة كنت تحب، ونتعلّمها."); ag.keep("كانت غالطة، رجّعتها", true);
}
function learnt(meant) {                         // was this what the first words meant? then they are known from now on
  const l = { ...lesson, meant }; lesson = null;
  setTimeout(() => { const b = ag.buttons([[`نتعلّم: «${l.said.slice(0, 28)}» يعني هذي`, (x, row) => { row.remove(); teach(l); ag.log("", "تعلّمتها. المرّة الجاية نعملها صحيحة من الأول."); S.lesson?.(l).catch(() => {}); }], ["لا، حاجة أخرى", (x, row) => { row.remove(); }, true]]); void b; }, 50);
}
// what the library brought isn't the right one: takes it back and brings the next
async function another(o) {
  if (busy) return; row1?.remove(); row1 = null; stop(); busy = true; let r; try { const f = find(o.id); if (f) P[f.k].splice(f.i, 1); quit = new AbortController(); r = await apply([{ ...o, id: undefined, m: undefined, here: false }]); log("", r.did); } catch (e) { log("", e.message || String(e)); } finally { busy = false; ag.wait(false); ag.mini(false); $("cursor").classList.add("hide"); changed(); }
  if (r?.one) after(true, r.one, r.one.op === "draw" ? placesOf(r.one) : null);
}
async function run(k, quiet) {
  if (k === "reset") { if (!undoS.length) return log("", "الفيديو كيف ما كان، ما تبدّل شي."); redoS.length = 0; const jobs = P.jobs, ms = new Set(P.clips.map(c => c.m)), p = undoS.map(x => JSON.parse(x)).find(p => p.clips.length && [...ms].every(m => p.clips.some(c => c.m === m))); undoS.push(JSON.stringify(P)); if (p) { P = p; P.jobs = jobs; } else { P.over = []; P.texts = []; P.audio = []; P.clips.forEach(c => Object.assign(c, { look: "none", zoom: "none", trans: "none", speed: 1, vol: 1, adj: undefined })); } sel = null; changed(); return log("", "رجّعت كل شي كيف ما كان في الأول."); }
  if (k === "stop") { stop(); return; } if (k === "wipe") { await wipe(); return log("", "هاو مشروع جديد. زيد فيديو ولا تصاور."); }
  if (k === "doctor") { const b = busy; busy = false; try { await doctor(); } finally { busy = b; } return; } if (k === "mend" || k === "mend2") return doctorSay(k === "mend2");
  if (k === "undo") { if (!undoS.length) return log("", "ما ثمّا شي نرجّعوه."); const b = busy; busy = false; step(undoS, redoS); busy = b; log("", "رجّعتها كيف ما كانت."); }
  if (k === "redo") { if (!redoS.length) return log("", "ما ثمّا شي نعاودوه."); const b = busy; busy = false; step(redoS, undoS); busy = b; log("", "عاودتها."); }
  if (k === "play") { closeAi(); T = 0; start(); } if (k === "export") { closeAi(); await exportAll(); } if (k === "quiet") { const n = P.clips.length, d = total(); if (quiet) { const s = quiets((await hear()).sil || []), cut = s.reduce((t, [a, b]) => t + b - a, 0); if (!s.length || d - cut < .5) log("", "ما لقيتش سكوت طويل ننحّيه."); else { edit(() => [...s].reverse().forEach(([a, b]) => cutRange(a, b))); log("", `نحّيت ${s.length} سكتات، ${cut.toFixed(1)} ثانية.`); } } else { closeAi(); await dropSilence(); } void n; }
  if (k === "split") { mark(); if (splitAt(T)) { changed(); log("", "قصّيت هوني، ولّاو زوز مقاطع."); } else { undoS.pop(); log("", "حطّ الخط الأبيض في وسط المقطع، وعاود قلّي."); } }
  if (k === "lines") { closeAi(); fixLines(); } if (k === "tidy") { mark(); const n = tidy(); if (n) changed(); else undoS.pop(); log("", n ? `نحّيت ${n} مقاطع صغار برشا.` : "ما ثمّا حتى مقطع صغير برشا، الفيديو نظيف."); }
  if (k.startsWith("at:")) seek(clamp(+k.slice(3), 0, total())); if (k === "fillmusic") edit(() => fitMusic(P, total, media, uid)); if (k === "fillscreen") { const l = P.clips.filter(c => !fills(c)); if (l.length) edit(() => l.forEach(c => { c.fit = "fill"; })); else log("", "الفيديو يعبّي الشاشة من قبل."); }
  if (k === "key") { closeAi(); if (!sel || !Keys.can(find(sel)?.k, find(sel)?.x)) { sel = at(T)?.c.id || null; panel = null; changed(); } $("kf").click(); } if (k === "samecolour") { const c = at(T)?.c; if (c && P.clips.length > 1) { edit(() => { for (const x of P.clips) if (x !== c) { x.look = c.look; for (const q of ["adj", "lut"]) c[q] ? x[q] = { ...c[q] } : delete x[q]; } }); log("", `حطّيت ألوان المقطع ${P.clips.indexOf(c) + 1} على الكل.`); } else log("", "عندك مقطع واحد برك."); }
  if (k === "lut") { closeAi(); sel = at(T)?.c.id || P.clips[0]?.id || null; group = "shape"; panel = "adj"; tools(); lanes(); [...document.querySelectorAll("#opt button")].find(b => /LUT/.test(b.textContent))?.click(); } if (k === "srtout") { if (!P.texts.some(x => !x.off)) log("", "ما ثمّا حتى كتابة في الفيديو. قلّي «اكتب الكلام» ومبعد نخرّجها في ملف."); else await srtOut(); } if (k === "srtin") { closeAi(); Pro.file(".srt,.vtt,text/plain", srtIn); }
  if (k === "brandpage") { closeAi(); Pro.brandPage(proD); } if (k === "brand") log("", await Pro.dressIn(proD)); if (k === "zone1" || k === "zone0") { closeAi(); Pro.zone(k === "zone1"); } if (k === "wide" || k === "narrow" || k === "whole") stretch(k === "whole" ? Band.fitted(total(), $("scroll").clientWidth) : PX * (k === "wide" ? 2 : .5)); if (k === "backpic") pickBack([at(T)?.c || P.clips[0]]);
  if (k === "text") { if (P.clips.length) { closeAi(); addText(); } } if (k === "words") { const x = P.texts.find(x => T >= x.at && T < x.at + x.d) || P.texts[0]; if (x) { closeAi(); sel = x.id; panel = "words"; changed(); } }
}
// the full look and listen. ⚡ «both»: one agent listens while another looks, so it takes half the time
async function watching2(text, how, sil, snd) {
  ag.log("المخرج", how === "ears" ? "نسمعو..." : how === "eyes" ? "نتفرّجو..." : "نتفرّجو ونسمعو..."); ag.wait(true, () => quit?.abort()); const signal = quit?.signal;
  const d = total(), n = clamp(Math.ceil(d / 1.5), 2, 16), ts = [...Array(n)].map((_, i) => +((i + .5) * d / n).toFixed(2)), pics = []; if (how !== "ears" || !snd) for (const t of ts) pics.push(await shot(t)); const p = slim(describe(sil));
  const whole = async () => { if (!pics.length) for (const t of ts) pics.push(await shot(t)); return S.plan(text, p, pics, ts, snd, { signal }); };
  if (how === "whole" || (how !== "eyes" && !snd)) return whole();
  const got = await Promise.allSettled([how !== "eyes" && S.plan(text, p, [], [], snd, { who: "ears", signal }), how !== "ears" && S.plan(text, p, pics, ts, null, { who: "eyes", signal })]), ok = got.map(g => g.value).filter(Boolean);
  if (signal?.aborted) throw new Error("بطّلنا"); if (!ok.length || !ok.some(g => g.ops.length)) return whole(); return { say: ok.map(g => g.say).filter(Boolean).join(" "), ops: ok.flatMap(g => g.ops) };
}
const r2 = v => Math.round(v * 100) / 100;
const posed = (x, k) => ({ ...(Keys.has(x) && { keys: x.kf.length }), ...(k === "clip" ? x.fr && { pose: x.fr } : { ...(x.rot && { rot: x.rot }), ...(x.op != null && { clear: x.op }), ...(x.bl && { blend: x.bl }) }) });
// 9.5 what was heard word by word is told to the agents with its real seconds, sentence by sentence
const exact = s => { const l = P.clips.length ? Speech.phrases(Speech.words(P, media)) : []; if (l.length < 2) return s; const near = [...l].sort((a, b) => Math.abs(a.a - T) - Math.abs(b.a - T)).slice(0, 36).sort((a, b) => a.a - b.a); return { about: [], shots: [], best: [], weak: [], ...s, said: near.map(p => ({ t: r2(p.a), e: r2(p.b), text: p.t.slice(0, 150) })) }; };
function describe(sil) { const st = starts(); return { cursor: r2(T), skills: known.map(s => ({ id: s.id, name: s.n })), v: 90, made: Forge.mine().slice(0, 14).map(x => ({ id: x.id, name: x.n, ...(x.pass && { pass: 1 }) })), seen: exact(seen(P, media, starts, T)), memory: Mem.told(), focus: focus().slice(0, 5).map(f => ({ what: f.what, name: f.n, ids: f.ids.slice(0, 4), added: !!f.add })), done: (P.asks || []).slice(-6).map(a => `${String(a.t).slice(0, 120)} => ${(a.did || "").slice(0, 100)}`), moves: Ent.liked().slice(0, 14).map(m => m.n), sel, ...(dxNow.length && { wrong: dxNow.slice(0, 6).map(x => x.en) }), effects: P.over.filter(x => x.fx).map(x => ({ id: x.id, t: r2(x.at), d: r2(x.d), kind: x.fx, s: x.s, ...(FX[x.fx]?.made && { name: FX[x.fx].n }) })), dur: r2(total()), ratio: P.ratio, ...(P.out && { out: P.out }), clips: P.clips.map((c, i) => ({ id: c.id, type: media.get(c.m).kind, start: r2(st[i]), len: r2(len(c)), look: c.look, zoom: c.zoom, ...(c.live && { live: { cam: c.live.cam, a: c.live.a, ...Object.fromEntries(Object.entries(c.live.n || {}).filter(([, v]) => v)) } }), trans: c.trans, speed: c.speed, vol: c.vol, ...(c.bg && { bg: c.bg.k }), ...(c.wear && { wear: c.wear.k }), ...(c.track && { track: true }), ...(c.steady && { steady: true }), ...(c.curve && { curve: c.curve.k }), ...(c.rot && { rot: c.rot }), ...(c.flip && { flip: true }), ...(c.tone && { voice: c.tone }), ...(c.key && { key: true }), ...(c.adj && { adj: c.adj }), ...(c.fi && { fade_in: c.fi }), ...(c.fade && { fade_out: c.fade }), ...posed(c, "clip") })), audio: P.audio.map(a => ({ id: a.id, name: media.get(a.m)?.name || "", start: r2(a.at), len: r2(a.out - a.in), vol: a.vol, music: !!a.music, ...(a.fx && { fx: true }), ...(a.tone && { voice: a.tone }) })), motions: P.over.filter(x => x.mg).map(x => ({ id: x.id, kind: x.mg, t: r2(x.at), d: r2(x.d), ...(x.text && { text: x.text }), ...(x.name && { name: x.name }), ...(x.items && { items: x.items }), ...posed(x, "over") })), designs: designs().slice(0, 6).map(q => q.name), stickers: P.over.filter(x => x.e).map(x => ({ id: x.id, t: r2(x.at), d: r2(x.d), e: x.e, s: x.s, ...posed(x, "over") })), photos: P.over.filter(x => x.m && !x.mg).map(x => ({ id: x.id, t: r2(x.at), d: r2(x.d), s: x.s, ...(isPip(x) && { video: true, vol: x.vol ?? 1 }), ...(x.half && { half: x.half }), ...(x.full && { full: true }), ...(x.shape && { shape: x.shape }), ...(x.cut && { cut: true }), ...(x.key && { key: true }), ...posed(x, "over"), name: media.get(x.m)?.name || "" })), texts: P.texts.filter(x => !x.off).map(x => ({ id: x.id, ...(x.cap && { cap: true }), t: r2(x.at), d: r2(x.d), text: x.text, pos: x.pos, size: x.size || 1, style: x.style, ...(x.color && { color: x.color }), ...(x.behind && { behind: true }), ...posed(x, "text") })), silences: sil && sil.map(s => s.map(r2)) }; }
// what goes to the server: a long video has a hundred captions, and the agents only need those around the cursor
const slim = p => { if (JSON.stringify(p).length > 21000) p = { ...p, done: p.done?.slice(-2), memory: p.memory?.slice(0, 8), seen: p.seen && { ...p.seen, shots: p.seen.shots.slice(0, 10), said: p.seen.said.slice(0, 8) } }; const c = p.texts.filter(x => x.cap); if (c.length < 13) return p; const near = [...c].sort((a, b) => Math.abs(a.t - p.cursor) - Math.abs(b.t - p.cursor)).slice(0, 8); return { ...p, captions: c.length, texts: p.texts.filter(x => !x.cap || near.includes(x)) }; };
function byHand(text, sil) {                    // no Gemini: what the phone can decide from measures alone
  const pro = /محترف|سريع|مشوق|مشوّق|منتج/.test(text), ops = []; if (pro || /سكوت|سكات/.test(text)) quiets(sil).forEach(([a, b]) => total() - (b - a) > 0.5 && ops.push({ op: "cut", a, b, why: "سكوت" }));
  if (pro) P.clips.forEach((c, i) => ops.push({ op: "zoom", clip: c.id, kind: i % 2 ? "out" : "in", why: "حركة خفيفة" })); if (pro) ops.push({ op: "look", clip: "all", look: "cinema", why: "لون واحد" }); if (pro && /موسيقى|موزيك|مزيك/.test(text)) ops.push({ op: "music", kind: "calm", why: "موسيقى هادية" }); return { say: ops.length ? "عملنا اللي نجّمنا بلا Gemini." : "", ops };
}
// a ready recipe (library/skills.json) -> edits
async function recipe(k) {
  const all = known.length ? known : await Lib.skills(), s = all.find(x => x.id === k); if (!s) return []; if (!s.steps) { const { sil, snd } = await hear(); return (await watching2(s.ask, "whole", sil, snd)).ops; }
  const out = [], d = total(), cuts = starts().slice(1), place = (st, dd) => st.at === "cuts" ? cuts : st.at === "end" ? [Math.max(0, d - dd)] : [0];
  for (const st of s.steps) {
    if (st.op === "quiet") { for (const [a, b] of quiets((await hear()).sil)) if (d - (b - a) > 1) out.push({ op: "cut", a, b, why: "سكوت" }); }
    else if (st.op === "look") out.push({ ...st, clip: "all", why: LOOKS[st.look][0] });
    else if (st.op === "zoom") P.clips.forEach((c, i) => out.push({ op: "zoom", clip: c.id, kind: st.kinds[i % st.kinds.length], why: "حركة كاميرا" }));
    else if (st.op === "trans") P.clips.forEach((c, i) => i && out.push({ op: "trans", clip: c.id, kind: st.kinds[i % st.kinds.length], why: "دخلة" }));
    else if (st.op === "music") out.push({ ...st, why: MUSIC[st.kind][0] }); else if (st.op === "beat") out.push({ ...st, why: "على الإيقاع" });
    else for (const t of place(st, st.d || 3)) out.push({ ...st, t, d: st.at === "all" ? d : Math.min(st.d || FX[st.kind]?.d || 3, d - t), why: st.op === "fx" ? FX[st.kind].n : st.op === "sfx" ? SFX[st.kind] : "" });
  }
  return out;
}
// 🧍🎚️ 4.7 the person, the face and the voice: worked on by the phone. l: the clips or sounds to change
async function work(label, f) { if (busy || !need()) return; stop(); busy = true; const s = JSON.stringify(P); live({ t: label, p: 0, cancel: () => { work.off = true; } }); work.off = false; try { const said = await f(); if (JSON.stringify(P) !== s) { undoS.push(s); redoS.length = 0; } if (said) toast(said); } catch (e) { P = JSON.parse(s); toast(e.cancelled ? "بطّلنا" : e.message || String(e)); } finally { busy = false; live(null); changed(); } }
const go = p => { if (work.off) { work.off = false; throw Object.assign(new Error("بطّلنا"), { cancelled: true }); } if (!$("live").classList.contains("hide")) live({ p }); };
// 🌊 8.0 a photo moves like a film. The server says once how near things are in it; when it can't, the phone's own eye does, more roughly, and the server is asked again another time
const livePics = () => P.clips.filter(c => !c.wall && media.get(c.m)?.kind === "image");
async function eyes(m) {
  if (m.lib && !m.al) try { if (await deepen(m, m.lib)) return await Alive.open(m.al); } catch (e) { console.warn(e); }
  if (m.al && !m.al.bad && (!m.al.rough || Date.now() - (m.al.at || 0) < 6e5)) { try { return await Alive.open(m.al); } catch {} } let al = null, why = null;
  try { if (S.late("8.0") || !navigator.onLine || !(await S.ensureId())) throw Object.assign(new Error("old"), { status: 404 }); al = Alive.unpack(await S.alive(await Alive.packed(m.img))); await Alive.open(al); } catch (e) { why = e; al = null; if (e.cancelled) throw e; }
  if (!al) { let me = null; try { await Who.load(); const k = Math.min(1, 640 / Math.max(m.w, m.h)), p = Who.person(m.img, Math.round(m.w * k), Math.round(m.h * k), "al" + m.id, 0, false, true); if (p) { me = document.createElement("canvas"); me.width = p.width; me.height = p.height; me.getContext("2d").drawImage(p, 0, 0); } } catch {} al = await Alive.guess(m.img, me); al.at = Date.now(); if (why) al.why = why.status === 429 ? "day" : why.status === 503 ? "wait" : why.status === 404 ? "old" : "net"; await Alive.open(al); }
  m.al = al; Alive.forget(m.id); await keepMedia(m); return al;
}
// 9.2 the app's own photos have their depth beside them: nobody is asked
async function deepen(m, id) { const r = await fetch(`library/deep/${id.replace(/\.\w+$/, "")}.json`, { signal: AbortSignal.timeout(15000) }); if (!r.ok) return null; m.al = await Alive.own(await r.json(), m.img); m.al.at = Date.now(); Alive.forget(m.id); await keepMedia(m); return m.al; }
const and = l => l.length < 2 ? l.join("") : l.slice(0, -1).join("، ") + " و" + l.at(-1);
async function setLive(l, o = {}) {
  l = l.filter(c => !c.wall && media.get(c.m)?.kind === "image"); if (!l.length) throw new Error("هذي تخدم على التصاور. زيد تصويرة ونحرّكهالك."); if (o.cam === "none") { for (const c of l) { if (c.live) Alive.learn(media.get(c.m).al, c.live, -.6); delete c.live; } return "وقّفت حركة التصويرة."; } if (!Alive.can()) { for (const c of l) c.zoom = "in"; return "التلفون هذا ما يعطينيش العمق، حطّيت الكاميرا تقرّب بالشويّة."; }
  let al, v, t, miss = []; for (const c of l) {
    const m = media.get(c.m); al = await eyes(m); const was = c.live, last = P.clips[P.clips.indexOf(c) - 1]?.live?.cam, set = o.on || o.off || o.k, b = Alive.best(al, o.cam === "other" ? [was?.cam, ...(was?.no || [])] : !was && last && l.length > 1 ? [last] : []);
    v = was && (set || o.cam && !/^(auto|other)$/.test(o.cam)) ? { ...JSON.parse(JSON.stringify(was)) } : { ...(was?.hand && { hand: was.hand }), ...(was?.n && { n: was.n }), ...b, ...(o.on && !was && { cam: "still" }) }; if (o.on && !was) v.cam = al.kind === "person" ? "float" : b.cam; if (o.cam && !/^(auto|other)$/.test(o.cam) && Alive.CAMS[o.cam]) { v.cam = o.cam; v.a = v.asked ?? b.a; if (was && was.cam !== o.cam) { Alive.learn(al, was, -.4); } Alive.learn(al, v, .5); } if (o.back != null) v.back = !!o.back; if (o.cam === "other") { Alive.learn(al, was, -.5); v.no = [...(was?.no || []), was?.cam].filter(Boolean).slice(-6); }
    if (o.k) v.asked = clamp((v.asked ?? v.a) * (o.k === "more" ? 1.45 : .65), .2, 2.4); if (o.a) v.asked = clamp(o.a, .2, 2.4); if (v.asked) v.a = v.asked;
    for (const k of o.on || []) { if (!Alive.LIFE[k]) continue; if (k !== "fog" && k !== "focus" && !AliveDesk.moves(al, k)) { if ((al.can?.[k] || 0) < .0008) { miss.push(k); continue; } } v.n = { ...v.n, [k]: k === "focus" ? .8 : 1 }; } for (const k of o.off || []) if (Alive.LIFE[k]) v.n = { ...v.n, [k]: 0 };
    t = Alive.tune(al, v, len(c)); v.a = t.a; c.live = v;
  }
  const run = ["water", "sky", "plant", "fire", "lamp"].filter(k => AliveDesk.on(al, v, k)), many = l.length > 1, said = [many ? `حرّكت ${l.length} تصاور، كل وحدة وكاميرا تليق بيها.` : o.off ? `وقّفت ${and(o.off.map(k => Alive.LIFE[k]))}.` : `الكاميرا ${{ dive: "تعمل دوخة السينما", hand: "كأنّها في اليد", push: "تقرّب", pull: "تبعد", slide: "تمشي بالجنب", orbit: "تدور حولها" }[v.cam] || Alive.CAMS[v.cam]}${run.length ? `، و${and(run.map(k => Alive.LIFE[k]))} ${run.length > 1 ? "يتحرّكو" : /^(water|sky|plant)$/.test(run[0]) ? "يتحرّك" : run[0] === "fire" ? "تشعل" : "تلمع"}` : ""}.`];
  if (o.k === "more" && t.why && t.why !== "more" && t.a < (v.asked || 9)) said.push("هذي أقوى حركة بلا ما تتشوّه التصويرة."); else if (t.why === "face") said.push("خلّيتها خفيفة باش الوجه يقعد كيما هو."); if (miss.length) { said.push(`ما لقيتش ${and(miss.map(k => Alive.LIFE[k]))} في التصويرة وحدي: اضغط عليها، «الحركة»، «ارسم بصبعك» وورّيني وين.`); if (!many) sel = l[0].id; if (miss.length === (o.on || []).length && !o.cam) throw new Error(said.at(-1)); }
  if (al.rough) said.push(al.why === "old" ? "(خدمتها بالتلفون برك. السرفار يلزمو آخر نسخة باش يعطيك العمق الحقيقي.)" : al.why === "day" ? "(كمّلت تصاور السرفار متاع اليوم، خدمتها بالتلفون.)" : "(السرفار ما جاوبش، خدمتها بالتلفون برك. عاود «حرّكها» بعد شويّة تولّي أحسن.)"); return said.join(" ");
}
const bringAlive = x => work("نشوفو العمق في التصويرة", async () => { const s = await setLive([x], { cam: "auto" }); sel = x.id; panel = "live"; glance(starts()[P.clips.indexOf(x)], Math.min(4, len(x))); return s; });
// from the home page: photos chosen, and they already move
async function liveFrom(files) { const got = await pickMain(files); if (!got?.length) return; const l = P.clips.filter(c => got.some(m => m.id === c.m)); await work(l.length > 1 ? "نحرّكو التصاور" : "نشوفو العمق في التصويرة", async () => { if (l.length > 1) l.forEach((c, i) => { if (i) c.trans = "mix"; }); const s = await setLive(l, { cam: "auto" }); if (l.length === 1) { sel = l[0].id; panel = "live"; } glance(0, l.length > 1 ? Math.min(12, total()) : 4); return s; }); }
const again1 = x => { const i = P.clips.indexOf(x); if (i >= 0) glance(starts()[i], Math.min(4, len(x))); };
function aliveDesk(x) {
  const al = media.get(x.m).al, fresh = () => { x.live.a = Alive.tune(al, { ...x.live, a: x.live.asked ?? x.live.a }, len(x)).a; };
  return {
    pick: cam => { if (cam === x.live.cam) return again1(x); edit(() => { Alive.learn(al, x.live, -.4); x.live = { ...x.live, cam, a: x.live.asked ?? Alive.best(al).a }; fresh(); Alive.learn(al, x.live, .6); }); again1(x); }, set: v => { edit(() => { x.live = { ...x.live, ...v }; }); again1(x); }, mark: () => mark(),
    size: (v, end) => { x.live = { ...x.live, asked: v, a: v }; fresh(); if (!playing) paint(); if (end) { save(); if (x.live.a < v - .06) toast("هذي أقوى حركة بلا ما تتشوّه التصويرة"); again1(x); } }, other: () => work("حركة أخرى", async () => { const s = await setLive([x], { cam: "other" }); again1(x); return s; }),
    like: yes => { Alive.learn(al, x.live, yes ? 1 : -1); if (yes) return toast(`تعلّمتها: نعاودها في ${{ person: "تصاور الناس", sea: "تصاور البحر", pet: "تصاور الحيوانات", food: "تصاور الماكلة", night: "تصاور الليل", city: "تصاور المدينة", nature: "تصاور الطبيعة", sky: "تصاور السماء", fire: "تصاور النار", fall: "تصاور الشلّال", inside: "تصاور الدار" }[al.kind] || "التصاور كيفها"}`); work("نبدّلوها", async () => { const s = await setLive([x], { cam: "other" }); again1(x); return s; }); },
    paint: () => { stop(); AliveDesk.paint({ m: media.get(x.m), live: x.live, l: Math.max(3, len(x)), done: l => { edit(() => { x.live = { ...x.live, ...(l.length ? { hand: { k: uid(), l } } : { hand: undefined }) }; }); again1(x); } }); }, off: () => { edit(() => { Alive.learn(al, x.live, -.5); delete x.live; panel = null; }); },
  };
}
async function setBack(l, k, m) { if (k !== "none" && l.some(c => !c.key)) { await Who.load(); if (l.some(c => media.get(c.m).kind === "image")) await Who.loadWear().catch(() => {}); } for (const c of l) k === "none" ? delete c.bg : c.bg = { k, ...(m && { m }) }; return k === "none" ? "رجّعت الخلفية الأصلية." : `الخلفية ولّات ${Who.BACK[k]}.`; }
function pickBack(l, first) { const i = document.createElement("input"); i.type = "file"; i.accept = "image/*"; i.onchange = () => i.files[0] && work("نبدّلو الخلفية", async () => { const m = await addMedia(i.files[0], "خلفية"); if (first) await setWear(l, first.kind, first.all); await setBack(l, "photo", m.id); return first ? "بدّلت المريول والخلفية." : "بدّلت الخلفية."; }); i.click(); }
// the camera keeps the face in the middle; the path is found once for each file and kept with it
async function track(l, on = true, near = false) {
  if (!on) { l.forEach(c => delete c.track); return "الكاميرا ما عادش تتبّع."; } const M = await import("../lib/mediabunny.js"); let n = 0;
  for (const [i, m] of [...new Set(l.map(c => media.get(c.m)))].entries()) {
    const mine = l.filter(c => c.m === m.id), a = Math.min(...P.clips.filter(c => c.m === m.id).map(c => c.in)), b = Math.max(...P.clips.filter(c => c.m === m.id).map(c => c.out)), all = new Set(l.map(c => c.m)).size;
    if (!m.face?.length || !m.faceTo || m.kind === "video" && (m.faceTo[0] > a + .3 || m.faceTo[1] < b - .3)) {
      const step = Math.max(.2, (b - a) / 600), ts = m.kind === "image" ? [0] : [...Array(Math.max(1, Math.floor((b - a) / step)))].map((_, k) => a + (k + .5) * step);
      m.face = await Who.facePath(m.kind === "image" ? [m.img] : pictures(M, m, ts, { width: Math.round(Math.min(m.w, 640 * Math.max(1, m.w / m.h))) }), ts, p => go((i + p) / all)); m.faceTo = [a, b]; m.faceS = [...m.face.map(q => q[3])].sort((p, q) => p - q)[m.face.length >> 1] || .2; await keepMedia(m);
    }
    if (m.face.length) mine.forEach(c => { c.track = near ? "near" : true; n++; });
  }
  if (!n) throw new Error("ما لقيتش وجه واضح في الفيديو."); return near ? "الكاميرا قربت للوجه وتتبّعو." : "الكاميرا تتبّع الوجه توّا.";
}
// 🎥 8.0 what a shaking hand filmed is held still; the road of the camera is measured once for each file and kept with it
async function steady(l, on = true) {
  l = l.filter(c => !c.wall && media.get(c.m)?.kind === "video"); if (!l.length) throw new Error("التثبيت يخدم على الفيديوات. زيد فيديو ونثبّتو."); if (!on) { l.forEach(c => delete c.steady); return "رجّعت حركة الكاميرا كيما كانت."; } const M = await import("../lib/mediabunny.js"); let n = 0, was = 0, left = 0, ok = 0; const files = [...new Set(l.map(c => c.m))];
  for (const [i, id] of files.entries()) {
    const m = media.get(id), own = P.clips.filter(c => c.m === id), a = Math.max(0, Math.min(...own.map(c => c.in))), b = Math.min(m.dur || 1e9, Math.max(...own.map(c => c.out)));
    if (!m.sh?.t || m.sh.t[0] > a + .2 || m.sh.t.at(-1) < b - .3) { const st = Math.max(1 / 30, (b - a) / 2400), ts = [...Array(Math.max(2, Math.floor((b - a) / st)))].map((_, k) => a + k * st), sh = await Steady.measure(pictures(M, m, ts, { width: Math.round(200 * Math.max(1, m.w / m.h)) }), ts, p => go((i + p) / files.length)); if (!sh) continue; m.sh = sh; await keepMedia(m); }
    if (Steady.calm(m.sh)) { ok++; continue; } l.filter(c => c.m === id).forEach(c => { c.steady = true; n++; }); was += m.sh.was; left += m.sh.left;
  }
  if (!n) return ok ? "شفتو صورة بصورة: الفيديو ثابت من قبل، ما فيهش رعشة." : "الفيديو قصير برشا باش نثبّتوه."; const much = Math.min(90, Math.round((1 - left / was) * 100)); return `ثبّتت الفيديو${n > 1 ? "وات" : ""}: نحّيت تقريب ${much}% من الرعشة. قرّبت الصورة شويّة باش الحواشي ما يبانوش.`;
}
// the sound of a file worked on once (cleaned, another voice) and kept beside it; the file itself never changes
async function setTone(l, k) {
  for (const [i, x] of l.entries()) {
    const own = x.m0 || x.m, was = x.tone?.split("+") || [], keys = k === "none" ? [] : k === "clean" ? ["clean", ...was.filter(q => q !== "clean")] : [...was.filter(q => q === "clean"), k], key = keys.join("+"), clip = "speed" in x; if ((x.tone || "") === key) continue;
    if (!key) { delete x.tone; if (clip) delete x.snd; else { x.m = own; delete x.m0; } continue; }
    let m = [...media.values()].find(q => q.from === own && q.tone === key);
    if (!m) { const src = media.get(own), b = await decode(src).catch(() => null); if (!b || src.mute) throw new Error("ما ثمّا حتى صوت في المقطع هذا."); let d = b.getChannelData(0); if (b.numberOfChannels > 1) { const r = b.getChannelData(1); d = d.map((v, i) => (v + r[i]) / 2); } else d = d.slice();
      for (const [q, w] of keys.entries()) d = await voice(d, b.sampleRate, w, p => go((i + (q + p) / keys.length) / l.length)); m = await addMedia(encodeWav(d, b.sampleRate), src.name, { from: own, tone: key }); }
    x.tone = key; if (clip) x.snd = m.id; else { x.m0 = own; x.m = m.id; }
  }
  return k === "none" ? "رجّعت الصوت الأصلي." : k === "clean" ? "نظّفت الصوت: التشويش نقص والكلام ولّى أوضح." : `الصوت ولّى ${VOICES[k]}.`;
}
// words behind somebody are big and high, so the head covers only a part of them
function behind(l, on) { for (const x of l) { on ? x.behind = true : delete x.behind; if (on && x.text != null && x.py == null) { x.pos = "top"; x.size = Math.max(x.size || 1, 1.7); } } if (on) Who.load().catch(e => toast(e.message)); }
// ✨ 4.7 the whole edit at once: silence out, clean voice, camera on the face, colours, music and the words. What the person kept last time is what it uses
const habit = () => { try { return JSON.parse(localStorage.getItem("studio_style")) || {}; } catch { return {}; } };
function remember() {                            // after each finished video; a copied one keeps its own look, that is not the person's taste
  if (P.copy) return;
  const most = l => { const n = {}; l.filter(Boolean).forEach(v => n[v] = (n[v] || 0) + 1); return Object.entries(n).sort((a, b) => b[1] - a[1])[0]?.[0]; }, c = P.texts.find(x => x.cap && !x.off), m = P.audio.find(a => a.music && a.kind);
  const s = { ...habit(), look: most(P.clips.map(c => c.look)), trans: most(P.clips.slice(1).map(c => c.trans)), zoom: P.clips.every(c => c.track) ? habit().zoom : P.clips.some(c => c.zoom !== "none" && !c.track), n: (habit().n || 0) + 1, ...(m && { music: m.kind }), ...(c && { cap: { pos: c.pos, style: c.style, anim: c.anim, size: c.size, px: c.px, py: c.py } }) }; try { localStorage.setItem("studio_style", JSON.stringify(s)); } catch {}
}
async function auto(to = "") {
  const h = { ...habit(), ...(p => ({ ...(p.music && { music: p.music }), ...(p.look && { look: p.look }), ...(p.no.includes("zoom") && { zoom: false }) }))(Mem.prefs()) }, d = total(), out = [], sp = talks().length, [W, H] = RATIOS[P.ratio]; if (sp) { const q = quiets((await hear()).sil), cut = q.reduce((t, [a, b]) => t + b - a, 0); if (cut < d * .6) q.forEach(([a, b]) => out.push({ op: "cut", a, b, why: "سكوت" })); }
  for (const x of talks()) if (!x.tone) out.push({ op: "clean", id: x.id }); out.push({ op: "look", clip: "all", look: h.look || "cinema", why: LOOKS[h.look || "cinema"][0] });
  const wide = P.clips.filter(c => { const [w, h] = size(c), a = Math.max(W / w, H / h) / Math.min(W / w, H / h); return a > 1.4 && !c.fit && !c.track; }); for (const c of wide) out.push({ op: "track", clip: c.id, soft: true });
  P.clips.forEach((c, i) => { if (h.zoom !== false && !wide.includes(c)) out.push({ op: "zoom", clip: c.id, kind: i % 2 ? "out" : "in", why: "حركة خفيفة" }); if (i && c.m !== P.clips[i - 1].m) out.push({ op: "trans", clip: c.id, kind: h.trans && h.trans !== "none" ? h.trans : "zoom", why: "دخلة" }); });
  if (!P.audio.some(a => a.music)) out.push({ op: "music", kind: h.music || (sp ? "calm" : "hype"), why: "موسيقى" }); if (!P.clips.some(c => c.adj)) out.unshift({ op: "adjust", clip: "all", auto: 1, why: "الألوان" }); if (sp) out.push({ op: "captions", to }); return out;
}
// the picture stops for a moment; what comes after waits
async function freeze(t, d = 2) {
  const h = at(t), m = h && media.get(h.c.m); if (!m) return; if (m.kind === "image") { h.c.out += d; return "طوّلت التصويرة."; } const s = Pace.sec(h.c, h.x), M = await import("../lib/mediabunny.js"); let f = null; for await (const x of pictures(M, m, [s])) f = x; if (!f) throw new Error("ما نجّمتش ناخو اللقطة.");
  const c = document.createElement("canvas"); c.width = m.w; c.height = m.h; c.getContext("2d").drawImage(f, 0, 0, m.w, m.h); const im = await addMedia(await new Promise(r => c.toBlob(r, "image/jpeg", .93)), "لقطة"), cut = splitAt(t), i = P.clips.indexOf(h.c), t2 = cut ? t : h.x > h.l / 2 ? h.s + h.l : h.s, { look, adj, bg, rot, flip, lut, key } = h.c, fr = Keys.has(h.c) ? Keys.at(h.c, "clip", s) : h.c.fr;
  P.clips.splice(t2 > h.s ? i + 1 : i, 0, { ...clipOf(im), out: d, zoom: "none", look, ...(adj && { adj }), ...(bg && { bg }), ...(rot && { rot }), ...(flip && { flip }), ...(lut && { lut }), ...(key && { key }), ...(fr && { fr }) }); for (const k of ["texts", "over"]) for (const x of P[k]) if (!x.src) x.at >= t2 - .01 ? x.at += d : x.fx && x.at + x.d > total() - d - .1 && (x.d += d); for (const a of P.audio) if (!a.music && a.at >= t2 - .01) a.at += d; return `جمّدت اللقطة ${d} ثواني.`;
}
// the clip runs from its end to its beginning: its pictures are kept small, then written the other way round. Asked again, it is as before
async function reverse(c) {
  if (c.rev0) { Keys.mirror(c, c.rev0.out); Object.assign(c, c.rev0); delete c.rev0; return "رجّعتو يمشي عادي."; } const m = media.get(c.m); if (m.kind !== "video") throw new Error("هذي تصويرة، ما تنجّمش تمشي لتالي."); if (c.out - c.in > 20) throw new Error("نجّم نقلب 20 ثانية بالأكثر. قصّ المقطع قبل.");
  const M = await import("../lib/mediabunny.js"), n = Math.max(2, Math.round((c.out - c.in) * FPS)), ts = [...Array(n)].map((_, i) => c.in + (i + .5) / FPS), z = Math.min(1, 1280 / Math.max(m.w, m.h)), W = Math.round(m.w * z / 2) * 2, H = Math.round(m.h * z / 2) * 2, k = document.createElement("canvas"), g = k.getContext("2d", { alpha: false }), l = []; k.width = W; k.height = H;
  for await (const f of pictures(M, m, ts)) { if (f) { g.drawImage(f, 0, 0, W, H); l.push(await new Promise(r => k.toBlob(r, "image/jpeg", .9))); } else if (l.length) l.push(l.at(-1)); go(l.length / n / 2); }
  const rate = Math.round(W * H * FPS * .14), codec = await M.getFirstEncodableVideoCodec(["avc", "hevc", "vp9", "vp8"], { width: W, height: H, bitrate: rate }), out = new M.Output({ format: new M.Mp4OutputFormat({ fastStart: "in-memory" }), target: new M.BufferTarget() }), vs = new M.CanvasSource(k, { codec, bitrate: rate }); out.addVideoTrack(vs, { frameRate: FPS }); await out.start();
  for (let i = 0; i < l.length; i++) { const b = await createImageBitmap(l[l.length - 1 - i]); g.drawImage(b, 0, 0); b.close(); await vs.add(i / FPS, 1 / FPS); go(.5 + i / l.length / 2); } vs.close(); await out.finalize();
  const r = await addMedia(new Blob([out.target.buffer], { type: "video/mp4" }), "بالمقلوب"), keep = { m: c.m, in: c.in, out: c.out, ...(c.snd && { snd: c.snd, tone: c.tone }), ...(c.track && { track: c.track }) }; delete c.snd; delete c.tone; delete c.track; Keys.mirror(c, c.out); Object.assign(c, { m: r.id, in: 0, out: Math.min(r.dur, l.length / FPS), rev0: keep }); return "الفيديو يمشي لتالي توّا، بلا صوت.";
}
const talks = () => [...P.clips.filter(c => media.get(c.m).kind === "video" && !media.get(c.m).mute && c.vol), ...P.audio.filter(a => !a.music && !a.fx)];
// ✍️ 4.6 what is said, written with the time of each word. The server hears it (Gemini writes the words, the open model times them)
const TO = { fr: "الفرنسية", en: "الإنقليزية", ar: "العربية", tn: "التونسي", it: "الطليانية", de: "الألمانية", es: "الإسبانية", tr: "التركية" };
// 🗣️ the texts are read aloud, each at its own time; one that is longer than its text keeps the text on, and a photo at the end waits for it
async function readOut(l, text, t) {
  l = [...l].sort((a, b) => a.at - b.at); if (!l.length && !text) return "ما ثمّا حتى كتابة نقراوها. اكتب حاجة قبل."; let end = 0, n = 0;
  for (const x of l.length ? l : [null]) {
    const say = x ? x.text : text, b = await S.say(say), m = await addMedia(b, "🗣️ " + say.slice(0, 24), { say }); if (x) P.audio = P.audio.filter(a => a.of !== x.id); const at = Math.max(x ? x.at : t ?? T, end ? end + .15 : 0);
    if (x && !x.cap && !x.src) { x.at = at; x.d = Math.max(x.d, m.dur + .1); } P.audio.push({ id: uid(), m: m.id, at, in: 0, out: m.dur, vol: 1, ...(x && { of: x.id }) }); end = at + m.dur; n++; go(n / Math.max(1, l.length));
  }
  const last = P.clips.at(-1), more = end + .3 - total(); if (more > 0 && last && media.get(last.m).kind === "image") last.out += more * (last.speed || 1); return `${n > 1 ? `قريت ${n} كتابات` : "قريتها"} بصوت.${more > 0 && last && media.get(last.m).kind !== "image" ? " الصوت أطول من الفيديو، قصّر الكتابة ولا زيد تصويرة في اللخر." : ""}`;
}
async function putWords(to = "", how = {}) {
  const d = Math.min(total(), 600); let got = null;
  if (!to && !Speech.missing(P, media).length) { Speech.fromCaptions(P, media); const l = Speech.words(P, media); if (l.length) got = Speech.lines(l).filter(x => x.w.length); }      // 9.5 already heard: written at once, and exactly on what was kept
  if (!got) for (const bg of [false, true]) {                 // the voices first; when there are none, a song put as music has words too
    if (bg && !P.audio.some(a => a.music)) break; const b = await mix(16000, 1, { bg, to: d, raw: true }), v = b.getChannelData(0); let top = 0; for (const s of v) top = Math.max(top, Math.abs(s)); if (top < .006) continue;
    const up = Math.min(8, .9 / top); if (up > 1.1) for (let i = 0; i < v.length; i++) v[i] *= up;                                             // a low voice is sent louder
    const sil = await silences(b), parts = []; for (let a = 0; a < d - .2;) { let e = Math.min(d, a + 55); if (d - e > 1) { const q = sil.filter(([x, y]) => (x + y) / 2 > a + 25 && (x + y) / 2 < e).at(-1); if (q) e = (q[0] + q[1]) / 2; } else e = d; parts.push([a, e]); a = e; }
    const lines = []; for (const [a, e] of parts) { ag.log("الكاتب", `نسمعو ${fmt(a)} - ${fmt(e)}...`); const r = await S.words(encodeWav(v.subarray(Math.round(a * 16000), Math.round(e * 16000)), 16000), to); if (!bg && !to) Speech.store(P, media, r.lines.flatMap(l => l.w).map(([s, z, w]) => [s + a, z + a, w]), a, e); lines.push(...r.lines.map(l => ({ s: l.s + a, e: Math.min(e, l.e + a), w: l.w.map(([s, z, w]) => [s + a, z + a, w]) }))); }
    if (lines.length) { got = lines; break; }
  }
  if (!got) return "سمعت الفيديو وما لقيت حتى كلام فيه."; const old = P.texts.find(x => x.cap), gone = x => x.cap || x.anim === "words" && got.some(l => x.at < l.e && x.at + x.d > l.s);
  const like = old ? { pos: old.pos, style: old.style, anim: old.anim, ...(old.color && { color: old.color }), ...(old.size && { size: old.size }), ...(old.py != null && { px: old.px, py: old.py }) } : { pos: "low", style: "bold", anim: "words", ...JSON.parse(JSON.stringify(habit().cap || {})) }; for (const q of ["pos", "color", "size", "style", "anim"]) if (how[q] != null) { like[q] = how[q]; if (q === "pos") { delete like.px; delete like.py; } }
  P.texts = P.texts.filter(x => !gone(x)); for (const l of got) { const x = { id: uid(), text: l.w.map(w => w[2]).join(" "), at: l.s, d: Math.max(.3, l.e - l.s), cap: true, w: l.w.map(([a, b]) => [a - l.s, b - l.s]), ...like }; tie(x, P, media); P.texts.push(x); }
  stick(P, media); return `${to ? `كتبت ترجمة الكلام ب${TO[to] || to}` : "كتبت الكلام"}: ${got.length} سطر، كل كلمة في وقتها. كان ثمّا كلمة غالطة اضغط «صلّح الكلام».`;
}
const used = {};                                  // what was already found for these words: asking again brings another one
async function putFound(o) {                      // «زيد صوت ... / تصويرة ...»: looked for in the free libraries, then on the timeline
  if (o.lib) {                                    // something of the library, by its own name
    const x = Lib.news()?.items.find(i => i.id === o.lib); if (!x) throw new Error("ما عادش موجودة في المكتبة"); const b = await Lib.grab({ path: "new/" + x.id + "." + { sound: "mp3", photo: "jpg", video: "mp4" }[x.kind], urls: [x.url] }), m = await addMedia(b, x.name), at = o.t ?? T;
    if (x.kind === "video") { const c = clipOf(m); o.id = c.id; P.clips.push(c); } else if (x.kind === "photo") P.over.push({ id: uid(), m: m.id, at: Math.min(at, Math.max(0, total() - .5)), d: 3, x: .5, y: .35, s: .6 }); else P.audio.push(x.cat === "music" ? { id: uid(), m: m.id, at: 0, in: 0, out: Math.min(m.dur, total()), vol: .55, music: true } : { id: uid(), m: m.id, at: Math.min(at, Math.max(0, total() - .3)), in: 0, out: m.dur, vol: .8, fx: true });
    if (x.license && !/^(cc0|pdm|public|pd)/i.test(x.license)) (P.credits ??= []).push({ m: m.id, t: `${x.name} — ${x.author || "?"} (${x.license.replace(/^BY/, "CC BY")})` }); return `زدت «${x.name}» من المكتبة.`;
  }
  const k = o.what + o.q, seen = used[k] ??= []; let credit = null;
  const cite = (name, a) => m => { if (a.license && !/^(cc0|pdm|public|pd)/i.test(a.license)) (P.credits ??= []).push({ m: m.id, t: `${a.title || name} — ${a.by || "?"} (${a.license.replace(/^BY/, "CC BY")})` }); };
  const keep = (b, name, a) => { if (S.isOwner() && b.size < 12e6) S.libraryAdd(b, name, a).then(() => Lib.refresh(true)).catch(() => {}); };      // found once: in the library from now on
  if (o.what === "sound" || o.what === "music") {
    let s = await Lib.pick(o.q, o.what === "music", seen), b; if (s) b = await Lib.grab(s);
    else { const got = await import("./finder.js").then(F => F.look("sound", o.q, seen)).catch(() => null); if (!got) { S.libraryDo("wish", o.q, o.said || "").catch(() => {}); throw new Error(`ما لقيتش صوت «${o.said || o.q}» توّا. ${S.isOwner() ? "كتبتو في القايمة، والمكتبة تلوّج عليه الليلة وحدها." : "جرّب كلمة أخرى."}`); } b = got.blob; s = { path: got.about.id, name: Lib.EN[o.q] || o.said || got.about.title }; credit = cite(s.name, got.about); keep(b, s.name, { ...got.about, tags: o.q }); }
    seen.push(s.path); const m = await addMedia(b, s.name); credit?.(m);
    if (o.what === "music") { P.audio = P.audio.filter(a => !a.music); P.audio.push({ id: o.id = uid(), m: m.id, at: 0, in: 0, out: Math.min(m.dur, total()), vol: .55, music: true }); return `زدت موسيقى «${s.name}».`; }
    P.audio.push({ id: o.id = uid(), m: m.id, at: Math.min(o.t, Math.max(0, total() - .3)), in: 0, out: m.dur, vol: .8, fx: true }); return `زدت صوت «${s.name}».`;
  }
  const own = Lib.pictures(o.q, o.what).find(x => x.by === "auto" && !seen.includes("lib:" + x.id)), ours = async () => { const x = own; if (!x) return null; const b = await Lib.grab({ path: `new/${x.id}.${x.kind === "photo" ? "jpg" : "mp4"}`, urls: [x.url] }); return { blob: b, about: { id: "lib:" + x.id, title: x.name, by: x.author, license: x.license }, ours: true }; };
  let got = null; if (own) got = await ours().catch(() => null); if (!got) { const { look: search } = await import("./finder.js"); try { got = await search(o.what, o.q, seen); } catch { got = await S.find(o.what, o.q, seen); } } S.libraryDo(o.what === "video" ? "watch" : "look", o.q, o.said || "").catch(() => {}); if (!got) throw new Error(`ما لقيتش ${o.what === "video" ? "فيديو" : "تصويرة"} مجانية متاع «${o.q}»`);
  const { blob, about } = got; if (about.id) seen.push(about.id); const m = await addMedia(blob, about.title || o.q); if (!got.ours) keep(blob, o.said || about.title || o.q, { ...about, tags: o.q });
  if (o.as === "clip" || m.kind === "video") { const st = starts(), i = st.findIndex((x, n) => o.t < x + len(P.clips[n]) / 2), c = clipOf(m); c.out = Math.min(m.kind === "image" ? clamp(o.d, 1, 10) : m.dur, clamp(o.d, 2, 12)); if (m.kind === "video") c.vol = 0; o.id = c.id; P.clips.splice(i < 0 ? P.clips.length : i, 0, c); }
  else P.over.push({ id: o.id = uid(), m: m.id, at: Math.min(o.t, Math.max(0, total() - .5)), d: clamp(o.d, 1, 10), x: .5, y: .35, s: .6 });
  cite(o.q, about)(m);
  return `زدت ${o.what === "video" ? "فيديو" : "تصويرة"} «${about.title || o.q}».`;
}
async function placed(o, f, notes) {
  const x = f.x, k = Keys.kind(f.k), can = Keys.can(f.k, x), clip = k === "clip", off = clip ? .5 : 0, u = clip ? Pace.sec(x, clamp(T - starts()[f.i], 0, Math.max(0, len(x) - .001))) : clamp(T - x.at, 0, x.d);
  if (o.op === "fade") { const l = longOf(f) / 2; if (o.in != null) o.in > 0 ? x.fi = clamp(o.in, .1, Math.min(8, l)) : delete x.fi; if (o.d != null) o.d > 0 ? x.fade = clamp(o.d, .1, Math.min(8, Math.max(.5, l))) : delete x.fade; return; }
  if (o.op === "key") { if (o.on === false) { delete x.key; return; } if (clip ? media.get(x.m)?.kind !== "video" && !media.get(x.m)?.img : !x.m) return; notes.push(await keyOf(f, true)); if (o.bg && clip) x.bg = { k: o.bg }; return; }
  if (!can && !(x.cap && o.op === "pose")) return void notes.push("هذي ما تتحرّكش وحدها."); if (o.op === "path") { if (o.kind === "none") Keys.drop(x, k, u); else Keys.path(x, k, o.kind, ...endsOf(f)); return; }
  if (o.op === "keys") { const z = Keys.at(x, k, u), a = clip ? starts()[f.i] : x.at, m = longOf(f); x.kf = []; for (const q of o.l) Keys.put(Object.assign(x, x.kf.length ? {} : { kf: [{ t: -1, ...z }] }), k, clip ? Pace.sec(x, clamp(q.t - a, 0, m - .001)) : clamp(q.t - a, 0, m), { ...(q.x != null && { x: q.x - off }), ...(q.y != null && { y: q.y - off }), ...(q.s != null && { s: z.s * q.s }), ...(q.r != null && { r: q.r }), ...(q.a != null && { a: q.a }) }); x.kf = x.kf.filter(q => q.t >= 0); if (!x.kf.length) delete x.kf; if (o.ease && Keys.EASES[o.ease] && o.ease !== "smooth") x.ke = o.ease; else delete x.ke; if (clip && x.zoom !== "none") x.zoom = "none"; return; }
  if (o.reset) return Keys.reset(x, k); const to = z => ({ ...z, ...(o.x != null && { x: o.x - off }), ...(o.y != null && { y: o.y - off }), ...(o.s != null && { s: z.s * o.s }), ...(o.r != null && !x.cap && { r: o.r }), ...(o.a != null && !x.cap && { a: o.a }) });
  for (const q of same(x)) if (Keys.has(q)) q.kf = q.kf.map(z => ({ ...z, ...to(z) })); else Keys.put(q, k, u, to(Keys.at(q, k, u))); if (o.bl && k !== "clip" && Keys.BLENDS[o.bl]) o.bl === "none" ? delete x.bl : x.bl = o.bl;
}
async function apply(ops, quiet = false) {
  mark(); sel = null; panel = null; const tools = [], notes = []; let bad = ""; const was = ag.isOpen;
  ops = ops.map(o => !o.here ? o : o.op === "fx" ? (d => ({ ...o, t: d ? (T >= total() - .1 ? Math.max(0, total() - d) : T) : 0, d: o.d && !o.all ? Math.min(o.d, total()) : o.all || !d ? total() : Math.min(d, total()), ...(o.all && { t: 0 }) }))(FX[o.kind].d) : /sfx|find/.test(o.op) && o.t == null ? { ...o, t: T >= total() - .1 ? 0 : T, d: 3 } : o);   // said on the phone: where the white line is
  for (const o of ops.filter(o => o.op === "skill")) { const l = await recipe(o.id); ops = ops.filter(x => x !== o).concat(l); if (l.length) notes.push(`طبّقت «${known.find(s => s.id === o.id)?.n || ""}».`); }
  if (ops.some(o => o.cut)) { ag.wait(true); try { await Who.load(); } catch (e) { bad = e.message || String(e); for (const o of ops) delete o.cut; } ag.wait(false); }
  const alone = ops.some(o => o.op === "auto"); if (alone) { ag.wait(true); const l = await auto(ops.find(o => o.op === "auto").to || ""); saying ??= ""; ag.wait(false); ops = ops.filter(o => o.op !== "auto").concat(l); if (habit().n) notes.push("خدمت بالستيل متاعك."); }
  if (saying != null) ops = Mem.shape(ops, saying, P); const before = new Set([...P.texts, ...P.over].map(x => x.id)), heardOf = new Set(P.audio.map(x => x.id)); let atEnd = false;
  const rank = { pose: 2.5, path: 2.6, keys: 2.6, key: 1, out: 0, curve: 4, pip: 6, swap: 2, ratio: 0, remove: 0, learn: 0, draw: 0, move_style: 3, set: 1, adjust: 1, drop: 5, captions: 9, bg: 1, wear: 1, track: 1, steady: 1, clean: 1, voice: 1, turn: 1, reverse: 1, freeze: 4, look: 1, zoom: 1, live: 1, trans: 1, volume: 1, text: 2, motion: 2, scene: 0, sticker: 2, sfx: 2, fx: 2, find: 2, cut: 3, fade: 7, length: 4, speed: 4, move: 5, music: 6, beat: 7, tool: 8 };   // times are those of before the edits: cuts go last, from the end
  const late = o => o.op === "find" && (o.as === "clip" || o.what === "video") ? 4 : rank[o.op] ?? 2;
  ops = [...ops].sort((a, b) => late(a) - late(b) || (a.op === "cut" ? b.a - a.a : late(a) === 4 && a.op === "find" ? b.t - a.t : (a.t || 0) - (b.t || 0))); const few = ops.length <= 3 || ops.every(o => o.op === ops[0].op && /^(?:zoom|trans|look|volume|speed|set|copy|drop|adjust)$/.test(o.op)), pace = few ? 30 : clamp(700 / ops.length, 16, 90), show = clamp(2200 / ops.length, 70, 280);   // all in view, and never long
  let low = Infinity, first = null; if (!few || !ag.isOpen) { ag.open(); ag.mini(true); }
  const laid = [];      /* 6.3 pages put at the same place stay in the order they were asked */
  for (const o of ops) {
    const c = o.clip && P.clips.find(x => x.id === o.clip), who = WHO[o.op] || "المخرج"; if (o.clip && o.clip !== "all" && !c) continue; let t = null, el = cv, why = o.why || "";
    if (o.op === "tool") { tools.push(o); continue; } if (o.op === "learn") { if (Lib.learn(o.name, o.ask)) { known = await Lib.skills(); notes.push(`تعلّمتها. كل مرّة تقول «${o.name}» نعملها.`); } continue; }
    if (o.op === "fx") why ||= FX[o.kind]?.n || ""; why ||= { pose: "الحجم والبلاصة", path: Keys.PATHS[o.kind] || "الحركة", keys: "مفاتيح الحركة", key: "الشاشة الخضرا", out: "التخريج", pip: "فيديو فوق فيديو", swap: "نبدّلو البلاصة", curve: Pace.CURVES[o.kind], draw: o.text, move_style: o.name, motion: o.name || o.text?.replace(/\*/g, "") || MG[o.kind]?.n || "أنيميشن", scene: "صفحة تتحرّك", wear: "نبدّلو اللبسة", copy: "نسخة", read: "نقراو الكتابة", nudge: "وقت الكلام", fade: o.in ? "يطلع بالشويّة" : "يهبط بالشويّة", turn: "ندوّرو", freeze: "نجمّدو اللقطة", reverse: "نقلبو الفيديو", bg: "الخلفية", track: "نتبّعو الوجه", steady: "نثبّتو الرعشة", clean: "ننظّفو الصوت", voice: "نبدّلو الصوت", captions: "نسمعو ونكتبو", find: "نلوّجو في المكتبة", music: MUSIC[o.kind]?.[0], sfx: SFX[o.kind], look: LOOKS[o.look]?.[0], zoom: ZOOMS[o.kind], live: "التصويرة تعيش", trans: TRANS[o.kind], text: o.text, cut: "قصّينا", sticker: o.e, speed: `سرعة ${o.x}`, volume: "الصوت", ratio: o.r, length: "الطول", move: "ترتيب", set: "بدّلناها", drop: "نحّيناها", adjust: "الضوّ والألوان", beat: "على الإيقاع" }[o.op] || "";
    if (o.op === "cut") t = o.a; if ("t" in o) t = o.t; if (c) t = starts()[P.clips.indexOf(c)] + 0.05; if (t != null) { seek(t); follow(); first ??= t; await wait(30); }
    if (c) el = $("trMain").querySelector(`[data-id="${c.id}"]`) || cv; if (o.op === "volume") el = document.querySelector(`.ck[data-id="${o.id}"]`) || $("trAud"); if (o.op === "text") el = $("trText"); if (/^(sticker|fx|motion)$/.test(o.op)) el = $("trOver"); if (/music|sfx|beat|find/.test(o.op)) el = $("trAud"); if (o.op === "cut") el = $("head"); if (o.op === "ratio") el = $("ratio");
    if (!few) { if (el.classList?.contains("ck")) { const r = el.getBoundingClientRect(), k = { getBoundingClientRect: () => ({ left: Math.max(r.left, innerWidth / 2 - 10), width: 20, top: r.top, height: r.height }) }; await point(k, `${who}: ${why}`, show); el.classList.add("flash"); } else await point(el, `${who}: ${why}`, show); }
    if (o.op === "cut") { const b = Math.min(o.b, low); if (b - o.a > 0.05 && total() - (b - o.a) > 0.3) low = cutRange(o.a, b); }
    if (o.op === "text") P.texts.push({ id: uid(), text: o.text, at: o.t, d: o.d, pos: o.anim === "words" && o.pos === "mid" ? "low" : o.pos, style: o.style, anim: o.anim || "pop", ...(o.color && { color: o.color }), ...(o.size && { size: clamp(o.size, .5, 2) }) }); if (o.op === "music") { ag.wait(true); await putMusic(o.kind); ag.wait(false); } if (o.op === "sfx") await putSfx(o.kind, o.t); if (o.op === "beat") { await findBeat(); const n = onBeat(); if (few) notes.push(n ? `قصّينا ${n} مقاطع على الإيقاع.` : P.audio.some(a => a.music && a.bpm) ? "المقاطع على الإيقاع من قبل." : "زيد موسيقى قبل، ومبعد نقصّو على إيقاعها."); } if (o.op === "sticker") P.over.push({ id: uid(), e: o.e, at: o.t, d: o.d, x: o.x, y: o.y, s: o.s || .2, anim: o.anim }); if (o.op === "zoom") c.zoom = o.kind; if (o.op === "trans") c.trans = o.kind; if (o.op === "ratio") P.ratio = o.r;
    if (o.op === "motion") { const x = putMotion(o); if (!x) continue; if (!o.quiet) await motionSound(x); first ??= x.at; if (o.kind === "free" && !x.sq) keepDesign(x); } if (o.op === "scene") { const c = await sceneClip(o.kind, o.d); const to = o.to ?? Infinity; P.clips.splice(clamp(to + laid.filter(q => q <= to).length, 0, P.clips.length), 0, c); laid.push(to); if (o.to === 0) for (const k of ["texts", "over", "audio"]) for (const x of P[k]) if (!x.music && !x.src) x.at += o.d; }
    if (o.op === "fx" && FX[o.kind]) P.over.push({ id: uid(), fx: o.kind, at: o.t, d: Math.min(o.d, total() - o.t), s: o.s ?? .6 });
    if (o.op === "find") { ag.wait(true); try { notes.push(await putFound(o)); const i = P.clips.findIndex(x => x.id === o.id); if (i >= 0) first = starts()[i] + .05; } catch (e) { bad = e.message || String(e); } ag.wait(false); }
    if (o.op === "draw") { try { notes.push(await putDrawn(o)); first = P.clips.some(x => x.id === o.id) ? starts()[P.clips.findIndex(x => x.id === o.id)] + .05 : o.t ?? first; } catch (e) { if (quit?.signal.aborted) throw e; bad = e.message || String(e); } ag.wait(false); }
    if (o.op === "move_style") { const m = Ent.liked().find(q => q.n === o.name), l = o.id === "all" ? movable() : [find(o.id)?.x].filter(Boolean); if (m && l.length) { setMove(m, l); first ??= l[0].at; } }
    if (o.op === "captions") { ag.wait(true); try { notes.push(await putWords(o.to || "", o)); first = caps()[0]?.at ?? first; } catch (e) { bad = e.message || String(e); } ag.wait(false); }
    if (o.op === "nudge") { for (const x of caps()) if (x.src) x.src.lag = clamp((x.src.lag || 0) + o.s, -2, 2); else x.at = Math.max(0, x.at + o.s); stick(P, media); }
    if (o.op === "read") { ag.wait(true); try { const x = o.id && find(o.id)?.x; notes.push(await readOut(x ? [x] : o.text ? [] : P.texts.filter(q => !q.cap && !q.off), o.text, o.t)); } catch (e) { bad = e.message || String(e); } ag.wait(false); }
    if (o.op === "copy" && c) { const i = P.clips.indexOf(c), all = ops.filter(q => q.op === "copy").length; P.clips.splice(all > 1 || o.to === "end" ? P.clips.length : i + 1, 0, { ...JSON.parse(JSON.stringify(c)), id: uid() }); }
    if (o.op === "turn") for (const x of c ? [c] : P.clips) { if (o.flip) x.flip = !x.flip; if (o.by) x.rot = ((x.rot || 0) + o.by + 360) % 360; }
    if (/^(freeze|reverse)$/.test(o.op)) { ag.wait(true); try { notes.push(o.op === "freeze" ? await freeze(o.t, o.d) : await reverse(c || at(T).c)); } catch (e) { bad = e.message || String(e); } ag.wait(false); }
    if (/^(bg|wear|track|steady|clean|voice)$/.test(o.op)) { ag.wait(true); try { const l = c ? [c] : o.id ? [find(o.id)?.x].filter(Boolean) : /bg|wear|track|steady/.test(o.op) ? [...P.clips] : talks(); if (!l.length) throw new Error("ما ثمّا حتى كلام في الفيديو."); notes.push(o.op === "wear" ? await setWear(l, o.kind, o.all) : o.op === "bg" ? o.q ? await backOf(l, o) : await setBack(l, o.kind) : o.op === "steady" ? await steady(l, o.on !== false) : o.op === "track" ? await track(l, o.on !== false, !!o.near) : await setTone(l, o.op === "clean" ? (o.on === false ? "none" : "clean") : o.kind)); } catch (e) { if (!o.soft) bad = e.message || String(e); } ag.wait(false); }
    if (o.op === "live") { ag.wait(true); try { const l = c ? [c] : livePics(), s = await setLive(l, o); if (!notes.includes(s)) notes.push(s); first ??= starts()[P.clips.indexOf(l[0])] + .05; } catch (e) { if (!o.soft) bad = e.message || String(e); } ag.wait(false); }
    if (o.op === "remove") { const k = o.what, n = () => P.texts.length + P.over.length + P.audio.length, was = n(); if (k === "texts") P.texts = []; if (k === "stickers") P.over = P.over.filter(x => !x.e); if (k === "motion") P.over = P.over.filter(x => !x.mg); if (k === "fx") P.over = P.over.filter(x => !x.fx || (o.kind && x.fx !== o.kind)); if (k === "music") P.audio = P.audio.filter(a => !a.music); if (k === "sfx") P.audio = P.audio.filter(a => !a.fx); if (k === "sounds") P.audio = P.audio.filter(a => a.music || a.fx); if (!quiet) notes.push(n() < was ? "نحّيتها." : "ما لقيت شي ننحّيه."); }
    if (o.op === "drop") { const f = find(o.id); if (f && !(f.k === "clips" && P.clips.length < 2)) P[f.k].splice(f.i, 1); }
    if (o.op === "adjust") { const l = c ? [c] : P.clips; if (o.auto) { const s = await autoGrade(l); if (few) notes.push(s); } else l.forEach(x => { const a = x.adj || {}, k = q => clamp((a[q] ?? 1) * (o[q] || 1), .5, 1.5), q = Grade.tidy({ ...a, b: k("b"), c: k("c"), s: k("s"), ...Object.fromEntries(["w", "g", "hi", "sh", "x", "f", "v", "n"].filter(n => o[n] != null).map(n => [n, clamp((a[n] || 0) + o[n], /[xfvn]$/.test(n) ? 0 : -1, 1)])) }); if (o.reset) delete x.lut; if (o.reset || !q) delete x.adj; else x.adj = q; }); }
    // 9.0 where a thing is, how it goes, the green sheet, what comes out
    if (/^(?:pose|path|keys|key|fade)$/.test(o.op)) { const f = find(o.id); if (f) await placed(o, f, few ? notes : []); } if (o.op === "out") { const n = { ...(P.out || {}), ...(o.q && { q: o.q }), ...(o.fps && { fps: o.fps }), ...(o.all != null && { all: o.all ? 1 : 0 }), ...(o.loud != null && { loud: o.loud ? 1 : 0 }) }; for (const [k, v] of [["q", 1080], ["fps", 30], ["loud", 1], ["all", 0]]) if (n[k] === v) delete n[k]; if (Object.keys(n).length) P.out = n; else delete P.out; }
    if (o.op === "set") { const f = find(o.id), x = f?.x, held = x && f.k !== "audio" ? same(x).filter(Keys.has).map(q => [q, Keys.rest(q, Keys.kind(f.k))]) : []; if (x) { if (o.t != null) { x.at = clamp(o.t, 0, Math.max(0, total() - .2)); if (x.src) { x.cutText = undefined; tie(x, P, media); } } if (o.d != null) { if (f.k === "audio") x.out = Math.min(x.in + o.d, media.get(x.m)?.dur || x.out); else if (f.k !== "clips") x.d = isPip(x) ? Math.min(o.d, Pip.longest(x, media.get(x.m))) : o.d; } if (o.text != null && f.k === "texts") x.w || x.src ? reword(x, o.text) : x.text = o.text; for (const q of ["pos", "style", "anim", "color", "font"]) if (o[q] != null && f.k === "texts") for (const y of same(x)) { y[q] = o[q]; if (q === "pos") delete y.px, delete y.py; } if (o.px != null && f.k === "texts") for (const y of same(x)) { y.py ??= { top: .14, mid: .5, low: .8 }[y.pos] ?? .8; y.px = o.px; } if (o.behind != null && f.k !== "clips") behind(same(x), o.behind); if (o.size != null) { if (f.k === "texts") for (const y of same(x)) y.size = clamp(o.size, .5, 2); else if (f.k === "over" && !x.fx) x.s = clamp(o.size, .1, x.mg ? 1.8 : 1); } if (x.mg) for (const q of ["text", "sub", "items", "to", "color"]) if (o[q] != null) x[q] = o[q]; if (o.s != null && x.fx) x.s = clamp(o.s, .1, 1); if (f.k === "over" && !x.fx) for (const q of ["x", "y"]) if (o[q] != null) x[q] = o[q]; if (f.k === "over" && x.m) for (const q of ["half", "shape", "cut"]) if (o[q] != null) o[q] === "none" || o[q] === false ? delete x[q] : x[q] = o[q]; if (isPip(x) && !x.half) snug(x); held.forEach(([q, was]) => Keys.follow(q, Keys.kind(f.k), was)); } }
    if (o.op === "look") (c ? [c] : P.clips).forEach(x => { x.look = o.look; }); if (o.op === "speed") { c.speed = o.x; delete c.curve; } if (o.op === "curve") for (const x of c ? [c] : P.clips.filter(q => media.get(q.m).kind === "video" && !q.bed)) o.kind === "none" ? delete x.curve : x.curve = { k: o.kind }; if (o.op === "pip" && c) { const x = lift(c, o); if (x) { sel = null; first = x.at + .3; } } if (o.op === "swap") { const x = find(o.id)?.x; if (x?.half) x.half = { b: "t", t: "b", l: "r", r: "l" }[x.half]; } if (o.op === "length") c.out = c.in + o.d; if (o.op === "volume") { const f = find(o.id); if (f) f.x.vol = o.v; } if (o.op === "move") { P.clips.splice(P.clips.indexOf(c), 1); P.clips.splice(o.to, 0, c); }
    if (o.op !== "find" && o.op !== "draw" && o.op !== "remove" && !/^(captions|read|bg|wear|track|clean|voice|beat|freeze|reverse|live|key)$/.test(o.op) && !(quiet && few)) log(who, why || o.op); const [w, h] = RATIOS[P.ratio]; if (cv.width !== w / 2 || cv.height !== h / 2) { cv.width = w / 2; cv.height = h / 2; } lanes(); seek(T); await wait(pace);
  }
  // 5.5 what came in now finds a free place, unless the person said where
  { const all = total(); for (const x of [...P.texts, ...P.over]) if (!before.has(x.id) && !x.cap && x.at + x.d > all + .05 && x.at > 0) { x.d = Math.min(x.d, all); x.at = Math.max(0, all - x.d); atEnd = true; } for (const x of P.audio) if (!heardOf.has(x.id) && x.at > all - .3) { x.at = Math.max(0, all - Math.min(all, (x.out - x.in || 2) / (x.speed || 1))); atEnd = true; } }      // 9.5 «... في الآخر» said with a cut: at the end as it is now
  let moved = ""; { const said = saying == null ? "" : Lib.plain(saying), l = Mem.place(said) ? [] : free(P, [...P.texts, ...P.over].filter(x => !before.has(x.id) && !x.cap && !x.fx).map(x => x.id), total()); if (l.length) { moved = l[0][2] ? `حطّيت ${l[0][0]} بعد ${l[0][1]} باش ما يجيوش فوق بعضهم.` : `بعّدت ${l[0][0]} على ${l[0][1]} باش ما يجيوش فوق بعضهم.`; if (first != null && l[0][2]) { const x = P.texts.find(q => !before.has(q.id)); if (x) first = x.at; } lanes(); } }
  if (alone) { const l = await polish(); if (l.length) notes.push(`وراجعتو وصلّحت وحدي: ${l.slice(0, 4).join("، ")}.`); first = 0; }
  ag.mini(false); if (!was) closeAi(); if (first != null) seek(first);
  const fx = ops.filter(o => o.op === "fx"), done = [...fx.length && !notes.some(n => n.startsWith("طبّقت")) ? [`زدت ${fx.map(o => `«${FX[o.kind].n}»`).join(" و")}${fx.length === 1 ? (fx[0].d >= total() - .1 ? " على الفيديو الكل" : ` في ${fmt(fx[0].t, 1)}`) : ""}.`] : [], ...notes, bad].filter(Boolean).join(" ");
  if (few && ops.some(o => /^(fx|sfx|music|find|motion|live|path|keys)$/.test(o.op)) && !bad) glance(first ?? 0, fx[0]?.d || (ops.some(o => o.op === "live") && 4) || (ops.find(o => o.op === "motion")?.d ?? 2.5)); return { tools, moved, late: atEnd, did: done || (ops.length ? "كملنا." : ""), told: notes.length || bad, failed: !!bad && !notes.length, one: ops.length === 1 && /^(find|draw)$/.test(ops[0].op) && ops[0].id ? ops[0] : null };
}
// 🎨 5.4 a new picture painted from the person's words (server/draw.py), then put where it was asked: a clip, on top, or behind the person
async function putDrawn(o) {
  let m = o.m && media.get(o.m); if (!m) {
    ag.log("الرسّام", `نرسمو «${o.text.slice(0, 60)}»...`); ag.wait(true, () => quit?.abort()); if (!(await S.ensureId())) throw new Error("السرفار ما جاوبش"); let told = false; const t0 = Date.now();
    const b = await S.draw(o.text, P.ratio, s => { ag.step(s.ahead ? `في الصف، قدّامك ${s.ahead}` : `${s.stage || "نرسمو"} ${s.p > .09 ? Math.round(s.p * 100) + "%" : ""}`); if (!told && Date.now() - t0 > 50000 && s.p < .1) { told = true; ag.log("", "أول مرّة برك السرفار ينزّل الرسّام (1 جيغا)، تاخو دقايق. مبعد التصويرة تاخو أقل من دقيقة."); ag.wait(true, () => quit?.abort()); } }, quit?.signal); m = await addMedia(b, o.text.slice(0, 40)); o.m = m.id;
  }
  const all = total(), t = clamp(o.t ?? (T >= all - .1 ? 0 : T), 0, Math.max(0, all - .5)); if (o.as === "back" && P.clips.length) { await setBack([...P.clips].filter(c => !c.wall), "photo", m.id); return "رسمتها وحطّيتها ورا الشخص."; }
  if (o.as === "over" && P.clips.length) { const x = { id: o.id = uid(), m: m.id, at: t, d: Math.min(o.d || 4, all - t), x: .5, y: .35, s: .6 }; P.over.push(x); return "رسمتها وحطّيتها فوق الفيديو. حرّكها بصبعك."; }
  const c = { ...clipOf(m), out: o.d || 4 }; o.id = c.id; P.clips.push(c); return P.clips.length > 1 ? "رسمتها وزدتها في اللخر." : "رسمتها، هاهي أول مقطع.";
}
const placesOf = o => P.clips.length < 2 && o.as !== "over" ? [] : [["حطّها فوق الفيديو", "over"], ["مقطع وحدها", "clip"], ["ورا الشخص", "back"]].filter(([, k]) => k !== (o.as || "clip")).map(([n, k]) => [n, { ops: [{ op: "draw", text: o.text, m: o.m, as: k }], say: "", full: `ولّد تصويرة ${o.text}، ${n}` }]);
function askDraw() { openAi(); ag.log("", "قلّي شنوّة نرسملك. مثلاً: «ولّد تصويرة قطوس لابس شاشية»، «ولّد تصويرة سيدي بوسعيد في الليل»."); const i = $("aiSay"); i.value = "ولّد تصويرة "; $("ai").classList.add("typed"); i.focus(); i.setSelectionRange(99, 99); }
// 🎓 5.4 movements learnt from open libraries on the web (js/entrances.js): what was learnt is told and shown moving; the ones the person likes are used
const movable = () => { const l = [...P.texts.filter(x => !x.cap && !x.off), ...P.over.filter(x => !x.fx && !MG[x.mg]?.full && x.mg !== "progress" && x.mg !== "film")]; return l.length ? l : P.texts.filter(x => x.cap && !x.off); };
function setMove(m, l) { const id = Ent.idOf(m); (P.moves ??= {})[id] = { n: m.n, kind: m.kind, d: m.d, f: m.f, src: m.src, lic: m.lic }; for (const x of l) x.mv = { ...x.mv, [m.kind]: id }; }
function showMove(m, x) { setTimeout(() => { sel = null; tools(); lanes(); glance(m.kind === "out" ? Math.max(0, x.at + x.d - m.d - .8) : x.at, m.kind === "out" ? m.d + .8 : 2.5); }, 30); }
let learning = false;
async function learnMoves() {
  if (learning || busy) return toast("نكمّل اللي في يدّي ومبعد"); learning = true; openAi(); ag.log("الموشن", "نلوّج في مكتبات موشن مفتوحة في النات..."); ag.wait(true);
  try { const r = await Ent.learn(4, n => ag.step(n)); ag.wait(false); if (r.moves.length) showMoves(r.moves, "تعلّمت"); else log("", navigator.onLine ? `شفت ${r.looked} مواقع وما لقيت شي جديد باهي. عاود مرّة أخرى، نلوّج في غيرهم.` : "ما ثماش كونكسيون."); } catch (e) { ag.wait(false); log("", "ما نجّمتش نتعلّم توّا: " + (e.message || e)); } finally { learning = false; }
}
function showMoves(l, how) {
  openAi(); const old = !l; l ??= Ent.liked(); if (!l.length) { log("", "مازلت ما تعلّمت حتى حركة عجبتك. نتعلّمو توّا؟"); return ag.buttons([["تعلّم موشن", () => learnMoves()]]); } Ent.told();
  log("", old ? `هاذم ${l.length} حركات اللي عجبوك. تلقاهم زادة كي تضغط على كتابة: «دخلة وخرجة».` : `${how} ${l.length === 1 ? "حركة" : l.length === 2 ? "زوز حركات" : l.length + " حركات"} من مواقع مفتوحة وبلاش: ${Ent.places(l).join("، ")}. اللي تعجبك اضغط «طبّق».`);
  const box = document.createElement("div"); box.className = "mvs"; const cs = []; for (const m of l) { const d = document.createElement("div"), c = document.createElement("canvas"), b = document.createElement("b"), s = document.createElement("small"), row = document.createElement("div"), yes = document.createElement("button"), no = document.createElement("button"); c.width = 288; c.height = 180; b.textContent = m.n; s.textContent = `${m.src} · ${m.lic}`; yes.type = no.type = "button"; yes.textContent = "طبّق"; no.textContent = "✕"; no.setAttribute("aria-label", "ما تعجبنيش"); row.append(yes, no); d.append(c, b, s, row); box.append(d); cs.push([c, m]);
    yes.onclick = () => { if (busy) return toast("نكمّل اللي في يدّي ومبعد"); Ent.like(m); const f = sel && find(sel), one = f && f.k !== "clips" && f.k !== "audio" && !f.x.fx ? [f.x] : null, to = one || movable(); yes.textContent = "مطبّقة"; if (!to.length) { yes.textContent = "محفوظة"; return ag.log("", `حفظت «${m.n}». زيد كتابة ولا موشن، وتلقاها في «دخلة وخرجة».`); } edit(() => setMove(m, to)); ag.log("", `طبّقت «${m.n}» على ${one || to.length === 1 ? "حاجة وحدة" : to.length + " حاجات"}.`); closeAi(); showMove(m, to[0]); P.asks = [...P.asks || [], { t: `طبّق حركة «${m.n}»` }].slice(-30); save(); };
    no.onclick = () => { Ent.like(m, false); d.remove(); if (!box.children.length) box.remove(); }; }
  ag.put(box); ag.buttons([["وريني أخرين", () => learnMoves(), true]]); box.scrollIntoView({ block: "start" });
  const t0 = performance.now(); let was = 0; const go = n => { if (!box.isConnected) return; requestAnimationFrame(go); if (!ag.isOpen || n - was < 32) return; was = n; for (const [c, m] of cs) { if (!c.isConnected) continue; const g = c.getContext("2d"), W = c.width, H = c.height, all = m.kind === "loop" ? 1e4 : m.d + 1.3, u = (n - t0) / 1000 % all; g.fillStyle = "#17181c"; g.fillRect(0, 0, W, H); Ent.moved(g, { [m.kind]: m }, u, m.kind === "loop" ? 1e4 : m.kind === "out" ? all - u - .35 : 9, W / 2, H / 2, H, k => { k.font = "800 50px Cairo, sans-serif"; k.textAlign = "center"; k.textBaseline = "middle"; k.fillStyle = "#f2b33d"; k.fillText("تحيا", W / 2, H / 2); }); } }; requestAnimationFrame(go);
}
// by itself, once a day, when nobody is waiting for anything
setTimeout(async () => { if ((location.hostname === "localhost" && !localStorage.getItem("learn_test")) || Ent.since() < 20 * 3600e3 || busy || learning || document.hidden || !navigator.onLine || navigator.connection?.saveData) return; learning = true; try { const r = await Ent.learn(4); if (r.moves.length) ag.dot(true); } catch {} finally { learning = false; } }, location.hostname === "localhost" ? 800 : 15000);
// 🏋️ 6.5 the drawings it knows (js/gym.js): the ones of the server are fetched when the page is quiet; «تعلّم ترسم ...» gives the training ground something to learn
setTimeout(() => Gym.load(S.hasId() && !S.late("6.5") ? S : null).catch(() => {}), 1200);
// 🧠 6.13 the sentences that it knows by heart: those of the app at once, the new ones of the server and the exam of the day when nothing is going on
Known.load(null).catch(() => {}); const calm = f => (window.requestIdleCallback || (g => setTimeout(g, 400)))(() => busy ? setTimeout(() => calm(f), 4000) : f(), { timeout: 9000 }); setTimeout(() => calm(async () => { try { await Known.load(S.hasId() && !S.late("6.13") ? S : null); await Known.warm(); const r = await Daily.measure(); if (r && S.isOwner() && S.hasId() && !S.late("6.13")) S.gymDo("pace", JSON.stringify(r)).catch(() => {}); } catch {} }), 5000);
async function learnDrawing(what, text) { ag.keep(text); ag.wait(true); let say; try { const r = await S.gymDo("want", what); say = r.ok ? `${r.say} كي يكمّل تلقاها في «موشن»، ونبعثلك في Rabyebot.` : r.say; } catch (e) { say = e.message || "السرفار ما جاوبش"; } ag.wait(false); log("", say); ag.keep(say, true); }
// shows what was just added, by itself
// 7.1 the painter draws in the video (js/overdraw.js, server/painter.py)
// the pictures of the video at these moments, as they are on the screen, without the drawing that is being changed
async function moments(ts) {
  stop(); const t0 = T, l = [], c = document.createElement("canvas"), [W, H] = RATIOS[P.ratio], p = P, over = P.over, was = sel; c.width = W > H ? 480 : 360; c.height = Math.round(c.width * H / W);
  sel = null; p.over = over.filter(x => !x.paint || x.paint !== p.paint?.from); try { for (const t of ts) { seek(t); for (let i = 0; i < 24; i++) { await new Promise(r => setTimeout(r, 70)); const e = media.get(at(T)?.c.m)?.el; if (!e || e.readyState >= 2 && !e.seeking) break; } paint(); c.getContext("2d").drawImage(cv, 0, 0, c.width, c.height); l.push(c.toDataURL("image/jpeg", .82).split(",")[1]); } } finally { p.over = over; sel = was; seek(t0); } return l;
}
const spoken = (a, b) => P.texts.filter(x => !x.off && x.at < b && x.at + x.d > a).sort((x, y) => x.at - y.at).map(x => x.text).join(" ").replace(/\*/g, "").slice(0, 480);
async function putPaint(blob, c) {
  const over = c.as !== "scene", m = await addMedia(blob, c.order || "رسمة", over ? { ov: true } : {}), t = clamp(c.at, 0, Math.max(0, total() - .5)), old = over && c.from && P.over.find(x => x.paint === c.from); let id;
  edit(() => { if (old) { old.m = m.id; old.paint = c.id; id = old.id; } else if (over) { const x = { id: id = uid(), m: m.id, at: t, d: Math.max(.3, Math.min(m.dur, total() - t)), in: 0, vol: 0, speed: 1, x: .5, y: .5, s: 1, paint: c.id, order: (c.order || "").slice(0, 60) }; P.over.push(x); } else { splitAt(t); const st = starts(), i = st.findIndex(s => s >= t - .09), k = { ...clipOf(m), vol: 0 }; id = k.id; P.clips.splice(i < 0 ? P.clips.length : i, 0, k); } sel = id; panel = null; });
  const f = find(id); glance(f.k === "clips" ? starts()[f.i] : f.x.at, m.dur); toast(over ? "الرسمة ولّات فوق الفيديو" : "المشهد دخل في الفيديو");
}
function paintDesk(x) { if (!need() || busy) return; stop(); if (S.late("7.1")) Renew.offer(true); Over.open({ S, P: () => P, now: () => T, total: () => total(), ratio: () => P.ratio, grab: moments, said: spoken, put: putPaint, toast, renew: () => Renew.offer(true, true), save }, x?.paint ? { id: x.paint, order: x.order, at: x.at, d: x.d } : null); }
function glance(t, d) { setTimeout(() => { if (busy || playing || !P.clips.length) return; seek(Math.max(0, t - .2)); start(); const at0 = T; const q = setInterval(() => { if (!playing) return clearInterval(q); if (T > at0 + Math.min(d, 4) + .3) { clearInterval(q); stop(); } }, 100); }, 80); }
// 📚 the library (js/shelf.js), only loaded when it is opened
async function shelf(tab, q) {
  const L = await import("./shelf.js"), doit = async ops => { if (busy) return; busy = true; try { const r = await apply(ops); if (r.did) toast(r.did); } catch (e) { toast(e.message || String(e)); } finally { busy = false; ag.wait(false); $("cursor").classList.add("hide"); changed(); } };
  const was = sel && find(sel)?.x?.fx ? sel : null; stop();
  L.openShelf({ ready: () => P.clips.length, frame: () => { if (!P.clips.length) return null; const c = document.createElement("canvas"); c.width = 216; c.height = Math.round(216 * cv.height / cv.width); c.getContext("2d").drawImage(cv, 0, 0, c.width, c.height); return c; },
    fx: k => { const f = was && find(was); if (f) { edit(() => { f.x.fx = k; }); return glance(f.x.at, f.x.d); } doit([{ op: "fx", kind: k, here: true }]); }, made: x => { made1 = was && find(was) ? was : null; useMade(x); }, invent: () => ask("اخترعلي مؤثر جديد"), gone: () => tools(), music: async k => { toast("نعملو الموسيقى..."); await putMusic(k, true); toast("الموسيقى تنقص وحدها كي يحكي واحد"); }, skill: s => s.ask ? ask(s.ask) : doit([{ op: "skill", id: s.id }]),
    sound: async (b, name, isMusic) => { const m = await addMedia(b, name); edit(() => { if (isMusic) P.audio = P.audio.filter(a => !a.music); const a = isMusic ? { id: uid(), m: m.id, at: 0, in: 0, out: Math.min(m.dur, total()), vol: .55, music: true } : { id: uid(), m: m.id, at: T >= total() - .1 ? 0 : T, in: 0, out: m.dur, vol: .8, fx: true }; P.audio.push(a); sel = a.id; }); toast("زدناه للفيديو"); },
    find: q => q ? ask("زيد تصويرة " + q) : (openAi(), $("aiSay").value = "زيد تصويرة ", $("aiSay").focus()),
    media: async (b, name, a) => { const m = await addMedia(b, name); if (!P.clips.length) { edit(() => { P.clips.push(clipOf(m)); sel = P.clips[0].id; }); return toast(m.kind === "video" ? "بدينا بيه" : "بدينا بيها"); } edit(() => { if (m.kind === "video") { const c = clipOf(m); P.clips.push(c); sel = c.id; } else { const x = { id: uid(), m: m.id, at: T >= total() - .1 ? 0 : T, d: 3, x: .5, y: .35, s: .6 }; P.over.push(x); sel = x.id; } if (a.license && !/^(cc0|pdm|public|pd)/i.test(a.license)) (P.credits ??= []).push({ m: m.id, t: `${name} — ${a.author || "?"} (${a.license.replace(/^BY/, "CC BY")})` }); }); toast(m.kind === "video" ? "زدناه في اللخر" : "زدناها فوق الفيديو. حرّكها بصبعك"); } }, tab, q);
}

// ------------------------------------------------------------------ wiring
let toastT; function toast(t) { clearTimeout(toastT); if (!t) return $("toast").replaceChildren(); const s = document.createElement("span"); s.textContent = t; $("toast").replaceChildren(s); toastT = setTimeout(() => $("toast").replaceChildren(), 3600); }
async function fromApp() {
  const all = (await appDb.all("results").catch(() => [])).filter(r => r.blob && (r.kind === "video" || r.kind === "image")).slice(0, 12); if (!all.length) return toast("ما فمّاش خدمات في التلفون توّا");
  openAi(); log("", "اختار من خدماتك:"); const box = document.createElement("div"); box.style.cssText = "display:flex;flex-wrap:wrap;gap:8px"; $("aiLog").append(box);
  for (const r of all) { const b = document.createElement("button"), i = document.createElement("img"); i.alt = "خدمة"; i.style.cssText = "height:96px;border-radius:8px;display:block"; if (r.thumb) i.src = URL.createObjectURL(r.thumb); b.append(i); b.onclick = async () => { closeAi(); await pickMain([new File([r.blob], "خدمة", { type: r.mime || r.blob.type })]); }; box.append(b); }
}
// 💬 sent here by the agent of the home page: the video it means, and what to do with it
async function fromHome() {
  const raw = sessionStorage.getItem("studio_in"); if (!raw) return; sessionStorage.removeItem("studio_in"); const h = JSON.parse(raw), box = await caches.open("taswira-pass"), r = h.file && await box.match("/in"); await box.delete("/in"); if (h.shelf) return shelf(h.shelf); if (h.many) { const l = await Bring.receive(h.many); if (l.length) return putMany(l, { over: h.over, then: h.ask }); }
  const go = async f => { if (f) await pickMain([f]); if (h.ask) await ask(h.ask); };
  if (!r) return go(); const b = await r.blob(), f = new File([b], "خدمة", { type: b.type }); if (!P.clips.length) return go(f);
  openAi(); log("", "عندك مشروع محلول هوني. نبداو واحد جديد ولا نزيدو الفيديو فيه؟"); ag.buttons([["مشروع جديد", async (x, row) => { row.remove(); await wipe(); go(f); }], ["زيدو في هذا", (x, row) => { row.remove(); T = total(); go(f); }, true]]);
}
const file = (id, f) => $(id).onchange = async e => { const l = [...e.target.files]; e.target.value = ""; if (l.length) await f(l); };
file("fMain", pickMain); file("fPip", pickPip); file("fAud", l => addSound(l[0], l[0].name)); file("fMus", async l => { if (!need()) return; const f = l[0], m = await addMedia(/^video/.test(f.type) ? new Blob([f], { type: "audio/mp4" }) : f, f.name).catch(() => null); if (!m) return toast("الملف ما تحلّش"); edit(() => { P.audio = P.audio.filter(a => !a.music); P.audio.push({ id: uid(), m: m.id, at: 0, in: 0, out: Math.min(m.dur, total()), vol: .55, music: true }); }); toast("ركّبنا الموسيقى متاعك"); }); file("fOver", async l => { if (!need()) return; const m = await addMedia(l[0], l[0].name).catch(() => null); if (!m?.img) return toast("التصويرة ما تحلّتش"); edit(() => { const o = { id: uid(), m: m.id, at: Math.min(T, Math.max(0, total() - 1)), d: 3, x: .5, y: .35, s: .45 }; P.over.push(o); sel = o.id; }); toast("حرّكها بصبعك على الفيديو"); });
$("ver").textContent = "النسخة " + EDITION; $("first").onclick = () => $("fMain").click(); $("eMake").onclick = () => { if (busy) return; openAi(); row1?.remove(); whatAbout(); }; $("eTalk").onclick = () => { if (!busy) Actors.open(desk); }; $("eCopy").onclick = () => Remix.pick(desk); $("toEdit").onclick = () => { if (!busy) Remix.close(); }; $("eFilms").onclick = () => Desk.shelfOf(desk); $("eMould").onclick = () => Mould.open(desk); $("fromApp").onclick = fromApp; $("dx").onclick = () => { haptic(); doctor(); }; $("play").onclick = () => playing ? stop() : start(); $("undo").onclick = () => step(undoS, redoS); $("redo").onclick = () => step(redoS, undoS);
$("ridAll").onclick = () => { if (busy) return toast("نكمّل اللي في يدّي ومبعد"); if (P.jobs.length && Date.now() - sure > 4000) { sure = Date.now(); return toast("ثمّا خدمة تمشي وباش تتوقّف. عاود اضغط باش تأكّد."); } sure = 0; stop(); openAi(); row1?.remove(); row1 = null; empty(); };
$("ratio").onclick = () => { if (busy) return; sel = null; show("ratio"); lanes(); }; $("export").onclick = exportAll; 
document.addEventListener("visibilitychange", () => { if (document.hidden) { stop(); if (saveT) store(); } }); addEventListener("pagehide", () => { if (saveT) store(); }); Lines.calm(() => playing); arrived(() => { if (!playing) paint(); }); addEventListener("resize", () => { follow(); ruler(); }); Pro.zones($("stage"), cv, () => P.ratio);
addEventListener("keydown", e => { if (/INPUT|TEXTAREA/.test(e.target.tagName)) return; if (e.code === "Space") { e.preventDefault(); playing ? stop() : start(); } if (e.ctrlKey && e.key === "z") step(undoS, redoS); if (e.key === "Delete" && sel && !busy) { const f = find(sel); if (f) edit(() => { P[f.k].splice(f.i, 1); sel = null; }); } });
(async () => {
  // what is to be opened: a video that was just chosen on the home page, one of the projects, a new one, else the last one
  const q = new URLSearchParams(location.search), go = location.hash, clean = () => history.replaceState(null, "", location.pathname + (/tgWebApp/.test(go) ? go : "")), got = /^#in/.test(go) ? await Proj.passed() : null, bot = q.get("open") === "copy"; if (/^#(copy|films|moulds|talk|new|in|p=)/.test(go) || q.get("open")) clean();
  try { const l = await Proj.list(), id = got || bot || /^#(new|copy|films|moulds|talk)/.test(go) ? "" : go.match(/^#p=(\w+)/)?.[1] || (sessionStorage.getItem("studio_in") ? "" : await Proj.last()) || l[0]?.id; if (!id || !(await openProject(id))) changed(); Proj.tidy([...media.keys()]).catch(() => {}); } catch (e) { console.warn(e); changed(); }
  if (P.brief && !P.brief.end) { ag.dot(true); ag.open(); ag.log("", `البرومت «${P.brief.title || ""}» وقف في النصّ. نكمّلو؟`); ag.buttons([["كمّل", () => brief(P.brief.text, P.brief)], ["لا، خلّيه هكا", (b, r) => { r.remove(); delete P.brief; save(); }, true]]); }
  afterFall(); appDb.persist(); fromHome().catch(() => {}); if (got?.what === "copy" && got.file) Remix.begin(desk, got.file); else if (got?.what === "alive" && got.files?.length) liveFrom(got.files).catch(e => toast(e.message || String(e))); else if (/^#copy/.test(go)) { openAi(); ag.log("", "حطّ الفيديو اللي عجبك، ونعملولك كيفو بكلامك وتصاورك."); ag.buttons([["حطّ الفيديو", () => Remix.pick(desk)]]); } else if (/^#talk/.test(go)) Actors.open(desk); else if (/^#films/.test(go)) Desk.shelfOf(desk); else if (/^#moulds/.test(go)) Mould.open(desk, go.split("=")[1] || ""); if (bot) Desk.fromBot(desk, () => S.sent(q.get("v") || "")); if (P.jobs.length) watch(); document.fonts?.ready.then(paint);
  const w = tg(); try { w?.ready(); w?.expand(); w?.disableVerticalSwipes?.(); w?.BackButton?.show(); w?.BackButton?.onClick(() => { if (window.__back?.()) return; location.href = "index.html"; }); } catch {}
  S.ensureId().then(ok => ok && S.check(20000)).then(() => S.late() && !P.clips.length && Renew.offer()).catch(() => {});
})();
// a new edition that arrives while this page is open is taken at once, unless something is being done
if ("serviceWorker" in navigator) { let had = !!navigator.serviceWorker.controller, late = null; const take = () => { if (busy || asking || playing || Remix.isOpen() || Desk.working() || document.querySelector(".lines") || $("aiSay")?.value) return; clearInterval(late); save(); setTimeout(() => location.reload(), 1200); }; navigator.serviceWorker.addEventListener("controllerchange", () => { if (!had) { had = true; return; } if (!late) { late = setInterval(take, 4000); take(); } }); navigator.serviceWorker.register("sw.js").then(r => r.update()).catch(() => {}); }
if (location.hostname === "localhost") window.__st = { get P() { return P; }, get T() { return T; }, seek, total, media, apply, cutRange, render, silences, mix, duck, onBeat, findBeat, doctor, dxFix, dxLight, get dx() { return dxNow; }, freeze, reverse, track, setTone, setBack, template, putMusic, putSfx, designs, inspect, learnMoves, showMoves, setMove, Ent, Mem, focus, grasp, free, inOrder, Remix, Lines, Proj, openProject, fresh, desk };   // tests only
window.appReady?.();
