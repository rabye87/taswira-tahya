// 🎞️ 5.2 motion graphics, drawn by code: titles, name bars, counters, charts, arrows, buttons, openings and endings, and free designs made of
// layers with key moments (the agent composes those itself). The same moment always gives the same drawing, so the preview is the export.
import { dirOf, visual } from "./captions.js";
import * as Pen from "./pen.js";
import { slate } from "./slate.js";
import { FONTS, bold, ready, need } from "./letters.js";
import { ART, EPIC } from "./epicart.js"; import { PAINT, PRO } from "./motionpro.js";
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), TAU = Math.PI * 2, h = (i, k = 0) => { const v = Math.sin(i * 127.1 + k * 311.7 + 7) * 43758.5453; return v - Math.floor(v); };
// no movement here is even: things leave fast and settle softly, a few go a little too far and come back
export const out = t => 1 - (1 - t) ** 4, back = t => 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2, io = t => t < .5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2, spring = t => t >= 1 ? 1 : 1 - Math.exp(-6 * t) * Math.cos(10 * t) * (1 - t);
export const on = (u, a, d, f = out) => f(clamp((u - a) / d));
export const ACCENT = "#ffb52e"; const DARK = "#12151b"; export const INK = DARK;
export const lum = c => { const v = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)); return v[0] * .3 + v[1] * .59 + v[2] * .11; }, over = c => lum(c) > 140 ? DARK : "#fff";
let face = null; export const setFace = f => { face = f && FONTS[f] ? f : null; if (face && !ready(face)) need(face); };      // the letters that a film was given; Cairo until they are here
export const font = (g, s, w = 800) => { const f = face && ready(face) ? FONTS[face] : null; g.font = f ? `${bold(face, w)} ${s * (f[3] || 1)}px "${f[1]}", Cairo, "Noto Color Emoji", sans-serif` : `${w} ${s}px Cairo, "Noto Color Emoji", sans-serif`; };
export const box = (g, x, y, w, hh, r) => { g.beginPath(); g.roundRect(x, y, Math.max(0, w), Math.max(0, hh), Math.max(0, Math.min(r, w / 2, hh / 2))); };
const shade = (g, s, a = .5) => { g.shadowColor = `rgba(0,0,0,${a})`; g.shadowBlur = s * .22; g.shadowOffsetY = s * .05; }, flat = g => { g.shadowColor = "transparent"; g.shadowBlur = 0; g.shadowOffsetY = 0; };

// a text cut into lines that fit, each word with its place. *between stars* is the word that matters
export function set(g, text, size, max, most = 3, w = 800) {
  let hot = false; const words = String(text || "").trim().split(/\s+/).filter(Boolean).map(t => { const a = t.startsWith("*"), b = /\*[.!؟?،,]*$/.test(t); if (a) hot = true; const r = { t: t.replace(/\*/g, ""), hot }; if (b) hot = false; return r; }).filter(x => x.t), dir = dirOf(words.map(x => x.t).join(" ")); let lines;
  for (;; size *= .92) { font(g, size, w); const sp = size * .27; lines = [[]]; let x = 0; for (const q of words) { q.w = g.measureText(q.t).width; if (x && x + q.w > max) { lines.push([]); x = 0; } lines.at(-1).push(q); x += q.w + sp; } if (size < 8 || lines.length <= most && words.every(q => q.w <= max)) break; }
  if (lines.length > 1 && lines.at(-1).length === 1 && lines.at(-2).length > 2) lines.at(-1).unshift(lines.at(-2).pop());      // no word left alone on the last line
  let n = 0; const sp = size * .27; return { size, w, dir, lh: size * 1.28, lines: lines.map(l => { l.forEach(q => { q.n = n++; }); const all = l.reduce((a, q) => a + q.w + sp, -sp); let x = -all / 2; for (const i of visual(l.map(q => q.t), dir)) { l[i].x = x + l[i].w / 2; x += l[i].w + sp; } return { l, w: all }; }), n };
}
// the words come up one after the other from behind a line that isn't seen; k: 1 = there, 0 = gone
export function rise(g, m, cx, cy, u, k, col, hot, gap = .07) {
  font(g, m.size, m.w); g.textAlign = "center"; g.textBaseline = "middle"; g.direction = m.dir; const y0 = cy - (m.lines.length - 1) * m.lh / 2;
  m.lines.forEach(({ l, w }, i) => { const y = y0 + i * m.lh; g.save(); g.beginPath(); g.rect(cx - w / 2 - m.size, y - m.lh * .62, w + m.size * 2, m.lh * 1.24); g.clip(); for (const q of l) { const p = on(u, q.n * gap, .55), e = 1 - k; if (p <= 0) continue; g.save(); g.translate(cx + q.x, y + (1 - p) * m.lh * 1.25 - e * e * m.lh * 1.25); g.rotate((1 - p) * .12); g.fillStyle = q.hot ? hot : col; g.fillText(q.t, 0, 0); g.restore(); } g.restore(); });
}
export const plain = (g, m, cx, cy, col, hot = col) => { font(g, m.size, m.w); g.textAlign = "center"; g.textBaseline = "middle"; g.direction = m.dir; const y0 = cy - (m.lines.length - 1) * m.lh / 2; m.lines.forEach(({ l }, i) => { for (const q of l) { g.fillStyle = q.hot ? hot : col; g.fillText(q.t, cx + q.x, y0 + i * m.lh); } }); };
export const num = (v, like) => { const d = (String(like).split(".")[1] || "").length; return v.toFixed(d).replace(/\B(?=(\d{3})+(?!\d))/g, d ? "" : " "); };
// «قهوة 30» -> its name and its number
export const pair = s => { const m = String(s).replace(/[٠-٩]/g, c => "٠١٢٣٤٥٦٧٨٩".indexOf(c)).match(/^(.*?)[\s:=]*(-?\d+(?:[.,]\d+)?)\s*(%?)\s*$/); return m ? { n: m[1].trim(), v: +m[2].replace(",", "."), pc: !!m[3] } : { n: String(s).trim(), v: 0 }; };
// a line drawn by hand, as far as k
export function hand(g, pts, k, w, col) { const n = Math.max(2, Math.ceil((pts.length - 1) * k) + 1); g.strokeStyle = col; g.lineWidth = w; g.lineCap = g.lineJoin = "round"; g.beginPath(); pts.slice(0, n).forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); }
const curve = (a, b, c, n = 30) => [...Array(n + 1)].map((_, i) => { const t = i / n, q = 1 - t; return [q * q * a[0] + 2 * q * t * b[0] + t * t * c[0], q * q * a[1] + 2 * q * t * b[1] + t * t * c[1]]; });
function person(g, x, y, r, col) { g.fillStyle = col; g.beginPath(); g.arc(x, y - r * .22, r * .3, 0, TAU); g.fill(); g.beginPath(); g.ellipse(x, y + r * .52, r * .52, r * .36, 0, Math.PI, TAU); g.fill(); }
function cursor(g, x, y, s) { g.save(); g.translate(x, y); g.scale(s, s); shade(g, 3, .4); g.fillStyle = "#fff"; g.strokeStyle = DARK; g.lineWidth = .09; g.lineJoin = "round"; g.beginPath(); for (const [a, b] of [[0, 0], [0, 1.4], [.34, 1.1], [.58, 1.62], [.82, 1.51], [.59, 1], [1.02, .97]]) g.lineTo(a, b); g.closePath(); g.fill(); flat(g); g.stroke(); g.restore(); }

