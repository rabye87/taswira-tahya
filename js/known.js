// 🧠 6.13 the sentences that the app knows by heart. The strict rules (orders.js, clause.js, hear.js) know the words; people say the same thing in a hundred other ways («المزيكا مغطّية عليّا» = «نقص الموسيقى»).
// Each sentence here is tied to one plain order that the rules carry out, so it is done at once, on the phone, with no AI and no waiting. They come from three places:
//  · server/orders.json comes with the app;   · the training ground finds new ones every day and proves them (server/gym_words.py);
//  · this phone: when the AI understood a sentence and what it did was left in place, the sentence is known from then on (learn()).
import { plain } from "./library.js";
import { clear, cuts, row, tag } from "./hear.js";
const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k) || "null") ?? d; } catch { return d; } }, write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };
const OWN = "known_own", FAR = "known_far", MOST = 400;                 // this phone's sentences: [{ k, c } or { k, off }], newest first; the server's: { stamp, l: { order: [k...] } }
let base = [], test = [], exact = new Map(), rows = [], heads = new Map(), dirty = true, model = null, ready = null;

// one spelling for one sentence, its number taken out: «طيّر زوز ثواني من البداية» -> «طير # ثواني من البدايه», 2
export function norm(text) {
  let n = null, many = false; const k = row(clear(String(text).replace("#", "3"))).k.replace(/ثانيه/g, "ثواني").replace(/\d+(?:[.:]\d+)?/g, m => { if (n != null) many = true; n = +m; return "#"; }).replace(/[^\p{L}#]+/gu, " ").trim();
  return { k, n, many };
}
const SMALL = new Set("متاع متاعي متاعو تاع هذا هذي هاذا هاذي توا بالله بربي يعيشك خويا راهو راهي راني زاده برك نحب نحبو نحبها نحبهم باش هكا مازال ياسر برشا شويه شوي لو سمحت من فضلك".split(" "));
// the sentence as marks: pieces of 2 to 4 letters of each word (so «الكتيبة», «كتيبتي» and «كتابه» are near each other), and what the words are about, as far as hear.js knows them
function marks(k) {
  const m = new Map(), add = x => m.set(x, (m.get(x) || 0) + 1); for (const w of k.split(" ")) { if (!w) continue; if (!SMALL.has(w)) { const t = w === "#" ? "" : tag(w); if (t && t !== "?") { add("~" + t); add("~" + t); } } const s = ` ${w} `; for (let n = 2; n < 5; n++) for (let i = 0; i + n <= s.length; i++) add(s.slice(i, i + n)); }
  return m;
}
// a small model that is made again on the phone whenever there are new sentences (a naive Bayes over the marks, some milliseconds): the more sentences, the better it guesses the next one
function weigh(m, idf = model.idf) { const v = []; let s = 0; for (const [x, n] of m) { const w = (1 + Math.log(n)) * (idf.get(x) ?? 0); if (w) { v.push([x, w]); s += w * w; } } s = Math.sqrt(s) || 1; for (const q of v) q[1] /= s; return v; }
// (in steps: whoever makes it may rest between them)
function* learnt(list) {
  const df = new Map(), model0 = { idf: new Map(), c: [], w: new Map(), z: [] }; const at = new Map(); let step = 0; for (const r of list) { for (const x of (r.m ??= marks(r.k)).keys()) df.set(x, (df.get(x) || 0) + 1); if (++step % 40 === 0) yield; } for (const [x, n] of df) model0.idf.set(x, Math.log((1 + list.length) / (1 + n)) + 1);
  const cnt = []; for (const r of list) { let i = at.get(r.c); if (i == null) { i = model0.c.length; at.set(r.c, i); model0.c.push(r.c); cnt.push({ n: 0, k: 0 }); } cnt[i].k++; for (const [x, w] of weigh(r.m, model0.idf)) { let a = model0.w.get(x); if (!a) model0.w.set(x, a = new Map()); a.set(i, (a.get(i) || 0) + w); cnt[i].n += w; } if (++step % 60 === 0) yield; }
  const A = .02, V = df.size; yield; model0.z = cnt.map(q => Math.log(q.n + A * V)); model0.p = cnt.map(q => Math.log(q.k / list.length)); model0.a = Math.log(A); for (const a of model0.w.values()) { for (const [i, w] of a) a.set(i, Math.log(w + A) - model0.a); if (++step % 3000 === 0) yield; } return model0;
}
function guess(k, most = 4) {
  const v = weigh(marks(k)), s = model.c.map((_, i) => model.p[i] * .3); let sum = 0; for (const [x, w] of v) { sum += w; const a = model.w.get(x); if (a) for (const [i, l] of a) s[i] += w * l; } for (let i = 0; i < s.length; i++) s[i] += sum * (model.a - model.z[i]);
  return s.map((x, i) => [model.c[i], x]).sort((a, b) => b[1] - a[1]).slice(0, most);
}
function build() {
  dirty = false; model = null; exact = new Map(); rows = []; heads = new Map(base.map(b => [b.c, b])); const far = read(FAR, {}).l || {}, own = read(OWN, []), off = new Set(own.filter(x => x.off).map(x => x.k));
  const put = (k, c, from) => { if (!k || off.has(k) || exact.has(k)) return; exact.set(k, { c, from }); rows.push({ c, k, from }); };
  for (const x of own) if (x.c && heads.has(x.c)) put(x.k, x.c, "own"); for (const b of base) { b.k ??= [...b.c === "-" ? [] : [b.c], ...b.w].map(s => norm(s).k); for (const k of b.k) put(k, b.c, "app"); } for (const [c, l] of Object.entries(far)) if (heads.has(c) && Array.isArray(l)) for (const k of l) put(k, c, "far");
}
const fresh = () => { if (dirty) build(); if (!model) { const g = learnt(rows); let x; do x = g.next(); while (!x.done); model = x.value; } };
// the same ahead of time and in small pieces, so that nothing on the screen stops: after opening, and after new sentences came
const rest = () => new Promise(r => setTimeout(r, 0));
export async function warm() { if (dirty) build(); if (model || !base.length) return; const l = rows, g = learnt(l); for (;;) { const x = g.next(); if (l !== rows || model) return; if (x.done) { model = x.value; return; } await rest(); } }
const fill = (c, n) => n == null ? c : c.replace("#", n), able = (c, n) => c.includes("#") === (n != null);
// «المزيكا مغطّية عليّا» -> «نقص الموسيقى»: exactly a known sentence
export function same(text) { if (dirty) build(); const { k, n, many } = norm(text), x = !many && exact.get(k); return x && x.c !== "-" && able(x.c, n) ? { c: fill(x.c, n), from: x.from } : null; }
export const T = { gap: 3.4 };                                     // how far the first guess must be before the second one (measured on the exam: 95 of 100 guesses are then right)
// what a guess never answers: two words with no thing in them («عالية برشا»: what is?), something that isn't named («حاجة تهبّل»), a question, «ما تبدّلش ...», one of several (the second one), a moment, a word that is named, two orders in one
const ASKS = /(?:^| )(?:علاش|كيفاش|شنوه|شنوا|شنيه|قداش|وين|وقتاش|شكون|فماش|انا|ديما|كلمه|اسم|سطر|جمله|اشهار|نفس|قلد|نقلد|يقلد|حاجه|حويجه)(?: |$)|[؟?]/, DONT = /(?:^| )ما ت[\p{L}]{2,}ش(?:ها|هم|و)?(?: |$)/u, WHICH = /(?:^| )(?:ال)?(?:اولي|اول|لولي|ثاني|ثانيه|ثالث|ثالثه|رابع|رابعه|اخرانيه|اخراني)(?: |$)/;
const fits = (text, k, c) => (k.split(" ").length > 2 || k.split(" ").some(w => /^(?:MUS|VOX|SND|TXT|CAP|VID|PIC|FXS|FIL|COL|BAK|TRA|SCR|CAM|FACE|SIL|LIGHT|STK|FONT)$/.test(tag(w)))) && !ASKS.test(plain(text) + (/[؟?]/.test(text) ? " ?" : "")) && !DONT.test(k) && !/[«»"“”:]/.test(text) && !(WHICH.test(k) && !/اول|اخر/.test(c)) && !(/(?:^| )(?:كي|وقت|وقتلي)(?: |$)/.test(k) && !/ كي /.test(c));
// a sentence that nobody taught, but that is like the known ones: the order, only when it is clear. left: there is no AI to ask now, so a little less clear will do
export function like(text, left) {
  if (dirty) build(); const { k, n, many } = norm(text); if (!k || many || k.split(" ").length > 9 || exact.has(k)) return null; fresh(); if (!model.c.length) return null; const l = guess(k), [c, s] = l[0], gap = s - l[1][1]; if (c === "-" || gap < (left ? 2 : T.gap) || !able(c, n) || heads.get(c).sure || !fits(text, k, c)) return null;
  return { c: fill(c, n), from: "like", gap };
}
export const near = text => { fresh(); const { k } = norm(text), l = guess(k); return l[0][0] !== "-" && !fits(text, k, l[0][0]) ? [["-", l[0][1]], ...l] : l; };
// the list: [{ c: the plain order, w: other ways to say it, sure: only when it is exactly known }], «-» = sentences that are none of them; exam: [order, sentence], never learned from
export function use(l, x = test) { base = l; test = x; dirty = true; }
export const exam = () => test, orders = () => base.filter(b => b.c !== "-").map(b => b.c), count = () => { if (dirty) build(); let n = 0; for (const x of exact.values()) if (x.c !== "-") n++; return n; };
// what comes with the app at once; then, when a server is given, the sentences that it found since (only when they are others than the ones here). -> is there something new?
export function load(S, words) {
  ready ??= (async () => { const r = await fetch("server/orders.json"); if (!r.ok) throw new Error("orders"); const j = await r.json(); use(j.orders.concat({ c: "-", w: j.other }), j.exam); })().catch(() => { ready = null; });
  return ready.then?.(async () => { if (!S || !base.length) return false; const f = read(FAR, {}), j = await S.gymWords(f.stamp ?? 0); return j?.words ? take(j.words, j.wstamp) : false; }) ?? Promise.resolve(false);
}
// 6.13 they are kept only when the exam doesn't get worse with them: what is guessed right weighs one, a wrong guess three
export async function take(l, stamp) {
  const was = read(FAR, {}), ok = {}; for (const [c, v] of Object.entries(l || {})) { await rest(); if (heads.has(c) || base.some(b => b.c === c)) ok[c] = (Array.isArray(v) ? v : []).filter(s => typeof s === "string" && s.length < 90).slice(0, 60).map(s => norm(s).k).filter(Boolean); }
  const mark = async () => { await warm(); let n = 0, i = 0; for (const [c, s] of test) { if (i++ % 3 === 2) await rest(); const x = same(s) || like(s); if (x) n += c !== "-" && x.c === fill(c, norm(s).n) ? 1 : -3; } return n; }; const old = await mark(); if (!write(FAR, { stamp, l: ok })) return false; dirty = true; if (await mark() < old - 2) { write(FAR, { ...was, stamp }); dirty = true; await warm(); return false; } return true;
}

// ------------------------------------------------------------------ this phone's own: the AI understood it, and it was left as it was done
const HUE = c => { const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i.exec(c || ""); if (!m) return ""; const [r, g, b] = m.slice(1).map(x => parseInt(x, 16)), hi = Math.max(r, g, b), lo = Math.min(r, g, b); if (hi - lo < 40) return hi > 170 ? "white" : hi < 80 ? "black" : "grey"; return "h" + Math.round((hi === r ? (g - b) / (hi - lo) + 6 : hi === g ? (b - r) / (hi - lo) + 2 : (r - g) / (hi - lo) + 4) % 6 * 2); };
// what an edit comes to, whoever wrote it: which thing, what is done, and up or down instead of the exact number
export function sum(ops, st) {
  const mus = new Set(st.audio.filter(a => a.music).map(a => a.id)), cl = st.clips.map(c => c.id), up = (v, was) => v == null ? "" : v === 0 ? "0" : v > was ? "+" : v < was ? "-" : "=", by = new Map();
  for (const o of ops) {
    const id = o.id || o.clip || "", x = st.texts.find(q => q.id === id), a = st.audio.find(q => q.id === id), c = st.clips.find(q => q.id === id), del = /^(?:drop|remove)$/.test(o.op); let k = del ? "del" : o.op, at = mus.has(id) || o.what === "music" && del ? "MUS" : x || o.what === "texts" ? "TXT" : id;
    const v = [o.kind, o.look, o.style, o.pos, o.to, o.r, o.e, o.tool, o.op === "find" ? `${o.what}:${String(o.q || "").split(" ")[0]}` : "", HUE(o.color), up(o.size, x?.size ?? 1), up(o.v, (a || c)?.vol ?? 1), o.op === "speed" ? up(o.x, 1) : "", o.op === "adjust" ? ["b", "s", "c", "w"].map(q => o[q] != null ? q + up(o[q], 1) : "").join("") : "", o.op === "cut" ? `${Math.round(o.a)}-${Math.round(o.b)}` : "", o.reset ? "reset" : ""].filter(Boolean).join(" "); const key = `${k}|${v}`; (by.get(key) || by.set(key, new Set()).get(key)).add(at);
  }
  return [...by].map(([k, s]) => `${k}|${s.has("all") || cl.length && cl.every(i => s.has(i)) ? "all" : [...s].sort().join()}`).sort().join(" ; ");
}
// text: what was said; ops: what the AI did; st: the project as it was; go: a plain order -> what the rules would do in that project. -> the plain order it is the same as, or null
export function learn(text, ops, st, go) {
  const { k, n, many } = norm(text); if (!k || many || !ops?.length || k.split(" ").length > 9 || !fits(text, k, "")) return null; if (dirty) build(); if (exact.has(k)) return null; const want = sum(ops, st), hit = [];
  for (const b of base) { if (b.c === "-" || !able(b.c, n)) continue; let r = null; try { r = go(fill(b.c, n)); } catch {} if (r?.ops?.length && !r.runs?.length && !r.look && !r.picks && sum(r.ops, st) === want) hit.push(b.c); }
  if (!hit.length) return null; const l = hit.length > 1 ? guess2(k) : null, c = l ? hit.sort((a, b) => l.indexOf(a) - l.indexOf(b))[0] : hit[0]; write(OWN, [{ k, c }, ...read(OWN, []).filter(x => x.k !== k)].slice(0, MOST)); dirty = true; return c;
}
const guess2 = k => { fresh(); return guess(k, 200).map(x => x[0]); };
// «غالط» after a sentence that was known: it isn't known any more
export function wrong(text) { const { k } = norm(text); if (!k) return; write(OWN, [{ k, off: true }, ...read(OWN, []).filter(x => x.k !== k)].slice(0, MOST)); dirty = true; }
