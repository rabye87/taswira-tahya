// 🔗 5.5 «كبّرها», «حطها لفوق», «أكثر», «لا، حمرا»: orders about what was just done. foc: what the agent (or the finger) touched last, the
// newest first: { what, ids, n: its name, add: was it added?, g: the order it came from }. Understood here at once; what isn't goes to the AI, which gets foc too.
import { plain } from "./library.js";
import { hue, place } from "./memory.js";
const SIZE = ["text", "cap", "sticker", "photo", "motion"], SOUND = ["music", "sfx", "sound", "clip"], INK = ["text", "cap", "motion"], LAST = ["text", "sticker", "photo", "motion", "fx", "image"];
const PRE = /^(?:(?:لا|لالا|موش هكا|مش هكا|موش هكه|اي|ايه|باهي|توا|ايا|هيا|نحب|نحبها|نحبو|نحبهم|بالله|بلاهي|يعيشك|عيشك|من فضلك|زيد(?= \S+ها)) )+/, OBJ = "(?:ها|هم|هالي|هملي|هولي|هوملي|ه|و|لها|لهم|لو)", THIS = "(?:هاذي|هذي|هاذا|هذا|هاذيكه|هذيكه|هاذاكه|هذاكه|هاكي|هاك|هاكه|هاذيا|هاذم|هاذوكم)";
const END = new RegExp(` (?:برشا|ياسر|بلقدا|زاده|كمان|توا|عيشك|يعيشك|بلاهي|بالله|الكل|كل|${THIS})$`), R = v => Math.round(v * 100) / 100, NUM = { "ثنين": 2, "زوز": 2, "ثلاثه": 3, "اربعه": 4, "خمسه": 5, "سته": 6, "عشره": 10 };
const num = s => { const d = String(s).replace(/[٠-٩]/g, c => "٠١٢٣٤٥٦٧٨٩".indexOf(c)); return +d || NUM[s] || 0; };

// the thing as the project has it now
const got = (st, id) => { for (const [k, w] of [["texts", "text"], ["stickers", "sticker"], ["photos", "photo"], ["motions", "motion"], ["effects", "fx"], ["audio", "audio"], ["clips", "clip"]]) { const x = (st[k] || []).find(q => q.id === id); if (x) return { ...x, w }; } return null; };
const OPP = { up: "down", down: "up", big: "small", small: "big", long: "short", short: "long", early: "late", late: "early" };

