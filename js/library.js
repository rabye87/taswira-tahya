// 📚 4.5 the free library: more than 6000 real sounds and music beds (CC0: any use, no credit) plus what the server and the person
// add to it every day (server/shelf.py), the effects drawn by code, and
// the AI's skills. Also the ear of the direct orders: «زيد ...» is looked up here first, on the phone, with no AI and no wait.
import { FX, madeSig } from "./effects.js";
import { MUSIC, SFX } from "./sounds.js";
import { MORE } from "./words.js";

const REPO = "Robj1925/free-sfx-library";
export const CATS = { whoosh: "هوا ودخلات", impact: "ضربات وبوم", riser: "طلوع وتشويق", pop: "بوب وظهور", ding: "دينغ وتنبيه", click: "كليك وكلافيي", win: "نجاح واحتفال", funny: "ضحك وكرتون", nature: "طبيعة وحيوانات", life: "حياة كل يوم", digital: "رقمي وخيال", horror: "رعب", music: "موسيقى", drums: "دربوكة" };
// English word in the files' names = how people say it here (the first is the one shown)
const SAY = `rain=مطر شتا; thunder=رعد; wind=ريح رياح; water=ماء ما مي; river=واد نهر; sea=بحر موج; splash=طرطشة غطسة; bird=عصفور عصافير طير; fire=نار حريق; ignite=شعلة; cat=قطوس قطوسة قطة; meow=مياو; dog=كلب; growl=زئير زمجرة; roar=صيد اسد; animal=حيوان; beast=وحش; monster=وحش غول; horse=حصان;
whoosh=هوا ووش; swoosh=هوا; swish=سويش; swipe=مسحة سحبة; sweep=مرور; transition=دخلة انتقال; riser=طلوع تصاعد; rise=طلوع; faller=هبوط نزول; reverse=بالمقلوب; build=تشويق; tension=توتر; impact=ضربة; hit=ضربة خبطة; punch=بونية لكمة; slap=كف; boom=بوم; bang=طرقة; braam=برام سينما; explosion=انفجار تفجير; crash=حادث كسرة; glass=بلار زجاج; break=تكسير كسر; breaking=تكسير; fall=طيحة سقطة; thud=طيحة ثقيلة; slam=خبطة باب;
pop=بوب; bubble=فقاعة فقاقيع بلبلة; plop=بلوب; appear=ظهور; vanish=اختفاء; disappear=اختفاء; magic=سحر سحري; spell=سحر; sparkle=لمعة بريق; shimmer=لمعان; ding=دينغ; bell=جرس ناقوس; gong=غونغ; notification=اشعار تنبيه نوتيف; alert=تنبيه انذار; alarm=منبه انذار; siren=سيرينا اسعاف بوليس; error=غلطة خطا; wrong=غالط; buzzer=غلط زنة; correct=صحيح; success=نجاح نجحت; fail=خسارة فشل; failure=خسارة فشل; message=مساج رسالة; click=كليك; mouse=ماوس; button=بطونة زر; keyboard=كلافيي; typing=كتابة كلافيي; key=مفتاح مفاتيح; keys=مفاتيح; lock=قفل; switch=انتيرابتور; toggle=تبديلة;
applause=تصفيق صفقولو; clap=تصفيقة; claps=تصفيق; cheer=هتاف; crowd=جمهور ناس; party=بارتي حفلة; celebration=احتفال; cracker=مفرقعات فوشيك; firework=فوشيك العاب نارية; fanfare=فانفار انتصار; victory=انتصار ربح; win=ربح فوز; level=ليفل مستوى; jingle=جينغل; logo=لوغو شعار; chime=رنة; coin=فلوس عملة; coins=فلوس; money=فلوس; cash=كاش كاسة; payment=خلاص; treasure=كنز; gem=جوهرة;
cartoon=كرتون; boing=بوينغ; spring=زمبرك; whistle=صفارة تصفيرة; slide=زلقة; laugh=ضحكة ضحك; wahaha=ضحكة ضحك هاهاها; snore=شخير; burp=تكريعة; eat=ياكل ماكلة; kiss=بوسة; cute=كيوت; slime=سلايم; creature=مخلوق; hurt=وجيعة اي; die=موت; bonk=خبطة راس; jump=قفزة نقزة; weird=غريب;
door=باب; creak=صرير; knock=دقدق طرق; footstep=خطوات خطوة ساقين; step=خطوة خطوات; paper=ورق; tear=تمزيق; page=صفحة; book=كتاب; writing=كتابة ستيلو; handwriting=كتابة ستيلو; pencil=قلم; chalk=طباشير; scissors=مقص; camera=كاميرا; shutter=لقطة كاميرا; phone=تلفون هاتف; ring=رنين يصوني; vibrate=فيبرور; clock=ساعة منقالة; tick=تكة تيك; countdown=عد تنازلي; timer=كرونو; car=كرهبة سيارة; engine=موتور محرك; skid=فرينة فران; horn=كلاكسون; helicopter=هليكوبتر; train=تران قطار; plane=طيارة; metal=حديد; wood=لوح خشب; hammer=مطرقة; saw=منشار; machine=ماكينة; dishes=ماعون صحون; microwave=ميكرووند; bottle=دبوزة; can=كانات; toilet=توالات; cloth=قماش; zip=سوستة; dice=زهر نرد; card=كارطة كوارط; box=كرطونة صندوق; heartbeat=دقات قلب; breath=نفس;
glitch=غليتش تشويش; laser=ليزر; robot=روبو; computer=اورديناتور; static=تشويش راديو; radio=راديو; vhs=كاسيت; rewind=ترجيع; scan=سكان; teleport=انتقال; alien=فضائي; space=فضاء; shot=طلقة كرطوشة; gun=سلاح مسدس; shoot=طلق; sword=سيف; knife=سكينة; shield=درع; powerup=قوة باور; power=قوة;
scary=يخوف مخيف; eerie=مخيف رعب; ominous=مخيف رعب; horror=رعب; scream=صرخة; ghost=شبح; ambience=جو; ambient=جو هادي; city=مدينة شارع; drum=طبل; darbuka=دربوكة; cymbal=صنج; crash=صنج; piano=بيانو; guitar=قيتارة; sax=ساكسو; orchestral=اوركسترا; techno=تكنو; emotional=حزينة مؤثرة; sad=حزينة; happy=فرحانة; summer=صيف; peaceful=هادية; magic-town=سحرية; adventure=مغامرة; cinematic=سينما; tone=رنة; whip=كرباج; error-beep=بيب; beep=بيب; braking=فران; swell=موجة; drop=دروب; bass=باس; sub=باس غليظ; suck=شفطة; collapse=انهيار; burst=انفجار;
cow=بقرة بقر; sheep=علوش خروف; goat=معزة; pig=حلوف; donkey=بهيم حمار; camel=جمل; rooster=سردوك ديك; chicken=دجاجة دجاج; duck=بطة بط; lion=صيد; bee=نحلة نحل; fly=ذبانة; mosquito=ناموسة; turkey=دندون; pigeon=حمامة حمام; owl=بومة; wolf=ذيب`;

