// 🏋️ 6.5 the training ground, as the phone sees it: the moving drawings that the agent knows by heart (some come with the app, the others it learns alone on
// the server, server/gym.py), and the sheet of its owner: the level, the marks, what was learned, and the button that makes it practise now.
import { design, layer } from "./motion.js";
const KEEP = "gym_v1", read = () => { try { return JSON.parse(localStorage.getItem(KEEP) || "null"); } catch { return null; } };
let list = read()?.drawn || [], stamp = read()?.stamp ?? -1, asked = null;
const tidy = l => (Array.isArray(l) ? l : []).filter(q => q?.name && Array.isArray(q.layers)).slice(0, 130).map(q => ({ name: String(q.name).slice(0, 30), words: (q.words || []).filter(w => typeof w === "string").slice(0, 8), d: Math.min(20, Math.max(1, +q.d || 5)), layers: q.layers, ...(q.own && { own: true }), ...(q.m && { m: 1 }) }));
export const drawings = () => list;
export function put(l, s = -1) { list = tidy(l); stamp = s; try { localStorage.setItem(KEEP, JSON.stringify({ stamp, drawn: list })); } catch {} }
// those that come with the app at once; those of the server when it answers
export function load(S) { return asked ??= (async () => { if (!list.length) try { const r = await fetch("server/drawings.json"); if (r.ok && !list.length) list = tidy(await r.json()); } catch {} if (S) try { const j = await S.gym(stamp); if (j?.drawn) put(j.drawn, j.stamp); } catch {} setTimeout(() => { asked = null; }, 6e4); return list; })(); }

const flat = s => String(s || "").toLowerCase().replace(/[\u064B-\u0652\u0640]/g, "").replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/ؤ/g, "و").replace(/ئ/g, "ي").replace(/ڨ/g, "ق").replace(/[^\p{L}\p{N}]+/gu, " ").trim(), bare = w => w.replace(/^(?:و?ال)(?=.{3})/, "");
export const known = w => { const q = bare(flat(w)); return q.length > 1 && list.find(x => flat(x.name) === q || x.words.some(v => flat(v) === q)) || null; };

// «زيد كرهبة تتحرّك», «موشن متاع صاروخ لوطى»: one thing it knows, and only words that say to add it, that it moves, or where. -> { op, moves } or null
const VERB = /^(?:و?(?:زيد|زيدلي|حط|حطلي|اعمل|اعمللي|اعملي|دير|ديرلي|نحب|حبيت|هات|جيب|ارسم|ارسملي|حرك|خلي|add))$/, MOVES = /^(?:(?:ال)?(?:رسمه|رسم|موشن|انيميشن|انميشن|animation|motion|كرتون|جرافيك|غرافيك|متحرك|متحركه|مرسوم|مرسومه|حركه)|[يت](?:تحرك|طير|مشي|مشيو|جري|دور|سبح|تنقز|نقز|لعب|رقص|ضوي|بخر|عوم))$/;
const FILL = /^(?:متاع|متع|فيه|فيها|فيهم|في|علي|هوني|هنا|توا|شويه|فيديو|الفيديو|شاشه|الشاشه|واحد|واحده|وحده|حاجه|على|شكل)$/, SIDE = { "فوق": { y: .25 }, "لفوق": { y: .25 }, "لوطي": { y: .76 }, "لوطا": { y: .76 }, "تحت": { y: .76 }, "يمين": { x: .74 }, "اليمين": { x: .74 }, "يسار": { x: .26 }, "اليسار": { x: .26 }, "وسط": {}, "الوسط": {} }, SIZE = { "صغير": .5, "صغيره": .5, "كبير": 1.25, "كبيره": 1.25 };
export function drawnFor(text, at = 0) {
  let thing = null, verb = false, moves = false; const o = {}; for (const w of flat(text).split(" ").filter(Boolean)) {
    if (!thing && !verb && VERB.test(w)) { verb = true; continue; } const x = known(w); if (x) { if (thing && thing !== x) return null; thing = x; continue; }
    if (MOVES.test(w)) moves = true; else if (SIDE[w]) Object.assign(o, SIDE[w]); else if (SIZE[w]) o.s = SIZE[w]; else if (!FILL.test(w)) return null; }
  if (!thing || !verb && !moves) return null; if (o.s == null && (o.x != null || o.y != null)) o.s = .6; return { moves, op: { op: "motion", kind: "free", name: thing.name, known: true, layers: thing.layers, t: at, d: thing.d, ...o, why: "رسمة تتحرّك" } };
}
// a whole order for the phone's own rules: usual() is what they would do without the drawings. When the words say that it moves, it is that; «زيد كرهبة» alone is asked (or done, when nothing else was understood)
export function moved(text, st, usual) {
  const L = toLearn(text); if (L) return { runs: ["teach:" + L] }; const now = st.cursor >= st.dur - .1 ? 0 : st.cursor || 0, g = drawnFor(text, now); if (!g) return null;
  const mine = { ops: [...st.clips.length ? [] : [{ op: "scene", kind: "sea", d: 6, why: "صفحة" }], g.op], say: `زدت «${g.op.name}» تتحرّك.` }; if (g.moves) return mine; const r = usual(); if (!r) return mine;
  return r.picks?.some(p => p[1].ops?.[0]?.what === "photo") ? { ...r, picks: [["🎞️ رسمة تتحرّك", mine], ...r.picks] } : r;
}
// «تعلّم ترسم قطوس يجري»: what the agent should learn, or ""
export const toLearn = text => (String(text).trim().match(/^(?:ا?تعل[ّ]?م|نحبّ?ك\s+تتعل[ّ]?م|درّ?ب\s+روحك)\s+(?:كيفاش\s+)?(?:ا?رسم|ترسم|تعمل|تحرّ?ك)(?:لي)?\s+(\S[\s\S]{1,60})$/) || [])[1]?.trim() || "";

