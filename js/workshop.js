// 🧰 8.1 everything is done inside the montage: what used to send the person to another page (a face that talks, a photo that copies the movements of a
// video, «شخصيتي», his own voice, 4K, the camera) is asked for here, by a button or by words, and its result takes its place on the timeline. What is
// missing (a photo, a voice) is asked for with the buttons that bring it, and the work goes on by itself.
import { plain } from "./library.js";
const G = "(?:(?:نحب|نحبك|حبيت|بربي|يعيشك|عيشك|هيا|ايا|باهي|حل|حللي|افتح|هات|زيد|زيدلي|اعمل|اعملي|اعمللي|دير|خلي|خليه|خليها|خليهم|حط|ركب|خلي التصويره|خلي الصوره|التصويره|الصوره|شخص|راجل|مره|الشخص|يولي|تولي) )*", X = "(?: (?:توا|هوني|بربي|يعيشك|عيشك|من فضلك|هذي|هذا|هاذي|هالتصويره|ال تصويره|في المونتاج|وحدك|لي))*", re = s => new RegExp(`^${G}(?:${s})${X}$`);
const L = [
  ["film", re("(?:ن?صور|تصور)(?:ني|لي)? فيديو(?: (?:جديد|بالكاميرا|بالتلفون|ليا|روحي))*|(?:ال)?كاميرا(?: متاع التلفون)?|ن?صور(?:ني)? (?:بالكاميرا|بالتلفون|روحي)|نصور|صورني|تصوير فيديو|تصوير|film(?:er)?")],
  ["photo", re("(?:ن?صور|تصور|خوذ|ناخو|خذ)(?:ني|لي)? تصويره(?: (?:جديده|بالكاميرا|بالتلفون|ليا|لروحي))*|سيلفي|selfie")],
  ["snap", re("(?:ا?حفظ|خرج|خوذ|خذ|نزل|هبط|صور)(?:لي)? (?:ال)?(?:لقطه|شاشه|لقطه شاشه)|لقطه(?: (?:ال)?شاشه)?|screenshot|capture|سكرين ?شوت|(?:ا?حفظ|خرج|نزل)(?:لي)? (?:ال)?(?:تصويره|صوره) (?:هذي|هاذي|اللي في الشاشه)(?: (?:في|علي) التلفون)?")],
  ["body", re("(?:[يت]قلد|قلد) (?:ال)?(?:بدن|حركه|حركات|رقصه|شطيح|شطحه)(?: (?:متاع|في|من) (?:ال)?فيديو| الفيديو)?|(?:[يت]قلد|قلد) (?:ال)?(?:وجه|وجوه)(?: (?:متاع|من) (?:ال)?فيديو)?|تقليد (?:ال)?(?:بدن|حركات|حركه|وجه)|(?:يعمل|تعمل) (?:نفس |كيف )(?:ال)?(?:حركات|حركه|رقصه)(?: (?:متاع|في) (?:ال)?فيديو| الفيديو)?|(?:ال)?تصويره تقلد (?:ال)?(?:فيديو|حركات|حركه)(?: .{0,20})?")],
  ["avatar", re("شخصيتي(?: (?:تحكي|تتكلم|تقول|في الفيديو))?|avatar|افاتار")],
  ["hands", re("[يت]حكي(?:و)? (?:ب ?)?(?:يديه|يديها|بيديه|بيديها|اليدين|باليدين)|[يت]حرك(?:و)? (?:يديه|يديها)(?: وهو يحكي| مع الكلام)?")],
  ["talk", re("[يت](?:حكي|تكلم)(?:و)?(?: (?:بصوتي|بالصوت|مع الصوت|علي الصوت))?|وجه يحكي|(?:ال)?تصويره (?:تحكي|تتكلم)|(?:ال)?صوره (?:تحكي|تتكلم)|حركلي الفم|حرك الفم|talking photo")],
  ["lips", re("(?:ال)?فم (?:يمشي )?(?:مع|علي) (?:ال)?صوت|lip ?sync|ليب ?سينك")],
  ["4k", re("(?:(?:صفي|صفيه|صفيها|حسن|حسنو|حسنها|كبر|كبرو|كبرها|رد|ردو|ردها|جوده) (?:.{0,14} )?)?(?:ل|الي |بال)?(?:4 ?k|كاتر كا|فور كي)")],
  ["mine", re("(?:رد|رجع|بدل|حول|ولي)(?:و|ه|ها|لي)? (?:.{0,10} )?(?:بصوتي|لصوتي|ل صوتي)|بصوتي|صوتي انا")],
  ["keep", re("(?:ا?حفظ|خزن|ابعث|حط|زيد)(?:لي)? (?:ال)?(?:مشروع|مشاريع|مشاريعي|خدمه|خدمتي|داتا)(?: (?:متاعي|هذا|الكل))? (?:في|علي|ل|لل|الي)? ?(?:ال)?(?:تلغرام|تليغرام|تليجرام|تيليجرام|telegram|ديسكسيون|ديسكسيو|discussion|شات)(?: متاعي)?")],
  ["draw", re("(?:ال)?رسم(?: بصبعي| بصبعك| باليد| بيدي)?|لوحه(?: ال)? ?رسم")],
];
export function service(text) { if (!text || text.length > 60 || /[؟?«"]/.test(text)) return ""; const t = plain(text).replace(/[.!،,]+/g, " ").replace(/\s+/g, " ").trim(); return L.find(([, r]) => r.test(t))?.[0] || ""; }
export const MODES = { talk: "talk", hands: "hands", body: "body", mimic: "body", avatar: "avatar", sync: "lips", enh: "4k", voice: "mine", lite: "talk", "3d": "alive", move: "act", cap: "cap" };

export const pick = (accept, then, capture = "") => { const i = document.createElement("input"); i.type = "file"; i.accept = accept; if (capture) i.setAttribute("capture", capture); i.hidden = true; document.body.append(i); i.onchange = () => { const f = [...i.files]; i.remove(); if (f.length) then(f[0]); }; i.oncancel = () => i.remove(); i.click(); return i; };
const AV = "taswira-avatar", face = async () => { try { const r = await (await caches.open(AV)).match("/avatar"); return r ? await r.blob() : null; } catch { return null; } }, keepFace = async f => { try { await (await caches.open(AV)).put("/avatar", new Response(f, { headers: { "Content-Type": f.type || "image/jpeg" } })); } catch {} };
export const forgetFace = async () => { try { await caches.delete(AV); } catch {} };

// s: what the studio lends (js/studio.js «shop»)
export async function run(k, s) {
  const say = (t, b) => { s.openAi(); s.log("", t); return b && s.buttons(b); }, of = kind => s.clip(kind);
  if (k === "film") return pick("video/*", f => s.add([f]), "environment"); if (k === "photo") return pick("image/*", f => s.add([f]), "environment"); if (k === "snap") return s.snap(); if (k === "draw") return s.draw(); if (k === "keep") return s.keep(); if (k === "cap") return s.ask("اكتب الكلام"); if (k === "act") { const c = of("image"); return c ? s.show(c, "act") : photo(s, c => s.show(c, "act")); } if (k === "alive") { const c = of("image"); return c ? s.alive(c) : photo(s, c => s.alive(c)); }
  if (k === "4k") { const c = of(""); return c ? s.tool("upscale", c, { size: "4k" }) : say("اختار تصويرة ولا فيديو قبل، ونصفّيوه 4K.", [["اختار", () => pick("video/*,image/*", async f => { const c = await s.put(f); if (c) s.tool("upscale", c, { size: "4k" }); })]]); }
  if (k === "mine") return s.owner() ? s.mine() : say("«بصوتي» يخدم كان لصاحب السرفار. نبدّل الصوت بطريقة أخرى؟", [["خشين", () => s.ask("خلي الصوت خشين")], ["رقيق", () => s.ask("خلي الصوت رقيق")]]);
  if (k === "talk" || k === "hands") { const c = of("image"); if (!c && of("video") && k === "talk") return run("lips", s); return c ? voice(s, c, () => s.tool(k, c)) : photo(s, c => voice(s, c, () => s.tool(k, c))); }
  if (k === "lips") { const c = of("video"); return c ? voice(s, c, () => s.tool("lips", c)) : say("حطّ فيديو فيه وجه باين، والفم يمشي مع الصوت الجديد.", [["اختار فيديو", () => pick("video/*", async f => { const c = await s.put(f); if (c) voice(s, c, () => s.tool("lips", c)); })]]); }
  if (k === "body") { const go = c => say("عطيني الفيديو اللي فيه الحركة: شخص واحد، بدنو ويديه يبانو، حتى 30 ثانية.", [["اختار فيديو الحركة", () => pick("video/*", f => s.tool("body", c, { video: f }))], ["نصوّر الحركة توّا", () => pick("video/*", f => s.tool("body", c, { video: f }), "environment"), true]]), c = of("image"); return c ? go(c) : photo(s, go); }
  if (k === "avatar") {
    const use = async f => { const c = await s.put(f, "شخصيتي"); if (c) voice(s, c, () => s.tool(/^video/.test(f.type) ? "lips" : "talk", c)); }, take = () => pick("image/*,video/*", async f => { if (f.size > 38e6) return s.toast("الملف كبير برشا"); await keepFace(f); use(f); }), had = await face();
    return had ? say("شخصيتك موجودة. نحطّوها تحكي؟", [["إي، حطّها", () => use(had)], ["بدّل الشخصية", take, true]]) : say("شخصيتك: تصويرة ليك ولا فيديو قصير، تحطّها مرّة وحدة برك وكل صوت تحكي بيه.", [["اختار تصويرتي", take]]);
  }
}
const photo = (s, then) => { s.openAi(); s.log("", "على شنوّة نخدمو؟ حطّ تصويرة شخص واحد، وجهو باين."); return s.buttons([["اختار تصويرة", () => pick("image/*", async f => { const c = await s.put(f); if (c) then(c); })], ["نصوّر توّا", () => pick("image/*", async f => { const c = await s.put(f); if (c) then(c); }, "user"), true]]); };
// a voice under this clip, or the ways of getting one
function voice(s, c, then) {
  if (s.voiced(c)) return then(); s.openAi(); s.log("", "وشنوّة يقول؟"); s.seek(c); return s.buttons([["سجّل صوتي توّا", () => { s.closeAi(); s.record(c, then); }], ["صوت من التلفون", () => pick("audio/*,video/*", async f => { if (await s.sound(f, c)) then(); })], ["نكتب الكلام وإنت تقراه", () => { s.log("", "اكتبلي الكلام هوني، ونقراوه بصوت."); s.expect(async t => { if (await s.read(t, c)) then(); }); }, true]]);
}
