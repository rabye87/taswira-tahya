// 💬 4.3 the agent of the home page: understands what is asked, answers at once, and starts the app's services itself.
// Plain orders are understood here on the phone; the rest goes to the quick agents of the server (server/helper.py).
import { place, SAY } from "./places.js";
import { wants, alone, SUGGEST } from "./maker.js";
import { wants as talker } from "./talker.js";
import * as Ideas from "./ideas.js";
import { popup } from "./chat.js";
import { plain } from "./library.js";
import * as Mem from "./memory.js";
import { TRIED, asksPrompt, sheet } from "./sense.js";
import * as Mate from "./mate.js";
import * as Bring from "./bring.js";

const MOVE_W = [["dance", /رقص|شطح/], ["clap", /صفق|تصفيق/], ["wave", /سلم|يوشر|باي/], ["gest", /يشرح/], ["near", /قرب|زوم/], ["far", /بعد الكاميرا|تبعد/], ["side", /جنب/], ["turn", /يدور|راسو/]];
// words -> { say, do }. loose: nobody to ask, so any sign will do; else only short and plain orders
export function order(text, loose = false) {
  const t = plain(text), short = t.length <= 24, yes = (say, ...d) => ({ say, do: d }), make = (mode, opts = {}) => ({ do: "make", mode, opts });
  if (/^(نحب |نحبك |حبيت |تنجم )?(ت|ن)?(ولد|ارسم|رسم|تخيل|generi|genere|generate|dessine)(لي)?( |$)/.test(t)) return yes("الرسّام في الاستوديو، نحلّوه ونرسموها غادي.", { do: "studio", use: "none", ask: text });
  if (/^(?:اخترع|اخترعلي|اخترعلنا|ابتكر|ابتكرلي)(?: .*)?(?:مؤثر|موثر|ايفي|فلتر|دخل[هة]|انتقال|لون|الوان|زر|اداه|شي|حاجه)(?: |$)|^(?:اخترع|اخترعلي)$|^(?:زيد|زيدلي|اعملي|اصنعلي|نحب) (?:\S+ )?(?:زر|بوتون|اداه|مهاره)(?: |$)/.test(t) && t.length < 200) return yes("ننجّم. نحلّ المونتاج ونصنعهالك غادي.", { do: "studio", use: "last", ask: text });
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
  const CH = ["اعمللي فيديو", "اعطيني أفكار", "اعطيني برومت", "خلّي تصويرتي ترقص", "تصويرة تحكي بصوتي", "صفّيلي فيديو 2K", "اكتب الكلام على فيديو", "منتجلي آخر فيديو", "هبّطلي 4 تصاور متاع بحر", ["المكتبة", () => act({ do: "library" })], ["وين وصلت الخدمة؟", () => ask("وين وصلت الخدمة؟")]];
  const ag = popup({ title: "المساعد", hint: "قلّي شنوّة تحب", hello: Mate.able() ? `${Mate.name() ? `أنا ${Mate.name()}، ` : ""}الوكيل متاعك. قلّي شنوّة تحب، ولو بكلمتين. نلوّجلك في الإنترنت بالمتصفّح متاعي ونخدملك التطبيق.` : "أهلا! قلّي شنوّة تحب، بالكتابة ولا بصوتك، ونعملها توّا.", onSay: ask,
    chips: CH, onOpen: () => { app.opened(true); mine(); }, onClose: () => app.opened(false) });
  // 6.9 the owner's own agent: its name on the window, what it can do on the buttons, and the first time it asks for a name
  let met = false; const known = async S => { if (S.isOwner() && !Mate.able()) await S.check(15000).catch(() => {}); return S; }, dress = () => { ag.title(Mate.name() || "الوكيل متاعك", () => { if (!document.querySelector("#aiLog .nm")) Mate.baptise(ag, app.server, false); }); ag.chips([...Mate.CHIPS, ...CH]); };
  function mine() { if (Mate.able()) dress(); app.server().then(known).then(async S => { if (!Mate.able() || met) return; met = true; dress(); await Mate.sync(S); ag.title(Mate.name() || "الوكيل متاعك"); if (!Mate.name() && !localStorage.getItem("mate_met")) Mate.baptise(ag, app.server, true); }).catch(() => {}); }
  mine.title = () => Mate.able() && Mate.name() && ag.title(Mate.name());
  let busy = false, want = null, row = null, about = false;
  async function ask(text, voice) {
    text = (text || "").trim(); if (busy || (!text && !voice)) return; ag.open(); const mine = ag.log("", text || "🎙️ ...", true); if (Mate.able() ? Mate.brief(text) && text.length > 170 : text.length > 170 || text.split("\n").filter(l => l.trim().length > 3).length > 3) { ag.log("", "هذا برومت كامل: نحلّو الاستوديو ونخدموه غادي."); return app.studio("none", text); }
    { const q = text && Mem.about(text); if (q && q.what !== "done") { if (q.what === "card") return Mem.card(ag); if (q.what === "clear") return Mem.wipe(ag); const l = [...Mem.forget(q.of), ...(Mate.able() ? Mate.forget(q.of).map(t => ({ t })) : [])]; if (l.length || !Mate.able()) return ag.log("", l.length ? `نسيت: ${l.map(f => `«${f.t}»`).join("، ")}.` : "هذي ما كنتش حافظها."); }
      if (text && /قل[ّ]?د.{0,8}(?:ال)?(?:فيديو|فيدو|إشهار)|هندسة عكسية|أ?فلام جاهزة/.test(text) && !/حرك/.test(text)) { location.href = "studio.html#" + (/جاهزة/.test(text) ? "films" : "copy"); return; }
    const w = text && Mem.wish(text), f = w && Mem.add(w.fact); if (f) { ag.keep(text); Mem.saved(ag, f); ag.keep(`حفظتها: ${f.t}`, true); return; } }
    { const n = text && Mate.able() && Mate.called(text); if (n) { Mate.rename(ag, app.server, n); return ag.log("", `باهي، من توّا اسمي ${Mate.name()}.`); } }
    { const m = text && Bring.more(text), w = m?.want && !m.put ? m.want : text && !m && Bring.wants(text); if (m?.put) { ag.keep(text); return Bring.send(m.list, m.want.then, m.want.over); } if (w && !(w.ai && Mate.able())) { ag.keep(text); return fetchAll(w); } }
    { const w = text && place(text); if (w && w !== "home") { ag.keep(text); ag.log("", SAY[w]); ag.keep(SAY[w], true); return w === "library" ? app.studio("none", "", "sound") : app.place(w); } }
    { const ix = text && Ideas.pick(text, Ideas.near(ag.talk)); if (ix && !(Bring.since() > Ideas.at() && Bring.more(text))) { ag.keep(text); return apply(ix); } const q = text && Ideas.asks(text); if (q) return ideas(text, q); }
    { const a = text && talker(text); if (a && (!a.photo || a.say || a.topic)) { ag.keep(text); ag.log("", "باهي، نحلّو المونتاج: صوت، فم وحركات."); return app.studio(a.photo ? "file" : "none", text); } }
    { const w = text && (wants(text) || alone(text)); if (w && !(w.bare && !w.free)) { ag.keep(text); ag.log("", "باهي، نحلّو المونتاج ونخدمو الفيديو كامل."); return app.studio("none", wants(text) ? text : "فيديو على " + text); } if (w) { ag.keep(text); ag.log("", "على شنوّة تحب الفيديو؟"); ag.keep("على شنوّة تحب الفيديو؟", true); about = true; return ag.buttons([...SUGGEST.map(t => [t.replace(/^فيديو /, ""), () => ask(t), true]), ["إنت اختار", () => ask("اعمللي فيديو على كيفك")]]); }
      if (text && about && text.length < 90 && !order(text) && wants("فيديو على " + text)) { about = false; ag.keep(text); return app.studio("none", "فيديو على " + text); } about = false; }
    let r = text && order(text);
    if (!r) {
      busy = true; ag.wait(true);
      try { const S = await known(await app.server()); const st = { ...await app.state(), v: 64, memory: Mem.told() }; r = Mate.able() ? await Mate.run(ag, S, text, st, voice) : await S.agent("home", text, st, ag.talk, voice); if (r.remember) { const f = Mem.add(r.remember); if (f) setTimeout(() => Mem.saved(ag, f), 50); } }
      catch (e) { app.err(e); r = text && !Bring.skills(text) && order(text, true); r = r ? { ...r } : [409, 429, 503].includes(e.status) && Mate.able() ? { say: e.message + ".", do: [] } : { say: `${navigator.onLine ? e.message && !/fetch|abort|timed/i.test(e.message) ? e.message : "السرفار ما جاوبش توّا" : "ما ثماش كونكسيون"}. قلّي بكلام قصير، مثلاً: «خلّيها ترقص»، «صفّي 2K»، «منتجلي آخر فيديو».`, do: [] }; }
      busy = false; ag.wait(false); if (r.heard) mine.textContent = text = r.heard;
    }
    if (Bring.skills(text)) r = await Bring.ready(r);
    if (!r.prompt && asksPrompt(plain(text))) r = { say: "ما نجّمتش نكتب واحد جديد توّا. هاو واحد مجرّب، تنجّم تبدّل فيه.", prompt: TRIED };
    ag.keep(text); await tell(r, text);
  }
  // 💡 6.11 the ideas: shown as cards, kept (js/ideas.js), and done in the editor, one after the other
  async function ideas(text, q) {
    if (text) ag.keep(text); let l = [], say = ""; if (Mate.able() && navigator.onLine) { busy = true; ag.wait(true); try { const S = await known(await app.server()), r = await Mate.run(ag, S, text || "أفكار أخرين", { ...await app.state(), v: 64, memory: Mem.told(), had: Ideas.all().map(x => x.t) }); l = Ideas.from(r, text || "أفكار"); if (l.length) { say = /^[•\d-]/.test(r.say) || r.say.split("\n")[0].length > 160 ? "" : r.say.split("\n")[0]; Mate.under(ag, { ...r, choices: null }, ask); } } catch {} busy = false; ag.wait(false); }
    if (!l.length) l = Ideas.local(q, Mem.told()); l = Ideas.keep(l); ag.log("", say || `هاو ${l.length === 1 ? "فكرة" : l.length + " أفكار"}. اضغط على اللي تعجبك، ولا قول «طبّقهم».`); ag.keep(Ideas.line(l), true); Ideas.show(ag, l, apply, () => ideas("", q));
  }
  function apply(ix) {
    const l = Ideas.all(); if (!l.length) { ag.log("", "ما عنديش أفكار محفوظين توّا. هاو شويّة، قول «طبّقهم» كان عجبوك."); return ideas("", { n: 4, about: "" }); } if (!ix.length) { ag.log("", "أنا وحدة؟"); Ideas.show(ag, l, apply); return ag.keep(Ideas.line(l), true); }
    ag.log("", ix.length === 1 ? `باهي، نخدمو «${l[ix[0]].t}» في المونتاج.` : `باهي، نخدموهم الكل (${ix.length}) في المونتاج، وحدة وحدة.`); return app.studio(ix.every(i => Ideas.isFilm(l[i])) ? "none" : "last", "طبّق الأفكار " + ix.map(i => i + 1).join(" و "));
  }
  // the answer: its words, what comes under them, then what it does
  async function tell(r, text) {
    { const l = r.again ? (Ideas.keep(r.ideas), []) : Ideas.from(r, text); if (l.length) { const k = Ideas.keep(l), head = r.ideas?.length ? r.say : r.say.split("\n").filter(x => !/^\s*(?:[•\-–*]|\d{1,2}\s*[.)\-:])/.test(x)).join("\n").trim(); ag.log("", head || "هاو أفكار:"); ag.keep(Ideas.line(k), true); Ideas.show(ag, k, apply); Mate.under(ag, { ...r, choices: null }, ask); return; } }
    if (r.say) { ag.log("", r.say); ag.keep(r.say, true); } Mate.under(ag, r, ask); if (r.prompt) sheet(ag, r.prompt, v => app.studio("none", v)); if (r.by && r.sec) ag.log("", `${r.by} · ${r.sec} ث`).className = "by";
    { const l = (r.do || []).filter(a => a.do === "skill"); if (l.length) await Bring.learned(ag, l, t => app.studio("last", t)); }
    for (const a of (r.do || []).filter(a => a.do !== "skill")) try { await act(a, text); } catch (e) { ag.log("", "ما نجّمتش: " + (e.message || e)); }
  }
  async function fetchAll(w) { busy = true; try { await Bring.run(ag, w, { server: app.server, put: (l, w) => Bring.send(l, w.then, w.over) }); } finally { busy = false; } }
  async function act(a, said = "") {
    if (a.do === "bring") return fetchAll({ items: a.items, put: a.put, over: a.over, then: a.then || "" });
    if (a.do === "make") { want = { mode: a.mode }; const miss = app.make(a.mode, a.opts || {}); return miss.length ? need(miss) : begin(); }
    if (a.do === "studio") return app.studio(a.use || "last", a.ask || said); if (a.do === "library") return app.studio("none", "", "sound");
    if (a.do === "open") return app.open(a.what); if (a.do === "team") { const ok = await app.team(a.text); return ag.buttons(ok ? [["شوف الفريق شنوّة يقول", () => app.open("team"), true]] : []); }
    if (a.do === "retry") return ag.log("", await app.retry() ? "رجعت تخدم." : "ما ثمّا شي نعاودوه."); if (a.do === "cancel") { const l = await app.jobs(); if (!l.length) return ag.log("", "ما ثمّا حتى خدمة تمشي توّا."); if (l.length === 1) { await l[0].stop(); return ag.log("", `وقّفت «${l[0].name}».`); } return ag.buttons(l.map(j => [`وقّف «${j.name}»`, async (b, r) => { b.remove(); await j.stop(); }, true])); }
  }
  function need(miss) { row?.remove(); row = ag.buttons(miss.flatMap(k => app.need(k))); }      // the buttons to give what is missing; it starts by itself right after
  function begin() { row?.remove(); row = null; const m = want?.mode; want = null; if (m === "lite") return ag.buttons([["ابدا على التلفون", (b, r) => { r.remove(); ag.close(); app.go(); }]]); app.go(); }
  let was = "";
  // what was asked in the Telegram chat and is done here (the button under the bot's answer)
  async function from(id, i) { ag.open(); busy = true; ag.wait(true); let r; try { r = await Mate.follow(ag, await app.server(), id); } catch { r = { say: "هذي قدمت وما عادش عندي. عاود قلّي شنوّة تحب.", do: [] }; } busy = false; ag.wait(false); await tell(r, r.heard || ""); if (i != null && r.ideas?.length) apply(+i ? [+i - 1] : r.ideas.map((_, n) => n)); }
  return Object.assign(ag, { ask, from, named: mine.title, files(mode, miss) { if (!want) return; if (mode !== want.mode) { want = null; row?.remove(); return; } const k = miss.join(); if (k === was && row) return; was = k; if (miss.length) need(miss); else { ag.log("", "كمّلو الملفات، نبداو توّا."); begin(); } },
    done(name, see) { ag.log("", `كملت «${name}».`); ag.buttons([["شوفها", () => { ag.close(); see(); }]]); if (!ag.isOpen) ag.dot(true); } });
}
