// 🌱 8.1 the additions add themselves. Once a day, while nobody waits for anything, the platform grows by itself: what the server wrote during the night
// (server/forge.py «grow»: new effects, passages and colours, first of all for what was asked and wasn't there), and what this phone puts together out
// of its own parts after the person's taste. Each one is read, tried on the person's own picture and measured before it comes in; it is a button at once
// and is understood by its name. Nobody is asked. What came by itself and was never used makes room for the next ones; what the person made stays.
import * as F from "./forge.js";
const KEY = "grown_v1", ROOM = 14, read = () => { try { return { day: "", seen: [], l: [], used: [], said: "", ...JSON.parse(localStorage.getItem(KEY) || "{}") }; } catch { return { day: "", seen: [], l: [], used: [], said: "" }; } }, write = d => { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch {} };
export const today = () => { const d = new Date(); return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`; }, due = () => read().day !== today() && F.can();
// what was put in a project once is the person's from then on
export function used(ids) { const d = read(), n = [...ids].filter(i => d.l.some(x => x.id === i) && !d.used.includes(i)); if (n.length) { d.used = [...d.used, ...n].slice(-200); write(d); } }
let busy = false;
export async function grow(S, pics, rest = () => new Promise(r => setTimeout(r, 60))) {
  if (busy || !due()) return []; busy = true; const d = read(), got = []; try {
    const { pic, other } = await pics(true), names = () => new Set(F.mine().map(x => x.n)); let far = []; if (S && navigator.onLine && S.hasId() && !S.late("8.1")) far = await S.grown().catch(() => null) || [];
    const take = async (x, from) => { await rest(); if (names().has(x.n) || !F.trial(x, pic, other).ok) return false; const had = F.mine().length, y = F.keep(x); if (F.mine().length <= had && had < 40) return false; got.push({ id: y.id, n: x.n, k: x.pass ? "pass" : "fx", day: today(), ...(x.of1 && { of: x.of1 }), ...(from && { ai: 1 }) }); return true; };
    room(d, 4); for (const y of far.filter(y => y?.id && !d.seen.includes(y.id)).sort((a, b) => !!b.for - !!a.for).slice(0, 6)) { if (got.length > 2) break; d.seen = [...d.seen, y.id].slice(-120); await take({ n: String(y.n || "اختراع").slice(0, 34), gl: y.gl, w: String(y.for || y.say || "").slice(0, 80), ...(y.k === "pass" && { pass: 1 }), ...(y.for && { of1: String(y.for).slice(0, 80) }) }, true); }
    const n0 = Math.floor(Date.now() / 864e5), had = () => F.mine().map(x => x.of?.join()).filter(Boolean); for (const want of [{ pass: n0 % 2 === 0 }, { tone: n0 % 3 === 0, pass: false }]) { if (got.length > 2) break; for (const x of F.invent("", { seed: n0 * 977 + (want.pass ? 5 : 13), n: 6, not: had(), ...want })) if (await take(x)) break; }
    d.day = today(); d.l = [...got, ...d.l].slice(0, 60); d.used = read().used; write(d); return got;
  } finally { busy = false; }
}
// place for n more: the oldest of those that came by themselves and that nobody used
function room(d, n) { const auto = d.l.filter(x => !d.used.includes(x.id) && F.mine().some(m => m.id === x.id)); for (const x of auto.slice(Math.max(0, ROOM - n))) { F.forget(x.id); d.l = d.l.filter(q => q.id !== x.id); } }
// told once a day, in the talk: [{ id, n, k, of }]
export function news() { const d = read(); if (d.day !== today() || d.said === d.day) return []; const l = d.l.filter(x => x.day === d.day && F.mine().some(m => m.id === x.id)); if (l.length) { d.said = d.day; write(d); } return l; }
export const say = l => { const w = l.find(x => x.of); return (w ? `كنت طلبت «${w.of}» وما كانش موجود. زدتو وحدي: «${w.n}». ` : "") + (l.length > (w ? 1 : 0) ? `زدت وحدي اليوم: ${l.filter(x => x !== w).map(x => (x.k === "pass" ? "دخلة " : "") + `«${x.n}»`).join("، ")}.` : "") + " اضغط على واحد نجرّبوه."; };
// what came into the library on the server (js/library.js «came»): told once a day too -> { say, pics } or null
export function library(c) { if (!c) return null; const d = read(); if (d.lib === c.day) return null; d.lib = c.day; write(d); const w = [c.pics && `${c.pics} تصاور وفيديوات`, c.sounds && `${c.sounds} أصوات`].filter(Boolean); return { say: `وفي المكتبة زادو وحدهم اليوم: ${w.join(" و")}.`, pics: c.pics }; }
export const count = () => read().l.length;