function act(what, f, st, { much, little, n, v }) {
  const xs = f.ids.map(i => got(st, i)).filter(Boolean); if (!xs.length) return null; const sound = SOUND.includes(f.what), step = much ? 1.7 : little ? 1.18 : 1.4, up = what === "big" || what === "up", set = (o, say) => ({ ops: xs.map(x => ({ op: "set", id: x.id, ...o(x), why: f.n })), say, act: what });
  if (what === "drop") return f.what === "cap" ? { ops: st.texts.filter(x => x.cap).map(x => ({ op: "drop", id: x.id, why: f.n })), say: `نحّيت ${f.n}.` } : { ops: xs.map(x => ({ op: "drop", id: x.id, why: f.n })), say: `نحّيت ${f.n}.` };
  if (/^(big|small|up|down)$/.test(what)) {
    if (sound) { const o = xs.map(x => ({ op: "volume", id: x.id, v: R(Math.min(2, Math.max(.05, up ? Math.max(.15, x.vol ?? 1) * step : (x.vol ?? 1) / step))), why: f.n })); return o.every((q, i) => q.v === (xs[i].vol ?? 1)) ? { say: `${f.n}: وصلنا لآخر حدّ.` } : { ops: o, say: `${up ? "علّيت" : "نقّصت"} ${f.n}، ${up ? "ولّات" : "ولّات"} ${Math.round(o[0].v * 100)}%.`, act: what }; }
    if (f.what === "fx") return set(x => ({ s: R(Math.min(1, Math.max(.12, (x.s ?? .6) * (up ? step : 1 / step)))) }), `${up ? "قوّيت" : "خفّفت"} ${f.n}.`);
    if (!SIZE.includes(f.what)) return null; const s = x => x.w === "text" ? x.size || 1 : x.s || (x.w === "sticker" ? .2 : x.w === "photo" ? .6 : 1), top = x => x.w === "text" ? 2 : x.w === "motion" ? 1.8 : 1;
    if (xs.every(x => up ? s(x) >= top(x) - .01 : s(x) <= .11)) return { say: `${f.n}: وصلنا لآخر حدّ.` }; return set(x => ({ size: R(Math.min(top(x), Math.max(x.w === "text" ? .5 : .1, s(x) * (up ? step : 1 / step)))) }), `${up ? "كبّرت" : "صغّرت"} ${f.n}.`);
  }
  if (what === "color") return INK.includes(f.what) ? set(() => ({ color: v }), `بدّلت لون ${f.n}.`) : null;
  if (what === "pos") { const A = { top: "لفوق", low: "لوطى", mid: "في الوسط", left: "على اليسار", right: "على اليمين" }; if (f.what === "text" || f.what === "cap") return /left|right/.test(v) ? null : set(() => ({ pos: v }), `حطّيت ${f.n} ${A[v]}.`); return /sticker|photo|motion/.test(f.what) ? set(() => ({ ...{ top: { y: .2 }, low: { y: .8 }, mid: { x: .5, y: .5 }, left: { x: .25 }, right: { x: .75 } }[v] }), `حطّيت ${f.n} ${A[v]}.`) : null; }
  if (what === "long" || what === "short") {
    if (f.what === "clip") return xs.every(x => x.type === "image") ? { ops: xs.map(x => ({ op: "length", clip: x.id, d: R(Math.min(60, Math.max(.5, n || x.len * (what === "long" ? 1.5 : .66)))), why: f.n })), say: `${what === "long" ? "طوّلت" : "قصّرت"} ${f.n}.`, act: what } : null; if (!LAST.includes(f.what)) return null;
    return set(x => ({ d: R(Math.min(Math.max(.4, st.dur - x.t), Math.max(.4, n || (x.d || 3) * (what === "long" ? 1.5 : .66)))) }), n ? `${f.n} تقعد ${n} ثواني.` : `${what === "long" ? "طوّلت" : "قصّرت"} الوقت متاع ${f.n}.`);
  }
  if (what === "early" || what === "late") { const g = (what === "early" ? -1 : 1) * (n || .5); if (f.what === "cap") return { ops: [{ op: "nudge", s: Math.max(-2, Math.min(2, n ? g : g / 2)), why: "وقت الكلام" }], say: what === "early" ? "قدّمت الكتابة شويّة." : "أخّرت الكتابة شويّة.", act: what }; if (f.what === "clip") return null; return set(x => ({ t: R(Math.min(Math.max(0, st.dur - .3), Math.max(0, (x.t ?? x.start ?? 0) + g))) }), `${what === "early" ? "قدّمت" : "أخّرت"} ${f.n} ${n ? n + " ث" : "شويّة"}.`); }
  if (what === "at") {
    if (f.what === "clip") { const i = v === "start" ? 0 : v === "end" ? st.clips.length - 1 : -1; return i < 0 ? null : { ops: [{ op: "move", clip: xs[0].id, to: i, why: "الترتيب" }], say: `حطّيت ${f.n} ${i ? "في اللخر" : "في الأول"}.` }; } if (f.what === "cap") return null;
    const t = x => v === "start" ? 0 : v === "end" ? Math.max(0, st.dur - (x.d || x.len || 3)) : v === "here" ? Math.min(st.cursor || 0, Math.max(0, st.dur - .4)) : v; if (typeof v === "number" && v > st.dur - .2) return { say: `الفيديو طولو ${R(st.dur)} ثانية برك.` }; return set(x => ({ t: R(t(x)) }), `حطّيت ${f.n} ${v === "start" ? "في الأول" : v === "end" ? "في اللخر" : v === "here" ? "هوني" : `في الثانية ${v}`}.`);
  }
  return null;
}

