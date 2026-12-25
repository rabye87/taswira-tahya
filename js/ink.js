// ✍️ 6.8 more ways to write on the video: how one line looks (its colours, its edge, what is behind it), the letters it is written in, and how it comes and goes
import { FONTS, bold, need, ready } from "./letters.js";
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), out = e => 1 - (1 - e) ** 3, back = e => 1 + 2.7 * (e - 1) ** 3 + 1.7 * (e - 1) ** 2;
export const INKS = { shadow: "ظلّ", solid: "بارز", hollow: "مفرّغ", grad: "ألوان تذوب", fire: "نار", chrome: "فضّي", sticker: "ستيكر", comic: "كوميك", tape: "شريط أصفر", glass: "زجاج", pill: "كبسولة", news: "أخبار", under: "مسطّر", love: "رومانسي" };
export const COMES = { up: "تطلع", zoom: "من كبير", fadeio: "تظهر بالشويّة", drop: "تطيح كلمة كلمة", wave: "موجة", shake: "ترعش", soft: "تصفى" };
const FACE = { solid: "round", hollow: "wide", chrome: "wide", comic: "round", news: "wide", love: "hand", sticker: "round" };
// the letters of a text: those chosen for it, else those of its style; Cairo while they are on their way
export const face = x => x.font != null ? x.font : FACE[x.style] || "";
export function font(g, x, size) { const f = face(x); if (f && FONTS[f] && ready(f)) g.font = `${bold(f, 800)} ${size * (FONTS[f][3] || 1)}px "${FONTS[f][1]}", Cairo, sans-serif`; else { if (f) need(f); g.font = `800 ${size}px Cairo, sans-serif`; } }
export const letters = texts => Promise.all([...new Set(texts.map(face).filter(Boolean))].map(need));
const pale = c => { const v = [1, 3, 5].map(i => parseInt(String(c).slice(i, i + 2), 16) || 0); return v[0] * .3 + v[1] * .59 + v[2] * .11 > 140; };
const dark = (c, k) => "#" + [1, 3, 5].map(i => Math.round((parseInt(String(c).slice(i, i + 2), 16) || 0) * k).toString(16).padStart(2, "0")).join("");
// one line (or one word of it: on = the word that is said now) in one of the styles above. false: not one of them
export function write(g, style, l, cx, cy, size, lh, col, { on = false, part = false } = {}) {
  if (!INKS[style]) return false; const w = g.measureText(l).width, hot = on ? "#ffd23f" : "", c = hot || col, up = size * .6, box = (px, py, r, fill) => { g.fillStyle = fill; g.beginPath(); g.roundRect(cx - w / 2 - px, cy - lh * .47 - py, w + px * 2, lh * .94 + py * 2, r); g.fill(); }, T = (f, x = cx, y = cy) => { g.fillStyle = f; g.fillText(l, x, y); }, S = (s, k, x = cx, y = cy) => { g.strokeStyle = s; g.lineWidth = size * k; g.strokeText(l, x, y); }, flow = (...a) => { const q = g.createLinearGradient(0, cy - up, 0, cy + up); a.forEach(([o, v]) => q.addColorStop(o, v)); return q; };
  if (style === "shadow") { const n = 7, d = size * .016; for (let i = n; i; i--) T(col === "#151515" ? "rgba(255,255,255,.8)" : "rgba(8,8,12,.9)", cx + d * i, cy + d * i); T(c || "#fff"); }
  else if (style === "solid") { const base = c || "#ffffff", side = pale(base) ? base === "#ffffff" ? "#e2483d" : dark(base, .55) : dark(base, .5), n = 8, d = size * .017; for (let i = n; i; i--) S("#1a0d10", .09, cx, cy + d * i); for (let i = n; i; i--) T(side, cx, cy + d * i); S("#1a0d10", .06); T(base); }
  else if (style === "hollow") { S("rgba(0,0,0,.45)", .13); if (on) T(c); else { g.save(); g.globalCompositeOperation = "source-over"; S(c || "#fff", .055); g.restore(); } }
  else if (style === "grad") { const q = g.createLinearGradient(cx - w / 2, 0, cx + w / 2, 0), l0 = col ? [col, dark(col, .7)] : ["#ff5fa2", "#ffb347", "#ffe66d"]; l0.forEach((v, i) => q.addColorStop(i / (l0.length - 1), v)); S("rgba(18,8,24,.88)", .2); T(hot || q); }
  else if (style === "fire") { g.shadowColor = "#ff5a00"; g.shadowBlur = size * .5; T("#ff7a00"); T("#ff7a00"); g.shadowBlur = 0; S("#7a1600", .07); T(hot || flow([0, "#fff3a0"], [.45, "#ffb01f"], [1, "#e8260c"])); }
  else if (style === "chrome") { S("#14161b", .17); S("#f7f9fc", .07); T(hot || flow([0, "#ffffff"], [.46, "#aab4c3"], [.52, "#5b6676"], [.6, "#cfd6e0"], [1, "#f4f7fb"])); }
  else if (style === "sticker") { g.shadowColor = "rgba(0,0,0,.45)"; g.shadowBlur = size * .22; g.shadowOffsetY = size * .06; S("#fff", .42); g.shadowBlur = 0; g.shadowOffsetY = 0; T(col === "#ffffff" ? "#15171c" : hot && "#e2483d" || col || "#15171c"); }
  else if (style === "comic") { S("#111", .3, cx + size * .05, cy + size * .06); S("#111", .24); T(on ? "#ff5a4d" : col || "#ffe14a"); }
  else if (style === "tape") { if (!part) { const p = size * .42; g.fillStyle = col && col !== "#151515" ? col : "#ffd52e"; g.beginPath(); g.moveTo(cx - w / 2 - p, cy - lh * .4); g.lineTo(cx + w / 2 + p * 1.15, cy - lh * .45); g.lineTo(cx + w / 2 + p, cy + lh * .42); g.lineTo(cx - w / 2 - p * 1.15, cy + lh * .46); g.closePath(); g.fill(); T("#15171c"); } else { box(size * .1, 0, 0, on ? "#ff7a3d" : col && col !== "#151515" ? col : "#ffd52e"); T("#15171c"); } }
  else if (style === "glass") { if (!part) { box(size * .5, size * .04, size * .32, "rgba(255,255,255,.2)"); g.strokeStyle = "rgba(255,255,255,.6)"; g.lineWidth = Math.max(1, size * .03); g.stroke(); } g.shadowColor = "rgba(0,0,0,.55)"; g.shadowBlur = size * .2; T(c || "#fff"); g.shadowBlur = 0; }
  else if (style === "pill") { const bg = col && col !== "#ffffff" ? col : "#ffffff"; box(part ? size * .14 : size * .5, 0, lh, on ? "#ffd23f" : bg); T(on || pale(bg) ? "#15171c" : "#fff"); }
  else if (style === "news") { const bg = col && col !== "#ffffff" ? col : "#c8161d"; box(part ? size * .14 : size * .42, 0, 0, bg); T(on ? "#ffd23f" : pale(bg) ? "#15171c" : "#fff"); }
  else if (style === "under") { g.strokeStyle = on ? "#ff5a4d" : "#ffd23f"; if (col && !on) g.strokeStyle = col; g.lineCap = "round"; g.lineWidth = size * .15; g.beginPath(); g.moveTo(cx - w / 2, cy + size * .52); g.quadraticCurveTo(cx, cy + size * .4, cx + w / 2, cy + size * .5); g.stroke(); S("rgba(0,0,0,.8)", .16); T(col === "#151515" ? "#151515" : "#fff"); }
  else if (style === "love") { g.shadowColor = "rgba(255,70,130,.95)"; g.shadowBlur = size * .4; T(c || "#ffd3e2"); T(c || "#ffd3e2"); g.shadowBlur = 0; }
  return true;
}
// how the whole text comes in and goes out: moves g before anything is written. k: seconds since it began, r: seconds left
export function comes(g, an, k, r, size) {
  if (!COMES[an]) return; const e = clamp(k / .38, 0, 1), o = clamp(r / .2, 0, 1); let a = o;
  if (an === "up") { g.translate(0, (1 - back(e)) * size * 1.6); a *= clamp(e * 2.5, 0, 1); } else if (an === "zoom") { const s = 1 + (1 - out(e)) * 1.5; g.scale(s, s); a *= e; } else if (an === "fadeio") a = clamp(k / .5, 0, 1) * clamp(r / .5, 0, 1);
  else if (an === "shake") { const v = size * .035; g.translate(Math.sin(k * 61) * v, Math.cos(k * 47) * v); g.rotate(Math.sin(k * 39) * .012); a *= clamp(e * 3, 0, 1); } else if (an === "soft") { a *= e; if (e < 1) g.filter = `blur(${((1 - e) * size * .22).toFixed(1)}px)`; }
  g.globalAlpha = a;
}
// each word by itself, one after the other (drop), or all in a wave
export function word(an, i, n, k, d, size) {
  if (an === "wave") { const e = clamp(k / .3, 0, 1); return { y: Math.sin(k * 4.4 - i * .8) * size * .13, a: e }; } const gap = Math.min(.16, d * .5 / n), e = clamp((k - i * gap) / .3, 0, 1); return { y: -(1 - back(e)) * size * 1.4, a: clamp(e * 2.5, 0, 1) };
}
