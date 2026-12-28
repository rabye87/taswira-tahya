// 🧪 8.0 inventing, in the talk (js/forge.js makes, tries and keeps; this is the conversation about it): «اخترعلي مؤثر سحري» shows three that move on the
// person's own picture, the AI writes others meanwhile, and the one that is tapped is put in the video and becomes a button of its own.
// Beside it the maker of buttons: «زيد زر ينحّي السكوت ويزيد موسيقى». And what can't be made yet: the nearest thing is done, and the wish is kept.
import * as F from "./forge.js";
import { FX } from "./effects.js";
import { LOOKS, PASS } from "./pass.js";
import * as Lib from "./library.js";
const plain = Lib.plain;
let last = null, seq = 0;
export const mine = F.mine, setUp = F.setUp, plainOf = F.plainOf, today = F.today, can = F.can, drop = F.drop, rename = F.rename, keep = x => { const n = F.mine().length, y = F.keep(x); if (F.mine().length > n) F.learn(y, 1); return y; }, known = q => { const p = plain(q).split(" ").map(Lib.bare).join(" "); return [...Object.values(FX).flatMap(v => [v.n, ...String(v.w || "").split(" ")]), ...Object.values(PASS), ...Object.values(LOOKS).map(l => Array.isArray(l) ? l[0] : l?.n || "")].some(x => plain(x).split(" ").map(Lib.bare).join(" ") === p); };
export const asks = text => F.asks(text, known); export const firm = F.firm;
// «غيرهم», «وحدة أخرى», «زيد اخترع»: about the last inventions, while they are what is being talked about
export function more(text) { const k = plain(text); return !!last && Date.now() - last.at < 15 * 6e4 && last.talk() && /^(?:(?:و|لا|باهي|زيد|زيدلي|زيدني|هات|هاتلي|وريني|اعطيني|عاود|نحب) )*(?:غيرهم|غيرها|غيرو|اخرين|حاجه اخري|حاجه غيرها|وحده اخري|واحد اخر|ثلاثه اخرين|اخترع|اخترعلي|اخترع اخرين|عاود اخترع|ما عجبونيش|ما عجبتنيش|ما عجبنيش|ما عجبوني(?:ش)?)$/.test(k); }

// d: { ag, S, log(t), pics(pass) -> { pic, other }, use(x, want), talk() -> is it still about it, waits(list) }
export async function invent(d, text, want, again = false) {
  const old = again ? last : null; want = old?.want || want; const turn = old ? old.turn + 1 : 0, my = last = { want, turn, not: old ? old.not : F.mine().map(x => x.of?.join()).filter(Boolean), at: Date.now(), n: ++seq, talk: d.talk, say: want.text || "" };
  if (old) for (const x of old.shown || []) if (!x.kept) F.learn(x, -.4); const { pic, other } = await d.pics(want.pass), l = []; if (!F.can()) return { say: "التلفون هذا ما ينجّمش يحسب مؤثرات جديدة، أما عندي 22 مؤثر حاضرين يخدمو عليه:", shelf: true };
  for (const x of F.invent(want.text, { n: 10, pass: want.pass, tone: want.tone, turn, not: my.not })) { my.not.push(x.key); if (l.some(q => q.n === x.n)) { if (l.filter(q => q.n.startsWith(x.n)).length > 1) continue; x.n += " 2"; } if (F.trial(x, pic, other).ok) l.push(x); if (l.length === 3) break; } my.shown = l;
  const what = want.pass ? "دخلات" : want.tone ? "ألوان" : "مؤثرات"; d.log(`${old ? "هاو" : "اخترعتلك"} ${l.length} ${what}${old ? " أخرين" : ""}${want.text && want.text.length < 32 ? ` على «${want.text}»` : ""}. يتحرّكو ${!d.has() ? "قدّامك" : want.pass ? "على تصاورك" : "على تصويرتك"}: اضغط على اللي يعجبك.`);
  const pick = (x, b) => { for (const q of box.children) q.classList.toggle("on", q === b); x.kept = 1; my.at = Date.now(); return d.use(name(x, want), want); }, box = F.show(d.ag, l, pic, other, pick); d.waits(l.map((x, i) => [x.n, () => pick(x, box.children[i])]));
  if (d.S.hasId?.() && !d.S.late("8.0") && navigator.onLine) write(d, my, pic, other, box, pick); return { box };
}
const name = (x, want) => { const said = String(want.text || "").replace(/^(?:متاع|كيما|كيف|ب) /, "").trim(), all = [...Object.values(FX).map(v => v.n), ...Object.values(PASS)]; if (!x.id && !x.ai && said.length > 2 && said.length <= 22) { let n = said, i = 2; while (all.includes(n)) n = `${said} ${i++}`; x.n = n; } return x; };
// what the AI writes meanwhile: read, tried and measured like the others; a wrong one is sent back once with what is wrong
async function write(d, my, pic, other, box, pick) {
  const kind = my.want.pass ? "pass" : my.want.tone ? "tone" : "fx", note = d.ag.log("", "والـAI يكتب في أخرين من مخّو، يجيو وحدهم..."); note.className = "by"; let got = 0, l = [];
  try { l = await d.S.invent(my.want.text, kind, F.mine().slice(0, 6).map(x => x.n)); } catch { note.remove(); return; }
  for (const [i, y] of l.entries()) { if (my !== last && !box.isConnected) break; let x = { n: String(y.n || "اختراع").slice(0, 34), say: y.say, gl: y.gl, ai: 1, ...(my.want.pass && { pass: 1 }), w: my.want.text }, t = F.trial(x, pic, other); if (!t.ok && i < 2 && /compile|ends|nothing|flat|slow/.test(t.why)) try { const z = (await d.S.invent(my.want.text, kind, [], { code: x.gl, why: t.more || WHY[t.why] || t.why }))[0]; if (z) { x = { ...x, n: String(z.n || x.n).slice(0, 34), gl: z.gl }; t = F.trial(x, pic, other); } } catch {} if (!t.ok) continue; F.add(d.ag, box, [x], pic, other, pick); got++; }
  if (got) { note.textContent = got > 1 ? `زاد ${got} كتبهم الـAI بالكود، توّا.` : "زاد واحد كتبو الـAI بالكود، توّا."; d.waits([...my.shown.map((x, i) => [x.n, () => pick(x, box.children[i])]), ...[...box.children].slice(my.shown.length).map(b => [b.textContent, () => b.click()])]); d.ag.hold?.(null); } else note.remove();
}
const WHY = { ends: "at p = 0. it must return exactly from(uv) and at p = 1. exactly to(uv)", nothing: "nothing can be seen: the picture stays the same", flat: "the picture disappears: it becomes one flat colour", slow: "too slow: fewer tex() calls and smaller loops" };