// ------------------------------------------------------------------ the owner's sheet
const el = (n, c, t) => { const e = document.createElement(n); if (c) e.className = c; if (t != null) e.textContent = t; return e; }, X = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>', pc = v => Math.round(v * 100);
function paint(c, layers, d, u) { const g = c.getContext("2d"), S = c.width; g.clearRect(0, 0, S, S); for (const l of layers) layer(g, S, S, S, l, u, d); }
export function play(c, layers, d = 5) { const l = design(layers), t0 = performance.now() - Math.random() * 1500; let on = true; const go = t => { if (!on) return; if (c.isConnected) { if (c.checkVisibility?.() !== false) paint(c, l, d + .4, Math.min(d, 1 + ((t - t0) / 1000) % (d - 1))); } else return; setTimeout(() => requestAnimationFrame(go), 40); }; requestAnimationFrame(go); return () => { on = false; }; }
const thingBox = (q, drop) => { const p = el("div", "gy-d"), c = el("canvas"); c.width = c.height = 168; p.append(c, el("b", "", q.name)); if (drop) { const b = el("button"); b.type = "button"; b.innerHTML = X; b.setAttribute("aria-label", `نحّي: ${q.name}`); b.onclick = () => { p.remove(); drop(); }; p.append(b); } play(c, q.layers, q.d); return p; };
const told = t => { const s = el("span"); s.dir = "rtl"; for (const [i, w] of String(t).split(/«([^»]*)»/).entries()) s.append(i % 2 ? el("bdi", "", `«${w}»`) : w); return s; };

