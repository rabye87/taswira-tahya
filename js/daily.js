// 📈 6.13 better than yesterday? Measured on this phone, never guessed:
//  · smarter: an exam of everyday Tunisian sentences that nothing here ever learned from (server/orders.json «exam»). How many of 100 are understood at once and rightly;
//  · quicker: how long the person really waited, from the order to its result, all orders of a day together;
//  · learned: how many sentences it knows by heart.
// One line a day is kept (localStorage «daily»), the first one of all is what the app could do before it began to learn like this.
import { grasp } from "./grasp.js";
import * as Known from "./known.js";
const KEY = "daily", read = () => { try { const d = JSON.parse(localStorage.getItem(KEY) || "null"); return d && Array.isArray(d.days) ? d : { days: [] }; } catch { return { days: [] }; } }, write = d => { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch {} };
export const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
function line(f) { const d = read(), t = today(); let x = d.days.find(q => q.d === t); if (!x) { x = { d: t }; d.days = [...d.days, x].slice(-60); } f(x, d); write(d); return x; }
// one order done: at once on the phone, or by the AI; ms = what the person waited
export function order(ai, ms) { if (!(ms >= 0 && ms < 3e5)) return; line(x => { x.n = (x.n || 0) + 1; x.ai = (x.ai || 0) + (ai ? 1 : 0); x.ms = Math.round((x.ms || 0) + ms); }); }

// the made-up project of the exam: three pieces, music, two texts, a sticker and an effect
const ROOM = () => ({ cursor: 4, dur: 20, ratio: "9:16", clips: [{ id: "c1", type: "video", start: 0, len: 8, vol: 1, speed: 1, look: "none" }, { id: "c2", type: "video", start: 8, len: 7, vol: 1, speed: 1, look: "none" }, { id: "c3", type: "image", start: 15, len: 5, vol: 1, speed: 1, look: "none" }], audio: [{ id: "m1", name: "هادية", start: 0, len: 20, vol: .55, music: true }],
  texts: [{ id: "t1", text: "مرحبا بيكم", t: 0, d: 6, pos: "low", size: 1 }], stickers: [{ id: "k1", t: 1, d: 2, e: "🔥", s: .2 }], effects: [{ id: "f1", kind: "snow", t: 0, d: 2, s: .6 }], photos: [], motions: [], silences: [[3, 4.2]], focus: [], seen: null });
export const ctx = known => ({ st: ROOM, focus: () => [], names: [], lastAct: null, one: null, undo: true, asked: "", ops: [], known });
const what = r => !r ? "" : JSON.stringify([r.runs || [], r.look || "", r.ops ? Known.sum(r.ops, ROOM()) : "", r.ask || "", !r.ops && !r.runs && !r.look && !r.ask ? r.say || "" : ""]);
const rest = () => new Promise(r => setTimeout(r, 0));
// -> { ok: how many of 100 are understood at once and rightly, bad: how many of 100 are done wrongly by a guess }
export async function exam(known = true) {
  await Known.warm(); const l = Known.exam(), go = t => { try { return grasp(t, ctx(known)); } catch { return null; } }; let ok = 0, bad = 0, of = 0, i = 0;
  for (const [c, s] of l) { if (i++ % 2) await rest(); const r = go(s); if (c === "-") { if (r?.known) bad++; continue; } of++; const n = Known.norm(s).n, w = what(go(n == null ? c : c.replace("#", n))); if (r && w && what(r) === w) ok++; else if (r?.known) bad++; }
  return of ? { ok: Math.round(ok / of * 100), bad: Math.round(bad / l.length * 100) } : null;
}
let going = null;
// today's line: asked once a day, and again when new sentences came
export function measure(again = false) {
  return going ??= (async () => {
    const d = read(), x = d.days.find(q => q.d === today()), said = Known.count(); if (!Known.exam().length) return null; if (!d.first) { const e = await exam(false); if (e) line((_, d) => { d.first = { d: today(), ok: e.ok, said: 0 }; }); }
    if (again || x?.ok == null || x.said !== said) { const e = await exam(); if (e) line(x => { x.ok = e.ok; x.said = said; }); } const r = report(), v = r.smart ?? r.smartAll; try { localStorage.setItem("daily_say", v ? `${v > 0 ? "▲" : "▼"} ${Math.abs(v)}%` : ""); } catch {} return r;
  })().finally(() => { going = null; });
}
const pct = (now, was) => was > 0 && now != null ? Math.round((now - was) / was * 100) : null, mean = x => x?.n ? x.ms / x.n / 1000 : null;
// what is shown and told: today, against the last day before it that was measured, and against the first one
export function report() {
  const { days, first = null } = read(), t = days.find(q => q.d === today()) || { d: today() }, back = f => days.filter(q => q.d < t.d && f(q)).at(-1) || null, a = back(q => q.ok != null), b = back(q => q.n > 2), sec = t.n ? mean(t) : null, f = days.find(q => q.n > 2 && q.d < t.d) || null;
  return { d: t.d, week: Array.from({ length: 7 }, (_, i) => { const w = new Date(); w.setDate(w.getDate() - 6 + i); const x = `${w.getFullYear()}-${String(w.getMonth() + 1).padStart(2, "0")}-${String(w.getDate()).padStart(2, "0")}`; return { d: x, ok: days.find(q => q.d === x)?.ok ?? null }; }), ok: t.ok ?? null, okWas: a?.ok ?? null, said: t.said ?? null, n: t.n || 0, atOnce: t.n ? t.n - (t.ai || 0) : 0, sec: sec == null ? null : Math.round(sec * 10) / 10, first, smart: a && t.ok != null ? pct(t.ok, a.ok) : null, more: a && t.said != null ? t.said - (a.said || 0) : null, moreP: a && t.said != null ? pct(t.said, a.said) : null, day: a?.d || b?.d || null, smartAll: first && t.ok != null ? pct(t.ok, first.ok) : null,
    quick: sec != null && b ? -pct(sec, mean(b)) : null, secWas: b ? Math.round(mean(b) * 10) / 10 : null, quickAll: sec != null && f && f !== b ? -pct(sec, mean(f)) : null };
}
