// 🎓 6.0 what the app learned from the person, and uses by itself the next time: the words they put in the place of others in a copied video, what they
// corrected in the words that were written for them, the letters they like. It is kept on the phone, in two places (Telegram may clear one of them).
// The person sees all of it in «شنوّة تعلّمت» and takes out what they don't want.
import { tx } from "./projects.js";
const KEY = "taste_v1", CARD = "taswira_card", MOST = 160, blank = () => ({ card: "", pairs: [], fixes: [], likes: {}, done: [] });
const js = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const load = () => ({ ...blank(), ...js(KEY, {}) });
function save(t) { const s = JSON.stringify(t); try { localStorage.setItem(KEY, s); } catch {} tx("kv", "readwrite", k => k.put(s, KEY)).catch(() => {}); return t; }
// at the start: what one of the two places lost comes back from the other
export async function wake() { if (localStorage.getItem(KEY)) return; const s = await tx("kv", "readonly", k => k.get(KEY)).catch(() => null); if (typeof s === "string") try { localStorage.setItem(KEY, s); } catch {} }

const flat = s => String(s || "").normalize("NFKC").toLowerCase().replace(/[\u064B-\u0652\u0640]/g, "").replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/[^\p{L}\p{N}]+/gu, " ").trim(), tidy = s => String(s || "").replace(/\s+/g, " ").trim(), words = s => /\p{L}{2}/u.test(s);
// ------------------------------------------------------------------ the person's project: what the new words are about
export const card = () => load().card || js(CARD, {}).text || "";
export function about(text) { const t = load(); t.card = tidy(text).slice(0, 300); try { localStorage.removeItem(CARD); } catch {} save(t); }
const who = () => flat(card().split(/[،,.:;\n(]/)[0]).split(" ").slice(0, 4).join(" ");      // what was learned for one project is not written in another one

// ------------------------------------------------------------------ words put in the place of others
const near = (a, b) => { if (a === b) return 0; let p = Array.from({ length: b.length + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const r = [i]; for (let j = 1; j <= b.length; j++) r[j] = Math.min(p[j] + 1, r[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); p = r; } return p[b.length]; }, nums = s => (s.match(/\d+/g) || []).join();
const mine = (t, w = who()) => t.pairs.filter(p => !p.for || p.for === w);
export function learn(from, to) {
  from = tidy(from); to = tidy(to); const k = flat(from); if (!words(from) || !to || flat(to) === k) return; const t = load(), w = who(), i = t.pairs.findIndex(p => p.k === k && p.for === w), was = i < 0 ? null : t.pairs.splice(i, 1)[0];
  t.pairs = [{ k, from, to, for: w, n: was?.to === to ? was.n + 1 : 1, at: Date.now() }, ...t.pairs].slice(0, MOST); save(t);
}
export function unlearn(from) { const t = load(), k = flat(from), n = t.pairs.length, w = who(); t.pairs = t.pairs.filter(p => p.k !== k || p.for && p.for !== w); if (t.pairs.length < n) save(t); }
// the words the person already put in the place of these; what was read a little otherwise is still the same line
export function known(from, l = mine(load())) {
  const k = flat(from); if (!words(from)) return ""; let best = l.find(p => p.k === k); if (!best && k.length > 7) { let d = Math.floor(k.length / 9) + .5; for (const p of l) if (Math.abs(p.k.length - k.length) < d + 1 && nums(p.k) === nums(k)) { const v = near(p.k, k); if (v < d) { d = v; best = p; } } } return best?.to || "";
}

// ------------------------------------------------------------------ what was written for the person, and what they made of it
// «قهوة ليلى» that became «Café Leïla»: the part that is other, when it is a few words and not a number
function part(was, to) { const a = tidy(was).split(" "), b = tidy(to).split(" "); while (a.length && b.length && flat(a[0]) === flat(b[0])) { a.shift(); b.shift(); } while (a.length && b.length && flat(a.at(-1)) === flat(b.at(-1))) { a.pop(); b.pop(); } const x = a.join(" "), y = b.join(" "); return a.length && b.length && a.length < 4 && b.length < 5 && flat(x).length > 2 && words(y) && !/\d/.test(x + y) ? [x, y] : null; }
export function fixed(was, to) {
  was = tidy(was); to = tidy(to); if (!was || !to || flat(was) === flat(to) && was === to) return; const t = load(), p = part(was, to), k = flat(p ? p[0] : was), i = t.fixes.findIndex(f => f.k === k && f.for === who()), old = i < 0 ? null : t.fixes.splice(i, 1)[0];
  t.fixes = [{ k, was, to, ...(p && { a: p[0], b: p[1] }), for: who(), n: p && old?.b === p[1] ? old.n + 1 : 1, at: Date.now() }, ...t.fixes].slice(0, 60); save(t);
}
// a mistake that was corrected is not made again: a name at once, another word when it was corrected twice
export function right(v) {
  let s = tidy(v); const w = who(), ab = flat(card()); for (const f of load().fixes) { if (!f.a || f.for && f.for !== w || !(f.n > 1 || ab.includes(flat(f.a)) || /[a-z]/i.test(f.b))) continue; const l = s.split(" "), n = f.a.split(" ").length, k = flat(f.a); for (let i = 0; i + n <= l.length; i++) if (flat(l.slice(i, i + n).join(" ")) === k) { l.splice(i, n, ...f.b.split(" ")); i += f.b.split(" ").length - 1; } s = l.join(" "); } return s;
}
// for the one who writes the new words (server/remake.py)
export const examples = () => { const t = load(), w = who(); return { done: mine(t, w).slice(0, 12).map(p => [p.from, p.to]), fixed: t.fixes.filter(f => !f.for || f.for === w).slice(0, 12).map(f => [f.was, f.to]) }; };

// ------------------------------------------------------------------ what they like, and a video that was finished: its words were right
export const liked = k => load().likes[k] ?? "", like = (k, v) => { const t = load(); if (v === "" || v == null) delete t.likes[k]; else t.likes[k] = v; save(t); };
export function kept(l, id) { for (const [from, to] of l) learn(from, to); const t = load(); if (!t.done.includes(id)) { t.done = [id, ...t.done].slice(0, 400); save(t); } }

// ------------------------------------------------------------------ all of it, to be seen and taken out
export const count = () => { const t = load(); return (card() ? 1 : 0) + Object.keys(t.likes).length + t.pairs.length + t.fixes.length + (js("agent_memory", {}).facts || []).length + js("orders_learned", []).filter(x => x.meant).length; };
const FONT = { wide: "بالخط العريض", round: "بالخط المدوّر", book: "بالخط الكلاسيكي", hand: "بخط اليد" }, LOOK = { cinema: "سينما", warm: "دافية", cool: "باردة", vivid: "حيّة", bw: "أبيض وأكحل" }, MUS = { calm: "هادية", hype: "حماسية", trap: "راب", cinema: "سينما", darb: "دربوكة" };
export async function list() {
  const t = load(), out = [], put = (g, x, drop) => { let q = out.find(o => o.g === g); if (!q) out.push(q = { g, l: [] }); q.l.push({ t: x, drop }); }, cut = (k, f) => () => { const q = load(); q[k] = q[k].filter(x => !f(x)); save(q); }; if (card()) put("مشروعك", card(), () => about(""));
  if (t.likes.font) put("ذوقك", `الكتابة الجديدة ${FONT[t.likes.font] || "بخط آخر"}`, () => like("font", "")); const s = js("studio_style", {}); if (s.n) { const l = [LOOK[s.look] && `ألوان ${LOOK[s.look]}`, MUS[s.music] && `موسيقى ${MUS[s.music]}`, s.zoom === false && "بلا تقريب"].filter(Boolean); if (l.length) put("ذوقك", `في المونتاج: ${l.join("، ")}`, () => localStorage.removeItem("studio_style")); }
  const M = await import("./memory.js").catch(() => null); for (const f of M?.facts() || []) put("قلتلنا نتفكّروهم", f.t, () => M.drop(f.t)); const A = await import("./mate.js").catch(() => null); if (A?.able()) for (const n of A.notes()) put(`${A.name() || "الوكيل متاعك"} يتفكّر عليك`, n, () => A.drop(n));
  for (const f of t.fixes) put("غلطات ما عادش نعاودوهم", `نكتبو «${f.b || f.to}» موش «${f.a || f.was}»`, cut("fixes", x => x.k === f.k && x.for === f.for));
  for (const l of js("orders_learned", []).filter(x => x.meant)) put("طلبات فهمناهم منّك", `كي تقول «${l.said}» نعملو «${l.meant}»`, () => { try { localStorage.setItem("orders_learned", JSON.stringify(js("orders_learned", []).filter(x => x.k !== l.k))); } catch {} });
  for (const p of t.pairs) put("كلام تعلّمناه منّك", `«${p.from}» يولّي «${p.to}»`, cut("pairs", x => x.k === p.k && x.for === p.for)); return { videos: t.done.length, groups: out };
}
const ALL = [KEY, CARD, "agent_memory", "orders_learned", "studio_style"];
export const all = () => ALL.map(k => [k, localStorage.getItem(k)]);
export function back(l) { for (const [k, v] of l) try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch {} save(load()); }
export async function clear() { const was = all(), { groups } = await list(); for (const g of groups) for (const x of g.l) x.drop(); return was; }
// the list on a page; on(): called when something was taken out
export async function show(box, on = () => {}) {
  const { videos, groups } = await list(), el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t) e.textContent = t; return e; }; box.replaceChildren(); if (!groups.length) { box.append(el("p", "tl-n", "مازلنا ما تعلّمنا شي عليك. كل كلمة تبدّلها بيدّك في فيديو، وكل غلطة تصلّحها، نتعلّموها ونكتبوها وحدنا في الفيديو اللي بعدو.")); return; }
  box.append(el("p", "tl-n", (videos ? `تعلّمناهم من ${videos === 1 ? "فيديو كمّلتو" : videos === 2 ? "زوز فيديوات كمّلتهم" : `${videos} ${videos < 11 ? "فيديوات" : "فيديو"} كمّلتهم`}. ` : "") + "نستعملوهم وحدنا، وفسّخ اللي ما عادش تحبّو."));
  for (const g of groups) { const s = el("section", "tl"), more = g.l.slice(6); s.append(el("h3", "", g.g)); const row = x => { const p = el("div", "tl-r"), b = el("button"); b.type = "button"; b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>'; b.setAttribute("aria-label", `انسى: ${x.t}`); b.onclick = () => { x.drop(); p.remove(); if (!s.querySelector(".tl-r")) s.remove(); on(); }; const t = el("span"); t.dir = "rtl"; for (const [i, w] of x.t.split(/«([^»]*)»/).entries()) t.append(i % 2 ? el("bdi", "", `«${w}»`) : w); p.append(t, b); return p; }; s.append(...g.l.slice(0, 6).map(row)); if (more.length) { const b = el("button", "tl-m", `وري الباقي (${more.length})`); b.type = "button"; b.onclick = () => { b.replaceWith(...more.map(row)); }; s.append(b); } box.append(s); }
}