function one(raw, k, st, foc, last) {
  const no = /^(لا|لالا|موش هكا|مش هكا)( |$)/.test(k), want = /^(نحب|نحبها|نحبو) /.test(k); let t = k.replace(PRE, ""), much = false, little = false, more = 0; const that = new RegExp(`(^| )${THIS}( |$)`).test(t);
  for (;;) { const m = t.match(/ (اكثر|اقل|شويه|شوي|شويا)$/) || t.match(END); if (!m) break; if (/برشا|ياسر|بلقدا/.test(m[0])) much = true; if (/شوي/.test(m[0])) little = true; if (/اكثر/.test(m[0])) more = 1; if (/اقل/.test(m[0])) more = -1; t = t.slice(0, m.index); }
  const can = l => foc.find(f => l.includes(f.what)), top = foc[0], o = { much, little }, is = s => new RegExp(`^(?:${s})$`).test(t), go = (w, f, x = {}) => f ? act(w, f, st, { ...o, ...x }) : null, audio = f => f && SOUND.includes(f.what); let m;
  if (is(`(?:رجع|رد)${OBJ}? ?(?:كيف|كيما) (?:قبل|كان|كانت|كانو)|كيف قبل|كيما قبل|كيف كانت|رجع اللي قبل|رجعها كيف قبل`)) return { runs: ["undo"], say: "" }; if (!top) return null;
  // «أكثر» after «كبّرها» is bigger still; after «زيد مطر» it is more rain
  if (is("اكثر|مازال|كمان|encore|plus") || (little || more > 0) && is(`زيد${OBJ}?`)) return go(last && last !== "drop" ? last : "up", last && OPP[last] ? (audio(top) || top.what === "fx" ? top : can(/big|small/.test(last) ? SIZE : [top.what])) : top); if (is("اقل|moins|اخف") || (little || more < 0) && is(`نقص${OBJ}?`)) return go(OPP[last] && /up|big|long|late/.test(last) ? OPP[last] : "down", top);
  // too small, too big, too low: a complaint asks for the opposite; «خليها كبيرة» asks for it
  const bad = !want && /^(?:(?:مازالت|مازال|راهي|راهو|هي|هو|جات|جا|طلعت|طلع|ياسر) )*(\S+)$/.exec(t)?.[1], ask = t.match(new RegExp(`^(?:خلي|رد|اعمل)${OBJ} (\\S+)$`))?.[1] || (want || no ? t : "");
  const B = /^(?:كبيره?|كبار|اكبر)$/, S = /^(?:صغيره?|صغار|اصغر)$/, H = /^(?:عاليه?|قويه?|اعلي|اقوي)$/, W = /^(?:واطيه?|ضعيفه?|خفيفه?|اخف|اهدي|اوطي|خافته?)$/; if (ask) { if (B.test(ask)) return go("big", can(SIZE)); if (S.test(ask)) return go("small", can(SIZE)); if (H.test(ask)) return go("up", audio(top) || top.what === "fx" ? top : can(SOUND)); if (W.test(ask)) return go("down", audio(top) || top.what === "fx" ? top : can(SOUND)); }
  else if (bad) { if (/اكبر/.test(bad)) return go("big", can(SIZE)); if (/اصغر/.test(bad)) return go("small", can(SIZE)); if (B.test(bad)) return go("small", can(SIZE)); if (S.test(bad)) return go("big", can(SIZE)); if (H.test(bad) && (audio(top) || top.what === "fx")) return go(/^ا/.test(bad) ? "up" : "down", top); if (W.test(bad) && (audio(top) || top.what === "fx")) return go(/^ا/.test(bad) ? "down" : "up", top); }
  if (is(`كبر${OBJ}`)) return go("big", can(SIZE) || can(SOUND)); if (is(`صغر${OBJ}`)) return go("small", can(SIZE));
  if (is(`(?:علي|قوي)${OBJ}`)) return go("up", audio(top) || top.what === "fx" ? top : can([...SOUND, "fx"]) || can(SIZE)); if (is(`طلع${OBJ}`)) return audio(top) ? go("up", top) : go("pos", can(["text", "cap", "sticker", "photo", "motion"]), { v: "top" });
  if (is(`هبط${OBJ}|نزل${OBJ}`)) return audio(top) ? go("down", top) : go("pos", can(["text", "cap", "sticker", "photo", "motion"]), { v: "low" }); if (is(`(?:نقص|وطي|خفض|خفف|ضعف|هدي)${OBJ}`)) return go("down", top.what === "clip" ? can(["music", "sfx", "sound", "fx"]) || top : top);
  { const w = t.replace(new RegExp(`^(?:(?:خلي|رد|اعمل|بدل|غير|حول)${OBJ}? )?(?:(?:ال)?لون(?:ها|هم|ه|و)? )?`), "").replace(/^(?:ب|بلون|ل|لون) (?=\S)/, ""), c = !/ /.test(w) && hue(w); if (c && (t !== w || no || want || top.what === "text" || top.what === "cap")) return go("color", can(INK), { v: c }); }
  if ((m = t.match(new RegExp(`^(?:(?:حط|طلع|هبط|نزل|خلي|رد|رجع|حول|هز|جيب)${OBJ}? )?((?:(?:في|علي|ل) )?(?:ال|لل|ل)?(?:فوق|لوطي|لوطا|لوطه|وطا|تحت|وسط|يمين|يسار))$`)))) { const v = /يمين/.test(m[1]) ? "right" : /يسار/.test(m[1]) ? "left" : place(m[1].replace(/^(في|علي|ل) /, "").replace(/^لل/, "ل").replace(/^الوسط$/, "وسط").replace(/^لوسط$/, "وسط")); return v ? go("pos", can(["text", "cap", "sticker", "photo", "motion"]), { v }) : null; }
  if ((m = t.match(new RegExp(`^(?:(?:خلي|طول|رد)${OBJ}? )?(?:(?:ت|ي)قعد )?(?:ل)?(\\S+) (?:ثواني|ثانيه|ث)$`))) && num(m[1]) && t.split(" ").length > 2) return go("long", can([...LAST, "clip"]), { n: num(m[1]) });
  if (is(`(?:طول|مدد)${OBJ}|(?:خلي${OBJ} )?(?:ت|ي)قعد`) && more >= 0) return go("long", can([...LAST, "clip"])); if (is("(?:ت|ي)تعدي (?:بالزربه|فيسع)|(?:ت|ي)مشي فيسع")) return go("long", can(LAST)); if (is(`(?:خلي${OBJ} )?(?:ت|ي)قعد`) && more < 0) return go("short", can(LAST));
  if ((m = t.match(new RegExp(`^(قدم|سبق|اخر|وخر)${OBJ}(?: (?:ب)?(?:(\\S+) )?(نص ثانيه|ثواني|ثانيه))?$`)))) return go(/قدم|سبق/.test(m[1]) ? "early" : "late", top, { n: m[3] ? /نص/.test(m[3]) ? .5 : num(m[2]) || 1 : 0 });
  if ((m = t.match(new RegExp(`^(?:حط|خلي|حول|هز|رجع|رد|ابدا)${OBJ} (?:في |من |ل |عند )?(?:ال|لل|ل)?(اول|لول|بدايه|اخر|خر|نهايه|هوني|هنا|هون|خط|ثانيه (\\S+))$`)))) return go("at", top, { v: m[2] ? num(m[2]) : /اول|لول|بدا/.test(m[1]) ? "start" : /خر|نها/.test(m[1]) ? "end" : "here" });
  if (is(`(?:نحي|فسخ|امسح|مسح|احذف|حذف|شيل|طيش|بطل)${OBJ}|ما نحب${OBJ}ش|ما نحبهاش|ما نحبوش|بلا بيها|بلا بيه`) || that && is("نحي|فسخ|امسح|احذف|شيل|طيش")) {
    const g = foc.filter(f => f.g === top.g); if (!top.add) return { runs: ["undo"], say: "" }; if (g.length < 2) return go("drop", top); const p = g.filter(f => f.add).slice(0, 4).map(f => [f.n, act("drop", f, st, o)]).filter(x => x[1]?.ops); return p.length < 2 ? go("drop", top) : { ask: "شنوّة ننحّي؟", picks: [...p, ["الكل", { ops: p.flatMap(x => x[1].ops), say: "نحّيتهم." }]] };
  }
  if (is(`(?:زيد |نحب |هات |جيب |اعمل )?(?:وحده|واحد|واحده|حاجه) (?:اخري|اخر|اخره)|غير(?:ها|و)|(?:بدل|غير)${OBJ}|(?:جيب|هات) غير(?:ها|و)`)) return top.what === "music" ? { say2: "بدل الموسيقى" } : { other: true, f: top };
  if ((m = raw.match(/^(?:لا[،,]?\s*)?(?:بدّ?ل(?:ها|و|هم)|خلّ?يها|ردّ?ها|اكتب(?:ها)?)(?:\s+(?:فيها|بـ?|تقول|في بلاصتها))*\s*[«"“:](.+?)[»"”]?$/)) && !/[»"”]\s*\S/.test(m[1]) || (m = raw.match(/^(?:لا[،,]?\s*)?(?:اكتب فيها|اكتب في بلاصتها|خلّ?يها تقول|ردّ?ها تقول|بدّ?لها ب)\s+(.+)$/))) { const f = can(["text", "motion"]), x = f && got(st, f.ids[0]); return x ? { ops: [{ op: "set", id: x.id, text: m[1].trim(), why: "الكتابة" }], say: `ولّات «${m[1].trim()}».` } : null; }
  return null;
}
// several about the same thing: «كبّرها وحطها لفوق»
export function follow(text, st, foc, last) {
  const raw = text.trim(), k = plain(raw); if (!k || k.length > 90 || /[؟?]\s*$/.test(raw)) return null; const w1 = one(raw, k, st, foc, last); if (w1) return w1;
  const parts = k.split(new RegExp(` و ?(?=(?:كبر|صغر|علي|طلع|هبط|نقص|خلي|رد|حط|بدل|طول|قصر|قدم|اخر|لون|زيد)(?:ها|هم|ه|و)(?: |$))`)).map(s => s.trim()); if (parts.length < 2 || parts.length > 4) return null; const l = parts.map(p => one(p, p, st, foc, null)); return l.every(r => r?.ops) ? { ops: l.flatMap(r => r.ops), say: l.map(r => r.say).join(" ") } : null;
}
// «اكتب مرحبا وكبّرها»: the thing isn't there yet, so what is said about it goes into the order that makes it
export function together(text, st, understand) {
  const m = text.trim().match(/^(.{4,}?)[\s،,]+(?:و\s?|ومبعد\s+)((?:كبّ?ر|صغّ?ر|حطّ?|خلّ?ي|ردّ?|طلّ?ع|هبّ?ط|طوّ?ل|نقّ?ص|علّ?ي|قوّ?ي|لوّ?ن)(?:ها|و|هم)(?:\s.*)?)$/s); if (!m || !/^(?:(?:نحب|بالله) )?(?:اكتب|زيد|حط|زيدلي|اكتبلي)/.test(plain(m[1]))) return null;
  const a = understand(m[1]), o = a?.ops?.length === 1 && !a.picks && a.ops[0]; if (!o || !/^(text|fx|sticker|motion)$/.test(o.op)) return null; const d = o.d || 3, it = { id: "new", t: o.t ?? 0, d, s: o.s, size: o.size, text: o.text, kind: o.kind, e: o.e }, key = { text: "texts", fx: "effects", sticker: "stickers", motion: "motions" }[o.op];
  const r = follow(m[2], { ...st, [key]: [it] }, [{ what: o.op, ids: ["new"], n: o.text ? `«${o.text}»` : "", add: true, g: 1 }], null); if (!r?.ops) return null; const out = { ...o }; for (const q of r.ops) { if (q.op !== "set") return null; const { op, id, why, ...f } = q; if (o.op !== "text" && "size" in f) { f.s = f.size; delete f.size; } Object.assign(out, f); if ("d" in f || "t" in f) { delete out.here; } } return { ...a, ops: [out] };
}
// one verb for several things: «زيد كتابة أهلا في الأول وكتابة شكرا في اللخر وموسيقى» -> each with its verb
export function spread(text) {
  if (/[«"“:]/.test(text)) return text; const w = text.trim().split(/\s+/), v = w[0]; if (!/^(زيد|زيدلي|حط|حطلي|نحي|فسخ)$/.test(plain(v))) return text; const N = /^و(?:ال)?(?:كتابه|كتيبه|عنوان|موسيقي|موزيك|صوت|ملصق|مطر|ثلج|زوم|اهتزاز|تصويره|سكوت|موثرات)$/; let n = 0; const o = w.map((x, i) => i > 1 && N.test(plain(x)) ? (n++, `، ${v} ${x.replace(/^و/, "")}`) : x).join(" "); return n ? o.replace(/ ،/g, "،") : text;
}
// buttons wait for an answer and the person writes it: «إي», «لا», «الثانية», or the button's own words
export function chosen(text, picks) {
  const k = plain(text).replace(/^(?:نحب|خليها|اعمل|باهي) (?=\S)/, ""), L = picks.map(p => plain(p[0])); if (/^(اي|ايه|نعم|اوكي|ok|oui|yes|باهي|صحيح|هي هاذيكه|ey)$/.test(k)) return L.length < 3 || /^اي( |$)/.test(L[0]) ? 0 : null; if (/^(لا|لالا|non|no|بلاش|خليها|بطل)$/.test(k)) { const i = L.findIndex(x => /^لا( |$)/.test(x)); return i >= 0 ? i : -1; }
  const n = k.match(/^(?:ال)?(?:(اولي?|لوله?|1)|(ثانيه?|2)|(ثالثه?|3)|(رابعه?|4)|(اخره?|لخره?|اخري))$/); if (n) { const i = n[5] ? L.length - 1 : n.slice(1, 5).findIndex(Boolean); return i < L.length ? i : null; } const hit = L.map((x, i) => [x, i]).filter(([x]) => x === k || k.length > 2 && ` ${x} `.includes(` ${k} `)); return hit.length === 1 ? hit[0][1] : null;
}