// n: name; d: usual seconds; f: what can be written in it; at: usual place; snd: its quiet sound [kind, when]; w: other ways to say it; full: covers the picture
export const MG = {
  title: { n: "عنوان متحرّك", d: 3.5, f: ["text", "sub"], x: .5, y: .3, snd: ["whoosh", 0], w: "عنوان تيتر title" }, lower: { n: "شريط الاسم", d: 4, f: ["text", "sub"], x: .5, y: .7, snd: ["whoosh", 0], w: "شريط اسم بطاقة lower third" },
  list: { n: "نقاط", d: 6, f: ["text", "items"], x: .5, y: .45, snd: ["pop", .5], w: "نقاط نقط قائمة ليستة لستة list" }, count: { n: "عدّاد", d: 3.5, f: ["to", "text"], x: .5, y: .4, snd: ["rise", 0], w: "عداد يعد ارقام رقم counter" },
  ring: { n: "نسبة", d: 3.5, f: ["to", "text"], x: .5, y: .4, snd: ["whoosh", 0], w: "نسبة بالمية percent" }, chart: { n: "رسم بياني", d: 5, f: ["text", "items"], x: .5, y: .45, snd: ["whoosh", .2], w: "بياني احصائيات غراف جدول chart graph" },
  arrow: { n: "سهم", d: 2.5, f: ["text"], x: .5, y: .5, snd: ["whoosh", 0], w: "سهم فلاش arrow" }, circle: { n: "دايرة", d: 2.5, f: ["text"], x: .5, y: .45, snd: ["whoosh", 0], w: "دايرة دائرة حوط circle" },
  follow: { n: "زرّ تابعني", d: 3.5, f: ["text"], x: .5, y: .72, snd: ["click", 1.25], w: "تابعني تابعوني اشترك فولو ابوني زر follow subscribe" }, progress: { n: "شريط الوقت", d: 0, f: [], x: .5, y: .5, w: "شريط وقت تقدم بروغريس progress", full: 1 },
  quote: { n: "كلمة كبيرة", d: 4, f: ["text", "sub"], x: .5, y: .45, snd: ["whoosh", 0], w: "مقولة قولة حكمة كوتة quote" }, wipe: { n: "دخلة أشكال", d: 1, f: [], x: .5, y: .5, snd: ["whoosh", 0], w: "انتقال اشكال wipe", full: 1 },
  intro: { n: "مقدّمة", d: 3, f: ["text", "sub"], x: .5, y: .5, snd: ["boom", .15], w: "مقدمة بداية انترو افتتاح intro", full: 1 }, outro: { n: "خاتمة", d: 3.5, f: ["text", "sub"], x: .5, y: .5, snd: ["whoosh", 0], w: "خاتمة نهاية اوترو outro", full: 1 },
  actor: { n: "شخص يحكي", d: 6, f: [], x: .5, y: 1, w: "" },
  slate: { n: "مشهد بكتابة", d: 3.2, f: ["text", "sub"], x: .5, y: .5, w: "", full: 1 },
};
// openings and endings: a dark page that comes as a circle, with shapes flying out of its middle
function page(g, W, H, k, col, u, seed) {
  const R = Math.hypot(W, H) / 2 * k; g.save(); g.beginPath(); g.arc(W / 2, H / 2, R * 1.06, 0, TAU); g.fillStyle = col; g.fill(); g.beginPath(); g.arc(W / 2, H / 2, R, 0, TAU); g.clip(); const v = g.createRadialGradient(W / 2, H * .42, 0, W / 2, H / 2, Math.hypot(W, H) * .6); v.addColorStop(0, "#262c38"); v.addColorStop(1, "#0d0f14"); g.fillStyle = v; g.fillRect(0, 0, W, H);
  const S = Math.min(W, H); for (let i = 0; i < 16; i++) { const p = on(u, .1 + h(i, seed) * .15, .9), a = i / 16 * TAU + h(i, 2) * .3, r = p * (.36 + h(i, 3) * .1), z = S * (.012 + h(i, 4) * .025), x = W / 2 + Math.cos(a) * r * W, y = H / 2 + Math.sin(a) * r * H + Math.sin(u * 1.5 + i) * S * .008; g.save(); g.translate(x, y); g.rotate(u * (h(i, 5) - .5) * 1.6 + i); g.globalAlpha = .9 * p; g.fillStyle = g.strokeStyle = i % 3 ? col : "#fff"; g.lineWidth = z * .3; if (i % 4 === 0) { g.beginPath(); g.arc(0, 0, z, 0, TAU); g.stroke(); } else if (i % 4 === 1) { box(g, -z, -z * .22, z * 2, z * .44, z); g.fill(); } else if (i % 4 === 2) { g.beginPath(); g.moveTo(0, -z); g.lineTo(z, z * .8); g.lineTo(-z, z * .8); g.closePath(); g.stroke(); } else { g.beginPath(); g.arc(0, 0, z * .5, 0, TAU); g.fill(); } g.restore(); }
}
const DRAW = {
  title(g, W, H, o, u, k, S, c) {
    const m = set(g, o.text, S * .125, W * .84, 3), hh = m.lines.length * m.lh; shade(g, m.size, .6); rise(g, m, 0, 0, u, k, "#fff", c); flat(g); const w = Math.min(S * .34, m.lines[0]?.w || 0) * on(u, .25, .6) * k, y = hh / 2 + m.size * .12; g.fillStyle = c; box(g, -w / 2, y, w, m.size * .1, 99); g.fill();
    if (o.sub) { const q = set(g, o.sub, S * .05, W * .78, 2, 600), p = on(u, .45, .5) * k; g.globalAlpha *= p; shade(g, q.size * 1.6, .7); plain(g, q, 0, y + m.size * .3 + q.lh * q.lines.length / 2 + (1 - p) * S * .03, "#fff", c); }
  },
  lower(g, W, H, o, u, k, S, c) {
    const m = set(g, o.text, S * .066, W * .66, 1), q = o.sub && set(g, o.sub, S * .042, W * .66, 1, 600), rtl = m.dir === "rtl" ? 1 : -1, w = Math.max(m.lines[0]?.w || 0, q?.lines[0]?.w || 0) + S * .11, hh = S * (q ? .172 : .118), a = on(u, 0, .5) * out(k), b = on(u, .12, .55) * out(clamp(k * 1.3 - .3)), bar = S * .016, X = rtl > 0 ? w / 2 : -w / 2;
    g.fillStyle = c; box(g, X - (rtl > 0 ? 0 : bar), -hh / 2 * a, bar, hh * a, 99); g.fill(); g.save(); g.beginPath(); const L = w * b; g.rect(rtl > 0 ? X - L : X, -hh, L, hh * 2); g.clip(); g.fillStyle = "rgba(14,17,23,.88)"; box(g, -w / 2 - (rtl > 0 ? 0 : -bar * .4), -hh / 2, w - bar * .4, hh, S * .02); g.fill();
    const s = (1 - on(u, .22, .55)) * S * .12 * rtl; plain(g, m, s, q ? -hh * .19 : 0, "#fff", c); if (q) { font(g, q.size, 600); plain(g, q, s * 1.4, hh * .24, c); } g.restore();
  },
  list(g, W, H, o, u, k, S, c, d) {
    const it = (o.items || []).slice(0, 6), t = o.text && set(g, o.text, S * .08, W * .8, 2), rh = S * .125, top = -(it.length * rh) / 2, step = clamp((d - 1.6) / Math.max(1, it.length), .18, .9); if (t) { shade(g, t.size, .6); rise(g, t, 0, top - t.lh * t.lines.length / 2 - S * .035, u, k, "#fff", c); flat(g); }
    const ms = it.map(x => set(g, x, S * .055, W * .62, 1, 700)), w = Math.max(...ms.map(m => m.lines[0]?.w || 0), S * .3) + S * .2, rtl = dirOf(it.join(" ") || "ا") === "rtl" ? 1 : -1;
    ms.forEach((m, i) => { const s = (t ? .4 : .1) + i * step, p = on(u, s, .5), e = out(clamp(k * 1.5 - i * .08)), y = top + (i + .5) * rh; if (p <= 0) return; g.save(); g.globalAlpha *= Math.min(1, p * 1.5) * e; g.translate((1 - p) * S * .25 * rtl + (1 - e) * S * .2 * -rtl, y); g.fillStyle = "rgba(14,17,23,.84)"; box(g, -w / 2, -rh * .42, w, rh * .84, rh * .42); g.fill(); const x = (w / 2 - rh * .42) * rtl, r = rh * .29 * on(u, s + .12, .45, back); g.fillStyle = c; g.beginPath(); g.arc(x, 0, Math.max(0, r), 0, TAU); g.fill(); hand(g, [[x - r * .45, r * .02], [x - r * .28, r * .19], [x - r * .1, r * .36], [x + r * .18, -r * .02], [x + r * .5, -r * .36]], on(u, s + .3, .3), r * .24, over(c)); font(g, m.size, 700); plain(g, m, -rtl * rh * .3, 0, "#fff", c); g.restore(); });
  },
  count(g, W, H, o, u, k, S, c, d) {
    const a = o.from || 0, z = o.to ?? 100, p = on(u, .1, Math.min(d * .55, 2.2), t => 1 - (1 - t) ** 3), big = S * .24, s = (.7 + .3 * on(u, 0, .5, back)) * (.8 + .2 * k), beat = a > z && a - z <= 20 && Number.isInteger(a) && Number.isInteger(z) ? Math.min(a - z, u / ((d - .2) / (a - z + 1))) : null, txt = beat != null ? num(a - Math.floor(beat), z) : num(a + (z - a) * p, z), un = o.unit ? (/^\p{L}/u.test(o.unit) ? " " : "") + o.unit : ""; g.globalAlpha *= Math.min(1, u * 5) * k; g.scale(s, s); font(g, big, 900); g.direction = "ltr"; g.textAlign = "center"; g.textBaseline = "middle"; const full = g.measureText(num(z, z) + un).width, f = Math.min(1, W * .84 / full); g.save(); g.scale(f, f); shade(g, big, .6); const hit = beat != null ? 0 : on(u, .1 + Math.min(d * .55, 2.2), .35, t => Math.sin(t * Math.PI)); const beats = beat != null && beat % 1 < .45 ? .22 * (1 - on(beat % 1, 0, .45, out)) : 0; g.scale(1 + hit * .06 + beats, 1 + hit * .06 + beats); g.fillStyle = c; g.fillText(txt + un, 0, 0); flat(g); g.restore();
    if (o.text) { const m = set(g, o.text, S * .068, W * .8, 2, 700); shade(g, m.size * 1.4, .7); rise(g, m, 0, big * f * .62 + m.lh * m.lines.length / 2, u - .2, k, "#fff", c); }
  },
  ring(g, W, H, o, u, k, S, c, d) {
    const z = clamp(o.to ?? 75, 0, 100), p = on(u, .15, Math.min(d * .5, 1.6), io), r = S * .21 * (.6 + .4 * on(u, 0, .5, back)) * (.7 + .3 * k); g.globalAlpha *= Math.min(1, u * 5) * k; g.fillStyle = "rgba(14,17,23,.84)"; g.beginPath(); g.arc(0, 0, r * 1.24, 0, TAU); g.fill(); g.lineCap = "round"; g.lineWidth = r * .2; g.strokeStyle = "rgba(255,255,255,.14)"; g.beginPath(); g.arc(0, 0, r, 0, TAU); g.stroke(); g.strokeStyle = c; g.beginPath(); g.arc(0, 0, r, -TAU / 4, -TAU / 4 + TAU * z / 100 * p + .001); g.stroke(); font(g, r * .62, 900); g.direction = "ltr"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#fff"; g.fillText(num(z * p, z) + "%", 0, r * .04);
    if (o.text) { const m = set(g, o.text, S * .068, W * .8, 2, 700); shade(g, m.size * 1.4, .7); rise(g, m, 0, r * 1.36 + m.lh * m.lines.length / 2, u - .25, k, "#fff", c); }
  },
  chart(g, W, H, o, u, k, S, c) {
    const it = (o.items || []).slice(0, 6).map(pair), max = Math.max(...it.map(x => Math.abs(x.v)), 1e-6), w = Math.min(W * .84, S * .9), rh = S * .125, t = o.text && set(g, o.text, S * .07, w * .92, 2), th = t ? t.lh * t.lines.length + S * .03 : 0, hh = it.length * rh + th + S * .07, a = on(u, 0, .45); g.globalAlpha *= a * k; g.translate(0, (1 - a) * S * .06); g.fillStyle = "rgba(14,17,23,.88)"; box(g, -w / 2, -hh / 2, w, hh, S * .035); g.fill();
    const rtl = dirOf(it.map(x => x.n).join(" ") || "ا") === "rtl" ? 1 : -1, y0 = -hh / 2 + S * .035 + th, bw = w - S * .1, top = it.reduce((q, x, i) => x.v > it[q].v ? i : q, 0); if (t) rise(g, t, 0, -hh / 2 + S * .04 + t.lh * t.lines.length / 2, u - .1, 1, "#fff", c);
    it.forEach((x, i) => { const p = on(u, .3 + i * .12, .9), y = y0 + i * rh, L = Math.max(S * .02, bw * .98 * Math.abs(x.v) / max * p), e = bw / 2 * rtl; const m = set(g, x.n || " ", S * .042, bw * .7, 1, 700); g.save(); g.globalAlpha *= on(u, .25 + i * .12, .4); g.textBaseline = "middle"; g.textAlign = rtl > 0 ? "right" : "left"; g.direction = m.dir; g.fillStyle = "#fff"; font(g, m.size, 700); g.fillText(x.n, e, y + rh * .24); g.textAlign = rtl > 0 ? "left" : "right"; g.direction = "ltr"; g.fillStyle = i === top ? c : "#cfd4dc"; font(g, S * .044, 900); g.fillText(num(x.v * p, x.v) + (x.pc ? "%" : ""), -e, y + rh * .24); g.fillStyle = "rgba(255,255,255,.1)"; box(g, -bw / 2, y + rh * .54, bw, rh * .24, 99); g.fill(); g.fillStyle = i === top ? c : "#8f98a6"; box(g, rtl > 0 ? e - L : e, y + rh * .54, L, rh * .24, 99); g.fill(); g.restore(); });
  },
  arrow(g, W, H, o, u, k, S, c) {
    // its point is the place that is shown; it comes from the side where there is room
    const sx = (o.x ?? .5) > .5 ? -1 : 1, sy = (o.y ?? .5) > .35 ? -1 : 1, w = S * .02, r = S * .3, j = Math.sin(u * 7) * S * .01 * on(u, .6, .3); g.globalAlpha *= k; g.translate(sx * (S * .02 + j), sy * (S * .02 + j)); const a = [sx * r, sy * r * .9], q = curve(a, [sx * r * .15, sy * r * .95], [0, 0]), p = on(u, 0, .5, io), t = on(u, .42, .25); shade(g, S * .1, .45); hand(g, q, p, w * 1.9, "#fff"); flat(g); hand(g, q, p, w, c); if (t > 0) { const z = S * .075 * t, n = Math.atan2(q[26][1], q[26][0]); for (const [ww, col] of [[w * 1.9, "#fff"], [w, c]]) { g.strokeStyle = col; g.lineWidth = ww; g.lineCap = g.lineJoin = "round"; g.beginPath(); g.moveTo(Math.cos(n + .55) * z, Math.sin(n + .55) * z); g.lineTo(0, 0); g.lineTo(Math.cos(n - .55) * z, Math.sin(n - .55) * z); g.stroke(); } }
    if (o.text) { const m = set(g, o.text, S * .065, W * .5, 2), x = clamp(o.x * W + a[0], (m.lines[0]?.w || 0) / 2 + S * .05, W - (m.lines[0]?.w || 0) / 2 - S * .05) - o.x * W; shade(g, m.size * 1.4, .7); rise(g, m, x, a[1] + sy * (m.lh * m.lines.length / 2 + S * .03), u - .1, k, "#fff", c); }
  },
  circle(g, W, H, o, u, k, S, c) {
    const r = S * .2, n = 64, q = [...Array(n + 1)].map((_, i) => { const a = -2 + i / n * TAU * 1.13, z = r * (1 + Math.sin(a * 2.3) * .05 + i / n * .09); return [Math.cos(a) * z * 1.1, Math.sin(a) * z * .92]; }), p = on(u, 0, .7, io), s = 1 + Math.sin(u * 5) * .012; g.globalAlpha *= k; g.scale(s, s); shade(g, S * .1, .45); hand(g, q, p, S * .026, "#fff"); flat(g); hand(g, q, p, S * .015, c);
    if (o.text) { const m = set(g, o.text, S * .068, W * .8, 2), up = (o.y ?? .5) > .7 ? -1 : 1; shade(g, m.size * 1.4, .7); rise(g, m, 0, up * (r * 1.12 + m.lh * m.lines.length / 2), u - .45, k, "#fff", c); }
  },
  follow(g, W, H, o, u, k, S, c) {
    const tap = 1.25, done = u > tap, m = set(g, o.text || "تابعني", S * .062, W * .5, 1), m2 = set(g, "متابَع", S * .062, W * .5, 1), w0 = (m.lines[0]?.w || 0) + S * .26, w1 = (m2.lines[0]?.w || 0) + S * .26, f = on(u, tap, .35, io), w = w0 + (w1 - w0) * f, hh = S * .13, press = 1 - .1 * Math.sin(clamp((u - tap + .12) / .3) * Math.PI), s = on(u, 0, .55, back) * press * (k < 1 ? out(k) : 1); if (s <= 0) return; g.save(); g.scale(s, s); shade(g, S * .2, .5); g.fillStyle = done ? "#f3f4f6" : c; box(g, -w / 2, -hh / 2, w, hh, 99); g.fill(); flat(g); const col = done ? DARK : over(c), q = done ? m2 : m; font(g, q.size); plain(g, q, -S * .045, S * .004, col); const x = w / 2 - S * .072;
    if (done) hand(g, [[x - S * .024, S * .002], [x - S * .007, S * .02], [x + S * .027, -S * .02]], on(u, tap + .1, .3), S * .012, "#1f9d55"); else { g.save(); g.translate(x, 0); person(g, 0, 0, S * .046, col); g.restore(); } g.restore();
    if (done) for (let i = 0; i < 12; i++) { const p = on(u, tap, .7), a = i / 12 * TAU; g.globalAlpha = (1 - p) * k; g.fillStyle = i % 2 ? c : "#fff"; g.beginPath(); g.arc(Math.cos(a) * (w * .5 + p * S * .12), Math.sin(a) * (hh * .5 + p * S * .12), S * .011 * (1 - p * .5), 0, TAU); g.fill(); }
    const a = on(u, .55, .6, io), b = on(u, tap + .45, .4, io); if (a > 0 && b < 1) { g.globalAlpha = k * (1 - b); cursor(g, S * (.3 - .22 * a) + b * S * .1, S * (.32 - .3 * a) + b * S * .1, S * .055 * (1 - .15 * Math.sin(clamp((u - tap + .12) / .3) * Math.PI))); }
  },
  progress(g, W, H, o, u, k, S, c, d) { const y = S * .025, w = W - y * 2, b = S * .011; g.fillStyle = "rgba(255,255,255,.3)"; box(g, y, y, w, b, 99); g.fill(); g.fillStyle = c; box(g, y, y, Math.max(b, w * clamp(u / d)), b, 99); g.fill(); },
  quote(g, W, H, o, u, k, S, c) {
    const m = set(g, o.text, S * .1, W * .8, 5), hh = m.lines.length * m.lh, p = on(u, 0, .5, back); g.save(); g.globalAlpha *= k; g.translate(0, -hh / 2 - S * .09); g.scale(p, p); g.fillStyle = c; for (const x of [-.055, .055]) { g.beginPath(); g.arc(x * S, 0, S * .036, 0, TAU); g.fill(); g.beginPath(); g.moveTo(x * S - S * .036, 0); g.quadraticCurveTo(x * S - S * .036, -S * .06, x * S + S * .02, -S * .07); g.lineTo(x * S + S * .02, -S * .045); g.quadraticCurveTo(x * S, -S * .04, x * S, 0); g.fill(); } g.restore(); shade(g, m.size, .65); rise(g, m, 0, 0, u - .15, k, "#fff", c, .09); flat(g);
    if (o.sub) { const q = set(g, o.sub, S * .05, W * .7, 1, 600), a = on(u, .6 + m.n * .06, .5) * k; g.globalAlpha *= a; shade(g, q.size * 1.6, .7); plain(g, q, 0, hh / 2 + S * .06, c); }
  },
  wipe(g, W, H, o, u, k, S, c, d) { const cols = [c, "#fff", DARK], q = u / d, L = Math.hypot(W, H) * 1.15; g.translate(W / 2, H / 2); g.rotate(-.5); cols.forEach((col, i) => { const a = io(clamp((q - i * .07) / .43)), b = io(clamp((q - .5 - i * .07) / .36)); if (a <= b) return; g.fillStyle = col; g.fillRect(-L / 2 + L * b, -L, L * (a - b), L * 2); }); },
  intro(g, W, H, o, u, k, S, c, d) {
    const z = 1 - on(u, d - .6, .6, io), a = on(u, 0, .45, io); page(g, W, H, Math.min(a, 1) * z, c, u, 1); const m = set(g, o.text || " ", S * .14, W * .82, 3), e = clamp((d - .55 - u) / .3); g.translate(W / 2, H * .47); rise(g, m, 0, 0, u - .35, e, "#fff", c, .09); const y = m.lines.length * m.lh / 2 + m.size * .14, w = S * .3 * on(u, .7, .5) * e; g.fillStyle = c; box(g, -w / 2, y, w, S * .012, 99); g.fill(); if (o.sub) { const q = set(g, o.sub, S * .055, W * .76, 2, 600), p = on(u, .85, .5) * e; g.globalAlpha *= p; plain(g, q, 0, y + S * .03 + q.lh * q.lines.length / 2 + (1 - p) * S * .03, "#fff", c); } g.restore();
  },
  outro(g, W, H, o, u, k, S, c) {
    page(g, W, H, on(u, 0, .6, io), c, u, 5); const m = set(g, o.text || "شكراً على المشاهدة", S * .115, W * .82, 3); g.save(); g.translate(W / 2, H * .42); rise(g, m, 0, 0, u - .45, 1, "#fff", c, .09); g.restore(); g.translate(W / 2, H * .42 + m.lines.length * m.lh / 2 + S * .15); if (u > .9) DRAW.follow(g, W, H, { text: o.sub || "تابعني" }, u - .9, 1, S, c); g.restore();
  },
  slate,
};
// ---------------------------------------------------------------- free designs: layers with their own shape, entrance and key moments
const IN = ["pop", "up", "down", "left", "right", "fade", "draw", "spin", "wipe", "none"], LOOP = ["spin", "float", "pulse", "swing", "shake", "none"], KIND = ["rect", "circle", "ring", "line", "tri", "star", "heart", "text", "emoji"];
const f = (v, a, b, d) => Number.isFinite(+v) && v !== null && v !== "" ? clamp(+v, a, b) : d; export const hex = c => /^#[0-9a-f]{6}$/i.test(c || "") ? c.toLowerCase() : null;
// only what can be drawn is kept (the same limits as motion_ok() in server/studio.py)
export function design(layers) {
  return (Array.isArray(layers) ? layers : []).filter(l => l && KIND.includes(l.k)).slice(0, 24).map(l => ({ k: l.k, x: f(l.x, -.5, 1.5, .5), y: f(l.y, -.5, 1.5, .5), w: f(l.w, .005, 3, .3), h: f(l.h, .005, 3, .3), c: hex(l.c) || "#ffffff", ...(hex(l.c2) && { c2: hex(l.c2) }), r: f(l.r, 0, 1, .2), a: f(l.a, 0, 1, 1), rot: f(l.rot, -720, 720, 0), line: f(l.line, 0, .2, 0), ...(/text|emoji/.test(l.k) && { text: String(l.text || "").slice(0, 120), size: f(l.size, .015, .8, .08) }), t: f(l.t, 0, 60, 0), ...(f(l.to, 0, 60, 0) && { to: f(l.to, 0, 60, 0) }), in: IN.includes(l.in) ? l.in : "pop", out: IN.includes(l.out) ? l.out : "fade", loop: LOOP.includes(l.loop) ? l.loop : "none", ...(Array.isArray(l.keys) && l.keys.length && { keys: l.keys.filter(q => q && Number.isFinite(+q.t)).slice(0, 12).map(q => ({ t: f(q.t, -60, 60, 0), ...Object.fromEntries([["x", -.5, 1.5], ["y", -.5, 1.5], ["s", 0, 8], ["rot", -1440, 1440], ["a", 0, 1]].filter(([n]) => q[n] != null && Number.isFinite(+q[n])).map(([n, a, b]) => [n, clamp(+q[n], a, b)])) })).sort((a, b) => a.t - b.t) }) })).filter(l => !/text|emoji/.test(l.k) || l.text.trim());
}
// 6.3 the parts of one drawn thing (a rocket: its body, its nose, its fire) come one after the other and then move with the same moments: these are counted from the start of the animation, so the thing stays whole
export function whole(layers) {
  const l = (Array.isArray(layers) ? layers : []).filter(Boolean), at = x => Math.max(0, +x.t || 0), sig = x => Array.isArray(x.keys) && x.keys.length > 1 && x.keys.every(q => q && Number.isFinite(+q.t)) ? x.keys.map(q => (+q.t).toFixed(2)).join() : "", by = {}; for (const x of l) if (sig(x)) (by[sig(x)] ??= []).push(x);
  return l.map(x => { const w = by[sig(x)]; if (!w) return x; const first = Math.min(...x.keys.map(q => +q.t)), low = Math.min(...w.map(at)), move = w.length > 1 && w.some(y => at(y) !== low) ? at(x) - (low > .5 && first < low - .05 ? low : 0) : at(x) > .5 && first >= at(x) ? at(x) : 0; return move ? { ...x, keys: x.keys.map(q => ({ ...q, t: +(+q.t - move).toFixed(3) })) } : x; });
}
function key(l, n, u, d) { const q = (l.keys || []).filter(z => z[n] != null); if (!q.length) return d; if (u <= q[0].t) { const p = q[0].t > 0 ? io(clamp(u / q[0].t)) : 1; return d + (q[0][n] - d) * p; } for (let i = 1; i < q.length; i++) if (u < q[i].t) return q[i - 1][n] + (q[i][n] - q[i - 1][n]) * io(clamp((u - q[i - 1].t) / Math.max(.01, q[i].t - q[i - 1].t))); return q.at(-1)[n]; }
export function layer(g, W, H, S, l, u, d) {
  const end = Math.min(l.to || d, d), v = u - l.t; if (v < 0 || u >= end) return; const a = l.in === "none" ? 1 : on(v, 0, .55, /pop|spin/.test(l.in) ? back : out), e = l.out === "none" ? 0 : io(clamp(1 - (end - u) / .35)), w = l.w * S, hh = l.h * S; g.save(); g.globalAlpha *= clamp(key(l, "a", v, l.a)) * (/draw|wipe|none/.test(l.in) ? 1 : clamp(v / .2)) * (/fade|up|down|left|right/.test(l.out) ? 1 - e : 1);
  let x = key(l, "x", v, l.x) * W, y = key(l, "y", v, l.y) * H, s = key(l, "s", v, 1), r = key(l, "rot", v, l.rot) * Math.PI / 180; const go = (n, q) => { const z = S * .22 * q; if (n === "up") y += z; if (n === "down") y -= z; if (n === "left") x += z; if (n === "right") x -= z; if (/pop|spin/.test(n)) s *= Math.max(0, 1 - q); if (n === "spin") r -= q * Math.PI; }; go(l.in, 1 - a); if (e) go(l.out, l.out === "up" || l.out === "down" || l.out === "left" || l.out === "right" ? -e : e);
  if (l.loop === "spin") r += v * TAU / 5; if (l.loop === "float") y += Math.sin(v * 2.2 + l.x * 9) * S * .014; if (l.loop === "pulse") s *= 1 + .05 * Math.sin(v * 5); if (l.loop === "swing") r += Math.sin(v * 3) * .12; if (l.loop === "shake") r += Math.sin(v * 24) * .04;
  g.translate(x, y); g.rotate(r); g.scale(s, s); const p = l.in === "draw" ? on(v, 0, .8, io) : 1; if (l.in === "wipe" || l.out === "wipe" && e) { const q = l.in === "wipe" ? on(v, 0, .6, io) : 1, z = Math.max(w, W); g.beginPath(); g.rect(z / 2 - z * q, -H, z * q * (l.out === "wipe" ? 1 - e : 1), H * 2); g.clip(); }
  let fill = l.c; if (l.c2) { const v2 = g.createLinearGradient(-w / 2, -hh / 2, w / 2, hh / 2); v2.addColorStop(0, l.c); v2.addColorStop(1, l.c2); fill = v2; } g.fillStyle = g.strokeStyle = fill; g.lineWidth = (l.line || .012) * S; g.lineCap = g.lineJoin = "round"; const paint = len => { if (l.line || p < 1) { if (p < 1) { g.setLineDash([len, len]); g.lineDashOffset = len * (1 - p); } g.stroke(); g.setLineDash([]); if (!l.line && p > .6) { g.globalAlpha *= (p - .6) / .4; g.fill(); } } else g.fill(); };
  if (l.k === "text") { const m = set(g, l.text, l.size * S, Math.max(w, l.w > .3 ? 0 : W * .86) || W * .86, 5); if (l.in === "draw") { const n = Math.ceil(m.n * p); m.lines.forEach(q => { q.l = q.l.filter(z => z.n < n); }); } l.in === "up" ? (g.globalAlpha = Math.max(g.globalAlpha, 1 - e), g.translate(0, -S * .22 * (1 - a)), rise(g, m, 0, 0, v, 1, l.c, l.c2 || ACCENT)) : plain(g, m, 0, 0, l.c, l.c2 || ACCENT); }
  else if (l.k === "emoji") { font(g, l.size * S); g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(l.text, 0, 0); }
  else if (l.k === "rect") { box(g, -w / 2, -hh / 2, w, hh, l.r * Math.min(w, hh) / 2 * 2); paint((w + hh) * 2); }
  else if (l.k === "circle") { g.beginPath(); g.ellipse(0, 0, w / 2, (l.h ? hh : w) / 2, -TAU / 4, 0, TAU); paint(Math.PI * Math.max(w, hh)); }
  else if (l.k === "ring") { g.lineWidth = (l.line || .02) * S; g.beginPath(); g.arc(0, 0, w / 2, -TAU / 4, -TAU / 4 + TAU * Math.max(.001, p)); g.stroke(); }
  else if (l.k === "line") { g.lineWidth = (l.line || Math.min(l.h, .03)) * S; const q = l.in === "draw" ? p : 1; g.beginPath(); g.moveTo(-w / 2, 0); g.lineTo(-w / 2 + w * q, 0); g.stroke(); }
  else if (l.k === "tri") { g.beginPath(); g.moveTo(0, -hh / 2); g.lineTo(w / 2, hh / 2); g.lineTo(-w / 2, hh / 2); g.closePath(); paint(w + hh * 2.3); }
  else if (l.k === "star") { g.beginPath(); for (let i = 0; i < 10; i++) { const q = i % 2 ? w * .21 : w / 2, z = -TAU / 4 + i / 10 * TAU; g.lineTo(Math.cos(z) * q, Math.sin(z) * q); } g.closePath(); paint(w * 4); }
  else if (l.k === "heart") { const z = w / 2.4; g.beginPath(); g.moveTo(0, z * .9); g.bezierCurveTo(-z * 1.5, -z * .2, -z * .7, -z * 1.2, 0, -z * .35); g.bezierCurveTo(z * .7, -z * 1.2, z * 1.5, -z * .2, 0, z * .9); paint(w * 3.4); }
  g.restore();
}
// 9.7 the ones of a cinema film (js/epicart.js)
Object.assign(MG, PRO, EPIC); Object.assign(DRAW, PAINT, ART);
// o = { mg, at, d, x, y, s, text... } on the timeline; t = now. sq: 6.5 a drawing made in a square page (js/gym.js): it keeps its form in every format
export function motion(g, W, H, o, t) {
  const u = t - o.at, k = clamp((o.d - u) / .4), S = Math.min(W, H), c = hex(o.color) || ACCENT; if (u < 0 || u >= o.d) return; g.save(); g.filter = "none";
  if (o.mg === "pen") { try { Pen.draw(g, W, H, o, u, o.d); } finally { g.restore(); } return; }
  try { if (o.mg === "free") { const s = o.s ?? 1; g.translate(W * (o.x ?? .5), H * (o.y ?? .5)); g.scale(s, s); g.translate(-W / 2, -H / 2); if (o.sq) { g.translate((W - S) / 2, (H - S) / 2); for (const l of o.layers || []) layer(g, S, S, S, l, u, o.d); } else for (const l of o.layers || []) layer(g, W, H, S, l, u, o.d); } else if (MG[o.mg]) { if (!MG[o.mg].full) { g.translate(W * (o.x ?? MG[o.mg].x), H * (o.y ?? MG[o.mg].y)); g.scale(o.s ?? 1, o.s ?? 1); } DRAW[o.mg](g, W, H, o, u, k, S, c, o.d); } } finally { g.restore(); }
}
// ---------------------------------------------------------------- a page that moves by itself, for a video made only of drawing
export const WALLS = { night: ["ليلي", "#0f1424", "#26315c", "#6d5dfc", "#ffb52e"], sun: ["غروب", "#3a1230", "#c2403c", "#ff9a3d", "#ffe08a"], sea: ["بحر", "#06283d", "#0f6a8b", "#2fd3c9", "#fff3c9"], rose: ["وردي", "#3b1236", "#a02c6e", "#ff7eb6", "#ffd9a8"], paper: ["ورقة", "#f4efe4", "#e6dcc8", "#ff7a4d", "#2b4c7e"], leaf: ["أخضر", "#07261d", "#0f5c43", "#46c98b", "#ffe08a"] };
export function wall(g, W, H, k, t) {
  const [, a, b, c, e] = WALLS[k] || WALLS.night, S = Math.min(W, H), L = Math.hypot(W, H); g.save(); const v = g.createLinearGradient(W * (.5 + .4 * Math.sin(t * .2)), 0, W * (.5 - .4 * Math.sin(t * .2)), H); v.addColorStop(0, b); v.addColorStop(1, a); g.fillStyle = v; g.fillRect(0, 0, W, H);
  for (let i = 0; i < 3; i++) { const x = W * (.5 + .45 * Math.sin(t * (.22 + i * .07) + i * 2.1)), y = H * (.5 + .42 * Math.cos(t * (.18 + i * .05) + i * 1.7)), r = L * (.3 + i * .05), q = g.createRadialGradient(x, y, 0, x, y, r), col = i === 1 ? e : c; q.addColorStop(0, col + (k === "paper" ? "30" : "48")); q.addColorStop(1, col + "00"); g.fillStyle = q; g.fillRect(0, 0, W, H); }
  const n = Math.ceil(W / S * 12), z = S / 12, sh = t * S * .02 % z; g.fillStyle = k === "paper" ? "rgba(43,76,126,.13)" : "rgba(255,255,255,.1)"; for (let y = -1; y < H / z + 1; y++) for (let x = -1; x <= n; x++) { g.beginPath(); g.arc(x * z + sh, y * z + sh, S * .0028, 0, TAU); g.fill(); }
  for (let i = 0; i < 9; i++) { const p = (h(i, 2) + t * .035 * (.5 + h(i, 1))) % 1, x = h(i, 3) * W + Math.sin(t * .6 + i) * S * .03, y = H * (1.1 - p * 1.2), r = S * (.02 + h(i, 4) * .045); g.save(); g.translate(x, y); g.rotate(t * (h(i, 5) - .5) + i); g.globalAlpha = .5 * Math.sin(p * Math.PI); g.strokeStyle = i % 2 ? c : e; g.lineWidth = S * .005; g.beginPath(); if (i % 3 === 0) g.arc(0, 0, r, 0, TAU); else if (i % 3 === 1) g.roundRect(-r, -r, r * 2, r * 2, r * .3); else { g.moveTo(0, -r); g.lineTo(r, r * .8); g.lineTo(-r, r * .8); g.closePath(); } g.stroke(); g.restore(); } g.restore();
}
// 6.3 which page a request asks for: what it says about the background or the style first, then what it is about. A colour of a thing or of the writing («بدن أبيض», «الكتابة بيضا») isn't the page's, and «نحب» isn't «حب»
const PAGE = { night: "ليل ليلي نجوم نجمه نجم فضاء قمر قمره كواكب كوكب", sea: "بحر موج مواج", sun: "غروب شمس قهوه نار صحراء", rose: "حب عرس ورد رومانسي رومانسيه", leaf: "طبيعه غابه شجر", paper: "ورقه" }, SHADE = { night: "اسود سوداء سودا كحله اكحل داكن داكنه غامق غامقه", sea: "ازرق زرقاء زرقا بلو", sun: "دافي دافيه دافئه برتقالي برتقاليه", rose: "وردي ورديه روز", leaf: "اخضر خضراء خضرا", paper: "ابيض بيضاء بيضا فاتح فاتحه" };
export function pageFor(text) {
  const clean = s => s.toLowerCase().replace(/[\u064B-\u0652\u0640]/g, "").replace(/[أإآ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/ؤ/g, "و"), words = s => clean(s).split(/[^\u0621-\u064Aa-z]+/).filter(Boolean), bare = w => [w, w.replace(/^[وفبك]/, ""), w.replace(/^[وف]?(?:[بك]?ال|لل)/, "")], is = (w, l) => bare(w).some(q => l.split(" ").includes(q));
  const find = (s, sets) => { const l = words(s); for (let i = 0; i < l.length; i++) for (const m of sets) for (const k in m) if (is(l[i], m[k]) && !(m === SHADE && l.slice(Math.max(0, i - 2), i).some(w => /كتاب|كتيب|كلام|عنوان|لون|رييسي|زر/.test(w)))) return k; return null; };
  const about = String(text || "").split(/[\n.!؟;]+|،(?=\s*(?:و?ال)?(?:كتاب|لون|موسيق|عنوان))/), page = about.filter(s => /خلفي|الجو |صفح/.test(clean(s)) && !/تتبدل|تبدل|تولي|ترجع|نرجعو|مشهد|scene/.test(clean(s))), style = about.filter(s => /ستيل|الوان|اجواء/.test(clean(s)));
  for (const s of [...page, ...style]) { const k = find(s, [SHADE, PAGE]); if (k) return k; } return find(text, [PAGE]) || "night";
}

// 10.2 where one of the drawn ones really falls: painted small in the middle of a sheet of its own, its ink measured once. -> [left, right, top, bottom] in parts of the picture, or null
const seen = new Map(); let sheet = null;
export function inked(o, [w, h], any) {
  if (!any && !PRO[o.mg] || !MG[o.mg] || MG[o.mg].full || typeof document === "undefined") return null; const W = Math.round(w > h ? 200 : 200 * w / h), H = Math.round(W * h / w), k = JSON.stringify([o.mg, o.text, o.sub, o.items, o.from, o.to, o.unit, o.stars, face, W, H]), s = o.s ?? 1; let r = seen.get(k);
  if (r === undefined) {
    sheet ??= document.createElement("canvas"); sheet.width = W * 2; sheet.height = H * 2; const g = sheet.getContext("2d", { willReadFrequently: true }), d = Math.max(3, MG[o.mg].d || 4); g.translate(W / 2, H / 2); try { motion(g, W, H, { ...o, at: 0, d, x: .5, y: .5, s: 1 }, d * .62); } catch { return null; }
    const p = g.getImageData(0, 0, W * 2, H * 2).data; let a = W * 2, b = -1, c = H * 2, e = -1; for (let y = 0, i = 3; y < H * 2; y++) for (let x = 0; x < W * 2; x++, i += 4) if (p[i] > 90) { if (x < a) a = x; if (x > b) b = x; if (y < c) c = y; e = y; }
    seen.set(k, r = b < 0 ? null : [a / W - 1, (b + 1) / W - 1, c / H - 1, (e + 1) / H - 1]); if (seen.size > 80) seen.delete(seen.keys().next().value);
  }
  const x = o.x ?? MG[o.mg].x, y = o.y ?? MG[o.mg].y; return r && [x + r[0] * s, x + r[1] * s, y + r[2] * s, y + r[3] * s];
}
