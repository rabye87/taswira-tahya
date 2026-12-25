// 💬 4.3 the agent of the home page: understands what is asked, answers at once, and starts the app's services itself.
// Plain orders are understood here on the phone; the rest goes to the quick agents of the server (server/helper.py).
import { popup } from "./chat.js";
import { plain } from "./library.js";
import * as Mem from "./memory.js";
import { TRIED, asksPrompt, sheet } from "./sense.js";

const MOVE_W = [["dance", /رقص|شطح/], ["clap", /صفق|تصفيق/], ["wave", /سلم|يوشر|باي/], ["gest", /يشرح/], ["near", /قرب|زوم/], ["far", /بعد الكاميرا|تبعد/], ["side", /جنب/], ["turn", /يدور|راسو/]];
// words -> { say, do }. loose: nobody to ask, so any sign will do; else only short and plain orders
export function order(text, loose = false) {
  const t = plain(text), short = t.length <= 24, yes = (say, ...d) => ({ say, do: d }), make = (mode, opts = {}) => ({ do: "make", mode, opts });
  if (/^(نحب |نحبك |حبيت |تنجم )?(ت|ن)?(ولد|ارسم|رسم|تخيل|generi|genere|generate|dessine)(لي)?( |$)/.test(t)) return yes("الرسّام في الاستوديو، نحلّوه ونرسموها غادي.", { do: "studio", use: "none", ask: text });
  if (!t || (!short && !loose)) return null;
  if (/[؟?]\s*$/.test(text) || /(^| )(علاش|كيفاش|وقتاش|شنوه|شنيه|قداش|فين|هل)( |$)|(^| )ما ?\S+ش( |$)|(^| )(موش|مش|بلاش|مشوه|مشوهين|مشوهه|غالط|خايب)( |$)/.test(t)) return null;      // a question or a complaint is never an order
  if (/^(اهلا|سلام|عسلامه|صباح الخير|مسا الخير|salut|hello|bonjour)( .{0,8})?$/.test(t)) return yes("أهلا بيك! قلّي شنوّة نعملولك: تصويرة تحكي، فيديو صافي، كتابة، ولا مونتاج.");
  if (/^(خدماتي|فيديوهاتي|فيديواتي|وين (ال)?فيديو.*)$/.test(t)) return yes("هاهي خدماتك.", { do: "open", what: "mine" });
  if (/^(نحب )?(ن|ت)?(فسخ|امسح|نحي|احذف|مسح|فرغ)(لي)? (كل شي|كل شيء|الكل|المشروع|المونتاج)( الكل)?$/.test(t)) return yes("«فسّخ كل شي» يخدم في المونتاج. نحلّهولك، وقولهالو غادي.", { do: "open", what: "studio" });
  if (/^(ال)?(اعدادات|settings|reglages)$/.test(t)) return yes("هاهي الإعدادات.", { do: "open", what: "settings" });
  if (/^(حل |افتح )?(ال)?مكتبه$/.test(t)) return yes("نحلّك المكتبة.", { do: "library" });
  if (/^(حل |افتح )?(ال)?(مونتاج|studio)$/.test(t)) return yes("نحلّك المونتاج.", { do: "open", what: "studio" });
  if (/^(بطل|بطلها|وقف|وقفها|stop|cancel)$/.test(t)) return yes("نوقّفها.", { do: "cancel" }); if (/^(عاود|عاودها|retry)$/.test(t)) return yes("نعاودوها.", { do: "retry" });
  if (/(avatar|افاتار|شخصيتي)/.test(t)) return yes("شخصيتك تحكي بالصوت.", make("avatar"));
  const mv = MOVE_W.find(([, r]) => r.test(t)); if (mv && /خلي|حرك|رقص|شطح|صفق|سلم|اعمل|التصويره/.test(t) && !/فيديو/.test(t)) return yes("نحرّكوها بالكود، والوجه يبقى هو هو.", make("move", { move: mv[0], secs: 6 }));
  if (/^(حسن|نظف|صفي|كبر الجوده|4k|2k|upscale)|(4k|2k)$/.test(t) || (loose && /جوده|صافي/.test(t))) return yes("نصفّيوها ونكبّرو الجودة.", make("enh", { size: /4k/.test(t) ? "4k" : "2k", look: /سينما/.test(t) ? "cinema" : /دافي/.test(t) ? "warm" : "natural" }));
  if (/^(اكتب|كتابه|ترجمه|سوتيتر|caption)/.test(t) && (short || loose)) return yes("نسمعو الكلام ونكتبوه على الفيديو.", make("cap", { style: /صندوق/.test(t) ? "box" : "tiktok" }));
  if (/بيديه|بيديها|يحرك يديه/.test(t)) return yes("نخلّيوه يحكي بصوتك ويحرّك يديه.", make("hands")); if (/^(يقلد|قلد)|يقلد البدن/.test(t)) return yes("التصويرة تعاود حركة البدن متاع الفيديو.", make("body"));
  if (/^(lip|ليب)|فيديو يحكي|ركب الصوت/.test(t)) return yes("نركّبو الصوت على فم الشخص في الفيديو.", make("sync")); if (/تحكي|يحكي|يغني|تغني/.test(t)) return yes("نخلّيو التصويرة تحكي بيديها بالصوت متاعك.", make("hands"));
  if (/منتج|مونتاج|موسيقي|قص |مؤثر|موثر|ملصق/.test(t) && (loose || /^(منتج|زيد|قص)/.test(t))) return yes("نحلّ المونتاج ونعملوها غادي.", { do: "studio", use: "last", ask: short && /^منتج/.test(t) ? "منتجلي الفيديو هذا مونتاج محترف" : text });
  return null;
}