// 📈 6.13 cleverer and quicker, day by day (js/daily.js): only what this phone measured; a day that is worse is shown too
const DAY = ["أحد", "اثنين", "ثلاثاء", "أربعاء", "خميس", "جمعة", "سبت"], yest = d => { const t = new Date(); t.setDate(t.getDate() - 1); return d === `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`; };
export function better(r) {
  const s = el("section", "gy-day"), g = el("div", "gy-two"), when = r.day ? yest(r.day) ? "البارح" : "آخر مرّة" : "", tile = (name, v, a, b) => { const p = el("div", "gy-t"), n = el("b", v > 0 ? "up" : v < 0 ? "dn" : "", v == null ? "–" : `${Math.abs(v)}% `); if (v) n.append(el("i", "", v > 0 ? "▲" : "▼")); p.append(el("small", "", name), n, el("p", "", a)); if (b) p.append(el("p", "gy-h2", b)); return p; };
  const first = r.first && r.smart == null, sec = v => `${String(v).replace(".", ",")} ث`;
  g.append(tile("أذكى", first ? r.smartAll : r.smart, `يفهم ${r.ok} من 100 جملة طول`, first ? `قبل ما يبدا يتعلّم: ${r.first.ok}` : r.okWas != null ? `${when}: ${r.okWas}` : ""),
    tile("أسرع", r.quick, r.sec != null ? `تستنّى ${sec(r.sec)} في كل طلب` : "ما طلبت شي اليوم", r.quick != null ? `${when}: ${sec(r.secWas)}` : r.sec != null ? "غدوة نقارنو" : ""));
  s.append(el("h3", "", "أقوى كل يوم"), g);
  if (r.week?.filter(d => d.ok != null).length > 1) { const w = el("div", "gy-w"); w.setAttribute("role", "img"); w.setAttribute("aria-label", "كم من جملة يفهم من 100: " + r.week.filter(d => d.ok != null).map(d => `${DAY[new Date(d.d + "T12:00").getDay()]} ${d.ok}`).join("، ")); for (const [i, d] of r.week.entries()) { const c = el("span"), b = el("i"); b.style.height = d.ok == null ? "0" : Math.max(4, d.ok * .56) + "px"; c.title = d.ok == null ? "" : `${d.d}: ${d.ok}`; c.append(el("em", "", d.ok != null && (i === 6 || !r.week.slice(0, i).some(q => q.ok != null)) ? d.ok : ""), b, el("small", "", DAY[new Date(d.d + "T12:00").getDay()])); w.append(c); } s.append(w); }
  s.append(el("p", "tl-n", `يحفظ ${r.said} جملة تونسية${r.more > 0 ? `، زاد ${r.more} على ${when}` : ""}${!first && r.smartAll ? `. من أول نهار: ${r.first.ok} ولّى ${r.ok}` : ""}.`)); return s;
}