export const plain = s => String(s || "").toLowerCase().replace(/[\u064B-\u0652\u0640]/g, "").replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/ؤ/g, "و").replace(/ئ/g, "ي").replace(/(.)\1{2,}/g, "$1").replace(/[^\p{L}\p{N}:]+/gu, " ").trim();
export const bare = w => w.length > 4 && w.startsWith("ال") ? w.slice(2) : w;
export const EN = {}, AR = {};                          // English -> shown name; how it is said -> English
for (const e of SAY.split(/[;\n]+/)) { const [k, v] = e.trim().split("="); if (!v) continue; EN[k] ??= v.split(" ")[0]; }
for (const main of [true, false]) for (const e of SAY.split(/[;\n]+/)) { const [k, v] = e.trim().split("="); if (v) v.split(" ").forEach((w, i) => { const a = AR[bare(plain(w))] ??= []; if ((i === 0) === main && !a.includes(k)) a.push(k); }); }     // the word it means first of all comes first
for (const e of MORE.split(";")) { const [k, v] = e.trim().split("="); if (!v) continue; EN[k] ??= v.split(" ")[0]; for (const w of v.split(" ")) { const a = AR[bare(plain(w))] ??= []; if (!a.includes(k)) a.push(k); } }

// ------------------------------------------------------------------ the sounds
let list, wait, grown = null;
const json = u => fetch(u).then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
const FSD = (rev, f) => `https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/${rev}/clips/${f}.wav`, MIXED = /^(farm|chicken|poultry|animal|insect|tool|home|machine)/;
export const total = () => (list?.length || 0) + (grown?.items || []).filter(x => x.kind !== "sound").length;
export const sounds = () => wait ??= Promise.all([json("library/sounds.json"), json("library/more.json").catch(() => null)]).then(([d, m]) => {
  const count = {};
  list = d.sounds.map(([path, c, dur, tags]) => {
    const file = path.split("/").pop().replace(/\.\w+$/, ""), en = (file.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/^(kenney-\w+|fs-?\d+|sfx100v2)[-_]/, "") + " " + tags).toLowerCase().split(/[^a-z]+/).filter(w => w.length > 1), cat = d.cats[c];
    const ar = [...new Set(en.map(w => EN[w] || (w.endsWith("s") && EN[w.slice(0, -1)])).filter(Boolean))].slice(0, 2).join(" "), key = ar || CATS[cat]; count[key] = (count[key] || 0) + 1;
    return { path, cat, dur, en, name: cat === "music" ? file.replace(/[-_]+/g, " ") : `${key} ${count[key]}`, urls: [`https://raw.githubusercontent.com/${REPO}/${d.commit}/sounds/`, `https://cdn.jsdelivr.net/gh/${REPO}@${d.commit}/sounds/`].map(u => u + path.split("/").map(encodeURIComponent).join("/")) };
  });
  for (const [f, l, dur, x] of m?.sounds || []) {            // real recordings: [file, kind, seconds, words of its own]
    const [cat, name, words] = m.labels[l], own = x.split(" ").filter(Boolean), key = MIXED.test(words) && own.map(w => EN[w] || EN[w.replace(/s$/, "")]).find(Boolean) || name; count[key] = (count[key] || 0) + 1;
    list.push({ path: f, cat, dur, en: [...words.split(" "), ...own], own, mixed: MIXED.test(words), k: words.split(" ").length, note: x || words, name: `${key} ${count[key]}`, urls: [FSD(m.rev, f)] });
  }
  try { join(JSON.parse(localStorage.getItem("library_new"))); } catch {} refresh(); return list;
}).catch(e => { wait = null; throw e; });
// what the library grew by (every day by itself, and what the person added): asked from the server once, quietly; the last answer is kept
const server = () => import("./server.js");
function join(d) {
  if (!d?.items) return; list = list.filter(s => !s.id); const back = {}; grown = d;
  for (const x of d.items) { if (x.kind !== "sound") continue; if (x.src) back[x.src] = x.url; const tags = (x.tags || "").split(" ").filter(Boolean), said = plain(x.name).split(" ").map(bare).flatMap(w => AR[w] || [w]); if (x.by === "back") continue; list.push({ id: x.id, path: "new/" + x.id + ".mp3", by: x.by, cat: x.cat, dur: x.dur, en: [...said, ...tags], note: tags.join(" "), name: x.name, nm: plain(x.name).split(" ").map(bare), t: x.t, urls: [x.url] }); }
  for (const s of list) if (back[s.path] && !s.urls.includes(back[s.path])) s.urls.push(back[s.path]);      // its first home is gone: the copy that came back from Telegram
}
let asked = 0;
export async function refresh(now) {
  if (!now && Date.now() - asked < 6e5) return grown; asked = Date.now();
  try { const d = await (await server()).library(); if (d?.items) { try { localStorage.setItem("library_new", JSON.stringify(d)); } catch {} if (list) join(d); grown = d; } } catch {} return grown;
}
export const news = () => grown;
// 🖼️ 8.2 the pictures and the short clips of the library, the newest first; q: in the words of here or in English, every word has to be there
export function pictures(q = "", what = "") {
  const l = (grown?.items || []).filter(x => x.kind !== "sound" && x.by !== "back" && (!what || x.kind === what)), ws = plain(q).split(" ").map(bare).filter(w => w.length > 1 && !/^(?:تصويره|تصاور|صوره|صور|فيديو|فيديوهات|متاع|في|علي|the|of|a|photo|picture|video)$/.test(w)); if (!ws.length) return q.trim() ? [] : l;
  return l.filter(x => { const t = plain(x.tags).split(" "), n = plain(x.name).split(" ").map(bare); return ws.every(w => n.includes(w) || [w, w.replace(/s$/, ""), w + "s", ...(AR[w] || []).slice(0, 3)].some(e => t.includes(e))); });
}
// what came by itself today: { sounds, pics } (null: nothing, or an older server)
export function came() { const g = grown?.grew, p = grown?.pics, d = grown?.day; if (!d) return null; const s = g?.day === d ? g.n || 0 : 0, n = p?.day === d ? (p.n || 0) + (p.clips || 0) : 0; return s || n ? { sounds: s, pics: n, day: d } : null; }
// 6.12 the addresses of the server's files end after a week: the new one of a thing, when the kept one is too old
export const latest = async (id, src = "") => { await refresh(true); return grown?.items?.find(x => x.id === id || (src && x.src === src))?.url || ""; };
export function look4(q, cat = "") {              // the best first; words said here or in English
  const want = plain(q).split(" ").filter(w => w && !/^(صوت|اصوات|sound|sfx|effect|موثر|موثرات|متاع|في|the|of|a)$/.test(w)).map(w => { const b = bare(w); return new Map([...(AR[b] || []).map((e, i) => [e, Math.min(i, 2) * .4]), ...[...(/^[a-z]+$/.test(w) ? [w, w.replace(/s$/, ""), w + "s"] : []), ...(AR[b] ? [] : Object.keys(AR).filter(k => b.length > 3 && (k.startsWith(b) || b.startsWith(k) && k.length > 3)).flatMap(k => AR[k]))].map(e => [e, 0]), ["=" + b, 0]]); });      // the word's first meaning counts most
  const all = list.filter(s => !cat || s.cat === cat); if (!want.length) return q.trim() ? [] : all;
  return all.map((s, i) => { let v = 0; for (const w of want) { let b = 0; for (const [n, e] of s.en.entries()) if (w.has(e)) b = Math.max(b, (s.own ? n < s.k ? (s.mixed ? 2.5 : 3 - Math.min(n, 4) * .2) + (s.own.includes(e) ? .1 : 0) : s.mixed ? 3.1 : 2.2 : 3 - Math.min(n, 4) * .2) - w.get(e)); if (s.nm?.some(x => w.has("=" + x))) b = Math.max(b, 3.2); v += b; } return { s, v: v - i / 1e5 }; }).filter(x => x.v > 1).sort((a, b) => b.v - a.v).map(x => x.s);
}
const got = new Map(), TYPE = { ogg: "audio/ogg", mp3: "audio/mpeg", jpg: "image/jpeg", mp4: "video/mp4" };
export async function grab(s) {                  // the file itself, once
  if (got.has(s.path)) return got.get(s.path); let why;
  for (const u of s.urls) try { const r = await fetch(u.startsWith("/") ? (await server()).base_() + u : u, { signal: AbortSignal.timeout(25000) }); if (!r.ok) throw new Error("HTTP " + r.status); const b = await r.blob(), f = new Blob([b], { type: TYPE[s.path.split(".").pop()] || "audio/wav" }); got.set(s.path, f); if (got.size > 30) got.delete(got.keys().next().value); return f; } catch (e) { why = e; }
  const at = s.urls.find(u => u.startsWith("/")); if (at) { const u = await latest(s.id || /^new\/([\w-]+)\./.exec(s.path)?.[1], s.path); if (u && !s.urls.includes(u)) { s.urls.splice(s.urls.indexOf(at), 1, u); return grab({ ...s, urls: [u] }); } }
  throw new Error(navigator.onLine ? "الصوت ما تنزّلش: " + (why?.message || "") : "ما ثماش كونكسيون");
}
export async function pick(q, music, skip = []) {  // «زيد صوت ...»: the best one, another one when asked again
  await sounds(); const l = look4(q, music ? "music" : "").filter(s => music || s.dur <= 30), f = l.filter(s => !skip.includes(s.path)); return f[0] || l[0] || (music ? list.filter(s => s.cat === "music" && !skip.includes(s.path))[0] : null);
}