// app: what the page lends (app.js): state(), make(mode, opts) -> what is missing, need, go, open, cancel, retry, team, studio, server()
export function start(app) {
  const ag = popup({ title: "المساعد", hint: "قلّي شنوّة تحب", hello: "أهلا! قلّي شنوّة تحب، بالكتابة ولا بصوتك، ونعملها توّا.", onSay: ask,
    chips: ["اعطيني برومت", "خلّي تصويرتي ترقص", "تصويرة تحكي بصوتي", "صفّيلي فيديو 2K", "اكتب الكلام على فيديو", "منتجلي آخر فيديو", ["المكتبة", () => act({ do: "library" })], ["وين وصلت الخدمة؟", () => ask("وين وصلت الخدمة؟")]], onOpen: () => { app.server().catch(() => {}); app.opened(true); }, onClose: () => app.opened(false) });
  let busy = false, want = null, row = null;
  async function ask(text, voice) {
    text = (text || "").trim(); if (busy || (!text && !voice)) return; ag.open(); const mine = ag.log("", text || "🎙️ ...", true); if (text.length > 170 || text.split("\n").filter(l => l.trim().length > 3).length > 3) { ag.log("", "هذا برومت كامل: نحلّو الاستوديو ونخدموه غادي."); return app.studio("none", text); }
    { const q = text && Mem.about(text); if (q && q.what !== "done") { if (q.what === "card") return Mem.card(ag); if (q.what === "clear") return Mem.wipe(ag); const l = Mem.forget(q.of); return ag.log("", l.length ? `نسيت: ${l.map(f => `«${f.t}»`).join("، ")}.` : "هذي ما كنتش حافظها."); }
      if (text && /قل[ّ]?د.{0,8}(?:ال)?(?:فيديو|فيدو|إشهار)|هندسة عكسية|أ?فلام جاهزة/.test(text) && !/حرك/.test(text)) { location.href = "studio.html#" + (/جاهزة/.test(text) ? "films" : "copy"); return; }
    const w = text && Mem.wish(text), f = w && Mem.add(w.fact); if (f) { ag.keep(text); Mem.saved(ag, f); ag.keep(`حفظتها: ${f.t}`, true); return; } }
    let r = text && order(text);
    if (!r) {
      busy = true; ag.wait(true);
      try { const S = await app.server(); r = await S.agent("home", text, { ...await app.state(), v: 64, memory: Mem.told() }, ag.talk, voice); if (r.remember) { const f = Mem.add(r.remember); if (f) setTimeout(() => Mem.saved(ag, f), 50); } }
      catch (e) { app.err(e); r = text && order(text, true); r = r ? { ...r } : { say: `${navigator.onLine ? e.message && !/fetch|abort|timed/i.test(e.message) ? e.message : "السرفار ما جاوبش توّا" : "ما ثماش كونكسيون"}. قلّي بكلام قصير، مثلاً: «خلّيها ترقص»، «صفّي 2K»، «منتجلي آخر فيديو».`, do: [] }; }
      busy = false; ag.wait(false); if (r.heard) mine.textContent = text = r.heard;
    }
    if (!r.prompt && asksPrompt(plain(text))) r = { say: "ما نجّمتش نكتب واحد جديد توّا. هاو واحد مجرّب، تنجّم تبدّل فيه.", prompt: TRIED };
    ag.keep(text); if (r.say) { ag.log("", r.say); ag.keep(r.say, true); } if (r.prompt) sheet(ag, r.prompt, v => app.studio("none", v)); if (r.by && r.sec) ag.log("", `${r.by} · ${r.sec} ث`).className = "by";
    for (const a of r.do || []) try { await act(a, text); } catch (e) { ag.log("", "ما نجّمتش: " + (e.message || e)); }
  }
  async function act(a, said = "") {
    if (a.do === "make") { want = { mode: a.mode }; const miss = app.make(a.mode, a.opts || {}); return miss.length ? need(miss) : begin(); }
    if (a.do === "studio") return app.studio(a.use || "last", a.ask || said); if (a.do === "library") return app.studio("none", "", "sound");
    if (a.do === "open") return app.open(a.what); if (a.do === "team") { const ok = await app.team(a.text); return ag.buttons(ok ? [["شوف الفريق شنوّة يقول", () => app.open("team"), true]] : []); }
    if (a.do === "retry") return ag.log("", await app.retry() ? "رجعت تخدم." : "ما ثمّا شي نعاودوه."); if (a.do === "cancel") { const l = await app.jobs(); if (!l.length) return ag.log("", "ما ثمّا حتى خدمة تمشي توّا."); if (l.length === 1) { await l[0].stop(); return ag.log("", `وقّفت «${l[0].name}».`); } return ag.buttons(l.map(j => [`وقّف «${j.name}»`, async (b, r) => { b.remove(); await j.stop(); }, true])); }
  }
  function need(miss) { row?.remove(); row = ag.buttons(miss.flatMap(k => app.need(k))); }      // the buttons to give what is missing; it starts by itself right after
  function begin() { row?.remove(); row = null; const m = want?.mode; want = null; if (m === "lite") return ag.buttons([["ابدا على التلفون", (b, r) => { r.remove(); ag.close(); app.go(); }]]); app.go(); }
  let was = "";
  return Object.assign(ag, { ask, files(mode, miss) { if (!want) return; if (mode !== want.mode) { want = null; row?.remove(); return; } const k = miss.join(); if (k === was && row) return; was = k; if (miss.length) need(miss); else { ag.log("", "كمّلو الملفات، نبداو توّا."); begin(); } },
    done(name, see) { ag.log("", `كملت «${name}».`); ag.buttons([["شوفها", () => { ag.close(); see(); }]]); if (!ag.isOpen) ag.dot(true); } });
}
