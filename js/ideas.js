// 💡 6.11 the ideas that the agent gives stay: a card for each one, kept on the phone (home page, editor and the button of the Telegram chat see the same ones), so that
// «طبّقهم», «الأولى», «الثانية والثالثة», «متاع القهوة», «هيا» really do them. Without the AI, the ideas come from here.
import { plain } from "./library.js";
import { wants, subject } from "./maker.js";
const KEY = "ideas", el = (n, t = "", c = "") => { const e = document.createElement(n); e.textContent = t; if (c) e.className = c; return e; };
const box = () => { try { const b = JSON.parse(localStorage.getItem(KEY)) || {}; return Array.isArray(b.l) && Date.now() - b.at < 6 * 864e5 ? b : { at: 0, l: [] }; } catch { return { at: 0, l: [] }; } };
export const all = () => box().l, at = () => box().at;
const put = b => { try { localStorage.setItem(KEY, JSON.stringify(b)); } catch {} };
const tidy = (s, n) => String(s ?? "").replace(/https?:\S+/g, "").replace(/[*_#`]+/g, "").replace(/\s+/g, " ").trim().slice(0, n);
export function keep(l) {
  l = (l || []).map(x => ({ t: tidy(x.t, 60), d: tidy(x.d, 110), ask: tidy(x.ask, 420) })).filter(x => x.t.length > 2).slice(0, 8); if (!l.length) return [];
  for (const x of l) if (!x.ask || x.ask.length < 5) x.ask = "فيديو على " + x.t.replace(/^(?:فيديو|ريل|إشهار)\s+(?:على|عن|حول)?\s*/, ""); put({ at: Date.now(), l }); return l;
}
export function did(i, ok = true) { const b = box(); if (b.l[i]) { b.l[i].ok = ok ? 1 : 0; put(b); } }
export const line = l => ("أفكار: " + l.map((x, i) => `${i + 1}. ${x.t}`).join(" ")).slice(0, 290);
// the last thing that the agent said was the list: then «هيا», «إي», «الثانية» are about it
export const near = talk => { const a = [...(talk || [])].reverse().find(m => m.a); return !!a && /^أفكار: 1\./.test(a.t || ""); };

// ---------------------------------------------------------------- «لوّجلي على أفكار نخدموهم»
const N = { "وحده": 1, "واحد": 1, "زوز": 2, "ثلاثه": 3, "ثلاث": 3, "تلاثه": 3, "اربعه": 4, "ربعه": 4, "خمسه": 5, "سته": 6, "سبعه": 7, "ثمانيه": 8 };
export function asks(text) {
  const P = " " + plain(String(text || "")).replace(/[.!؟?،,:؛«»"]+/g, " ").replace(/\s+/g, " ").trim() + " "; if (/[«"“]/.test(text) || P.length > 160 || pick(text, true)) return null;
  const said = / (?:ال|ل|لل|ب|بال)?(?:فكره|افكار|فكرات|اقتراح|اقتراحات|اقترح|اقترحلي|تقترح|تقترحلي|idee|idees|ideas?|concepts?) /.test(P), what = /^ (?:و)?(?:شنوه|شنو|شنيه|اش|علي شنوه|علي اش) (?:ال)?(?:نعمل|نخدم|نصور|ننشر|نحط|نعملو|نخدمو|تقترح|تنصحني)(?: \S+){0,4} $/.test(P) && !/ (?:مشكل|غلط|باش|توا في) /.test(P); if (!said && !what) return null;
  if (/ (?:فسخ|نحي|انسي|احفظ|سجل|فكرتي|فكرتك|الفكره|هالفكره|عندي فكره) /.test(P)) return null;
  const n = +(P.match(/ (\d) (?:افكار|فكرات|فكره|اقتراحات|idees|ideas)/)?.[1] || 0) || N[P.match(/ (\S+) (?:افكار|فكرات|اقتراحات) /)?.[1]] || 0;
  const about = (text.replace(/[؟?!.،]/g, " ").match(/(?:أفكار|افكار|فكرة|فكره|اقتراحات|idées|ideas)\s+(?:(?:فيديو|فيديوات|فيديوهات|ريلز|متاع فيديوات|جديدة|جدد|باهين|حلوين)\s+)*(?:على|علي|عن|حول|متاع|لـ?|sur|about|for|pour)\s+(.{2,50})/i)?.[1] || "").replace(/\s+(?:نخدم\S*|نطبق\S*|نعمل\S*|باش .*|ليوم|اليوم|توا|توّا|بربي|عيشك|يعيشك).*$/, "").trim();
  return { n: Math.min(8, Math.max(1, n || 4)), about: /^(?:ال)?(?:فيديو\S*|مونتاج|ريلز|تيك توك|ليوم|اليوم|غدوة|كيفك|كيفي)$/.test(about) ? "" : about, edit: / (?:مونتاج|المونتاج|للمونتاج|هالفيديو|الفيديو|للفيديو|فيديو هذا|نزيدهم|نزيدوهم|نحسنو|تحسين) /.test(P) && !/ (?:فيديو جديد|فيديوات) /.test(P) };
}

// ---------------------------------------------------------------- which ones: [indexes], [] (they are meant, but which?), null (it is about something else)
const VERB = /^(?:و|ف)?(?:ن|ا|ت)?(?:طبق|طبيق|عمل|خدم|نفذ|خرج|حقق|بدا|دير|نتج|صاوب|كمل|ركب|صور|نجز)(?:لي)?(و|ها|هم|هوم|وها|وهم|هملي|هالي|هولي|هملنا|هاملي)?$/, FILL = /^(?:باهي|باهين|هيا|هي|اي|ايه|ايوه|نعم|اوكي|ok|okay|oui|طيب|يلا|توا|من فضلك|بربي|عيشك|يعيشك|عجبوني|عجبتني|عجبني|حلوين|حلوه|مزيانين|انا|نحب|نحبك|نختار|خوذ|ناخو|في|من|علي|فيديو|الفيديو|المونتاج|للفيديو|هاذم|هاذوما|هذوما|هاذي|هذي|هاك|كلها|وحده|بعد|وحدة|يزي|برا|امشي|ابدا|بيهم|بيها|بيه|شنوه|تستني|تستنا|معاهم|لي|ليا|كيما|قلت|قلتلي|اللي|عطيتني|عطيتهم|عطيتهملي|قلتهم|قلتهملي|لقيت|لقيتهم|لقيتهملي|بالحق|فعليا)$/, IDEA = /^(?:ال|ل|لل|هال|بال)?(?:فكره|افكار|فكرات|اقتراح|اقتراحات|لوله|idee|idees)$/, ALL = /^(?:ال)?(?:كل|كلهم|كلها|كامل|كاملين|الكل|لكل|tout|all)$/;
const ORD = [["اولي", "اول", "لولي", "لولا", "اوله", "1", "وحده", "واحد", "واحده"], ["ثانيه", "ثاني", "تانيه", "تاني", "2"], ["ثالثه", "ثالث", "تالته", "3"], ["رابعه", "رابع", "4"], ["خامسه", "خامس", "5"], ["سادسه", "سادس", "6"], ["سابعه", "سابع", "7"], ["ثامنه", "ثامن", "8"]];
export function pick(text, close = false) {
  const l = all(); if (!text || text.length > 90) return null; const K = plain(text).replace(/[٠-٩]/g, c => "٠١٢٣٤٥٦٧٨٩".indexOf(c)).replace(/[.!؟?،,:؛«»"'+&()-]+/g, " ").trim().split(/\s+/).filter(Boolean); if (!K.length || /[؟?]\s*$/.test(text)) return null;
  let verb = "", idea = false, every = false, weak = false, first = 0; const got = [], rest = [];
  for (let i = 0; i < K.length; i++) {
    const w = K[i], b = w.replace(/^و(?=.{2})/, "").replace(/^(?:ال|لل|ل|ب)(?=.{2})/, ""), m = w.match(VERB), o = ORD.findIndex(x => x.includes(b) || x.includes(w));
    if (m) { verb = verb && /هم/.test(verb) ? verb : m[1] || verb || "-"; continue; } if (IDEA.test(w)) { idea = true; continue; } if (ALL.test(w)) { every = true; continue; }
    if (/^(?:اخيره|اخير|اخرانيه|تاليه|اخره)$/.test(b)) { got.push(l.length - 1); continue; } if (/^(?:زوز|2|ثلاثه|3)$/.test(b) && /^(?:ال)?(?:اولين|اولانيين|لولين|لولانين)$/.test(K[i + 1] || "")) { first = /3|ثلا/.test(b) ? 3 : 2; i++; continue; } if (/^اول$/.test(w) && /^(?:زوز|2|ثلاثه|3)$/.test(K[i + 1] || "")) { first = /3|ثلا/.test(K[i + 1]) ? 3 : 2; i++; continue; }
    if (o >= 0 && !(o === 0 && /^(?:واحد|وحده|واحده)$/.test(b) && /^(?:ب|من)/.test(K[i + 1] || ""))) { got.push(o); continue; } if (w === "و") continue; if (FILL.test(w)) { weak = true; continue; } rest.push(b);
  }
  if (first) for (let i = 0; i < first; i++) got.push(i); const ix = [...new Set(got)].filter(i => i >= 0 && i < l.length).sort((a, b) => a - b);
  if (rest.length) {                                         // «اعمل متاع القهوة», or the name of the idea itself
    if (!l.length || !(verb || idea || close) || rest.length > 9 || idea && !verb && /(^| )(?:ال)?(?:افكار|اقتراحات|فكرات)( |$)/.test(K.join(" ")) || wants(text) && !l.some(x => plain(x.t) === plain(text))) return null; const r = rest.filter(x => x.length > 2 && !/^(?:متاع|علي|فيديو)$/.test(x)), hit = l.map((x, i) => { const t = plain(`${x.t} ${x.ask}`); return [r.filter(q => t.includes(q)).length, i]; }).filter(([n]) => n && n === r.length); const whole = l.findIndex(x => plain(x.t) === plain(text)); return whole >= 0 ? [whole] : r.length && hit.length === 1 && !ix.length ? [hit[0][1]] : null;
  }
  if (!verb && !idea && !close) return null; if (got.length && !ix.length) return l.length && (idea || close) ? [] : null; if (ix.length) return verb || idea || close ? ix : null;
  if (every && (verb || idea || close)) return l.map((_, i) => i); if (/هم|هوم/.test(verb)) return l.map((_, i) => i); if (idea && verb) return l.length === 1 ? [0] : /افكار|اقتراحات|فكرات/.test(K.join(" ")) ? l.map((_, i) => i) : [];
  if (/ها|و/.test(verb)) return close ? l.length === 1 ? [0] : [] : null; if (verb === "-" && K.length <= 2) return close ? l.length === 1 ? [0] : l.map((_, i) => i) : null; return weak && close && K.length <= 3 && /(^| )(هيا|اي|ايه|نعم|اوكي|ok|يلا|ابدا|باهي|طيب|برا|oui)( |$)/.test(K.join(" ")) ? l.map((_, i) => i) : null;
}

// ---------------------------------------------------------------- its own ideas
const OWN = [["قهوة الصباح، لقطة بلقطة", "الناس الكل تشوفها كل نهار", "فيديو على القهوة"], ["علاش البحر يداوي", "هادي، بكلام قصير", "فيديو على البحر"], ["5 فوائد للماء", "معلومة نافعة، تتبعث برشا", "فيديو على فوائد الماء"], ["بلادك في 20 ثانية", "تونس: سيدي بوسعيد، الصحراء، الزيتون", "فيديو على تونس 20 ثانية"], ["كلمة تفيّق اللي فشل", "تحفيز، على إيقاع قوي", "فيديو تحفيزي على النجاح"], ["نصائح نوم تخدم بالحقّ", "الناس الكل تشكي من النوم", "فيديو نصائح على النوم"], ["رسالة لأمّي", "حنين، بلاش صوت", "فيديو على أمي"], ["الصحاب اللي يبقاو", "كل واحد يبعثها لصاحبو", "فيديو على الصحاب"], ["الأرنب والفكرون", "حكاية صغيرة مرسومة", "فيديو قصة قصيرة"], ["ليلة في الصحراء", "نجوم ورمل وسكات", "فيديو على الصحراء"], ["كيفاش توفّر من شهريتك", "خطوات ساهلين", "فيديو نصائح على الفلوس"], ["الرياضة في 10 دقايق", "بلاش قاعة", "فيديو نصائح على الرياضة"], ["قطّوس يحكم في الدار", "خفيف ويضحّك", "فيديو على القطاطس"], ["قبل ما تبدا مشروع", "اللي ما يقولوهولكش", "فيديو نصائح على مشروع جديد"], ["الوقت يجري", "كلام يمسّ، موسيقى سينما", "فيديو على الوقت"], ["المطر من الشباك", "هادي، ينجم يولّي ستاتو", "فيديو على المطر"], ["الزيت متاعنا ذهب", "من الزيتونة للصحن", "فيديو على زيت الزيتون"], ["راجع بلاش تعب", "نصائح للتلامذة", "فيديو نصائح على القراية"]];
const shuffled = (l, s) => l.map((x, i) => [Math.sin((i + 1) * 97.13 + s * 13.7) * 1e4 % 1, x]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
export function local(q = {}, told = [], seed = Math.floor(Date.now() / 6e4)) {
  const n = q.n || 4, of = q.about || ""; if (of) { const T = of.replace(/^(?:ال)?/, m => m), k = !!subject(of); return shuffled([[`${T}، من أول لقطة`, "كلام قصير يشدّ، وتصاور قويين", `فيديو على ${T}`], [`معلومات على ${T}`, k ? "كل معلومة في مشهد" : "نقولوهم واحدة واحدة", `فيديو معلومات على ${T}`], [`إشهار على ${T}`, "كان تحب تبيع ولا تعرّف بيه", `إشهار على ${T}`], [`${T} في 15 ثانية`, "سريع، على الإيقاع، لتيك توك", `فيديو على ${T} 15 ثانية`], [`نصائح على ${T}`, "الناس تحفظ الفيديو وترجعلو", `فيديو نصائح على ${T}`], [`${T} بالعرض`, "ليوتوب ولا للتلفزة", `فيديو على ${T} بالعرض`]], seed).slice(0, n).map(([t, d, ask]) => ({ t, d, ask })); }
  const mine = [...new Set(told.map(t => subject(String(t))).filter(Boolean))].slice(0, 1).flatMap(s => { const w = String(s.w?.[0] || "").replace(/\+/g, " "); return w ? [{ t: `إشهار صغير على ${w}`, d: "على خدمتك إنت", ask: `إشهار على ${w}` }] : []; }), d = new Date(), day = d.getMonth() === 11 && d.getDate() > 20 || d.getMonth() === 0 && d.getDate() < 3 ? [{ t: "عام جديد", d: "تهنئة تبعثها لأحبابك", ask: "فيديو على رأس العام" }] : [];
  return [...mine, ...day, ...shuffled(OWN, seed).map(([t, d, ask]) => ({ t, d, ask }))].slice(0, n);
}
// for the video that is open: what it has not got yet. Each one is an order that the phone does alone
export function forVideo(st, n = 4) {
  const l = [], c = st.clips || [], has = k => (st[k] || []).length; if (!(st.audio || []).some(a => a.music)) l.push(["موسيقى على الإيقاع", "الفيديو بلاش موسيقى توّا", "زيد موسيقى حماسية"]); if (!c.some(x => x.look && x.look !== "none")) l.push(["ألوان سينما", "تعطي الفيديو روح", "ستيل سينمائي"]);
  if (c.length > 1 && !c.slice(1).some(x => x.trans && x.trans !== "none")) l.push(["نقلات بين اللقطات", "ما عادش يقصّ ناشف", "زيد انتقالات بين المقاطع"]); if (c.some(x => x.type === "video")) l.push(["الكلام مكتوب", "برشا ناس تتفرّج بلاش صوت", "اكتب الكلام"]); if (c.length && !c.some(x => x.zoom && x.zoom !== "none")) l.push(["حركة كاميرا", "تقرّب شويّة شويّة", "زيد زوم"]);
  l.push(["زر «تابعني» في اللخر", "اللي عجبو يتبعك", "زيد زر تابعني في اللخر"], ["خط يمشي مع الوقت", "الناس تكمّل للّخر", "زيد شريط التقدم"], ["لمسة فيلم قديم", "حبيبات وضوّ", "زيد تأثير فيلم قديم"]); return l.slice(0, n).map(([t, d, ask]) => ({ t, d, ask }));
}
// an answer of the AI: its own list, or the numbered lines of what it said
export function from(r, text) {
  if (Array.isArray(r?.ideas) && r.ideas.length) return r.ideas; if (!asks(text) && !/(أفكار|افكار)/.test(r?.say || "")) return [];
  const l = String(r?.say || "").split("\n").map(x => x.trim()).filter(x => /^(?:[•\-–*]|\d{1,2}\s*[.)\-:])\s*\S/.test(x)).map(x => x.replace(/^(?:[•\-–*]|\d{1,2}\s*[.)\-:])\s*/, "")); return l.length < 2 ? [] : l.slice(0, 8).map(x => { const m = x.replace(/[«»"]/g, "").match(/^(.{3,58}?)\s*(?:[:：،؛(]|\s[-–—]\s|$)(.*)$/), t = m ? m[1] : x.slice(0, 50); return { t, d: (m?.[2] || "").replace(/\)$/, ""), ask: "" }; });
}

// ---------------------------------------------------------------- the cards: each one has its button, and one for all of them
export function show(ag, l, go, more) {
  const d = el("div", "", "ideas"); l.forEach((x, i) => { const r = el("div", "", "idea" + (x.ok ? " ok" : "")), w = el("span"), b = el("button", x.ok ? "عاودها" : "اخدمها"); b.type = "button"; w.append(el("b", x.t)); if (x.d) w.append(el("small", x.d)); b.onclick = () => go([i]); r.append(el("i", String(i + 1)), w, b); d.append(r); });
  ag.put(d); const row = ag.buttons([...l.length > 1 ? [[`طبّقهم الكل (${l.length})`, () => go(l.map((_, i) => i))]] : [], ...more ? [["أفكار أخرين", more, true]] : []]); return { d, row };
}
export const isFilm = x => !!wants(x.ask);