// ------------------------------------------------------------------ the skills
export const skills = async () => { const d = await fetch("library/skills.json").then(r => r.json()).catch(() => ({ skills: [] })); const m = mine(), has = new Set(m.map(s => plain(s.n))); if (!grown) try { grown = JSON.parse(localStorage.getItem("library_new")); } catch {} return [...m, ...(grown?.skills || []).filter(s => !has.has(plain(s.n))).map(s => ({ ...s, own: s.by === "me", kept: true })), ...d.skills]; };
export const mine = () => { try { return JSON.parse(localStorage.getItem("my_skills") || "[]"); } catch { return []; } };
export function learn(n, ask) { n = n.trim().slice(0, 40); ask = ask.trim().slice(0, 400); if (!n || !ask) return false; localStorage.setItem("my_skills", JSON.stringify([{ id: "my" + Date.now().toString(36), n, d: ask, ask, own: true }, ...mine().filter(s => plain(s.n) !== plain(n))].slice(0, 40))); server().then(S => S.libraryDo("skill", n, ask)).catch(() => {}); return true; }
export function forget(id) {                          // here, and the copy the server keeps
  const s = mine().find(x => x.id === id), k = (grown?.skills || []).filter(x => x.id === id || (s && plain(x.n) === plain(s.n) && x.by === "me")); localStorage.setItem("my_skills", JSON.stringify(mine().filter(x => x.id !== id)));
  if (k.length) { grown.skills = grown.skills.filter(x => !k.includes(x)); try { localStorage.setItem("library_new", JSON.stringify(grown)); } catch {} server().then(S => k.forEach(x => S.libraryDo("del", x.id))).catch(() => {}); }
}
export async function drop(id) { if (!await (await server()).libraryDo("del", id)) return false; if (grown) join({ ...grown, items: grown.items.filter(x => x.id !== id) }); try { localStorage.setItem("library_new", JSON.stringify(grown)); } catch {} return true; }

