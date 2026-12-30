// 🎯 10.2 what the video is for. Said in the person's own words or picked with a tap, kept with the project, and everything that is offered afterwards serves it.
// No screen and no network here: the questions, what is understood from a line, and the next steps on the phone alone. The AI adds its own (server/helper.py)
import { plain } from "./library.js";
export const KINDS = {
  sell: { n: "نبيع حاجة", w: /نبيع|تبيع|بيع|مبيعات|حرفاء|زبائن|كليون|اشهار|إشهار|promo|برومو|sell|vendre|عرض|تخفيض|صولد/, ok: "باهي، نبيعو", mood: "hype" },
  brand: { n: "نعرّف بروحي ولا بمشروعي", w: /نعرف (?:ب|الناس)|تعريف|مشروعي|الماركة|الماركه|البراند|brand|نشهر روحي/, ok: "باهي، نعرّفو بيك", mood: "calm" },
  story: { n: "نحكي حكاية", w: /نحكي|حكايه|قصه|story|وثائقي/, ok: "باهي، نحكيو الحكاية", mood: "calm" },
  teach: { n: "نفهّم ولا نعلّم", w: /نعلم|نفهم الناس|شرح|درس|نصيحه|نصايح|tuto|teach|معلومه/, ok: "باهي، نفهّمو الناس", mood: "calm" },
  fun: { n: "نضحّك ونلمّ المشاهدات", w: /نضحك|ضحك|مشاهدات|فيرال|viral|ترند|trend|buzz|بوز|نلم الناس/, ok: "باهي، نخدمو على المشاهدات", mood: "fun" },
  event: { n: "مناسبة ولا ذكرى", w: /عيد ميلاد|عرس|مناسبه|ذكري|تخرج|خطوبه|نهنئ|تهنئه/, ok: "باهي، نعملوها ذكرى مزيانة", mood: "calm" },
};
export const PLACES = { short: { n: "TikTok وReels", w: /تيك ?توك|tik ?tok|ريل|reels?|انست[اغق]|insta|سناب|shorts|شورت/, r: "9:16" }, tube: { n: "YouTube", w: /يوتيوب|youtube/, r: "16:9" }, post: { n: "منشور فيسبوك", w: /فيسبوك|فايسبوك|facebook|منشور/, r: "4:5" }, chat: { n: "WhatsApp", w: /واتساب|whatsapp|ستاتو/, r: "9:16" } };
export const MOODS = { hype: { n: "حماسي ويشدّ", w: /حماس|طاقه|سريع|يشد|قوي/, m: "حماسية" }, calm: { n: "هادي ومزيان", w: /هادي|هدوء|رايق|بشويه/, m: "هادية" }, lux: { n: "فاخر", w: /فاخر|لوكس|luxe|فخم|راقي/, m: "سينمائية" }, fun: { n: "يضحّك", w: /يضحك|مضحك|خفيف|فرحان/, m: "فرحانة" } };
const find = (M, t) => Object.keys(M).find(k => M[k].w.test(t)) || "";
const AIM = /(?:^| )(?:ال)?(?:هدف|هدفي|نهدف|نهدفو|غايه|الغايه)(?: |$)|^(?:و)?(?:نحب|حبيت|باش|نحبو|حاجتي)(?: ب?فيديو)?(?: (?:باش|ل))? ?(?:نبيع|نعرف|نشهر|نضحك|نعلم|نفهم|نجيب (?:ال)?حرفاء|نلم)|^(?:ال)?فيديو (?:هذا |هاذا )?(?:باش|ل|متاع) ?(?:نبيع|ال?بيع|نعرف|نضحك|نعلم|اشهار|عيد|عرس)/;
// a line -> what it says about the aim, or null. open: the question that was just asked («k», «of», «where», «mood»), so a short answer is enough
export function heard(text, open = "") {
  const t = plain(text).trim(); if (!t || t.length > 260 || /[؟?]\s*$/.test(text)) return null; const aim = AIM.test(t); if (!aim && !open) return null; if (!aim && (t.length > 45 && open !== "of" || /^(?:زيد|حط|نحي|فسخ|بدل|غير|قص|كبر|صغر|علي|نقص|هبط|حرك|خلي|رجع|صلح|امسح|زيدلي|راجع)(?: |$)/.test(t))) return null; const g = {}, k = find(KINDS, t), w = find(PLACES, t), m = find(MOODS, t);
  if (k && (aim || open === "k")) g.k = k; if (w && (aim || open)) g.where = w; if (m && (aim || /^(?:mood|where|k)$/.test(open))) g.mood = m;
  const of = String(text).match(/(?:نبيعو?|نعرّ?فو?\s+ب|نشهّ?رو?|إشهار\s+(?:على|لـ?)|اشهار\s+(?:على|لـ?))\s*([^،,.!\n]{2,50}?)(?=\s+(?:في|على|للـ?|لل|باش|و(?:نحب|يكون))(?:\s|\S)|[،,.!\n]|$)/)?.[1]?.trim(); if (of && !/^(?:حاجة|حاجه|شي|شوي)$/.test(of) && g.k) g.of = of;
  if (open === "of" && !g.k && t.length < 70) g.of = String(text).trim().replace(/^(?:على|عن|هو|هي)\s+/, ""); if (aim && !g.k && t.length > 14) g.said = String(text).trim().slice(0, 160); if (Object.keys(g).length && aim) g.said = String(text).trim().slice(0, 160);
  return Object.keys(g).length ? g : null;
}
// they want to know what we think, or don't know what to do: that is for the AI, not for a rule
export const opinion = t => !/[:：«"“]|^\s*(?:زيد|حط|حطّ|اكتب|بدّ?ل)/.test(t) && /(?:^| )(?:شنوه|شنو|شنيه|اش) (?:رايك|تقترح|تقترحلي|تنصح|تنصحني|تشوف|ناقص|ناقصو|ينقص|ينقصو)(?: |$)|^(?:ا?عطيني|قلي) (?:رايك|راي)|(?:^| )كيفاش (?:نخليه|نخليها) (?:احسن|اقوي|يشد|تشد)|(?:^| )كيفاش (?:نخلي|نجيب|نشد) (?:ال)?(?:ناس|عباد|مشاهدين|حرفاء)|^ما نعرفش (?:منين نبدا|شنوه نعمل|شنوه نزيد|شنوه ناقص|كيفاش نبدا)/.test(plain(t).replace(/[؟?!.،,]/g, " ").replace(/\s+/g, " ").trim());
export const known = g => !!(g && (g.k || g.said)), told = g => [g.k && KINDS[g.k]?.n, g.of, g.where && PLACES[g.where]?.n, g.mood && MOODS[g.mood]?.n].filter(Boolean).join(" · ") || g.said || "";
// what isn't known yet and is worth a tap: the aim, what it is about, where it goes, how it feels
export const asks = g => g.quiet ? "" : !known(g) ? "k" : !g.of && /^(?:sell|brand|teach|story)$/.test(g.k || "") && !g.noof ? "of" : !g.where ? "where" : !g.mood ? "mood" : "";
export const Q = { k: "شنوّة نهدفو بالفيديو هذا؟", of: { sell: "شنوّة نبيعو؟ اكتبهالي.", brand: "شنوّة اسم المشروع ولا الخدمة؟", teach: "على شنوّة نحكيو؟", story: "على شنوّة الحكاية؟" }, where: "وين باش تنشرو؟", mood: "كيفاش تحبّو يكون؟" };
export const list = q => q === "k" ? Object.entries(KINDS).map(([k, v]) => [v.n, { k }]) : q === "where" ? Object.entries(PLACES).map(([k, v]) => [v.n, { where: k }]) : q === "mood" ? Object.entries(MOODS).map(([k, v]) => [v.n, { mood: k }]) : [];

// the next steps that serve the aim, the ones that are not there yet: [what the button says, the order]. An order that begins with ? needs a word of theirs first («?the question|the order with {}»): a price, a mark, a name is never made up. s: { n clips, photo, video, texts, music, caps, mg: [kinds], cut, dur }
export function next(g, s) {
  const l = [], add = (n, o, no) => { if (!no) l.push([n, o]); }, of = g.of || "", M = MOODS[g.mood]?.m || "حماسية", mg = new Set(s.mg || []), has = (...k) => k.some(x => mg.has(x));
  if (!s.n) return of || g.k === "fun" ? [["اعملي الفيديو كامل", film(g)], ["عندي تصاور وفيديوات", ">pick"], ["اعطيني 3 أفكار", of ? `اعطيني أفكار فيديوات على ${of}` : "اعطيني أفكار"]] : [["عندي تصاور وفيديوات", ">pick"], ["اعطيني 3 أفكار", "اعطيني أفكار"]];
  if (g.k === "sell") { add("سوم يضرب", "?قدّاش السوم؟ مثلاً: 120 لـ 59 $|زيد سوم من {}", has("price")); add("قصّ المنتج وحطّو على منصّة", "بدّل الخلفية بمنصّة", !s.photo || s.cut); add("تقييم الحرفاء بالنجوم", "?قدّاش التقييم الصحيح متاعكم؟ مثلاً: 4.6 على Google|زيد نجوم {}", has("stars")); }
  if (g.k === "brand") { add("كشف الاسم", of ? `زيد كشف الاسم: ${of}` : "?شنوّة الاسم اللي يتكشف؟|زيد كشف الاسم: {}", has("reveal")); add("بلاصتك على الخريطة", "?شنوّة نكتبو تحت البلاصة؟ مثلاً: وسط المدينة|زيد بلاصة على الخريطة: {}", has("pin")); }
  if (g.k === "teach") { add("خطوات مرقّمة", "?شنوّة الخطوات؟ مثلاً: اختار، اطلب، يوصلك|زيد خطوات: {}", has("steps", "list")); add("هايلايتر على المهمّ", "?شنوّة الجملة المهمّة؟|هايلايتر: «{}»", has("marker")); }
  if (g.k === "story") { add("تصويرة سينما", "ألوان سينما", s.look); add("خطّ الزمن", "?شنوّة التواريخ؟ مثلاً: 2019 البداية، 2022 أول محل|زيد خط الزمن: {}", has("dates")); }
  if (g.k === "fun") { add("كلمات تضرب", "?شنوّة الجملة اللي تضرب؟|كلمات تضرب: «{}»", has("kinetic")); add("واو!", "زيد فقاعة واو", has("bang")); add("اهتزاز على الضربة", "زيد اهتزاز", s.fx); }
  if (g.k === "event") { add("تهنئة في الأول", "?شنوّة نكتبو في التهنئة؟|زيد عنوان: {}", has("title")); }
  add("الكلام مكتوب", "اكتب الكلام على الفيديو", s.caps || !s.video); add(`موسيقى ${M}`, `زيد موسيقى ${M}`, s.music); add("شوف كيفاش يتحرّك وحدو", "خلّيها تعوم في الهوا", !s.photo || !s.cut || s.moved);
  add("زرّ «تابعني» في الآخر", "زيد زر تابعني", has("follow") || g.k === "event"); add("ختمة", `زيد خاتمة: ${g.k === "sell" ? "اطلب توّا" : of || "شكراً على المشاهدة"}`, has("outro")); add("راجعو معايا", "راجع الفيديو");
  return l.slice(0, 4);
}
export const film = g => `اعمللي فيديو ${{ sell: "إشهار على", brand: "تعريف على", teach: "شرح على", story: "حكاية على", fun: "مضحك على", event: "تهنئة على" }[g.k] || "على"} ${g.of || "حاجة تضحّك"}${g.where === "tube" ? " بالعرض" : ""}${g.mood ? `، ${MOODS[g.mood].n}` : ""}`;
export const forAI = g => known(g) ? { ...(g.k && { for: { sell: "sell something", brand: "make a person or a business known", story: "tell a story", teach: "explain or teach", fun: "make people laugh, get views", event: "an occasion or a memory" }[g.k] }), ...(g.of && { about: g.of }), ...(g.where && { goes_to: PLACES[g.where]?.n }), ...(g.mood && { feeling: { hype: "energetic", calm: "calm and beautiful", lux: "luxurious", fun: "funny, light" }[g.mood] }), ...(g.said && { in_their_words: g.said }) } : undefined;