// no picture yet: a small painted one, so that something can be shown at once
export function scene(k) {
  const c = document.createElement("canvas"), W = c.width = 270, H = c.height = 480, g = c.getContext("2d"), v = g.createLinearGradient(0, 0, 0, H); for (const [p, q] of k ? [[0, "#16314f"], [.55, "#4b7fa6"], [1, "#dfe9ee"]] : [[0, "#2b3f73"], [.5, "#e58a5b"], [.62, "#ffd08a"], [1, "#274c63"]]) v.addColorStop(p, q); g.fillStyle = v; g.fillRect(0, 0, W, H);
  g.fillStyle = k ? "#fff6dd" : "#fff0c9"; g.beginPath(); g.arc(W * (k ? .3 : .66), H * (k ? .2 : .5), k ? 26 : 34, 0, 7); g.fill(); g.fillStyle = k ? "#f4f6f7" : "#1d3a4c"; if (k) { for (const [x, y, w, h] of [[10, 250, 90, 230], [88, 210, 76, 270], [160, 270, 110, 210]]) { g.fillStyle = "#f2f5f6"; g.fillRect(x, y, w, h); g.fillStyle = "#1f6fb0"; g.beginPath(); g.arc(x + w / 2, y, w * .34, Math.PI, 0); g.fill(); g.fillRect(x + w / 2 - 11, y + 60, 22, 44); } } else { g.fillRect(0, H * .62, W, H * .38); g.fillStyle = "rgba(255,214,150,.55)"; for (let i = 0; i < 9; i++) g.fillRect(W * .66 - 30 + (i % 3) * 7, H * .64 + i * 16, 60 - i * 3, 3); }
  g.fillStyle = "#15202b"; g.beginPath(); g.arc(W * .4, H * .56, 27, 0, 7); g.fill(); g.beginPath(); g.ellipse(W * .4, H * .82, 58, 100, 0, 0, 7); g.fill(); return c;
}

