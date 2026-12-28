// 🎭 9.4 who talks on the screen, and with which voice: whatever voice lies under a drawn person or a photo on the timeline moves its lips, its head and its hands.
// The voice is listened to once (js/mouth.js), then every picture is only a drawing: moved, cut or replaced, it follows by itself.
import * as Mouth from "./mouth.js";
import { CAST, HIGH, person, planOf, poseAt } from "./actor.js";
import * as Face from "./talkface.js";
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), out = p => 1 - (1 - clamp(p)) ** 3, back = p => { p = clamp(p) - 1; return 1 + 2.1 * p * p * p + 1.1 * p * p; };
export { CAST }; export const isActor = o => o?.mg === "actor", people = P => P.over.filter(isActor), talkers = P => P.clips.filter(c => c.talk);
let env = null; export const lend = e => { env = e; Face.lend(e.cut); };          // { media: Map, decode(m) -> AudioBuffer, again(), cut(m, w, h) -> the person alone }
export const rig = (m, onStage) => m.rig ? Promise.resolve(m.rig) : Face.rigOf(m.img, m.w, m.h, onStage).then(r => m.rig = r), faces = () => Face.can();

// ------------------------------------------------------------------ what each sound says
const heard = new Map();                                       // media id + its words -> { tr } | { p }
const keyOf = m => m.id + "|" + (m.say || "");
function listen(m) { const k = keyOf(m); let q = heard.get(k); if (q) return q; q = {}; heard.set(k, q); if (heard.size > 80) heard.delete(heard.keys().next().value); q.p = (async () => { try { const b = await env.decode(m); await new Promise(r => setTimeout(r)); q.tr = Mouth.lips(Mouth.mono(b, 0, 600), m.say || ""); } catch (e) { console.warn(e); q.tr = null; } q.done = true; return q.tr; })(); return q; }
const isVoice = a => !a.music && !a.fx && a.vol > .02 && !a.off;
function voices(p) {
  const l = p.audio.filter(isVoice).map(a => ({ m: env.media.get(a.m), at: a.at, in: a.in, out: a.out })).filter(a => a.m); if (l.length) return l.sort((a, b) => a.at - b.at);
  let s = 0; for (const c of p.clips) { const d = c.out - c.in, z = c.speed || 1, m = env.media.get(c.m); if (m?.kind === "video" && !m.mute && c.vol > .05 && !c.bed && !c.curve && d < 240) l.push({ m, at: s, in: c.in, out: c.out, z }); s += d / z; } return l;
}
// all the voices of a project as one: what the lips do at each moment of the timeline, its words and its strong moments
const whole = new WeakMap(); let last = null;
export function voiceOf(p) {
  const l = voices(p), sig = l.map(a => [keyOf(a.m), a.at, a.in, a.out, a.z || 1].join()).join(";"); let q = whole.get(p) || (last?.sig === sig ? last : null); if (q?.sig === sig && q.ready) return q; const h = l.map(a => listen(a.m)), left = h.filter(x => !x.done); if (left.length) { if (!voiceOf.wait) { voiceOf.wait = true; Promise.all(left.map(x => x.p)).then(() => { voiceOf.wait = false; env.again?.(); }); } }
  const parts = l.map((a, i) => ({ ...a, z: a.z || 1, e: a.at + (a.out - a.in) / (a.z || 1), tr: h[i].tr })).filter(a => a.tr), find = t => parts.find(a => t >= a.at && t < a.e), zero = { o: 0, w: 0, r: 0, p: 0, f: 0, s: 0, l: 0, e: 0 }, words = [], beats = []; let laid = 0;
  for (const a of parts) { const go = s => a.at + (s - a.in) / a.z; for (const w of a.tr.words) if (w[1] > a.in + .02 && w[0] < a.out - .02) words.push([Math.max(a.at, go(w[0])), Math.min(a.e, go(w[1])), w[2]]); for (const b of a.tr.beats) if (b > a.in && b < a.out) beats.push(go(b)); laid += a.tr.laid ? 1 : 0; }
  q = { sig, ready: !left.length, parts, tr: { dur: Math.max(0, ...parts.map(a => a.e)), laid, words: words.sort((a, b) => a[0] - b[0]), beats: beats.sort((a, b) => a - b), at: t => { const a = find(t); return a ? a.tr.at(a.in + (t - a.at) * a.z) : zero; }, loud: t => { const a = find(t); return a ? a.tr.loud(a.in + (t - a.at) * a.z) : 0; } }, plans: new Map() }; if (q.ready) { whole.set(p, q); last = q; } return q;
}
export function acting(p, style = 1, seed = 1) { const v = voiceOf(p), k = style + "|" + seed; let pl = v.plans.get(k); if (!pl) { pl = planOf(v.tr, style, seed); v.plans.set(k, pl); } return { tr: v.tr, plan: pl, ready: v.ready }; }
// the times of the words of one sound, for the writing that follows them (nothing to ask the server)
export async function wordsOf(m) { const t = await listen(m).p; return t?.laid ? t.words : []; }
// …and cut into short lines, three or four words each, as they are said
export async function linesOf(m, most = 22) {
  const l = await wordsOf(m), given = String(m.say || "").split(/\s+/).filter(w => /[\p{L}\d]/u.test(w)), out = []; let q = null; l.forEach((w, i) => { const s = given.length === l.length ? given[i].replace(/[*«»"]/g, "") : w[2], ends = q && /[.!?؟،,:;]$/.test(q.l.at(-1)); if (!q || q.l.length >= 4 || q.l.join(" ").length + s.length >= most || w[0] - q.e > .4 || ends && q.l.length > 1) { q = { s: w[0], l: [], w: [] }; out.push(q); } q.l.push(s); q.w.push([w[0], w[1]]); q.e = w[1]; });
  for (let i = 1; i < out.length; i++) { const a = out[i - 1], b = out[i]; for (let k = 0; k < 3; k++) if ((b.l.length === 1 && a.l.length > 2 || a.l.length > 1 && /^(?:في|على|علي|من|مع|و|عن|كل|يا|باش|ما|إلى|حتى|متاع|هاو|هاي|اللي)$/.test(a.l.at(-1))) && b.s - a.e < .4) { b.l.unshift(a.l.pop()); b.w.unshift(a.w.pop()); b.s = b.w[0][0]; a.e = a.w.at(-1)[1]; } }        // no word alone on its line, and none that leans on the next one at the end
  return out.map((q, i) => { const at = Math.max(0, q.s - .06), end = Math.min(out[i + 1] ? out[i + 1].s - .07 : Infinity, q.e + .45); return { text: q.l.join(" ").replace(/[،,.;:]+$/, ""), at: +at.toFixed(3), d: +Math.max(.25, end - at).toFixed(3), w: q.w.map(([a, b]) => [+(a - at).toFixed(3), +(b - at).toFixed(3)]) }; });
}
export async function ready(p) { if (!people(p).length && !talkers(p).length) return; for (let i = 0; i < 3; i++) { const v = voices(p); await Promise.all(v.map(a => listen(a.m).p)); if (voiceOf(p).ready) break; } await Promise.all(talkers(p).map(c => { const m = env.media.get(c.m); return m?.rig && Face.open(m).catch(() => {}); })); }

// ------------------------------------------------------------------ the drawn person on the picture
// o = { mg: "actor", who, at, d, x (its middle), y (where it is cut, 1: the bottom of the picture), s, style, ring, col, still (no entrance), from [x, y, s] }
export const sizeOf = (W, H) => Math.min(H * (W > H ? .8 : .64), W * 1.1);
const seedOf = o => 1 + [...String(o.seed ?? o.who ?? "")].reduce((a, c) => a * 31 + c.charCodeAt(0) & 1023, 7) % 97;
export const looks = o => { const c = CAST[o.who] || CAST.leila; return o.col || o.top ? { ...c, ...(o.col && { c: o.col }), ...(o.top && { top: o.top }) } : c; };
export function draw(g, W, H, o, t, p, whole1 = false) {
  const c = looks(o), a = acting(p, o.style ?? 1, seedOf(o)), u = t - o.at, left = o.at + o.d - t; let x = o.x ?? .5, y = o.y ?? 1, s = o.s ?? 1; if (o.from && u < .55 && !whole1) { const k = out(u / .55); x = o.from[0] + (x - o.from[0]) * k; y = o.from[1] + (y - o.from[1]) * k; s = o.from[2] + (s - o.from[2]) * k; }
  const comes = whole1 || o.still || o.from ? 1 : back(u / .5), goes = whole1 || o.stay ? 1 : out(left / .3), z = sizeOf(W, H) / HIGH * s, q = { ...poseAt(t, a.tr, a.plan, { smile: o.smile }), t }; g.save(); g.filter = "none"; g.globalAlpha *= clamp(comes * 2) * clamp(goes * 1.6);
  if (o.ring) { const R = Math.min(W, H) * .235 * s, X = x * W, Y = Math.min(y, 1) * H, k = .3 + .7 * comes * goes; g.translate(X, Y); g.scale(k, k); const v = g.createLinearGradient(0, -R, 0, R), col = o.ring === true ? "#ffb52e" : o.ring; v.addColorStop(0, "#ffffff"); v.addColorStop(1, col); g.save(); g.shadowColor = "rgba(0,0,0,.4)"; g.shadowBlur = R * .22; g.shadowOffsetY = R * .06; g.fillStyle = v; g.beginPath(); g.arc(0, 0, R, 0, Math.PI * 2); g.fill(); g.restore(); g.save(); g.beginPath(); g.moveTo(-R * 2, 0); g.lineTo(-R * 2, -R * 2.6); g.lineTo(R * 2, -R * 2.6); g.lineTo(R * 2, 0); g.lineTo(R, 0); g.arc(0, 0, R, 0, Math.PI); g.closePath(); g.clip(); const zz = R / 372; g.translate(0, R * 1.5); g.scale(zz, zz); person(g, c, q); g.restore(); g.strokeStyle = "#fff"; g.lineWidth = R * .055; g.beginPath(); g.arc(0, 0, R, 0, Math.PI); g.stroke(); g.restore(); return; }
  g.translate(x * W, Math.max(1, y) * H + 14 * z + (1 - comes * goes) * HIGH * z * .5); g.scale(z, z); const v = g.createRadialGradient(0, -430, 60, 0, -430, 520); v.addColorStop(0, "rgba(10,12,20,.30)"); v.addColorStop(1, "rgba(10,12,20,0)"); g.fillStyle = v; g.fillRect(-540, -960, 1080, 1060); person(g, c, q); g.restore();
}
// where it is on the picture, for the finger and for what must not be hidden: [x0, y0, x1, y1] from 0 to 1
export function boxOf(o, W, H) { const s = o.s ?? 1; if (o.ring) { const R = Math.min(W, H) * .235 * s; return [(o.x ?? .5) - R / W, Math.min(o.y ?? 1, 1) - R * 1.35 / H, (o.x ?? .5) + R / W, Math.min(o.y ?? 1, 1) + R / H]; } const z = sizeOf(W, H) / HIGH * s; return [(o.x ?? .5) - 210 * z / W, Math.max(1, o.y ?? 1) - HIGH * z / H, (o.x ?? .5) + 210 * z / W, 1]; }

export const hearing = m => listen(m).p, photoFrame = (m, q, t, most) => Face.frame(m, q, t, most);

// ------------------------------------------------------------------ a real photo that talks (js/talkface.js)
export function face(c, m, t, p, most) { if (!c.talk || !m?.rig) return null; const a = acting(p, c.talk.style ?? 1, 11), q = poseAt(t, a.tr, a.plan, {}); return Face.frame(m, q, t, most, c.talk); }
