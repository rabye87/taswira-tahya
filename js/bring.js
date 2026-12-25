// 🧺 6.9 «هبّطلي 3 تصاور متاع بحر», «لوّجلي على 4 فيديوات قهوة وزيدهم في المونتاج»: several free pictures, videos and sounds at once. They are looked for, seen here,
// and put on the timeline together (js/studio.js putMany), kept in the library, or saved on the phone. Also what a link gives, and the skills that the agent wrote.
import { plain } from "./library.js";
import { english, sight } from "./sights.js";
const NUM = { "زوز": 2, "اثنين": 2, "ثلاثه": 3, "ثلاث": 3, "اربعه": 4, "اربع": 4, "خمسه": 5, "خمس": 5, "سته": 6, "ست": 6, "سبعه": 7, "سبع": 7, "ثمنيه": 8, "ثمانيه": 8, "برشا": 6, "شويه": 3, "كم": 3, "بعض": 3 }, MOST = 8;
const VERB = /^(?:(?:باش|ممكن|تنجم|ارجوك|بالله|يزي|يا) )*(?:نحبك |نحب |حبيت )?(?:و?[تا]?(هبط|نزل|حمل|جيب|هات|لوج|شوف|ابحث|فركس|زيد|حط|ضيف|cherche|telecharge|download)(?:لي|ي|ني|لنا|نا)?|(نحب|حبيت|حاجتي ب|لازمني)) /;
const KIND = [["photo", /^(?:تصاور|تصويرات|تصاوير|صور|فوتوات|photos|images)$/, /^(?:تصويره|صوره|فوتو|photo|image)$/], ["video", /^(?:فيديوات|فيديوهات|فيدوات|فيديويات|مقاطع|لقطات|videos|clips)$/, /^(?:فيديو|فيدو|مقطع|لقطه|video|clip)$/], ["sound", /^(?:اصوات|صوتيات|sons|sounds|sfx)$/, /^(?:صوت|son|sound)$/]];
const PUT = /(?:^| )(?:و|باش |ومبعد )?(?:ت)?(زيد|حط|ركب|دخل|استعمل|ضيف|منتج|لصق)(?:هم|هوم|هالي|هملي|و|ها|هولي)(?: .*)?$/, IN = /(?: )(?:في|لل|ل|علي|وسط|داخل) ?(?:ال)?(?:مونتاج|موناتاج|منتاج|montage|فيديو متاعي|مشروع|studio|استوديو|فيديو)(?: متاعي)?(?= |$)/g, OVER = /فوق (?:ال)?(?:فيديو|تصويره|شخص)/;
const SKIP = /^(?:متاع|تاع|على|علي|عن|من|في|و|ال|لي|جدد|جديد|جديده|باهين|باهيه|باهي|مزيانين|مزيانه|مجانيه|مجاني|مجانا|بلاش|حرين|free|توا|ديراكت|من فضلك|النات|نات|الانترنات|انترنات|google|قوقل|هنا|هوني|بركه|برك)$/, MINE = /(?:^| )(?:متاعي|متاعنا|عندي|اللي|البارح|صورت|صورتهم|غاليري|الغاليري|التلفون|تلفوني|الاخر|الاخرين|هاذم|هاذوم|هذا|هذي|هاذيه|الكل|موسيقي|الموسيقي|كلام|الكلام|الفيديو|4k|2k|hd|1080|720|شويه|بعضهم|بعضها|بجنب|بحذا)(?: |$)/;
const kind = w => { for (const [k, many, one] of KIND) { const x = w.replace(/^و(?=.{3})/, "").replace(/^ال(?=.{3})/, ""); if (many.test(x)) return [k, true]; if (one.test(x)) return [k, false]; } return null; };
export const skills = text => { const k = plain(text); return VERB.test(k + " ") && /(?:^| )(?:ال)?(?:skills?|سكيلز|سكيلات|سكيل|مهارات|مهاره)(?: |$)/.test(k); };