// ------------------------------------------------------------------ 🔘 a button of the person's own
const DO = { "يزيد": "زيد", "تزيد": "زيد", "ينحي": "نحي", "تنحي": "نحي", "يكتب": "اكتب", "تكتب": "اكتب", "يعمل": "اعمل", "تعمل": "اعمل", "يخدم": "اخدم", "يحط": "حط", "تحط": "حط" };
// «ينحّي السكوت ويزيد موسيقى» -> «نحّي السكوت و زيد موسيقى»
export const order = t => t.split(/\s+/).filter(Boolean).map((w, i) => { const m = w.match(/^(و)?(.+)$/), k = plain(m[2]); return (m[1] && (DO[k] || /^[يت]/.test(k)) ? "و " : m[1] || "") + (DO[k] || (/^[يت][\u0621-\u064A]{2,}$/.test(k) && (i === 0 || m[1]) ? m[2].slice(1).replace(/^[\u064B-\u0652]+/, "") : m[2])); }).join(" ").replace(/\s+/g, " ").trim();
const MAKE = /^(?:زيد|زيدلي|زيدني|زيدلنا|اعمل|اعملي|اعمللي|اعملنا|اصنع|اصنعلي|اخترع|اخترعلي|ابتكر|ابتكرلي|نحب|حط|حطلي|ركب|ركبلي|دير|ديرلي|ابني|ابنيلي)$/, BTN = /^(?:ال)?(?:زر|زره|زرار|بوتون|بوتونه|button|bouton|اداه|خدمه|مهاره|skill|اختصار|بلوغين|plugin)$/, APP = "(?:ال)?(?:منصه|تطبيق|مونتاج|ابليكاسيون|app)", NAMED = /^(?:اسمو|اسمها|سميه|سميها|يتسمي|تتسمي)$/, DOES = /^(?:باش|اللي|و?[يت][\u0621-\u064A]{2,})$/;
// -> { name, body } or null; body "" when they didn't say what it does
export function button(text) {
  let raw = String(text || "").replace(/\s+/g, " ").trim(), nm = ""; if (raw.length > 260) return null; const q = raw.match(/[«"“]([^»"”]{2,34})[»"”]/); if (q && (BTN.test(plain(raw.slice(0, q.index).trim().split(" ").at(-1))) || NAMED.test(plain(raw.slice(0, q.index).trim().split(" ").at(-1))))) { nm = q[1].trim(); raw = raw.replace(q[0], " ").replace(/\s+/g, " ").replace(/ (?:اسمو|اسمها|سمّ?يه|سمّ?يها)(?= |$)/, ""); }
  raw = raw.replace(/[«»"“”:،,.!]/g, " ").replace(/\s+/g, " ").trim(); const W = raw.split(" "), k = W.map(plain); if (!MAKE.test(k[0])) return null; let i = 1, btn = false, app = false, thing = false;
  for (; i < k.length; i++) { if (/^(?:لي|لنا|معايا|واحد|وحده|جديد|جديده)$/.test(k[i])) continue; if (BTN.test(k[i])) { btn = true; continue; } if (k[i] === "حاجه") { thing = true; continue; } if (new RegExp(`^(?:لل|ل|في|فال)${APP}$`).test(k[i])) { app = true; continue; } if (/^(?:في|ل|لل)$/.test(k[i]) && new RegExp(`^${APP}$`).test(k[i + 1] || "")) { app = true; i++; continue; } break; }
  if (!btn && !(app && (thing || DOES.test(k[i] || "")))) return null; if (!btn && i >= k.length && !thing) return null; const at = nm ? -1 : k.findIndex((w, j) => j >= i && NAMED.test(w)); let body = W.slice(i);
  if (at >= 0) { const rest = W.slice(at + 1), to = rest.findIndex((w, j) => j > 0 && DOES.test(plain(w))); if (at === i) { nm = rest.slice(0, to < 0 ? 4 : to).join(" "); body = to < 0 ? [] : rest.slice(to); } else { body = W.slice(i, at); nm = rest.slice(0, 5).join(" "); } }
  return { name: nm.replace(/^و /, "").slice(0, 34), body: body.join(" ").replace(/^(?:و?باش|اللي|متاع)\s+/, "").trim() };
}
const short = t => { const w = t.replace(/^(?:و\s)/, "").split(" ").filter(x => !/^(?:في|على|الفيديو|متاع|من)$/.test(x)).slice(0, 4).join(" "); return w.slice(0, 26); };
// d.try(ask) -> what the phone understands of it: { n: how many things, say }, or null
export function build(d, b, text) {
  const ask = order(b.body), t = d.try(ask); const nm = b.name || short(ask), had = Lib.mine().some(s => plain(s.n) === plain(nm)); if (!Lib.learn(nm, ask)) return null; d.changed();
  d.log(`${had ? "بدّلت الزر" : "صنعتلك زر"} «${nm}». يعمل: ${ask}. تلقاه لوطى في «أدواتي»، ولا تقول «${nm}» برك.${t ? "" : " شويّة منّو يلزمو الـAI في السرفار."}`); return { nm, ask };
}

// ------------------------------------------------------------------ 🧱 what doesn't exist yet
const KEPT = "wishes_v1", read = () => { try { return JSON.parse(localStorage.getItem(KEPT) || "[]"); } catch { return []; } };
export const wishes = read;
export function wish(S, text, near = "") { text = String(text || "").trim().slice(0, 160); if (text.length < 4) return 0; const l = read(), k = plain(text), x = l.find(q => plain(q.t) === k); if (x) { x.n++; x.at = Date.now(); } else l.unshift({ t: text, n: 1, at: Date.now() }); try { localStorage.setItem(KEPT, JSON.stringify(l.slice(0, 40))); } catch {} if (S.isOwner?.() && !S.late("8.0")) S.wish?.(text, near).catch(() => {}); return x ? x.n : 1; }