// box: where it is written; S: js/server.js; toast: a short line; ask: a question with yes and no
export function sheet(box, S, toast, ask, changed = () => {}) {
  let live = true, timer = 0, was = "", busy = false, stop = null, seenHand = null, day = null, last = null; (async () => { const [K, D] = await Promise.all([import("./known.js"), import("./daily.js")]); await K.load(S.hasId() && !S.late("6.13") ? S : null); day = await D.measure(); was = ""; if (live && last && box.isConnected) draw(last); })().catch(() => {}); box.replaceChildren(el("p", "tl-n", "نشوفو وين وصل..."));
  const again = ms => { clearTimeout(timer); if (live) timer = setTimeout(turn, ms); };
  async function turn() { if (!live || !box.isConnected) return; if (document.hidden) return again(4000); let j = null; try { j = await S.gym(stamp); } catch (e) { if (!live) return; j = { off: e.status === 404 || e.status === 405 ? "old" : "off" }; } if (!live) return; if (j.drawn) put(j.drawn, j.stamp); draw(j); changed(j); again(j.now || busy ? 3500 : 20000); }
  const send = async (act, text) => { busy = true; try { const r = await S.gymDo(act, text); if (r.say) toast(r.say); if (r.ok === false) { busy = false; return false; } again(700); return true; } catch (e) { busy = false; toast(e.message || "السرفار ما جاوبش"); return false; } };
  function top(j) {
    const s = el("section", "gy-top"), l = el("div", "gy-l"); l.append(el("b", "", String(j.level)), el("small", "", "المستوى من 10")); const r = el("div", "gy-r"); if (!j.asked) r.append(el("p", "", "مازال ما بداش الامتحان. يبدا وحدو كي ما يستعمل حدّ السرفار، ولا اضغط «درّبو توّا»."));
    else { const y = (j.days || []).filter(d => d.exam != null).at(-1), up = y ? pc(j.exam) - pc(y.exam) : 0; r.append(el("p", "", `الامتحان: ${pc(j.exam)}% صحيح (${j.asked} من ${j.all} سؤال)${up ? `، ${up > 0 ? "طلع" : "هبط"} بـ ${Math.abs(up)} على البارح` : ""}`)); for (const k of j.skills || []) { if (!k.of) continue; const b = el("div", "gy-b"), i = el("i"); i.style.width = pc(k.ok / k.of) + "%"; const w = el("span"); w.append(i); b.append(el("small", "", k.n), w, el("em", "", `${k.ok}/${k.of}`)); r.append(b); } }
    s.append(l, r); return s;
  }
  function act(j) {
    const s = el("section", "gy-act"); if (j.now) { const p = el("div", "gy-now"); p.append(el("span", "gy-s"), told(j.now.t + "...")); s.append(p); if (j.now.pic) { const c = el("canvas", "gy-pic"); c.width = c.height = 220; s.append(c); stop?.(); stop = play(c, j.now.pic, 5); } }
    else { const b = el("button", "btn", "درّبو توّا"); b.type = "button"; b.onclick = async () => { b.disabled = true; b.textContent = "يبدا..."; if (!await send("train", "")) { b.disabled = false; b.textContent = "درّبو توّا"; } }; s.append(b); const h = j.hand; if (h && h.at !== seenHand) { if (h.say || h.why) s.append(el("p", "tl-n gy-h", h.say ? "✓ " + h.say : { share: "الحصّة المجانية متاع التدريب كملت اليوم. ترجع وحدها غدوة.", away: "وقف: فمّا شكون يستعمل في السرفار. يكمّل وحدو بعد.", error: "صار مشكل صغير، عاود بعد دقيقة." }[h.why] || "")); } }
    const f = el("form", "gy-f"), i = el("input"), b = el("button", "", "علّمو"); i.placeholder = "علّمو يرسم: قطوس يجري"; i.maxLength = 60; i.dir = "rtl"; i.setAttribute("aria-label", "شنوّة تحبّو يتعلّم يرسم"); b.type = "submit"; f.append(i, b); f.onsubmit = async e => { e.preventDefault(); const v = i.value.trim(); if (!v) return i.focus(); b.disabled = true; if (await send("want", v)) i.value = ""; b.disabled = false; }; s.append(f);
    const w = (j.want || []).filter(x => x.state === "waiting"); if (w.length) s.append(el("p", "tl-n", "يستنّاو دورهم: " + w.map(x => `«${x.name}»`).join("، "))); return s;
  }
  function draw(j) {
    last = j;
    if (j.off) { box.replaceChildren(el("p", "tl-n", j.off === "old" ? "السرفار يلزمو آخر نسخة باش تتحلّ ساحة التدريب. ابعث /update للبوت، استنّى دقيقتين، وعاود حلّها." : "السرفار ما جاوبش. استنّى دقيقة، يعاود وحدو."), ...(day ? [better(day)] : []), things()); was = ""; return; }
    const key = JSON.stringify([j.now?.t, !!j.now?.pic, j.level, j.exam, j.asked, j.rules?.length, j.stamp, j.want, j.log?.[0]?.at, j.hand?.at]); if (!j.now) busy = false; if (key === was || box.contains(document.activeElement) && document.activeElement.value) return; was = key; stop?.(); stop = null;
    const l = [el("p", "tl-n", "بلاصة يتدرّب فيها وحدو كي ما يستعمل حدّ السرفار. كل درس يتقاس: ما يقعد كان اللي يحسّنو."), ...(day ? [better(day)] : []), top(j), act(j), things()];
    if (j.rules?.length) { const s = el("section", "tl"); s.append(el("h3", "", "دروس تعلّمها وتنجّحت")); const row = x => { const p = el("div", "tl-r"), b = el("button"); b.type = "button"; b.innerHTML = X; b.setAttribute("aria-label", `نحّي: ${x.t}`); b.onclick = () => { p.remove(); send("drop", x.id); }; p.append(told(x.t), b); return p; }; s.append(...j.rules.slice(0, 5).map(row)); if (j.rules.length > 5) { const b = el("button", "tl-m", `وري الباقي (${j.rules.length - 5})`); b.type = "button"; b.onclick = () => b.replaceWith(...j.rules.slice(5).map(row)); s.append(b); } l.push(s); }
    if (j.log?.length) { const s = el("section", "tl"); s.append(el("h3", "", "آخر الدروس")); for (const x of j.log.slice(0, 6)) { const p = el("div", "tl-r gy-log" + (x.ok ? " ok" : "")); p.append(el("i", "", x.ok ? "✓" : "–"), told(x.t)); s.append(p); } l.push(s); } box.replaceChildren(...l);
  }
  function things() { const s = el("section", "tl"), g = el("div", "gy-g"); s.append(el("h3", "", `يعرف يرسم ويحرّك (${list.length})`), g); const one = q => thingBox(q, q.own && (async () => { if (await ask(`ننحّيو رسمة «${q.name}»؟`)) send("drop", q.name); else { was = ""; again(100); } })); g.append(...list.slice(0, 9).map(one)); if (list.length > 9) { const b = el("button", "tl-m", `وري الباقي (${list.length - 9})`); b.type = "button"; b.onclick = () => { b.remove(); g.append(...list.slice(9).map(one)); }; s.append(b); } return s; }
  load().then(() => turn()); return () => { live = false; clearTimeout(timer); stop?.(); };
}