// ------------------------------------------------------------------ «زيد اهتزاز»: understood on the phone
const ADD = /^(زيد|زبد|زيدلي|زيدلو|زيدو|زيدها|زيدنا|ضيف|اضف|حط|حطلي|حطو|حطها|اعمل|اعملي|اعملو|دير|ديرلي|ديرو|اعطيني|هات|جيب|جيبلي|ركب|ركبلي|نحب|add|ajoute|mets|طبق|طبقلي)$/, DROP = /^(نحي|نحيلي|فسخ|فسخلي|امسح|نقص|احذف|remove|supprime|بلا)$/;
const FILL = /^(موثر|موثرات|تاثير|تاثيرات|effect|effects|effet|effets|sfx|متاع|متاعو|متاعها|حركه|شويه|شوي|برشا|خفيف|في|علي|ع|الفيديو|فيديو|video|هوني|لهوني|هنا|توا|بلاهي|من|فضلك|لو|سمحت|واحد|وحده|كيف|قالب|الوان|لون|نحب|لي|لنا|مهاره|الكل|كامل|كل)$/;
const far = (a, b) => { const d = [...Array(b.length + 1).keys()]; for (let i = 1; i <= a.length; i++) { let p = d[0]; d[0] = i; for (let j = 1; j <= b.length; j++) { const q = d[j]; d[j] = Math.min(d[j] + 1, d[j - 1] + 1, p + (a[i - 1] !== b[j - 1])); p = q; } } return d[b.length]; };
let dict;
export function names(more) {                           // everything that has a name, on this phone
  if (dict && dict.n !== madeSig()) dict = null;                                    // 8.0 one was invented
  dict ??= [...Object.entries(FX).flatMap(([k, v]) => [v.n, ...v.w.split(" ")].map(w => [w, { op: "fx", kind: k }])), ...Object.entries(FX).filter(([, v]) => v.n.includes(" ")).flatMap(([k, v]) => [[v.n, { op: "fx", kind: k }]]),
    ...Object.entries(SFX).map(([k, n]) => [n, { op: "sfx", kind: k }]), ["موسيقى", { op: "music", kind: "calm" }], ["music", { op: "music", kind: "calm" }], ["musique", { op: "music", kind: "calm" }], ["موزيك", { op: "music", kind: "calm" }], ...Object.entries(MUSIC).flatMap(([k, v]) => [["موسيقى " + v[0], { op: "music", kind: k }]]), ["دربوكة", { op: "music", kind: "darb" }],
    ...Object.entries({ warm: "دافي دافية", cinema: "سينما سينمائي", cool: "بارد باردة", vivid: "حي حية", bw: "ابيض_واكحل ابيض_واسود nb" }).flatMap(([k, v]) => v.split(" ").map(w => ["لون " + w.replace("_", " "), { op: "look", clip: "all", look: k }]))].map(([n, o]) => [plain(n).split(" ").map(bare).join(" "), o]).filter(([n]) => n);
  dict.n = madeSig();
  return [...more.map(([n, o]) => [plain(n).split(" ").map(bare).join(" "), o]), ...dict, ...(grown?.items || []).filter(x => x.by !== "back").map(x => [plain(x.name).split(" ").map(bare).join(" "), { op: "find", what: x.kind, q: x.name, said: x.name, lib: x.id }]).filter(([n]) => n.length > 2)];      // the person's own things, by the name they have
}
// text -> { say?, ops: [...] } | { run: "undo" | ... } | null when it is not certain (then the AI answers). loose: no AI to ask
export function direct(text, more = [], loose = false) {
  const t = plain(text), w = t.split(" "), n = w.length; if (!t || t.length > 70) return null;
  if (/^(رجع|رجعها|رجعلي|رجعو|ارجع|undo|بطلها|رجع كيف ما كان|نحي اخر حاجه)$/.test(t)) return { run: "undo" };
  if (/^(خرج|خرجو|خرجلي|صدر|export|exporter|نزل|نزلو|احفظ)( (الفيديو|فيديو|video))?$/.test(t)) return { run: "export" };
  if (/^(شغل|شغلو|play|وريني|فرجني)( (الفيديو|فيديو))?$/.test(t)) return { run: "play" };
  if (n <= 5 && /(نحي|فسخ|قص|بلا).*(سكوت|سكات|صمت|فراغ)/.test(t)) return { run: "quiet" };
  if (n <= 3 && /^(قص|قسم|split) (هوني|هنا|لهنا)$/.test(t)) return { run: "split" };
  if (n <= 4 && /^(حل|وريني|افتح)? ?(ال)?(مكتبه|bibliotheque|library)$/.test(t)) return { run: "library" };
  const ratio = t.match(/(9:16|16:9|1:1|4:5)/) || (n <= 3 && /^(رجعو|خليه|اعملو)? ?مربع$/.test(t) && [0, "1:1"]); if (ratio && n <= 5) return { ops: [{ op: "ratio", r: ratio[1], why: "قياس " + ratio[1] }] };
  if (DROP.test(w[0]) && n <= 4) { const what = /كتاب|كلام|نص|كتيب/.test(t) ? "texts" : /موسيق|موزيك|music/.test(t) ? "music" : /ملصق|ايموجي|ستيكر/.test(t) ? "stickers" : /صوت.*موثر|موثر.*صوت|sfx/.test(t) ? "sfx" : /موثر|effect|effet|تاثير/.test(t) ? "fx" : ""; const f = !what && find(w.slice(1), more, loose); return what ? { ops: [{ op: "remove", what, why: "نحّيناها" }] } : f?.op === "fx" ? { ops: [{ op: "remove", what: "fx", kind: f.kind, why: "نحّيناه" }] } : null; }
  const verb = ADD.test(w[0]), rest = verb ? w.slice(1) : w; if (!rest.length || (!verb && n > 3) || (rest.length > 1 && /^(فيديو|فيديوهات|مقطع|لقطه|video|clip)$/.test(rest[0]))) return null;
  const all = /(^| )(الكل|كامل|كل)( |$)/.test(t), one = p => { const f = find(p, more, loose); return f && { ...f, all }; };
  let ops = [one(rest)]; if (!ops[0]) { const parts = rest.join(" ").split(/ و ?(?=\p{L})/u).map(p => p.split(" ").filter(Boolean)); ops = parts.length > 1 ? parts.map(one) : [null]; }
  return ops.every(Boolean) && (verb || ops[0].op !== "find" || /^(صوت|اصوات|sound|bruit|son)$/.test(w[0])) ? { ops } : null;
}
function find(words, more, loose) {
  const snd = words.some(x => /^(صوت|اصوات|sound|bruit|son)$/.test(x)), mus = words.some(x => /^(موسيقي|موزيك|music|musique)$/.test(x)), col = words.some(x => /^(لون|الوان)$/.test(x)), key = words.filter(x => !FILL.test(x) && !/^(صوت|اصوات|sound|bruit|son)$/.test(x)).map(bare); if (!key.length || words.some(x => /^(تصويره|تصاور|صوره|صور|photo|image|picture|كتابه|كلمه|كلمات|نص|عنوان|اسم|ترجمه|ملصق|ايموجي)$/.test(x))) return null;
  if (snd) { const s = key.join(" "), f = names([]).find(([n, o]) => o.lib && o.what === "sound" && n === s); if (f) return { ...f[1] }; }
  const s = key.join(" "); if (!snd && /^(ابيض|لبيض) و ?ا?كحل$|^noir et blanc$/.test(s)) return { op: "look", clip: "all", look: "bw", why: "أبيض وأكحل" };
  if (!snd) { const L = names(more); let f = L.find(([n]) => n === (col ? "لون " + s : s)) || (col && L.find(([n]) => n === s)); if (!f && loose) { const near = L.map(([n, o]) => [far(n, s), n, o]).filter(([d, n]) => n[0] === s[0] && d <= (Math.min(n.length, s.length) >= 6 ? 2 : loose && n.length >= 4 ? 1 : 0)).sort((a, b) => a[0] - b[0]); if (near[0]) f = [0, near[0][2]]; } if (f) return { ...f[1] }; }
  if (mus) return null;
  const en = key.map(k => AR[k]?.[0] || (/^[a-z]{3,}$/.test(k) && snd ? k : null)); return en.every(Boolean) ? { op: "find", what: "sound", q: [...new Set(en)].join(" "), said: s } : null;
}