// what is asked: { items: [{ k, q, said, n }], put, over, then }, or null when it is not this, or when somebody has to translate it (ai: true asks for that)
export function wants(text, here = "home") {
  const url = text.match(/https?:\/\/[^\s«»"'<>]+/); let k = plain(url ? text.replace(url[0], " ") : text).replace(/\s+/g, " ").trim(); const v = (k + " ").match(VERB);
  if (url) return v && v[1] && !/^(?:لوج|شوف|ابحث|فركس|cherche)$/.test(v[1]) && !/قلد|كيف هذا|كيفو/.test(k) ? { items: [{ k: "link", u: url[0], n: 1, said: "الرابط" }], put: here === "studio" || PUT.test(k) || / (?:في|لل) ?(?:ال)?(?:مونتاج|موناتاج|فيديو)/.test(k), over: OVER.test(k) } : null;
  if (!v || k.length > 130 || text.includes("\n")) return null; const verb = v[1] || "want", over = OVER.test(k), tail = k.match(PUT); let then = tail && tail[1] === "منتج" ? "اعمللي فيديو جاهز" : ""; let body = k.slice(v[0].length).trim(); if (tail && tail.index > 0) body = k.slice(v[0].length, tail.index).trim();
  const inIt = IN.test(" " + body); IN.lastIndex = 0; body = (" " + body).replace(IN, " ").replace(OVER, " ").trim(); if (MINE.test(body)) return null; const items = []; let n = 0, many = false;
  for (const w of body.split(" ").filter(Boolean)) { const c = kind(w), d = +w.replace(/^و/, "") || NUM[w.replace(/^و(?=.{2})/, "")] || NUM[w]; if (c) { items.push({ k: c[0], n: Math.min(MOST, n || (c[1] ? 3 : 1)), t: [] }); many ||= c[1] || n > 1; n = 0; } else if (d && !items.at(-1)?.t.length) n = d; else if (d) n = d; else if (SKIP.test(w)) continue; else if (!items.length) return null; else { items.at(-1).t.push(w); n = 0; } }
  if (!items.length) return null; if (!many && /^(?:زيد|حط|ضيف|want|شوف|هات)$/.test(verb)) return null;      // one thing on the timeline: the editor has its own way
  if (!many && items[0].k === "sound" && /^(?:نزل|هبط) /.test(k)) return null;      // «نزّل صوت ...»: less loud
  for (let i = items.length - 2; i >= 0; i--) if (!items[i].t.length) items[i].t = items[i + 1].t; for (let i = 1; i < items.length; i++) if (!items[i].t.length) items[i].t = items[i - 1].t; if (items.some(x => !x.t.length || x.t.length > 5)) return null;
  const own = Object.fromEntries(text.split(/[\s،,.!]+/).map(w => [plain(w), w])), l = items.map(x => { const said = x.t.map(w => own[w] || w).join(" "); return { k: x.k, said, n: x.n, q: x.k === "sound" ? "" : sight(said) || english(said) }; }); if (!many && !/(?:^| )(?:متاع|تاع|علي|على)(?: |$)/.test(body) && !l[0].q && l[0].k !== "sound") return null;
  return { items: l, put: !!tail || inIt || here === "studio" && !/^(?:لوج|شوف|ابحث|فركس|cherche)$/.test(verb), over, then, ai: l.some(x => !x.q && x.k !== "sound") };
}

// something to bring that has to be thought about first («... أشهر بلايص سوسة»): for the agent
export const near = text => { const k = plain(text), v = (k + " ").match(VERB); return !!v && (/^(?:لوج|ابحث|فركس|cherche)$/.test(v[1]) && k.length > v[0].length || /^(?:هبط|جيب|حمل|download|telecharge)$/.test(v[1]) && k.split(" ").some(w => kind(w)?.[1])) && !/(?:^| )(?:متاعي|عندي|البارح|(?:ال)?(?:تلفون|غاليري|موسيقي|مكتبه))(?: |$)/.test(k); };

// ------------------------------------------------------------------ looking, and showing what came
const seen = {}; let last = null; const el = (n, t = "", c = "") => { const e = document.createElement(n); e.textContent = t; if (c) e.className = c; return e; }, X = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>', NOTE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18V6l10-2v11M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM19 15a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z"/></svg>';
const NAME = { photo: ["تصويرة", "تصاور"], video: ["فيديو", "فيديوات"], sound: ["صوت", "أصوات"], link: ["ملف", "ملفات"] }, count = (k, n) => n === 1 ? NAME[k][0] : n === 2 ? `زوز ${NAME[k][1]}` : `${n} ${NAME[k][1]}`;
const tell = l => { const c = {}; for (const x of l) c[x.k] = (c[x.k] || 0) + 1; return Object.entries(c).map(([k, n]) => count(k, n)).join(" و"); };
async function fetchItem(S, it, on, stop) {
  if (it.k === "link") { const r = await S.take(it.u); on({ ...r, k: r.blob.type.split("/")[0].replace("image", "photo").replace("audio", "sound"), said: r.about.title || "الرابط" }); return 1; }
  const key = it.k + ":" + (it.q || it.said), had = seen[key] ??= []; let n = 0; const got = (blob, about) => { if (about.id) had.push(about.id); n++; on({ blob, about, k: it.k, said: it.said, q: it.q }); };
  if (it.k === "sound") { const Lib = await import("./library.js"), e = Lib.AR[Lib.bare(plain(it.said))]?.[0] || Lib.AR[Lib.bare(plain(it.said.split(" ")[0]))]?.[0] || it.q || it.said; for (let i = 0; i < it.n && !stop(); i++) { const s = await Lib.pick(e, false, had).catch(() => null); if (!s || had.includes(s.path)) break; const b = await Lib.grab(s).catch(() => null); had.push(s.path); if (b) { n++; on({ blob: b, about: { title: s.name }, k: "sound", said: s.name, q: "" }); } } if (n >= it.n) return n; it = { ...it, q: it.q || (/^[a-z]/.test(e) ? e : "") }; }
  const { many } = await import("./finder.js"); let err = null; if (it.q) try { await many(it.k, it.q, it.n - n, had, g => got(g.blob, g.about), stop); } catch (e) { err = e; }
  if (n < it.n && it.k === "photo" && it.q && !stop()) { const { ownPic } = await import("./maker.js"), used = new Set(had.map(x => String(x).replace(/^own:/, ""))); while (n < it.n && !stop()) { const g = await ownPic(it.q, used, new Set()).catch(() => null); if (!g || had.includes("own:" + g.id)) break; got(g.blob, { id: "own:" + g.id, title: it.said, license: "CC0" }); } }      // the app's own photos, when the free libraries don't answer
  while (n < it.n && n < 4 && it.k !== "sound" && !stop()) { try { if (!(await S.ensureId())) break; const g = await S.find(it.k, it.q || it.said, had); got(g.blob, g.about); } catch (e) { err = e; break; } } if (!n && err) throw err; return n;
}
// want: from wants() or from the agent. o: { server(): js/server.js, put(list, want): puts them in the video, close? } -> the list
export async function run(ag, want, o) {
  let off = false; const list = [], box = el("div", "", "got"), all = want.items.reduce((a, x) => a + x.n, 0); let why = "", left = null, busy = true;
  for (let i = 0; i < all; i++) box.append(el("div", "", "wt")); ag.log("", want.items[0].k === "link" ? "نهبّط اللي في الرابط." : `نلوّج على ${want.items.map(x => `${count(x.k, x.n)} «${x.said}»`).join(" و")}.`); ag.put(box); ag.wait(true, () => { off = true; });
  const add = x => { if (off || !box.isConnected) return; list.push(x); const t = el("div", "", x.k), u = URL.createObjectURL(x.blob), rm = el("button"); let v; if (x.k === "sound") { v = el("button", "", "pl"); v.type = "button"; v.innerHTML = NOTE; v.append(el("span", x.said)); const a = new Audio(u); v.onclick = () => a.paused ? a.play().catch(() => {}) : a.pause(); x.quiet = () => a.pause(); } else { v = el(x.k === "video" ? "video" : "img"); if (x.k === "video") { v.muted = v.loop = v.playsInline = true; v.autoplay = true; } else v.alt = x.about.title || x.said; v.src = u; }
    rm.type = "button"; rm.className = "rm"; rm.innerHTML = X; rm.setAttribute("aria-label", "نحّيها"); rm.onclick = () => { x.quiet?.(); list.splice(list.indexOf(x), 1); t.remove(); if (!list.length) left?.remove(); }; t.append(v, rm); const w = box.querySelector(".wt"); w ? w.replaceWith(t) : box.append(t); ag.step(`${list.length} من ${all}`, list.length / all); };
  try { const S = await o.server().catch(() => null); for (const it of want.items) { if (off) break; try { await fetchItem(S || { ensureId: async () => false }, it, add, () => off); } catch (e) { why = e.message || String(e); } } } finally { busy = false; ag.wait(false); box.querySelectorAll(".wt").forEach(x => x.remove()); }
  if (!list.length) { box.remove(); ag.log("", off ? "وقّفت." : /ما |الملف|الموقع|هذا|رابط/.test(why) ? why + "." : !navigator.onLine ? "ما ثماش كونكسيون." : why ? "المكتبات الحرّة ما جاوبوش توّا، عليهم زحمة. عاود بعد دقيقة." : `ما لقيتش حاجة حرّة على «${want.items[0].said}». جرّب كلمة أخرى.`); return []; }
  last = { at: Date.now(), list, want }; const say = list.length < all && want.items[0].k !== "link" ? `لقيت ${tell(list)} برك.` : `هاو ${tell(list)}.`; if (want.put && !off) { ag.keep(`${say} زدتهم في المونتاج.`, true); await o.put(list, want); return list; }
  ag.log("", say); ag.keep(say, true); const one = list.length === 1; left = ag.buttons([[one ? "زيدها في المونتاج" : "زيدهم في المونتاج", async (b, r) => { if (b.disabled) return; b.disabled = true; list.forEach(x => x.quiet?.()); await o.put(list, want); r.remove(); }], ...(want.items[0].k === "link" ? [] : [["جيب أخرين", (b, r) => { r.remove(); run(ag, { ...want, put: false }, o); }, true]]), [one ? "نزّلها للتلفون" : "نزّلهم للتلفون", async b => { if (busy) return; busy = b.disabled = true; const { save } = await import("./give.js"); let t = ""; for (const x of list) try { t = await save({ blob: x.blob, name: `${(x.about.title || x.said).replace(/[^\w\u0600-\u06ff -]/g, "").trim().slice(0, 40) || "taswira"}.${ext(x.blob.type)}` }) || t; } catch (e) { t = e.message; } busy = b.disabled = false; if (t) ag.log("", t); }, true]]);
  const S = await o.server().catch(() => null); if (S) keep(S, list); return list;
}
const ext = t => ({ "image/png": "png", "image/webp": "webp", "video/webm": "webm", "audio/ogg": "ogg", "audio/wav": "wav" })[t] || (/^image/.test(t) ? "jpg" : /^audio/.test(t) ? "mp3" : "mp4");
// in the owner's library from now on, one after the other
export async function keep(S, list) { if (!S.isOwner()) return 0; let n = 0; for (const x of [...list]) if (!x.kept && x.about?.id && !/^own:/.test(x.about.id) && x.blob.size < 12e6) try { x.kept = true; await S.libraryAdd(x.blob, x.said || x.about.title, { ...x.about, tags: x.q || x.said }); n++; } catch {} if (n) import("./library.js").then(L => L.refresh(true)).catch(() => {}); return n; }
// «زيدهم», «جيب أخرين» just after
export const since = () => last?.list.length ? last.at || 0 : 0;      // when the last files were shown: «طبّقهم» is about them or about the ideas, whichever came last
export function more(text) { const k = plain(text); if (!last?.list.length) return null; if (/^(?:و|يلا |باهي )*(?:زيد|حط|ركب|دخل|طبق|استعمل)(?:هم|ها|و)(?: .{0,24})?$/.test(k)) return { ...last, put: true }; if (/^(?:جيب|هات|لوج علي|هبط|وريني|زيد)(?:لي)? ?(?:تصاور |فيديوات |اصوات )?(?:اخرين|غيرهم|حاجات اخرين|وحدين اخرين)$/.test(k)) return { want: { ...last.want, put: false } }; return null; }

// ------------------------------------------------------------------ from the home page to the editor
export async function send(list, then = "", over = false) { const c = await caches.open("taswira-pass"); let i = 0; for (const x of list) await c.put("/in" + i++, new Response(x.blob, { headers: { "content-type": x.blob.type || "video/mp4", "x-about": encodeURIComponent(JSON.stringify({ about: x.about, k: x.k, said: x.said, q: x.q })) } })); sessionStorage.setItem("studio_in", JSON.stringify({ many: i, ask: then, over })); location.href = "studio.html"; }
export async function receive(n) { const c = await caches.open("taswira-pass"), l = []; for (let i = 0; i < n; i++) { const r = await c.match("/in" + i); await c.delete("/in" + i); if (r) l.push({ blob: await r.blob(), ...JSON.parse(decodeURIComponent(r.headers.get("x-about") || "%7B%7D")) }); } return l; }

// ------------------------------------------------------------------ skills that need no AI: made of orders the phone knows by itself (6.10)
export const READY = [
  ["حماسي وسريع", "قص السكوت، ألوان زاهية، زيد فلاش، زيد موسيقى حماسية", "للريلز اللي يتفرّجو فيهم الكل"],
  ["مشهد فيلم", "لون سينما، زيد زوم، زيد شرارات، زيد موسيقى سينما", "يولّي كيف لقطة من فيلم"],
  ["جوّ دافي", "ألوان دافية، زيد زوم، زيد نجوم، زيد موسيقى هادية", "للقهوة، الدار، الماكلة"],
  ["غليتش قويّ", "زيد غليتش، زيد رعشة، زيد موسيقى حماسية", "تشويش ورعشة، ستيل الجيمينغ"],
  ["حومة وفرح", "زيد دربوكة، ألوان زاهية، زيد كونفيتي", "للأعراس والحفلات"],
  ["ثلج هادي", "ألوان باردة، زيد ثلج، زيد موسيقى هادية", "جوّ شتاء رايض"],
  ["حبّ", "ألوان دافية، زيد قلوب، زيد موسيقى رومانسية", "للكوبل والهدايا"],
  ["زمان", "زيد فيلم قديم، ألوان دافية، زيد موسيقى هادية", "كيف كاسيت قديمة"],
  ["أسرع بالزوم", "رد الفيديو أسرع، زيد زوم، زيد موسيقى حماسية", "للرياضة والكراهب"],
  ["بالبطيء", "رد الفيديو أبطأ، لون سينما، زيد موسيقى هادية", "لقطة تتعاش بالشويّة"],
  ["نجوم الليل", "زيد نجوم، ألوان باردة، زيد موسيقى هادية", "للّيل والسما"],
  ["ربح ونجاح", "زيد كونفيتي، زيد صوت تصفيق، زيد موسيقى فرحة", "للنجاح وأعياد الميلاد"],
  ["تنقّل ناعم", "زيد انتقالات، زيد زوم، زيد موسيقى حماسية", "بين التصاور والمقاطع"],
  ["مطر حزين", "ألوان باردة، زيد مطر، زيد موسيقى حزينة", "قصّة فيها إحساس"]];
// «هبّطلي skills» when the free AI is busy or used up: some of these that the person doesn't have yet
export async function ready(r) {
  if (r?.do?.some(a => a.do === "skill") || r && !r.failed && r.do?.length) return r; const Lib = await import("./library.js"), has = new Set((await Lib.skills()).map(s => plain(s.n))), l = READY.filter(x => !has.has(plain(x[0]))).slice(0, 4);
  return l.length ? { say: r && !r.failed && r.say && !/ما نجّمتش|زحمة/.test(r.say) ? r.say : `هاو ${l.length === 1 ? "وحدة" : l.length === 2 ? "زوز" : l.length} يخدمو في التلفون ديراكت، بلا ما نستنّاو Gemini.`, do: l.map(([name, ask, about]) => ({ do: "skill", name, ask, about })) } : r || { say: "Gemini عليه زحمة توّا، والـskills الجاهزين الكل عندك. عاود بعد دقيقة.", do: [] };
}
// ------------------------------------------------------------------ skills the agent wrote after looking around: kept in the library, each one can be tried
export async function learned(ag, l, apply) {
  const Lib = await import("./library.js"), box = el("div", "", "brief sks"); let n = 0; for (const s of l) { if (!Lib.learn(s.name, s.ask)) continue; n++; const r = el("div"), t = el("div"), go = el("button", "طبّقها", "cta"), x = el("button", "", "rm"); t.append(el("b", s.name), el("small", s.about || s.ask)); go.type = x.type = "button"; go.onclick = () => apply(s.ask); x.innerHTML = X; x.setAttribute("aria-label", `انسى ${s.name}`); x.onclick = () => { const m = Lib.mine().find(q => plain(q.n) === plain(s.name)); if (m) Lib.forget(m.id); r.remove(); if (!box.querySelector("div")) box.remove(); }; r.append(t, go, x); box.append(r); }
  if (n) { ag.put(box); ag.log("", `${n === 1 ? "تزادت" : "تزادو"} في المكتبة، «مهارات AI». تنجّم تقول اسم${n === 1 ? "ها" : " كل وحدة"} في المونتاج ونطبّقها.`).className = "by"; } return n;
}
